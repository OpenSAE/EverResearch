"""Test saved-run validation through the public CLI.

The fixture uses small generated records to cover migration errors without
requiring a trained model or research data.
"""


import json
from pathlib import Path
import shutil

import yaml

from harness.cli import main


def prepare_saved_runs(root):
    for path in ("datasets/cub200", "models/small_cnn", "tasks/classification"):
        (root / path).mkdir(parents=True)
    for study, execution_name in (
        ("scratch_baseline", "scratch_training"),
        ("pretrained_model", "pretrained_training"),
        ("offline_check", "offline_validation"),
    ):
        run = root / "experiment/cub200/small_cnn/classification" / study / execution_name
        config = {
            "dataset": {"name": "cub200"},
            "model": {"name": "small_cnn"},
            "task": {"name": "classification"},
        }
        outputs = {
            "model": "artifacts/model.pt",
            "evaluation": "reports/evaluation.json",
            "precheck": "reports/precheck.json",
        }
        manifest = {
            "effective_config": "config.yaml",
            "configuration": config,
            "run_id": "20261119T013844Z-a54f302c",
            "execution_name": execution_name,
            "subname": study,
            "status": "succeeded",
            "outputs": outputs,
        }
        (run / "metadata").mkdir(parents=True)
        (run / "artifacts").mkdir()
        (run / "reports").mkdir()
        (run / "config.yaml").write_text(yaml.safe_dump(config))
        (run / "metadata/manifest.json").write_text(json.dumps(manifest))
        (run / outputs["model"]).write_bytes(b"fixture")
        (run / outputs["evaluation"]).write_text('{"accuracy": 0.5}')
        (run / outputs["precheck"]).write_text('{"samples_checked": 4}')


def test_experiment_check_accepts_saved_runs_and_detects_migration_errors(tmp_path, capsys):
    root = tmp_path / "BirdClassification"
    prepare_saved_runs(root)
    command = ["projects", "experiment", "check", str(root)]

    assert main(command) == 0
    assert json.loads(capsys.readouterr().out)["runs"] == 3

    study = root / "experiment/cub200/small_cnn/classification/scratch_baseline"
    run = next(path for path in study.iterdir() if path.is_dir())
    model = run / "artifacts/model.pt"
    model.rename(model.with_name("saved_model.pt"))
    config = run / "config.yaml"
    config.write_text(config.read_text().replace("name: small_cnn", "name: other_model"))
    historical = study.with_name("historical_results") / "artifacts"
    historical.mkdir(parents=True)
    shutil.copyfile(run / "reports/evaluation.json", historical / "evaluation.json")

    assert main(["projects", "layout", "check", str(root)]) == 0
    capsys.readouterr()
    assert main(command) == 1
    report = json.loads(capsys.readouterr().out)
    assert {item["rule"] for item in report["violations"]} == {
        "config_mismatch", "output_unlisted", "output_missing", "run_identity", "run_manifest",
    }

    model.with_name("saved_model.pt").rename(model)
    manifest_path = run / "metadata/manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["outputs"]["model"] = "artifacts/other_model.pt"
    manifest_path.write_text(json.dumps(manifest))
    assert main(command) == 1
    assert "output_name" in {item["rule"] for item in json.loads(capsys.readouterr().out)["violations"]}


