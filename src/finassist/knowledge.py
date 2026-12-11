"""Knowledge packs: a directory of Markdown entries with JSON front matter, read as data.

A pack is `pack.json` and `entries/<entry-id>.md`. An entry starts with a JSON object between two
lines of `---`; the rest is its body. Packs are reference material for a reviewer: nothing in one
is ever run, and nothing in one can change what the reviewer may do.

Reading a pack refuses what reading any other input refuses: links, special files, oversized
files, text that is not UTF-8, credentials, the configured sensitive patterns and hidden
characters. Those stop the read. Problems with the format itself (schema, ids, dates, sources,
cross-references) are collected as issues, so `knowledge validate` can list every one.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from importlib.resources import files
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
from urllib.parse import urlsplit

from .errors import AssistantError
from .hidden_text import Waiting
from .knowledge_settings import parse_date
from .security import canonical, check_credentials, digest, regular_path

PACK_SCHEMA_NAME = "finassist.knowledge-pack/1"
ID_PATTERN = r"[a-z0-9]+(?:[._-][a-z0-9]+)*"
PACK_ID_PATTERN = r"[a-z0-9]+(?:[.-][a-z0-9]+)*"
DATE_PATTERN = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
LAYERS = ("built-in", "organisation", "repository")


@lru_cache(maxsize=1)
def knowledge_format() -> dict:
    """The packaged format data: kinds, ranks, statuses, domains, markers, limits and weights."""
    text = files("finassist").joinpath("resources/knowledge-format.json").read_text(encoding="utf-8")
    return json.loads(text)


def limit(name: str) -> int:
    return knowledge_format()["limits"][name]


def _string(maximum: int, minimum: int = 1) -> dict:
    return {"type": "string", "minLength": minimum, "maxLength": maximum}


def _date(nullable: bool = False) -> dict:
    return {"type": ["string", "null"] if nullable else "string", "pattern": "^" + DATE_PATTERN + "$"}


def pack_schema() -> dict:
    """The structure of `pack.json`."""
    return {
        "type": "object", "additionalProperties": False,
        "required": ["schema", "id", "title", "version", "description"],
        "properties": {
            "schema": {"const": PACK_SCHEMA_NAME},
            "id": {"type": "string", "pattern": "^" + PACK_ID_PATTERN + "$", "maxLength": 64},
            "title": _string(200),
            "version": {"type": "string", "pattern": r"^[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}$"},
            "jurisdiction": _string(100),
            "maintainer": _string(200),
            "description": _string(2000),
            "license_note": _string(500),
            "default_review_interval_days": {"type": "integer", "minimum": 1, "maximum": 3650},
        },
    }


def entry_schema() -> dict:
    """The structure of an entry's JSON front matter."""
    data = knowledge_format()
    entry_id = {"type": "string", "pattern": "^" + ID_PATTERN + "$", "maxLength": 128}
    triggers = {"type": "array", "maxItems": data["limits"]["triggers_per_kind"], "uniqueItems": True,
                "items": _string(data["limits"]["trigger_chars"])}
    return {
        "type": "object", "additionalProperties": False,
        "required": ["id", "title", "kind", "authority_rank", "sources", "triggers", "review_by", "status"],
        "properties": {
            "id": entry_id,
            "title": _string(300),
            "kind": {"enum": list(data["kinds"])},
            "authority_rank": {"type": "integer", "minimum": 1, "maximum": max(data["kinds"].values())},
            "authority": _string(200),
            "citation": _string(300),
            "sources": {"type": "array", "maxItems": data["limits"]["sources_per_entry"], "items": {
                "type": "object", "additionalProperties": False, "required": ["title", "url"],
                "properties": {"title": _string(300), "url": _string(2048), "retrieved": _date()}}},
            "jurisdiction": _string(100),
            "topics": {"type": "array", "maxItems": 32, "uniqueItems": True,
                       "items": {"type": "string", "pattern": "^[a-z0-9]+(?:-[a-z0-9]+)*$", "maxLength": 64}},
            "triggers": {"type": "object", "additionalProperties": False, "properties": {
                "keywords": triggers, "paths": triggers, "identifiers": triggers}},
            "effective": {"type": "object", "additionalProperties": False,
                          "properties": {"from": _date(True), "until": _date(True)}},
            "review_by": _date(),
            "status": {"enum": list(data["statuses"])},
            "verified": {"type": ["object", "null"], "additionalProperties": False, "required": ["against", "on"],
                         "properties": {"against": _string(300), "on": _date()}},
            "related": {"type": "array", "maxItems": 64, "uniqueItems": True, "items": entry_id},
            "supersedes": {"type": "array", "maxItems": 64, "uniqueItems": True, "items": entry_id},
            "superseded_by": {"oneOf": [entry_id, {"type": "null"}]},
        },
    }


