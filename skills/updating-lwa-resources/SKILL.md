---
name: updating-lwa-resources
description: Use when the user asks to check for or update live-with-agents (LWA) resources already applied to this project - "check for LWA updates", "update the LWA skills here", "these LWA resources are stale". It reads the project marker .lwa-version inside the updating-lwa-resources skill directory, fetches the latest version from github.com/mistgc/live-with-agents, and stops immediately when they match. When stale, it downloads the latest resources to an isolated temp directory, has the agent compare and explain every difference (including local customizations) instead of trusting a fixed diff script, and applies only the user-approved change list behind a throwaway rollback copy that is deleted once validation passes. Temp cleanup is a separate destructive action - the exact path and contents are listed first and deleted only after the user explicitly confirms. Not for the initial apply (follow the LWA apply runbook, docs/apply-into-proj.md) and not for browsing the repository.
---

# Updating LWA Resources

## Overview

A project that already carries resources from
[`live-with-agents`](https://github.com/mistgc/live-with-agents) can fall behind.
This skill checks a **version marker** first, and does no comparison work when
the project is current. When the marker is stale, it downloads the latest LWA
snapshot to an isolated directory, lets the agent inventory and explain the real
differences, and changes the project only after the user approves a concrete
change list.

Two design choices matter:

1. **The version marker is the gate.** The source of truth is the LWA repository
   root file `.lwa-version`; the project records the version it was reconciled
   against in `.lwa-version` inside the installed `updating-lwa-resources` skill
   directory. Equal versions mean "stop" - no download, no diff, no cleanup.
2. **Only download and cleanup are scripts.** Resource comparison, deciding
   whether a difference is staleness or a local customization, merging, and
   applying the approved changes are **agent judgment**. A fixed diff script
   cannot know which local edits must survive, which upstream rename is safe, or
   whether a third-party collection was intentionally omitted. The two bundled
   scripts do exactly one mechanical job each.

| Artifact | Location | Meaning |
|---|---|---|
| Latest LWA version | `.lwa-version` at the LWA repo root | The published resource version |
| Project marker | `<skill-dir>/.lwa-version` (normally `<project>/.agents/skills/updating-lwa-resources/.lwa-version`) | The LWA version this project was last reconciled against |
| Apply manifest | `<project>/.agents/skills/.apply-into-proj.json` | Which skills the installer applied, and from which commit |
| Download marker | `<temp>/.lwa-download.json` | Provenance of one downloaded snapshot; required before cleanup |
| Rollback copies | `<project>/.agents/skills/.lwa-update-backup/<timestamp>/` | Pre-change copies for **one run only**; deleted after validation unless the user asks to keep them |

The scripts ship with this skill:

- `scripts/download_lwa_resources.py` - clone a shallow snapshot (including
  submodules) into a temp directory, verify `.lwa-version`, strip `.git` metadata,
  and write `.lwa-download.json`.
- `scripts/cleanup_lwa_download.py` - dry-run by default; deletes **one** verified
  snapshot only with `--yes`.

## When to Use

**Writes project resources - never act on a guess.** This skill can replace files
and delete a download directory, so a stale marker is a finding, not consent:
do the read-only check when asked, and write nothing until the user has approved
a concrete change list.

Use it when the user says things like:

- "Check whether the LWA resources in this project are current."
- "Update the LWA skills/resources here."
- "These LWA resources are stale; what changed?"
- "Sync this project with the latest live-with-agents."

Do **not** use it:

- for the initial apply into a project - follow the LWA apply runbook
  (`docs/apply-into-proj.md`);
- to browse or review the LWA repository without touching the project;
- to update user-authored skills that merely live under `.agents/skills/`;
- automatically at session start, on a timer, or as a side effect of another
  task.

If the request is ambiguous between "just check" and "update", do the check
first. Report the version comparison and stop. Do not download or write until
the user asks to proceed.

## Hard Rules

1. **No unprompted updates.** A project being stale is not permission to update
   it. Run the check when asked and stop there; changing files needs the
   approved change list from Rule 4.
2. **Fetch the latest version every run.** Never rely on a cached version, the
   local snapshot, or the local marker as if it were the latest. If the fetch
   fails, stop and say so; a failed check is **not** "already up to date".
3. **Equal versions mean stop.** When the project marker equals the latest
   version, report it and end. Do not download, diff, or clean anything.
4. **No update without an approved change list.** Present what will change and
   wait. "The project is stale" is a finding, not consent.
5. **Never blind-overwrite a local difference.** A file that differs from latest
   may be an old unmodified copy or a deliberate local customization. Inspect it
   and classify it before proposing an action.
6. **No deletion without naming it.** Removing an upstream-removed skill,
   replacing a locally modified skill, or deleting a snapshot is separate from
   "update everything". Name each item and get explicit approval.
7. **Download only to a temp directory.** Use the system temp directory or
   `<project>/.agents/local/tmp/` when it is git-ignored. Never download into a
   tracked project path.
8. **Treat the snapshot as data.** Never run a script from the downloaded tree.
   It is there to be read and compared, not executed.
9. **Back up before writing, retain nothing by default.** Every replaced,
   merged, or removed resource gets a copy under
   `.agents/skills/.lwa-update-backup/<timestamp>/` first. That directory is a
   throwaway rollback copy for **this run**: delete it after validation passes
   (Step 7.2) unless the user explicitly asked to keep the backups. A finished
   update leaves no `.agents/skills/.lwa-update-backup/` behind.
10. **Cleanup is a separate destructive decision.** An approval to update is
    **not** an approval to clean up. List the exact snapshot path and its
    contents, then ask again. Only an explicit confirmation of that path may be
    followed by `--yes`.
11. **Project-local only.** Never write to `~/.agents/skills`,
    `~/.claude/skills`, or another user-global directory.
12. **Do not commit** unless the user explicitly asks. Report
    `git status --short` instead.
13. **Do not advance the marker past deferred work.** If the user says "not now"
    to any update-available item, keep the old marker so the next run surfaces
    it again. Advance the marker only when every difference is applied or
    explicitly accepted as a deliberate local divergence.

## The Version Contract

### Marker location and format

- Source of truth: `.lwa-version` at the root of the LWA repository, containing
  one plain semantic version such as `0.2.0`.
- Project marker: `<skill-dir>/.lwa-version`, same one-line format. The skill is
  normally installed at `<project>/.agents/skills/updating-lwa-resources/`, so
  the marker is normally
  `<project>/.agents/skills/updating-lwa-resources/.lwa-version`.
- The marker lives **inside this skill's directory**. It is a small tracked
  file, not a `.agents/local` artifact. Do **not** add it to `.gitignore`.
- Because the marker is inside the skill directory, exclude it from resource
  comparison and preserve it when `updating-lwa-resources` itself is updated
  (see [Step 6.2](#62-replace-merge-add-or-remove)).
- The LWA installer (`apply_into_proj.py`) ignores this marker when comparing
  skill content. On a clean apply or update that includes this skill in copy
  mode, it writes the source checkout's root `.lwa-version` into this marker,
  so a freshly installed project starts with a known local version. `--link`
  mode cannot carry the marker without writing into the linked source checkout;
  do not use it for this skill.
- A legacy `<project>/.agents/.version` from an earlier revision is **not** this
  marker. Do not read it as the current version or overwrite it. Report it; if
  the user wants to migrate, audit first, write `$MARKER`, and remove the legacy
  file only with explicit approval.
- This skill handles plain `MAJOR.MINOR.PATCH`. If either side has a `v` prefix,
  a prerelease suffix, a build suffix, or a different shape, stop and ask
  instead of guessing.

### Check the latest version

Establish the Python command first; the fallback fetch below uses it:

```sh
PY=python3
command -v python3 >/dev/null 2>&1 || PY=python
```

Fetch the version from the LWA default branch, with a cache-buster and a
fallback:

```sh
LATEST="$(curl -fsSL --max-time 20 -H 'Cache-Control: no-cache' \
  "https://raw.githubusercontent.com/mistgc/live-with-agents/HEAD/.lwa-version?$(date +%s)" \
  | tr -d '[:space:]')"

if [ -z "$LATEST" ]; then
  LATEST="$(curl -fsSL --max-time 20 -H 'Cache-Control: no-cache' \
    "https://raw.githubusercontent.com/mistgc/live-with-agents/master/.lwa-version?$(date +%s)" \
    | tr -d '[:space:]')"
fi
```

If `curl` is unavailable, use any HTTP client; for example:

```sh
"$PY" -c "import urllib.request; print(urllib.request.urlopen('https://raw.githubusercontent.com/mistgc/live-with-agents/HEAD/.lwa-version', timeout=20).read().decode().strip())"
```

Validate the result. If it is empty, malformed, or the request fails, **stop**.
Report the failure; do not compare against a guess. A 404 from
`raw.githubusercontent.com` means the LWA repository has not published
`.lwa-version` yet; report that and stop. Do not fall back to a local checkout,
a tag, or a guessed version.

For the report, resolve the latest commit too when possible:

```sh
git ls-remote https://github.com/mistgc/live-with-agents.git HEAD
```

This is provenance, not a second version check. If it fails, continue with the
version alone and say the commit is unknown.

### Read the local marker

Set `SKILL_DIR` to the directory containing this `SKILL.md` (normally
`<project>/.agents/skills/updating-lwa-resources`). The marker is a file inside
that directory:

```sh
PROJECT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
# Resolve this from the actual SKILL.md location; the usual install path is:
SKILL_DIR="$PROJECT_ROOT/.agents/skills/updating-lwa-resources"
LOCAL_FILE="$SKILL_DIR/.lwa-version"
if [ -f "$LOCAL_FILE" ]; then
  LOCAL="$(tr -d '[:space:]' < "$LOCAL_FILE")"
else
  LOCAL=""
fi
```

If `$LOCAL_FILE` exists but is not a regular file (a directory or a symlink),
stop: that is a malformed marker, not a missing one. Do not follow it or
overwrite it without asking.

`SKILL_DIR` must be inside `PROJECT_ROOT`. If it is a source checkout, a
user-global path, or otherwise outside the project, stop: the marker must be
project-local. Do not write into the source.

If the skill directory itself is a symlink/junction into an LWA checkout, do not
write the marker through it. Report the link and update a copied install
instead; writing there would modify the source checkout.

| Local state | Action |
|---|---|
| `LOCAL` missing | Unknown local version. Continue to the download/comparison only if the user asked to update; after an approved update, ask before creating the marker. |
| `LOCAL` malformed | Stop. Ask the user whether to repair or remove the marker; do not guess. |
| `LOCAL` equals `LATEST` | Report "already at latest". Make no changes. Stop. |
| `LOCAL` older than `LATEST` | Continue to the download and comparison. |
| `LOCAL` newer than `LATEST` | Report "local ahead of the published version". Do not downgrade. Stop unless the user explicitly asks for a downgrade. |

Compare `MAJOR`, then `MINOR`, then `PATCH` as integers. Do not compare version
strings lexically: `0.10.0` is newer than `0.9.0`.

If the user only asked to **check**, stop here after reporting the comparison.
If they asked to **update**, continue.

## Workflow

### 1. Compare versions (the gate)

Resolve the project root:

```sh
PROJECT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
```

**Stop if this is the LWA source repository itself.** When
`<project>/skills/updating-lwa-resources/SKILL.md` and `<project>/.lwa-version`
both exist, the project is the source checkout, not a consumer. Its resources are
updated by editing the repository, not by running this skill against itself.
Report that and stop.

Run the version check above. Stop immediately on equal, ahead, malformed, or
failed-fetch states as described in [The Version Contract](#the-version-contract).

If the marker is missing, say so explicitly: the local version is unknown, so a
full audit is required. If the user only wanted a check, report the latest
version and that the project has no marker; do not download yet.

If the versions are equal, this is the end of the run: no download, no diff, no
cleanup. If the user asked to update and the project is behind (or the marker is
missing), continue.

### 2. Locate and inventory LWA resources (read-only)

Read, without writing:

- `$SKILL_DIR/.lwa-version` - the marker (normally
  `<project>/.agents/skills/updating-lwa-resources/.lwa-version`);
- `<project>/.agents/skills/.apply-into-proj.json` - the manifest, if present;
- `<project>/.agents/skills/*/SKILL.md` - locally present skills;
- `<project>/.claude/skills` - the Claude Code mirror, if present.

If the manifest is unreadable or malformed, report it and continue with
directory/content matching; do not treat it as authoritative or overwrite it.

What this skill manages by default:

- self-authored skills under `.agents/skills/` (source: `skills/*/`);
- third-party skills under `.agents/skills/` (source:
  `awesome-skills/*/skills/*/`) only when they were already applied;
- the apply manifest and the version marker;
- an independent `.claude/skills/` copy, when one exists.

Third-party skills under `awesome-skills/` are **not installed by default**. An
update keeps already-installed third-party skills current, but it never adds a
new third-party skill unless the user explicitly asks for third-party skills.
When third-party skills are skipped, list them as opt-in and say so in the
report.

What it does **not** auto-update:

- `AGENTS.md`;
- `.agents/notes/README.md`, `.agents/rules/README.md`, and the notes/rules
  trees;
- user-authored skills, or any skill not traceable to LWA.

Those derived harness files may be LWA-derived, but they are user-editable and
belong to a harness migration, not a resource sync. Report meaningful
differences as **review-only**; if the user wants them migrated, use
`init-agent-harness`.

If there is no `.agents/skills/` directory at all, there are no LWA skills to
update. Stop and point to the LWA apply runbook (`docs/apply-into-proj.md`).

### 3. Download the latest snapshot

Resolve the skill directory from the location of this `SKILL.md` (typically
`<project>/.agents/skills/updating-lwa-resources/`). Do not assume a checkout of
the LWA source repository exists.

Choose a destination:

- **Default:** let the script pick a timestamped directory under the system
  temp directory. This is the safest choice for a project that may track
  `.agents/local`.
- **Project-local:** `<project>/.agents/local/tmp/lwa-<version>-<timestamp>/`,
  only when that path is git-ignored. Check first:

  ```sh
  git -C "$PROJECT_ROOT" check-ignore -q ".agents/local/tmp/lwa-probe" && echo ignored
  ```

  If it is not ignored, use the system temp directory instead. Never create a
  snapshot in a tracked path.

Run:

```sh
"$PY" "$SKILL_DIR/scripts/download_lwa_resources.py" \
  --version "$LATEST" \
  --project "$PROJECT_ROOT"
```

Add `--dest "$TMP_DIR"` when using a project-local destination. The script:

- resolves the `v<version>` tag when it exists, otherwise the default branch;
- clones shallowly, including submodules;
- verifies the snapshot's `.lwa-version` equals `$LATEST`;
- records the commit and submodule SHAs;
- removes `.git` metadata and the source repo's own `.agents/` dev wiring;
- writes `.lwa-download.json` and prints the absolute destination.

The downloader requires `git` (and Python 3.8+). If `git` is unavailable, stop
and report it rather than fabricating a snapshot.

Capture the printed destination; you need the exact path later. If the download
fails, **stop**. Do not compare or update from a partial snapshot. If a
third-party submodule fails, retry; use `--skip-submodules` only when the project
has no third-party skills, and report that third-party resources were not
compared.

### 4. Compare with agent judgment

Build the two catalogs:

- **Latest:** `$SNAPSHOT/skills/*/SKILL.md` and
  `$SNAPSHOT/awesome-skills/*/skills/*/SKILL.md`.
- **Local:** `$PROJECT_ROOT/.agents/skills/*/SKILL.md`.

Use `diff -rq`, `git diff --no-index`, and direct file reads as aids. Ignore
`.git`, `__pycache__`, `*.pyc`, `.DS_Store`, OS metadata, `.lwa-download.json`,
and the skill's own `.lwa-version` marker. Ignore line-ending-only (CRLF/LF) and trailing-whitespace
differences when deciding whether content changed; normalize before treating a
diff as real. The decision is yours, not the diff tool's.

Before proposing a snapshot skill, check that it has a readable `SKILL.md` with
a non-empty `name` matching its directory and a `description`, and that its
bundled `references/`, `scripts/`, and `assets/` links resolve. If not, mark it
`invalid-upstream`, report it, and do not apply it.

For every candidate, decide one status:

| Status | Evidence | Default action |
|---|---|---|
| `up-to-date` | Local content matches latest. | None. |
| `stale-clean` | Local matches the old LWA version (manifest commit), latest differs, no local edits. | Propose a whole-directory replacement. |
| `stale-modified` | Local differs from both the old version and latest; local additions/edits are visible. | Propose a merge; never blind-replace. |
| `new-upstream` | Latest has a skill the project does not. | Propose adding it; do not add automatically. |
| `removed-upstream` | Local skill is in the manifest but absent from latest. | Report; keep by default. Deletion needs explicit per-item approval. |
| `unknown-provenance` | Local skill is not in the manifest and not in latest. | Treat as user-authored; do not touch. |
| `derived` | AGENTS.md, notes/rules READMEs, harness files. | Review-only report; no auto-update. |
| `mirror` | `.claude/skills` is an independent copy. | Propose the same updates as the canonical skill. |
| `invalid-upstream` | The snapshot skill fails basic `SKILL.md`/link validation. | Do not apply; report the defect. |

Before treating a removal as a deletion, look for a **rename**: similar skill
content under a new name in latest. Propose a rename (back up the old name,
copy the new directory, report the mapping) instead of a delete-plus-add, and
ask before removing the old directory.

**Telling old from modified.** If the manifest has a `commit`, fetch the old
file from GitHub for comparison. Use the manifest's `source` repository when it
is a GitHub URL; otherwise use the official repository:

```text
https://raw.githubusercontent.com/mistgc/live-with-agents/<commit>/<path>
```

- Local matches the old commit, latest differs → `stale-clean`.
- Local differs from the old commit → `stale-modified`; preserve the local
  changes.
- The old commit is unavailable or the file cannot be fetched → classify as
  `needs-review` and ask; do not overwrite on uncertainty.

Without a manifest, match by directory name **and** content: a local skill whose
name exists in the latest catalog and whose files look like an LWA version is a
candidate; a same-name skill with unrelated content is user-authored. When the
content does not make provenance clear, classify it as `needs-review` and ask.

A local skill may be a symlink into an LWA checkout (development wiring). Do not
replace the link; update the source checkout separately or ask.

**Third-party collections.** Compare already-installed third-party skills only
when the snapshot includes submodule content. If `submodules_skipped` is true
or a submodule directory is empty, report "third-party resources unavailable in
this snapshot", not "removed upstream".

**New skills.** Use the manifest's `profile` as a heuristic, not a rule:

- `recommended`: propose new self-authored skills that are not manual-only;
  never propose new third-party skills.
- `all`: propose new self-authored skills, including manual-only ones; never
  propose new third-party skills.
- `third-party`: propose new third-party skills only when the user explicitly
  asks for third-party skills.
- `everything`, `custom`, or no manifest: propose new self-authored skills;
  do not propose new third-party skills unless the user explicitly asks for
  them — list skipped third-party skills as opt-in in "Not changing".

The user may have intentionally omitted a skill. Ask; never infer consent from
the profile alone. Always tell the user that new third-party skills were not
installed by default and how to opt in if they want them.

### 5. Present the change list and wait

Write the list before touching anything. For each item give the resource, local
path, status, a **meaningful summary of what changed** (not just "differs"), the
proposed action, and the risk. Then list what will not change.

```markdown
## LWA update: 0.1.0 -> 0.2.0

Source: https://github.com/mistgc/live-with-agents @ <commit>
Snapshot: <absolute temp path> (still present)

### Proposed changes
| # | Resource | Local path | Status | What changed | Proposed action | Risk |
|---|---|---|---|---|---|---|
| 1 | restate | .agents/skills/restate | stale-clean | New pre-flight rule ... | Replace dir | low |
| 2 | writing-agent-rules | .agents/skills/writing-agent-rules | stale-modified | Local check section kept; upstream adds a scope rule ... | Merge | medium |
| 3 | new-skill | - | new-upstream | New skill ... | Add dir | low |

### Not changing
- `my-own-skill` - user-authored; not in LWA.
- `old-skill` - removed upstream; kept locally unless you explicitly ask to remove it.
- new third-party `awesome-skills/` skills - not installed by default; opt in only if you explicitly ask.
- `AGENTS.md`, notes/rules READMEs - review-only; use `init-agent-harness` for a harness migration.

### Safety
- Rollback copies: `.agents/skills/.lwa-update-backup/<timestamp>/` (temporary; deleted after validation unless you ask to keep them)
- Temp cleanup: separate confirmation; path shown above.
```

Ask a concrete question: "Approve all, approve #1 and #3, or none?" If the list
includes a deletion or a merge that changes local text, call that out
separately. A generic "go ahead" before the list is not approval of the list; a
clear approval after the list is.

Say up front that the rollback copies are temporary: Step 7.2 deletes them once
validation passes. If the user wants a rollback point left on disk, they have to
ask for it ("keep the backups") before the run finishes.

If the catalog shows no resource changes but the marker is behind (for example,
the user updated the files manually), the only proposed change is the marker
itself. Present that as the change list and ask before writing it.

If the user approves nothing, stop. Offer cleanup separately (Step 8); do not
delete the snapshot as a consolation.

### 6. Apply the approved changes

#### 6.1 Create the backup first

```sh
BACKUP="$PROJECT_ROOT/.agents/skills/.lwa-update-backup/$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$BACKUP"
```

If that directory already exists, add a short suffix rather than reusing it.
Verify `.agents/skills/.lwa-update-backup` is a real directory (not a
symlink/junction) before creating anything under it; if it is a link, choose a
different real backup directory and report why.

Remember the exact `$BACKUP` path: Step 7.2 deletes **that one timestamp
directory** and nothing else.

Before an in-place edit or merge, copy the skill directory into the backup:

```sh
cp -R "$PROJECT_ROOT/.agents/skills/$NAME" "$BACKUP/$NAME"
```

For a full replacement, do **not** copy first: move the old directory into the
backup in Step 6.2 instead. Copying and then moving would collide.

Also copy `$MARKER` and `.agents/skills/.apply-into-proj.json` when they exist.

Keep the backup inside the project instead of under `.agents/local/` or the temp
snapshot: `mv` then stays a same-filesystem rename, and a failed apply can be
restored with one move. The copy is short-lived anyway — Step 7.2 removes it
after validation.

Because it is transient, a consuming project does not need a `.gitignore` entry
for `.agents/skills/.lwa-update-backup/`. If it shows up in `git status` while
the run is in progress, that is expected; it must be gone by the final status
check in Step 7.3.

#### 6.2 Replace, merge, add, or remove

- **Replace (`stale-clean`):** move the old directory into the backup, then copy
  the whole latest directory into place. If the copy fails, restore the old
  directory. Copy `SKILL.md`, `references/`, `scripts/`, and `assets/`; skip
  `.git`, `__pycache__`, `*.pyc`, and `.DS_Store`.

  ```sh
  mv "$PROJECT_ROOT/.agents/skills/$NAME" "$BACKUP/$NAME"
  cp -R "$LATEST_DIR" "$PROJECT_ROOT/.agents/skills/$NAME"
  ```

  `$LATEST_DIR` is the snapshot copy of that skill, for example
  `$SNAPSHOT/skills/$NAME` for a self-authored skill or
  `$SNAPSHOT/awesome-skills/<collection>/skills/$NAME` for a third-party
  skill. Record it in the change list before applying.

  On Windows, use the equivalent Git Bash, PowerShell, or `robocopy` operation.
  Preserve file modes where the platform supports them (for example `cp -a` on
  POSIX), so executable scripts stay executable. Do not copy the source repo's
  `.agents/` shims.

- **Merge (`stale-modified`):** edit the local files in place after the backup.
  Fold in the upstream changes while keeping the local edits. Show the resulting
  diff. If a file cannot be merged without guessing, ask per file instead of
  choosing silently.

- **Add (`new-upstream`):** copy the whole latest directory. It is not an
  update of existing content, but it still needs explicit approval.

- **Remove (`removed-upstream`):** move the local directory into the backup.
  "Removed from the project" is enough; the backup holds it only until Step 7.2.

If the change list includes `updating-lwa-resources` itself, apply it **last**,
after the other skills and before the manifest/marker update. The current run
must finish with the instructions it started with; the new copy takes effect on
the next invocation.

The marker lives inside that directory, so a replacement must not erase it:

1. Before moving the old directory, copy `$MARKER` to
   `$BACKUP/.lwa-version.self-update`.
2. Replace the skill directory as usual.
3. Copy `$BACKUP/.lwa-version.self-update` back to `$MARKER`.
4. If no marker existed, leave it absent until Step 7.1.
5. If `$MARKER` is a symlink/junction, do not follow it; stop and report.

The backup of the old skill directory also contains the old marker, so a failed
replacement can be rolled back.

**Do not run `apply_into_proj.py --update` for this.** It applies a profile and
replaces every differing skill; it cannot honor a per-resource approval list or
preserve local customizations. Use it for initial applies, not for this
reviewed update.

#### 6.3 Update the manifest

If `.agents/skills/.apply-into-proj.json` exists and parses as JSON, refresh it
after the resources are updated:

- keep `schema`, `source`, and any fields you do not understand;
- set `commit` to the snapshot commit only when the snapshot source matches
  the manifest's `source`; if they differ, report the mismatch and ask before
  changing the commit;
- set `applied_at` to the current UTC time;
- set `skills` to the LWA-sourced skill directories now present;
- add `"version": "<latest>"`.

Write it atomically (temporary sibling file, then replace). Only rewrite a
regular file; if the manifest is a symlink or a directory, report it and leave
it untouched. If it is malformed, report it and leave it untouched. Do not
create a manifest that did not exist; the version marker is sufficient.

#### 6.4 Handle the Claude Code mirror

- `.claude/skills` is a symlink/junction to `.agents/skills` → no separate
  update; verify it still resolves.
- `.claude/skills` is an independent copy → update the changed skill directories
  there too, after the canonical copy. Include them in the change list. If that
  copy contains `updating-lwa-resources`, give its `.lwa-version` the same value
  as the canonical marker after validation, so both copies report the same
  version.
- `.claude/skills` is a plain file (a materialized symlink from a checkout) →
  report it; do not delete or replace it without approval.
- Never touch `~/.claude/skills`.

For other harness mirrors (`.windsurf/skills`, `.kiro/skills`, `.qwen/skills`,
etc.), ask before updating; do not guess.

### 7. Validate, advance the marker, and report

For each updated skill, verify:

- `SKILL.md` exists and has frontmatter;
- `name` matches the directory name;
- `description` is present;
- links under `references/`, `scripts/`, and `assets/` resolve;
- the whole directory was copied, not just `SKILL.md`.

If validation fails for an updated skill, restore that skill (and any mirror
copy) from the backup, restore the previous manifest if it was already
rewritten, report the failure, and do not advance the marker. A failed run is
the one case where the backup directory stays on disk: keep it, and report its
path so the user can inspect or restore.

Smoke-test updated scripts with `--help` only. Never run a downloaded script and
never run a project script that could modify state as part of validation. If the
project has `apply_into_proj.py`, its `--check --skills <updated>` mode is a safe
validation aid (it does not write); do not use `--update`.

#### 7.1 Advance the version marker

Write the marker only when:

- every update-available/new item is either applied or explicitly accepted by
  the user as a deliberate local divergence; **and**
- validation passed; **and**
- nothing the user deferred remains.

```sh
printf '%s\n' "$LATEST" > "$MARKER"
```

Before writing, re-check that `$SKILL_DIR` is a real directory (not a
symlink/junction) and that `$MARKER` is either absent or a regular file. If not,
stop and report; do not write through a link.

Re-read the marker immediately before writing. If it already equals `$LATEST`,
leave it alone. If it is newer than `$LATEST` (another process updated the
project during this run), do not downgrade it; report the conflict and stop.

If the user said "not now" to any item, keep the old marker and say why: the
next run must surface the deferred work again. If the local marker was missing
and everything already matched latest, ask before creating it.

#### 7.2 Delete the rollback copies

The backup was a rollback point for this run, not a deliverable, and it is
already covered by the change list the user approved, so it needs no second
confirmation the way the temp snapshot does. Once every updated skill passed
validation and the marker is settled, remove exactly the timestamp directory
this run created, unless the user asked to keep it:

```sh
case "$BACKUP" in
  "$PROJECT_ROOT/.agents/skills/.lwa-update-backup/"*/) rm -rf -- "$BACKUP" ;;
  *) echo "refusing: $BACKUP is not the path created in Step 6.1" >&2 ;;
esac
```

Rules for this deletion:

- Delete only `$BACKUP` (the exact path created in Step 6.1). Never
  `.agents/skills/.lwa-update-backup` itself, never a wildcard, never another
  timestamp directory from an earlier run. This is the only `rm -rf` this skill
  allows, and only behind the path guard above.
- Re-check that `$BACKUP` is a real directory inside
  `$PROJECT_ROOT/.agents/skills/.lwa-update-backup/` and is not a symlink or
  junction before deleting. If it is not what you created, stop and report.
- If the user asked to keep the backups, do not delete anything; report the path
  as retained at their request.
- If validation failed or the run was aborted, skip this step and keep the copy
  for rollback.

Afterwards, remove the parent directory only when it is now empty **and** this
run created it:

```sh
BACKUP_ROOT="$PROJECT_ROOT/.agents/skills/.lwa-update-backup"
[ -d "$BACKUP_ROOT" ] && rmdir "$BACKUP_ROOT" 2>/dev/null || true
```

Leaving an empty `.lwa-update-backup/` in a project advertises a backup store
that no longer exists, so prefer removing it; never remove it when another
run's directory is still inside.

#### 7.3 Report

Then:

```sh
git -C "$PROJECT_ROOT" status --short
```

Expected changes are the approved skill directories, the manifest, the version
marker, and optional mirror copies. No backup directory should appear. If
unrelated changes appear, stop and report them; do not hide them.

Report using the shape below, in the user's language:

```text
LWA check: local 0.1.0 -> latest 0.2.0
Source: https://github.com/mistgc/live-with-agents @ <commit>
Snapshot: <absolute path> (still present / cleaned)

Updated:    n - <names>
Added:      n - <names>
Merged:     n - <names>
Kept local: n - <names> (reason)
Deferred:   n - <names> (marker left at 0.1.0)
Removed:    n - <names> (rollback copy taken, then cleaned)
Marker:    .lwa-version = 0.2.0 / unchanged because ...
Backups:   none retained (rollback copies deleted after validation) / kept at .agents/skills/.lwa-update-backup/<timestamp>/ at your request / kept for a failed run at ...
Validation: passed / list failures
Git status: only the expected files; nothing committed
Cleanup:   pending separate confirmation / completed / declined by the user
```

If the project is already current, the whole report is one line: "Already at
latest `<version>`; no download, no changes."

### 8. Clean up the snapshot - only after a separate confirmation

**Never clean up automatically.** A successful update is not permission to
delete the snapshot. The snapshot is useful if the user wants to inspect a diff
or roll back a merge.

Use the **installed skill's** cleanup script, never the snapshot's copy, and
first run it **without** `--yes`:

```sh
"$PY" "$SKILL_DIR/scripts/cleanup_lwa_download.py" \
  --path "$SNAPSHOT" \
  --project "$PROJECT_ROOT"
```

It prints, without deleting:

- the exact absolute path;
- the marker schema, version, commit, and download time;
- the file/dir/link counts and total size;
- every top-level entry with its size/count;
- what will **not** be touched: the project's skill directories, the
  `updating-lwa-resources/.lwa-version` marker, and any rollback copies the
  user asked to keep.

Relay that scope to the user and force the destructive nature into the open:

> **Destructive cleanup - confirm before deleting**
>
> Path: `<absolute path>`
> Contents: `<files, dirs, links, size; top-level entries>`
> Will NOT touch: project skills, the version marker, or any retained rollback copies.
>
> Deleting this path cannot be undone. Reply with an explicit yes to delete
> **only this snapshot**.

Wait for an explicit confirmation of that exact path. Only then run:

```sh
"$PY" "$SKILL_DIR/scripts/cleanup_lwa_download.py" \
  --path "$SNAPSHOT" \
  --project "$PROJECT_ROOT" \
  --yes
```

If the user declines, leave the snapshot and report its path. Do not delete it
later in the same session without asking again. If the session ends, the
snapshot remains; the user can run the cleanup script manually.

The cleanup script refuses to proceed when:

- the path is not a directory, is a symlink/junction, or is a protected path;
- the path is outside the system temp dir and
  `<project>/.agents/local/tmp/`;
- the path has no valid `.lwa-download.json`, or the marker's `destination` does
  not match the path;
- the path contains the project or the current directory.

Those refusals are intentional. Do not bypass them with `rm -rf`; inspect the
path and ask the user.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Auto-running an update because the project "looks stale" | A stale marker is a finding, not consent. Check when asked; wait for an approved change list before writing. |
| Treating a failed version fetch as "up to date" | Stop and report the network failure. Never assume. |
| Comparing version strings lexically | Compare major/minor/patch as integers. |
| Downloading when the marker already equals latest | Equal means stop. No download, no diff, no cleanup. |
| Blindly replacing every differing skill | A difference may be a local customization. Inspect, classify, and propose. |
| Running `apply_into_proj.py --update` for this workflow | It replaces all conflicts by profile; it cannot honor a per-item approval list. |
| Adding every new upstream skill automatically | New skills are proposals. The user may have omitted them intentionally. |
| Deleting an upstream-removed skill without naming it | Report and keep by default; deletion needs explicit per-item approval. |
| Advancing the `.lwa-version` marker while items are deferred | Keep the old marker so the next run surfaces the deferred work. |
| Leaving `.agents/skills/.lwa-update-backup/` behind after a successful update | The rollback copy is temporary. Delete the timestamp directory this run created once validation passes; keep it only for a failed run or when the user asks. |
| Deleting a backup directory with a wildcard or without asking | Remove only the exact `$BACKUP` path this run created, after checking it is a real directory; keep it if the user asked to retain rollback copies. |
| Replacing `updating-lwa-resources` without preserving its `.lwa-version` | The marker is inside that directory. Back it up and restore it during the replacement; see Step 6.2. |
| Writing the marker through a symlinked skill directory | Stop. A link points at the source checkout; use a copied install so the marker stays project-local. |
| Cleaning up the snapshot right after the update | Cleanup is separate and destructive. List the exact scope and ask again. |
| Running cleanup with `--yes` because the update was approved | Update approval is not cleanup approval. Show the dry-run scope and get an explicit confirmation for that exact path. |
| Using `rm -rf` on the temp parent or a project path | Use the cleanup script for the snapshot; for the rollback copy, only the guarded `rm -rf "$BACKUP"` of the exact path this run created. |
| Downloading into a tracked project directory | Use the system temp dir or a git-ignored `.agents/local/tmp/`. |
| Running scripts from the downloaded tree | The snapshot is data. Never execute it. |
| Treating a failed submodule download as "third-party skills removed" | Report the third-party comparison as unavailable, not removed. |
| Forgetting the `.claude/skills` mirror | Check whether it is a link, junction, or copy; update copies after the canonical skills. |
| Treating a user-authored skill as LWA | Use the manifest and the latest catalog; unknown provenance is not LWA. |
| Assuming a matching `.lwa-version` proves no local drift | The marker is a gate, not a content audit. If the user asks, verify the files. |
| Committing the update without being asked | Report `git status --short`; do not commit. |

## Pre-Finish Checklist

- [ ] The run was requested by the user, and nothing was updated without an
      approved change list.
- [ ] Latest `.lwa-version` was fetched fresh; failure was not treated as "current".
- [ ] Local marker was read and classified; equal/ahead/malformed states stopped
      correctly.
- [ ] The snapshot is under an allowed temp root, its version was verified, and
      no downloaded script was run.
- [ ] Every local LWA resource was classified; local modifications were
      preserved or explicitly approved for merge.
- [ ] The change list was presented before any write; the user approved a
      concrete set, with deletions named separately.
- [ ] A rollback copy was created before writing; the manifest and Claude
      mirror were handled.
- [ ] Validation passed; the marker was advanced only if no work was deferred.
- [ ] The rollback copy directory was deleted after validation (or kept for a
      failed run, or retained because the user asked).
- [ ] If the skill updated itself, its `.lwa-version` marker survived the
      directory replacement.
- [ ] Cleanup scope was shown; cleanup ran only after a separate explicit
      confirmation, or was declined and the path was reported.
- [ ] `git status --short` shows only expected changes; nothing was committed.
- [ ] The final report covers versions, source commit, changes, rollback-copy
      outcome, validation, and cleanup status.

## References

- Live with Agents: <https://github.com/mistgc/live-with-agents>
- Apply runbook (read directly, never installed):
  <https://github.com/mistgc/live-with-agents/blob/main/docs/apply-into-proj.md>
- Agent Skills specification: <https://agentskills.io/specification>
