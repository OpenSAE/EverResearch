"""Connect to central maintenance guidelines and distribution of project resources and structural results operations.

For defined selection of workspaces and projects rh projects Command.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tomllib

import yaml

from harness.central import HarnessContext, ProjectError, identity, installed_resources, load_harness
from harness.core.experiment import check_experiment
from harness.core.layout import RULES, check_layout
from harness.core.project import CODE_ROOTS, FILE_LIMIT
from harness.projects.standalone.research import validate_profiles
from harness.core.check import check_precheck
from harness.core.project import check_project

from . import onboarding
from harness.core.workspace import save, save_bytes, update_lock
from . import maintenance, resources, structure
from .setup_backup import BACKUP_IGNORE, BACKUP_LOCK_IGNORE, remove_legacy_backup_lock, save_initial_backup
from .standalone.maintain import BOUND_RUNTIME, online_command, online_guide as check_online_guide, require_file

START = "<!-- everresearch:projects -->"
END = "<!-- /everresearch:projects -->"
MODE_START = "<!-- everresearch:mode -->"
MODE_END = "<!-- /everresearch:mode -->"
SEARCH_START = "<!-- everresearch:search -->"
SEARCH_END = "<!-- /everresearch:search -->"
LEGACY_MARKER = re.compile(r"(?m)^<!-- (/?)researchharness:(projects|mode|search) -->(?=\r?$)")
SEARCH_GUIDANCE = '## Locate projects and files\n\nStart with known registrations and explicit paths when locating a project, command, or configuration. When you need a broader search, list the immediate directories first and pick specific paths. Limit routine recursive searches to active source material. Search local workspace output, historical snapshots, experiment results, or caches by explicitly naming the required files or directories and limiting the output.'
PROJECT_DIRECTORY = ".everresearch"
LEGACY_PROJECT_DIRECTORY = ".researchharness"
QUESTION_GUIDE = "maintain-skill/references/question-answering.md"
OFFLINE_QUESTION_GUIDE = "offline/question-answering.md"
LOCAL_SETUP_IGNORE = (
    "/.everresearch/migration.py", "/.everresearch/research.json", "/.everresearch/research.py",
    "/.everresearch/mode.toml", "/.everresearch/maintain.py", "/.everresearch/operations.py",
    "/.everresearch/operations.jsonl", "/.everresearch/commands.json", "/.everresearch/write_paths.json",
    "/.everresearch/offline/", "/.everresearch/online/",
)
LEGACY_PRODUCT_NAME = re.compile(r"(?<![\w./\\-])ResearchHarness(?![\w/\\-]|\.[\w])")
MAINTENANCE_SKILLS = {
    "maintain-env": "Select, verify, isolate or restore interpreters, dependencies, device and storage for computation",
    "maintain-project": (
        "Set up an unfamiliar project with EverResearch, check a whole project, "
        "or coordinate changes across several components"
    ),
    "maintain-base": (
        "Change a shared CLI command, launcher, component wiring, resource selection, or result I/O"
    ),
    "maintain-dataset": "Add, change, or remove a dataset, loader, preprocessing, labels, or splits",
    "maintain-model": "Add, change, or remove a model, variant, initialization, or checkpoint loading",
    "maintain-task": (
        "Add, change, or remove training, evaluation, inference, a metric, or an automatic precheck"
    ),
    "maintain-conf": "Add, remove, or change a reusable configuration option, default, or preset",
    "maintain-experiment": (
        "Run, resume, reproduce, or inspect an experiment using the available tasks and settings"
    ),
    "maintain-code": "Review, debug, or refactor code and trace the affected callers",
    "maintain-optional": (
        "Write a reusable helper or plot, deliver a project file for download, "
        "add a regression test, or update docs or assets"
    ),
    "maintain-tmp": "Try an idea once or create a disposable script, plot, or note",
    "maintain-github": (
        "Compare with GitHub, push, open a PR, publish a release or tag, or update a GitHub deployment"
    ),
    "maintain-huggingface": (
        "Get data or weights from Hugging Face, publish a Hub dataset, or check or update a Space"
    ),
    "maintain-knowledge": "Save a lesson, decision, or research idea from the conversation as a reusable note",
    "maintain-skill": (
        "Test EverResearch on supplied projects, log or analyze maintenance decisions, or run a skills exam"
    ),
    "extract-structure": "Explain the structure of a paper or codebase, or build a diagram or interactive map",
    "maintain-plugins": "Check, submit, or update an EverResearch listing in an agent marketplace",
}

PROJECT_ACTIONS = (
    ("Read and plan", "read", "Existing commands, configurations, and records"),
    ("Change a shared command", "base", "`base/` and existing entry points"),
    ("Change a dataset", "datasets", "`datasets/`"),
    ("Change a model", "models", "`models/`"),
    ("Change a task or precheck", "tasks", "`tasks/`"),
    ("Change a configuration", "conf", "`conf/`"),
    ("Run an experiment or read its results", "experiment", "Existing entry point and `experiment/`"),
    ("Add a test or standalone script", "tests-scripts", "`tests/`, `scripts/`, or the component it supports"),
    ("Deliver a project file for download", "deliver-project-files", "Existing project file or approved project output directory"),
    ("Create disposable work", "tmp", "`tmp/<purpose>/`"),
    ("Update the Python environment", "environment", "Project Python and `doc/environment/`"),
    ("Download and prepare data", "data", "Workspace `data/<dataset>/<version>/`"),
    ("Store reusable resources", "assets", "`assets/<type>/<resource>/` or the existing cache"),
    ("Maintain third-party code", "third-party", "`third_party/<upstream>/`"),
    ("Update documentation", "doc", "`doc/` and its navigation"),
)


def settings(harness, project_id):
    """Read the explicit user choice and check its existing project binding."""
    project_id = identity(project_id)
    path = harness.project_record(project_id, "project.yaml")
    root = harness.project_root(project_id)
    value = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {"skills": True}
    if (
        not isinstance(value, dict)
        or value.get("project_id", project_id) != project_id
        or type(value.get("skills")) is not bool
    ):
        raise ProjectError("Project Sharing Settings skills use true/false")
    lightweight_checks = value.get("lightweight_checks", False)
    if type(lightweight_checks) is not bool:
        raise ProjectError("Projects lightweight_checks Settings for use true/false")
    result = {"skills": value["skills"], "lightweight_checks": lightweight_checks}
    if "precheck_downloads" in value:
        if type(value["precheck_downloads"]) is not bool:
            raise ProjectError("Set precheck_downloads to true or false in project settings.")
        result["precheck_downloads"] = value["precheck_downloads"]
    return path, root, result


def updated_settings(path, project_id, changes):
    """Preserve ordinary settings files and keep valid YAML mappings readable."""
    if not path.exists():
        return (
            "# Purpose and main function: Preservation of project identifiers, shared skills and light validation options.\n"
            "# Scope of application: rh projects Query and Sync Project Access.\n"
            + yaml.safe_dump({"project_id": project_id, "skills": True, **changes}, sort_keys=False)
        )
    original = path.read_text(encoding="utf-8")
    expected = {**yaml.safe_load(original), **changes}
    text = original
    for key, enabled in changes.items():
        setting = f"{key}: {str(enabled).lower()}"
        text, count = re.subn(
            rf"^{re.escape(key)}:[^\n#]*(#[^\n]*)?",
            lambda match: f"{setting}  {match[1]}" if match[1] else setting,
            text, flags=re.M,
        )
        if not count:
            text = f"{text.rstrip()}\n{setting}\n"
    try:
        if yaml.safe_load(text) == expected:
            return text
    except yaml.YAMLError:
        pass
    return yaml.safe_dump(expected, sort_keys=False, allow_unicode=True)


def catalogue(harness):
    """Only expose maintained top-level skills, including each complete directory."""
    directory = harness.resolve(".agents/skills", exists=True)
    return {p.name: p for p in sorted(directory.iterdir()) if (p / "SKILL.md").is_file()}


def state_path(harness, project_id):
    return harness.resolve(f".workspace/harness/projects/manage/connection_{identity(project_id)}.json")


def project_maintenance_directory(root):
    """Use the current config, or the legacy config until the next setup."""
    current = root / PROJECT_DIRECTORY
    legacy = root / LEGACY_PROJECT_DIRECTORY
    if current.is_symlink() or (current / "mode.toml").exists() or (current / "mode.toml").is_symlink():
        return current
    if legacy.is_symlink() or (legacy / "mode.toml").exists() or (legacy / "mode.toml").is_symlink():
        return legacy
    return current


def project_maintenance_mode(root):
    """Read the explicit switch for projects that carry standalone maintenance."""
    directory = project_maintenance_directory(root)
    path = directory / "mode.toml"
    if directory.is_symlink() or path.is_symlink():
        raise ProjectError("Project maintenance switches shall be a normal file within the project")
    if not path.exists():
        return None
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    if set(data) != {"enabled"} or type(data["enabled"]) is not bool:
        raise ProjectError(f"Set enabled = true or enabled = false in {path.relative_to(root)}.")
    return data["enabled"]


def online_guide(harness, project_id):
    return harness.resolve(f".workspace/harness/projects/manage/guide_{identity(project_id)}.md")


def maintenance_guidance(skill_path, operations_path, desired, lightweight_checks):
    if not desired:
        return ""
    lines = [
        "### Daily maintenance and lightweight checks",
        "",
        "Register every operation with the project launcher before acting. "
        "Trace explanations and plans read-only. Use maintain-code with the owner for source questions, "
        "maintain-base for requested task listing, maintain-task for a new task, "
        "maintain-optional for documentation and maintain-tmp for disposable notes. "
        "Use maintain-env alongside maintain-experiment for real runs and recovery. "
        "An unavailable connection blocks project access. "
        "Before starting a listed task, read and follow the linked skill. Choose from the user's "
        "intent, including for read-only planning. Use the normal project command and the operations "
        "manual to locate files after opening the skill. For requests with several actions, read "
        "the skills for the affected actions.",
    ]
    rows = [
        f"| {purpose} | [`{name}`]({(skill_path / name / 'SKILL.md').as_posix()}) |"
        for name, purpose in MAINTENANCE_SKILLS.items()
        if name in desired
    ]
    rows.extend(
        f"| Additional project skill | [`{name}`]({(skill_path / name / 'SKILL.md').as_posix()}) |"
        for name in sorted(desired.keys() - MAINTENANCE_SKILLS.keys())
    )
    lines.extend(("", "| When the user asks to… | Read first |", "| --- | --- |", *rows))
    lines.extend((
        "",
        "| Operation | Project location |",
        "| --- | --- |",
        *(f"| [{action}](<{operations_path.as_posix()}#{section}>) | {destination} |"
          for action, section, destination in PROJECT_ACTIONS),
    ))
    if "maintain-project" in desired:
        development = skill_path / "maintain-project/references/coordination.md"
        lines.extend((
            "",
            f"For whole-project maintenance, follow the [development path](<{development.as_posix()}#verify-the-development-path>) "
            "to verify setup instructions, the contribution environment, new component discovery, and automatic checks. "
            "Use EverResearch and `.everresearch/` in the project’s active setup documentation.",
        ))
    if lightweight_checks:
        lines.extend((
            "",
            "**Lightweight follow-up checks are enabled.** Run the smallest relevant check "
            "through the normal entry point. Use `rh projects layout check` for path changes "
            "and `rh projects project check --json` for the full project check. Run one "
            "structure check for each state of the project tree. Use `rh projects maintenance` "
            "when authorized to update the maintenance index.",
            "",
            "Use `rh projects experiment check` for run records and `rh projects precheck check` "
            "for precheck evidence. Start with existing small tests, configuration previews, or "
            "prechecks. Follow the task authorization for downloads, installation, and scientific runs.",
            "",
            "Report the command, behavior tested, observed result, and any evidence still needed.",
        ))
    else:
        lines.extend(("", "**Lightweight follow-up checks follow the task authorization.** When authorized, use central read-only checks and existing project checks."))
    return "\n\n" + "\n".join(lines)


def relative_or_absolute(path, directory):
    try:
        return Path(os.path.relpath(path, directory))
    except ValueError:
        return path


def guidance(harness, project_id, value, desired, guide):
    if not value["skills"]:
        return f"""{START}
