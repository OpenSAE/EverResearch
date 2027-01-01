"""Authorize project-selected Python jobs and seal reproducible run bundles.

Loaded by the isolated maintenance launcher for trusted research profiles only.
Program arguments are literal. The host owns interpreter bindings and isolation.
"""
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile


WORK = "tmp/study_runs/"
RESTORED = "tmp/restored_runs/"
CODE = ("base", "datasets", "models", "tasks", "conf", "scripts", "tests", "tmp")
SUFFIXES = {".py", ".pyi", ".json", ".toml", ".yaml", ".yml", ".r", ".sh", ".jl", ".cpp", ".cu", ".h"}
COMPONENT = r"[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)*"
LABEL = r"[a-z]+(?:_[a-z]+)*"


def now():
    return datetime.now(timezone.utc).isoformat()


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def plugin_names(path, role):
    """Read literal registrations and simple literal loops without importing user code."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return set()
    names = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        func = node.func
        if getattr(func, "id", getattr(func, "attr", None)) != "register_" + role:
            continue
        key = node.args[0]
        if isinstance(key, ast.Constant) and isinstance(key.value, str):
            names.add(key.value)
        if isinstance(key, ast.Name):
            for loop in ast.walk(tree):
                if (isinstance(loop, ast.For) and isinstance(loop.target, ast.Name)
                        and loop.target.id == key.id and isinstance(loop.iter, (ast.Tuple, ast.List))
                        and any(node is child for item in loop.body for child in ast.walk(item))):
                    names.update(x.value for x in loop.iter.elts
                                 if isinstance(x, ast.Constant) and isinstance(x.value, str))
    return {name for name in names if re.fullmatch(COMPONENT, name)}


def validate_profiles(root, profiles):
    if not isinstance(profiles, dict) or not profiles:
        raise ValueError("Expected named research profiles.")
    for name, profile in profiles.items():
        if not re.fullmatch(LABEL, name) or not isinstance(profile, dict):
            raise ValueError("Invalid profile name or definition.")
        allowed = {"python", "dataset", "model", "task", "purpose", "inputs", "timeout", "gpu", "packages"}
        if profile.keys() - allowed:
            raise ValueError("Unrecognized research policy field.")
        python = Path(profile["python"])
        if not python.is_absolute() or not python.is_file() or not os.access(python, os.X_OK):
            raise ValueError("Research requires an absolute, executable Python binding.")
        for key, folder in (("dataset", "datasets"), ("model", "models"), ("task", "tasks")):
            value = profile[key]
            pattern = LABEL if key == "task" else rf"{COMPONENT}(?:/{COMPONENT})?"
            if not re.fullmatch(pattern, value):
                raise ValueError(f"Invalid {key} identity.")
            path = root / folder / value
            plugin = root / folder / "plugins.py"
            registered = (not path.exists() and plugin.is_file() and plugin.resolve() == plugin
                          and value in plugin_names(plugin, key))
            if path.resolve() != path or not (path.is_dir() or registered):
                raise ValueError(f"Missing or linked project component: {folder}/{value}")
        if not re.fullmatch(r"[a-z]+(?:_[a-z]+){0,1}", profile["purpose"]):
            raise ValueError("Use one or two descriptive words for the study purpose.")
        limit = profile["timeout"]
        if type(limit) is not int or not 1 <= limit <= 86400:
            raise ValueError("Expected a 1..86400 second budget.")
        if not re.fullmatch(r"(?:GPU-[A-Fa-f0-9-]{36})?", profile.get("gpu", "")):
            raise ValueError("Invalid GPU assignment.")
        packages = profile.get("packages", [])
        if not isinstance(packages, list) or any(not re.fullmatch(r"[\w.-]+", p) for p in packages):
            raise ValueError("Expected package names.")
        if not isinstance(profile["inputs"], dict):
            raise ValueError("Expected a mapping of input files to SHA-256 digests.")
        for file, expected in profile["inputs"].items():
            path = root / file
            if (not re.fullmatch("[0-9a-f]{64}", expected) or ".." in Path(file).parts
                    or Path(file).is_absolute() or Path(file).as_posix() != file):
                raise ValueError("Invalid input identity.")
            if not path.is_file() or path.is_symlink() or path.resolve() != path:
                raise ValueError(f"Missing research input: {file}")


def select_profile(profiles, args):
    """Consume optional routing evidence, retaining the exact original command in the journal."""
    matches = set()
    hint = args.pop(0) if args and args[0].startswith(("SOURCE=", "STUDY=", "PROFILE=")) else ""
    key, _, value = hint.partition("=")
    if key == "SOURCE":
        path = Path(value)
        if (not path.parts or path.is_absolute() or path.as_posix() != value
                or any(p.startswith(".") for p in path.parts)):
            raise ValueError("Choose a canonical registered input or its directory.")
        candidates = [n for n, p in profiles.items()
                      if any(value == f or path in Path(f).parents for f in p["inputs"])]
    elif key == "STUDY":
        candidates = [n for n, p in profiles.items()
                      if "/".join(p[k] for k in ("dataset", "model", "task")) == value]
    elif key == "PROFILE" and value != "auto":
        candidates = [value] if value in profiles else []
    else:
        matches = {n for n, p in profiles.items() if set(args[3:]).intersection(p["inputs"])}
        if matches:
            candidates = sorted(matches)
        elif hint or (args and args[0] == "AUTO"):
            candidates = list(profiles)
        else:
            candidates = ["default"] if "default" in profiles else []
    if len(candidates) != 1:
        raise ValueError(f"Expected one trusted profile, found {candidates}. Specify SOURCE, STUDY or PROFILE.")
    return candidates[0], hint or ("argument" if matches else "default")


def command_spec(root, argv, skills, target):
    if not {"maintain-env", "maintain-experiment"} <= set(skills):
        raise ValueError("Register maintain-env and maintain-experiment for computation.")
    policy = root / ".everresearch/research.json"
    if policy.is_symlink() or not policy.is_file():
        raise ValueError("Trusted project setup must enable open research first.")
    profiles = json.loads(policy.read_text(encoding="utf-8"))
    output, *args = argv
    output = output.removeprefix("OUTPUT=")
    if not re.fullmatch(WORK + r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*", output) or len(Path(output).name) > 90:
        raise ValueError("Choose OUTPUT=tmp/study_runs/<new_name>.")
    name, selector = select_profile(profiles, args)
    profile = profiles[name]
    validate_profiles(root, {name: profile})
    if args and args[0] == "AUTO":
        args[0] = profile["python"]
    if len(args) < 3 or args[:2] != [profile["python"], "-B"]:
        raise ValueError("Use the profile's Python -B and a project program.")
    script = target(root, args[2])
    if (script.suffix != ".py" or args[2].startswith((WORK, RESTORED, "-"))
            or (args[2] != "main.py" and Path(args[2]).parts[0] not in CODE)):
        raise ValueError("Expected a project Python program.")
    digits = "zero one two three four five six seven eight nine".split()
    label = "".join("_"+digits[int(c)]+"_" if c.isdigit() else c for c in Path(output).name)
    execution = "stage_" + re.sub("_+", "_", label).strip("_")
    if len(execution) > 255:
        raise ValueError("Choose a shorter execution name.")
    purpose = profile["purpose"] + "_study"
    archive = "/".join(("experiment", profile["dataset"], profile["model"], profile["task"],
                        purpose, "executions", execution))
    if target(root, output).exists() or target(root, archive).exists():
        raise ValueError("Working directory or execution already exists. Choose a new name.")
    return dict(argv=args, outputs=[output], archive=archive, timeout=profile["timeout"],
                gpu=profile.get("gpu", ""), profile=name, research=profile, selector=selector)


def sources(root, target, script):
    """Select code and configuration without collecting data, runtime caches or prior restores."""
    if (root / "main.py").is_file():
        yield target(root, "main.py")
    for folder in CODE:
        scope = root / folder
        if folder == "tmp":
            if Path(script).parts[0] != "tmp":
                continue
            scope = (root / script).parent
        for base, subdirs, files in os.walk(scope):
            rel = Path(base).relative_to(root)
            subdirs[:] = [s for s in subdirs if not s.startswith(".") and s != "__pycache__"
                          and (rel / s).as_posix()+"/" not in (WORK, RESTORED)]
            for file in sorted(files):
                if not file.startswith(".") and Path(file).suffix.lower() in SUFFIXES:
                    yield target(root, (rel / file).as_posix())


def runtime(root, spec, env, restrict):
    # Query the selected interpreter under the same write restrictions as the job.
    code = """import importlib.metadata as md,json,platform,sys
