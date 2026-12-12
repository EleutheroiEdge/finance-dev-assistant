"""Review reports carry schema_version; verify-gate reads earlier reports and refuses a version it does not know."""

import pytest

from finassist.config import Config
from finassist.document_contracts import validate_document_shape
from finassist.document_schemas import installed_document_schema
from finassist.errors import AssistantError
from finassist.ledger import Ledger
from finassist.readiness import verify_gate
from finassist.review import REVIEW_REPORT_VERSION, review_packet
from finassist.scope import build_packet
from finassist.security import canonical, digest
from test_readiness import gate_bundle  # noqa: F401  (a fixture)


def test_a_model_review_report_carries_its_schema_version(gate_bundle):  # noqa: F811
    review = gate_bundle[1]
    assert review["schema_version"] == REVIEW_REPORT_VERSION == 3
    validate_document_shape({**review}, "review-report", "review_schema_invalid")
    assert installed_document_schema("review-report")["$id"] == "urn:finledgerpoli:schema:review-report:3"


def test_an_offline_review_report_carries_its_schema_version(repository, tmp_path):
    repo, base, head = repository
    config = Config()
    report = review_packet(build_packet(repo, base, head, config), config, tmp_path / "audit.db")
    assert report["schema_version"] == REVIEW_REPORT_VERSION


def test_a_report_from_before_the_version_field_is_read_as_before(gate_bundle):  # noqa: F811
    packet, review, checks, config, head, state = gate_bundle
    earlier = {key: value for key, value in review.items() if key not in {"schema_version", "receipt"}}
    validate_document_shape({**earlier, "receipt": "0" * 64}, "review-report", "review_schema_invalid")
    with Ledger(state) as ledger:  # The event an earlier version recorded for the report as it wrote it.
        earlier["receipt"] = ledger.append({"event": "review_completed", "packet_hash": packet["packet_hash"],
                                            "report_hash": digest(canonical(earlier)), "profile": config.profile,
                                            "findings_by_severity": {name: 0 for name in
                                                                     ("critical", "high", "medium", "low", "info")}})
    assert verify_gate(packet, earlier, checks, config, head, state)["status"] == "eligible-for-human-review"


@pytest.mark.parametrize(("version", "found"), [(4, 4), (2, 2), ("3", None), (None, None), (3.0, None),
                                                (True, None)])
def test_a_report_with_a_version_this_one_does_not_know_is_refused(gate_bundle, version, found):  # noqa: F811
    packet, review, checks, config, head, state = gate_bundle
    with pytest.raises(AssistantError) as raised:
        verify_gate(packet, {**review, "schema_version": version}, checks, config, head, state)
    assert raised.value.code == "review_report_version_unsupported"
    assert raised.value.public_details == {"found": found, "supported": [3]}


def test_a_new_report_whose_version_was_removed_no_longer_matches_its_receipt(gate_bundle):  # noqa: F811
    packet, review, checks, config, head, state = gate_bundle
    stripped = {key: value for key, value in review.items() if key != "schema_version"}
    assert "review_receipt_missing_or_stale" in verify_gate(packet, stripped, checks, config, head, state)[
        "blocking_reasons"]
