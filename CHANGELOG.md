# Changelog

All notable changes to finledgerpoli are documented here, following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## 0.15.0 - Unreleased

### Added

- Gate results now explain what happened, who should act and what to do next.
  The CLI writes the summary to stderr. GitHub Actions shows it in the step
  summary and exposes the text and available coverage as outputs.

### Fixed

- Gate summaries direct packet and budget stops to the review operator or
  budget owner. The check budget hint names `max_steps` and `max_check_seconds`.
  Incomplete reviews omit finding counts. Reports and exit codes are unchanged.

### Upgrading

- Reinstall the `yaml` extra for PyYAML 6.0.5 before checking YAML placeholder occurrences.
- Only default Google, OpenAI and Anthropic endpoints can supply `provider_status`.
- Evaluation findings now include `gate_finding_id` to link back to the original report.
- A zero-price reply with no counts now keeps its reservation open. Google
  candidate counts of zero allow reported thinking tokens to settle.
- Use evaluation finding IDs when labeling trials. Request records now carry
  the body digest and model gate calls record their command lifecycle.
  Finding IDs in older evaluation files cannot be joined to the new IDs.
  Rerun both sides of a comparison that spans this change.
- Doctor and gate preflight warn with thinking_level_needs_timeout when
  Google uses high thinking with timeout_seconds below 300.
- For `usage_settlement_failed`, check the reservation with `finassist audit`.
- Google 402 reports `provider_quota_refused`, while 429 remains a rate limit.
  Recognized Google refusals can now settle at zero. Check the reservation
  before another call. A failed gate completion audit blocks the verdict.
- Handle `provider_invalid_json` separately from transport failures. HTTP errors
  can include a bounded provider status identifier.

### Changed

- The CI tools move to maturin 1.17.1 and the development tools to Pygments 2.21.1. The dashboard is
  built with Vite 8.4.6 and @vitejs/plugin-react 6.4.0, and its shipped bundle is rebuilt.

## 0.14.0 - 2026-12-23

### Upgrading

- **The `yaml` extra moves to PyYAML 6.0.4.** Reviewed YAML placeholder values
  (`placeholder_credential_occurrences`) are read only with that version now; with PyYAML 6.0.3 they
  are refused as `placeholder_occurrence_yaml_unavailable` until the extra is reinstalled
  (`pip install --upgrade "finledgerpoli[yaml]"`). The two releases read the supported YAML subset
  the same way: 6.0.4 changes only merge-key handling and adds a libyaml depth setting, neither of
  which this reader uses.
- **`finance-check weights` is exact by default.** The default `tolerance` was `"0.000001"`, so on a
  percent scale a weight off by half a millionth passed: about $2.50 on a $500M book. It is now
  `"0"`, the same as `finance-check cash`. To keep the old behaviour, pass
  `"tolerance": "0.000001"` in the input. The result now also reports the `tolerance` it applied.
