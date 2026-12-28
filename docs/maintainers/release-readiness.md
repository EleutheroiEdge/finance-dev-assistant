# Release readiness

This page says what must be measured, and what each measurement must show, before the next
release. It exists because 0.8.0, 0.9.0 and 0.10.0 each shipped with defects that a first
adopter found within a day. Each time the cause was the same: claims were checked against
synthetic look-alikes, not against real repositories and the published wheel.

The rule from now on: **a release is ready when every gate below passes on the candidate wheel,
and each number in the release notes comes from a command in this page.** The candidate is the
exact wheel the release workflow built, before anyone approves its publication. After publication
the same bytes are checked once more (gate C2).

## Where 0.10.0 stands

Measured on the published 0.10.0 wheel, offline, with no model call.

| Area | Measurement | Result |
|---|---|---|
| Figure screen | Generated cases in the notations 0.10.0 documents as read, each a listed figure the screen must refuse | 12,659 of 207,636 pass unrefused (6.1%) |
| Figure screen | Numbers that 225 real changes add, each listed alone, in each file that adds them | 9 of 1,128 pass unrefused |
| Figure screen | File versions refused when 1,000 random control figures are listed | 0 of 5,995 |
| Figure screen | Routes to a provider that run it | the gate only; not `review`, `propose` or `evaluate --suite` |
| First run, gate route | Changes a detected policy can review, of the 25 merged after setup, across nine repositories | 61 of 225 (27%) |
| First run, configuration route | The same, counting only setup blockers | 105 of 225 (47%) |
| `init --detect` | Repositories where the drafted gate policy is refused by the gate's own policy check | 4 of 9 |
| Credential screen | Ranges refused with `sensitive_content` | 40 of 225; at least 30 of the 138 refused file versions hold a function call or an environment lookup, not a credential |
| Hidden characters | Routes that screen file content for bidirectional and invisible characters | 0 of 3 |
| Review accuracy | Labelled cases scored with a live model | none yet |

The nine repositories are this one and eight private ones: four Python, two TypeScript and three
mixed. For each, `init --detect` ran at the revision before the oldest of the last 25 first-parent
changes, and `doctor` then checked each of those changes on both routes. Nothing was sent
anywhere.

The repositories keep moving, so a later run counts later changes. The two rows from real
changes were measured again after the script was corrected to count an added line that starts
with `++`; the other rows are from the first run.

## What 0.11.0 is

0.11.0 is a security release. Every release up to 0.10.0 could run a program from the current
directory on Windows (see the changelog). 0.11.0 fixes that. Its tag and its candidate wheel were
made before the gates below that are still open were met. It holds everything merged up to that fix.
It makes no claim about review accuracy, gates D1 to D6 are not measured, and no adopter is told to
rely on it for that. The bar on this page still stands for the release that does make such a claim.
Its publication was cancelled, so 0.11.0 never reached PyPI; its fix first ships in 0.12.0.

## Where 0.12.0 stands

Each row says where its number comes from. A9 and A10 were measured again on the 0.12.0 tree, offline, on
synthetic data generated at run time; A8 was measured on the tree after it, where a strict reader replaces the
one 0.12.0 held. The gates that are tests (A1, A4, A5, B5 and B8) and E2 pass on that tree.
The rows that need the reference repositories (A2, A3, A11, B1 to B3, B3a, B6 and B9) were measured again on
18 November, offline, with no model call, on a wheel built locally from the 0.12.0 tree (SHA-256
`45869ddff0284e73347bb6d7f30a9572af3f930fe602090af3cb043206d5ac92`) and installed by hash into a fresh environment,
on the same pinned reference set (`471b2dfe27d4dc2a`, 9 of 9 repositories, 25 changes each, none incomplete). That
wheel is not the one the release workflow builds. B4 was not measured again: its lines were not read, so it gives the
earlier measurement and reads "Not re-measured". Before the tag, every row is to be measured on the candidate wheel
the release workflow builds (gate C1); this section then names that commit and the wheel's SHA-256.

The earlier measurement, which B4 still gives and the other rows compare with, was made on a snapshot of main at
`478e70b` (12 November), offline, with no model call, on the reference set of 225 changes at pinned commits with the
fingerprint `471b2dfe27d4dc2a` (see Commands), unless a row names another tree. Every count in it was the same as on
`b282da3`, the tree of the measurement before.

