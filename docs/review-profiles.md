# Project-owned review profiles in finledgerpoli

A review profile is the checklist the model uses to assess a change. Configure it
in the version-2 [pre-merge gate policy](pre-merge-gate.md#reviewed-policy-and-exact-request)
you pass to `gate run --policy`, such as `gate-policy.json`.

Set `profile` in the policy's `model_review` object. By default,
this field selects a built-in checklist (`general`, `finance-saas`,
`investment-research` or `quant-review`). To own the checklist, use either
`profile_text` or the pair `profile_path` / `profile_sha256` in that same object.
Do not supply both forms. Other required policy fields remain unchanged.

For example, add these fields to your reviewed `model_review` object:

```json
{
  "profile": "project-review",
  "profile_text": [
    "Trace cent rounding through preview, booking and final balances.",
    "Use the project's approved objective and constraints; flag missing canon."
  ]
}
```

Alternatively, set `profile` to `project-review`, `profile_path` to a committed
file such as `docs/review-checklist.txt`, and `profile_sha256` to the lowercase
SHA-256 of that file's **exact raw bytes**. The file is UTF-8 plain text: each
nonblank line is one instruction; blank lines are omitted. It is read from the
same base commit as the policy, never from the worktree or PR head. Update and
review the file and its policy pin together on the protected base first, then
refresh the caller's policy-byte pin. Editing, deleting or renaming that profile
in the PR blocks with `gate_profile_change_requires_review`, even when it is
outside the source `allow_paths`. A missing file or mismatching pin also blocks.

Compute file pins from the committed blob, including its original line endings:

```sh
git cat-file blob BASE:docs/review-checklist.txt | sha256sum
# macOS alternative:
git cat-file blob BASE:docs/review-checklist.txt | shasum -a 256
```

Copy only the 64 hexadecimal digest characters into `profile_sha256`. These
stdin commands also print a filename field (`-`, shown as a trailing ` -` after
the digest/spacing); that suffix is not part of the hash. Hash exact Git blob
bytes, not a working-tree copy with potentially different line endings.

Replace `BASE` with the reviewed full commit SHA. Do not hash a CRLF-converted
working copy. The policy pin similarly binds its exact committed blob bytes.

Both forms accept 1–64 nonblank instruction lines, at most 2,000 characters per
line. Each inline string must be exactly one line, including no trailing newline
or Unicode line separator. Instruction lines reject Unicode control/format
characters (`Cc`, `Cf`, `Zl`, `Zp`), including BOM and zero-width-only content;
ordinary visible Unicode text is preserved. A leading UTF-8 BOM or a tab-indented
line refuses the entire profile file with `gate_profile_line_invalid`; neither
is silently stripped. Only LF/CRLF delimit physical profile lines before validation.
A profile file is capped at 128,000 bytes, and inline
text counts toward the policy blob's existing 128,000-byte cap. Files must pass
the mandatory text-path, UTF-8, Git-object and sensitive-content checks. Links,
private/client/data paths, explicit policy `deny_paths`, and ignored files are
refused, including immutable
base/merge-base ignore rules removed from a dirty checkout. Custom text is
included in the existing serialized request-size limit and exact request hash.
Instructions never load code, read a local `profile_files` path or bypass screening.

The custom text defines the named checklist (it may replace a built-in name).
The fixed evidence-first reviewer preamble remains; the built-in `general`
checklist is also prepended unless the selected name is `general`. To own all
checklist lines, select `general` with your custom text. Neither form confers
merge, execution or financial authority: the gate report schema fixes
`merge_authority` to `false`. Profile text has **policy-author trust**: a hostile
checklist can suppress useful findings despite the fixed preamble, but cannot
grant execution or merge authority. Protect the profile and policy with
`CODEOWNERS` and require trusted review of changes. Human-maintained checklists
still need review for confidential content, correctness and consistency with project canon;
pattern screening cannot establish those properties.

See [credential screening and its limits](security-design.md#credential-screening)
for the rules that apply to source files, outgoing requests, patches and rollbacks.

For a history suite selecting a separate policy repository or commit, the profile
comes from that policy selection and its immutable ignore rules also apply.
A source file at the same relative path in a different repository remains source
data; it cannot replace the policy profile. Same-repository profile changes stay
guarded. The ordinary CLI/CI gate still has no separate-policy override.
