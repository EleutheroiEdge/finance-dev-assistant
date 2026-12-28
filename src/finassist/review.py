"""Advisory reviews with validated source references and private budget receipts."""

from __future__ import annotations

from .platform_support import read_utf8

from decimal import Decimal
from dataclasses import dataclass
from importlib.resources import files
import json
from pathlib import Path
import re

import jsonschema

from .config import Config, config_hash
from .errors import AssistantError, network_not_approved, prices_required
from .document_contracts import validate_document_shape
from .forbidden_tokens import screen_review_output, token_file_audit
from .hidden_text import Waiting, render_controls
from .knowledge_review import knowledge_instructions, knowledge_trace
from .ledger import Ledger
from .liveness import watch
from .providers import UnbilledRefusal, Usage, invoke, reply_json, request_identity, request_shape
from .scope import WITHHELD_REASON, triage, verify_packet, review_omissions
from .security import canonical, check_context_document, check_credentials, check_output_document, digest


@dataclass(frozen=True)
class PolicyRequestApproval:
    """A computed policy decision, not a replacement for the policy evaluator."""

    policy_sha256: str
    request_sha256: str

    def validate(self, actual_request_hash: str) -> None:
        if any(not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None
               for value in (self.policy_sha256, self.request_sha256)):
            raise AssistantError("policy_request_approval_invalid")
        if self.request_sha256 != actual_request_hash:
            raise AssistantError("request_approval_mismatch")


ENVELOPE_ALLOWANCE = 16_384  # Input units reserved beyond the bytes sent, for the provider's own framing.


OFFLINE_STATUS = "offline-analysis"
PARTIAL_STATUS = "partial-review"
FINDINGS_STATUS = "findings"
NO_FINDINGS_STATUS = "no-findings-reported"


# Written in every review report. Reports from before 0.14.0 carry none and are read as before.
REVIEW_REPORT_VERSION = 3


def reserved_usd(input_units: int, output_tokens: int, price_in, price_out) -> Decimal:
    """What a request reserves: every input unit and every permitted output token, at its price."""
    return (Decimal(input_units) * Decimal(str(price_in)) + Decimal(output_tokens) * Decimal(str(price_out))) / 1_000_000


def spend_estimate(packet: dict, system: str, request_body: bytes, config: Config,
                   *, policy_bound: bool) -> tuple[int, Decimal]:
    """A conservative byte-based estimate plus envelope allowance is a planning
    reservation, not a provider-enforced billing cap or tokenizer guarantee."""
    from .knowledge_review import model_packet

    input_bound = len(canonical(model_packet(packet))) + len(system.encode()) + ENVELOPE_ALLOWANCE
    if policy_bound:
        input_bound = max(input_bound, len(request_body) + ENVELOPE_ALLOWANCE)
    return input_bound, reserved_usd(input_bound, config.max_output_tokens, config.input_usd_per_million,
                                     config.output_usd_per_million)


def review_schema() -> dict:
    return json.loads(read_utf8(files("finassist").joinpath("resources/review.schema.json")))


def validate_review(
    result: dict, packet: dict, *, extra_patterns: tuple[str, ...] = (), config: Config | None = None,
    waiting: Waiting | None = None
) -> None:
    verify_packet(packet, config)
    try:
        jsonschema.Draft202012Validator(review_schema()).validate(result)
    except jsonschema.ValidationError as exc:
        raise AssistantError("review_schema_invalid") from exc
    if result["head"] != packet["head"]:
        raise AssistantError("review_head_mismatch")
    source = {f["path"]: f for f in packet["files"]}
    if set(result["reviewed_paths"]) != set(source):
        raise AssistantError("review_coverage_mismatch")
    for finding in result["findings"]:
        if finding["path"] not in source:
            raise AssistantError("finding_outside_scope")
        current = source[finding["path"]]
        if finding["line"] > max(
            1, *(len((current[side] or "").splitlines()) for side in ("before", "after"))
        ):
            raise AssistantError("finding_line_invalid")
        if not any(e["path"] == finding["path"] for e in finding["evidence"]):
            raise AssistantError("finding_evidence_invalid")
        if not any(
            e["path"] == finding["path"]
            and current[e["side"]] is not None
            and finding["line"] <= max(1, len(current[e["side"]].splitlines()))
            for e in finding["evidence"]
        ):
            raise AssistantError("finding_line_invalid")
        for evidence in finding["evidence"]:
            file = source.get(evidence["path"])
            if (
                file is None
                or file[evidence["side"] + "_hash"] != evidence["sha256"]
                or file[evidence["side"]] is None
                or evidence["line"] > max(1, len(file[evidence["side"]].splitlines()))
            ):
                raise AssistantError("finding_evidence_invalid")
    check_output_document(result, packet["files"], extra_patterns=extra_patterns, waiting=waiting,
                          placeholders=config.placeholder_credential_paths if config else ())