def test_precheck_check_uses_valid_runs_and_requires_failed_gate_to_block(tmp_path, capsys):
    root = tmp_path / "project"
    prepare_saved_runs(root)
    results = root / "experiment/cub200/small_cnn/classification"
    passed = next(path for path in (results / "scratch_baseline").iterdir() if path.is_dir())
    rejected = next(path for path in (results / "pretrained_model").iterdir() if path.is_dir())
    passed_path = passed / "metadata/manifest.json"
    rejected_path = rejected / "metadata/manifest.json"
    success_record = json.loads(passed_path.read_text())
    success_record.update(formal_started=True, precheck_seconds=2.5)
    passed_path.write_text(json.dumps(success_record))
    precheck_report = passed / success_record["outputs"]["precheck"]
    precheck_report.write_text(json.dumps({"samples_checked": 4}))

    failure_record = json.loads(rejected_path.read_text())
    for filename in failure_record["outputs"].values():
        (rejected / filename).unlink()
    failure_record.update(
        formal_started=False,
        status="failed",
        outputs={},
        diagnostics=[{"stage": "automatic_precheck", "message": "Incompatible input shape"}],
    )
    rejected_path.write_text(json.dumps(failure_record))

    command = [
        "projects", "precheck", "check", str(root), str(passed), str(rejected),
        "--max-samples", "4",
    ]
    assert main([*command, "--max-seconds", "3"]) == 0
    assert json.loads(capsys.readouterr().out)["violations"] == []

    failure_record["formal_started"] = True
    rejected_path.write_text(json.dumps(failure_record))
    assert main([*command, "--max-seconds", "2"]) == 1
    assert {item["rule"] for item in json.loads(capsys.readouterr().out)["violations"]} == {
        "precheck_duration", "precheck_blocking",
    }

    precheck_report.write_text(json.dumps({"samples_checked": 5}))
    assert main([*command, "--max-seconds", "3"]) == 1
    assert "precheck_samples" in {
        item["rule"] for item in json.loads(capsys.readouterr().out)["violations"]
    }

    precheck_report.unlink()
    assert main([*command, "--max-seconds", "3"]) == 1
    assert "output_missing" in {
        item["rule"] for item in json.loads(capsys.readouterr().out)["violations"]
    }


def test_experiment_paths_reject_time_and_opaque_names_at_any_depth(tmp_path, capsys):
    root = tmp_path / "BirdClassification"
    prepare_saved_runs(root)
    study = root / "experiment/cub200/small_cnn/classification/scratch_baseline"
    run = study / "scratch_training"
    (run / "reports/report_2026-11-24.csv").touch()
    (run / "artifacts/model_deadbeef.pt").touch()
    (run / "logs").mkdir()
    (run / "logs/xkq.log").touch()
    dated = study / "20261124T005700.226377Z-e9e662d4"
    run.rename(dated)

    for command in ("layout", "experiment"):
        assert main(["projects", command, "check", str(root)]) == 1
        violations = json.loads(capsys.readouterr().out)["violations"]
        names = {Path(item["path"]).name for item in violations
                 if item["rule"] in {"experiment_name", "name_english_word"}}
        assert dated.name in names
        assert {"report_2026-11-24.csv", "model_deadbeef.pt", "xkq.log"} <= names

def test_experiment_accepts_study_and_named_execution_paths(tmp_path, capsys):
    root = tmp_path / "BirdClassification"
    prepare_saved_runs(root)
    tree = root / "experiment/cub200/small_cnn/classification"
    study = tree / "scratch_baseline"
    run = study / "scratch_training"
    executions = study / "executions"
    executions.mkdir()
    run.rename(executions / run.name)

    study = tree / "offline_check"
    run = study / "offline_validation"
    manifest_path = run / "metadata/manifest.json"
    manifest = json.loads(manifest_path.read_text())
    del manifest["execution_name"]
    manifest_path.write_text(json.dumps(manifest))
    for entry in run.iterdir():
        entry.rename(study / entry.name)
    run.rmdir()

    for command in ("layout", "experiment"):
        assert main(["projects", command, "check", str(root)]) == 0
        assert json.loads(capsys.readouterr().out)["violations"] == []


