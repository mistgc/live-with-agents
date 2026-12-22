---
name: writing-project-notes
description: Use when a project's knowledge should be kept as a retrievable note — after a feature is implemented in the code (implemented), after a feature is removed or superseded (deprecated), after a reported defect is fixed (fixed), after a proposed design or implementation was explicitly declined (rejected), when a new idea for the project should be recorded while still open (proposal), or when a step in how the repo reached its current shape should be snapshotted for AGENT recall (archived). Triggers when asked to write/archive/save a project note, record this feature/bug/rejection/history, or note down an idea/proposal for later. Collects the surrounding context, locates the requirement's PRD, quality contract, SPEC, and proposal documents, summarizes them into the self-contained note body without referencing .agents/local/, records the change set of relevant commits, and writes one Markdown note with YAML frontmatter into the repo's notes directory.
---

# Writing Project Notes

## Overview

A **project note** is a durable, retrievable record of project knowledge. Most
notes record *concluded* work: once a requirement's documents have been
implemented in the code (or a defect fixed, a proposal declined, a feature
removed, a step worth keeping happened), the working conversation would
otherwise evaporate — later sessions would re-derive the intent from scratch.
A note distills what happened so a future agent can reconstruct *why the repo is
the way it is* without replaying the history.

One type is the exception: a **`proposal`** records a new idea that is *still
open* — not built, not declined. It is tracked so the idea survives the session
that produced it; when it later concludes, the note is retyped and moved.

Notes live under `.agents/notes/`, split into **six types on four semantic
tracks** (see `docs/state-lifecycle.md`):

| `type` | Directory | Track | Meaning | Syncs with code? |
|---|---|---|---|---|
| `implemented` | `notes/implemented/` | current-truth | The feature is live in the code right now | yes |
| `deprecated` | `notes/deprecated/` | current-truth | Was implemented, since removed / superseded | yes |
| `fixed` | `notes/fixed/` | current-truth | A reported defect is repaired | yes |
| `proposal` | `notes/proposed/` | open | A new idea for the project, still undecided | yes, while pending |
| `rejected` | `notes/rejected/` | terminal | A proposal was explicitly declined | no |
| `archived` | `notes/archived/` | history | A step in how the repo got here — AGENT recall only | no |

The **track decides whether a note is maintained**: current-truth notes are kept
in step with the code, the open note is revised while pending, and history /
terminal notes are frozen. This distinction governs when each type is written and
whether a note is later updated.

Each note has two retrieval surfaces:

1. A **filename** `yyyy-mm-dd-topic.md` — chronological and keyword-searchable.
2. A **YAML frontmatter** block with normalized keys (`schema`, `type`, `date`,
   `topic`, `title`, `module`, `tags`, `sources`, `commits`, `updated`) for
   structured lookup.

The note body is a **self-contained distillation, not a copy**: it summarizes
the PRD / quality-contract / SPEC documents (or the proposal draft) and the
actual code outcome in its own words. Notes are tracked by git while
`.agents/local/` is not, so a note must **never** link to or cite a path under
`.agents/local/`: everything a future reader needs from the working docs must be
summarized into the note itself. **The schema version is `project-notes/v4`** —
every note carries `schema: project-notes/v4`, and the frontmatter must conform
to `docs/project-notes-schema.md`.

## Note types (auto-classified)

The type is **decided by this skill**, not copied blindly from a prompt — it is
determined by comparing the collected context with the current state of the code:

| Type | Conclusion condition | Written when |
|---|---|---|
| `implemented` | The requirement (per its PRD / contract / SPEC) is now in the code, **and still is**. | Feature built and live. |
| `deprecated` | The code no longer contains the feature that an `implemented` note (or old `archived` note) described. | Feature removed / superseded — record the removal commit. |
| `fixed` | A reported defect is repaired in the code. | Bug verified fixed. |
| `proposal` | A new idea for this project is raised and worth keeping — **not** built and **not** declined. | User asks to record an idea, or a proposal is raised that should survive the session. |
| `rejected` | A proposed design or implementation was explicitly declined. | Explicit "no" — never absence of implementation. |
| `archived` | A step worth remembering happened — implemented / deprecated / fixed / proposal / rejected, **or a pure history milestone**. | Any conclusion, or a notable turning point. |

