"""The three knowledge layers and how they combine.

1. Built-in packs ship with the package.
2. Organisation packs come from `knowledge.paths` in the operator's configuration. An entry there
   replaces a built-in entry with the same id, and the trace says so. The operator's
   configuration also disables entries, turns entries always on and extends the source domains.
3. Repository packs come from `knowledge.repository_path`, read at the trusted base revision and
   never from the change under review. They may only add new ids.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from .errors import AssistantError
from .hidden_text import Waiting
from .knowledge import (DirectoryReader, Entry, GitReader, Pack, ResourceReader, issue, knowledge_format,
                        limit, pack_folders, read_pack)
from .knowledge_settings import KnowledgeSettings


@dataclass
class KnowledgeBase:
    settings: KnowledgeSettings
    as_of: date
    packs: list[Pack] = field(default_factory=list)
    entries: dict[str, Entry] = field(default_factory=dict)  # every entry in effect, by id, disabled ones included
    overrides: list[dict] = field(default_factory=list)
    issues: list[dict] = field(default_factory=list)

    def pack(self, pack_id: str, layer: str) -> Pack:
        return next(item for item in self.packs if item.id == pack_id and item.layer == layer)

    def active(self) -> list[Entry]:
        """Entries a router may consider: every entry that is not disabled, by id."""
        disabled = set(self.settings.disabled)
        return [entry for key, entry in sorted(self.entries.items()) if key not in disabled]

    def require_valid(self) -> None:
        if self.issues:
            raise AssistantError("knowledge_pack_invalid", {"issues": len(self.issues),
                                                            "first": self.issues[0]["code"]})


def source_domains(settings: KnowledgeSettings, layer: str) -> tuple[str, ...]:
    built_in = tuple(knowledge_format()["official_domains"])
    return built_in if layer == "repository" else built_in + settings.source_domains


def _layer(readers, layer: str, base: KnowledgeBase, extra_patterns, waiting: Waiting) -> list[Pack]:
    packs, seen_packs = [], set()
    for reader in readers:
        for folder in pack_folders(reader):
            pack, found = read_pack(reader, folder, layer=layer, domains=source_domains(base.settings, layer),
                                    today=base.as_of, extra_patterns=extra_patterns, waiting=waiting)
            base.issues += [{**row, "layer": layer} for row in found]
            if pack is None:
                continue
            if pack.id in seen_packs:
                base.issues.append({**issue("duplicate_pack_id", pack.id), "layer": layer})
                continue
            seen_packs.add(pack.id)
            packs.append(pack)
    if len(packs) > limit("packs_per_layer"):
        raise AssistantError("knowledge_pack_too_large", {"limit": limit("packs_per_layer")})
    return packs


def _resolve(path: str, directory: Path | None) -> Path:
    candidate = Path(path).expanduser()
    return candidate if candidate.is_absolute() else (directory or Path.cwd()) / candidate


def load_knowledge(settings: KnowledgeSettings, *, config_directory: Path | None = None, repo: Path | None = None,
                   revision: str | None = None, extra_patterns=(), today: date | None = None,
                   organisation_paths=None, built_in=None) -> KnowledgeBase:
    """Every layer the settings name, combined. Format issues are collected in `issues`.

    `organisation_paths` replaces `knowledge.paths` (for `validate PATH`); `built_in` replaces the
    package's own packs (for tests). The repository layer is read only with a repository and the
    trusted revision to read it at.
    """
    base = KnowledgeBase(settings, settings.run_date(today))
    waiting = Waiting()
    built = _layer([built_in or ResourceReader()], "built-in", base, extra_patterns, waiting)
    paths = settings.paths if organisation_paths is None else organisation_paths
    organisation = _layer([DirectoryReader(_resolve(path, config_directory)) for path in paths],
                          "organisation", base, extra_patterns, waiting)
    repository = []
    if settings.repository_path and repo is not None and revision is not None:
        from .security import check_path

        prefix = check_path(settings.repository_path.rstrip("/"), source_only=False)
        repository = _layer([GitReader(repo, revision, prefix)], "repository", base, extra_patterns, waiting)
    waiting.release()  # a hidden character is refused once every other refusal has had its say
    for layer, packs in (("built-in", built), ("organisation", organisation), ("repository", repository)):
        layer_ids = set()
        for pack in packs:
            base.packs.append(pack)
            for entry in pack.entries:
                if entry.id in layer_ids:
                    base.issues.append({**issue("duplicate_entry_id", pack.id, entry.id), "layer": layer})
                    continue
                layer_ids.add(entry.id)
                previous = base.entries.get(entry.id)
                if previous is not None:
                    if layer == "repository":
                        base.issues.append({**issue("repository_entry_collision", pack.id, entry.id),
                                            "layer": layer})
                        continue
                    base.overrides.append({"id": entry.id, "pack": pack.id, "replaced_pack": previous.pack})
                base.entries[entry.id] = entry
    for entry in base.entries.values():
        references = [*entry.meta.get("related", ()), *entry.meta.get("supersedes", ())]
        if entry.meta.get("superseded_by"):
            references.append(entry.meta["superseded_by"])
        if entry.id in references:
            base.issues.append({**issue("entry_cross_reference_self", entry.pack, entry.id), "layer": entry.layer})
        for reference in references:
            if reference not in base.entries:
                base.issues.append({**issue("entry_cross_reference_unknown", entry.pack, entry.id),
                                    "layer": entry.layer})
                break
    return base
