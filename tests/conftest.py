import json
import sys
from pathlib import Path
import os
import re
import subprocess

import pytest
from finassist.platform_support import find_tool
from finassist.scope import git_environment


def ci_plan(jobs, *, private=False, event="pull_request", draft=False, bot=False):
    """Run the workflow's matrix selection with synthetic event flags."""
    import tempfile

    step = next(step for step in jobs["plan"]["steps"] if step.get("id") == "plan")
    assert step["shell"] == "python3 -I {0}"
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / "outputs"
        env = dict(os.environ, PRIVATE=str(private).lower(), EVENT=event, DRAFT=str(draft).lower(),
                   BOT=str(bot).lower(), GITHUB_OUTPUT=str(output))
        subprocess.run([sys.executable, "-I", "-c", step["run"]], cwd=directory, env=env, check=True)
        values = dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines())
    return values["tier"], json.loads(values["platform"]), json.loads(values["dashboards"])


def pytest_configure(config):
    # The release's gates job installs the built wheel and sets FINASSIST_REQUIRE_INSTALLED: the suite then refuses
    # to start if finassist would be imported from the tree instead of from that wheel.
    if os.environ.get("FINASSIST_REQUIRE_INSTALLED"):
        import finassist
        from scripts.release_checks import installed_package

        location = getattr(finassist, "__file__", None)
        if location is None:
            raise pytest.UsageError("finassist has no file: the tests would not import the installed wheel")
        try:
            installed_package(Path(__file__).resolve().parents[1], location)
        except ValueError as error:
            raise pytest.UsageError(str(error)) from None
        # Nor may a child process that inherits the suite's own environment be pointed at the tree.
        os.environ.pop("PYTHONPATH", None)


def source_path(environment: dict) -> dict:
    """A child process's environment, pointed at the tree's own source; or, while the release's gates job tests the
    installed wheel (FINASSIST_REQUIRE_INSTALLED), at that wheel alone: no PYTHONPATH, inherited or not, and neither
    the working folder nor a script's folder on the path."""
    environment = dict(environment)
    if os.environ.get("FINASSIST_REQUIRE_INSTALLED"):
        environment.pop("PYTHONPATH", None)
        environment["PYTHONSAFEPATH"] = "1"
    else:
        environment["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
    return environment


@pytest.fixture(autouse=True)
def _no_state_folder_left_in_the_working_directory():
    # A test leaves the checkout as it found it: its state goes under tmp_path or an explicit --state-dir (#134).
    # Test groups run side by side in one checkout, so the test named may be one running alongside the culprit.
    state = Path.cwd() / ".finassist"
    existed = state.exists()
    yield
    if not existed and state.exists():
        pytest.fail("a .finassist folder appeared in the working directory during this test")


_ESCAPED = re.compile(r"\\(?:u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|x[0-9a-fA-F]{2})")
_STRUCTURE = re.compile(
    r"(?<![0-9A-Za-z])"
    r"(?:[0-9a-f]{64}|[0-9a-f]{40}|[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})"
    r"(?![0-9A-Za-z])"
)


def holds_number(text: str, digits: str) -> bool:
    """Whether `digits` occur in `text` as a number.

    Reports, requests and audit events carry hashes and identifiers. Seven given digits turn up inside one
    of them by chance now and then, so a bare substring test can fail although no figure leaked. So a
    whole token that is a hash or an identifier is left out as structure: exactly 32, 40 or 64 lowercase
    hexadecimal characters, or a UUID. An escaped character, such as JSON's `\\u00a3` for a pound sign,
    counts as one character that is not a digit, so the figure after it is still found. The digits must
    not run on into another decimal digit.
    """
    content = _STRUCTURE.sub(" ", _ESCAPED.sub(" ", text))
    return re.search(r"(?<![0-9])" + re.escape(digits) + r"(?![0-9])", content) is not None


def command(repo: Path, *args: str) -> str:
    return subprocess.check_output(
        [
            find_tool("git"),
            "-c",
            "core.hooksPath=" + os.devnull,
            "-c",
            "core.fsmonitor=false",
            "-C",
            str(repo),
            *args,
        ],
        env=git_environment(),
        text=True,
        encoding="utf-8",
    ).strip()


@pytest.fixture
def sources_available(monkeypatch):
    """Figure sources on, as only code can turn them on: for the reader's own tests, which request it. In this
    release they are not available, and a test that does not request this sees them refused."""
    from finassist import figure_source_entries

    monkeypatch.setattr(figure_source_entries, "SOURCES_AVAILABLE", True)


@pytest.fixture
def repository(tmp_path):
    repo = tmp_path / "repository"
    repo.mkdir()
    command(repo, "init", "-b", "main")
    command(repo, "config", "user.name", "Synthetic Tester")
    command(repo, "config", "user.email", "tester@example.invalid")
    command(repo, "config", "core.autocrlf", "false")
    (repo / "src").mkdir()
    (repo / "src/cash.py").write_text(
        "def balance(opening, deposits):\n    return opening + deposits\n", encoding="utf-8", newline="\n"
    )
    (repo / ".gitignore").write_text(".finassist/\n", encoding="utf-8", newline="\n")
    command(repo, "add", "src/cash.py", ".gitignore")
    command(repo, "commit", "-m", "Synthetic baseline")
    base = command(repo, "rev-parse", "HEAD")
    command(repo, "switch", "-c", "test/candidate")
    (repo / "src/cash.py").write_text(
        "def balance(opening, deposits):\n    return opening - deposits\n", encoding="utf-8", newline="\n"
    )
    command(repo, "add", "src/cash.py")
    command(repo, "commit", "-m", "Synthetic candidate")
    return repo, base, command(repo, "rev-parse", "HEAD")


def synthetic_symlink(path, target, *, target_is_directory=False):
    try:
        path.symlink_to(target, target_is_directory=target_is_directory)
    except OSError as exc:
        if os.name == "nt" and getattr(exc, "winerror", None) == 1314:
            pytest.skip("Windows did not grant symlink creation; Git object-mode tests still run")
        raise
