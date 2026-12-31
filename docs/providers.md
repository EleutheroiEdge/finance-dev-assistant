# Provider configuration

Select a model provider for finledgerpoli with explicit endpoint, authentication and spend settings. Its command is `finassist`; start offline and inspect the outgoing request before enabling a remote review.

Run `finassist init --provider PROVIDER --model YOUR_MODEL --input-usd-per-million IN --output-usd-per-million OUT --output finassist.json`.
A paid provider needs both prices from your provider's price list; without them `init` refuses with
`provider_prices_required`. Add `--api-key-env NAME` to choose the key variable.
Edit the generated JSON; the CLI accepts it only with `--config finassist.json`.
Keep your project policy and provider setup under review. Configuration is not
authorization to transmit: each request also needs `--allow-network` and the
hash of the inspected outgoing request.

Provider settings:

- `provider`: `offline`, `openai`, `anthropic`, `google`, `compatible`, `ollama`.
- `model`: the exact identifier available to your account; no vendor is preferred.
- `endpoint`: optional for built-in services; mandatory for `compatible`.
- `allowed_hosts`: exact hostnames for custom endpoints. HTTPS is required, except that an `ollama` or `compatible`
  endpoint on loopback (127.0.0.1, localhost or ::1) may use plain HTTP. Credentials in URLs, redirects and proxy inheritance are refused.
- `api_key_env`: the variable name, never its value. Built-in adapters use
  `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY`. Compatible services
  can select their own variable. An empty name means no authentication header.
- `auth_header`: `Authorization` (bearer), `api-key`, or `x-api-key` for compatible
  and custom Responses services. Built-in Anthropic/Google use their native header.
- `thinking_level`: `google` only; `low`, `medium` or `high`, sent as the request's
  `thinkingConfig.thinkingLevel`. Empty, the default, sends none and the model uses its own.
  For the high thinking level, set timeout_seconds to at least 300 even for small requests.
  A thinking model counts its thinking inside `max_output_tokens`, so on a large packet it can
  spend the whole limit thinking and return no answer (`provider_incomplete`, billed in full).
  A lower level leaves more of the limit for the answer; so does a higher `max_output_tokens`.
  A model without thinking levels refuses the request. Also accepted in a gate policy's
  `model_review` object.
- `allow_network`: explicit configuration permission, false by default.
- `input_usd_per_million`, `output_usd_per_million`: user-maintained prices;
  both must be positive for remote paid services.
- `max_run_usd`, `daily_budget_usd`, `max_output_tokens`, `timeout_seconds`:
  local safeguards; provider billing and cancellation are separate.

Primary protocol references:
- https://developers.openai.com/api/docs/guides/text
- https://platform.claude.com/docs/en/api/messages
- https://ai.google.dev/api/generate-content
- https://docs.ollama.com/api/chat

## Limits

The transport uses bounded HTTP reads and response size, no automatic retries,
no redirects and no environment-proxy trust. HTTP phase timeouts can each consume
time; the streaming deadline is checked between chunks. Remote service work may
continue after a client disconnects. A reply that reports its token usage
settles its reservation from that usage as soon as the reply is read, before
its answer is judged: a reply then refused as cut off (`provider_incomplete`),
empty (`provider_empty_output`) or of the wrong shape (`invalid_provider_response`)
is settled too, and still refused with that code. Attempts whose cost is unknown
(a failed transport, a reply that is not JSON, or one without usage) remain
reserved until `reconcile-budget --reservation ID --actual-usd AMOUNT` records
user-verified cost. Missing, zero or implausibly large usage also remains
reserved. Self-hosted Ollama with zero configured rates needs at least one valid
count to settle at zero on a plain review. Without counts it stays open. That is
your cost assumption, not a promise that hosting is free.

Where a provider reports thinking tokens on their own (google's
`thoughtsTokenCount`, `reasoning_tokens` in openai and compatible usage details),
the `model_usage` audit event records them as `thinking_tokens`. They are part of
`output_tokens` and paid at the output price, so the charge does not change.

