---
name: vizit
description: Use when the user wants any visual artifact — chart, plot, graph, dashboard, flowchart, pipeline, system/architecture diagram, sequence diagram, ERD, state machine, dependency graph, mind map, timeline, or a figure for a slide/paper/README — including vague or non-English asks such as "画个图", "画图表", "流程图", "架构图", "示意图", "visualize this", "make this diagram clearer", or "just sketch the flow". Picks the right medium (Mermaid, draw.io XML, Python, or JS/TS), grounds every node, edge, and number in the actual repo, data, or conversation instead of inventing content, writes a re-runnable drawing script, then renders the output and visually inspects it before delivering. Not for editing existing screenshots or photos, or for prose explanations with no visual output.
---

# Vizit

A diagram is a **claim about reality**: this service calls that one, this stage feeds that
artifact, this number rose 12%. Vizit's job is to make that claim true to the project and
readable by its audience — not to produce a pretty picture that merely looks plausible.

A finished vizit deliverable has three parts:

1. **The visual** (SVG/PNG/PDF/HTML) that answers a specific question.
2. **The source** that generated it, living in the project, re-runnable later.
3. **A short note** saying what it shows, where the facts came from, and what is assumed.

This skill deliberately ships **no `scripts/` directory**. A generic renderer would force
every project into the same shape; the drawing code must be written against *this* repo's
schemas, data files, service names, and existing figure style. The `references/` cheatsheets
exist so that code is correct on the first render — not so it can be copy-pasted blindly.

## Non-negotiables

- **Ground it, don't invent it.** Every node, edge, arrow, and data point must trace to a
  file, a command output, a dataset, or the user's own words. If you cannot find the fact,
  draw the uncertainty explicitly (dashed edge, `(assumed)` label) or ask one precise question.
  A confident wrong architecture diagram is worse than no diagram.
- **Render it, then look at it.** Producing valid syntax is not delivering a visual. Run the
  script, open the rendered image with whatever image-viewing/vision tool the harness provides
  (the `read` tool in this harness), and fix what you see: clipped labels, crossing arrows,
  unreadable text, tofu glyphs, an empty plot. If your environment cannot display images, say so
  and verify programmatically instead (dimensions, text nodes, bounding boxes, non-blank pixels)
  — never claim a visual check you did not perform.
- **Leave a re-runnable source.** The next person must be able to change the data or add a
  node and regenerate the same artifact with one command. No one-off throwaway code hidden in
  a temp directory.

## Workflow

### 1. Read the context before drawing

Spend the first minutes in the repo, not in the canvas. What you read depends on the claim:

| The visual is about | Read before drawing |
|---|---|
| Code architecture / dependencies | entry points, routes, module imports, `docker-compose.yml`, k8s/terraform manifests, package manifests, ADRs |
| A pipeline / workflow | `Makefile`, CI config, DAG definitions (Snakemake/DVC/Airflow/Prefect), stage scripts, config files, output paths |
| Data / a metric | the actual CSV/JSON/Parquet/SQL, column names, units, date range, sample size; run the query, don't retype numbers |
| A data model | migrations, `schema.sql`, ORM models, foreign keys — not the README's prose |
| An API / interaction order | route handlers, client calls, event names, queue topics |
| A research method | paper draft/method section, notebooks, experiment configs, figure captions |
| An existing diagram | the current `.mmd`/`.drawio`/SVG and its palette, so the new one fits the set |

Also check what the project already uses: `package.json`, `pyproject.toml` / `requirements.txt`,
and existing `docs/**/*.svg`, `figures/`, `*.mmd`, `*.drawio`. Prefer the installed tool and
match the existing visual language instead of introducing a second one.

**Write a tiny spec before code.** It keeps the drawing honest and makes review easy:

```
Question:  Which path does a request take from the browser to the database?
Audience:  new backend contributors (README)
Nodes:     web (apps/web), api (services/api/src/server.ts), redis (docker-compose),
           postgres (db/schema.sql)
Edges:     web -> api  "POST /orders"   [apps/web/src/api.ts:42]
           api -> redis "rate limit"    [services/api/src/ratelimit.ts]
           api -> postgres "INSERT"     [services/api/src/orders/repo.ts]
Unknown:   whether the CDN sits in front of web — not in repo, ask or omit
```

If the request is a quick sketch in chat, a smaller spec is fine — but still decide what is
real and what is assumed. For claims that will land in docs or a review, verify.

**Derive, don't enumerate.** When the diagram describes the codebase, generate the structure
from its source of truth instead of hand-listing boxes: imports for module dependencies, route
tables for request paths, migrations/foreign keys for ERDs, CI/DAG configs for pipelines, and
the dataset itself for charts. Derived edges are correct by construction and can be regenerated
when the code changes; hand-typed ones silently rot. Hand-list only what cannot be derived,
and cite where the rest came from.

### 2. Pick the visual form

Match the question, not the habit:

