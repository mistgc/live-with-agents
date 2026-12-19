---
name: swarm
description: Use when the user asks to swarm a task, fan work out across several agents, or run independent pieces in parallel - "swarm this", "use multiple subagents", "split this across agents and run them in parallel". Analyzes the user's intent first, splits the goal into bounded non-overlapping work items, dispatches one subagent per item in parallel, then verifies and merges their results into one coherent outcome. Not for sequential work, tight dependency chains, or small jobs where delegation costs more than the work.
---

# Swarm

## Overview

Swarm turns one request into parallel work. It is **intent-first fan-out**: understand the outcome the user actually wants, split it into independent parts, run those parts in parallel subagents, then verify and integrate the results.

Fan-out without a clear intent and an integration step is just noise. The split exists to serve the goal, and every subagent result is treated as a **claim to verify**, not a finished answer.

## When to Use

- The user explicitly asks for it: "swarm this", "use multiple subagents", "split this up and run in parallel".
- The work naturally separates into independent chunks whose merged result is the deliverable — e.g. an audit across several modules, research across separate questions, or edits in disjoint parts of the repo.

**When not to use:** the task is small (delegation costs more than the work), strictly sequential, or a tight dependency chain where each step needs the previous output. Also do not fan out concurrent writers onto the same file or region — isolate them in separate worktrees/branches, or order the writes.

## Workflow

1. **Analyze intent.** Before splitting anything, state the goal in one sentence: the end state, the deliverable, the constraints, and what "done" means. Read enough context (conversation, repo, files) to know the boundaries. If the goal is ambiguous or the split depends on a guess that would change the outcome, ask one focused question — or proceed on a clearly labeled assumption.

2. **Decide the fan-out.** Split the goal into **independent work items** — non-overlapping, bounded, and each with a clear return value. Prefer **2–5** items; add more only when the work truly separates. If no honest split exists, do the work yourself and say so.

3. **Brief each subagent.** Give every item a self-contained brief (template below). Include the shared context it needs (goal, relevant paths, constraints, output format) so no subagent has to ask the parent a question. Launch all items **in parallel** in one dispatch when the harness supports it (for example Pi's `subagent` tool with a parallel workflow, or Claude Code's Task tool).

4. **Collect and unblock.** When a subagent fails or returns a partial result, retry at most once with a clarified or narrowed brief, or handle that piece yourself — never silently invent what it would have returned. Do not start dependent work until its inputs exist.

5. **Verify and integrate.** Check each result against its item's acceptance criteria, cross-check conflicting claims, and run the relevant tests, commands, or diffs where the work is code. Merge into one coherent deliverable, resolving duplicates and contradictions. Keep any remaining gaps explicit.

6. **Report.** Return a concise synthesis: what was achieved, where the changes/artifacts live, how it was verified, and one line per subagent on what it contributed. Label assumptions and unresolved issues.

## Subagent Brief Template

```text
Goal: <one outcome this item must produce>
You own: <files, paths, or scope>
Do not touch: <out of scope, or "nothing else">
Context: <shared goal, relevant paths, constraints>
Return: <artifact, summary, file paths, evidence>
```

## Swarm Rules

- **One writer per shared file or worktree.** Isolate concurrent writers; never let two subagents edit the same region.
- **Batch independent work; sequence dependent work.** Parallelize only what is truly independent.
- **Verify before trusting.** A subagent's summary is not evidence; check its output, diff, or test run.
- **Failures are reported, not hidden.** Say which item failed or stayed unfinished.
- **Scale to the task.** A swarm of one subagent is just doing the work; skip it.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Fanning out before understanding the goal | Rephrase the intent and acceptance criteria first |
| Overlapping work items that edit the same files | Partition by file/module, or run writers in separate worktrees |
| Assigning dependent steps to parallel subagents | Only run independent items together; chain the rest |
| Forwarding raw subagent output as the answer | Synthesize, deduplicate, and verify first |
| Splitting a tiny task into five agents | Do small tasks directly |
