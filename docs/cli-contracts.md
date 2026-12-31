# CLI exit codes and output contracts

Use finledgerpoli in scripts through documented JSON records and exit codes. Its command is `finassist`; global options precede the subcommand.

Use `finassist --help` and `finassist COMMAND --help` for argument syntax. Global options include `--config` and `--audit-dir`. Do not parse human prose,
error messages or dashboard console URLs as structured records.

| Exit | Meaning |
| --- | --- |
| `0` | Command completed or its deterministic check passed. A completed review/evaluation can still contain findings or unknown professional validity. Offline review does not satisfy model-review readiness. |
| `1` | A deterministic check failed, publication findings were found, readiness was blocked or GitHub protection inspection found issues. Inspect the JSON result. |
| `2` | Refused operation, invalid input/configuration or handled operational error. Structured runtime errors go to stderr; argument-parser errors instead use argparse's human-readable usage text. |

`--help` and `--version` exit 0 with human-readable stdout. Interrupts/signals and
unexpected interpreter/host failures are outside this normalized contract; do not
interpret absence of a result as success. Dashboard exits 0 after a handled
keyboard shutdown. Starting it is not a readiness check.

A **receipt** is a saved record that binds an action and its outcome to hashes; this technical term appears in JSON field names and command flags. Readiness means the configured prerequisites for human review are satisfied.

## Human gate summaries

When `gate run` or `ci gate` produces a report, stderr shows the headline,
gate name, explanation, next action and responsible role. Coverage follows
when available. An unfamiliar stop reason or a conflict between the verdict
and its reasons gives **Checks incomplete** or **Review incomplete**.
An incomplete review shows no finding count.

An incomplete outcome takes precedence over any refusal. For a `refused`
outcome, the summary says **Review stopped at a limit** or
**Checks stopped at a limit** only when every reason is a limit listed
below. The first limit supplies the hint for the **review operator or budget owner**.
If any other policy rule also stopped the run, the summary says
**Reviewer decision required** and uses the first non-limit reason's hint.
Run `finassist explain CODE` to read the guidance offline.

| Reason code | Setting or limit to check |
| --- | --- |
| `packet_limit_exceeded` | `max_packet_bytes` |
| `gate_request_bytes_exceeded` | `max_request_bytes` |
| `gate_file_count_exceeded` | `max_files` |
| `file_limit_exceeded` | `max_file_bytes` or `fixture_max_file_bytes` for qualifying fixtures |
| `packet_file_count_limit` | 2,000 changed paths. Split the range into smaller ranges. |
| `run_budget_exceeded` | `max_run_usd` |
| `daily_budget_exceeded` | `daily_budget_usd` |
| `monthly_budget_exceeded` | `monthly_budget_usd` in the review configuration |
| `ci_check_budget_exceeded` | `max_steps` and `max_check_seconds` |

The summary leaves the verdict, status, `outcome_class`, report and exit
code unchanged. Keep stderr separate from stdout. Use the JSON on stdout,
saved report and exit code for automation.

## Encoding, streams and artifacts

Normal structured output is UTF-8, one JSON object per line, terminated by LF.
An invocation can emit several objects: parse each line rather than treating all
stdout as one JSON document. Progress/result records may precede a later error.
Check the exit status and expected final artifact; a partial stdout stream is not
completion. Keys may be added compatibly; consume named keys rather than ordering.
Hash-bound artifact schemas are stricter and carry their own schema/version checks.

`--output` writes the full result privately when that command supports it. Where
listed below, stdout still contains a saved record or summary. Without `--output`, the
full result goes to stdout, followed by any summary. Audit export is JSON Lines;
render writes escaped HTML. Artifact paths and source-bearing results can contain
private information: keep them local and do not paste full outputs into public issues.

Handled runtime refusals use this stderr shape:

```json
{"status":"error","code":"network_not_approved"}
```

Handled input/OS/database classes use `{"status":"error","code":"invalid_input","kind":"ValueError"}`
with the actual stable exception class. The code family/keys are the contract;
raw provider errors, secrets and private paths are not included. A nonzero exit
can follow a mutation or uncertain provider call: inspect audit/state before retrying.

