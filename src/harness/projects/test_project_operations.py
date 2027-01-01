"""Protect the full-fledged in-house operation of shared skills, resource start-up and structural results.

Validate the official command interface using the newly created project directory, interpreter environment and example page.
"""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile

import pytest

from harness.cli import main


SEARCH_PARAGRAPH = 'Start with known registrations and explicit paths when locating a project, command, or configuration. When you need a broader search, list the immediate directories first and pick specific paths. Limit routine recursive searches to active source material. Search local workspace output, historical snapshots, experiment results, or caches by explicitly naming the required files or directories and limiting the output.'


@pytest.fixture
def workspace(tmp_path):
    root = tmp_path / "central"
    project = tmp_path / "project"
    skill = root / ".agents/skills/example"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("# Example\n")
    project.mkdir()
    return root, project, skill


@pytest.fixture
def command(workspace, capsys):
    root, project, _ = workspace

    def invoke(*args, expected=0):
        assert main(["projects", "--harness-root", str(root), *args]) == expected
        capture = capsys.readouterr()
        return json.loads(capture.out) if capture.out and expected == 0 else capture.err

    invoke("register", "example", "--path", str(project))
    return invoke


def test_shared_skills_preserve_project_content(command, workspace):
    root, project, central_skill = workspace
    own = project / ".agents/skills/local"
    own.mkdir(parents=True)
    (own / "SKILL.md").write_text("# Project-owned skill\n")
    legacy_link = own.parent / "example"
    legacy_link.symlink_to(central_skill, target_is_directory=True)
    legacy_guide = own.parent / "researchharness/SKILL.md"
    legacy_guide.parent.mkdir()
    legacy_guide.write_bytes(Path(__file__).with_name("researchharness.skill.md.in").read_bytes())
    agents = project / "AGENTS.md"
    agents.write_text("# Project instructions\n")
    client = project / ".codex/config.toml"
    client.parent.mkdir()
    client.write_text("# Existing client settings\n")
    linked = command("apply", "example")
    assert linked["skills"] == {"example": True}
    assert command("project", "status", str(project))["mode"] == "legacy"
    assert command("project", "status", str(project))["state"] == "managed"
    assert Path(linked["shared_skill_directory"]) == central_skill.parent
    assert not legacy_link.is_symlink()
    assert not legacy_guide.exists()
    assert "../central/.agents/skills/example/SKILL.md" in agents.read_text()
    agents.write_text(agents.read_text().replace("everresearch:", "researchharness:"))
    assert command("project", "status", str(project))["state"] == "managed"
    command("apply", "example")
    assert agents.read_text().count("<!-- everresearch:projects -->") == 1
    assert "<!-- researchharness:projects -->" not in agents.read_text()
    assert agents.read_text().count(SEARCH_PARAGRAPH) == 1
    assert agents.read_text().startswith("# Project instructions\n")
    disabled = command("set", "example", "--skills", "off")
    assert disabled["skills"] == {}
    assert command("project", "status", str(project))["state"] == "unmanaged"
    assert disabled["maintenance_guide"] is None
    assert disabled["shared_skill_directory"] is None
    assert "../central" not in agents.read_text()
    assert agents.read_text().count(SEARCH_PARAGRAPH) == 1
    assert (root / "src/project/maintained/example/project.yaml").is_file()
    assert (own / "SKILL.md").read_text() == "# Project-owned skill\n"
    assert client.read_text() == "# Existing client settings\n"


def test_legacy_project_records_remain_readable(command, workspace):
    root, _, _ = workspace
    old = root / "src/project/example"
    old.mkdir(parents=True)
    (old / "project.yaml").write_text("project_id: example\nskills: false\n")
    (old / "resources.json").write_text('{"data": {}, "python": null}')
    saved = {"skills": False, "lightweight_checks": False}
    assert command("status", "example")["settings"] == saved
    assert command("resources", "example") == {"data": {}, "python": None}
    current = root / "src/project/maintained/example"
    current.parent.mkdir()
    old.rename(current)
    assert command("status", "example")["settings"] == saved
    assert command("resources", "example") == {"data": {}, "python": None}


@pytest.mark.parametrize("custom_skill_directory", [False, True])
def test_apply_routes_maintenance_and_persists_check_authorization(
    command, workspace, custom_skill_directory,
):
    root, project, _ = workspace
    operations = root / "src/harness/projects/operations.md"
    operations.parent.mkdir(parents=True)
    operations.write_bytes(Path(__file__).with_name("operations.md").read_bytes())
    for name in (
        "maintain-dataset", "maintain-conf", "maintain-github", "maintain-huggingface",
        "maintain-optional", "extract-structure",
    ):
        skill = root / ".agents/skills" / name
        skill.mkdir()
        (skill / "SKILL.md").write_text(f"# {name}\n")
    if custom_skill_directory:
        owned = project / "skills"
        owned.mkdir()
        (project / ".agents").mkdir()
        (project / ".agents/skills").symlink_to(owned, target_is_directory=True)
    settings = root / "src/project/maintained/example/project.yaml"
    settings.parent.mkdir(parents=True)
    settings.write_text("# Existing settings\nproject_id: example\nskills: true\n")
    agents = project / "AGENTS.md"
    agents.write_text("# Existing project instructions\n")

    assert command("apply", "example")["settings"]["lightweight_checks"] is False
    text = agents.read_text()
    assert "../central/.agents/skills/maintain-dataset/SKILL.md" in text
    assert "../central/.agents/skills/maintain-conf/SKILL.md" in text
    delivery = next(row for row in text.splitlines() if "deliver a project file for download" in row)
    assert "../central/.agents/skills/maintain-optional/SKILL.md" in delivery
    assert "operations.md#deliver-project-files" in text
    assert not (project / ".agents/researchharness-skills").exists()
    assert "maintain-model" not in text
    assert "Lightweight follow-up checks follow the task authorization" in text
    assert "Before starting a listed task, read and follow the linked skill." in text
    assert text.index("| When the user asks to… |") < text.index("| Operation | Project location |")
    assert "Compare with GitHub, push, open a PR" in text
    assert "publish a Hub dataset" in text
    assert "Explain the structure of a paper or codebase" in text
    sections = re.findall(r'\]\(<([^>]+/operations\.md)#([a-z-]+)>\)', text)
    assert len(sections) == 15
    for path, anchor in sections:
        assert (project / path).resolve() == operations
        assert f'<a id="{anchor}"></a>' in operations.read_text()

    applied = command("apply", "example", "--lightweight-checks", "on")
    assert applied["settings"] == applied["last_applied_settings"] == {
        "skills": True, "lightweight_checks": True,
    }
    assert "Lightweight follow-up checks are enabled" in agents.read_text()
    assert "rh projects layout check" in agents.read_text()
    assert "Run one structure check for each state of the project tree" in agents.read_text()
    assert settings.read_text().startswith("# Existing settings\n")
    assert "lightweight_checks: true" in settings.read_text()
    assert command("apply", "example")["last_applied_settings"]["lightweight_checks"] is True
    command("set", "example", "--skills", "off")
    assert "Daily maintenance and lightweight checks" not in agents.read_text()
    command("set", "example", "--skills", "on")
    assert "Lightweight follow-up checks are enabled" in agents.read_text()
    command("apply", "example", "--lightweight-checks", "off")
    assert "Lightweight follow-up checks follow the task authorization" in agents.read_text()
    assert agents.read_text().startswith("# Existing project instructions\n")
    assert agents.read_text().count("<!-- everresearch:projects -->") == 1


