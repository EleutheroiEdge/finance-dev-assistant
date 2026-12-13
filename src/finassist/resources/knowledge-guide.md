# Knowledge packs

A knowledge pack gives the finledgerpoli reviewer short summaries of the rules a change has to respect: statutes,
regulations, self-regulatory rules, agency guidance, worked cases and your own house conventions.
The reviewer reads them as **reference data** next to the change. They are never instructions:
nothing in a pack can change the reviewer's rules, approve anything or widen what it may do.

Knowledge is data, not code. A pack is a folder of Markdown files you can read, diff, review and
version like any other text. Nothing in a pack is ever run.

```text
finassist knowledge list                  # packs in every layer, with counts
finassist knowledge validate [PATH ...]   # schema, ids, sources, dates, cross-references; exit 1 on issues
finassist knowledge route --paths src/tax/lots.py --text "wash sale"   # what a review would get, and why
finassist knowledge check                 # entries that need updating
```

## How a review uses knowledge

1. `plan` (or a gate) builds the packet. The router looks at the change: the changed paths, the
   changed lines with three lines around them, and the profile.
2. It picks the entries whose triggers match, within a character budget, and records why.
3. The packet gets a `knowledge` block holding those entries between two boundary lines, plus the
   trace of the choice, which stays in the packet and is not sent. The reviewer's instructions gain
   one fixed line saying the block is reference data. A packet with no matching entries has no block and no extra line, so it is
   exactly what it was before knowledge existed.
4. The model is sent the block's notice, boundary token and text, and nothing of the trace: not the
   router, the scores, the reasons or the entries left out. How an entry was chosen should not
   colour how it is read. Each entry's own header line (its id, pack, kind, authority and status)
   is part of the text and is sent.
5. The approved packet hash and every screen (credentials, your sensitive patterns, hidden
   characters, confidential figures) cover the whole block, because it is part of the packet. The
   request hash and the spend estimate cover what is sent.
6. The review report and the audit event `review_requested` record the trace: pack ids, versions
   and hashes, entry ids and hashes, scores and reasons. Every review states which knowledge it
   used.

## Writing a pack

```text
my-pack/
  pack.json
  entries/
    acme.policy.lot-relief.md
    us.irc.1091-wash-sales.md
```

`pack.json`:

```json
{"schema": "finassist.knowledge-pack/1", "id": "acme-house", "title": "House conventions",
 "version": "2026.12.0", "jurisdiction": "US-federal", "maintainer": "Platform team",
 "description": "How we apply tax-lot rules in our own code.",
 "license_note": "Summaries in our own words; official text at the linked sources.",
 "default_review_interval_days": 365}
```

Required: `schema`, `id`, `title`, `version` (N.N.N) and `description`.

Each entry is a Markdown file named `<id>.md`. It starts with a JSON object between two lines of
`---`; the rest is the body. JSON, not YAML, so reading packs needs no new dependency.

```text
---
{"id": "us.irc.1091-wash-sales", "title": "Wash sales (IRC section 1091)",
 "kind": "statute", "authority_rank": 1, "authority": "US Congress", "citation": "26 U.S.C. 1091",
 "sources": [{"title": "26 U.S.C. 1091", "url": "https://www.law.cornell.edu/uscode/text/26/1091",
              "retrieved": "2026-12-10"}],
 "jurisdiction": "US-federal", "topics": ["tax", "lots"],
 "triggers": {"keywords": ["wash sale"], "paths": ["src/tax/*"], "identifiers": ["wash_sale_window"]},
 "effective": {"from": null, "until": null},
 "review_by": "2027-12-31", "status": "verified",
 "verified": {"against": "US Code text", "on": "2026-12-10"},
 "related": [], "supersedes": [], "superseded_by": null}
---
## In short
...in your own words...
## What a reviewer checks
...
## Cases
...scenario -> correct outcome, with the authority it rests on...
```

Required front matter: `id`, `title`, `kind`, `authority_rank`, `sources`, `triggers`,
`review_by` and `status`. The editor schemas are `finassist config schema --kind knowledge-pack`
and `--kind knowledge-entry`.

The rules `validate` enforces:

