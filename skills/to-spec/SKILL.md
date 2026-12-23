---
name: to-spec
description: Use when the user wants a requirement turned into a detailed, buildable SPEC document - "to-spec", "write a spec", "turn this PRD into a spec", "把这个需求写成 SPEC", "写一份 SPEC 文档", "出份技术方案". Analyzes the full context (conversation, pasted text, attachments) and locates the reference documents behind the request - PRD, RFC, design docs, proposals, notes, quality contracts, existing specs, tickets - reading them before writing. Resolves conflicts by source precedence, labels every inference, and writes a self-contained SPEC that fixes goals, numbered testable requirements, explicit boundaries (out of scope, must-not-break, constraints), concrete deliverables, acceptance criteria, design, and open questions. Stops at the SPEC artifact and does not implement. Not for paraphrasing intent, module-level predicates, or writing the PRD itself.
---

# To Spec — Turn a Requirement into a SPEC

## Overview

A **SPEC** is the build contract for one piece of work: what will be built, how, where the edges are, and what must be true when it is done. It sits between the requirement and the code:

| Artifact | Question it answers | Relation to this skill |
|---|---|---|
| PRD | What the user needs and why | **input** — the main reference document |
| **SPEC** | **What exactly will be built, how, with which boundaries and deliverables** | **the output of this skill** |
| Quality contract | Which predicates hold for one module | narrower, module-level detail the SPEC may reference |
| Plan / tasks | In what order to execute | the SPEC's implementation section is a high-level outline, not a task list |

A SPEC is written for an implementer who has **not** seen the conversation. If they would have to ask "does this include X?" or "what does done mean?", the SPEC is incomplete.

Three things every SPEC must pin down, because they are where work silently goes wrong:

1. **Sources** — which documents the requirement came from, and which source won where they disagreed.
2. **Boundaries** — what is in, what is explicitly out, what must not break, what constraints bind.
3. **Deliverables and acceptance** — the concrete artifacts to produce, each with a checkable done condition.

## When to Use

- The user invokes `to-spec`, or asks to write / draft / produce a SPEC, technical spec, design spec, or detailed implementation spec: "write a spec for this", "把这个需求写成 SPEC", "把这份 PRD 转成技术方案".
- A PRD, proposal, ticket, or requirement exists — in the context or in the repo — and the next step is to make it buildable.
- Before starting non-trivial implementation, when scope, deliverables, or acceptance are not yet written down.
- If the request's intent itself is still murky, align on it first (`restate`), then write the SPEC.

**When not to use:**

- A one-liner with an obvious boundary and no design decisions — do the work, or say it is trivial; a SPEC here is ceremony.
- The user wants their intent played back in a few lines (`restate`), a module's pre/post/invariant predicates (`writing-quality-contract`), or a PRD written or edited (that is an input, not this artifact).
- The user only asks a question about an existing SPEC — read it and answer; revise only when asked.
- **This skill authors the SPEC only.** It does not implement. If the user asked for SPEC and implementation in one request, write the SPEC first and treat it as the review checkpoint; start editing code only when the user's instruction clearly covers moving past review.

## Where the SPEC Lives

Follow the project's convention, in this order:

1. **The user named a path** → use it.
2. **The project runs the `.agents/` harness** (see its `AGENTS.md`) → `.agents/local/specs/<datetime>-<topic>.md`. This is a git-ignored, in-flight working document; it is expected to change until the work concludes.
3. **The project has its own spec convention** (`docs/specs/`, `docs/rfcs/`, `docs/design/`, `specs/`) → follow its location and naming.
4. **Nothing established** → default to `.agents/local/specs/<datetime>-<topic>.md`, create it, and say where it went.

Naming: `<datetime>-<topic>.md` — an ISO date, then a short dash-joined slug of the requirement, e.g. `2026-09-05-rag-eval.md` (add `-HHMM` only if two documents of the same topic would collide on one day). Never overwrite a SPEC the user has already reviewed silently: while the user is iterating on the same requirement, revise that file in place (update the date and a short change note); a different requirement gets a new dated file.

Two rules of the harness this skill belongs to:

- **A SPEC is a working document, not a note.** Never write it into `.agents/notes/`. Durable notes are distilled after the work concludes, by `writing-project-notes`.
- **Do not commit it** unless the user explicitly asks to track this document in git.

## Inputs — Gather Before Writing

