"""Check the basic structure of an offline project using the standard library.

The Git path selection is also used by the central structural checker.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib


PROJECT = Path(__file__).absolute().parents[2]
REQUIRED = {"base", "datasets", "models", "tasks", "conf", "doc"}
RETIRED_ARCHIVES = ("history_experiment", "project_history")
OPTIONAL = {"experiment", "tests", "scripts", "assets", "tmp", "third_party"}
ROOT_FILES = {
    "README.md", "AGENTS.md", "LICENSE", "LICENSE.txt", "LICENSE.md",
    "NOTICE.md", "NOTICE.txt", "CITATION.cff", "CHANGELOG.md", "CONTRIBUTING.md",
    "pyproject.toml", "setup.py", "setup.cfg", "main.py", "Makefile", "CMakeLists.txt",
    "Cargo.toml", "package.json", "uv.lock", "poetry.lock", "pytest.ini",
}
CONFIG_SUFFIXES = {".yaml", ".yml", ".toml", ".json"}


def project_paths(root):
    """Select tracked files, eligible new files, and their parent directories."""
    if not (root / ".git").exists() or shutil.which("git") is None:
        return None
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard",
         "--exclude=__pycache__", "--exclude=*.py[co]", "--exclude=*.egg-info"],
        cwd=root, capture_output=True, check=False,
    )
    if result.returncode:
        raise ValueError(f"Could not list Git project files: {os.fsdecode(result.stderr).strip()}")
    paths = set()
    for name in result.stdout.split(b"\0"):
        if name:
            path = root / os.fsdecode(name)
            if path.exists() or path.is_symlink():
                paths.add(path)
                paths.update(parent for parent in path.parents if parent.is_relative_to(root))
    return paths


def check_history(root, paths, report, inspect):
    """Apply the same checker to each historical project and report parent-relative paths."""
    assets = root / "assets"
    if assets.is_symlink() or not assets.is_dir():
        return report

    def fail(path, message):
        issue = {"path": path.relative_to(root).as_posix(), "rule": "history_project"}
        if "project" in report:
            issue["expected"] = message
        report["violations"].append(issue)

    for name in RETIRED_ARCHIVES:
        old = assets / name
        if (paths is None or old in paths) and (old.exists() or old.is_symlink()):
            fail(old, "Consolidate historical material under assets/history/<project-name>/.")
    history = assets / "history"
    if history.is_symlink() or (history.exists() and not history.is_dir()):
        if paths is None or history in paths:
            fail(history, "Use a real directory for assets/history/.")
    elif history.is_dir():
        for child in sorted(history.iterdir()):
            if (paths is not None and child not in paths) or child.name.startswith(".") or child.name == "__pycache__":
                continue
            if child.name == "README.md" and child.is_file() and not child.is_symlink():
                continue
            if child.is_symlink() or not child.is_dir():
                fail(child, "Place a project directory or the README.md index here.")
                continue
            result = inspect(child)
            prefix = child.relative_to(root)
            for key in ("violations", "suggestions", "directory_reviews"):
                for item in result.get(key, []):
                    report[key].append({**item, "path": (prefix / item["path"]).as_posix()})
            if "checked" in report:
                report["checked"] += result["checked"]
    report["violations"].sort(key=lambda item: (item["path"], item["rule"]))
    report["passed"] = not report["violations"]
    return report


def check(root=PROJECT):
    problems = []
    paths = project_paths(root)

    def included(path):
        return paths is None or path in paths

    def fail(path, rule):
        problems.append({"path": path.relative_to(root).as_posix(), "rule": rule})

    for name in sorted(REQUIRED):
        path = root / name
        if path.is_symlink() or not path.is_dir():
            fail(path, "required_directory")

    for path in sorted(root.iterdir()):
        if not included(path) or path.name.startswith(".") or path.name == "__pycache__":
            continue
        if path.is_symlink():
            if path.name not in REQUIRED | OPTIONAL | ROOT_FILES:
                fail(path, "root_path")
        elif path.is_dir():
            if path.name not in REQUIRED | OPTIONAL:
                fail(path, "root_directory")
        elif (path.name not in ROOT_FILES
              and not (path.name.startswith("requirements") and path.suffix == ".txt")):
            fail(path, "root_file")

    conf = root / "conf"
    if not conf.is_symlink() and conf.is_dir():
        if not any(included(p) and p.stem == "config" and p.suffix in CONFIG_SUFFIXES
                   and not p.is_symlink() and p.is_file() for p in conf.iterdir()):
            fail(conf, "configuration_entry")

    doc = root / "doc"
    if not doc.is_symlink() and doc.is_dir():
        for name in ("README.md", "environment/README.md"):
            path = doc / name
            if path.parent.is_symlink() or path.is_symlink() or not path.is_file():
                fail(path, "required_documentation")

    for top in ("base", "tasks", "scripts", "tests"):
        tree = root / top
        if tree.is_symlink() or not tree.is_dir():
            continue
        pending = [tree]
        while pending:
            directory = pending.pop()
            files = 0
            with os.scandir(directory) as entries:
                for entry in entries:
                    if not included(Path(entry.path)) or entry.name.startswith(".") or entry.name == "__pycache__":
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        pending.append(Path(entry.path))
                    else:
                        files += 1
            if files > 15:
                fail(directory, "direct_file_count")

    report = {"mode": "offline", "passed": not problems, "violations": problems}
    return check_history(root, paths, report, check)


def main():
    try:
        path = Path(__file__).absolute().parents[1] / "mode.toml"
        if path.parent.is_symlink() or path.is_symlink():
            raise ValueError("Expected a regular maintenance mode file inside the project.")
        mode = tomllib.loads(path.read_text(encoding="utf-8"))
        if mode != {"enabled": False} or type(mode.get("enabled")) is not bool:
            raise ValueError(f"Set enabled = false in {path} to run the offline checker.")
        result = check()
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
