"""Explicit, validated configuration. A key's presence never chooses a provider."""

from __future__ import annotations


from dataclasses import MISSING, asdict, dataclass, field, fields, replace
from copy import deepcopy
import json
import ipaddress
from fnmatch import fnmatchcase
from pathlib import Path
from urllib.parse import urlsplit

from .errors import AssistantError
from .config_compat import check_min_version, compatible_document, config_text, decode_config, unknown_option
from .hidden_text import Waiting
from .figure_source_entries import (OPT_IN, SOURCE_ENTRY_SCHEMA, SourceFormat, check_opt_in, check_opted_in,
                                    source_entries, source_format)
from .figure_sources import ROUND_LIST, ROUND_OPTIONS, source_rule
from .forbidden_tokens import DEFAULT_MIN_DIGITS, MATCHES, MAX_MIN_DIGITS, MAX_SOURCE_FILES, MAX_TOKENS, MIN_DIGITS
from .security import (
    MAX_PLACEHOLDER_PATHS,
    PLACEHOLDER_PATTERN,
    PLACEHOLDER_STARS,
    check_credentials,
    check_path,
    check_text,
    path_listed,
    placeholder_pattern_names_something,
    pinned_image,
    regular_path,
    write_private,
    canonical,
    digest,
    DENIED_PARTS,
    TEXT_SUFFIXES,
)
from .profiles import PROFILES as DEFAULT_PROFILES
from .knowledge_settings import SETTINGS_SCHEMA as KNOWLEDGE_SCHEMA, knowledge_settings

PROVIDERS = {"offline", "openai", "anthropic", "google", "compatible", "ollama"}
DEFAULT_ENDPOINTS = {
    "openai": "https://api.openai.com/v1/responses",
    "anthropic": "https://api.anthropic.com/v1/messages",
    "google": "https://generativelanguage.googleapis.com/v1beta",
    "ollama": "http://127.0.0.1:11434/api/chat",
}
DEFAULT_KEYS = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "google": "GEMINI_API_KEY"}


