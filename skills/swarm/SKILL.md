---
name: swarm
description: Use when the user asks to swarm a task, fan work out across several agents, or run independent pieces in parallel - "swarm this", "use multiple subagents", "split this across agents and run them in parallel". Clarifies intent first, splits the goal into bounded non-overlapping work items, dispatches one subagent per item in parallel, then verifies and merges results into one outcome. Not for sequential work, tight dependency chains, or small jobs where delegation costs more than the work.
---

# Swarm

## Overview

Swarm is **intent-first fan-out**: understand the outcome the user wants, split it into independent parts, run them in parallel subagents, then verify and integrate. Without clear intent and an integration step, fan-out is noise; every subagent result is a **claim to verify**, not an answer.

## When to Use

- The user asks explicitly: "swarm this", "use multiple subagents", "split this up and run in parallel".
- The work separates into independent chunks whose merged result is the deliverable — e.g. an audit across modules, research across separate questions, edits in disjoint repo areas.

**Not for:** small tasks (delegation costs more than the work), sequential work, or tight dependency chains. Never fan out concurrent writers on the same file or region — isolate them in separate worktrees/branches, or order the writes.

## Workflow

1. **Analyze intent.** State the goal in one sentence: end state, deliverable, constraints, what "done" means. Read enough context (conversation, repo, files) to know the boundaries. If the goal is ambiguous or the split rests on a guess that changes the outcome, ask one focused question or proceed on a labeled assumption.

2. **Decide the fan-out.** Split into **independent, bounded, non-overlapping** items, each with a clear return value. Prefer **2–5**; add more only if the work truly separates. If no honest split exists, do it yourself and say so.

3. **Brief each subagent.** Give each item a self-contained brief (template below) with shared context — goal, paths, constraints, output format — so it never asks the parent anything. Launch all items **in parallel** in one dispatch when supported (e.g. Pi's `subagent` parallel workflow, Claude Code's Task tool).

4. **Collect and unblock.** On failure or partial result, retry at most once with a clarified or narrowed brief, or handle that piece yourself — never invent what it would have returned. Start dependent work only when its inputs exist.

5. **Verify and integrate.** Check each result against its acceptance criteria, cross-check conflicting claims, and run tests, commands, or diffs for code. Merge into one coherent deliverable, resolving duplicates and contradictions; state remaining gaps.

6. **Report.** Summarize concisely: what was achieved, where artifacts live, how it was verified, and one line per subagent on its contribution. Label assumptions and unresolved issues.

## Subagent Brief Template

```text
Goal: <one outcome this item must produce>
You own: <files, paths, or scope>
Do not touch: <out of scope, or "nothing else">
Context: <shared goal, relevant paths, constraints>
Return: <artifact, summary, file paths, evidence>
```

## Swarm Rules

- **One writer per shared file or worktree.** Never two subagents in the same region.
- **Batch independent work; sequence dependent work.** Parallelize only truly independent work.
- **Verify before trusting.** Check output, diff, or tests — a summary is not evidence.
- **Report failures.** Name what failed or stayed unfinished.
- **Scale to the task.** A swarm of one is just doing the work; skip it.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Fanning out before understanding the goal | Restate intent and acceptance criteria first |
| Overlapping items editing the same files | Partition by file/module, or use separate worktrees |
| Assigning dependent steps in parallel | Run only independent items together; chain the rest |
| Forwarding raw subagent output as the answer | Synthesize, deduplicate, verify |
| Splitting a tiny task into five agents | Do small tasks directly |
