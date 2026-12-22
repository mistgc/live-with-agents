# Project Knowledge State Lifecycle

- **Status:** ready
- **Date:** 2026-12-23
- **Related:** [`docs/project-notes-schema.md`](./project-notes-schema.md)
- **Governing directories:** `.agents/local/`, `.agents/notes/`

## Purpose

This document defines **how project knowledge moves** through the agent harness:
where it originates, what triggers its conclusion, and where each conclusion is
filed. It is the companion to the note *schema* — the schema fixes the shape of
a note, this document fixes the *flow* that produces it.

## Two storage regions

Project knowledge has exactly two homes, split by whether the work is settled:

| Region | Tracked by git | Mutability | Holds |
|---|---|---|---|
| `.agents/local/` | **no** (git-ignored) | mutable, disposable | In-flight requirement docs (PRD / SPEC / contract) and proposal drafts under `proposals/` — the live state of work in progress |
| `.agents/notes/` | **yes** | see tracks | Durable statements, one note per feature / defect / decision / idea |

The split is the heart of the model: **mutable working docs stay out of git;
only what is worth keeping is tracked.** Nothing is promoted until it has
actually concluded — with one deliberate exception: an open idea (`proposal`) is
tracked while still undecided, because a good idea lost between sessions is a
worse failure than an idea recorded too early.

Because `.agents/notes/` is tracked and `.agents/local/` is not, a note must be
**self-contained**: it must never cite, link to, or reference `.agents/local/`.
Content that crosses the promotion gate is **summarized into the note body**, so
the note makes sense in a fresh clone where the working documents do not exist
(and after the disposable working copy is gone).