def test_project_mode_reads_central_originals_only_online(command, workspace):
    root, project, central_skill = workspace
    shutil.copytree(
        Path(__file__).parents[1], root / "src/harness",
        ignore=shutil.ignore_patterns("templates", "__pycache__"),
    )
    command("setup-maintenance", str(project), "--online")
    instructions = (project / "AGENTS.md").read_text()
    assert instructions.count(SEARCH_PARAGRAPH) == 1
    assert instructions.index(SEARCH_PARAGRAPH) < instructions.index("## Maintain this checkout")
    assert "including read-only planning" in instructions
    assert "open this project's maintenance guide and the matching skill before reading project files" in instructions
    assert "For a walkthrough or diagram of this codebase" in instructions
    command("apply", "example")
    assert (project / "AGENTS.md").read_text() == instructions
    launcher = project / ".everresearch/maintain.py"
    mode = launcher.parent / "mode.toml"
    connection = launcher.parent / "online/connection.json"

    def status():
        return subprocess.run(
            [sys.executable, "-IS", str(launcher), "status"], cwd=project,
            text=True, capture_output=True,
        )

    result = status()
    assert result.returncode == 0, result.stderr
    selected, guide_path = result.stdout.splitlines()
    assert command("project", "status", str(project)) == {
        "path": str(project), "state": "managed", "mode": "online", "guide": guide_path,
    }
    guide = Path(guide_path)
    assert selected == "online"
    assert guide.is_relative_to(root)
    skill_path = re.search(r"\]\(([^)]+/example/SKILL\.md)\)", guide.read_text())[1]
    assert (guide.parent / skill_path).resolve() == central_skill / "SKILL.md"
    assert list(connection.parent.iterdir()) == [connection]
    assert not (project / ".agents").exists()

    original = mode.read_text()
    original_connection = connection.read_text()
    mode.write_text("enabled = false\n")
    connection.write_text("unreadable connection")
    result = status()
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "offline", str(launcher.parent / "offline/operations.md"),
    ]
    offline_guide = Path(result.stdout.splitlines()[1]).read_text()
    assert "read the named skill before any remote write" in offline_guide
    assert "`maintain-github` | [GitHub publishing](#publishing)" in offline_guide
    assert "`maintain-conf` | [Configuration](#conf)" in offline_guide
    assert "`maintain-optional` | [Tests and scripts](#tests-scripts), [project downloads](#deliver-project-files)" in offline_guide
    assert '<a id="deliver-project-files"></a>' in offline_guide
    assert command("status", "example")["shared_skill_directory"] is None
    assert not list(project.rglob("SKILL.md"))
    (project / "data").mkdir()
    report = subprocess.run(
        [sys.executable, "-IS", str(launcher), "check"], cwd=project,
        text=True, capture_output=True,
    )
    assert report.returncode == 1, report.stderr
    assert {"path": "data", "rule": "root_directory"} in json.loads(report.stdout)["violations"]

    mode.write_text(original)
    assert command("project", "status", str(project))["state"] == "unavailable"
    result = status()
    assert result.returncode == 2
    assert "Online maintenance is unavailable" in result.stderr
    assert not result.stdout

    connection.write_text(original_connection)
    result = status()
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["online", str(guide)]
    assert (project / "AGENTS.md").read_text() == instructions


def test_standalone_setup_preserves_project_instructions(command, workspace):
    from harness.projects.setup_backup import LARGE_FILE_BYTES

    _, project, central_skill = workspace
    agents = project / "AGENTS.md"
    original = "# Project instructions\n\nLocal working rules.\n"
    agents.write_text(original)
    assert command("project", "status", str(project)) == {
        "path": str(project), "state": "unmanaged", "mode": None, "guide": None,
    }
    assert list(project.iterdir()) == [agents]
    ignore = project / ".gitignore"
    ignore.write_text("# Existing ignore rules\n")
    legacy = project / ".agents/skills/example"
    legacy.parent.mkdir(parents=True)
    legacy.symlink_to(central_skill, target_is_directory=True)
    project_files = {
        "train.py": b"print('train')\n",
        "eval.py": b"print('eval')\n",
        "configs/default.yaml": b"batch_size: 4\n",
        "src/model.py": b"class Probe: pass\n",
        "utils/data.py": b"def load(): return []\n",
        "doc/README.md": b"# Local research notes\n",
        ".editorconfig": b"root = true\n",
    }
    skipped = (
        ".git/config", ".scratch/private.py", "venv/train.py", "node_modules/example.js",
        "__pycache__/model.pyc", "runtime/python_env/pyvenv.cfg", "runtime/python_env/train.py",
    )
    for name, content in {**project_files, **dict.fromkeys(skipped, b"skip")}.items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    data = project / "data"
    data.mkdir()
    for name in ("small.npy", "photo.JPG", "weights.pt", "samples.zip", "audio.wav", "video.mp4"):
        (data / name).write_bytes(b"data")
    large = project / "artifact.blob"
    with large.open("wb") as stream:
        stream.truncate(LARGE_FILE_BYTES + 1)
    setup = command("setup-maintenance", str(project))
    assert setup["mode"] == "offline"
    archive = project / ".everresearch/backups/initial-setup.tar.gz"
    assert Path(setup["backup"]) == archive
    original_backup = archive.read_bytes()
    with tarfile.open(archive) as bundle:
        assert bundle.extractfile("files/AGENTS.md").read().decode() == original
        assert bundle.extractfile("files/.gitignore").read() == b"# Existing ignore rules\n"
        manifest = json.load(bundle.extractfile("manifest.json"))
        assert set(manifest["files"]) == {*project_files, "AGENTS.md", ".gitignore"}
        for name, content in project_files.items():
            assert bundle.extractfile(f"files/{name}").read() == content
        assert {item["path"]: item["size_bytes"] for item in manifest["large_files"]} == {
            large.name: LARGE_FILE_BYTES + 1,
            **{f"data/{item.name}": 4 for item in data.iterdir()},
        }
        assert f"files/{large.name}" not in bundle.getnames()
        assert manifest["links"] == {".agents/skills/example": str(central_skill)}
        assert ".everresearch/mode.toml" in manifest["created_paths"]
    assert "/.everresearch/backups/" in ignore.read_text().splitlines()
    assert not legacy.is_symlink()
    generated = agents.read_text()
    launcher = project / ".everresearch/maintain.py"
    launcher.write_text("raise AssertionError('status must not run project code')\n")
    report = command("project", "status", str(project))
    assert report["state"] == "managed"
    assert report["mode"] == "offline"
    assert report["guide"] == str(launcher.parent / "offline/operations.md")
    assert generated.endswith(original)
    assert generated.index("Mandatory for every agent") < generated.index(original)
    assert generated.count(SEARCH_PARAGRAPH) == 1
    (archive.parent / "initial-setup.tar.lock").touch()
    assert command("setup-maintenance", str(project))["backup"] is None
    assert list(archive.parent.iterdir()) == [archive]
    assert archive.read_bytes() == original_backup
    assert agents.read_text() == generated
    (launcher.parent / "offline/operations.md").unlink()
    assert command("project", "status", str(project))["state"] == "unavailable"


