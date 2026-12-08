"""Python fences in Markdown (#65): the text rules read the document, Python's parser reads each Python fence.

Synthetic values only. Secret-shaped values are assembled at runtime so this file
contains no credential-shaped literal of its own.
"""
import pytest

from finassist.errors import AssistantError
from finassist.markdown_python import fence_credential_hits, python_fences
from finassist.security import check_text
from test_forbidden_token_gate import candidate
from test_model_gate import run

pytest_plugins = ("test_model_gate", "test_model_policy")

KEY = "".join(["Zq7Lm2", "Xp9Rt4", "Vw8"])
Q = '"'
PW, AK = "pass" + "word", "api" + "_key"
TYPED = f"{PW}: str = {Q}{KEY}{Q}"   # the shape the text rules miss
BENIGN = f"{PW}: str = settings.{PW}"  # an annotation and a name: no literal


def refusal(text, path="README.md", **options):
    with pytest.raises(AssistantError, match="^sensitive_content$") as caught:
        check_text(text, source_path=path, **options)
    error = caught.value
    assert KEY not in str(error) and KEY not in repr(error.local_details)
    return error.local_details


def passes(text, path="README.md", **options):
    check_text(text, source_path=path, **options)


def test_the_typed_literal_alone_passes_the_text_rules():
    passes(TYPED + "\n", "notes.txt")  # why the fence needs Python's parser


def test_typed_literal_in_a_python_fence_is_refused_on_its_line():
    details = refusal(f"# Setup\n\n```python\nimport os\n{TYPED}\n```\n")
    assert details["rule"] == "credential_label" and details["lines"] == [5]


def test_benign_annotation_in_a_python_fence_passes():
    passes(f"```python\n{BENIGN}\ntimeout: int = 30\n```\n")


def test_screening_continues_after_a_benign_block():
    text = f"```python\n{BENIGN}\n```\n\nText.\n\n```py\nclient.connect({PW}={Q}{KEY}{Q})\n```\n"
    assert refusal(text)["lines"] == [8]


@pytest.mark.parametrize("opening,closing", [
    ("```python", "```"), ("~~~python", "~~~"), ("````py", "````"), ("~~~~ Python3", "~~~~~"),
    ("```PY", "```"), ("``` python title=settings.py", "```"), ("```{.python}", "```"), ("   ```py3", "```"),
])
def test_backtick_and_tilde_fences_and_info_strings(opening, closing):
    refusal(f"{opening}\n{TYPED}\n{closing}\n")


def test_a_shorter_python_fence_inside_a_longer_fence_is_read():
    text = f"````markdown\nExample:\n\n```python\n{TYPED}\n```\n````\n"
    assert refusal(text)["lines"] == [5]


def test_a_longer_python_fence_keeps_shorter_fence_lines_as_its_own_content():
    # The ``` lines sit inside a Python string, so the block parses whole and holds no literal.
    passes(f"````python\ndoc = '''\n```\n'''\n{BENIGN}\n````\n")
    assert python_fences("````python\ndoc = '''\n```\n'''\n````\n") == [(2, "doc = '''\n```\n'''\n")]


def test_a_fence_never_closed_runs_to_the_end_of_the_document():
    assert refusal(f"Intro\n\n```python\nimport os\n\n{TYPED}\n")["lines"] == [6]


@pytest.mark.parametrize("block,line", [
    (f">>> import os\n>>> {TYPED}\n", 2),                                      # interpreter prompts
    (f"def connect():\n    ...\n    {TYPED}\n    more(\n", 3),                  # an elided, broken block
    (f"if x\ndef connect({AK}: str = {Q}{KEY}{Q}):\n", 2),                     # a compound header alone
    (f"{TYPED}  # then\nthis line ( does not parse\n", 1),
])
def test_a_block_that_does_not_parse_is_read_line_by_line(block, line):
    assert refusal(f"```python\n{block}```\n")["lines"] == [line + 1]


def test_lines_that_parse_nowhere_keep_only_the_text_rules():
    passes(f"```python\n{PW}: str = (\n    {Q}{KEY}{Q}\nif\n```\n")  # documented: split across lines
    refusal(f"```python\n{PW} = {KEY} (\n```\n")  # the text rules still read unquoted values


def test_a_large_broken_block_parses_only_lines_that_can_hold_a_credential(monkeypatch):
    import finassist.markdown_python as module
    parsed = []
    real = module.python_screen
    monkeypatch.setattr(module, "python_screen", lambda text: parsed.append(text) or real(text))
    block = "if\n" + "value = 'x' + str(1)\n" * 5000 + f"{TYPED}\n"
    assert [line for line, _ in fence_credential_hits(block, 1)] == [5002]
    assert len(parsed) == 2  # the whole block once, then the one line with a credential word


def test_block_text_is_never_run(tmp_path, monkeypatch):
    marker = tmp_path / "ran"
    monkeypatch.chdir(tmp_path)
    passes(f"```python\nopen({Q}ran{Q}, {Q}w{Q}).write({Q}x{Q})\n__import__({Q}os{Q}).system({Q}touch ran{Q})\n```\n")
    assert not marker.exists()


@pytest.mark.parametrize("text", [
    f"{TYPED}\n",                                          # plain Markdown: the text rules, as before
    f"```yaml\n{TYPED}\n```\n",                            # other languages: the text rules, as before
    f"```text\n{TYPED}\n```\n",
    f"```\n{TYPED}\n```\n",                                # no language named
    f"> ```python\n> {TYPED}\n> ```\n",                     # documented: fences in block quotes
    f"    {TYPED}\n",                                      # indented code block
    f"```py`thon\n{TYPED}\n```\n",                         # a backtick in the info string: not a fence
])
def test_plain_markdown_and_other_fences_keep_their_screening(text):
    passes(text)


