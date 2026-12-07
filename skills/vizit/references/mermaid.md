# Mermaid cheatsheet

Mermaid turns text into diagrams. It is the default for diagrams that live in Markdown,
are reviewed in a PR, or must stay diffable. It auto-layouts, so it is excellent for
*explaining* structure and poor for *pixel-exact* layouts.

- Current major: **v12** (bundles ELK and uses it by default; v11 needs `@mermaid-js/layout-elk`
  installed to make `layout: elk` available).
- Stable keywords: `flowchart`, `sequenceDiagram`, `classDiagram`, `erDiagram`, `stateDiagram-v2`,
  `gantt`, `C4Context`, `architecture-beta` (still beta), `block`, `sankey`, `xychart`, `pie`,
  `gitGraph`, `timeline`, `mindmap`, `quadrantChart`, `requirementDiagram`.
- Legacy aliases you may see: `graph` (= flowchart), `block-beta`, `sankey-beta`, `xychart-beta`.

## Contents

[Render](#render-it) · [Config](#per-diagram-configuration) · [Flowchart](#flowchart) ·
[Sequence](#sequence-diagram) · [Class](#class-diagram) · [ER](#er-diagram) ·
[State](#state-diagram) · [Gantt](#gantt) · [C4](#c4-context--container--component--dynamic--deployment) ·
[Architecture](#architecture-beta-v11) · [Block](#block-diagram-manual-layout) · [Sankey](#sankey) ·
[XY chart](#xy-chart-bar--line) · [Other diagrams](#other-useful-diagrams) ·
[Styling](#styling-and-accessibility) · [Gotchas](#gotchas-and-parse-errors) · [Recipes](#fast-recipes)

## Render it

`mmdc` (Mermaid CLI) is the reliable way to get a file. It runs headless Chromium.

```bash
# SVG (preferred: crisp, small, editable text)
npx -y -p @mermaid-js/mermaid-cli mmdc -i diagram.mmd -o diagram.svg

# PNG at 2x, transparent background, dark theme
npx -y -p @mermaid-js/mermaid-cli mmdc -i diagram.mmd -o diagram.png \
  -t dark -b transparent -s 2

# width / height cap, custom config, custom CSS, Markdown input
npx -y -p @mermaid-js/mermaid-cli mmdc -i diagram.mmd -o out.svg -w 1600 -c config.json -C theme.css
npx -y -p @mermaid-js/mermaid-cli mmdc -i README.md -o README.rendered.md
```

Useful flags: `-t default|neutral|dark|forest|base`, `-b white|transparent|#RRGGBB`,
`-s scale`, `-w width`, `-H height`, `-q` (quiet), `-p puppeteer-config.json`.

Headless Linux containers usually need `--no-sandbox`:

```json
// puppeteer-config.json
{ "args": ["--no-sandbox", "--disable-setuid-sandbox"] }
```

```bash
npx -y -p @mermaid-js/mermaid-cli mmdc -i d.mmd -o d.svg -p puppeteer-config.json
```

If Chromium is missing, install it (`npx puppeteer browsers install chrome`) or point
`PUPPETEER_EXECUTABLE_PATH` at an existing Chrome. If `mmdc` cannot run, render in a browser
with a pinned CDN version:

```html
<!doctype html>
<html lang="en">
<meta charset="utf-8">
<pre class="mermaid">
flowchart LR
  A[Browser] --> B[API] --> C[(Postgres)]
</pre>
<script type="module">
  import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@12/dist/mermaid.esm.min.mjs';
  mermaid.initialize({ startOnLoad: true });
</script>
</html>
```

Many surfaces render Mermaid natively: GitHub/GitLab Markdown, VS Code (extension), Obsidian,
Notion, most docs sites (Docusaurus, MkDocs Material, VitePress), and mermaid.live. Native
renderers may run an older Mermaid — keep syntax conservative when the target is unknown.

## Per-diagram configuration

Frontmatter `config:` is the supported way (the `%%{init: ...}%%` directive still works but is
deprecated since v10.5):

```mermaid
---
config:
  theme: base
  themeVariables:
    fontFamily: "Inter, 'Noto Sans CJK SC', 'Microsoft YaHei', sans-serif"
    primaryColor: "#EEF4FF"
    primaryBorderColor: "#9DB8F2"
    primaryTextColor: "#1F2937"
    lineColor: "#8A94A6"
    fontSize: "14px"
  flowchart:
    curve: basis          # basis | linear | step | monotoneX
    nodeSpacing: 40
    rankSpacing: 48
    useMaxWidth: false
  layout: elk             # better for dense flowcharts (v11+; bundled in v12)
---
flowchart LR
  A --> B
```

Security: `securityLevel: strict` (default) encodes HTML in labels and disables clicks.
`loose` allows HTML and click handlers — only use it for trusted sources.

## Flowchart

```mermaid
flowchart LR
  Client["Web client"] -->|"POST /orders"| API["orders-api"]
  API --> Guard{"rate limit?"}
  Guard -->|"ok"| DB[("orders DB")]
  Guard -->|"429"| Client
  API -.->|"event"| Bus(["order.created"])

  subgraph svc["services/"]
    API
    Worker["order-worker"]
  end
  Bus -.-> Worker

  classDef hot fill:#EEF4FF,stroke:#2563EB,color:#1F2937;
  class API hot
```

Shapes:

| Syntax | Shape |
|---|---|
| `A[text]` | rectangle |
| `A(text)` | rounded rectangle |
| `A([text])` | stadium / pill |
| `A[[text]]` | subroutine |
| `A[(text)]` | cylinder (database) |
| `A((text))` | circle |
| `A(((text)))` | double circle |
| `A{text}` | rhombus (decision) |
| `A{{text}}` | hexagon |
| `A[/text/]` | parallelogram (input/output) |
| `A[\text\]` | parallelogram, reversed |
| `A>text]` | asymmetric |
| `A[/text\]` | trapezoid |
| `A[\text/]` | trapezoid, reversed |

Edges:

| Syntax | Meaning |
|---|---|
| `A --> B` / `A --- B` | arrow / line |
| `A -.-> B` / `A -.- B` | dotted arrow / dotted line |
| `A ==> B` / `A === B` | thick arrow / thick line |
| `A -->|text| B` | labeled arrow |
| `A -- text --> B` | labeled arrow (inline form) |
| `A -. text .-> B` | labeled dotted arrow |
| `A --o B` / `A --x B` | circle / cross end |
| `A <--> B` | two-way arrow |
| `A ~~~ B` | invisible link (spacing only) |
| `A --> B & C` | fan out |
| `A & B --> C` | fan in |

Rules that matter:

- Quote any label containing `()[]{}:;"|` or starting with a reserved word:
  `A["parse() (v2)"]`. Inside quoted labels, use `#quot;` for a double quote and `#35;` for `#`.
- **Never use lowercase `end` as a node id** — it closes `subgraph`. Use `END`.
- Line breaks in labels: `<br/>` (requires HTML labels, the default).
- `subgraph id["Title"] ... end`; `direction TB` inside a subgraph is ignored when edges cross
  the boundary — set the direction on the top-level diagram instead.
- Comments: `%%` on its own line.
- `classDef name key:value,...;` then `class A,B name`, or `A:::name`. One-off: `style A fill:#..,stroke:#..`.
- Per-link styling is positional and brittle: `linkStyle 0,2 stroke:#DC2626,stroke-width:2px;`.
- Keep node ids stable and semantic (`orders_api`, not `A`) — they survive edits and make the
  source reviewable.

## Sequence diagram

```mermaid
sequenceDiagram
  autonumber
  actor U as User
  participant W as Web
  participant A as orders-api
  participant DB as Postgres

  U->>W: submit order
  W->>A: POST /orders
  activate A
  A->>DB: INSERT order
  DB-->>A: order id
  A-->>W: 201 Created
  deactivate A
  W-->>U: confirmation

  Note over A,DB: one transaction
  alt stock available
    A->>DB: UPDATE inventory
  else out of stock
    A-->>W: 409 Conflict
  end
  loop retry (3x)
    A->>DB: SELECT 1
  end
  par notify
    A-)Bus: order.created
  and audit
    A->>DB: INSERT audit_log
  end
```

| Arrow | Meaning |
|---|---|
| `->>` | solid line, filled arrow |
| `-->>` | dotted line, filled arrow |
| `->` / `-->` | solid / dotted, no arrow |
| `-x` / `--x` | cross end (failure) |
| `-)` / `--)` | async / open arrow |

Keywords: `autonumber`, `actor`, `participant X as Alias`, `activate`/`deactivate` (or `+`/`-`
suffixes), `Note over A,B: ...`, `Note right of A: ...`, `loop ... end`, `alt ... else ... end`,
`opt ... end`, `par ... and ... end`, `critical ... option ... end`, `break ... end`,
`rect rgb(240,244,255) ... end`, `box rgb(230,240,255) Group ... end`.
`create participant` / `destroy` for lifecycles.

## Class diagram

```mermaid
classDiagram
  direction LR
  class Payable {
    <<interface>>
    +pay(amount) bool
  }
  class Order {
    +String id
    -float total
    +addItem(item) void
    +pay(amount) bool
  }
  class LineItem {
    +String sku
    +int qty
  }
  Payable <|.. Order : implements
  Order "1" *-- "1..*" LineItem : contains
  Order --> Customer : placed by
  Order ..> Coupon : uses
```

Relations: `<|--` inheritance, `*--` composition, `o--` aggregation, `-->` association,
`..>` dependency, `..|>` realization. Multiplicities go in quotes at each end. Members:
`+public`, `-private`, `#protected`, `~package`, `$static`, `*abstract`; return type after `)`.

## ER diagram

```mermaid
erDiagram
  CUSTOMER ||--o{ ORDER : places
  ORDER ||--|{ ORDER_ITEM : contains
  PRODUCT ||--o{ ORDER_ITEM : "appears in"
  CUSTOMER {
    string id PK
    string email UK
    string name
  }
  ORDER {
    uuid id PK
    timestamp created_at
    string status
  }
  ORDER_ITEM {
    uuid order_id PK, FK
    uuid product_id PK, FK
    int qty
  }
```

Cardinality: `||` exactly one, `|o` zero or one, `}|` one or more, `}o` zero or more.
Attribute type supports `string(99)`, `string[]`; keys `PK`, `FK`, `UK`; a quoted string after
the name is a comment. Entity and attribute names are usually uppercase/lowercase by convention,
not requirement.

## State diagram

```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> Running : start
  Running --> Idle : stop
  Running --> Failed : error
  Failed --> [*]

  state Running {
    [*] --> Fetching
    Fetching --> Parsing : bytes
    Parsing --> [*]
  }

  state fork_state <<fork>>
  Running --> fork_state
  fork_state --> Notify
  fork_state --> Persist
  state join_state <<join>>
  Notify --> join_state
  Persist --> join_state
  join_state --> Idle

  state choice <<choice>>
  Idle --> choice : event
  choice --> Running : mode = fast
  choice --> Queued : mode = safe

  note right of Idle : waits for input
```

Use `stateDiagram-v2` (not `stateDiagram`). Composite states are `state Name { ... }`;
concurrency uses `--` inside a composite.

## Gantt

```mermaid
gantt
  title Release plan
  dateFormat YYYY-MM-DD
  axisFormat %m-%d
  excludes weekends
  todayMarker off

  section Design
  Spec              :done, spec, 2026-01-05, 10d
  Review            :active, rev, after spec, 4d

  section Build
  API               :api, after rev, 12d
  UI                :ui, after rev, 9d
  Integration       :crit, int, after api, 5d

  section Ship
  Release           :milestone, m1, after int, 0d
```

Task syntax: `Title :tags, id, start, end|duration`. Tags: `done`, `active`, `crit`, `milestone`.
Start can be a date, `after id`, or `until id` for end. Add `%%` comments above sections if the
plan needs provenance.

## C4 (context / container / component / dynamic / deployment)

```mermaid
C4Context
  title Order system — context
  Person(customer, "Customer", "Places orders")
  System(shop, "Shop", "Web storefront")
  System_Ext(pay, "Payment provider", "Cards")
  SystemDb_Ext(erp, "ERP", "Inventory & fulfilment")

  Rel(customer, shop, "Uses", "HTTPS")
  Rel(shop, pay, "Authorizes", "HTTPS")
  Rel(shop, erp, "Reads stock", "REST")

  UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
```

Start with `C4Context`, `C4Container`, `C4Component`, `C4Dynamic`, or `C4Deployment`.
Elements: `Person`, `Person_Ext`, `System`, `System_Ext`, `SystemDb`, `SystemDb_Ext`,
`SystemQueue`, `Container`, `ContainerDb`, `Container_Ext`, `Component`, `Deployment_Node`.
Boundaries: `Enterprise_Boundary`, `System_Boundary`, `Container_Boundary`, `Boundary`.
Relations: `Rel(from, to, label, ?technology)`, `BiRel`, `Rel_Back`, `Rel_U/D/L/R`.
Styling: `UpdateElementStyle`, `UpdateRelStyle`, `UpdateLayoutConfig`.
Layout is statement-order driven — reorder declarations to move boxes; there is no auto-layout
control beyond `UpdateLayoutConfig`. Keep C4 for genuine C4 work; otherwise an `architecture-beta`
or flowchart is less rigid.

## Architecture (beta, v11+)

```mermaid
architecture-beta
  group api(cloud)[API]
  service db(database)[Postgres] in api
  service cache(disk)[Redis] in api
  service app(server)[orders-api] in api
  service cdn(internet)[CDN]

  cdn:R --> L:app
  app:B --> T:db
  app:R --> L:cache

  junction bus
  app:B --> T:bus
  bus:B --> T:db
```

Built-in icons: `cloud`, `database`, `disk`, `internet`, `server`; iconify packs can be
registered (`logos:aws-lambda` needs the pack installed). Edges use side ports
`{service}:{T|B|L|R} <--|--> {T|B|L|R}:{service}`; `{group}` routes an edge from a group
boundary. `align row a b c` / `align column a b c` (v11.16+) fixes nodes onto a row/column when
the force layout stacks siblings. Tune spacing via `config.architecture`
(`nodeSeparation`, `idealEdgeLengthMultiplier`, `seed`).

## Block diagram (manual layout)

```mermaid
block
  columns 3
  A["Ingest"] B["Transform"] C["Store"]
  A --> B
  B --> C
  block:group1:2
    columns 2
    D["Parse"] E["Validate"]
  end
  C --> D
  space
  F["Report"]
  E --> F
  style C fill:#EEF4FF,stroke:#2563EB
```

`block` gives you explicit placement (unlike `flowchart`): items fill columns left-to-right,
`space` / `space:2` insert gaps, `id:2` spans columns, `block:id:2 ... end` nests, and
`blockArrowId<[" "]>(right)` draws a block arrow. Use it when auto-layout keeps moving a
small architecture or a slide graphic into the wrong place.

## Sankey

```mermaid
---
config:
  sankey:
    showValues: true
    linkColor: gradient
    nodeAlignment: justify
---
sankey
%% source,target,value
API,Search,420
API,Checkout,180
Search,Cache,300
Search,DB,120
Checkout,DB,180
```

Three CSV columns only: `source,target,value`. Blank lines are allowed; quote fields containing
commas; keyword is `sankey` in v11.7+ (`sankey-beta` in older versions). Values must be
non-negative and flows should balance if the diagram claims conservation.

## XY chart (bar / line)

```mermaid
xychart
  title "p95 latency by week"
  x-axis ["W1", "W2", "W3", "W4"]
  y-axis "ms" 0 --> 900
  line "before" [780, 760, 720, 710]
  line "after" [790, 520, 480, 460]
```

`xychart` (v11.3+); `xychart-beta` alias. `bar "series" [...]`, `line "series" [...]`,
`x-axis title min --> max` or `x-axis [cat, "cat with space"]`, `y-axis title min --> max`.
Config: `width`, `height`, `showDataLabel`, `showDataLabelOutsideBar`, `plotColorPalette`.
Data labels and point labels need recent versions. For real data analysis, use Python/JS —
xychart is for small, illustrative series.

## Other useful diagrams

```mermaid
pie showData
  title Traffic sources
  "Organic" : 52
  "Direct" : 28
  "Referral" : 20
```

```mermaid
gitGraph
  commit id: "init"
  branch feature
  commit id: "api"
  checkout main
  merge feature tag: "v1.2"
```

```mermaid
timeline
  title Project history
  section 2025
    Q1 : Prototype : User interviews
    Q3 : Beta
  section 2026
    Q1 : Public launch
```

```mermaid
mindmap
  root((Order system))
    API
      auth
      rate limit
    Storage
      Postgres
      Redis
```

```mermaid
quadrantChart
  title Effort vs impact
  x-axis Low effort --> High effort
  y-axis Low impact --> High impact
  quadrant-1 Do now
  quadrant-2 Plan
  quadrant-3 Drop
  quadrant-4 Quick wins
  Caching: [0.2, 0.8]
  Search: [0.7, 0.9]
```

`requirementDiagram` exists for requirements traceability; `packet`, `kanban`, `treeView`,
`zenuml`, and `venn` are newer/experimental — confirm the target renderer supports them before
committing a doc to them.

## Styling and accessibility

- Themes: `default`, `neutral`, `dark`, `forest`, `base`. `base` + `themeVariables` gives the
  most control. Useful variables: `primaryColor`, `primaryTextColor`, `primaryBorderColor`,
  `secondaryColor`, `tertiaryColor`, `lineColor`, `fontFamily`, `fontSize`.
- Fonts: set `fontFamily` to fonts that exist **where it renders**. For CJK include
  `'Noto Sans CJK SC', 'Microsoft YaHei', 'PingFang SC', 'Hiragino Sans GB'`. Mermaid does not
  ship fonts; GitHub uses its own stack.
- `classDef` for semantic classes (`external`, `deprecated`, `hot`) instead of ad-hoc colors.
  Keep one meaning per style and explain it in the caption/legend.
- Accessibility: put `accTitle:` and `accDescr:` on the line after the diagram keyword —
  Mermaid's accessibility statements become the SVG's `<title>`/`<desc>` in the live editor and
  most renderers. Also give the surrounding Markdown image a real alt string, since some hosts
  ignore the embedded metadata.

## Gotchas and parse errors

| Symptom | Cause / fix |
|---|---|
| `Parse error on line N ... Expecting 'SQE' ... got 'PS'` | unquoted label with parentheses/brackets. Wrap in quotes. |
| `Lexical error on line N. Unrecognized text.` | stray `;`, unclosed quote, or a reserved word in a label. |
| `No diagram type detected` | typo in the keyword, leading BOM/whitespace, or an unsupported diagram type. |
| Diagram renders an error box in the browser | `mermaid.parse()` failed; check the console for the line. |
| `end` node breaks the flowchart | rename to `END`; `end` closes subgraphs. |
| Label shows literal `<br>` | HTML labels disabled or the renderer escaped them; use a space or upgrade. |
| Subgraph `direction` ignored | edges cross the subgraph boundary; set direction at the top level. |
| Text overflows the box | set `useMaxWidth: false` for export, widen the canvas, or shorten labels. |
| CJK shows boxes | no CJK font available to the renderer; set `fontFamily` to an installed CJK font. |
| `mmdc` fails with `Could not find Chrome` | install Chromium or set `PUPPETEER_EXECUTABLE_PATH`. |
| `mmdc` hangs/fails in Docker | pass `-p puppeteer-config.json` with `--no-sandbox`. |
| Output SVG is blank | parse error swallowed by an old CLI; render with `-q` off and read the error. |
| Layout is spaghetti | switch `layout: elk`, reduce nodes per figure, or use containers/subgraphs. |

**Validate before shipping:** re-run the renderer and confirm exit code 0 and a non-empty file
(`test -s out.svg`). Then open the SVG/PNG and look for the visual issues a parser cannot catch.

## Fast recipes

**Pipeline in a README**

```mermaid
flowchart LR
  Raw["raw/*.csv"] --> Clean["clean.py"]
  Clean --> Features["features.py"]
  Features --> Train["train.py"]
  Train --> Metrics["metrics.json"]
  Train --> Model["model.pt"]
  classDef artifact fill:#F9FAFB,stroke:#D1D5DB,color:#1F2937;
  class Raw,Metrics,Model artifact
```

**Request lifecycle**

```mermaid
sequenceDiagram
  autonumber
  participant C as Client
  participant E as Edge
  participant A as API
  participant Q as Queue
  participant W as Worker
  C->>E: POST /jobs
  E->>A: forward
  A->>Q: enqueue job
  A-->>C: 202 Accepted
  Q->>W: deliver
  W-->>Q: ack
```

**Data model for docs**

```mermaid
erDiagram
  USER ||--o{ PROJECT : owns
  PROJECT ||--|{ RUN : has
  RUN ||--o{ ARTIFACT : produces
  USER { uuid id PK  string email UK }
  PROJECT { uuid id PK  uuid owner_id FK  string name }
  RUN { uuid id PK  uuid project_id FK  string status  timestamptz started_at }
  ARTIFACT { uuid id PK  uuid run_id FK  string kind  string path }
```