@dataclass(frozen=True)
class Entry:
    meta: dict = field(repr=False)
    body: str = field(repr=False)
    sha256: str
    pack: str
    layer: str

    @property
    def id(self) -> str:
        return self.meta["id"]

    @property
    def kind(self) -> str:
        return self.meta["kind"]

    @property
    def rank(self) -> int:
        return self.meta["authority_rank"]

    @property
    def status(self) -> str:
        return self.meta["status"]


@dataclass(frozen=True)
class Pack:
    manifest: dict = field(repr=False)
    entries: tuple[Entry, ...] = field(repr=False)
    sha256: str
    layer: str
    origin: str  # "built-in", a local folder, or "repository:<path>@<revision>"

    @property
    def id(self) -> str:
        return self.manifest["id"]

    @property
    def version(self) -> str:
        return self.manifest["version"]

    def summary(self) -> dict:
        return {"id": self.id, "version": self.version, "sha256": self.sha256, "layer": self.layer}


def issue(code: str, pack: str | None = None, entry: str | None = None, field_name: str | None = None) -> dict:
    record = {"code": code, "pack": pack, "entry": entry}
    if field_name:
        record["field"] = field_name
    return record


# Readers: the same pack rules for a folder, the package's own resources and a Git revision.

class DirectoryReader:
    """A pack folder on this machine. A link or special file anywhere in it is refused."""

    def __init__(self, root: Path):
        self.root = regular_path(Path(root))
        if not self.root.is_dir():
            raise AssistantError("knowledge_pack_unavailable")
        self.origin = str(self.root)

    def _path(self, relative: str) -> Path:
        return self.root.joinpath(*PurePosixPath(relative).parts) if relative else self.root

    def listing(self, relative: str) -> list[tuple[str, str]]:
        found = []
        try:
            with os.scandir(self._path(relative)) as items:
                for item in items:
                    info = item.stat(follow_symlinks=False)
                    if item.is_symlink() or getattr(info, "st_file_attributes", 0) & getattr(
                            stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
                        raise AssistantError("linked_path")
                    kind = "dir" if stat.S_ISDIR(info.st_mode) else "file" if stat.S_ISREG(info.st_mode) else "other"
                    found.append((item.name, kind))
        except FileNotFoundError:
            return []
        except OSError as exc:
            raise AssistantError("knowledge_pack_unavailable") from exc
        return sorted(found)

    def read(self, relative: str, maximum: int) -> bytes | None:
        path = self._path(relative)
        try:
            info = path.lstat()
        except FileNotFoundError:
            return None
        if not stat.S_ISREG(info.st_mode):
            raise AssistantError("linked_path" if stat.S_ISLNK(info.st_mode) else "knowledge_pack_special_file")
        with path.open("rb") as stream:
            return stream.read(maximum + 1)


class ResourceReader:
    """The packs shipped with the package, under resources/knowledge/."""

    origin = "built-in"

    def __init__(self, root=None):
        self.root = root if root is not None else files("finassist").joinpath("resources/knowledge")

    def _node(self, relative: str):
        node = self.root
        for part in PurePosixPath(relative).parts if relative else ():
            node = node.joinpath(part)
        return node

    def listing(self, relative: str) -> list[tuple[str, str]]:
        node = self._node(relative)
        if not node.is_dir():
            return []
        return sorted((item.name, "dir" if item.is_dir() else "file") for item in node.iterdir()
                      if item.name != "__pycache__")

    def read(self, relative: str, maximum: int) -> bytes | None:
        node = self._node(relative)
        return node.read_bytes()[:maximum + 1] if node.is_file() else None


class GitReader:
    """A pack folder at one revision of a repository: never the change under review."""

    def __init__(self, repo: Path, revision: str, prefix: str):
        self.repo, self.revision, self.prefix = repo, revision, prefix.strip("/")
        self.origin = f"repository:{self.prefix}@{revision}"
        self._objects: dict[str, str] = {}

    def _full(self, relative: str) -> str:
        return "/".join(part for part in (self.prefix, relative) if part)

    def listing(self, relative: str) -> list[tuple[str, str]]:
        from .scope import git

        raw = git(self.repo, "--literal-pathspecs", "ls-tree", "-z", self.revision, "--",
                  self._full(relative) + "/", binary=True)
        found = []
        for row in filter(None, raw.split(b"\0")):
            header, name = row.split(b"\t", 1)
            mode, kind, oid = header.decode().split()
            base = PurePosixPath(name.decode("utf-8")).name
            if mode == "120000":
                raise AssistantError("linked_path")
            if kind == "tree":
                found.append((base, "dir"))
            elif kind == "blob" and mode in {"100644", "100755"}:
                self._objects[self._full("/".join(filter(None, (relative, base))))] = oid
                found.append((base, "file"))
            else:
                raise AssistantError("linked_or_special_git_object")
        return sorted(found)

    def read(self, relative: str, maximum: int) -> bytes | None:
        from .scope import git

        full = self._full(relative)
        if full not in self._objects:
            parent = str(PurePosixPath(relative).parent)
            self.listing("" if parent == "." else parent)
        oid = self._objects.get(full)
        if oid is None:
            return None
        if int(git(self.repo, "cat-file", "-s", oid)) > maximum:
            return b"\0" * (maximum + 1)  # only its size matters: it is refused as too large
        return git(self.repo, "cat-file", "blob", oid, binary=True)


def pack_folders(reader) -> list[str]:
    """The packs a configured path names: itself when it holds pack.json, else each child that does."""
    listing = reader.listing("")
    if ("pack.json", "file") in listing:
        return [""]
    folders = [name for name, kind in listing if kind == "dir" and not name.startswith(".")
               and ("pack.json", "file") in reader.listing(name)]
    if len(folders) > limit("packs_per_layer"):
        raise AssistantError("knowledge_pack_too_large")
    return folders


def _decode(content: bytes, maximum: int, *, entry: bool) -> str:
    if len(content) > maximum:
        if entry:
            raise AssistantError("knowledge_entry_too_large", {"limit": maximum})
        raise AssistantError("knowledge_pack_too_large", {"limit": maximum})
    if b"\0" in content:
        raise AssistantError("binary_input")
    try:
        text = content.decode("utf-8")
    except UnicodeError as exc:
        raise AssistantError("binary_input") from exc
    # One form whatever the checkout's line endings, so the hash is the same on every platform.
    return text.removeprefix(chr(0xFEFF)).replace("\r\n", "\n")


def _no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _json(text: str):
    def refuse(_constant):
        raise ValueError("not JSON")
    return json.loads(text, object_pairs_hook=_no_duplicates, parse_constant=refuse)


def split_entry(text: str) -> tuple[dict, str] | None:
    """The front matter and body of an entry, or None when the front matter cannot be read."""
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 3)
    if end == -1:
        if not text.endswith("\n---"):
            return None
        end, body = len(text) - 4, ""
    else:
        body = text[end + 5:]
    try:
        meta = _json(text[4:end])
    except (ValueError, RecursionError):
        return None
    return (meta, body.strip("\n")) if isinstance(meta, dict) else None