def test_retried_setup_keeps_the_original_backup(command, workspace, monkeypatch):
    from harness.projects import manage

    _, project, _ = workspace
    agents = project / "AGENTS.md"
    agents.write_bytes(b"# Original\n")
    save_bytes = manage.save_bytes

    def interrupt(path, *args, **kwargs):
        if path == agents:
            raise OSError("Interrupted setup")
        return save_bytes(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(manage, "save_bytes", interrupt)
        assert "Interrupted setup" in command("setup-maintenance", str(project), expected=1)
    archive = project / ".everresearch/backups/initial-setup.tar.gz"
    before_retry = archive.read_bytes()
    assert not (project / ".everresearch/mode.toml").exists()
    agents.write_bytes(b"# Edited before retry\n")
    assert Path(command("setup-maintenance", str(project))["backup"]) == archive
    assert archive.read_bytes() == before_retry
    assert agents.read_bytes().endswith(b"# Edited before retry\n")


def test_initial_backup_prioritizes_project_source_under_the_total_limit(command, workspace, monkeypatch):
    from harness.projects import setup_backup

    _, project, _ = workspace
    monkeypatch.setattr(setup_backup, "BACKUP_BUDGET_BYTES", 18)
    (project / "first.misc").write_bytes(b"a" * 15)
    (project / "model.py").write_bytes(b"pass   \n")
    (project / "config.yml").write_bytes(b"value: 1")
    (project / "report.md").write_bytes(b"report")
    result = command("setup-maintenance", str(project))
    archive = Path(result["backup"])
    with tarfile.open(archive) as bundle:
        manifest = json.load(bundle.extractfile("manifest.json"))
        assert manifest["files"] == ["config.yml", "model.py"]
        assert sum(item.size for item in bundle if item.name.startswith("files/")) == 16
        assert manifest["large_files"] == [
            {"path": "report.md", "size_bytes": 6}, {"path": "first.misc", "size_bytes": 15},
        ]


def test_run_uses_bound_python_data_and_project(command, workspace, tmp_path):
    _, project, _ = workspace
    data = tmp_path / "data" / "dataset with spaces"
    data.mkdir(parents=True)
    python = tmp_path / "env/bin/python"
    python.parent.mkdir(parents=True)
    python.symlink_to(sys.executable)
    (python.parent.parent / "pyvenv.cfg").write_text(
        f"home = {Path(sys.executable).resolve().parent}\ninclude-system-site-packages = false\n"
    )
    script = project / "check.py"
    result = project / "observed.json"
    script.write_text(
        "import json, os, pathlib, sys\n"
        "pathlib.Path('observed.json').write_text(json.dumps({"
        "'cwd': os.getcwd(), 'data': sys.argv[1], 'env': os.environ['PROJECT_DATA'],"
        " 'python': sys.executable, 'prefix': sys.prefix}))\n"
    )
    assert "workspace data root" in command("bind", "example", "--data", f"main={project}", expected=1)
    command("bind", "example", "--python", str(python), "--data", f"main={data}")
    assert command("list") == [
        {"project": "example", "path": str(project), "data": {"main": str(data)}, "python": str(python)}
    ]
    command("run", "--env", "PROJECT_DATA={data:main}", "example", "--",
            "check.py", "{data:main}")
    assert json.loads(result.read_text()) == {
        "cwd": str(project), "data": str(data), "env": str(data), "python": str(python),
        "prefix": str(python.parent.parent),
    }
    assert "missing" in command("run", "example", "--", "check.py", "{data:missing}", expected=1)
    command("bind", "example", "--clear-python", "--remove-data", "main")
    assert command("resources", "example") == {"data": {}, "python": None}


def test_review_pins_export_and_keeps_other_versions_selectable(command, tmp_path):
    html = tmp_path / "index.html"
    first = b"<!doctype html><title>First export</title>"
    html.write_bytes(first)
    add = ("structure", "add", "example", str(html))
    a = command(*add, "--revision", "commit-a", "--scope", "project root")
    assert Path(a["page"]).parts[-7:-3] == ("src", "project", "maintained", "example")
    html.write_text("<!doctype html><title>Second export</title>")
    b = command(*add, "--revision", "commit-b", "--scope", "src")
    assert Path(a["page"]).read_bytes() == first
    assert b["review"] is None
    result = command("structure", "review", "example", a["id"], "--decision", "approved")
    assert result["review"]["sha256"] == a["sha256"]
    assert [item["id"] for item in command("structure", "list", "example")] == [b["id"], a["id"]]
    Path(a["page"]).write_text("changed")
    assert "inconsistent" in command("structure", "show", "example", a["id"], expected=1)


def test_first_online_setup_registers_checkout_and_identifies_legacy_mode(command, workspace):
    root, project, _ = workspace
    other = project.parent / "FreshCheckout"
    old = other / ".researchharness/mode.json"
    old.parent.mkdir(parents=True)
    old.write_text('{"mode": "intensive"}\n')
    assert "An older mode.json was found" in command("project", "status", str(other))["reason"]
    result = command("setup-maintenance", str(other), "--online")
    assert result["attached"] and result["mode"] == "online"
    connection = json.loads((other / ".everresearch/online/connection.json").read_text())
    assert connection["project_id"] == "freshcheckout"
    assert connection["python"] == sys.executable
    assert old.read_text() == '{"mode": "intensive"}\n'

    collision = root.parent / "other" / other.name
    collision.mkdir(parents=True)
    error = command("setup-maintenance", str(collision), "--online", expected=1)
    assert "already registered at a different path" in error
    assert command("status", "freshcheckout")["path"] == str(other)


def test_legacy_offline_mode_migrates_to_current_path(command, workspace):
    _, project, _ = workspace
    legacy = project / ".researchharness/mode.toml"
    legacy.parent.mkdir()
    legacy.write_text("enabled = false\n")
    agents = project / "AGENTS.md"
    agents.write_text(
        "ResearchHarness gives this project maintenance skills.\n"
        "Connect to ResearchHarness.\n"
        "The old checkout is at /projects/ResearchHarness.\n"
        "The historical guide is ResearchHarness.md.\n\n"
        "<!-- researchharness:mode -->\nRead `.researchharness/mode.toml`.\n"
        "<!-- /researchharness:mode -->\n"
        "\n## Original project and template layout\n\nOriginal source notes.\n"
    )
    result = command("setup-maintenance", str(project))
    current = project / ".everresearch/mode.toml"
    assert result["mode"] == "offline"
    assert current.read_text().endswith("enabled = false\n")
    assert legacy.read_text() == "enabled = false\n"
    assert "EverResearch gives this project maintenance skills." in agents.read_text()
    assert "Connect to EverResearch." in agents.read_text()
    assert "/projects/ResearchHarness" in agents.read_text()
    assert "ResearchHarness.md" in agents.read_text()
    assert agents.read_text().count("<!-- everresearch:mode -->") == 1
    assert "<!-- researchharness:mode -->" not in agents.read_text()
    assert "## Original project and template layout\n\nOriginal source notes." in agents.read_text()
    assert command("project", "status", str(project))["state"] == "managed"
    assert command("setup-maintenance", str(project))["backup"] is None


def test_registered_check_uses_bound_runtime(command, workspace, monkeypatch):
    from types import SimpleNamespace

    from harness.projects import manage

    root, project, _ = workspace
    bundle = root / "src/harness/projects"
    bundle.mkdir(parents=True)
    (bundle / "operations.md").touch()
    (root / "src/harness/cli.py").touch()
    command("setup-maintenance", str(project), "--online")
    selected = sys.executable
    monkeypatch.setattr(sys, "executable", str(root / "different-python"))
    command("apply", "example")
    connection = json.loads((project / ".everresearch/online/connection.json").read_text())
    assert connection["python"] == selected
    calls = []

    def invoke(arguments, *, cwd, env):
        calls.append((arguments, cwd, env))
        return SimpleNamespace(returncode=5)

    monkeypatch.setattr(manage.subprocess, "run", invoke)
    args = SimpleNamespace(harness_root=str(root), strict=False, json=True)
    assert manage.check_with_registered_runtime(project, args) == 5
    arguments, cwd, env = calls[0]
    assert arguments[0] == selected
    assert arguments[-4:] == ["project", "check", str(project), "--json"]
    assert cwd == project
    assert env[manage.BOUND_RUNTIME] == str(project)


def test_online_launcher_reads_mode_without_tomllib(tmp_path, monkeypatch):
    from harness.projects.standalone import maintain

    monkeypatch.setattr(maintain, "DIRECTORY", tmp_path)
    monkeypatch.setattr(maintain, "tomllib", None)
    mode = tmp_path / "mode.toml"
    mode.write_text("# Generated setting\nenabled = true # Online\n")
    assert maintain.enabled() is True
    mode.write_text("enabled = false\n")
    assert maintain.enabled() is False
    mode.write_text("enabled = false\nanother = true\n")
    with pytest.raises(ValueError, match="Set enabled"):
        maintain.enabled()


@pytest.fixture
def gated(command, workspace):
    _, root, _ = workspace
    command("setup-maintenance", str(root))

    def launch(*args, expected=0):
        result = subprocess.run(
            [sys.executable, "-IS", ".everresearch/maintain.py", *args], cwd=root,
            text=True, capture_output=True, timeout=12,
        )
        assert result.returncode == expected, (result.stdout[-500:], result.stderr)
        if args[0] == "begin" and not expected:
            return result.stdout.split("Operation: ")[-1].strip()
        return result.stdout if not expected else result.stderr

    return root, launch


def test_operate_fails_closed_and_records_writes(gated):
    root, launch = gated
    if sys.platform != "linux":
        pytest.skip("Linux managed operations")
    args = ["maintain-tmp", "--purpose", "Remember labels", "--verify", "read back"]
    path = "tmp/check_labels/todo.txt"
    for invalid in ("todo.txt", "tmp/note.txt", "../outside", "tmp/check_labels/../../todo.txt",
                    "README.md", ".everresearch/commands.json", str(root / path)):
        launch("begin", *args, "--write", invalid, expected=2)
    op = launch("begin", *args, "--write", path)
    launch("write", op, "tmp/check_labels/other.txt", "--text", "wrong", expected=2)
    launch("write", op, path, "--text", "labels")
    assert (root / path).read_text() == "labels"
    assert "labels" in launch("read", op, path)
    launch("write", op, path, "--text", "second", expected=2)
    launch("finish", op, "--result", "verified")
    launch("read", op, path, expected=2)
    rows = [json.loads(line) for line in (root / ".everresearch/operations.jsonl").read_text().splitlines()]
    assert [row["event"] for row in rows if row["operation"] == op] == [
        "begin", "denied", "write", "written", "read", "denied", "finish", "denied"]
    assert not (root / "todo.txt").exists()
    assert not (root / "tmp/check_labels/other.txt").exists()


@pytest.mark.skipif(sys.platform != "linux", reason="Linux managed operations")
def test_operate_changed_file_links_and_broken_guide(gated):
    root, launch = gated
    args = ["maintain-optional", "--purpose", "edit", "--verify", "read", "--write", "README.md"]
    readme = root / "README.md"
    readme.write_text("before")
    op = launch("begin", *args)
    edit = ["write", op, "README.md", "--old", "before", "--text", "after"]
    launch(*edit, expected=2)
    launch("read", op, "README.md")
    readme.write_text("user edit")
    launch(*edit, expected=2)
    assert readme.read_text() == "user edit"
    readme.unlink()
    readme.symlink_to(root / "AGENTS.md")
    launch(*edit, expected=2)
    readme.unlink()
    readme.write_text("before")
    op = launch("begin", *args)
    launch("read", op, "README.md")
    launch("write", op, "README.md", "--old", "before", "--text", "after")
    assert readme.read_text() == "after"
    (root / ".everresearch/offline/operations.md").unlink()
    launch("read", op, "README.md", expected=2)
    launch("begin", *args, expected=2)


@pytest.mark.skipif(sys.platform != "linux", reason="Linux managed operations")
def test_agent_commands_have_exact_scope_and_descendant_write_restrictions(gated):
    root, launch = gated
    (root / "main.py").write_text("print('task=demo')\n")
    command = "python main.py --list-tasks"
    args = ["maintain-base", "--purpose", "inspect", "--verify", "task names", "--command"]
    launch("begin", *args, command + "; echo x", expected=2)
    launch("begin", "maintain-task", *args[1:], command, expected=2)
    launch("run", "0" * 32, command, expected=2)
    op = launch("begin", *args, command)
    launch("run", op, command + " --json", expected=2)
    import ctypes
    if ctypes.CDLL(None).syscall(444, 0, 0, 1) < 3:
        launch("run", op, command, expected=2)
        return
    assert launch("run", op, command).strip() == "task=demo"
    launch("run", op, command, expected=2)
    (root / "main.py").write_text(
        "import subprocess,sys\n"
        "subprocess.run([sys.executable, '-c', \"open('surprise', 'w')\"], check=True)\n"
    )
    op = launch("begin", *args, command)
    assert "PermissionError" in launch("run", op, command, expected=1)
    assert not (root / "surprise").exists()


def test_guard_denies_bypass_and_invalid_input(gated):
    from harness.projects import guard

    root, _ = gated
    config = guard.config(root)
    assert "PreToolUse" in config["hooks"]
    prefix = guard.prefix(root)

    def check(command, tool="Bash"):
        result = subprocess.run(
            [sys.executable, "-IS", guard.__file__, str(root)],
            input=json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool,
                              "tool_input": {"command": command}}),
            text=True, capture_output=True, check=True,
        )
        return json.loads(result.stdout)

    assert check(prefix + " status") == {}
    assert check(prefix + " verify abc experiment/results") == {}
    assert check(prefix + " restore abc") == {}
    assert check(prefix + " begin maintain-base --purpose 'list tasks' --verify 'names'") == {}
    for suffix in (" status && touch todo", " guide > todo", " read $(id)", " run x\nid",
                   " status; python main.py", " read `id`", " status | cat"):
        assert check(prefix + suffix)["hookSpecificOutput"]["permissionDecision"] == "deny"
    for tool in ("Bash", "apply_patch", "mcp__files__write"):
        assert check("python main.py --list-tasks", tool)["hookSpecificOutput"]["permissionDecision"] == "deny"


