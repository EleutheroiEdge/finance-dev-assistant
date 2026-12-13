# Upgrading finledgerpoli

Choose when to replace the installed program. No installation step rewrites
project configuration or evidence, and nothing migrates silently on load.

Use the package manager that owns the installation:

| Installation | Upgrade command |
|---|---|
| pipx | `pipx upgrade finledgerpoli` |
| uv tool | `uv tool upgrade finledgerpoli` |
| pip in the active environment | `python -m pip install --upgrade finledgerpoli` |

Run `finassist doctor` afterwards. Package upgrades and explicit local data
migrations are separate operations. You can keep using old configuration without
reformatting it. New options remain optional and default to the earlier behavior.

## Status, preview and explicit install

`finassist update status --json` reports the installed and last checked latest
versions, timestamp/stale flag, installation method and exact upgrade command
and argv/environment. Managed homes are bound to the installation running the
command, so a custom pipx or uv directory does not upgrade an unrelated default
environment. Windows command previews use PowerShell syntax.
A missing or failed check says `not checked`, with a null latest version.
Status and `finassist update --dry-run` make no request, run no installer and
create no audit state. JSON is also the default output.

`finassist update --yes` explicitly runs that package manager once, records
metadata in the command audit and never migrates project data. The result reports
the installer exit status; restart the command to observe the installed version.
Installer output is not copied into logs or JSON. A timeout can leave a partial
installation and an open audit run: inspect and reconcile before another attempt.
There is no automatic retry, fallback, privilege elevation or background install.

Omit project `--config`: the update command works independently of configuration
that may require a newer reader. Manager marker filenames identify pipx/uv tool
environments without reading their potentially private saved records. Unrecognized or
custom-named managed environments, missing tools, batch shims and editable source
installations refuse execution. Update an editable installation through its
reviewed source workflow. Package managers execute under your account; this is
not an installer sandbox or a substitute for reviewing a release.

## Optional update checks

Doctor and dashboard health reports read cached metadata only. To request one
public check, allow network use in reviewed project configuration and run
`finassist --config finassist.json doctor --check-updates`. A network-disabled
project returns `not checked` with `network-disabled`. Manual checks can bypass
the daily cache but never enable a provider, approve a model request or install
anything. `doctor --fix --check-updates` refuses so local fixes remain offline.

Automatic notices are **off** by default. Create a user-level `settings.json`
with `{"update_check":"notify"}` to opt in, or `off` to disable them. This is
separate from project `finassist.json` and cannot enable automatic installs.

| Platform | User settings file |
|---|---|
| Linux | `$XDG_CONFIG_HOME/finledgerpoli/settings.json`, default `~/.config/finledgerpoli/settings.json` |
| macOS | `~/Library/Application Support/finledgerpoli/settings.json` |
| Windows | `%APPDATA%\finledgerpoli\settings.json` |

With `notify`, interactive `doctor`, `demo` and `init` commands may start a
one-shot check when project network use is allowed. A private cache reserves the
attempt atomically before launch, at most once per 24 hours across processes.
Pending and failed attempts count; there is no automatic retry. The worker makes
one GET to `https://pypi.org/pypi/finledgerpoli/json` with short HTTP timeouts and
a response-size limit. No identifiers, source, credentials or telemetry are sent;
proxies, redirects and retries are disabled. Failure means `not checked`. HTTP
deadlines do not replace host DNS/runtime controls.

The parent never waits for HTTP. A later eligible invocation prints the cached
notice on stderr, at most once per UTC day. Notices/checks stay silent in CI,
non-interactive or redirected shells, network-disabled projects and sensitive
workflow/gate operations. The dashboard starts no check. Cache/launch failures
do not fail the user's command.

The presence of `FINASSIST_NO_UPDATE_CHECK`, even empty, disables automatic and
manual checks. It does not affect a separately explicit package-manager upgrade.
The cache lives under `$XDG_CACHE_HOME/finledgerpoli` (default
`~/.cache/finledgerpoli`) on Linux, `~/Library/Caches/finledgerpoli` on macOS, or
`%LOCALAPPDATA%\finledgerpoli` on Windows. Windows inherits directory ACLs; use
a private user directory.

## Team pinning and rollback

For a team, install an exact reviewed release, for example
`pipx install finledgerpoli==0.4.0`. Record the version in team setup instructions;
use the corresponding `uv tool install finledgerpoli==0.4.0` or
`python -m pip install finledgerpoli==0.4.0` for those installation methods.

