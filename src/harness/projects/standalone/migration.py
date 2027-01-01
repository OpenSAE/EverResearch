"""Register reversible relocation of result files and provenance repairs.

Only maintenance operations with project, experiment and asset owners may use
this module. Validate a concrete plan twice under the operation journal lock.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checked(root, name):
    path = Path(name)
    if (path.is_absolute() or not path.parts or path.as_posix() != name or
            any((p.startswith(".") and p not in {".prepare.lock", ".hydra"})
                or not p.isprintable() or "\\" in p for p in path.parts)):
        raise ValueError(f"Unsafe migration path: {name}")
    parts = path.parts
    if parts[:2] == ("assets", "history"):
        parts = parts[3:]
        if not parts or parts[0] not in ("experiment", "README.md", "doc"):
            raise ValueError("Only historical experiments and their documentation are supported.")
    if not ((parts[0] == "experiment" and len(parts) > 2)
            or (parts[0] == "assets" and len(parts) > 1 and parts[1] not in
                {"data", "model_weights", "history", "history_experiment", "project_history"})
            or (parts[0] == "doc" and path.suffix == ".md")
            or parts in (("knowledge.md",), ("README.md",))):
        raise ValueError(f"Outside migration scope: {name}")
    actual = root
    for part in path.parts:
        actual /= part
        if actual.is_symlink():
            raise ValueError(f"Linked path: {name}")
    if actual.exists() and not (actual.is_dir() or (actual.is_file() and actual.stat().st_nlink == 1)):
        raise ValueError(f"Unshared regular file required: {name}")
    return actual


def prepare(root, raw, skills):
    if not {"maintain-project", "maintain-experiment", "maintain-optional"} <= set(skills):
        raise ValueError("Register project, experiment and optional owners.")
    request = json.loads(raw)
    if not isinstance(request, dict) or set(request) - {"moves", "records"}:
        raise ValueError("Specify moves and records.")
    moves, records = request.get("moves", {}), request.get("records", {})
    if not isinstance(moves, dict) or not isinstance(records, dict) or not (moves or records):
        raise ValueError("Expected a nonempty migration.")
    policy = root / ".everresearch/research.json"
    profiles = json.loads(policy.read_text()) if policy.exists() else {}
    protected = {root / name for p in profiles.values() for name in p["inputs"]}
    previous = {}
    for name in [*moves, *records]:
        parts = Path(name).parts
        if "experiment" in parts:
            for parent in (root / name).parents:
                if parent == root:
                    break
                if (parent / "artifacts/research_bundle.tar").is_file():
                    raise ValueError("Protected supervised archive.")

    for old, new in moves.items():
        src, dest = checked(root, old), checked(root, new)
        archived_reader = (src.suffix == ".py" and src.name == dest.name
                           and old.startswith("experiment/") and new.startswith("assets/history/")
                           and "metadata" in src.parts and "metadata" in dest.parts
                           and "experiment" in dest.parts)
        if (not src.is_file() or dest.exists() or src in protected or dest in protected
                or (src.suffix.lower() in {".py", ".sh", ".exe", ".so"} and not archived_reader)
                or src.suffix != dest.suffix or src.name == "README.md" and dest.name != "README.md"):
            raise ValueError(f"Invalid move or destination collision: {old} -> {new}")
        previous[old] = sha(src)
    if len(set(moves.values())) != len(moves) or set(records) & (set(moves) | set(moves.values())):
        raise ValueError("Overlapping destinations.")
    for name, text in records.items():
        path = checked(root, name)
        if path in protected or not isinstance(text, str):
            raise ValueError("Invalid metadata.")
        if path.suffix == ".json" and "experiment" in path.parts and path.parent.name == "metadata":
            if path.name not in {"manifest.json", "config.json"} or not isinstance(json.loads(text), dict):
                raise ValueError("Expected a run configuration or manifest.")
        elif path.suffix != ".md":
            raise ValueError("Only run metadata and documentation can be repaired.")
        previous[name] = sha(path) if path.exists() else None
    return dict(previous=previous, moves=moves, records=records)


def apply(root, plan, operation, record):
    backups = root / ".everresearch/backups"
    if backups.is_symlink():
        raise ValueError("Invalid backup store.")
    backups.mkdir(mode=0o700, exist_ok=True)
    previous, moves = plan["previous"], plan["moves"]
    for old, digest in previous.items():
        if not digest:
            continue
        src = checked(root, old)
        blob = backups / digest
        if not blob.exists():
            with tempfile.NamedTemporaryFile(dir=backups) as tmp:
                with src.open("rb") as source:
                    shutil.copyfileobj(source, tmp)
                tmp.flush()
                os.fsync(tmp.fileno())
                os.link(tmp.name, blob)
        if blob.is_symlink() or sha(blob) != digest or sha(src) != digest:
            raise ValueError(f"Changed source or invalid backup: {old}")
    record("migration_backup", operation=operation, previous=previous)
    changed, relocated, removed = [], [], []
    try:
        for old, new in moves.items():
            dest = checked(root, new)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                raise ValueError(f"Collision: {new}")
            checked(root, old).rename(dest)
            relocated.append((old, new))
        for name, text in plan["records"].items():
            dest = checked(root, name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if (sha(dest) if dest.exists() else None) != previous[name]:
                raise ValueError(f"Changed metadata: {name}")
            with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
                tmp.write(text.encode())
                tmp.flush()
                os.fsync(tmp.fileno())
            pending = Path(tmp.name)
            try:
                if dest.exists():
                    shutil.copymode(dest, pending)
                pending.replace(dest)
            finally:
                pending.unlink(missing_ok=True)
            changed.append(name)
        expected = {new: previous[old] for old, new in moves.items()}
        expected.update({n:hashlib.sha256(t.encode()).hexdigest() for n,t in plan["records"].items()})
        for name, digest in expected.items():
            if sha(checked(root, name)) != digest:
                raise ValueError(f"Readback mismatch: {name}")
        for old in moves:
            parent = (root / old).parent
            while parent != root and parent.relative_to(root).parts[0] in {"assets", "experiment"}:
                if len(parent.relative_to(root).parts) < 2 or parent.name == "history":
                    break
                if not parent.is_dir() or any(parent.iterdir()):
                    break
                parent.rmdir()
                removed.append(parent)
                parent = parent.parent
        record("migrated", operation=operation, artifacts=expected, moves=moves)
        return len(expected)
    except Exception:
        for folder in reversed(removed):
            folder.mkdir(exist_ok=True)
        for name in reversed(changed):
            if previous[name]:
                shutil.copyfile(backups / previous[name], root / name)
            else:
                (root / name).unlink()
        for old, new in reversed(relocated):
            (root / new).rename(root / old)
        record("migration_reverted", operation=operation)
        raise