@pytest.mark.skipif(sys.platform != "linux", reason="Linux managed operations")
def test_host_request_is_not_a_shell(gated):
    from harness.projects import guard

    root, _ = gated

    def request(argv):
        return subprocess.run([sys.executable, "-IS", guard.__file__, str(root), "--request"],
                              input=json.dumps(argv), text=True, capture_output=True)

    assert request(["python", "main.py", "--list-tasks"]).returncode == 2
    assert request("echo hello > todo.txt").returncode == 2
    assert request(["begin", "maintain-task", "--write", "tasks/random.txt",
                    "--purpose", "test", "--verify", "read"]).returncode == 2
    assert not (root / "todo.txt").exists()
    path = "tmp/check_task/note.txt"
    result = request(["begin", "maintain-tmp", "--write", path, "--purpose", "test", "--verify", "read"])
    assert result.returncode == 0
    op = result.stdout.split("Operation: ")[-1].strip()
    assert request(["write", op, path, "--text", "check"]).returncode == 0
    assert (root / path).read_text() == "check"


@pytest.mark.skipif(sys.platform != "linux", reason="Linux managed operations")
def test_exact_trusted_command_limits_outputs(gated):
    import ctypes
    if ctypes.CDLL(None).syscall(444, 0, 0, 1) < 3:
        pytest.skip("requires Landlock ABI 3")
    import shlex
    root, launch = gated
    (root / "tmp/test_results").mkdir(parents=True)
    (root / "check.py").write_text(
        "from pathlib import Path\n"
        "Path('tmp/test_results/success').touch()\n"
        "Path('outside').touch()\n"
    )
    args = [sys.executable, "-IS", "check.py"]
    policy = [{"skill": "maintain-code", "argv": args, "outputs": ["tmp/test_results"]}]
    (root / ".everresearch/commands.json").write_text(json.dumps(policy))
    op = launch("begin", "maintain-code", "--purpose", "check", "--verify", "read",
                "--command", shlex.join(args))
    assert "PermissionError" in launch("run", op, shlex.join(args), expected=1)
    assert (root / "tmp/test_results/success").is_file()
    assert not (root / "outside").exists()