## EverResearch project resources

Use this project's README to install dependencies, choose a configuration, and run the project.
Run `rh projects resources {project_id}` to see the Python interpreter and data paths bound on this machine.
{END}"""
    operations_path = relative_or_absolute(harness.root / "src/harness/projects/operations.md", guide.parent)
    skill_path = relative_or_absolute(harness.root / ".agents/skills", guide.parent)
    notes = harness.project_record(project_id) / "README.md"
    notes_path = relative_or_absolute(notes, guide.parent)
    workflow = maintenance_guidance(skill_path, operations_path, desired, value["lightweight_checks"])
    answering = ""
    if "maintain-skill" in desired and (harness.root / ".agents/skills" / QUESTION_GUIDE).is_file():
        question_guide = skill_path / QUESTION_GUIDE
        answering = (
            "\n\nBefore answering a human question, use the "
            f"[eight-dimension answering guide](<{question_guide.as_posix()}>)."
        )
    resource_permission = ""
    if value.get("precheck_downloads"):
        resource_permission = (
            "\n\nThe user has authorized downloading public model, checkpoint, and dataset files "
            "needed for bounded real-input prechecks and installing the necessary dependencies in "
            "an isolated environment. Use the project’s normal preparation commands. Choose small "
            "resources, check free disk space, and use a cache with room for the selected inputs. "
            "A bound `huggingface-cache` directory is the project’s reusable HF_HOME, if present. "
            "A bound `precheck-data` directory can be used for prepared project data."
        )
    return f"""{START}
