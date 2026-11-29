"""Exercise release decisions and command ordering without contacting GitHub."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest


spec = importlib.util.spec_from_file_location("seesyst_release", Path(__file__).resolve().parents[2] / ".github/scripts/release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
SHA = "a" * 40


def published(version, draft=False, prerelease=False, sha=SHA):
    return {"tag_name": "v" + version, "draft": draft, "prerelease": prerelease, "target_commitish": sha}


@pytest.fixture
def environment(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "app").mkdir()
    (tmp_path / "app/version.py").write_text('__version__ = "1.0.2"\n', encoding="utf-8")
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    monkeypatch.setenv("GITHUB_SHA", SHA)
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "output"))
    monkeypatch.setattr(release, "list_releases", lambda: [])
    monkeypatch.setattr(release, "verify_tag", lambda *_args: False)
    return tmp_path


def assets(root):
    (root / "dist").mkdir()
    for name in ("SeeSyst-windows-x64.exe", "SeeSyst-windows-x64.exe.sha256"):
        (root / "dist" / name).write_bytes(b"test-build")


@pytest.mark.parametrize("version", ["1.2.3rc1", "1.2", "01.2.3", "1.2.3\nmalicious", 123])
def test_only_literal_stable_versions_are_released(tmp_path, version):
    path = tmp_path / "version.py"
    path.write_text(f"__version__ = {version!r}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="stable"):
        release.read_version(path)


def test_reading_version_never_executes_application_code(tmp_path):
    path = tmp_path / "version.py"
    path.write_text('__version__ = "1.2.3"\nraise RuntimeError("must not execute")\n', encoding="utf-8")
    assert release.read_version(path) == "1.2.3"


def test_release_order_is_numeric_and_published_versions_are_skipped():
    assert release.release_state("1.10.0", [published("1.9.0")]) == (True, False)
    assert release.release_state("1.9.0", [published("1.9.0")]) == (False, False)
    with pytest.raises(ValueError, match="newer"):
        release.release_state("1.9.0", [published("1.10.0")])
    assert release.release_state("1.10.0", [published("1.10.0", draft=True)]) == (True, True)
    assert release.release_state("1.10.0", [published("2.0.0rc1", prerelease=True)]) == (True, False)


@pytest.mark.parametrize("exists,expected", [(False, "true"), (True, "false")])
def test_prepare_outputs_whether_an_unpublished_version_needs_building(environment, monkeypatch, exists, expected):
    monkeypatch.setattr(release, "list_releases", lambda: [published("1.0.2")] if exists else [])
    release.run("prepare")
    assert (environment / "output").read_text() == f"should_publish={expected}\n"
    assert not (environment / "dist").exists()


@pytest.mark.parametrize("ref", ["refs/heads/feature", "refs/tags/v1.0.1"])
def test_feature_branches_and_mismatched_tags_cannot_publish(environment, monkeypatch, ref):
    monkeypatch.setenv("GITHUB_REF", ref)
    with pytest.raises(ValueError, match="matching"):
        release.run("prepare")


def test_existing_tag_must_point_to_the_tested_commit(monkeypatch):
    monkeypatch.setattr(release.subprocess, "run", lambda *_args, **_kw: SimpleNamespace(returncode=0, stdout="b" * 40))
    with pytest.raises(ValueError, match="another commit"):
        release.verify_tag("v1.0.2", SHA)
    monkeypatch.setattr(release.subprocess, "run", lambda *_args, **_kw: SimpleNamespace(returncode=1))
    assert release.verify_tag("v1.0.2", SHA) is False


def test_draft_cannot_be_reused_for_a_different_commit_before_its_tag_exists(environment, monkeypatch):
    monkeypatch.setattr(release, "list_releases", lambda: [published("1.0.2", draft=True, sha="b" * 40)])
    with pytest.raises(ValueError, match="draft targets another commit"):
        release.run("prepare")


def test_new_release_creates_tag_at_tested_commit_and_uploads_before_publishing(environment, monkeypatch):
    assets(environment)
    commands = []
    monkeypatch.setattr(release, "command", lambda *args: commands.append(args))
    release.run("publish")
    create, publish = commands
    assert create[:4] == ("gh", "release", "create", "v1.0.2")
    assert create[create.index("--target") + 1] == SHA
    assert "--draft" in create
    assert str(Path("dist/SeeSyst-windows-x64.exe")) in create
    assert str(Path("dist/SeeSyst-windows-x64.exe.sha256")) in create
    assert publish == ("gh", "release", "edit", "v1.0.2", "--draft=false", "--latest")


def test_interrupted_draft_resumes_assets_without_recreating_release(environment, monkeypatch):
    assets(environment)
    monkeypatch.setattr(release, "list_releases", lambda: [published("1.0.2", draft=True)])
    commands = []
    monkeypatch.setattr(release, "command", lambda *args: commands.append(args))
    release.run("publish")
    assert commands[0][:4] == ("gh", "release", "upload", "v1.0.2")
    assert commands[0][-1] == "--clobber"
    assert commands[1][2] == "edit"


def test_failed_upload_does_not_publish_an_incomplete_release(environment, monkeypatch):
    assets(environment)
    commands = []
    def fail(*args):
        commands.append(args)
        raise RuntimeError("upload interrupted")
    monkeypatch.setattr(release, "command", fail)
    with pytest.raises(RuntimeError, match="interrupted"):
        release.run("publish")
    assert len(commands) == 1
    assert commands[0][2] == "create"


def test_missing_assets_cannot_be_published(environment, monkeypatch):
    monkeypatch.setattr(release, "command", lambda *_args: pytest.fail("Must not publish missing assets"))
    with pytest.raises(ValueError, match="Both"):
        release.run("publish")


def test_rerun_never_changes_an_existing_published_release(environment, monkeypatch):
    monkeypatch.setattr(release, "list_releases", lambda: [published("1.0.2")])
    monkeypatch.setattr(release, "command", lambda *_args: pytest.fail("Must not alter a published release"))
    release.run("publish")


def test_all_release_pages_are_checked(monkeypatch):
    monkeypatch.setenv("GH_REPO", "example/SeeSyst")
    monkeypatch.setattr(release, "command", lambda *_args: json.dumps([[published("1.0.1")], [published("1.0.0")]]))
    assert [item["tag_name"] for item in release.list_releases()] == ["v1.0.1", "v1.0.0"]


def test_github_api_failures_are_not_treated_as_an_empty_release_list(monkeypatch):
    monkeypatch.setenv("GH_REPO", "example/SeeSyst")
    monkeypatch.setattr(release.subprocess, "run", lambda *_args, **_kw: SimpleNamespace(returncode=1, stderr="HTTP 403"))
    with pytest.raises(RuntimeError, match="403"):
        release.list_releases()
