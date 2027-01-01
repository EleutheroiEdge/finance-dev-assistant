# Security design

finledgerpoli screens outgoing source, constrains execution and binds approvals to exact evidence so you can review changes with explicit control over disclosure and mutation. Its command is `finassist`; the [threat model](threat-model.md) describes the boundaries and assumptions.

## Source and request controls

| Area | Protection |
| --- | --- |
| Sensitive content | Screen both committed source versions for credential assignments, quoted JSON/dict keys, YAML/scalar values and configured sensitive patterns; apply the same patterns to reports and evidence. |
| Hidden text | Refuse characters that are not shown or that reorder a line, in both source versions, in every field of a request, in instructions and in model output. |
| Source identity | Read immutable Git blobs without checkout filters, hooks, fsmonitor or ambient Git overrides; bind base/head, source hashes and executable modes. |
| Coverage | Account for public binary assets as omissions without reading bytes; reject private paths even outside the allowlist. Require complete coverage unless partial model review is explicitly selected; readiness always requires complete coverage. |
| Generated files | Bind configured exclusions to outgoing requests and snapshots; retain publication screening, source rebuild comparisons and startup asset integrity checks. |
| Model responses | Validate structured findings, source references and line bounds. Keep source and provider text separate from fixed authority instructions. |
| Network | Require reviewed provider configuration, explicit network approval and approval of the exact outgoing-request hash. Existing keys do not enable a provider. |

## Execution and patch controls

Container images must be prebuilt and digest-pinned. Image values reject option-shaped arguments, and option termination precedes the image. Approved argument arrays run on screened committed snapshots with read-only source, no network, non-root execution, dropped capabilities, bounded scratch storage and resource limits. Cleanup is checked separately from the test result.

Patch proposals protect policy, build, dependency and script paths by default. Application requires inspection and approval of the exact patch hash, the original head and a clean feature branch. Parsing counts both sides of hunks, rejects undeclared sections and checks Git's complete path list before backups or mutation. Special files, binary/rename patches, stale heads and default/protected branches are rejected. Backups and guarded rollback preserve original bytes and supported modes; later changes prevent automatic restoration.

## Audit, spend and readiness controls

Operational commands record correlated lifecycle events with reduced metadata. Verification checks event envelopes, start/completion correspondence, reservation balances and incomplete runs. Readiness, export and incomplete-run queries verify and read in one SQLite transaction. Corrupt or unavailable audit state blocks operations before work begins. Unknown paid usage stays reserved until explicitly reconciled; zero-rate self-hosted usage is treated separately.

A saved record binds an action to hashes. Readiness requires matching configuration, base/head, source hashes and modes, complete coverage, fresh audited model review, passing required recipe records and cleanup, and no unknown spend or incomplete commands. Source must be clean before and after the CLI check. Stale or invalid evidence returns a blocked result. Observation checks receive derived approval status; malformed reconciliation values produce a bounded error.

## Repository and release controls

A local patch guard and a live server policy protect different boundaries. The read-only GitHub inspector reports classic PR, CI, administrator, force-push and deletion controls. A zero formal-approval count is an explicit policy observation. Your team must independently verify actual reviews, discussions and current server rules.

