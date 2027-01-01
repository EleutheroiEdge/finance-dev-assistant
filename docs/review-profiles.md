# Project-owned review profiles in finledgerpoli

The v2 `model_review` object keeps the required `profile` name. With no custom
text it selects a shipped built-in checklist (`general`, `finance-saas`,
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

Secret and confidential-figure screening is a backstop, not the control that keeps
data private. The primary controls are the path allowlist, keeping secrets in
gitignored files or a secret manager, and a policy that keeps client data out of
reviewed source. A pass means only that no rule matched.

In parseable `.py`/`.pyi` source, credential screening reads code with Python's own
parser. A credential-named target given a literal value is refused: an assignment,
typed assignment, walrus target, keyword argument, function default, dictionary
key, attribute or subscript, including a literal fallback in `os.getenv(NAME, ...)`
or `os.environ.get(NAME, ...)` and a literal `default=` argument. Credential names
use the label vocabulary below: a name matches when it ends with a credential word,
at any length and whatever characters come first. A string or numeric value must
have at least 12 characters, counted in its source spelling; account and routing
numbers need at least six digits, and integers count by magnitude. Type
annotations are never inspected, so a `signing_key` field annotated
`Ed25519PrivateKey | None` passes. Unquoted names and call results are not literals and pass. Comments,
docstrings and other string text are screened with the text rules, and known
secret formats are screened across the whole file. Python that does not tokenize
and parse keeps the strict text rules.

Other files (YAML, JSON, Markdown outside Python fences, TypeScript, Kotlin and so
on) use the text rules. Credential-bearing key labels (`secret_key`, `aws_secret_access_key`,
`access_key` and labels containing private, signing, encryption, client, master,
auth or api), and password, secret, API-key and access/GitHub-token labels, are
screened when their values meet the length/shape threshold. Bare `key` and
database/cache/idempotency key labels are not treated as credentials. The
credential-key text rule excludes unquoted calls, dotted identifier references and
digit-free uppercase-leading whole identifiers. The whole-identifier exclusion ends
at whitespace, end of input or annotation punctuation such as `[`, `]`, `)`, `,` or
`;`; `/`, `+`, `=`, `-`, `:` and `@` continue a candidate literal. Uppercase-leading
unquoted literals containing digits are screened. Custom patterns apply to every
file, and known formats and custom patterns also read the complete serialized packet
the model receives. Original source/request bytes are kept. Review output may quote exact credential-label
matches from screened annotations in that request. The view preserves the label
and masks the complete recorded annotation, including unions, so a value appended
after `=` still undergoes assignment screening. Shorter `label: Type` quotes pass;
unrecorded union/subscript continuations are refused conservatively. Patches screen complete post-images with their paths before target writes;
active-policy rollback screens both versions with their paths.

Known limits of the text rules, which are no longer extended:

- A typed assignment in non-Python text, such as `password: str = "..."` in a
  YAML value or a Markdown fence not marked as Python, is not detected.
- A credential-named label followed by a digit-bearing type name, such as
  `signing_key` annotated `Ed25519PrivateKey`, is refused in Markdown, YAML,
  TypeScript or Kotlin.
- Digit-free all-caps unquoted values resemble constants and are not detected.
- Labels outside the vocabulary (for example `pwd` or `passphrase`) and values
  shorter than the threshold are not detected.
- Values split across lines, encoded or built at runtime are not detected.

Known limits of the Python check: values computed at runtime (concatenation,
variables and calls other than the two fallback forms above) are not literals and
pass, and a credential written as a type annotation is not inspected.

Quote literal credential values to make their intent explicit, and inspect
outgoing requests yourself.
Profile selection and authorization contracts remain unchanged; common text
screening also applies to version-1 checks and manual review.

For a history suite selecting a separate policy repository or commit, the profile
comes from that policy selection and its immutable ignore rules also apply.
A source file at the same relative path in a different repository remains source
data; it cannot replace the policy profile. Same-repository profile changes stay
guarded. The ordinary CLI/CI gate still has no separate-policy override.