## EverResearch online maintenance

### Purpose and main function

Provides shared maintenance guidance and checks for the registered project `{project_id}`.

### Scope of application

Use this guide in online mode. Follow the project's README for installation, configuration, and public commands. Use the requested scope for changes and verification.

Run `rh projects resources {project_id}` to see the Python interpreter and data paths bound on this machine. Project-specific maintenance notes, when available, are at `{notes_path}`. The skill links below open the shared instructions.{answering}{resource_permission}{workflow}
{END}"""


def current_markers(text):
    """Read legacy managed comments using the current marker names."""
    return LEGACY_MARKER.sub(r"<!-- \1everresearch:\2 -->", text)


def agent_text(text, block):
    """Update only the owned section, preserving the project's other instructions."""
    text = current_markers(text)
    if text.count(START) != text.count(END) or text.count(START) > 1:
        raise ProjectError("AGENTS.md Incomplete project access paragraph tags")
    if START in text:
        before, rest = text.split(START, 1)
        _, after = rest.split(END, 1)
        return before + block + after
    return text.rstrip() + "\n\n" + block + "\n"


def with_search_guidance(text):
    """Write the same search instructions into every generated project guide."""
    text = current_markers(text)
    if text.count(SEARCH_START) != text.count(SEARCH_END) or text.count(SEARCH_START) > 1:
        raise ProjectError("AGENTS.md in which the search paragraph tags are incomplete")
    block = f"{SEARCH_START}\n{SEARCH_GUIDANCE}\n{SEARCH_END}"
    if SEARCH_START in text:
        before, rest = text.split(SEARCH_START, 1)
        if SEARCH_END not in rest:
            raise ProjectError("AGENTS.md in which the search paragraph is marked in the wrong order")
        _, after = rest.split(SEARCH_END, 1)
        return before + block + after
    positions = [text.index(marker) for marker in (MODE_START, START) if marker in text]
    if positions:
        start = min(positions)
        return text[:start] + block + "\n\n" + text[start:]
    separator = "\n\n" if text.strip() else ""
    return text.rstrip() + separator + block + "\n"


def legacy_skill_changes(harness, root, installed):
    """Plan changes to central-generated aliases and guides."""
    known = catalogue(harness)
    previous = {name: harness.root / target for name, target in installed.get("links", {}).items()}
    changes = {}
    cleanup = set()
    for relative in (".agents/skills", ".agents/researchharness-skills",
                     ".researchharness/online/skills"):
        directory = root / relative
        if (directory.is_symlink() or not directory.resolve().is_relative_to(root)
                or not directory.is_dir()):
            continue
        for name in known.keys() | previous.keys():
            link = directory / name
            if link.is_symlink() and link.resolve() in {known.get(name), previous.get(name)}:
                changes[link] = None
                cleanup.add(directory)
        entry = directory / "researchharness/SKILL.md"
        if is_legacy_skill_guide(root, entry):
            changes[entry] = None
            cleanup.update((entry.parent, directory))

    entry = root / ".researchharness/legacy/connection_guide.md"
    if is_legacy_skill_guide(root, entry):
        changes[entry] = None
    guide = root / ".researchharness/online/README.md"
    if (guide.is_file() and not guide.is_symlink() and not guide.parent.is_symlink()
            and guide.resolve().is_relative_to(root)):
        original = current_markers(guide.read_text(encoding="utf-8"))
        if START in original:
            remaining = agent_text(original, "")
            changes[guide] = remaining.encode() if remaining.strip() else None
    return changes, cleanup