Note that `.agents/notes/` is append-only **as a record of outcomes** — an
outcome is never rewritten to fake a different one — but the current-truth notes
within it are *maintained* in step with the code (see
[Current-truth track](#current-truth-track-implemented-deprecated-fixed)), and an
open `proposal` is retyped once when it concludes. "Append-only" governs what
may be *concluded away*, not whether a live feature's note may be kept current.

## The six note types, on four tracks

Notes are filed by type, one directory per type. The types are **not** one flat
list — they split across four semantic tracks that behave differently with
respect to the code.

| `type` | Directory | Track | Meaning | Syncs with code? |
|---|---|---|---|---|
| `implemented` | `notes/implemented/` | current-truth | The feature is **live in the code right now** | **yes** |
| `deprecated` | `notes/deprecated/` | current-truth | Was implemented, since **removed / superseded** | yes |
| `fixed` | `notes/fixed/` | current-truth | A reported **defect is repaired** | yes |
| `proposal` | `notes/proposed/` | open | A **new idea for the project, still undecided** — not built, not declined | yes, while pending |
| `rejected` | `notes/rejected/` | terminal | A proposal was **explicitly declined** | no (never changes once declined) |
| `archived` | `notes/archived/` | history | A step-by-step snapshot of **how the repo got here** — for AGENT recall only | **no** |

Note that `proposal` is filed under `proposed/` — the type names what the note
is, the directory names the state it is in. The mapping is fixed in the schema.

### Current-truth track (`implemented`, `deprecated`, `fixed`)

These describe what the code **currently** is, so they must stay in step with
it. When the code changes, the corresponding note changes with it:

- A feature that is implemented stays `implemented` while it lives.
- A feature removed from the code moves to `deprecated` — and the removal
  commit is recorded in the note's commit set.
- A defect that is repaired is recorded as `fixed`.

Because they mirror the code, a current-truth note is **updated in place** as
the code evolves: one note per live feature, always the present-tense snapshot.
The *history* of that evolution is carried by the note's commit set (below),
not by keeping one file per version.

### Open track (`proposal`)

`proposal` is the one type that is **not a conclusion**: it records a new idea
for the project that has been raised and kept, but is neither built nor
decided. It exists because ideas are the cheapest thing to lose and the most
expensive thing to re-derive.

- The **mutable draft** lives in the git-ignored `.agents/local/proposals/`
  (`<datetime>-<topic>.md`) — brainstorm, trade-offs, half-formed options.
- The **durable statement** lives in `notes/proposed/<date>-<topic>.md`
  (`type: proposal`, self-contained) — problem, the proposed change, expected
  impact, open questions, summarized from the draft. It never links back to the
  draft: the tracked note must stand alone without `.agents/local/`.
- While the idea is pending, the note is **maintained in place** (`updated:`),
  because it is the current statement of the idea.

A `proposal` note leaves the open track the moment it concludes, by
**retype-and-move** — the only legal retype in the model:

- **Adopted and built** → the note becomes `implemented/` with the change set
  recorded (a fresh `implemented` note superseding the proposal is also
  acceptable; prefer retype-and-move so the idea and its outcome stay one
  record).
- **Explicitly declined** → the note becomes `rejected/`, self-sufficient, with
  the decisive reason.
- **Still undecided** → it stays `proposal`. That is not a gap; an open idea is
  exactly what `proposed/` means.

### History track (`archived`)

`archived` does **not** describe the present code and is deliberately **not**
kept in sync with it. It accumulates snapshots of how the repo reached its
current shape, so a future AGENT can reconstruct the sequence — "what was done,
in what order, and why" — without replaying old sessions.

Because it is out of sync on purpose, an `archived` note must **not** be used to
guide future work or to infer the current state of the code. For "what is true
now", read the current-truth track (or the code itself).

### Terminal type (`rejected`)

`rejected` records a proposal that was explicitly declined. It has **no code to
fall back on**, so its note must be **self-sufficient** — the proposal (problem,
options, expected impact) and the decisive reason are carried in the note body,
summarized from the untracked `.agents/local/` draft. The note never points back
at that draft, which may be gone in another clone.

The path from `proposal` to `rejected` is the normal way an idea dies: the
`proposed/` note is retyped and moved to `rejected/`, carrying the reason it was
turned down. Never leave a declined idea sitting in `proposed/` as if it were
still open.

## The promotion gate

Knowledge crosses from `.agents/local/` into `.agents/notes/` only through a
single gate: **the item is worth keeping.**

- For a feature: confirmed correct **and** implemented in the code.
- For a defect: confirmed fixed.
- For a proposal: the user explicitly asks to keep the idea, or the idea is
  raised and clearly worth tracking. This is the one gate that is **not** a
  conclusion — the note records an open state, and is retyped on conclusion.
- For a rejection: an explicit decline (a user decision, a closed/rejected PR or
  issue, a revert) — never merely the absence of implementation.

Crossing the gate does two things:

1. **Summarize the PRD / SPEC** (and quality contract, or proposal draft) into
   the note body as a **self-contained distillation** — the requirements,
   decisions, invariants, options, and open questions a future reader needs.
   Never put a `.agents/local/` path or link in the note: the note is tracked,
   the working docs are not, and the note must stand on its own in a fresh clone.
2. **Record the commit set** — every commit relevant to this change, **one line
   per change** (hash + subject). Full change history, not just the newest
   commit: this is what lets a reader trace the evolution from the note alone.
   A `proposal` has no code yet, so its gate crossing records the idea instead;
   the change set arrives with the conclusion that retypes it.

Promotion is **one-way and append-only**. The note becomes the durable,
self-contained record; the source docs remain in `.agents/local/` only as
mutable working material and may be discarded. A concluded note is never
rewritten to fake a conclusion. The open track is the only place a note is
*retyped*, and only because it held no conclusion to begin with.

## Diagram

English-only labels (safe for graphviz default fonts, which may lack CJK glyphs).

```dot
digraph project_knowledge_lifecycle {
  rankdir = LR;
  compound = true;
  graph [fontname = "Helvetica", splines = ortho, nodesep = 0.4, ranksep = 1.2];
  node  [shape = box, style = "rounded,filled", fontname = "Helvetica", fontsize = 10];
  edge  [fontname = "Helvetica", fontsize = 9, color = "#555555"];

  /* ---------- origin: working state ---------- */
  subgraph cluster_working {
    label = ".agents/local/  +  Agent Context\n(UNTRACKED · mutable · in-flight)";
    style = rounded; color = "#c9a227"; fillcolor = "#fffdf5";
    fontname = "Helvetica"; fontsize = 10;
    local [label = "PRD / SPEC / contract\nworking docs", fillcolor = "#fff3cd"];
    prop  [label = "proposal drafts\nlocal/proposals/", fillcolor = "#fff3cd"];
    ctx   [label = "Agent Context\n(conversation · decisions)", fillcolor = "#fff3cd", shape = note];
  }

  /* ---------- confirmation gate ---------- */
  gate [label = "PROMOTION GATE\nworth\nkeeping?", shape = diamond,
        style = "filled", fillcolor = "#e8eaf6"];

  /* ---------- destination: concluded state ---------- */
  subgraph cluster_notes {
    label = ".agents/notes/   (TRACKED · self-contained · outcomes never rewritten)";
    style = rounded; color = "#666666"; fillcolor = "#fafafa";
    fontname = "Helvetica"; fontsize = 10;

    subgraph cluster_sync {
      label = "current-truth track  (SYNCS with code)";
      style = rounded; color = "#2e7d32"; fillcolor = "#f4faf5";
      fontname = "Helvetica"; fontsize = 9;
      implemented [label = "implemented/\nfeature live in code", fillcolor = "#d4edda"];
      fixed       [label = "fixed/\ndefect repaired",            fillcolor = "#d4edda"];
      deprecated  [label = "deprecated/\nremoved · superseded",  fillcolor = "#f8d7da"];
    }

    rejected [label = "rejected/\nexplicitly declined\n(self-sufficient note)", fillcolor = "#e9ecef"];

    proposed [label = "proposed/\nopen idea\n(no code yet)", fillcolor = "#ffe8cc"];

    subgraph cluster_hist {
      label = "history track  (NO sync · AGENT recall only)";
      style = rounded; color = "#7a7a7a"; fillcolor = "#f7f7f7";
      fontname = "Helvetica"; fontsize = 9;
      archived [label = "archived/\nhow the repo got here\nstep by step", fillcolor = "#e2f0fb"];
    }
  }

  /* ---------- transitions ---------- */
  local -> gate [label = "summarize PRD/SPEC\ninto the note body\n+ commit hashes (h3 set)"];
  prop  -> gate [label = "idea raised\n+ kept for tracking"];
  ctx   -> gate;

  gate -> implemented [label = "feature\nconfirmed",       color = "#2e7d32", style = bold];
  gate -> fixed       [label = "defect\nconfirmed fixed",  color = "#2e7d32"];
  gate -> proposed    [label = "idea\nraised + kept",     color = "#e8590c", style = bold];
  gate -> rejected    [label = "explicitly\ndeclined",     color = "#c62828"];

  proposed -> implemented [label = "adopted\n+ built",    color = "#2e7d32", style = bold];
  proposed -> rejected    [label = "explicitly\ndeclined", color = "#c62828"];

  implemented -> deprecated [label = "removed from code\n(record removal commit)", color = "#c62828", style = bold];
  deprecated -> implemented [label = "re-introduced", style = dashed];

  implemented -> archived [style = dotted, color = "#7a7a7a"];
  fixed       -> archived [style = dotted, color = "#7a7a7a"];
  deprecated  -> archived [style = dotted, color = "#7a7a7a"];
  rejected    -> archived [style = dotted, color = "#7a7a7a"];
}
```

Render with:

```bash
dot -Tpng lifecycle.dot -o lifecycle.png
# or paste into https://dreampuf.github.io/GraphvizOnline
```

Save the `.dot` file as UTF-8 without BOM on Windows.

## Reading the diagram

- **Left (yellow)** is the only entry point: PRD/SPEC/contract and proposal
  drafts under `.agents/local/`, plus Agent Context — the conversation and
  decisions that produced them. Both feed the **promotion gate**.
- **The gate** is the keep-it step. On crossing: summarize the source docs into
  the note body (never link `.agents/local/`) and record the commit set (or, for
  an open idea, the proposal itself).
- **Right side splits by track.** Green = current-truth, kept in sync with the
  code; orange = open (`proposed/`), kept only while undecided; grey = history
  (`archived`), deliberately out of sync and for AGENT recall only. The dotted
  edges mean any settled conclusion may also contribute a step to the history
  track.
- **Orange has two exits.** An open idea is retyped and moved when it concludes
  — `implemented` if adopted and built, `rejected` if declined. It never stays
  in `proposed/` after a decision.
- `rejected` stands apart: terminal, self-sufficient, never implies anything
  about the code.

## Open point

The diagram draws `implemented` as **one note per live feature, updated in
place** as the code evolves (the evolution being carried by the commit set). The
alternative — appending a new note per evolution — would scatter one feature
across many files. The in-place reading is assumed here; if it is wrong, the
schema needs an explicit `history:` / `supersedes:` field instead.

## Relationship to the note schema

[`project-notes-schema.md`](./project-notes-schema.md) specifies the same
**six-type, four-track** vocabulary and the fixed type→directory mapping
(`proposal` → `proposed/`). The current schema is `project-notes/v4`: it builds on
v3's open track (`proposal` → `proposed/`) and requires every note to be
self-contained — no references into `.agents/local/`, summaries in the note body,
and `sources` limited to git-tracked files. The consumers —
`writing-project-notes`, `retrieving-project-notes`, `scripts/scan_notes.py`, and
`init-agent-harness` — must stay in step with this document.