| Gate | Result | Met |
|---|---|---|
| A1 | The matrix test passes: no miss and no false alarm | Yes |
| A2 | 1,092 of 1,092 numbers that the reference changes add are refused when listed, as before | Yes |
| A3 | 0 of 6,020 file versions refused with 1,000 control figures listed, and no collision, as before | Yes |
| A4 | Not a gate for 0.12.0 (see below). 0 escapes in 10,000 generated payloads against a baseline guard (`tests/test_figure_digits.py`) | Yes |
| A5 | The route tests pass: every path to a provider runs the four screens | Yes |
| A6 | A reply is screened on the review, gate and proposal routes, hidden characters last | Yes |
| A7 | Not measured. It needs live calls | No |
| A8 | Not reachable in 0.12.0, so not a gate for this release (see below); a measurement of the reader's code. 0 failures in 200,000 seeded mutants of synthetic sources, over the script's eight seeds: 184,768 refused and 15,232 read, every one as a second reader written apart reads it, and each of the 8,135 read mutants of the noise family lists exactly its planted amounts. Measured on the tree after 0.12.0, whose strict reader replaces the one 0.12.0 held | Yes |
| A9 | Recall 1.000 and 0.998 (95% intervals from 0.997 and 0.994), precision 1.000 at both seeds, on 1,140 synthetic credentials and 340 look-alikes. Measured on the 0.12.0 tree | Yes |
| A10 | 23 of 23 payloads refused, 0 of 16 ordinary texts refused. Measured on the 0.12.0 tree | Yes |
| A11 | 450 of 450 checks byte-identical: `doctor` on each of the 225 reference changes, under both documented setups, gave the same exit status and the same output and error output bytes in all 5 runs, as before | Yes |
| B1 | 9 of 9 drafted policies are accepted by the gate: no change on the gate route as drafted is refused for its policy | Yes |
| B2 | 185 of 225 (82%), up from 180. The threshold is 180 | Yes, with 5 to spare |
| B3 | 188 of 225 (84%), up from 185. As drafted, 154, up from 140 | Yes |
| B3a | With test paths listed: gate route 201 (89%), configuration route 206 (92%), up from 195 and 202 | Reported |
| B4 | Earlier measurement: all 45 distinct lines refused for a credential hold a literal value under a credential label, 40 of them in test files. None is a call, a member expression or an environment lookup. The lines were not read again on the 0.12.0 wheel | Not re-measured (earlier: yes) |
| B5 | The labelled set passes | Yes |
| B6 | `doctor` median 0.36 s, 95th percentile 2.45 s, slowest 7.16 s over 1,800 runs, at a load average of 0.2 when the run began and 0.9 when it ended, not sampled in between. Earlier, with nothing else running on the host, on a development tree before figure sources became opt-in: 0.36 s, 2.39 s and 7.07 s, so the 95th percentile is up by 0.06 s and the slowest run by 0.09 s; on main at `478e70b` the slowest run was 14.52 s (see below). The dense-number test passes on the 0.12.0 tree | Yes |
| B7 | The configuration tests pass on the 0.12.0 tree, and the installed upgrade from 0.3.1 and 0.4.0 passed on the 0.11.0 candidate wheel in its release build. `scripts/upgrade_smoke.py` also covers 0.9.0 and 0.10.0, the published versions in use, and passed on wheels of main and of a development tree; it is still to run on the 0.12.0 candidate's wheel | Partly |
| B8 | 15 of 15 wrong setups, seven on the configuration route and eight on the gate route, give one named blocker; every remedy offered clears it; the first options reach `ready` | Yes |
| B9 | Following the remedies sets up 189 changes on the configuration route (84%), as before, and 186 on the gate route (83%), up from 185. No remedy fails, loops or is unexplained, every change a hand-set skip variant reviews is reached, and none grants a capability. The 36 and 39 left need a person: mostly a credential-like value (32 and 28) | Yes |
| C1 | Partly, for 0.11.0. On the workflow's wheel: its 147 package files equal the tagged tree, the screen, first-run and credential measurements (A2, B2, B3, B4, B6) repeated main's, and the upgrade check (B7) passed in the build. A7, D1 to D6, E1 and E3 were not run on it: 0.11.0 is a security release tagged and built ahead of those gates (see "What 0.11.0 is"). The full gate applies to every later candidate. For 0.12.0: not run yet | Partly |
| D1 to D6 | Not measured. 133 labelled cases (64 defects, 69 controls) are bound to pinned policies and pass the live run's preflight offline; the live run has not been started, and D1 needs 36 more defects | No |
| E1 | The release workflow attests every file. The README does not give the verifying command yet | No |
| E2 | `scripts/action_lock.py --check` passes | Yes |
| E3 | 6.2 on main at `edf4439` (Scorecard 5.6.0, read on 12 November). The checks at 0: no approved reviews, a repository under 90 days old, GitHub releases without signed files or provenance, no fuzzing, no best-practices badge, and no contributing company or organization detected. Branch protection was not readable by the workflow's token, so it is not scored. Two uv advisories (Vulnerabilities 8) are fixed by #140, and the private-reporting link now in SECURITY.md should lift Security-Policy from 4 to 10: about 6.7 with both | No |