versions = {d.name.lower():d.version for d in md.distributions() if d.name}
print(json.dumps(dict(python=sys.executable,version=sys.version,platform=platform.platform(),
                      packages={key:versions.get(key.lower()) for key in sys.argv[1:]})))"""
    result = subprocess.run([spec["argv"][0], "-IB", "-c", code, *spec["research"].get("packages", [])],
                            cwd=root, env=env, text=True, capture_output=True, timeout=30,
                            stdin=subprocess.DEVNULL, preexec_fn=lambda: restrict(root, spec))
    if result.returncode:
        raise ValueError("Research interpreter preflight failed.")
    info = json.loads(result.stdout)
    if None in info["packages"].values():
        raise ValueError("Missing required distribution in selected interpreter.")
    return dict(info, device=spec["gpu"] or "cpu", working_directory=str(root),
                available_bytes=shutil.disk_usage(root).free)


def run(root, stream, record, operation, command, spec, env, target, supervise, restrict):
    """Capture source under the journal lock, append only the completed working files."""
    profile = spec["research"]
    if not target(root, spec["argv"][2]).is_file():
        raise ValueError("Missing project script.")
    for name, expected in profile["inputs"].items():
        if checksum(target(root, name)) != expected:
            raise ValueError(f"Research input changed: {name}")
    work = spec["outputs"][0]
    env.update(OUTPUT=work, CUDA_VISIBLE_DEVICES=spec["gpu"], PYTHONNOUSERSITE="1")
    info = runtime(root, dict(spec, outputs=[]), env, restrict)
    archive = target(root, spec["archive"])
    target(root, work).mkdir(parents=True, exist_ok=False)
    archive.mkdir(parents=True, exist_ok=False)
    metadata = archive / "metadata"
    metadata.mkdir()
    payload = archive / "artifacts/research_bundle.tar"
    payload.parent.mkdir()

    def save(name, data):
        path = metadata / name
        temp = path.with_suffix(".pending")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        temp.replace(path)

    manifest = dict(run_id=operation+"-"+archive.name, execution_name=archive.name,
                    subname=profile["purpose"]+"_study", effective_config="metadata/config.json",
                    working_copy=work, status="running", started=now(), outputs={})
    fingerprints = {}
    with tarfile.open(payload, "w", dereference=False) as bundle:
        for src in sources(root, target, spec["argv"][2]):
            name = src.relative_to(root).as_posix()
            fingerprints[name] = checksum(src)
            bundle.add(src, arcname=name, recursive=False)
    if spec["argv"][2] not in fingerprints:
        raise ValueError("Program absent from source snapshot.")
    config = dict(profile, argv=spec["argv"], profile=spec["profile"], selector=spec["selector"], command=command,
                  sources=fingerprints, environment=info)
    save("config.json", config)
    save("manifest.json", manifest)
    record("snapshot", operation=operation, command=command, sources=fingerprints,
           archive=spec["archive"], environment=info)

    def event(kind, **row):
        if kind == "run":
            row["archive"] = spec["archive"]
        if kind == "exit":
            try:
                with tarfile.open(payload, "a") as bundle:
                    for name in sorted(row["artifacts"]):
                        if not name.startswith(work + "/") or ".." in Path(name).parts:
                            raise ValueError("Output outside working tree.")
                        # The supervisor has rejected links and special files.
                        bundle.add(root / name, arcname=name, recursive=False)
                rc = row["returncode"]
                status = "succeeded" if not rc else "cancelled" if row["reason"] == "cancelled" else "failed"
                manifest.update(ended=now(), returncode=rc, status=status, reason=row["reason"],
                                outputs={"research_bundle": "artifacts/research_bundle.tar"},
                                sha256=checksum(payload))
                save("manifest.json", manifest)
                for path in (payload, metadata/"manifest.json", metadata/"config.json"):
                    row["artifacts"][path.relative_to(root).as_posix()] = checksum(path)
                print("ARCHIVED", spec["archive"], flush=True)
            except Exception:
                record("exit", **dict(row, returncode=1, reason="archive finalization failed"))
                raise
        record(kind, **row)

    return supervise(root, stream, event, operation, command, spec, env)


def recover(root, name, stream, target, destination=None):
    """Verify against the protected receipt and optionally materialize a new isolated copy."""
    archive = target(root, name)
    if not name.startswith("experiment/") or not archive.is_dir():
        raise ValueError("Expected a managed research archive.")
    payload = name + "/artifacts/research_bundle.tar"
    stream.seek(0)
    receipt = next((r["artifacts"] for r in map(json.loads, stream)
                    if r["event"] == "exit" and payload in r.get("artifacts", {})), None)
    if not receipt:
        raise ValueError("No trusted exit receipt for this archive.")
    for path in (payload, name+"/metadata/config.json", name+"/metadata/manifest.json"):
        if checksum(target(root, path)) != receipt[path]:
            raise ValueError("Archive differs from the recorded receipt.")
    config = json.loads((archive/"metadata/config.json").read_text())
    manifest = json.loads((archive/"metadata/manifest.json").read_text())
    if manifest["sha256"] != receipt[payload]:
        raise ValueError("Manifest and bundle disagree.")
    additions = {}
    stream.seek(0)
    for row in map(json.loads, stream):
        if row["event"] == "appended":
            for file, expected_hash in row["artifacts"].items():
                if file.startswith(name + "/metadata/output_groups/"):
                    if checksum(target(root, file)) != expected_hash:
                        raise ValueError("Changed group receipt.")
                    additions[file] = expected_hash
    groups = product_index(archive, manifest)
    for label, members in groups.items():
        if name + "/metadata/output_groups/" + label + ".json" not in additions:
            raise ValueError("Unregistered group index.")
        additions.update({name+"/"+p: h for p, h in members.items()})
    expected = dict(config["sources"])
    expected.update({k:v for k,v in receipt.items() if k.startswith(manifest["working_copy"]+"/")})
    count = len(expected)
    with tarfile.open(root/payload) as bundle:
        for member in bundle:
            path = Path(member.name)
            if (not member.isfile() or path.is_absolute() or ".." in path.parts
                    or path.as_posix() != member.name or member.name not in expected
                    or hashlib.file_digest(bundle.extractfile(member), "sha256").hexdigest() != expected.pop(member.name)):
                raise ValueError("Unexpected archive member or content.")
        if expected:
            raise ValueError("Incomplete run bundle.")
        if destination:
            destination.mkdir(parents=True, exist_ok=False)
            for member in bundle.getmembers():
                out = destination / member.name
                out.parent.mkdir(parents=True, exist_ok=True)
                with out.open("xb") as fh:
                    shutil.copyfileobj(bundle.extractfile(member), fh)
                if checksum(out) != (config["sources"].get(member.name) or receipt[member.name]):
                    raise ValueError("Restored file checksum mismatch.")
    if destination:
        for file, expected_hash in additions.items():
            out = destination / file
            out.parent.mkdir(parents=True, exist_ok=True)
            with target(root, file).open("rb") as src, out.open("xb") as fh:
                shutil.copyfileobj(src, fh)
            if checksum(out) != expected_hash:
                raise ValueError("Restored group checksum mismatch.")
    return dict(archive=name, files=count+len(additions), groups=len(groups),
                status=manifest["status"], sha256=receipt[payload])


def product_path(name):
    """Only concrete, portable files within a run's results can be grouped."""
    return isinstance(name, str) and bool(re.fullmatch(
        r"(?:artifacts|reports)(?:/[A-Za-z0-9][A-Za-z0-9_.+-]*)+", name))


