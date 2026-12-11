"""A file the person ignores everywhere does not make a worktree count as changed. Synthetic data only."""

import pytest

from conftest import command
from finassist.scope import worktree_changes


@pytest.fixture
def repo(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    repo = tmp_path / "repo"
    repo.mkdir()
    command(repo, "init", "-q", "-b", "main")
    (repo / "module.py").write_text("x = 1\n", encoding="utf-8")
    command(repo, "add", "module.py")
    command(repo, "-c", "user.name=Synthetic", "-c", "user.email=s@example.invalid", "commit", "-q", "-m", "base")
    (repo / ".DS_Store").write_bytes(b"synthetic")
    return repo, home


def _global_config(home, text):
    (home / ".gitconfig").write_text(text, encoding="utf-8")


def test_without_a_global_ignore_file_the_untracked_file_counts(repo):
    path, _home = repo
    assert ".DS_Store" in worktree_changes(path)


def test_the_default_global_ignore_file_is_honoured(repo):
    path, home = repo
    (home / ".config" / "git").mkdir(parents=True)
    (home / ".config" / "git" / "ignore").write_text(".DS_Store\n", encoding="utf-8")
    assert worktree_changes(path) == ""


def test_the_xdg_config_home_ignore_file_is_honoured(repo, tmp_path, monkeypatch):
    path, _home = repo
    xdg = tmp_path / "xdg"
    (xdg / "git").mkdir(parents=True)
    (xdg / "git" / "ignore").write_text(".DS_Store\n", encoding="utf-8")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(xdg))
    assert worktree_changes(path) == ""


def test_a_named_global_ignore_file_is_honoured_and_nothing_else_of_the_global_configuration(repo):
    path, home = repo
    (home / "my-ignores").write_text(".DS_Store\n", encoding="utf-8")
    # A global setting that would hide every untracked file is not taken: only the ignore file is.
    _global_config(home, "[core]\n\texcludesFile = ~/my-ignores\n[status]\n\tshowUntrackedFiles = no\n")
    assert worktree_changes(path) == ""
    (path / "notes.txt").write_text("untracked\n", encoding="utf-8")
    assert worktree_changes(path).splitlines() == ["?? notes.txt"]


def test_a_named_file_that_does_not_exist_leaves_status_strict(repo):
    path, home = repo
    _global_config(home, "[core]\n\texcludesFile = ~/missing\n")
    assert ".DS_Store" in worktree_changes(path)


def test_a_tracked_change_still_counts(repo):
    path, home = repo
    (home / ".config" / "git").mkdir(parents=True)
    (home / ".config" / "git" / "ignore").write_text(".DS_Store\nmodule.py\n", encoding="utf-8")
    (path / "module.py").write_text("x = 2\n", encoding="utf-8")
    assert worktree_changes(path).splitlines() == ["M module.py"]  # git() strips the leading space


def test_the_repositorys_own_excludes_file_keeps_precedence(repo, tmp_path):
    path, home = repo
    (home / ".config" / "git").mkdir(parents=True)
    (home / ".config" / "git" / "ignore").write_text("other\n", encoding="utf-8")
    local = tmp_path / "local-ignores"
    local.write_text(".DS_Store\n", encoding="utf-8")
    command(path, "config", "--local", "core.excludesFile", str(local))
    assert worktree_changes(path) == ""


def test_an_empty_local_value_turns_the_global_file_off(repo):
    path, home = repo
    (home / ".config" / "git").mkdir(parents=True)
    (home / ".config" / "git" / "ignore").write_text(".DS_Store\n", encoding="utf-8")
    command(path, "config", "--local", "core.excludesFile", "")
    assert ".DS_Store" in worktree_changes(path)


def test_a_relative_global_path_is_not_passed(repo, tmp_path, monkeypatch):
    path, home = repo
    monkeypatch.chdir(tmp_path)
    (tmp_path / "relative-ignores").write_text(".DS_Store\n", encoding="utf-8")
    _global_config(home, "[core]\n\texcludesFile = relative-ignores\n")
    assert ".DS_Store" in worktree_changes(path)


def test_a_relative_xdg_config_home_falls_back_to_home(repo, monkeypatch):
    path, home = repo
    monkeypatch.setenv("XDG_CONFIG_HOME", "relative")
    (home / ".config" / "git").mkdir(parents=True)
    (home / ".config" / "git" / "ignore").write_text(".DS_Store\n", encoding="utf-8")
    assert worktree_changes(path) == ""


def test_a_value_from_an_included_repository_file_keeps_precedence(repo, tmp_path):
    path, home = repo
    (home / ".config" / "git").mkdir(parents=True)
    (home / ".config" / "git" / "ignore").write_text("other\n", encoding="utf-8")
    local = tmp_path / "local-ignores"
    local.write_text(".DS_Store\n", encoding="utf-8")
    included = tmp_path / "included.config"
    included.write_text(f"[core]\n\texcludesFile = {local.as_posix()}\n", encoding="utf-8")
    command(path, "config", "--local", "include.path", str(included))
    assert worktree_changes(path) == ""


def test_a_per_worktree_value_keeps_precedence(repo, tmp_path):
    path, home = repo
    (home / ".config" / "git").mkdir(parents=True)
    (home / ".config" / "git" / "ignore").write_text("other\n", encoding="utf-8")
    local = tmp_path / "worktree-ignores"
    local.write_text(".DS_Store\n", encoding="utf-8")
    command(path, "config", "--local", "extensions.worktreeConfig", "true")
    command(path, "config", "--worktree", "core.excludesFile", str(local))
    assert worktree_changes(path) == ""


def test_the_global_file_is_found_through_an_include(repo, tmp_path):
    path, home = repo
    ignores = tmp_path / "global-ignores"
    ignores.write_text(".DS_Store\n", encoding="utf-8")
    included = tmp_path / "global-included.config"
    included.write_text(f"[core]\n\texcludesFile = {ignores.as_posix()}\n", encoding="utf-8")
    _global_config(home, f"[include]\n\tpath = {included.as_posix()}\n")
    assert worktree_changes(path) == ""


def test_a_conditional_global_include_is_judged_by_the_repository(repo, tmp_path, monkeypatch):
    path, home = repo
    ignores = tmp_path / "work-ignores"
    ignores.write_text(".DS_Store\n", encoding="utf-8")
    included = tmp_path / "work.config"
    included.write_text(f"[core]\n\texcludesFile = {ignores.as_posix()}\n", encoding="utf-8")
    _global_config(home, f'[includeIf "gitdir:{path.resolve().as_posix()}/"]\n\tpath = {included.as_posix()}\n')
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    assert worktree_changes(path) == ""