def remove_legacy_skill_files(harness, root, installed, *, plan=None):
    changes, cleanup = plan if plan is not None else legacy_skill_changes(harness, root, installed)
    for path, content in changes.items():
        if content is None:
            path.unlink()
        else:
            save_bytes(path, content, source=__file__)
    for directory in sorted(cleanup, key=lambda path: len(path.parts), reverse=True):
        if not any(directory.iterdir()):
            directory.rmdir()


def is_legacy_skill_guide(root, path):
    if (path.is_symlink() or path.parent.is_symlink() or not path.is_file()
            or not path.resolve().is_relative_to(root)):
        return False
    content = path.read_bytes()
    template = Path(__file__).with_name("researchharness.skill.md.in").read_bytes()
    # Recognize the previous distributed guide as well as the last template.
    older_guide = "e0adfe5c565832c410fc914bd4518d8878c594b82810f598d2a67751d57cdcb8"
    return content == template or sha256(content).hexdigest() == older_guide


def setup_maintenance(harness, source, *, online=False, research_policy=None):
    """Install project-owned maintenance files and migrate known legacy links."""
    root = harness.source_directory(source)
    if harness.root.is_relative_to(root):
        raise ProjectError("The project directory cannot contain the central working area")
    current_mode = project_maintenance_mode(root)
    bindings = harness.bindings()
    project_id = next((name for name, value in bindings.items()
                       if harness.bound_path(value).resolve() == root), None)
    new_registration = online and project_id is None and current_mode is not False
    if new_registration:
        project_id = identity(re.sub(r"[^a-z0-9]+", "-", root.name.lower()).strip("-"))
        if project_id in bindings:
            raise ProjectError(
                f"Project name {project_id!r} is already registered at a different path. "
                "Register this checkout with a distinct name, then run setup-maintenance --online."
            )
    state = state_path(harness, project_id) if project_id else None
    installed = json.loads(state.read_text(encoding="utf-8")) if state and state.exists() else {}
    selected = current_mode
    if selected is None:
        selected = online or bool(project_id and installed.get("settings", {}).get("skills"))
    if online and not selected:
        raise ProjectError("This project is configured for offline maintenance. Change its mode only after the user selects online maintenance.")

    bundle = Path(__file__).with_name("standalone")
    directory = root / PROJECT_DIRECTORY
    writing_mode = not (directory / "mode.toml").is_file()
    agent = root / "AGENTS.md"
    ignore = root / ".gitignore"
    files = ("migration.py", "research.py", "maintain.py", "operations.py", "offline/check.py", "offline/operations.md")
    question_guide = harness.root / ".agents/skills" / QUESTION_GUIDE
    if not question_guide.is_file():
        question_guide = load_harness().root / ".agents/skills" / QUESTION_GUIDE
    files = (*files, OFFLINE_QUESTION_GUIDE)
    for path in (directory / "offline", directory / "online", agent, ignore,
                 *(directory / name for name in files)):
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ProjectError(f"Project maintenance documents must be in the project and use a normal file or directory:{path}")

    text = current_markers(agent.read_text(encoding="utf-8")) if agent.exists() else ""
    if MODE_START in text and ".researchharness/mode.toml" in text:
        # Update the former product name in the active maintenance instructions.
        # Keep paths and explicit package names available for legacy checkouts.
        text = LEGACY_PRODUCT_NAME.sub("EverResearch", text)
    if START in text or END in text:
        text = agent_text(text, "")
    if text.count(MODE_START) != text.count(MODE_END) or text.count(MODE_START) > 1:
        raise ProjectError("AGENTS.md Maintenance mode paragraph tag incomplete")
    section = (bundle / "agents.md").read_text(encoding="utf-8").rstrip()
    block = f"{MODE_START}\n{section}\n{MODE_END}"
    if MODE_START in text:
        before, rest = text.split(MODE_START, 1)
        _, after = rest.split(MODE_END, 1)
        text = before + after
    # Keep the mandatory entry before any project-specific README-first advice.
    text = with_search_guidance(text)
    before, rest = text.split(SEARCH_START, 1)
    search, after = rest.split(SEARCH_END, 1)
    local = (before + after).strip("\n")
    text = f"{SEARCH_START}{search}{SEARCH_END}\n\n{block}\n"
    if local:
        text += f"\n{local}\n"

    # Export the same path patterns for -IS launchers without importing project dependencies.
    paths_file = directory / "write_paths.json"
    if paths_file.is_symlink() or not paths_file.resolve().is_relative_to(root):
        raise ProjectError(f"Invalid write path policy location: {paths_file}")
    paths = {name: rules.files for name, rules in RULES.items()}
    paths["_capacity"] = dict(roots=CODE_ROOTS, limit=FILE_LIMIT)
    policy = json.dumps(paths, indent=2) + "\n"
    created = {}
    if not paths_file.exists() or paths_file.read_bytes() != policy.encode():
        if paths_file.exists() and not (directory / "operations.py").is_file():
            raise ProjectError(f"Unrecognized project file at {paths_file}")
        created[paths_file] = policy.encode()
    preserved = []
    for name in files:
        path = directory / name
        if path.exists():
            if not path.is_file():
                raise ProjectError(f"Maintenance of entrance requires normal files:{path}")
            if path.read_bytes() == (question_guide if name == OFFLINE_QUESTION_GUIDE else bundle / name).read_bytes():
                continue
            # Upgrade copies of previous bundled files while preserving project edits.
            bundled_digests = {
                "migration.py": {"fcfeea9f2154f8aa09459dc9573980dcf1d8639a655d6a811e829cb3b2bbdcca"},
                "research.py": {"f98b1d779d548e5eae37020a9ccd0df7ced33855c6a3853f0f41522db70ba15d", "f73502333a3c52fabda43f931d2a742a828ecbb6ce36df234314c2a1eef9cb2c"},
                "operations.py": {"820b2f4ef9d8ee3e96b59e7c370eb7c98ba8674d6cba394cc741c3e0cf018d6b",
                    "6668c559fee3d455941b9418c4f9ebe72b7adf3cea9b8c594a302a6649110a19",
                    "499b7b0a20c501045d87db69ed648ed81b4e6851b564146f2afb225f7c435625",
                    "9e3dea313eafd5810a0d6d9da789041732d0a7075c418f184b2d488dae1b5ccd",
                    "220c53fef6c44f5866cfb749a98e7efbf0454cdbef4290cda1f83c3b16687e97",
                    "890cee7dad695184d7c7fbc1e109830f33634dcf33bf9795ab7300df202cbbfd",
                    "4668e02b83edd676d817a08e2eefd800dbe793f6093d22cfe5d65286841272dd"},
                "maintain.py": {
                    "306cb115bc6aece1992132b190e348b1c1dcb89fd2e13ea0e437d8b769dd9837",
                    "b63ea0bb32f18652be2bfd73201cc01f82fa6417b447a38dbf3e20a14133fce5",
                    "eb66a57f8aca5a124b7cdbcb70f76b84e454ecfa94c876592c2fd22860aa10a0",
                    "71db82f199fd2b21b9024b151cbf9b7a2010be514ea22c3eb18d1892fbcb0ebe",
                    "315b5f8907adaf6db84d946a009f1ce2d91a7f0a098fbef5dd608e866fc92129",
                    "648d71c939f868670a7d613c5722f6aff27ed04085586c87a776d31ac6ee88b0",
                    "b63ea0bb32f18652be2bfd73201cc01f82fa6417b447a38dbf3e20a14133fce5",
                    "a8b2e1c7dd3d636bad4c4434a82a6863e0d002ff4f3ba9ff8d4a430a580086ce",
                    "35765f8ea768e47d73ef78b15a53725026851d05c30bd736f084cd26d51d690c",
                    "24ce82adfa5db609700b9180f235359cef1af76c9d99db6a7763011536da2907",
                    "d6f9e100bdeb2306484befe1c60769a54a3353d21b77729138c2092ef0b17a72",
                    "56497b92162da21ff1d985eb104bfa42a48e52e7863c7773b123df0dbbee726c",
                },
                "offline/operations.md": {
                    "cc33163aabe6e8d7dfd0ad4f4e0aa40eff4eda35707e516954858af9e83e824d",
                    "d0b17a262dc3b37cc3903406d84e30db555928864910b68782e9d80b2be691bc",
                    "6ab997b7ecc378944d20136b53e90e055913f5d06a52c05e0ae466259a54fba1",
                    "611e6a57836cd572609db144c8919995cfe8a3b50f4048e40f03d17ddb483466",
                    "8241c6e3e2b491c6078522f9b7aa14f83c2fa1fd338bf6615cebb0670bda9b87",
                    "2f8439d5a578dcdd83fb456d446f64a9df442b964a66afd36eca5ddb54eda6da",
                    "38e71052fe8ec2ddf3644799129814bb28f0db6d39e3f230b1df0e95d1eca769",
                    "16145b5108efe7f23a54407d9bbdfeb7cf7e3838a22df5bda8501bbf0d186ce9",
                },
                "offline/check.py": {
                    "2466b75f05f2781b722efa01dbb5349c4f4e085977dc95727b5b65d48ac1986b",
                    "2466b75f05f2781b722efa01dbb5349c4f4e085977dc95727b5b65d48ac1986b",
                    "368ddb3cd5ddd6c80ee3cf523227f3f7c06f6cc486f7cf4d97bd7c516cade9b3",
                },
            }
            if sha256(path.read_bytes()).hexdigest() not in bundled_digests.get(name, ()):
                preserved.append(name)
                continue
        created[path] = (question_guide if name == OFFLINE_QUESTION_GUIDE else bundle / name).read_bytes()
    if research_policy is not None:
        profile_path = directory / "research.json"
        if profile_path.is_symlink() or set(preserved) & {"research.py", "operations.py", "maintain.py"}:
            raise ProjectError("Research requires trusted, unmodified maintenance entry points.")
        try:
            profiles = json.loads(Path(research_policy).read_text(encoding="utf-8"))
            validate_profiles(root, profiles)
            previous = json.loads(profile_path.read_text()) if profile_path.exists() else {}
            if any(profiles.get(k) != v for k, v in previous.items()):
                raise ProjectError("Review the existing research policy before replacing it.")
        except (ValueError, KeyError, TypeError, OSError) as error:
            raise ProjectError(f"Invalid research profile: {error}") from error
        if previous != profiles:
            created[profile_path] = (json.dumps(profiles, indent=2)+"\n").encode()
    ignore_text = ignore.read_text(encoding="utf-8") if ignore.exists() else ""
    missing_ignore = [rule for rule in (*LOCAL_SETUP_IGNORE, BACKUP_IGNORE, BACKUP_LOCK_IGNORE)
                      if rule not in ignore_text.splitlines()]
    updated_ignore = ignore_text
    if missing_ignore and "/.everresearch/" not in ignore_text.splitlines():
        separator = "\n\n" if ignore_text.strip() else ""
        updated_ignore = (ignore_text.rstrip() + separator
                          + "# Local EverResearch setup files\n" + "\n".join(missing_ignore) + "\n")
    backup = None
    legacy_plan = None
    if writing_mode:
        legacy_plan = legacy_skill_changes(harness, root, installed)
        paths = {*created, *legacy_plan[0], agent, ignore, directory / "mode.toml"}
        if selected and project_id:
            paths.add(directory / "online/connection.json")
        backup = save_initial_backup(root, paths)
    if new_registration:
        harness.register(project_id, str(root), replace=False)
    remove_legacy_backup_lock(root)
    remove_legacy_backup_lock(root, PROJECT_DIRECTORY)
    if updated_ignore != ignore_text:
        save_bytes(ignore, updated_ignore.encode(), source=__file__)
    for path, content in created.items():
        save_bytes(path, content, source=__file__)
    if not agent.exists() or text != agent.read_text(encoding="utf-8"):
        save_bytes(agent, text.encode(), source=__file__)
    if writing_mode:
        save_bytes(directory / "mode.toml",
                   ("# Purpose and main function: Selection of the source of the project maintenance rules.\n"
                    "# Scope: The project launcher and EverResearch read this setting to select online or offline maintenance.\n"
                    f"enabled = {str(selected).lower()}\n").encode(), source=__file__)
    attached = False
    if selected and project_id:
        apply(harness, project_id, select_runtime=True)
        attached = True
    else:
        remove_legacy_skill_files(harness, root, installed, plan=legacy_plan)
    return {"project": str(root), "mode": "online" if selected else "offline",
            "attached": attached, "preserved": preserved, "backup": str(backup) if backup else None}


