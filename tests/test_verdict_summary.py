"""Human gate summaries are projections, never another decision or a source of claims."""

import json
import re
import sys

import pytest

from finassist.cli import _gate_summary, main
from finassist.error_hints import error_fields, hints
from finassist.github_actions import publish_action_report
from finassist.model_gate import refused_model_report
from finassist.outcome_class import CI_REFUSED, LIMIT_STOPS, REFUSED
from finassist.security import canonical
from finassist.verdict_summary import coverage_line, summary_lines, verdict_summary
from test_github_actions import signed_report
from test_model_gate import run

pytest_plugins = ("test_model_gate", "test_model_policy", "test_ci_gate")


def checked(report):
    before = canonical(report)
    summary = verdict_summary(report)
    assert set(summary) == {"headline", "explanation", "next_action", "owner"}
    text = "\n".join(summary_lines(report))
    assert not re.search(r"safe to merge|approved|AI passed|PRIVATE-CLAIM", text, re.I)
    if summary["headline"] in {"Review incomplete", "Checks incomplete"}:
        assert "No conclusion about the change was reached." in text
        assert not re.search(r"\b(critical|high|medium|low|info)\b", text, re.I)
    assert canonical(report) == before
    return summary


@pytest.mark.parametrize("version", [1, 2])
@pytest.mark.parametrize("verdict,reasons,phase,notes,headline,owner", [
    ("PASS", [], None, False, "Requirements met", "reviewer"),
    ("PASS", [], None, True, "Requirements met with advisory notes", "reviewer"),
    ("FAIL", ["gate_blocking_findings"], None, True, "Changes required", "developer"),
    ("BLOCKED", ["private_path"], None, False, "Reviewer decision required", "reviewer or policy owner"),
    ("BLOCKED", ["private_path"], "reply", False, "Review incomplete", "review operator"),
    ("BLOCKED", ["private_path", "provider_timeout"], None, False, "Review incomplete", "review operator"),
    ("BLOCKED", ["future_reason"], None, False, "Review incomplete", "review operator"),
    ("FAIL", ["future_reason"], None, False, "Review incomplete", "review operator"),
    ("PASS", ["future_reason"], None, False, "Review incomplete", "review operator"),
])
def test_model_outcomes(version, verdict, reasons, phase, notes, headline, owner):
    report = dict(mode="model-review", schema_version=version, verdict=verdict, reasons=reasons,
                  findings=[{"claim": "PRIVATE-CLAIM", "severity": "high"}] if notes else [])
    if phase:
        report["outcome_phase"] = phase
    result = checked(report)
    assert (result["headline"], result["owner"]) == (headline, owner)
    assert not coverage_line(report)


def test_scope_and_coverage_only_where_counted():
    report = dict(mode="model-review-not-applicable", verdict="NOT_APPLICABLE", reasons=["nothing_in_scope"],
                  scope={"changed": 3, "reviewed": 0})
    assert checked(report)["headline"] == "Review not required by policy"
    assert coverage_line(report) == "Coverage: 3 changed, 0 reviewed."
    report = dict(mode="model-review", verdict="PASS", reasons=[], findings=[{}],
                  coverage={"withheld": 2}, generated_excluded={"count": 1})
    assert "reviewed" not in coverage_line(report)
    coverage, findings = summary_lines(report)[-2:]
    assert "2 withheld" in coverage and "Findings: 1" in findings


@pytest.mark.parametrize("partial", [{"coverage": {"withheld": 2}}, {"generated_excluded": {"count": 1}}])
@pytest.mark.parametrize("notes", [False, True])
def test_pass_explains_partial_scope(partial, notes):
    report = dict(mode="model-review", verdict="PASS", reasons=[], findings=[{}] if notes else [], **partial)
    summary = checked(report)
    assert summary["headline"] == ("Requirements met with advisory notes" if notes else "Requirements met")
    assert "files it was allowed to read" in summary["explanation"]


@pytest.mark.parametrize("status,reason,causes,headline", [
    ("passed", None, [], "Requirements met"),
    ("blocked", "workflow_check_failed", ["nonzero_exit"], "Changes required"),
    ("blocked", "workflow_check_failed", ["nonzero_exit", "timed_out"], "Checks incomplete"),
    ("blocked", "ci_model_review_required", [], "Reviewer decision required"),
    ("blocked", "future_reason", [], "Checks incomplete"),
    ("error", "ci_action_failed", [], "Checks incomplete"),
])
def test_checks(status, reason, causes, headline):
    report = dict(mode="checks-only", status=status, blocking_reasons=[reason] if reason else [])
    assert coverage_line(report) == ""
    report.update(checks={"required": 3, "completed": 2}, model_review="not-requested", failed_check_causes=causes)
    assert checked(report)["headline"] == headline
    assert coverage_line(report) == f"Coverage: 3 required, 2 completed, {len(causes)} failed, model review not requested."