Adapt the [branch-protection template](maintainers/branch-protection-proposal.json) to your check identities.
It requires `all-checks`. Every job in the [CI plan](maintainers/repository-settings.md#ci-coverage)
must pass, including Linux isolation. Private drafts cannot pass this check.
In a private repository, run `checks` manually on a branch or tag pointing
to the release commit. Verify the commit recorded by the run and the Windows
and macOS results. Automatic runs cover Linux only.

Require up-to-date successful CI, PRs, resolved conversations, administrator
enforcement and linear history. Prevent force pushes and deletion. Require
an independent formal approval when an eligible reviewer exists. With a sole
author, select a workable approval policy explicitly. Model comments do not
count as GitHub approvals. See the [settings checklist](maintainers/repository-settings.md).

## Limits

- Pattern screening cannot establish confidentiality. Inspect the outgoing request yourself; prompt delimiters cannot make untrusted text safe.
- Local hash chains detect corruption but do not defeat a malicious same-user rewrite. Independent identities, retention and external integrity anchors require a separate integration.
- `check` tests committed source, not an uncommitted applied proposal. Commit a candidate in an isolated feature branch or use a separately reviewed adapter.
- The plan determines which native tests run on Linux, Windows and macOS. Only Linux runs the real OCI isolation tests. Runtime sharing, contexts and host/kernel safety remain your responsibility. Local recipes require trusted-code approval and have no OS sandbox.
- Synthetic tests and mocked transports exercise contracts, not live protocol compatibility, model quality or the truth of findings. Version pins and release provenance do not replace complete dependency artifact-hash locking or security review.
- Configuration and local evidence do not authorize merges, deployment, settings changes or financial actions. No settings-write command or hosted production target is provided.

### Credential screening

Keep secrets in a secret manager or in files that Git ignores. Limit the paths
that can enter a review and keep client data out of the source. If a request
passes screening, that means only that no rule matched. Inspect the request
before sending it.

The common text rules also apply to version-1 checks and manual review. Custom
patterns apply to each file. Known formats and custom patterns also run against
the complete serialized packet, including JSON escapes. The model gate and
history evaluations can separately check
[confidential figures](pre-merge-gate.md#confidential-numeric-tokens-policy-approved-model-gate).

In parseable `.py`/`.pyi` source, credential screening reads code with Python's own
parser. A credential-named target given a literal value is refused: an assignment,
typed assignment, walrus target, keyword argument, function default, dictionary
key, attribute or subscript, including a literal fallback in `os.getenv(NAME, ...)`
or `os.environ.get(NAME, ...)` and a literal `default=` argument. Credential names
match the same [credential labels](#credential-labels) as text. A matching suffix
counts regardless of the length or characters of its prefix. A string or numeric
value must have at least 12 characters in its source spelling. Account and
routing numbers need at least six digits, and integers count by magnitude. Type
annotations are never inspected, so a `signing_key` field annotated
`Ed25519PrivateKey | None` passes. Unquoted names and call results are not literals and pass. Comments,
docstrings and other string text are screened with the text rules, and known
secret formats are screened across the whole file. Python that does not tokenize
and parse keeps the strict text rules.

In Markdown (`.md`, `.markdown`), after the text rules have read the whole
document, each fenced block whose info string starts with `python`, `py`,
`python3` or `py3` (in any letter case, or written `{.python}`) is read with the
same parser rules: a credential-named literal there is refused, with the line it
stands on. Backtick and tilde fences follow CommonMark, and a fence that is never
closed runs to the end of the document. A Python fence shown inside a longer fence
of another language is read too. A block that does not parse, such as one with
`>>>` prompts or elided lines, is read line by line, and a line that still does
not parse keeps only the text rules. Fences in block quotes or list items indented
past three spaces, and indented code blocks, are not read as Python. Block text is
parsed, never run.

In TypeScript and JavaScript (`.ts`, `.mts`, `.cts`, `.js`, `.mjs`, `.cjs`), Go, Java,
Kotlin and SQL files, the screen first finds the file's strings and comments. In these
languages a string literal needs quotes, so a credential-named field followed by an
unquoted value in code is being given an expression: a variable, a member, a call or an
environment lookup. That is a reference, and it is not refused. The same words inside a
string or a comment are text and keep the strict rules, and a number is a literal
everywhere.

A reference is still refused when its expression holds a quoted literal or a number of 12
or more characters that the field would receive. That is every string and number in the
expression except three kinds:

- **The name a lookup is given.** When the name of a call or of an indexed object is made
  of lookup words, its first string is the name of the value:
  `config.get("auth.signing")`, `process.env["NAME"]`, `requireEnv("NAME")`,
  `getSecretValue("name")`. One word must say that it looks something up, or where: `get`,
  `getenv`, `read`, `load`, `fetch`, `require`, `lookup`, `resolve`, `find`, `must`, `env`,
  `config`, `setting`, `param`, `header`, `query`, `option`, `property` and a few like
  them. Every other word may only say what comes back, from where, or what happens when it
  is missing: `secret`, `password`, `key`, `token`, `value`, `string`, `or`, `throw`,
  `vault`, `from` and the like. Any other word means the call may use what it is given, so
  `getPasswordHash("...")` and `builder.withConfig("...")` hold values. A later argument
  is what the field gets when the lookup finds nothing, and it counts.
- **The text of an error.** A call whose name has `error`, `fail`, `panic`, `throw`,
  `exception` or a word like them, and `requireNonNull` and its relatives, stop the
  program, so their strings are messages.
- **A field of an object passed as an argument,** as in `createClient({ url: "..." })`.

So a literal handed to a call that hashes, encodes or wraps it is still the literal:
a field named `password` given `argon2.hashSync("...")` or `encoder.encode("...")` is
refused, and so is an operand after `||`, `??`, `?:` or `+`, and the argument of a call
that supplies a default (`orElse`, `getOrElse`, `unwrapOr`, `default`, `defaultValue`,
`withDefault`, `fallback`). The expression ends at a comma, a semicolon or a closing
bracket it did not open. It ends at the end of a line only when the line ends with an
operand and the next line of code begins something new: a name, or a closing bracket. Any
operator at either place carries it on, written as a sign or as a word such as `in` or
`instanceof`, and so does anything the reader cannot place, because reading on can only
refuse more. In SQL it also ends at the next keyword.
A comma or a line break between type arguments, as in `derive<A, B>("...")`, is not an
end.

This reading is narrow on purpose. A file, or one match in it, keeps the strict text rules
whenever it is not clear that the words are code:

- The file does not read cleanly: a string or a comment is never closed, a quoted string
  runs past the end of its line, or a SQL file holds a backslash before a quote, which
  dialects read differently. In SQL and Kotlin a block comment can hold another one, and
  is read to the end of the outer one.
- A script holds a closing or self-closing tag. The text between two tags is not quoted,
  so `.jsx` and `.tsx` files are not read this way at all.
- In a SQL file, the words are in the rows after `COPY ... FROM stdin`, in a client command
  such as `\connect`, or in a dollar-quoted string, whatever its tag (`$$`, `$body$`,
  `$q1$`). A dollar-quoted body after `AS` or `DO` is a function or a block, and is read as
  code.
- The words are inside a regular expression. A slash starts one after an operator, an
  opening bracket or a word such as `return`; after a name, a number, a string or a closing
  bracket it is a division sign. Where one starts and does not end on its line within
  1,000 characters, the whole file keeps the strict rules. As a second check, an odd
  number of slashes in code before the label on its line keeps them for that match.
- The label and a bare value are alone on their line outside every bracket. A settings
  file saved under a code suffix reads the same. Code in front of the label on its line,
  such as a keyword or the object the field belongs to, shows a program, and in SQL so
  does a keyword earlier in the statement.
- The expression has no end within 4,000 characters, or the file needs more work than the
  screen allows one file.

In any file read with its path, a quoted value that is exactly one expansion names a value
kept elsewhere and is not refused: `${NAME}`, `${{ secrets.NAME }}`, `{{ name }}`,
`$(NAME)` and `${provider:path}`. An expansion with a default written into it, such as
`${NAME:-word}`, and an expansion with anything beside it are literals; an empty default,
`${NAME:-}`, holds nothing and is a reference. A dollar and a name without braces, and
`$(...)` around anything but a name, are references only inside double quotes in a shell
script (`.sh`, `.bash`, `.zsh`, `.ksh`), where the shell always expands them. Anywhere
else a password can be spelled that way. A substitution that holds `echo`, `printf` or a
here-string prints its own words, and one that holds an expansion with a default carries
that default: both are literals.

In a YAML file, a key on the line after a credential-named key starts a mapping and is not
a value, as in `github_token:` followed by `description:`. Inside a block scalar the same
lines are text, and keep the strict rules, with or without a tag or an anchor before the
`|` or `>`.

Text read without a path keeps the strict rules: a file name, a setting, policy text and
everything a model returns.

Under a path the operator lists in `placeholder_credential_paths`, the credential label
rules are not applied. That is the operator's statement that the credential-named values
there are made up, and the files are sent as they are. The format rules, the account
rules and the project's own patterns are applied there as everywhere, and a model may
repeat a labelled value from such a file only exactly, as it stands in the file it was
sent. What its own patch writes into a listed file lends it nothing to repeat.

A gate policy can instead list single reviewed YAML values in
`placeholder_credential_occurrences`. Each is bound to its exact place and text, and applies
only while it is present exactly once at base, at the merge base and at head; then the label
rules let that one value through, in those exact file versions and nowhere else. Every other
rule is applied as usual. An entry never lets a model quote the value with its label, but a
model may repeat the bare value, so an enrolled value must be safe to disclose. A value let
through is sent to the provider, and its digest is not confidentiality. See
[reviewed placeholder values in YAML files](configuration.md#single-reviewed-values-in-yaml-files).

#### Credential labels

The screen checks labels ending in `password`, `secret` or `api_key`, and token
labels such as `access_token`, `api_token`, `auth_token`, `refresh_token`,
`session_token`, `bearer_token`, `gh_token` and `github_token`. It also recognizes
`github_enterprise_token`. Key labels include `secret_key`, `access_key` and
`aws_secret_access_key`.

Credential key screening requires a credential word in the label: secret,
private, signing, encryption, access, client, master, auth or api, optionally
followed by access and then key (underscore/hyphen separators are supported).
The words `key`, `database_key`, `primary_key`, `foreign_key`, `partition_key`,
`sort_key`, `cache_key` and `idempotency_key` alone do not trigger the rule.
In text, the matcher screens quoted literals of at least 12 characters and
unquoted values. It excludes unquoted calls,
dotted references and digit-free uppercase-leading whole identifiers. Whitespace,
end of input and annotation punctuation (`[`, `]`, `)`, `,`, `;`) can end such an
identifier; `/`, `+`, `=`, `-`, `:` and `@` continue a candidate literal.
Uppercase-leading unquoted literals containing digits are screened too.
Source/request bytes are never rewritten.

A constant named like a credential, such as `API_KEY`, that holds the name of an
environment variable is read like any other value under that label, and refused: the
screen does not infer from a value's shape that it is a name. Name the constant for what it
holds, as in `API_KEY_ENV = "GEMINI_API_KEY"` or `API_KEY_NAME`, or read the variable
where it is used, as in `os.environ["GEMINI_API_KEY"]` or `os.getenv("GEMINI_API_KEY")`;
both pass.

Review output may quote an exact credential-label match from a screened Python
annotation in its hash-bound request; a value merely occurring elsewhere in source
is insufficient. The screening view retains the label and hides the complete
recorded annotation, including a union, so a new value appended after `=` remains
subject to the assignment patterns. Shorter `label: Type` quotes also pass; an
unrecorded union/subscript continuation is refused conservatively. This does not
prove output confidentiality. Original output strings
are screened before JSON escaping as well as in the serialized envelope. Proposed
and approved patches are parsed and applied only to private disposable copies for
screening each complete post-image with its path, before any target worktree
mutation. Rollback screens the original and current file with their Python paths
when an active policy is supplied. Approval, head, scope and recovery checks remain.

Review output may also repeat a reference from the screened source: the label, the
separator and the complete value exactly as they stand there, and after them what follows
on the same source line, such as the brackets of a call. The quote must be a whole
operand: one that ends with an operator is refused, and so is one that stops inside a
bracket or a string it opened, as the first line of a call that goes on over the next
does. And it must end its expression, in one of two shapes:

- **In prose, a code span:** a backtick just before the label and one just after the
  quote. After the span, only plain prose may stand to the end of its clause. The clause
  ends at the first comma or semicolon outside the brackets opened on the way, at the
  first closing bracket that nothing opened, or with the reply. Plain prose holds nothing
  that can begin a string, a comment or type arguments, and no long number: no quote
  mark, backtick, slash, backslash, hash sign, double dash or `<`, no dollar tag such as
  `$$` that opens a string in SQL, and no number of 12 or more characters, counted with
  the point it may begin with. So no literal can follow the quote, whatever sign or word stands
  before it, and nothing can hide where the clause ends. Two things with a backtick are
  plain: a code span of fewer than 12 characters with no escape, quote mark, dollar or
  brace in it, and a span that holds another permitted quote. Short spans with only
  space between them count together, as strings that stand side by side do in source. A
  clause with no end within 4,000 characters is refused.
- **In code, the end of its line:** nothing after the quote but a comma or a semicolon.
  Without one, the next line that holds code must begin something new: a name that is no
  operator, a closing bracket, a quoted key, or the end of a fenced block. A word that
  carries an expression on in source, such as `else` or `instanceof`, does so here.

Nothing after the quote on its line may hold a quote mark or an equals sign. The same
label with any other value, or with a literal added after it in quote marks, in backticks
or as a number, on the same line or the next, is refused as before. So is a quote outside
a code span with prose after it on its line: what follows cannot be told from code.

A refusal names its rule, and for a file's content the version (`base` or `head`) and up
to 20 line numbers, in local output only: under `local` in the error that `plan` prints,
and in the path rows of both `doctor` reports. It never holds the value. The rules are
`credential_label`, `account_label`, `private_key_block`, `github_token`,
`aws_access_key_id`, `sk_prefixed_key`, `stripe_live_key`, `slack_token`, `google_api_key`,
`npm_token`, `pypi_token`, `gitlab_token`, `sendgrid_key`, `azure_storage_key` and
`nine_digit_identifier`.

The formats those rules know, each by a shape its issuer publishes: a private key block, plain,
encrypted or PGP; GitHub tokens; an AWS access key ID; `sk-` keys; Stripe live secret and
restricted keys; Slack tokens; a Google API key; npm and PyPI tokens; a GitLab personal access
token with the default `glpat-` prefix; a SendGrid key; an Azure storage account key, with its
field name in any letter case; and a nine-digit identifier written with two hyphens. A format
is refused wherever it stands, under `placeholder_credential_paths` too, and in what a model
returns. A token in a format that is not listed here is not known by its shape: it is refused
only where a credential label stands before it.

#### Screening limits

Known limits of the text rules, which are no longer extended:

- A typed assignment in non-Python text, such as `password: str = "..."` in a
  YAML value or a Markdown fence not marked as Python, is not detected.
- A credential-named label followed by a digit-bearing type name, such as
  `signing_key` annotated `Ed25519PrivateKey`, is refused in Markdown and YAML.
- Digit-free all-caps unquoted values resemble constants and are not detected.
- Labels outside the vocabulary (for example `pwd` or `passphrase`) and values
  shorter than the threshold are not detected.
- Values split across lines, encoded or built at runtime are not detected.

Known limits of reading a file as its language, each listed with its reason in
`tests/credential_cases.py` and tested as it behaves today:

- A string argument counts as a value unless the call's name says it looks something up
  or raises an error. So a usage text, or a name given to a lookup the words above do not
  cover, is refused: `flags.String("name", "", "the credential used for the database")`,
  `loadTenantSecret("billing/jwt-signing-key")`.
- Outside a shell script, a quoted `$NAME` without braces is refused. Inside one, a
  command substitution that holds an expansion with a default is refused.
- A comparison written with `<` after a name, before a comma, reads on past the comma, so
  a literal in the next field can refuse the line.
- SQL comments are read as nesting, which PostgreSQL does and MySQL does not.
- A reply that repeats a reference whose expression goes on over the next line is refused.
  So is one that quotes a reference outside a code span with more text on its line, or
  with a bullet, a number or an opening bracket at the start of the next.
- After a quoted code span, a reply is refused when anything but plain prose stands before
  the next comma, semicolon or closing bracket: a longer code span, a fenced block, a
  quotation mark or an apostrophe, a path or a link with a slash, a heading, the rule of
  a table, a comparison written with `<`, or a long number. A full stop does not end the
  clause. So a sentence that names the reference and then a file in a second code span
  is refused, and the same sentence with a comma before the file is not.
- A reply that repeats a reference whose rest holds a regular expression with a quote mark
  in it is refused.
- In Kotlin, an infix call on the next line inside brackets is not read as part of the
  expression, so a literal it is given is not seen.
- A statement that ends its line with something other than an operand is read on into the
  next line, so a literal there can refuse it.
- A reference in a `.jsx` or `.tsx` file, or in a script that holds markup, is refused.
- The name of a stored secret written as a plain YAML scalar is refused when its key ends
  in a credential word, as Helm's `existingSecret` does: a password is a plain scalar too.
- A quoted value with an expansion and other text, such as `"prefix-${NAME}"`, is refused.
- A literal in backticks is not detected, and neither is a literal after a short
  expression: the label rules need 12 value characters after the separator, so
  `env.DB || "..."` is not read. A literal that follows a label without a separator, as
  in SQL's `PASSWORD '...'`, is not detected.
- Inside a block of a script an unquoted value is an expression whatever it spells. A
  settings line with a dotted name saved under a code suffix reads as code, and so does
  a regular expression that directly follows a closing bracket when an even number of
  slashes stands before it on its line.
- A literal passes when it is the first string of a call whose name is made of lookup
  words, or stands in brackets after such a name; when it is a field of an object passed
  as an argument; and in a shell script when a command substitution other than `echo`,
  `printf` or a here-string prints it.

Known limits of the Python check: values computed at runtime (concatenation,
variables and calls other than the two fallback forms above) are not literals and
pass, and a credential written as a type annotation is not inspected.

Quote literal credential values to make their intent clear. Inspect the full
outgoing request even if its filename and syntax look safe.

### Hidden characters

Text that a reviewer cannot see is refused with `hidden_characters`. A person reads what
is displayed and a model reads every character, so hidden text lets a change say one thing
to its reviewer and another to the model. The screen reads both versions of every changed
file, every other field of a request, the instructions a profile or a policy supplies, and
what a model returns. It refuses, wherever they stand:

- **Bidirectional controls** (U+202A to U+202E and U+2066 to U+2069), which make an editor
  show a line in another order than it is stored. Rule `bidirectional_control`.
- **Tag characters** (U+E0000 to U+E007F), which spell a sentence that nothing displays.
  Rule `tag_character`.
- **Invisible characters:** the zero width space, the word joiner and the invisible
  operators, the soft hyphen, the Hangul fillers that some languages accept as a name, the
  supplementary variation selectors, and every other character Unicode marks as shown as
  nothing. Also what is not a character at all: the noncharacters, such as U+FFFE, and a
  lone surrogate. Rule `invisible_character`. A byte order mark anywhere but the start of a
  file is one too, under the rule `byte_order_mark`.
- **Control characters** other than tab, line feed, form feed and carriage return,
  including the escape that begins a terminal sequence. Rule `control_character`. Those from
  U+0001 to U+001F may stand in a file listed in `control_character_paths`: see
  [control characters in test files](#control-characters-in-test-files).

Three kinds that ordinary text needs pass, each only where that text puts it:

| Character | Passes | Refused, with its rule |
|---|---|---|
| Variation selector (U+FE00 to U+FE0F, and the Mongolian U+180B to U+180D and U+180F) | After a character outside plain ASCII, as in an emoji, and after a digit, `#` or `*` in a keycap | After a letter of plain ASCII, after a space, at the start of a line or after another selector: `misplaced_selector` |
| Zero width joiner and non-joiner | After a character outside plain ASCII or its selector, as in joined emoji and in Persian or Indic words | Inside or beside a word of plain ASCII, or after another joiner: `misplaced_joiner` |
| Direction mark (U+200E, U+200F, U+061C) | On a line that holds right-to-left text, beside punctuation, a space or that text | On any other line, or against a letter or a digit of plain ASCII: `misplaced_direction_mark` |

For a direction mark a line is a line as an editor shows it: it also ends at a carriage
return, a form feed and the line and paragraph separators.

A file may begin with a byte order mark. Nothing else may: not a field of a request, and
not a line taken from a file for context, from which the mark is dropped. Line and
paragraph separators, no-break and other wide spaces, and format characters that print are
not refused: each takes up room or shows a glyph.

The list is fixed data in `src/finassist/hidden_text.py`, so the answer does not depend on
the Python version. This refusal is never turned into leaving the file out:
`unreviewable_paths` and `private_paths` do not apply to it, and a version of a file that
cannot be read does not stop the other version from being screened.

It is the last check of an operation. Every other screen and every scope check of a range
or a request runs first, on every version and every file, so a refusal that existed before
this screen is reported as it always was: a credential in one file is reported before a
hidden character in another, and `hidden_characters` is reported only when nothing else
refuses. `doctor` lists each file with its own outcome. Before a provider is called, it
is the last check before the cost of the request is worked out. It is the last check of
what comes back too: a reply that also holds a listed figure, or a credential in its
patch, is refused for that, and so is a proposal that reaches outside its scope. The
same order holds when an approved patch is applied and when one is rolled back, where it
is the last check before a file is written. Local output names the
rule, the version and up to 20 line numbers, and never the character. A change that
removes a hidden character is refused too, because the version it replaces still holds
one, exactly as a change that removes a credential is.

### Control characters in test files

A test that checks that input with a control character is rejected has to hold one, such as a
bell (U+0007) inside a string literal. The screen for characters a reviewer cannot see refuses
such a file with `hidden_characters` and the rule `control_character`, and with it the whole
range: the file is never left out instead.

List such files in `control_character_paths` to have them reviewed. The entries are written
as in [`placeholder_credential_paths`](configuration.md#placeholder-credentials-in-test-files), and the field works in a gate policy's `model_review`
object too. What happens then:

- **A control character from U+0001 to U+001F in those files is not refused,** other than the
  tab, line feed, form feed and carriage return that every file may hold. NUL is refused as
  binary input, as everywhere.
- **A model reads each one as an escape.** A request is JSON, which writes such a character
  as an escape, such as `\u0007`, so a model reads text where a person's editor may show
  nothing. Delete (U+007F) and the controls from U+0080 are not covered: JSON may carry those
  as they are.
- **Every other hidden character is refused there as everywhere:** direction controls,
  invisible characters, tag characters and the controls the line above names. So is a line of
  related context from such a file, other than these controls: it may hold what its file may.
- **A reply that quotes one shows it as that escape.** When the setting lists any path, a
  control character in a review's or a gate's reply, or in a proposal's summary, is written as
  the six characters `\u0007` before the reply is screened, so a report never holds one.
- **A proposed patch may not hold one,** in a changed line or as context: a patch is shown
  to people and handed to Git. A patch that changes other lines of a listed file can be
  proposed.
- **`doctor` says which files this covered.** Each is listed as `included` with
  `control_characters: allowed`, and the report warns with `control_characters_allowed` and
  the count.

Like the other settings added since 0.10.0, an empty list leaves the configuration hash as it
was.

A test that needs such a character can spell it as an escape, such as `\u200b` in a string.
The file then holds no hidden character, and a reader of the test can see what it feeds in.

Known limits: a word with letters outside plain ASCII can still differ by a selector, a
joiner or a mark that nothing shows, and letters of two scripts can look the same.
Characters that look alike are outside this screen.

Some honest text is refused, because the character it needs is one that hides: a soft
hyphen in prose exported from a word processor, the Mongolian vowel separator, the
invisible operators of mathematical markup, the layout controls of Egyptian hieroglyphs,
the fillers of old Hangul, the Syriac abbreviation mark, and the flags of England,
Scotland and Wales, which are spelled with tag characters.

Confidential numeric screening in the policy-approved model gate and history
compares listed magnitudes in source, allowed fixtures, profiles and provider
free text before exposing findings. Every file is screened as text; in Python files
each numeric literal, including one inside an f-string field, is also read with Python's
own tokenizer and parser and compared by exact value, zero padding included, and a
`.py` file that cannot be read is refused. It fails closed on grouped
short figures;
legacy `review` and `propose` remain outside this opt-in guard. See the
[pre-merge gate](pre-merge-gate.md#confidential-numeric-tokens-policy-approved-model-gate)
for exact exemptions, encoding limits and private token-file rules.
