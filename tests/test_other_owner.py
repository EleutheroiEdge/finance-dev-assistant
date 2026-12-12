"""A checkout owned by another user, as in a dev container. Git is told to see another owner; synthetic data only."""

import json
import subprocess

import pytest

from finassist import scope
from finassist.cli import main
from finassist.errors import AssistantError


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                   check=True, capture_output=True)


@pytest.fixture
def other_owner(tmp_path, monkeypatch):
    """A repository Git treats as another user's, and a home whose Git configuration the test controls."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "calc.py").write_bytes(b"x = 1\n")  # LF on every system, whatever autocrlf says
    _git(repo, "add", "calc.py")
    _git(repo, "commit", "-q", "-m", "base")
    (repo / "calc.py").write_bytes(b"x = 2\n")
    _git(repo, "commit", "-q", "-am", "head")
    home = tmp_path / "home"
    home.mkdir()
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(home))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for name in ("git_environment", "_host_config_environment"):
        original = getattr(scope, name)
        monkeypatch.setattr(scope, name, lambda original=original: {
            **original(), "GIT_TEST_ASSUME_DIFFERENT_OWNER": "1", "GIT_CONFIG_NOSYSTEM": "1"})
    scope._TRUSTED.clear()
    yield repo, home
    scope._TRUSTED.clear()


def _plan(repo, tmp_path):
    return main(["plan", "--repo", str(repo), "--base", "HEAD~1", "--head", "HEAD",
                 "--output", str(tmp_path / "plan.json")])


def test_an_untrusted_checkout_of_another_user_has_its_own_code(other_owner, tmp_path, capsys):
    repo, _home = other_owner
    assert _plan(repo, tmp_path) == 2
    error = json.loads(capsys.readouterr().err.splitlines()[-1])
    assert error["code"] == "repository_owned_by_another_user"
    assert "safe.directory" in error["hint"]


def test_a_checkout_the_person_trusts_is_read(other_owner, tmp_path):
    repo, home = other_owner
    (home / ".gitconfig").write_text(f"[safe]\n\tdirectory = {repo.as_posix()}\n", encoding="utf-8")
    assert _plan(repo, tmp_path) == 0
    assert json.loads((tmp_path / "plan.json").read_text(encoding="utf-8"))["changed_paths"] == ["calc.py"]


def test_trust_in_another_folder_does_not_carry_over(other_owner, tmp_path, capsys):
    repo, home = other_owner
    elsewhere = (tmp_path / "elsewhere").as_posix()
    (home / ".gitconfig").write_text(f"[safe]\n\tdirectory = {elsewhere}\n", encoding="utf-8")
    assert _plan(repo, tmp_path) == 2
    assert json.loads(capsys.readouterr().err.splitlines()[-1])["code"] == "repository_owned_by_another_user"


def test_the_option_names_only_the_folder_git_named(other_owner):
    repo, home = other_owner
    (home / ".gitconfig").write_text("[safe]\n\tdirectory = *\n", encoding="utf-8")
    options = scope._trusted_folder(str(repo))
    assert options[0] == "-c" and options[1].startswith("safe.directory=") and not options[1].endswith("*")


def test_an_ordinary_checkout_gets_no_option(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    scope._TRUSTED.clear()
    assert scope._trusted_folder(str(repo)) == ()


def test_status_in_a_trusted_checkout_of_another_user_works(other_owner):
    repo, home = other_owner
    (home / ".gitconfig").write_text(f"[safe]\n\tdirectory = {repo.as_posix()}\n", encoding="utf-8")
    assert scope.worktree_changes(repo) == ""


def test_status_in_an_untrusted_checkout_of_another_user_has_its_own_code(other_owner):
    repo, _home = other_owner
    with pytest.raises(AssistantError) as raised:
        scope.worktree_changes(repo)
    assert raised.value.code == "repository_owned_by_another_user"


def test_trust_added_later_takes_effect_in_the_same_process(other_owner):
    repo, home = other_owner
    assert scope._trusted_folder(str(repo)) == ()
    (home / ".gitconfig").write_text(f"[safe]\n\tdirectory = {repo.as_posix()}\n", encoding="utf-8")
    assert scope._trusted_folder(str(repo))[0] == "-c"


class _Done:
    def __init__(self, returncode, stderr=b""):
        self.returncode, self.stderr, self.stdout = returncode, stderr, b""


def test_a_network_folder_on_windows_gets_gits_own_spelling(monkeypatch):
    replies = [_Done(128, b"fatal: detected dubious ownership in repository at '//server/share/repo'\n"), _Done(0)]
    monkeypatch.setattr(scope, "find_tool", lambda name: "git")
    monkeypatch.setattr(scope.subprocess, "run", lambda *args, **kwargs: replies.pop(0))
    monkeypatch.setattr(scope.os, "name", "nt")
    scope._TRUSTED.clear()
    try:
        assert scope._trusted_folder("//server/share/repo") == ("-c", "safe.directory=%(prefix)///server/share/repo")
        assert not replies  # Both reads ran: the isolated one and the one with the person's configuration.
    finally:
        scope._TRUSTED.clear()


def test_a_folder_git_could_not_read_is_read_again(monkeypatch):
    replies = [_Done(128, b"fatal: not a git repository\n"), _Done(0)]
    monkeypatch.setattr(scope, "find_tool", lambda name: "git")
    monkeypatch.setattr(scope.subprocess, "run", lambda *args, **kwargs: replies.pop(0))
    scope._TRUSTED.clear()
    try:
        assert scope._trusted_folder("/later") == () and "/later" not in scope._TRUSTED
        assert scope._trusted_folder("/later") == () and scope._TRUSTED["/later"] == ()
    finally:
        scope._TRUSTED.clear()


def test_the_record_is_bounded(monkeypatch):
    monkeypatch.setattr(scope, "find_tool", lambda name: "git")
    monkeypatch.setattr(scope.subprocess, "run", lambda *args, **kwargs: _Done(0))
    scope._TRUSTED.clear()
    try:
        for index in range(scope._TRUSTED_LIMIT * 2):
            scope._trusted_folder("/folder-%d" % index)
            assert len(scope._TRUSTED) <= scope._TRUSTED_LIMIT
        # Only the oldest answers were dropped; the latest folders are all still known.
        assert list(scope._TRUSTED) == ["/folder-%d" % index for index in range(scope._TRUSTED_LIMIT,
                                                                                 scope._TRUSTED_LIMIT * 2)]
    finally:
        scope._TRUSTED.clear()


def test_the_record_stays_bounded_when_threads_fill_it_at_once(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    import time

    class Slow(dict):
        """A record that hands over to other threads at each step and remembers the most it ever held."""

        most = 0

        def __len__(self):
            time.sleep(0)  # Yields to another thread without waiting on the system timer.
            return super().__len__()

        def __setitem__(self, key, value):
            time.sleep(0)
            super().__setitem__(key, value)
            Slow.most = max(Slow.most, super().__len__())

    monkeypatch.setattr(scope, "_TRUSTED", Slow())
    monkeypatch.setattr(scope, "find_tool", lambda name: "git")
    monkeypatch.setattr(scope.subprocess, "run", lambda *args, **kwargs: _Done(0))
    # 100 folders, each asked for three times in two orders: later calls hit, or race a probe of the same folder.
    folders = ["/folder-%d" % (index % 100) for index in range(200)] + ["/folder-%d" % index for index in range(99, -1, -1)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        answers = list(pool.map(scope._trusted_folder, folders))
    assert answers == [()] * len(folders)
    assert Slow.most == scope._TRUSTED_LIMIT == len(scope._TRUSTED)
