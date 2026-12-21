# Applying Live with Agents into a Project

- **Status:** ready
- **Date:** 2026-12-07
- **Audience:** any coding agent that can read files and run shell commands
- **Purpose:** apply this repository's project-local agent resources (currently skills) into the current project's `.agents/` harness
- **Installer:** [`../scripts/apply_into_proj.py`](../scripts/apply_into_proj.py)
- **Repository:** <https://github.com/mistgc/live-with-agents>
- **Not a skill:** this runbook is read directly from the repository. Do not copy it into a project as a skill.

**How to use this document:** give this path or URL to an agent, or say:

> “Read https://github.com/mistgc/live-with-agents/blob/main/docs/apply-into-proj.md and apply live-with-agents to this project.”

The document is self-contained. It is intentionally **not** shipped as a skill,
so running it never leaves a copy of the runbook in the target project.

> **Agent note**
>
> This is a runbook, not background reading. When the user asks you to apply
> live-with-agents to the current project, read **§0–§1**, choose a profile in
> **§3**, and execute **§4**. Expand the conflict, Claude Code, or harness
> sections only when they apply.
>
> **An apply writes only to the project-local `.agents/skills/` directory.**
> Never write to user-global directories, never overwrite a differing skill
> without `--update`, and never run `init-agent-harness` during the apply.
> **Third-party skills are opt-in.** Never install `awesome-skills/` skills by
> default; install them only when the user explicitly asks, and always tell the
> user they were skipped and how to opt in.

### When to Run This

Run this runbook when any of the following is true:

- The user asks to apply `live-with-agents` to this project.
- The user asks to use this repository's skills in this project.
- The user asks to install, sync, or update this repository's project-local
  resources.
- The user points you at this document and asks you to execute it.

If you are only browsing the repository, reading one skill, or answering a
question about the repository, **do not modify the user's project**. Ask first.

---

## 0. At a Glance

1. Resolve the target **project root** (`PROJECT_ROOT`).
2. Locate or clone the **source checkout** (`SRC`).
3. Inspect the discovered catalog with `--list` and choose a profile (default:
   self-authored skills only; `awesome-skills/` third-party skills are skipped
   unless the user explicitly asks for them).
4. Run a `--dry-run`, then apply.
5. If the project uses Claude Code, add the `.claude/skills/` compatibility layer.
6. Run `--check`, report the result (including the skipped third-party skills),
   and do not commit unless asked.

---

## 1. Hard Rules

| # | Rule |
|---|---|
| R1 | **Project-local only.** The target is `<project>/.agents/skills/<name>/`. Never write to `~/.agents/skills`, `~/.claude/skills`, `~/.config/opencode/skills`, or any other user-global directory. |
| R2 | **Do not overwrite.** If a differing skill already exists, report a conflict and stop. Only an explicit `--update` may replace it, after the installer backs it up. |
| R3 | **Do not delete.** Never remove an existing skill or the whole `.agents/skills/` tree. Uninstall only explicitly listed directories. |
| R4 | **Apply complete directories.** Include `SKILL.md`, `references/`, `scripts/`, and `assets/`. Copying only `SKILL.md` breaks the skill. |
| R5 | **Do not copy the source repo's `.agents/skills` shims.** Those are this repository's own development wiring; on Windows they may be plain files containing paths. The canonical source is `skills/<name>/` or `awesome-skills/*/skills/<name>/`. |
| R6 | **Apply is not run.** Do not execute skill scripts, run `init-agent-harness`, or edit `AGENTS.md` during the apply. |
| R7 | **Do not auto-initialize the harness.** Run `init-agent-harness` only when the task actually is harness initialization, refresh, audit, or migration. It audits before writing and asks for approval. |
| R8 | **Do not commit.** Unless the user explicitly asks, do not `git add` or `git commit`. Report `git status --short` instead. |
| R9 | **Do not apply empty placeholders.** Empty directories under `skills/` do not contain `SKILL.md` and are not discovered. |
| R10 | **Stop if source equals target.** In the live-with-agents repository itself, `.agents/skills/` is already wired to `skills/`; do not apply the repository into itself. |
| R11 | **Stop if the source is unavailable.** If there is no checkout and cloning fails, report it. Do not fabricate skill content. |
| R12 | **Ask when unsure.** If the project root, Claude compatibility, third-party collections, or conflict handling is unclear, ask before writing. |
| R13 | **Third-party skills are opt-in.** Never install skills under `awesome-skills/` by default or on your own initiative. `recommended` and `all` exclude them, and the installer prints a notice listing what was skipped. Select `--profile third-party` (or `--profile everything` / `--skills` with third-party names) only when the user explicitly asks to install those skills. Always tell the user they were skipped and how to opt in. |

