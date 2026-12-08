"""Explicitly marked Python fences in Markdown, for the credential screen.

The whole document is screened with the text rules first. This module finds each fenced block
whose info string names Python and gives the credential-named literals Python's own parser
finds in it. Block text is data: it is tokenized and parsed, never compiled or run.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
import io
from pathlib import PurePosixPath
import re
import tokenize

from .python_source import python_screen
from .refusal import sensitive

MARKDOWN_SUFFIXES = frozenset({".md", ".markdown"})
# The first word of the info string, in any letter case; `{.python}` is the attribute form.
PYTHON_INFO = frozenset({"python", "py", "python3", "py3"})

_LINES = re.compile(r"\r\n|\r|\n")
_FENCE_LINE = re.compile(r"( *)(`{3,}|~{3,})(.*)")  # a fence after any indent; the scan checks the indent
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

    Each line is classified once, and each is read by one scan only: a fence's content is read
    by the scan of that fence, and the scan around it goes on after its closing line. The indent
    a fence strips from its content is kept as a running count of spaces rather than as copied
    lines, since removing up to a spaces and then up to b is removing up to a + b. A fence never
    closed holds the rest of its range, so the scan goes on inside it. A closing fence is found
    with a search tree over the bare fence lines of its character, in time logarithmic in their
    number; one tree is built for each depth of stripped indent the scan reaches.
    """
    lines = _LINES.split(text)
    marks = []  # (leading spaces, fence character, fence length, info) of each fence-shaped line
    bare = {"`": [], "~": []}  # indexes of fence lines with nothing after the fence but blanks
    for index, line in enumerate(lines):
        shape = _FENCE_LINE.fullmatch(line)
        if shape is None:
            marks.append(None)
            continue
        info = shape.group(3)
        marks.append((len(shape.group(1)), shape.group(2)[0], len(shape.group(2)), info))
        if info.strip(" \t") == "":
            bare[shape.group(2)[0]].append(index)
    found, closers = [], {}
    work = [(0, len(lines), 0)]  # (first index, end index, spaces already removed)
    while work:
        index, stop, cut = work.pop()
        while index < stop:
            mark = marks[index]
            if mark is None or mark[0] - cut > 3 or (mark[1] == "`" and "`" in mark[3]):
                index += 1
                continue
            spaces, char, length, info = mark
            indent = max(0, spaces - cut)
            candidates = bare[char]
            reach = (char, cut)
            if reach not in closers:  # lengths of the lines that can close a fence at this indent
                closers[reach] = _Longest([marks[line][2] if marks[line][0] - cut <= 3 else 0
                                           for line in candidates])
            found_at = closers[reach].first(bisect_right(candidates, index), bisect_left(candidates, stop), length)
            end = stop if found_at is None else candidates[found_at]
            inner = cut + indent
            if _info_word(info) in PYTHON_INFO:
                body = [_strip_spaces(line, inner) for line in lines[index + 1:end]]
                found.append((index + 2, "\n".join(body) + "\n"))
                index = end + 1
            elif end == stop:  # never closed: its content is the rest of this range
                index, cut = index + 1, inner
            else:
                if end > index + 1:
                    work.append((index + 1, end, inner))
                index = end + 1
    return sorted(found)


def _strip_spaces(line: str, count: int) -> str:
    """The line without up to `count` leading spaces."""
    keep = len(line) - len(line.lstrip(" "))
    return line[min(keep, count):]


class _Longest:
    """A segment tree of maxima: the leftmost value in a range that is at least a bound."""

    def __init__(self, values: list[int]):
        self._size = 1
        while self._size < len(values):
            self._size *= 2
        self._tree = [0] * (2 * self._size)
        self._tree[self._size:self._size + len(values)] = values
        for node in range(self._size - 1, 0, -1):
            self._tree[node] = max(self._tree[2 * node], self._tree[2 * node + 1])

    def first(self, start: int, stop: int, bound: int) -> int | None:
        """The leftmost index in [start, stop) whose value is at least `bound`, or None.

        A node is entered only when its maximum reaches the bound, so outside the two edges of
        the range every node entered holds an answer: the walk is logarithmic in the size.
        """
        def walk(node: int, low: int, high: int) -> int | None:
            if high <= start or low >= stop or self._tree[node] < bound:
                return None
            if high - low == 1:
                return low
            middle = (low + high) // 2
            left = walk(2 * node, low, middle)
            return left if left is not None else walk(2 * node + 1, middle, high)
        return walk(1, 0, self._size) if start < stop else None


def _without_comment(code: str) -> str:
    """The line without a trailing comment, found by Python's tokenizer (which runs nothing)."""
    try:
        for token in tokenize.generate_tokens(io.StringIO(code).readline):
            if token.type == tokenize.COMMENT:
                return code[:token.start[1]].rstrip()
    except (tokenize.TokenError, SyntaxError, ValueError):
        pass
    return code


def fence_credential_hits(block: str, first_line: int) -> list[tuple[int, str]]:
    """(document line, kind) of each credential-named literal in one Python fence.

    A block that tokenizes and parses is read whole. One that does not, such as a snippet with
    interpreter prompts or with lines left out, is read line by line: each line, with a `>>>`
    or `...` prompt, its indent and any comment removed, is parsed on its own, and a line ending
    in `:` is read as the header of a compound statement. A line that still does not parse keeps only the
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
        code = _without_comment(code)
        if code.endswith(":"):  # a compound statement's header: give it a body to parse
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
