"""Additive configuration compatibility and explicit reversible rename migrations."""

import codecs
from dataclasses import dataclass
from datetime import datetime, timezone
import difflib
import json
from pathlib import Path
import re
import warnings

from . import installed_version
from .errors import AssistantError
from .security import canonical, check_text, digest, regular_path, write_private


class ConfigCompatibilityError(AssistantError):
    """Fixed code plus bounded option/version hints, never configuration values."""

    def __init__(self, code: str, details: dict):
        super().__init__(code)
        self.public_details = details


def stable_version(value: str) -> tuple[int, int, int]:
    if not isinstance(value, str) or re.fullmatch(r"(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})", value) is None:
        raise AssistantError("invalid_min_version")
    return tuple(int(part) for part in value.split("."))


_RELEASE = re.compile(r"(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})(?P<rest>.*)", re.S)


def installed_order(value: str) -> tuple[int, int, int, int] | None:
    """Order an installed build against plain X.Y.Z floors, or None when it has no X.Y.Z release.

    A pre-release or development build sorts before its release, a post-release after it, and a
    local label (``+...``) is ignored. Only the configured floor must be plain X.Y.Z: a dev or
    local build is an installation detail, not a configuration error.
    """
    match = _RELEASE.match(value) if isinstance(value, str) else None
    if match is None:
        return None
    rest = match["rest"].split("+", 1)[0].lower()
    rank = 1 if rest == "" else 2 if rest.startswith(".post") else 0
    return (*(int(part) for part in match.groups()[:3]), rank)


def check_min_version(value: str) -> None:
    if value == "":
        return
    required = stable_version(value)
    current_text = installed_version()
    current = installed_order(current_text)
    # An installed version with no X.Y.Z release can't be shown to meet the floor, so it doesn't.
    if current is None or current < (*required, 1):
        raise ConfigCompatibilityError("minimum_version_required", {
            "required_version": value, "installed_version": current_text,
            "upgrade_hint": f"Upgrade finledgerpoli to {value} or later before reading this configuration.",
        })


def safe_option_name(value: str) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", value) is None:
        return "(redacted)"
    try:
        check_text(value)
    except AssistantError:
        return "(redacted)"
    return value


OPTION_INTRODUCED = {"min_version": "0.5.0"}


def unknown_option(name: str) -> ConfigCompatibilityError:
    safe = safe_option_name(name)
    details = {"option": safe, "upgrade_hint": "Upgrade finledgerpoli if this configuration requires a newer release."}
    if safe in OPTION_INTRODUCED:
        details["introduced_in"] = OPTION_INTRODUCED[safe]
    return ConfigCompatibilityError("unknown_config_option", details)


@dataclass(frozen=True)
class DeprecatedOption:
    replacement: str
    deprecated_in: str
    remove_after: str

    def validate(self, old: str) -> None:
        since, until = stable_version(self.deprecated_in), stable_version(self.remove_after)
        if (safe_option_name(old) != old or safe_option_name(self.replacement) != self.replacement
                or old == self.replacement or until[0] != since[0] or until[1] < since[1] + 2):
            raise AssistantError("invalid_deprecation_window")


# No production option is renamed just to exercise this framework. A real rename
# must add a reviewed entry and keep its compatibility window for two minors.
DEPRECATED_OPTIONS: dict[str, DeprecatedOption] = {}


def compatible_document(raw: dict, *, emit_warnings: bool = True) -> tuple[dict, list[dict]]:
    result, deprecated = dict(raw), []
    for old, rule in DEPRECATED_OPTIONS.items():
        rule.validate(old)
        if old not in result:
            continue
        if rule.replacement in result:
            raise AssistantError("deprecated_option_conflict")
        result[rule.replacement] = result.pop(old)
        row = {"option": old, "replacement": rule.replacement, "remove_after": rule.remove_after}
        deprecated.append(row)
        if emit_warnings:
            warnings.warn(f"Configuration option {old} is deprecated; use {rule.replacement}. "
                          f"Supported until at least {rule.remove_after}.", FutureWarning, stacklevel=2)
    return result, deprecated