---

## 2. Where Resources Go

### 2.1 Project Root

```sh
PROJECT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
printf '%s\n' "$PROJECT_ROOT"
```

- Prefer the repository root, not a nested working directory.
- In a larger repository, apply beside the `.agents/` harness at the root.
- If the project is not a git repository, use `pwd`; honor an explicit path from
  the user.

### 2.2 Target Layout

```text
<project>/
├── .agents/
│   ├── skills/                         # project-local resources
│   │   ├── writing-agent-rules/
│   │   │   ├── SKILL.md
│   │   │   ├── references/
│   │   │   └── scripts/
│   │   ├── updating-lwa-resources/
│   │   │   ├── SKILL.md
│   │   │   └── .lwa-version            # project marker (written by the installer)
│   │   └── .apply-into-proj.json      # apply manifest (written by the installer)
│   └── notes/  rules/  local/          # existing harness; do not touch
└── .claude/
    └── skills -> ../.agents/skills     # optional Claude Code compatibility layer
```

### 2.3 Why `.agents/skills`

`.agents/skills/` is the cross-agent project-local convention. Pi, Codex, Cursor,
Gemini CLI, GitHub Copilot, OpenCode, Amp, and others scan it (some also support
`.claude/skills/` as a compatibility path). Keep the canonical copy here and
mirror it only for harnesses that read their own directory.

> Scan locations change between harness versions. Verify the result against the
> current harness documentation and a fresh session.

---

## 3. What Gets Applied

### 3.1 Discovery, Not a Hardcoded List

The installer scans the source checkout:

- **Self-authored skills:** any directory containing `SKILL.md` under `skills/`.
- **Third-party skills:** any directory containing `SKILL.md` under
  `awesome-skills/*/skills/`; the collection name is the directory between
  `awesome-skills/` and `skills/`.
- A nested `SKILL.md` inside a skill directory is treated as a bundled resource,
  not as a separate skill.
- Frontmatter `disable-model-invocation: true` marks a skill **manual-only** and
  excludes it from the `recommended` profile.

There is no hardcoded skill list in the installer. The catalog below reflects the
current checkout and is useful for orientation.

### 3.2 Current Catalog

Self-authored skills (`skills/`):

| Skill | Purpose | Manual-only |
|---|---|---|
| `restate` | Restate the user's intent before acting | no |
| `document-translator` | Create language-suffixed Markdown translations | no |
| `conventional-commit` | Write Conventional Commits messages | no |
| `writing-quality-contract` | Write pre/post/invariant quality contracts | no |
| `writing-project-notes` | File concluded work as typed project notes | no |
| `retrieving-project-notes` | Scan note frontmatter, then read relevant notes | no |
| `writing-agent-rules` | Turn constraints into scoped, checkable rules | no |
| `updating-lwa-resources` | Check and update LWA resources already in a project | no |
| `init-agent-harness` | Audit and scaffold the `.agents/` harness | no |

Third-party collection (`awesome-skills/obsidian-skills/skills/`):

- `defuddle`, `json-canvas`, `obsidian-bases`, `obsidian-cli`,
  `obsidian-markdown`.

> **Removed skill.** `apply-into-proj` is no longer a skill; this runbook
> replaces it and is never installed. A project that still has
> `.agents/skills/apply-into-proj/` from an earlier revision can treat it as an
> upstream-removed resource: report it, and delete it only with explicit user
> approval. Do not remove it during a normal apply.

### 3.3 Profiles

Profiles are computed from the scanned catalog:

| Profile | Selection | Current Count |
|---|---|---|
| `recommended` | self-authored skills that are not manual-only | 9 |
| `all` | all self-authored skills | 9 |
| `third-party` | all skills under `awesome-skills/*/skills/` | 5 |
| `everything` | every discovered skill | 14 |

