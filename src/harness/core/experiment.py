"""Check the identity, physical configuration and official product of the experiment..

Read-only operations for project integration and testing. Check the results according to the running records on disk..
"""

import json
from pathlib import Path, PurePosixPath
import re
import tomllib

import yaml

from harness.projects.standalone.research import product_index, product_path
from .layout import COMPONENT_ID, EXECUTION_NAME, NAME, PLAIN_NAME, PURPOSE, experiment_rules, summarize
from .naming import contains_english_word, experiment_name_violation, is_configuration_file, scientific_name


RESULT_DIRS = {"artifacts", "reports"}
RUN_DIRS = RESULT_DIRS | {"logs", "metadata", "tmp"}
MANIFESTS = ("metadata/manifest.json", "manifest.json")
STATES = {"running", "succeeded", "failed", "interrupted", "cancelled", "stopped"}


def read_record(path):
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        value = json.loads(text)
    elif path.suffix == ".toml":
        value = tomllib.loads(text)
    else:
        value = yaml.safe_load(text)
    if not isinstance(value, dict):
        raise ValueError("The record must contain a name section.")
    return value


def relative_file(value):
    if not isinstance(value, str) or not value or "\\" in value:
        return None
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or not path.parts or str(path) != value:
        return None
    return path


def component_path(config, role):
    paths = config.get("component_paths", {})
    if isinstance(paths, dict) and role in paths:
        return paths[role]
    choice = config.get(role)
    return choice.get("name") if isinstance(choice, dict) else choice


def expected_run(manifest, config, relative):
    dataset, model, task = (component_path(config, key) for key in ("dataset", "model", "task"))
    subname = manifest.get("subname")
    role = manifest.get("role")
    run_id = manifest.get("run_id")
    execution_name = manifest.get("execution_name")
    if not isinstance(run_id, str) or not run_id.strip():
        return None
    if not all(isinstance(value, str) and re.fullmatch(pattern, value) for value, pattern in (
        (dataset, rf"{COMPONENT_ID}(?:/{COMPONENT_ID})?"), (task, NAME), (subname, PURPOSE),
    )):
        return None
    if model is not None and (not isinstance(model, str) or not re.fullmatch(rf"{COMPONENT_ID}(?:/{COMPONENT_ID})?", model)):
        return None
    if role is not None and (not isinstance(role, str) or not re.fullmatch(PURPOSE, role) or role in RUN_DIRS):
        return None
    if manifest.get("task", task) != task:
        return None
    parts = ["experiment", dataset, model, task, subname, role]
    if execution_name is not None:
        if (not isinstance(execution_name, str) or not re.fullmatch(EXECUTION_NAME, execution_name)
                or execution_name in RUN_DIRS | {"executions"}):
            return None
        if relative.parent.name == "executions":
            parts.append("executions")
        parts.append(execution_name)
    return PurePosixPath(*(part for part in parts if part))


def check_run(directory, relative, rules, fail):
    manifests = [directory / name for name in MANIFESTS if (directory / name).is_file()]
    if any(m.resolve() != m for m in manifests):
        fail(relative, "run_manifest", "Use a regular manifest inside this run.")
        return
    if len(manifests) != 1:
        fail(relative, "run_manifest", "Supply exactly one metadata/manifest.json or manifest.json for this execution.")
        return
    try:
        manifest = read_record(manifests[0])
    except (OSError, ValueError, yaml.YAMLError) as error:
        fail(relative, "run_manifest", f"The list should be readable:{error}")
        return

    config_path = relative_file(manifest.get("effective_config"))
    if (config_path is None or config_path.suffix not in {".yaml", ".yml", ".json", ".toml"}
            or (config_path.parts[0] != "metadata" and
                not (len(config_path.parts) == 1 and config_path.stem == "config"))
            or (directory / config_path).resolve() != directory / config_path):
        fail(relative, "effective_config", "Reference the saved configuration in this execution.")
    else:
        try:
            config = read_record(directory / config_path)
        except (OSError, ValueError, yaml.YAMLError) as error:
            fail(relative / config_path, "effective_config", f"Cannot read the saved configuration: {error}")
        else:
            expected = expected_run(manifest, config, relative)
            if expected is None or relative != expected or not rules.matches(str(relative), True):
                fail(relative, "run_identity", f"The execution path should match registered components, research uses and operational identity:{expected or 'Check effective configuration and list'}")
            if manifest.get("configuration") is not None and manifest["configuration"] != config:
                fail(relative / config_path, "config_mismatch", "A valid configuration copy of the list must be consistent with the actual configuration document")

    status = manifest.get("status")
    if not isinstance(status, str) or status not in STATES:
        status = None
        fail(relative, "run_status", "Inventory records current status of implementation")
    declared = set()
    try:
        groups = product_index(directory, manifest, declared)
    except (ValueError, TypeError, OSError) as error:
        fail(relative, "output_group", str(error))
        groups = {}
    outputs = manifest.get("outputs", {} if status in STATES - {"succeeded"} or groups else None)
    if not isinstance(outputs, dict) or (status == "succeeded" and not outputs and not groups and not declared):
        fail(relative, "outputs", "Use an output map. Successful runs require a product or a verified group.")
        outputs = {}
    declared = {PurePosixPath(p) for p in declared}
    for name, value in outputs.items():
        path = relative_file(value)
        if path is None or not product_path(value) or (directory / path).resolve() != directory / path:
            fail(relative, "output_path", f"Expected a regular relative product path for {name}.")
            continue
        if path in declared:
            fail(relative / path, "output_duplicate", "Give each output a single owner.")
        declared.add(path)
        if (not isinstance(name, str) or path.stem != name or not (
                scientific_name(name) or re.fullmatch(PLAIN_NAME, name)
                and (contains_english_word(name) or is_configuration_file(path)))):
            fail(relative, "output_name", f"{name} must match the product stem {path.stem}.")
        if not (directory / path).is_file():
            fail(relative / path, "output_missing", "The products cited in the list must actually exist.")

    for group in RESULT_DIRS:
        if (directory / group).is_symlink():
            continue
        for entry in (directory / group).rglob("*"):
            path = PurePosixPath(entry.relative_to(directory).as_posix())
            if any(part.startswith(".") for part in path.parts):
                continue
            if entry.is_file() and path not in declared:
                fail(relative / path, "output_unlisted", "Register this file in outputs or a named output group.")


