"""Human gate summaries are projections, never another decision or a source of claims."""

import json
import re

import pytest

from finassist.cli import main
from finassist.error_hints import error_fields, hints
from finassist.github_actions import publish_action_report
from finassist.model_gate import refused_model_report
from finassist.security import canonical
from finassist.verdict_summary import coverage_line, summary_lines, verdict_summary
from test_model_gate import run

pytest_plugins = ("test_model_gate", "test_model_policy", "test_ci_gate")


def checked(report):
    before = canonical(report)
    summary = verdict_summary(report)
    assert set(summary) == {"headline", "explanation", "next_action", "owner"}
    text = "\n".join(summary_lines(report))
    assert not re.search(r"safe to merge|approved|AI passed|PRIVATE-CLAIM", text, re.I)
    if summary["headline"] == "Review incomplete":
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
    assert "2 withheld" in summary_lines(report)[3] and "Findings: 1" in summary_lines(report)[4]


@pytest.mark.parametrize("status,reason,causes,headline", [
    ("passed", None, [], "Requirements met"),
    ("blocked", "workflow_check_failed", ["nonzero_exit"], "Changes required"),
    ("blocked", "workflow_check_failed", ["nonzero_exit", "timed_out"], "Review incomplete"),
    ("blocked", "ci_model_review_required", [], "Reviewer decision required"),
    ("blocked", "future_reason", [], "Review incomplete"),
    ("error", "ci_action_failed", [], "Review incomplete"),
])
def test_checks(status, reason, causes, headline):
    report = dict(mode="checks-only", status=status, blocking_reasons=[reason] if reason else [])
    assert coverage_line(report) == ""
    report.update(checks={"required": 3, "completed": 2}, model_review="not-requested", failed_check_causes=causes)
    assert checked(report)["headline"] == headline
    assert coverage_line(report) == f"Coverage: 3 required, 2 completed, {len(causes)} failed, model review not requested."


def test_first_hint_and_wording_for_every_packaged_hint():
    report = refused_model_report("sensitive_content")
    report["reasons"].append("private_path")
    assert checked(report)["next_action"] == error_fields("sensitive_content")["hint"]
    for code in hints():
        checked(dict(mode="model-review", verdict="BLOCKED", reasons=[code], outcome_phase="reply"))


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
    assert summary.read_text(encoding="utf-8").startswith("## Requirements met with advisory notes")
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