def _unique(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise AssistantError("config_duplicate_key")
        result[name] = value
    return result


def config_text(content: bytes) -> str:
    """A configuration or profile file's text: UTF-8, less one byte-order mark at the very start, as Windows editors write it.

    Any other encoding, such as the UTF-16 that Windows PowerShell 5.1 redirects write, is named on its own.
    """
    if content.startswith(codecs.BOM_UTF8):
        content = content[len(codecs.BOM_UTF8):]
    try:
        return content.decode("utf-8")
    except UnicodeError as exc:
        raise AssistantError("config_not_utf8") from exc


def decode_config(content: bytes) -> dict:
    text = config_text(content)
    try:
        raw = json.loads(text, object_pairs_hook=_unique)
    except (ValueError, RecursionError) as exc:
        raise AssistantError("invalid_config") from exc
    if not isinstance(raw, dict):
        raise AssistantError("invalid_config")
    # JSON syntax must be decoded first; the floor precedes schema hints,
    # unknown-key checks, profile-file reads and all option validation.
    check_min_version(raw.get("min_version", ""))
    return raw


@dataclass(frozen=True)
class ConfigMigration:
    path: Path
    before: bytes
    after: bytes
    diff: str

    def report(self) -> dict:
        return {"changed": self.before != self.after, "source_sha256": digest(self.before), "diff": self.diff}


def _config_file(path: Path) -> tuple[Path, bytes]:
    path = regular_path(path)
    if path.stat().st_size > 2_000_000:
        raise AssistantError("config_file_too_large")
    return path, path.read_bytes()


def deprecated_options(path: str | Path | None, *, content: bytes | None = None) -> list[dict]:
    """The deprecated options a configuration file still names, for `doctor`. Read from the file, so the
    answer does not depend on how the loaded configuration was copied since. `content`, when given, is the
    file as the caller already read it and is used instead of reading again. Empty for no file, and for one
    that cannot be read as a configuration: loading it is what reports that."""
    if path is None and content is None:
        return []
    try:
        document = content if content is not None else _config_file(path)[1]
        return compatible_document(decode_config(document), emit_warnings=False)[1]
    except (AssistantError, OSError, ValueError):  # ValueError: a path the system cannot name, such as one with NUL
        return []


def preview_config_migration(path: Path) -> ConfigMigration:
    from .config import load_config

    path, before = _config_file(path)
    raw = decode_config(before)
    normalized, renamed = compatible_document(raw, emit_warnings=False)
    after = canonical(normalized) + b"\n" if renamed else before
    # No values enter diff output until the document passes ordinary validation
    # and mandatory content screening; no network or provider action occurs.
    # Both read as decode_config reads them, so a byte-order mark at the start is not screened as hidden text.
    text_before, text_after = config_text(before), config_text(after)
    check_text(text_before)
    load_config(path, content=after)
    diff = "".join(difflib.unified_diff(text_before.splitlines(keepends=True), text_after.splitlines(keepends=True),
                                       fromfile="configuration (before)", tofile="configuration (after)"))
    return ConfigMigration(path, before, after, diff)


def apply_config_migration(plan: ConfigMigration) -> dict:
    path = regular_path(plan.path)
    if path.read_bytes() != plan.before:
        raise AssistantError("config_changed_during_migration")
    if plan.before == plan.after:
        return {**plan.report(), "backup": None, "written": False}
    # Recompute the migration before a write; a hand-built/stale plan cannot
    # supply arbitrary replacement bytes through this safe-migration surface.
    fresh = preview_config_migration(path)
    if fresh.before != plan.before or fresh.after != plan.after:
        raise AssistantError("config_migration_plan_mismatch")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    backup = path.with_name(path.name + ".backup-" + stamp)
    write_private(backup, plan.before)
    if path.read_bytes() != plan.before:
        raise AssistantError("config_changed_during_migration")
    write_private(path, plan.after, replace=True)
    return {**plan.report(), "backup": str(backup), "written": True}
