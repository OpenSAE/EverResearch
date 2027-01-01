"""Validation of normal access and non-compliant path exit status for central layout check.

Use Real CUB A copy of the reference item isolated from it, covering the various directories and project-specific names.
"""

import json
from pathlib import Path
import shutil

import pytest

from harness.cli import main
from harness.distribution import GUIDES


TEMPLATE = Path(__file__).resolve().parents[3] / GUIDES["example"]
requires_template = pytest.mark.skipif(not TEMPLATE.is_dir(), reason="local CUB template unavailable")


def check(root, capsys, status):
    assert main(["projects", "layout", "check", str(root)]) == status
    report = json.loads(capsys.readouterr().out)
    assert report["project"] == str(root.resolve())
    assert report["passed"] is (status == 0)
    return report


def test_layout_preserves_names_inside_upstream_packages(capsys, tmp_path):
    root = tmp_path / "ContextMemory"
    for relative in ("python/__init__.py", "app/(home)/+page.ts"):
        path = root / "third_party/upstream" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    check(root, capsys, 0)

    (root / "third_party/+loose.py").touch()
    violations = check(root, capsys, 1)["violations"]
    assert {item["path"] for item in violations} == {"third_party/+loose.py"}


def test_layout_accepts_documentation_build_sources_under_named_site(capsys, tmp_path):
    root = tmp_path / "ContextMemory"
    site = root / "doc/code/reference"
    for relative in ("Makefile", "source/conf.py", "source/API/PublicModule.rst",
                     "source/_static/OriginalLogo.png"):
        path = site / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    check(root, capsys, 0)

    (root / "doc/Unowned.rst").touch()
    violations = check(root, capsys, 1)["violations"]
    assert {item["path"] for item in violations} == {"doc/Unowned.rst"}


def test_history_checks_each_project_layout(capsys, tmp_path):
    root = tmp_path / "ContextMemory"
    history = root / "assets/history"
    project = history / "OriginalProject"
    for relative in ("main.py", "conf/config.yaml", "base/runtime/paths.py",
                     "scripts/analysis/report.py", "tests/test_old.py"):
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    (history / "README.md").touch()
    check(root, capsys, 0)

    (project / "unexpected.py").touch()
    (history / "main.py").touch()
    (history / "linked").symlink_to(root, target_is_directory=True)
    for name in ("history_experiment", "project_history"):
        (root / "assets" / name).mkdir()
    report = check(root, capsys, 1)
    assert {item["path"]: item["rule"] for item in report["violations"]} == {
        "assets/history/OriginalProject/unexpected.py": "root_file",
        "assets/history/main.py": "history_project",
        "assets/history/linked": "history_project",
        "assets/history_experiment": "history_project",
        "assets/project_history": "history_project",
    }


