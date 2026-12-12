"""control_character_paths: a test that holds a control character on purpose can be reviewed.

Every control character is built at run time, so this file holds none of its own.
"""
from copy import deepcopy
from dataclasses import replace
import json

import pytest

from conftest import command
from finassist.cli import main
from finassist.config import Config, config_hash, load_config
from finassist.errors import AssistantError
from finassist.hidden_text import PRINTED_CONTROLS, check_hidden, hidden, render_controls
from finassist.patching import apply_patch_artifact, patch_paths, rollback_patch
from finassist.security import canonical, check_context_document, check_text, digest
from test_forbidden_token_gate import candidate
from test_model_gate import change_policy, run
from test_providers_review import envelope

pytest_plugins = ("test_model_gate", "test_model_policy")

TESTS = ("tests/",)
BEL, ESC = chr(0x07), chr(0x1B)
TEST = 'def test_rejects_a_bell():\n    assert reject("ab' + BEL + 'cd")\n'  # the case in the issue
PRINTED = [chr(code) for first, last in PRINTED_CONTROLS for code in range(first, last + 1)]


# --- Which characters -------------------------------------------------------

def test_the_printed_controls_are_those_below_a_space_that_are_not_allowed_anyway():
    allowed = {"\t", "\n", "\x0c", "\r"}
    assert set(PRINTED) == {chr(code) for code in range(1, 0x20)} - allowed
    for character in PRINTED:
        # JSON writes each as an escape, so a model reads it as text.
        assert json.dumps(character) in ('"\\u%04x"' % ord(character), '"\\b"')
        assert canonical(character).decode().isascii()
        assert hidden("x" + character, controls=True) is None
        assert hidden("x" + character) == ("control_character", [1])


@pytest.mark.parametrize("character,rule", [
    (chr(0x7F), "control_character"),       # delete: JSON carries it as it is
    (chr(0x9B), "control_character"),       # a control from U+0080, such as the one that begins a terminal sequence
    (chr(0x202E), "bidirectional_control"),
    (chr(0x200B), "invisible_character"),
    (chr(0xE0041), "tag_character"),
    (chr(0xFEFF), "byte_order_mark"),
])
def test_every_other_hidden_character_is_refused_in_a_listed_file(character, rule):
    text = "x = 1\ny = '" + BEL + "'\nz = '" + character + "'\n"
    assert hidden(text, file=True, controls=True) == (rule, [3])
    with pytest.raises(AssistantError, match="^hidden_characters$"):
        check_text(text, source_path="tests/test_input.py", controls=TESTS)


def test_a_listed_file_still_names_the_lines_of_what_it_may_not_hold():
    text = BEL + "\n" + chr(0x200B) + "\n" + ESC + "\n" + chr(0x202E) + "\n"
    assert hidden(text, controls=True) == ("invisible_character", [2, 4])
    assert hidden(text) == ("control_character", [1, 2, 3, 4])


# --- Where ------------------------------------------------------------------

def test_only_a_file_read_with_a_listed_path_may_hold_one():
    check_text(TEST, source_path="tests/test_input.py", controls=TESTS)
    for path in ("src/input.py", None):
        with pytest.raises(AssistantError, match="^hidden_characters$") as refusal:
            check_text(TEST, source_path=path, controls=TESTS)
        assert refusal.value.local_details["rule"] == "control_character"
    with pytest.raises(AssistantError, match="^hidden_characters$"):
        check_text(TEST, source_path="tests/test_input.py")
    with pytest.raises(AssistantError, match="^hidden_characters$"):
        check_hidden(TEST)


def test_a_packet_holds_a_listed_file_and_nothing_else_may_hold_one():
    files = [{"path": "tests/test_input.py", "before": None, "after": TEST}]
    check_context_document({"files": files}, controls=TESTS)
    with pytest.raises(AssistantError, match="^hidden_characters$"):
        check_context_document({"files": files})
    with pytest.raises(AssistantError, match="^hidden_characters$"):  # another field of the request
        check_context_document({"files": files, "note": BEL}, controls=TESTS)


