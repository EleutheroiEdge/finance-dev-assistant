"""Which files a gate policy's generated_paths may leave out unread, and how the report lists them.

A file left out is never read, so the gate leaves out only what cannot run or steer a build: documents, data and lock
files. A listed path that holds anything else is a contradiction a person must look at, and the gate refuses it.
Every repository, file and value here is synthetic.
"""

import json

import pytest

from conftest import command
from test_doctor_policy import plumbing
from test_model_gate import change_policy, run
from test_providers_review import envelope, response
from test_unreviewable_paths import _commit
from finassist.errors import AssistantError
from finassist.security import canonical, digest
from finassist.github_actions import summary_markdown
from finassist.model_gate import validate_model_report
from finassist.model_policy import load_model_policy
from finassist.onboarding import policy_preflight

pytest_plugins = ("test_model_gate", "test_model_policy")

SOURCE = "gate_generated_source_path"


def _gate(case, files, *, before=None, **policy):
    if before:  # files already at the policy's base
        _commit(case["repo"], before, "Synthetic earlier files")
    change_policy(case, **policy)
    if files:
        case["head"] = _commit(case["repo"], files, "Synthetic gate candidate")


def _commit_name(repo, head: str, path: str, content: bytes) -> str:
    """A commit on head adding one file in a subdirectory, written as tree objects: neither the file system nor the
    index of some systems accepts a name with a control character."""
    folder, name = path.split("/")
    blob = plumbing(repo, "hash-object", "-w", "--stdin", data=content)
    root = [entry for entry in plumbing(repo, "ls-tree", "-z", head).split(b"\0") if entry]
    existing = [entry for entry in root if entry.split(b"\t", 1)[1] == folder.encode()]
    inner = [entry for entry in plumbing(repo, "ls-tree", "-z", head + ":" + folder).split(b"\0") if entry] \
        if existing else []
    subtree = plumbing(repo, "mktree", "-z", data=b"\0".join([*inner, b"100644 blob " + blob + b"\t"
                                                              + name.encode()]) + b"\0")
    root = [entry for entry in root if entry not in existing] + [b"040000 tree " + subtree + b"\t" + folder.encode()]
    tree = plumbing(repo, "mktree", "-z", data=b"\0".join(root) + b"\0")
    return plumbing(repo, "commit-tree", tree.decode(), "-p", head, "-m", "Synthetic gate candidate").decode()


def _policy(case):
    return load_model_policy(case["repo"], case["base"], "gate-policy.json", case["pin"])


def _reviewed_all(packet):
    return envelope(json.dumps({**response(packet), "reviewed_paths": [item["path"] for item in packet["files"]]}))


def _blocked(case, code=SOURCE):
    report, calls = run(case, _reviewed_all)  # A reviewer that reads every file it is sent.
    assert report["verdict"] == "BLOCKED" and report["reasons"] == [code] and not calls, report["reasons"]
    assert "generated_excluded" not in report
    return report


# The rule, by name ---------------------------------------------------------------------------