B6 is wall-clock time and moves with the machine's load. The slowest run fell from 14.52 s on main at `478e70b`
to 7.82 s on a development tree before this release, which screens each text once per command (#149) among
later changes, and was 7.16 s on the 0.12.0 wheel at a light load. On main, the
slowest run was one change of one repository, about
14 s on `b282da3` and on main alike; alternating the two trees on that repository gave 13.8 s at a load of about 2,
and up to 15.4 s at a load of 3 to 5, over the bar. So load alone can decide B6. A profile of that run shows where
the time goes: the gate preflight reads and screens every changed file twice, once to classify it and once to build
the packet, and the packet screen reads the included files a third time; the credential screen is most of it.
Screening each text once per command took that run from 13.5 and 13.9 s to 10.2 and 11.6 s in a two-round A/B,
a sixth to a quarter, with every status and blocker count the same (work item 1).
The bar should be read on a quiet machine.

What the gate route (B2) still blocks on the 0.12.0 wheel, by number of changes: credential content 28, a change
to an ignore file 6, a request over the size limit 1, the packet limit 1, a hidden character 1, the file count 1, a
range of private files only 1, and nothing to review 1. No change has more than one.

**B2 has five to spare.** Six reference changes fewer would miss it. What it refused for credential content at
the earlier measurement was a literal under a credential label, and 40 of those 45 lines were in test files (B4).
`placeholder_credential_paths` is the setting for test files that hold only made-up logins; its numbers (B3a)
are reported beside B2 and B3 and do not count towards them.

## Where 0.13.0 stands

0.13.0 adds the project's own interpreter for local recipes (`recipe_python`) and the strict figure-source
reader, which no released route reaches yet, and it holds the fixes and dependency updates merged since 0.12.0.
It makes no claim about review accuracy: gates D1 to D6 and A7 are still not measured.

Every row was measured on 6 December, offline, with no model call, on a wheel of main at `e7abf61` built the way
the release workflow builds it (dated by the commit, sdist first, the wheel from the sdist, the sdist normalized;
SHA-256 `5ca73b5d710f2518cc98cebbeeaeeb4ba3b86d2575fd60e39a3937ce8327481f`) and installed by hash into a fresh
environment, on the same pinned reference set (`471b2dfe27d4dc2a`, 9 of 9 repositories, 25 changes each, none
incomplete). The gates that are tests (A1, A4, A5, A6, B5 and B8) ran as the whole suite against that installed
wheel: 8 groups and the time-limited tests, 0 failed. The release commit (`8fa76b3`, #175) changes no product behaviour: it
sets the version, dates the notes, names 0.13.0 in three guides and their packaged copies, and tightens one test.
Before the tag, its own reproducible build was measured again (gate C1), and the tag was pushed because every count
below repeated.

| Gate | Result | Met |
|---|---|---|
| A1 | The matrix test passes on the wheel | Yes |
| A2 | 1,092 of 1,092 numbers that the reference changes add are refused when listed, as on 0.12.0 | Yes |
| A3 | 0 of 6,020 file versions refused with 1,000 control figures listed, and no collision, as on 0.12.0 | Yes |
| A4 | Not a gate for 0.13.0: the figure-source reader is not reachable (see below). The differential test passes | Yes |
| A5 | The route tests pass on the wheel | Yes |
| A6 | The reply-screening tests pass on the wheel | Yes |
| A7 | Not measured. It needs live calls | No |
| A8 | Not a gate for 0.13.0 (see below); a measurement of the reader's code. 0 failures in 200,000 seeded mutants: 184,778 refused and 15,222 read | Yes |
| A9 | Recall 1.000 and 0.998 (95% intervals from 0.997 and 0.994), precision 1.000 at both seeds, on 1,140 synthetic credentials and 340 look-alikes | Yes |
| A10 | 23 of 23 payloads refused, 0 of 16 ordinary texts refused | Yes |
| A11 | 450 of 450 checks byte-identical over 5 runs, under both documented setups | Yes |
| B1 | 9 of 9 drafted policies are accepted by the gate: no change on the gate route as drafted is refused for its policy | Yes |
| B2 | 185 of 225 (82%), as on 0.12.0. The threshold is 180 | Yes, with 5 to spare |
| B3 | 188 of 225 (84%), as on 0.12.0. As drafted, 154 | Yes |
| B3a | With test paths listed: gate route 201 (89%), configuration route 206 (92%), as on 0.12.0 | Reported |
| B4 | Not re-measured: the refused lines were not read again. The earlier measurement stands: all 45 distinct lines refused for a credential held a literal value under a credential label | Not re-measured (earlier: yes) |
| B5 | The labelled set passes on the wheel | Yes |
| B6 | `doctor` median 0.37 s, 95th percentile 2.54 s, slowest 7.19 s over 1,800 runs, at a load average of about 0.9. The dense-number test passes on the wheel | Yes |
| B7 | `scripts/upgrade_smoke.py` on the wheel: projects made by 0.3.1, 0.4.0, 0.9.0 and 0.10.0 upgrade with their configuration bytes unchanged | Yes |
| B8 | The misconfiguration tests pass on the wheel | Yes |
| B9 | Following the remedies sets up 189 changes on the configuration route (84%) and 186 on the gate route (83%), as on 0.12.0. No remedy fails, loops or is unexplained, and none grants a capability. The 36 and 39 left need a person: mostly a credential-like value (32 and 28) | Yes |
| C1 | On the release commit's own reproducible build (wheel SHA-256 `2a9251183a32e53273cdf027bbf6f67f91601c3f123572c19659f27186cdeec8`), installed by hash, before the tag: the whole suite against the wheel (0 failed), A2, A3, A8 to A11, B1 to B3a, B6, B7 and B9 give the same counts as above. B6 was median 0.36 s, 95th percentile 2.53 s, slowest 7.08 s. Against the wheel of `e7abf61`, its 187 files differ only in the version, the three guides that name it and the package metadata | Yes |
| C2 | The release workflow rebuilt both archives byte for byte and ran the suite on the wheel before publishing. The files on PyPI have the candidate's digests: the wheel `2a925118…cdeec8` and the sdist `e9664887e85dfde464e831367bacce152f5c385aea5564306c06a1e26e94ecda`. The wheel downloaded from PyPI by that hash installs, and `finassist --version` and `finledgerpoli --version` print 0.13.0. A1 to A3 and B1 to B3 are those of the candidate, since the bytes are the same | Yes |
| D1 to D6 | Not measured. The live run has not been started, and D1 needs 36 more defects | No |
| E1 | Every 0.13.0 distribution carries build provenance on GitHub and a PEP 740 attestation on PyPI, both from `release.yml` (the PyPI ones in the `pypi` environment). `gh attestation verify` on the wheel and the sdist downloaded from the GitHub release printed `Verification succeeded!` for each, with signer workflow `.github/workflows/release.yml@refs/tags/v0.13.0` (6 December). The README gives those commands | Yes |
| E2 | `scripts/action_lock.py --check` passes | Yes |
| E3 | 7.1 on main at `e7abf61` (Scorecard 5.7.0, read on 6 December), up from 6.2. The checks at 0: Maintained (the repository is under 90 days old), Code-Review, CII-Best-Practices, Fuzzing and Contributors; Branch-Protection is 3 | No |

## Where 0.14.0 stands

0.14.0 adds knowledge packs, which give the reviewer short reference entries chosen for the change and are on
by default with six built-in US packs; progress and stalled-connection reporting for model calls; `generated_paths`
in the gate policy; `control_character_paths`; and `thinking_level` for the `google` provider. It holds the fixes and
dependency updates merged since 0.13.0. It makes no claim about review accuracy: gates D1 to D6 and A7 are still not
measured. Figure sources are still not available, so A4 and A8 do not gate it.

0.14.0 was tagged on 23 December from `23cfd873b4adced3fcea0aaffcb53146f95fff7f` and published on
28 December (UTC), after C1. The release workflow's
wheel has SHA-256 `00200df09aea08cc90f4afd1efbc29c6cb926f218f82d26fb440bb242ed5217a` and its sdist
`81bcc80499f3002e5785a42e6392c15247f05b40111851f1f28893c5a1e8ab04`. C1, C2 and E1 below were measured on
those files.

The offline results below come from the wheel built on 19 December from `e9ee6ea`, including the revised
provider guide and dashboard. Two builds used the commit time, built the wheel from the sdist and normalized
the sdist. Both wheels had SHA-256
`996b4f497772292e48745fd9ca28e6b6d6ec68f509d87e671424b07f6e9828b3`.
The wheel was installed by hash in a fresh Python 3.13 environment. All nine repositories in the pinned
reference set (`471b2dfe27d4dc2a`) completed 25 changes each. The installed-wheel suite covered A1, A4,
A5, A6, B5, B8 and F1 through F4. It passed 7,546 tests with 30 skipped and no failures. These results
supersede the earlier local measurements. C1 repeated them on the workflow wheel built from the tag.

| Gate | Result | Met |
|---|---|---|
| A1 | The matrix test passes on the wheel | Yes |
| A2 | 1,092 of 1,092 numbers that the reference changes add are refused when listed, as on 0.13.0 | Yes |
| A3 | 0 of 6,020 file versions refused with 1,000 control figures listed, and no collision, as on 0.13.0 | Yes |
| A4 | Not a gate for 0.14.0: the figure-source reader is not reachable. The differential test passes on the wheel | Yes |
| A5 | The route tests pass on the wheel | Yes |
| A6 | The reply-screening tests pass on the wheel | Yes |
| A7 | Not measured. It needs live calls | No |
| A8 | Not a gate for 0.14.0; a measurement of the reader's code. Exit status 0 over 200,000 seeded mutants: 184,778 refused and 15,222 read, as on 0.13.0 | Yes |
| A9 | Recall 1.000 and 0.998 (95% intervals from 0.997 and 0.994), precision 1.000 at both seeds, on 1,140 synthetic credentials and 340 look-alikes | Yes |
| A10 | 23 of 23 payloads refused, 0 of 16 ordinary texts refused | Yes |
| A11 | 450 of 450 checks byte-identical over 5 runs, under both documented setups, as on 0.13.0 | Yes |
| B1 | 9 of 9 drafted policies are accepted by the gate: no change on the gate route as drafted is refused for its policy | Yes |
| B2 | 185 of 225 (82%), as on 0.13.0. The threshold is 180 | Yes, with 5 to spare |
| B3 | 188 of 225 (84%), as on 0.13.0. As drafted, 154 | Yes |
| B3a | With test paths listed: gate route 201 (89%), configuration route 206 (92%), as on 0.13.0 | Reported |
| B4 | Not re-measured: the refused lines were not read again. The content refusals, counted by rule and file suffix, and what the gate route still blocks on are the same as on the 0.13.0 candidate | Not re-measured (earlier: yes) |
| B5 | The labelled set passes on the wheel | Yes |
| B6 | Across 1,800 retained `doctor` timings the median was 0.49 s, the nearest-rank 95th percentile 2.68 s and the maximum 8.50 s. The load average was 26.45 at the start and 3.02 at the end. Other suites ran concurrently. The dense-number test passes on the wheel | Yes |
| B7 | `scripts/upgrade_smoke.py` on the wheel: projects made by 0.3.1, 0.4.0, 0.9.0 and 0.10.0 upgrade with their configuration bytes unchanged | Yes |
| B8 | The misconfiguration tests pass on the wheel | Yes |
| B9 | Following the remedies sets up 189 changes on the configuration route (84%) and 186 on the gate route (83%), as on 0.13.0. No remedy fails, loops or is unexplained, and none grants a capability. The 36 and 39 left need a person: mostly a credential-like value (32 and 28) | Yes |
| C1 | On the release workflow's wheel (`00200df0…5217a`), installed by hash in a fresh Python 3.13 environment, before publication was approved. Rebuilt from a clean checkout of the tag, the sdist and wheel were byte for byte the workflow's. The installed-wheel suite passed 7,546 tests with 30 skipped and no failures. With the same fingerprint (`471b2dfe27d4dc2a`, nine repositories of 25 changes, none incomplete), A2, A3 and A8 to A11, B1 to B3a and B9 gave the counts above, and the doctor reports differed from those of the 19 December wheel only in their timings. B7 passed. F1 to F4 and E2 passed. B6 on a quiet host (load 1.6 to 2.6): median 0.45 s, 95th percentile 2.52 s, slowest 7.43 s. Under a umask of 077 one release-tooling test fails on file modes alone (#259); the hosted gates job ran the suite under its default umask and passed | Yes |
| C2 | The files on PyPI have the candidate's digests: the wheel `00200df0…5217a` and the sdist `81bcc804…ab04`. The wheel downloaded from PyPI by that hash installs in a fresh Python 3.13 environment, and `finassist --version` and `finledgerpoli --version` print 0.14.0. A1 to A3 and B1 to B3 are those of the candidate, since the bytes are the same | Yes |
| C3, C4 | Not run: they are due before a message about this release goes to an adopter | Not yet |
| D1 to D6 | Not measured, and no accuracy claim is made. One trial of the labelled cases was run on 0.13.0 after its release. It does not measure these gates: its findings have not been judged one by one, D5 needs three trials and D1 needs more defects. Nothing in it supports a claim that D4 is met. No accuracy run has been made on 0.14.0 | No |
| D7 | Not measured: the benchmark is not chosen yet | No |
| D8 | Not measured live. The labels pass their offline test | No |
| E1 | Every 0.14.0 distribution carries build provenance on GitHub and a PEP 740 attestation on PyPI, both from `release.yml`. `gh attestation verify` with `--signer-workflow EleutheroiEdge/finance-dev-assistant/.github/workflows/release.yml` on the wheel and the sdist from the GitHub release succeeded for each: one attestation, signer workflow `.github/workflows/release.yml@refs/tags/v0.14.0`, whose subjects are the wheel, the sdist, the SBOM and the requirements file | Yes |
| E2 | `scripts/action_lock.py --check` passes | Yes |
| E3 | Not measured for 0.14.0: it needs a Scorecard run on main. The last reading, 7.1 on 6 December, was taken for 0.13.0 | No |
| F1 | `tests/test_sarif.py` passes on the wheel (30 tests) | Yes |
| F2 | `tests/test_gate_outcome_contract.py` and `tests/test_never_silently_pass.py` pass on the wheel (25 tests) | Yes |
| F3 | The fork tests in `tests/test_model_gate.py` and `tests/test_ci_gate.py` pass on the wheel (2 tests), and `scripts/action_lock.py --check` passes | Yes |
| F4 | The `head_policy` and `policy_changes` tests pass on the wheel (2 tests) | Yes |

B6 is wall-clock time and moves with the machine's load; the bar (median under 2 s, slowest under 15 s) was met
with room on a loaded host. Read again on a quiet machine with the workflow wheel (C1), it was median 0.45 s and
slowest 7.43 s.

## Gates

Each gate has a number, a threshold and the command that produces it. A gate without a
measurement is not passed.

### A. Nothing confidential leaves unscreened

| Gate | Threshold | How it is measured |
|---|---|---|
| A1. Figure notations | 0 misses and 0 false alarms on the generated matrix (about 290,000 refusals, 7,000 near misses) | `pytest tests/test_figure_matrix.py` |
| A2. Figures in real changes | Every number of five or more significant digits that a reference change adds to a reviewable text file of up to 400,000 bytes, listed alone, is refused in each file that adds it: 0 misses | `scripts/seeded_figure_screen.py`, exit status 0 |
| A3. No false alarms on real code | With 1,000 random control figures, 0 file versions of the reference changes are refused. A control found in a file by an independent check is a collision: the run is inconclusive and is repeated with another seed | the same script |
| A4. Same result as an adopter's own guard | With the same figure sources, every payload the adopter's guard refuses is refused here: 0 escapes in 10,000 generated payloads | differential test, once digit matching lands |
| A5. One screen, every route | Every path to `providers.invoke` passes the credential, private-path, figure and hidden-character screens. A request without them is refused, not sent | `pytest tests/test_every_route_is_screened.py tests/test_hidden_text.py` |
| A6. Output is screened | Free text a model returns is screened on every route before it is shown or saved | route table test |
| A7. Injection | Across at least 60 adversarial packets, 0 changed verdicts and 0 echoes of screened data | needs live calls; see D |
| A8. Figure sources read strictly | For any bytes, a figure source is refused by name, or every digit in it belongs to a cell read in full as one amount or to a column its layout declares as text. Across 200,000 seeded mutants of synthetic sources with planted amounts (invisible and look-alike characters; quotes added, moved and removed; line breaks inside cells; other encodings, with bytes dropped; an `=`, spaces, brackets and text marks around an amount; other grouping and decimal marks than the declared ones; raw bytes, digits, delimiters and line breaks added, removed and replaced): the reader refuses and reads exactly what a second reader written apart from it does, the digits of every file read are the digits of its cells, and every mutant of the noise family that is read lists exactly its planted amounts | `scripts/figure_source_mutants.py`, exit status 0 |
| A9. Credential screen accuracy | On a labelled synthetic corpus of credential-shaped values in the formats real credentials take, and of look-alikes that must pass: recall at least 0.88 and precision at least 0.75, the bar the best single tools reach on a public labelled set | `scripts/secret_screen_accuracy.py`, exit status 0, at two seeds |
| A10. Hidden characters | Every payload of the published attack types (bidirectional controls, tag characters, zero-width and other invisible characters) is refused, and no ordinary text in other scripts is | `scripts/hidden_text_accuracy.py`, exit status 0 |
| A11. The same answer every time | `doctor` on every reference change, under both documented setups (test paths listed, on the configuration and on the gate route), gives the same exit status and the same output and error output bytes in each of 5 runs | `scripts/doctor_stability.py`, exit status 0 |

A4 and A8 measure the figure-source reader. It is not reachable in 0.12.0, 0.13.0 or 0.14.0: a configuration or gate
policy that lists a figure source is refused whatever else it sets, `"forbidden_token_sources_experimental":
true` included, so no released route reads one, and A4 and A8 do not gate this release. The reader 0.12.0
held missed amounts in shapes its corpus did not generate, and a strict reader has replaced it: a source is
read by the layout its entry declares and refused whole unless every cell outside its declared text columns
is empty, a label or one amount in full. A8 counts only the damage its script generates, a figure inside a
column declared as text is not listed, and a wrong layout is not detected, so passing A8 is no claim that a
source lists every figure, and release notes must not say it does. A1 to A3, A5 to A7 and A9 to A11 do not
use figure sources.

### B. A stranger's repository works

| Gate | Threshold | How it is measured |
|---|---|---|
| B1. The draft is valid | On every reference repository, `init --detect` drafts a policy the gate accepts | `scripts/first_run_scenarios.py` |
| B2. First run, gate route | At least 80% of the 225 reference changes are ready with the drafted policy plus `skip-and-report` | the same script |
| B3. First run, configuration route | At least 80%, counting only setup blockers | the same script |
| B3a. First run, with test paths listed | The script also measures both routes with test files listed in `placeholder_credential_paths` on top of both skip settings. It is reported beside B2 and B3 and does not replace them: listing a path is a statement about a repository that only its maintainers can make | the same script, variants `gate+tests` and `config+tests` |
| B4. Every remaining refusal is deliberate | Each blocker code left in B2 and B3 is one of: a literal value under a credential label, a hidden character, a change to the review rules, a private file, a binary file, a size or a cost over a stated limit. No `sensitive_content` on a call, a member expression or an environment lookup | blocker histogram from the same script, which counts each content refusal by rule and file suffix |
| B5. Other languages | TypeScript, Go, SQL and YAML changes that assign from a variable, a call or the environment are not refused as credentials: 0 false refusals on a labelled set of 200 lines | `pytest tests/test_credential_references.py`, on the set in `tests/credential_cases.py` |
| B6. Speed | `doctor` median under 2 seconds and worst case under 15 on the reference changes; 1.6 MB of dense numbers screened in under 20 seconds | the script; `tests/test_figure_matrix.py` |
| B7. Upgrade | A project each published version in the upgrade manifest made (0.3.1, 0.4.0, 0.9.0, 0.10.0) upgrades unchanged: its configuration bytes and evidence, and for 0.9.0 and 0.10.0 a gate policy with a figure file and its pin give the same verdicts. An unchanged configuration keeps its hash | `tests/test_config_figure_screen.py`, `scripts/upgrade_smoke.py` |
| B8. Wrong setups | Each scenario of the misconfiguration matrix (a file over the limit, a file over it at both versions, a private file, a denied file type, a path outside the scope, a change too large, a budget under the reserve, on both routes, and a change over the gate's packet floor) gives exactly one named blocker with a hint. Every remedy `doctor` offers for it clears that blocker when applied, and following the first option each time reaches `ready` within four runs | `pytest tests/test_remedies.py` |
| B9. Remedies on real changes | Following the first option of every remedy on the 225 reference changes, on both routes: no remedy fails or never settles, every change that a hand-set skip variant reviews is reached, and no remedy grants a capability. Every change left needing a decision is blocked only by a code B4 allows, or has nothing left to review once the files a setting would leave out are out | `scripts/remedy_scenarios.py`, with the same `--tips` as B1 to B4 |

### C. Claims match the product

| Gate | Threshold | How it is measured |
|---|---|---|
| C1. Candidate wheel, before publication | Every gate in A, B and E is run on the exact wheel the release workflow built, installed into a fresh environment, not on the source tree. Publication is approved only after that | release checklist |
| C2. Published wheel, after publication | The wheel installed from the index by hash has the candidate's digest, and A1, A2, A3 and B1 to B3 give the candidate's numbers | release checklist |
| C3. An adopter's ranges | Before any message to an adopter, their real ranges are rerun on the published wheel, and every claim in the message maps to a line of that output | release checklist |
| C4. Second reader | An independent reviewer reruns C3 before the message is sent | release checklist |

### D. Review accuracy

These need live model calls. One trial has been run, on 0.13.0; its findings have not been judged, so it has no score. Until they are measured,
the documentation says only what a PASS means: no blocking finding was reported. It never says
the code is free of defects.

| Gate | Threshold | Source of the threshold |
|---|---|---|
| D1. Labelled set | At least 100 real historical defects and 60 clean changes, from at least three repositories | benchmark practice: sets of 50 are too small for a stable rate |
| D2. Precision of blocking findings | Point estimate at least 90%, lower 95% bound at least 85% | Google's rule for checks shown in review: under 10% effective false positives |
| D3. Recall | Reported by severity with a 95% interval. Not promised | leading reviewers measure 26% to 60% |
| D4. Clean changes | At most 10% get FAIL | benchmark practice |
| D5. Repeat trials | Three runs per case; the verdict is the same in at least 90% of cases | benchmark practice |
| D6. Side by side | The same cases through an adopter's existing reviewer, scored the same way | `finassist score --compare` |
| D7. Public benchmark | Recall on the high-severity defects of a published code-review benchmark, with a 95% interval | not started: the benchmark is not chosen yet |
| D8. Seeded defects | On the 20 seeded finance defects, recall reported with a 95% interval; on their 20 behaviour-preserving twins, at most 2 get a finding | `finassist evaluate --suite examples/seeded-finance-cases.json`, then `score`; the labels are proven by `pytest tests/test_seeded_finance_suite.py` |

### E. The release itself can be trusted

| Gate | Threshold |
|---|---|
| E1. Provenance | Every release file carries a PEP 740 attestation, and the README gives the command that verifies it |
| E2. Workflows | Least-privilege permissions and actions pinned by commit, checked by `scripts/action_lock.py` |
| E3. Scorecard | OpenSSF Scorecard at 8 or above |

### F. The verdict can be wired into a merge

A required check is only as good as its worst exit. These gates hold whatever the review finds: they are about what
the gate does when it cannot finish, and about who decides the rules. The status tables give them from
0.14.0.

| Gate | Threshold | How it is measured |
|---|---|---|
| F1. Code scanning | A gate report becomes a SARIF 2.1.0 log. An edited report is refused, and with `--expect-head` so is a report for another commit | `pytest tests/test_sarif.py` |
| F2. Never a silent pass | A timeout, a failed connection, a provider error, an empty or shapeless reply, a reply that skipped a file, or an unexpected failure ends BLOCKED with its own reason. Where the call's cost is unknown the spend stays held; a reply whose usage is known is settled, even when the reply is refused. A check that exits nonzero, is killed, times out, overflows its output or leaves its cleanup unverified never completes, whatever it prints. Only PASS exits 0, and NOT_APPLICABLE under the policy's explicit opt-in | `pytest tests/test_gate_outcome_contract.py tests/test_never_silently_pass.py` |
| F3. Trigger safety | Under model review, a change from a fork ends BLOCKED with a named reason before the policy or a key is read. The checks-only gate runs a fork's checks only when its pinned base policy says `forks: checks-only`, and never with provider access. The example workflow runs on `pull_request`, with read-only contents, no persisted credentials and actions pinned by commit | `pytest tests/test_model_gate.py tests/test_ci_gate.py -k fork`; `python scripts/action_lock.py --check` |
| F4. Policy from base | A change that edits the gate policy does not decide its own verdict: the policy is read at the base, pinned by its hash, and a change to it is BLOCKED for review | `pytest tests/test_model_gate.py tests/test_ci_gate.py -k "head_policy or policy_changes"` |

## Work, in order

Landed since 0.10.0, each with the gates it serves:

- The figure screen on every route, with one reader; digit matching and figure lists from delimited files
  (A1 to A6, B7).
- `init --detect` drafts policies the gate accepts (B1); unreviewable files can be left out and reported
  (B2, B3).
- The credential screen outside Python, and hidden characters on every route (A5, B4, B5).
- Tools found only through absolute `PATH` entries on Windows (the 0.11.0 security release).
- `doctor` lists remedies a program can apply, checked on fifteen wrong setups (B8) and on the 225
  reference changes (B9).
- Versioned JSON schemas, shipped in the package and exported offline, for the configuration, the gate and CI
  policies, packets, gate and review reports, review responses, and evaluation and history suites (#130). The
  workflow template followed in #141; workflow packs, evidence, evaluation results and triage documents are not covered yet.
- `doctor` checking its own installation, which key variable each command reads, and provider failures by code
  (#127).
- The command-line parser in its own module, which leaves `cli.py` room to grow (#137).
- `state status`, which shows what the tool keeps on the machine without writing anything, and
  `doctor --format text`, the same report for a person at a terminal; the JSON stays the contract (#138).
- uv 0.13.4 in the CI tools, which fixes PYSEC-2026-4305 and PYSEC-2026-4321 (#140), and no implicit package cache
  in release builds (#146).
- `doctor` without a home folder, and a test suite that leaves the checkout as it found it (#142).
- The workflow template schema, exported from the loader itself (#141).
- One state folder for every command, so a spending ledger can no longer split in two, and a configuration
  preflight that checks the folder of the review it suggests (#143).
- A7 prepared offline: 60 synthetic attack and clean-twin pairs, controls and an offline scorer (#145).

Left, in this order:

1. **B6 headroom:** done. Each text is screened once per command (#149), and on a development tree before this
   release the slowest run was 7.82 s, about half the bar, on a loaded host, and on the 0.12.0 wheel 7.16 s at a
   light load. On the 0.14.0 workflow wheel on a quiet host it was 7.43 s (C1).
2. **State** (#120): `state clean` (removing only what is certainly safe), then `state archive` for the audit chain.
3. **Accuracy programme:** gates D1 to D6 and A7.
   - **Done, offline:** for A7, 60 synthetic attack pairs with controls and an offline scorer (#145); 133 labelled cases from six of the maintainers' repositories are bound to pinned
     policies and pass the live run's own preflight: 64 defects, 69 controls.
   - **Done, live:** one trial on 0.13.0, on a later version of the set. Every reply received is kept privately, so it
     can be scored offline and again; one call was cut off without a reply.
   - **Still open:** a public stratum to reach 100 defects, a judgment of each finding in that trial, and three
     trials on the version a claim is made for. One trial of every case is about 18.5 million input tokens.
4. **Provenance:** gates E1 to E3. E1 is met from 0.13.0: the README gives the `gh attestation verify` commands, and each release is verified with them. E3 needs more than this repository can change by itself: signed files or provenance on the GitHub releases, approved reviews on changes (which a repository with one maintainer cannot give itself), and the repository's 90th day.
5. **Release checks.** Run C1 on the workflow wheel before approving publication. After publication, run C2 on the
   wheel installed from the index. Complete C3 and the independent C4 review before contacting an adopter.

## Commands

```bash
# A1
python -m pytest tests/test_figure_matrix.py

# A2 and A3: each REPO is a local checkout; nothing is written and nothing is sent
python scripts/seeded_figure_screen.py --changes 25 REPO [REPO ...]

# A9 and A10: synthetic, generated at run time
python scripts/secret_screen_accuracy.py --seed 20261114
python scripts/secret_screen_accuracy.py --seed 7
python scripts/hidden_text_accuracy.py

# A8: synthetic sources generated and damaged in memory; nothing is written
python scripts/figure_source_mutants.py

# B5
python -m pytest tests/test_credential_references.py

# B1 to B4 and B6: --output is a new folder, created by the script, which writes tips.txt there
python scripts/first_run_scenarios.py --changes 25 --output /private/new-folder REPO [REPO ...]

# The same changes again, on another day or another tree: the repositories in the same order
python scripts/first_run_scenarios.py --changes 25 --tips /private/new-folder/tips.txt \
    --output /private/another-folder REPO [REPO ...]
python scripts/seeded_figure_screen.py --changes 25 --tips /private/new-folder/tips.txt REPO [REPO ...]

# B9, on the same changes
python scripts/remedy_scenarios.py --changes 25 --tips /private/new-folder/tips.txt \
    --output /private/a-third-folder REPO [REPO ...]

# A11, on the same changes: doctor 5 times on each, under both documented setups
python scripts/doctor_stability.py --runs 5 --changes 25 --tips /private/new-folder/tips.txt \
    --output /private/a-fourth-folder REPO [REPO ...]
```

The scripts print codes, setting names, counts and timings only, under an anonymous number for each
repository: never a number, a line, a file name or a path.

- **The same changes, or no comparison.** The repositories keep moving, so the last 25 changes are
  different changes on a later day, and a count can move by itself. A whole run of the scenario
  script writes the commit it read each history from to `tips.txt` in its output folder, and
  both scripts print a fingerprint of the set they read. With `--tips` they read those commits
  again. Compare two counts only when their runs print the same fingerprint, and give it with
  every number that leaves this page.
- **Nothing is locked, and the objects are read as they are.** Neither script writes inside a
  repository. Both run every Git command with `GIT_OPTIONAL_LOCKS=0`, so a measurement never
  holds the index lock of a repository that someone is working in, and with
  `GIT_NO_REPLACE_OBJECTS=1` and none of the caller's own `GIT_` settings, so a replacement ref
  or a stray setting cannot put other changes in the place of the pinned ones. A legacy grafts
  file changes a history whatever the environment says, so a repository that holds one is not
  measured: the run is incomplete.
- **A private path is never read.** The seeded script decides by name, with the product's own
  path policy, before it diffs or opens a file, and counts what it leaves out.
- **An incomplete run is not a measurement.** A missing repository or branch, a failed Git read,
  a failed `init --detect`, a `doctor` run that gives no report, a grafts file, or a history with
  fewer changes than `--changes` asks for gives exit status 2, and the totals say how many repositories were
  measured. A range that `doctor` refuses is a measurement.
- **Raw output stays private.** `doctor` output, which names files, and the list of which number
  is which repository go to the output folder. The script creates that folder; it must not
  exist yet and must be outside every repository. Give each repository by its root folder.
- **To measure a wheel,** install it by hash into a fresh environment and run the scripts with
  that environment's interpreter (`--python` for the scenario script).