| Question | Form |
|---|---|
| How does a quantity change over time? | line chart, small multiples |
| How do categories compare? | sorted bar, dot plot; not a pie |
| What is the distribution? | histogram, box/violin, raincloud |
| Are two variables related? | scatter with trend, heatmap for matrices |
| What is the composition? | stacked bar, treemap; pie only for 2–4 parts of one whole |
| What are the steps and decisions? | flowchart |
| Who talks to whom, in what order? | sequence diagram |
| What are the boundaries and services? | C4 context/container, architecture or block diagram |
| What is the data model? | ER diagram |
| What states can a thing be in? | state diagram |
| What depends on what? | DAG / dependency graph |
| What is the schedule? | Gantt, timeline |
| Where do quantities flow? | Sankey |
| What is the hierarchy? | tree, mind map |

Resist decorating a simple comparison into a dashboard. One question per figure.

### 3. Pick the medium

| Medium | Choose when | Strength | Limitation |
|---|---|---|---|
| **Mermaid** (`references/mermaid.md`) | diagram lives in Markdown, README, PR, docs site, or should be text-diffable | fast, reviewable, auto-layout, renders natively on GitHub/GitLab/Obsidian (and VS Code with an extension) | limited pixel control, weak for large graphs and rich icons |
| **draw.io XML** (`references/drawio.md`) | a human will edit it, layout must be exact, swimlanes/containers/cloud icons matter, non-devs consume it | precise placement, GUI-editable, icon libraries | verbose XML, noisy diffs, needs draw.io to feel native |
| **Python** (`references/python.md`) | data-driven figures, papers/reports, statistics, graphviz/DOT, batch regeneration | real data in, publication control, reproducible | less interactive, styling takes code |
| **JS/TS** (`references/js-ts.md`) | browser-delivered, interactive, dashboard/product UI, embeddable SVG, or the project is already a JS app | interactive, crisp SVG, lives with the frontend | dependency/render pipeline overhead |

Decide by the **delivery surface** as much as by the content: GitHub Markdown → Mermaid;
slide → SVG or high-DPI PNG; paper → vector PDF/SVG; web page → HTML or SVG; hand-off to a
designer/manager → `.drawio`. If the user asked for a file, give a file; if they asked in
chat, a fenced Mermaid block may be the whole deliverable.

**One task, several media.** A research project often needs a matplotlib figure for the
results *and* a Mermaid pipeline diagram for the method; a service repo often needs a Mermaid
request path in the README *and* a draw.io topology for the deployment review. Produce each in
the medium its reader will use, but share one palette and one set of names so the artifacts
read as one system.

### 4. Read the matching cheatsheet

Load only what you need — these carry version-specific syntax and failure modes that are
expensive to rediscover:

- `references/mermaid.md` — v11/v12 syntax for flowcharts, sequence, class, ER, state, C4, architecture, block, Sankey, XY charts, plus rendering and gotchas.
- `references/drawio.md` — uncompressed `.drawio` XML anatomy, styles, containers, edges, export, validation.
- `references/python.md` — matplotlib/seaborn/plotly/graphviz/networkx recipes, print-quality defaults, CJK fonts.
- `references/js-ts.md` — dependency-free SVG, ECharts, Chart.js, Vega-Lite, D3, headless screenshot/export.

### 5. Write the drawing script

Put it where the project keeps similar things. If a convention exists (`docs/diagrams/`,
`figures/`, `scripts/figures/`, `assets/`), follow it. If none exists, propose a small
self-contained folder such as `docs/diagrams/<slug>/` and say where it went. Keep the source
next to the output, named after what it shows (`order-request-path.mmd`, `latency-by-region.py`).

Make it re-runnable and reviewable:

- Read data from repo-relative paths (or a clearly marked inline table with provenance), not
  from your home directory or a temp file that will disappear.
- Pin versions where the output depends on them: a CDN Mermaid/ECharts version, `# requirements:`,
  a `package.json` script. A figure that changes silently on every run is not reproducible.
- Put the spec (question + sources) in a header comment. The next editor should know what the
  figure claims without reverse-engineering it.
- Keep the truth editable: node/edge lists at the top of the script; chart data in a separate
  CSV/JSON when it comes from a real dataset.
- Labels in the user's language, using the project's exact terminology (`orders-api`, not
  "Backend Service A"). Include units, n, and date ranges on charts.
- One figure per file. If a figure needs a legend, make the legend explain semantics
  (solid = sync, dashed = async), not repeat colors.
- For CJK labels, set a real CJK font stack in every tool (see the cheatsheet for the exact
  key) and verify glyphs actually render — missing fonts produce boxes, not errors.

### 6. Render, inspect, fix

Run the script for real. Then **look at the output**: open the PNG, or screenshot the SVG/HTML
and open that image, with the harness's image viewer. Typical iteration count is two or three;
budget for it.

Check, in this order:

1. **Truth** — does every element match the spec/source? Any invented node, missing edge, wrong
   direction, stale name, or number that does not match the data?