def test_a_related_line_of_a_listed_file_may_hold_one():
    from finassist.related import verify_related

    block = {"rule_version": 1, "budget_bytes": 24_000, "skipped": [], "skipped_count": 0, "snippets": [{
        "path": "tests/helper.py", "symbol": "helper", "relation": "caller",
        "reference": {"path": "src/app.py", "symbol": "main"}, "lines": [[1, "BELL = '" + BEL + "'"]],
        "sha256": "0" * 64}]}
    listed = replace(Config(), related_context="related", control_character_paths=TESTS).validate()
    strict = replace(Config(), related_context="related").validate()
    verify_related(block, ["src/app.py"], listed, lambda path: False)
    with pytest.raises(AssistantError, match="^hidden_characters$"):
        verify_related(block, ["src/app.py"], strict, lambda path: False)


def test_a_request_with_a_related_line_of_a_listed_file_is_screened_as_that_file():
    """What a review sends is read last by check_context_document: a related line may hold what its file may."""
    def request(path, symbol="helper"):
        return {"head": "0" * 40, "files": [{"path": "src/app.py", "before": None, "after": "x = 1\n"}],
                "related": {"snippets": [{"path": path, "symbol": symbol,
                                          "lines": [[1, "def helper(sample='ab" + BEL + "cd'):"]]}]}}

    sent = request("tests/helper.py")
    kept = deepcopy(sent)
    check_context_document(sent, controls=TESTS)
    assert sent == kept  # what is screened is a copy: the request goes out as it came in
    for document, controls in ((request("tests/helper.py"), ()), (request("src/helper.py"), TESTS),
                               (request("tests/helper.py", "helper" + BEL), TESTS)):
        with pytest.raises(AssistantError, match="^hidden_characters$"):
            check_context_document(document, controls=controls)
    other = request("tests/helper.py")
    other["related"]["snippets"][0]["lines"][0][1] += chr(0x200B)
    with pytest.raises(AssistantError, match="^hidden_characters$"):
        check_context_document(other, controls=TESTS)


@pytest.mark.parametrize("related", [None, "none", {"snippets": None}, {"snippets": [{}]}, {"snippets": ["x"]},
                                     {"snippets": [{"path": "tests/helper.py", "lines": None}]},
                                     {"snippets": [{"path": "tests/helper.py", "lines": [[1, 2], ["x"], "x"]}]}])
def test_a_context_document_of_another_shape_is_read_strictly_and_never_raises_another_error(related):
    document = {"files": [], "related": related}
    check_context_document(document, controls=TESTS)
    with pytest.raises(AssistantError, match="^hidden_characters$"):
        check_context_document({"files": [], "related": [related, BEL]}, controls=TESTS)


def test_a_proposed_patch_that_holds_one_is_refused():
    """A patch is shown to people and handed to git: it may not hold one, even for a listed file."""
    config = replace(Config(), control_character_paths=TESTS).validate()
    path = "tests/test_input.py"
    supplied = [{"path": path, "before": None, "after": "import re\n\n" + TEST}]
    header = "diff --git a/%s b/%s\n--- a/%s\n+++ b/%s\n" % (path, path, path, path)
    away = header + "@@ -1,2 +1,2 @@\n-import re\n+import json\n \n"
    assert patch_paths(away, config, source_files=supplied) == [path]
    across = header + "@@ -3,2 +3,2 @@\n %s-%s+%s" % (
        TEST.splitlines(keepends=True)[0], TEST.splitlines(keepends=True)[1], '    assert reject("ab' + BEL + 'cde")\n')
    with pytest.raises(AssistantError, match="^hidden_characters$"):
        patch_paths(across, config, source_files=supplied)


# --- The setting ------------------------------------------------------------

def test_the_default_is_empty_and_leaves_the_configuration_hash_as_it_was():
    assert Config().control_character_paths == ()
    assert config_hash(load_config(content=b'{"control_character_paths": []}')) == config_hash(Config())
    assert config_hash(replace(Config(), control_character_paths=TESTS).validate()) != config_hash(Config())
    loaded = load_config(content=b'{"control_character_paths": ["tests/", "*.spec.ts"]}')
    assert loaded.control_character_paths == ("tests/", "*.spec.ts")
    assert loaded.controls("tests/test_input.py") and not loaded.controls("src/input.py")
    assert not loaded.placeholder("tests/test_input.py")  # the two lists are separate


@pytest.mark.parametrize("entries", [["tests/", "tests/"], ["*.py"], ["*"], ["tests//"], ["../tests/"], [".git/"],
                                     ["tests/?.py"], "tests/", [1], ["t%d/" % number for number in range(65)]])
