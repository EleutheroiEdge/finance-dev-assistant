"""Portable policy-approved model review. PASS is component completion, not merge authority."""

from contextlib import ExitStack
from dataclasses import dataclass
from decimal import Decimal
from importlib.resources import files
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat

import jsonschema

from .ci_policy import read_document, revision
from .errors import AssistantError
from .knowledge_review import knowledge_instructions
from .finding_identity import finding_identifier

from .forbidden_tokens import LIST_RULES, TokenGuard, screen_review_output
from .hidden_text import Waiting, render_controls
from .github_context import pull_request_context, verify_origin
from .ledger import Ledger
from .model_policy import load_model_policy
from .occurrence_identity import DeferredAllowance, OccurrenceAllowance, allowance_in_effect
from .outcome_class import model_outcome_class
from .placeholder_occurrences import build_allowance
from .providers import HTTP_ERROR_CODES, reply_json, request_identity, request_shape
from .review import PolicyRequestApproval, call_model, review_schema, validate_review
from .scope import (GENERATED_REASON, WITHHELD_CODES, build_packet, checkout_roots, git, left_out, omission_reason,
                    require_regular, resolve, review_omissions)
from .generated_files import excludable
from .policy_ignores import ignored_paths, only_appends_patterns, screen_ignores as _screen_ignores
from .security import canonical, check_model_path as _scope_path, digest, local_name, regular_path

# NOT_APPLICABLE exits 0 only because a base-pinned policy opted in to it; it is never a review or a pass.
EXIT_CODES = {"PASS": 0, "FAIL": 1, "BLOCKED": 2, "NOT_APPLICABLE": 0}
NOT_APPLICABLE_MODE = "model-review-not-applicable"
GENERATED_LISTED = 100  # generated files a report names; any more are counted
_NOT_APPLICABLE_DOMAIN = "finledgerpoli/model-gate-not-applicable/v1"


def _contains_key(value, key: str) -> bool:
    """Inspect decoded strings, so JSON escaping cannot hide a literal key."""
    if isinstance(value, str):
        return key in value
    if isinstance(value, dict):
        return any(_contains_key(name, key) or _contains_key(item, key) for name, item in value.items())
    if isinstance(value, list):
        return any(_contains_key(item, key) for item in value)
    return False


@dataclass(frozen=True)
class NoReviewScope:
    """A range the base-pinned policy declares not applicable to model review: every changed path was left out as
    outside allow_paths, none was withheld or refused, and no governance rule file changed. Nothing was read for
    review. Only the count and a digest of the classified manifest leave this object."""
    changed: int
    manifest_sha256: str


def _evaluation_digest(base: str, head: str, policy_sha256: str, manifest_sha256: str) -> str:
    return digest(canonical({"domain": _NOT_APPLICABLE_DOMAIN, "mode": NOT_APPLICABLE_MODE, "schema_version": 1,
                             "base": base, "head": head, "policy_sha256": policy_sha256,
                             "manifest_sha256": manifest_sha256}))


def _validate_not_applicable(report: dict) -> None:
    schema = json.loads(files("finassist").joinpath("resources/model-gate-not-applicable.schema.json")
                        .read_text(encoding="utf-8"))
    try:
        jsonschema.Draft202012Validator(schema).validate(report)
    except jsonschema.ValidationError as exc:
        raise AssistantError("gate_report_invalid") from exc
    if (report["report_hash"] != digest(canonical({k: v for k, v in report.items() if k != "report_hash"}))
            or report["scope"]["changed"] != report["scope"]["outside_allow_paths"]
            or report["evaluation_sha256"] != _evaluation_digest(report["base"], report["head"],
                                                                 report["policy_sha256"], report["manifest_sha256"])):
        raise AssistantError("gate_report_invalid")