- **A review report names its version.** `review` writes `"schema_version": 3`, and the review report
  schema is `urn:finledgerpoli:schema:review-report:3`. `verify-gate` still reads reports from earlier
  versions, which carry no version, and refuses a version it does not know with
  `review_report_version_unsupported`. An earlier `verify-gate` refuses a report from this version, so
  verify a report with the version that wrote it or a later one (#218).
- **Six schema identifiers change.** Several entries below change the same schema; these are the
  identifiers 0.14.0 ships. Against 0.13.0: the configuration schema
  `urn:finledgerpoli:schema:config:3` becomes `urn:finledgerpoli:schema:config:8`, the CI policy
  schema `ci-policy:3` becomes `ci-policy:8`, the gate policy schema `gate-policy:17` becomes
  `gate-policy:22`, the packet schema `packet:2` becomes `packet:3`, the review report schema
  `review-report:1` becomes `review-report:3` and the gate report schema `gate-report:2` becomes
  `gate-report:3`. Configurations, policies, packets and gate reports keep their `schema_version`.
  Update a pin on a schema identifier or digest.
- **Packets carry built-in knowledge by default.** With no `knowledge` section, a packet that `plan`
  or the model gate builds holds the entries of the built-in packs that its change triggers, up
  to `knowledge.budget_chars` (8,000 characters by default). For such a change the packet, its hash,
  the request hash and the spend estimate differ from 0.13.0's, and the request is larger. A change
  that triggers no entry gets the packet it got before. To keep 0.13.0's packets, set
  `"knowledge": {"enabled": false}` in your configuration; that is the one `knowledge` setting the
  `config` object of a CI or gate policy may hold.
- **Credentials in Python fences in Markdown are refused.** A `.md` or `.markdown` file whose
  `python`, `py`, `python3` or `py3` fence assigns a literal under a credential label is now refused
  with `sensitive_content`, as a `.py` file is, so a range that 0.13.0 accepted can be refused.
- **Model calls report progress on stderr and fail on a dead connection.** During a model call one
  status line is written to stderr, or on a non-terminal a plain line every
  `progress_interval_seconds` (30 by default); standard output is unchanged and `--quiet` hides the
  line. The call writes `run-status.json` in the state folder and the audit events
  `model_call_progress` and `model_call_finished`. A connection that stops answering TCP keep-alive
  probes fails after `stall_seconds` (120 by default) with `provider_stalled`; `"stall_seconds": 0`
  turns the probes off. The probes never stop a slow model. `timeout_seconds` (default 60 seconds)
  applies to each HTTP operation. The client also checks elapsed time as each response block
  arrives. A blocked read can push the total past that threshold. Raise `timeout_seconds` for
  a model that thinks for longer.
- **Two refusals carry new codes.** A configuration file in an encoding other than UTF-8 is refused
  with `config_not_utf8`, not `invalid_config`, and one with a UTF-8 byte-order mark now loads. A
  checkout owned by another user that your Git configuration does not trust is refused with
  `repository_owned_by_another_user`, not `git_read_failed`.
- **A `generated_paths` entry with surrounding spaces or a doubled `/` is refused.** Such an entry in
  a configuration never matched a file; it is now refused with `invalid_generated_paths`. Remove the
  spaces or the extra `/`.
- **`doctor` can warn about call limits.** A configuration with a provider other than `offline`
  whose `max_packet_bytes` is above the default 120,000 while its `timeout_seconds` or
  `max_output_tokens` is below what `init --detect` now proposes gets the warning
  `call_limits_below_packet_limit`, naming the limits needed. Nothing is refused.

### Added

- **A gate policy can list generated files.** `generated_paths` in `model_review` takes exact files or
  directory prefixes ending in `/`, judged by the configuration's own rule. A changed document, data or
  lock file under one is left out unread, named in the packet as `generated_artifact_excluded` and
  listed in the new report field `generated_excluded` with its size at head or as deleted (up to 100,
  the rest counted); the Actions summary prints the same list. As in the configuration, it does not make
  coverage incomplete. Anything else under a listed path, such as source, a script, a file with no
  suffix, an executable file, a script-carrying manifest (including Nx's `project.json` and `nx.json`),
  the instruction files of common coding agents and their variants such as `CLAUDE.local.md`, a name
  that sets up installs, builds or tools (`*requirements*.txt`,
  `*constraints*.txt`, `CMakeLists.txt`, `tsconfig*.json`, `*.config.json`,
  `*rc.json`) or any path with a part that starts with a dot, compared without case, refuses with
  `gate_generated_source_path`, and so does a policy entry that can only name such files. Other
  `.json`, `.txt` and `.md` names stay excludable, listed for their own check. `GEMINI.md` joins the
  agent instruction files detection proposes as protected paths. Privacy,
  `deny_paths` and the policy, profile and `.gitignore` guards still come first, and a range of only
  generated files stays blocked with `empty_model_context`. The `doctor --policy` preflight classifies
  them the same way. A `generated_paths` entry with surrounding spaces, which never matched a file, is
  now refused with `invalid_generated_paths` in the configuration and the policy alike, as are an entry
  with a doubled `/` and a policy entry naming a directory at the base without its trailing `/`. A
  report whose listed names fail the screen for local output, or list one twice, is invalid. Finding identities and trace tables
  move to their own guide, `finding-traces`. The gate policy schema identifier moves to `gate-policy:22` and the gate report's to
  `gate-report:3`; absent, the field changes nothing.
- **A large packet limit comes with the time and output it needs.** `init --detect` raised
  `max_packet_bytes` to megabytes but left `timeout_seconds` at 60 and `max_output_tokens` at 4096,
  so the first large review could time out with its billing unknown. Above the default 120,000
  bytes it now proposes `timeout_seconds` of one second per 2,000 bytes (300 to 1800) and
  `max_output_tokens` of 32,768, with the new warning `call_limits_raised_for_packet_limit`, before
  it works out the budgets; the gate policy draft follows the same rule for `max_request_bytes`.
  `doctor` and `doctor --policy` warn with `call_limits_below_packet_limit` when a limit is lower.
  `provider_timeout` and `provider_deadline_exceeded` now carry the `timeout_seconds` in force. A
  gate policy's `timeout_seconds` may now be up to 1800 (it was 300), and the gate policy schema
  identifier changes (Upgrading gives the final one).
- **A random selection of knowledge, for measurement.** `"knowledge": {"router": "random",
  "random_seed": N}` keeps the always-on entries and replaces the triggered ones with a seeded draw of
  eligible entries the change does not trigger, to about the number of characters the keyword router
  would have chosen for the same change. It is a control for telling the effect of the right entries
  from the effect of a longer packet, never a way to review: it is off by default, needs a seed, and a repository-level
  configuration cannot choose it. The trace names the router, the seed and each entry's place in the
  draw. The configuration schema identifier moves to `config:8` and the CI policy's to `ci-policy:8`.
  While it is configured, `doctor`, `init` and `plan` warn with `knowledge_router_random`.
- **The model reads the knowledge, not how it was chosen.** A packet's `knowledge` block still holds
  the whole trace of the selection, and the report and the audit record it. The request to the model
  now carries only the block's notice, boundary token and text: no router name, scores, reasons or
  list of entries left out. The request hash and the spend estimate follow what is sent, and the
  reviewer's instruction line says the entries were chosen for the change, without saying how.
- **The dashboard has a Knowledge page.** It shows the packs in each configured layer, their entries
  with search and filters by kind, pack, layer, status and whether an entry needs updating, one entry's
  metadata, sources and text, and every effective `knowledge.*` setting with whether it comes from the
  configuration file or the default. It reports what `finassist knowledge list`, `search` and `show`
  report, through three read-only routes under the session token, and edits nothing.
- **You can see that a model call is working, and a dead connection is reported.** A model call now
  records its phase (preparing, sending, waiting for the model, receiving, validating), elapsed time,
  bytes received and last activity in the state folder's `run-status.json` and, at each phase change
  and at the end, in the audit trail (`model_call_progress`, `model_call_finished`). One status line
  on stderr is rewritten in place on a terminal; elsewhere a plain "still working" line appears every
  `progress_interval_seconds` (30 by default). Standard output is unchanged, and the new root option
  `--quiet` hides the line. `finassist status` prints the current or last call as JSON or, with
  `--format text`, as a short summary, and the dashboard has a Run activity page. The
  new `stall_seconds` (120 by default, 0 for off) turns on TCP keep-alive probes, and a connection
  that stops answering them fails with the new code `provider_stalled`. The probes never stop a slow
  or silent model. A slow read can still hit `timeout_seconds`. Ctrl-C is recorded as `interrupted`
  with billing unknown. Both new settings
  leave the configuration hash unchanged at their defaults.

- **A test that holds a control character on purpose can be reviewed.** A test that checks that a
  name with a bell (U+0007) is rejected has to hold one, and the hidden-character screen refused
  such a file, and with it every range that touched it. List such files in the new setting
  `control_character_paths`, in a configuration or a gate policy's `model_review` object: a
  control character from U+0001 to U+001F, other than the tab, line feed, form feed and carriage
  return allowed everywhere, then passes in those files. NUL is still refused as binary input. A model reads each as a JSON escape such as
  `\u0007`, and a reply that quotes one has it written that way. Every other hidden character is
  refused there as before, and so is a proposed patch that holds one. `doctor` and the gate
  preflight list such files with `control_characters: allowed` and warn with
  `control_characters_allowed`. An empty list leaves the configuration hash as it was. The
  configuration, gate policy and CI policy schema identifiers change for it (Upgrading gives the
  final ones).

- **`thinking_level` for the `google` provider.** Gemini thinking models count their thinking
  inside `max_output_tokens`, so on a large packet a review could spend the whole limit thinking
  and return no answer: `provider_incomplete`, with the input billed in full. Set `thinking_level`
  to `low`, `medium` or `high` in a configuration or a gate policy's `model_review` object, and it
  is sent as `generationConfig.thinkingConfig.thinkingLevel`. Unset, the default, the request is
  unchanged, and so is the configuration identity. Any other provider refuses the setting with
  `invalid_thinking_level`. The configuration, gate policy and CI policy schema identifiers change
  for it (Upgrading gives the final ones).
- **Knowledge packs.** A reviewer can now be given short summaries of the rules a change must respect, as
  reference data. A pack is a folder of Markdown entries with JSON front matter (`pack.json`,
  `entries/<id>.md`); the format, its validator and editor schemas (`config schema --kind knowledge-pack`,
  `--kind knowledge-entry`) are new. Packs come from three layers: built-in, your own folders
  (`knowledge.paths`), and an optional repository folder read only at the base revision, which may only add
  entries and only into the room the others leave. A deterministic router chooses entries by path,
  identifier and keyword triggers, within a character budget and the bytes the packet limit leaves, and
  records why. The trace's `budget_chars` is the configured character budget; an entry that fits it but
  not the packet's remaining bytes is listed under `skipped` as `over packet room`. Before a packet is
  sent, each entry is compared with its pack, and a packet whose knowledge is not what the packs hold,
  or holds an entry since disabled, replaced or no longer eligible, is refused with `packet_knowledge_changed`, or `packet_knowledge_source_unavailable` when a pack
  cannot be read; `verify-gate` reports the same comparison as `knowledge_sources` and never blocks
  on it. The chosen entries travel
  in the packet's new optional `knowledge` block between two boundary lines with a token derived from the
  chosen entries and the rest of the packet, so the change under review cannot carry a block of its own
  and a packet built twice for one change is the same request, and the
  packet hash, request hash, spend estimate and every screen cover them; the review report and the
  `review_requested` audit event record the selection. New `finassist knowledge` commands (`list`, `show`,
  `search`, `validate`, `check`, `route`, `propose`) and the guide `finassist guide knowledge`. A
  configuration without a `knowledge` section keeps its hash, and a packet with no matching entry is
  unchanged. The configuration, CI policy, packet and review report schema identifiers change for
  knowledge (Upgrading gives the final ones).
- **Built-in US knowledge packs.** Six packs ship with the package: `us-securities-regulation`,
  `us-investment-advisers`, `us-investment-companies`, `us-sro-trading`, `us-tax-investments` and
  `us-estate-planning`, with 53 reference entries and 19 worked cases (wash sales, lot identification,
  RMD ages, inherited IRAs, options assignment, negative cash weights and others). Each entry cites
  official sources and was checked against them between 2026-12-10 and 2026-12-12. The basis-reporting
  and transfer-statement entries say that no transfer statement is required for digital assets, and
  the RMD case records that the age for people born in 1959 is still reserved in the regulations. Path
  triggers start at a name boundary, so `tools/rmdir.py` or `ui/slot_selection.py` no longer selects a
  tax entry. Year-specific figures (2026 and 2027 retirement
  limits and gift and estate amounts) are separate entries with effective dates. The guide lists the
  packs under "Built-in packs". These are reference notes for reviewers, not legal or tax advice.

### Changed

- **A gate reply is checked for the provider key after its controls are written as escapes too.** With
  `control_character_paths`, a reply's printed controls are rewritten as escapes such as `\u0007`; a
  key holding that text could appear only then. No provider issues such a key, so this is defensive.
- **The schemas refuse `thinking_level` with a provider other than `google`.** Only the CLI refused
  it before, with `invalid_thinking_level`; now an editor reports it too. The configuration, gate
  policy and CI policy schema identifiers change again (Upgrading gives the final ones).
- **A checkout owned by another user.** Git refuses a repository whose folder another user owns, as
  in many dev containers. Since every Git call runs with the global configuration off, your own
  `safe.directory` was never seen, and the result was `git_read_failed`. Now, when Git names the
  folder and your Git configuration trusts it, that one folder is passed as `safe.directory`, never
  `*`. When it does not, the new code `repository_owned_by_another_user` says so and names the
  `git config` line to run.
- **A file that is not UTF-8 says what it looks like.** `non_text_blob` and `snapshot_non_text_blob`
  now carry `encoding`: `utf16`, `utf32`, `legacy_8bit` (Latin-1, Windows-1252 and similar) or
  `binary`. The `non_text_blob` hint names both ways out: convert the file to UTF-8, or set
  `unreviewable_paths` to `skip-and-report` to leave such files out and list them.
- **A refused link says what it is and where.** `linked_path` named no path, so a user whose project
  sat under a linked or cloud-synced folder could not tell which folder to move away from. The error
  now carries `link_type` (`symbolic_link` or `junction_or_reparse_point`) and `levels_above`, the
  number of folders above the named path (0 is the path itself). Commands that name paths locally
  also print the linked path under `local`. The hint names OneDrive and similar folders on Windows.
- **Outputs can be written to a file system without hard links.** A new output file was published by
  hard link, so on exFAT and some shared and network folders every write failed with
  `invalid_input` and only an exception class. Where hard links are refused, the file is now
  published by a rename on Windows, which refuses an existing name, and elsewhere by a copy into a
  file only that write can have created. An existing output is still never replaced, and a copy
  that fails leaves nothing behind. `evidence migrate` writes its new store the same way.
- **A configuration saved with a byte-order mark is read, and another encoding is named.** A UTF-8
  byte-order mark at the start of the configuration file, as Windows editors write it, was refused
  as `invalid_config`. It is now taken off. A file in another encoding, such as the UTF-16 that
  Windows PowerShell 5.1's `>` writes, or Latin-1, is refused with the new code `config_not_utf8`,
  whose hint says how to save it as UTF-8. Files named in `profile_files`, and `config migrate`,
  read it the same way.
  Malformed JSON stays `invalid_config`.
- **A file you ignore everywhere no longer makes the worktree count as changed.** Git runs with its
  global configuration off, so an untracked `.DS_Store` or editor folder listed only in your global
  ignore file stopped `apply`, `verify-gate` and `ci gate` with `clean_worktree_required`. Their
  worktree check now also honours that file (`core.excludesFile`, or Git's default place for it);
  nothing else of the global configuration is read. A repository that sets its own
  `core.excludesFile`, in any configuration file Git reads for it, keeps it. A conditional include in
  the global configuration is judged by the repository being checked.
- **A credential in a Python fence in Markdown is refused.** After the text rules read a `.md` or
  `.markdown` file, each fenced block marked `python`, `py`, `python3` or `py3` is read with the
  same parser rules as `.py` source, so a typed assignment such as `password: str = "..."` there
  is refused with `sensitive_content`, as it is in a Python file. A block that does not parse is
  read line by line. Plain Markdown and fences of other languages keep the text rules.

### Fixed

- **A refused reply's reported usage settles its reservation.** A reply that reported its token
  usage but was refused before its answer was read (cut off, `provider_incomplete`; no text,
  `provider_empty_output`; without the expected fields, `invalid_provider_response`) left its
  reservation open. A gate run then ended BLOCKED with `unreconciled_model_usage` beside its own
  reason, and the next policy-approved call was refused until the charge was reconciled by hand.
  The usage a reply reports now settles the reservation as soon as the reply is read, before its
  answer is judged; the refusal and its code are unchanged. A gate report for such a call no
  longer lists `unreconciled_model_usage` or counts the call in `reserved_usd`, and shows the
  reported `usage` and the settled `actual_usd`, which a history evaluation records for the trial.
  A google reply cut off while thinking reports its thought tokens and no candidate count; that
  now counts as no candidate tokens, so the commonest billed stop settles too. A failure while
  settling now surfaces as itself, not as `provider_transport_failed`, which is kept for a reply
  that cannot be read. A reply without a usable usage report, or with usage above the limits,
  stays reserved as before.
- **Thinking tokens are recorded on their own.** Where the provider reports them (google's
  `thoughtsTokenCount`, `reasoning_tokens` in openai and compatible usage details), the
  `model_usage` audit event carries them as `thinking_tokens`. They stay part of `output_tokens`,
  so the charge is unchanged; an event without them has the earlier shape, and earlier ledgers
  read as before.

## 0.13.0 - 2026-12-06

### Upgrading

- **A local recipe's `python` is now the project's interpreter, not finassist's.** On the local
  backend (`check --backend local --approve-local`, and a local workflow run), a leading `python`
  used to mean the interpreter finassist itself runs on. Installed as recommended, with `pipx` or
  `uv tool`, that interpreter has none of the project's packages, so a recipe such as
  `python -m pytest` could never run. It is now set by `recipe_python`: by default the first
  `python`, then `python3`, on an absolute `PATH` entry, so activate the project's environment
  before `check`. To keep the old behaviour, for example when finassist is installed in the
  project's environment and run without activating it, set `recipe_python: "finassist"`; an
  absolute path pins one interpreter. Container runs are unchanged, and a configuration that
  does not set `recipe_python` keeps its hash.
- **Local recipes take every program from absolute `PATH` entries only, and never one the change
  could supply.** A bare program name is no longer looked up in the current directory or through
  an empty or relative `PATH` entry (`recipe_program_not_found`), and a `.cmd` or `.bat` file is
  refused however it is named. A program found on `PATH`, or written with a root, is refused with
  `recipe_program_inside_change` when any folder or link on the way to it is in the snapshot, or
  in a top-level entry of the repository that Git tracks; an ignored `.venv` is fine. A relative
  path such as `./run-tests.sh` still names the change's own script. For this check `--repo`
  must be a folder of the checkout: with the local backend, its Git folder is now refused with
  `git_read_failed`. A folder or link on the way that can't be read is refused with
  `recipe_program_not_found`; on Windows so is a reparse point that is not a symbolic link, a
  junction, an app-execution alias or a cloud-synced entry, and a path on a volume with neither a
  drive letter nor a share name.
- **A `python -m MODULE` recipe whose interpreter lacks MODULE stops before it runs.** `check`
  reports `recipe_python_module_missing`, naming the module, instead of saving a failed check
  record. The lookup runs none of the snapshot's code.
- **Figure sources are still not available, and three schema identifiers change**, for them and for
  `recipe_python`. A configuration or gate
  policy that lists `forbidden_token_sources` is refused with `forbidden_token_sources_experimental`, as in
  0.12.0, and one without them loads unchanged and keeps its hash and its `--policy-sha256` pin. The schemas
  now describe a figure-source entry as an object that declares the file's whole layout, so the configuration
  schema becomes `urn:finledgerpoli:schema:config:3`, the gate policy schema
  `urn:finledgerpoli:schema:gate-policy:17` and the CI policy schema, which refers to the configuration schema,
  `urn:finledgerpoli:schema:ci-policy:3`. Documents keep their `schema_version`. Update a pin on a schema
  identifier or digest.

### Changed

- **The package now requires httpx 0.29.0** (was 0.28.1). The requirement is exact, so an environment
  shared with other packages must accept that version. The CI tools move to uv 0.13.10.
- **The package now requires jsonschema 4.26.0** (was 4.25.1). The requirement is exact, so an environment
  shared with other packages must accept that version. The development and CI tools move to ruff 0.17.6,
  maturin 1.16.0 and uv 0.13.9.
- **A strict reader replaces the figure-source reader. No released route reaches it yet.** The earlier reader
  guessed a file's layout and accepted many spellings of an amount, and files were found from which it listed
  only part of a figure. The new one reads a source one way, by the layout its entry declares, and for any bytes
  either refuses the whole file by name or reads every cell outside its declared text columns in full:
  - **The entry declares everything.** `path`, `delimiter` (`,`, `;`, tab or `|`), `decimal_mark` (`.` or `,`),
    `group_mark` (`null`, `,`, `.`, a space or an apostrophe), `header` (whether the first row names the
    columns) and `text_columns` (the columns that hold no figures, by position from 1 or, with a header, by
    exact name). The one-cell-per-line form with a `null` delimiter is gone: a file of one column is read
    with any delimiter it does not hold. A decimal mark that is also the delimiter or the group mark is not
    a layout.
  - **The file is UTF-8.** One byte-order mark may start it. A NUL byte, bytes that are not UTF-8, and any
    character that is not printable ASCII, the tab as the delimiter, a line end (LF or CR LF), one of the
    currency signs `$`, `€`, `£` and `¥`, or a letter or combining mark outside ASCII refuse the file,
    wherever they stand. Letters outside ASCII are read in text columns only.
  - **Quoting is strict.** A quote only opens and closes a whole cell, or stands doubled inside a quoted one. A
    line break inside a quoted cell refuses the file, and every row has as many cells as the first.
  - **A cell outside the text columns is empty, a label or one amount.** A label holds no digit. An amount is
    an optional sign or enclosing brackets, at most one currency sign or three-letter code before or after it
    with at most one space between, digits written whole or in groups of three by the declared group mark, and
    an optional declared decimal mark with digits after it. Any other cell with a digit refuses the file: an
    exponent, a percent sign, a footnote, an `=`, a mark such as `CR`, a date or an identifier in a column not
    declared as text.
  - **In a comma file, a bare comma that may group digits refuses the file.** `1,234,567.89` written without
    quotes is three cells, and `Total 12,345.67` is two; a bare cell that ends with one to three digits, then a
    bare cell that starts with exactly three, is refused as `forbidden_token_source_ambiguous`, whatever group
    mark and text columns are declared. Quoted, an amount with grouping commas is read.
  - **A refusal names a place, never a value.** The error carries the source's place in the list, a line and a
    column. `forbidden_token_source_layout_mismatch` and `forbidden_token_source_cell_unreadable` are new;
    `forbidden_token_source_hidden_mark`, `forbidden_token_source_malformed_quotes`,
    `forbidden_token_source_encoding`, `forbidden_token_source_unscreenable` and
    `forbidden_token_source_ambiguous` keep their names for the strict rules.
  - **What is listed has not changed.** Each amount becomes the same value hash and digit forms as an entry of
    `forbidden_token_file`; one of fewer significant digits than `forbidden_token_min_digits` is read and not
    listed, as before. A figure inside a column declared as text is not listed.
  The rules a source is read by are 28, and 29 with `"forbidden_token_round_figures": "list"`; 26 and 27 are
  retired with the reader they described. `scripts/figure_source_mutants.py` replaces
  `scripts/figure_source_corpus.py`: it damages synthetic sources with planted amounts and checks each mutant
  against a second reader and against the planted amounts.

### Fixed

- **The state folder keeps itself out of Git.** A command run without `init` first, such as
  `doctor` or `plan`, or against another repository through `--repo`, left `.finassist/` with
  the audit log untracked and not ignored, so one `git add -A` committed it. finassist now
  writes a `.gitignore` holding `*` into a `.finassist` folder, or a state folder it has just
  created; your own `.gitignore` is never edited, and a folder you named that already existed
  is left alone.
- **An ancestor folder that cannot be read no longer stops the command** while finassist looks
  for the repository that holds the state folder; it counts as holding no `.git`.
- **On Windows, a tool named with its suffix is found.** The search of `PATH` always added a
  suffix, so a name such as `pwsh.exe` was looked up as `pwsh.exe.EXE` and reported missing.

## 0.12.0 - 2026-11-23

### Upgrading

**Coming from 0.10.0.** 0.11.0 was tagged but never published, so 0.12.0 is the first release on PyPI
after 0.10.0, and its security fix reaches users only now. Every release up to 0.10.0 looked for Git,
GitHub CLI, Docker and Podman in the directory the command runs in before `PATH`. Run inside a checkout
that held a file named `git.exe`, it ran that file. These tools are now taken only from the absolute
entries of `PATH`. A tool that was reachable only through the current directory, or through an empty or
relative `PATH` entry, is now reported missing: name its directory in full in `PATH`. On other systems
this matters only where `PATH` holds an empty or relative entry. Everything in the 0.11.0 notes below is
also new to users of 0.10.0; read its Upgrading section with this one.

- **Figure sources are not available in this release, and cannot be turned on:
  `forbidden_token_sources_experimental`.** The figure-source reader, planned for a later release, still
  misses amounts written in shapes it does not read, so 0.12.0 does not offer it. A configuration that sets
  `forbidden_token_sources` to anything but an empty list, and a gate policy that holds the key at all, is
  refused by name with `forbidden_token_sources_experimental` before any file is read or any request or
  reservation is made, even beside `"forbidden_token_sources_experimental": true`: listed sources are never
  ignored, and no setting, variable or option turns the reader on. Remove the sources and list the figures in
  `forbidden_token_file` or `forbidden_token_hashes`. A configuration without sources keeps its hash, and
  `init --detect` proposes no figure source. The figure-source entries in the 0.11.0 notes below do not apply
  to this release.
- **The upgrading guide says what an upgrade from 0.10.0 asks of you.** `finassist guide upgrading`
  has an "Upgrading from 0.10.0" section: a table of what changes for a configuration or gate policy
  with and without figure sources, a moved state folder and the new schema identifiers, and the steps
  for a file that lists figure sources, which are not available in this release: list the figures in
  `forbidden_token_file` or `forbidden_token_hashes` and remove the source settings. Its schema
  identifiers and refusal codes are tested against the code.
- **A gate policy may opt in to `NOT_APPLICABLE` for a range with nothing in scope.** With
  `model_review.out_of_scope_ranges: "not-applicable"` and `unreviewable_paths: "skip-and-report"`,
  a range whose every changed file is outside `allow_paths` exits 0 as `NOT_APPLICABLE`, its own
  report document, instead of `BLOCKED` with `empty_model_context`. It is not a review or a pass:
  nothing is read for review or sent. The default is unchanged. A consumer that treats every gate
  report as a review must check `mode`; `report-trace` refuses a not-applicable report with
  `trace_report_not_a_review`. The report always carries `outcome_class: not_applicable`, which its
  schema requires.
- **The state folder can move to the repository root.** If you ran `review`, `propose`,
  `evaluate`, `evidence`, `audit`, `reconcile-budget`, `doctor` or `init` from a subfolder, or with
  a `--config` kept elsewhere, their spending ledger is in that folder's `.finassist`. Such a
  command now stops with `state_location_moved` before writing anything, and
  `finassist state status` names both folders. Pass `--state-dir` naming the folder to keep, or
  move the other aside. An explicit `--state-dir` or `--audit-dir` works as before.
- **Three schema identifiers change for the source rule and the round-figure setting.** The configuration schema
  becomes `urn:finledgerpoli:schema:config:2`, the gate policy schema `urn:finledgerpoli:schema:gate-policy:16` and
  the CI policy schema, which refers to the configuration schema, `urn:finledgerpoli:schema:ci-policy:2`.
  Documents keep their `schema_version`, and a configuration without figure sources keeps its hash. Update a
  pin on a schema identifier or digest.

### Added
- **The figure-source reader's code is in the tree, but no released route reaches it.** It is kept, with
  its tests and its seeded corpus (`scripts/figure_source_corpus.py`), for a later release; in this one any
  setting that lists a source is refused before the file is opened (see Upgrading). The schemas describe its
  settings, `forbidden_token_sources`, `forbidden_token_sources_experimental`, `forbidden_token_round_figures`
  and, in a gate policy, `forbidden_token_source_rule`. Without sources, a gate policy that states
  `forbidden_token_source_rule` or `forbidden_token_round_figures` is refused with
  `gate_policy_source_rule_required`, and a configuration that sets `forbidden_token_round_figures` to `list`
  with `forbidden_token_round_figures_invalid`, before anything is read or sent.
- **A gate report names the kind of stop: `outcome_class`.** `pass`, `fail`, `refused` when every
  reason is a rule that stopped the change on purpose (a content or privacy screen, an edited
  governance file, a size, count or budget limit, the fork rule, nothing left to review), `incomplete`
  when the review did not run to a result (a provider failure, an invalid reply, an outcome or
  spend not reconciled, a setup problem), or `not_applicable`. An unlisted or mixed set of reasons
  is `incomplete`, never a pass. Verdicts and exit codes are unchanged; a report written before the
  field still validates, and one whose class does not match its verdict and reasons is refused. A stop
  raised while validating the model's reply, such as a hidden character or a credential-shaped claim
  in it, carries `outcome_phase: reply` and is `incomplete`: the same codes on the change itself are
  `refused`.
  The checks-only gate reports the same classes and `failed_check_causes`, taken from each failed
  check's receipt (`nonzero_exit`, `killed`, `timed_out`, `output_limit_exceeded` or `unknown`): a
  failed run is `fail` only when every failed check ran and exited nonzero, so a timed-out or killed
  check is `incomplete`. A cause is read only from the artifact the run recorded; a changed one is
  `unknown`, and only a blocked report may name failed checks. The Action has a new `outcome-class`
  output.
- **A gate policy can let one reviewed YAML value through the credential label rules.**
  `model_review.placeholder_credential_occurrences` lists values a person reviewed as public
  synthetic fixtures, such as a CI service container's test password, each bound to its exact
  parsed place and text by a digest that `finassist placeholder-occurrence` prints, never
  printing the value. An entry applies only while that occurrence is present exactly once at
  base, at the merge base and at head; an edit, move or copy lapses it, and the preflight names
  each entry's state. Every other screen still applies. A value let through is sent to the
  provider, and a model may repeat it bare in its report: enrol only values safe to disclose. Needs PyYAML 6.0.3, from the new `yaml` extra; without it, or with another version,
  nothing applies.
- **A seeded finance evaluation suite.** `examples/seeded-finance-cases.json` holds 20 small finance
  routines, each once with one seeded defect and once as a behaviour-preserving twin, for measuring
  recall and false alarms with `finassist evaluate` and `score` (release gate D8). A test runs both
  versions of every case on probe inputs, so each label is shown by execution: every defect changes
  a result and every twin changes none.
- **`finassist state status`: what the tool keeps on this machine, read-only.** Each store in the state
  folder (the audit chain, the evidence stores, patches, workflow runs and locks, history, configuration
  backups, setup) with its size, its tables' row counts or its file count, and its oldest and newest entry;
  any other name in the folder, so nothing goes unseen; and the per-user configuration and cache folders. It
  writes nothing at all, not even an audit entry: a database with a journal or write-ahead file is read from a
  private copy. A store it cannot read in full is listed with its error, never as a smaller count. The first
  part of #120; archiving and cleaning come next.
- **`finassist sarif`: gate and scan results for code scanning.** Converts the report `gate run` wrote,
  or `scan`'s output, into a SARIF 2.1.0 log for an upload step such as
  `github/codeql-action/upload-sarif`. A gate report's schema and own hash are checked first; findings
  keep their severity, file, line and claim, the verdict travels as tool notifications, and the
  upload step computes the alert fingerprint from the checked-out source. With `--expect-head SHA`, a
  report for any other commit is refused (`sarif_head_mismatch`), so a stale report is not uploaded
  against the wrong commit. `finassist report trace --expect-head SHA` refuses the same way
  (`trace_head_mismatch`) before writing the trace.
- **`finassist state clean`: remove what is certainly safe, list the rest.** A dry run unless
  `--apply`. It removes only configuration backups beyond the newest ten of each kind and this
  tool's own temporary leftovers older than a day, and lists every other store with the reason it
  is kept: the audit chain and evidence are evidence, patches serve rollback, workflow runs can
  count for readiness, lock files keep one workflow to one process, and history journals reconcile
  the budget. `--apply` removes nothing unless the audit chain verifies and records the command's
  start, and then records counts and bytes. Only the names the writers give backups count, a
  link, or on Windows a junction, is never followed, and an entry replaced after it was listed is
  not removed. Part of #120.
- **`doctor --format text`: the report for a person at a terminal.** The verdict first, each blocker by its
  code with its hint and its remedies, what each remedy changes and what else it does, and the next command.
  It works on the health report and on both range preflights, and prints only fields it knows, so no key
  value or file content can reach it. JSON stays the default and the contract; the exit codes are the same.
- Doctor lists Git capabilities, local configuration/state/settings/cache paths, writable-directory estimates and a deduplicated key-use table with separate host permissions and limits for configuration and supplied gate policy. Proxy/custom-CA variables are named without values; no connection or write probe runs.
- Published document-contract schemas and offline `finassist config schema --kind NAME`
  exports for configuration, policies, workflow templates, packets, model gate/review
  reports and evaluation suites. Runtime screening, integrity checks and approvals
  remain required.
- Evaluation and history suites also accept `schema_version: 1`, preserving the
  original canonical document for approval hashes. Conflicting aliases and non-integer
  version values are refused; existing integer `version: 1` inputs keep their hashes.
- **Remedies measured on real changes, and each change says where its setting is.**
  `scripts/remedy_scenarios.py` sets up each reference repository once and then follows the first
  option of every remedy on each later change, on both routes, until nothing but authorization is
  in the way. Each change ends ready as drafted, remedied, needing a decision, or with a remedy
  that fails or never settles. The first run found changes a setting would clear with no remedy
  naming it: an unsupported file type, a blob that is not text, a private name, and a file left out
  of the configuration route for a reason other than `allow_paths`. Each now has its remedy, and a
  file outside a gate's scope is offered leaving it out before widening the scope. No remedy
  proposes `allow_network`, `allow_partial_review` or `allow_local_readiness`: CI policies and
  workflow packs refuse them, and only a person grants them. Every change also carries `pointer`,
  the setting's place in the document as a JSON Pointer, so a program needs no knowledge of where
  a gate policy keeps it. Release gate B9 holds the measurement.
- **`doctor` lists remedies a program can read.** For a range, each blocker with a mechanical fix
  now has an entry in `remedies`: the document to edit, the setting, and the value, bound or paths
  that clear this instance, with what else the change does (`sends_more`, `spends_more` or
  `leaves_files_out`). A script or a coding agent can propose the fix without parsing a hint.
  `doctor` still edits nothing, and an option that sends or spends more is never listed before one
  that does not. A blocker that needs a decision, such as a credential in the change or approval
  to use the network, has no remedy. An option is listed only when it is known to clear its
  blocker. A higher file limit is proposed only when Git's metadata gives the size of both
  versions of every refused file, because the refusal reports only the first version it met. A
  file under a gate fixture root gets no file-limit remedy: it has a limit of its own. A path is
  proposed for `allow_paths` only if it is a valid entry there. Leaving files out is offered only
  when another file stays in the review. A new test sets up wrong configurations and policies one
  at a time and applies every option: each must clear its blocker, and following the first option
  each time must reach `ready`.

### Changed
- **A release is published only after its own wheel passes the tests.** A gates job in the release workflow checks
  that the wheel and the sdist are, byte for byte, what an independent build of a clean checkout of the tag makes,
  and that the sdist builds the wheel; it installs the wheel by its hash and runs the whole test suite and the demo
  against it. The publishing job waits for it and publishes only files with the digest it tested. Release builds
  are now reproducible: dated by the tagged commit (`SOURCE_DATE_EPOCH`), with the sdist re-packed in a fixed order
  with fixed times and owners (`scripts/normalize_sdist.py`). The
  build preflight now requires the `pypi` environment to deploy only `v*` tags, and two tag rulesets: one that keeps
  release tags from being moved or deleted, with no bypass, and another that restricts creating them. A required
  reviewer is optional. Forks that publish need the same environment rule and rulesets.
- **`plan` warns on an empty range, and two first-run refusals are named.** A range that changes no
  files still exits 0 and writes its packet, and its summary now carries
  `warnings: [{code: "empty_review_scope", hint}]`; the hint says that on the branch itself the base
  is the commit before the change, such as `HEAD~1`. A JSON input file that does not exist, or is not
  a regular file, is `input_file_not_found` instead of `invalid_input`, without echoing the path. A
  folder that does not exist or is not inside a Git checkout is `not_a_git_repository`, when Git says
  so and no `.git` entry is found at the folder or above it; any other Git failure stays
  `git_read_failed`, and `init` keeps `init_repository_required`.
- **The branch-protection template requires one check, `all-checks`.** It passes only when every job ran and
  passed, so a job its condition skips, as the Windows and macOS jobs of a private repository's draft, is never
  a required check that waits forever or reads as passed. The template stays unapplied; adapt it to your own
  check names.
- **`doctor` names the request size when a change has too many files.** A gate preflight that stops
  with `gate_file_count_exceeded` reads no file content. It now also warns
  `request_lower_bound_exceeded` when the files it would send are already larger, in both
  versions together, than `max_request_bytes`, read from Git's size metadata alone. So one run
  names both limits. No warning when another path is refused, a rule file changed or a file
  would be ignored; the gate's verdict is unchanged.
- **`check` takes the two skip settings the review routes have.** With `private_paths: skip-and-report`
  a private name, such as a CSV fixture, is left out of the recipe's snapshot unread and counted
  (`withheld`); with `unreviewable_paths: skip-and-report` a file that cannot be reviewed is left out
  and counted by reason (`omitted`). As on the review routes, a name that matches a configured
  sensitive pattern still refuses rather than being withheld, and a link or a submodule still refuses
  rather than being left out. Under the defaults the export refuses as before, and its manifest is
  unchanged.
- **`init --detect` reviews a repository in any common language, and a gate policy can say which
  suffixes it reviews.** Detection knew 11 source suffixes, so a C#, C++, Ruby, PHP or Swift
  repository got `no_source_detected` and `--write` was refused; and the gate always used the built-in
  `text_suffixes`, so even Kotlin, which the credential screen reads as code, was refused there.
  Detection now recognises 55 source suffixes. When a repository's source uses some outside the
  default list, both drafts propose `text_suffixes` with them added, and the warning
  `text_suffixes_proposed` names those the credential screen reads with the strict text rules. A gate
  policy's `model_review` takes `text_suffixes` like the configuration; a data or binary format there
  is refused. Drafts for repositories in the default languages are unchanged.
- **A recipe container's limits are settings.** `runner_memory_mb`, `runner_cpus`, `runner_pids` and
  `runner_tmp_mb` set the memory, CPUs, process count and `/tmp` size that `check` gives a
  `docker` or `podman` recipe. They were fixed in code and undocumented; the defaults are the old
  values (1 GiB, 2 CPUs, 128 processes, 256 MiB), and at their defaults they leave the configuration
  hash as it was.
- **The configuration guide says which match mode covers a digit-string guard.** Use `digits` when
  replacing a guard that matches digit strings; `value` compares numeric values and does not provide
  equivalent coverage.
- **Running or resuming a stopped workflow run exits 1.** `workflow run` and `workflow resume` on a
  cancelled or abandoned run returned its report with exit 0, so a script could read a run whose
  checks never completed as a success. The report now carries `workflow_run_cancelled` or
  `workflow_run_abandoned` and the command exits 1. `workflow cancel` and `workflow abandon` still
  exit 0 when they stop the run as asked.
- **`init --detect` leaves room in the file limit.** `max_file_bytes` was fitted to the largest
  reviewed source file, rounded up to 16 KiB. That file is often the one changed most, and when its
  next version grew past the limit it was left out of review, so under `skip-and-report` a range
  could pass on the rest. The draft now leaves one and a half times the largest file, the room the
  packet limits already leave, up to 2,000,000 bytes; the evidence gives the size and the factor.
  Existing configurations and policies are unchanged.
- **The credential screen finds more, and admits fewer placeholders.** A change that passed before can
  now be refused; `finassist doctor` names the rule and the lines.
  - A signed web token is found by decoding its structure, so spaced or empty JSON is found too, and
    one whose JSON cannot be settled within the screen's bounds is refused rather than passed.
  - A password in a URL's user information is refused unless it is a complete template, such as
    `${DB_PASSWORD}`, also after an empty user name, as in `redis://:password@host`.
  - Access, auth, refresh, session and bearer token labels are screened, and an unquoted value may
    hold `!#$%&*?~^`.
  - A placeholder is a value made only of words from a fixed list, including a marking word such
    as `YOUR_API_TOKEN_HERE`; text merely affixed to a placeholder word is a credential.
  - `scripts/secret_screen_accuracy.py` and `scripts/hidden_text_accuracy.py` measure the screens on
    synthetic labelled corpora.
- **A `.gitignore` change that only appends ordinary patterns no longer needs separate review.**
  Each changed rule file must keep its version at the base and the merge base as its exact first
  bytes, ending at a line boundary, and add only patterns that are not negated, blank lines or
  comments: such a change can only make more paths ignored. Any removed, edited or reordered line,
  added negation, deleted or linked file, or added text that is not plain UTF-8 still stops the
  gate with `gate_ignore_change_requires_review`, in the gate and in `doctor` alike.
- **One state folder for every command (#120).** Without `--state-dir` or `--audit-dir`, every
  command keeps its private state in the `.finassist` folder of the repository holding `--config`
  (outside a repository, of the folder holding it), or without `--config`, of the repository
  holding `--repo` or the working directory. Before, `review`, `propose`, `evaluate`, `evidence`,
  `audit` and `reconcile-budget` used the working directory, so running them from two places split
  the spending ledger in two, each half enforcing the budget alone. `state status` reports which
  rule chose the folder, and `doctor` warns about a ledger left at the old place.
- Doctor accepts --config alongside --policy or --policy-file for additional diagnostics;
  the gate still uses only the selected policy. This combination previously exited 2
  with doctor_policy_options_conflict and now returns the selected preflight's 0/1 status.
- Doctor's key_variable_set keeps its existence meaning (true even for an empty value).
  key_state distinguishes missing/empty/set. Preflight key_value_read changes from false
  to true when any selected value is inspected for emptiness, including diagnostic config
  keys beside a policy key. Plain doctor also reads an offline configuration's explicitly
  named key and reports that in its new key_value_read field; no value or length is emitted.
  Empty keys that previously reported ready now block with provider_key_empty; runtime requests use the same codes
  before reserving spend. Absent keys use provider_key_missing.
- Plain doctor now exits 1 for missing/unusable Git; keys, directory writability and
  package problems are installation warnings and retain exit 0. Range preflights include
  all environment blockers for their selected route in top-level blockers/status and
  return 1 when blocked. Other-route diagnostics remain warnings.
- Doctor reports the running code version, interpreter/tool paths, and package resource
  checks. Metadata mismatch or missing/malformed hints, guides or schemas warns locally.
  Windows writability is null (ACLs unchecked); POSIX uses os.access without a write probe.
- Provider failures use provider_timeout for timeout/HTTP408, provider_connection_failed
  for connection/protocol failures and provider_http_server_error for HTTP5xx, instead
  of generic provider_transport_failed/provider_http_error. Gate reports preserve the code and safe numeric HTTP
  status in optional reason_details. Unknown charges remain reserved, with no retries.
- Acceptance changes: synthetic suite versions `true` and `1.0` are refused as
  `invalid_eval_suite`; both suite types accept agreeing integer `version` and/or
  `schema_version` aliases without rewriting their approval bytes. A packet's
  related `rule_version: true` is now `packet_schema_invalid` (exit 2 instead of
  acceptance); a nonobject synthetic case is `invalid_eval_case` instead of
  `invalid_input` (still exit 2). Structural packet/report refusals use
  `packet_schema_invalid`/`review_schema_invalid`. Source screening, coverage,
  hashes, approvals and byte limits remain additional runtime checks.
  Malformed packet path/status values and suite structures that previously raised
  Python exceptions now report packet_schema_invalid, invalid_eval_case or the
  corresponding history_*_invalid code; malformed packet modes report
  packet_mode_invalid. Existing field-specific refusals (including related version,
  coverage, configuration mismatch and unsafe empty paths) retain their codes.
- Plain `init` detects the committed project layout; `--template` retains the fixed layout.
  An explicit detected write can refine the exact untouched plain-init output once, with
  recovery bytes kept locally; every other existing output remains refused. Setup reports
  a local `.finassist/` Git exclusion or the manual rule to add. Empty repositories get
  an empty source allow list. Help and the readable guide index show a starting path;
  `guide --json` retains the structured index. The quick start uses one-line commands.
  Gate acceptance, screening, provider approval and budget rules are unchanged.

### Fixed
- **The configuration preflight said `ready` for a review that would stop at once (#134).** It
  never checked the state folder its suggested `review` would use. It now finds that folder by
  the same rule as the review, and blocks when the folder cannot be written
  (`doctor_directory_unusable`) or when a ledger left at the old place would make the review
  refuse (`state_location_moved`).
- With no home folder for the user (no `HOME` and no entry for the user, as in a minimal
  container), plain `doctor` ended in a traceback. The user folders now report
  `user_directory_unavailable`, `doctor` lists them as unusable and exits as it does for its
  other installation warnings (#134).
- Sixteen tests left a `.finassist` folder in the directory the suite runs from. Each now runs
  in its own temporary folder, and a guard in `tests/conftest.py` fails any test that leaves
  one behind (#134).
- Doctor terminates when a missing drive or root has no existing ancestor; unexpandable
  tilde-user paths report doctor_directory_unusable instead of crashing.
- Empty selected key variables now block both range preflights. Only presence and emptiness are inspected; no key value is reported. HTTP failures retain numeric status, with distinct 401/403/404/429 codes and hints; response bodies remain suppressed and unknown spend stays reserved.
- Document schemas now use stable contract URNs rather than package release URLs,
  including the configuration schema's `$id`. The schema CLI reads installed
  resources; `export-kit` includes every canonical schema and the generator has
  a read-only `--check` mode.
- Evaluation, history, packet and saved-review structural validation shares the
  exported contract and enforcing-module limits, with boundary and runtime-call
  regressions. CI policy schemas now constrain configuration and repository names,
  and reference the complete version-1 workflow-template structural schema exported
  from the existing loader. Runtime template acceptance and approval gates are unchanged.
- **`doctor` blocked a range for a file under `generated_paths`.** The configuration preflight
  refused it as `scope_incomplete` and reported the coverage as incomplete, while the review and
  triage count a configured generated file as outside the scope and go ahead. `doctor` now agrees
  with them: the file is listed as omitted with its reason and blocks nothing.
- Plain init outside a Git repository reports `init_repository_required` with repository/template remedies; corrupt Git configuration keeps its read error.
- **The gate named a setting it does not have.** A change whose packet is over the gate's packet
  limit, the larger of 2,000,000 bytes and `max_request_bytes`, was refused as
  `packet_limit_exceeded` with the configuration route's hint: raise `max_packet_bytes`. A gate
  policy has no such setting. On the gate route the hint now names `max_request_bytes`, and so
  does the remedy. Found by following the remedies on a real 45-file change.

## 0.11.0 - 2026-11-12 (tagged, never published)

### Upgrading

**Upgrade now if you run finledgerpoli on Windows.** Every release up to 0.10.0 looked for Git,
GitHub CLI, Docker and Podman in the directory the command runs in before `PATH`. Run inside a
checkout that held a file named `git.exe`, it ran that file. 0.11.0 takes these tools only from
the absolute entries of `PATH`. A tool that was reachable only through the current directory, or
through an empty or relative `PATH` entry, is now reported missing: name its directory in full in
`PATH`. On other systems this matters only where `PATH` holds an empty or relative entry.

No evidence-store migration is needed, and gate reports keep schema version 2. Upgrades never edit
project configuration or evidence. A 0.10.0 configuration and gate policy load unchanged, and an
unchanged configuration keeps its hash, so reviews, saved check records and workflow plans
recorded by 0.10.0 still count. The settings added in this release are left out of the hash while
they have their defaults. If you are coming from 0.9.0 or earlier, the notes below still apply.

Behaviour that scripts may depend on, each described in full under Security, Changed and Fixed:

- **More is refused.** Ten more credential formats are refused wherever they stand. Text a
  reviewer cannot see is refused on every route as `hidden_characters`. More names are private:
  a private name behind a dot, and files where tools keep a login. When a configuration lists
  confidential figures, `plan`, `review` and `propose` now screen for them, as the gate did.
- **Less is refused.** A credential-named field that is given a reference, such as a variable, a
  call or an environment lookup, is no longer refused as a credential. A literal still is.
- **Model replies.** A reply that is wider than JSON, or gives a key twice in one object, is
  refused as invalid JSON on every route: `review_json_invalid` from a review and a gate,
  `proposal_schema_invalid` from a proposal, and `provider_transport_failed` for a provider's
  envelope.
- **Gate.** A range that changed only withheld files used to stop with
  `gate_ignore_check_unavailable`. It now reports `review_scope_entirely_withheld`.
- **`doctor`.** A credential refusal names the rule and the lines. A range blocked only by a
  file's size also gets the warning `request_lower_bound_exceeded` when the change is already
  over the request or packet limit.
- **`init --detect`.** The budgets it drafts cover one request at the packet limit it proposes,
  hidden directories are listed in `allow_paths`, and the gate policy it drafts is one the gate
  accepts.

This release makes no claim about review accuracy: a PASS means that no blocking finding was
reported, not that the change is free of defects.

### Security
- **A program in the current directory is never run as Git, GitHub CLI, Docker or Podman.** These
  tools are now taken only from the absolute entries of `PATH`. Before, the lookup went through
  the standard library's `shutil.which`, which on Windows also searches the directory the command
  runs in, and on any system follows an empty or relative `PATH` entry. So on Windows, running
  `finassist` inside a checkout that held a file named `git.exe` ran that file. A checkout under
  review must never choose the program that reads it. `finassist update` finds `pipx` and `uv`
  the same way. This affects every release up to 0.10.0 on Windows, and other systems only where
  `PATH` holds an empty or relative entry.
- **The credential screen knows ten more formats.** Each has a shape its issuer publishes: Stripe
  live secret and restricted keys, Slack tokens, a Google API key, npm, PyPI and GitLab tokens, a
  SendGrid key, an Azure storage account key, and an encrypted or PGP private key block. A known
  format is refused wherever it stands: in any file, under `placeholder_credential_paths` too,
  in a request and in what a model returns. Before, such a token was refused only where a
  credential label stood before it. Each format was measured first: none refuses any of the
  4,135 file versions of the reference changes that the screen accepts. A Stripe test key, a
  publishable key and a public key block are not refused. A refusal names its rule:
  `stripe_live_key`, `slack_token`, `google_api_key`, `npm_token`, `pypi_token`,
  `gitlab_token`, `sendgrid_key`, `azure_storage_key` or `private_key_block`.
- **The confidential-figure screen missed figures written beside ordinary punctuation.** In 0.10.0
  and earlier, a listed figure could pass when it sat against a single parenthesis, as in
  `(48,213.57 before)`, after a dotted prefix, between neighbouring number columns, or inside some
  exponent forms. A generated test (each figure in every notation, sign and surrounding) found
  12,659 of 207,636 cases passing, 6.1%, in the notations 0.10.0 documented as read. The screen is
  rebuilt on one reader of digit runs, and the test, now 291,357 cases, finds none.
  - It also reads decimal commas (`6.729.102,50`), apostrophe, thin-space and figure-space groups,
    fullwidth and Arabic digits and marks, a leading point, character escapes and HTML character
    references.
  - In `.py` files a string or bytes value that differs from its source text is screened too: a
    spelling escape, a line continuation, or adjacent literals.
  - If you rely on the screen, upgrade. A packet that 0.10.0 passed can be refused now, with
    `forbidden_token_present`.
- **`plan`, `review` and `propose` had no figure screen.** Only the gate did, so a range that
  `doctor` called ready could carry listed figures on the configuration route. See Added.
- **A private name hidden behind a dot was reviewable.** `.secrets/`, `.data/`, `.credentials.json`
  and other hidden spellings of the private names were not refused, so a file under one could be
  sent for review once its directory was allowed. A hidden spelling is now the same name, at any
  depth and on every route.
- **Credential stores are private by name.** Files where tools keep a login are refused wherever
  they sit: `.netrc`, `.pypirc`, `.git-credentials`, `.docker/config.json`, `.kube/`, `.gnupg/`,
  `.config/gcloud/`, `.config/gh/` and the others listed in `docs/configuration.md`. The content
  screen does not recognise every one of them, such as the encoded login in a Docker `auths` entry.
- **Text a reviewer cannot see is refused on every route.** Nothing screened file content, a request
  or a model's reply for hidden characters, so a change could show its reviewer one thing and send a
  model another: a bidirectional override that reorders a line, a sentence in tag characters that
  nothing displays, a zero-width character inside a name. These are now refused with
  `hidden_characters` in both versions of every changed file, in every other field of a request, in
  the instructions a profile or a policy supplies, and in what a model returns. Emoji selectors,
  joiners and direction marks pass where ordinary text puts them, and are refused anywhere else,
  such as inside a word of plain ASCII. The refusal is never turned into leaving the file out, and
  `doctor` names the rule, the version and the lines. Nothing that was refused before changes its
  code: a hidden character in a file name is still `unsafe_path`. On the 225 reference changes,
  one of them holds a refused character and the emoji in 24 keep passing. It was blocked for its
  size already, so the first-run numbers above do not move. See `docs/security-design.md`.

### Added
- **`placeholder_credential_paths`: review test files that hold made-up logins.** A fixture with a
  field named `password` and a value that was never real refused the whole range, because the
  screen cannot tell it from a real one. List such files in the configuration, or in a gate
  policy's `model_review`: a directory prefix ending in `/`, an exact path, or a pattern with `*`
  that names more than a kind of file, so `*.test.ts` is accepted and `*.py` is refused.
  The credential label rule is then not applied to them, and they are sent as they are. Known
  token formats, account numbers, listed figures and `extra_sensitive_patterns` are refused there
  as everywhere. The list is empty by default, an empty list leaves the configuration hash as it
  was, and `doctor` names each file the setting covered and warns with
  `credential_labels_not_screened`. On 225 reference changes at pinned commits, with test paths
  listed on top of both skip settings, a gate is ready for 195 (87%) and the configuration route
  for 185 (82%).
- **A credential refusal says which rule and which lines.** Both `doctor` reports, and the error
  `plan` prints, now name the rule (`credential_label`, `github_token` and so on), the version of
  the file (`base` or `head`) and up to 20 line numbers. This is local output only, and it never
  holds the value. `scripts/first_run_scenarios.py` counts content refusals by rule and file
  suffix, and measures `unreviewable_paths: skip-and-report` as a third variant on each route.
- **Confidential figures on the configuration route.** `forbidden_token_file` and
  `forbidden_token_hashes` are now configuration settings too, with the gate's rules:
  - `plan` screens the instructions, every changed file and related context, and names the file
    that holds a figure in local output only;
  - `review` and `propose` load the list again, screen the packet again before sending and
    screen what the model returns. They take `--repo` for the check that the list sits outside
    the repository;
  - `doctor --base --head` lists each file that holds a figure, and reports `figure_screen`
    (`configured`, `listed`) so a ready report says whether any figure screen ran;
  - a request prepared without the screen is refused with `forbidden_token_guard_required`.

- **Figure lists from files you already hold, and matching by digits.** For a configuration and
  for a gate policy alike:
  - `forbidden_token_sources` names up to 16 delimited files, such as custody exports. Every cell
    that holds exactly one number of enough significant digits is listed, in any notation. Dates
    and cells with other text are not;
  - `forbidden_token_match: "digits"` also refuses the same significant digits at any scale and a
    two-place rounding in either direction, as common figure guards do. It leaves out digits
    inside a hexadecimal word such as a commit id. `forbidden_token_min_digits` (5 unless set)
    is the fewest significant digits a figure may have;
  - `doctor --base --head` reports the match rule and how many figures and digit forms are listed.

  Unset, nothing changes. New codes: `forbidden_token_source_invalid` and
  `forbidden_token_match_invalid`.

- **Leave out files that cannot be reviewed, and name them.** `unreviewable_paths: "skip-and-report"`,
  in a configuration or a gate policy, reviews the rest of a range when a changed file has an
  unsupported suffix, is over `max_file_bytes`, is not UTF-8 text or is outside `allow_paths`.
  - The packet's `omitted` list names each file left out with its reason, so the reviewer knows
    what it does not see. A private path is never named.
  - Coverage is incomplete wherever it is checked, and a gate report's `coverage.withheld` counts
    every changed file that was not reviewed.
  - `deny_paths`, a change to the policy or a `.gitignore`, credential content and a listed figure
    still refuse.

  Unset, nothing changes. New codes: `invalid_unreviewable_paths` and the warning
  `unreviewable_paths_left_out`.

### Changed
- **A gate accepts what it refused before: a credential-named field that is given a reference.**
  In TypeScript and JavaScript (`.ts`, `.mts`, `.cts`, `.js`, `.mjs`, `.cjs`), Go, Java, Kotlin
  and SQL files the credential screen now finds the strings and comments first. A string literal
  needs quotes in these languages, so an unquoted value in code is an expression: a field named
  `password` that is given `process.env.DB_PASSWORD`, a member, a call or a column is no longer
  refused. In any file read with its path, a quoted value that is exactly one expansion, such as
  `${NAME}` or `${{ secrets.NAME }}`, is a reference too, and in YAML a key under a
  credential-named key is not its value. On 225 reference changes at pinned commits, with both
  skip settings, a gate is now ready for 180 (80%), up from 173, and the configuration route for
  174 (77%), up from 166. Changes that a gate blocks for credential content fall from 36 to 28,
  and no file is newly refused.
- **What is still refused, and what the new reading costs.** A quoted literal is refused as
  before, and so is a reference whose expression holds one: after `||`, `??`, `?:` or `+`, as a
  later argument, as the argument of `orElse`, `default` and similar calls, or handed to a call
  that hashes, encodes or wraps it. A number of 12 or more characters in the expression is
  refused the same way. Only the name a lookup is given, the text of an error and a
  field of an argument object are not counted, and a call is a lookup only when every word of
  its name is a lookup word. A string, a comment, a
  number, `.jsx` and `.tsx` files, a script that holds markup, and any file that does not read
  cleanly as its language keep the strict rules, and so does everything read without a path: a
  name, a setting, and what a model returns. The cost is stated in `docs/security-design.md` and
  tested in `tests/credential_cases.py`: inside a block of a script an unquoted value passes
  whatever it spells, and a settings line with a dotted name passes when it is saved under a
  code suffix. Neither passed before.
- **Review output may repeat such a reference exactly.** A model that quoted a line such as a
  `password` field given `get_password()` from the source it was sent had its whole reply
  refused, in Python too. The label, separator and value are now accepted when they stand in the
  screened source exactly so and nothing after them on the line holds a quote mark or an equals
  sign. The quote must also end its expression: in prose as a code span with only plain prose
  after it to the end of its clause, in code at the end of its line with nothing left open. The
  same label with any other value is refused as before.
- **In Python, a credential-named literal that is one expansion is no longer refused,** by the
  same rule as in other files.
- **Adding these settings does not change the configuration hash.** A setting marked this way is
  left out of the hash while it has its default, so saved check records, workflow plans and
  readiness evidence from 0.10.0 still count after the upgrade.
- **A gate can refuse what it passed before, when the policy lists figures:**
  - the notations above are now read as the listed figure;
  - a `.py` file that tokenizes but does not parse is refused with
    `forbidden_token_python_unreadable` when a string in it has a spelling escape, a line
    continuation or an adjacent literal;
  - a listed whole number no longer refuses a decimal that merely starts with it. `73026.04`
    passes when `73026` is listed, in every surrounding; 0.10.0 refused it in some.
- **Every route refuses more names as private.** A range that changes a hidden spelling of a
  private name, or a credential store, is refused with `private_path`, `gate_private_path` or
  `private_profile_path`, or withheld under `private_paths: skip-and-report`. On nine real
  repositories no tracked file and none of 225 recent changes is affected.
- **Under `private_paths: skip-and-report`, a gate withholds a private name whatever its suffix.**
  A private file with a suffix no review reads, such as a `.jsonl` file under `data/`, refused the
  run with `unsupported_file_type`; `plan` already withheld it. Without the setting it still
  refuses, now as `gate_private_path`.

Nothing else about what a gate accepts, authorizes or spends has changed.

### Fixed
- **`doctor` says in the same run when a size-blocked change is also too large as a whole.** When
  file-size refusals are the only path blockers, both routes of `doctor` now warn if the sum of
  both committed file versions already exceeds the request or packet limit. The advisory reads Git
  object sizes only, excludes omitted and withheld files, and leaves every blocker and gate
  acceptance rule unchanged.
- **A hidden character is the last refusal of a configuration.** A hidden character in a profile
  checklist or in the endpoint was reported before a later fault of the same configuration: a
  match of the project's own patterns, a field that is not valid. Whatever else is wrong is now
  reported first, as it was before the hidden-character screen existed. A configuration with a
  hidden character and nothing else wrong is refused as before.
- **The configuration that `init --detect` drafts can pay for the packet limit it proposes.** The
  draft raises `max_packet_bytes` to fit the largest recent change, and it kept the default budget
  of USD 1 a run. With prices stated, a change near that limit was then refused with
  `run_budget_exceeded` by the very draft that had made room for it. The gate policy draft already
  set its budget to one request at its limit. The configuration draft now does the same, by the
  configuration route's own arithmetic. Each of the three budgets is checked on its own, so a
  day or a month too small for one request is raised beside a run budget that is enough.
  `max_run_usd`, `daily_budget_usd` and `monthly_budget_usd` appear in the proposal only when the budget
  you have is not enough, with a `budget_raised_for_packet_limit` warning that states the amounts.
  A budget is never lowered, and without a provider, a model and both prices nothing is proposed.
  On 225 reference changes at pinned commits, 11 were blocked on the configuration route by a
  budget alone. With both skip settings that route now has no setup blocker for 185 (82%), up
  from 174, and the gate route is unchanged.
- **A reply that is wider than JSON is refused as invalid JSON on every route.** Python's reader
  takes `NaN` and `Infinity`, turns a number too large to hold into infinity, and stops on deep
  nesting with an error of its own. A deeply nested reply ended `review` and `propose` with a
  traceback, and a gate blocked it as `gate_input_or_audit_unavailable`. A provider's envelope
  nested like that ended the call the same way. Such text is now refused where it is read:
  `review_json_invalid` from a review and a gate, `proposal_schema_invalid` from a proposal, and
  `provider_transport_failed` for the envelope. `NaN`, `Infinity` and a number too large were
  refused before as well, by the schema that came next; they now get the same refusal as other
  text that is not JSON. No route returned a PASS for such a reply before.
- **A gate run no longer ends without a report when a model writes a line number as `2.0`.** The
  run ended with `gate_report_invalid`. A number with a point or an exponent whose digits say
  it is an integer is now read as that integer, exactly, on every route, which is how the reply
  schema reads it. A number that only rounding would make an integer, such as
  `2.0000000000000001`, is refused as invalid JSON.
  And a gate that is refused while it gives its findings their identifiers now blocks with that
  reason, and its report is valid.
- **A key given twice in one object of a reply is refused as invalid JSON.** The last value was
  taken before, without a word. Which of the two a model meant is not for the reader to choose.
- **A credential is reported before a hidden character in every reader of several texts.** Six
  readers screened each text in turn: the cases of an evaluation suite, the files of an export,
  the methodology documents of a workflow, the packs of a workflow bundle, the checklists of a
  configuration, and the context and candidates of a triage request. A hidden character in an early text was then reported
  before a credential in a later one, so the refusal depended on their order. Nothing got
  through either way. An export still never writes a file that holds a hidden character. A test
  now reads the source for a screen that runs on each of several texts.
- **A gate range that changed only withheld files was refused with the wrong code.** It reported
  `gate_ignore_check_unavailable`; it now reports `review_scope_entirely_withheld`.
- **On macOS a check could fail with `PermissionError` when its command exited as the runner stopped
  reading its output.** macOS refuses to signal a process group that holds only a zombie, and the
  runner raised that refusal when it came a moment before the exit was reported. The signal is now
  tried again until the group is proved to hold only a zombie. A group with a live member still
  raises.
- **`init --detect` left hidden directories out of `allow_paths`.** A change to `.github/workflows/`,
  to a tool's settings directory or to a root file such as `.pre-commit-config.yaml` then left every
  range that touched it incomplete, or refused by a gate. On nine real repositories that was the most
  common blocker: it left something out of 56 of 225 changes, and in 43 of them nothing else. The proposal now lists hidden directories and root dotfiles that
  hold reviewable text. Private ones are never proposed, read or sized, at any depth: `.env` files,
  hidden spellings such as `.secrets/`, and credential stores such as `.docker/config.json`. A
  fixture root the gate would refuse, such as `tests/.data/`, is no longer drafted either.
- **`init --detect` drafted a gate policy that the gate refused.** The draft listed private files
  found inside reviewed directories under `deny_paths`, and the policy check refused any policy whose
  `deny_paths` named a private path such as `.env.example`, `holdings/` or `USER.md`. Every range was
  then blocked with `private_path` or `private_profile_path` before a file was read. On nine real
  repositories this blocked all 25 changes checked in four of them. Now:
  - a `deny_paths` entry may name a private path. It reads and sends nothing, so only its form is
    checked: a literal relative path with no wildcard. `allow_paths` entries still meet the path policy;
  - the draft's `deny_paths` is empty. Private files are refused or withheld by name already, and a
    deny entry would refuse the range even under `skip-and-report`. The proposal counts them under
    `private_paths` and warns with the new `private_paths_inside_scope`, beside
    `private_paths_outside_scope`.

  For a gate: a policy that names a private path under `deny_paths` now loads; it was refused whole.
  A file under such an entry still refuses the run with `gate_denied_path`.

## 0.10.0 - 2026-11-10

### Changed
- **`init --detect` proposes something a repository can use as it stands.** Run on a first adopter's
  repository, the 0.9.0 proposal left out a root roadmap file that every pull request edits, sized
  its limits for one file instead of a real change, kept the default profile and drafted a gate policy
  with 14 required fields absent. Now:
  - `allow_paths` also lists root text files and other directories of reviewable text;
  - without `--purpose` or `--profile`, the profile follows the README and agent instruction files when
    they clearly point to one purpose. Otherwise the default is kept and `purpose_not_stated` warns;
  - `max_packet_bytes` and `max_request_bytes` also fit the largest of the last 40 first-parent
    changes, sized from Git's object headers without reading a file. `recent_change_over_ceiling`
    warns when one can't fit;
  - the gate policy draft is a whole version-2 policy. With `--provider`, `--model`, `--api-key-env`
    and both prices it needs nothing more, and its `max_run_usd` covers one request at the proposed
    limit. Otherwise `gate_policy_missing` lists what is left to choose, and nothing is invented.

  For scripts that read the proposal: `gate_policy_draft` gains `schema_version` and more
  `model_review` fields, `gate_policy_missing` is new, and a stated `--profile` is now recorded in the
  evidence as `stated`. Detection also runs `git rev-list` and `git diff --raw`, both read-only.
- **Larger ranges fit.** `max_packet_bytes`, and a gate policy's `max_request_bytes`, may now be set up
  to 8,000,000 bytes; the ceiling was 2,000,000. A packet holds the earlier and later text of every
  changed file, so a range that touches large files could exceed the old ceiling in any setup.
  - The defaults (120,000 and whatever a policy states) are unchanged, and so is every other limit,
    including `max_file_bytes` at 2,000,000.
  - `review`, `propose`, `workflow` and `verify-gate` read a packet file up to the new ceiling.
  - A gate whose policy keeps `max_request_bytes` at or under 2,000,000 behaves as before. One that
    states more is bounded by that figure.
  - `init --detect` sizes its proposal against the new ceiling.
  - The configuration guide lists what to check before raising either limit: the model's context
    window, `timeout_seconds` and `max_run_usd`.

  This changes what a gate accepts only for a reviewed policy that states a `max_request_bytes` above
  2,000,000, which no earlier version accepted.
- **A gate with `private_paths: skip-and-report` withholds a private path wherever it sits.** A
  private path outside `allow_paths` used to refuse the run with `gate_path_not_allowed`, although
  `plan` and `review` withhold it. It is now withheld unread and counted, like one inside
  `allow_paths`:
  - `allow_paths` only admits files for review, so a file that is never read needs no entry there;
  - a path under `deny_paths` still refuses, and so does any other changed file outside `allow_paths`;
  - the default, `refuse`, is unchanged;
  - `doctor --policy` and `doctor --policy-file` list such a path as `withheld`.

  This changes what a gate accepts. A policy that already sets `skip-and-report` now reviews a range
  it used to refuse, with coverage marked incomplete.

### Fixed
- **Dependabot can read the pinned development environment.** `requirements.txt` pointed at
  `requirements-dev.lock` with `-r`, and Dependabot follows only includes that end in `.txt` or
  `.in`. Its dependency graph job and its weekly pip update job therefore failed on every run.
  `requirements.txt` is now a derived copy of the lock with the same pins and hashes, written by
  `scripts/dependabot_requirements.py` and checked by a test. CI and installs still use
  `requirements-dev.lock`. This changes the repository and the source distribution, not the
  installed package.

### Upgrading

No evidence-store migration is needed, and gate reports keep schema version 2. Upgrades never edit
project configuration or evidence. The configuration hash is the same as in 0.9.0 and 0.8.0, so
reviews, saved check records and workflow plans recorded by either still count. A gate whose policy
states a `max_request_bytes` of 2,000,000 or less derives the same configuration as before. If you
are coming from 0.7.1 or earlier, the 0.8.0 notes below still apply.

Behaviour that scripts may depend on:

- **A gate with `skip-and-report` and a private path outside `allow_paths`.** The run used to end
  `BLOCKED` with `gate_path_not_allowed`. It now reviews the rest, withholds that path and reports
  `coverage: {complete: false, withheld: N}`. `doctor --policy` lists the path as `withheld`, and no
  longer reports `gate_ignored_path` for a withheld path that an ignore rule covers. To keep the
  refusal, leave `private_paths` at `refuse` or list the directory under `deny_paths`.
- **Limits.** `invalid_limit` for `max_packet_bytes` now states a maximum of 8,000,000, and a gate
  policy's `max_request_bytes` accepts up to 8,000,000. Every other limit keeps its maximum.
- **`init --detect` output.**
  - `gate_policy_draft` now has `schema_version: 2`. Its `model_review` adds `enabled`, `max_files`,
    `max_output_tokens`, `timeout_seconds` and `blocking_severities`, and with the provider options
    also the provider fields, both prices, `max_run_usd` and `daily_budget_usd`.
  - `gate_policy_missing` is new.
  - `allow_paths` can list more entries, and `max_packet_bytes` and `max_request_bytes` can be larger.
  - `profile` can differ from the default without `--purpose`. Pass `--purpose` or `--profile` to
    fix it. A configuration written with a different profile has a different configuration hash, as
    with any changed setting.
  - Evidence gains `max_packet_bytes`, `max_files` and `max_run_usd`, and an entry can carry
    `purpose`, `words`, `commit` or `changes_measured`.
  - New warning codes: `purpose_not_stated` and `recent_change_over_ceiling`. `gate_policy_invalid`
    can appear as a warning when a whole draft fails the gate's schema.
- **Hint text** changed for `packet_limit_exceeded`, `patch_limit_exceeded`,
  `gate_request_bytes_exceeded`, `file_limit_above_request_limit`, `request_cap_cannot_fit_file`,
  `invalid_limit` and `private_paths_outside_scope`. Their codes did not.
- **Going back to 0.9.0.** It refuses a configuration whose `max_packet_bytes` is above 2,000,000
  (`invalid_limit`) and a gate policy whose `max_request_bytes` is above 2,000,000
  (`gate_policy_invalid`), and it can't read a packet file over 2,000,000 bytes
  (`input_limit_exceeded`). Lower those limits before downgrading.

Install the release requirements with
`python -m pip install --require-hashes --only-binary=:all: -r finledgerpoli-0.10.0-requirements.txt`.

## 0.9.0 - 2026-11-10

### Added
- **`doctor --policy-file` for a past range.** The gate preflight can read a policy file on this
  machine instead of one committed at `--base`, so a policy can be tried on merged ranges whose
  base predates it. It runs the same checks and reports `policy.source: "working-tree"` with a
  `policy_from_working_tree` warning. It authorizes nothing: a `ready` range gets no `gate run`
  command, and `gate run` still reads only the pinned policy at base. The base route's report
  now carries `policy.source: "base"`.
- **`doctor --repo --base --head` for the configuration route.** Without `--policy` or
  `--policy-file`, the range preflight now checks `plan` and `review` for `--config` (or the
  defaults) and reports every blocker in one run, instead of refusing with
  `doctor_policy_required`. That covers refused, withheld and omitted paths (named in local
  output only), file and packet limits, `scope_incomplete`, settings with no effect, the network
  setting, whether the key variable is set, prices and the reserved spend. Once nothing else
  blocks it runs the real packet builder, so `ready` means `plan` builds the packet. It reads no
  key value, opens no ledger, makes no network call and writes nothing.
- **`doctor` reports evidence recorded under another configuration.** With an audit ledger in
  the state directory it adds `evidence` (saved check records and workflow plans, and how many were
  recorded under another configuration hash) and warns `evidence_configuration_changed` with
  what to run again. The hash still covers every setting with its default, so a default that
  changes between releases is caught too.
- **Mix-ups between file kinds are named.** A finassist.json configuration passed as a gate policy
  now blocks with `gate_policy_is_configuration` instead of a list of schema errors. `--config`
  refuses a gate policy with `config_is_gate_policy` and a CI policy with `config_is_ci_policy`.
- **`audit close-run` for an unfinished command (#69).** A command that was killed, or whose completion
  couldn't be recorded, used to block readiness until the state directory was replaced.
  `finassist audit close-run --run RUN_ID --command NAME` records its outcome as unknown:
  - only a run listed in `incomplete_runs` qualifies, and `--command` must match its recorded command;
  - it never claims success, deletes nothing and leaves open spend for `reconcile-budget`;
  - a late completion from that run is refused, so the unknown outcome can't be replaced;
  - `audit` lists it under `reconciled_runs`.
- **`workflow abandon` for a damaged run (#69).** A run whose own files were missing or changed refused
  every command, and its plan couldn't start a new run.
  `finassist workflow abandon --run-id RUN_ID --approve-plan HASH` closes it:
  - only an unfinished run that fails with `workflow_artifact_missing_or_changed` qualifies;
  - the plan hash comes from the audit ledger, and an interrupted step needs `--confirm-cleanup`;
  - nothing is deleted, its status becomes `abandoned`, and none of its check results count as evidence.
- **`verify-gate` warns about recent recoveries.** A closed run or an abandoned workflow within
  `readiness_max_age_seconds` adds a `warnings` entry, `reconciled_operation`, with the counts. It never
  blocks.

### Changed
- **`plan` names what it refuses.** It now checks every changed name before reading any file,
  and one error reports them all:
  - the first refusal's `code`, plus `refused_count`;
  - under `local`, each refused path grouped by code, up to 20 names per code;
  - for a refusal while reading a file, such as `file_limit_exceeded`, that file under `local.path`.

  Names appear only on this machine's stderr, screened like the names `doctor --policy` shows. The
  error's other fields, packets, reports and audit records still never hold a path. `gate run`
  doesn't print them, since CI logs are often public; `doctor --policy` lists them for a gate range.
- **`plan` reports settings with no effect.** Its summary, and the `local` part of a refusal, now
  carry the `config_warnings` that `doctor` reports. That covers a `finassist.json` not passed with
  `--config`, a `text_suffixes` entry the deny list always refuses, and a paid provider with zero
  prices.
- **`init` reports settings with no effect.** When it writes a configuration that keeps one, for
  example a `text_suffixes` entry copied from `--config`, its output adds `config_warnings`;
  `init --detect` adds them to the proposal.
- **`packet_limit_exceeded` from `plan`** now adds the `limit` and the packet's `bytes`.
- **Hints for refused data and private paths** now mention `private_paths: skip-and-report`, which
  withholds them unread and reviews the rest.

### Fixed
- The 0.8.0 install line now uses `--only-binary=:all:`, like the README and the upgrading guide.

### Upgrading

No evidence-store migration is needed, and gate reports keep schema version 2. Upgrades never edit
project configuration or evidence. The configuration hash is the same as in 0.8.0, so reviews,
saved check records and workflow plans recorded by 0.8.0 still count. If you are coming from 0.7.1
or earlier, the 0.8.0 notes below still apply, and `finassist doctor` now names what to run again
(`evidence_configuration_changed`).

Behaviour that scripts may depend on:

- **`doctor` with a range but no policy.** `doctor --repo R --base B --head H` used to refuse with
  `doctor_policy_required`. It now runs the configuration preflight and exits 0 (ready) or 1
  (blocked). With only part of a range it refuses with `doctor_policy_range_required`.
- **`doctor` reads the audit ledger.** Without a range, it now opens `audit.sqlite` in the state
  directory read-only, if one exists, to report `evidence`. It still writes nothing.
- **`plan` refusals.** A refusal can now carry `refused_count` and a `local` object. Scripts should
  key on `code` and ignore fields they don't know. Every changed name is checked before any file is
  read, so a range with both a refused name and a file that can't be read (too large, for example)
  now reports the name's code.
- **New fields in existing output.** Each appears only when it applies, except `policy.source`:
  - `config_warnings` in `plan` and `init` output;
  - `policy.source` in every gate preflight report;
  - `reconciled_runs`, `abandoned_workflows` and `closed_run` in `audit` output;
  - `warnings` in `verify-gate` output;
  - the workflow status `abandoned`.
- **Changed codes.**
  - A gate policy or CI policy passed to `--config`: `unknown_config_option` is now
    `config_is_gate_policy` or `config_is_ci_policy`.
  - A finassist.json configuration passed to `doctor --policy`: `gate_model_opt_in_required` or
    `gate_policy_invalid` is now `gate_policy_is_configuration`. `gate run` is unchanged.
- **State directories that use the new recovery events need this release or later.** After
  `audit close-run`, 0.8.0 still lists the run as incomplete. After `workflow abandon`, 0.8.0's workflow
  commands and readiness refuse the ledger with `workflow_state_invalid`. Don't downgrade a state
  directory once either command has been used.

Install the release requirements with
`python -m pip install --require-hashes --only-binary=:all: -r finledgerpoli-0.9.0-requirements.txt`.

## 0.8.0 - 2026-11-09

### Added
- **`doctor --policy` preflight (#64).** `finassist doctor --policy P --repo R --base B --head H` reports every gate blocker for one range in one run, each with a hint. That covers:
  - each changed path and why it is refused, named only in local output;
  - every policy schema error with its allowed values;
  - the request size;
  - the reserved spend;
  - the policy's sha256;
  - whether the key variable is set.

  It makes no network call, reads no key value, opens no ledger and spends nothing. It exits 0 when ready and 1 when blocked.
- **A hint for every error code (#64).** Each error record on stderr now carries a `hint`: fixed, packaged text that says what to do. It never contains anything from the run.
  - `finassist explain CODE` explains a code offline: what happened, how to fix it, related codes and the guide to read. It also accepts a pasted error record.
  - `finassist explain --list` lists every code. A test fails when a code the package raises or reports has no hint.
  - A new [troubleshooting guide](docs/troubleshooting.md) (`finassist guide troubleshooting`) covers the codes most often seen on a first run.
- **`init --detect` (#64).** It proposes `allow_paths`, `generated_paths`, `protected_paths`, file limits, a gate policy draft and test commands from the committed layout. Each proposal shows the file and rule that suggested it. It runs nothing from the repository, reads only the committed revision, and writes only with `--write`.
- **`init --purpose` (#64)** chooses the review profile by what the code does: quant, accounting, research or general.
- **`private_paths: skip-and-report` (#64).** It is opt-in; the default is still `refuse`.
  - A private path in the range is withheld by its name before anything is read, instead of refusing the whole review.
  - Packets, requests, reports and audit records carry only the withheld count. `plan` and `doctor --policy` name the paths in local output only.
  - Every coverage check stays incomplete.
  - It works in configuration and in a gate policy's `model_review`, and the gate report adds `coverage`.
- **Related-code context (#64), opt-in.** With `related_context: "related"`, in configuration or a gate policy's `model_review`, the packet gains a `related` block of signature-only skeletons of unchanged Python code: the functions a change calls, the functions and tests that call it, and the classes it extends.
  - It uses the standard library's `ast` only, in a fixed order, and resolves only exact imported names.
  - Every candidate passes the same path, private-name and content screening as a changed file before it is read. A private name is never read, searched or listed.
  - In a gate, a candidate also meets the policy's `deny_paths`, ignore rules and forbidden figures, and the final screen before sending covers every snippet line.
  - The block has its own byte budget (`related_max_bytes`, default 24,000) and is bound by the packet hash.
  - The default stays `none`.
- **Setup skill and example policies (#64).**
  - `finassist export-kit` now includes a `finassist-setup` skill. It runs `init --detect`, shows every proposed field with its evidence, writes only what the person confirms, then preflights a range with `doctor --policy` until it is ready.
  - Two complete example gate policies with synthetic values: `examples/policies/quant-engine.json` withholds private data (`skip-and-report`), and `examples/policies/rebalancer.json` refuses it (`refuse`).
  - Tests run each example on a synthetic repository of its shape, and check that every command in the skill parses.
  - `init --detect` now warns with `private_paths_outside_scope` when private files lie outside the proposed `allow_paths`, because a gate refuses any range that changes them.

### Changed
- **Error details (#64).** Some refusals now add bounded fields beside `code`:
  - limit errors give the option and its allowed range;
  - `file_limit_exceeded` gives the limit and the file's size;
  - `provider_prices_required` lists the price fields that are still zero;
  - `network_not_approved` says whether the configuration, the `--allow-network` flag, or both are missing.

  These fields never include values, paths or file contents.
- **`doctor` (#64).** It now reports `config_source` (`file` or `defaults`) and `config_warnings`. The warnings cover a `finassist.json` that was not passed with `--config`, a `text_suffixes` entry the deny list always refuses, and a paid provider with zero prices.
- **Names that could display as another name** are redacted in `doctor --policy` and `init --detect` output. That covers names with a control or format character, such as a right-to-left override.
- **Literal error codes.** Every code now appears literally in the source, so it can be found with a text search. The codes themselves are unchanged.

### Security
- In parseable `.py`/`.pyi` files, credential screening reads code with Python's own
  parser instead of regex (#61). A credential-named target given a literal value
  refuses: assignments, typed assignments, walrus targets, keyword arguments,
  function defaults, dictionary keys, attributes and subscripts, including literal
  `os.getenv`/`os.environ.get` fallbacks and `default=` arguments. Type annotations
  are never inspected. Comments and strings keep the text rules, known secret
  formats are screened across the whole file, and Python that does not tokenize and
  parse keeps the strict text rules.
- In Python files, each numeric literal, including one inside an f-string field, is
  also read with Python's tokenizer and parser and its exact value compared with the
  confidential-figure deny list (#61). Every file is still screened as text, and
  leading or trailing zero padding no longer hides a listed figure in text or code.
- Known formats and custom patterns also read the complete serialized packet (#61).
- Document that secret and figure screening is a backstop behind path allowlists,
  gitignored secrets and the policy, and list the text rules' known limits (#61).

### Fixed
- **`score`** reported a traceback when a labels file's `outcomes` was a list instead of an object. It now refuses with `invalid_adjudication` (#69).
- **Supervised runs.** A recipe could start briefly on a platform where its exit can't be observed without reaping it. The platform is now checked before launch, with `non_reaping_wait_required` (#69).
- **`plan`** built packets for ranges of more than 2,000 changed files, which every later command refused. It now refuses them with `packet_file_count_limit` before reading any file (#69).
- **Workflow run files.** A damaged run file was reported as generic `invalid_input`. It is now `workflow_artifact_missing_or_changed`, like any other changed artifact (#69).
- **`min_version` on a development build.** A development, pre-release or local build refused every configuration with a floor as `invalid_min_version`, blaming a valid file. The build is now compared by its release, and a pre-release or development build counts as earlier than its release (#69).
- **GitHub Action output errors.** An invalid report path or report was always shown as `ci_action_output_unavailable`. It now shows `ci_output_path_invalid` or `ci_report_invalid` (#69).
- **Workflow bundles.** A duplicate key or NaN in a bundle reported pack codes. It now reports `workflow_bundle_invalid` (#69).

### Upgrading

No evidence-store migration is needed, and gate reports keep schema version 2.
Upgrades never edit project configuration or evidence.

**Run reviews, checks and workflow plans again after upgrading.** This release adds
three configuration fields: `private_paths`, `related_context` and
`related_max_bytes`. The configuration hash covers every field with its default, so
an unchanged `finassist.json` hashes differently under 0.8.0, and evidence recorded
by 0.7.1 no longer matches it:

- Readiness reports `review_configuration_changed` and `check_configuration_changed`
  until the review and each required check have run again.
- A workflow plan bound by 0.7.1 reports `workflow_configuration_changed`, and a
  saved bundle resolution refuses with `workflow_resolution_inputs_changed`. Bind
  them again.
- A workflow run started by 0.7.1 can't be resumed, so finish it before upgrading.
  After upgrading, `workflow cancel` closes a pending or failed run. An interrupted
  run (`running` or `unknown`) is refused with `workflow_cancel_not_allowed` until it
  is reconciled: once you have confirmed that its processes have stopped and cleanup
  is complete, `workflow reconcile --confirm-cleanup` records the attempt as failed,
  and the run can then be cancelled. Nothing is cleaned up or retried for you, and
  the attempt's saved result can't be adopted after upgrading (`workflow_result_invalid`).
  Then start a new run from a new plan.

**Configurations and gate policies that use the new fields need 0.8.0.** 0.7.1
refuses such a configuration with `unknown_config_option`. Add
`"min_version": "0.8.0"` so an older reader refuses with `minimum_version_required`
and says to upgrade instead. A 0.7.1 gate refuses a policy whose `model_review` uses
them with `gate_policy_invalid`, so upgrade the gate before committing that policy
on the base branch.

**Gate reports.** When `skip-and-report` withholds paths, the report adds
`coverage: {complete: false, withheld}` with the count. A range whose every changed
path is withheld refuses with `review_scope_entirely_withheld`.

- **`init` with a paid provider** now needs `--input-usd-per-million` and `--output-usd-per-million`. Without them it refuses with `provider_prices_required` instead of writing a configuration every review would refuse.
- **Scripts reading stderr errors.** They should key on `code`; refusal objects may now carry extra fields, including `hint`. Hint wording can change between releases; codes don't.
- **Changed codes.** Scripts that matched these should update:
  - a damaged workflow run file: `invalid_input` is now `workflow_artifact_missing_or_changed`;
  - the GitHub Action's output errors: `ci_action_output_unavailable` is now
    `ci_output_path_invalid` or `ci_report_invalid`;
  - a workflow bundle with a duplicate key or NaN: pack codes are now `workflow_bundle_invalid`;
  - a development or pre-release build with a `min_version` floor: `invalid_min_version`
    is now `minimum_version_required` when the build is below the floor, and accepted
    when it meets it.

Content that 0.7.1 accepted can now be refused:

- `forbidden_token_python_unreadable` for a `.py` file that Python cannot tokenize,
  while confidential-figure screening is enabled.
- `forbidden_token_present` for a listed whole figure written in Python as a
  hexadecimal, octal or binary literal.
- `sensitive_content` for a credential literal in Python assigned through a
  subscript or tuple unpacking, or given as an `os.getenv`/`os.environ.get` fallback
  or a `default=` argument.

No longer refused in parseable Python: an unquoted name, expression or call result
assigned to a credential-named target, such as a `password` set from
`get_password_from_vault()`.
These are not literals. Other files keep the text rule, which still refuses unquoted
values.

Install the release requirements with
`python -m pip install --require-hashes --only-binary=:all: -r finledgerpoli-0.8.0-requirements.txt`.

## 0.7.1 - 2026-11-04

### Security

- Close the confidential-figure gap for underscore-written figures (#59). A listed
  figure now refuses with `forbidden_token_present` when underscores separate its
  digits in any position, as in `6_729_102.50`, `6729_102.50` or `67_29_102.50`.
  Other malformed grouping stays unsupported.
- Close the credential-key gap for unquoted values that start with a capital
  letter (#59). Such a value is screened when it contains a digit or continues
  into `/`, `+`, `=`, `-`, `:` or `@`. A digit-free whole identifier, such as a
  constant or type name, is not.
- Screen typed Python assignments (#59). `password: str = "..."`,
  `api_key: str = "..."`, typed parameter defaults and `account_number: int = ...`
  now refuse. 0.7.0 missed them because the annotation separated the label from
  its value.
- In parseable `.py`/`.pyi` files, the credential-key rule ignores type
  annotations, including unions, forward references and digit-bearing names such
  as `Ed25519PrivateKey` (#59). Review output and proposed patches may quote the
  reviewed source's own annotations, but a new value written after such a quote
  still refuses. Patches and rollback screen each complete file with its path.
- Refuse look-alike and hidden spellings of reserved paths (#58, #47 items 12–14).
  - Reserved directories and private filenames are compared after Unicode
    compatibility normalisation, case folding, trailing dot/space removal and a
    pinned Unicode 18 confusable table. So Cyrillic-letter spellings of
    `holdings`, `client.json.` and `secrets ./` stay private.
  - Path components containing control, format, line or paragraph separator, or
    default-ignorable characters, or the blank fillers U+2800, U+13441, U+13442,
    U+16FE4 and U+1BC9D, refuse with `unsafe_path`.
  - Look-alike `data`, `tests` and `fixtures` components inside an opted-in
    fixture path or root are refused, so fixture markers keep their exact
    lowercase spelling.
  - Four more blank-looking profile characters (U+13441, U+13442, U+16FE4 and
    U+1BC9D) are refused.
  - Actual Git names and request hashes are unchanged.

### Fixed

- `report trace` neutralises `GH-<n>` autolinks (#59).
- `score --evaluation --labels --adjudications` reports `score_input_mode_conflict`
  (#59).
- Publish the strict legacy v1 gate report schema in `schemas/` and in
  `export-kit` (#59).

### Upgrading

No evidence-store migration is needed, and the report format is unchanged (gate
report schema version 2). Upgrades never edit project configuration or evidence.

Content that 0.7.0 accepted can now be refused:

- `forbidden_token_present` when a listed confidential figure is written with
  underscores between its digits.
- `sensitive_content` for:
  - an unquoted credential-key value that starts with a capital letter and
    either contains a digit or continues into `/`, `+`, `=`, `-`, `:` or `@`;
  - a typed Python assignment or parameter default that holds a password, token,
    credential key or account/routing number.
- `unsafe_path` for a path component containing control, format, line or
  paragraph separator, or default-ignorable characters, or the blank fillers
  U+2800, U+13441, U+13442, U+16FE4 and U+1BC9D.
- `private_path`, `gate_private_path` or `private_profile_path` for look-alike,
  case-variant or trailing-dot/space spellings of reserved names.
- `fixture_root_contains_data` for a look-alike `data` component inside an
  opted-in fixture path or fixture root.
- `fixture_root_invalid` for a look-alike `tests` or `fixtures` component inside
  an opted-in fixture path or root. These markers must use exact lowercase
  spelling.
- `gate_profile_line_invalid` for the four additional blank-looking profile
  characters.

Markdown, TypeScript, Kotlin and other text without parsed Python context keep
strict credential screening, and a key written as a Python annotation itself is
not detected. Quote literal credentials.

`score --evaluation --labels --adjudications` returned `score_labels_required` in
0.7.0. It now returns `score_input_mode_conflict`.

Install the release requirements with
`python -m pip install --require-hashes -r finledgerpoli-0.7.1-requirements.txt`.

## 0.7.0 - 2026-11-04

### Added

- Add offline advisory triage contracts (#44, #50). `finassist triage validate`
  binds a supplied routing report to its exact request and a separately pinned
  model manifest, and `finassist triage evaluate` scores independent gold without
  calling a model. Missing, contract-invalid, declared-invalid, abstained,
  candidate-omitted and budget-infeasible cases count as routing misses. Reports
  bind canonical hashes of the complete request, gold and prediction collections
  and the expected model; CLI reports also hash the exact input file bytes that
  were parsed. Reports are advisory only and grant no execution authority.
- Give gate findings stable `f-<sha256>` IDs bound to the request hash, in
  `gate run`, the Action and history evaluation (#54). `finassist report trace`
  renders a private Markdown adjudication table (`| # | Reviewer claim | Trace | Result |`)
  from a report and a local adjudications file, escaping model text as literal
  table text. `score --report` counts Confirmed, Partly right, Refuted and
  unresolved findings. Foreign IDs, malformed adjudications and blocked reviews
  never score as complete.
- Document building and pinning a consumer runner image with exact hash-locked
  dependencies, and selecting exact pytest node IDs on the read-only workspace (#55).

### Security

- Add the optional base-policy `forbidden_token_file` and `forbidden_token_hashes`
  (#53). Policy-approved model gates and history evaluation refuse with
  `forbidden_token_present` when a listed confidential figure appears, including
  in common grouping, currency, sign, parenthesis and trailing-zero forms.
  - Source, fixture and profile text is screened before credential lookup, budget
    reservation or transport. A refusal there writes no ledger. A request that
    proceeds records only the token file path and line count in the private audit.
    Typed filenames are exempt.
  - Provider-returned free text is screened after the call, before findings are
    exposed. A refusal there happens after dispatch, so it keeps the recorded usage
    and settled charge.
- Detect credential-bearing key assignments such as `secret_key`, `access_key` and
  `aws_secret_access_key` (#56). Ordinary database, cache and idempotency keys are
  not treated as credentials, and scanning stays linear on adversarial input.
- Pin exact refusal codes for profile and fixture-marker rejections, and add
  regression tests for marker deletion, mode change, symlink replacement and
  pre-marker forks (#56).

### Upgrading

No evidence-store migration; upgrades never edit project configuration or evidence.

- Gate reports now use schema version 2, with a finding `id`. Update consumers
  that accept only version 1. Archived version-1 reports remain readable;
  `report trace` derives IDs for them that differ from the IDs stored in archived
  history evaluations.
- Content that 0.6.0 accepted can now be refused with `sensitive_content` if it
  assigns a literal value of 12 or more characters to a key label that contains a
  credential word (secret, private, signing, encryption, access, client, master,
  auth or api), for example `signing_key = "..."`. Calls, dotted references and
  type-name annotations are not refused. Move real secrets out of the reviewed source.
- Confidential-figure screening is off unless the base-pinned policy declares
  `forbidden_token_file` or `forbidden_token_hashes`.
- Triage is new in this release. Its evaluation outcomes are `contract_invalid`
  and `declared_invalid`; anyone who tested the unreleased pre-merge #44 revision
  will see that the earlier combined `invalid` bucket has been split in two.
- Install the release requirements with
  `python -m pip install --require-hashes -r finledgerpoli-0.7.0-requirements.txt`.

## 0.6.0 - 2026-10-31

### Added

- Release builds generate and clean-install a hash-locked runtime requirements asset
  from the exact wheel; the approved publication job attaches it to the GitHub release.
- Add default-off, base-pinned synthetic fixture roots to model and checks
  policies. Roots require an exact tests/fixtures component or a reviewed Git
  marker; mandatory private/data, ignore, text, secret and object screening stays
  active. Separate fixture byte caps apply through review and recipe staging.
- Allow v2 model-review policies to own a named checklist through inline text or
  an exact-byte-pinned UTF-8 profile from the reviewed base commit. Bind custom
  instructions to policy/request hashes and refuse head profile changes, unsafe
  paths and sensitive content; built-in and offline defaults remain unchanged.
- Benchmark frozen local PR history with held-out labels, trial-count-bound
  suite approvals, shared gate screening/policy/request/budget controls and
  private attempt journals. Unknown attempts stop all remaining trials.
- Score independently adjudicated history findings with severity weighting,
  negative controls, trial agreement and cost/time per confirmed target hit;
  compare matched source cases across model or external reviewer evaluations.
- Include this repository's own reviewed PR history and two controls, plus
  guidance for keeping adoption holdouts private and avoiding memorized cases.

### Security

- Reject invisible profile characters and nonphysical instruction separators,
  require LF-exact synthetic marker attestation, and reject reserved fixture path
  aliases without extending fixture-only restrictions to ordinary v1 snapshots.
- Reject hidden line breaks and control/format characters in policy instruction
  lines, and document profile-author trust, protected review and raw Git blob pins.
- Avoid quadratic secret/account assignment scans on long hyphenated tokens
  while retaining detection of sensitive suffixes in arbitrarily long labels.

### Upgrading

No evidence-store migration; upgrades never edit project configuration or evidence.
Policy profile text is now screened more strictly: a profile line with a tab, a BOM,
an invisible, private-use or unassigned character, or a non-LF line separator is refused
with `gate_profile_line_invalid`. Fix the profile text on the base branch before upgrading
a gate that uses one. Synthetic fixture roots are off unless the base-pinned policy lists them.
Each release now ships `finledgerpoli-<version>-requirements.txt`; install with
`python -m pip install --require-hashes -r finledgerpoli-0.6.0-requirements.txt`.

## 0.5.0 - 2026-10-30

- Add an explicitly opted-in model-review gate with pinned base policy bytes,
  exact request approval, mandatory source screening, retained budget state,
  advisory PASS/FAIL/BLOCKED reports, shared CLI/Action core and generic examples.
  Existing offline and v1 checks defaults remain unchanged. Synthetic transports
  exercise this feature; live providers and project-wide hosted state are not supplied.

- Add optional early configuration version floors, safe unknown-option upgrade
  hints, tested deprecation windows and explicit configuration migration previews
  with byte-exact backups. Ordinary configuration loads preserve original files.
- Version evidence stores, verify their integrity read-only and copy forward
  migrations to a new versioned filename while preserving the original backup.
  Guarded readers refuse newer unsupported stores without changes; explicit
  doctor fixes preflight reversible local migrations without network calls.
- Test upgrades from the hash-pinned public 0.3.1 and 0.4.0 wheels in isolated
  environments, retaining their original configuration as golden fixtures.
- Inspect installation/update status offline, preview exact package-manager
  commands and run them only with explicit confirmation. Add separately opted-in
  daily cached PyPI notices, a network-gated manual doctor check, and cached
  dashboard update status without browser install actions or external requests.

- Allow 20 minutes in existing Windows Python CI jobs for native tests,
  clean-wheel validation and historical upgrades. Other CI jobs retain
  15-minute limits; the matrix and permissions are unchanged.

### Fixed

- Keep strict SQLite sidecar refusal in explicit evidence migrations. Ordinary
  evidence opens and verification recover hot journals and wait for conflicting
  writers while preserving unsupported-schema refusal.

### Upgrading

No action needed for existing configuration or evidence. Package upgrades never
edit them, and data migrations are separate explicit commands. After an explicit
evidence migration, downgrading below 0.5.0 sees only pre-migration evidence in
the preserved original file. Restore that backup for a full rollback and retain
the new versioned file separately; post-downgrade writes are not merged.
Historical releases do not acquire the newer schema or `min_version` guards.

## 0.4.0 - 2026-10-29

### Added

- Run isolated PR checks under a hash-pinned base policy with explicit fork/branch/scope/resource rules, failing closed on missing review or unfinished state; add a composite GitHub Action with reduced summaries and hash-locked trusted-source bootstrap.
- Exercise the installed CLI and full trusted-source Action bootstrap with passing synthetic financial checks and a seeded cash defect that must block, using the existing hosted OCI smoke job.
- Inspect workflow audit timelines through verified read-only snapshots, bounded metadata pages and recorded dependency/recovery explanations without loading configuration or executing actions.
- Resolve pinned local workflow/profile/check/policy packs into inspectable configuration, templates and provenance, preserving restrictive base policies and existing plan formats.
- Execute approved workflow checks with audit-backed checkpoints, dependency ordering, process-held locks and verified artifact reuse; require explicit reconciliation/retry after uncertain outcomes.
- Expose durable run inspection and cancellation, block readiness on unfinished workflows, and exercise pause/resume from installed wheels with synthetic checks.
- Add offline versioned workflow plans and preflight checks binding project methodology, check dependencies, source packets and configuration hashes.
- Let `verify-gate --workflow-plan` require extra audited financial check evidence, with named missing obligations; export a synthetic cash template and bundled workflow-plans guide.

### Changed

- Include the GitHub Action wrapper and its hash-locked dependencies in source distributions, with an archive-level packaging regression check.
- Compare guarded CI content against both the PR change set and current base tree, refusing stale checks or methodology; parse pinned configuration bytes without workspace file probes and normalize direct repository identities.
- Reject Actions output-path control characters before filesystem inspection, including invalid Windows filenames.
- Drain remaining nonblocking process output after POSIX group cleanup so an early exit notification cannot lose final bytes or hide an output-limit failure.
- Preserve refusal responses for small framed GET and unauthorized request bodies on Windows through bounded raw cleanup, without parsing rejected content or changing authorization.
- Allow 15 minutes for the platform test job, including native dependency builds and clean-wheel checks; retain the existing matrix, read-only permissions and pinned actions.
- Preserve dashboard oversized-request refusals on Windows with byte- and deadline-bounded authenticated-body cleanup; payload and authorization limits are unchanged.

## 0.3.1 - 2026-10-29

### Changed

- Apply the reviewed f mark and brand artwork to the README, packaged dashboard icons and synthetic documentation media.

- Polish the full-height dashboard sidebar, readable UTC times and Statistics labels; rebalance the social preview and refresh screenshots.
- Explain the finance developer workflow in plain language, with audience examples, current guide links and package metadata for discovery.
- Brand the dashboard as finledgerpoli, clarify pending charges and human review, and retain explicit configuration confirmation.
- Add a reproducible synthetic demo GIF, five-step flow and social preview; refresh light-theme screenshots and bind all public media to the catalogue.
- Remove legacy documentation redirect pages and define technical record terminology once while keeping command and JSON field names stable.

- PyPI page: absolute links and images, project URLs, badge.
- Clarify user guides and safety limits, add AI coding-agent recipes and offline `finassist guide` topics, and organize maintainer documentation.

### Security

- Update vulnerable build/test tools and hash-verify CI/release dependency installs, including the package-manager bootstrap and pinned runner image.

## 0.3.0 - 2026-10-28

First public release. The distribution is `finledgerpoli`; the Python import and primary command are `finassist`, with a `finledgerpoli` command alias.

### Added

- Offline synthetic demo, deterministic financial and evidence checks, append-only observation revisions and explicit hash-bound decisions.
- Configurable source paths and file types, review profiles loaded from bounded JSON files, provider settings, GitHub Enterprise hosts and a generated configuration JSON Schema.
- Native Windows, macOS and Linux support with UTF-8 text, CRLF-aware patches, portable process cleanup, Git mode checks and Docker Desktop-compatible mounts.
- Prebuilt offline dashboard with configuration previews, explicit saves, private recovery copies, audit statistics and health checks; Node is unnecessary at runtime.
- Model-neutral review and patch proposals, screened committed snapshots, isolated check recipes and guarded rollback.
- Hash-linked private audit records, concurrent budget reservations, per-run/daily/monthly limits and readiness checks that block on unknown outcomes.
- Tag-only release builds with SBOMs, provenance and human-approved PyPI Trusted Publishing.
- Weekly grouped dependency updates, CodeQL, OpenSSF Scorecard, contributor templates, security guidance, customization walkthroughs, CLI contracts and synthetic demo media.

### Security

- Require explicit network, outgoing-request and patch-hash approvals; protect policy, build and dependency paths and default branches.
- Screen both source versions, sensitive assignments, private paths, Git modes and links. Bind configuration, coverage, generated exclusions and source hashes to review and check evidence.
- Validate patch structure and complete changed-path lists before mutation; preserve exact backups and executable modes where supported.
- Retain uncertain billing and interrupted operations for reconciliation. Verify audit state and fresh complete evidence before readiness can pass.

## Earlier development

Earlier development introduced the portable CLI, synthetic checks, provider adapters, evidence store, isolated recipes and approved patch workflow included in the first public release.
