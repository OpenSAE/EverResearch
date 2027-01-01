"""Check the catalogue of scientific projects, document attribution, configuration depth and experimental path.

Read-only check of project trees for maintenance processes and local commands, and determine layout using statements and directory names.
"""

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re
import tomllib

import yaml

from harness.projects.standalone.research import plugin_names
from harness.projects.standalone.offline.check import RETIRED_ARCHIVES, check_history, project_paths

from .naming import experiment_name_violation, is_configuration_file, path_name_violations, project_name_valid


NAME = r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*"
COMPONENT_ID = r"[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)*"
PLAIN_NAME = r"[a-z]+(?:_[a-z]+)*"
PURPOSE = (r"(?!(?:run|trial|experiment|default|output|test|job|untitled)(?:_?\d+)?(?:/|$))"
           r"[a-z]+(?:_[a-z]+){0,2}")
EXECUTION_NAME = (r"(?!(?:run|trial|experiment|default|output|test|job|untitled|"
                  r"artifacts|reports|logs|metadata|tmp|executions)(?:/|$))" + rf"(?:{PLAIN_NAME}|(?:seed|fold|slice|batch_size|epoch|sample|region|replicate|trial)[_-][0-9]+)")
CODE = rf"(?:{NAME}|__[a-z]+__)\.(?:py|pyi|sh|R|r|jl|rs|c|cc|cpp|h|hpp|cu|cuh|js|ts|m|ipynb)"
SCRIPT = rf"{NAME}\.(?:py|sh|R|r|jl|js|ts|m|ipynb|sbatch)"
CONFIG = rf"{NAME}\.(?:yaml|yml|toml|json)"
MARKDOWN = rf"(?:README|{NAME})\.md"
DOC_PAGES = (
    r"README|agents|base|datasets|models|tasks|conf|experiment|data|scripts|tests|assets"
    r"|third_party|tmp|maintenance"
)
PAYLOAD = r"[A-Za-z0-9][A-Za-z0-9_.+-]*"
RESOURCE = rf"(?![^/]+\.(?:py|sh|R|r|jl|js|ts|m|ipynb|sbatch)$){PAYLOAD}"
ROOT_FILES = (
    r"README\.md|AGENTS\.md|LICENSE(?:\.txt|\.md)?|NOTICE(?:\.txt|\.md)?|CITATION\.cff"
    r"|CHANGELOG\.md|CONTRIBUTING\.md|pyproject\.toml|setup\.(?:py|cfg)"
    r"|requirements(?:_[a-z0-9]+)?\.txt|main\.py|Makefile|CMakeLists\.txt|Cargo\.toml"
    r"|package\.json|uv\.lock|poetry\.lock|pytest\.ini"
)
COMPONENTS = {"dataset": "datasets", "model": "models", "task": "tasks"}


@dataclass(frozen=True)
class Rules:
    directories: tuple[str, ...]
    files: tuple[str, ...]
    datasets: frozenset[str] = frozenset()
    models: frozenset[str] = frozenset()
    tasks: frozenset[str] = frozenset()

    def is_experiment_component(self, path):
        parts = path.removeprefix("experiment/").split("/")
        return any(
            "/".join(parts[:depth]) in self.datasets
            and (len(parts) == depth or "/".join(parts[depth:]) in self.models)
            for depth in (1, 2)
        )

    def matches(self, path, is_directory):
        patterns = self.directories if is_directory else self.files
        return any(re.fullmatch(pattern, path) for pattern in patterns)


def code_tree(prefix, branches):
    return Rules((prefix, branches),
                 (rf"{prefix}/(?:{CODE}|README\.md|py\.typed)",
                  rf"{branches}/(?:{CODE}|README\.md|py\.typed)"))


def component(root, root_modules):
    branch = rf"{root}(?:/{NAME}){{1,2}}"
    return Rules(
        (root, branch),
        (rf"{root}/(?:README\.md|__init__\.py|(?:{root_modules})\.py)",
         rf"{branch}/(?:{CODE}|README\.md)"),
    )