def validate_model_report(report: dict) -> None:
    if not isinstance(report, dict):
        raise AssistantError("gate_report_invalid")
    if report.get("mode") == NOT_APPLICABLE_MODE:
        return _validate_not_applicable(report)
    if report.get("mode") != "model-review":
        raise AssistantError("gate_report_invalid")
    resource = ("model-gate-report-v1.schema.json" if report.get("schema_version") == 1
                else "model-gate-report.schema.json")
    schema = json.loads(files("finassist").joinpath("resources/" + resource).read_text(encoding="utf-8"))
    try:
        jsonschema.Draft202012Validator(schema).validate(report)
    except jsonschema.ValidationError as exc:
        raise AssistantError("gate_report_invalid") from exc
    if (report["report_hash"] != digest(canonical({k: v for k, v in report.items() if k != "report_hash"}))
            or (report["verdict"] == "PASS" and (report["reasons"] or None in (
                report["policy_sha256"], report["request_sha256"], report["usage"]["input_tokens"],
                report["usage"]["output_tokens"], report["spend"]["actual_usd"],
            ))) or (report["verdict"] != "PASS" and not report["reasons"])):
        raise AssistantError("gate_report_invalid")

    if any(detail["code"] not in report["reasons"] for detail in report.get("reason_details", [])):
        raise AssistantError("gate_report_invalid")
    if "outcome_phase" in report and (report["outcome_phase"] != "reply" or report["verdict"] != "BLOCKED"):
        raise AssistantError("gate_report_invalid")
    if "outcome_class" in report and report["outcome_class"] != model_outcome_class(
            report["verdict"], report["reasons"], report.get("outcome_phase")):
        raise AssistantError("gate_report_invalid")

    excluded = report.get("generated_excluded")
    # The listing stops at GENERATED_LISTED rows, and only then counts the rest as not listed.
    if excluded is not None and (excluded["count"] != len(excluded["paths"]) + excluded.get("not_listed", 0)
                                 or "not_listed" in excluded and len(excluded["paths"]) != GENERATED_LISTED):
        raise AssistantError("gate_report_invalid")
    # Listed names were screened as local output when the report was made: a report read from elsewhere is held to
    # the same screen, and a name is listed once.
    listed = [row["path"] for row in (excluded or {}).get("paths", []) if row["path"] != "[redacted]"]
    if any(local_name(name) != name for name in listed) or len(set(listed)) != len(listed):
        raise AssistantError("gate_report_invalid")

    if report["schema_version"] == 2:
        try:
            if any(finding["id"] != finding_identifier(report["request_sha256"], index, finding)
                   for index, finding in enumerate(report["findings"])):
                raise AssistantError("gate_report_invalid")
        except AssistantError:
            raise AssistantError("gate_report_invalid") from None



def _context(repo: Path, base: str, head: str, environment) -> None:
    if environment.get("GITHUB_ACTIONS") != "true":
        return
    context = pull_request_context(read_document(Path(environment["GITHUB_EVENT_PATH"])),
                                   environment["GITHUB_EVENT_NAME"], environment["GITHUB_REPOSITORY"])
    if context.head_repository != context.repository:
        raise AssistantError("gate_fork_not_allowed")
    if (base, head) != (context.base_sha, context.head_sha):
        raise AssistantError("gate_event_revision_mismatch")
    verify_origin(repo, context.repository)


def _blank_report() -> dict:
    return {"schema_version": 2, "mode": "model-review", "verdict": "BLOCKED", "reasons": [],
            "base": None, "head": None, "policy_sha256": None, "request_sha256": None,
            "findings": [], "usage": {"input_tokens": None, "output_tokens": None},
            "spend": {"reserved_usd": None, "actual_usd": None, "scope": "caller-retained-ledger"},
            "merge_authority": False, "deployment_authority": False,
            "summary": "Advisory model-review component only. Source references are checked; claims are not reproduced."}


def refused_model_report(code: str) -> dict:
    """Keep the versioned verdict contract when caller preflight cannot enter the core."""
    report = _blank_report()
    report["reasons"] = [code if isinstance(code, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,80}", code)
                         else "gate_action_refused"]
    report["outcome_class"] = model_outcome_class(report["verdict"], report["reasons"])
    report["report_hash"] = digest(canonical(report))
    validate_model_report(report)
    return report


def prepare_token_guard(policy, source_repo: Path | None = None) -> TokenGuard | None:
    from .figure_source_entries import check_opt_in

    rules = policy.document["model_review"]
    if not any(name in rules for name in LIST_RULES):
        return None
    check_opt_in(rules)
    # A linked checkout is part of the same repository, even when its path is outside the
    # current checkout and common Git directory.
    roots = tuple(root for repo in dict.fromkeys((source_repo, policy.repo)) if repo is not None
                  for root in checkout_roots(repo))
    return TokenGuard.load(rules, roots)