Use `--skills a,b,c` for an exact set. The source checkout is authoritative; the
counts above are examples, not installer constants.

**Dependencies.** `init-agent-harness` writes READMEs that link
`.agents/skills/init-agent-harness/references/` and
`.agents/skills/writing-agent-rules/references/`, and its conformance check
expects the note and rule authoring skills. Install it with
`--profile all`, not by itself.

**Third-party collections (opt-in).** Skills under `awesome-skills/*/skills/`
are never installed by default. `recommended` (the default) and `all` select
only self-authored skills; when third-party skills are discovered but not
selected, the installer prints a notice listing the skipped skills and the
`--profile third-party` opt-in. Run `--profile third-party` only when the user
explicitly asks to install those capabilities, and never infer that request
from silence. If the user has not asked, list the skipped third-party skills in
the report and leave the choice to them. The `awesome-skills` submodules may
need:

```sh
git -C "$SRC" submodule update --init --recursive --depth 1
```

---

## 4. Running the Apply

### 4.1 Locate the Source Checkout

If the current directory is a `live-with-agents` checkout:

```sh
SRC="$(git -C "$PWD" rev-parse --show-toplevel)"
```

Otherwise use a user-provided path or clone to a temporary directory:

```sh
SRC="${LWA_SRC:-}"
if [ -z "$SRC" ]; then
  SRC="$(mktemp -d)/live-with-agents"
  git clone --depth 1 https://github.com/mistgc/live-with-agents.git "$SRC"
fi

test -d "$SRC/skills" || {
  echo "ERROR: $SRC is not a live-with-agents checkout"
  exit 1
}
git -C "$SRC" rev-parse --short HEAD 2>/dev/null || echo "not a git checkout"
```

Notes:

- **Do not clone the source inside the target project.** Use a temporary
  directory or a separate user-provided path.
- Keep `$SRC` until the apply and `--check` finish.
- Record the source commit in the final report.
- For a reproducible version, check out a tag or commit before applying.
- If `SRC` equals `PROJECT_ROOT`, stop: this repository is already wired.

### 4.2 Inspect the Catalog

```sh
PY=python3
command -v python3 >/dev/null 2>&1 || PY=python

"$PY" "$SRC/scripts/apply_into_proj.py" --list
```

This prints discovered collections, each skill's manual-only marker, and the
computed profiles. It writes nothing.

### 4.3 Dry-Run, Then Apply

```sh
"$PY" "$SRC/scripts/apply_into_proj.py" \
  --source "$SRC" \
  --project "$PROJECT_ROOT" \
  --profile recommended \
  --dry-run

"$PY" "$SRC/scripts/apply_into_proj.py" \
  --source "$SRC" \
  --project "$PROJECT_ROOT" \
  --profile recommended
```

Other profiles:

```sh
# All self-authored skills, including manual-only ones
"$PY" "$SRC/scripts/apply_into_proj.py" \
  --source "$SRC" --project "$PROJECT_ROOT" --profile all

# Third-party collections only (only when the user explicitly asks for them)
"$PY" "$SRC/scripts/apply_into_proj.py" \
  --source "$SRC" --project "$PROJECT_ROOT" --profile third-party
```

What the installer does:

- Validates source skills before writing: frontmatter, name/directory match,
  description length, and bundled links under `references/`, `scripts/`,
  `assets/`.
- Applies only missing skills; identical existing skills are `unchanged`.
- Leaves differing skills untouched as `CONFLICT` and exits `2`.
- `--update` replaces conflicts after backing them up to
  `.agents/skills/.apply-into-proj-backup/<timestamp>/<name>/`.
- Copies whole directories, skipping `__pycache__`, `.pyc`, `.DS_Store`, `.git`.
- Ignores `.lwa-version` when comparing skill content. After a clean apply or
  update, if `updating-lwa-resources` is in the selected set, writes the source
  checkout's root `.lwa-version` into
  `.agents/skills/updating-lwa-resources/.lwa-version` so the skill can detect
  when the project is outdated. The marker is not written when there are
  conflicts, errors, or validation failures, or in `--link` mode.
