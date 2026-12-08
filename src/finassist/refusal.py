"""The content refusal: a rule and the lines it stands on, for local output only, never a value."""

from __future__ import annotations

from .errors import AssistantError

NAMED_LINES = 20  # line numbers a refusal names in local output


def sensitive(rule: str, lines: list[int] | None = None) -> AssistantError:
    """The refusal. The rule and the lines are for local output only, and it never holds a value."""
    error = AssistantError("sensitive_content")
    error.local_details["rule"] = rule
    if lines is not None:
        distinct = sorted(set(lines))
        error.local_details["lines"] = distinct[:NAMED_LINES]
        if len(distinct) > NAMED_LINES:
            error.local_details["more_lines"] = True
    return error
