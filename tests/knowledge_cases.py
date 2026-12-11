"""Synthetic knowledge packs for the knowledge tests. Every rule, id and source here is made up for
the tests, except that sources use the official domains the format requires."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path

from finassist.knowledge import DirectoryReader
from finassist.knowledge_layers import load_knowledge
from finassist.knowledge_settings import knowledge_settings

TODAY = date(2026, 12, 10)
KIND_RANK = {"statute": 1, "regulation": 2, "sro_rule": 3, "guidance": 4, "philosophy": 5, "concept": 6,
             "case": 6, "glossary": 6}


def meta(entry_id: str, kind: str = "regulation", **changes) -> dict:
    value = {
        "id": entry_id, "title": f"Synthetic {entry_id}", "kind": kind, "authority_rank": KIND_RANK[kind],
        "authority": "SEC", "citation": "17 CFR 000.0",
        "sources": [{"title": "Synthetic source", "url": "https://www.ecfr.gov/current/title-17",
                     "retrieved": "2026-12-01"}],
        "jurisdiction": "US-federal", "topics": ["synthetic"],
        "triggers": {"keywords": [], "paths": [], "identifiers": []},
        "effective": {"from": "2000-01-01", "until": None},
        "review_by": "2027-12-31", "status": "verified",
        "verified": {"against": "synthetic primary text", "on": "2026-12-01"},
        "related": [], "supersedes": [], "superseded_by": None,
    }
    value.update(changes)
    return value


def entry_text(front: dict, body: str = "## In short\nA synthetic summary.\n") -> str:
    return "---\n" + json.dumps(front, indent=1) + "\n---\n" + body


def write_pack(root: Path, pack_id: str, entries, *, version: str = "1.0.0", raw: dict | None = None) -> Path:
    """A pack folder. `entries` holds front-matter dicts, or (front matter, body) pairs; `raw` maps a file
    name to exact text, for malformed files."""
    folder = root / pack_id
    (folder / "entries").mkdir(parents=True, exist_ok=True)
    (folder / "pack.json").write_text(json.dumps({
        "schema": "finassist.knowledge-pack/1", "id": pack_id, "title": f"Synthetic {pack_id}",
        "version": version, "description": "Synthetic pack for tests."}), encoding="utf-8")
    for item in entries:
        front, body = item if isinstance(item, tuple) else (item, "## In short\nA synthetic summary.\n")
        (folder / "entries" / (front["id"] + ".md")).write_text(entry_text(front, body), encoding="utf-8",
                                                                 newline="\n")
    for name, text in (raw or {}).items():
        (folder / "entries" / name).write_text(text, encoding="utf-8", newline="")
    return folder


def load(tmp_path: Path, built_in=(), organisation=None, *, settings=None, **kwargs):
    """Knowledge from synthetic layers only: never the package's own packs."""
    built = tmp_path / "built-in"
    built.mkdir(parents=True, exist_ok=True)
    for pack_id, entries in dict(built_in).items():
        write_pack(built, pack_id, entries)
    paths = []
    for pack_id, entries in dict(organisation or {}).items():
        paths.append(str(write_pack(tmp_path / "organisation", pack_id, entries)))
    raw = dict(settings or {})
    raw.setdefault("paths", paths)
    return load_knowledge(knowledge_settings(raw), built_in=DirectoryReader(built), today=TODAY, **kwargs)


def codes(base) -> list[str]:
    return [row["code"] for row in base.issues]