@pytest.mark.skipif(sys.platform != "linux", reason="Linux managed operations")
def test_host_identity_and_grant_are_checked_at_each_use(gated, monkeypatch):
    root, launch = gated
    monkeypatch.setenv("EVERRESEARCH_ACTOR", "first")
    monkeypatch.setenv("EVERRESEARCH_GRANT", json.dumps({"skills": ["maintain-tmp"]}))
    args = ["maintain-tmp", "--purpose", "remember", "--verify", "read back"]
    path = "tmp/note_task/todo.txt"
    launch("begin", *args, "--write", path, expected=2)
    monkeypatch.setenv("EVERRESEARCH_GRANT", json.dumps({"skills": ["maintain-tmp"], "files": [path]}))
    op = launch("begin", *args, "--write", path)
    monkeypatch.setenv("EVERRESEARCH_ACTOR", "second")
    launch("write", op, path, "--text", "wrong user", expected=2)
    monkeypatch.setenv("EVERRESEARCH_ACTOR", "first")
    monkeypatch.setenv("EVERRESEARCH_GRANT", "{}")
    launch("write", op, path, "--text", "revoked", expected=2)
    assert not (root / path).exists()


def test_backup_protects_uncommitted_text(gated):
    from hashlib import sha256
    root, launch = gated
    before = b"keep user edits\nold\n"
    (root / "README.md").write_bytes(before)
    op = launch("begin", "maintain-optional", "--write", "README.md",
                "--purpose", "Update help", "--verify", "Compare uncommitted content")
    launch("read", op, "README.md")
    launch("write", op, "README.md", "--old", "old", "--text", "current")
    previous = root / ".everresearch/backups" / sha256(before).hexdigest()
    assert previous.read_bytes() == before
    assert "keep user edits" in launch("read", op, "README.md")
    launch("finish", op, "--result", "diff and recovery copy verified")