def test_an_entry_that_is_not_a_safe_prefix_path_or_pattern_is_refused(entries):
    with pytest.raises(AssistantError, match="^invalid_control_character_paths$|^invalid_list$|^config_"):
        load_config(content=json.dumps({"control_character_paths": entries}).encode())


def test_a_bad_entry_is_refused_with_its_own_code():
    with pytest.raises(AssistantError, match="^invalid_control_character_paths$"):
        load_config(content=b'{"control_character_paths": ["*.py"]}')


# --- What a model gives back ------------------------------------------------

def test_a_quoted_control_is_written_as_the_escape_the_model_was_sent():
    reply = {"summary": "The test passes " + BEL + ".", "findings": [{"claim": ESC + "[2J", "line": 2}],
             "k" + BEL: [BEL, None, 1]}
    shown = render_controls(reply)
    assert shown == {"summary": "The test passes \\u0007.", "findings": [{"claim": "\\u001b[2J", "line": 2}],
                     "k\\u0007": ["\\u0007", None, 1]}
    assert hidden(canonical(shown).decode()) is None and json.loads(json.dumps(shown)) == shown
    for kept in (chr(0x7F), chr(0x9B), chr(0x200B)):  # the screen still reads everything else
        assert render_controls(kept) == kept


# --- The routes, end to end -------------------------------------------------

def commit_test(repo):
    (repo / "tests").mkdir(exist_ok=True)
    (repo / "tests/test_input.py").write_text(TEST, encoding="utf-8", newline="\n")
    command(repo, "add", "tests/test_input.py")
    command(repo, "commit", "-q", "-m", "Synthetic input test")
    return command(repo, "rev-parse", "HEAD")


def test_doctor_and_plan_review_the_test_with_the_setting_only(repository, tmp_path, capsys):
    repo, base, _head = repository
    head = commit_test(repo)
    for entries in ([], ["tests/"]):
        config = tmp_path / ("config-%d.json" % len(entries))
        config.write_text(json.dumps({"schema_version": 1, "control_character_paths": entries}), encoding="utf-8")
        main(["--config", str(config), "doctor", "--repo", str(repo), "--base", base, "--head", head])
        report = json.loads(capsys.readouterr().out)
        row = next(row for row in report["paths"] if row["path"] == "tests/test_input.py")
        warnings = [warning["code"] for warning in report["warnings"]]
        packet = tmp_path / ("packet-%d.json" % len(entries))
        code = main(["--config", str(config), "plan", "--repo", str(repo), "--base", base, "--head", head,
                     "--output", str(packet)])
        capsys.readouterr()
        if entries:
            assert row == {"path": "tests/test_input.py", "status": "included", "control_characters": "allowed"}
            assert "control_characters_allowed" in warnings
            assert code == 0
            files = json.loads(packet.read_text(encoding="utf-8"))["files"]
            assert any(file["after"] == TEST for file in files)
            assert "\\u0007" in packet.read_text(encoding="utf-8")  # as the model will read it
        else:
            assert row["status"] == "refused" and row["code"] == "hidden_characters"
            assert row["rule"] == "control_character" and row["lines"] == [2]
            assert "control_characters_allowed" not in warnings
            assert code != 0 and not packet.exists()


def test_a_gate_reviews_the_test_when_its_policy_lists_the_path(gate_case):
    change_policy(gate_case, allow_paths=["src/", "tests/"], control_character_paths=["tests/"])
    (gate_case["repo"] / "tests").mkdir(exist_ok=True)
    candidate(gate_case, TEST, name="tests/test_input.py")
    received = []

    def handler(packet):
        received.extend(file["after"] for file in packet["files"])
        # The model quotes the line it read: JSON gives the control back.
        return envelope(json.dumps({"head": packet["head"], "summary": 'reject("ab' + BEL + 'cd") is tested.',
                                    "reviewed_paths": [file["path"] for file in packet["files"]], "findings": []}))

    report, calls = run(gate_case, handler)
    assert report["verdict"] == "PASS" and len(calls) == 1
    assert any(TEST in text for text in received)


def test_a_gate_refuses_the_test_when_its_policy_does_not_list_the_path(gate_case):
    change_policy(gate_case, allow_paths=["src/", "tests/"])
    (gate_case["repo"] / "tests").mkdir(exist_ok=True)
    candidate(gate_case, TEST, name="tests/test_input.py")
    report, calls = run(gate_case)
    assert report["verdict"] == "BLOCKED" and not calls