- Validates the applied copies again.
- Writes `.agents/skills/.apply-into-proj.json` with source, commit, timestamp,
  profile, and the applied skill list.
- When third-party skills are discovered but none is selected (the default
  run), prints a notice listing the skipped `awesome-skills/` skills and the
  `--profile third-party` opt-in. Third-party skills are never selected
  implicitly.
- `--check` validates selected skills without writing.
- `--link` is for development only; default copy mode keeps the project
  self-contained.

Exit codes: `0` success, `2` unresolved conflict, `1` argument/source/validation
error.

### 4.4 Manual Fallback

If Python is unavailable, copy the current `recommended` set explicitly. Do not
run `cp -R "$SRC/skills/"*` — that also copies manual-only skills and empty
placeholders. Never copy `awesome-skills/` in the fallback unless the user
explicitly asks for those third-party skills, and tell the user they were
skipped.

```sh
TARGET="$PROJECT_ROOT/.agents/skills"
mkdir -p "$TARGET"

for name in \
  restate \
  document-translator \
  conventional-commit \
  writing-quality-contract \
  writing-project-notes \
  retrieving-project-notes \
  writing-agent-rules \
  updating-lwa-resources \
  init-agent-harness
do
  src="$SRC/skills/$name"
  dst="$TARGET/$name"

  if [ -e "$dst" ] || [ -L "$dst" ]; then
    if diff -r "$src" "$dst" >/dev/null 2>&1; then
      echo "unchanged  $name"
    else
      echo "CONFLICT   $name (left untouched)"
    fi
  else
    cp -R "$src" "$dst"
    echo "applied    $name"
  fi
done

if [ -d "$TARGET/updating-lwa-resources" ]; then
  cp "$SRC/.lwa-version" "$TARGET/updating-lwa-resources/.lwa-version"
fi
```

Windows PowerShell minimal version:

```powershell
$Project = (git rev-parse --show-toplevel)
$Src = $env:LWA_SRC   # absolute path to the live-with-agents checkout
$Target = Join-Path $Project ".agents\skills"
New-Item -ItemType Directory -Force $Target | Out-Null

$Names = @(
  "restate", "document-translator", "conventional-commit",
  "writing-quality-contract", "writing-project-notes",
  "retrieving-project-notes", "writing-agent-rules",
  "updating-lwa-resources", "init-agent-harness"
)

foreach ($Name in $Names) {
  $From = Join-Path $Src "skills\$Name"
  $To = Join-Path $Target $Name
  if (Test-Path $To) {
    Write-Host "EXISTS $Name (compare before overwriting)"
  } else {
    Copy-Item -Recurse -Force $From $To
    Write-Host "applied $Name"
  }
}

if (Test-Path (Join-Path $Target "updating-lwa-resources")) {
  Copy-Item -Force (Join-Path $Src ".lwa-version") `
    (Join-Path $Target "updating-lwa-resources\.lwa-version")
}
```

The manual path does not provide conflict backups or generic validation. Prefer
the installer. At minimum, verify that every directory has `SKILL.md` with a
non-empty `name` and `description`, and that `name` matches the directory.

---

## 5. Claude Code Compatibility

Claude Code reads `.claude/skills/`, not `.agents/skills/`. If the project uses
Claude Code (the `.claude/` directory exists, or the user says so), add the
compatibility layer.

### 5.1 Preferred: Whole-Directory Symlink

Only when `.claude/skills` is absent (`-e` false and `-L` false):

```sh
if [ -e "$PROJECT_ROOT/.claude/skills" ] || [ -L "$PROJECT_ROOT/.claude/skills" ]; then
  echo "EXISTS: $PROJECT_ROOT/.claude/skills (inspect it; do not replace)"
else
  mkdir -p "$PROJECT_ROOT/.claude"
  ln -s ../.agents/skills "$PROJECT_ROOT/.claude/skills"
fi
```

Verify it is a directory link, not a plain file:

```sh
test -d "$PROJECT_ROOT/.claude/skills" && \
test -f "$PROJECT_ROOT/.claude/skills/restate/SKILL.md" && \
echo "Claude skills link OK"
```

### 5.2 Existing `.claude/skills/` Directory

Do not replace the directory. Link only missing skills:

```sh
for name in init-agent-harness updating-lwa-resources \
            restate document-translator conventional-commit \
            writing-quality-contract writing-project-notes \
            retrieving-project-notes writing-agent-rules