| Source | Where to look | What to take |
|---|---|---|
| Conversation | every user message in the thread, pasted text, attachments, linked tickets; earlier turns | stated requirements, corrections, rejections, numbers, preferences |
| PRD / requirement docs | paths named by the user; `.agents/local/prd/`, `docs/prd/`, `docs/`, `*.prd.md`, `PRD.md`, `REQUIREMENTS.md`, `README.md`; ticket text | problem, goals, users, scope, priorities, success metrics |
| Proposal drafts | `.agents/local/proposals/<datetime>-<topic>.md` | options weighed, expected impact, open questions |
| Quality contracts | wherever the project stores them | module pre/post/invariants the design must honour |
| Existing SPECs | `.agents/local/specs/`, `docs/specs/`, `docs/design/`, `docs/rfcs/` | terminology, prior decisions, structure to stay consistent with |
| Project notes | `.agents/notes/` (use `retrieving-project-notes` if installed) | `implemented` = current truth, `proposed` = open idea, `rejected` = do not revive |
| Rules | `AGENTS.md`, `.agents/rules/` | binding constraints the design must respect |
| Codebase | manifests, entry points, modules, schemas, APIs, tests, CI config | what exists today — real names, paths, capabilities, reuse |
| Assets | mockups, screenshots, data samples, OpenAPI/JSON schemas, spreadsheets | exact shapes and values |

Match documents by topic slug, filename, date window, and module or feature names appearing both in the context and in the doc. Current-truth notes are kept in step with the code, but where a document and the running code disagree about what exists today, the code is the fact.

### Precedence When Sources Disagree

Highest wins:

1. **The user's latest explicit statement in this conversation** — including a correction or a rejection, which overrides anything earlier that conflicts with it.
2. **The authoritative PRD** — the version the user points at, or the latest dated revision.
3. **Other reference documents** — proposal, quality contract, existing SPEC, notes — by specificity to this requirement.
4. **Current code and config** — for facts about what the system does today; a document can be stale about current state, the code cannot.
5. **Your inference** — only to fill a real gap, and always labeled as an inference.

Never silently drop a source that contradicts the chosen direction: record the conflict and how it was resolved.

## Steps

### 1. Harvest the whole context

Read the full thread, not the last message. List every requirement, constraint, number, example, rejection, and preference the user gave, tagging where each came from (a turn, a pasted block, an attachment). A later message that overrides an earlier one replaces it — note what it overrode. Rejections are first-class: they become out-of-scope entries, not something to quietly reintroduce.

If there is no live conversation (the request only points at files or a ticket), mine the repo: the referenced documents, notes, git log, and the code.

### 2. Locate and read the reference documents