def call_model(
    packet: dict,
    config: Config,
    ledger_path: Path,
    schema: dict,
    system: str,
    *,
    network_approved: bool,
    approved_packet_hash: str | None,
    transport=None,
    policy_approval: PolicyRequestApproval | None = None,
    token_guard=None,
    repo: Path | None = None,
    on_usage=None,
    on_ready=None,
):
    """Reserve, send and settle one model call. `on_usage(reservation, usage)` hears the usage that settled the
    reservation as soon as it settles, also when the answer is refused afterwards.

    After preflight passes and before the request, on_ready() lets the caller create its state directory
    and command record. A preflight refusal never calls it.
    """
    waiting = Waiting()  # Hidden characters are refused after every other check, and before any spend is reserved.
    verify_packet(packet, config, waiting=waiting)
    config.validate()
    if "knowledge" in packet:
        from .knowledge_review import require_knowledge_sources

        # What is sent is what the packs hold, at the layers and revision the packet records.
        require_knowledge_sources(packet["knowledge"], config, repo=repo, base=packet["base"])
    listed = config.forbidden_token_rules
    if listed and (token_guard is None
                   or any(token_guard.rules.get(name) != value for name, value in listed.items())):
        # A configuration that lists figures sends nothing without the screen built from that list.
        raise AssistantError("forbidden_token_guard_required")
    check_context_document(packet, extra_patterns=config.extra_sensitive_patterns, waiting=waiting,
                           placeholders=config.placeholder_credential_paths, controls=config.control_character_paths)
    if approved_packet_hash != packet["packet_hash"]:
        raise AssistantError("packet_approval_required")
    if not config.allow_network or not network_approved:
        raise network_not_approved(config.allow_network, network_approved)
    if config.profile != packet["profile"]:
        raise AssistantError("profile_mismatch")
    if len(canonical({k: v for k, v in packet.items() if k != "packet_hash"})) > config.max_packet_bytes:
        raise AssistantError("packet_limit_exceeded")
    for file in packet["files"]:
        if not config.allows(file["path"]):
            raise AssistantError("scope_not_approved")
        for side in ("before", "after"):
            if file[side] is not None:
                size, limit = len(file[side].encode()), config.file_byte_limit(file["path"])
                if size > limit:
                    raise AssistantError("file_limit_exceeded", {"limit": limit, "bytes": size})
                check_credentials(file[side], extra_patterns=config.extra_sensitive_patterns, source_path=file["path"],
                                  placeholders=config.placeholder_credential_paths)
    if not packet["changed_paths"] and packet.get("withheld"):
        raise AssistantError("review_scope_entirely_withheld")
    if not packet["changed_paths"]:
        raise AssistantError("empty_review_scope")
    # skip-and-report already chose to review without its validated, count-only withheld
    # record; any other omission still needs allow_partial_review.
    omissions = review_omissions(packet)
    if config.private_paths == "skip-and-report" and packet.get("withheld"):
        omissions = [row for row in omissions if not (row["path"] is None and row["reason"] == WITHHELD_REASON)]
    if config.unreviewable_paths == "skip-and-report":
        # The same choice for files that cannot be reviewed: the packet names each one left out.
        omissions = [row for row in omissions if row["path"] is None]
    if omissions and not config.allow_partial_review:
        raise AssistantError("scope_incomplete")
    if not packet["files"]:
        raise AssistantError("empty_model_context")
    if token_guard is not None:
        token_guard.recheck(packet, system)
    shape = request_shape(config, system, packet, schema)  # credential/config preflight, no IO
    request_hash, request_body = request_identity(*shape)
    if policy_approval is not None:
        policy_approval.validate(request_hash)
    paid = config.provider != "ollama"
    if paid and (config.input_usd_per_million <= 0 or config.output_usd_per_million <= 0):
        raise prices_required({"input_usd_per_million": config.input_usd_per_million,
                               "output_usd_per_million": config.output_usd_per_million})
    if not config.allow_network or not network_approved:
        raise network_not_approved(config.allow_network, network_approved)
    # The instructions come from a profile or a policy. A model may not be told what a person cannot
    # read, nor sent it: this is the last check before the request's cost is worked out.
    waiting.check(system)
    waiting.release()
    input_bound, estimate = spend_estimate(packet, system, request_body, config,
                                           policy_bound=policy_approval is not None)
    price_in, price_out = (
        Decimal(str(config.input_usd_per_million)),
        Decimal(str(config.output_usd_per_million)),
    )
    if token_guard is not None:
        token_guard.recheck(packet, system)
    if on_ready is not None:
        on_ready()  # Only now may a gate create its command record and state directory.
    with Ledger(ledger_path) as ledger:
        ledger.verify()
        if token_guard is not None:
            token_guard.recheck(packet, system)
            audit = token_file_audit(token_guard.snapshot)
            if audit is not None:
                ledger.append(audit)
        reservation = ledger.reserve(
            estimate,
            Decimal(str(config.daily_budget_usd)),
            Decimal(str(config.max_run_usd)),
            Decimal(str(config.monthly_budget_usd)),
            require_reconciled=policy_approval is not None,
        )
        if policy_approval is not None:
            ledger.append({
                "event": "request_approved", "approved_by": "policy",
                "policy_sha256": policy_approval.policy_sha256,
                "request_sha256": policy_approval.request_sha256,
                "reservation": reservation,
            })
        ledger.append(
            {
                "event": "review_requested",
                "body_sha256": digest(request_body),
                "reservation": reservation,
                "packet_hash": packet["packet_hash"],
                "provider": config.provider,
                "model": config.model,
                "profile": config.profile,
                "config_hash": config_hash(config),
                **({"knowledge": knowledge_trace(packet)} if "knowledge" in packet else {}),
            }
        )
        out_of_bounds = False

        def settle(amount: Decimal) -> None:
            try:
                ledger.settle(reservation, amount)
            except AssistantError:
                raise
            except Exception:
                raise AssistantError("usage_settlement_failed", {"reservation": reservation}) from None

        def account(usage: Usage) -> None:
            """Record and settle the usage the reply reports, before its answer is judged: a refused answer was
            billed too. Usage above the estimate stays reserved; it is refused once the answer has been read."""
            nonlocal out_of_bounds
            ledger.append(
                {
                    "event": "model_usage",
                    "reservation": reservation,
                    "input_tokens": usage.input_tokens,
                    "output_tokens": usage.output_tokens,
                    **({} if usage.thinking_tokens is None else {"thinking_tokens": usage.thinking_tokens}),
                }
            )
            if price_in == price_out == 0 and (
                policy_approval is None or (usage.input_tokens is not None and usage.output_tokens is not None)
            ):
                settle(Decimal(0))
            elif usage.input_tokens is not None and usage.output_tokens is not None:
                # Thinking tokens are inside output_tokens and paid at the output price.
                actual = (
                    Decimal(usage.input_tokens) * price_in + Decimal(usage.output_tokens) * price_out
                ) / 1_000_000
                if usage.input_tokens > input_bound or actual > Decimal(str(config.max_run_usd)):
                    ledger.append({"event": "provider_usage_out_of_bounds", "reservation": reservation})
                    out_of_bounds = True
                    return
                settle(actual)
            else:
                return
            progress.billing = "settled"
            if on_usage is not None:
                on_usage(reservation, usage)

        # The status file and the progress events cover the call and its settlement; billing stays unknown in
        # them unless the reservation settles.
        with watch(ledger_path.parent, config, audit=ledger.append, reservation=reservation) as progress:
            try:
                result = invoke(config, system, packet, schema, network_approved=True, transport=transport,
                                approved_request_hash=request_hash,
                                progress=progress, on_usage=account)
            except UnbilledRefusal:
                settle(Decimal(0))
                progress.billing = "settled"
                raise
            if out_of_bounds:
                raise AssistantError("provider_usage_exceeds_limit")
        return result, reservation


