"""Find characters that a reviewer cannot see, or that change the order a line is shown in.

A person reads what is displayed and a model reads code points. Text that looks the same and is
not the same lets a change say one thing to its reviewer and another to the model, and lets
instructions travel where nobody looks. This module names the characters that do that.

The list is fixed data, so the answer is the same on every Python version: it does not ask the
interpreter's Unicode tables what a character is.
"""

from __future__ import annotations

import re

from .errors import AssistantError
from .path_alias_data import DEFAULT_IGNORABLE_RANGES

# Unicode calls a character default-ignorable when it is shown as nothing at all. Three kinds are
# allowed because ordinary text needs them, each only where that text puts it.
_SELECTORS = ((0x180B, 0x180D), (0x180F, 0x180F), (0xFE00, 0xFE0F))  # variation selectors: emoji, text, Mongolian
_JOINERS = ((0x200C, 0x200D),)  # zero width non-joiner and joiner: joined scripts and emoji sequences
_MARKS = ((0x061C, 0x061C), (0x200E, 0x200F))  # direction marks: right-to-left prose
_PLACED = (*_SELECTORS, *_JOINERS, *_MARKS)
# Controls other than tab, line feed, form feed and carriage return. NUL is not here: text that
# holds one is refused as binary input.
_CONTROLS = ((0x01, 0x08), (0x0B, 0x0B), (0x0E, 0x1F), (0x7F, 0x9F))
# The controls among those that JSON always writes as an escape, such as \u0007, so a model reads
# each one as text. A file listed in control_character_paths may hold them, and a reply that
# quotes one has it written the same way. Delete and the controls from U+0080 are not here: JSON
# may carry those as they are.
PRINTED_CONTROLS = ((0x01, 0x08), (0x0B, 0x0B), (0x0E, 0x1F))
# Format characters that are not default-ignorable and are not shown either: the Syriac
# abbreviation mark, interlinear annotation marks and Egyptian hieroglyph format controls. The
# format characters that print, such as the Arabic number signs, are left alone.
_NOT_SHOWN = ((0x070F, 0x070F), (0xFFF9, 0xFFFB), (0x13430, 0x1343F))
# Code points that are not characters. Unicode reserves the noncharacters and no text may hold
# one, and a lone surrogate is half of an encoding. Neither has anything to show.
_NOT_CHARACTERS = ((0xD800, 0xDFFF), (0xFDD0, 0xFDEF),
                   *((plane * 0x10000 + 0xFFFE, plane * 0x10000 + 0xFFFF) for plane in range(17)))
_BIDIRECTIONAL = ((0x202A, 0x202E), (0x2066, 0x2069))  # embedding, override, isolate and their ends
_TAGS = ((0xE0000, 0xE007F),)
# Scripts written right to left, by block. The Arabic letter mark is a mark, not a letter.
_RIGHT_TO_LEFT = ((0x0590, 0x061B), (0x061D, 0x08FF), (0xFB1D, 0xFDCF), (0xFDF0, 0xFDFF), (0xFE70, 0xFEFC),
                  (0x10800, 0x10FFF), (0x1E800, 0x1EFFF))
_KEYCAP = 0x20E3  # the box a digit, # or * is drawn in, after its selector
_PLAIN_WORD = "A-Za-z0-9_$"  # what a name of plain ASCII is made of
BYTE_ORDER_MARK = chr(0xFEFF)
NAMED_LINES = 20  # line numbers a refusal names in local output


def _without(ranges, holes):
    """The ranges with every hole cut out of them, merged and in order."""
    kept = []
    for first, last in ranges:
        pieces = [(first, last)]
        for hole_first, hole_last in holes:
            cut = []
            for start, end in pieces:
                if hole_last < start or hole_first > end:
                    cut.append((start, end))
                    continue
                if start < hole_first:
                    cut.append((start, hole_first - 1))
                if hole_last < end:
                    cut.append((hole_last + 1, end))
            pieces = cut
        kept.extend(pieces)
    merged: list[tuple[int, int]] = []
    for first, last in sorted(kept):
        if merged and first <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(last, merged[-1][1]))
        else:
            merged.append((first, last))
    return tuple(merged)


def _members(ranges) -> str:
    return "".join("\\U%08x-\\U%08x" % pair for pair in ranges)


def _within(code: int, ranges) -> bool:
    return any(first <= code <= last for first, last in ranges)


# Never allowed, wherever they stand.
HIDDEN_RANGES = _without((*DEFAULT_IGNORABLE_RANGES, *_CONTROLS, *_NOT_SHOWN, *_NOT_CHARACTERS), _PLACED)
# Allowed in their place only.
PLACED_RANGES = _without(_PLACED, ())