@requires_template
def test_template_checkout_suggests_a_project_name(capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    report = check(TEMPLATE, capsys, 0)
    assert report["checked"] > 70
    assert report["violations"] == []
    assert {item["rule"] for item in report["suggestions"]} == {"project_name"}


@requires_template
def test_layout_rejects_and_recovers_at_each_level(capsys, tmp_path):
    root = tmp_path / "BirdClassification"
    shutil.copytree(TEMPLATE, root, ignore=shutil.ignore_patterns(".*", "__pycache__"))
    bundle = root / "assets/evaluation/reference_schema"
    (bundle / "files").mkdir(parents=True)
    (bundle / "scripts").mkdir()
    (bundle / "README.md").write_text("Reference fields for inspecting evaluation reports.")
    (bundle / "files/fields.json").write_text('["accuracy", "sample_count"]')
    (bundle / "scripts/show_fields.py").write_text(
        "from pathlib import Path\nprint(Path(__file__).parents[1].joinpath('files/fields.json').read_text())\n"
    )
    baseline = check(root, capsys, 0)["violations"]
    assert not baseline

    directories = {
        "data": "root_directory",
        "scratch_runs": "root_directory",
        "src": "root_directory",
        "conf/tasks/unregistered": "configuration_owner",
        "conf/tasks/classification/extra": "conf",
        "experiment/unknown_dataset": "experiment",
        "experiment/cub200/residual_classifier/classification/run_01": "experiment",
    }
    files = {
        "orphan.py": "root_file",
        "doc/summary_notes.md": "doc",
        "assets/evaluation/flat.json": "assets",
        "assets/evaluation/reference_schema/files/show_fields.py": "assets",
        "tasks/classification/debug/result.json": "tasks",
        "conf/tasks/classification/main.yaml": "configuration_branch",
        "conf/tasks/classification/extra.yaml": "configuration_branch",
    }
    for relative in directories:
        (root / relative).mkdir(parents=True)
    for relative in files:
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text("{}\n")
    report = check(root, capsys, 1)
    assert {entry["path"]: entry["rule"] for entry in report["violations"] if entry not in baseline} == {
        **directories, **files,
    }
    assert all(entry["expected"] for entry in report["violations"])
    assert all(entry["expected"].startswith("Unexpected top-level directory.")
               for entry in report["violations"] if entry["rule"] == "root_directory")

    for relative in files:
        (root / relative).unlink()
    for relative in directories:
        (root / relative).rmdir()
    assert check(root, capsys, 0)["violations"] == baseline


def test_layout_uses_base_for_declared_packages(capsys, tmp_path):
    root = tmp_path / "NotesTool"
    package = root / "base/notes_tool"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (root / "pyproject.toml").write_text(
        '[project]\nname = "notes-tool"\n[tool.setuptools]\npackages = ["notes_tool"]\n'
    )
    check(root, capsys, 0)

    for relative in ("src/notes_tool", "notes_tool"):
        legacy_package = root / relative
        legacy_package.mkdir(parents=True)
        (legacy_package / "__init__.py").write_text("")
    assert {v["path"] for v in check(root, capsys, 1)["violations"]} == {"src", "notes_tool"}


def test_layout_suggests_project_names_and_enforces_child_names(capsys, tmp_path):
    root = tmp_path / "CS769"
    for relative in ("tasks/ranking/ordering", "datasets/sample200", "models/classifier2"):
        (root / relative).mkdir(parents=True)
    assert {v["rule"] for v in check(root, capsys, 0)["suggestions"]} == {"project_name"}
    for name in ("Context", "ContextMemoryOutputReport", "NLPGraph", "contextMemory"):
        root = root.rename(root.with_name(name))
        assert {v["rule"] for v in check(root, capsys, 0)["suggestions"]} == {"project_name"}

    root = root.rename(root.with_name("ContextMemory"))
    assert check(root, capsys, 0)["suggestions"] == []

    named_root = root.with_name("ContextMemoryProject")
    root.rename(named_root)
    check(named_root, capsys, 0)
    invalid = {"tasks/ranking/ordering2": "name_digits", "tasks/ranking/nlp": "name_english_word",
               "tasks/ranking/ordering/merge2.py": "name_digits",
               "tests/test_nlp.py": "name_english_word"}
    (named_root / "tasks/ranking/ordering2").mkdir()
    (named_root / "tasks/ranking/nlp").mkdir()
    (named_root / "tasks/ranking/ordering/merge2.py").touch()
    (named_root / "tests").mkdir()
    (named_root / "tests/test_nlp.py").touch()
    assert {v["path"]: v["rule"] for v in check(named_root, capsys, 1)["violations"]} == invalid


def test_recovered_python_packages_preserve_module_names(capsys, tmp_path):
    root = tmp_path / "Example"
    path = root / "tmp/restored_runs" / ("a" * 32) / "tasks/example/__init__.py"
    path.parent.mkdir(parents=True)
    path.touch()
    check(root, capsys, 0)
    for directory in ("tmp/local_notes", "tmp/restored_runs/unregistered/tasks"):
        invalid = root / directory / "__init__.py"
        invalid.parent.mkdir(parents=True)
        invalid.touch()
    assert len(check(root, capsys, 1)["violations"]) == 2
