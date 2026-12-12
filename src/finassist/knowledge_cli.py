"""`finassist knowledge`: list, show, search, validate, check, route and propose.

Every action reads packs and prints one JSON object. Only `propose` writes, and only its own
proposal file: no action edits a pack or calls a model.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

from .errors import AssistantError
from .knowledge import knowledge_format
from .knowledge_layers import KnowledgeBase, load_knowledge
from .knowledge_router import (RouteContext, context_from_diff, eligibility, normalise, router_for)
from .knowledge_review import config_directory, settings_of
from .knowledge_settings import parse_date
from .security import canonical, digest, regular_path, write_private

ACTIONS = {
    "list": "List the knowledge packs in every layer, with their entry counts",
    "show": "Print one entry with its metadata",
    "search": "Search entries by text, topic, authority and status",
    "validate": "Check packs: schema, ids, sources, domains, dates and cross-references",
    "check": "List entries that need updating: past review_by, expired, unsourced or draft",
    "route": "Show which entries the router would choose for a change, and why; no model call",
    "propose": "Experimental: write an update proposal for stale entries; never edits a pack",
}


def add_knowledge_command(commands) -> None:
    knowledge = commands.add_parser("knowledge", help="Inspect, validate and route domain knowledge packs offline")
    actions = knowledge.add_subparsers(dest="knowledge_action", required=True)
    parsers = {name: actions.add_parser(name, help=text) for name, text in ACTIONS.items()}
    parsers["show"].add_argument("entry_id", help="Entry id, such as example.reference-data")
    search = parsers["search"]
    search.add_argument("text", nargs="?", default="", help="Words to look for; omit to filter only")
    search.add_argument("--topic", help="Only entries with this topic")
    search.add_argument("--authority", help="An authority rank (1 strongest to 6) or an authority name, such as SEC")
    search.add_argument("--status", choices=knowledge_format()["statuses"], help="Only entries with this status")
    search.add_argument("--stale", action="store_true", help="Only entries that `check` lists")
    parsers["validate"].add_argument("paths", nargs="*", type=Path,
                                     help="Pack folders to validate as organisation packs; default: every configured layer")
    parsers["check"].add_argument("--strict", action="store_true", help="Exit 1 when any entry needs updating")
    route = parsers["route"]
    route.add_argument("--diff", type=Path, help="A unified diff file, as git diff writes it")
    route.add_argument("--paths", nargs="+", default=[], help="Changed paths")
    route.add_argument("--text", default="", help="Free-text request")
    route.add_argument("--profile", default=None, help="Review profile; default: the configuration's")
    parsers["propose"].add_argument("--output", required=True, help="New file for the proposal; never overwritten")
    for name in ("validate", "route"):
        parsers[name].add_argument("--repo", type=Path, help="Repository whose knowledge.repository_path packs to read")
        parsers[name].add_argument("--base", help="Trusted revision to read repository packs at (required with --repo)")
    for name in ("list", "show", "search", "check", "route", "propose"):
        parsers[name].add_argument("--as-of", dest="as_of", help="Judge eligibility and staleness at this date (YYYY-MM-DD)")
        parsers[name].add_argument("--include-drafts", action="store_true", help="Treat draft entries as eligible")


def _emit(value) -> None:
    print(canonical(value).decode())


def _settings(args, config):
    settings = settings_of(config)
    as_of = getattr(args, "as_of", None)
    if as_of is not None:
        if parse_date(as_of) is None:
            raise AssistantError("invalid_knowledge_settings", {"option": "--as-of"})
        settings = replace(settings, as_of=as_of)
    if getattr(args, "include_drafts", False):
        settings = replace(settings, include_drafts=True)
    return settings


def _load(args, config, **kwargs) -> KnowledgeBase:
    repo, revision = getattr(args, "repo", None), getattr(args, "base", None)
    if (repo is None) != (revision is None):
        raise AssistantError("knowledge_repository_revision_required")
    if repo is not None:
        from .scope import resolve

        repo = regular_path(repo)
        revision = resolve(repo, revision)
    return load_knowledge(_settings(args, config), config_directory=config_directory(config),
                          repo=repo, revision=revision, extra_patterns=config.extra_sensitive_patterns, **kwargs)


def configured_knowledge(config) -> KnowledgeBase:
    """The packs `finassist knowledge list`, `search` and `show` read without options: the configuration's
    layers, at its as-of date, without a repository layer. The dashboard reads the same."""
    return _load(SimpleNamespace(), config)


def stale_reasons(entry, base: KnowledgeBase) -> list[str]:
    """Why an entry needs updating at the base's as-of date; empty when it does not."""
    reasons = []
    review_by = parse_date(entry.meta["review_by"])
    if review_by is not None and review_by < base.as_of:
        reasons.append("review_by_passed")
    until = parse_date((entry.meta.get("effective") or {}).get("until") or "")
    if until is not None and until <= base.as_of and entry.status != "superseded":
        reasons.append("effective_expired")
    if any(row["code"] == "entry_official_source_missing" and row["entry"] == entry.id
           and row["pack"] == entry.pack and row["layer"] == entry.layer for row in base.issues):
        reasons.append("official_source_missing")
    if entry.status == "draft":
        reasons.append("draft")
    return reasons