`implemented`/`deprecated`/`fixed` are written only when the outcome is
**visible in the code** — never from a claim alone. `proposal` is the one type
written **before** any code exists: it records an idea the user wants tracked
while it is still open, and it never claims the idea was accepted. `rejected`
requires explicit evidence of the decline (a user decision, a closed/rejected PR,
a revert). `archived` snapshots how the repo reached its current shape — it is
**not** kept in sync with the code afterwards, and is **not** to be used to
infer the current state of the code (that is what the current-truth types are
for).

A `proposal` is **open until it concludes**, and conclusion means retype-and-move:
adopted and built → `implemented` (with the change set); explicitly declined →
`rejected` (with the reason). Still undecided stays `proposal` — that is not a
gap, it is the state the folder records.

If the conclusion of the work sits in a prior session, reconstruct the class
from the repo: `git log` for the landing commit, the presence/absence of the
modules named in the docs, and any notes already filed.

## When to Use

- A feature that went through PRD / quality-contract / SPEC documents has just
  been **implemented** — file it under `implemented` before the detail fades.
- A feature was **removed or superseded** in the code — file the removal under
  `deprecated`, recording the removal commit.
- A **bug was fixed** — file the defect + root cause + fix under `fixed`.
- A **new idea** should be recorded while it is still open — file it under
  `proposal`, summarizing its draft from `.agents/local/proposals/` in the note
  body (never linking to the draft).
- A design or implementation was **explicitly declined** — file the proposal +
  reason under `rejected` (retype-and-move the `proposal` note if one exists).
- A milestone worth remembering happened, or the user asks to snapshot history —
  file under `archived`.
- The user explicitly asks to write / archive / save a project note for a
  context, requirement, or feature — with or without naming the type.

**When not to use:** the work is still in progress and has no decided shape
*and* no one asked to keep the idea (a half-formed thought belongs in the
conversation, not in a note — though `proposal` exists precisely for ideas that
should be kept before they are decided); the feature was implemented with no
surrounding documents or conversation worth preserving (nothing to distill — a
note would duplicate the code); the user only wants a summary *now* with no
intent to store it; or the deliverable is a new PRD/SPEC/quality contract (write
that instead — this skill records, it does not author requirements).

## Where the notes live

A note's class determines its folder:

```
<repo>/.agents/notes/
├── implemented/   # feature live in the code
├── deprecated/    # feature removed / superseded
├── fixed/         # resolved defects
├── proposed/      # OPEN ideas — type `proposal` (type proposal → folder proposed/)
├── rejected/      # declined proposals
└── archived/      # history: how the repo got here (AGENT recall)
```

Two names must not be confused: the **type** is `proposal`, its **directory** is
`notes/proposed/`. The mutable working draft stays in the git-ignored
`.agents/local/proposals/`; the tracked note is a self-contained summary of the
idea, not a pointer to the draft.

- **Repo runs the `.agents/notes/` convention** (set up by
  `init-agent-harness`) → file into the matching subfolder. A `proposal` goes to
  `notes/proposed/`.