do
  src="$PROJECT_ROOT/.agents/skills/$name"
  [ -d "$src" ] || continue
  link="$PROJECT_ROOT/.claude/skills/$name"
  if [ -e "$link" ] || [ -L "$link" ]; then
    echo "EXISTS   $link (not overwritten)"
    continue
  fi
  ln -s "../../.agents/skills/$name" "$link"
done
```

For an existing item: keep it if the content matches; report a conflict if it
differs. Do not overwrite.

### 5.3 Windows: Junction First, Copy as Fallback

Windows symlinks usually require Developer Mode or admin rights. In Git Bash, if
`ln -s` fails, use a junction (a directory link that normally works for regular
users):

```bat
cd /d "<project>"
if not exist ".claude" mkdir ".claude"
if not exist ".claude\skills" cmd /c mklink /J ".claude\skills" "%CD%\.agents\skills"
```

If `.claude\skills` already exists, create per-skill junctions only for missing
skills:

```bat
cmd /c mklink /J ".claude\skills\restate" "%CD%\.agents\skills\restate"
```

If both symlink and junction fail, copy:

```bat
xcopy /E /I /Y ".agents\skills\restate" ".claude\skills\restate"
```

A copied `.claude/skills` is an independent copy; updates must be applied to both
locations. Report this in the final summary.

### 5.4 Traps

- If `.claude/skills` is a **plain file** whose content looks like
  `../.agents/skills/`, a symlink was materialized during checkout. Claude will
  not treat it as a directory. Report it; do not pretend the apply succeeded.
  Remove and recreate only with user approval.
- Never write to `~/.claude/skills`; that is user-global.
- If the current Claude Code version does not follow directory links, use copies
  and say so in the report.

### 5.5 Other Harnesses

| Harness | Project-local path | Handling |
|---|---|---|
| Pi, Codex, Cursor, Gemini CLI, GitHub Copilot, OpenCode, Amp | `.agents/skills/` | No extra step |
| Claude Code | `.claude/skills/` | Compatibility layer (§5.1–5.3) |
| Windsurf | `.windsurf/skills/` | Mirror when needed |
| Kiro | `.kiro/skills/` | Mirror when needed |
| Qwen Code | `.qwen/skills/` | Mirror when needed |
| Other | Check the harness docs | Ask the user; do not guess |

Mirroring means copying or linking the same skill directories into that
harness's project path. The canonical source remains `.agents/skills/`.

If a harness does not scan `.agents/skills/`, first add that directory to its
**project-level** skills configuration (relative to the project root). Mirror
only when configuration is unsupported, and say so in the report. Do not fall
back to a user-global directory.

---

## 6. Verification

### 6.1 Installer Check

```sh
"$PY" "$SRC/scripts/apply_into_proj.py" \
  --project "$PROJECT_ROOT" \
  --check \
  --profile recommended
```

For the `all` profile:

```sh
"$PY" "$SRC/scripts/apply_into_proj.py" \
  --project "$PROJECT_ROOT" \
  --check \
  --profile all
```

Use `--skills a,b,c` for a custom set. Expect `OK` for every skill and
`Summary: N/N skills valid`, exit code `0`.

### 6.2 Files and Bundled Resources

```sh
find "$PROJECT_ROOT/.agents/skills" -maxdepth 2 -name SKILL.md | sort
```

Check the obvious bundled resources for skills that were applied:

```sh
for rel in \
  init-agent-harness/references/state-lifecycle.md \
  init-agent-harness/references/project-notes-schema.md \
  writing-agent-rules/references/agent-rules-schema.md \
  writing-agent-rules/scripts/scan_rules.py \
  retrieving-project-notes/scripts/scan_notes.py
do
  skill="${rel%%/*}"
  [ -d "$PROJECT_ROOT/.agents/skills/$skill" ] || continue
  test -f "$PROJECT_ROOT/.agents/skills/$rel" || echo "MISSING $rel"
