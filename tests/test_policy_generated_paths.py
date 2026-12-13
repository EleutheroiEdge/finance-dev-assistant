"""generated_paths in a gate policy: a changed generated file is left out unread, named in the packet, counted in
the report, and does not make coverage incomplete. Privacy, deny_paths and the rule-file guards come first.

Every repository, file and value here is synthetic.
"""

from dataclasses import replace
import json

import pytest

from conftest import command
from test_history_evaluation import execute, model_suite
from test_model_gate import change_policy, run
from test_model_policy import model_policy
from test_providers_review import envelope, response
from test_unreviewable_paths import _blob_reads, _commit
from finassist.config import Config
from finassist.document_schemas import document_schema
from finassist.errors import AssistantError
from finassist.github_actions import summary_markdown
from finassist.model_gate import prepare_model_source, validate_model_report
from finassist.model_policy import load_model_policy, policy_config_fields
from finassist.onboarding import policy_preflight
from finassist.scope import WITHHELD_CODES, verify_packet
from finassist.security import canonical, digest

pytest_plugins = ("test_model_gate", "test_model_policy")

MAP = "src/generated/repository-map.md"  # inside allow_paths, and over the policy's 48,000-byte file limit
PLAN = "build/plan.md"  # outside allow_paths
GENERATED = {MAP: b"# Synthetic map GENERATED-MARKER\n" + b"- synthetic entry\n" * 4_000,
             PLAN: b"# Synthetic plan GENERATED-MARKER\n"}
LISTED = [MAP, "build/"]


def _gate(case, files, **policy):
    change_policy(case, **policy)
    case["head"] = _commit(case["repo"], files, "Synthetic gate candidate")


def _only(case, files, **policy):
    """A head whose only change from the policy's base is `files`."""
    change_policy(case, **policy)
    command(case["repo"], "switch", "-q", "-c", "synthetic-only", case["base"])
    case["head"] = _commit(case["repo"], files, "Synthetic generated change")


def _sent(call) -> dict:
    return json.loads(json.loads(call.content)["input"])


def _policy(case):
    return load_model_policy(case["repo"], case["base"], "gate-policy.json", case["pin"])


# The policy ----------------------------------------------------------------------------------


def test_absent_means_none_and_a_list_reaches_the_policy_configuration(gate_case):
    assert _policy(gate_case).config.generated_paths == ()
    change_policy(gate_case, generated_paths=LISTED)
    assert _policy(gate_case).config.generated_paths == tuple(LISTED)
    model = {**model_policy()["model_review"], "generated_paths": LISTED}
    assert policy_config_fields(model, None)["generated_paths"] == LISTED
    del model["generated_paths"]
    assert policy_config_fields(model, None)["generated_paths"] == []
    assert document_schema("gate-policy")["properties"]["model_review"]["properties"]["generated_paths"][
        "maxItems"] == 128


@pytest.mark.parametrize("value", [["build/", "build/"], ["g%d/" % number for number in range(129)], "build/",
                                   [1], [""], [["build/"]]])
def test_the_schema_refuses_a_value_that_is_not_a_short_unique_list_of_names(gate_case, value):
    change_policy(gate_case, generated_paths=value)
    with pytest.raises(AssistantError, match="^gate_policy_invalid$"):
        _policy(gate_case)


@pytest.mark.parametrize("entry", ["build/*", "build/[ab].md", "../build/", "/build/", "build\\plan.md", ".git/",
                                   ".env.generated", "config/credentials/", "build//plan.md", "build//",
                                   "build//sub/",
                                   " build/", "build/ ", "build/plan.md\t"])  # surrounding whitespace matches nothing
def test_each_entry_meets_the_configuration_rule_with_the_configuration_error(gate_case, entry):
    with pytest.raises(AssistantError) as configured:  # The configuration's own check is the judge.
        replace(Config(), generated_paths=(entry,)).validate()
    change_policy(gate_case, generated_paths=[entry])
    with pytest.raises(AssistantError) as policy:
        _policy(gate_case)
    assert policy.value.code == configured.value.code
    assert configured.value.code in {"invalid_generated_paths", "unsafe_path", "private_path"}


# The gate --------------------------------------------------------------------------------------


def test_without_the_setting_the_same_range_is_refused_as_before(gate_case):
    _gate(gate_case, GENERATED)
    report, calls = run(gate_case)
    assert report["verdict"] == "BLOCKED" and not calls
    assert "generated_excluded" not in report and "coverage" not in report