def product_index(directory, manifest, declared=None):
    """Validate inline and appended groups, including content and unique ownership."""
    groups = manifest.get("output_groups", {})
    if not isinstance(groups, dict):
        raise ValueError("output_groups must map group names to file/digest maps.")
    groups = groups.copy()
    folder = directory / "metadata/output_groups"
    if folder.resolve() != folder:
        raise ValueError("Linked group directory.")
    if folder.exists():
        for path in sorted(folder.iterdir()):
            if path.is_symlink() or not path.is_file() or path.suffix != ".json":
                raise ValueError("Expected regular group records.")
            entry = json.loads(path.read_text(encoding="utf-8"))
            if (not isinstance(entry, dict) or not manifest.get("run_id")
                    or entry.get("run_id") != manifest["run_id"] or entry.get("name") != path.stem
                    or path.stem in groups):
                raise ValueError(f"Foreign or duplicate group: {path.name}")
            groups[path.stem] = entry.get("members")
    if declared is not None:
        for members in groups.values():
            if isinstance(members, dict):
                declared.update(name for name in members if product_path(name))
    outputs = manifest.get("outputs", {})
    seen = {v for v in outputs.values() if isinstance(v, str)} if isinstance(outputs, dict) else set()
    for label, members in groups.items():
        if (not isinstance(label, str) or not re.fullmatch(LABEL, label) or label in outputs
                or not isinstance(members, dict) or not members):
            raise ValueError(f"Invalid or empty output group: {label}")
        for name, expected in members.items():
            if not product_path(name) or name in seen:
                raise ValueError(f"Invalid or duplicate group member: {name}")
            path = directory / name
            if (path.resolve() != path or not path.is_file() or path.stat().st_nlink != 1
                    or checksum(path) != expected):
                raise ValueError(f"Missing, shared or changed group member: {name}")
            seen.add(name)
    return groups