Examples in `examples` are templates with model placeholders, not live credentials.
For Azure-style deployments, configure the appropriate deployment endpoint,
approved hostname and API-key header; verify that endpoint accepts the selected
Responses or Chat Completions shape. Managed-cloud authentication protocols such
as cloud request signing are not emulated by a bearer token adapter.

No live provider compatibility or comparative-quality result is implied by the
mocked protocol contract tests. Use a synthetic, reviewed outgoing request for your first live check.

Cached and reasoning token prices may differ from configured rates; reconcile with actual billing. No automatic fallback is selected. See the [threat model](threat-model.md).

A gate that reaches the model call records a command lifecycle under `gate`.
The `review_requested` event includes `body_sha256` for the exact serialized
request body. Older records may omit this field. The policy request digest
also binds the destination and header names and is a separate identity.
For history scoring use finding IDs from the evaluation, which now bind
the case and trial as well as the finding in the original gate report.
Each finding keeps the report's ID in `gate_finding_id`. Its evaluation ID is
`f-` followed by the SHA-256 hex digest of canonical JSON
`[case_id, trial, gate_finding_id]`.

## Progress and stalled connections

Every request this package sends is non-streaming: the provider returns nothing until
its whole answer is ready. A model that thinks for minutes is silent for minutes, and
silence alone cannot tell that from a lost connection. So silence is not reported as a
lost connection. A slow model can still trigger a read timeout.

- **Progress.** A model call records its phase (`preparing`, `sending`, `waiting` for
  the model, `receiving`, `validating`), the elapsed time, the bytes received and the
  time of its last activity. Each phase change is an audit event
  (`model_call_progress`); the outcome is one more (`model_call_finished`, with
  `outcome`, `code`, `billing` and the call's `reservation`). The state folder's
  `run-status.json` holds the current or last call and is rewritten every few seconds
  while the call waits. `finassist status` prints it (`--format text` for a short
  summary), and the dashboard's Run activity page shows it.
- **On the terminal.** One line on stderr, rewritten in place, such as
  `finassist: waiting for the model, 2m05s, 0 B received, last activity 2m05s ago`.
  When stderr is not a terminal (a CI log or a pipe), one such line every
  `progress_interval_seconds` (default 30), and none for a call shorter than that.
  Standard output stays one JSON document. `finassist --quiet ...` shows no line.
- **A stalled connection.** With `stall_seconds` (default 120) above 0, the operating
  system probes a connection that has been idle for half that window (TCP keep-alive,
  four probes over the other half). A live server answers the probes while its model
  thinks; a connection whose peer or path is gone does not, and about `stall_seconds`
  after its last traffic the system times the connection out and the call fails with
  `provider_stalled`. With the probes off, a connection the system times out is
  `provider_connection_failed`; the package's own `timeout_seconds` stays
  `provider_timeout`. Set 0 to turn the
  probes off. The probes can only act when `timeout_seconds` is longer than
  `stall_seconds`; with both at their defaults the read timeout below comes first. A platform that does not name one of the probe settings uses its own
  default for it.
- **Ctrl-C.** The call is recorded as `interrupted` with billing unknown: the request
  may have reached the provider. Its reservation stays open until
  `finassist reconcile-budget` records the actual charge.

`timeout_seconds` applies to each HTTP operation. The client also checks elapsed
time against `timeout_seconds` as each response block arrives. A blocked read can
push the total past that threshold. The default of 60 seconds can end a long
thinking call that would have answered; raise it for thinking models (a gate policy
allows up to 1800). A timeout names the value that was in force.

A packet limit above the default 120,000 bytes needs more than the defaults. `init --detect`
proposes, and `doctor` and `doctor --policy` warn with `call_limits_below_packet_limit` when a
limit is lower than this: `timeout_seconds` of one second for every 2,000 bytes of
`max_packet_bytes` (`max_request_bytes` in a gate policy), at least 300 and at most 1800; and
`max_output_tokens` of 32,768, because a model that thinks first bills its thinking as output.
The longer ceiling does not keep a dead connection waiting: `stall_seconds` ends that. A model
whose own output limit is lower refuses the request before it bills; set its limit instead.
In CI, give the job a time limit longer than the gate policy's `timeout_seconds`. Provider streaming, which would send events during generation, is
not used: it changes the exact request that a gate policy approves by hash.

The status-file and terminal intervals are package data (`resources/liveness.json`).

## Installation and key diagnostics

Run finassist --config finassist.json doctor for a local environment section.
It names Git's executable/version and feature floors (2.28 for evaluation fixtures,
2.40 for revision attributes, 2.45 for native no-lazy-fetch). Older Git retains
the full-clone fallback; missing optional features warn. Missing/unusable Git blocks.