def test_a_gate_reply_with_another_hidden_character_is_still_refused(gate_case):
    change_policy(gate_case, allow_paths=["src/", "tests/"], control_character_paths=["tests/"])
    (gate_case["repo"] / "tests").mkdir(exist_ok=True)
    candidate(gate_case, TEST, name="tests/test_input.py")

    def handler(packet):
        return envelope(json.dumps({"head": packet["head"], "summary": "fine" + chr(0x202E),
                                    "reviewed_paths": [file["path"] for file in packet["files"]], "findings": []}))

    report, calls = run(gate_case, handler)
    assert report["verdict"] != "PASS" and len(calls) == 1


def test_a_proposal_summary_shows_a_quoted_control_as_an_escape(repository, tmp_path, monkeypatch):
    from finassist.scope import build_packet
    from test_patching_runner import artifact
    from test_proposal import generate
    from test_providers_review import model_config

    repo, base, head = repository
    candidate = artifact(repo, head)
    candidate["summary"] = "Keeps reject(" + BEL + ") as it was."
    packet = build_packet(repo, base, head, Config())
    with pytest.raises(AssistantError, match="^hidden_characters$"):
        generate(packet, model_config(), tmp_path, candidate, monkeypatch)
    listed = replace(model_config(), control_character_paths=TESTS)
    generated = generate(packet, listed, tmp_path, candidate, monkeypatch)
    assert generated["artifact"]["summary"] == "Keeps reject(\\u0007) as it was."
    assert generated["artifact"]["patch"] == candidate["patch"]


def test_a_gate_reply_that_spells_the_key_once_its_controls_are_escapes_is_refused(gate_case, monkeypatch):
    key = "fictional\\u0007value"  # A key holding the text of an escape, as no provider issues.
    monkeypatch.setenv("REVIEW_PROVIDER_KEY", key)
    change_policy(gate_case, allow_paths=["src/", "tests/"], control_character_paths=["tests/"])
    (gate_case["repo"] / "tests").mkdir(exist_ok=True)
    candidate(gate_case, TEST, name="tests/test_input.py")

    def handler(packet):
        text = json.dumps({"head": packet["head"], "summary": "fictional" + BEL + "value",
                           "reviewed_paths": [file["path"] for file in packet["files"]], "findings": []})
        # Neither the text nor the value holds the key; it appears once the bell is written as an escape.
        text = text.replace("\\u0007value", "\\u0007val\\u0075e")
        assert key not in text
        return envelope(text)

    report, calls = run(gate_case, handler)
    assert len(calls) == 1 and report["verdict"] == "BLOCKED"
    assert report["reasons"] == ["gate_provider_echoed_key"]


def test_an_approved_patch_applies_to_and_rolls_back_from_a_listed_file(repository):
    """The bell sits on a line the patch does not touch or quote: a patch may never hold one itself."""
    repo, _base, _head = repository
    path = repo / "tests/test_input.py"
    # The bell on line 11, beyond the patch's three lines of context, which are not blank.
    original = "import re\nimport io\nimport os\nimport sys\n" + "\n" * 5 + TEST
    path.parent.mkdir(exist_ok=True)
    path.write_text(original, encoding="utf-8", newline="\n")
    command(repo, "add", "tests/test_input.py")
    command(repo, "commit", "-q", "-m", "Synthetic input test")
    head = command(repo, "rev-parse", "HEAD")
    changed = original.replace("import re", "import json")
    path.write_text(changed, encoding="utf-8", newline="\n")
    patch = command(repo, "diff", "--no-ext-diff", "--no-textconv") + "\n"
    path.write_text(original, encoding="utf-8", newline="\n")
    assert BEL not in patch
    proposal = {"head": head, "patch": patch, "summary": "Import json"}
    approved = digest(canonical(proposal))
    listed = replace(Config(), allow_paths=tuple(dict.fromkeys((*Config().allow_paths, "tests/"))),
                     control_character_paths=TESTS)
    with pytest.raises(AssistantError, match="^hidden_characters$"):
        apply_patch_artifact(repo, proposal, approved, replace(listed, control_character_paths=()))
    assert path.read_text(encoding="utf-8") == original
    apply_patch_artifact(repo, proposal, approved, listed)
    assert path.read_text(encoding="utf-8") == changed
    rollback_patch(repo, approved, listed)
    assert path.read_text(encoding="utf-8") == original