def plan_group(root, group, members, skills, target):
    """Freeze each requested existing product or explicit copy from a supervised work tree."""
    run, label = group
    if not {"maintain-env", "maintain-experiment"} <= set(skills):
        raise ValueError("Grouping requires maintain-env and maintain-experiment.")
    if not run.startswith("experiment/") or not re.fullmatch(LABEL, label) or not members:
        raise ValueError("Declare a run, descriptive group and individual members.")
    directory = target(root, run)
    candidates = [target(root, run+"/"+p) for p in ("metadata/manifest.json", "manifest.json")]
    available = [p for p in candidates if p.is_file()]
    if len(available) != 1:
        raise ValueError("Expected one existing manifest.")
    manifest = json.loads(available[0].read_text(encoding="utf-8"))
    if (not isinstance(manifest, dict) or not isinstance(manifest.get("run_id"), str)
            or not manifest["run_id"].strip() or manifest.get("status") not in
            {"succeeded", "failed", "cancelled", "interrupted", "stopped"}):
        raise ValueError("Only identified, finished runs accept additions.")
    groups = product_index(directory, manifest)
    outputs = manifest.get("outputs", {})
    if not isinstance(outputs, dict) or label in groups or label in outputs:
        raise ValueError("Invalid outputs or duplicate group name.")
    claimed = {p for files in groups.values() for p in files}
    claimed.update(p for p in outputs.values() if isinstance(p, str))
    index = f"{run}/metadata/output_groups/{label}.json"
    if target(root, index).exists():
        raise ValueError("Existing group.")
    hashes, copies = {}, {}
    for member in members:
        name, sep, source = member.partition("=")
        if not product_path(name) or name in claimed or name in hashes:
            raise ValueError(f"Unsafe or duplicate member: {name}")
        dest = target(root, run+"/"+name)
        if sep:
            if not source.startswith(WORK) or dest.exists():
                raise ValueError("Only new destinations and supervised working files are allowed.")
            copies[name] = source
        path = target(root, source) if sep else dest
        if not path.is_file():
            raise ValueError(f"Missing file: {member}")
        hashes[name] = checksum(path)
    return dict(run=run, run_id=manifest["run_id"], name=label, members=hashes, copies=copies,
                index=index, manifest_sha256=checksum(available[0]))