Doctor names the configuration, state and user settings/cache directories. POSIX
writability uses os.access on the nearest existing directory. Windows writable is
null because its ACLs are not checked. No probe file is created; later writes may
still fail. A missing root/drive or an unexpandable user path reports
doctor_directory_unusable. Sensitive path text is redacted; keep this report private.

The deduplicated key-use rows have these fields:

| Field | Meaning |
|---|---|
| variable, state | Selected variable name and missing/empty/set. Values and lengths never appear. |
| used_by | Commands from the shared registry below. |
| uses[].provider, model, host | Provider/model and destination hostname for each use. |
| uses[].host_permission, network_permission | Host setting and approval still required. Configuration grants no request authority. |
| uses[].sends | Screened packet and instructions plus response schema. The key authenticates only this request. |
| uses[].limits | Separate packet/request, output-token and run/day/month limits per use. Configuration packet size excludes protocol framing. Gate request/run/day limits come from policy, with a separate fixed US$1,000,000 monthly adapter guard. |

For configuration and policy diagnostics together, use
finassist --config finassist.json doctor --repo . --base BASE --head HEAD --policy gate-policy.json --policy-sha256 HASH.
Configuration never overrides gate settings. A shared variable appears once with
separate uses preserving hosts, models and budgets. Findings that stop the selected
range join top-level blockers; other configuration keys and installation paths warn.
With --policy-file, the local policy preview authorizes nothing. Preflights select no
state directory. Gate run requires --state-dir; configuration plan/review use their
own output/audit options.

Empty or missing selected keys block model preflights with provider_key_empty or
provider_key_missing respectively. key_variable_set retains its existence meaning:
true for empty and non-empty assignments. key_value_read is true when any selected
value was inspected for emptiness, including a diagnostic configuration key alongside
a missing policy key. key_values_returned is false. In CI, an empty variable can mean
the event/job does not receive a configured secret, such as a fork PR.

Plain installation doctor treats key and directory findings as warnings; only
missing/unusable Git blocks that check (exit 1). A blocked range preflight exits 1.
A default provider key name aimed at another host warns: prefer a dedicated variable
and confirm that host. This warning grants no permission.

Proxy/custom-CA variable names are reported without values. Requests use
trust_env=False: inherited proxies/custom CAs are unsupported. No provider connection
is tested by doctor. Provider failures use this stable mapping:

| Failure | Code |
|---|---|
| HTTP 401 | provider_http_unauthorized |
| HTTP 403 | provider_http_forbidden |
| HTTP 404 | provider_http_not_found |
| HTTP 408 or client timeout | provider_timeout |
| Credit or spending refusal (Google HTTP 402 or OpenAI HTTP 429 with a limit code in `error.code`) | provider_quota_refused |
| Other HTTP 429 | provider_http_rate_limited |
| HTTP 5xx | provider_http_server_error |
| Other non-200 HTTP status | provider_http_error |
| Connection or protocol failure | provider_connection_failed |
| Keep-alive probes unanswered for about `stall_seconds` | provider_stalled |
| HTTP 200 without usable JSON | provider_invalid_json |
| Other HTTP transport error | provider_transport_failed |