To replace an existing pipx installation with a chosen older release, use
`pipx install finledgerpoli==0.4.0 --force`. The uv equivalent is
`uv tool install finledgerpoli==0.4.0 --force`; for pip, install the exact pin
with the Python interpreter for the intended environment. Reinstalling a package
does not restore state or authorize an automatic rollback of data.

## Upgrading from 0.10.0

0.10.0 is the last release published to PyPI before this one: 0.11.0 was tagged but never
published, so its changes reach PyPI with this release. What an upgrade from 0.10.0 asks of you
depends on what your project uses. Try the new release in a fresh environment first, run the checks below against
your own repository, and replace the installed program only when they report what you expect.

| You have | What changes | What to do |
|---|---|---|
| A configuration without `forbidden_token_sources` | Nothing. It loads unchanged and keeps its hash, so saved records still count | Run `finassist doctor` |
| A gate policy without `forbidden_token_sources` | Nothing. Its bytes and its `--policy-sha256` pin stay valid | Preflight a recent range with `finassist doctor --policy` |
| A configuration or gate policy with `forbidden_token_sources` | Figure sources are not available in this release, so it is refused before any file is read | Remove the sources, as the steps below say |
| Commands run from a subfolder, or with a `--config` kept elsewhere | They stop with `state_location_moved` before writing | Pass `--state-dir` naming the folder to keep |
| A pin on a schema identifier | The configuration schema is `urn:finledgerpoli:schema:config:8`, the gate policy schema `urn:finledgerpoli:schema:gate-policy:22`, the gate report schema `urn:finledgerpoli:schema:gate-report:3` and the CI policy schema `urn:finledgerpoli:schema:ci-policy:8` | Update the pin. Documents keep their `schema_version` |

0.10.0 itself did not read figure sources. A policy or configuration that lists them was written
for a development build, and these steps are for it.

### A configuration or gate policy that lists figure sources

Figure sources are not available in 0.13.0, and no setting turns them on. The reader they had
could miss amounts written in shapes it did not read, so it was not a complete screen; a strict
reader that replaces it is planned for a later release. Listed sources are never ignored: a configuration that sets `forbidden_token_sources` to
anything but an empty list, and a gate policy that holds the key at all, is refused with
`forbidden_token_sources_experimental` before any file is read and before any request is made,
even beside `"forbidden_token_sources_experimental": true`.

1. **List the figures you must never send in `forbidden_token_file` or `forbidden_token_hashes`,**
   which do not depend on the reader.
2. **Remove the source settings:** remove `forbidden_token_sources`, `forbidden_token_round_figures`,
   `forbidden_token_sources_experimental` and, in a gate policy, `forbidden_token_source_rule`.
   A gate policy that keeps `forbidden_token_source_rule` or `forbidden_token_round_figures` without
   sources is refused with `gate_policy_source_rule_required`, and a configuration that keeps
   `"forbidden_token_round_figures": "list"` with `forbidden_token_round_figures_invalid`.
3. **Try the edited file before you commit it,** with the new release:

   ```sh
   finassist doctor --policy-file gate-policy.json --repo . --base BASE --head HEAD \
       --policy-sha256 SHA256_OF_THE_EDITED_FILE
   ```

   This authorizes nothing and sends nothing. It reports a range the screen refuses
   (`forbidden_token_present`). For a configuration, run `finassist --config finassist.json doctor`.
4. **Commit the policy on base through your usual review, and update the pin in the same
   change:** the `--policy-sha256` your gate job passes, or the action's `policy-sha256` input.
5. **Replace the installed program once the edited policy is on base.** The new release refuses a
   policy that still lists sources, and the gate reads its policy at `--base`, so a pull request
   whose base is older than the policy commit is refused until it is updated with that base.

To roll back, reinstall the earlier release and preflight the policy with it before the gate runs.

## Version floors and migrations

A project may set `min_version` to a stable `X.Y.Z`. Versions starting with
0.5.0 check that floor before validating other options and explain how to
upgrade. Published 0.3.x/0.4.0 readers do not have this check; they report
`unknown_config_option` for the new field. An unknown option in a guarded
reader includes its name and an upgrade hint without echoing its value.
A development or local build is compared by its release: `0.8.0.dev1` and `0.8.0rc1` are
below a `0.8.0` floor, while `0.8.0.post1` and `0.8.0+local` meet it.