def test_other_languages_still_refuse_what_the_text_rules_refuse():
    refusal(f"```yaml\n{PW}: {Q}{KEY}{Q}\n```\n")
    refusal(f"```python\n{BENIGN}\n```\nghp_{'a' * 36}\n")  # known formats read the whole document


def test_only_markdown_paths_read_python_fences():
    passes(f"```python\n{TYPED}\n```\n", "notes.txt")
    passes(f"```python\n{TYPED}\n```\n", "page.rst")
    refusal(f"```python\n{TYPED}\n```\n", "docs/Guide.MARKDOWN")


def test_placeholder_paths_keep_account_numbers_only():
    text = f"```python\n{TYPED}\n```\n"
    passes(text, "docs/setup.md", placeholders=("docs/",))
    assert refusal("```python\naccount_number: int = 12345678\n```\n", "docs/setup.md",
                   placeholders=("docs/",))["rule"] == "account_label"


def test_crlf_and_lone_cr_lines_keep_their_numbers():
    assert refusal(f"x\r\n```python\r\n{TYPED}\r\n```\r\n")["lines"] == [3]
    assert refusal(f"x\r```python\r\r{TYPED}\r```\r")["lines"] == [4]


def test_fence_helpers_report_document_lines():
    text = f"a\n```python\nimport os\n{TYPED}\n```\n~~~py\n{BENIGN}\n~~~\n"
    blocks = python_fences(text)
    assert [first for first, _ in blocks] == [3, 7]
    assert fence_credential_hits(blocks[0][1], blocks[0][0]) == [(4, "secret")]
    assert fence_credential_hits(blocks[1][1], blocks[1][0]) == []


def test_python_fence_credential_never_dispatches_or_reserves(gate_case, monkeypatch):
    candidate(gate_case, f"# Setup\n\n```python\n{TYPED}\n```\n", name="src/SETUP.md")
    monkeypatch.delenv("REVIEW_PROVIDER_KEY")
    report, calls = run(gate_case)
    assert report["verdict"] == "BLOCKED" and report["reasons"] == ["sensitive_content"] and not calls
    assert not (gate_case["state"] / "audit.sqlite").exists()


def _nested_reference(text):
    """The first, quadratic reading of the fences, kept as the oracle for the linear scan."""
    import re
    from finassist.markdown_python import PYTHON_INFO, _info_word
    opening_shape = re.compile(r"( {0,3})(`{3,}|~{3,})(.*)")
    found, work = [], [(re.split(r"\r\n|\r|\n", text), 1)]
    while work:
        lines, first = work.pop()
        index = 0
        while index < len(lines):
            opening = opening_shape.fullmatch(lines[index])
            if opening is None or (opening.group(2)[0] == "`" and "`" in opening.group(3)):
                index += 1
                continue
            indent, fence, info = len(opening.group(1)), opening.group(2), opening.group(3)
            closing = re.compile(" {0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + ",}[ \t]*")
            end = index + 1
            while end < len(lines) and closing.fullmatch(lines[end]) is None:
                end += 1
            body = [re.sub("^ {0,%d}" % indent, "", line) for line in lines[index + 1:end]]
            if _info_word(info) in PYTHON_INFO:
                found.append((first + index + 1, "\n".join(body) + "\n"))
            elif body:
                work.append((body, first + index + 1))
            index = end + 1
    return sorted(found)


def test_the_linear_scan_finds_what_the_nested_reading_finds():
    import random
    pieces = ["```", "````", "~~~", "~~~~", "```python", "````py", "~~~python3", "```text", "~~~~ md",
              "``` `x`", "text", "x = 1", "", "```\t", "~~~~~"]
    chooser = random.Random(65)
    for _ in range(3000):
        lines = [" " * chooser.choice((0, 0, 0, 1, 2, 3, 4, 5, 7)) + chooser.choice(pieces)
                 for _ in range(chooser.randrange(1, 14))]
        text = "\n".join(lines) + chooser.choice(("", "\n"))
        assert python_fences(text) == _nested_reference(text), text


@pytest.mark.alone
def test_fences_never_closed_one_inside_another_are_read_in_one_pass():
    import time
    chained = "```text\n" * 50_000 + f"```python\n{TYPED}\n"
    began = time.perf_counter()
    assert [first for first, _ in python_fences(chained)] == [50_002]
    nested = "".join("~" * (3 + depth) + " text\n" for depth in range(400)) + "x\n" * 20_000
    assert python_fences(nested) == []
    shorter_after = "````text\n" * 25_000 + "```\n" * 25_000 + "    ````\n" * 25_000  # none closes them
    assert python_fences(shorter_after) == []
    assert time.perf_counter() - began < 20  # the nested reading took minutes for the first alone


@pytest.mark.parametrize("comment", ["# a demo", "# don't use it", '# the "demo" key: see below'])
def test_a_compound_header_with_a_comment_is_read_as_a_header(comment):
    block = f"if x\ndef connect({AK}: str = {Q}{KEY}{Q}):  {comment}\n"
    assert refusal(f"```python\n{block}```\n")["lines"] == [3]


def test_a_refusal_counts_each_line_once():
    from finassist.refusal import NAMED_LINES, sensitive
    assert "more_lines" not in sensitive("credential_label", [1, 1] * NAMED_LINES).local_details
    assert sensitive("credential_label", list(range(NAMED_LINES + 1))).local_details["more_lines"] is True
