"""Register and enforce project operations for the local maintenance launcher.

Used by managed agents after mode resolution. The trusted host must mediate
other tools and protect this launcher, its policy and its journal.
"""

import argparse
import fcntl
import signal
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import secrets
import runpy
import tarfile
import shlex
import stat
import subprocess
import sys
import tempfile
import time


OWNERS = {
    "base": "maintain-base", "main.py": "maintain-base",
    "datasets": "maintain-dataset", "models": "maintain-model",
    "tasks": "maintain-task", "conf": "maintain-conf",
    "README.md": "maintain-optional", "doc": "maintain-optional",
    "tests": "maintain-optional", "scripts": "maintain-optional",
    "assets": "maintain-optional", "tmp": "maintain-tmp",
}
READABLE = set(OWNERS) | {
    "experiment", "third_party", "requirements.txt", "pyproject.toml",
    "AGENTS.md", "pytest.ini", "LICENSE", "knowledge.md",
}
DISCOVERY = (["python", "main.py", "--list-tasks"], ["python", "main.py", "--list-tasks", "--json"])
ACTIONS = ("begin", "read", "write", "run", "progress", "stop", "verify", "restore", "append", "migrate", "finish")


def parse():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = parser.add_subparsers(dest="action", required=True)
    begin = actions.add_parser("begin", allow_abbrev=False)
    begin.add_argument("skills", nargs="+")
    begin.add_argument("--purpose", required=True)
    begin.add_argument("--verify", required=True)
    begin.add_argument("--migration")
    begin.add_argument("--restore")
    begin.add_argument("--group", nargs=2, metavar=("RUN", "NAME"))
    begin.add_argument("--member", action="append", default=[])
    begin.add_argument("--write", action="append", default=[])
    begin.add_argument("--command", action="append", default=[])
    for name in ACTIONS[1:]:
        sub = actions.add_parser(name, allow_abbrev=False)
        sub.add_argument("operation")
        if name == "read":
            sub.add_argument("paths", nargs="+")
        if name == "write":
            sub.add_argument("path")
            sub.add_argument("--old")
            sub.add_argument("--text", required=True)
        if name == "run":
            sub.add_argument("command")
        if name == "verify":
            sub.add_argument("archive")
        if name == "finish":
            sub.add_argument("--result", required=True)
    return parser.parse_args()


def target(root, name, skills=None):
    path = Path(name)
    if (not path.parts or path.is_absolute() or path.as_posix() != name
            or any(p.startswith(".") or "\\" in p or not p.isprintable() for p in path.parts)):
        raise ValueError(f"Expected a plain project-relative path: {name}")
    top = path.parts[0]
    if top not in READABLE:
        raise ValueError(f"Unknown path {name}. Use tmp/<purpose>/<file> for temporary work.")
    current = root
    for part in path.parts:
        current /= part
        if current.is_symlink():
            raise ValueError(f"Symbolic link in {name}")
    if current.exists() and not (current.is_dir() or (current.is_file() and current.stat().st_nlink == 1)):
        raise ValueError(f"Expected a regular unshared file: {name}")
    if skills is None:
        return current
    policy = root / ".everresearch/research.json"
    protected = set()
    if policy.is_file():
        profiles = json.loads(policy.read_text(encoding="utf-8"))
        protected = {root / item for profile in profiles.values() for item in profile["inputs"]}
    if (name.startswith(("tmp/study_runs/", "tmp/restored_runs/")) or current in protected
            or (top == "assets" and policy.is_file())):
        raise ValueError("Protected research inputs, outputs or restored files.")
    owner = OWNERS.get(top)
    if not owner or owner not in skills:
        raise ValueError(f"Write outside registered skill: {name} (owner: {owner})")
    if current.is_dir() or (len(path.parts) == 1 and top not in {"main.py", "README.md"}):
        raise ValueError(f"Declare a file, not a directory: {name}")
    if top in {"README.md", "main.py"} and len(path.parts) != 1:
        raise ValueError(f"Invalid root file: {name}")
    patterns = json.loads((root / ".everresearch/write_paths.json").read_text(encoding="utf-8"))
    if top not in {"main.py", "README.md"} and not any(
            re.fullmatch(pattern, name) for pattern in patterns.get(top, [])):
        hint = (" Use the existing topic page or doc/experiment/<topic>.md for a research report."
                if top == "doc" else "")
        raise ValueError(f"Destination fails project layout rules: {name}.{hint}")
    if top == "tmp" and (len(path.parts) < 3 or not re.fullmatch(
            r"[a-z][a-z0-9]*(?:_[a-z0-9]+){1,2}", path.parts[1])):
        raise ValueError("Temporary files belong in tmp/<two_or_three_words>/<file>.")
    if top == "assets" and (len(path.parts) < 4 or path.parts[1] in {
            "history", "history_experiment", "project_history"}):
        raise ValueError("Use a named asset or register the historical project independently.")
    return current


