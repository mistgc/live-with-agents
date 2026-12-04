---
name: apply-into-proj
description: Use when the user asks to apply the live-with-agents repository into the current project — syncing its project-local agent resources, currently skills, into `.agents/skills/`. Triggers include "apply live-with-agents to this project", "install this repo's skills here", "use these skills in this project", or "update the project-local skills from live-with-agents". Applies only project-local resources; never user-global directories; never overwrites differing skills without `--update`; does not run `init-agent-harness` or commit unless asked.
disable-model-invocation: true
---

# Apply into Project

## Overview

**Apply** this repository's resources into the current project. Today the only
resource kind is **Skills**: every directory containing `SKILL.md` under
`skills/` (self-authored) or `awesome-skills/*/skills/` (third-party
collections). The installer discovers them by scanning; it does not carry a
hardcoded skill list.

The canonical target is:

```text
<project>/.agents/skills/<skill-name>/
```

This is a project-local copy, not a user-global install. The full runbook,
including Claude Code compatibility, conflict handling, verification, and
uninstall, is:

<https://github.com/mistgc/live-with-agents/blob/main/docs/apply-into-proj.md>

## When to Use

Use this skill when the user asks to:

- apply `live-with-agents` to the current project;
- install this repository's skills into the project;
- use these skills here;
- update or re-sync the project-local resources from `live-with-agents`.

Do **not** use it merely to browse this repository, read one skill, or install
unrelated third-party skills. Ask before modifying a project when the request is
ambiguous.

For an **update of resources already in a project** where local edits may need
to survive, prefer the manual-only `updating-lwa-resources` skill. It checks the
project's skill-local `.lwa-version` marker, compares with agent judgment, and
applies only an approved per-resource change list. This skill's `--update` is a profile-level
replace for reviewed conflicts, not a general review workflow.

## Hard Rules

1. **Project-local only.** Write to `<project>/.agents/skills/`. Never write to
   `~/.agents/skills`, `~/.claude/skills`, `~/.config/opencode/skills`, or any
   other user-global directory.
2. **Do not overwrite.** Existing differing skills are conflicts. Only
   `--update` may replace them; it backs up the old copy first.
3. **Do not delete.** Never remove an existing skill or the whole
   `.agents/skills/` tree.
4. **Copy complete directories.** Include `SKILL.md`, `references/`, `scripts/`,
   and `assets/`. Copying only `SKILL.md` breaks the skill.
5. **Do not copy the source repo's `.agents/skills` shims.** The canonical source
   is `skills/<name>/` and `awesome-skills/*/skills/<name>/`.
6. **Apply is not run.** Do not execute skill scripts, run
   `init-agent-harness`, or edit `AGENTS.md` during the apply.
7. **Do not commit** unless the user explicitly asks. Report
   `git status --short` instead.
8. **Stop if the source is unavailable.** Do not fabricate skill content.

## Workflow

### 1. Locate the target project

```sh
PROJECT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
```

Use the repository root, not a nested working directory.

### 2. Locate the source checkout

If the current directory is a `live-with-agents` checkout:

```sh
SRC="$(git -C "$PWD" rev-parse --show-toplevel)"
```

Otherwise clone to a temporary directory:

```sh
SRC="$(mktemp -d)/live-with-agents"
git clone --depth 1 https://github.com/mistgc/live-with-agents.git "$SRC"
```

Do not clone the source inside the target project. Keep `$SRC` until the apply
and verification finish.

### 3. Inspect what will be applied

```sh
PY=python3
command -v python3 >/dev/null 2>&1 || PY=python

"$PY" "$SRC/scripts/apply_into_proj.py" --list
```

Profiles are discovered from the checkout:

| Profile | Contents |
|---|---|
| `recommended` | self-authored skills not marked manual-only (default) |
| `all` | all self-authored skills, including manual-only ones |
| `third-party` | skills under `awesome-skills/*/skills/` |
| `everything` | all discovered skills |

Use `--skills a,b,c` for an exact set. The source repository is authoritative;
do not assume the lists above are fixed.

### 4. Dry-run, then apply

```sh
"$PY" "$SRC/scripts/apply_into_proj.py" \
  --source "$SRC" \
  --project "$PROJECT_ROOT" \
  --dry-run

"$PY" "$SRC/scripts/apply_into_proj.py" \
  --source "$SRC" \
  --project "$PROJECT_ROOT"
```

Use `--profile all` only when the user wants the manual-only skills too. Use
`--profile third-party` for `awesome-skills` collections. `--update` is only for
reviewed conflicts.

### 5. Claude Code compatibility

Claude Code reads `.claude/skills/`, not `.agents/skills/`. If the project uses
Claude Code, add a compatibility layer after the apply. Prefer a whole-directory
symlink when `.claude/skills` does not exist:

```sh
if [ -e "$PROJECT_ROOT/.claude/skills" ] || [ -L "$PROJECT_ROOT/.claude/skills" ]; then
  echo "EXISTS: inspect .claude/skills; do not replace it"
else
  mkdir -p "$PROJECT_ROOT/.claude"
  ln -s ../.agents/skills "$PROJECT_ROOT/.claude/skills"
fi
```

On Windows, use a junction (`cmd /c mklink /J`) or copy the directories. Never
write to `~/.claude/skills`. The runbook has the full Windows and existing-
directory procedure.

### 6. Verify and report

```sh
"$PY" "$SRC/scripts/apply_into_proj.py" \
  --project "$PROJECT_ROOT" \
  --check \
  --profile recommended
```

Then:

- confirm each applied directory has `SKILL.md` plus its bundled resources;
- confirm `.claude/skills/<name>/SKILL.md` is readable when the mirror was made;
- run `git -C "$PROJECT_ROOT" status --short`;
- report source URL, commit SHA, profile, applied/skipped/conflict lists, Claude
  mirror status, validation result, and that nothing was committed.

If `--check` fails or the git status shows unrelated changes, stop and report;
do not hide the failure.

## Notes

- The installer writes `.agents/skills/.apply-into-proj.json` as a manifest of
  applied skills. It is a record, not a skill; do not load it.
- `--link` is for development only. Default copy mode keeps the target project
  self-contained.
- For conflicts, inspect the diff, then either re-run with `--update` (which
  backs up the old copy) or ask the user to merge.