RULES = {
    "base": code_tree("base", rf"base(?:/{NAME})+"),
    "datasets": component("datasets", "plugins"),
    "models": component("models", "plugins|build"),
    "tasks": component("tasks", "plugins"),
    "conf": Rules((r"conf(?:/[A-Za-z][A-Za-z0-9_]*){0,2}",),
                  (rf"conf(?:/[A-Za-z][A-Za-z0-9_]*){{0,2}}/{CONFIG}",)),
    "doc": Rules(
        ("doc", rf"doc/(?:code|knowledge|environment)(?:/{NAME})*", r"doc/experiment",
         rf"doc/experiment/{NAME}", rf"doc/code/{NAME}/source(?:/[^/]+)*"),
        (rf"doc/(?:{DOC_PAGES})\.md", rf"doc/(?:code|knowledge|environment)(?:/{NAME})*/{MARKDOWN}",
         rf"doc/experiment(?:/{NAME})?/{MARKDOWN}",
         rf"doc/code/{NAME}/(?:Makefile|make\.bat|requirements\.txt)",
         rf"doc/code/{NAME}/source(?:/[^/]+)*/[^/]+"),
    ),
    "scripts": Rules((rf"scripts(?:/{NAME})*",), (rf"scripts(?:/{NAME})*/(?:{SCRIPT}|{CONFIG}|README\.md|__main__\.py|__init__\.py|requirements\.txt|{NAME}\.mplstyle)",)),
    "tests": Rules(
        (r"tests", rf"tests/(?:product|integration|fixtures)(?:/{NAME})*"),
        (r"tests/(?:test_[a-z][a-z0-9_]*\.py|conftest\.py|__init__\.py|README\.md)",
         rf"tests/(?:product|integration)(?:/{NAME})*/(?:test_{NAME}\.py|conftest\.py|__init__\.py|README\.md)",
         rf"tests/fixtures(?:/{NAME})*/{PAYLOAD}"),
    ),
    "assets": Rules(
        (rf"assets(?:/{NAME}){{0,2}}", rf"assets/{NAME}/{NAME}/(?:files(?:/{NAME})*|scripts(?:/{NAME})*)"),
        (r"assets/README\.md", rf"assets/{NAME}/{NAME}/README\.md",
         rf"assets/{NAME}/{NAME}/files(?:/{NAME})*/{RESOURCE}",
         rf"assets/{NAME}/{NAME}/scripts(?:/{NAME})*/{SCRIPT}"),
    ),
    # The project owns the checkout location. Upstream owns names inside it.
    "third_party": Rules((r"third_party", rf"third_party/{PAYLOAD}(?:/[^/]+)*"),
                         (r"third_party/README\.md", rf"third_party/{PAYLOAD}(?:/[^/]+)*/[^/]+")),
    "tmp": Rules(
        (r"tmp", rf"tmp/{NAME}(?:/{PAYLOAD})*"),
        (rf"tmp/{NAME}(?:/{PAYLOAD})*/{PAYLOAD}",
         rf"tmp/restored_runs/[a-f0-9]{{32}}/(?:{PAYLOAD}/)+__[a-z]+__\.py"),
    ),
}

EXPECTED = {
    "assets": ("Use assets/<type>/<name>/README.md to describe the asset. "
               "Store resources in files/ and dedicated utilities in scripts/."),
    "base": "Keep shared code and entry points under base/.",
    "conf": ("Use conf/config.<format> for the main configuration. "
             "Mirror the owning source directory for other configuration files."),
    "datasets": "Place dataset code under datasets/<dataset-or-family>/<optional-member>/.",
    "doc": "Use a standard page under doc/ or put it in code/, knowledge/, environment/, or experiment/.",
    "experiment": "Use experiment/<dataset>/<optional-model>/<task>/<purpose>/ for run files.",
    "models": "Place model code under models/<family>/<optional-variant>/.",
    "scripts": "Place standalone scripts and their supporting files under scripts/.",
    "tasks": "Place task code under tasks/<task>/<optional-subtask>/.",
    "tests": "Use tests/test_<behavior>.py or organize tests under product/, integration/, or fixtures/.",
    "third_party": "Place each upstream project in its own directory under third_party/.",
    "tmp": "Put temporary files in a named working directory under tmp/.",
}


def read_catalog(path):
    text = path.read_text(encoding="utf-8")
    try:
        config = tomllib.loads(text) if path.suffix == ".toml" else yaml.safe_load(text)
    except (ValueError, yaml.YAMLError):
        return {}
    return config if isinstance(config, dict) else {}


def catalog_names(path):
    catalogs = read_catalog(path).get("catalogs")
    if not isinstance(catalogs, dict):
        return {}
    return {
        role: [name for name in entries if isinstance(name, str)]
        for role, entries in catalogs.items()
        if role in COMPONENTS and isinstance(entries, dict)
    }