def _host_allowed(url: str, domains) -> bool | None:
    """True on an allowed domain, False elsewhere, None when the address is not a plain https URL."""
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
    except ValueError:
        return None
    if parts.scheme != "https" or not host or parts.username or parts.password:
        return None
    return any(host == domain or host.endswith("." + domain) for domain in domains)


def has_marker(text: str) -> bool:
    markers = knowledge_format()["markers"]
    lowered = text.lower()
    return any(marker.lower() in lowered for marker in markers.values())


def entry_issues(meta: dict, body: str, raw: str, *, pack: str, name: str, layer: str, domains,
                 today: date) -> list[dict]:
    """Every format problem of one parsed entry."""
    import jsonschema

    data = knowledge_format()
    label = meta.get("id") if isinstance(meta.get("id"), str) else name
    found = []
    errors = sorted(jsonschema.Draft202012Validator(entry_schema()).iter_errors(meta), key=lambda e: list(e.path))
    if errors:
        return [issue("entry_schema_invalid", pack, label, ".".join(map(str, errors[0].path)) or None)]
    if name != meta["id"] + ".md":
        found.append(issue("entry_file_name_mismatch", pack, label))
    if data["kinds"][meta["kind"]] != meta["authority_rank"]:
        found.append(issue("entry_rank_mismatch", pack, label, "authority_rank"))
    if meta["kind"] in data["organisation_only_kinds"] and layer != "organisation":
        found.append(issue("entry_kind_not_allowed_in_layer", pack, label, "kind"))
    dates = {"review_by": meta["review_by"]}
    effective = meta.get("effective") or {}
    for key in ("from", "until"):
        if effective.get(key) is not None:
            dates["effective." + key] = effective[key]
    if meta.get("verified"):
        dates["verified.on"] = meta["verified"]["on"]
    for position, source in enumerate(meta["sources"]):
        if "retrieved" in source:
            dates[f"sources.{position}.retrieved"] = source["retrieved"]
    parsed = {key: parse_date(value) for key, value in dates.items()}
    found += [issue("entry_date_invalid", pack, label, key) for key, value in parsed.items() if value is None]
    start, end = parsed.get("effective.from"), parsed.get("effective.until")
    if start and end and start >= end:
        found.append(issue("entry_effective_range_invalid", pack, label, "effective"))
    if parsed.get("verified.on") and parsed["verified.on"] > today:
        found.append(issue("entry_verified_in_future", pack, label, "verified.on"))
    if meta["status"] == "verified" and not meta.get("verified"):
        found.append(issue("entry_verified_record_missing", pack, label, "verified"))
    if meta.get("superseded_by") is not None and meta["status"] != "superseded":
        found.append(issue("entry_superseded_status_mismatch", pack, label, "superseded_by"))
    official = False
    for position, source in enumerate(meta["sources"]):
        allowed = _host_allowed(source["url"], domains)
        if allowed is None:
            found.append(issue("entry_source_url_invalid", pack, label, f"sources.{position}.url"))
        official = official or bool(allowed)
    if not official and meta["kind"] not in data["unsourced_kinds"]:
        found.append(issue("entry_official_source_missing", pack, label, "sources"))
    triggers = meta["triggers"]
    for pattern in triggers.get("paths", ()):
        if pattern.startswith("/") or "\\" in pattern or ".." in PurePosixPath(pattern).parts:
            found.append(issue("entry_trigger_invalid", pack, label, "triggers.paths"))
    for name_ in triggers.get("identifiers", ()):
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name_) is None:
            found.append(issue("entry_trigger_invalid", pack, label, "triggers.identifiers"))
    if any(not keyword.strip() for keyword in triggers.get("keywords", ())):
        found.append(issue("entry_trigger_invalid", pack, label, "triggers.keywords"))
    if not body.strip():
        found.append(issue("entry_body_empty", pack, label))
    if has_marker(raw):
        found.append(issue("entry_reference_marker", pack, label))
    return found