def test_registered_aliases_scientific_names_and_log_protocol(tmp_path):
    from harness.core.layout import check_layout
    from harness.core.experiment import check_experiment
    root = tmp_path / "MappingProject"
    for folder in ("datasets/sample", "models/mapping", "tasks/mapping", "scripts/mapping", "scripts/fig2"):
        (root / folder).mkdir(parents=True)
    (root / "models/plugins.py").write_text(
        'raise AssertionError("do not import")\nfor name in ("xqzv", "yzfk"):\n    register_model(name, handler)\n')
    for name in ("mapping/xqzv.py", "mapping/requirements.txt", "fig2/__main__.py",
                 "fig2/paper.mplstyle", "fig2/fig2d_malat1.py"):
        (root / "scripts" / name).touch()
    run = root / "experiment/sample/xqzv/mapping/parameter_comparison/executions/seed-1"
    for folder in ("metadata", "artifacts/batch_size_2048", "logs/tensorboard", ".hydra"):
        (run / folder).mkdir(parents=True)
    (run / ".hydra/config.yaml").touch()
    (run / "logs/tensorboard/events.out.tfevents.1795178054.host.123.0").touch()
    (run / "metadata/config.json").write_text(json.dumps(dict(dataset="sample", model="xqzv", task="mapping")))
    output = "artifacts/batch_size_2048/slice_78_ig.npz"
    (run / output).touch()
    manifest = dict(run_id="one", subname="parameter_comparison", execution_name="seed-1",
                    status="succeeded", effective_config="metadata/config.json", outputs={"slice_78_ig":output})
    (run / "metadata/manifest.json").write_text(json.dumps(manifest))
    for check in (check_layout, check_experiment):
        assert check(root)["violations"] == []
    (root / "models/plugins.py").write_text("")
    assert check_experiment(root)["summary"]["by_rule"] == {"run_identity": 1, "name_english_word": 1}
    assert check_layout(root)["summary"]["groups"][0]["count"] > 5
    manifest["outputs"] = {"mismatch":output}
    (run / "metadata/manifest.json").write_text(json.dumps(manifest))
    assert check_experiment(root)["summary"]["by_rule"] == {"run_identity":1, "output_name":1, "name_english_word":1}


def test_shared_parent_preserves_legacy_discovery_and_failed_evidence(tmp_path):
    from harness.core.experiment import check_experiment
    root = tmp_path / "SampleProject"
    prepare_saved_runs(root)
    task = root / "experiment/cub200/small_cnn/classification"
    (task / "metadata").mkdir()
    run = task / "seed_comparison/executions/seed_42"
    run.mkdir(parents=True)
    (run / "config.json").write_text("{}")
    (run / "completed.json").write_text("{}")
    report = check_experiment(root)
    assert report["runs"] == 4
    assert report["summary"]["by_rule"] == {"shared_results":1, "run_manifest":1}
    assert len(report["migration_review"]) == 1
    (run / "manifest.json").write_text(json.dumps(dict(status="failed", effective_config="missing.yaml")))
    counts = check_experiment(root)["summary"]["by_rule"]
    assert counts["effective_config"] == 1 and "outputs" not in counts


def test_inline_output_groups_and_member_integrity(tmp_path):
    from harness.core.experiment import check_experiment
    from hashlib import sha256
    root = tmp_path / "SampleProject"
    prepare_saved_runs(root)
    run = root / "experiment/cub200/small_cnn/classification/scratch_baseline/scratch_training"
    path = run / "metadata/manifest.json"
    manifest = json.loads(path.read_text())
    group = {}
    for name in ("fold_1", "fold_2", "batch_size_2048"):
        member = f"artifacts/{name}/best.ckpt"
        (run / member).parent.mkdir()
        (run / member).write_bytes(b"weights")
        group[member] = sha256(b"weights").hexdigest()
    manifest["output_groups"] = {"weights":group}
    path.write_text(json.dumps(manifest))
    assert check_experiment(root)["passed"]
    (run / member).write_bytes(b"changed")
    assert "output_group" in check_experiment(root)["summary"]["by_rule"]
    assert "output_unlisted" not in check_experiment(root)["summary"]["by_rule"]
    (run / member).unlink()
    (run / member).symlink_to(run / "artifacts/model.pt")
    assert "output_group" in check_experiment(root)["summary"]["by_rule"]