def _summary(entry, base: KnowledgeBase) -> dict:
    meta = entry.meta
    return {"id": entry.id, "title": meta["title"], "kind": entry.kind, "authority_rank": entry.rank,
            "authority": meta.get("authority"), "status": entry.status, "pack": entry.pack, "layer": entry.layer,
            "topics": meta.get("topics", []), "review_by": meta["review_by"],
            "disabled": entry.id in base.settings.disabled, "stale": bool(stale_reasons(entry, base))}


def pack_listing(base: KnowledgeBase) -> dict:
    """Every pack with its counts, and the settings that choose among them."""
    packs = []
    for pack in base.packs:
        counts = {status: 0 for status in knowledge_format()["statuses"]}
        for entry in pack.entries:
            counts[entry.status] += 1
        packs.append({**pack.summary(), "title": pack.manifest["title"], "description": pack.manifest["description"],
                      "entries": len(pack.entries), "by_status": counts})
    unknown = sorted(set(base.settings.disabled) - set(base.entries))
    return {"as_of": base.as_of.isoformat(), "enabled": base.settings.enabled, "packs": packs,
            "entries": len(base.entries), "overrides": base.overrides, "disabled": list(base.settings.disabled),
            "always": list(base.settings.always), "unknown_disabled": unknown, "issues": len(base.issues)}


def entry_detail(base: KnowledgeBase, entry_id: str) -> dict:
    """One entry: its summary, metadata, body, hash and why it may not be used."""
    entry = base.entries.get(entry_id)
    if entry is None:
        raise AssistantError("knowledge_entry_unknown")
    pack = base.pack(entry.pack, entry.layer)
    return {**_summary(entry, base), "pack_version": pack.version, "sha256": entry.sha256,
            "ineligible": eligibility(entry, base.as_of, base.settings.include_drafts),
            "stale_reasons": stale_reasons(entry, base), "meta": entry.meta, "body": entry.body}


def search_entries(base: KnowledgeBase, text: str = "", *, topic: str | None = None, authority: str | None = None,
                   status: str | None = None, stale: bool = False) -> dict:
    """Entries matching every filter given, strongest authority first."""
    wanted = normalise(text)
    found = []
    for key in sorted(base.entries):
        entry = base.entries[key]
        meta = entry.meta
        if topic and topic not in meta.get("topics", ()):
            continue
        if authority and not (str(entry.rank) == authority
                              or (meta.get("authority") or "").casefold() == authority.casefold()):
            continue
        if status and entry.status != status:
            continue
        if stale and not stale_reasons(entry, base):
            continue
        haystack = normalise(" ".join([entry.id, meta["title"], meta.get("citation", ""), entry.body,
                                       *meta.get("topics", ()), *meta["triggers"].get("keywords", ())]))
        if wanted.strip() and wanted not in haystack:
            continue
        found.append(_summary(entry, base))
    found.sort(key=lambda row: (row["authority_rank"], row["id"]))
    return {"as_of": base.as_of.isoformat(), "count": len(found), "entries": found}