2. **Legibility** — text clipped or overflowing, labels smaller than ~10 px at final size,
   overlapping shapes, arrows landing ambiguously, legend covering data, tofu glyphs.
3. **Structure** — too many crossing edges? Break the diagram, group with containers, or route
   through a hub. A diagram that needs tracing with a finger is not done.
4. **Consistency** — same term for the same thing; one meaning per color/dash style; a legend
   when semantics are mixed.
5. **Medium fit** — the file works where it will be used: Markdown preview, slide at projector
   size, print at 300 dpi, page at 100% zoom.

Tool-specific checks and commands are in each cheatsheet. Minimum bar: the output file exists,
is non-empty, opens, and matches what the script intended.

### 7. Deliver

Report concisely:

```
What it shows: request path from browser to Postgres, including the rate-limit hop
Files:         docs/diagrams/order-path/order-path.svg  (render)
               docs/diagrams/order-path/order-path.mmd  (source)
Regenerate:    npx -y -p @mermaid-js/mermaid-cli@12.2.0 mmdc -i order-path.mmd -o order-path.svg
Grounded in:   apps/web/src/api.ts, services/api/src/orders/repo.ts, docker-compose.yml
Assumptions:   CDN omitted (not in repo); dashed edge = async event
```

Embed the visual when the medium allows (Markdown image or Mermaid block) and give it alt text.
Do not commit unless asked. Do not overwrite an existing referenced figure without checking
`git diff` and keeping its filename/format stable.

## Visual QA checklist

Use this as the final gate; it catches most of what makes generated figures look amateur:

- **Text**: nothing clipped; no text over a line or shape; consistent capitalization; no
  placeholder `A/B/C`; units and sample sizes present; CJK renders.
- **Layout**: generous margins; aligned edges; even spacing; grouped related items; the eye
  moves in one direction; no arrow crossing a label.
- **Color**: one accent hue plus neutrals; colorblind-safe (Okabe–Ito or Tableau 10); semantic
  colors only with a legend; text contrast ≥ 4.5:1; works in grayscale if printed.
- **Charts**: zero baseline for bars; no truncated axis unless labeled; no 3D; no dual axes;
  light gridlines; direct labels where possible; sorted categories; uncertainty shown when the
  data has it.
- **Diagrams**: direction of flow obvious; boundaries labeled; external actors outside internal
  containers; one arrow style per meaning; no orphan nodes; no duplicated boxes for the same thing.
- **Accessibility**: SVG has `<title>`/`<desc>` or `accTitle`/`accDescr`; meaningful alt text;
  font sizes survive scaling.

## Style defaults

When the project has no visual identity, use these — they are deliberately quiet:

- **Palette**: ink `#1F2937`, muted `#6B7280`, rule `#D1D5DB`, surface `#F9FAFB`, accent
  `#2563EB`; status: green `#059669`, amber `#D97706`, red `#DC2626`. Use at most one accent
  for emphasis and gray for everything structural.
- **Type**: one sans family (system stack or the project's font); 12–14 px for diagram labels,
  10–12 px for figure ticks, 16–20 px for titles; bold only for the title and key numbers.
- **Space**: 24–40 px padding around the canvas; 16–24 px between nodes; 8–12 px between text
  and its container edge.
- **Lines**: 1.5–2 px strokes; rounded corners; arrows with a visible head; dashed only for a
  declared meaning (async, optional, inferred).
- **Titles**: state the question or the takeaway ("p95 latency halves after caching"), not the
  chart type ("Latency chart"). Put the subtitle/source in smaller muted text.

## Common failure modes

| Failure | Tell | Fix |
|---|---|---|
| Plausible but invented | boxes named after generic patterns ("API Gateway") with no repo evidence | trace each node to a file/line; drop or mark the rest |
| Wrong medium | Mermaid forced to show a 40-node topology; a PNG where the user needs to edit | revisit the medium table before writing syntax |
| Unrendered source | delivered `.mmd`/`.py` that was never executed | render it; if impossible, say so and give the exact command |
| Wall of boxes | everything on one canvas, edges crossing | split by layer/flow; containers; a hub node; two figures |
| Decorative noise | gradients, shadows, 3D, emoji icons that add no meaning | remove until only information is left |
| Dead end | no script, no command, no pinned version | ship source + regeneration command |
| Data drift | numbers typed by hand and already stale | read the data in code; note the query/file and date |
| Secret leak | real hostnames, tokens, internal IPs in a public doc | redact; show placeholders and say so |

## References

| File | Read it for |
|---|---|
| `references/mermaid.md` | Mermaid v11/v12 syntax, config, rendering, CJK, parse errors |
| `references/drawio.md` | `.drawio` XML generation, styles, containers, export, validation |
| `references/python.md` | matplotlib/seaborn/plotly/graphviz/networkx, publication figures |
| `references/js-ts.md` | SVG, ECharts, Chart.js, Vega-Lite, D3, headless export |