_SELECTOR = "[" + _members(_SELECTORS) + "]"
_JOINER = "[" + _members(_JOINERS) + "]"
_A_MARK = "[" + _members(_MARKS) + "]"
# A character a reader sees that is not plain ASCII: what a selector varies and a joiner joins.
_SEEN = "[^\\x00-\\x7f" + _members((*HIDDEN_RANGES, *PLACED_RANGES)) + "]"
_SEEN_OR_SELECTOR = "[^\\x00-\\x7f" + _members((*HIDDEN_RANGES, *_JOINERS, *_MARKS)) + "]"


def _broken(hidden_ranges) -> re.Pattern:
    """One pass that finds every character that breaks a rule, `hidden_ranges` being those never allowed.

    It finds all but a direction mark on a line with no right-to-left text, which is judged by its
    line. The pattern begins with one character class, so text that holds none is passed over at
    the speed of a search.
    """
    return re.compile(
        "[" + _members((*hidden_ranges, *PLACED_RANGES)) + "](?:"
        "(?<=[" + _members(hidden_ranges) + "])"
        # A selector changes how the character before it is drawn. After a letter of plain ASCII it
        # draws nothing and makes a different word; a digit, # or * takes one only in a keycap.
        "|(?<=" + _SELECTOR + ")(?<!" + _SEEN + _SELECTOR + ")(?:(?<![0-9#*]" + _SELECTOR + ")|(?!\\U%08x))" % _KEYCAP +
        # Joined scripts and emoji sequences put a joiner after one of their own characters, or after
        # its selector. Inside a word of plain ASCII it makes a different word.
        "|(?<=" + _JOINER + ")(?<!" + _SEEN_OR_SELECTOR + _JOINER + ")"
        # A direction mark orders the punctuation around right-to-left text. Against a letter or a
        # digit of plain ASCII it changes nothing that is shown, and makes a different word.
        "|(?<=" + _A_MARK + ")(?:(?<=[" + _PLAIN_WORD + "]" + _A_MARK + ")|(?=[" + _PLAIN_WORD + "]))"
        ")")


_BROKEN = _broken(HIDDEN_RANGES)
_BROKEN_BUT_PRINTED = _broken(_without(HIDDEN_RANGES, PRINTED_CONTROLS))
_PRINTED = re.compile("[" + _members(PRINTED_CONTROLS) + "]")
_MARK = re.compile(_A_MARK)
_RIGHT_TO_LEFT_LETTER = re.compile("[" + _members(_RIGHT_TO_LEFT) + "]")
# Where an editor starts a new line: line feed, carriage return, form feed, line and paragraph separator.
_SHOWN_BREAK = re.compile("[" + "".join(chr(code) for code in (0x0A, 0x0D, 0x0C, 0x2028, 0x2029)) + "]")


def _rule(character: str) -> str:
    code = ord(character)
    if character == BYTE_ORDER_MARK:
        return "byte_order_mark"
    if _within(code, _BIDIRECTIONAL):
        return "bidirectional_control"
    if _within(code, _TAGS):
        return "tag_character"
    if _within(code, _CONTROLS):
        return "control_character"
    if _within(code, _SELECTORS):
        return "misplaced_selector"
    if _within(code, _JOINERS):
        return "misplaced_joiner"
    return "misplaced_direction_mark" if _within(code, _MARKS) else "invisible_character"


def _line_end(text: str, position: int) -> int:
    end = text.find("\n", position)
    return len(text) if end < 0 else end


def hidden(text: str, *, file: bool = False, controls: bool = False) -> tuple[str, list[int]] | None:
    """The first rule broken and the lines that break one: at most one more line than a refusal names.

    `file` is for the whole content of a file, which some editors begin with a byte order mark.
    Anywhere else that mark is a zero-width space. `controls` is for a file the configuration
    lists in control_character_paths, which may hold the printed controls. The work is linear in
    the text: a line that breaks a rule is not read again, and a line of direction marks is
    judged once.
    """
    pattern = _BROKEN_BUT_PRINTED if controls else _BROKEN
    broken: list[tuple[int, str]] = []  # where a line first breaks a rule, and the rule
    position = 0
    while len(broken) <= NAMED_LINES:
        found = pattern.search(text, position)
        if found is None:
            break
        position = found.start()
        if file and position == 0 and found.group() == BYTE_ORDER_MARK:
            position = 1
            continue
        broken.append((position, _rule(found.group())))
        position = _line_end(text, position)
    # A direction mark belongs to a line that holds right-to-left text: the line as it is shown,
    # which also ends at a carriage return, a form feed and the two separators.
    position, marks = 0, 0
    read, shown_start = 0, 0  # how far breaks have been looked for, and where the shown line there begins
    while marks <= NAMED_LINES:
        found = _MARK.search(text, position)
        if found is None:
            break
        at = found.start()
        for line_break in _SHOWN_BREAK.finditer(text, read, at):
            shown_start = line_break.end()
        read = at
        following = _SHOWN_BREAK.search(text, at)
        shown_end = len(text) if following is None else following.start()
        if _RIGHT_TO_LEFT_LETTER.search(text, shown_start, shown_end) is None:
            broken.append((at, "misplaced_direction_mark"))
            marks += 1
            position = _line_end(text, at)
        else:
            position = shown_end
    if not broken:
        return None
    broken.sort()
    lines: list[int] = []
    line, counted = 1, 0
    for place, _name in broken:
        line += text.count("\n", counted, place)
        counted = place
        if not lines or lines[-1] != line:
            lines.append(line)
    return broken[0][1], lines[:NAMED_LINES + 1]