def test_a_generated_file_is_left_out_unread_and_counted_and_coverage_stays_complete(gate_case, monkeypatch):
    _gate(gate_case, GENERATED, generated_paths=LISTED)
    read = _blob_reads(monkeypatch, gate_case["repo"], gate_case["head"], GENERATED)
    report, calls = run(gate_case)
    assert report["verdict"] == "PASS", report["reasons"]
    assert report["generated_excluded"] == {"count": 2, "paths": [  # by name and size at head, for a person to check
        {"path": PLAN, "bytes": len(GENERATED[PLAN])}, {"path": MAP, "bytes": len(GENERATED[MAP])}]}
    assert "coverage" not in report
    assert not read and len(calls) == 1
    body = calls[0].content.decode()
    assert "GENERATED-MARKER" not in body and "synthetic entry" not in body
    packet = _sent(calls[0])
    assert [item["path"] for item in packet["files"]] == ["src/cash.py"]
    assert packet["generated_paths"] == LISTED
    assert sorted(packet["omitted"], key=lambda row: row["path"]) == [
        {"path": PLAN, "reason": "generated_artifact_excluded"}, {"path": MAP, "reason": "generated_artifact_excluded"}]
    validate_model_report(report)
    policy = _policy(gate_case)
    verify_packet(prepare_model_source(gate_case["repo"], gate_case["base"], gate_case["head"], policy), policy.config)
    summary = summary_markdown(report)
    assert "Coverage: **incomplete**" not in summary and "do not make coverage incomplete" not in summary
    assert "Not read: 2 changed file(s) under the policy's `generated_paths`" in summary
    assert f"- `{PLAN}` ({len(GENERATED[PLAN])} bytes)" in summary and f"- `{MAP}` (" in summary


def test_another_omission_still_makes_coverage_incomplete(gate_case):
    _gate(gate_case, {**GENERATED, "src/events.jsonl": b'{"synthetic": 1}\n'}, generated_paths=LISTED,
          unreviewable_paths="skip-and-report")
    report, calls = run(gate_case)
    assert report["verdict"] == "PASS", report["reasons"]
    assert report["coverage"] == {"complete": False, "withheld": 1} and report["generated_excluded"]["count"] == 2
    assert {row["path"]: row["reason"] for row in _sent(calls[0])["omitted"]} == {
        MAP: "generated_artifact_excluded", PLAN: "generated_artifact_excluded", "src/events.jsonl": "unsupported_file_type"}


def test_a_withheld_private_file_still_makes_coverage_incomplete(gate_case):
    _gate(gate_case, {**GENERATED, "src/data/notes.md": b"Synthetic note\n"}, generated_paths=LISTED,
          private_paths="skip-and-report")
    report, _calls = run(gate_case)
    assert report["verdict"] == "PASS", report["reasons"]
    assert report["coverage"] == {"complete": False, "withheld": 1} and report["generated_excluded"]["count"] == 2
    # Only generated rows are listed: a withheld private name never appears in the report or its summary.
    assert "notes.md" not in canonical(report).decode() and "notes.md" not in summary_markdown(report)


@pytest.mark.parametrize("policy", [{}, {"out_of_scope_ranges": "not-applicable", "unreviewable_paths": "skip-and-report"}])
def test_a_range_of_generated_files_only_is_never_a_review_or_a_pass(gate_case, policy):
    _only(gate_case, GENERATED, generated_paths=LISTED, **policy)
    report, calls = run(gate_case)
    assert report["mode"] == "model-review" and report["verdict"] == "BLOCKED" and not calls
    assert report["reasons"] == ["empty_model_context"] and "generated_excluded" not in report


def test_generated_and_out_of_scope_files_together_are_not_out_of_scope(gate_case):
    _only(gate_case, {PLAN: GENERATED[PLAN], "tools/build.py": b"print('synthetic')\n"}, generated_paths=LISTED,
          out_of_scope_ranges="not-applicable", unreviewable_paths="skip-and-report")
    report, calls = run(gate_case)
    assert report["verdict"] == "BLOCKED" and report["reasons"] == ["empty_model_context"] and not calls


# What comes first ------------------------------------------------------------------------------


@pytest.mark.parametrize("files, policy, code", [
    # An explicit deny entry refuses whatever else applies.
    ({PLAN: GENERATED[PLAN]}, {"deny_paths": ["build/"]}, "gate_denied_path"),
    ({PLAN: GENERATED[PLAN]}, {"deny_paths": [PLAN]}, "gate_denied_path"),
    # A private name or format is private first: refused by default, never left out as generated.
    ({"build/data/notes.md": b"Synthetic note\n"}, {}, "private_path"),
    ({"build/prices.csv": b"name,value\nSynthetic,1\n"}, {}, "private_or_binary_path"),
    ({"build/.env.local": b"SYNTHETIC=1\n"}, {}, "private_path"),
    # The rule files stay guarded even when listed.
    ({"build/.gitignore": b"!*.log\n"}, {}, "gate_ignore_change_requires_review"),
])
def test_what_refuses_whatever_the_setting(gate_case, files, policy, code):
    _gate(gate_case, files, generated_paths=LISTED, **policy)
    report, calls = run(gate_case)
    assert report["verdict"] == "BLOCKED" and not calls and "generated_excluded" not in report
    assert report["reasons"] == [code] or (code in WITHHELD_CODES and report["reasons"][0] in WITHHELD_CODES)


