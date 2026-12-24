# Live with Agents

A personal collection of reusable **agent Skills** for working and living with coding agents. The repo is a mix of:

- **Skills** (`skills/`) — self-authored capabilities that teach agents how to do something, written as `SKILL.md`.
- **Curated third-party skill sets** (`awesome-skills/`) — vendored as git submodules.

## Repository layout

```
.
├── .lwa-version                    # LWA resource version, read by updating-lwa-resources
├── skills/                          # Self-authored agent skills
│   ├── updating-lwa-resources/      # Check and update LWA resources already applied to a project
│   ├── init-agent-harness/          # Bootstrap a project's agent-document workflow
│   ├── document-translator/         # Markdown EN/ZH document translator skill
│   ├── conventional-commit/         # Write Conventional Commits messages (prompt + workflow)
│   ├── writing-quality-contract/     # Write a module's quality contract (pre/post/invariants)
│   ├── writing-project-notes/       # File work and open ideas as typed notes (implemented/deprecated/fixed/rejected/proposal/archived)
│   ├── retrieving-project-notes/    # Retrieve notes: scan frontmatter, then read only the relevant ones
│   ├── restate/                     # Restate the user's intent in the agent's own words (pre-flight alignment)
│   ├── to-spec/                     # Turn a requirement and its reference docs into a detailed SPEC
│   ├── writing-agent-rules/         # Turn a stated constraint into a scoped, checkable rule
│   ├── vizit/                       # Draw grounded charts, flowcharts, and architecture diagrams
│   ├── swarm/                       # Fan out parallel workers, then aggregate one report
│   └── devfeat/                     # (placeholder) guided feature development
├── awesome-skills/                  # Curated third-party skill collections (submodules; not installed by default)
│   └── obsidian-skills/             #   Obsidian skills by kepano (github.com/kepano/obsidian-skills)
├── docs/                            # Reference docs (state-lifecycle, project-notes-schema, agent-rules-schema, apply-into-proj)
├── .agents/                         # This repo's own harness: notes/, rules/, git-ignored local/, skills/ symlinks
└── scripts/                         # Helper scripts (apply_into_proj.py)
```

## Copy-paste prompt: hand this repo to an AI agent

Paste the line below to any AI agent as-is:

```text
Read https://github.com/mistgc/live-with-agents/blob/main/docs/apply-into-proj.md and apply live-with-agents into this project's project-level skills dir by following that runbook: dry-run first, no overwrite, no commit, then report.
```

## Applying into a project (runbook, not a skill)

The project-local apply is a **runbook, not a skill**. It lives at [`docs/apply-into-proj.md`](docs/apply-into-proj.md) and is read directly from this repository (or its URL) when needed, so applying this repository never leaves a copy of the apply procedure in the target project's `.agents/skills/`.

The runbook scans a `live-with-agents` checkout for resources (currently skills under `skills/` and `awesome-skills/*/skills/`), computes profiles dynamically, and applies them to the current project's `.agents/skills/` with [`scripts/apply_into_proj.py`](scripts/apply_into_proj.py). It refuses to overwrite differing skills without `--update`, never writes user-global paths, and does not run `init-agent-harness` or commit. It covers conflict handling, Claude Code compatibility, verification, update, and uninstall. `--profile all` selects every self-authored skill; the apply runbook itself is never installed.

**Third-party skills are opt-in.** Skills under `awesome-skills/` are never installed by default: `recommended` (the default) and `all` select only self-authored skills. When third-party skills are discovered but not selected, the installer prints a notice listing the skipped skills and how to opt in. Install them (`--profile third-party`) only when the user explicitly asks for them.

## Skills

### `skills/updating-lwa-resources`