def _contains_key(value, key: str) -> bool:
    """Inspect decoded strings, so JSON escaping cannot hide a literal key."""
    if isinstance(value, str):
        return key in value
    if isinstance(value, dict):
        return any(_contains_key(name, key) or _contains_key(item, key) for name, item in value.items())
    if isinstance(value, list):
        return any(_contains_key(item, key) for item in value)
    return False


def checked_reply(text: str, packet: dict, config: Config, token_guard, *, key: str = "",
                  extra_patterns: tuple[str, ...] = ()) -> dict:
    """Apply the common reply checks, preserving each route's extra screens."""
    if key and key in text:
        raise AssistantError("gate_provider_echoed_key")
    try:
        data = reply_json(text)
    except ValueError as exc:
        raise AssistantError("review_json_invalid") from exc
    if key and _contains_key(data, key):
        raise AssistantError("gate_provider_echoed_key")
    if config.control_character_paths:  # A quote of a listed file shows its controls as it was sent them.
        data = render_controls(data)
        if key and _contains_key(data, key):  # The escapes it writes can complete the key.
            raise AssistantError("gate_provider_echoed_key")
    unseen = Waiting()  # A hidden character in a reply is refused after its other checks.
    validate_review(data, packet, extra_patterns=extra_patterns, config=config, waiting=unseen)
    if token_guard is not None:
        screen_review_output(data, token_guard.snapshot)
    unseen.release()
    return data