def test_a_listed_policy_file_is_still_a_policy_change(gate_case):
    change_policy(gate_case, generated_paths=["gate-policy.json", *LISTED])
    gate_case["head"] = _commit(gate_case["repo"], {"gate-policy.json": canonical({"schema_version": 2})},
                                "Synthetic policy edit")
    report, calls = run(gate_case)
    assert report["reasons"] == ["gate_policy_change_requires_review"] and not calls


def test_a_private_file_under_a_generated_prefix_is_withheld_not_left_out(gate_case):
    _gate(gate_case, {"build/data/notes.md": b"Synthetic note\n"}, generated_paths=LISTED,
          private_paths="skip-and-report")
    report, calls = run(gate_case)
    assert report["verdict"] == "PASS", report["reasons"]
    assert report["coverage"] == {"complete": False, "withheld": 1} and "generated_excluded" not in report
    assert "notes.md" not in calls[0].content.decode()


@pytest.mark.parametrize("path", ["src/build/tool.py", "src/assets/index-0a1b2c3d.js", "src/generated/repository-map.md.py",
                                  "src/generated/other.md"])
def test_only_a_listed_name_or_prefix_is_generated(gate_case, path):
    # No name pattern, hash-named asset rule or detection runs here: a prefix is literal and an entry exact.
    _gate(gate_case, {path: b"VALUE = 1\nOTHER = 2\n"}, generated_paths=LISTED)
    report, calls = run(gate_case, lambda packet: envelope(json.dumps(
        {**response(packet), "reviewed_paths": [item["path"] for item in packet["files"]]})))
    assert report["verdict"] == "PASS", report["reasons"]
    assert path in [item["path"] for item in _sent(calls[0])["files"]] and "generated_excluded" not in report


def test_a_name_beside_a_listed_prefix_is_not_under_it(gate_case):
    _gate(gate_case, {"build-extra/plan.md": b"Synthetic\n"}, generated_paths=LISTED)
    report, calls = run(gate_case)
    assert report["reasons"] == ["gate_path_not_allowed"] and not calls


# The preflight and the report ------------------------------------------------------------------


def test_the_preflight_lists_them_and_counts_coverage_as_the_gate_does(gate_case):
    _gate(gate_case, GENERATED, generated_paths=LISTED)
    report = policy_preflight(gate_case["repo"], gate_case["base"], gate_case["head"], "gate-policy.json",
                              gate_case["pin"])
    assert report["status"] == "ready", report["blockers"]
    assert report["coverage_complete"] is True
    rows = {row["path"]: row for row in report["paths"]}
    assert {name: rows[name] for name in GENERATED} == {
        name: {"path": name, "status": "omitted", "reason": "generated_artifact_excluded"} for name in GENERATED}
    assert "unreviewable_paths_left_out" not in [warning["code"] for warning in report["warnings"]]


@pytest.mark.parametrize("change", [
    {"count": 0}, {"count": -1}, {"count": 2001}, {"count": "2"}, {"count": True},
    {"count": 3},  # more than are listed, with none counted as not listed
    {"not_listed": 1},  # a count that does not add up
    {"paths": []}, {"paths": [{"path": PLAN}]}, {"paths": [{"path": PLAN, "bytes": 1, "deleted": True}]},
    {"paths": [{"path": PLAN, "bytes": -1}]}, {"paths": [{"path": PLAN, "deleted": False}]},
    {"paths": [{"path": PLAN, "bytes": 1, "reason": "x"}]}, {"extra": 1},
])
def test_the_report_schema_takes_a_consistent_listing_only(gate_case, change):
    _gate(gate_case, GENERATED, generated_paths=LISTED)
    report, _calls = run(gate_case)
    validate_model_report(report)
    report["generated_excluded"].update(change)
    if "paths" in change:
        report["generated_excluded"]["count"] = len(change["paths"]) or 1
    report["report_hash"] = digest(canonical({k: v for k, v in report.items() if k != "report_hash"}))
    with pytest.raises(AssistantError, match="^gate_report_invalid$"):
        validate_model_report(report)


def test_the_request_is_the_same_on_every_build(gate_case):
    _gate(gate_case, GENERATED, generated_paths=LISTED)
    policy = _policy(gate_case)
    first, second = (prepare_model_source(gate_case["repo"], gate_case["base"], gate_case["head"], policy)
                     for _ in range(2))
    assert first == second and first["generated_paths"] == LISTED
    result, calls = execute(gate_case, model_suite(gate_case))
    runs = result["cases"][0]["runs"]
    assert len(calls) == 2 and runs[0]["request_sha256"] == runs[1]["request_sha256"]
    assert all(_sent(call)["generated_paths"] == LISTED for call in calls)
    assert all(run["status"] == "complete" for run in runs)