def append_group(root, plan, operation, stream, record, target):
    """Append one immutable sidecar and verify staged file receipts under the journal lock."""
    run = plan["run"]
    stream.seek(0)
    receipts = {}
    for row in map(json.loads, stream):
        if row["event"] == "exit":
            receipts.update(row.get("artifacts", {}))
    for name, source in plan["copies"].items():
        if receipts.get(source) != plan["members"][name]:
            raise ValueError("Missing or stale source receipt.")
    record("append", operation=operation, index=plan["index"], copies=plan["copies"])
    created = []
    try:
        for name, source in plan["copies"].items():
            out = target(root, run+"/"+name)
            out.parent.mkdir(parents=True, exist_ok=True)
            with out.open("xb") as fh:
                created.append(out)
                with target(root, source).open("rb") as src:
                    shutil.copyfileobj(src, fh)
            if checksum(out) != plan["members"][name]:
                raise ValueError("Copy changed.")
        path = target(root, plan["index"])
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as fh:
            created.append(path)
            json.dump(dict(plan, operation=operation, registered=now()), fh, indent=2)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        record("appended", operation=operation, artifacts={
            p.relative_to(root).as_posix(): checksum(p) for p in created})
    except Exception:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        raise


def array_summary(handle, suffix):
    """Inspect NumPy headers only. Object arrays are never deserialized."""
    import zipfile

    def header(f):
        prefix = f.read(8)
        if prefix[:6] != b"\x93NUMPY" or prefix[6:] not in (b"\x01\0", b"\x02\0", b"\x03\0"):
            raise ValueError("Invalid NPY header.")
        size = int.from_bytes(f.read(2 if prefix[6] == 1 else 4), "little")
        if not 0 < size <= 65536:
            raise ValueError("Invalid NPY header length.")
        try:
            info = ast.literal_eval(f.read(size).decode("utf8" if prefix[6] == 3 else "latin1"))
            return dict(shape=info["shape"], dtype=info["descr"])
        except (SyntaxError, RecursionError, KeyError) as exc:
            raise ValueError("Invalid NPY schema.") from exc

    if suffix == ".npy":
        return header(handle)
    arrays = {}
    try:
        with zipfile.ZipFile(handle) as z:
            for entry in z.infolist():
                if len(arrays) >= 512 or entry.filename in arrays or not entry.filename.endswith(".npy"):
                    raise ValueError("Expected up to 512 distinct NPY members.")
                with z.open(entry) as f:
                    arrays[entry.filename] = header(f)
    except (zipfile.BadZipFile, RuntimeError, EOFError) as exc:
        raise ValueError("Unreadable NPZ archive.") from exc
    return arrays