def status(harness, project_id):
    _, root, value = settings(harness, project_id)
    project_mode = project_maintenance_mode(root)
    if project_mode is not None:
        value["skills"] = project_mode
    expected = catalogue(harness) if value["skills"] else {}
    state = state_path(harness, project_id)
    applied = json.loads(state.read_text(encoding="utf-8")) if state.exists() else None
    guide = online_guide(harness, project_id) if project_mode else root / "AGENTS.md"
    return {
        "project_id": project_id,
        "path": str(root),
        "settings": value,
        "skills": {name: True for name in expected},
        "shared_skill_directory": str(harness.root / ".agents/skills") if value["skills"] else None,
        "skill_entry": ("central-guide" if project_mode else "AGENTS.md") if value["skills"] else None,
        "maintenance_guide": str(guide) if value["skills"] and guide.is_file() else None,
        "resources": resources.read(harness, project_id),
        "last_applied_settings": (
            {"lightweight_checks": False, **applied["settings"]} if applied else None
        ),
    }


def status_by_path(source, harness_root=None):
    """Report maintenance readiness without writing to or running code from the project."""
    root = Path(source).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ProjectError(f"Expected a project directory: {root}")

    report = {"path": str(root), "state": "unmanaged", "mode": None, "guide": None}
    directory = project_maintenance_directory(root)
    try:
        mode = project_maintenance_mode(root)
        if mode is False:
            report["mode"] = "offline"
            require_file(directory / "maintain.py")
            require_file(directory / "offline/check.py")
            guide = require_file(directory / "offline/operations.md")
        elif mode is True:
            report["mode"] = "online"
            require_file(directory / "maintain.py")
            connection = json.loads(require_file(directory / "online/connection.json").read_text(
                encoding="utf-8"
            ))
            central = (root / connection["root"]).resolve(strict=True)
            if connection.get("installed") is True:
                harness = HarnessContext(installed_resources(), central)
            else:
                require_file(central / "src/harness/cli.py")
                require_file(central / "src/harness/projects/operations.md")
                harness = load_harness(central)
            guide = check_online_guide(root, status(harness, connection["project_id"]), central)
        else:
            agents = root / "AGENTS.md"
            text = current_markers(agents.read_text(encoding="utf-8")) if agents.is_file() and not agents.is_symlink() else ""
            if any((directory / "mode.json").is_file()
                   for directory in (directory, root / LEGACY_PROJECT_DIRECTORY)):
                raise ProjectError(
                    "An older mode.json was found. It needs a current mode selection. "
                    "Choose a mode and run rh projects setup-maintenance <project-path> "
                    "(add --online for online maintenance)."
                )
            if (MODE_START in text or MODE_END in text or (directory / "maintain.py").exists()
                    or (root / LEGACY_PROJECT_DIRECTORY / "maintain.py").exists()):
                raise ProjectError(
                    ".everresearch/mode.toml is missing. Choose a mode and run "
                    "rh projects setup-maintenance <project-path> (add --online for online maintenance)."
                )
            if START not in text and END not in text:
                return report
            if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
                raise ProjectError("The EverResearch section in AGENTS.md is incomplete.")
            report["mode"] = "legacy"
            harness = load_harness(harness_root)
            project_id = next((name for name, path in harness.bindings().items()
                               if harness.bound_path(path).resolve() == root), None)
            if project_id is None:
                raise ProjectError("The project uses an older EverResearch setup without a matching local registration.")
            binding = status(harness, project_id)
            if not binding["settings"]["skills"]:
                return {**report, "reason": "Shared skills are disabled for this project."}
            if not binding["skills"] or not binding["maintenance_guide"]:
                raise ProjectError("The registered EverResearch skills or project guide are unavailable.")
            guide = agents
    except (OSError, ValueError, KeyError, TypeError, AttributeError, yaml.YAMLError) as error:
        return {**report, "state": "unavailable", "reason": str(error)}
    return {**report, "state": "managed", "guide": str(guide)}


