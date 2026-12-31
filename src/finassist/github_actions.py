"""GitHub Actions entrypoint and reduced summary/output projection; no GitHub API writes."""

import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile

from .ci_gate import ci_gate
from .ci_policy import read_document
from .errors import AssistantError
from .github_context import pull_request_context
from .outcome_class import CAUSES, ci_outcome_class
from .verdict_summary import coverage_line, findings_line, gate_name, verdict_summary
from .security import canonical, digest, regular_path, write_private


def _report_identity(report: dict) -> None:
    if (
        type(report.get("schema_version")) is not int or report["schema_version"] != 1 or report.get("mode") != "checks-only"
        or report.get("status") not in {"passed", "blocked", "error"}
        or not isinstance(report.get("blocking_reasons"), list) or len(report["blocking_reasons"]) > 128
        or any(not isinstance(code, str) or re.fullmatch(r"[a-z][a-z0-9_]{0,80}", code) is None
               for code in report["blocking_reasons"])
        or report.get("report_hash") != digest(canonical({k: v for k, v in report.items() if k != "report_hash"}))
        or (report["status"] == "passed" and (report["blocking_reasons"] or report.get("model_review") != "not-requested"))
    ):
        raise AssistantError("ci_report_invalid")
    if report["status"] == "passed":
        checks = report.get("checks", {})
        if (
            not isinstance(checks, dict) or type(checks.get("required")) is not int
            or type(checks.get("completed")) is not int or not 1 <= checks["required"] <= 64
            or checks["completed"] != checks["required"]
        ):
            raise AssistantError("ci_report_invalid")
    elif not report["blocking_reasons"]:
        raise AssistantError("ci_report_invalid")
    causes = report.get("failed_check_causes", [])
    if not isinstance(causes, list) or any(cause not in CAUSES for cause in causes) or (
            causes and report["status"] != "blocked") or (
            "outcome_class" in report
            and report["outcome_class"] != ci_outcome_class(report["status"], report["blocking_reasons"], causes)):
        raise AssistantError("ci_report_invalid")


def _opening(report: dict) -> list[str]:
    summary = verdict_summary(report)
    return ["## " + summary["headline"], gate_name(report), "", summary["explanation"], "",
            f"Next ({summary['owner']}): {summary['next_action']}"]


def summary_markdown(report: dict) -> str:
    if report.get("mode") == "model-review-not-applicable":
        from .model_gate import validate_model_report

        validate_model_report(report)
        lines = _opening(report) + ["", "Result: **NOT_APPLICABLE**.", "",
                 "No changed file is in this policy's scope (`allow_paths`), so nothing was reviewed. This is not "
                 "a review or a pass: the policy opted in with `out_of_scope_ranges: not-applicable`.", "",
                 "Coverage: **none**. " + str(report["scope"]["changed"])
                 + " changed file(s), all outside `allow_paths`; 0 reviewed.", "",
                 "Report hash: `" + report["report_hash"] + "`."]
        return "\n".join(lines) + "\n"
    if report.get("mode") == "model-review":
        from .model_gate import validate_model_report

        validate_model_report(report)
        # No model claims, source paths or provider response text enter Actions
        # summaries, outputs or workflow-command-capable stdout. The summary names only the
        # generated files the policy left out unread, for a person to check.
        lines = _opening(report)
        if "coverage" in report:
            lines += ["", "Coverage: **incomplete**. " + str(report["coverage"]["withheld"])
                      + " changed file(s) were left out by repository policy (`private_paths`,"
                      + " `unreviewable_paths`) and were not reviewed."]
        if "generated_excluded" in report:
            excluded = report["generated_excluded"]
            lines += ["", "Not read: " + str(excluded["count"]) + " changed file(s) under the policy's"
                      + " `generated_paths`. They were not reviewed and need their own check, such as a rebuild.", "",
                      *("- " + _excluded_row(row) for row in excluded["paths"])]
            if "not_listed" in excluded:
                lines.append("- and " + str(excluded["not_listed"]) + " more")
        if findings := findings_line(report):
            lines += ["", findings]
        lines += ["", "Result: **" + report["verdict"] + "**.",
                 "", "Advisory component only; findings have not been reproduced. No merge authority.",
                 "", "Report hash: `" + report["report_hash"] + "`."]
        if report["reasons"]:
            lines += ["", *("- `" + code + "`" for code in report["reasons"])]
        return "\n".join(lines) + "\n"
    _report_identity(report)
    lines = _opening(report)
    if coverage := coverage_line(report):
        lines += ["", coverage]
    lines += ["", "Result: **" + report["status"] + "**.",
             "", "Mode: deterministic checks only. No AI review or merge authorization is implied.",
             "", "Report hash: `" + report["report_hash"] + "`."]
    if report["blocking_reasons"]:
        lines += ["", "Blocking reasons:", "", *("- `" + code + "`" for code in report["blocking_reasons"])]
    return "\n".join(lines) + "\n"