HDF_SCHEMA = """
import h5py, sys, io, json
result = {}
seen = set()
def visit(group, prefix, depth):
    if depth > 12 or group.id in seen:
        return
    seen.add(group.id)
    for key in group:
        if len(result) >= 512:
            return
        if not isinstance(group.get(key, getlink=True), h5py.HardLink):
            continue
        obj = group[key]
        name = prefix + key
        if isinstance(obj, h5py.Dataset):
            result[name] = dict(shape=obj.shape, dtype=str(obj.dtype))
        elif isinstance(obj, h5py.Group):
            result[name] = "group"
            visit(obj, name+"/", depth+1)
with h5py.File(io.BytesIO(sys.stdin.buffer.read()) if sys.argv[1]=="-" else sys.argv[1],"r") as h:
    visit(h, "", 0)
print(json.dumps(result))
"""


def describe(root, name, handle, restrict, file=None):
    suffix = Path(name).suffix.lower()
    size = handle.seek(0, 2)
    handle.seek(0)
    if suffix in (".json", ".csv", ".tsv", ".txt", ".log", ".md", ".yaml", ".yml", ".toml", ".py"):
        if size > 2**20:
            raise ValueError("Text member over 1 MiB. Use a registered analysis for large data.")
        return handle.read().decode("utf8")
    info = dict(path=name, bytes=size, sha256=hashlib.file_digest(handle, "sha256").hexdigest())
    handle.seek(0)
    if suffix in (".npy", ".npz"):
        info["arrays"] = array_summary(handle, suffix)
    if suffix in (".h5", ".h5ad", ".hdf5"):
        policy = root/".everresearch/research.json"
        if policy.is_symlink() or not policy.is_file():
            raise ValueError("HDF inspection requires a trusted research interpreter.")
        profiles = json.loads(policy.read_text())
        applicable = {p["python"] for p in profiles.values() if name in p["inputs"]}
        if not applicable:
            applicable = {p["python"] for p in profiles.values()}
        if len(applicable) != 1:
            raise ValueError("Ambiguous HDF interpreter. Use a registered analysis.")
        result = subprocess.run([applicable.pop(), "-IB", "-c", HDF_SCHEMA, str(file) if file else "-"],
                                input=b"" if file else handle.read(), capture_output=True,
                                cwd=root, timeout=25, preexec_fn=lambda: restrict(root, {"outputs":[]}),
                                env={"PATH":os.defpath,"OPENBLAS_NUM_THREADS":"1","HDF5_PLUGIN_PRELOAD":"::"})
        if result.returncode:
            raise ValueError("Cannot inspect HDF schema using the bound h5py runtime.")
        info["datasets"] = json.loads(result.stdout)
    return json.dumps(info, ensure_ascii=False)