@pytest.mark.parametrize("action,expected", [("success", 0), ("timeout", 124), ("cancel", 130)])
def test_bounded_job(gated, action, expected):
    import shlex
    import time
    root, launch = gated
    out = root / "experiment/session"
    out.mkdir(parents=True)
    program = root / "main.py"
    program.write_text("from pathlib import Path\nimport time\n"
                       "Path('experiment/session/out.txt').write_text('result')\n"
                       "time.sleep(" + ("0" if not expected else "6") + ")\n")
    argv = [sys.executable, "-B", "main.py"]
    cmd = shlex.join(argv)
    policy = root / ".everresearch/commands.json"
    policy.write_text(json.dumps([dict(argv=argv, skill="maintain-experiment",
                                      timeout=1 if action=="timeout" else 10,
                                      outputs=["experiment/session"])]))
    args = ["maintain-experiment", "--command", cmd, "--purpose", "Train", "--verify", "Read result"]
    launch("begin", *args, expected=2)
    op = launch("begin", "maintain-env", *args)
    if action == "cancel":
        with subprocess.Popen([sys.executable, "-IS", ".everresearch/maintain.py", "run", op, cmd], cwd=root) as supervisor:
            for _ in range(50):
                if (out / "out.txt").exists():
                    break
                time.sleep(.05)
            assert json.loads(launch("progress", op))["event"] == "started"
            launch("finish", op, "--result", "premature", expected=2)
            launch("stop", op)
            assert supervisor.wait(5) == expected
    else:
        launch("run", op, cmd, expected=expected)
    log = [json.loads(x) for x in (root / ".everresearch/operations.jsonl").read_text().splitlines()]
    exit_row = next(r for r in log if r["event"]=="exit")
    assert exit_row["returncode"] == expected and "experiment/session/out.txt" in exit_row["artifacts"]
    launch("finish", op, "--result", "status and file verified")
    second = launch("begin", "maintain-env", *args)
    launch("run", second, cmd, expected=2)
    assert (out / "out.txt").read_text()=="result"


def test_registered_recovery_of_empty_file(gated):
    """An explicit empty match is valid only on a read, zero-byte destination."""
    from hashlib import sha256
    root, launch = gated
    (root / "README.md").write_bytes(b"")
    args = ["begin", "maintain-optional", "--write", "README.md",
            "--purpose", "Recover an empty file", "--verify", "Read back and compare backup"]
    op = launch(*args)
    write = ["write", op, "README.md", "--text", "recovered"]
    launch(*write, "--old", "", expected=2)
    launch("read", op, "README.md")
    launch(*write, expected=2)
    launch(*write, "--old", "")
    assert (root / ".everresearch/backups" / sha256(b"").hexdigest()).read_bytes() == b""
    assert "recovered" in launch("read", op, "README.md")
    launch("finish", op, "--result", "restored")
    op = launch(*args)
    launch("read", op, "README.md")
    launch("write", op, "README.md", "--old", "", "--text", "bad", expected=2)
    assert (root / "README.md").read_text() == "recovered"
    launch("finish", op, "--result", "empty match rejected on nonempty file")


def test_directory_capacity_checked_again_on_write(gated):
    """A pending registration cannot make a full script directory overflow."""
    from harness.core.project import FILE_LIMIT
    root, launch = gated
    folder = root / "scripts/analysis"
    folder.mkdir(parents=True, exist_ok=True)
    for i in range(FILE_LIMIT - 1):
        (folder / f"step_{i}.py").write_text("# fixture")
    args = ["begin", "maintain-optional", "--purpose", "Add analysis", "--verify", "read back"]
    reserved = "scripts/analysis/summary.py"
    launch(*args, "--write", reserved, "--write", "scripts/analysis/report.py", expected=2)
    op = launch(*args, "--write", reserved)
    (folder / "existing.py").write_text("old")
    launch("write", op, reserved, "--text", "new", expected=2)
    assert not (root / reserved).exists()
    launch("finish", op, "--result", "capacity changed")
    launch(*args, "--write", reserved, expected=2)
    edit = launch(*args, "--write", "scripts/analysis/existing.py")
    launch("read", edit, "scripts/analysis/existing.py")
    launch("write", edit, "scripts/analysis/existing.py", "--old", "old", "--text", "fresh")
    launch("finish", edit, "--result", "in-place edit allowed")