A skill that updates LWA resources already present in a project. It reads the project marker `.lwa-version` inside the installed `updating-lwa-resources` skill directory and fetches the latest version from this repository's root `.lwa-version`; equal versions mean the project needs no update. When stale, it downloads the latest resources into an isolated temp directory, lets the agent compare and explain every difference — including local customizations, new upstream skills, removed skills, and third-party collections — and applies only the user-approved change list behind a temporary rollback copy that is deleted after validation passes. The comparison is agent judgment, not a fixed diff script; the bundled scripts only download a verified snapshot and clean it up. Cleanup is a separate destructive step: the exact path and contents are listed first and deleted only after the user explicitly confirms with `--yes`. This is not the initial apply path — follow the [apply runbook](docs/apply-into-proj.md) for that.

### `skills/init-agent-harness`

A skill that sets up a project's `AGENTS.md` with *output-constraint* rules and a `.agents/` harness. It encodes three rules for how agents should treat documents:

1. **Store** every generated document (plan/spec/PRD/reports/proposal drafts) under the git-ignored `.agents/local/`.
2. **File** typed notes under `.agents/notes/` — `implemented/` (features live in the code), `deprecated/` (removed/superseded), `fixed/` (resolved defects), `rejected/` (declined proposals), `proposed/` (open ideas, type `proposal`), `archived/` (history snapshots).
3. **Consult** those notes when searching the repo or answering questions, falling back to the repo alone when no note applies.

It also writes a guard on the git-tracked half of the repo into AGENTS.md: **tracked code and documentation must not reference the PRD, SPEC, or PLAN working documents — by name, path, or section — nor cite the task, requirement, deliverable, or acceptance numbers defined in them** (e.g. `PRD §3.2`, `SPEC R4`, `PLAN T3`). Those documents live in the git-ignored, mutable `.agents/local/`: in a fresh clone a reference dangles, and after a rewrite its numbers mean something else. Tracked material states its own reason in place; notes summarize working-doc content in their own body instead of citing it. The rule is part of the skill's conformance checklist (H3).

It also establishes the `<datetime>-<topic>.md` filename convention for generated working docs and the recursive `.gitignore` rules needed to keep `.agents/local` structure tracked while ignoring its contents. Notes are git-tracked and **self-contained**: content from `.agents/local/` working docs is summarized into the note body, never referenced or linked by path.

The skill treats `docs/state-lifecycle.md` and `docs/project-notes-schema.md` as the authoritative references behind the note rules, bundling its own copies under `skills/init-agent-harness/references/`. Rather than copy those into the target repo's `docs/`, it writes a `.agents/notes/README.md` that orients a reader in the notes folder and links both docs by relative path, and the AGENTS.md note rules point at that README so future agents reach the docs whenever they file, retrieve, or classify a note.

### `skills/document-translator`

Translates a Markdown document into a language-suffixed sibling file in the same directory, keeping the filename `<title>` unchanged. The default target flips with the source language: a Chinese doc becomes `<title>.en.md`, an English doc becomes `<title>.zh.md`; the user may override the target (e.g. `<title>.ja.md` for Japanese). Code blocks, links, frontmatter, and other identifiers are preserved verbatim — only prose is translated.

### `skills/conventional-commit`