def preset_names(path, role):
    config = read_catalog(path)
    section = config.get(role, config)
    presets = section.get("presets") if isinstance(section, dict) else None
    if not isinstance(presets, dict):
        return ()
    return tuple(dict.fromkeys(
        name
        for key, preset in presets.items() if isinstance(preset, dict)
        for name in (key, preset.get("name"))
        if isinstance(name, str) and re.fullmatch(COMPONENT_ID, name)
    ))


def registered_catalogs(root, remember, paths=None):
    catalogs = {}
    for suffix in ("yaml", "yml", "json", "toml"):
        main_config = root / f"conf/config.{suffix}"
        if (paths is None or main_config in paths) and main_config.is_file():
            declared = (remember(main_config, catalog_names) if remember
                        else catalog_names(main_config))
            catalogs = {role: list(names) for role, names in declared.items()}
            break
    for role in ("dataset", "model"):
        for suffix in ("yaml", "yml", "json", "toml"):
            catalog = root / "conf" / COMPONENTS[role] / f"catalog.{suffix}"
            if (paths is None or catalog in paths) and catalog.is_file():
                catalogs.setdefault(role, []).extend(preset_names(catalog, role))
                break
    for role, folder in COMPONENTS.items():
        plugin = root / folder / "plugins.py"
        if ((paths is None or plugin in paths) and plugin.is_file()
                and plugin.resolve() == plugin):
            catalogs.setdefault(role, []).extend(sorted(plugin_names(plugin, role)))
    return catalogs


def experiment_rules(root, *, remember=None, catalogs=None):
    if catalogs is None:
        catalogs = registered_catalogs(root, remember)

    def choices(role, nested):
        directory = root / COMPONENTS[role]
        names = set()
        pattern = NAME if nested else PLAIN_NAME
        catalog_pattern = COMPONENT_ID if nested else pattern
        names.update(name for name in catalogs.get(role, ()) if re.fullmatch(catalog_pattern, name))
        if directory.is_dir():
            for child in directory.iterdir():
                if child.is_dir() and re.fullmatch(pattern, child.name):
                    names.add(child.name)
                    if nested:
                        names.update(
                            f"{child.name}/{member.name}" for member in child.iterdir()
                            if member.is_dir() and re.fullmatch(NAME, member.name)
                        )
        return names

    directories = {"experiment"}
    files = {r"experiment/README\.md"}

    def alternatives(values):
        return "(?:" + "|".join(re.escape(value) for value in sorted(values)) + ")"

    datasets = choices("dataset", True)
    models = choices("model", True)
    tasks = choices("task", False)
    dataset_prefixes = frozenset(datasets | {name.split("/")[0] for name in datasets})
    model_prefixes = frozenset(models | {name.split("/")[0] for name in models})
    if not datasets:
        return Rules(tuple(directories), tuple(files))
    for dataset in datasets:
        directories.add(f"experiment/{dataset.split('/')[0]}")
    input_path = f"experiment/{alternatives(datasets)}"
    directories.add(input_path)
    model_paths = [input_path]
    if models:
        directories.add(f"{input_path}/{alternatives({name.split('/')[0] for name in models})}")
        model_paths.append(f"{input_path}/{alternatives(models)}")
    for prefix in model_paths:
        directories.add(prefix)
        if not tasks:
            continue
        task = f"{prefix}/{alternatives(tasks)}"
        study = rf"{task}/{PURPOSE}"
        role = rf"{study}(?:/(?!(?:artifacts|logs|reports|metadata|tmp|executions)(?:/|$)){PURPOSE})?"
        execution = rf"{role}/(?:executions/)?{EXECUTION_NAME}"
        run = rf"(?:{role}|{execution})"
        output = rf"{run}/(?:artifacts|logs|reports|metadata|tmp)"
        directories.update((task, study, role, rf"{role}/executions", execution, output,
                            rf"{output}(?:/{PAYLOAD})+"))
        directories.add(rf"{run}/\.hydra")
        files.add(rf"{run}/\.hydra/(?:config|hydra|overrides)\.yaml")
        files.update((rf"{run}/(?:README\.md|recipe\.toml|config\.(?:yaml|yml|toml|json)|manifest\.json)",
                      rf"{output}(?:/{PAYLOAD})*/{PAYLOAD}"))
    return Rules(tuple(directories), tuple(files), dataset_prefixes, model_prefixes, frozenset(tasks))


