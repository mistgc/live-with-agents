# draw.io cheatsheet

draw.io (diagrams.net) stores diagrams as `mxGraphModel` XML inside `.drawio`. Use it when a
human will keep editing the diagram, when placement must be exact, or when swimlanes/containers
and cloud icon libraries carry meaning. It is a poor fit for docs-as-code churn: XML diffs are
noisy and every node needs coordinates.

Key decision: **generate uncompressed XML**. draw.io opens plain `<mxfile>` without
`compressed="true"`, and reviewers can read the diff. Never emit base64/deflate.

## Contents

[File anatomy](#file-anatomy) · [Styles](#style-strings) · [Containers](#containers-swimlanes-groups) ·
[Edges](#edges) · [Layout](#layout-discipline) · [Color/type](#color-and-type) ·
[Pages/layers](#pages-layers-metadata) · [Export](#export) · [Validation](#validate-generated-xml) ·
[Compressed files](#compressed-files-reading-only) · [Pitfalls](#pitfalls) · [Recipes](#fast-recipes)

## File anatomy

```
mxfile
└─ diagram id="page-1" name="Page-1"
   └─ mxGraphModel grid="1" gridSize="10" page="1" pageWidth="850" pageHeight="1100"
      └─ root
         ├─ mxCell id="0"                 # root container, no parent — always present
         ├─ mxCell id="1" parent="0"      # default layer — always present
         ├─ mxCell vertex="1" parent="1"  # shapes
         │  └─ mxGeometry x y width height as="geometry"
         ├─ mxCell edge="1" parent="1" source target
         │  └─ mxGeometry relative="1" as="geometry"
         └─ UserObject / object            # optional: links, tags, custom properties
            └─ mxCell
```

Cells are **not nested** in XML; hierarchy is the `parent` attribute. A cell later in `root`
draws on top of earlier cells.

Minimal valid file:

```xml
<mxfile host="app.diagrams.net" pages="1">
  <diagram id="order-path" name="Order path">
    <mxGraphModel grid="1" gridSize="10" page="0" adaptiveColors="none">
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />

        <mxCell id="web" value="Web" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#EEF4FF;strokeColor=#9DB8F2;" vertex="1" parent="1">
          <mxGeometry x="40" y="40" width="140" height="60" as="geometry" />
        </mxCell>
        <mxCell id="api" value="orders-api" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#EEF4FF;strokeColor=#9DB8F2;" vertex="1" parent="1">
          <mxGeometry x="260" y="40" width="140" height="60" as="geometry" />
        </mxCell>
        <mxCell id="db" value="Postgres" style="shape=cylinder3;whiteSpace=wrap;html=1;fillColor=#F3EEFF;strokeColor=#B9A6F0;" vertex="1" parent="1">
          <mxGeometry x="480" y="35" width="120" height="70" as="geometry" />
        </mxCell>

        <mxCell id="e1" value="POST /orders" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;labelBackgroundColor=default;defaultLabelBackgroundColor=page;" edge="1" parent="1" source="web" target="api">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
        <mxCell id="e2" value="INSERT" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;" edge="1" parent="1" source="api" target="db">
          <mxGeometry relative="1" as="geometry" />
        </mxCell>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

Hard requirements:

- `id="0"` and `id="1" parent="0"` must exist, in that order.
- Every other cell has a unique `id` and a `parent` that exists.
- Vertices: `vertex="1"` + `mxGeometry` with `as="geometry"`.
- Edges: `edge="1"`, a `<mxGeometry relative="1" as="geometry" />` child (self-closing edge cells
  are invalid), and `source`/`target` pointing at existing vertex ids. Unconnected ends need
  `mxPoint as="sourcePoint"` / `as="targetPoint"`.
- `html=1` whenever the label contains markup; escape XML in attributes.
- Coordinates: origin top-left, `x` right, `y` down, pixels.

## Style strings

`style` is `key=value;key=value;...`, case-sensitive, `1`/`0` booleans, `#RRGGBB` colors.
A bare token is a shape/style name (`ellipse`, `rhombus`, `swimlane`, `group`, `text`).

| Need | Keys |
|---|---|
| Rounded rectangle | `rounded=1;arcSize=12;whiteSpace=wrap;html=1;` |
| Fill / border / text | `fillColor=#EEF4FF;strokeColor=#9DB8F2;fontColor=#1F2937;strokeWidth=1.5;` |
| No fill / dashed | `fillColor=none;` `dashed=1;dashPattern=6 4;` |
| Font | `fontSize=14;fontStyle=1;fontFamily=Inter;` (`fontStyle`: 1 bold, 2 italic, 4 underline, add them) |
| Alignment | `align=left;verticalAlign=top;spacingLeft=8;spacingTop=6;spacing=4;` |
| Opacity / shadow | `opacity=80;shadow=1;` |
| Orthogonal edge | `edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;` |
| Straight / curved | no `edgeStyle` / `curved=1;` |
| ER edge | `edgeStyle=entityRelationEdgeStyle;html=1;` |
| Arrowheads | `endArrow=classic;endSize=8;endFill=1;startArrow=none;` |
| Edge label cut-out | `labelBackgroundColor=default;defaultLabelBackgroundColor=page;` |
| Container | `swimlane;startSize=28;container=1;pointerEvents=0;` |
| Invisible group | `group;pointerEvents=0;` |
| Hand-drawn | `sketch=1;curveFitting=1;jiggle=2;` |
| Icon label below | `verticalLabelPosition=bottom;verticalAlign=top;labelPerimeter=1;` |

Shapes: `rectangle` (default), `ellipse`, `rhombus`, `hexagon`, `triangle`, `cylinder3`,
`document`, `note`, `folder`, `process`, `startState`, `endState`, `umlLifeline`, `actor`,
`component`, `table`, `swimlane`, `group`, `text`, `image` (needs `image=<url>`).
Extended stencils: `shape=mxgraph.flowchart.document`, `shape=mxgraph.aws4.lambda`,
`shape=mxgraph.azure.*`, `shape=mxgraph.gcp2.*`, `shape=mxgraph.cisco19.*`,
`shape=mxgraph.kubernetes.*`, `shape=mxgraph.bpmn.*`, `shape=mxgraph.pid.*`.

Arrow values: `none`, `classic`, `classicThin`, `block`, `open`, `oval`, `diamond`,
`diamondThin`, `box`, `halfCircle`, `async`, `openAsync`, ER crow's feet like `ERmany`,
`ERmandOne`, `ERone`, `ERzeroToOne`. `endFill=0` for hollow UML triangles/diamonds.

## Containers, swimlanes, groups

- Containment is `parent="<container_id>"`, and child coordinates are **relative to the
  container's top-left**. The header area counts: start children at `y >= startSize` (or
  `x >= startSize` when `horizontal=0`).
- Use `swimlane` when the container needs a title bar or its own connections; use `group` for
  an invisible grouping; add `container=1;pointerEvents=0;` to any shape used purely as a box.
- Edges belong to the **innermost container that holds both endpoints**; when one endpoint is
  outside all containers, use `parent="1"`. Putting an edge higher than its endpoints makes
  auto-layout place it wrong.
- Cross-boundary edges are normal — do not route around the container by hand.

```xml
<mxCell id="vpc" value="VPC" style="swimlane;startSize=28;container=1;pointerEvents=0;fillColor=#F7F8FA;strokeColor=#D5DAE1;html=1;" vertex="1" parent="1">
  <mxGeometry x="40" y="40" width="520" height="300" as="geometry" />
</mxCell>
<mxCell id="az" value="AZ us-east-1a" style="swimlane;startSize=24;container=1;pointerEvents=0;fillColor=#FFFFFF;strokeColor=#D5DAE1;html=1;" vertex="1" parent="vpc">
  <mxGeometry x="20" y="40" width="300" height="240" as="geometry" />
</mxCell>
<mxCell id="app" value="web-1" style="rounded=1;whiteSpace=wrap;html=1;" vertex="1" parent="az">
  <mxGeometry x="20" y="40" width="120" height="60" as="geometry" />
</mxCell>
<mxCell id="db" value="db-1" style="shape=cylinder3;whiteSpace=wrap;html=1;" vertex="1" parent="az">
  <mxGeometry x="160" y="35" width="100" height="70" as="geometry" />
</mxCell>
```

Swimlane process (lanes stacked, header on the left):

```xml
<mxCell id="lane1" value="Customer" style="swimlane;horizontal=0;startSize=110;container=1;pointerEvents=0;fillColor=#F7F8FA;strokeColor=#D5DAE1;html=1;" vertex="1" parent="1">
  <mxGeometry x="0" y="0" width="1200" height="150" as="geometry" />
</mxCell>
<mxCell id="n1" value="Place order" style="rounded=1;whiteSpace=wrap;html=1;" vertex="1" parent="lane1">
  <mxGeometry x="120" y="45" width="140" height="60" as="geometry" />
</mxCell>
<mxCell id="lane2" value="System" style="swimlane;horizontal=0;startSize=110;container=1;pointerEvents=0;fillColor=#F6F9FF;strokeColor=#D5DAE1;html=1;" vertex="1" parent="1">
  <mxGeometry x="0" y="150" width="1200" height="150" as="geometry" />
</mxCell>
<mxCell id="n2" value="Validate" style="rounded=1;whiteSpace=wrap;html=1;" vertex="1" parent="lane2">
  <mxGeometry x="300" y="45" width="140" height="60" as="geometry" />
</mxCell>
<mxCell id="e1" edge="1" parent="1" source="n1" target="n2" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;">
  <mxGeometry relative="1" as="geometry" />
</mxCell>
```

## Edges

- Prefer letting the router work: set `source`, `target`, and an `edgeStyle`. Do not hand-place
  waypoints unless geometry demands it.
- If you must: `<Array as="points"><mxPoint x="..." y="..."/></Array>` inside `mxGeometry`.
- Pin endpoints with `exitX/exitY/entryX/entryY` (0–1, relative to the shape) only when a
  default routing looks wrong; `exitPerimeter=0` attaches to the bounding box corner.
- Edge labels: set `value` on the edge for a centered label. For a label at a specific spot, add
  a child cell with `vertex="1"`, `parent="<edge_id>"`, and `<mxGeometry x="-0.6" y="0" relative="1" as="geometry" />`
  (`x` runs −1 → 1 along the edge; `y` is the offset in px).
- One meaning per style: solid = sync/call, dashed = async/optional/inferred, thick = critical
  path. Add a legend node when two meanings coexist.

## Layout discipline

Draw.io will not lay anything out for you. Use a grid and keep it boring:

- Columns: `x = 40 + 180 * col`; rows: `y = 40 + 120 * row`.
- Standard sizes: rectangle `140×60`, decision `160×90`, circle `60×60`, cylinder `100×70`,
  container padding `20–40`.
- One node per grid cell; reserve an empty row/column for edge labels and ortho bends.
- Align siblings to the same `x` or `y`; the eye reads alignment before it reads content.
- Leave ≥ 40 px between a container border and its children; ≥ 20 px between groups.
- Keep the page size (`pageWidth`/`pageHeight`) at least as large as the content bounds, or set
  `page="0"` to let the canvas grow.

## Color and type

Quiet default (matches the vizit default palette):

| Role | Fill | Stroke | Text |
|---|---|---|---|
| Step / service | `#EEF4FF` | `#9DB8F2` | `#1F2937` |
| Decision | `#FFF6E0` | `#E8C36A` | `#1F2937` |
| Start / success | `#E7F6EC` | `#8BCB9F` | `#1F2937` |
| Error | `#FDECEC` | `#EBA3A3` | `#1F2937` |
| Data / storage | `#F3EEFF` | `#B9A6F0` | `#1F2937` |
| External / muted | `#F2F4F7` | `#B8C0CC` | `#5A626E` |
| Container | `#F7F8FA` | `#D5DAE1` | `#5A626E` |
| Connector | — | `#8A94A6` | `#5A626E` |

Rules: one accent hue for emphasis; neutral gray for structure; status colors only with a
legend; text contrast ≥ 4.5:1; don't rely on red/green alone. For dark pages set
`background="#0F172A"` and `adaptiveColors="none"` on `mxGraphModel` so draw.io does not
re-tint your colors.

CJK labels: add `fontFamily=Noto Sans CJK SC` (or `Microsoft YaHei` on Windows,
`PingFang SC` on macOS) to each text-bearing style, and verify in the export. Draw.io does not
embed fonts in `.drawio`; the viewer's system must have them.

## Pages, layers, metadata

- Multi-page: multiple `<diagram id="..." name="...">` elements. Link pages with
  `<UserObject ... link="data:page/id,<diagram-id>">`.
- Layers: `<mxCell id="layer2" value="Annotations" parent="0" />`, then shapes with
  `parent="layer2"`. Later layers draw on top.
- Tags / custom properties: wrap the cell in `<UserObject id="..." label="..." tags="backend critical" owner="team-x">`
  and put the `<mxCell>` inside without an `id`.
- Accessibility: `<diagram ... alt="...">` feeds the accessible name of SVG exports. Also keep
  the diagram title in the page content.

## Export

draw.io Desktop CLI (the only reliable headless exporter):

```bash
# SVG, 2x, transparent, cropped to content
drawio -x -f svg -s 2 -t -o diagram.svg diagram.drawio

# PNG for a slide; --embed-diagram keeps the source editable inside the PNG
drawio -x -f png -s 2 --embed-diagram -o diagram.png diagram.drawio

# PDF for print, all pages, cropped
drawio -x -f pdf --all-pages --crop -o diagram.pdf diagram.drawio

# Uncompressed XML output (for review) and re-import of Mermaid
drawio -x -f xml -u -o out.drawio in.drawio
drawio -x -f svg -o pipeline.svg pipeline.mmd

# Linux CI / container
xvfb-run -a drawio --no-sandbox -x -f svg -o out.svg in.drawio
```

Flags that matter: `-x/--export`, `-f/--format` (`svg png jpg pdf xml html`), `-o/--output`,
`-s/--scale`, `-t/--transparent`, `-b/--border`, `--crop` (PDF), `-e/--embed-diagram`,
`-a/--all-pages`, `-p/--page-index` (1-based), `-l/--layers`, `-u/--uncompressed`,
`--width`/`--height`, `--no-sandbox`. Export is not truly headless on Linux: use `xvfb-run`.

No draw.io installed? Validate the XML (below) and deliver the `.drawio`; tell the user it
opens in the app/VS Code extension. Do not claim a rendered image you never produced.

## Validate generated XML

Parser checks catch the mistakes that make draw.io silently drop cells:

```python
#!/usr/bin/env python3
"""Structural checks for a generated .drawio file."""
import sys
import xml.etree.ElementTree as ET
from collections import Counter

path = sys.argv[1]
root = ET.parse(path).getroot()
errors, warnings = [], []

for diagram in root.iter("diagram"):
    cells = {c.get("id"): c for c in diagram.iter("mxCell")}
    if "0" not in cells or "1" not in cells:
        errors.append(f"{diagram.get('name')}: missing root/layer cells 0 and 1")
        continue
    if cells["1"].get("parent") != "0":
        errors.append("layer cell 1 must have parent=0")
    ids = [c.get("id") for c in diagram.iter("mxCell")]
    for cid, count in Counter(ids).items():
        if count > 1:
            errors.append(f"duplicate id {cid!r} ({count} cells)")
        if cid is None:
            errors.append("cell without an id")
    for cid, cell in cells.items():
        if cid != "0" and cell.get("parent") not in cells:
            errors.append(f"{cid}: dangling parent {cell.get('parent')!r}")
        if cell.get("edge") == "1":
            if cell.find("mxGeometry") is None:
                errors.append(f"{cid}: edge without mxGeometry")
            for end in ("source", "target"):
                ref = cell.get(end)
                if ref and ref not in cells:
                    errors.append(f"{cid}: {end} -> missing cell {ref!r}")
        if cell.get("vertex") == "1" and cell.find("mxGeometry") is None:
            errors.append(f"{cid}: vertex without mxGeometry")
    # sibling overlap check (containers legitimately contain other cells)
    siblings = {}
    for cid, cell in cells.items():
        if cell.get("vertex") == "1" and cid not in ("0", "1"):
            g = cell.find("mxGeometry")
            if g is None:
                continue
            siblings.setdefault(cell.get("parent"), []).append((cid, g))
    for parent, items in siblings.items():
        for i, (a, ga) in enumerate(items):
            for b, gb in items[i + 1:]:
                ax, ay = float(ga.get("x", 0)), float(ga.get("y", 0))
                bx, by = float(gb.get("x", 0)), float(gb.get("y", 0))
                aw, ah = float(ga.get("width", 0)), float(ga.get("height", 0))
                bw, bh = float(gb.get("width", 0)), float(gb.get("height", 0))
                ox = min(ax + aw, bx + bw) - max(ax, bx)
                oy = min(ay + ah, by + bh) - max(ay, by)
                if ox > 8 and oy > 8:
                    warnings.append(f"{a} overlaps {b} (siblings under {parent!r})")

print("\n".join(f"ERROR {e}" for e in errors) or "structure: ok")
print("\n".join(f"WARN  {w}" for w in warnings))
sys.exit(1 if errors else 0)
```

Run it, fix errors, then export. Open the exported SVG/PNG and inspect it — XML validity does
not mean visual correctness.

## Compressed files (reading only)

Most real-world `.drawio` files are compressed. Never generate this form, but you may need to
read an existing one:

```python
import base64, urllib.parse, zlib

def decompress(text: str) -> str:
    raw = zlib.decompress(base64.b64decode(text), -15)   # raw DEFLATE, no header
    return urllib.parse.unquote(raw.decode("utf-8"))

def compress(xml: str) -> str:
    data = urllib.parse.quote(xml, safe="!'()*~").encode("ascii")
    d = zlib.compressobj(9, zlib.DEFLATED, -15)
    return base64.b64encode(d.compress(data) + d.flush()).decode("ascii")
```

`.drawio.svg` stores the whole file XML-escaped in the root SVG `content` attribute;
`.drawio.png` stores it in a `tEXt`/`zTXt` chunk (`mxfile` or `mxGraphModel`). Both are editable
in draw.io. For a reviewable artifact, prefer plain `.drawio` + exported `.svg` over
`.drawio.svg` (the latter is opaque in diffs).

## Pitfalls

| Symptom | Cause / fix |
|---|---|
| Shapes invisible / file opens empty | cells missing `parent`, or ids collided |
| Edge renders detached | edge missing `source`/`target`, or child self-closed without geometry |
| Child lands outside its box | child coordinates not relative to the container; ignored `startSize` |
| HTML shown literally | `html=1` missing, or `<`/`&` not XML-escaped in `value` |
| Newline shows as `\n` | use `&#xa;` or `<br>` with `html=1` |
| Text clipped | `whiteSpace=wrap` missing, or shape too small for the font |
| Export blank in CI | no display: wrap with `xvfb-run -a` and add `--no-sandbox` |
| Colors change in dark mode | draw.io adaptive colors; set `adaptiveColors="none"` |
| SVG text unreadable on a slide | text too small at export size; raise `fontSize` or `--scale` |
| Huge diff on every save | file saved compressed; export/re-save as uncompressed for review |
| Arrow crosses a box | router is obstacle-blind; move nodes, add a waypoint, or use `libavoidRouting=1` |
| Free-floating edge label | label cell missing `parent="<edge id>"` and `relative="1"` |

## Fast recipes

**Layered architecture**

```xml
<mxfile><diagram id="arch" name="Architecture"><mxGraphModel page="0" adaptiveColors="none"><root>
  <mxCell id="0"/><mxCell id="1" parent="0"/>
  <mxCell id="client" value="Client" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#F2F4F7;strokeColor=#B8C0CC;" vertex="1" parent="1"><mxGeometry x="40" y="40" width="140" height="60" as="geometry"/></mxCell>
  <mxCell id="edge" value="Edge / CDN" style="rounded=1;whiteSpace=wrap;html=1;" vertex="1" parent="1"><mxGeometry x="260" y="40" width="140" height="60" as="geometry"/></mxCell>
  <mxCell id="api" value="orders-api" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#EEF4FF;strokeColor=#9DB8F2;" vertex="1" parent="1"><mxGeometry x="480" y="40" width="140" height="60" as="geometry"/></mxCell>
  <mxCell id="db" value="Postgres" style="shape=cylinder3;whiteSpace=wrap;html=1;fillColor=#F3EEFF;strokeColor=#B9A6F0;" vertex="1" parent="1"><mxGeometry x="700" y="35" width="110" height="70" as="geometry"/></mxCell>
  <mxCell id="e1" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;" edge="1" parent="1" source="client" target="edge"><mxGeometry relative="1" as="geometry"/></mxCell>
  <mxCell id="e2" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;" edge="1" parent="1" source="edge" target="api"><mxGeometry relative="1" as="geometry"/></mxCell>
  <mxCell id="e3" value="SQL" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;" edge="1" parent="1" source="api" target="db"><mxGeometry relative="1" as="geometry"/></mxCell>
</root></mxGraphModel></diagram></mxfile>
```

**Decision flow** — use `rhombus` for the branch, put the condition in the diamond, label the
outgoing edges with the answers, and keep one exit direction per branch (e.g. "yes" continues
down, "no" goes right). This is the fastest way to make a flowchart readable.

**Sequence-style interaction** — draw.io is the wrong tool. Use Mermaid's `sequenceDiagram`;
the lifelines, activations, and nested `alt` blocks are automatic and correct.