done
```

### 6.3 Script Smoke Tests

Run only `--help`; this does not modify the project. Run only for skills that
were applied:

```sh
if [ -f "$PROJECT_ROOT/.agents/skills/retrieving-project-notes/scripts/scan_notes.py" ]; then
  "$PY" "$PROJECT_ROOT/.agents/skills/retrieving-project-notes/scripts/scan_notes.py" --help
fi
if [ -f "$PROJECT_ROOT/.agents/skills/writing-agent-rules/scripts/scan_rules.py" ]; then
  "$PY" "$PROJECT_ROOT/.agents/skills/writing-agent-rules/scripts/scan_rules.py" --help
fi
if [ -f "$PROJECT_ROOT/.agents/skills/updating-lwa-resources/scripts/download_lwa_resources.py" ]; then
  "$PY" "$PROJECT_ROOT/.agents/skills/updating-lwa-resources/scripts/download_lwa_resources.py" --help
  "$PY" "$PROJECT_ROOT/.agents/skills/updating-lwa-resources/scripts/cleanup_lwa_download.py" --help
fi
```

### 6.4 Discovery Check

- In a harness that supports `/skill:` (for example Pi), confirm
  `/skill:restate` loads.
- In Claude Code, confirm `.claude/skills/<name>/SKILL.md` is readable.
- Most reliably, start a fresh session and confirm the skill is listed. A
  session started before the apply may need a reload or restart.

### 6.5 Change Scope

```sh
git -C "$PROJECT_ROOT" status --short
```

Expected changes:

- new entries under `.agents/skills/`
- `.agents/skills/updating-lwa-resources/.lwa-version` when that skill was
  applied or updated in copy mode
- an optional `.claude/skills` compatibility layer
- `.agents/skills/.apply-into-proj.json`

If anything else changed, stop and report it; do not hide it.

Check whether the project's `.gitignore` accidentally ignores the resources:

```sh
git -C "$PROJECT_ROOT" check-ignore -v .agents/skills/restate/SKILL.md \
  || echo "not ignored"
```

If ignored, the resources exist only in this working tree and will not be shared.
Report it; let the user decide whether to change `.gitignore` or keep them
local-only. Do not edit `.gitignore` on your own. Skip this check outside git.

---

## 7. Report to the User

Use a structure like this:

```text
Applied live-with-agents resources into the project.

Project: /path/to/project
Source: https://github.com/mistgc/live-with-agents @ <commit>
Target: .agents/skills/
Manifest: .agents/skills/.apply-into-proj.json

Applied (9):
- restate
- document-translator
- conventional-commit
- writing-quality-contract
- writing-project-notes
- retrieving-project-notes
- writing-agent-rules
- init-agent-harness
- updating-lwa-resources

Not applied (skipped by default; opt-in only on explicit user request):
- awesome-skills/obsidian-skills (third-party; install with --profile third-party only if you explicitly want them)