@pytest.mark.parametrize("code,settings", [
    ("packet_limit_exceeded", ("max_packet_bytes",)),
    ("gate_request_bytes_exceeded", ("max_request_bytes",)),
    ("gate_file_count_exceeded", ("max_files",)),
    ("file_limit_exceeded", ("max_file_bytes", "fixture_max_file_bytes")),
    ("packet_file_count_limit", ()),
    ("run_budget_exceeded", ("max_run_usd",)),
    ("daily_budget_exceeded", ("daily_budget_usd",)),
    ("monthly_budget_exceeded", ("monthly_budget_usd",)),
    ("ci_check_budget_exceeded", ("max_steps", "max_check_seconds")),
])
def test_limit_stops_name_the_owner_and_settings(code, settings):
    if code == "ci_check_budget_exceeded":
        report = signed_report(status="blocked", blocking_reasons=[code], outcome_class="refused")
        headline = "Checks stopped at a limit"
    else:
        report = refused_model_report(code)
        headline = "Review stopped at a limit"
    summary = checked(report)
    assert report["outcome_class"] == "refused"
    assert summary["headline"] == headline
    assert summary["owner"] == "review operator or budget owner"
    assert summary["next_action"] == error_fields(code)["hint"]
    assert all(setting in summary["next_action"] for setting in settings)


def test_limit_stops_are_rule_stops():
    assert LIMIT_STOPS <= REFUSED | CI_REFUSED
    assert LIMIT_STOPS.isdisjoint({"unsupported_file_type", "non_text_blob"})


@pytest.mark.parametrize("reasons", [
    ["private_path", "daily_budget_exceeded"],
    ["daily_budget_exceeded", "private_path", "sensitive_content"],
])
def test_policy_refusal_takes_priority_over_limits(reasons):
    report = dict(mode="model-review", verdict="BLOCKED", reasons=reasons)
    summary = checked(report)
    assert summary["headline"] == "Reviewer decision required"
    assert summary["owner"] == "reviewer or policy owner"
    assert summary["next_action"] == error_fields("private_path")["hint"]


def test_checks_policy_refusal_takes_priority_over_limits():
    report = signed_report(status="blocked", blocking_reasons=["ci_check_budget_exceeded", "ci_model_review_required"])
    summary = checked(report)
    assert summary["headline"] == "Reviewer decision required"
    assert summary["owner"] == "reviewer or policy owner"
    assert summary["next_action"] == error_fields("ci_model_review_required")["hint"]


def test_limit_hint_matches_the_stop_without_overriding_an_incomplete_outcome():
    report = dict(mode="model-review", verdict="BLOCKED", reasons=["daily_budget_exceeded", "packet_limit_exceeded"])
    assert checked(report)["headline"] == "Review stopped at a limit"
    assert checked(report)["next_action"] == error_fields("daily_budget_exceeded")["hint"]
    report["reasons"].append("provider_timeout")
    assert checked(report)["headline"] == "Review incomplete"
    assert checked(signed_report(status="blocked", blocking_reasons=[
        "ci_check_budget_exceeded", "ci_source_changed"]))["headline"] == "Checks incomplete"


@pytest.mark.parametrize("verdict", ["PASS", "FAIL"])
def test_inconsistent_verdict_does_not_publish_a_findings_count(verdict):
    report = dict(mode="model-review", verdict=verdict, reasons=["future_reason"], findings=[{}])
    assert checked(report)["headline"] == "Review incomplete"
    assert not any(line.startswith("Findings:") for line in summary_lines(report))


@pytest.mark.parametrize("checks_only", [False, True])
def test_first_hint_and_wording_for_every_packaged_hint(tmp_path, checks_only):
    report = refused_model_report("sensitive_content")
    report["reasons"].append("private_path")
    assert checked(report)["next_action"] == error_fields("sensitive_content")["hint"]
    outputs = tmp_path / "outputs"
    for code in hints():
        checked(dict(mode="model-review", verdict="BLOCKED", reasons=[code], outcome_phase="reply"))
        report = (signed_report(status="blocked", blocking_reasons=[code])
                  if checks_only else refused_model_report(code))
        summary = tmp_path / "summary"
        summary.write_bytes(b"")
        outputs.write_bytes(b"")
        publish_action_report(report, tmp_path / "report.json", summary, outputs)
        assert "\n\n\n" not in summary.read_text(encoding="utf-8"), code
        data = outputs.read_bytes()
        assert b"\r" not in data and data.endswith(b"\n"), code
        lines = data.decode("utf-8").splitlines()
        assert [line.partition("=")[0] for line in lines] == [
            "headline", "explanation", "next-action", "owner", "coverage", "status", "report-hash",
            "report-path", "outcome-class",
        ] + ([] if checks_only else ["withheld-count", "coverage-complete"]), code
        assert "next-action=" + checked(report)["next_action"] in lines, code