def apply(harness, project_id, changes=None, *, select_runtime=False):
    with update_lock(state_path(harness, identity(project_id))):
        return apply_skills(harness, project_id, changes, select_runtime=select_runtime)


def apply_skills(harness, project_id, changes, *, select_runtime=False):
    path, root, original = settings(harness, project_id)
    project_mode = project_maintenance_mode(root)
    if project_mode is not None and changes and "skills" in changes:
        raise ProjectError("The project mode file controls shared maintenance. Change enabled after the user selects a mode.")
    if project_mode is False:
        raise ProjectError("This project uses offline maintenance. Run the project’s offline launcher.")
    value = {**original, **(changes or {})}
    if project_mode is True:
        value["skills"] = True
    state = state_path(harness, project_id)
    installed = json.loads(state.read_text(encoding="utf-8")) if state.exists() else {}
    desired = catalogue(harness) if value["skills"] else {}
    root_agent = root / "AGENTS.md"
    if root_agent.is_symlink():
        raise ProjectError(f"Access requires normal files of the project itself:{root_agent}")
    root_text = root_agent.read_text(encoding="utf-8") if root_agent.exists() else ""
    guide = root_agent
    connection = None
    if project_mode:
        directory = project_maintenance_directory(root)
        if f"{directory.name}/mode.toml" not in root_text:
            raise ProjectError(f"Document {directory.name}/mode.toml and the maintenance command in AGENTS.md.")
        guide = online_guide(harness, project_id)
        connection = directory / "online/connection.json"
        if connection.is_symlink() or connection.parent.is_symlink():
            raise ProjectError(f"Online connection records must be located within the project:{connection}")

    original_guide = root_text if guide == root_agent else ""
    updated_guide = agent_text(original_guide, guidance(harness, project_id, value, desired, guide))
    if guide == root_agent:
        updated_agent = updated_guide
    elif START in current_markers(root_text) or END in current_markers(root_text):
        updated_agent = agent_text(root_text, "")
    else:
        updated_agent = root_text
    updated_agent = with_search_guidance(updated_agent)
    settings_text = updated_settings(path, project_id, changes) if changes else None
    runtime = None
    remove_legacy_skill_files(harness, root, installed)
    if guide != root_agent:
        save_bytes(guide, updated_guide.encode(), source=__file__)
    if updated_agent != root_text:
        save_bytes(root_agent, updated_agent.encode(), source=__file__)
    if connection is not None:
        runtime = installed.get("runtime") if installed.get("project_path") == str(root) else None
        if select_runtime or not runtime or not Path(runtime["python"]).is_file():
            runtime = {"python": sys.executable, "installed": harness.state is not None}
        save(connection, {
            "purpose": "Select the EverResearch runtime for online project maintenance.",
            "scope": "Used by the project maintenance launcher and registered CLI checks.",
            "root": str(relative_or_absolute(harness.state_root, root)),
            **runtime,
            "project_id": project_id,
        }, source=__file__)
    if settings_text is not None:
        save_bytes(path, settings_text.encode(), source=__file__)
    save(
        state,
        {
            "purpose": "Record applied project maintenance settings.",
            "scope": "For Project Access Query and Mode Migration.",
            "settings": value,
            "project_path": str(root),
            "runtime": runtime,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
        source=__file__,
    )
    return status(harness, project_id)


def check_with_registered_runtime(root, args):
    """Keep connected project checks on the runtime selected during setup."""
    if os.environ.get(BOUND_RUNTIME) == str(root) or project_maintenance_mode(root) is not True:
        return None
    try:
        harness = load_harness(args.harness_root)
    except (OSError, ValueError):
        return None
    for project_id, path in harness.bindings().items():
        if harness.bound_path(path).resolve() != root:
            continue
        state = state_path(harness, project_id)
        if not state.is_file():
            return None
        applied = json.loads(state.read_text(encoding="utf-8"))
        runtime = applied.get("runtime")
        if applied.get("project_path") != str(root) or not runtime:
            return None
        if runtime["python"] == sys.executable and runtime["installed"] == (harness.state is not None):
            return None
        command, environment, _ = online_command(
            {**runtime, "root": str(harness.state_root)}, root
        )
        flags = [f"--{flag}" for flag in ("strict", "json") if getattr(args, flag)]
        return subprocess.run([*command, "project", "check", str(root), *flags],
                              cwd=root, env=environment).returncode
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--harness-root")
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("status", "apply", "set", "register", "resources", "bind", "install", "run"):
        command = commands.add_parser(action)
        if action == "run":
            command.add_argument("--env", action="append", default=[], metavar="NAME=VALUE")
        command.add_argument("project")
        if action == "set":
            command.add_argument("--skills", choices=["on", "off"], required=True)
        elif action == "apply":
            command.add_argument(
                "--lightweight-checks", choices=["on", "off"],
                help="Save permissions for this modified light-validation machine and omit the original settings",
            )
            command.add_argument(
                "--precheck-downloads", choices=["on", "off"],
                help="Record the user's permission to download public inputs for bounded prechecks.",
            )
        elif action == "register":
            command.add_argument("--path", required=True)
        elif action == "bind":
            command.add_argument("--data", action="append", default=[])
            command.add_argument("--remove-data", action="append", default=[])
            interpreter = command.add_mutually_exclusive_group()
            interpreter.add_argument("--python")
            interpreter.add_argument("--clear-python", action="store_true")
        elif action == "install":
            command.add_argument("--requirements", required=True, metavar="FILE")
            command.add_argument("--preserve-package", action="append", default=[], metavar="NAME")
        elif action == "run":
            command.add_argument("arguments", nargs=argparse.REMAINDER)
    commands.add_parser("list")
    setup_parser = commands.add_parser("setup-maintenance", help="Maintenance portals to be used independently for project delivery")
    setup_parser.add_argument("path")
    setup_parser.add_argument("--research-policy", type=Path, help="Enable trusted research profiles from JSON")
    setup_parser.add_argument("--online", action="store_true", help="Register and enable online maintenance for this checkout")
    maintenance_check = commands.add_parser("maintenance", help="Increased acceptance and inspection items and updated central maintenance index")
    maintenance_check.add_argument("path")
    maintenance_check.add_argument("--fresh", action="store_true", help="Recheck all structural conditions")
    maintenance_check.add_argument("--limit", type=int, default=20, help="Maximum number of bars per group in summary")
    maintenance_check.add_argument("--record", metavar="JSON", help="Maintenance of access, problems and validation records")
    project_check = commands.add_parser("project", help="Inspect or check a research project")
    project_commands = project_check.add_subparsers(dest="project_operation", required=True)
    project_status = project_commands.add_parser(
        "status", help="Report maintenance readiness by path without running project code",
    )
    project_status.add_argument("path")
    project_checker = project_commands.add_parser("check", help="Preview onboarding or check project structure")
    project_checker.add_argument("path")
    mode = project_checker.add_mutually_exclusive_group()
    mode.add_argument("--onboarding", action="store_true", help="Show a read-only onboarding plan")
    mode.add_argument("--strict", action="store_true", help="Check the project's required structure")
    project_checker.add_argument("--json", action="store_true",
                                 help="Return the strict JSON report, or an onboarding report with --onboarding")
    layout = commands.add_parser("layout", help="Examination of the layout of scientific projects")
    layout_commands = layout.add_subparsers(dest="layout_operation", required=True)
    layout_commands.add_parser("check", help="Run a read-only tree-based check by project path").add_argument("path")
    experiment = commands.add_parser("experiment", help="Check the lab execution records and the official product.")
    experiment.add_subparsers(dest="experiment_operation", required=True).add_parser(
        "check", help="Check the identity, effective configuration, file name and complete path for each execution",
    ).add_argument("path")
    precheck = commands.add_parser("precheck", help="Check the evidence for automatic precheck at the public entry point.")
    precheck_check = precheck.add_subparsers(dest="precheck_operation", required=True).add_parser(
        "check", help="Read a record of successful and failed precheck",
    )
    precheck_check.add_argument("path")
    precheck_check.add_argument("succeeded")
    precheck_check.add_argument("rejected")
    precheck_check.add_argument("--max-seconds", required=True, type=float)
    precheck_check.add_argument("--max-samples", required=True, type=int)
    reviews = commands.add_parser("structure").add_subparsers(dest="operation", required=True)
    for operation in ("add", "list", "show", "review"):
        command = reviews.add_parser(operation)
        command.add_argument("project")
        if operation == "add":
            command.add_argument("html")
            command.add_argument("--revision", required=True)
            command.add_argument("--scope", required=True)
        if operation in {"show", "review"}:
            command.add_argument("artifact")
        if operation == "review":
            command.add_argument("--decision", choices=["approved", "changes-requested"], required=True)
            command.add_argument("--note", default="")
    args = parser.parse_args(argv)
    try:
        if args.action == "project":
            if args.project_operation == "status":
                print(json.dumps(status_by_path(args.path, args.harness_root), ensure_ascii=False, indent=2))
                return 0
            root = Path(args.path).resolve(strict=True)
            configured = (project_maintenance_directory(root) / "mode.toml").is_file()
            if args.onboarding or not (configured or args.strict or args.json):
                result = onboarding.preview(root)
                print(json.dumps(result, ensure_ascii=False, indent=2) if args.json
                      else onboarding.format_preview(result))
                return 0
            if configured:
                delegated = check_with_registered_runtime(root, args)
                if delegated is not None:
                    return delegated
            result = check_project(root)
            if configured and not (args.strict or args.json or result["passed"]):
                report = onboarding.preview(root, remaining_fixes=len(result["violations"]))
                print(onboarding.format_preview(report))
                return 0
            print(json.dumps(result, ensure_ascii=False, indent=2) if args.json
                  else onboarding.format_check(result))
            return 0 if result["passed"] else 1
        checks = {"layout": check_layout, "experiment": check_experiment}
        if args.action in checks:
            result = checks[args.action](args.path)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["passed"] else 1
        if args.action == "precheck":
            result = check_precheck(
                args.path, args.succeeded, args.rejected,
                max_seconds=args.max_seconds, max_samples=args.max_samples,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["passed"] else 1
        harness = load_harness(args.harness_root)
        if args.action == "setup-maintenance":
            result = setup_maintenance(harness, args.path, online=args.online, research_policy=args.research_policy)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.action == "maintenance":
            result = maintenance.check(
                harness, args.path, fresh=args.fresh, limit=args.limit, record=args.record,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["project_check"]["passed"] else 1
        project = getattr(args, "project", None)
        if args.action == "list":
            result = [
                {"project": name, "path": str(harness.bound_path(path)), **resources.read(harness, name)}
                for name, path in sorted(harness.bindings().items())
            ]
        elif args.action == "register":
            result = {"project": project, "path": str(harness.register(project, args.path))}
        elif args.action == "status":
            result = status(harness, project)
        elif args.action == "apply":
            changes = {
                name: selection == "on"
                for name in ("lightweight_checks", "precheck_downloads")
                if (selection := getattr(args, name)) is not None
            }
            result = apply(harness, project, changes or None)
        elif args.action == "set":
            result = apply(harness, project, {"skills": args.skills == "on"})
        elif args.action == "resources":
            harness.project_root(project)
            result = resources.read(harness, project)
        elif args.action == "bind":
            result = resources.update(harness, project, data=args.data, remove_data=args.remove_data,
                                      python=args.python, clear_python=args.clear_python)
        elif args.action == "install":
            return resources.install(harness, project, args.requirements,
                                     preserve_packages=args.preserve_package)
        elif args.action == "run":
            arguments = args.arguments
            if arguments[:1] == ["--"]:
                arguments = arguments[1:]
            return resources.run(harness, project, arguments, environment=args.env)
        elif args.operation == "add":
            result = structure.register(harness, project, args.html, args.revision, args.scope)
        elif args.operation == "list":
            result = structure.list_reviews(harness, project)
        elif args.operation == "show":
            result = structure.show(harness, project, args.artifact)
        else:
            result = structure.review(harness, project, args.artifact, args.decision, args.note)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, yaml.YAMLError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