Search the homes in [Inputs](#inputs--gather-before-writing) before writing a word of the SPEC. If the request names or clearly implies a PRD or other reference document, **locate and read it first** — a SPEC written from the request text alone while its PRD sits in `.agents/local/prd/` has failed its main job.

Read the requirement-bearing parts in full; for a long PRD extract goals, scope, requirements, numbers, and out-of-scope statements rather than copying prose. If a named document cannot be found, say so and record the gap — **never fabricate its content or its path**. When nothing exists, the context itself is the source; say that plainly.

Build the **source register**: ID (`S1`, `S2`, …), path or title, version or date, status, and what each document contributes. It goes into the SPEC under Sources.

### 3. Reconcile and decide

Apply the precedence above. For every conflict, record what each side says, which wins, why, and whether the user must confirm. Classify every non-obvious point into one of three buckets:

- **Decided from a source** — cite it (`S1 §3.2`, `user turn 4`, `src/http/fetch.ts:42`).
- **Assumption (inferred)** — you filled a gap; state the basis and what changes if it is wrong.
- **Open question** — cannot be settled from context; record the default you would take.

Ask only questions whose answer changes what gets built — at most 1–3, each answerable in a line. If the user wants the document now, or the question is not blocking, do not stall: write the SPEC with the default recorded as an assumption and the question listed under Open Questions. If a conflict would materially change the deliverable and precedence cannot settle it, surface it before writing.

### 4. Fix scope and boundaries first

Before designing anything, draw the box:

- **In scope** — the capability, surfaces, and modules this SPEC covers.
- **Out of scope** — concrete non-goals, especially the adjacent things a reader would reasonably assume are included (bulk actions, other platforms, cleanup of pre-existing data, follow-up phases). Each gets a one-line reason: deferred, rejected, or "belongs to <module>".
- **Must not break** — existing behaviour, interfaces, data, formats, or compatibility that must survive the change. Enumerate them; "do not break anything" is not a boundary.
- **Constraints** — stack and dependency limits, compatibility targets, performance/security/compliance budgets, deadlines, and project rules from `.agents/rules/`.

Every requirement must land clearly inside or outside the box. If it belongs to a neighbouring module, say whose job it is.

### 5. Specify requirements and design

- **Requirements** — numbered `R1`, `R2`, …, grouped by capability or flow. Each is one testable statement ("The exporter SHALL …") with a priority (`Must` / `Should` / `Could`) and a source ref (`S1 §2`, `user turn 4`, or `inferred`). Give edge and negative behaviour its own requirements (empty input, too large, invalid, concurrent, re-run) instead of leaving it to the implementer's imagination.
- **Design** — components and their responsibilities; interfaces with exact shapes (function signatures, endpoints, CLI flags, file formats, schemas, events); data model and migrations; key flows end to end; error handling; configuration. Anything the implementer would otherwise decide alone belongs here. Prefer reusing what the codebase already has — name the real modules, files, and symbols you checked. Keep alternatives brief: option and why rejected.
- **Deliverables** — the artifacts the work must produce: files created or modified with their paths, endpoints, migrations, tests, docs, config changes. A deliverable is a **noun with a location and a done-when**, never an activity. "Add retry" is not a deliverable; "`retryFetch` in `src/http/fetch.ts` retries 5xx up to 2 times" is.

### 6. Define acceptance and verification

For every `Must` requirement, and every `Should` the work intends to claim, write at least one acceptance criterion that is decidable without asking a question: a Given/When/Then scenario, an input → expected output, or a measurable threshold with a number. Attach how it is verified — the test file, the exact command, or the manual check. Every deliverable must be reachable from the implementation plan, and every plan step names what it delivers and which criteria it satisfies.

### 7. Write the SPEC

Save it to the located path using the template below. Write in the user's language — a Chinese request gets a Chinese SPEC — while keeping identifiers, paths, commands, and quoted requirement text verbatim. Make it **self-contained**: an implementer who never saw this conversation can build from the file alone. Verify every path, symbol, and API you name against the repo; never invent one. Leave `Status` at `draft` unless the user has already approved the content.

### 8. Audit, then report

Re-read the saved file against the [Quality Gate](#quality-gate) and fix what fails. Report to the user: the path, a 3–6 line summary (what is in scope, the headline deliverables, the boundary that matters most), every conflict or assumption they should confirm, and the open questions. Then stop — do not implement unless the user explicitly asked to continue past the SPEC.

## SPEC Template

```markdown
# <Topic> — SPEC

- **Status:** draft · **Date:** yyyy-mm-dd · **Topic:** <slug>
- **Sources:** PRD `<path>` · others `<path>` (or `none found`)

## 1. Summary
<2–5 sentences. What is built, for whom, why. Readable on its own.>

## 2. Background
<Problem, current behaviour, why it falls short. From the PRD and the repo.>

## 3. Goals
- G1 <outcome; measurable where possible>

## 4. Scope and boundaries
### In scope
- ...
### Out of scope
| Not doing | Why |
|---|---|
| ... | deferred / rejected / belongs to <module> |
### Must not break
- ...
### Constraints
- ...

## 5. Sources and decisions
### Sources consulted
| ID | Document | Version / date | Used for |
|---|---|---|---|
| S1 | <path> | ... | ... |
### Decisions
| ID | Decision | Why | Source |
### Assumptions (inferred)
| ID | Assumption | Basis | If wrong |
### Open questions
| ID | Question | Default taken | Blocks? |

## 6. Requirements
| ID | Priority | Requirement | Source |
|---|---|---|---|
| R1 | Must | The system SHALL ... | S1 §2 |

### Edge cases and failure behaviour
- ...

## 7. Design
### Overview
### Components and responsibilities
### Interfaces and data shapes
### Data model and migrations
### Key flows
### Error handling
### Alternatives considered
| Option | Why not |

## 8. Deliverables
| ID | Deliverable | Location / surface | Done when |
|---|---|---|---|
| D1 | <artifact> | <path / endpoint> | <checkable state> |

## 9. Acceptance criteria
| ID | Covers | Criterion | Verified by |
|---|---|---|---|
| AC1 | R1 | Given ... when ... then ... | <test path / command> |

## 10. Implementation plan
1. <slice> → delivers D1, D2; satisfies AC1

## 11. Risks
| Risk | Impact | Mitigation |
```

Optional sections (Background, Goals, Alternatives, Risks) may be trimmed when genuinely empty; Scope and boundaries, Deliverables, and Acceptance criteria are never dropped — write `none` inside a subsection instead.

## Example — the Parts That Carry the Weight

Request, turn 1: "Add CSV export to the report page. The PRD is `.agents/local/prd/2026-09-01-report-export.md`." The PRD asks for a CSV of the *visible* report (§2) and puts scheduled email delivery in a later phase (§5). Turn 2: "PDF isn't needed — drop it."

- **Out of scope:** PDF export (rejected, turn 2); scheduled email delivery (PRD §5, later phase); exporting rows outside the active filter (belongs to the Report Query module).
- **Must not break:** pagination and the filter URL parameters of the report page; the `GET /api/reports/:id` response shape.
- **Deliverable D1:** `GET /api/reports/:id/export.csv` in `src/server/reports/export.ts` — responds `text/csv; charset=utf-8`, always emits a header row (even for an empty result), streams only rows matching the active filter. Done when the route is mounted and AC1–AC3 pass.
- **Acceptance AC1 (covers R1, R3):** Given 2 rows match the filter, when the export endpoint is called with the page's filter parameters, then the body is 3 lines — header plus 2 rows — and the first column is the row id.
- **Assumption A1:** the export honours the page's current filter because the PRD says "visible report"; if wrong, R2 and D1 change.

## Quality Gate

- [ ] Every reference document that exists was located and read; named-but-missing documents are recorded as gaps, not invented.
- [ ] Every requirement has an ID, priority, and source; no requirement is unverifiable.
- [ ] No vague words survive: `fast`, `robust`, `properly`, `as needed`, `etc.`, `handle errors gracefully` are replaced by a number, a named set, or a predicate.
- [ ] Out of scope is concrete and non-empty; must-not-break names actual behaviours or interfaces; constraints are stated.
- [ ] Every deliverable is a concrete artifact with a location and a done-when; no deliverable is phrased as an activity.
- [ ] Every `Must` requirement appears in at least one acceptance criterion; every deliverable appears in the implementation plan; every acceptance criterion has a verification method.
- [ ] Every path, symbol, command, and API named was checked against the repo; nothing is fabricated.
- [ ] Conflicts are resolved by precedence and recorded; inferences are labeled as assumptions; open questions carry a default.
- [ ] The document reads correctly without the conversation.
- [ ] Saved at the convention path, reported to the user, nothing implemented or committed.

## Anti-Patterns

| Anti-pattern | Why it fails | Fix |
|---|---|---|
| Writing from the last message only | Earlier turns, corrections, attachments and the PRD carry requirements the last message never repeats | Harvest the whole thread (Step 1), then locate the docs (Step 2) |
| Restating the PRD as the SPEC | The PRD says what and why; the implementer still does not know how or where the edges are | Translate into numbered requirements, design, deliverables, acceptance (Steps 4–6) |
| Inventing a PRD or a missing fact | The SPEC then rests on a fiction nobody can trace | Record the gap; mark assumptions; ask only what changes the build |
| Designing without reading the code | Names collide with real modules, existing capability is rebuilt, paths do not exist | Verify every named module, symbol, and path in the repo |
| Vague boundaries ("handle errors properly", "and similar") | The implementer decides scope, and scope grows | Name the exact cases in or out; numbers instead of adjectives |
| Deliverables as activities ("implement export") | Cannot tell whether the deliverable exists | Artifact + location + done-when (Step 5) |
| Requirements without checks | "Done" becomes an opinion | One acceptance criterion per Must, with a verification method |
| Hiding assumptions, or interrogating the user | Either the implementer inherits silent guesses or the work stalls | Pick a defensible default, label it as an assumption, list the question |
| Quietly overriding a source | The rejected or older direction resurfaces later | Record the conflict, the winner, and the reason |
| Sliding into implementation | The review checkpoint disappears | Stop after the SPEC unless the user asked to go on |
| Filing the SPEC as a git-tracked note or doc | Working documents pollute history and go stale | Keep it in `.agents/local/specs/` per the harness unless told otherwise |