def experiment_path_expectation(path, rules):
    """Identify the first path segment that cannot belong to a standard run."""
    parts = path.split("/")
    for end in range(2, len(parts)):
        prefix = "/".join(parts[:end])
        if not rules.matches(prefix, True):
            parent = "/".join(parts[:end - 1])
            if parent == "experiment":
                return f"Unrecognized experiment directory: {prefix}. Register the dataset used in this segment."
            if rules.is_experiment_component(parent) and parts[end] in rules.tasks:
                return f"Unrecognized experiment directory: {prefix}. Register the model before the {parts[end]!r} task."
            if rules.is_experiment_component(parent):
                return f"Unrecognized experiment directory: {prefix}. Select a registered model or task for this segment."
            return f"Unrecognized experiment directory: {prefix}. {EXPECTED['experiment']}"
    parent = "/".join(parts[:-1])
    if parent == "experiment":
        return f"{parts[-1]!r} is not a registered dataset directory or an experiment index file."
    return (f"{parts[-1]!r} is not valid under {parent}/. "
            "Use a registered component and purpose before the run, and put outputs "
            "in artifacts/, logs/, reports/, metadata/, or tmp/ under the run.")


def checkable_name(parts, is_directory):
    top = parts[0]
    if len(parts) >= 4 and parts[:2] == ["doc", "code"] and parts[3] in {
        "source", "Makefile", "make.bat", "requirements.txt",
    }:
        return False
    if len(parts) == 1 or top in {"third_party", "tmp"}:
        return False
    if parts == ["assets", "model", "ckpt"]:
        return False
    if top == "assets" and len(parts) > 3:
        return parts[3] == "scripts" and len(parts) > 4
    if parts[:2] == ["tests", "fixtures"]:
        return is_directory
    if top == "experiment":
        return False
    return True


def saebase_package(declaration):
    """Allow the established SAEBase spelling for the opensae-saebase project."""
    if declaration.is_symlink() or not declaration.is_file():
        return False
    try:
        with declaration.open("rb") as stream:
            project = tomllib.load(stream).get("project")
    except (OSError, ValueError):
        return False
    return isinstance(project, dict) and project.get("name") == "opensae-saebase"


def project_name_suggestions(root, *, remember=None):
    """Suggest a project root name without making it a condition of acceptance."""
    if project_name_valid(root.name):
        return []
    if root.name == "SAEBase":
        declaration = root / "pyproject.toml"
        if (remember(declaration, saebase_package) if remember else saebase_package(declaration)):
            return []
    return [{
        "path": ".",
        "rule": "project_name",
        "expected": "For a new project, consider two or three PascalCase words, including a complete English word, such as ContrastiveProbe.",
    }]


def summarize(report):
    """Aggregate dependent diagnostics by invalid ancestor or owning execution."""
    grouped = Counter()
    for item in report["violations"]:
        path, rule = item["path"], item["rule"]
        match = re.match(r"Unrecognized experiment directory: ([^:]+?)\. ", item["expected"])
        if match:
            prefix = path.partition("experiment/")[0]
            path = prefix + match[1]
        elif rule == "experiment" and "/executions/" in path:
            prefix, _, tail = path.partition("/executions/")
            path = prefix + "/executions/" + tail.split("/")[0]
        elif rule.startswith("output_"):
            path = re.split(r"/(?:artifacts|reports)/", path)[0]
        elif rule in ("assets", "scripts"):
            path = path.rsplit("/", 1)[0]
        grouped[rule, path] += 1
    report["summary"] = {
        "by_rule": dict(Counter(v["rule"] for v in report["violations"])),
        "groups": [dict(rule=r, path=p, count=n) for (r, p), n in grouped.most_common()],
    }
    return report


def check_layout(root, *, remember=None, paths=None):
    """Check each project layout with its own component registrations."""
    root = Path(root).resolve(strict=True)
    if paths is None:
        paths = project_paths(root)
    report = single_layout(root, remember=remember, paths=paths)
    return summarize(check_history(root, paths, report, lambda child: check_layout(child, remember=remember)))


