"""Explicitly marked Python fences in Markdown, for the credential screen.

The whole document is screened with the text rules first. This module finds each fenced block
whose info string names Python and gives the credential-named literals Python's own parser
finds in it. Block text is data: it is tokenized and parsed, never compiled or run.
"""

from __future__ import annotations

from pathlib import PurePosixPath
import re

from .python_source import python_screen
from .refusal import sensitive

MARKDOWN_SUFFIXES = frozenset({".md", ".markdown"})
# The first word of the info string, in any letter case; `{.python}` is the attribute form.
PYTHON_INFO = frozenset({"python", "py", "python3", "py3"})

_LINES = re.compile(r"\r\n|\r|\n")
_OPENING = re.compile(r"( {0,3})(`{3,}|~{3,})(.*)")
_PROMPT = re.compile(r"(?:>>>|\.\.\.)(?: |$)")
_LITERAL = re.compile(r"[\"'0-9]")  # a line without a quote or a digit holds no literal
# Every credential name the parser looks for ends with one of these words, so a line without one
# holds no credential-named literal and is not parsed on its own.
_LABEL_WORD = re.compile(r"key|pass|secret|token|account|routing", re.IGNORECASE)


def is_markdown_path(path: str | None) -> bool:
    return path is not None and PurePosixPath(path).suffix.lower() in MARKDOWN_SUFFIXES


def _info_word(info: str) -> str:
    words = info.split(maxsplit=1)
    return words[0].strip("{}").lstrip(".").lower() if words else ""


def python_fences(text: str) -> list[tuple[int, str]]:
    """(line of the block's first content line, block text) for each Python fence.

    Fences follow CommonMark: up to three spaces of indent, three or more backticks or tildes,
    closed by a fence of the same character at least as long; a fence never closed runs to the
    end of the document. A fence inside another fence is content. When the outer fence is not
    Python, its content is read again for Python fences, so a shorter Python fence shown inside
    a longer one is still screened.
    """
    found = []
    work = [(_LINES.split(text), 1)]
    while work:
        lines, first = work.pop()
        index = 0
        while index < len(lines):
            opening = _OPENING.fullmatch(lines[index])
            if opening is None or (opening.group(2)[0] == "`" and "`" in opening.group(3)):
                index += 1
                continue
            indent, fence, info = len(opening.group(1)), opening.group(2), opening.group(3)
            closing = re.compile(" {0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + ",}[ \t]*")
            end = index + 1
            while end < len(lines) and closing.fullmatch(lines[end]) is None:
                end += 1
            body = [re.sub("^ {0,%d}" % indent, "", line) for line in lines[index + 1:end]]
            start = first + index + 1
            if _info_word(info) in PYTHON_INFO:
                found.append((start, "\n".join(body) + "\n"))
            elif body:
                work.append((body, start))
            index = end + 1
    return sorted(found)


def fence_credential_hits(block: str, first_line: int) -> list[tuple[int, str]]:
    """(document line, kind) of each credential-named literal in one Python fence.

    A block that tokenizes and parses is read whole. One that does not, such as a snippet with
    interpreter prompts or with lines left out, is read line by line: each line, with a `>>>`
    or `...` prompt and its indent removed, is parsed on its own, and a line ending in `:` is
    read as the header of a compound statement. A line that still does not parse keeps only the
    text rules, which have already read the whole document.
    """
    screen = python_screen(block)
    if screen is not None:
        return [(first_line + line - 1, kind) for line, kind in screen.credential_hits]
    hits = []
    for offset, line in enumerate(block.split("\n")):
        code = line.strip()
        prompt = _PROMPT.match(code)
        if prompt is not None:
            code = code[prompt.end():].strip()
        if not _LITERAL.search(code) or not _LABEL_WORD.search(code):
            continue
        if code.endswith(":"):
            code += " ..."
        screen = python_screen(code + "\n")
        if screen is not None:
            hits += [(first_line + offset, kind) for _line, kind in screen.credential_hits]
    return hits


def screen_markdown_python(text: str, credential_labels: bool) -> None:
    """After the text rules: refuse a credential-named literal in any Python fence, with its lines.

    With `credential_labels` off (a placeholder path) only account and routing numbers are refused.
    """
    hits = []
    for first_line, block in python_fences(text):
        hits += [(line, "account_label" if kind == "account" else "credential_label")
                 for line, kind in fence_credential_hits(block, first_line)
                 if credential_labels or kind == "account"]
    if hits:
        rule = min(hits)[1]
        raise sensitive(rule, [line for line, name in hits if name == rule])