def _excluded_row(row: dict) -> str:
    """One listed generated file; [redacted] when a backtick could end its code span early."""
    name = "[redacted]" if "`" in row["path"] or row["path"] == "[redacted]" else "`" + row["path"] + "`"
    return name + (" (deleted)" if row.get("deleted") else " (" + str(row["bytes"]) + " bytes)")


def publish_action_report(report: dict, report_path: Path, summary_path: Path, outputs_path: Path) -> None:
    summary = summary_markdown(report)
    path_value = str(report_path)
    if any(ord(character) < 32 or ord(character) == 127 for character in path_value):
        raise AssistantError("ci_output_path_invalid")
    path_value = str(regular_path(report_path))
    if any(ord(character) < 32 or ord(character) == 127 for character in path_value):
        raise AssistantError("ci_output_path_invalid")
    selected_summary, selected_outputs = regular_path(summary_path), regular_path(outputs_path)
    with selected_summary.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(summary)
    with selected_outputs.open("a", encoding="utf-8", newline="\n") as stream:
        for key, value in verdict_summary(report).items():
            stream.write(key.replace("_", "-") + "=" + value + "\n")
        stream.write("coverage=" + coverage_line(report) + "\n")
        model = report.get("mode") in {"model-review", "model-review-not-applicable"}
        status = report["verdict"] if model else report["status"]
        stream.write("status=" + status + "\nreport-hash=" + report["report_hash"] +
                     "\nreport-path=" + path_value + "\noutcome-class=" + report.get("outcome_class", "unclassified")
                     + "\n")
        if report.get("mode") == "model-review":
            withheld = report.get("coverage", {}).get("withheld", 0)
            stream.write("withheld-count=" + str(withheld) + "\ncoverage-complete="
                         + ("false" if withheld else "true") + "\n")
        elif model:  # nothing was in scope: every changed file is unreviewed, and coverage is never complete
            stream.write("withheld-count=" + str(report["scope"]["changed"]) + "\ncoverage-complete=false\n")


def _run_github_action(environment) -> int:
    """Trusted caller wiring supplies event identity and a base-policy byte pin."""
    report = None
    try:
        if environment.get("GITHUB_ACTIONS") != "true":
            raise AssistantError("ci_github_context_required")
        workspace = regular_path(Path(environment["GITHUB_WORKSPACE"]))
        relative = environment.get("FINASSIST_CI_REPOSITORY_PATH", ".")
        repo = regular_path(workspace / relative)
        if not repo.is_relative_to(workspace):
            raise AssistantError("ci_checkout_path_invalid")
        context = pull_request_context(read_document(Path(environment["GITHUB_EVENT_PATH"])),
                                       environment["GITHUB_EVENT_NAME"], environment["GITHUB_REPOSITORY"])
        private_root = regular_path(Path(environment["RUNNER_TEMP"]))
        private_root.mkdir(mode=0o700, parents=True, exist_ok=True)
        directory = Path(tempfile.mkdtemp(prefix="finassist-ci-", dir=private_root))
        report = ci_gate(repo, context, environment.get("FINASSIST_CI_POLICY_PATH", "finassist-ci.json"),
                         environment["FINASSIST_CI_POLICY_SHA256"], directory / "state")
    except AssistantError as exc:
        code = exc.code
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error):
        code = "ci_action_input_or_audit_unavailable"
    else:
        code = None
    if code is not None:
        # Never copy exceptions, PR titles/bodies, paths, source or tool output.
        if not isinstance(code, str) or re.fullmatch(r"[a-z][a-z0-9_]{0,80}", code) is None:
            code = "ci_action_failed"
        report = {"schema_version": 1, "mode": "checks-only", "status": "error", "blocking_reasons": [code],
                  "model_review": "not-run", "readiness_evaluated": False, "merge_authority": False,
                  "deployment_authority": False, "outcome_class": "incomplete"}
        report["report_hash"] = digest(canonical(report))
        # Report failures only when the runner's private output root is valid.
        private_root = regular_path(Path(environment["RUNNER_TEMP"]))
        private_root.mkdir(mode=0o700, parents=True, exist_ok=True)
        directory = Path(tempfile.mkdtemp(prefix="finassist-ci-refused-", dir=private_root))
    report_path = directory / "report.json"
    write_private(report_path, canonical(report) + b"\n")
    publish_action_report(report, report_path, Path(environment["GITHUB_STEP_SUMMARY"]), Path(environment["GITHUB_OUTPUT"]))
    print(json.dumps({"status": report["status"], "report_hash": report["report_hash"]}))
    return 0 if report["status"] == "passed" else 1 if report["status"] == "blocked" else 2