@pytest.mark.parametrize("path, allowed", [
    ("docs/map/repository-map.md", True), ("build/plan.MD", True), ("build/notes.markdown", True),
    ("build/notes.txt", True), ("build/guide.rst", True), ("build/map.json", True), ("build/deps.lock", True),
    ("build/pnpm-lock.yaml", True), ("build/go.sum", True), ("build/poetry.lock", True),
    ("build/Cargo.lock", True),
    # source and scripts, by suffix
    ("docs/map/tool.py", False), ("build/run.sh", False), ("build/app.js", False), ("build/view.html", False),
    ("build/query.sql", False), ("build/ci.yml", False), ("build/settings.toml", False),
    ("build/plan.md.py", False), ("build/plan.svg", False),
    # no suffix: scripts, build files and dot files
    ("build/run", False), ("build/Dockerfile", False), ("build/.npmrc", False), ("build/LICENSE", False),
    # manifests that can run scripts, whatever their suffix
    ("build/package.json", False), ("build/pyproject.toml", False), ("build/setup.cfg", False),
    ("build/Makefile", False), ("build/composer.json", False),
    # anything under .github/, at any depth
    (".github/notes.md", False), ("build/.github/workflows/notes.md", False), ("build/.github/map.json", False),
    # names compare without case, as a case-insensitive checkout loads them
    ("build/AGENTS.MD", False), ("build/claude.md", False), ("build/Gemini.md", False), ("build/GEMINI.md", False),
    ("build/.GitHub/copilot-instructions.md", False), ("build/PACKAGE.JSON", False), ("build/Composer.Json", False),
    ("build/makefile", False), ("build/PLAN.MARKDOWN", True), ("build/NOTES.TXT", True), ("build/POETRY.LOCK", True),
    ("build/pnpm-lock.YAML", True), ("build/Go.Sum", True),
    # any directory or file name that starts with a dot, at any depth: tool and editor settings
    ("build/.claude/settings.json", False), (".vscode/tasks.json", False), ("build/.vscode/launch.json", False),
    (".devcontainer/devcontainer.json", False), ("build/.cursor/rules/x.md", False), (".mcp.json", False),
    ("build/.mcp.json", False), ("a/b/.hidden/c/map.json", False), ("build/.notes.md", False),
    # data-suffixed names that decide installs, builds or tool behaviour
    ("build/requirements.txt", False), ("build/requirements-dev.txt", False), ("build/Constraints.txt", False),
    ("build/CMakeLists.txt", False), ("build/tsconfig.json", False), ("build/tsconfig.base.json", False),
    ("build/jsconfig.json", False), ("build/babel.config.json", False), ("build/.eslintrc.json", False),
    ("build/eslintrc.json", False), ("build/babelrc.json", False), ("build/TSConfig.JSON", False),
    # requirement names with the word anywhere, and agent instruction variants
    ("build/dev-requirements.txt", False), ("build/test-requirements.txt", False),
    ("build/pip-constraints.txt", False), ("build/Dev-Requirements.TXT", False), ("build/AGENTS.override.md", False),
    ("build/CLAUDE.local.md", False), ("build/gemini.notes.markdown", False), ("build/Claude.Local.MD", False),
    ("build/AGENT.md", False), ("build/QWEN.md", False), ("build/CRUSH.md", False), ("build/WARP.md", False),
    ("build/Agent.Local.md", False), ("build/project.json", False), ("build/NX.json", False),
    ("build/agentic.md", True), ("build/projects.json", True),
    # and their neighbours stay documents and data
    ("build/requirements.md", True), ("build/config.json", True), ("build/map.config.md", True),
    ("build/agents-overview.md", True), ("build/claude-notes.md", True), ("build/requirements-notes.md", True),
])
def test_only_documents_data_and_lock_files_may_be_left_out(path, allowed):
    from finassist.generated_files import excludable

    assert excludable(path) is allowed


# The gate refuses a listed path that holds code ---------------------------------------------------


def test_a_script_added_under_a_listed_prefix_refuses(gate_case):
    _gate(gate_case, {"docs/map/tool.py": b"print('synthetic')\n"}, generated_paths=["docs/map/"])
    _blocked(gate_case)


def test_code_added_under_a_listed_prefix_inside_allow_paths_refuses(gate_case):
    _gate(gate_case, {"src/generated/tool.py": b"VALUE = 1\n", "src/generated/run.sh": b"echo synthetic\n"},
          generated_paths=["src/generated/"])
    _blocked(gate_case)


def test_a_reviewed_file_renamed_under_a_listed_prefix_refuses(gate_case):
    # The gate diffs without rename detection: the old name is a deletion, the new one an addition.
    source = b"def price(units):\n    return units * 2\n"
    _gate(gate_case, {}, before={"src/pricing.py": source}, generated_paths=["src/generated/"])
    (gate_case["repo"] / "src/pricing.py").unlink()
    gate_case["head"] = _commit(gate_case["repo"], {"src/generated/pricing.py": source}, "Synthetic move")
    assert "R100" in command(gate_case["repo"], "diff", "-M", "--name-status", gate_case["base"], gate_case["head"])
    _blocked(gate_case)


def test_a_workflow_under_a_listed_prefix_refuses(gate_case):
    _gate(gate_case, {"build/.github/workflows/release.yml": b"name: synthetic\n"}, generated_paths=["build/"])
    _blocked(gate_case)


def test_an_executable_file_refuses_whatever_its_name(gate_case):
    _gate(gate_case, {"build/plan.md": b"# Synthetic plan\n"}, generated_paths=["build/"])
    command(gate_case["repo"], "update-index", "--chmod=+x", "build/plan.md")
    command(gate_case["repo"], "commit", "-q", "-m", "Synthetic mode")
    gate_case["head"] = command(gate_case["repo"], "rev-parse", "HEAD")
    assert command(gate_case["repo"], "ls-tree", gate_case["head"], "build/plan.md").startswith("100755")
    _blocked(gate_case)