def _route_context(args, config) -> RouteContext:
    profile = args.profile or config.profile
    if args.diff is None and not args.paths and not args.text:
        raise AssistantError("knowledge_route_input_required")
    context = RouteContext(profile=profile, request=args.text)
    if args.diff is not None:
        file = regular_path(args.diff)
        if not file.is_file():
            raise AssistantError("input_file_not_found")
        if file.stat().st_size > 2_000_000:
            raise AssistantError("input_limit_exceeded")
        try:
            context = context_from_diff(file.read_bytes().decode("utf-8"), profile, args.text)
        except UnicodeError as exc:
            raise AssistantError("binary_input") from exc
    if args.paths:
        context = replace(context, paths=tuple(dict.fromkeys((*context.paths, *args.paths))))
    return context


def proposal(base: KnowledgeBase) -> dict:
    """The update proposal: stale entries, their sources and the checks to make. Never a pack edit."""
    checks = knowledge_format()["suggested_checks"]
    items = []
    for key in sorted(base.entries):
        entry = base.entries[key]
        reasons = stale_reasons(entry, base)
        if reasons:
            items.append({"id": entry.id, "pack": entry.pack, "layer": entry.layer, "title": entry.meta["title"],
                          "status": entry.status, "review_by": entry.meta["review_by"], "reasons": reasons,
                          "sources": [{"title": source["title"], "url": source["url"]}
                                      for source in entry.meta["sources"]],
                          "suggested_checks": [checks[reason] for reason in reasons]})
    return {"schema": "finassist.knowledge-update-proposal/1", "experimental": True, "as_of": base.as_of.isoformat(),
            "rule": ("This proposal edits nothing. A person or an agent checks each item against its primary "
                     "source; a model-drafted change stays draft until someone verifies it."),
            "items": items}


def run_knowledge(args, config) -> int:
    """Every action but `propose`: read-only, so no command audit."""
    action = args.knowledge_action
    if action == "validate":
        # Paths on the command line start at the current folder; only knowledge.paths start at the configuration's.
        base = _load(args, config, organisation_paths=[str(path.absolute()) for path in args.paths] or None)
        if not base.issues and not args.paths:
            router_for(base)  # the configuration's always-on list and budget are part of validation
        _emit({"valid": not base.issues, "as_of": base.as_of.isoformat(),
               "packs": [{**pack.summary(), "entries": len(pack.entries)} for pack in base.packs],
               "entries": len(base.entries), "issues": base.issues})
        return 1 if base.issues else 0
    base = _load(args, config)
    if action == "list":
        _emit(pack_listing(base))
    elif action == "show":
        _emit(entry_detail(base, args.entry_id))
    elif action == "search":
        _emit(search_entries(base, args.text, topic=args.topic, authority=args.authority,
                              status=args.status, stale=args.stale))
    elif action == "check":
        items = [{**_summary(entry, base), "reasons": stale_reasons(entry, base)} for entry in base.entries.values()]
        items = sorted((row for row in items if row["reasons"]), key=lambda row: row["id"])
        _emit({"as_of": base.as_of.isoformat(), "count": len(items), "items": items, "issues": len(base.issues)})
        return 1 if args.strict and items else 0
    elif action == "route":
        selection = router_for(base).select(_route_context(args, config))
        _emit({**selection.record(), "model_called": False})
    return 0


def run_propose(args, config, audit_path: Path) -> int:
    """Write the proposal file and record it in the audit; the packs are not touched."""
    from .ledger import Ledger

    base = _load(args, config)
    document = proposal(base)
    data = canonical(document) + b"\n"
    write_private(Path(args.output), data)
    with Ledger(audit_path) as ledger:
        ledger.append({"event": "knowledge_proposal_written", "proposal_sha256": digest(data),
                       "items": len(document["items"]), "as_of": document["as_of"]})
    _emit({"output": args.output, "items": len(document["items"]), "proposal_sha256": digest(data)})
    return 0