- **An AGENTS.md or the user names a different notes location** → file there,
  keeping the six-subfolder split (or the user's existing split).
- **No convention exists** → default to `.agents/notes/…` and create it,
  mirroring the harness. If creating directories would surprise the user (e.g.
  they want notes only in `docs/`), ask before writing.

**Naming:** `yyyy-mm-dd-topic.md`, where the date is the ISO date the note is
written and `topic` is a short dash-joined slug of the requirement (e.g.
`2026-09-07-rag-eval.md`). Never overwrite an existing note silently: if a note
for the same topic already exists, write a new dated one rather than clobbering
history, unless the new note clearly supersedes the old one and the user wants
it replaced.

## Steps

1. **Collect context.** Gather what makes the requirement identifiable: the goal
   and scope, whether it was a feature, a defect, a proposal, or a rejection,
   the module/entry points it touched, any decisions and their reasons, and
   how/when it concluded — or, for a proposal, why it is worth keeping while
   still open. If invoked retroactively with no live conversation, mine
   `git log` and recent notes for the feature's commits and build the context
   from them.

2. **Locate the requirement's documents.** Find the documents that correspond to
   this context — every one may be absent, and that is fine:
   - **PRD** — what the requirement wanted and why.
   - **Quality contract** — the module's preconditions / postconditions /
     invariants (produced by the `writing-quality-contract` skill).
   - **SPEC** — how it was to be built.
   - **Proposal draft** — the idea's working doc under
     `.agents/local/proposals/` (`<datetime>-<topic>.md`): problem statement,
     options weighed, expected impact, open questions.
   Search likely homes: `.agents/local/` (`prd/`, `specs/`, `proposals/`, plus
   wherever contracts were stored), `docs/`, the repo's `notes/` folders, and any
   paths already named in the conversation. Match by topic slug, date window, and
   by module/function names appearing both in the docs and the context. **Do not
   invent a document** — if a PRD, contract, SPEC, or proposal draft cannot be
   found, say so in the note's source summary rather than fabricating one.
   Working docs under `.agents/local/` are material to read and summarize while
   writing the note; never copy their paths into the note. Only a source file
   that is itself git-tracked may be named in `sources`.

3. **Collect the change set.** Run `git log` over the module/paths the work
   touched and identify **every commit relevant to this conclusion — one per
   line**, not just the newest:
   - `implemented` — the commit(s) that built the feature.
   - `deprecated` — the commit(s) that removed / superseded it.
   - `fixed` — the commit(s) that repaired the defect.
   - `archived` — the commit(s) that constitute the milestone (optional).
   - `proposal` — **none**: there is no code yet, so `commits` is absent. The
     change set arrives later, when the proposal concludes as `implemented`.
   Format each as `<hash> <subject>` (hash 7–40 hex, then the subject). **Never
   fabricate a hash** — if the change set cannot be determined, leave `commits`
   absent and say so.

4. **Classify against the code.** Decide the type (decision table above).
   Verify the outcome in the repo: grep for the named entry points/modules;
   confirm the feature still exists (`implemented`) or no longer exists
   (`deprecated`); confirm the fix exists (`git log -S` or `git log -- <path>`);
   confirm the decline. A **`proposal`** is the exception that is classified by
   the idea's state, not the code: no implementation exists *and* no explicit
   decline exists, and the idea is worth keeping. Reconcile any mismatch — if the
   docs describe a feature the code does not have, it is **deprecated** (removed)
   or **not implemented** (never built); if they describe an idea nobody has
   decided on, that is a **`proposal`** if it is worth keeping (and no note at all
   if it was never more than a passing thought) — say so instead of forcing a
   classification.

5. **Check for an existing note.** Skim `.agents/notes/` filenames for the same
   topic. A current-truth feature keeps **one** `implemented` note; if the code
   evolved, update that note in place rather than forking it. A `proposal` that
   was already recorded is revised in place while it stays open (`updated:`). If
   an open proposal has now concluded, **retype and move it** — `implemented`
   (with the change set) if adopted and built, `rejected` (with the decisive
   reason) if declined — do not leave it in `proposed/` and do not duplicate it
   with a second note. If a feature moved to `deprecated`, the old `implemented`
   note may be left as-is (history) or marked — prefer writing the new
   `deprecated` note and, if the feature is now gone, not keeping a live
   `implemented` claim for it.

6. **Summarize into the note body.** Combine the PRD, quality contract, and
   SPEC (or proposal draft) with the actual code outcome into the template
   below. Keep it a distillation, not a copy, but make it **self-contained**:
   `.agents/local/` is untracked and disposable, so never reference or link a
   `.agents/local/` path anywhere in the note. Summarize the requirements,
   decisions, invariants, options, and open questions a future reader needs.
   **`rejected` and `proposal` notes must be self-sufficient** — with no code to
   fall back on, record the idea, the problem it solves, the alternatives
   considered, the expected impact, and the open questions (or, for `rejected`,
   the decisive reason) in the body itself; do not point at the proposal draft.

7. **Write the note.** Save it to `<folder>/<date>-<topic>.md`. Check the
   frontmatter while writing: `type` equals the canonical directory for that
   type (`proposal` → `proposed/`), every required key is present, any `sources`
   value points to an existing git-tracked file, `commits` lines are real
   `<hash> <subject>` entries (absent for `proposal`), and the body names the
   module/entry points a future agent would grep for.

8. **Verify self-containment after writing.** Always re-read the saved file and
   run this check before reporting completion:
   - **No `.agents/local/` references:** search the entire note — frontmatter
     and body — for `.agents/local` (for example
     `grep -n '\.agents/local' <note-path>`). There must be **zero** matches:
     no paths, links, citations, or prose mentions.
   - **No untracked sources:** if `sources` is present, confirm every value is an
     existing file tracked by git (for example
     `git ls-files --error-unmatch <path>`) — never `.agents/local/` or any
     ignored/untracked path.
   - **Truly self-contained:** reading only the saved note, can someone in a
     fresh clone (with no access to `.agents/local/`) still understand the
     problem, requirements, key decisions and invariants, alternatives and open
     questions, and what actually happened? `proposal` and `rejected` notes must
     carry the idea and its open questions or decisive reason entirely in the
     note body. If a needed detail exists only in a working doc, summarize it
     into the note now.
   - After fixing anything, re-run the `.agents/local` search and the
     fresh-clone read-through. Do not report the note as complete unless the
     check passes.

## Note schema

The canonical schema is `docs/project-notes-schema.md`. Frontmatter keys in
brief:

```yaml
---
schema: project-notes/v4
type: implemented          # implemented|deprecated|fixed|proposal|rejected|archived — must equal the canonical directory
    # (proposal is filed in notes/proposed/)
date: 2026-09-07            # ISO date written; equals the filename date
topic: rag-eval            # slug that names the filename
title: RAG evaluation pipeline   # human-readable one-liner
module: services/rag       # code area touched (repo-relative)
tags: [rag, evaluation]    # search keywords
commits:                   # change set: one line per relevant commit (absent for proposal)
  - a1b2c3d add rag evaluation harness
  - 9f8e7d6 wire evaluation into CI
updated: 2026-09-07         # optional; last maintenance for current-truth notes and open proposals
---
```

- `type` must equal the canonical directory for that type — `proposal` goes in
  `proposed/`, every other type in the folder named after it.
- `date` = filename date; `topic` = filename suffix.
- `sources` is optional, and may name only files **tracked by git** (keys:
  `prd`, `quality_contract`, `spec`, `proposal`). A working doc that lives only
  in `.agents/local/` is never recorded there — summarize its content in the
  note body and omit the key.
- `commits` is **required for `implemented`/`deprecated`/`fixed`**; absent for
  `rejected` and `proposal` (no code to cite); optional for `archived`.
- `updated` applies to current-truth notes and to a `proposal` still open.
- Unknown keys are tolerated by readers but not part of v4.

## Template

```markdown
---
<frontmatter per the schema above>
---

# <Title> — <Implemented | Deprecated | Fixed | Proposal | Rejected | Archived>

## Outcome
One or two lines: what the repo now reflects, and why this note is classified
as it is. For `deprecated`, name the removal. For `proposal`, state the idea and
that it is still open (not accepted, not built). For `rejected`, state the
proposal and the decisive reason.

## Context
The requirement in a few lines — what was wanted and by whom, what problem it
solved. Summarize from the working docs; do not link to `.agents/local/`.

## Source summary
Summarize what each source specified so the note stands alone without the
untracked working docs. Write "none found" when a source was absent — never
fabricate a path or a document.

| Document | What it specified |
|---|---|
| PRD | <problem, goals, scope — summarized> |
| Quality contract | <preconditions / postconditions / invariants — summarized> |
| SPEC | <how it was to be built — summarized> |
| Proposal draft | <the idea's problem, options, and open questions — summarized> |

## What actually happened
How the code, fix, removal, or decision differs from — or matches — the
documents. For `implemented`/`deprecated`/`fixed`, name the module and entry
points and the change set commits. For `proposal`, say plainly that nothing is
implemented yet and name what would change if it were adopted.

## Worth remembering
The non-obvious bits a future session would otherwise re-derive: design
deviations from the SPEC, contract clauses that surprised implementers, root
cause of the defect, why the rejected option was refused. Reference code by
`file:line` or function name.
```

Keep `## Worth remembering` genuinely selective — the note's recall value is
the deviation and the *why*, not a re-statement of what the code already shows.
Never include `.agents/local/` paths or links in any section: the note is tracked
and must remain readable in a fresh clone without the working docs.

## Post-write self-containment check

The last action before reporting a note complete is the check in Step 8: re-read
the saved file, confirm a search for `.agents/local` across frontmatter and body
returns zero matches, confirm any `sources` values are git-tracked files, and
confirm a fresh-clone reader could understand the note without any working docs.
If the check fails, fix the note in place and re-run the check.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Writing a note while the work is still in progress | Only file when the outcome is visible in the code (`implemented`/`deprecated`/`fixed`), on explicit decline (`rejected`), or when an open idea is deliberately kept (`proposal`), or a real milestone (`archived`) |
| Treating `proposal` as an acceptance | A proposal note records an *open* idea — it never implies the idea was approved, and carries no `commits` |
| Filing a `proposal` under `proposed/` but typing it `proposed` | The type is `proposal`; only the directory is `proposed/` |
| Leaving a concluded idea in `proposed/` | Retype-and-move on conclusion: `implemented` (with change set) or `rejected` (with reason) |
| Duplicating a proposal as a fresh `implemented` note | Retype and move the existing proposal note so idea and outcome stay one record |
| Letting the user or a prompt pick the type | The type is **auto-classified** by comparing context with the code (decision table above) |
| Using `archived` to mean "implemented" | Under v4, `archived` is the history track — implemented work goes in `implemented/` |
| Confusing current-truth vs history types | `implemented`/`deprecated`/`fixed` describe present code and must sync; `archived` is a frozen snapshot, never used to infer current state |
| Classifying from a claim without checking the code | Grep for the named modules/entry points, check `git log` — reconcile mismatches before writing |
| Recording only the newest commit | `commits` is a change set — every relevant commit, one per line |
| Fabricating a hash | Never invent a commit; leave `commits` absent and flag for backfill |
| Referencing or linking `.agents/local/...` from a tracked note | Notes are tracked, `.agents/local/` is not — summarize the relevant content in the note body; never put local paths in the text or `sources` |
| Skipping the post-write check | Always run Step 8 on the saved file: zero `.agents/local` matches, only git-tracked `sources`, and all needed context summarized in the note itself |
| Putting an untracked source path in `sources` | `sources` accepts only existing git-tracked files; omit local working-doc paths and summarize their content instead |
| Copying the PRD/SPEC into the note | Distill — the note is a self-contained summary; keep it concise rather than pasting the source doc |
| Fabricating a missing PRD/contract/SPEC | Write "none found" in the source summary; never invent a document or path |
| Writing a `rejected` note that is not self-sufficient | No code backs a rejection — carry the proposal and decisive reason in the note body; never link `.agents/local/` |
| Writing a `proposal` note that is not self-sufficient | No code backs an open idea — record the proposal, the problem, the alternatives, and the open questions in the note without pointing at the draft |
| `type` and destination folder disagreeing | Frontmatter `type` must equal the canonical directory — remember `proposal` → `proposed/` |
| Filename with no date, or topic that doesn't match the frontmatter | `yyyy-mm-dd-topic.md` with `topic` matching the frontmatter `topic` |
| Silently overwriting an older note for the same topic | Write a new dated note (supersede explicitly if needed), don't clobber history |
| Forking a current-truth note on every code change | Keep one `implemented` note per live feature, update in place, set `updated:` |
| Forgetting the open track when classifying | No code + no explicit decline + worth keeping = `proposal`, not a skipped note |
| Inconsistent YAML keys across notes | Every note uses the v4 schema — identical keys make cross-note retrieval reliable |
