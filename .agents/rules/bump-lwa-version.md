---
schema: agent-rules/v1
id: bump-lwa-version
statement: Bump .lwa-version after every feature, bug fix, or other repo change — patch for fixes and small changes, minor for features, major only when the user explicitly asks
status: active
modality: require
triggers: [git-commit, answer]
check: manual
tags: [versioning, release]
date: 2026-12-21
---

# Bump `.lwa-version` when completing a change

## Rationale

`.lwa-version` is the source of truth for the LWA resource version, and consuming projects compare their installed marker against it to detect stale skills. A change shipped without a bump is treated as already current and silently skipped; a bump at the wrong tier misreports the change's impact (a fix looks like a feature, or a breaking change slips through as minor). Recording the version bump in the same change set keeps every shipped state traceable to a version.

## Scope

Applies to all paths in this repository, whenever a change is committed or a task is concluded with a final answer. It does not apply to read-only exploration, asking clarifying questions, or work that changes no repository resource.

Bump tiers:

- **Patch** (last digit, e.g. `0.7.2` → `0.7.3`) — bug fixes and other small, non-behavioral or narrowly scoped changes.
- **Minor** (second digit, resetting patch to `0`, e.g. `0.7.3` → `0.8.0`) — feature additions or meaningful behavior updates.
- **Major** (first digit, resetting minor and patch to `0`) — only when the user explicitly asks to change the first digit. Never bump it on the agent's own initiative.

## Check

Manual: review the change set before committing or answering.

1. Confirm `.lwa-version` changed in the same change set as the resource change.
2. Confirm the new value is a valid `MAJOR.MINOR.PATCH` and only the expected components changed:
   - fix / small change → `PATCH + 1`, `MAJOR` and `MINOR` unchanged;
   - feature addition → `MINOR + 1`, `PATCH` reset to `0`, `MAJOR` unchanged;
   - major bump → allowed only if the user explicitly asked for it.
3. A missing bump, a bump at the wrong tier, or an unrequested major bump fails the check; correct `.lwa-version` before finishing.

## Exceptions

None.

## Examples

- Compliant: a bug fix moves `0.7.1` → `0.7.2`; adding a new skill moves `0.7.2` → `0.8.0`; a breaking change moves `0.8.0` → `1.0.0` only because the user explicitly asked for a major bump.
- Violation: a bug fix moves `0.7.1` → `0.8.0`; a feature moves only the patch digit; the first digit changes without an explicit user request; `.lwa-version` is left untouched.
