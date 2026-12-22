# Project Notes Schema Specification

- **Status:** ready
- **Version:** `project-notes/v4`
- **Date:** 2026-12-23
- **Governing directory:** `.agents/notes/{implemented,deprecated,fixed,rejected,proposed,archived}/`
- **Consumers:** `writing-project-notes`, `retrieving-project-notes`, `scripts/scan_notes.py`, `init-agent-harness`
- **Companion:** [`docs/state-lifecycle.md`](./state-lifecycle.md) — defines the flow that produces these notes

## Purpose and scope

A **project note** is a durable, retrievable record of project knowledge. It is
normally a record of *concluded* knowledge — but one type, `proposal`, records an
idea that is still open, deliberately kept so it is not lost between sessions.
This document fixes the frontmatter schema and filename every note must satisfy.
"Fixed" here means:

1. **Stable and versioned** — every note carries a schema version; the schema
   evolves only by a documented version bump, never silently.
2. **Machine-checkable** — the constraints in [Conformance](#conformance) map to
   assertions a tool can run over the notes tree.
3. **Single source of truth** — writing and retrieval behavior must not
   contradict this document.

This schema governs a note's **frontmatter and filename**. Body structure
belongs to `writing-project-notes`, with one exception noted under
[Per-type body requirements](#per-type-body-requirements).

The six note types, their four lifecycle tracks (current-truth, open, terminal,
history), and the promotion gate that produces them are defined in
`state-lifecycle.md`; this document encodes them as fields and constraints.

One type is deliberately **not** a conclusion: `proposal` records an idea that
is still open — neither implemented nor declined. It is tracked anyway, because
an idea that only lives in a session is lost; `.agents/local/proposals/` holds
its mutable working draft, and `notes/proposed/` holds the durable, self-contained
summary of the idea.

Project notes are **tracked by git**, whereas their working sources (PRD, quality
contract, SPEC, proposal drafts) normally live in the **git-ignored**
`.agents/local/`. A note must therefore be **self-contained**: it must never cite,
link to, or otherwise reference `.agents/local/`, and any content it draws from
those working documents must be summarized in the note body. A fresh clone that
has only the tracked tree must still be able to read and trust every note.

## Canonical schema

```markdown
---
schema: project-notes/v4
type: implemented
date: 2026-09-07
topic: rag-eval
title: RAG evaluation pipeline
module: services/rag
tags: [rag, evaluation]
commits:
  - a1b2c3d add rag evaluation harness
  - 9f8e7d6 wire evaluation into CI
---
```

### Field table

| Key | Required | Type | Constraints |
|---|---|---|---|
| `schema` | yes | string | Exactly `project-notes/v4`. |
| `type` | yes | enum | One of `implemented` \| `deprecated` \| `fixed` \| `proposal` \| `rejected` \| `archived`. **Must equal the canonical directory for that type** per [Type and directory](#type-and-directory) — for every type except `proposal` that is the type name itself. |
| `date` | yes | date | ISO `YYYY-MM-DD`, the date the note was written. **Must equal the filename date prefix.** |
| `topic` | yes | slug | `[a-z0-9]+(-[a-z0-9]+)*`. **Must equal the filename suffix.** |
| `title` | yes | string | Human-readable one-liner, single line. Free case/punctuation — for reading, not matching. |
| `module` | optional | string | Repo-relative path of the code area touched (no leading `./`). Omit when no single area applies. |
| `tags` | optional | list | Flow `[a, b]` or block list of lowercase `[a-z0-9-]` identifiers. Omit when empty. |
| `sources` | optional | mapping | Allowed keys: `prd`, `quality_contract`, `spec`, `proposal`. Values are repo-relative paths to **git-tracked** files only. Never point at `.agents/local/` or any untracked/ignored path: a source that lives only in `.agents/local/` is **not** recorded in `sources` — summarize its content in the note body instead, and omit the key. Never fabricate a path or a source. |
| `commits` | conditional | list | The change set: **one line per relevant commit**, each `"<hash> <subject>"`. Hash is 7–40 hex chars. **Required** for `implemented`, `deprecated`, `fixed`; absent for `rejected` and `proposal` (no code to cite); optional for `archived`. See [Change set](#change-set). |
| `updated` | optional | date | ISO `YYYY-MM-DD`. Last time this note was **maintained** to stay current — applies to current-truth notes (`implemented`, `deprecated`, `fixed`) and to `proposal` while the idea is still open. Omit when never revised. |

Unknown top-level keys are not part of v4, but they do **not** make a note
structurally non-conformant: readers must tolerate and ignore them, and a
conformance checker reports them as a lint warning — a signal to run the
[versioning policy](#versioning-and-migration), not a failure. There is no
free-form escape hatch: if a note needs more, that is a schema version
question, not a one-off field.

### Type and directory

The canonical mapping is fixed — it is part of the schema, not a per-repo choice:

| `type` | Directory |
|---|---|
| `implemented` | `notes/implemented/` |
| `deprecated` | `notes/deprecated/` |
| `fixed` | `notes/fixed/` |
| `rejected` | `notes/rejected/` |
| `proposal` | **`notes/proposed/`** |
| `archived` | `notes/archived/` |

`proposal` is the one type whose directory name differs from its `type` value:
the type is what the note *is* (an idea, a proposal), the directory is the state
it is in (proposed, i.e. open). A `proposal` note filed under `proposals/` is
mis-filed, exactly like a `fixed` note under `implemented/`.

### Semantics per track

`type` carries two axes at once — *which track* the note belongs to, and *what
it states*. The track determines whether the note is maintained:

| Track | Types | Maintained in step with the code? |
|---|---|---|
| current-truth | `implemented`, `deprecated`, `fixed` | **yes** — updated in place, one note per live feature |
| open | `proposal` | **yes, while pending** — the idea is refined in place until it concludes; no code exists yet |
| history | `archived` | **no** — a frozen snapshot, never revised to match the code |
| terminal | `rejected` | no — decided once, then static |

| `type` | Meaning |
|---|---|
| `implemented` | The feature is live in the code right now. |
| `deprecated` | Was implemented, since removed or superseded. The removal commit is in the change set. |
| `fixed` | A reported defect is repaired in the code. |
| `rejected` | A proposal was explicitly declined. No code exists for it. |
| `proposal` | A **new idea for this project, still open** — not implemented and not declined. No code exists for it yet. |
| `archived` | A step in how the repo reached its current shape — for AGENT recall only, not a statement about present code. |

A current-truth note is the **present-tense snapshot** of one thing in the code;
when the code evolves, the note is updated in place (`updated:` is set) rather
than forked into a new file. Its evolution history is carried by `commits`, not
by one file per version.

An open note (`proposal`) is the present-tense statement of an idea: while it is
pending it is revised in place (`updated:` is set) as the idea is refined. It
leaves the open track when it concludes, and the move is the *only* legal way to
retype a note: adopted and built → `implemented`; explicitly declined →
`rejected`. Nothing is "left over" in `proposed/` once a decision exists,
because the folder means *still open*, not *once proposed*. A proposal whose
decision is genuinely still pending stays `proposal` — that is the record, not
a gap.

## Change set

`commits` records **every commit relevant to this note's conclusion, one line
per change** — not merely the newest commit:

```yaml
commits:
  - a1b2c3d add rag evaluation harness
  - 9f8e7d6 wire evaluation into CI
  - 3c4d5e6 remove legacy scorer   # for a deprecated note: the removal commit
```

- Format per line: `<hash> <subject>`; hash 7–40 hex characters, then one space,
  then the commit subject.
- Required for `implemented`, `deprecated`, `fixed`: these conclude a change that
  exists in the repository, so the change must be committed. Uncommitted work has
  not passed the promotion gate — commit first, then file the note.
- `rejected` and `proposal` have no code change to cite, so `commits` is absent.
  (A decline that *did* land a revert commit may record it, but that is the
  exception.) A proposal that later becomes `implemented` gains the change set
  from its conclusion.
- `archived` may cite the commits that constitute the step it records; optional.

**Never fabricate a hash.** A note whose change set cannot be determined is
filed with `commits` absent and flagged for backfill, not invented.

## Filename convention

```
<date>-<topic>.md      e.g. 2026-09-07-rag-eval.md
```

- `date` equals frontmatter `date`; `topic` equals frontmatter `topic`.
- The filename date is authoritative for ordering; frontmatter `date` is the
  fallback for files that do not follow the convention (tolerated by readers,
  but not a conformant note).
- Never silently overwrite an existing note for the same topic: write a new dated
  note, or supersede explicitly only when the new note clearly replaces the old
  and the user wants the history replaced.

## Per-type body requirements

Body structure is the writing skill's concern, with two rules the schema
depends on:

1. **Every note is self-contained.** A note is tracked by git; `.agents/local/` is
   not. The note must carry the distilled content it relies on — the problem,
   requirements, key decisions, invariants, options, and open questions — rather
   than pointing a reader at untracked working documents. It must never contain
   a path, link, or citation into `.agents/local/` (frontmatter or body).
2. **`rejected` and `proposal` notes are self-sufficient in the stronger sense.**
   There is no code to fall back on, so the note itself must carry the idea (what
   is proposed, the problem it solves, the alternatives, the open questions) or,
   for a rejection, the proposal and the decisive reason. The mutable proposal
   draft stays in the untracked `.agents/local/proposals/`; the tracked note is
   its summary and never points back at the draft.

`implemented`/`deprecated`/`fixed` notes similarly summarize the relevant
content of their PRD / quality contract / SPEC; they may cite tracked code,
commits, and other git-tracked documents, since those survive a fresh clone.

## Conformance

A note conforms to `project-notes/v4` iff every check below passes.

| # | Check |
|---|---|
| C1 | Path is `notes-root/<type>/<date>-<topic>.md` — three fixed segments. |
| C2 | Frontmatter parses as YAML. |
| C3 | Required keys present: `schema`, `type`, `date`, `topic`, `title`. |
| C4 | `type` ∈ {`implemented`, `deprecated`, `fixed`, `proposal`, `rejected`, `archived`} **and** equals the canonical directory for that type (`proposal` → `proposed/`, all others → the type name). |
| C5 | `date` matches `^\d{4}-\d{2}-\d{2}$` and equals the filename date prefix. |
| C6 | `topic` matches `^[a-z0-9]+(-[a-z0-9]+)*$` and equals the filename suffix. |
| C7 | `title` is a single line. |
| C8 | `tags` is a list of `[a-z0-9-]` identifiers, or absent. |
| C9 | Every present `sources` key ∈ {`prd`, `quality_contract`, `spec`, `proposal`} and its value is a repo-relative path to a file that exists and is **tracked by git** — never inside `.agents/local/` or another ignored/untracked path. |
| C10 | No top-level keys outside the schema (**warn** — tolerated, not fatal). |
| C11 | `schema` is exactly `project-notes/v4`. |
| C12 | `commits`, when present, is a list of lines matching `^[0-9a-f]{7,40} .+$`; it is **present** for `implemented`/`deprecated`/`fixed` and absent for `proposal`. |
| C13 | `updated`, when present, matches `^\d{4}-\d{2}-\d{2}$` and the note's `type` is maintainable (`implemented`, `deprecated`, `fixed`, `proposal`). |
| C14 | The note (frontmatter and body) contains no reference to `.agents/local/` and no link to an untracked/ignored file; working-doc content it relies on is summarized in the note body. |

C4 is load-bearing: a note whose `type` disagrees with its canonical folder is
mis-filed and must be **moved**, never edited in place to fake conformance. The
single allowed retype-and-move is a `proposal` concluding into `implemented` or
`rejected` (see [Semantics per track](#semantics-per-track)).

## Versioning

The schema version is `project-notes/<n>`. Current: **v4**.

- **Additive change** (a new optional key; a value old readers ignore): may keep
  the version when it cannot mislead an older reader. Bump if in doubt.
- **Breaking change** (rename, removal, or repurposing of a key; a new/changed
  `type` vocabulary; a tightened constraint existing notes could violate): new
  version, shipped with an explicit migration note, and this document updated
  **before** writers emit the new version.
- **Invariant across versions:** the folder layout, the type→directory mapping
  (C4), and the filename convention are permanent. Retrieval must keep working
  across versions without reading bodies.
- Old notes never need rewriting to stay *readable*: readers tolerate missing and
  unknown keys. Migration is about *conformance*, not readability.

## Migration: v3 → v4 (one-time)

v4 makes the git-tracking boundary explicit: a tracked note must never reference
`.agents/local/` (which is untracked and disposable) and instead must summarize
the working-document content it relies on in its own body. `sources`, when
present, may name only git-tracked files. This tightens constraints that v3 notes
and the v3 examples could violate, so the version bumps.

Steps, in order:

1. **Remove local references.** In every v3 note, find every reference to
   `.agents/local/` — `sources` values, body links, and prose paths. Delete the
   `sources` keys whose values point there (or at any other untracked/ignored
   path); omit the whole `sources` field if no tracked source remains.
2. **Move the knowledge into the note.** Before deleting a reference, summarize
   the source document's relevant content — requirements, decisions, invariants,
   options, open questions — into the note body, so the note stands alone once
   `.agents/local/` is gone. If the working doc no longer exists, rely on the
   note body and the tracked code; never fabricate source content.
3. **Set `schema: project-notes/v4`** on every note. No files move: folders,
   types, dates, topics, and change sets are unchanged.
4. **Re-verify C9 and C14.** Any remaining `.agents/local/` path, or `sources`
   entry pointing at an untracked file, fails conformance.

Readers must keep accepting `project-notes/v2` and `project-notes/v3` notes for
readability; the version check is about conformance, not readability.

## Migration: v2 → v3 (one-time)

v3 adds one type, `proposal`, filed in `notes/proposed/`, plus its
`sources.proposal` key and the rule that `proposal` carries no `commits` and
tolerates `updated` while open. Adding a `type` value is breaking under the
policy above, so the version bumps even though no existing note is structurally
invalid.

Steps, in order:

1. **Scaffold** `notes/proposed/` (with a `.gitkeep`) and `.agents/local/proposals/`
   (git-ignored, scaffold only).
2. **Set `schema: project-notes/v3`** on every note. No other field changes: v2
   notes keep their type, folder, date, topic, and change set as-is.
3. **Re-verify C4**: every `proposed/` file must carry `type: proposal`; no note
   moves because of this migration.
4. **Leave open ideas in `.agents/local/` alone** until someone explicitly keeps
   one — a draft proposal is not automatically promoted by this migration.

Then run the v3 → v4 migration above so migrated notes conform to the current
schema.

Readers must keep accepting `project-notes/v2` notes for readability; the
version check is about conformance, not readability.

## Migration: v1 → v2 (one-time)

v1 used a three-type vocabulary (`archived` / `fixed` / `rejected`) in which
`archived` meant "implemented". v2 replaces it with five types, redefines
`archived` as the history track, and adds the change set. This is breaking.

> **This repository currently has no notes** — only the note-writing scaffolding — so
> the migration below applies to repositories that already adopted v1, and to
> notes written before this document existed.

Steps, in order:

1. **Retype and move v1 `archived` notes** → `implemented/`, setting
   `type: implemented`. Their content means "this was implemented"; under v2
   that is `implemented`, not `archived`. `archived/` starts empty as the
   history track.
   *(Alternative, if a repo wants its old `archived` notes treated as history
   rather than as live features: leave them in place and set only `schema:
   project-notes/v2`. Pick one and apply it uniformly — do not decide per note.)*
2. **Keep `fixed` and `rejected`** in place; only add `schema`.
3. **Set `schema: project-notes/v2`** on every migrated note.
4. **Backfill `commits`** for current-truth notes from `git log` (match by
   `module`, `topic`, and the entry points named in the body). Where the change
   set cannot be determined, leave `commits` absent and record the note in a
   migration report for backfill — **never fabricate a hash**.
5. **Re-verify C4–C6** (type↔folder, filename↔date/topic) after every move; a
   move that desynchronizes filename and frontmatter is a broken migration.
6. **Scaffold the new directories** — add `implemented/` and `deprecated/` (with
   `.gitkeep`) to the notes tree; they do not exist under v1.

After migration, run the conformance checks over the tree; remaining failures
should be only missing `commits` backfills.

## Out of scope for v4 (future extension candidates)

Each would be a *versioned* addition, not a one-off field:

- **`supersedes` / note-to-note relations** — only needed if the "one
  current-truth note per live feature, updated in place" assumption is ever
  replaced by appending a new note per evolution.
- **Proposal metadata beyond the note's summary** — e.g. the decision owner, a
  target milestone, or a `priority`. The open track records the idea; a
  roadmap/backlog is a different artifact.
- **Author / agent attribution** — who concluded the work.
- **Verification status** — whether a current-truth note's conclusion has been
  re-checked against the code recently.
- **Non-outcome project knowledge** — durable facts, conventions, and decisions
  that are not records of a single concluded item. A different note family with
  its own version (e.g. `project-knowledge/v1`), not an extension of
  `project-notes`.

## Consumers of this spec

| Consumer | Obligation |
|---|---|
| `writing-project-notes` skill | Emit only conformant v4 notes; file by `type` (canonical directory); summarize working-doc content in the note body; never reference `.agents/local/`; record the change set; omit sources that are not git-tracked; make `rejected` and `proposal` notes self-sufficient. |
| `retrieving-project-notes` skill + `scan_notes.py` | Read the frontmatter fields; treat C4 as the type→directory invariant; filter on the six-type vocabulary; tolerate unknown keys. |
| `init-agent-harness` | Scaffold all six directories (including `proposed/` and `.agents/local/proposals/`) and reference this schema as the notes contract. |

Changes to the skills or scanner that alter note structure are changes to this
schema and must go through the versioning policy above.
