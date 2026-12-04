---
schema: agent-rules/v1
id: auto-recap
statement: Finish each long or multi-step task with a three-line recap labeled Goal, Status, Next
status: active
modality: require
triggers: [answer]
check: manual
tags: [context, recap]
date: 2026-12-04
---

# Auto-recap

## Rationale
Agents without built-in auto-recap drift on long or multi-step work; a recap at each task boundary preserves the goal, state, and next step for resumption.

## Scope
Global; applies whenever an answer ends a long or multi-step task.

## Check
Manual: the final message of such a task ends with three labeled lines Goal, Status, Next; a missing line fails.

## Exceptions
None.