@pytest.mark.parametrize("name", ["package.json", "pyproject.toml", "Makefile", ".gitattributes", "run"])
def test_a_build_file_under_a_listed_prefix_refuses(gate_case, name):
    _gate(gate_case, {"build/" + name: b"synthetic\n"}, generated_paths=["build/"])
    _blocked(gate_case)


@pytest.mark.parametrize("path", [
    "build/.github/notes.md", "build/.vscode/tasks.json", "build/.claude/settings.json", "build/.mcp.json",
    "build/.cursor/rules/x.md", "build/AGENTS.MD", "build/claude.md", "build/requirements-dev.txt",
    "build/tsconfig.base.json", "build/babel.config.json", "build/CMakeLists.txt", "build/dev-requirements.txt",
    "build/pip-constraints.txt", "build/AGENTS.override.md", "build/CLAUDE.local.md", "build/AGENT.md",
    "build/QWEN.md", "build/project.json",
])
def test_settings_and_instructions_under_a_listed_prefix_refuse_at_the_gate(gate_case, path):
    _gate(gate_case, {path: b'{"synthetic": true}\n'}, generated_paths=["build/"])
    _blocked(gate_case)


def test_the_preflight_refuses_the_same_path(gate_case):
    _gate(gate_case, {"src/generated/tool.py": b"VALUE = 1\n"}, generated_paths=["src/generated/"])
    report = policy_preflight(gate_case["repo"], gate_case["base"], gate_case["head"], "gate-policy.json",
                              gate_case["pin"])
    assert report["status"] == "blocked"
    row = next(row for row in report["paths"] if row["path"] == "src/generated/tool.py")
    assert (row["status"], row["code"]) == ("refused", SOURCE)


@pytest.mark.parametrize("files", [
    {"build/plan.md": b"# Synthetic\n" * 5_000}, {"build/map.json": b'{"synthetic": true}\n'},
    {"build/pnpm-lock.yaml": b"lockfileVersion: '9.0'\n"}, {"build/go.sum": b"example.invalid/m v1.0.0 h1:x=\n"},
])
def test_documents_data_and_lock_files_are_still_left_out(gate_case, files):
    _gate(gate_case, files, generated_paths=["build/"])
    report, calls = run(gate_case)
    assert report["verdict"] == "PASS", report["reasons"]
    [(name, data)] = files.items()
    assert report["generated_excluded"] == {"count": 1, "paths": [{"path": name, "bytes": len(data)}]}


# The policy refuses an entry that can never be honoured ------------------------------------------


@pytest.mark.parametrize("entry", [".github/", ".github/workflows/", "build/.github/", "src/generated/client.py",
                                   "build/Makefile", "build/package.json", "build/run", "build/.vscode/",
                                   "docs/.cursor/rules/", ".devcontainer/", "build/AGENTS.MD", "build/tsconfig.json",
                                   "build/.mcp.json"])
def test_an_entry_that_can_never_be_left_out_is_refused_with_the_policy(gate_case, entry):
    change_policy(gate_case, generated_paths=[entry])
    with pytest.raises(AssistantError, match="^" + SOURCE + "$"):
        _policy(gate_case)
    report = policy_preflight(gate_case["repo"], gate_case["base"], gate_case["head"], "gate-policy.json",
                              gate_case["pin"])
    assert report["status"] == "blocked" and SOURCE in [blocker["code"] for blocker in report["blockers"]]


@pytest.mark.parametrize("entry, code", [
    ("build", SOURCE),  # A name with no suffix is refused by name already.
    ("build/maps.json", "invalid_generated_paths"),  # One with a document suffix needs the tree at base.
])
def test_an_entry_naming_a_directory_without_its_slash_is_refused(gate_case, entry, code):
    _gate(gate_case, {}, before={"build/maps.json/part.md": b"# Synthetic\n"}, generated_paths=[entry])
    with pytest.raises(AssistantError, match="^" + code + "$"):
        _policy(gate_case)
    report = policy_preflight(gate_case["repo"], gate_case["base"], gate_case["head"], "gate-policy.json",
                              gate_case["pin"])
    assert report["status"] == "blocked" and code in [blocker["code"] for blocker in report["blockers"]]