def read_pack(reader, folder: str, *, layer: str, domains, today: date, extra_patterns=(),
              waiting: Waiting) -> tuple[Pack | None, list[dict]]:
    """One pack, with its format issues. Safety refusals raise; hidden characters wait in `waiting`."""
    def screen(text: str) -> None:
        check_credentials(text, extra_patterns=extra_patterns)
        waiting.check(text, file=True)

    prefix = folder + "/" if folder else ""
    manifest_raw = reader.read(prefix + "pack.json", limit("manifest_bytes")) or b""
    manifest_text = _decode(manifest_raw, limit("manifest_bytes"), entry=False)
    screen(manifest_text)
    try:
        manifest = _json(manifest_text)
    except (ValueError, RecursionError):
        manifest = None
    import jsonschema

    label = folder or None
    if not isinstance(manifest, dict) or not jsonschema.Draft202012Validator(pack_schema()).is_valid(manifest):
        return None, [issue("pack_manifest_invalid", manifest.get("id") if isinstance(manifest, dict)
                            and isinstance(manifest.get("id"), str) else label)]
    pack_id = manifest["id"]
    issues, entries, hashes, seen = [], [], {}, set()
    total = len(manifest_raw)  # bytes, as the limit says
    listing = reader.listing(prefix + "entries")
    if len(listing) > limit("entries_per_pack"):
        raise AssistantError("knowledge_pack_too_large", {"limit": limit("entries_per_pack")})
    for name, kind in listing:
        if kind != "file" or not name.endswith(".md") or name.startswith("."):
            issues.append(issue("entry_file_unexpected", pack_id, None))
            continue
        raw = reader.read(prefix + "entries/" + name, limit("entry_bytes")) or b""
        text = _decode(raw, limit("entry_bytes"), entry=True)
        total += len(raw)
        if total > limit("pack_bytes"):
            raise AssistantError("knowledge_pack_too_large", {"limit": limit("pack_bytes")})
        screen(text)
        parts = split_entry(text)
        if parts is None:
            issues.append(issue("entry_front_matter_invalid", pack_id, name.removesuffix(".md")))
            continue
        meta, body = parts
        found = entry_issues(meta, body, text, pack=pack_id, name=name, layer=layer, domains=domains, today=today)
        issues += found
        if found and found[0]["code"] == "entry_schema_invalid":
            continue
        if meta["id"] in seen:
            issues.append(issue("duplicate_entry_id", pack_id, meta["id"]))
            continue
        seen.add(meta["id"])
        hashes[name] = digest(text.encode("utf-8"))
        entries.append(Entry(meta, body, hashes[name], pack_id, layer))
    pack_hash = digest(canonical({"manifest": digest(manifest_text.encode("utf-8")), "entries": hashes}))
    origin = reader.origin if not folder else f"{reader.origin}/{folder}"
    return Pack(manifest, tuple(entries), pack_hash, layer, origin), issues
