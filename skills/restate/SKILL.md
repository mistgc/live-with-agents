---
name: restate
description: Use when the user asks you to play back your understanding of what they want - "restate my intent", "what do you think I want", "用自己的话复述一下我的意图" - or proactively before starting work whose real goal may diverge from the literal request. Proactively trigger when (1) the request is ambiguous, spans multiple turns, or contains corrections or contradictions to reconcile; (2) you are about to take an irreversible or expensive action - destructive command, public commit, large rewrite - whose target end state is not obvious; or (3) you are resuming work after a long digression and need to confirm you still serve the original goal. Produces a short paraphrase in the agent's own words, grounded in the whole conversation, separating what the user said from what the agent inferred, and naming any gap that would change the work. Not for summarizing a conversation, translating, or restating the literal request.
---

# Restating Intent

## Overview

The user's message is the **request**; their intent is the **outcome** they want it to produce. These diverge often enough that acting on the first as if it were the second is a leading cause of confident, wrong work.

Restating intent is a cheap alignment test: reconstruct the goal from context and say it back in your own words before acting on it. It is not a summary of the conversation, not a translation, and not a plan. The question it answers is: *"If I act on my current reading, will I build what this user actually wants?"*

Two properties separate a real restatement from a performative one:

1. **In your own words** - it re-derives the goal instead of echoing the request. If the user's sentence could be pasted back unchanged, no understanding has been demonstrated.
2. **From the whole context** - it is built from the entire thread (earlier turns, corrections, rejections, constraints, attached files, repository state), not just the last message.

## When to Use

- The user explicitly asks: "restate my intent", "what do you think I want", "summarize what I'm asking for", "用自己的话复述一下我的意图".
- Before starting a task where the request is ambiguous, spans many turns, or contains a correction or contradiction that must be reconciled.
- Before an irreversible or expensive action (destructive command, public commit, large rewrite) whose target end state is not obvious.
- After a long digression, before resuming, to confirm you are still serving the original goal.

**When not to use:** the user wants a summary of the conversation, a translation, or a plan - deliver that instead. A single, unambiguous instruction ("open file X") does not need a restatement; adding one is noise. And if the user explicitly said to skip confirmation, skip it.

## The Restatement Standard

A restatement must answer, in the user's language and in your own words:

1. **Goal** - the end state the user wants, stated as an outcome, not as a command: "You want the dashboard to respond in under a second," not "You want me to add caching."
2. **Why** - the reason or constraint behind the goal, when the context supplies one. This is what lets you resolve cases the request did not cover.
3. **Deliverable** - what artifact or state change counts as done, and where it lands.
4. **Boundaries** - what must not change, what is explicitly out of scope, and what the user rejected earlier.
5. **Uncertainty** - the readings you had to choose between, discrepancies between messages, and which claims are inferred rather than stated.

If any of 1–4 cannot be filled from context, that is the finding: say what is missing instead of papering over it.

## Steps

1. **Read the whole thread before writing a word.** Walk every user message in order; treat later corrections as authoritative and note what they override. Include attachments, pasted files, and decisions the user already agreed to. Then resolve conflicts in this order: **latest explicit statement > earlier statement > your inference**.

2. **Separate the literal request from the goal.** Ask: if this request were executed exactly, what would the user then do with the result? That "then" is usually the real goal. "Add a retry" is a request; "stop the flaky deploy from failing" is the goal - and the retry is only one candidate solution. If the requested mechanism cannot deliver the outcome, say so in the restatement rather than silently substituting your own approach.

3. **Draft one sentence of intent:** *"You want <end state> so that <reason>."* This sentence is load-bearing - if it is wrong, nothing after it matters. Write it as an assertion, not a hedge.

4. **Expand into specifics** only as far as the request warrants: deliverable, boundaries, rejected options. Keep the restatement **shorter than the request**; it is a compression test, not a document.

5. **Label the seam between stated and inferred.** Every fact either comes from a message or artifact, or from your reading. Mark the second kind explicitly ("I'm assuming…", "I read 'slow' as server latency, not rendering"). An unlabeled inference is how alignment appears to pass while the work still goes wrong.

6. **Surface what would change the work.** Name contradictions between messages, hard constraints that conflict, and missing information that blocks a decision. Ask at most 1–3 questions, each answerable in one line, and only those whose answers change what you build. "Can you clarify?" is not a question; "is the endpoint or the dashboard the hot path?" is.

7. **Stop or proceed according to what the restatement found.**
   - **The user asked for the restatement** → the restatement *is* the deliverable. End there; do not start work they did not ask you to start this turn.
   - **The restatement was a pre-flight check** → if it surfaced nothing new and the next step is cheap and reversible, proceed; if it surfaced a contradiction, a missing fact, or the next step is irreversible, wait for confirmation.

8. **Write in the user's language.** This skill is written in English; deliver the restatement in the language the user used (e.g. Chinese). Keep technical identifiers, paths, and commands as-is.

## Output Shape

Scale the shape to the request. A small ask gets one or two sentences. A multi-turn or large task gets the bulleted form:

```markdown
**My understanding:** <one sentence: you want … so that …>

- **Goal:** <end state>
- **Deliverable:** <artifact / state change, and where>
- **Boundaries:** <must not change; out of scope; previously rejected>
- **Assumptions:** <inferred readings - tell me if any is wrong>
- **Open questions:** <only those whose answers change the work>
```

Lead with the sentence - it is what the user checks first. Omit bullets that add nothing. A restatement longer than the original request has failed.

## Example

Context:

- Turn 1: "Add caching to the report endpoint."
- Turn 2: "The report endpoint is fine. The dashboard is slow. Also we're dropping Redis next month - don't build on it."

Restatement:

> **My understanding:** You want the dashboard to load faster - the report endpoint is a false lead, and whatever fix I choose must not depend on Redis, since it is being removed next month.
>
> - **Assumptions:** "slow" means server response time, not browser rendering.
> - **Open question:** is the dashboard the only affected surface, or do the same queries back the mobile view too?

Note what this does **not** do: it does not repeat the request, does not choose a mechanism yet, and takes the second message over the first.

## Anti-Patterns

| Anti-pattern | Why it fails | Fix |
|---|---|---|
| Parroting | Repeating the user's sentence with synonym swaps proves nothing | State the end state and the reason; re-derive, don't re-word |
| Latest-message amnesia | The last message often corrects earlier ones; missing that reverses the work | Read the whole thread; resolve conflicts explicitly |
| Plan as intent | Listing steps answers "how" while the question is "what and why" | Restate the goal; keep the approach out of it unless asked |
| Invented intent | Guessing quietly, then proceeding as if it were stated | Label every inference; ground every claim in a message or artifact |
| Hedge soup | "I think you might possibly want…" leaves the user unable to tell what you will actually do | Assert the reading; hedge only where you are genuinely unsure |
| Restatement ≥ request | The restatement becomes homework to read | Compress to one sentence plus what is genuinely uncertain |
| Checkpoint theater | Restating, surfacing a question, then doing the old plan anyway | A surfaced contradiction or missing fact pauses the work |
| Jargon mirror | Echoing the user's terms without decoding them | Decode into concrete, checkable behavior |

## Self-Check Before Sending

- Would the user read this and say "yes, that is what I meant"? If the likely reply is "not quite - I meant X", fix X first.
- Is every sentence mine, not a quote?
- Does it use context beyond the last message - corrections, rejections, files?
- Is the goal stated as an outcome rather than a command?
- Is each inference labeled as an inference?
- Did I say what is *out* of scope, not only what is in scope?
- Could I delete a third of it without losing meaning? If so, delete it.
