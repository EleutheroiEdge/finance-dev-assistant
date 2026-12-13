"""The `knowledge` section of a configuration: its defaults, structure and trust rules.

An absent section, or an absent key in it, means the default. Nothing here reads a file.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import re

from .errors import AssistantError

# "random" is a control for measurement, never a way to review: a seeded draw of entries to the size the
# keyword router would have chosen. "model" is reserved for a later router behind the same interface.
ROUTERS = ("keywords", "random", "model")
MAX_RANDOM_SEED = 2**63 - 1
DEFAULT_BUDGET_CHARS = 8_000  # well under a tenth of the default 120,000-byte packet
DEFAULT_MIN_SCORE = 2  # one stray keyword (weight 1) selects nothing
MAX_MIN_SCORE = 1_000
MAX_BUDGET_CHARS = 400_000
MAX_LIST = 64
_ID = r"[a-z0-9]+(?:[._-][a-z0-9]+)*"
_DOMAIN = r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}"
_DATE = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"

SETTINGS_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "description": "Knowledge packs given to the reviewer as reference data. Absent keys take their defaults.",
    "properties": {
        "enabled": {"type": "boolean", "default": True},
        "paths": {"type": "array", "default": [], "maxItems": MAX_LIST, "uniqueItems": True,
                  "items": {"type": "string", "minLength": 1, "maxLength": 4096}},
        "disabled": {"type": "array", "default": [], "maxItems": 4096, "uniqueItems": True,
                     "items": {"type": "string", "pattern": "^" + _ID + "$", "maxLength": 128}},
        "budget_chars": {"type": "integer", "default": DEFAULT_BUDGET_CHARS, "minimum": 1,
                         "maximum": MAX_BUDGET_CHARS},
        "router": {"enum": list(ROUTERS), "default": "keywords"},
        "random_seed": {"type": ["integer", "null"], "default": None, "minimum": 0, "maximum": MAX_RANDOM_SEED},
        "min_score": {"type": "integer", "default": DEFAULT_MIN_SCORE, "minimum": 1, "maximum": MAX_MIN_SCORE},
        "always": {"type": "array", "default": [], "maxItems": MAX_LIST, "uniqueItems": True,
                   "items": {"type": "string", "pattern": "^" + _ID + "$", "maxLength": 128}},
        "repository_path": {"type": ["string", "null"], "default": None, "minLength": 1, "maxLength": 512},
        "source_domains": {"type": "array", "default": [], "maxItems": MAX_LIST, "uniqueItems": True,
                           "items": {"type": "string", "pattern": "^" + _DOMAIN + "$", "maxLength": 253}},
        "include_drafts": {"type": "boolean", "default": False},
        "as_of": {"type": ["string", "null"], "default": None, "pattern": "^" + _DATE + "$"},
    },
}


@dataclass(frozen=True)
class KnowledgeSettings:
    enabled: bool = True
    paths: tuple[str, ...] = ()
    disabled: tuple[str, ...] = ()
    budget_chars: int = DEFAULT_BUDGET_CHARS
    router: str = "keywords"
    random_seed: int | None = None
    min_score: int = DEFAULT_MIN_SCORE
    always: tuple[str, ...] = ()
    repository_path: str | None = None
    source_domains: tuple[str, ...] = ()
    include_drafts: bool = False
    as_of: str | None = None

    def run_date(self, today: date | None = None) -> date:
        """The date eligibility is judged at: `as_of`, or the run date."""
        if self.as_of is not None:
            return date.fromisoformat(self.as_of)
        return today or date.today()


def _invalid(option: str) -> AssistantError:
    return AssistantError("invalid_knowledge_settings", {"option": "knowledge." + option})


def _names(value, option: str, pattern: str, limit: int) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)) or len(value) > limit or len(set(value)) != len(value) or any(
            not isinstance(item, str) or re.fullmatch(pattern, item) is None for item in value):
        raise _invalid(option)
    return tuple(value)


def parse_date(value: str) -> date | None:
    """A strict YYYY-MM-DD calendar date, or None."""
    if not isinstance(value, str) or re.fullmatch(_DATE, value) is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def knowledge_settings(raw) -> KnowledgeSettings:
    """Validate a configuration's `knowledge` object; an empty one is every default."""
    if not isinstance(raw, dict):
        raise _invalid("section")
    unknown = set(raw) - set(SETTINGS_SCHEMA["properties"])
    if unknown:
        raise AssistantError("invalid_knowledge_settings", {"option": "knowledge.(unknown)"})
    values = dict(raw)
    for key in ("enabled", "include_drafts"):
        if key in values and type(values[key]) is not bool:
            raise _invalid(key)
    if "paths" in values:
        paths = values["paths"]
        if not isinstance(paths, (list, tuple)) or len(paths) > MAX_LIST or len(set(paths)) != len(paths) or any(
                not isinstance(item, str) or not item or "\0" in item or len(item) > 4096 for item in paths):
            raise _invalid("paths")
        values["paths"] = tuple(paths)
    for key, limit in (("disabled", 4096), ("always", MAX_LIST)):
        if key in values:
            values[key] = _names(values[key], key, _ID, limit)
            if any(len(item) > 128 for item in values[key]):
                raise _invalid(key)
    if "source_domains" in values:
        values["source_domains"] = _names(values["source_domains"], "source_domains", _DOMAIN, MAX_LIST)
    budget = values.get("budget_chars", DEFAULT_BUDGET_CHARS)
    if type(budget) is not int or not 1 <= budget <= MAX_BUDGET_CHARS:
        raise AssistantError("invalid_limit", {"option": "knowledge.budget_chars", "minimum": 1,
                                               "maximum": MAX_BUDGET_CHARS})
    score = values.get("min_score", DEFAULT_MIN_SCORE)
    if type(score) is not int or not 1 <= score <= MAX_MIN_SCORE:
        raise AssistantError("invalid_limit", {"option": "knowledge.min_score", "minimum": 1,
                                               "maximum": MAX_MIN_SCORE})
    if values.get("router", "keywords") not in ROUTERS:
        raise _invalid("router")
    seed = values.get("random_seed")
    # The seed belongs to the random router: one without the other would be a draw nobody can repeat, or a
    # setting that silently does nothing.
    if (seed is not None and (type(seed) is not int or not 0 <= seed <= MAX_RANDOM_SEED)
            or (seed is not None) != (values.get("router", "keywords") == "random")):
        raise _invalid("random_seed")
    location = values.get("repository_path")
    if location is not None and (not isinstance(location, str) or not location or len(location) > 512
                                 or "\0" in location):
        raise _invalid("repository_path")
    as_of = values.get("as_of")
    if as_of is not None and parse_date(as_of) is None:
        raise _invalid("as_of")
    settings = KnowledgeSettings(**values)
    overlap = set(settings.always) & set(settings.disabled)
    if overlap:
        raise AssistantError("knowledge_always_disabled", {"entries": sorted(overlap)[:16]})
    return settings


def settings_sources(raw) -> dict:
    """The effective value of every key and where it came from: "configuration" or "default"."""
    settings = knowledge_settings(raw if raw is not None else {})
    given = raw or {}
    return {key: {"value": list(value) if isinstance(value, tuple) else value,
                  "source": "configuration" if key in given else "default"}
            for key, value in vars(settings).items()}


def check_repository_settings(raw) -> None:
    """Refuse every knowledge key in a repository-level configuration (a policy read from the
    reviewed repository), except `enabled: false`. Which knowledge a review trusts, and how much of
    it, is chosen only by the operator's own configuration and the command line; turning knowledge
    off only narrows what the reviewer sees, so a policy may do that, for a gate route among others."""
    if raw is None or raw == {} or (isinstance(raw, dict) and list(raw) == ["enabled"] and raw["enabled"] is False):
        return
    option = sorted(raw)[0] if isinstance(raw, dict) else "(section)"
    if not isinstance(option, str) or option not in SETTINGS_SCHEMA["properties"]:
        option = "(unknown)"
    raise AssistantError("knowledge_option_not_allowed_in_repository", {"option": "knowledge." + option})