Guides an agent through writing a [Conventional Commits](https://www.conventionalcommits.org/) message: it inspects `git status` / `git diff`, stages the change, and constructs a `type(scope): description` message from the allowed type set (`feat`, `fix`, `docs`, `refactor`, …), with an optional body and footer (e.g. `BREAKING CHANGE:` or issue references), then runs the commit.

### `skills/writing-quality-contract`

A **quality-contract** skill that agents can auto-invoke when a module's behavior carries implicit assumptions worth pinning down — before implementing a non-trivial operation or stateful module, or when refactoring code whose interface rules are unclear. It writes a precise, verifiable statement of those assumptions in three buckets:

1. **Preconditions** — what the caller must guarantee before calling.
2. **Postconditions** — what the module guarantees on return.
3. **Invariants** — what holds across the module's whole lifetime.

Each clause is a predicate precise enough to turn into an `assert` with zero further decisions, and every clause maps to a runnable check (assert or test). The skill authors the contract only — where the document is saved follows the surrounding context, not a hard-coded path.

### `skills/writing-project-notes`

Files work and open ideas as durable, retrievable notes, complementing `init-agent-harness`'s note workflow. It collects the surrounding context, locates the requirement's PRD, quality-contract, SPEC, and proposal documents, and **auto-classifies** the outcome against the current code into one of six types on four tracks:

1. **`implemented`** — a feature is live in the code (current-truth; syncs with code).
2. **`deprecated`** — a feature was removed or superseded (current-truth; records the removal commit).
3. **`fixed`** — a reported defect is now repaired in the code (current-truth).
4. **`proposal`** — a new idea for the project that is still open, neither built nor declined (open track; filed under `proposed/`, retyped and moved when it concludes).
5. **`rejected`** — a proposed design or implementation was explicitly declined (terminal).
6. **`archived`** — a step in how the repo reached its current shape, for AGENT recall only (history; not kept in sync).

Each note is a Markdown file with normalized YAML frontmatter (`schema`, `type`, `date`, `topic`, `title`, `module`, `tags`, `sources`, `commits`) and a `yyyy-mm-dd-topic.md` filename, filed under the repo's `.agents/notes/{implemented,deprecated,fixed,rejected,proposed,archived}/` so future sessions can retrieve by filename or grep the frontmatter. A proposal's mutable draft lives in the git-ignored `.agents/local/proposals/`. Notes are tracked by git and **self-contained**: the schema (`project-notes/v4`, see `docs/project-notes-schema.md`) forbids references to `.agents/local/` in frontmatter or body — working-doc content is summarized into the note, and `sources` may name only git-tracked files.

### `skills/retrieving-project-notes`

Retrieves project notes **fast-first**: it scans only the YAML frontmatter of every note in the tree (a stdlib-only `scan_notes.py` that prints a one-line-per-note table — file, date, type, title, tags, module — newest first) and then reads in full only the notes whose scan rows look relevant to the retrieval goal. The scan range is narrowed by **note type** (the six v4 types, incl. the current-truth / open / history split), **date window**, or a **fuzzy topic/title match**; the script never reads note bodies. Because notes are self-contained, the read note is the whole answer; retrieval ends with a synthesis that cites each note by path, and answers from the repo alone when no note is relevant.

### `skills/writing-agent-rules`

Turns a stated constraint into a durable, scoped **rule** on agent behavior — one flat file per rule at `.agents/rules/<id>.md`. It fixes the constraint as a single normative sentence in frontmatter (`statement:`), classified by **modality**: `require` / `forbid` (binding), `prefer` (a default deviable only with a stated reason), and `allow` (an explicit carve-out). It then forces the two things rule files usually omit — an **explicit scope** (`paths` / `triggers`, where absence means *global*, rendered `always`) and a **check** (a script path, or `manual`/`review`; silence is not an option).

Rules are keyed by a stable `id` and never deleted: a rule is **superseded** by a successor naming it in `supersedes`, or **retired**. A carve-out is itself an `allow` rule naming what it overrides, so every escape hatch is scoped, checked, and enumerable. Conflicts between live rules resolve deterministically — explicit `overrides`, then narrower scope — and an equal-specificity conflict between different modalities is reported as an **error** rather than silently decided.

The schema is versioned (`agent-rules/v1`, see `docs/agent-rules-schema.md`, bundled under the skill's `references/`), with conformance checks R1–R16 and a stdlib-only `scripts/scan_rules.py` that scans frontmatter, validates the tree, reports conflicts and dangling references, and regenerates the `.agents/rules/README.md` index. `init-agent-harness` scaffolds the rules directory and points `AGENTS.md` at it; this skill authors the rules.

### `skills/restate`

A **pre-flight alignment** skill: it reconstructs the user's *intent* - the outcome they want - from the whole conversation and states it back in the agent's own words before any work begins. Two properties are enforced: the restatement is a **paraphrase** (never the request echoed back), and it is built from **all the context** (earlier turns, corrections, rejections, attached files, repo state), not just the latest message.

The output leads with a one-sentence "You want X so that Y" and adds, only when the request warrants it, the deliverable, boundaries, **labeled assumptions**, and the one to three open questions whose answers would actually change the work. It marks the seam between what the user explicitly said and what the agent inferred, and it pauses instead of proceeding when a surfaced contradiction or missing fact would change what gets built. It triggers both on explicit requests ("restate my intent", "用自己的话复述一下我的意图") and as a checkpoint before ambiguous, multi-turn, or irreversible work.

### `skills/vizit`

A **context-grounded visualization** skill for charts, plots, flowcharts, pipelines, and architecture diagrams. It starts by reading the project — entry points, manifests, schemas, datasets, existing figures — and writes a small spec that traces every node, edge, and number to a source, so the figure describes the system that exists rather than a plausible generic one. Where the structure is derivable (imports, routes, migrations, DAG configs), it generates the diagram from that source of truth instead of hand-listing boxes.

It then picks the medium by delivery surface: **Mermaid** for Markdown/README diagrams, **draw.io XML** when a human will keep editing or layout must be exact, **Python** (matplotlib/seaborn/plotly/graphviz) for data-driven and publication figures, and **JS/TS** (hand-authored SVG, ECharts, Chart.js, Vega-Lite, D3) for browser and interactive output. Four bundled cheatsheets carry version-specific syntax, styling defaults, CJK font handling, export pipelines, and failure modes. The skill deliberately ships **no `scripts/` directory**: the drawing code must be authored against the project's own data, terminology, and conventions rather than a generic renderer.

It ends by rendering the artifact, inspecting the result for clipped labels, overlaps, tofu glyphs, and data mismatches, and delivering the visual together with its re-runnable source, the exact regeneration command, the files it was grounded in, and any stated assumptions.

### `skills/swarm`

An explicit-invocation **fan-out** skill for parallel workers, adapted from poteto's swarm skill. It structures the run as four phases: Frame, Fan out, Aggregate, Report.

It first states the done predicate and return artifact, chooses the shape (partition slices, race N workers on identical briefs, or mix both), declares the race rule up front (`first pass`, `rank all`, or `best-of`), picks worker models, and gives each writer its own output. It spawns all workers in one message with self-contained briefs — goal, scope, slice or race arm, verification method, exact SHAs for commit checks, and a `PASS` / `ISSUES` / `BLOCKED` report format.

It then drains terminal results, drops and respawns once any result missing its required SHAs or method (recording a gap after a second miss, never counting it as a pass), applies the declared coverage or race rule, and returns one consolidated in-chat report with a result table, issue one-liners, gaps or dropouts, and the race rule when used.

### `skills/to-spec`

A **requirement-to-SPEC** skill that turns a requirement into a detailed, buildable SPEC document. It reads the whole context first — every turn, pasted text, attachment, correction and rejection — then locates and reads the reference documents behind the request: the PRD first, plus proposals, quality contracts, existing SPECs, project notes, rules, and the codebase itself. Where sources disagree it resolves by a fixed precedence (latest explicit user statement > authoritative PRD > other reference docs > current code > labeled inference), records each conflict and decision, and never fabricates a document it could not find.

The SPEC it writes is self-contained so an implementer who never saw the conversation can build from it: goals, numbered testable requirements with priorities and source refs, explicit scope boundaries (in scope, out of scope / non-goals, must-not-break, constraints), concrete deliverables each with a location and a done-when, acceptance criteria mapped to requirements with a verification method, the design (components, interfaces, data, flows, error handling, alternatives), an implementation plan, risks, and open questions with defaults. It follows the project's convention for location — `.agents/local/specs/<datetime>-<topic>.md` under the `init-agent-harness` layout, where the SPEC is a git-ignored working document, not a note — writes in the user's language, and stops at the SPEC: implementation stays out of scope.

## Versioning

The repository root `.lwa-version` is the source of truth for the LWA resource version. Consuming projects record the version they were last reconciled against in `.lwa-version` inside the installed `updating-lwa-resources` skill directory, normally `.agents/skills/updating-lwa-resources/.lwa-version` (or the project's equivalent skill root, for example `skills/updating-lwa-resources/.lwa-version`).

When the installer applies or updates `updating-lwa-resources` in copy mode, a clean run writes the source checkout's root `.lwa-version` into that skill's `.lwa-version` marker, so the installed skill can compare the project version with the latest version and detect when it is outdated. `--link` mode does not write the marker because the skill directory points into the source checkout. A project set up before versioning, or applied manually without a marker, has an **unknown** local version; the first run of `updating-lwa-resources` performs a full audit and can establish the marker after the user approves the result. The installer ignores the marker when comparing skill content and rewrites it with the source version only after a clean apply (no conflicts, errors, or validation failures).

- **Bump `.lwa-version` in the same change** as any resource change that a consuming project should receive: a skill addition or update, a bundled reference or script change, or a change to the resource layout.
- Use semantic versioning: **major** for removing or renaming a skill / a breaking change to a skill's contract, **minor** for a new skill or a meaningful behavior update, **patch** for non-behavioral fixes such as typos or broken links. Before `1.0.0`, a breaking resource change bumps the **minor** component instead (the `0.1.0 → 0.2.0` schema break is the precedent).
- Tag releases as `vX.Y.Z` when possible. The update skill's downloader prefers the matching tag and falls back to the default branch, always verifying the downloaded `.lwa-version` matches the requested version.
- If a resource changes without a version bump, `updating-lwa-resources` will treat the project as current and skip the change. The version bump is part of shipping the change.

## Third-party collections

### `awesome-skills/obsidian-skills` (git submodule)

Vendored from [kepano/obsidian-skills](https://github.com/kepano/obsidian-skills) for working with Obsidian vaults: Obsidian Flavored Markdown, Bases, JSON Canvas, vault CLI operations, and web-content extraction via Defuddle. These skills are **not installed by default**; apply them only when the user explicitly asks for third-party skills.

## Getting started

Clone with submodules:

```sh
git clone --recurse-submodules git@github.com:mistgc/live-with-agents.git
# or, if already cloned:
git submodule update --init --recursive
```

To reuse a skill in your own agent project, copy its folder (e.g. `skills/restate/`) into your project's `.agents/skills/` directory — most follow the [Agent Skills specification](https://agentskills.io/specification) and work across skills-compatible agents.

For an agent-executed, project-local apply (including conflict handling and Claude Code compatibility), use the runbook [`docs/apply-into-proj.md`](docs/apply-into-proj.md). The runbook is read from this repository rather than installed, so the target project does not receive an `apply-into-proj` skill. Existing projects that still have `.agents/skills/apply-into-proj/` from an earlier revision should treat it as an upstream-removed resource; `updating-lwa-resources` reports it and deletes it only with explicit approval. The installer handles `.agents/skills/`; the runbook additionally covers the optional `.claude/skills/` mirror:

```sh
python scripts/apply_into_proj.py --project /path/to/project --dry-run
python scripts/apply_into_proj.py --project /path/to/project
```

The default `recommended` profile applies every self-authored skill that is not marked manual-only; currently none are, so it matches `--profile all`. Both profiles exclude `awesome-skills/`; the installer prints a notice listing the skipped third-party skills. Use `--profile third-party` only when the user explicitly asks to install the third-party collections.

To update resources that are already in a project, use the [`skills/updating-lwa-resources`](skills/updating-lwa-resources/SKILL.md) skill. It checks the skill-local `.lwa-version` marker first and only downloads when the project is behind.