def run_github_action(environment) -> int:
    try:
        mode = environment.get("FINASSIST_CI_MODE", "checks-only")
        if mode != "checks-only":
            return _run_model_action(environment)
        return _run_github_action(environment)
    except AssistantError as exc:
        # Output-path and report codes are fixed strings, so they are safe to show.
        code = exc.code if exc.code in {"ci_output_path_invalid", "ci_report_invalid"} else "ci_action_output_unavailable"
        print(json.dumps({"status": "error", "code": code}))
        return 2
    except Exception:
        # Invalid/unwritable runner output paths must fail without a traceback
        # revealing path values or accidentally leaving a successful job exit.
        print(json.dumps({"status": "error", "code": "ci_action_output_unavailable"}))
        return 2


def _run_model_action(environment) -> int:
    from .model_gate import EXIT_CODES, model_gate, refused_model_report

    try:
        if environment.get("FINASSIST_CI_MODE") != "model-review":
            raise AssistantError("ci_action_mode_invalid")
        if environment.get("GITHUB_ACTIONS") != "true":
            raise AssistantError("ci_github_context_required")
        workspace = regular_path(Path(environment["GITHUB_WORKSPACE"]))
        repo = regular_path(workspace / environment.get("FINASSIST_CI_REPOSITORY_PATH", "."))
        if not repo.is_relative_to(workspace):
            raise AssistantError("ci_checkout_path_invalid")
        context = pull_request_context(read_document(Path(environment["GITHUB_EVENT_PATH"])),
                                       environment["GITHUB_EVENT_NAME"], environment["GITHUB_REPOSITORY"])
        retained_state = environment.get("FINASSIST_CI_STATE_DIRECTORY", "")
        if not retained_state:
            raise AssistantError("gate_state_directory_required")
        supplied_state = Path(retained_state)
        private_root = regular_path(Path(environment["RUNNER_TEMP"]))
        if not supplied_state.is_absolute():
            raise AssistantError("gate_state_directory_not_retained")
        state = regular_path(supplied_state)
        if state.is_relative_to(private_root) or state.is_relative_to(workspace):
            raise AssistantError("gate_state_directory_not_retained")
        report = model_gate(repo, context.base_sha, context.head_sha,
                            environment.get("FINASSIST_CI_POLICY_PATH", "gate-policy.json"),
                            environment["FINASSIST_CI_POLICY_SHA256"], state, environment=environment)
    except AssistantError as exc:
        report = refused_model_report(exc.code)
    except Exception:
        report = refused_model_report("gate_action_input_unavailable")
    # An invalid context still gets a stable BLOCKED report when the trusted
    # runner's output paths work. Only actual output failures reach the outer
    # last-resort handler; source/event/exception text is never projected.
    private_root = regular_path(Path(environment["RUNNER_TEMP"]))
    private_root.mkdir(mode=0o700, parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="finassist-model-gate-", dir=private_root))
    report_path = directory / "report.json"
    write_private(report_path, canonical(report) + b"\n")
    publish_action_report(report, report_path, Path(environment["GITHUB_STEP_SUMMARY"]), Path(environment["GITHUB_OUTPUT"]))
    print(json.dumps({"verdict": report["verdict"], "report_hash": report["report_hash"]}))
    return EXIT_CODES[report["verdict"]]


if __name__ == "__main__":
    raise SystemExit(run_github_action(os.environ))
