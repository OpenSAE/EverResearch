"""Verify that the central project check rejects typical macro-structure leakages.

Check the quarantine catalogue and reference project layout by normal order, distinguishing the subdivision path from the overall acceptance.
"""

import json
from pathlib import Path
import shutil

import pytest

from harness.cli import main
from harness.distribution import GUIDES


TEMPLATE = Path(__file__).resolve().parents[3] / GUIDES["example"]
requires_template = pytest.mark.skipif(not TEMPLATE.is_dir(), reason="local CUB template unavailable")


def write(root, relative, source):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def test_project_check_requires_real_components_and_counts_deep_files(tmp_path, capsys):
    root = tmp_path / "ContextMemory"
    write(root, "base/memory/runtime.py", "def dispatch(task):\n    return task()\n")
    write(root, "base/memory/models/encoder.py", "def encode(value):\n    return value + 1\n")
    write(root, "tasks/precheck/task.py", "def precheck(task):\n    return task()\n")
    write(root, "models/encoder/model.py", "def encode(value):\n    return None\n")
    write(root, "conf/config.yaml", "# only a comment\n")
    for number in range(16):
        write(root, f"scripts/analysis/summary/{number}.md", "")

    assert main(["projects", "project", "check", str(root), "--json"]) == 1
    result = json.loads(capsys.readouterr().out)
    reported = {(item["path"], item["rule"]) for item in result["violations"]}
    assert {
        ("datasets", "required_directory"),
        ("models", "component_implementation"),
        ("tasks", "component_implementation"),
        ("conf", "configuration_entry"),
        ("base/memory/models", "nested_component"),
        ("scripts/analysis/summary", "directory_file_count"),
    } <= reported
    assert next(item["expected"] for item in result["violations"]
                if item["rule"] == "required_directory") == "Missing required directory: datasets/"


