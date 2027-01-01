"""Filter Codex tool calls for a single trusted, managed project.

A host administrator installs the generated config in an isolated agent profile.
Use the exact absolute launcher and literal arguments only. No shell expansion,
redirection, raw patching, arbitrary job control or external tool delegation.
"""

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys


def prefix(project):
    return shlex.join([sys.executable, "-IS", str(project / ".everresearch/maintain.py")])


def decide(project, event):
    """Accept only the pinned launcher. Its own authorization runs again at use."""
    if event.get("hook_event_name") != "PreToolUse" or event.get("tool_name") != "Bash":
        return False
    command = event["tool_input"]["command"]
    start = prefix(project) + " "
    if not isinstance(command, str) or not command.startswith(start) or "\0" in command:
        return False
    tail = command[len(start):]
    # No double quotes, unquoted control characters, globbing, shell operators
    # or extra interpreter flags. Quoted words support spaces and line breaks.
    return re.fullmatch(
        r"(?:instructions|status|guide|begin|read|write|run|progress|stop|verify|restore|append|migrate|finish)"
        r"(?: (?:[a-zA-Z0-9_./:+,=-]+|'[^']*'))*", tail
    ) is not None


def config(project):
    hook = shlex.join([sys.executable, "-IS", str(Path(__file__).resolve()), str(project)])
    return {"hooks": {name: [{"hooks": [{"type": "command", "command": hook}]}]
                      for name in ("SessionStart", "PreToolUse")}}


ACTIONS = {"instructions", "status", "guide", "begin", "read", "write", "run", "progress", "stop", "verify", "restore", "append", "migrate", "finish"}


def reject(project, tool):
    """Keep denials without copying command bodies or patch contents into logs."""
    import runpy

    module = runpy.run_path(str(Path(__file__).with_name("standalone") / "operations.py"))
    with module["journal"](project / ".everresearch") as (_, record):
        record("denied", operation=None, action="tool", tool=tool)


def request(project, argv):
    """Accept just one launcher argv from a host that gives the agent no direct tools."""
    if (not isinstance(argv, list) or not argv or not all(isinstance(a, str) for a in argv)
            or argv[0] not in ACTIONS):
        reject(project, "invalid request")
        return 2
    directory = project / ".everresearch"
    if directory.is_symlink() or any((directory / f).is_symlink()
                                     for f in ("maintain.py", "operations.py", "migration.py", "research.py", "research.json")):
        raise ValueError("Expected trusted regular maintenance files.")
    return subprocess.run(
        [sys.executable, "-IS", str(directory / "maintain.py"), *argv],
        cwd=project, stdin=subprocess.DEVNULL,
    ).returncode


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--request", action="store_true",
                       help="Accept a single JSON argument array on stdin, with no shell access")
    modes.add_argument("--config", action="store_true", help="Print hooks.json for a dedicated host profile")
    args = parser.parse_args(argv)
    project = args.project.resolve()
    if args.request:
        try:
            return request(project, json.load(sys.stdin))
        except (OSError, ImportError, ValueError, TypeError) as exc:
            print(f"Request denied: {exc}", file=sys.stderr)
            return 2
    if args.config:
        if not (project / ".everresearch/operations.py").is_file():
            parser.error("Refresh the managed project with setup-maintenance before enabling the guard.")
        print(json.dumps(config(project), indent=2))
        return 0
    message = (f"Before any inspection, including a directory listing, use only {prefix(project)} followed by a launcher action. "
               "Read instructions, status and guide, then begin. Use literal single-quoted arguments.")
    try:
        event = json.load(sys.stdin)
        if event.get("hook_event_name") == "SessionStart":
            print(message)
            return 0
        if decide(project, event):
            print("{}")
            return 0
        reason = "Direct tool access blocked. " + message
        reject(project, event.get("tool_name"))
    except (OSError, ImportError, ValueError, KeyError, TypeError, AttributeError):
        reason = "Cannot validate tool request. " + message
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason,
    }}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