Claude compatibility: not used / .claude/skills -> ../.agents/skills
Validation: 9/9 skills valid; bundled references/scripts present
Git status: new files, not committed
```

Always include the third-party notice: list the skipped `awesome-skills/` skills
(or state that none were discovered) and explain that they are not installed by
default and can be added with `--profile third-party` only if the user explicitly
asks for them. If the run selected third-party skills because the user asked,
say so instead.

When there are conflicts, list each skill, its target path, and the fact that it
was left untouched. Ask whether to `--update`, merge manually, or skip.

---

## 8. Update and Uninstall

### 8.1 Update

> **Prefer the review-first path when local edits may exist.** The
> `updating-lwa-resources` skill checks the project's skill-local
> `.lwa-version` marker, downloads the latest resources to an isolated temp
> directory, and has an agent
> classify every difference (unmodified old copy, local customization, new or
> removed upstream skill) before asking the user what to apply. `--update` below
> is a profile-level replace: it backs up and replaces **every** differing
> selected skill, so use it only when no local changes need preserving.

1. Fetch or clone the new source version and record its commit.
2. Run `--dry-run` and note `CONFLICT` entries.
3. Inspect the differences:

   ```sh
   diff -ru "$PROJECT_ROOT/.agents/skills/restate" "$SRC/skills/restate" | head -100
   ```

4. If no local changes need preserving:

   ```sh
   "$PY" "$SRC/scripts/apply_into_proj.py" \
     --source "$SRC" \
     --project "$PROJECT_ROOT" \
     --profile recommended \
     --update
   ```

`--update` moves old copies to
`.agents/skills/.apply-into-proj-backup/<timestamp>/`. When the selected set
includes `updating-lwa-resources` and the run is clean, it also rewrites that
skill's `.lwa-version` marker to the new source version. Replace the profile
with the one actually used.

### 8.2 Uninstall

Remove only explicitly identified directories:

```sh
rm -rf "$PROJECT_ROOT/.agents/skills/restate"
# list every directory individually
```

**Never** `rm -rf .agents/skills`: it may contain the user's own skills.

On Windows, if `--link` or a manual junction was used, confirm it is a link and
remove only the link:

```bat
cmd /c rmdir ".agents\skills\restate"
```

Do not recursively delete a junction, for example with an unconfirmed
`Remove-Item -Recurse`; that can delete the target's contents.

Remove corresponding `.claude/skills/<name>` links or copies before removing the
canonical directory. After removing everything, delete
`.agents/skills/.apply-into-proj.json`.

If only some skills are removed, the manifest becomes stale. Rewrite it by
running the installer with the remaining set, for example
`--skills restate,conventional-commit` (do not pass `--update`), or edit the
manifest manually.

---

## 9. Common Failures

| Symptom | Cause | Fix |
|---|---|---|
| A skill directory has only `SKILL.md`, and references or scripts are missing | Only the main file was copied | Copy the whole skill directory |
| A skill path is a 20–40 byte “file” containing a path | A source `.agents/skills` symlink shim was copied | Copy from `skills/<name>/` instead |
| Claude Code cannot see a skill | Only `.agents/skills` was applied, or `.claude/skills` is a plain file | Add the compatibility layer (§5) and verify with `test -d` |
| `init-agent-harness` README links are broken | `writing-agent-rules` or note authoring skills are missing | Re-apply with `--profile all` |
| The installer reports `CONFLICT` | A differing version already exists | Inspect the diff, then use `--update` or merge |
| Local changes disappeared after `--update` | The old copy was backed up and replaced | Restore from `.apply-into-proj-backup/<timestamp>/`; diff first next time |
| A skill was applied to `~/.agents/skills` | The wrong target was used | Remove the global copy with user approval and apply to the project root |
| Obsidian skills are missing | Third-party skills are not installed by default, or the submodule is not initialized | Expected unless the user explicitly asked for them; only then apply `--profile third-party`, and initialize submodules with `git submodule update --init --recursive` if needed |
| The installer refuses because source equals project | It was run inside live-with-agents itself | Expected; this repository is already wired |
| `git status` shows unrelated changes | Wrong target or files were copied into the project | Stop and report; do not commit |

---

## 10. Pre-Finish Checklist

- [ ] `PROJECT_ROOT` is the target project root, not a user-global directory
- [ ] `SRC` is a valid live-with-agents checkout and its commit is recorded
- [ ] The chosen profile matches the user's request; `init-agent-harness` was not run
- [ ] No third-party `awesome-skills/` skill was installed unless the user explicitly asked; the report lists the skipped third-party skills and the opt-in
- [ ] Every applied directory has `SKILL.md` and its bundled resources
- [ ] Existing differing skills were reported as conflicts, not overwritten
- [ ] If Claude Code is used, `.claude/skills` is a directory and `SKILL.md` is readable
- [ ] `--check` passes, or the manual verification passes
- [ ] `updating-lwa-resources/.lwa-version` matches the source version when that skill was applied or updated in copy mode
- [ ] `git status --short` contains only expected changes
- [ ] The report includes source, commit, applied/skipped/conflict lists, and that nothing was committed

---

## 11. References

- Agent Skills specification: <https://agentskills.io/specification>
- Cross-agent project paths (skills CLI): <https://github.com/vercel-labs/skills/blob/main/docs/agents.md>
- Pi skills documentation: <https://github.com/badlogic/pi-mono/blob/main/packages/coding-agent/docs/skills.md>
- Claude Code skills documentation: <https://code.claude.com/docs/en/skills>
- Gemini CLI skills documentation: <https://geminicli.com/docs/cli/skills/>
- OpenCode skills documentation: <https://opencode.ai/docs/skills/>