@requires_template
def test_reference_component_split_passes_project_check(tmp_path, capsys):
    root = tmp_path / "ImageClassification"
    shutil.copytree(
        TEMPLATE, root, ignore=shutil.ignore_patterns(".*", "__pycache__", "experiment")
    )
    assert main(["projects", "layout", "check", str(root)]) == 0
    baseline = json.loads(capsys.readouterr().out)
    assert main(["projects", "project", "check", str(root), "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["violations"] == baseline["violations"]
    assert result["components"] == {
        "dataset": ["cub200"], "model": ["convolution", "residual"], "task": ["classification"],
    }
    root = root.rename(root.with_name("bird-study"))
    assert main(["projects", "project", "check", str(root), "--strict"]) == 0
    assert "Optional: For a new project" in capsys.readouterr().out


def test_history_project_matches_standalone_acceptance(tmp_path, capsys):
    from harness.projects.standalone.offline.check import check as offline_check

    def inspect(directory, status):
        assert main(["projects", "project", "check", str(directory), "--json"]) == status
        return json.loads(capsys.readouterr().out)

    root = tmp_path / "ContextMemory"
    for path in ("base/runtime.py", "datasets/corpus/read.py", "models/encoder/model.py",
                 "tasks/embedding/task.py", "tasks/precheck/task.py"):
        write(root, path, "def process(value):\n    return value.copy()\n")
    write(root, "conf/config.yaml", "task: embedding\n")
    write(root, "doc/environment/README.md", "Use Python.\n")
    write(root, "doc/README.md", "[Environment](environment/README.md)\n")
    copy = tmp_path / "PreviousStudy"
    shutil.copytree(root, copy)
    project = root / "assets/history/PreviousStudy"
    shutil.copytree(copy, project)
    assert inspect(root, 0)["components"] == inspect(project, 0)["components"]
    assert offline_check(root)["passed"]

    (project / "tasks/precheck/task.py").unlink()
    (project / "doc/environment/README.md").unlink()
    write(project, "conf/config.yaml", "")
    write(project, "bad.py", "")
    write(project, "assets/history/EarlierStudy/README.md", "Only a description")
    for check in (lambda directory: inspect(directory, 1), offline_check):
        original = check(project)
        parent = check(root)
        assert not parent["passed"]
        assert parent["violations"] == [
            {**issue, "path": "assets/history/PreviousStudy/" + issue["path"]}
            for issue in original["violations"]
        ]
    assert {"precheck_implementation", "configuration_entry", "environment_documentation",
            "root_file", "required_directory"} <= {
        issue["rule"] for issue in inspect(root, 1)["violations"]
    }


def test_project_check_accepts_structured_project(tmp_path, capsys):
    root = tmp_path / "ContextMemory"
    write(root, "base/memory/runtime.py", "def dispatch(task):\n    return task()\n")
    write(root, "datasets/corpus/dataset.py", "def read(source):\n    return source.read()\n")
    write(root, "models/encoder/model.py", "def encode(value):\n    return value + 1\n")
    write(root, "tasks/embedding/task.py", "def evaluate(data, model):\n    return model(data)\n")
    write(root, "tasks/precheck/task.py", "def precheck(task):\n    return task()\n")
    write(root, "conf/config.yaml", "task: embedding\n")
    assert main(["projects", "project", "check", str(root), "--json"]) == 1
    result = json.loads(capsys.readouterr().out)
    assert {entry["rule"] for entry in result["violations"]} == {
        "environment_documentation", "environment_navigation",
    }
    write(root, "doc/environment/README.md", "# Environment\n")
    write(root, "doc/README.md", "[Environment](environment/README.md)\n")
    assert main(["projects", "project", "check", str(root), "--json"]) == 1
    result = json.loads(capsys.readouterr().out)
    assert [entry["rule"] for entry in result["violations"]] == ["environment_documentation"]
    write(root, "doc/environment/README.md", "# Environment\n\nUse the chosen interpreter.\n")
    assert main(["projects", "project", "check", str(root), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["passed"]

    for name in ("alpha", "beta", "gamma", "delta", "epsilon", "zeta",
                 "eta", "theta", "iota", "kappa", "lambda", "mu", "nu",
                 "xi", "omicron", "pi"):
        (root / "scripts" / name).mkdir(parents=True, exist_ok=True)
    assert main(["projects", "project", "check", str(root), "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["violations"] == []
    assert [(item["path"], item["files"], item["directories"])
            for item in result["directory_reviews"]] == [("scripts", 0, 16)]

    example = root / "scripts/example"
    example.mkdir()
    for name in ("alpha", "beta"):
        (root / "scripts" / name).rename(example / name)
    assert main(["projects", "project", "check", str(root), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["directory_reviews"] == []


def test_project_count_checks_legacy_python_package(tmp_path, capsys):
    root = tmp_path / "ContextMemory"
    write(root, "memory/__init__.py", "")
    for number in range(16):
        write(root, f"memory/runtime/module_{number}.py", "")
    assert main(["projects", "project", "check", str(root), "--json"]) == 1
    reported = {(item["path"], item["rule"])
                for item in json.loads(capsys.readouterr().out)["violations"]}
    assert ("memory", "root_directory") in reported
    assert ("memory/runtime", "directory_file_count") in reported


def test_project_count_exempts_data_and_model_subtrees(tmp_path, capsys):
    root = tmp_path / "ContextMemory"
    write(root, "datasets/corpus/dataset.py", "def read(source):\n    return source.read()\n")
    write(root, "models/encoder/model.py", "def encode(value):\n    return value + 1\n")
    for number in range(16):
        for component in ("datasets/corpus", "models/encoder", "scripts/analysis"):
            write(root, f"{component}/support_{number}.py", "")
            (root / component / f"group_{number}").mkdir()

    assert main(["projects", "project", "check", str(root), "--json"]) == 1
    result = json.loads(capsys.readouterr().out)
    assert result["components"]["dataset"] == ["corpus"]
    assert result["components"]["model"] == ["encoder"]
    assert [item["path"] for item in result["violations"]
            if item["rule"] == "directory_file_count"] == ["scripts/analysis"]
    assert [item["path"] for item in result["directory_reviews"]] == ["scripts/analysis"]

    (root / "scripts/analysis/support_15.py").unlink()
    (root / "scripts/analysis/group_15").rmdir()
    assert main(["projects", "project", "check", str(root), "--json"]) == 1
    result = json.loads(capsys.readouterr().out)
    assert all(item["rule"] != "directory_file_count" for item in result["violations"])
    assert result["directory_reviews"] == []


def test_experiment_paths_use_catalogs_from_supported_configuration_formats(tmp_path, capsys):
    for suffix, config in {
        "json": '{"catalogs": {"dataset": {"sample_corpus": {}}}}',
        "toml": "[catalogs.dataset.sample_corpus]\n",
    }.items():
        root = tmp_path / suffix / "ContextMemory"
        write(root, f"conf/config.{suffix}", config)
        (root / "experiment/sample_corpus").mkdir(parents=True)
        assert main(["projects", "layout", "check", str(root)]) == 0
        assert json.loads(capsys.readouterr().out)["passed"]


def test_unconfigured_project_defaults_to_a_read_only_onboarding_report(tmp_path, capsys):
    root = tmp_path / "mixed-research"
    for name in ("train.py", "eval.py", "train_v2_final.py", "configs/first.yaml",
                 "configs/second.toml", "outputs/run_0412/metrics.json",
                 "data/input.csv", "notebooks/analysis.ipynb"):
        write(root, name, "")
    (root / "checkpoints").mkdir()
    write(root, "src/model.py", "raise RuntimeError('do not import')\nclass Probe: pass\n")
    write(root, "utils/data.py", "def load(): return []\n")
    before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}

    command = ["projects", "project", "check", str(root)]
    assert main(command) == 0
    summary = capsys.readouterr().out
    for text in ("What I found", "Entry point: train.py", "Entry point: eval.py",
                 "configs/ (2:", "outputs/run_0412", "Possible variant of train.py",
                 "Paste into your agent", "Ask before editing any files",
                 "checkpoints/ (empty)", "src/model.py (classes: Probe)", "utils/data.py",
                 "Optional: For a new project"):
        assert text in summary

    assert main([*command, "--onboarding", "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["mode"] == "onboarding"
    assert [item["rule"] for item in report["suggestions"]] == ["project_name"]
    assert {item["path"] for item in report["entry_points"]} == {
        "train.py", "eval.py", "train_v2_final.py",
    }
    assert {item["path"] for item in report["code_candidates"]} == {"src/model.py", "utils/data.py"}
    assert main([*command, "--json"]) == 1
    strict = json.loads(capsys.readouterr().out)
    assert strict["passed"] is False
    assert all(item["rule"] != "project_name" for item in strict["violations"])
    assert {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()} == before

    write(root, ".researchharness/mode.toml", "enabled = false\n")
    assert main(command) == 0
    assert f"Remaining structure fixes: {len(strict['violations'])}." in capsys.readouterr().out
    assert main([*command, "--strict"]) == 1
    assert "Project check found" in capsys.readouterr().out


@requires_template
def test_project_check_uses_git_source_scope(tmp_path, capsys):
    import subprocess

    root = tmp_path / "ImageClassification"
    shutil.copytree(TEMPLATE, root, ignore=shutil.ignore_patterns(".*", "__pycache__", "experiment"))
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    write(root, ".gitignore", "/experiment/\n/data/\n/legacy/\n")
    write(root, "experiment/MMLUPro/version_2/metrics/result.json", "{}")
    write(root, "data/private.txt", "")
    write(root, "legacy/kept.py", "")
    write(root, "old_package/__pycache__/module.pyc", "")
    write(root, "package.egg-info/SOURCES.txt", "")
    assert main(["projects", "project", "check", str(root), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["violations"] == []

    subprocess.run(["git", "add", "-f", "legacy/kept.py"], cwd=root, check=True)
    write(root, "unregistered/new.py", "")
    assert main(["projects", "project", "check", str(root), "--json"]) == 1
    result = json.loads(capsys.readouterr().out)
    assert {item["path"] for item in result["violations"]} == {"legacy", "unregistered"}


@requires_template
def test_registered_experiment_components_allow_research_identifiers(tmp_path, capsys):
    root = tmp_path / "ImageClassification"
    shutil.copytree(TEMPLATE, root, ignore=shutil.ignore_patterns(".*", "__pycache__", "experiment"))
    write(root, "conf/config.yaml", "catalogs:\n  dataset: {GSM8K: {}}\n  model: {qwen3_1_7b: {}}\n")
    study = "experiment/GSM8K/qwen3_1_7b/classification/reference"
    write(root, f"{study}/reports/summary.json", "{}")
    assert main(["projects", "layout", "check", str(root)]) == 0
    capsys.readouterr()
    write(root, "experiment/GSM8K/wrong_model/classification/reference/reports/summary.json", "{}")
    assert main(["projects", "layout", "check", str(root)]) == 1
    result = json.loads(capsys.readouterr().out)
    assert any("Unrecognized experiment directory: experiment/GSM8K/wrong_model" in item["expected"]
               for item in result["violations"])
    assert any("Register the model before the 'classification' task" in item["expected"]
               for item in result["violations"])


def test_catalog_presets_are_exempt_in_owned_component_paths(tmp_path, capsys):
    root = tmp_path / "ImageClassification"
    write(root, "datasets/ioi/runtime.py", "")
    write(root, "models/gpt2small/runtime.py", "")
    write(root, "conf/datasets/catalog.yaml", "dataset:\n  presets:\n    ioi: {name: IOI}\n")
    write(root, "conf/models/catalog.yaml", "presets:\n  gpt2small: {name: gpt2small}\n")
    write(root, "scripts/ioi.py", "")
    assert main(["projects", "layout", "check", str(root)]) == 1
    result = json.loads(capsys.readouterr().out)
    assert [(item["path"], item["rule"]) for item in result["violations"]] == [
        ("scripts/ioi.py", "name_english_word"),
    ]