def test_an_exact_entry_naming_a_file_is_accepted(gate_case):
    _gate(gate_case, {}, before={"build/plan.md": b"# Synthetic\n"}, generated_paths=["build/plan.md"])
    assert _policy(gate_case).config.generated_paths == ("build/plan.md",)


# The report lists what was not read ---------------------------------------------------------------


def test_a_deleted_file_is_listed_as_deleted(gate_case):
    _gate(gate_case, {}, before={"build/old.md": b"# Synthetic old\n"}, generated_paths=["build/"])
    command(gate_case["repo"], "rm", "-q", "build/old.md")
    command(gate_case["repo"], "commit", "-q", "-m", "Synthetic deletion")
    gate_case["head"] = command(gate_case["repo"], "rev-parse", "HEAD")
    report, _calls = run(gate_case)
    assert report["verdict"] == "PASS", report["reasons"]
    assert report["generated_excluded"] == {"count": 1, "paths": [{"path": "build/old.md", "deleted": True}]}
    assert "- `build/old.md` (deleted)" in summary_markdown(report)


def test_at_most_a_hundred_are_listed_and_the_rest_counted(gate_case):
    files = {f"build/part-{number:03}.md": b"# Synthetic\n" for number in range(103)}
    _gate(gate_case, files, generated_paths=["build/"], max_files=200)
    report, _calls = run(gate_case)
    assert report["verdict"] == "PASS", report["reasons"]
    excluded = report["generated_excluded"]
    assert excluded["count"] == 103 and excluded["not_listed"] == 3 and len(excluded["paths"]) == 100
    assert excluded["paths"][0] == {"path": "build/part-000.md", "bytes": 12}
    validate_model_report(report)
    assert "- and 3 more" in summary_markdown(report)
    # A listing that stops short of the cap counts nothing as not listed.
    excluded["paths"], excluded["not_listed"] = excluded["paths"][:5], 98
    report["report_hash"] = digest(canonical({key: value for key, value in report.items() if key != "report_hash"}))
    with pytest.raises(AssistantError, match="^gate_report_invalid$"):
        validate_model_report(report)


@pytest.mark.parametrize("change", ["line break", "format character", "duplicate"])
def test_a_report_read_from_elsewhere_holds_its_listed_names_to_the_screen(gate_case, change):
    _gate(gate_case, {"build/a.md": b"# Synthetic\n", "build/b.md": b"# Synthetic\n"}, generated_paths=["build/"])
    report, _calls = run(gate_case)
    assert report["verdict"] == "PASS", report["reasons"]
    validate_model_report(report)
    rows = report["generated_excluded"]["paths"]
    rows[1]["path"] = {"line break": "build/b\nname.md", "format character": "build/b\u202ename.md",
                       "duplicate": rows[0]["path"]}[change]
    report["report_hash"] = digest(canonical({key: value for key, value in report.items() if key != "report_hash"}))
    with pytest.raises(AssistantError, match="^gate_report_invalid$"):
        validate_model_report(report)
    with pytest.raises(AssistantError, match="^gate_report_invalid$"):  # The summary validates before it prints.
        summary_markdown(report)


@pytest.mark.parametrize("name", ["build/odd\nname.md", "build/odd\rname.md", "build/odd\tname.md",
                                  "build/odd\x1bname.md", "build/odd\u2028name.md", "build/odd\u200bname.md"])
def test_a_name_with_a_control_or_format_character_refuses_before_any_listing(gate_case, name):
    _gate(gate_case, {}, generated_paths=["build/"])
    gate_case["head"] = _commit_name(gate_case["repo"], gate_case["head"], name, b"# Synthetic\n")
    report, calls = run(gate_case)
    # The name rules refuse it first, so it never reaches the report's listing or the line-based summary.
    assert report["verdict"] == "BLOCKED" and report["reasons"] == ["unsafe_path"] and not calls
    assert "generated_excluded" not in report and "odd" not in summary_markdown(report)


def test_a_name_that_would_break_the_summary_is_not_printed_there(gate_case):
    _gate(gate_case, {"build/odd`name.md": b"# Synthetic\n"}, generated_paths=["build/"])
    report, _calls = run(gate_case)
    assert report["verdict"] == "PASS", report["reasons"]
    summary = summary_markdown(report)
    assert "odd`name" not in summary and "- [redacted] (12 bytes)" in summary