def test_research_archive_and_recovery(gated, command, tmp_path, monkeypatch):
    """Run the actual isolated entry and check the pre-launch revision and protected receipt."""
    from harness.core.experiment import check_experiment
    import time
    root, launch = gated
    args = ["begin", "maintain-env", "maintain-experiment", "--purpose", "probe", "--verify", "restore"]
    cmd = f"OUTPUT=tmp/study_runs/trial {sys.executable} -B main.py example"
    launch(*args, "--command", cmd, expected=2)
    for folder in ("datasets/sample", "models/classifier", "tasks/classification"):
        (root / folder).mkdir(parents=True)
    (root / "models/plugins.py").write_text(
        'for name in ("mixture", "blend"):\n    register_model(name, construct)\n')
    policy = tmp_path / "profile.json"
    profile = dict(python=sys.executable, dataset="sample", model="mixture", task="classification",
                   purpose="classification", inputs={}, timeout=10)
    policy.write_text(json.dumps({"default": profile}))
    command("setup-maintenance", str(root), "--research-policy", str(policy))
    program = """import os,sys,time
from pathlib import Path
(Path(os.environ['OUTPUT'])/'result.txt').write_text(sys.argv[1])
time.sleep(1)
"""
    (root / "main.py").write_text(program)
    launch(*args, "--command", cmd.replace("-B", "-c"), expected=2)
    op = launch(*args, "--command", cmd)
    with subprocess.Popen([sys.executable, "-IS", ".everresearch/maintain.py", "run", op, cmd],
                          cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as proc:
        result = root / "tmp/study_runs/trial/result.txt"
        for _ in range(100):
            if result.exists() or proc.poll() is not None:
                break
            time.sleep(.05)
        if result.exists():
            (root / "main.py").write_text("# changed during execution")
        output = proc.communicate(timeout=12)[0]
        assert proc.returncode == 0, output
    assert result.read_text() == "example"
    name = output.split("ARCHIVED ")[1].strip()
    archive = root / name
    assert not check_experiment(root)["violations"]
    config = json.loads((archive / "metadata/config.json").read_text())
    assert config["environment"]["device"] == "cpu"
    launch("verify", op, name)
    launch("restore", op, expected=2)
    launch("finish", op, "--result", "verified")
    with monkeypatch.context() as ctx:
        ctx.setenv("EVERRESEARCH_GRANT", json.dumps({"skills": args[1:3]}))
        launch(*args, "--restore", name, expected=2)
    op = launch(*args, "--group", name, "metrics", "--member",
                "reports/fold_1/result.txt=tmp/study_runs/trial/result.txt")
    launch("append", op)
    assert json.loads(launch("verify", op, name))["groups"] == 1
    launch("finish", op, "--result", "appended without rewriting the archive")
    assert check_experiment(root)["passed"]
    op = launch(*args, "--restore", name)
    launch("restore", op)
    recovered = root / "tmp/restored_runs" / op
    assert (recovered / name / "reports/fold_1/result.txt").read_text() == "example"
    assert (recovered / "main.py").read_text() == program
    assert (root / "main.py").read_text().startswith("# changed")
    assert (recovered / result.relative_to(root)).read_text() == "example"
    launch("restore", op, expected=2)
    (archive / "metadata/config.json").write_text("{}")
    launch("verify", op, name, expected=2)
    launch("finish", op, "--result", "tampering detected")


@pytest.mark.parametrize("outcome", ["failure", "timeout"])
def test_research_partial_results_and_preflight(gated, command, tmp_path, outcome):
    import hashlib
    root, launch = gated
    for name in ("datasets/sample", "models/classifier", "tasks/classification", "conf"):
        (root / name).mkdir(parents=True)
    data = root / "conf/sample.json"
    data.write_text("{}")
    profile = dict(python=sys.executable, dataset="sample", model="classifier", task="classification",
                   purpose="classification", inputs={"conf/sample.json": hashlib.sha256(b"{}").hexdigest()},
                   timeout=1 if outcome == "timeout" else 8)
    source = tmp_path / "bindings.json"
    source.write_text(json.dumps({"default": profile}))
    command("setup-maintenance", str(root), "--research-policy", str(source))
    (root / "main.py").write_text(
        "import os,time,sys\nfrom pathlib import Path\n"
        "(Path(os.environ['OUTPUT'])/'partial').write_text('checkpoint')\n"
        "if sys.argv[1]=='timeout': time.sleep(10)\nsys.exit(3)\n")
    args = ["begin", "maintain-env", "maintain-experiment", "--purpose", "test", "--verify", "receipt"]
    cmd = f"OUTPUT=tmp/study_runs/partial {sys.executable} -B main.py {outcome}"
    launch(*args, "maintain-conf", "--write", "conf/sample.json", expected=2)
    op = launch(*args, "--command", cmd)
    data.write_text("changed")
    assert "input changed" in launch("run", op, cmd, expected=2)
    assert not (root / "experiment").exists()
    data.write_text("{}")
    launch("run", op, cmd, expected=124 if outcome=="timeout" else 3)
    archive = next((root / "experiment").rglob("manifest.json")).parents[1]
    name = archive.relative_to(root).as_posix()
    receipt = json.loads(launch("verify", op, name))
    assert receipt["status"] == "failed"
    assert (root / "tmp/study_runs/partial/partial").read_text() == "checkpoint"
    launch(*args, "--command", cmd, expected=2)
    launch("finish", op, "--result", "partial results retained")


def test_declared_group_registration_and_stale_input(gated, monkeypatch):
    from harness.core.experiment import check_experiment
    root, launch = gated
    for component in ("datasets/sample", "models/classifier", "tasks/classification"):
        (root / component).mkdir(parents=True)
    name = "experiment/sample/classifier/classification/analysis"
    run = root / name
    (run / "metadata").mkdir(parents=True)
    (run / "reports").mkdir()
    (run / "metadata/config.json").write_text(json.dumps(
        dict(dataset="sample", model="classifier", task="classification")))
    manifest = run / "metadata/manifest.json"
    original = json.dumps(dict(status="succeeded", subname="analysis", run_id="original",
                               effective_config="metadata/config.json", outputs={}))
    manifest.write_text(original)
    report = run / "reports/fig3_main.pdf"
    report.write_bytes(b"first")
    args = ["begin", "maintain-experiment", "maintain-env", "--purpose", "index",
            "--verify", "readback", "--group", name, "figures", "--member"]
    for invalid in ("../secret", "reports/../secret", "metadata/manifest.json", "reports/*"):
        launch(*args, invalid, expected=2)
    with monkeypatch.context() as context:
        context.setenv("EVERRESEARCH_GRANT", json.dumps({"skills":args[1:3]}))
        launch(*args, "reports/fig3_main.pdf", expected=2)
    op = launch(*args, "reports/fig3_main.pdf")
    report.write_bytes(b"replacement")
    launch("append", op, expected=2)
    launch("finish", op, "--result", "change detected")
    op = launch(*args, "reports/fig3_main.pdf")
    launch("append", op)
    launch("append", op, expected=2)
    launch("finish", op, "--result", "indexed")
    assert manifest.read_text() == original
    assert check_experiment(root)["passed"]
    launch(*args, "reports/fig3_main.pdf", expected=2)
    report.unlink()
    assert "output_group" in check_experiment(root)["summary"]["by_rule"]


def test_scoped_result_migration(gated):
    from hashlib import sha256
    root, launch = gated
    src = root / "assets/figures/chart.pdf"
    src.parent.mkdir(parents=True)
    src.write_bytes(b"first")
    dest = root / "assets/figures/paper/files/chart.pdf"
    args = ["begin", "maintain-project", "maintain-optional", "maintain-experiment",
            "--purpose", "authorized move", "--verify", "bytes", "--migration"]
    plan = json.dumps({"moves":{"assets/figures/chart.pdf":"assets/figures/paper/files/chart.pdf"}})
    launch(*args, json.dumps({"moves":{"assets/figures/chart.pdf":"main.py"}}), expected=2)
    op = launch(*args, plan)
    src.write_bytes(b"changed")
    launch("migrate", op, expected=2)
    launch("finish", op, "--result", "stale plan blocked")
    op = launch(*args, plan)
    launch("migrate", op)
    assert not src.exists() and dest.read_bytes() == b"changed"
    assert (root / ".everresearch/backups" / sha256(b"changed").hexdigest()).read_bytes() == b"changed"
    launch("finish", op, "--result", "read back")


def test_auto_profile_and_product_readback(gated, command, tmp_path):
    """Route by approved source, confirm binding, and read only verified archived outputs."""
    import hashlib
    import numpy as np
    root, launch = gated
    for folder in ("datasets/sample", "models/classifier", "tasks/classification", "assets/history/Study/experiment"):
        (root / folder).mkdir(parents=True)
    input_name = "assets/history/Study/experiment/original.npz"
    np.savez(root / input_name, data=np.zeros((2, 4)), labels=np.array([None], dtype=object))
    original = (root / input_name).read_bytes()
    profile = dict(python=sys.executable, dataset="sample", model="classifier", task="classification",
                   purpose="classification", inputs={}, timeout=20)
    policy = tmp_path / "profiles.json"

    def setup(profiles, expected=0):
        policy.write_text(json.dumps(profiles))
        return command("setup-maintenance", str(root), "--research-policy", str(policy), expected=expected)

    setup({"default": profile})
    historical = dict(profile, purpose="historical", inputs={input_name: hashlib.sha256(original).hexdigest()})
    setup({"default": profile, "historical": historical})
    setup({"default": profile}, expected=1)
    setup({"default": dict(profile, timeout=100), "historical": historical}, expected=1)
    (root / "main.py").write_text(
        'from pathlib import Path\nimport os\n'
        '(Path(os.environ["OUTPUT"])/"metrics.json").write_text(\'{"score": 3}\')\n')
    args = ["begin", "maintain-env", "maintain-experiment", "--purpose", "analysis", "--verify", "read"]
    cmd = f"OUTPUT=tmp/study_runs/fresh SOURCE={input_name} AUTO -B main.py"
    for wrong in ("SOURCE=missing", "SOURCE=../assets", "STUDY=sample/classifier/classification", "PROFILE=auto"):
        launch(*args, "--command", cmd.replace("SOURCE="+input_name, wrong), expected=2)
    op = launch(*args, "--command", cmd)
    info = json.loads(launch("read", op, input_name).splitlines()[1])
    assert info["arrays"]["data.npy"]["shape"] == [2, 4]
    (root / input_name).write_bytes(b"changed")
    launch("run", op, cmd, expected=2)
    assert not (root / "tmp/study_runs/fresh").exists()
    (root / input_name).write_bytes(original)
    name = launch("run", op, cmd).split("ARCHIVED ")[1].strip()
    config = json.loads((root/name/"metadata/config.json").read_text())
    assert config["selector"] == "SOURCE="+input_name and config["profile"] == "historical"
    assert config["argv"][0] == sys.executable and config["inputs"] == historical["inputs"]
    (root / "tmp/study_runs/fresh/metrics.json").unlink()
    assert "metrics.json" in launch("read", op, name+"::")
    for path in (name+"::metrics.json", name+"/artifacts/metrics.json",
                 name+"/artifacts/research_bundle.tar::metrics.json"):
        assert json.loads(launch("read", op, path).splitlines()[1]) == {"score": 3}
    launch("read", op, name+"::../main.py", expected=2)
    with (root/name/"artifacts/research_bundle.tar").open("ab") as output:
        output.write(b"tampered")
    launch("read", op, name+"::metrics.json", expected=2)
    assert not (root / "tmp/restored_runs").exists()


def test_auto_profile_matches_arguments_and_components():
    from harness.projects.standalone.research import select_profile
    profiles = {"first": dict(dataset="one", model="classifier", task="predict", inputs={"experiment/a/x.npy": ""}),
                "second": dict(dataset="two", model="classifier", task="predict", inputs={"experiment/b/y.npy": ""})}
    for selector in ("STUDY=two/classifier/predict", "SOURCE=experiment/b"):
        assert select_profile(profiles, [selector, "AUTO"])[0] == "second"
    assert select_profile(profiles, ["AUTO", "-B", "main.py", "experiment/b/y.npy"])[0] == "second"
    with pytest.raises(ValueError):
        select_profile(profiles, ["SOURCE=experiment", "AUTO"])


def test_historical_product_schema_and_index(gated, command, tmp_path):
    """Inspect local AnnData shapes without following HDF links or trusting changed groups."""
    import hashlib
    h5py = pytest.importorskip("h5py")
    root, launch = gated
    args = ["begin", "maintain-experiment", "--purpose", "previous results", "--verify", "read"]
    for folder in ("datasets/sample", "models/classifier", "tasks/classification"):
        (root / folder).mkdir(parents=True)
    policy = tmp_path / "bindings.json"
    profile = dict(python=sys.executable, dataset="sample", model="classifier", task="classification",
                   purpose="classification", inputs={}, timeout=10)
    policy.write_text(json.dumps({"default": profile}))
    command("setup-maintenance", str(root), "--research-policy", str(policy))
    run = "assets/history/Study/experiment/sample/classifier/classification/training/executions/old"
    path = root / run / "artifacts/embeddings.h5ad"
    path.parent.mkdir(parents=True)
    with h5py.File(path, "w") as file:
        file.create_dataset("X", (3, 7), dtype="f4")
        file["other"] = h5py.ExternalLink("elsewhere.h5", "/X")
    manifest = root / run / "metadata/manifest.json"
    manifest.parent.mkdir()
    manifest.write_text(json.dumps({"output_groups": {"preserved": {
        "artifacts/embeddings.h5ad": hashlib.sha256(path.read_bytes()).hexdigest()}}}))
    op = launch(*args)
    member = run + "::artifacts/embeddings.h5ad"
    info = json.loads(launch("read", op, member).splitlines()[1])
    assert list(info["datasets"]) == ["X"] and info["datasets"]["X"]["shape"] == [3, 7]
    with path.open("ab") as f:
        f.write(b"changed")
    launch("read", op, member, expected=2)