def read_product(root, name, stream, target, restrict, skills):
    """Read historical products and verified bundle outputs without extracting them."""
    import io
    base, sep, member = name.partition("::")
    path = target(root, base)
    if not sep and path.is_file() and path.name != "research_bundle.tar":
        if path.suffix.lower() in (".h5", ".h5ad", ".hdf5") and "maintain-experiment" not in skills:
            raise ValueError("Register maintain-experiment for HDF inspection.")
        with path.open("rb") as f:
            return describe(root, base, f, restrict, path)
    if "maintain-experiment" not in skills:
        raise ValueError("Register maintain-experiment for archive reads.")
    if path.name == "research_bundle.tar" and path.parent.name == "artifacts":
        run = path.parent.parent
    elif sep and path.is_dir():
        run = path
    elif not sep and "/artifacts/" in base:
        prefix, member = base.rsplit("/artifacts/", 1)
        run = target(root, prefix)
    else:
        raise ValueError("Expected an existing product or RUN::relative_output.")
    key = run.relative_to(root).as_posix()
    bundle_path = target(root, key + "/artifacts/research_bundle.tar")
    if not bundle_path.exists() and sep and path.is_dir():
        parts = Path(key).parts
        if parts[0] != "experiment" and not (parts[:2] == ("assets", "history") and parts[3:4] == ("experiment",)):
            raise ValueError("Select an experiment execution.")
        manifest = json.loads(target(root, key + "/metadata/manifest.json").read_text())
        groups = product_index(run, manifest)
        outputs = {v for v in manifest.get("outputs", {}).values() if isinstance(v, str) and product_path(v)}
        for group in groups.values():
            outputs.update(group)
        if not member:
            return json.dumps(dict(outputs=sorted(outputs), checked_groups=sorted(groups)))
        if member not in outputs:
            raise ValueError("Unknown product. Read RUN:: to list declared outputs.")
        item = target(root, key + "/" + member)
        with item.open("rb") as f:
            return describe(root, key + "/" + member, f, restrict, item)
    recover(root, key, stream, target)
    work = json.loads((run/"metadata/manifest.json").read_text())["working_copy"] + "/"
    with tarfile.open(run/"artifacts/research_bundle.tar") as bundle:
        outputs = {m.name[len(work):]: m for m in bundle if m.name.startswith(work)}
        if not member:
            return json.dumps(dict(verified=True, outputs=sorted(outputs)))
        if member not in outputs:
            raise ValueError("Unknown output. Read RUN:: to list verified outputs.")
        item = outputs[member]
        if item.size > 128 * 1024**2:
            raise ValueError("Member over 128 MiB. Use verified restore for large results.")
        return describe(root, member, io.BytesIO(bundle.extractfile(item).read()), restrict)