Preview a supported configuration rename with
`finassist config migrate --path finassist.json --dry-run`. Apply explicitly by
omitting `--dry-run`; the original bytes go to a timestamped backup first.
A no-op preserves the original file exactly. Doctor lists deprecated keys
and their replacements. No production key has been renamed in this release.

For evidence, first close writers, then run
`finassist evidence verify --state-dir .finassist` and preview
`finassist evidence migrate --state-dir .finassist --dry-run`.
Omitting `--dry-run` writes a new versioned file such as `evidence.v2.sqlite`;
the original `evidence.sqlite` remains its byte-identical backup.
`finassist doctor --fix --state-dir .finassist` explicitly preflights and applies
only these safe reversible migrations, using `--config` or local `finassist.json`.

The closed-writer/sidecar check applies to migration, including its dry run.
Ordinary evidence opens and verification allow SQLite's normal hot-journal
rollback recovery and wait up to 15 seconds for a conflicting writer. Recovery
discards an interrupted transaction; it does not migrate the evidence schema or
approve observations. Do not delete journal, WAL or shared-memory files by hand.
Recover through a normal open, then close writers before retrying migration.

Existing empty or partial evidence stores are refused with
`evidence_store_schema_invalid` rather than initialized, unlike 0.4.0. Preserve
the file and inspect a recovery copy; this release does not repair its layout.

Guarded readers refuse a newer unsupported schema without changing it. Old
0.3.x/0.4.0 binaries cannot discover the new filename and see only stale,
pre-migration evidence. They do not gain a guard retroactively. A full rollback
must restore the preserved backup and select the older package. Keep the new
versioned file as a recovery artifact outside the active store directory when
returning a guarded reader to the original file; otherwise it selects the new
file again. Writes made on the two branches are not merged automatically.

Read the [compatibility policy](maintainers/compatibility.md) for deprecation
windows, concurrent-writer limits and the installed historical-wheel tests.

## Evidence after an upgrade

Reviews, saved check records and workflow plans are bound to the configuration hash, which covers
every setting with its default. A release that adds settings changes that hash even for an
unchanged `finassist.json`, so evidence recorded before the upgrade stops counting for
readiness. `finassist doctor` reports the saved check records and plans in the audit ledger, and warns
`evidence_configuration_changed` with their counts when any were recorded under another hash.
Run `finassist check` for each required recipe and `finassist review` again, and bind new
workflow plans. Defaults stay in the hash on purpose: a default that changes between releases
changes what was checked, so the evidence should be renewed.

## Hash-verified release installation

For a release that includes a `finledgerpoli-<VERSION>-requirements.txt` asset,
replace `<VERSION>` with the reviewed release number and use the intended Python
environment (prefer a fresh virtual environment):

```sh
python -m pip install --require-hashes --only-binary=:all: -r "https://github.com/EleutheroiEdge/finance-dev-assistant/releases/download/v<VERSION>/finledgerpoli-<VERSION>-requirements.txt"
finassist doctor
```

The asset pins the exact release wheel hash and every runtime dependency. Earlier
releases without this asset still require a consumer-maintained lock. `pipx` does
not verify this requirements file; use pip for this hash-enforced installation.

The release build generates the asset with a pinned `uv pip compile
--generate-hashes --universal --python-version 3.11` from the exact wheel's
metadata, excluding development extras. It verifies a clean install using
`pip install --require-hashes`, then runs `pip check` and `finassist doctor`.
The verification uses a temporary wheelhouse so the exact newly built wheel can
be checked before publication, without substituting an older index distribution.
The requirements asset is preserved for the gates and publishing jobs and attached
to the GitHub release beside the wheel and SBOM; it is not uploaded as a PyPI
distribution. The tag and merged-source gates remain, and the gates job tests
the exact wheel before publication.

Universal resolution retains environment markers and distribution hashes across
platforms. The release job verifies its current Python/OS; a platform without a
compatible binary dependency fails closed with `--only-binary=:all:`. The lock
does not add support beyond the documented Python/OS matrix. Hashes establish
that downloaded bytes match the selected release asset, not that those packages
are safe or that the asset itself is authentic. Obtain it from the trusted release
and review its provenance. Installing into an existing environment can leave
already-installed packages untouched; use a fresh environment for complete
download-and-hash verification. Configuration/evidence migration remains separate.
