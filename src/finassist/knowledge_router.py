"""Choose the knowledge relevant to one change, within a character budget, with reasons.

The interface is `Router.select(context) -> Selection`. Version 1, `KeywordRouter`, is
deterministic: the same context and knowledge always give the same selection. A later model-based
router implements the same interface and must give the same `Selection`, reasons included.

Eligibility: only verified entries in effect at the as-of date; drafts only with
`knowledge.include_drafts`; superseded entries never.

Score: each distinct trigger an entry matches counts once, with the weight the format data gives
its kind (path globs 3, identifiers 2, keywords 1).

A triggered entry needs at least `knowledge.min_score` (default 2), so one stray keyword chooses
nothing.

Order: always-on entries (in `knowledge.always` order, then philosophy entries by id), then
triggered entries by score (higher first), authority rank (stronger first) and id: how well an
entry matches comes before its authority, so a broadly matched statute cannot push a closely
matched rule out of the budget. Repository entries come after every built-in and organisation entry,
so an untrusted pack cannot crowd them out. Packing is first-fit in that order; an entry that does
not fit is recorded as over budget. The always-on entries are a fixed prefix: when a packet has too
little room for one of them, it and every entry after it are recorded as over budget.

`RandomRouter` is a control for measuring the first: the same always-on entries, then a seeded draw
of eligible entries to the size the keyword router would have chosen.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import difflib
from fnmatch import fnmatchcase
import re
from typing import Protocol

from .errors import AssistantError
from .knowledge import Entry, knowledge_format, limit
from .knowledge_layers import KnowledgeBase
from .security import canonical, digest

RULE_VERSION = 1
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


@dataclass(frozen=True)
class ChangedText:
    path: str
    text: str  # the changed lines and their context, from the diff


@dataclass(frozen=True)
class RouteContext:
    """What a router may look at: changed paths and text, the profile and an optional request."""

    changes: tuple[ChangedText, ...] = ()
    paths: tuple[str, ...] = ()
    profile: str = ""
    request: str = ""


@dataclass(frozen=True)
class Chosen:
    id: str
    pack: str
    layer: str
    sha256: str
    status: str
    authority_rank: int
    score: int
    reasons: tuple[str, ...]
    chars: int
    always: bool = False

    def record(self) -> dict:
        return {"id": self.id, "pack": self.pack, "layer": self.layer, "sha256": self.sha256,
                "status": self.status, "authority_rank": self.authority_rank, "score": self.score,
                "reasons": list(self.reasons), "chars": self.chars, "always": self.always}


@dataclass(frozen=True)
class Selection:
    router: str
    as_of: str
    budget_chars: int
    include_drafts: bool
    min_score: int
    entries: tuple[Chosen, ...] = ()
    skipped: tuple[dict, ...] = ()
    packs: tuple[dict, ...] = ()
    overrides: tuple[dict, ...] = ()
    rendered: dict = field(default_factory=dict, repr=False, compare=False)  # id -> rendered text

    @property
    def total_chars(self) -> int:
        return sum(item.chars for item in self.entries)

    def record(self) -> dict:
        """The trace: what was chosen and why. It holds no entry text."""
        return {"rule_version": RULE_VERSION, "router": self.router, "as_of": self.as_of,
                "budget_chars": self.budget_chars, "min_score": self.min_score, "total_chars": self.total_chars,
                "include_drafts": self.include_drafts, "packs": list(self.packs),
                "entries": [item.record() for item in self.entries], "skipped": list(self.skipped),
                "overrides": list(self.overrides)}


class Router(Protocol):
    name: str

    def select(self, context: RouteContext) -> Selection: ...


def normalise(text: str) -> str:
    """Words in one form: camelCase split, case folded, every run of other characters one space."""
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    return " " + " ".join(re.sub(r"[^a-z0-9]+", " ", spaced.lower()).split()) + " "


def changed_text(before: str | None, after: str | None, context_lines: int = 3) -> str:
    """The lines a change touches with a few around them; all of an added or deleted file."""
    if before is None or after is None:
        return (after if before is None else before) or ""
    lines = list(difflib.unified_diff(before.splitlines(), after.splitlines(), n=context_lines, lineterm=""))
    # The first two lines are the file headers; after them a line is a hunk header or starts with its marker.
    return "\n".join(line[1:] for line in lines[2:] if not line.startswith("@@"))


def context_from_packet_files(files: list[dict], changed_paths, profile: str, request: str = "") -> RouteContext:
    changes = tuple(ChangedText(item["path"], changed_text(item["before"], item["after"])) for item in files)
    return RouteContext(changes, tuple(changed_paths), profile, request)


_HUNK = re.compile(r"@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")


def _header_name(line: str) -> str | None:
    name = line[4:].split("\t", 1)[0].strip()
    if name == "/dev/null":
        return None
    return name[2:] if name[:2] in {"a/", "b/"} else name


def _git_header_path(line: str) -> str | None:
    """The new path of a `diff --git a/old b/new` line; None for a quoted or unusual one."""
    rest = line[len("diff --git "):]
    split = rest.rfind(" b/")
    return rest[split + 3:] if rest.startswith("a/") and split > 0 else None


def context_from_diff(diff: str, profile: str = "", request: str = "") -> RouteContext:
    """A unified diff's paths and changed lines, as `git diff` or `diff -u` write them.

    File headers are read only outside a hunk; inside one, the counts in its `@@` line say how many
    lines belong to it, so a changed line that starts with `--` or `++` stays content. A `diff --git`
    entry without `---`/`+++` lines (a rename, an empty new file) takes its path from that line.
    """
    texts: dict[str, list[str]] = {}
    current, old_left, new_left, old_name = None, 0, 0, None
    for line in diff.splitlines():
        if old_left > 0 or new_left > 0:
            marker = line[:1] or " "  # a blank context line whose space was stripped
            if marker == "\\":
                continue  # "\ No newline at end of file"
            if marker in {" ", "-", "+"}:
                old_left -= marker != "+"
                new_left -= marker != "-"
                if current is not None:
                    texts[current].append(line[1:])
                continue
            old_left = new_left = 0  # a short hunk: what follows is read as headers again
        if line.startswith("diff --git "):
            current, old_name = _git_header_path(line), None
            if current is not None:
                texts.setdefault(current, [])
        elif line.startswith("--- "):
            old_name = _header_name(line)
        elif line.startswith("+++ "):
            current = _header_name(line) or old_name
            if current is not None:
                texts.setdefault(current, [])
        elif (hunk := _HUNK.match(line)) is not None:
            old_left = int(hunk.group(1) if hunk.group(1) is not None else 1)
            new_left = int(hunk.group(2) if hunk.group(2) is not None else 1)
    return RouteContext(tuple(ChangedText(path, "\n".join(lines)) for path, lines in texts.items()),
                        tuple(texts), profile, request)


def eligibility(entry: Entry, as_of, include_drafts: bool) -> str | None:
    """None when the entry may be used at `as_of`, otherwise why not."""
    from .knowledge_settings import parse_date

    if entry.status == "superseded":
        return "superseded"
    if entry.status == "draft" and not include_drafts:
        return "draft"
    effective = entry.meta.get("effective") or {}
    start, end = parse_date(effective.get("from") or ""), parse_date(effective.get("until") or "")
    if start is not None and as_of < start:
        return "not_yet_in_effect"
    if end is not None and as_of >= end:
        return "no_longer_in_effect"
    return None


def render_entry(entry: Entry, pack_version: str) -> str:
    """One entry as the reviewer reads it: a header line of metadata, the title, then the body."""
    meta = entry.meta
    status = "DRAFT, not verified" if entry.status == "draft" else entry.status
    header = [f"entry {entry.id}", f"pack {entry.pack} {pack_version}", f"{entry.kind}",
              f"authority rank {entry.rank}"]
    header += [meta[key] for key in ("authority", "citation") if meta.get(key)]
    header.append("status " + status)
    sources = "; ".join(source["url"] for source in meta.get("sources", ()))
    if sources:
        header.append("sources " + sources)
    return "[" + " | ".join(header) + "]\n" + meta["title"] + "\n" + entry.body


def _matches(entry: Entry, context: RouteContext, words: dict, tokens: dict, request: str):
    weights = knowledge_format()["weights"]
    triggers, score, reasons = entry.meta["triggers"], 0, []
    for pattern in triggers.get("paths", ()):
        hit = next((path for path in context.paths if fnmatchcase(path, pattern)), None)
        if hit is not None:
            score += weights["path"]
            reasons.append(f"path '{pattern}' matched {hit}")
    for name in triggers.get("identifiers", ()):
        hit = next((path for path in sorted(tokens) if name.lower() in tokens[path]), None)
        if hit is not None:
            score += weights["identifier"]
            reasons.append(f"identifier '{name}' in {hit}")
    for keyword in triggers.get("keywords", ()):
        wanted = normalise(keyword)
        if wanted.strip() and wanted in request:
            score += weights["keyword"]
            reasons.append(f"keyword '{keyword}' in the request text")
            continue
        hit = next((path for path in sorted(words) if wanted.strip() and wanted in words[path]), None)
        if hit is not None:
            score += weights["keyword"]
            reasons.append(f"keyword '{keyword}' in {hit}")
    return score, reasons


class KeywordRouter:
    """Router v1: trigger matches, authority and a character budget. No model call."""

    name = "keywords"

    def __init__(self, base: KnowledgeBase, *, budget_chars: int | None = None, room_bytes: int | None = None):
        settings = base.settings
        base.require_valid()
        self.base, self.settings = base, settings
        self.budget = settings.budget_chars if budget_chars is None else min(budget_chars, settings.budget_chars)
        self.rendered = {entry.id: render_entry(entry, base.pack(entry.pack, entry.layer).version)
                         for entry in base.active()}
        # The budget counts characters, as the trace and the packet check do. The packet room counts the
        # bytes an entry adds to the encoded packet, where a character outside ASCII takes 6 or 12 bytes:
        # canonical(text) is the escaped text and its 2 quotes, and the blank line before an entry is 4
        # escaped bytes, so an entry costs len(canonical(text)) - 2 + 4. The first entry has no blank line
        # before it; counting one anyway is harmless.
        self.room_bytes = room_bytes
        self.cost = {key: len(canonical(text)) + 2 for key, text in self.rendered.items()}
        self.always = self._always()
        needed = sum(len(self.rendered[entry.id]) for entry, _reason in self.always)
        if needed > settings.budget_chars:
            # At load, not a silent truncation: the operator asked for these on every review. A packet with
            # less room than the configured budget records what does not fit as over budget instead.
            raise AssistantError("knowledge_always_over_budget", {"needed_chars": needed,
                                                                 "budget_chars": settings.budget_chars})

    def _always(self) -> list[tuple[Entry, str]]:
        """Always-on entries in order. A listed id that cannot be used is a configuration error."""
        settings, base = self.settings, self.base
        chosen = []
        for key in settings.always:
            entry = base.entries.get(key)
            if entry is None or entry.layer == "repository":
                raise AssistantError("knowledge_always_unknown", {"entry": key})
            if key in settings.disabled:
                raise AssistantError("knowledge_always_disabled", {"entries": [key]})
            reason = eligibility(entry, base.as_of, settings.include_drafts)
            if reason is not None:
                raise AssistantError("knowledge_always_not_eligible", {"entry": key, "reason": reason})
            chosen.append((entry, "always on: knowledge.always"))
        listed = set(settings.always)
        for entry in base.active():
            if (entry.kind in knowledge_format()["organisation_only_kinds"] and entry.id not in listed
                    and entry.layer == "organisation"
                    and eligibility(entry, base.as_of, settings.include_drafts) is None):
                chosen.append((entry, "always on: philosophy"))
        return chosen

    def select(self, context: RouteContext) -> Selection:
        return self._pack(self._triggered(context))

    def _candidates(self) -> list[Entry]:
        """Every eligible entry that is not always on, by id."""
        base, settings = self.base, self.settings
        taken = {entry.id for entry, _reason in self.always}
        return [entry for entry in base.active()
                if entry.id not in taken and eligibility(entry, base.as_of, settings.include_drafts) is None]

    def _triggered(self, context: RouteContext) -> list[tuple]:
        """The entries this change triggers as (entry, score, reasons), the best match first."""
        words = {change.path: normalise(change.text) for change in context.changes}
        tokens = {change.path: {token.lower() for token in _IDENTIFIER.findall(change.text)}
                  for change in context.changes}
        request = normalise(context.request)
        triggered = []
        for entry in self._candidates():
            score, reasons = _matches(entry, context, words, tokens, request)
            if score >= self.settings.min_score:
                triggered.append((entry, score, reasons))
        # Two passes: repository entries, which the reviewed repository controls, only take the room the
        # built-in and organisation entries leave, however well they match.
        triggered.sort(key=lambda row: (row[0].layer == "repository", -row[1], row[0].rank, row[0].id))
        return triggered

    def _pack(self, rows: list[tuple]) -> Selection:
        """First-fit packing: the always-on prefix, then `rows` in their order."""
        base, settings = self.base, self.settings
        reasons_limit = limit("reasons_per_entry")
        ordered = [(entry, 0, [reason], True) for entry, reason in self.always]
        ordered += [(entry, score, reasons, False) for entry, score, reasons in rows]
        chosen, skipped, room, prefix_broken, broken_reason = [], [], self.budget, False, ""
        room_bytes = self.room_bytes
        for entry, score, reasons, always in ordered:
            text, cost = self.rendered[entry.id], self.cost[entry.id]
            over_bytes = room_bytes is not None and cost > room_bytes
            # The always-on block is a fixed prefix: once one of it does not fit, nothing after it is added.
            if len(text) > room or over_bytes or prefix_broken:
                if prefix_broken:
                    reason = broken_reason  # skipped because the always-on prefix broke, for that reason
                else:
                    reason = "over packet room" if over_bytes and len(text) <= room else "over budget"
                    prefix_broken, broken_reason = always, reason
                skipped.append({"id": entry.id, "reason": reason})
                continue
            room -= len(text)
            if room_bytes is not None:
                room_bytes -= cost
            chosen.append(Chosen(entry.id, entry.pack, entry.layer, entry.sha256, entry.status, entry.rank, score,
                                 tuple(reasons[:reasons_limit]), len(text), always))
        used = {(item.pack, item.layer) for item in chosen}
        packs = tuple(base.pack(pack_id, layer).summary() for pack_id, layer in sorted(used))
        overrides = tuple(row for row in base.overrides if row["id"] in {item.id for item in chosen})
        return Selection(self.name, base.as_of.isoformat(), self.budget, settings.include_drafts, settings.min_score,
                         tuple(chosen),
                         tuple(skipped), packs, overrides, {item.id: self.rendered[item.id] for item in chosen})


class RandomRouter(KeywordRouter):
    """A control for measurement, never a way to review: entries drawn by a seed, to the size the keyword
    router would have chosen for the same change.

    It answers whether routed knowledge helps a review beyond making the packet longer. The always-on
    entries stay. The triggered ones are replaced by a draw from the eligible entries the change does not
    trigger, to the size nearest the characters the keyword selection took: entries are taken in the order
    of the draw while they fit that size, the one that goes over it is taken when that lands nearer the size
    than leaving it out, and the draw ends there. Taking only entries that fit would favour short entries
    and make these packets shorter than the routed ones. The draw shares no entry with the keyword
    selection, and a change that triggers nothing draws nothing.

    The budget and the packet room bound the draw as they bound every selection. An entry they have no room
    for is passed over, and the next one in the draw is tried in its place, so nothing drawn is ever left
    out afterwards and `skipped` holds only always-on entries. Only there can a shorter entry be preferred.

    The draw orders the entries by the SHA-256 of the seed, the change and the entry id. The same seed and
    change therefore give the same draw on every platform and Python version, and another seed or another
    change gives another. Repository entries still come after every other entry. The trace names the
    router, and each drawn entry's reason gives the seed, its place in the draw and the size aimed at.
    """

    name = "random"

    def select(self, context: RouteContext) -> Selection:
        triggered = self._triggered(context)
        routed = self._pack(triggered).entries
        size = sum(item.chars for item in routed if not item.always)
        # What the always-on entries leave of the budget and of the packet room, as `_pack` will count it.
        prefix = [item for item in routed if item.always]
        room = self.budget - sum(item.chars for item in prefix)
        room_bytes = None if self.room_bytes is None else self.room_bytes - sum(self.cost[item.id] for item in prefix)
        matched = {entry.id for entry, _score, _reasons in triggered}
        seed = self.settings.random_seed
        change = digest(canonical({"paths": sorted(context.paths), "profile": context.profile,
                                   "request": context.request,
                                   "changes": sorted([item.path, item.text] for item in context.changes)}))
        drawn = sorted((entry for entry in self._candidates() if entry.id not in matched),
                       key=lambda entry: (entry.layer == "repository",
                                          digest(f"{seed}:{change}:{entry.id}".encode())))
        rows, left = [], size
        for place, entry in enumerate(drawn, 1):
            length, cost = len(self.rendered[entry.id]), self.cost[entry.id]
            if left <= 0 or length - left >= left:  # the size is reached, or stopping lands nearer than this entry
                break
            if length > room or (room_bytes is not None and cost > room_bytes):
                continue
            rows.append((entry, 0, [f"random draw {place} of {len(drawn)} untriggered, seed {seed}, "
                                    f"to fill {size} characters"]))
            left, room = left - length, room - length
            if room_bytes is not None:
                room_bytes -= cost
        return self._pack(rows)


_ROUTERS = {router.name: router for router in (KeywordRouter, RandomRouter)}


def router_for(base: KnowledgeBase, *, budget_chars: int | None = None, room_bytes: int | None = None) -> Router:
    """The router the settings name. "model" is reserved and refused until it exists."""
    router = _ROUTERS.get(base.settings.router)
    if router is None:
        raise AssistantError("knowledge_router_unavailable", {"router": base.settings.router})
    return router(base, budget_chars=budget_chars, room_bytes=room_bytes)