def test_action_and_cli_keep_the_same_private_report(gate_case, tmp_path, monkeypatch, capsys):
    report, _ = run(gate_case)
    monkeypatch.setattr("finassist.model_gate.model_gate", lambda *args: report)
    output = tmp_path / "report.json"
    assert main(["gate", "run", "--repo", str(gate_case["repo"]), "--base", gate_case["base"],
                 "--head", gate_case["head"], "--policy", "gate-policy.json", "--policy-sha256", gate_case["pin"],
                 "--state-dir", str(gate_case["state"]), "--output", str(output)]) == 0
    shown = capsys.readouterr()
    assert shown.out.encode() == canonical({"verdict": "PASS", "report_hash": report["report_hash"]}) + b"\n"
    assert shown.err.splitlines() == summary_lines(report)
    assert output.read_bytes() == canonical(report) + b"\n"
    summary, outputs = tmp_path / "summary", tmp_path / "outputs"
    publish_action_report(report, output, summary, outputs)
    values = dict(line.split("=", 1) for line in outputs.read_text(encoding="utf-8").splitlines())
    for name, value in checked(report).items():
        assert values[name.replace("_", "-")] == value
    gate = "finledgerpoli model review gate"
    markdown = summary.read_text(encoding="utf-8")
    assert markdown.startswith("## Requirements met with advisory notes\n" + gate + "\n")
    assert "\n\n\n" not in markdown
    assert markdown.count(gate) == shown.err.count(gate) == 1
    assert shown.err.splitlines()[:2] == ["Requirements met with advisory notes", gate]
    assert values["coverage"] == ""


def test_ci_stdout_has_only_the_report(ci_case, tmp_path, dispatch, capsys):
    event = tmp_path / "event.json"
    event.write_bytes(canonical(ci_case["event"]))
    assert main(["ci", "gate", "--repo", str(ci_case["repo"]), "--event", str(event), "--event-name", "pull_request",
                 "--repository", ci_case["context"].repository, "--policy-sha256", ci_case["pin"],
                 "--state-dir", str(tmp_path / "state")]) == 0
    shown = capsys.readouterr()
    assert shown.out.encode() == canonical(json.loads(shown.out)) + b"\n"
    assert shown.err.splitlines() == summary_lines(json.loads(shown.out))
    gate = "finledgerpoli financial check gate"
    assert shown.err.splitlines()[:2] == ["Requirements met", gate]
    assert shown.err.count(gate) == 1


def test_unavailable_summary_module_is_silent(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "finassist.verdict_summary", None)
    _gate_summary({})
    assert capsys.readouterr() == ("", "")


def assert_diagnostic_only(argv, gate, tmp_path, monkeypatch, capsysbinary):
    output = tmp_path / "report.json"
    argv = [*argv, "--output", str(output)]
    with monkeypatch.context() as baseline:
        baseline.setattr("finassist.cli._gate_summary", lambda report: None)
        assert main(argv) == 0
    before = capsysbinary.readouterr()
    saved = output.rename(tmp_path / "baseline.json").read_bytes()
    attempted = []

    def broken_summary(report):
        attempted.append(report)
        yield "partial diagnostic"
        raise KeyError("unexpected report shape")

    # Replay the exact report so fresh run IDs cannot affect byte comparisons.
    monkeypatch.setattr(gate, lambda *args: json.loads(saved))
    monkeypatch.setattr("finassist.verdict_summary.summary_lines", broken_summary)
    assert main(argv) == 0
    after = capsysbinary.readouterr()
    assert attempted == [json.loads(saved)]
    assert after.err == before.err == b""
    assert after.out == before.out
    assert output.read_bytes() == saved


def test_model_summary_failure_keeps_result(gate_case, tmp_path, monkeypatch, capsysbinary):
    report, _ = run(gate_case)
    monkeypatch.setattr("finassist.model_gate.model_gate", lambda *args: report)
    argv = ["gate", "run", "--repo", str(gate_case["repo"]), "--base", gate_case["base"],
            "--head", gate_case["head"], "--policy", "gate-policy.json", "--policy-sha256", gate_case["pin"],
            "--state-dir", str(gate_case["state"])]
    assert_diagnostic_only(argv, "finassist.model_gate.model_gate", tmp_path, monkeypatch, capsysbinary)


def test_ci_summary_failure_keeps_result(ci_case, tmp_path, dispatch, monkeypatch, capsysbinary):
    event = tmp_path / "event.json"
    event.write_bytes(canonical(ci_case["event"]))
    argv = ["ci", "gate", "--repo", str(ci_case["repo"]), "--event", str(event), "--event-name", "pull_request",
            "--repository", ci_case["context"].repository, "--policy-sha256", ci_case["pin"],
            "--state-dir", str(tmp_path / "state")]
    assert_diagnostic_only(argv, "finassist.ci_gate.ci_gate", tmp_path, monkeypatch, capsysbinary)