- **Ids** are dotted and lower-case (`a-z`, `0-9`, `.`, `-`, `_`), and the file name is `<id>.md`.
  An id appears once in a layer.
- **Kind and authority rank** go together, lower being stronger: 1 `statute`; 2 `regulation`;
  3 `sro_rule`; 4 `guidance`; 5 `philosophy`; 6 `concept`, `case` and `glossary`.
- **Status** is `draft`, `verified` or `superseded`. `verified` needs a `verified` record saying
  what the entry was checked against and on what date, which may not be in the future. Content a
  model drafted stays `draft` until a person checks it against the primary source.
- **Sources.** Every entry except `philosophy` and `concept` has at least one `https` source on an
  official domain: `ecfr.gov`, `law.cornell.edu`, `uscode.house.gov`, `sec.gov`, `finra.org`,
  `msrb.org`, `irs.gov`, `cboe.com`, `theocc.com`, `federalregister.gov`, `govinfo.gov`,
  `treasury.gov`, `cftc.gov` or `nfa.futures.org`, or a subdomain of one. Your configuration can
  add domains with `knowledge.source_domains`.
- **Dates** are real `YYYY-MM-DD` dates, and `effective.from` comes before `effective.until`.
  Figures that change by year state their year and carry an `effective.until` or a `review_by` of
  that year's end.
- **Cross-references** in `related`, `supersedes` and `superseded_by` name entries that exist
  (`entry_cross_reference_unknown`), and never the entry itself (`entry_cross_reference_self`).
  An entry with `superseded_by` has the status `superseded`.
- **Triggers** are path globs relative to the repository root (no `..`), identifiers that are
  plain names, and keywords.
- **Bodies** summarise in your own words. Statute and regulation text is public domain and may be
  quoted briefly; self-regulatory rule text is paraphrased and linked, never copied in bulk.