def check_experiment(root):
    """Return per-run and per-file failures for the project's experiment tree."""
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"The project path should be a directory:{root}")
    violations = []
    checked = 0

    def fail(path, rule, expected):
        violations.append({"path": str(path), "rule": rule, "expected": expected})

    migrations = []

    def visit(directory):
        nonlocal checked
        relative = PurePosixPath(directory.relative_to(root).as_posix())
        entries = list(directory.iterdir())
        children = [p for p in entries if p.is_dir() and not p.is_symlink() and p.name not in RUN_DIRS]
        has_manifest = any((directory / p).is_file() for p in MANIFESTS)
        has_payload = any(entry.name in RUN_DIRS for entry in entries)
        legacy = (directory / "completed.json").is_file() and (directory / "config.json").is_file()
        explicit = directory.parent.name == "executions" or has_manifest or legacy
        if explicit or (has_payload and not children):
            checked += 1
            if not has_manifest and legacy:
                evidence = ["config.json", "completed.json"]
                readable = True
                for name in evidence:
                    path = directory / name
                    try:
                        if path.is_symlink():
                            raise ValueError("Linked legacy record")
                        read_record(path)
                    except (OSError, ValueError, yaml.YAMLError) as error:
                        readable = False
                        fail(relative / name, "legacy_record", str(error))
                migrations.append(dict(path=str(relative), evidence=evidence, readable=readable,
                                       candidates=sorted(p.name for p in entries
                                                         if p.is_file() and p.name not in evidence),
                                       action="Verify identity, completion and product ownership before migration."))
            check_run(directory, relative, rules, fail)
            if not has_manifest and not rules.matches(str(relative), True):
                fail(relative, "run_layout", "Check the registered component path and execution name.")
            if has_manifest and not rules.matches(str(relative), True):
                migrations.append(dict(path=str(relative), evidence=["manifest"],
                                       action="Compare registered components and historical execution identity."))
        elif has_payload:
            fail(relative, "shared_results", "Identify shared preparation and comparison files separately from runs.")
        for entry in entries:
            if entry.is_symlink():
                fail(relative / entry.name, "experiment_link", "Keep experiment records local.")
            elif entry.is_dir():
                if explicit and entry.name == ".hydra":
                    for extra in entry.iterdir():
                        if extra.name not in {"config.yaml", "hydra.yaml", "overrides.yaml"} or not extra.is_file() or extra.is_symlink():
                            fail(relative / entry.name / extra.name, "unowned_file", "Unexpected Hydra metadata.")
                elif entry.name not in RUN_DIRS:
                    visit(entry)
            elif (not explicit and entry.name not in {"README.md", "recipe.toml"}):
                fail(relative / entry.name, "unowned_file", "Assign the file to an execution or shared resource.")

    experiments = root / "experiment"
    if experiments.is_symlink():
        fail("experiment", "experiment_link", "Expected a local experiment directory.")
    elif experiments.is_dir():
        rules = experiment_rules(root)
        def check_names(directory):
            for entry in directory.iterdir():
                is_directory = entry.is_dir()
                relative = entry.relative_to(root).as_posix()
                if not (is_directory and rules.is_experiment_component(relative)):
                    if violation := experiment_name_violation(entry, is_directory):
                        fail(relative, *violation)
                if is_directory and not entry.is_symlink():
                    check_names(entry)

        check_names(experiments)
        visit(experiments)
    migrations.sort(key=lambda item: item["path"])
    violations.sort(key=lambda item: (item["path"], item["rule"], item["expected"]))
    return summarize({"project": str(root), "passed": not violations, "runs": checked,
                      "migration_review": migrations, "violations": violations})