def single_layout(root, *, remember, paths):
    """Check one project before aggregating the requested inspection across its history."""
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"Expected a project directory: {root}")
    configuration_owners = {"base", "scripts", *COMPONENTS.values()}
    rules = dict(RULES)
    catalogs = registered_catalogs(root, remember, paths)
    proper_names = {
        COMPONENTS[role]: {name.lower() for name in names} for role, names in catalogs.items()
        if role in {"model", "dataset"}
    }
    if (root / "experiment").is_dir():
        rules["experiment"] = experiment_rules(root, remember=remember, catalogs=catalogs)
    violations = []
    inspected = 0

    def fail(path, rule, expected):
        violations.append({"path": path, "rule": rule, "expected": expected})

    def visit(directory, parent=""):
        nonlocal inspected
        config_files = []
        for entry in directory.iterdir():
            if paths is not None and entry not in paths:
                continue
            in_experiment = parent == "experiment" or parent.startswith("experiment/")
            if not in_experiment and (entry.name.startswith(".") or entry.name == "__pycache__"):
                continue
            relative = f"{parent}/{entry.name}" if parent else entry.name
            top = relative.split("/", 1)[0]
            is_directory = entry.is_dir()
            inspected += 1
            # The project checker owns these boundaries, including retired archive names.
            if parent == "assets" and (entry.name == "history" or entry.name in RETIRED_ARCHIVES):
                continue
            if not parent and not is_directory:
                if not re.fullmatch(ROOT_FILES, entry.name):
                    fail(relative, "root_file", "Keep project documentation, build files, and public entry points at the project root.")
                continue
            selected = rules.get(top)
            if in_experiment and not (is_directory and selected.is_experiment_component(relative)):
                if violation := experiment_name_violation(entry, is_directory):
                    fail(relative, *violation)
            if not selected or not selected.matches(relative, is_directory):
                rule = "root_directory" if not parent and is_directory else top
                expected = (
                    "Unexpected top-level directory. Put the main package and shared code under base/, and place other files in the directory for their purpose."
                    if rule == "root_directory"
                    else experiment_path_expectation(relative, selected) if in_experiment
                    else EXPECTED[top]
                )
                fail(relative, rule, expected)
                if in_experiment and is_directory and not entry.is_symlink():
                    visit(entry, relative)
                continue
            parts = relative.split("/")
            fixed_file = (not is_directory and (entry.name == "config.py" or is_configuration_file(entry)
                                                or relative == "doc/conf.md"))
            component = top in {"datasets", "models"} and len(parts) <= 3
            component_config = top == "conf" and len(parts) > 2 and parts[1] in {"datasets", "models"}
            owner = parts[1] if component_config else top
            registered_name = (component or component_config) and (
                entry.stem.lower() in proper_names.get(owner, ())
            )
            if (top == "scripts" and len(parts) >= 3 and not is_directory
                    and (root / "tasks" / parts[1]).is_dir()):
                registered_name = entry.stem.lower() in set().union(*proper_names.values())
            if checkable_name(parts, is_directory) and not (fixed_file or registered_name):
                allow_digits = (
                    is_directory and (component or component_config)
                ) or (top in {"datasets", "models"} and entry.stem in parts[1:-1])
                for rule, expected in path_name_violations(entry, is_directory, allow_digits=allow_digits):
                    fail(relative, rule, expected)
            if top == "conf":
                if is_directory and parent:
                    owner_name = relative.removeprefix("conf/")
                    if (owner_name.split("/")[0] not in configuration_owners
                            or not (root / owner_name).is_dir()):
                        fail(relative, "configuration_owner", f"No matching source directory for this configuration: {owner_name}/")
                elif not is_directory:
                    if parent == "conf" and entry.stem != "config":
                        fail(relative, "configuration_root", "Name the main configuration file conf/config.<format>.")
                    config_files.append(relative)
            if is_directory and not entry.is_symlink():
                visit(entry, relative)
        if len(config_files) > 1:
            for path in config_files:
                fail(path, "configuration_branch", "Keep one configuration file per directory.")
        if re.fullmatch(rf"assets/{NAME}/{NAME}", parent) and not (directory / "README.md").is_file():
            fail(f"{parent}/README.md", "asset_description", "Add a README that describes the asset, its source, and any related scripts.")

    visit(root)
    violations.sort(key=lambda item: (item["path"], item["rule"]))
    return {"project": str(root), "passed": not violations, "checked": inspected,
            "violations": violations, "suggestions": project_name_suggestions(root, remember=remember)}