class LoadedProfiles(dict):
    """Resolved snapshot with non-serialized inline-definition provenance."""

    def __init__(self, *args, inline=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.inline = deepcopy(inline)


class LoadedKnowledge(dict):
    """`knowledge` settings that remember the folder their relative paths start from.

    A plain dict for equality, hashing and serialization. The folder travels with the value, so a copy
    made with `dataclasses.replace` keeps it, which an attribute on the configuration object did not.
    """

    def __init__(self, *args, directory=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.directory = directory


# The largest packet, or gate request, a configuration or policy may allow. The defaults stay
# small; a range too large for them needs a deliberate, reviewed limit.
MAX_PACKET_BYTES = 8_000_000
# A packet file is the packet plus its hash and a newline.
PACKET_FILE_BYTES = MAX_PACKET_BYTES + 4096
MODEL_MAX_LENGTH = 200
DEFAULT_PACKET_BYTES = 120_000
# The longest a model call may be given. It is a ceiling, not the way a stuck call is found: a dead
# connection fails after stall_seconds, so a live model that is still thinking is never cut off at 60.
LONGEST_CALL_SECONDS = 1800


def call_limits(packet_bytes: int) -> dict:
    """The time and output limits one request of `packet_bytes` needs, when it is above the default.

    A larger packet takes a model longer to read, and a model that thinks first bills its thinking as
    output. One second for every 2,000 bytes, at least 300 and at most LONGEST_CALL_SECONDS; and
    32,768 output tokens. A packet within the default needs nothing more than the defaults.
    """
    if packet_bytes <= DEFAULT_PACKET_BYTES:
        return {}
    return {"timeout_seconds": min(LONGEST_CALL_SECONDS, max(300, -(-packet_bytes // 2000))),
            "max_output_tokens": 32_768}


def short_call_limits(stated: dict, packet_bytes: int) -> dict:
    """Each limit of call_limits that `stated` sets lower, with the value it needs. None is lowered."""
    return {name: value for name, value in call_limits(packet_bytes).items() if stated[name] < value}


THINKING_TIMEOUT_HINT = (
    "Google's high thinking level can take longer even for small requests. "
    "Set timeout_seconds to at least 300 or lower thinking_level."
)


def thinking_level_needs_timeout(provider: str, level: str, seconds: int) -> bool:
    return provider == "google" and level == "high" and seconds < 300


def valid_model(model: str) -> bool:
    """The model identifiers a configuration accepts; the status reader uses the same rule."""
    import re

    return len(model) <= MODEL_MAX_LENGTH and re.fullmatch(r"[A-Za-z0-9._:/-]+", model) is not None


@dataclass(frozen=True)
class Config:
    schema_version: int = field(default=1, metadata={"json_schema": {"const": 1}})
    min_version: str = field(default="", metadata={"json_schema": {"description": "Optional stable X.Y.Z reader version floor, checked before other options."}})
    provider: str = field(default="offline", metadata={"json_schema": {"enum": sorted(PROVIDERS)}})
    model: str = ""
    endpoint: str = ""
    api_key_env: str = ""
    auth_header: str = field(default="Authorization", metadata={"json_schema": {"enum": ["Authorization", "api-key", "x-api-key"]}})
    # google only: the thinking level sent with each request; empty sends none, the model's own default.
    thinking_level: str = field(default="", metadata={
        "identity": "when-set", "json_schema": {"enum": ["", "low", "medium", "high"]}})
    profile: str = "finance-saas"
    profiles: dict = field(default_factory=lambda: deepcopy(DEFAULT_PROFILES))
    profile_files: tuple[str, ...] = ()
    denied_parts: tuple[str, ...] = tuple(sorted(DENIED_PARTS))
    text_suffixes: tuple[str, ...] = tuple(sorted(TEXT_SUFFIXES))
    github_host: str = "github.com"
    allow_network: bool = False
    allow_partial_review: bool = False
    # refuse: a private path in the range refuses the whole review (the default).
    # skip-and-report: a private path is never read or sent; the packet carries only a count.
    private_paths: str = field(default="refuse", metadata={"json_schema": {"enum": ["refuse", "skip-and-report"]}})
    # refuse: a changed file that cannot be reviewed refuses the whole review (the default).
    # skip-and-report: it is left out unread, and the packet names it with the reason.
    unreviewable_paths: str = field(default="refuse", metadata={
        "identity": "when-set", "json_schema": {"enum": ["refuse", "skip-and-report"]}})
    # Files whose credential-named values are placeholders, such as test fixtures: a directory
    # prefix ending in /, an exact path, or a pattern with *. Empty (the default): none. Under
    # these paths the credential label rules are not applied; known formats still refuse.
    placeholder_credential_paths: tuple[str, ...] = field(default=(), metadata={
        "identity": "when-set",
        "json_schema": {"maxItems": MAX_PLACEHOLDER_PATHS, "uniqueItems": True,
                        "items": {"type": "string", "minLength": 1, "maxLength": 512}}})
    # Files that may hold the control characters U+0001 to U+001F other than tab, line feed, form feed
    # and carriage return, such as tests of input validation. Entries as in placeholder_credential_paths.
    # Empty (the default): none. A model reads each such control as an escape, such as \u0007.
    control_character_paths: tuple[str, ...] = field(default=(), metadata={
        "identity": "when-set",
        "json_schema": {"maxItems": MAX_PLACEHOLDER_PATHS, "uniqueItems": True,
                        "items": {"type": "string", "minLength": 1, "maxLength": 512}}})
    # none: the packet holds only the changed files (the default).
    # related: it also holds skeletons of unchanged Python definitions the change calls, is called by or extends.
    related_context: str = field(default="none", metadata={"json_schema": {"enum": ["none", "related"]}})
    related_max_bytes: int = field(default=24_000, metadata={"json_schema": {"minimum": 1, "maximum": 400_000}})
    allowed_hosts: tuple[str, ...] = ()
    allow_paths: tuple[str, ...] = (
        "src/",
        "tests/",
        "docs/",
        "scripts/",
        "README.md",
        "pyproject.toml",
        ".gitattributes",
    )
    generated_paths: tuple[str, ...] = ("src/finassist/resources/dashboard/",)
    protected_paths: tuple[str, ...] = (
        ".github/",
        ".gitattributes",
        "LICENSE",
        "AGENTS.md",
        "finassist.json",
        "pyproject.toml",
        "scripts/",
        "requirements-dev.lock",
    )
    protected_branches: tuple[str, ...] = ("main", "master", "trunk", "production", "release", "release/*")
    extra_sensitive_patterns: tuple[str, ...] = ()
    # Confidential figures that must never be sent: a private file with one figure per line,
    # SHA256 hashes of canonical figures, delimited files whose amounts are all listed
    # (sources), or any of these. All empty (the default): no figure screen.
    forbidden_token_file: str = field(default="", metadata={"identity": "when-set", "json_schema": {"maxLength": 4096}})
    forbidden_token_hashes: tuple[str, ...] = field(default=(), metadata={
        "identity": "when-set",
        "json_schema": {"maxItems": MAX_TOKENS, "uniqueItems": True,
                        "items": {"type": "string", "pattern": "^[0-9a-f]{64}$"}}})
    # Each a SourceFormat, {path, delimiter, decimal_mark, group_mark, header, text_columns}, read that way only. A
    # bare path declares no layout and is refused by name.
    forbidden_token_sources: tuple[str | SourceFormat, ...] = field(default=(), metadata={
        "identity": "when-set",
        "json_schema": {"maxItems": MAX_SOURCE_FILES, "uniqueItems": True, "items": SOURCE_ENTRY_SCHEMA}})
    # value: the same value in any notation. digits: also the same significant digits at any
    # scale, and a two-place rounding, for figures of at least forbidden_token_min_digits digits.
    forbidden_token_match: str = field(default=MATCHES[0], metadata={
        "identity": "when-set", "json_schema": {"enum": list(MATCHES)}})
    forbidden_token_min_digits: int = field(default=DEFAULT_MIN_DIGITS, metadata={
        "identity": "when-set", "json_schema": {"minimum": MIN_DIGITS, "maximum": MAX_MIN_DIGITS}})
    # list: the sources' round figures too, as 347300.00, which the digit minimum leaves out (source rule 29).
    forbidden_token_round_figures: str = field(default=ROUND_OPTIONS[0], metadata={
        "identity": "when-set", "json_schema": {"enum": list(ROUND_OPTIONS)}})
    # Figure sources are not available in this release: sources are refused even with this set to true.
    forbidden_token_sources_experimental: bool = field(default=False, metadata={"identity": "when-set"})
    max_file_bytes: int = field(default=48_000, metadata={"json_schema": {"minimum": 1, "maximum": 2_000_000}})
    max_packet_bytes: int = field(default=DEFAULT_PACKET_BYTES, metadata={"json_schema": {"minimum": 1, "maximum": MAX_PACKET_BYTES}})
    max_output_tokens: int = field(default=4096, metadata={"json_schema": {"minimum": 1, "maximum": 2_000_000}})
    timeout_seconds: int = field(default=60, metadata={"json_schema": {"minimum": 1, "maximum": 2_000_000}})
    # A model call's connection that stays dead this long (TCP keep-alive probes unanswered) is reported as
    # provider_stalled. A slow model is never stopped by it: a live server answers the probes while it thinks.
    # 0 turns the probes off.
    stall_seconds: int = field(default=120, metadata={
        "identity": "when-set", "json_schema": {"minimum": 0, "maximum": 86_400}})
    # Seconds between the "still working" lines on stderr when it is not a terminal.
    progress_interval_seconds: int = field(default=30, metadata={
        "identity": "when-set", "json_schema": {"minimum": 5, "maximum": 3600}})
    max_run_usd: float = field(default=1.0, metadata={"json_schema": {"minimum": 0}})
    daily_budget_usd: float = field(default=5.0, metadata={"json_schema": {"minimum": 0}})
    monthly_budget_usd: float = field(default=100.0, metadata={"json_schema": {"minimum": 0}})
    input_usd_per_million: float = field(default=0.0, metadata={"json_schema": {"minimum": 0}})
    output_usd_per_million: float = field(default=0.0, metadata={"json_schema": {"minimum": 0}})
    recipes: dict = field(default_factory=dict)
    runner_image: str = ""
    # The limits of a recipe's container (docker or podman); approved local execution has none.
    runner_memory_mb: int = field(default=1024, metadata={
        "identity": "when-set", "json_schema": {"minimum": 64, "maximum": 65536}})
    runner_cpus: int = field(default=2, metadata={
        "identity": "when-set", "json_schema": {"minimum": 1, "maximum": 64}})
    runner_pids: int = field(default=128, metadata={
        "identity": "when-set", "json_schema": {"minimum": 16, "maximum": 4096}})
    runner_tmp_mb: int = field(default=256, metadata={
        "identity": "when-set", "json_schema": {"minimum": 16, "maximum": 16384}})
    # A local recipe's leading `python`: "" finds python, then python3, in an absolute PATH
    # entry; "finassist" is finassist's own interpreter; otherwise an absolute interpreter path.
    recipe_python: str = field(default="", metadata={"identity": "when-set", "json_schema": {"maxLength": 4096}})
    required_recipes: tuple[str, ...] = ()
    blocking_severities: tuple[str, ...] = ("critical", "high")
    readiness_max_age_seconds: int = field(default=86400, metadata={"json_schema": {"minimum": 1, "maximum": 2_000_000}})
    allow_local_readiness: bool = False
    # Knowledge packs given to the reviewer as reference data (the knowledge guide). Empty: every default.
    knowledge: dict = field(default_factory=dict, metadata={"identity": "when-set", "json_schema": KNOWLEDGE_SCHEMA})

    def validate(self) -> Config:
        import math
        import re

        check_min_version(self.min_version)
        for key in ("provider", "model", "endpoint", "api_key_env", "profile", "runner_image"):
            if not isinstance(getattr(self, key), str):
                raise AssistantError("invalid_config_string")
        if self.api_key_env and not re.fullmatch(r"[A-Z][A-Z0-9_]*", self.api_key_env):
            raise AssistantError("invalid_key_variable")
        if self.model and not valid_model(self.model):
            raise AssistantError("invalid_model_identifier")
        # A hidden character in a text of the configuration is its last refusal: whatever else is
        # wrong with the configuration is reported first, as it was before that screen existed.
        unseen = Waiting()
        for text in (self.model, self.endpoint):
            check_credentials(text)
            unseen.check(text)
        if self.runner_image:
            pinned_image(self.runner_image)
        if not isinstance(self.recipe_python, str) or "\0" in self.recipe_python or len(self.recipe_python) > 4096 or (
            self.recipe_python not in {"", "finassist"} and not Path(self.recipe_python).is_absolute()
        ):
            raise AssistantError("invalid_recipe_python")
        if type(self.schema_version) is not int or self.schema_version != 1 or self.provider not in PROVIDERS:
            raise AssistantError("unsupported_config")
        if (
            not isinstance(self.denied_parts, (list, tuple))
            or any(
                not isinstance(value, str)
                or not re.fullmatch(r"[a-z0-9_.-]{1,64}", value)
                or value in {".", ".."}
                for value in self.denied_parts
            )
            or len(self.denied_parts) > 128
            or len(set(self.denied_parts)) != len(self.denied_parts)
        ):
            raise AssistantError("invalid_denied_parts")
        if not {".git", ".finassist"} <= set(self.denied_parts):
            raise AssistantError("required_denied_parts_missing")
        if (
            not isinstance(self.text_suffixes, (list, tuple))
            or not self.text_suffixes
            or any(
                not isinstance(value, str) or not re.fullmatch(r"\.[a-z][a-z0-9]{0,15}", value)
                for value in self.text_suffixes
            )
            or len(self.text_suffixes) > 128
            or len(set(self.text_suffixes)) != len(self.text_suffixes)
        ):
            raise AssistantError("invalid_text_suffixes")
        if (
            not isinstance(self.github_host, str)
            or len(self.github_host) > 253
            or "." not in self.github_host
            or not all(
                re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                for label in self.github_host.split(".")
            )
        ):
            raise AssistantError("invalid_github_host")
        try:
            ipaddress.ip_address(self.github_host)
        except ValueError:
            pass
        else:
            raise AssistantError("invalid_github_host")
        if (
            not isinstance(self.profiles, dict)
            or not 1 <= len(self.profiles) <= 64
            or "general" not in self.profiles
        ):
            raise AssistantError("invalid_profiles")
        for name, checklist in self.profiles.items():
            if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", name):
                raise AssistantError("invalid_profile_name")
            if (
                not isinstance(checklist, list)
                or not 1 <= len(checklist) <= 64
                or any(
                    not isinstance(item, str) or not item.strip() or len(item) > 2000 for item in checklist
                )
            ):
                raise AssistantError("invalid_profile_checklist")
            for item in checklist:
                check_credentials(item)
                unseen.check(item)
        if (
            not isinstance(self.profile_files, (list, tuple))
            or len(self.profile_files) > 16
            or any(not isinstance(item, str) or not item or "\0" in item for item in self.profile_files)
        ):
            raise AssistantError("invalid_profile_files")
        if len(set(self.profile_files)) != len(self.profile_files):
            raise AssistantError("duplicate_or_invalid_profile_file")
        for filename in self.profile_files:
            if filename.startswith("~") or not filename.endswith(".json"):
                raise AssistantError("invalid_profile_files")
            self.check_path(filename, source_only=False)
        if self.profile_files and (
            not isinstance(self.profiles, LoadedProfiles) or not isinstance(self.profiles.inline, dict)
        ):
            raise AssistantError("profile_files_require_load_config")
        if self.profile not in self.profiles:
            raise AssistantError("unknown_profile")
        if self.auth_header not in {"Authorization", "api-key", "x-api-key"}:
            raise AssistantError("unsupported_auth_header")
        if self.thinking_level not in {"", "low", "medium", "high"} or (
                self.thinking_level and self.provider != "google"):
            raise AssistantError("invalid_thinking_level")
        if self.private_paths not in {"refuse", "skip-and-report"}:
            raise AssistantError("invalid_private_paths")
        if self.unreviewable_paths not in {"refuse", "skip-and-report"}:
            raise AssistantError("invalid_unreviewable_paths")
        if self.related_context not in {"none", "related"}:
            raise AssistantError("invalid_related_context")
        if type(self.related_max_bytes) is not int or not 1 <= self.related_max_bytes <= 400_000:
            raise AssistantError("invalid_limit", {"option": "related_max_bytes", "minimum": 1, "maximum": 400_000})
        for option, low, high in (("runner_memory_mb", 64, 65_536), ("runner_cpus", 1, 64),
                                  ("runner_pids", 16, 4096), ("runner_tmp_mb", 16, 16_384),
                                  ("stall_seconds", 0, 86_400), ("progress_interval_seconds", 5, 3600)):
            value = getattr(self, option)
            if type(value) is not int or not low <= value <= high:
                raise AssistantError("invalid_limit", {"option": option, "minimum": low, "maximum": high})
        for key in (
            "max_file_bytes",
            "max_packet_bytes",
            "max_output_tokens",
            "timeout_seconds",
        ):
            maximum = MAX_PACKET_BYTES if key == "max_packet_bytes" else 2_000_000
            if type(getattr(self, key)) is not int or not 0 < getattr(self, key) <= maximum:
                raise AssistantError("invalid_limit", {"option": key, "minimum": 1, "maximum": maximum})
        if (
            type(self.readiness_max_age_seconds) is not int
            or not 1 <= self.readiness_max_age_seconds <= 2_000_000
        ):
            raise AssistantError("invalid_evidence_age",
                                 {"option": "readiness_max_age_seconds", "minimum": 1, "maximum": 2_000_000})
        if any(
            type(getattr(self, key)) is not bool
            for key in ("allow_network", "allow_partial_review", "allow_local_readiness")
        ):
            raise AssistantError("invalid_network_permission")
        for key in (
            "max_run_usd",
            "daily_budget_usd",
            "monthly_budget_usd",
            "input_usd_per_million",
            "output_usd_per_million",
        ):
            value = getattr(self, key)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or value < 0
            ):
                raise AssistantError("invalid_cost_limit", {"option": key, "minimum": 0})
        for key in (
            "allow_paths",
            "generated_paths",
            "protected_paths",
            "protected_branches",
            "extra_sensitive_patterns",
            "allowed_hosts",
            "required_recipes",
            "blocking_severities",
            "forbidden_token_hashes",
            "placeholder_credential_paths",
            "control_character_paths",
        ):
            if not isinstance(getattr(self, key), (tuple, list)) or any(
                not isinstance(x, str) for x in getattr(self, key)
            ):
                raise AssistantError("invalid_list")
        if not isinstance(self.forbidden_token_file, str) or len(self.forbidden_token_file) > 4096:
            raise AssistantError("forbidden_token_file_invalid")
        hashes = self.forbidden_token_hashes
        if (len(hashes) > MAX_TOKENS or len(set(hashes)) != len(hashes)
                or any(re.fullmatch(r"[0-9a-f]{64}", value) is None for value in hashes)):
            raise AssistantError("forbidden_token_hashes_invalid")
        if type(self.forbidden_token_sources_experimental) is not bool:
            raise AssistantError("forbidden_token_sources_experimental")
        check_opted_in(self.forbidden_token_rules)  # any sources but an empty list, by that name first
        # Loaded, a declared layout is a SourceFormat: a configuration holds no mutable entry.
        source_entries(self.forbidden_token_sources)
        if any(not isinstance(item, (str, SourceFormat)) for item in self.forbidden_token_sources):
            raise AssistantError("forbidden_token_source_invalid")
        check_opt_in(self.forbidden_token_rules)
        if (self.forbidden_token_match not in MATCHES or type(self.forbidden_token_min_digits) is not int
                or not MIN_DIGITS <= self.forbidden_token_min_digits <= MAX_MIN_DIGITS):
            raise AssistantError("forbidden_token_match_invalid")
        if (type(self.forbidden_token_round_figures) is not str or self.forbidden_token_round_figures not in ROUND_OPTIONS
                or self.forbidden_token_round_figures == ROUND_LIST and not self.forbidden_token_sources):
            raise AssistantError("forbidden_token_round_figures_invalid")
        if len(self.generated_paths) > 128 or len(set(self.generated_paths)) != len(self.generated_paths):
            raise AssistantError("invalid_generated_paths")
        for prefix in self.generated_paths:
            # Spaces and a doubled slash match nothing.
            if any(character in prefix for character in "*?[]") or prefix != prefix.strip() or "//" in prefix:
                raise AssistantError("invalid_generated_paths")
            self.check_path(prefix.rstrip("/"), source_only=False)
        if not self._safe_path_list(self.placeholder_credential_paths):
            raise AssistantError("invalid_placeholder_credential_paths")
        if not self._safe_path_list(self.control_character_paths):
            raise AssistantError("invalid_control_character_paths")
        for prefix in self.allow_paths:
            self.check_path(prefix.rstrip("/"), source_only=False)
        for prefix in self.protected_paths:
            self.check_path(prefix.rstrip("/"), source_only=False)
        if not self.protected_branches or any(
            not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./*?-]*", branch) for branch in self.protected_branches
        ):
            raise AssistantError("invalid_protected_branches")
        try:
            for pattern in self.extra_sensitive_patterns:
                re.compile(pattern, re.IGNORECASE)
        except re.error as exc:
            raise AssistantError("invalid_content_pattern") from exc
        check_text(canonical(self.profiles).decode(), extra_patterns=self.extra_sensitive_patterns)
        if self.provider != "offline" and not self.model:
            raise AssistantError("model_required")
        if self.provider != "offline":
            try:
                parsed = urlsplit(self.resolved_endpoint)
                port = parsed.port
            except ValueError as exc:
                raise AssistantError("invalid_endpoint") from exc
            if not parsed.hostname or (port is not None and not 1 <= port <= 65535):
                raise AssistantError("invalid_endpoint")
            if parsed.username or parsed.password or parsed.query or parsed.fragment:
                raise AssistantError("unsafe_endpoint")
            local = parsed.hostname in {"127.0.0.1", "localhost", "::1"}
            if parsed.scheme != "https" and not (
                self.provider in {"ollama", "compatible"} and local and parsed.scheme == "http"
            ):
                raise AssistantError("https_required")
            default = urlsplit(DEFAULT_ENDPOINTS.get(self.provider, "")).hostname
            if parsed.hostname != default and parsed.hostname not in self.allowed_hosts:
                raise AssistantError("endpoint_host_not_approved")
        if not isinstance(self.recipes, dict):
            raise AssistantError("invalid_recipes")
        for name, argv in self.recipes.items():
            if (
                not isinstance(name, str)
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name)
                or not isinstance(argv, list)
                or not argv
                or any(not isinstance(a, str) or "\0" in a for a in argv)
            ):
                raise AssistantError("invalid_recipe")
        if len(set(self.required_recipes)) != len(self.required_recipes) or any(
            name not in self.recipes for name in self.required_recipes
        ):
            raise AssistantError("invalid_required_recipes")
        if any(
            value not in {"critical", "high", "medium", "low", "info"} for value in self.blocking_severities
        ):
            raise AssistantError("invalid_blocking_severities")
        knowledge = knowledge_settings(self.knowledge)
        for text in (*knowledge.paths, knowledge.repository_path or ""):
            check_credentials(text)
            unseen.check(text)
        unseen.release()
        return self

    @property
    def resolved_endpoint(self) -> str:
        return self.endpoint or DEFAULT_ENDPOINTS.get(self.provider, "")

    @property
    def key_name(self) -> str:
        return self.api_key_env or DEFAULT_KEYS.get(self.provider, "")

    @property
    def forbidden_token_rules(self) -> dict:
        """The figure-screen settings as a gate policy states them; empty when none is set."""
        rules = {}
        if self.forbidden_token_file:
            rules["forbidden_token_file"] = self.forbidden_token_file
        if self.forbidden_token_hashes:
            rules["forbidden_token_hashes"] = list(self.forbidden_token_hashes)
        sources = self.forbidden_token_sources
        if not isinstance(sources, (tuple, list)) or sources:  # any value but an empty list, stated as it is
            rules["forbidden_token_sources"] = ([asdict(item) if isinstance(item, SourceFormat) else item
                                                 for item in sources] if isinstance(sources, (tuple, list)) else sources)
            if self.forbidden_token_sources_experimental is True:
                rules[OPT_IN] = True
        if rules:  # How to match belongs to the list: a screen built with another rule is another screen.
            rules.update(forbidden_token_match=self.forbidden_token_match,
                         forbidden_token_min_digits=self.forbidden_token_min_digits)
        if self.forbidden_token_round_figures == ROUND_LIST:
            rules["forbidden_token_round_figures"] = ROUND_LIST
        return rules

    def allows(self, path: str) -> bool:
        return any(path.startswith(p) if p.endswith("/") else path == p for p in self.allow_paths)

    def _safe_path_list(self, entries: tuple[str, ...]) -> bool:
        """Whether a list of files is safe prefixes, paths and patterns, each once."""
        if len(entries) > MAX_PLACEHOLDER_PATHS or len(set(entries)) != len(entries):
            return False
        for entry in entries:
            # Only a star is a pattern character, and no path has an empty part, so "tests//" would match nothing.
            if any(character in entry for character in "?[]") or "//" in entry:
                return False
            if "*" in entry:
                if PLACEHOLDER_PATTERN.fullmatch(entry) is None or not placeholder_pattern_names_something(entry):
                    return False
                entry = PLACEHOLDER_STARS.sub("x", entry)  # a path the pattern fits, for the checks every entry gets
            try:
                self.check_path(entry.rstrip("/"), source_only=False)
            except AssistantError:
                return False
        return True

    def placeholder(self, path: str) -> bool:
        """True when the credential-named values in this file are placeholders by configuration."""
        return path_listed(path, self.placeholder_credential_paths)

    def controls(self, path: str) -> bool:
        """True when this file may hold the printed control characters by configuration."""
        return path_listed(path, self.control_character_paths)

    def generated(self, path: str) -> bool:
        return any(
            path.startswith(prefix) if prefix.endswith("/") else path == prefix
            for prefix in self.generated_paths
        )

    def check_path(self, path: str, **kwargs) -> str:
        return check_path(path, denied_parts=self.denied_parts, text_suffixes=self.text_suffixes, **kwargs)

    def file_byte_limit(self, path: str) -> int:
        return self.max_file_bytes

    def instructions(self) -> str:
        from .profiles import instructions

        self.validate()
        text = instructions(self.profile, self.profiles)
        if self.related_context == "related":
            text += ("\n- Snippets under `related` are unchanged code shown for reference only: review "
                     "the change, and cite only the changed files.")
        return text

    def protected(self, path: str) -> bool:
        return any(
            path == p.rstrip("/") or path.startswith(p.rstrip("/") + "/") for p in self.protected_paths
        )

    def protected_branch(self, branch: str) -> bool:
        return any(fnmatchcase(branch, pattern) for pattern in self.protected_branches)


def load_config(path: Path | None = None, *, content: bytes | None = None,
                _policy_fixture_settings: dict | None = None) -> Config:
    if path is None and content is None:
        return Config().validate()
    try:
        if path is not None:
            path = regular_path(path)
        if (len(content) if content is not None else path.stat().st_size) > 2_000_000:
            raise AssistantError("config_file_too_large")
        raw = decode_config(content if content is not None else path.read_bytes())
        if isinstance(raw, dict) and "$schema" in raw:
            schema_hint = raw.pop("$schema")
            if not isinstance(schema_hint, str) or len(schema_hint) > 2048:
                raise AssistantError("invalid_schema_hint")
            # Editor metadata only: never fetch or execute the referenced document.
        # Say which file it is when a policy is passed where a configuration belongs.
        if isinstance(raw, dict) and "model_review" in raw:
            raise AssistantError("config_is_gate_policy")
        if isinstance(raw, dict) and {"repository", "events", "base_branches"} <= set(raw):
            raise AssistantError("config_is_ci_policy")
        raw, _renamed = compatible_document(raw)
        unknown = set(raw) - {
            item.name for item in fields(Config) if not item.metadata.get("internal")
        }
        if unknown:
            raise unknown_option(sorted(unknown)[0])
        for key in (
            "allow_paths",
            "generated_paths",
            "protected_paths",
            "protected_branches",
            "extra_sensitive_patterns",
            "allowed_hosts",
            "required_recipes",
            "blocking_severities",
            "denied_parts",
            "text_suffixes",
            "profile_files",
            "forbidden_token_hashes",
            "forbidden_token_sources",
            "placeholder_credential_paths",
            "control_character_paths",
        ):
            if key in raw and isinstance(raw[key], list):
                raw[key] = tuple(raw[key])
        if isinstance(raw.get("forbidden_token_sources"), tuple):
            raw["forbidden_token_sources"] = tuple(map(source_format, raw["forbidden_token_sources"]))
        if _policy_fixture_settings is None:
            config = Config(**raw)
        else:
            # Only pinned policy loaders supply this private construction context.
            # These fields are not accepted from ordinary JSON configuration.
            from .policy_fixtures import PolicyFixtureConfig
            config = PolicyFixtureConfig(**raw, **_policy_fixture_settings)
        if path is None:
            if config.profile_files:
                raise AssistantError("profile_files_require_path")
            loaded = config.validate()
        else:
            loaded = _load_profile_files(config, path.parent)
        # Where relative knowledge.paths start: the configuration file's folder. Not part of any hash.
        object.__setattr__(loaded, "knowledge",
                           LoadedKnowledge(loaded.knowledge, directory=None if path is None else path.parent))
        return loaded
    except (ValueError, TypeError, OSError) as exc:
        raise AssistantError("invalid_config") from exc


def _unique_profile_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise AssistantError("duplicate_or_invalid_profile_file")
        result[key] = value
    return result


def _load_profile_files(config: Config, directory: Path) -> Config:
    if not config.profile_files:
        return config.validate()
    # Validate all policies and raw references before opening any referenced file.
    # The sentinel carries only inline definitions, never a machine-specific path.
    inline = deepcopy(dict(config.profiles))
    config = replace(config, profiles=LoadedProfiles(config.profiles, inline=inline))
    replace(config, profile="general").validate()
    profiles, loaded = deepcopy(config.profiles), set()
    for filename in config.profile_files:
        source = regular_path(directory / filename)
        if not source.is_file():
            raise AssistantError(
                "profile_file_not_regular" if source.exists() else "profile_file_unavailable"
            )
        try:
            if source.stat().st_size > 128_000:
                raise AssistantError("profile_file_too_large")
            definitions = json.loads(config_text(source.read_bytes()), object_pairs_hook=_unique_profile_object)
        except OSError as exc:
            raise AssistantError("profile_file_unavailable") from exc
        except ValueError as exc:
            raise AssistantError("profile_file_invalid") from exc
        if not isinstance(definitions, dict) or not definitions or loaded.intersection(definitions):
            raise AssistantError("duplicate_or_invalid_profile_file")
        loaded.update(definitions)
        profiles.update(definitions)
    return replace(config, profiles=LoadedProfiles(profiles, inline=inline)).validate()


def config_document(config: Config) -> dict:
    """Persistence form; resolved file checklists remain snapshot-only metadata."""
    config.validate()
    document = asdict(config)
    if config.profile_files:
        document["profiles"] = deepcopy(config.profiles.inline)
    return document


def config_identity(config: Config) -> dict:
    """The settings that identify a configuration in hashes and saved records.

    A setting marked `when-set` is left out while it has its default. So a release that adds
    such a setting does not change the hash of a configuration that does not use it, and
    records saved before the upgrade still count. A configuration that lists figure sources also
    carries the rule they are read by, which no setting can choose: records made under another
    rule go stale.
    """
    document = asdict(config)
    for item in fields(config):
        # Compared as serialized, so an empty list given in code counts as the empty default.
        default = item.default_factory() if item.default is MISSING else item.default
        if item.metadata.get("identity") == "when-set" and canonical(document[item.name]) == canonical(default):
            del document[item.name]
    if config.forbidden_token_sources:
        document["forbidden_token_source_rule"] = source_rule(config.forbidden_token_round_figures)
    return document


def config_hash(config: Config) -> str:
    return digest(canonical(config_identity(config)))


def save_config(path: Path, config: Config) -> None:
    config.validate()
    document = config_document(config)
    inline = config.profiles.inline if isinstance(config.profiles, LoadedProfiles) else None
    if config.profile_files:
        document["profiles"] = inline
        # Saving relative references into another directory cannot silently bind
        # to missing or different files. CLI init explicitly materializes a copy.
        reloaded = _load_profile_files(replace(config, profiles=inline), regular_path(path).parent)
        if reloaded.profiles != config.profiles:
            raise AssistantError("profile_files_changed_reload")
    write_private(path, canonical(document) + b"\n")