def check_capacity(root, files):
    capacity = json.loads((root / ".everresearch/write_paths.json").read_text()).get("_capacity")
    if not capacity:
        return
    additions = {}
    for name in set(files):
        path = root / name
        if Path(name).parts[0] in capacity["roots"] and not path.exists():
            additions[path.parent] = additions.get(path.parent, 0) + 1
    for folder, count in additions.items():
        if folder.exists():
            count += sum(1 for item in folder.iterdir() if not item.name.startswith(".")
                         and (item.is_symlink() or not item.is_dir()))
        if count > capacity["limit"]:
            raise ValueError(f"Directory file limit {capacity['limit']} exceeded in {folder.relative_to(root)}.")


def research_api():
    path = Path(__file__).with_name("research.py")
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing trusted research module.")
    return runpy.run_path(str(path))


def digest(path):
    if not path.exists():
        return None
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


@contextmanager
def journal(directory):
    """Serialize decisions and persist each intent before performing the action."""
    import fcntl

    if directory.is_symlink():
        raise ValueError("Invalid maintenance directory.")
    fd = os.open(directory / "operations.jsonl",
                 os.O_APPEND | os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    with os.fdopen(fd, "a+", encoding="utf-8") as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode) or os.fstat(fd).st_nlink != 1:
            raise ValueError("Invalid operation journal.")
        fcntl.flock(fd, fcntl.LOCK_EX)

        def record(event, **details):
            row = {"time": datetime.now(timezone.utc).isoformat(), "event": event, **details}
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(fd)
        yield stream, record


def resolve_rules(root, context, skills):
    guide, skill_root, mode = context()
    guide_text = guide.read_text(encoding="utf-8")
    texts = {}
    for skill in skills:
        if not re.fullmatch(r"(?:maintain-[a-z]+|extract-structure)", skill) or f"`{skill}`" not in guide_text:
            raise ValueError(f"Skill not in the current maintenance guide: {skill}")
        source = skill_root / skill / "SKILL.md"
        if mode == "offline" and not source.exists():
            texts[skill] = guide_text
        else:
            if not source.is_file() or not source.resolve().is_relative_to(skill_root.resolve()):
                raise ValueError(f"Missing skill: {skill}")
            texts[skill] = source.read_text(encoding="utf-8")
        if not texts[skill].strip():
            raise ValueError(f"Empty skill: {skill}")
    policies = [root / ".everresearch" / name for name in ("commands.json", "write_paths.json", "research.json", "research.py", "migration.py")]
    if any(p.is_symlink() for p in policies) or not policies[1].is_file():
        raise ValueError("Invalid or missing project policy. Refresh setup-maintenance.")
    identity = [str(root), mode, str(guide), guide_text, texts, *map(digest, policies),
                digest(root / "AGENTS.md"), digest(root / ".everresearch/mode.toml")]
    if mode == "online":
        identity.append(digest(root / ".everresearch/online/connection.json"))
    return sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest(), texts


def command_spec(root, command, skills):
    """Resolve an exact argument vector, never a shell fragment or agent-supplied executable."""
    args = shlex.split(command)
    if not args:
        raise ValueError("Command cannot be empty.")
    if args[0].startswith("OUTPUT="):
        return research_api()["command_spec"](root, args, skills, target)
    if args in DISCOVERY and "maintain-base" in skills:
        target(root, "main.py")
        if not (root / "main.py").is_file():
            raise ValueError("No main.py task entry in this project.")
        return {"argv": [sys.executable, "-B", "-E", "-s", *args[1:]], "outputs": []}
    policy = root / ".everresearch/commands.json"
    if policy.is_file() and not policy.is_symlink():
        for spec in json.loads(policy.read_text(encoding="utf-8")):
            if args == spec["argv"] and spec["skill"] in skills and Path(args[0]).is_absolute():
                outputs = spec.get("outputs", [])
                for name in outputs:
                    directory = target(root, name)
                    if (len(Path(name).parts) < 2 or Path(name).parts[0] not in {"experiment", "tmp"}
                            or not directory.is_dir()):
                        raise ValueError("Command outputs require an existing dedicated experiment or temporary directory.")
                if "timeout" not in spec:
                    return {"argv": args, "outputs": outputs}
                limit = spec["timeout"]
                if type(limit) is not int or not 1 <= limit <= 86400 or not outputs:
                    raise ValueError("Managed jobs require a 1..86400 second budget and dedicated outputs.")
                if not {"maintain-env", "maintain-experiment"} <= set(skills):
                    raise ValueError("Register maintain-env and maintain-experiment for computation.")
                gpu = spec.get("gpu", "")
                if not isinstance(gpu, str) or not re.fullmatch(r"(?:GPU-[A-Fa-f0-9-]{36})?", gpu):
                    raise ValueError("Invalid device allocation.")
                return {"argv": args, "outputs": outputs, "timeout": limit, "gpu": gpu}
    raise ValueError("Unapproved command. Task listing requires maintain-base. Other commands need an exact trusted policy entry.")


