"""finassist's private state directory keeps itself out of Git without editing the project's ignores."""

import os
from pathlib import Path
import subprocess

import pytest

from finassist.errors import AssistantError
from finassist.evidence_store import EvidenceStore
from finassist.ledger import Ledger
from finassist.platform_support import STATE_IGNORE, ignore_state_directory, make_state_directory


def _git(repo: Path, *args: str) -> str:
    environment = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True,
                          env=environment).stdout


@pytest.fixture
def repo(tmp_path):
    path = tmp_path / "project"
    path.mkdir()
    _git(path, "init", "-q")
    (path / "README.md").write_text("synthetic\n", encoding="utf-8")
    (path / ".gitignore").write_text("build/\n", encoding="utf-8")
    _git(path, "add", "README.md", ".gitignore")
    return path


def test_default_state_directory_leaves_git_status_clean(repo):
    with Ledger(repo / ".finassist" / "audit.sqlite") as ledger:
        ledger.append({"event": "synthetic"})
    assert (repo / ".finassist" / ".gitignore").read_bytes() == STATE_IGNORE
    assert _git(repo, "status", "--porcelain", "--untracked-files=all") == "A  .gitignore\nA  README.md\n"
    # The project's own ignore file is never edited.
    assert (repo / ".gitignore").read_text(encoding="utf-8") == "build/\n"


def test_evidence_store_and_a_new_named_directory_are_ignored_too(repo):
    with EvidenceStore(repo / "private-state" / "evidence.sqlite"):
        pass
    assert (repo / "private-state" / ".gitignore").read_bytes() == STATE_IGNORE
    assert "private-state" not in _git(repo, "status", "--porcelain", "--untracked-files=all")


def test_state_directory_from_an_earlier_version_gains_the_ignore(repo):
    (repo / ".finassist").mkdir()
    with Ledger(repo / ".finassist" / "audit.sqlite"):
        pass
    assert (repo / ".finassist" / ".gitignore").read_bytes() == STATE_IGNORE


def test_an_existing_directory_the_user_named_is_left_alone(repo):
    # A state root that already existed, such as the repository itself, never gets an ignore-all.
    with Ledger(repo / "audit.sqlite"):
        pass
    assert (repo / ".gitignore").read_text(encoding="utf-8") == "build/\n"
    existing = repo / "kept"
    existing.mkdir()
    with Ledger(existing / "audit.sqlite"):
        pass
    assert not (existing / ".gitignore").exists()


def test_an_existing_ignore_file_is_never_replaced(tmp_path):
    state = tmp_path / ".finassist"
    state.mkdir()
    (state / ".gitignore").write_text("audit.sqlite\n", encoding="utf-8")
    ignore_state_directory(state, created=True)
    assert (state / ".gitignore").read_text(encoding="utf-8") == "audit.sqlite\n"


def _link(link: Path, target: Path, *, directory: bool = False) -> None:
    try:
        link.symlink_to(target, target_is_directory=directory)
    except (OSError, NotImplementedError):
        pytest.skip("this account cannot create symbolic links")


def test_a_linked_ignore_file_is_not_followed(tmp_path):
    state = tmp_path / ".finassist"
    state.mkdir()
    target = tmp_path / "elsewhere"
    _link(state / ".gitignore", target)
    ignore_state_directory(state, created=True)
    assert not target.exists()


def test_a_linked_state_directory_is_refused_before_anything_is_written(repo):
    _link(repo / ".finassist", repo, directory=True)
    with pytest.raises(AssistantError) as caught:
        Ledger(repo / ".finassist" / "audit.sqlite")
    assert caught.value.code == "linked_path"
    assert (repo / ".gitignore").read_text(encoding="utf-8") == "build/\n"


def test_a_failed_write_leaves_no_partial_ignore_file(tmp_path, monkeypatch):
    def full(_fd, _data):
        raise OSError("synthetic: no space left")

    (tmp_path / ".finassist").mkdir()
    monkeypatch.setattr(os, "write", full)
    ignore_state_directory(tmp_path / ".finassist", created=True)
    assert not (tmp_path / ".finassist" / ".gitignore").exists()


def test_a_failed_close_is_not_retried_and_leaves_no_file(tmp_path, monkeypatch):
    real_close = os.close
    calls = []

    def failing_close(fd):
        calls.append(fd)
        real_close(fd)
        raise OSError("synthetic: error reported on close")

    (tmp_path / ".finassist").mkdir()
    monkeypatch.setattr(os, "close", failing_close)
    ignore_state_directory(tmp_path / ".finassist", created=True)
    assert len(calls) == 1
    assert not (tmp_path / ".finassist" / ".gitignore").exists()


@pytest.mark.parametrize("error", [PermissionError, IsADirectoryError, OSError])
def test_an_existing_root_that_refuses_mkdir_is_used_as_it_is(tmp_path, monkeypatch, error):
    # A drive, share or mount root that already exists can refuse mkdir with another error than
    # FileExistsError; the state must still open there, as it did with mkdir(exist_ok=True).
    root = tmp_path / "volume-root"
    root.mkdir()
    real_mkdir = Path.mkdir

    def refusing_mkdir(self, *args, **kwargs):
        if self == root:
            raise error("synthetic: refused on an existing root")
        return real_mkdir(self, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", refusing_mkdir)
    assert make_state_directory(root) is False
    with Ledger(root / "audit.sqlite") as ledger:
        ledger.append({"event": "synthetic"})
    with EvidenceStore(root / "evidence.sqlite"):
        pass
    # A root the user named that already existed never gets an ignore-all.
    assert not (root / ".gitignore").exists()


def test_a_missing_directory_that_cannot_be_created_still_raises(tmp_path, monkeypatch):
    def refusing_mkdir(self, *args, **kwargs):
        raise PermissionError("synthetic: no permission")

    monkeypatch.setattr(Path, "mkdir", refusing_mkdir)
    with pytest.raises(PermissionError):
        make_state_directory(tmp_path / "missing")


def test_patch_backup_ignores_a_new_state_directory(repository, tmp_path):
    import json

    from test_patching_runner import artifact
    from finassist.cli import main
    from finassist.security import canonical, digest

    repo, _base, head = repository
    proposal = artifact(repo, head)
    path = tmp_path / "proposal.json"
    path.write_text(json.dumps(proposal), encoding="utf-8", newline="\n")
    # The audit log is kept elsewhere, so the backup is what creates repo/.finassist.
    assert main(["--audit-dir", str(tmp_path / "audit"), "apply", "--repo", str(repo), "--proposal", str(path),
                 "--approve-hash", digest(canonical(proposal))]) == 0
    assert (repo / ".finassist" / ".gitignore").read_bytes() == STATE_IGNORE
    assert ".finassist" not in _git(repo, "status", "--porcelain", "--untracked-files=all")


def test_an_unwritable_directory_does_not_stop_the_state(tmp_path, monkeypatch):
    def refuse(*_args, **_kwargs):
        raise PermissionError("synthetic")

    monkeypatch.setattr(os, "open", refuse)
    ignore_state_directory(tmp_path / ".finassist", created=True)