def check_hidden(text: str, *, file: bool = False, controls: bool = False) -> None:
    """Refuse text that holds a hidden or reordering character.

    The refusal names the rule and the lines for local output. It never holds the characters.
    """
    found = hidden(text, file=file, controls=controls)
    if found is None:
        return
    rule, lines = found
    error = AssistantError("hidden_characters")
    error.local_details["rule"] = rule
    error.local_details["lines"] = lines[:NAMED_LINES]
    if len(lines) > NAMED_LINES:
        error.local_details["more_lines"] = True
    raise error


def check_hidden_document(value) -> None:
    """Refuse a hidden character in any string of a JSON-shaped value, keys included.

    No string here is the whole content of a file, so none may begin with a byte order mark. A
    list or an object that holds itself is read once.
    """
    stack = [value]
    seen: set[int] = set()
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            if hidden(item) is not None:
                raise AssistantError("hidden_characters")
        elif isinstance(item, (dict, list, tuple)):
            if id(item) in seen:
                continue
            seen.add(id(item))
            if isinstance(item, dict):
                stack.extend(item.keys())
                stack.extend(item.values())
            else:
                stack.extend(item)


def render_controls(value):
    """A copy of a JSON-shaped value with each printed control in its strings written as an escape.

    A model that reads a file listed in control_character_paths reads each such control as an
    escape, such as \\u0007, and a reply that quotes the file gives the control back. Written the
    same way, as six characters of plain ASCII, it is text a person sees and a terminal does not
    act on. Keys are rewritten too. Every other hidden character is left for the screen to refuse.
    """
    if isinstance(value, str):
        return _PRINTED.sub(lambda found: "\\u%04x" % ord(found.group()), value)
    if isinstance(value, list):
        return [render_controls(item) for item in value]
    if isinstance(value, dict):
        return {render_controls(key): render_controls(item) for key, item in value.items()}
    return value


class Waiting:
    """Hidden-character refusals that wait until an operation's other checks have had their say.

    An operation that screens several texts gives each one to `check`, which raises nothing.
    When every other check has passed, `release` raises the first refusal that waited. So what
    was refused before this screen existed is still refused for the same reason, wherever in
    the operation the hidden character stands: in another version, another file, or a field
    that is read earlier.
    """

    def __init__(self) -> None:
        self.first: AssistantError | None = None

    def check(self, text: str, *, file: bool = False, controls: bool = False, **details) -> None:
        """Screen one text now. `details` go into the refusal's local details, for local output."""
        if self.first is None:
            try:
                check_hidden(text, file=file, controls=controls)
            except AssistantError as refusal:
                refusal.local_details.update(details)
                self.first = refusal

    def check_related(self, envelope: dict, listed) -> None:
        """Screen each related line of a file that `listed` names as a line of that file, then blank it.

        A line of related context may hold what its file may. Its path and symbol are names, and stay
        in `envelope` for `check_document` to read with the rest. `envelope` is the caller's own deep
        copy of what it screens, and is changed here. Anything not shaped as related context is left
        as it is, for `check_document` to read strictly.
        """
        related = envelope.get("related")
        snippets = related.get("snippets") if isinstance(related, dict) else None
        for snippet in snippets if isinstance(snippets, list) else ():
            if not (isinstance(snippet, dict) and isinstance(snippet.get("path"), str) and listed(snippet["path"])):
                continue
            lines = snippet.get("lines")
            for entry in lines if isinstance(lines, list) else ():
                if isinstance(entry, list) and len(entry) == 2 and isinstance(entry[1], str):
                    self.check(entry[1], controls=True)
                    entry[1] = ""

    def check_document(self, value) -> None:
        if self.first is None:
            try:
                check_hidden_document(value)
            except AssistantError as refusal:
                self.first = refusal

    def release(self) -> None:
        if self.first is not None:
            raise self.first