Some refusals add bounded fields beside `code`. These are option names, numbers and
booleans, never values, paths or contents:
- limit errors (`invalid_limit`, `invalid_evidence_age`, `invalid_cost_limit` and
  `invalid_fixture_limit`) add `option` and the allowed `minimum`, plus `maximum`
  where there is one;
- `file_limit_exceeded` adds the `limit` and the file's `bytes`;
- `provider_prices_required` adds `missing`, the price fields that are still zero;
- `network_not_approved` adds `allow_network` (the configuration) and
  `allow_network_flag` (the command's `--allow-network`), so you can see which is missing;
- a changed path refused by its name in `plan` adds `refused_count`, how many were refused;
- `packet_limit_exceeded` from `plan` adds the `limit` and the packet's `bytes`.

Scripts should key on `code`; more detail fields may be added.

`plan` and `watch` may also add a `local` object for the person at this machine. It can
name repository paths: `refused_paths` lists each refusal code with its `count` and up to
20 `paths`, `path` names the file a read refusal concerns, and `config_warnings` lists
settings with no effect. A name that fails screening shows as `[redacted]`. `local` is
never written to the audit log, a packet or a report; keep it out of public issues.

Every handled error record also carries a `hint`: fixed, packaged text for its code, never
derived from the run. Its wording may change between releases; the code does not. Run
`finassist explain CODE` for the full entry, or `finassist explain --list` for every code.

## Commands

The fields below name the result's integration surface; nested full artifact
contracts are in the linked guides and implementation. An ellipsis in prose
means other documented/context-specific fields can exist, not a literal JSON value.

| Command | JSON/result shape and streams | Normal exits |
| --- | --- | --- |
| `config` | `config schema --kind NAME` prints one installed document schema as a JSON object (default: configuration), without reading configuration, writing state or fetching a schema. `config migrate --dry-run` returns `{changed, source_sha256, diff, written: false, backup: null}` without writes. A non-dry run applies only supported key renames after validation, with exact original bytes in a timestamped backup; unchanged files remain byte-identical. | 0, 2 |
| `gate` | `gate run` writes a version-1 model component report at required new `--output`; stdout `{verdict, report_hash}`. Explicit v2 pinned base policy and private retained `--state-dir` required. Verdict PASS/FAIL/BLOCKED (or NOT_APPLICABLE, a separate document, when the policy opts in with `out_of_scope_ranges`), reasons, structured advisory findings, source/policy/request hashes, usage and spend. `outcome_class` names the kind of stop: `pass`, `fail`, `refused` (a rule stopped the change), `incomplete` (the review did not run to a result; a stop while validating the model's reply carries `outcome_phase: reply`) or `not_applicable`; exit codes are unchanged. Unknown usage stays reserved. Summary/Action outputs omit raw provider text. See [pre-merge gate](pre-merge-gate.md). | 0 PASS or NOT_APPLICABLE, 1 FAIL, 2 BLOCKED/error |
| `ci` | `ci gate` returns a version-1 deterministic-check report: status, exact policy/source/plan/configuration hashes, required/completed counts, model-review status and blockers, `outcome_class` (pass, fail, refused or incomplete) and each failed check's cause in `failed_check_causes`; a failed run is `fail` only when every failed check exited nonzero. With `--output`, stdout is `{output, status, report_hash}`. Reads a pinned base policy, not workspace config. See [CI gates](ci-gates.md). | 0, 1, 2 |
| `guide` | Without a topic: readable topic list; add `--json` for stdout `{topics: [{topic, title}]}`. With a topic: bundled UTF-8 Markdown, not JSON. No config, state writes or network. Unknown topics return `unknown_guide` on stderr. | 0, 2 |
| `status` | stdout `{schema: "finassist.run-status-report/1", call, responding, seconds_since_update, state_dir_source}`. `call` is null before any model call, otherwise the state folder's `run-status.json`: `run_id`, `command`, `provider`, `model`, `state` (`running`, `completed`, `failed`, `stalled` or `interrupted`), `phase`, `code`, `billing` (`unknown` until the call's charge is settled), `started_at`, `updated_at`, `last_activity_at`, `elapsed_seconds`, `idle_seconds`, `bytes_received`, `input_tokens`, `output_tokens` and `status_write_seconds`. `responding` is false when a running call has not rewritten the file for several intervals, so its process ended without recording an outcome; null when no call is running. `--format text` prints a short summary instead. Reads only: no configuration, audit entry, network call or new file. A file that is not one finassist wrote is refused with `run_status_invalid`. | 0, 2 |
| `state` | `state status`: stdout `{schema_version: 1, mode: "state-report", state_dir, state_dir_source, moved_from?, exists, stores, unknown, unknown_more, user?, total_bytes}`. `state_dir_source` names the rule that chose the folder (`audit_dir`, `state_dir`, `config`, `repository` or `working_directory`); `moved_from` is the folder the command used before that rule, when it still holds a spending ledger. Each store has `name`, `kind` (`database`, `folder` or `file`, the last for `run-status.json`) and `bytes`; a database has `tables` with row counts, a folder has `files`; `oldest` and `newest` where they are known; `error` with the exception class for a store that cannot be read; `side_files: "unreadable"` when a database's journal or write-ahead file could not be used. `unknown` lists other names in the folder (at most 50). `user` has the per-user configuration and cache folders unless `--no-user`. Without `--state-dir`, the folder follows the same rule as every other command. Reads only: it creates and changes nothing, writes no audit entry and makes no network call. `state clean` is a dry run unless `--apply`: stdout `{schema_version: 1, mode: "state-clean", applied, state_dir, state_dir_source, removable, removed, kept, removable_bytes, removed_bytes, audit?, error?}`. It removes only configuration backups beyond the newest `--keep-backups` (default 10) of each kind, in `config-backups/` (named by the SHA-256 of their content) and beside `--config` (named `<file>.backup-<UTC time>`), any other name being kept and not counted, and this tool's own temporary leftovers older than `--older-than` hours (default 24), unless `--no-temp`; every other store is listed under `kept` with its reason. A dry run writes nothing. `--apply` first verifies the audit chain and records the command's start, removes nothing when either fails, and then records counts and bytes; a removal that fails, or a record that fails once removal has begun (`audit: "failed"`), exits 1. It follows no link, nor on Windows a junction or other reparse point, and removes an entry only while it is the one listed. | 0, 1, 2 |
| `init` | Plain init writes detected offline configuration and prints the proposal described below; `--template` retains `{created: string, network_enabled: false}`. A paid provider needs `--input-usd-per-million` and `--output-usd-per-million`, or it refuses with `provider_prices_required`. With `--detect`, stdout is a version-1 proposal `{schema_version, mode: "init-detect", head, config, gate_policy_draft, gate_policy_missing: [field], tests: [{argv, confidence, evidence}], private_paths: {count, examples}, evidence, warnings, purpose_choices, source_detected, commands_run: [], written}`. `gate_policy_draft` is a version-2 gate policy without the fields named in `gate_policy_missing`, which is empty once the provider options are given. Nothing from the repository is run, and only committed revisions are read. `--write` also writes the proposed configuration; only the exact untouched output of plain init can be refined once, with `replaced_initial_config: true` and a local recovery copy. Other existing files refuse. Setup reports `local_ignore`; empty repositories have no source allowance or invented head. | 0, 2 |
| `explain` | `explain CODE` (or a pasted error record): stdout `{code, area, summary, fix, see, docs?, guide?}`. `explain --list [--area AREA]`: stdout `{count, codes: [{code, area, summary}]}`. `--format text` prints the same as plain ASCII text. No configuration, state writes or network. An unknown code returns `unknown_error_code` with close `suggestions`, and arguments explain can't read return `explain_arguments_invalid`; no argument is ever echoed, even in a usage error. A retired code's entry adds `retired` with the release that retired it. | 0, 2 |
| `doctor` | `--format text` prints the same report as plain text for a person, on every route below except `--fix`, which keeps its JSON output; JSON is the default and the contract, and the exit codes are the same. stdout health object with a CLI-only `environment` section (Git, local paths, key-use table and blockers/warnings; see [providers](providers.md#installation-and-key-diagnostics)): version/runtime/provider metadata, network/key-presence booleans, recipes/profile, deprecated keys, cached `updates` and private-state warning. `config_source` is `file` or `defaults`, and `config_warnings` lists settings with no effect, each with a `code` and `hint`. Explicit `--check-updates` requests one fixed PyPI check when configuration permits network; failures remain `not checked`. Explicit `--fix` preflights safe reversible local migrations without network; combining it with `--check-updates` refuses. With `--policy` (read at base) or `--policy-file` (a file on this machine, which authorizes nothing), plus `--repo --base --head` and optional `--policy-sha256`, stdout is instead a version-1 gate preflight: `{schema_version, mode: "gate-preflight", status: "ready"/"blocked"/"not_applicable", base, head, policy, blockers, warnings, paths, coverage_complete, request, provider, environment, network_used: false, key_value_read: boolean, key_values_returned: false, ledger_opened: false, next_step, remedies}`, where `policy.source` is `base` or `working-tree`. `status` is `not_applicable` (exit 0) when the policy sets `out_of_scope_ranges: "not-applicable"` and every changed file is outside `allow_paths`; the report then adds `not_applicable: {changed, outside_allow_paths, reviewed: 0}` and `coverage_complete: false`, and the gate reports NOT_APPLICABLE, which is not a review or a pass. Each blocker has a `code` and `hint`. Each path is `included`, `refused` or `unchecked`; an unchecked path's contents are not read. Path refusals are grouped by code with a `count` and example `paths`. `remedies` lists, for each blocker that has a mechanical fix, its `code` and `options`. Each option names the `document` to edit (`configuration` or `gate policy`), its `effect` besides clearing the blocker (`sends_more`, `spends_more`, `leaves_files_out` or `none`) and its `changes`: each a `setting`, its `pointer` (where the setting is in the document, as a JSON Pointer such as `/model_review/max_request_bytes`), and a `value`, an `at_least` bound, paths to `add`, or `needs_value` where only the user knows the value. No remedy grants `allow_network`, `allow_partial_review` or `allow_local_readiness`. A remedy is a proposal: `doctor` never edits a file, and a blocker that needs a decision has none. Changed paths are named only in this local output, as `[redacted]` when a name fails screening. It cannot be combined with `--fix`, `--check-updates` or `--state-dir`; `--config` adds its key uses alongside the policy without overriding gate settings. See [pre-merge gate](pre-merge-gate.md). With `--repo --base --head` but no `--policy` or `--policy-file`, stdout is instead a version-1 configuration preflight for `--config` (or the defaults): `{schema_version, mode: "config-preflight", status, base, head, config: {source, config_hash}, blockers, warnings, paths, coverage_complete, packet, request, provider, environment, network_used: false, key_value_read: boolean, key_values_returned: false, ledger_opened: false, next_step, remedies}`, with `remedies` as in the gate preflight; it cannot be combined with `--fix`, `--check-updates` or `--state-dir`. See [configuration](configuration.md#checking-a-range-first). Without a range, `evidence` reports saved check records and workflow plans in the audit ledger (`--state-dir`, `--audit-dir` or `.finassist`), and `config_warnings` adds `evidence_configuration_changed` when any were recorded under another configuration hash. | 0, 1 (environment blockers or preflight blocked), 2 |
| `update` | `update [status] [--json]` emits cached status: installed/latest versions, `checked_at`, `stale`, reason, user setting/environment override, install method, exact `upgrade_command`/`upgrade_argv`, execution availability and `automatic_installs: false`. Missing latest is null. No network/installer/audit writes. `--dry-run` previews the same command; omit project `--config`. Incompatible status/install flags refuse. | 0, 2 |
| `update --yes` | Explicit package manager with metadata audit; stdout `installer-succeeded`/`installer-failed`, installer exit code, command/method and restart flag, with configuration/evidence migration flags false. Unsupported/editable installs refuse. Timeout returns `upgrade_outcome_unknown_inspect_installation` and retains an open audit run. No retry/fallback or captured installer output. | 0, 1, 2 |
| `demo` | result `{status, data_class: "synthetic", checks: array, counterexamples_detected: array, model_called: false, trade_execution: false, qualification, tax_example}`. | 0, 1, 2 |
| `triage` | Offline `validate` binds a supplied result to an exact request and caller-pinned model manifest. `evaluate` calculates separate real/synthetic routing metrics from independent request/gold/prediction collections; missing or invalid predictions remain misses. Required new private `--output`, no overwrite; stdout `{report_hash, advisory_only: true, default_matrix_required: true, model_called: false}`. No config, model, execution or implicit audit. See [advisory triage](triage-contract.md). | validate: 0 recommend, 1 abstain/invalid action, 2 input error; evaluate: 0 completed calculation, 2 error, never accuracy certification |
| `plan` | outgoing request artifact with `schema_version: 2`, base/head/merge-base hashes, profile/path policy, files, omissions and `packet_hash`; stdout summary `{packet_hash, output, triage}`, plus `withheld_paths` (local names only) when `private_paths` is `skip-and-report` and private paths were withheld, and `config_warnings` when a setting has no effect, and `warnings: [{code: "empty_review_scope", hint}]` when the range changes no files (still exit 0); the artifact then carries `withheld: {count, reason}` and never their names. | 0, 2 |
| `workflow` | `plan`/`preflight` bind and inspect plans; `run`/`resume` execute approved checks; `status`/`reconcile`/`retry`/`cancel`/`abandon` inspect and manage durable state. See [workflow plans](workflow-plans.md) and [execution](workflow-execution.md). | 0, 1, 2 |
| `workflow plan` | separate version-1 plan binding template, methodology, recipes, packet and configuration hashes; writes the plan privately and emits `{output, plan_hash, status: "plan-bound"}`. No execution. See [workflow plans](workflow-plans.md). | 0, 2 |
| `workflow resolve` | Writes a new private directory with `config.json`, `template.json` and `resolution.json`; stdout `{directory, resolution_hash, config_hash, template_hash, execution_authorized: false}`. Local pinned packs only, with no activation or execution. See [workflow packs](workflow-packs.md). | 0, 2 |
| `workflow preflight` | `{schema_version: 1, status: "preflight-passed"/"blocked", plan_hash, head, blocking_reasons, required_recipes, execution_authorized: false, merge_authority: false, deployment_authority: false, qualification}`. With `--output`, writes the full result and emits `{output, plan_hash, status}`. No execution or readiness claim. | 0, 1, 2 |
| `workflow run` | First stdout `{workflow_run_id, status: "created"}`, then a durable run report with `status`, `recorded_status`, IDs/hashes, steps, successful `check_records`, blockers and no merge/deployment authority. Requires exact `--approve-plan`; default container runner, local requires opt-in. `--max-steps` bounds work; `paused` is exit 0, not completion. | 0, 1, 2 |
| `workflow resume` | Same final run report, using stored plan/packet/backend and current exact configuration. Reuses verified completed artifacts; unknown attempts are held. A cancelled or abandoned run exits 1 with `workflow_run_cancelled` or `workflow_run_abandoned`: it did not complete. | 0, 1, 2 |
| `workflow status` | With `--run-id`: historical run report with artifact verification. Without: `{schema_version: 1, artifacts_verified: false, workflows: [{workflow_run_id, status, plan_hash}]}`. No recipe/model execution. Unresolved/blocked single-run reports exit 1. | 0, 1, 2 |
| `workflow timeline` | Version-1 metadata-only historical report with run/plan/source identities, verified snapshot anchor, bounded transition page, dependency blockers and `report_hash`. No configuration load, artifact verification or actions. With `--output`, stdout is `{output, report_hash}`. See [timelines](workflow-timelines.md). | 0, 2 |
| `workflow reconcile` | Run report after exact attempt approval plus either exact saved artifact approval or explicit cleanup confirmation. Cleanup confirmation records failure, never passing evidence. | 0, 1, 2 |
| `workflow retry` | Run report after returning an approved failed attempt to pending. Requires the plan hash and attempt ID; no execution or implicit resume. | 0, 1, 2 |
| `workflow cancel` | Run report after closing an approved pending/failed run. Refuses active/unknown attempts; preserves artifacts and audit. | 0, 1, 2 |
| `workflow abandon` | Run report from the audit ledger, with `status: "abandoned"`, after closing an unfinished run whose own files are missing or changed. Needs `--approve-plan` (the plan hash recorded in the ledger) and, for an interrupted step, `--confirm-cleanup`. Refuses a readable run; deletes nothing. | 0, 2 |
| `watch` | one stdout `{head, triage, network_called: false}` record initially, then one for each observed committed-head change, within configured iteration bounds. | 0, 2 |
| `review` | full report: `schema_version` (3), `status`, `packet_hash`, `head`, provider, findings and qualification; offline includes triage and no model claim. Remote adds model/review evidence metadata. Stdout summary `{output, status}`. Findings do not change the exit status to 1. | 0, 2 |
| `propose` | full `{artifact: {head, patch, summary}, approval_hash, reservation, applied: false, audit_receipt}`; stdout `{output, status}`. No patch is applied. | 0, 2 |
| `apply` | stdout saved patch record with `patch_hash`, head and changed paths/recovery metadata. Exact artifact hash approval required. | 0, 2 |
| `rollback` | stdout `{rolled_back: patch_hash, paths: array}` after guarded restoration. | 0, 2 |
| `check` | full `{receipt, output, snapshot}`; stdout saved record includes `passed`, exit code, timeout/output/cleanup/isolation metadata, head, config and snapshot hashes. A command failure and cleanup failure both prevent a pass. | 0, 1, 2 |
| `finance-check` | kind-specific deterministic result: cash/weights have `passed` and reconciliation fields; observation has `passed`, `issues`, `decision_time` and qualification; tax has estimated arithmetic/rates and qualification, without a `passed` requirement. | 0, 1, 2 |
| `audit` | stdout `{events_verified: integer, unresolved: array, incomplete_runs: array, unfinished_workflows: array}`, plus `reconciled_runs` and `abandoned_workflows` when any exist. Optional export writes verified event JSON Lines. `audit close-run --run RUN_ID --command NAME` first records an unfinished run's outcome as unknown and adds `closed_run: {run_id, command, outcome: "unknown"}`; it changes no reservation. Exit 0 does not mean reservations/runs are resolved. | 0, 2 |
| `reconcile-budget` | same summary shape as audit after settling the named reservation with your actual USD charge. | 0, 2 |
| `placeholder-occurrence` | `placeholder-occurrence --revision COMMIT --path FILE --line N` reads one committed YAML file and prints `{path, revision, line, entry: {path, occurrence_sha256}, qualification}` for the one credential-named mapping value on that line, never the value or any key. It refuses a line with no such value or one it cannot bind exactly, a known secret format, a file outside the supported YAML subset, a file the commit's ignore rules exclude (before reading it), and a run without PyYAML 6.0.5. Reads one committed file; no configuration, network, state or audit entry. | 0, 2 |
| `render` | writes escaped HTML; stdout `{output: string}`. | 0, 2 |
| `sarif` | `sarif INPUT --output FILE [--expect-head SHA]` writes a SARIF 2.1.0 log from a model-gate report (its schema and own hash checked first) or from the JSON `scan` printed (its whole shape checked); stdout `{output, results}`. Gate findings keep their severity (critical and high become `error`, medium `warning`, low and info `note`), file, line and claim, and their request-bound id as trace metadata, not a fingerprint; the verdict and its reasons are tool notifications. `--expect-head` takes a full commit SHA and refuses a gate report for any other head, and scan output, which names none (`sarif_head_mismatch`). Only a regular file of at most 8 MB is read, as strict JSON nested at most 64 levels. Reads one local file and writes a new one; no configuration, network or audit entry. | 0, 2 |
| `scan` | stdout `{files: integer, findings: [{path, code}], passed: boolean, qualification}`. Supplementary tracked-file scan, not a confidentiality proof. | 0, 1, 2 |
| `evaluate` | Exactly one of `--suite` or `--history-suite`. Synthetic: stdout `{suite_hash, provider}` first; full evaluation artifact, then `{output, model_quality_measured: false}`. History: stdout `{suite_hash, trials, mode}`; schema2 `history-evaluation` artifact with frozen source identities, held-out targets and per-trial status/findings/cost/time. The approved history hash binds trial count. Offline by default; live history needs pinned case policies, exact approval and `--allow-network`. BLOCKED stops later trials and exits2 with retained journal/output. Independent scoring is separate. | 0, 2 |
| `report` | Offline private Markdown table from a validated model gate report and optional local `--adjudications`; stdout contains only `{report_hash, written, advisory_only}`. `report trace --expect-head SHA` takes a full commit SHA and refuses a report for any other head (`trace_head_mismatch`) before writing the trace; the command's own local audit record is kept as for any command. New output paths only; no posting or execution. | 0, 2 |
| `score` | `--report` plus optional `--adjudications` returns request/report-bound disposition counts and completeness, not accuracy/recall; incompatible evaluation flags refuse. Original synthetic result retains `{evaluation_hash, counts, case_recall, negative_control_false_alarm_rate, complete, qualification}`. History adds per-case severity-weighted recall, target-set/false-alarm agreement, confirmed target hits and dollars/seconds per hit; incomplete or unknown metrics are null. `--compare` requires `--compare-labels` and two completely adjudicated, source/ground-truth-matched history evaluations; reports overlap plus each score. See evaluation guide for finding labels and external envelopes. | 0, 2 |
| `evidence` | see action table below; stdout one evidence record. | 0, 2 |
| `export-kit` | stdout `{directory, templates: array, installed_into_host: false}`; writes a new private directory only. | 0, 2 |
| `verify-gate` | `{status: "blocked"/"eligible-for-human-review", head, blocking_reasons: array, required_recipes, policy_hash, merge_authority: false, deployment_authority: false, qualification}`. Optional `--workflow-plan` adds plan preflight, extra recipe requirements and `workflow_plan_hash`; after passing preflight, `workflow_missing_requirements` names absent check records. A `warnings` array is added only when there is something to report: `reconciled_operation` gives the `closed_runs` and `abandoned_workflows` recorded within `readiness_max_age_seconds`, and never blocks. When the packet carries knowledge, `knowledge_sources: {compared, changed, unavailable}` (and `error` when packs cannot be loaded) compares its entries with the packs as they are now; it is information and never blocks. | 0, 1, 2 |
| `knowledge` | One JSON object per action. `list`: `{as_of, enabled, packs: [{id, title, version, layer, sha256, entries, by_status}], entries, overrides, disabled, always, unknown_disabled, issues}`. `show ID`: the entry's summary with `meta`, `body`, `sha256`, `ineligible` and `stale_reasons`. `search`: `{as_of, count, entries}`. `validate`: `{valid, as_of, packs, entries, issues}`, exit 1 when there are issues. `check`: `{as_of, count, items, issues}`; `--strict` exits 1 when `count` is not zero. `route`: the selection trace with `model_called: false`. `propose --output FILE` writes a new private proposal, records `knowledge_proposal_written` in the audit and prints `{output, items, proposal_sha256}`. No action edits a pack or calls a model. See [knowledge packs](knowledge.md). | 0, 1, 2 |
| `github-audit` | protection snapshot with repository/branch, observations, `issues: array` and `snapshot_hash`; read-only API inspection after network approval. | 0, 1, 2 |
| `dashboard` | Human stdout `Dashboard: http://127.0.0.1:<port>`; persistent local HTTP server, no CLI JSON success record. See dashboard API errors below. | 0, 2 |

`evidence` actions are positional: `finassist evidence add`,
`approve`, `reject`, `latest`, `verify` or `migrate`. Add/decision records contain `id`, content `hash`,
status and record metadata; latest returns the unique approved revision matching
the requested entity/metric/period/unit, or refuses ambiguity/missing matches.
Use the IDs and hashes printed by the tool, not list position. See [research inputs](research-inputs.md).
`evidence verify` returns `{verified, schema_version, entries, decisions}` without
writes. `evidence migrate --dry-run` adds `{changed, written: false, source_sha256,
target_schema_version, backup, destination}`. The explicit non-dry run copies to
a new versioned filename and adds `destination_sha256`, keeping the original as
the untouched backup. A current-schema no-op reports `changed: false` and
`written: false`. `--dry-run` is refused on other evidence actions. See the
[compatibility policy](https://github.com/EleutheroiEdge/finance-dev-assistant/blob/main/docs/maintainers/compatibility.md).

## Dashboard HTTP errors

The dashboard is a same-user browser interface, not a public API service. It uses
same-origin and per-session-token checks; clients must not expose it externally.
Configuration/statistics failures return HTTP 409 with
`{"kind":"configuration","code":"configuration_invalid"}`. Health still reports
configuration validity. Other refused API requests use a `code`; a post-mutation
unknown save reports uncertainty and must not be blindly retried. Keys are only
presence booleans. See [dashboard guide](dashboard.md) for preview/confirmation.

See [workflow artifacts](workflows.md), [readiness/auditing](readiness-and-auditing.md),
[configuration](configuration.md) and [provider behavior](providers.md). These
contracts do not replace the strict validators for saved outgoing requests/proposals.

Shared document-schema checks can refuse malformed packet structure with
`packet_schema_invalid` and malformed generated review reports with `review_schema_invalid`
(both exit 2). A related block with `rule_version: true` now refuses instead of
being accepted. A nonobject synthetic evaluation case reports `invalid_eval_case`
instead of `invalid_input`; both are exit 2. See the
[document schemas](configuration.md#editor-schema) for structural and runtime limits.

## Limits

Partial output, missing artifacts and unknown outcomes are not success; reconcile state before retrying a mutation or provider call. JSON shape and citations do not establish correctness. Readiness grants no action authority. Private outputs must remain local. See the [threat model](threat-model.md).


## Local doctor environment fields

Doctor output may disclose absolute home, working-directory, configuration, state,
interpreter and tool paths. Keep it private. Screening redacts unsafe path text;
ordinary absolute paths are intentional diagnostic information.

Plain doctor returns 1 for missing/unusable Git, and 0 when the installation check
has only warnings. Directory estimates, missing/empty keys and package-resource or
version mismatches warn on this route. Range preflights return 1 when any finding
blocks the selected route: those findings appear in top-level blockers and status
is blocked. Diagnostic-only settings for another route remain warnings.

- version is the running code version. package records code_version, metadata_version,
  python_executable, resources (hints/guides/schemas: ok or unavailable), and warnings.
- tools maps docker, podman and gh to an absolute executable path or null. Existing
  binary-presence booleans remain; no daemon or GitHub login is tested.
- environment.git.features entries all have name, minimum_version, available,
  check (version or probe), used_by and fallback (text or null).
- environment.paths.configuration has path (absolute or null) and source (file/defaults).
- environment.paths.state is an unselected record with path:null and source, or a
  directory record. user_config and user_cache are directory records too.
- A directory record has path (absolute, redacted or null), exists (boolean), writable
  (boolean on POSIX; null when Windows ACLs or directory lookup are unknown), and
  writability_check (text). A failed check adds code and a fixed hint when available.
- key_variable_set means existence, including empty values. key_state is missing,
  empty or set. key_value_read is true when any selected value was inspected for
  emptiness; key_values_returned is always false. Key lengths never appear.

Model gate v2 reports may add reason_details: [{code, http_status}] for provider HTTP
failures. The code also appears in reasons; http_status is an integer from 100 to 599.
No response headers, body or transport exception text is included.