def restrict_writes(root, spec):
    """Apply Linux Landlock to command descendants before exec. Fail closed without ABI 3."""
    import ctypes
    import platform

    if sys.platform != "linux" or platform.machine() not in {"x86_64", "aarch64"}:
        raise OSError("Read-only command execution requires Linux Landlock.")
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.syscall(444, 0, 0, 1) < 3:
        raise OSError("Landlock ABI 3 or newer is required.")
    # WRITE_FILE, REMOVE_*, MAKE_*, REFER and TRUNCATE. Default deny.
    access = ctypes.c_uint64((1 << 1) | sum(1 << bit for bit in range(4, 15)))
    fd = libc.syscall(444, ctypes.byref(access), ctypes.sizeof(access), 0)
    if fd < 0:
        raise OSError("Cannot create Landlock ruleset.")
    try:
        class PathRule(ctypes.Structure):
            _pack_ = 1
            _fields_ = [("access", ctypes.c_uint64), ("parent", ctypes.c_int32)]

        for name in spec["outputs"]:
            parent = os.open(root / name, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                rule = PathRule(access.value, parent)
                if libc.syscall(445, fd, 1, ctypes.byref(rule), 0):
                    raise OSError("Cannot restrict command output directory.")
            finally:
                os.close(parent)
        if "timeout" in spec:
            # Only explicitly allocated device nodes and the null sink, never /dev as a tree.
            devices = ["/dev/null"]
            if spec["gpu"]:
                nodes = []
                for info in Path("/proc/driver/nvidia/gpus").glob("*/information"):
                    props = dict(line.split(":", 1) for line in info.read_text().splitlines() if ":" in line)
                    if props.get("GPU UUID", "").strip() == spec["gpu"]:
                        nodes.append("/dev/nvidia" + str(int(props["Device Minor"])))
                if len(nodes) != 1:
                    raise ValueError("Missing allocated GPU.")
                devices += ["/dev/nvidiactl", "/dev/nvidia-uvm", *nodes]
            for name in devices:
                device = os.open(name, os.O_PATH | os.O_NOFOLLOW)
                try:
                    if not stat.S_ISCHR(os.fstat(device).st_mode):
                        raise OSError("Expected character device")
                    rule = PathRule(1 << 1, device)
                    if libc.syscall(445, fd, 1, ctypes.byref(rule), 0):
                        raise OSError("Cannot grant device")
                finally:
                    os.close(device)
        if libc.prctl(38, 1, 0, 0, 0) or libc.syscall(446, fd, 0):
            raise OSError("Cannot enforce command write restrictions.")
    finally:
        os.close(fd)


def replace_file(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
            if path.exists():
                os.fchmod(fd, stat.S_IMODE(path.stat().st_mode) & 0o777)
            stream.flush()
            os.fsync(fd)
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def actor():
    """Bind use to the agent identity provided by the trusted host, when available."""
    key = (os.environ.get("EVERRESEARCH_ACTOR") or os.environ.get("CODEX_THREAD_ID")
           or os.environ.get("CODEX_SESSION_ID") or f"uid:{os.getuid()}")
    return sha256(key.encode()).hexdigest()


def check_grant(skills, files, commands, restore=None, group=None, members=()):
    """A host may further narrow per-request authority outside the agent's control."""
    raw = os.environ.get("EVERRESEARCH_GRANT")
    if raw is None:
        return
    grant = json.loads(raw)
    if not isinstance(grant, dict):
        raise ValueError("Invalid host grant.")
    for field, requested in (("skills", skills), ("files", files), ("commands", commands),
                             ("restores", [restore] if restore else []),
                             ("groups", ["/".join(group)] if group else []),
                             ("members", [group[0]+"/"+m for m in members] if group else [])):
        allowed = grant.get(field, [])
        if not isinstance(allowed, list) or not set(requested).issubset(allowed):
            raise ValueError(f"Operation exceeds the host grant for {field}.")


def migration_module(raw):
    path = Path(__file__).with_name("migration.py")
    if not path.is_file() or path.is_symlink():
        raise ValueError("Missing trusted migration module.")
    grant = os.environ.get("EVERRESEARCH_GRANT")
    if grant is not None and sha256(raw.encode()).hexdigest() not in json.loads(grant).get("migrations", []):
        raise ValueError("Missing host migration grant.")
    return runpy.run_path(str(path))


def execute(root, context, args, stream, record, operation):
    if args.action == "begin":
        if not args.purpose.strip() or not args.verify.strip():
            raise ValueError("Describe the purpose and verification.")
        rules, texts = resolve_rules(root, context, args.skills)
        check_grant(args.skills, args.write, args.command, args.restore, args.group, args.member)
        before = None
        if args.migration is not None:
            before = migration_module(args.migration)["prepare"](root, args.migration, args.skills)["previous"]
        if bool(args.group) != bool(args.member):
            raise ValueError("Use --group RUN NAME and --member PATH together.")
        addition = None
        if args.group:
            addition = research_api()["plan_group"](root, args.group, args.member, args.skills, target)
        if args.restore is not None:
            if not {"maintain-env", "maintain-experiment"} <= set(args.skills):
                raise ValueError("Register maintain-env and maintain-experiment for recovery.")
            if not args.restore.startswith("experiment/") or not target(root, args.restore).is_dir():
                raise ValueError("Declare a research archive directory.")
        files = {name: digest(target(root, name, args.skills)) for name in args.write}
        check_capacity(root, files)
        commands = {cmd: command_spec(root, cmd, args.skills) for cmd in args.command}
        record("begin", operation=operation, actor=actor(), project=str(root), purpose=args.purpose,
               skills=args.skills, rules=rules, files=files, commands=commands,
               migration=args.migration, previous=before, group=args.group, members=args.member, addition=addition,
               restore=args.restore, verify=args.verify, expires=time.time() + 3600)
        for name, text in texts.items():
            print(name, text, sep="\n")
        if {"maintain-env", "maintain-experiment"} <= set(args.skills):
            policy = root / ".everresearch/research.json"
            if policy.is_file():
                print("Research profiles:", policy.read_text(encoding="utf-8"))
        for cmd, spec in commands.items():
            if "research" in spec:
                print("Selected research profile:", spec["profile"], spec["argv"][0], spec["archive"])
        if args.restore:
            print(f"Restore destination: tmp/restored_runs/{operation}")
        print(f"Operation: {operation}")
        return 0

    if not re.fullmatch("[0-9a-f]{32}", operation):
        raise ValueError("Invalid operation ID.")
    stream.seek(0)
    rows = [item for item in map(json.loads, stream) if item["operation"] == operation]
    if not rows or rows[0]["event"] != "begin" or any(i["event"] == "finish" for i in rows):
        raise ValueError("No open operation. Register with begin.")
    plan = rows[0]
    if plan["project"] != str(root) or (
            plan["expires"] < time.time() and args.action not in ("progress", "stop", "finish")):
        raise ValueError("Expired or foreign operation.")
    if plan["actor"] != actor():
        raise ValueError("Operation belongs to another agent.")
    skills = plan["skills"]
    check_grant(skills, plan["files"], plan["commands"], plan.get("restore"),
                plan.get("group"), plan.get("members", []))
    running = None
    for row in rows:
        if row["event"] == "started":
            running = row
        elif row["event"] == "exit":
            running = None
    if args.action in ("progress", "stop"):
        if args.action == "stop":
            if not running:
                raise ValueError("No running job.")
            record("cancel", operation=operation, pid=running["pid"])
        print(json.dumps(running or rows[-1]))
        return 0
    if running and args.action != "read":
        raise ValueError("Wait for the active run to exit.")
    if plan["rules"] != resolve_rules(root, context, skills)[0]:
        raise ValueError("Maintenance mode, guide, skill or command policy changed. Register again.")
    if args.action == "finish":
        if not args.result.strip():
            raise ValueError("Record the verification result.")
        record("finish", operation=operation, result=args.result)
        return 0
    if args.action == "migrate":
        raw = plan.get("migration")
        if not raw or any(r["event"] == "migrated" for r in rows):
            raise ValueError("Register a fresh migration.")
        stream.seek(0)
        running_jobs = set()
        for entry in map(json.loads, stream):
            if entry["event"] == "started":
                running_jobs.add(entry["operation"])
            if entry["event"] == "exit":
                running_jobs.discard(entry["operation"])
        if running_jobs:
            raise ValueError("Wait for supervised jobs to finish before migration.")
        module = migration_module(raw)
        change = module["prepare"](root, raw, skills)
        if change["previous"] != plan["previous"]:
            raise ValueError("Migration inputs changed.")
        print("Verified files:", module["apply"](root, change, operation, record))
        return 0
    if args.action == "append":
        if not plan.get("group") or any(r["event"] == "appended" for r in rows):
            raise ValueError("Declare a new group before append.")
        api = research_api()
        addition = api["plan_group"](root, plan["group"], plan["members"], skills, target)
        if addition != plan["addition"]:
            raise ValueError("Manifest or group changed after registration.")
        api["append_group"](root, addition, operation, stream, record, target)
        print(json.dumps(addition))
        return 0
    if args.action in ("verify", "restore"):
        if not {"maintain-env", "maintain-experiment"} <= set(skills):
            raise ValueError("Register maintain-env and maintain-experiment for archive checks.")
        restoring = args.action == "restore"
        archive = plan.get("restore") if restoring else args.archive
        if not archive:
            raise ValueError("Register --restore ARCHIVE before recovery.")
        destination = target(root, f"tmp/restored_runs/{operation}") if restoring else None
        if destination and destination.exists():
            raise ValueError("Restore already used.")
        record(args.action, operation=operation, archive=archive, destination=str(destination or ""))
        info = research_api()["recover"](root, archive, stream, target, destination)
        if restoring:
            info["artifacts"] = {p.relative_to(root).as_posix(): digest(p)
                                 for p in destination.rglob("*") if p.is_file()}
        record("restored" if restoring else "verified", operation=operation, **info)
        print(json.dumps(info))
        return 0
    if args.action == "read":
        record("read", operation=operation, paths=args.paths)
        for name in args.paths:
            print("---", name)
            path = target(root, name.partition("::")[0])
            if path.is_dir() and "::" not in name:
                print("\n".join(sorted(p.name for p in path.iterdir() if not p.name.startswith("."))))
            elif ("::" in name or not path.exists() or path.name == "research_bundle.tar"
                  or path.suffix.lower() in (".npy", ".npz", ".h5", ".h5ad", ".hdf5", ".ckpt", ".pt", ".pth", ".pdf", ".png")):
                print(research_api()["read_product"](root, name, stream, target, restrict_writes, skills))
            else:
                print(path.read_text(encoding="utf-8"))
        return 0
    if args.action == "write":
        path = target(root, args.path, skills)
        check_capacity(root, [args.path])
        if args.path not in plan["files"] or digest(path) != plan["files"][args.path]:
            raise ValueError("Undeclared or changed file. Register the current version first.")
        if any(i.get("path") == args.path and i["event"] == "write" for i in rows):
            raise ValueError("Write already used. Register again.")
        text = args.text
        if path.exists():
            if args.old is None or not any(args.path in r.get("paths", []) and r["event"] == "read" for r in rows):
                raise ValueError("Read the existing file in this operation and supply --old.")
            original = path.read_bytes().decode("utf-8")
            if original.count(args.old) != 1:
                raise ValueError("--old must match exactly once.")
            text = original.replace(args.old, text, 1)
        elif args.old is not None:
            raise ValueError("Cannot replace text in a missing file.")
        if path.exists():
            backup = root / ".everresearch" / "backups"
            backup.mkdir(mode=0o700, exist_ok=True)
            if backup.is_symlink():
                raise ValueError("Unsafe recovery directory.")
            previous = plan["files"][args.path]
            blob = backup / previous
            if not blob.exists():
                with blob.open("xb") as output:
                    output.write(original.encode())
                    output.flush()
                    os.fsync(output.fileno())
            if blob.is_symlink() or digest(blob) != previous or digest(path) != previous:
                raise ValueError("Unverified recovery copy or changed source.")
            record("backup", operation=operation, path=args.path, sha256=previous)
            print("Recovery copy:", previous)
        record("write", operation=operation, path=args.path, sha256=sha256(text.encode()).hexdigest())
        replace_file(path, text)
        record("written", operation=operation, path=args.path, sha256=digest(path))
        return 0
    cmd = args.command
    if cmd not in plan["commands"] or command_spec(root, cmd, skills) != plan["commands"][cmd]:
        raise ValueError("Undeclared command.")
    if any(i["event"] == "run" and i["command"] == cmd for i in rows):
        raise ValueError("Command already used. Register again.")
    spec = plan["commands"][cmd]
    # Commands must not inherit host tokens or the raw agent session environment.
    environment = {key: os.environ[key] for key in (
        "LANG", "LC_ALL", "TZ", "CUDA_VISIBLE_DEVICES", "OMP_NUM_THREADS"
    ) if key in os.environ}
    environment["PATH"] = os.defpath
    if "timeout" not in spec:
        record("run", operation=operation, command=cmd)
        result = subprocess.run(spec["argv"], cwd=root, env=environment, stdin=subprocess.DEVNULL,
                                preexec_fn=lambda: restrict_writes(root, spec), timeout=120)
        record("exit", operation=operation, returncode=result.returncode)
        return result.returncode
    if "research" in spec:
        return research_api()["run"](root, stream, record, operation, cmd, spec, environment,
                                     target, managed_job, restrict_writes)
    return managed_job(root, stream, record, operation, cmd, spec, environment)


def managed_job(root, stream, record, operation, cmd, spec, env):
    """Keep the supervisor in the foreground and permit scoped progress and cancellation."""
    folders = [root / name for name in spec["outputs"]]
    if any(any(folder.iterdir()) for folder in folders):
        raise ValueError("Choose fresh output directories. Preserve earlier attempts.")
    for folder in folders:
        (folder / "runtime").mkdir(mode=0o700)
    scratch = str(folders[0] / "runtime")
    env.update(HOME=scratch, TMPDIR=scratch, XDG_CACHE_HOME=scratch, MPLCONFIGDIR=scratch,
               PYTHONDONTWRITEBYTECODE="1", PYTHONUNBUFFERED="1", CUDA_VISIBLE_DEVICES=spec["gpu"],
               OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    record("run", operation=operation, command=cmd, outputs=spec["outputs"])
    status, reason, proc = 1, "launch error", None
    try:
        proc = subprocess.Popen(spec["argv"], cwd=root, env=env, stdin=subprocess.DEVNULL,
                                start_new_session=True, preexec_fn=lambda: restrict_writes(root, spec))
        record("started", operation=operation, pid=proc.pid, budget=spec["timeout"],
               executable=spec["argv"][0], device=spec["gpu"], outputs=spec["outputs"])
        deadline = time.monotonic() + spec["timeout"]
        stream.seek(0, 2)
        while True:
            fcntl.flock(stream, fcntl.LOCK_UN)
            try:
                try:
                    status = proc.wait(timeout=0.5)
                    reason = "exit"
                    break
                except subprocess.TimeoutExpired:
                    pass
            finally:
                fcntl.flock(stream, fcntl.LOCK_EX)
            cancel = any(r["event"] == "cancel" and r["operation"] == operation
                         and r["pid"] == proc.pid for r in map(json.loads, stream))
            if cancel or time.monotonic() >= deadline:
                status, reason = (130, "cancelled") if cancel else (124, "timeout")
                break
    finally:
        if proc:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
        outputs = {}
        for folder in folders:
            for path in folder.rglob("*"):
                if path.is_symlink() or not (path.is_file() and path.stat().st_nlink == 1 or path.is_dir()):
                    status, reason = 1, "unsafe output"
                elif path.is_file():
                    outputs[str(path.relative_to(root))] = digest(path)
        record("exit", operation=operation, returncode=status, reason=reason, artifacts=outputs)
    return status


def main(root, context):
    if sys.platform != "linux":
        raise ValueError("Managed operations require a Linux host.")
    args = parse()
    operation = getattr(args, "operation", None) or secrets.token_hex(16)
    with journal(root / ".everresearch") as (stream, record):
        try:
            return execute(root, context, args, stream, record, operation)
        except (OSError, ValueError, KeyError, TypeError, tarfile.TarError, subprocess.SubprocessError) as exc:
            record("denied", operation=operation, actor=actor(), action=args.action, reason=str(exc),
                   path=getattr(args, "path", None), skills=getattr(args, "skills", None))
            print(f"Operation denied: {exc}", file=sys.stderr)
            return 2