HTTP failures include http_status. Errors and model_call_finished events also retain
provider_status only at the default Google, OpenAI and Anthropic endpoints.
The identifier must neither contain a credential nor be a substring of one.
The error must supply a short ASCII identifier (up to 64 letters,
digits or underscores, starting with a letter). Free-text messages are discarded. Gate v2 reports omit reason_details for provider_quota_refused. Look up the
HTTP status in model_call_finished. For existing HTTP codes the gate preserves the numeric field
in reason_details: [{code, http_status}], with the code also in reasons. Response
bodies/headers and transport exception text never appear. Redirects are not followed,
no retries occur, and unknown billable reservations remain held until actual cost
is reconciled.

An unexpected ledger failure while settling returns `usage_settlement_failed`.
Run `finassist audit` before any further action. An error during the call
includes the reservation identifier. Check its state before reconciliation.

### Refused requests

Only a standalone error envelope at the default endpoint can trigger the quota rule.
All examples are synthetic and untested against live providers. A refusal never
causes a retry or a change of key.

- [Google API errors](https://aistudio.google.com/docs/api-errors) distinguish
  depleted credit (402, `provider_quota_refused`) from rate or quota limits
  (429, `provider_http_rate_limited`). Under the [Gemini billing table](https://aistudio.google.com/docs/billing#am-i-charged-for-failed-requests),
  the default Google endpoint settles 400, 401, 402, 403, 404 and 429 at zero
  only for a bounded standalone error with a valid status identifier and
  no conflicting code. A timeout, 408, 5xx, unreadable error or ambiguous
  envelope stays reserved. A zero charge does not imply a retry is safe.
- [OpenAI error codes](https://developers.openai.com/api/docs/guides/error-codes)
  distinguish HTTP 429 credit, spending and usage limits from rate limits.
  The adapter checks `error.code` for an explicit credit, spending or usage
  limit code and also accepts `insufficient_quota` in that field. A broad
  `error.type` of `insufficient_quota` alone does not trigger this classification.
  The reservation remains open in either case.
- [Anthropic errors](https://platform.claude.com/docs/en/api/errors) can indicate
  payment problems or multiple kinds of limits. No automatic settlement applies.
  Likewise a bare 403, compatible endpoints, custom hosts, connection loss and
  server failures leave the reservation open.

### Commands that use a selected key

This table is generated from the same registry doctor uses.

| Command | Key variable | Destination host | What is sent |
|---|---|---|---|
| review | api_key_env or provider default | configured endpoint | Screened packet and instructions, with the required response schema; the key authenticates only this request. No other local files or environment values. |
| propose | api_key_env or provider default | configured endpoint | Screened packet and instructions, with the required response schema; the key authenticates only this request. No other local files or environment values. |
| evaluate | api_key_env or provider default | configured endpoint | Screened packet and instructions, with the required response schema; the key authenticates only this request. No other local files or environment values. |
| gate run | model_review.api_key_env | model_review.allowed_host | Screened packet and instructions, with the required response schema; the key authenticates only this request. No other local files or environment values. |
| GitHub Action model-review mode | model_review.api_key_env | model_review.allowed_host | Screened packet and instructions, with the required response schema; the key authenticates only this request. No other local files or environment values. |

### Package self-check

Plain doctor reports the running code version, distribution metadata version and
Python executable path. A mismatch warns to reinstall with that interpreter. It
loads packaged hint tables, guides and schemas locally; missing or malformed
resources warn. Docker, Podman and GitHub CLI paths are found through absolute PATH
entries only, or null when absent; none is executed.

Version update status stays cached unless --check-updates is explicitly requested
with network-enabled configuration, or update notifications were enabled. This
performs no provider/model probe and changes no release or approval gate.
