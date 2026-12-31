"""Human-facing projections of validated gate reports. Never include provider text."""

import re

from .error_hints import error_fields
from .outcome_class import ci_outcome_class, model_outcome_class

_LIMIT_STOPS = frozenset({
    "packet_limit_exceeded", "run_budget_exceeded", "daily_budget_exceeded", "monthly_budget_exceeded",
    "ci_check_budget_exceeded",
})


def _outcome(report: dict, reasons: list[str]) -> str:
    if report["mode"] == "checks-only":
        if report["status"] == "passed" and reasons:
            return "incomplete"
        return ci_outcome_class(report["status"], reasons, report.get("failed_check_causes", []))
    verdict = report["verdict"]
    # Even a future reason attached to a completed verdict cannot imply success.
    if verdict == "PASS" and reasons or verdict == "FAIL" and reasons != ["gate_blocking_findings"]:
        return "incomplete"
    if verdict == "NOT_APPLICABLE" and reasons != ["nothing_in_scope"]:
        return "incomplete"
    return model_outcome_class(verdict, reasons, report.get("outcome_phase"))


def gate_name(report: dict) -> str:
    if report["mode"] == "checks-only":
        return "finledgerpoli financial check gate"
    return "finledgerpoli model review gate"


def verdict_summary(report: dict) -> dict[str, str]:
    reasons = report.get("blocking_reasons" if report["mode"] == "checks-only" else "reasons", [])
    outcome = _outcome(report, reasons)
    reason = reasons[0] if reasons else None
    if outcome == "pass":
        notes = bool(report.get("findings"))
        headline = "Requirements met with advisory notes" if notes else "Requirements met"
        if report["mode"] == "model-review" and (
            report.get("coverage", {}).get("withheld", 0) > 0
            or report.get("generated_excluded", {}).get("count", 0) > 0
        ):
            explanation = "The gate met its requirements only for the files it was allowed to read."
        elif notes:
            explanation = "The review found issues outside the blocking criteria."
        else:
            explanation = "The gate met its requirements for the scope it evaluated."
        owner = "reviewer"
        action = "Read the advisory findings." if notes else "Check the scope and any remaining requirements."
    elif outcome == "fail":
        headline, owner = "Changes required", "developer"
        explanation = ("A required check failed." if report["mode"] == "checks-only" else
                       "A finding meets the policy's blocking criteria.")
        action = "Address the failure and run the gate again."
    elif outcome == "refused":
        limit = next((code for code in reasons if code in _LIMIT_STOPS), None)
        if limit:
            reason = limit
            headline = "Checks stopped at a limit" if report["mode"] == "checks-only" else "Review stopped at a limit"
            owner = "review operator or budget owner"
            explanation = "The planned work exceeds a configured size or budget limit."
            action = "Check the configured limit and reduce the scope if needed."
        else:
            headline, owner = "Reviewer decision required", "reviewer or policy owner"
            explanation = "A policy rule stopped this change before the gate could finish."
            action = "Review the rule and decide how to address the stop."
    elif outcome == "not_applicable":
        headline, owner = "Review not required by policy", "reviewer"
        explanation = "All changed files fall outside this policy's scope."
        action = "Confirm the excluded scope is intentional."
    else:
        headline = "Checks incomplete" if report["mode"] == "checks-only" else "Review incomplete"
        owner = "review operator"
        explanation = "No conclusion about the change was reached."
        action = "Investigate the interruption and reconcile any outstanding request before retrying."
    hint = error_fields(reason).get("hint") if reason else None
    if hint and not re.search(r"safe to merge|approved|AI passed|[\r\n]", hint, re.I):
        if outcome != "incomplete" or not re.search(r"\b(critical|high|medium|low|info)\b", hint, re.I):
            action = hint
    return {"headline": headline, "explanation": explanation, "next_action": action, "owner": owner}


def coverage_line(report: dict) -> str:
    parts = []
    if report["mode"] == "checks-only":
        checks = report.get("checks")
        if isinstance(checks, dict):
            for key in ("required", "completed"):
                count = checks.get(key)
                if type(count) is int and count >= 0:
                    parts.append(f"{count} {key}")
        if "failed_check_causes" in report:
            parts.append(f"{len(report['failed_check_causes'])} failed")
        status = report.get("model_review")
        if status in ("not-requested", "required-unavailable", "not-run"):
            parts.append("model review " + status.replace("-", " "))
    elif report["mode"] == "model-review-not-applicable":
        parts.extend([f"{report['scope']['changed']} changed", f"{report['scope']['reviewed']} reviewed"])
    else:
        if "coverage" in report:
            parts.append(f"{report['coverage']['withheld']} withheld")
        if "generated_excluded" in report:
            parts.append(f"{report['generated_excluded']['count']} generated files excluded")
    return "Coverage: " + ", ".join(parts) + "." if parts else ""


def findings_line(report: dict) -> str:
    if (report.get("findings") and report["mode"] == "model-review"
            and _outcome(report, report.get("reasons", [])) in ("pass", "fail")):
        return f"Findings: {len(report['findings'])}. See the private report for details."
    return ""


def summary_lines(report: dict) -> list[str]:
    summary = verdict_summary(report)
    lines = [summary["headline"], gate_name(report), summary["explanation"],
             f"Next ({summary['owner']}): {summary['next_action']}"]
    return lines + [line for line in (coverage_line(report), findings_line(report)) if line]