def review_packet(
    packet: dict,
    config: Config,
    ledger_path: Path,
    *,
    network_approved: bool = False,
    approved_packet_hash: str | None = None,
    transport=None,
    token_guard=None,
    repo: Path | None = None,
) -> dict:
    waiting = Waiting()
    verify_packet(packet, config, waiting=waiting)
    config.validate()
    check_context_document(packet, extra_patterns=config.extra_sensitive_patterns, waiting=waiting,
                           placeholders=config.placeholder_credential_paths, controls=config.control_character_paths)
    triaged = triage(packet, config)
    knowledge = {"knowledge": knowledge_trace(packet)} if "knowledge" in packet else {}  # which knowledge, and why
    if not packet["changed_paths"] and packet.get("withheld"):
        raise AssistantError("review_scope_entirely_withheld")
    if not packet["changed_paths"]:
        raise AssistantError("empty_review_scope")
    if config.provider == "offline":
        waiting.release()  # With a provider, the function that calls it releases its own list, last.
        report = {
            "schema_version": REVIEW_REPORT_VERSION,
            "status": OFFLINE_STATUS,
            "packet_hash": packet["packet_hash"],
            "head": packet["head"],
            "provider": "offline",
            "triage": triaged,
            "findings": [],
            **({"withheld": packet["withheld"]} if "withheld" in packet else {}),
            **knowledge,
            "qualification": "No model review or test execution performed.",
            "merge_authority": False,
        }
        validate_document_shape(report, "review-report", "review_schema_invalid")
        return report
    result, reservation = call_model(
        packet,
        config,
        ledger_path,
        review_schema(),
        knowledge_instructions(config.instructions(), packet),
        network_approved=network_approved,
        approved_packet_hash=approved_packet_hash,
        transport=transport,
        token_guard=token_guard,
        repo=repo,
    )
    try:
        data = checked_reply(result.text, packet, config, token_guard, extra_patterns=config.extra_sensitive_patterns)
    except AssistantError as exc:
        exc.public_details["reservation"] = reservation
        raise
    report = {
        "schema_version": REVIEW_REPORT_VERSION,
        "status": PARTIAL_STATUS
        if review_omissions(packet)
        else (FINDINGS_STATUS if data["findings"] else NO_FINDINGS_STATUS),
        "packet_hash": packet["packet_hash"],
        "head": packet["head"],
        "base": packet["base"],
        "provider": config.provider,
        "model": config.model,
        "config_hash": config_hash(config),
        "review": data,
        "triage": triaged,
        "reservation": reservation,
        "merge_authority": False,
        "omitted": packet["omitted"],
        **({"withheld": packet["withheld"]} if "withheld" in packet else {}),
        **knowledge,
        "qualification": "Source-bound advisory findings. Reproductions have not been executed.",
    }
    # The receipt hash is added by the ledger only after the report shape passes.
    validate_document_shape({**report, "receipt": "0" * 64}, "review-report", "review_schema_invalid")
    with Ledger(ledger_path) as ledger:
        report["receipt"] = ledger.append(
            {
                "event": "review_completed",
                "packet_hash": packet["packet_hash"],
                "report_hash": digest(canonical(report)),
                "profile": config.profile,
                "findings_by_severity": {
                    severity: sum(f["severity"] == severity for f in data["findings"])
                    for severity in ("critical", "high", "medium", "low", "info")
                },
            }
        )
    return report