- **No reference markers.** No entry may contain `<<<REFERENCE-DATA` or `<<<END-REFERENCE-DATA`,
  in any case. See [the boundary](#the-boundary-around-reference-data).

Reading a pack applies the same file rules as any other input, and these stop the read with an
error code rather than an issue: a link or special file anywhere in the pack (`linked_path`), a
file over the size limits (`knowledge_entry_too_large`, `knowledge_pack_too_large`), text that is
not UTF-8 (`binary_input`), a credential (`sensitive_content`), one of your
`extra_sensitive_patterns` (`project_content_blocked`), and hidden or reordering characters (`hidden_characters`). Line endings do
not matter: CRLF is read as LF, so a pack's hash is the same on every platform.

The limits, kinds, ranks, statuses and official domains are data, in the package resource
`knowledge-format.json`.

## Layers and trust

| Layer | Where it comes from | What it may do |
| --- | --- | --- |
| Built-in | Packs shipped with the package | Add entries |
| Organisation | `knowledge.paths` in your configuration: pack folders, or folders of packs, on this machine | Add entries; replace a built-in entry with the same id (the trace records it); hold `philosophy` entries |
| Repository | `knowledge.repository_path` in the reviewed repository, off by default | Add new ids only |

Repository packs are untrusted: the change under review could edit them. So they are read from the
review's **base** revision with Git, never from the head or the working tree. They cannot replace
or disable an entry, hold a `philosophy` entry, be always on or extend the source domains; a
colliding id is an issue (`repository_entry_collision`).

Knowledge settings come only from your own configuration (`--config`) and, for the options a
command lists, the command line. Only your configuration can turn repository packs on. A
configuration read from the reviewed repository, such as the `config` object of a CI policy or a
gate policy, may set exactly one thing: `"knowledge": {"enabled": false}`, which turns knowledge off
for that route. Turning it off only narrows what the reviewer sees. Any other `knowledge` key, and
`enabled: true`, is refused with `knowledge_option_not_allowed_in_repository`, even `budget_chars`.
Without that setting, a gate uses the defaults, which means the built-in packs.
`source_domains` is never a command-line option.

Relative `knowledge.paths` start at the folder of the configuration file.

## Configuration

An absent `knowledge` section, or an absent key in it, means the default. A configuration written
before knowledge existed keeps working, and its configuration hash does not change.

```json
{"knowledge": {"paths": ["../review-knowledge/house"], "disabled": ["example.reference-data"],
               "always": ["acme.house.lot-relief"], "budget_chars": 8000}}
```

| Key | Default | Meaning |
| --- | --- | --- |
| `enabled` | `true` | `false` sends no knowledge at all. |
| `paths` | `[]` | Organisation pack folders. |
| `disabled` | `[]` | Entry ids never chosen. |
| `always` | `[]` | Entry ids sent with every review, in this order. |
| `budget_chars` | `8000` | Characters of knowledge per packet, 1 to 400,000. The default is well under a tenth of the default packet limit. |
| `min_score` | `2` | The score a triggered entry needs; see [the router](#the-router). |
| `router` | `"keywords"` | The router. `"random"` is a control for measurement, not for reviews; see [a random selection](#a-random-selection-for-measurement). `"model"` is reserved for a later model-based router and refused for now (`knowledge_router_unavailable`). |
| `random_seed` | `null` | The seed of the `"random"` router, 0 to 9,223,372,036,854,775,807. It is required with that router and refused with any other. |
| `repository_path` | `null` | A folder of packs inside the reviewed repository, read at the base revision. |
| `source_domains` | `[]` | Domains added to the official list, for built-in and organisation packs. |
| `include_drafts` | `false` | Let `draft` entries be chosen. They are then marked DRAFT in the block and the trace. |
| `as_of` | `null` | The date eligibility is judged at; `null` is the run date. The trace records the date used. |

`always` is checked when knowledge loads. An id that is unknown, comes from a repository pack,
is also in `disabled` or is not eligible is a configuration error (`knowledge_always_unknown`,
`knowledge_always_disabled`, `knowledge_always_not_eligible`), and so is an always-on list that
does not fit the budget (`knowledge_always_over_budget`). Nothing is skipped silently.

## The router

Version 1 is deterministic: the same change and the same packs always give the same selection.

- **Eligible:** `verified` entries in effect at the as-of date (`effective.from` on or before it,
  and the date before `effective.until` when set). `superseded` entries never; `draft` entries
  only with `include_drafts`.
- **Score:** each distinct trigger an entry matches counts once: a path glob 3, an identifier 2,
  a keyword 1. A triggered entry needs at least `min_score`, so one keyword in a comment chooses
  nothing.
- **Matching:** a path glob uses shell-style matching on the whole changed path (`*` also matches
  `/`, as in `allow_paths`, so `src/*` matches `src/tax/lots.py`; a pattern that starts with `*/`
  or `**/` needs a folder, so cover a root-level file with its own pattern, such as `rmd.py` or
  `*rmd*.py`). A path glob weighs enough to choose an entry on its own, so start a word at a name
  boundary with a character class: `*[/_-]rmd[._/-]*` matches `src/rmd.py` and `tax/client_rmd_rules.py`
  but not `tools/rmdir.py` or `src/warmdata/load.py`, which `*rmd*` would match. An identifier matches a
  whole name in the changed lines, ignoring case. A keyword matches
  whole words: case, `_`, `-`, punctuation and camelCase are ignored, so `wash sale` matches
  `wash_sale`, `WashSale` and `wash-sale`.
- **Order:** always-on entries first, as a fixed block (in `always` order, then `philosophy`
  entries by id); then the triggered built-in and organisation entries by score (higher first),
  authority rank (stronger first) and id; then, only into the room left, the triggered repository
  entries in the same order. However well a repository entry matches, it cannot push out a built-in
  or organisation entry. The block presents the entries in this order, and the trace records each
  one's layer.
- **Budget:** first-fit in that order. `budget_chars` counts characters of entry text, as the trace's
  `chars` and `total_chars` do. In a review the block must also fit the room the packet limit leaves,
  counted in bytes of the encoded packet, where a character outside ASCII takes 6 or 12 bytes. An entry
  that does not fit what is left of the budget is recorded under `skipped` with the reason
  `over budget`, one that fits the budget but not the room with `over packet room`; smaller triggered
  entries after it may still fit.
  The always-on block is the exception: when a packet has less room than the budget and one
  always-on entry does not fit, it and every entry after it are skipped, so the block stays a
  fixed prefix.

A `philosophy` entry in an organisation pack is always on while it is eligible. Use one for a house
view or convention every review should see.

`finassist knowledge route` shows the selection without any model call:

```text
finassist knowledge route --diff change.diff
finassist knowledge route --paths src/tax/lots.py src/tax/basis.py
finassist knowledge route --text "required minimum distribution" --as-of 2027-01-02
```

`--diff` takes a unified diff as `git diff` writes it. `--repo DIR --base REV` also reads the
repository's packs at that revision.

## A random selection, for measurement

`"router": "random"` is a control for measuring what routed knowledge adds to a review. It is never
a way to review, and it is off unless the operator's configuration names it with a seed. While it
is on, `finassist doctor`, `init` and `plan` warn with `knowledge_router_random`, so a
configuration copied from a measurement does not go on reviewing with it unnoticed:

```json
{"knowledge": {"router": "random", "random_seed": 20261212}}
```

It keeps the always-on entries. In place of the triggered ones it draws from the eligible entries
the change does not trigger, to the size nearest the number of characters the keyword router
would have chosen for the same change. Entries are taken in the order of the draw while they fit
that size; the one that goes over it is taken when that lands nearer the size than leaving it
out, and the draw ends there. The result is within half an entry of the routed size, over or
under, and shares no entry with the keyword selection. A change that triggers nothing draws
nothing. So a packet is about as long as it would have been with routed knowledge, and a
comparison of the two tells the effect of the right entries from the effect of a longer packet.

The budget and the packet room bound the draw as they bound every selection. An entry they have
no room for is passed over and the next one in the draw is tried in its place; nothing drawn is
listed under `skipped`. So when the keyword selection fills the budget, the random one can be
shorter by up to the room left, and only there can it prefer a shorter entry. The size reached
is the sum of `chars` over the drawn entries; a measurement should report it beside the size
aimed at, for each case.

The draw orders the entries by the SHA-256 of the seed, the change (its paths, changed text,
profile and request) and the entry id. The same seed and change give the same draw on every
platform; another seed or another change gives another. Repository entries are drawn only after
every other entry. The trace says `"router": "random"`, and each drawn entry has a score of 0 and
one reason such as `random draw 3 of 68 untriggered, seed 20261212, to fill 1840 characters`.

A repository-level configuration cannot choose it, like every other knowledge option. The block's
wording and every packet check are the same as for the keyword router.

## Reading a trace

The report's `knowledge` field, and the same field of the `review_requested` audit event:

```json
{"rule_version": 1, "router": "keywords", "as_of": "2026-12-10", "budget_chars": 8000,
 "min_score": 2, "total_chars": 1840, "include_drafts": false,
 "packs": [{"id": "acme-house", "version": "2026.12.0", "sha256": "...", "layer": "organisation"}],
 "entries": [{"id": "us.irc.1091-wash-sales", "pack": "acme-house", "layer": "organisation",
              "sha256": "...", "status": "verified", "authority_rank": 1, "score": 4, "always": false,
              "chars": 1840, "reasons": ["path 'src/tax/*' matched src/tax/lots.py",
                                         "keyword 'wash sale' in src/tax/lots.py"]}],
 "skipped": [], "overrides": [], "text_sha256": "..."}
```

- `entries` are what the reviewer got, in order, each with the hash of the exact file read.
- `skipped` lists eligible entries that matched but did not fit the budget.
- `overrides` lists built-in entries an organisation entry replaced.
- `text_sha256` is the hash of the reference text in the packet.

The trace holds no entry text. `knowledge show ID` prints an entry, and its `sha256` tells you
whether it is still the text a past review used.

## The boundary around reference data

In the packet, the chosen entries sit between two lines:

```text
<<<REFERENCE-DATA 3f9c...e1>>>
[entry us.irc.1091-wash-sales | pack acme-house 2026.12.0 | statute | authority rank 1 | ...]
Wash sales (IRC section 1091)
...
<<<END-REFERENCE-DATA 3f9c...e1>>>
```

Two things work together. The **marker prefix** (`<<<REFERENCE-DATA`, `<<<END-REFERENCE-DATA`) is
fixed, and `validate` refuses any entry that contains it, so no entry can write a closing line of
its own. The **token** after it is 32 hexadecimal characters of a SHA-256 digest over each chosen
entry's id and text, in order, and over the rest of the packet: every changed file, name, omission
and related snippet. It is stated in `knowledge.boundary`. So the change under review cannot carry a
reference block of its own: a boundary line written into a file, a file name or related code changes
the token it would have to match. A packet whose token appears anywhere but its two boundary lines,
or a request that holds it anywhere else, the instructions included, is refused. The same change
gives the same token, so a packet
built twice for one change is the same request, as `gate run` with an expected request hash and a
history evaluation require. The reviewer is told that only the `knowledge` field is reference data,
between the two lines carrying that token, and that boundary-like lines anywhere else in the packet
are part of the change under review. `review` checks both lines, the token against the packet and
the text hash again before anything is sent. The packet hash you approve covers the token.

Before a packet is sent to a model (`review`, `propose`, `gate run`), each entry is also compared
with the entry this configuration uses for its id now. It must come from the same layer and pack,
with the recorded hash and the same text, and still be eligible: not disabled, not replaced from
another layer, not a draft unless `include_drafts` is on, and in effect on the run date.
Repository packs are read at the packet's base revision. A packet edited by hand, or planned
before a pack, these settings or an entry's dates moved on, is refused with
`packet_knowledge_changed`, and nothing is sent. The error gives a count, not the ids. Plan the
packet again. A packet with a repository entry is refused with
`packet_knowledge_source_unavailable` when the run has no repository, or no
`knowledge.repository_path`, to read it from. A missing organisation folder is
`knowledge_pack_unavailable`, as everywhere else.

`verify-gate` looks at a review that has already happened, and packs change legitimately: with
their yearly update, or with the built-in packs of a newer release. It never blocks on such a
change: the packet hash still binds what was reviewed. When the packet carries knowledge, its
output adds `knowledge_sources`, with the number of entries `compared`, the ids that `changed`
since (the same comparison, so an entry that has expired or been disabled counts), and the layers
it could not read as `unavailable`; when the packs cannot be loaded at all, `error` gives the
code. The ids are ones the review report already records. The packet's own checks still apply: a
packet is refused when knowledge is now turned off, its budget is above the configured one, or
the selection rule has changed.

## Adding a philosophy

A philosophy is your house view: how your team applies a rule, what it is strict about, what it
accepts. Put it in an organisation pack:

```text
---
{"id": "acme.house.lot-relief", "title": "We relieve tax lots highest cost first",
 "kind": "philosophy", "authority_rank": 5, "sources": [], "topics": ["tax", "lots"],
 "triggers": {"keywords": [], "paths": [], "identifiers": []},
 "review_by": "2027-12-31", "status": "verified",
 "verified": {"against": "Investment policy, section 4", "on": "2026-12-10"}}
---
## In short
...
```

It is always on while it is verified and in effect, and it ranks below every statute, regulation
and rule it applies. A philosophy cannot sit in a built-in or repository pack.

## Disabling entries

List ids in `knowledge.disabled`. They are never chosen and never always on. `knowledge list`
names any disabled id it does not know under `unknown_disabled`, so a stale setting shows up.

## Built-in packs

Six packs of US federal material ship with finledgerpoli. They are reference notes for reviewers
of portfolio, tax and trading software: summaries in our own words with links to the official
text, not legal, tax or investment advice.

| Pack | Covers |
| --- | --- |
| `us-securities-regulation` | Securities Act section 5; Exchange Act sections 10(b), 15 and 15B; Rule 10b-5; Rules 17a-3 and 17a-4; Regulation SHO; the roles of the SEC, FINRA, the MSRB and the options clearing system |
| `us-investment-advisers` | Advisers Act sections 203 and 206; the 2019 fiduciary interpretation; Form ADV (Rule 204-1); custody (206(4)-2); marketing (206(4)-1); compliance programs (206(4)-7); code of ethics (204A-1); books and records (204-2); Regulation Best Interest |
| `us-investment-companies` | Fund classes (sections 4 and 5(a)); diversification (5(b)(1)); liquidity (22e-4); derivatives (18f-4); names (35d-1) |
| `us-sro-trading` | FINRA Rules 2111, 5310, 2360, 3110 and 4512; MSRB Rules G-17 and G-19; Rule 9b-1 and the options disclosure document; exercise, assignment and exercise by exception; Regulation T cash accounts |
| `us-tax-investments` | Wash sales and the "substantially identical" question; basis reporting on Form 1099-B; lot identification and average basis; transfer statements; holding periods; capital loss limits; qualified dividends; required minimum distributions; 2026 and 2027 contribution limits; the net investment income tax |
| `us-estate-planning` | Basis at death (1014) and by gift (1015); the gift tax annual exclusion; the unified credit; 2026 and 2027 exclusion amounts; inherited retirement accounts and the 10-year rule |

Each pack also holds worked cases (`kind: case`): a synthetic scenario, the correct outcome and
the entries it rests on, such as a loss sale repurchased in an IRA, specific-lot versus FIFO
identification, the RMD age by birth year, or early assignment before an ex-dividend date.

How to read them:

- `status: verified` means the summary was checked against the source named in
  `verified.against` on the date in `verified.on`. eCFR is not an official legal edition of the
  CFR; entries checked against it say so. Entries that could not be checked stay `draft` and are
  not used unless `knowledge.include_drafts` is set.
- `effective.from` is the statute's enactment date, the publication date of the Federal Register
  document that eCFR lists as the section's source, or for an SRO rule the effective date of the
  version checked. Later compliance dates are stated in the entry text.
- Figures that change each year (contribution limits, the gift tax annual exclusion, the basic
  exclusion amount) are separate entries per year with `effective.from` and `effective.until`, so
  a review dated in 2027 gets the 2027 figures. Add the next year's entry from the IRS
  announcement; never edit an old year's figures.
- `finassist knowledge check` lists entries past `review_by`. The packs are reviewed at least
  once a year.

## Keeping knowledge current

`finassist knowledge check` lists the entries that need attention, with reasons:
`review_by_passed`, `effective_expired`, `official_source_missing` and `draft`. `--strict` exits 1
when the list is not empty, for a scheduled CI job; `--as-of` checks another date.

`finassist knowledge propose --output proposal.json` (experimental) writes the same list as an
update proposal: each stale entry with its sources and the checks to make. It never edits a pack.
A person, or an agent working for one, makes the change in a pull request; anything a model
drafted stays `draft` until someone verifies it against the primary source. The proposal is
recorded in the audit as `knowledge_proposal_written` with its hash.

## Commands

All print one JSON object. Exit codes follow [the CLI contracts](cli-contracts.md): `validate`
exits 1 on issues and `check --strict` when anything is stale; a refusal exits 2 with its code on
stderr.

| Command | Result |
| --- | --- |
| `knowledge list` | Packs with layer, version, hash and counts by status; overrides; disabled and always-on ids |
| `knowledge show ID` | One entry: metadata, body, hash, eligibility and staleness |
| `knowledge search [TEXT] [--topic T] [--authority RANK-OR-NAME] [--status S] [--stale]` | Matching entries, strongest authority first |
| `knowledge validate [PATH ...]` | `valid`, packs and every issue (`code`, `pack`, `entry`, `field` when known, and `layer`); with paths, validates those folders as organisation packs |
| `knowledge check [--strict]` | Entries that need updating, with reasons |
| `knowledge route --diff FILE \| --paths P ... \| --text T` | The selection and its reasons; `model_called` is always false |
| `knowledge propose --output FILE` | Writes the update proposal; audited |

`list`, `show`, `search`, `check`, `route` and `propose` accept `--as-of DATE` and
`--include-drafts` for that command only.

## Limits

- An entry file is at most 32,000 bytes and a manifest 16,000 bytes; a pack holds at most 1,000
  entries and 4,000,000 bytes; a layer at most 64 packs.
- An entry has at most 16 sources and 64 triggers of each kind; a trace keeps at most 8 reasons
  per entry, while the score counts every match.
- The block never exceeds `budget_chars` characters, nor the bytes the packet limit leaves after the
  changed files.

The built-in `example` pack is synthetic: its entries are drafts with made-up triggers, so it is
never chosen for a real review. Copy it to start a pack of your own; the US packs above show
full entries.