def name_outcome(path: str, config, deny_paths) -> tuple[str, str | None]:
    """What the gate does with one changed path by its name alone. Nothing is read.

    ("review", None), ("withheld", None) or ("left-out", reason); any other refusal is raised.
    The gate and its preflight both ask here. Privacy is decided before reviewability, so a
    private name is withheld, or refused, whatever its suffix, and is never listed as left out.
    A file under the policy's generated_paths is left out after privacy and deny_paths, whatever
    allow_paths says, because it is never read; so only a file that cannot run or steer a build is
    (generated_files), and anything else under a listed path refuses.
    """
    roots = getattr(config, "fixture_roots", ())
    private, reason = False, None
    try:
        _scope_path(path, fixture_roots=roots, source_only=False)
    except AssistantError as exc:
        if not (config.private_paths == "skip-and-report" and exc.code in WITHHELD_CODES):
            raise
        private = True  # skip-and-report: withheld by name and never read.
    generated = config.generated(path)
    if not private and not generated:
        try:
            _scope_path(path, fixture_roots=roots, text_suffixes=getattr(config, "text_suffixes", None))
        except AssistantError as exc:
            reason = left_out(config, exc.code)
            if reason is None:
                raise
    if any(path.startswith(prefix) if prefix.endswith("/") else path == prefix for prefix in deny_paths):
        raise AssistantError("gate_denied_path")  # An explicit deny entry refuses whatever else applies.
    if private:
        # allow_paths admits files for review. A withheld file is not reviewed, so it needs no
        # entry there, as in plan and review.
        return "withheld", None
    if generated:
        if not excludable(path):  # A listed path that holds code: a contradiction for a person to look at.
            raise AssistantError("gate_generated_source_path")
        return "left-out", omission_reason(config, path)
    if reason is None and not config.allows(path):
        reason = left_out(config, "gate_path_not_allowed")
        if reason is None:
            raise AssistantError("gate_path_not_allowed")
    # The reason shown is the one the packet will carry for this path.
    return ("left-out", omission_reason(config, path) or reason) if reason else ("review", None)


def require_left_out(repo: Path, revisions: tuple[str, str], path: str, config) -> None:
    """Only an ordinary file is left out: a link or submodule refuses, and so does a generated file with an
    executable mode at either revision, which is code whatever its name. No blob is read."""
    if "100755" in require_regular(repo, revisions, path) and config.generated(path):
        raise AssistantError("gate_generated_source_path")


def ignore_change_needs_review(repo: Path, revisions: set[str], head: str, path: str, config, deny_paths) -> bool:
    """Whether a changed .gitignore needs a person before the gate goes on. One that only appends ordinary patterns
    can only make more paths ignored, so it does not. The name rules decide first: a denied, private or refused
    name is never read, and still needs review."""
    try:
        outcome, _reason = name_outcome(path, config, deny_paths)
    except AssistantError:
        return True
    return outcome == "withheld" or not only_appends_patterns(repo, revisions, head, path)


