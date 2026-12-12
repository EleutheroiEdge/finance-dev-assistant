"""Read-only evidence eligibility. This never grants merge or deployment authority."""

from datetime import datetime, timezone
from pathlib import Path

from .config import Config, config_hash
from .errors import AssistantError
from .ledger import CURRENT_RUN, Ledger
from .review import REVIEW_REPORT_VERSION, validate_review
from .scope import verify_packet, review_omissions
from .security import canonical, digest
from .workflow_state import abandoned_workflows, unfinished_workflows


def verify_gate(
    packet: dict, review: dict, checks: list[dict], config: Config, head: str, state: Path,
    *, additional_recipes: tuple[str, ...] = (), repo: Path | None = None,
) -> dict:
    config.validate()
    verify_packet(packet, config)
    if not isinstance(additional_recipes, tuple) or any(
        not isinstance(name, str) or name not in config.recipes for name in additional_recipes
    ):
        raise AssistantError("readiness_additional_recipe_invalid")
    # Workflow obligations can expand the configured gate, never weaken it.
    # Keep the original config hash: its existing receipts must remain valid.
    required_recipes = tuple(dict.fromkeys((*config.required_recipes, *additional_recipes)))
    if not isinstance(review, dict) or any(
        not isinstance(value, dict)
        or not isinstance(value.get("receipt"), dict)
        or not isinstance(value.get("snapshot"), dict)
        for value in checks
    ):
        raise AssistantError("readiness_evidence_invalid")
    version = review.get("schema_version", REVIEW_REPORT_VERSION)  # None at all: a report from an earlier version.
    if type(version) is not int or version != REVIEW_REPORT_VERSION:  # Exact: 3.0 and true are not 3.
        # A report from a newer version may mean something this one cannot check.
        raise AssistantError("review_report_version_unsupported",
                             {"found": version if type(version) is int else None,
                              "supported": [REVIEW_REPORT_VERSION]})
    blockers = set()
    current = config_hash(config)
    if packet["schema_version"] < 2:
        blockers.add("packet_mode_evidence_missing")
    if packet["head"] != head or review.get("head") != head:
        blockers.add("revision_mismatch")
    if review.get("base") != packet["base"]:
        blockers.add("base_revision_mismatch")
    if review_omissions(packet) or review_omissions({"omitted": review.get("omitted", [])}):
        blockers.add("coverage_incomplete")
    if (
        packet["profile"] != config.profile
        or review.get("provider") != config.provider
        or review.get("model") != config.model
    ):
        blockers.add("review_policy_changed")
    if review.get("config_hash") != current:
        blockers.add("review_configuration_changed")
    if review.get("provider") in {None, "offline"}:
        blockers.add("model_review_absent")
    else:
        try:
            validate_review(
                review.get("review"), packet, extra_patterns=config.extra_sensitive_patterns, config=config
            )
        except AssistantError as exc:
            blockers.add(exc.code)
        else:
            if any(f["severity"] in config.blocking_severities for f in review["review"]["findings"]):
                blockers.add("blocking_findings")
    if review.get("packet_hash") != packet["packet_hash"]:
        blockers.add("review_packet_mismatch")
    if not required_recipes:
        blockers.add("required_recipes_unconfigured")
    if not state.is_file():
        raise AssistantError("audit_evidence_missing")
    with Ledger(state) as ledger, ledger.transaction():
        ledger.verify()
        if ledger.open_reservations():
            blockers.add("unreconciled_spend")
        if any(run["run_id"] != CURRENT_RUN.get() for run in ledger.incomplete_runs()):
            blockers.add("unfinished_operation")
        reconciled = ledger.reconciled_runs()
        # Iterate all records without confusing a bounded export page with full
        # history. No source, arguments or test logs are returned by this query.
        rows = ledger.db.execute("SELECT payload,hash FROM events ORDER BY seq").fetchall()
    import json

    events = [(json.loads(payload), value) for payload, value in rows]
    indexed = [(index, payload) for index, (payload, _hash) in enumerate(events, start=1)]
    if unfinished_workflows(indexed):
        blockers.add("unfinished_workflow")
    # An abandoned run's files couldn't be verified, so none of its check results count.
    abandoned = {run["workflow_run_id"]: run["abandoned_at"] for run in abandoned_workflows(indexed)}
    now = datetime.now(timezone.utc)

    def fresh(payload: dict) -> bool:
        try:
            instants = [datetime.fromisoformat(payload["recorded_at"])]
            if "evidence_recorded_at" in payload:
                instants.append(datetime.fromisoformat(payload["evidence_recorded_at"]))
            return all(
                instant.tzinfo is not None
                and 0 <= (now - instant).total_seconds() <= config.readiness_max_age_seconds
                for instant in instants
            )
        except (KeyError, TypeError, ValueError):
            return False

    report_hash = digest(canonical({key: value for key, value in review.items() if key != "receipt"}))
    if not any(
        p.get("event") == "review_completed"
        and p.get("report_hash") == report_hash
        and value == review.get("receipt")
        and p.get("packet_hash") == packet["packet_hash"]
        and fresh(p)
        for p, value in events
    ):
        blockers.add("review_receipt_missing_or_stale")
    seen = set()
    for document in checks:
        receipt, snapshot = document.get("receipt", {}), document.get("snapshot", {})
        name = receipt.get("recipe")
        if name not in required_recipes:
            continue
        if name in seen:
            blockers.add("duplicate_recipe_evidence")
        seen.add(name)
        if receipt.get("head") != head or snapshot.get("head") != head:
            blockers.add("check_revision_mismatch")
        if receipt.get("snapshot_hash") != digest(canonical(snapshot)):
            blockers.add("snapshot_integrity_failed")
        if receipt.get("config_hash") != current:
            blockers.add("check_configuration_changed")
        entries = snapshot.get("files")
        if not isinstance(entries, list) or any(
            not isinstance(item, dict) or not isinstance(item.get("path"), str) for item in entries
        ):
            blockers.add("snapshot_scope_mismatch")
        else:
            files = {item["path"]: item for item in entries}
            if len(files) != len(entries) or any(not config.allows(path) for path in files):
                blockers.add("snapshot_scope_mismatch")
            for file in packet["files"]:
                if file["after"] is None:
                    if file["path"] in files:
                        blockers.add("snapshot_scope_mismatch")
                elif files.get(file["path"], {}).get("sha256") != file["after_hash"] or files.get(
                    file["path"], {}
                ).get("mode") != file.get("after_mode"):
                    blockers.add("snapshot_scope_mismatch")
        if receipt.get("argv_hash") != digest(canonical(config.recipes[name])):
            blockers.add("recipe_changed")
        if receipt.get("passed") is not True or receipt.get("cleanup_verified") is not True:
            blockers.add("check_failed_or_cleanup_unknown")
        if not config.allow_local_readiness and (
            not receipt.get("runner_image") or "container" not in receipt.get("isolation", "")
        ):
            blockers.add("isolated_check_required")
        if receipt.get("runner_image") and receipt["runner_image"] != config.runner_image:
            blockers.add("runner_image_changed")
        receipt_hash = digest(canonical(receipt))
        if not any(
            p.get("event") == "check_completed"
            and p.get("head") == head
            and p.get("receipt_hash") == receipt_hash
            and p.get("config_hash") == current
            and fresh(p)
            and p.get("workflow_run_id") not in abandoned
            for p, _ in events
        ):
            blockers.add("check_receipt_missing_or_stale")
    if seen != set(required_recipes):
        blockers.add("required_recipe_evidence_missing")
    # Recent recoveries stay visible without blocking: someone set an unknown outcome aside.
    closed = sum(fresh({"recorded_at": run["reconciled_at"]}) for run in reconciled)
    dropped = sum(fresh({"recorded_at": instant}) for instant in abandoned.values())
    warnings = [{"code": "reconciled_operation", "closed_runs": closed, "abandoned_workflows": dropped}]
    from .knowledge_review import knowledge_drift

    drift = knowledge_drift(packet, config, repo)  # information only: packs may change after a review
    return {
        **({"warnings": warnings} if closed or dropped else {}),
        **({"knowledge_sources": drift} if drift is not None else {}),
        "status": "blocked" if blockers else "eligible-for-human-review",
        "head": head,
        "blocking_reasons": sorted(blockers),
        "required_recipes": list(required_recipes),
        "policy_hash": current,
        "merge_authority": False,
        "deployment_authority": False,
        "qualification": "Local source-bound evidence only. Verify current GitHub protections, approvals, target environment and release/rollback plan separately.",
    }