def prepare_model_source(repo: Path, base: str, head: str, policy, *,
                         policy_repo: Path | None = None) -> dict | NoReviewScope:
    """Shared offline source construction; never reads a provider key or ledger."""
    rules, config = policy.document["model_review"], policy.config
    ancestor = git(repo, "merge-base", base, head)
    paths = list(filter(None, git(repo, "diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                                 "--name-only", "-z", ancestor, head, binary=True).decode().split("\0")))
    if not paths:
        raise AssistantError("empty_review_scope")
    if len(paths) > rules["max_files"]:
        raise AssistantError("gate_file_count_exceeded")
    guarded = set(paths)
    guarded.update(filter(None, git(repo, "diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                                   "--name-only", "-z", base, head, binary=True).decode().split("\0")))
    if policy.path in guarded:
        raise AssistantError("gate_policy_change_requires_review")
    profile_paths = [policy.profile_path] if policy.profile_path else []
    marker_paths = list(getattr(config, "fixture_markers", {}))
    same_source = policy_repo is None or policy_repo.samefile(repo)
    source_profile_paths = profile_paths if same_source else []
    if same_source and guarded.intersection(marker_paths):
        raise AssistantError("gate_fixture_marker_change_requires_review")
    if policy.profile_path in guarded and source_profile_paths:
        raise AssistantError("gate_profile_change_requires_review")
    if any(PurePosixPath(path).name == ".gitignore"
           and ignore_change_needs_review(repo, {base, ancestor}, head, path, config, rules["deny_paths"])
           for path in guarded):
        raise AssistantError("gate_ignore_change_requires_review")
    withhold, left = set(), set()
    for path in paths:
        outcome, _reason = name_outcome(path, config, rules["deny_paths"])
        if outcome == "withheld":
            withhold.add(path)
        elif outcome == "left-out":
            # Never read; the packet names it with the reason. Only an ordinary file is left out:
            # a link or submodule refuses here, as it does when it is inside the reviewed scope.
            require_left_out(repo, (ancestor, head), path, config)
            left.add(path)
    reviewed = [path for path in paths if path not in withhold and path not in left]
    _screen_ignores(repo, {base, ancestor}, reviewed + source_profile_paths + (marker_paths if same_source else []))
    if policy_repo is not None and (policy_repo != repo or policy.base != base):
        _screen_ignores(policy_repo, {policy.base}, reviewed + profile_paths + marker_paths)
    guard = prepare_token_guard(policy, repo)
    admit = None
    if config.related_context == "related":
        def admit(candidates: list[str]) -> set[str]:
            """Related candidates meet the same policy rules as changed files, or are left out."""
            kept = []
            for path in candidates:
                try:
                    _scope_path(path, fixture_roots=getattr(config, "fixture_roots", ()),
                                text_suffixes=config.text_suffixes)
                except AssistantError:
                    continue
                if not any(path.startswith(prefix) if prefix.endswith("/") else path == prefix
                           for prefix in rules["deny_paths"]) and config.allows(path):
                    kept.append(path)
            ignored = ignored_paths(repo, {base, ancestor}, kept)
            if policy_repo is not None and (policy_repo != repo or policy.base != base):
                ignored |= ignored_paths(policy_repo, {policy.base}, kept)
            return set(kept) - ignored

    # The builder screens the instructions, every file, each related candidate and every snippet.
    packet = build_packet(repo, base, head, config, withhold=frozenset(withhold), related_admit=admit,
                          token_guard=guard)
    withheld = packet.get("withheld", {}).get("count", 0)
    omitted = {row["path"] for row in packet["omitted"]}
    # Every changed path is accounted for exactly once: reviewed, withheld by name, or left out
    # because it cannot be reviewed or is generated. Nothing is left out unless the policy says to.
    unreviewable = {row["path"] for row in review_omissions({"omitted": packet["omitted"]})}
    if (withheld != len(withhold) or not left <= omitted
            or (unreviewable and config.unreviewable_paths != "skip-and-report")
            or len(packet["files"]) + len(omitted) != len(paths) - len(withhold)):
        raise AssistantError("scope_incomplete")
    if not packet["files"]:
        scope = _no_review_scope(rules, paths, packet, guarded, policy)
        if scope is not None:
            return scope
        raise AssistantError("empty_model_context" if omitted else "review_scope_entirely_withheld")
    return packet


def placeholder_occurrence_allowance(repo: Path, base: str, head: str, policy,
                                     policy_repo: Path | None = None) -> DeferredAllowance | None:
    """The policy's reviewed placeholder occurrences, checked at base, the merge base and head; None without any.
    A path the gate would not review by its name, or that the committed ignore rules exclude (the source's at
    base and merge base, and a separate policy repository's at its base), is never read, changed or not.
    Nothing is read here: the checks run when the screen first asks about a listed file, which is after the
    gate's guards on names, file count and rule files have passed."""
    rules = policy.document["model_review"]
    entries = rules.get("placeholder_credential_occurrences") or []
    if not entries:
        return None
    key = digest(canonical({"entries": entries, "base": base, "head": head, "policy": policy.sha256,
                            "policy_repo": None if policy_repo is None else str(policy_repo)}))
    return DeferredAllowance({entry["path"] for entry in entries}, key,
                             lambda: _built_allowance(repo, base, head, policy, policy_repo, entries))


def _built_allowance(repo: Path, base: str, head: str, policy, policy_repo, entries) -> OccurrenceAllowance:
    rules = policy.document["model_review"]

    def named(path: str) -> bool:
        try:
            return name_outcome(path, policy.config, rules["deny_paths"])[0] == "review"
        except AssistantError:
            return False

    ancestor = git(repo, "merge-base", base, head)
    candidates = sorted({entry["path"] for entry in entries if named(entry["path"])})
    try:
        ignored = ignored_paths(repo, {base, ancestor}, candidates) if candidates else set()
        if candidates and policy_repo is not None and (policy_repo != repo or policy.base != base):
            ignored |= ignored_paths(policy_repo, {policy.base}, candidates)
    except (AssistantError, OSError, ValueError):
        ignored = set(candidates)  # the ignore rules could not be read: nothing listed is read
    readable = set(candidates) - ignored
    return build_allowance(repo, (("base", base), ("merge_base", ancestor), ("head", head)), entries,
                           policy.config, readable.__contains__)


def _no_review_scope(rules: dict, paths: list[str], packet: dict, guarded: set[str], policy) -> NoReviewScope | None:
    """The explicitly classified no-review outcome, or None. Only under the policy's own opt-in, after every
    identity, policy, privacy, name and entry check has run; only when every changed path was left out as
    outside allow_paths with nothing withheld; never when a governance rule file changed in either comparison."""
    if rules.get("out_of_scope_ranges", "block") != "not-applicable":
        return None
    omitted = {row["path"]: row["reason"] for row in packet["omitted"]}
    governance = {policy.path, policy.profile_path, *getattr(policy.config, "fixture_markers", {})} - {None}
    if (not paths or packet.get("withheld", {}).get("count", 0) or set(omitted) != set(paths)
            or len(omitted) != len(paths) or any(reason != "outside_allowlist" for reason in omitted.values())
            or any(PurePosixPath(name).name == ".gitignore" or name in governance for name in guarded)):
        return None
    manifest = [{"path": path, "reason": omitted[path]} for path in sorted(paths)]
    return NoReviewScope(changed=len(paths), manifest_sha256=digest(canonical(manifest)))


def generated_listing(repo: Path, head: str, paths: list[str], config) -> dict:
    """The generated files left out, by name and size at head or as deleted, for a person to check: none was
    read or reviewed. Sizes come from the tree; names are screened as local output screens them."""
    listed = sorted(paths)[:GENERATED_LISTED]
    sizes = {}
    for entry in filter(None, git(repo, "--literal-pathspecs", "ls-tree", "-l", "-z", head, "--", *listed,
                                  binary=True).split(b"\0")):
        meta, name = entry.split(b"\t", 1)
        sizes[name.decode()] = int(meta.split()[3])
    rows = [{"path": local_name(path, config.extra_sensitive_patterns),
             **({"bytes": sizes[path]} if path in sizes else {"deleted": True})} for path in listed]
    return {"count": len(paths), "paths": rows,
            **({"not_listed": len(paths) - len(listed)} if len(paths) > len(listed) else {})}


def _check_retained_audit(state_dir: Path) -> None:
    """The retained audit, read only. Absent is a fresh state folder, and nothing is created. Anything else must
    be an ordinary file that verifies and holds no open reservation; a link, dangling or not, is not absence."""
    path = regular_path(Path(state_dir) / "audit.sqlite")
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return
    except OSError as exc:
        raise AssistantError("gate_audit_unavailable") from exc
    if not stat.S_ISREG(info.st_mode):
        raise AssistantError("gate_audit_unavailable")
    try:
        with Ledger(path, read_only=True) as ledger, ledger.transaction():
            ledger.verify()
            held = bool(ledger.open_reservations())
    except Exception as exc:
        raise AssistantError("gate_audit_unavailable") from exc
    if held:
        raise AssistantError("unreconciled_model_usage")


def _not_applicable_report(base: str, head: str, policy_sha256: str, scope: NoReviewScope) -> dict:
    report = {"schema_version": 1, "mode": NOT_APPLICABLE_MODE, "verdict": "NOT_APPLICABLE",
              "reasons": ["nothing_in_scope"], "base": base, "head": head, "policy_sha256": policy_sha256,
              "scope": {"changed": scope.changed, "outside_allow_paths": scope.changed, "reviewed": 0},
              "coverage_complete": False, "manifest_sha256": scope.manifest_sha256,
              "evaluation_sha256": _evaluation_digest(base, head, policy_sha256, scope.manifest_sha256),
              "merge_authority": False, "deployment_authority": False,
              "summary": "No changed file is in this policy's scope, so nothing was reviewed. Not a review or a pass.",
              "outcome_class": "not_applicable"}
    report["report_hash"] = digest(canonical(report))
    validate_model_report(report)
    return report


def prepare_model_request(policy, packet: dict, *, source_repo: Path | None = None,
                          token_guard: TokenGuard | None = None) -> tuple[str, dict, str]:
    """Bind screened source to the exact wire body; credentials stay out of hashes."""
    config = policy.config
    schema, system = review_schema(), knowledge_instructions(config.instructions(), packet)
    guard = token_guard or prepare_token_guard(policy, source_repo)
    if guard is not None:
        guard.recheck(packet, system)
    shape = request_shape(config, system, packet, schema)
    request_hash, body = request_identity(*shape)
    key = os.environ.get(config.key_name, "")
    if key and any(_contains_key(value, key) for value in (packet, shape[0], shape[2])):
        raise AssistantError("gate_key_in_source_context")
    if len(body) > policy.document["model_review"]["max_request_bytes"]:
        raise AssistantError("gate_request_bytes_exceeded")
    return request_hash, schema, system


def model_gate(repo: Path, base: str, head: str, policy_path: str, policy_pin: str, state_dir: Path,
               *, environment=None, transport=None, expected_request_hash: str | None = None) -> dict:
    """Ordinary CLI/CI gate: policy is always pinned at the source base."""
    return _evaluate_model_gate(repo, base, head,
                                lambda source: (load_model_policy(source, base, policy_path, policy_pin), source),
                                state_dir, environment=environment, transport=transport,
                                expected_request_hash=expected_request_hash)


def _evaluate_model_gate(repo: Path, base: str, head: str, policy_loader, state_dir: Path,
                         *, environment=None, transport=None, expected_request_hash: str | None = None) -> dict:
    """Evaluate all policy rules before approving/reserving one exact request.

    Caller-retained state is mandatory. Environment metadata is trusted caller
    wiring, never PR text. The provider reads ONLY its named process variable.
    No retry or fallback occurs, including after missing usage or a timeout.
    """
    report = _blank_report()
    ledger_path, reservation, replied = None, None, False
    occurrences = ExitStack()  # the policy's reviewed placeholder occurrences, for this run only
    try:
        revision(base)
        revision(head)
        report.update(base=base, head=head)
        repo = regular_path(repo)
        if resolve(repo, base) != base or resolve(repo, head) != head:
            raise AssistantError("gate_revision_mismatch")
        _context(repo, base, head, os.environ if environment is None else environment)
        if state_dir is None:
            raise AssistantError("gate_state_directory_required")
        policy, policy_repo = policy_loader(repo)
        report["policy_sha256"] = policy.sha256
        rules, config = policy.document["model_review"], policy.config
        occurrences.enter_context(allowance_in_effect(
            placeholder_occurrence_allowance(repo, base, head, policy, policy_repo)))
        packet = prepare_model_source(repo, base, head, policy, policy_repo=policy_repo)
        if isinstance(packet, NoReviewScope):
            # The policy's own opt-in, after every check above. No key, transport, reservation or receipt;
            # a supplied request hash cannot match a request that is never made.
            if expected_request_hash is not None:
                raise AssistantError("gate_request_hash_mismatch")
            _check_retained_audit(Path(state_dir))
            return _not_applicable_report(base, head, policy.sha256, packet)
        not_reviewed = sum(row.get("count", 1) for row in review_omissions(packet))
        if not_reviewed:
            # A count only, of every changed file left out of the review: private ones withheld by
            # name and ones that cannot be reviewed. Names stay in local output. Coverage is never
            # complete here.
            report["coverage"] = {"complete": False, "withheld": not_reviewed}
        generated = [row["path"] for row in packet["omitted"] if row["reason"] == GENERATED_REASON]
        if generated:
            # Outside the review's scope, as in the configuration, so they leave coverage as the other files
            # leave it; named, with their sizes, because none was read. Private names are never among them.
            report["generated_excluded"] = generated_listing(repo, head, generated, config)
        # Keys are first accessed here, after identity, scope and screening.
        token_guard = prepare_token_guard(policy, repo)
        request_hash, schema, system = prepare_model_request(policy, packet, source_repo=repo, token_guard=token_guard)
        if expected_request_hash is not None and request_hash != expected_request_hash:
            raise AssistantError("gate_request_hash_mismatch")
        report["request_sha256"] = request_hash
        ledger_path = regular_path(Path(state_dir) / "audit.sqlite")

        def counts(usage) -> dict:
            return {"input_tokens": usage.input_tokens, "output_tokens": usage.output_tokens}

        def reported(identifier: str, usage) -> None:
            # The usage that settled the call, and its reservation: also when the answer is refused next.
            nonlocal reservation
            reservation = identifier
            report["usage"] = counts(usage)

        result, reservation = call_model(
            packet, config, ledger_path, schema, system, network_approved=True,
            approved_packet_hash=packet["packet_hash"],
            policy_approval=PolicyRequestApproval(policy.sha256, request_hash), transport=transport,
            token_guard=token_guard, repo=repo, on_usage=reported,
        )
        replied = True  # from here on, a stop is about the reply, not the change
        report["usage"] = counts(result)  # also the one count of a reply that gave only one
        if result.input_tokens is None or result.output_tokens is None:
            raise AssistantError("unreconciled_model_usage")
        key = os.environ.get(config.key_name, "")
        if key and key in result.text:
            raise AssistantError("gate_provider_echoed_key")
        try:
            data = reply_json(result.text)
        except ValueError as exc:
            raise AssistantError("review_json_invalid") from exc
        if key and _contains_key(data, key):
            raise AssistantError("gate_provider_echoed_key")
        if config.control_character_paths:  # A quote of a listed file shows its controls as it was sent them.
            data = render_controls(data)
            if key and _contains_key(data, key):  # The escapes it writes can complete the key.
                raise AssistantError("gate_provider_echoed_key")
        unseen = Waiting()  # A hidden character in a reply is refused after its other checks.
        validate_review(data, packet, config=config, waiting=unseen)
        if token_guard is not None:
            screen_review_output(data, token_guard.snapshot)
        unseen.release()
        findings = [{"severity": finding["severity"], "file": finding["path"],
                     "line": finding["line"], "claim": finding["claim"],
                     "evidence_status": "source-reference-validated-not-reproduced"}
                    for finding in data["findings"]]
        # Put into the report only when every finding has its identifier: a refusal on the way
        # leaves a report that says BLOCKED and why, and never one that fails its own schema.
        report["findings"] = [{**finding, "id": finding_identifier(request_hash, index, finding)}
                              for index, finding in enumerate(findings)]
        report["verdict"] = "FAIL" if any(f["severity"] in rules["blocking_severities"]
                                          for f in data["findings"]) else "PASS"
        if report["verdict"] == "FAIL":
            report["reasons"] = ["gate_blocking_findings"]
    except AssistantError as exc:
        code = exc.code if re.fullmatch(r"[a-z][a-z0-9_]{0,80}", exc.code) else "gate_failed"
        report["reasons"] = [code]
        if replied:
            report["outcome_phase"] = "reply"
        status = exc.public_details.get("http_status")
        if code in HTTP_ERROR_CODES.values() and type(status) is int and 100 <= status <= 599:
            report["reason_details"] = [{"code": code, "http_status": status}]
    except Exception:
        # A malformed input, provider transport, audit or output failure never
        # returns success or exposes exception strings/paths/source/credentials.
        report["reasons"] = ["gate_input_or_audit_unavailable"]
    finally:
        occurrences.close()
    if ledger_path is not None and ledger_path.exists():
        try:
            with Ledger(ledger_path, read_only=True) as ledger, ledger.transaction():
                ledger.verify()
                held = sum((Decimal(row["reserved"]) for row in ledger.open_reservations()), Decimal(0))
                report["spend"]["reserved_usd"] = str(held)
                if reservation:
                    row = ledger.db.execute("SELECT actual FROM reservations WHERE id=?", (reservation,)).fetchone()
                    report["spend"]["actual_usd"] = row[0] if row else None
                if ledger.open_reservations():
                    report.update(verdict="BLOCKED", reasons=sorted(set(report["reasons"] + ["unreconciled_model_usage"])), findings=[])
        except Exception:
            report.update(verdict="BLOCKED", reasons=["gate_audit_unavailable"], findings=[])
    if "reason_details" in report and report["reason_details"][0]["code"] not in report["reasons"]:
        del report["reason_details"]
    if report["verdict"] != "BLOCKED":
        report.pop("outcome_phase", None)
    report["outcome_class"] = model_outcome_class(report["verdict"], report["reasons"], report.get("outcome_phase"))
    report["report_hash"] = digest(canonical(report))
    validate_model_report(report)
    return report
