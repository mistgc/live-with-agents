# Python cheatsheet

Python is the right medium for **data-driven figures**: real datasets in, publication or report
quality out, reproducible by running the script. It is also the best path to Graphviz/DOT for
dependency and pipeline graphs.

Pick the library by the job:

| Job | Use |
|---|---|
| Precise static charts (paper, report, slide) | `matplotlib` |
| Fast statistical charts with sensible defaults | `seaborn` (built on matplotlib) |
| Interactive HTML charts / hover / zoom | `plotly` |
| Dependency, pipeline, hierarchy, network diagrams | Graphviz DOT (via `dot`) or `networkx` |
| Cloud architecture icons | `diagrams` (optional, needs Graphviz) |
| Animated/algorithm explainers | `manim` (out of scope; only if the project already uses it) |

## Environment

```bash
python -c "import matplotlib, pandas, numpy; print(matplotlib.__version__, pandas.__version__)"
pip install matplotlib pandas numpy          # core
pip install seaborn plotly kaleido           # optional
dot -V                                       # Graphviz binary, for DOT/PNG/SVG
```

- Headless: `import matplotlib; matplotlib.use("Agg")` before `pyplot`.
- Never call `plt.show()` in a script that should produce a file; save and report the path.
- Keep dependencies in the project's manifest, not as a comment that nobody installs. If the
  script needs extras, say so in the delivery note and in a header comment.

## Contents

[Environment](#environment) · [matplotlib](#matplotlib-the-reliable-core) · [Color](#color) ·
[CJK](#cjk-labels) · [seaborn](#seaborn) · [plotly](#plotly-interactive-html-optional-static) ·
[Graphviz](#graphviz--dot) · [networkx](#networkx-analysis--layout) · [diagrams](#cloud--architecture-diagrams-diagrams) ·
[Data checks](#data-integrity-checks) · [Verify](#verify) · [Pitfalls](#pitfalls) · [Checklist](#delivery-checklist)

## matplotlib: the reliable core

```python
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, MUTED, RULE, ACCENT = "#1F2937", "#6B7280", "#D1D5DB", "#2563EB"

fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=200, layout="constrained")
x = np.arange(1, 7)
y = np.array([120, 132, 128, 151, 149, 168])
ax.plot(x, y, color=ACCENT, linewidth=2, marker="o", markersize=4, label="orders")
ax.set_xlabel("Month")
ax.set_ylabel("Orders (thousands)")
ax.set_title("Orders grew 40% in six months", loc="left", fontsize=12, fontweight="bold")
ax.grid(axis="y", color=RULE, linewidth=0.8, alpha=0.7)
ax.set_axisbelow(True)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.legend(frameon=False, loc="upper left")
ax.text(0, -0.22, "Source: data/orders.csv · n=6 months", transform=ax.transAxes,
        fontsize=8, color=MUTED)
from pathlib import Path

OUT = Path(__file__).resolve().parent
fig.savefig(OUT / "orders.png", bbox_inches="tight")
fig.savefig(OUT / "orders.svg", bbox_inches="tight")
print("wrote", OUT / "orders.png")
```

Conventions that consistently produce good figures:

- `figsize` in **inches**; think in final size. A 6.4 in wide figure at 200 dpi is 1280 px; at
  300 dpi it is print-ready. Fonts: 8–11 pt for labels, 12–14 pt for the title.
- `layout="constrained"` (or `constrained_layout=True`) beats `tight_layout()` for multi-axes.
- `savefig(..., bbox_inches="tight")`; choose format by use: `.svg`/`.pdf` for vector,
  `.png` at `dpi=300` for slides/README, `.pdf` for LaTeX.
- Set `matplotlib.rcParams["pdf.fonttype"] = 42` and `"ps.fonttype" = 42` so PDF text stays
  selectable/editable in Illustrator instead of becoming Type 3 bitmaps.
- `svg.fonttype = "none"` keeps text as text in SVG (smaller, editable) but the viewer needs the
  font; `"path"` (default) embeds outlines and is safest for hand-off.
- Remove chartjunk: no top/right spines, no background grid on both axes, no 3D, no shadow.
- Put units on axes; put the source/n in a small footnote via `ax.text` or `fig.text`.
- Sort categorical bars by value unless the categories have a natural order.
- Bars start at zero. Line charts may use a non-zero baseline only if the axis is labeled and
  the distortion is intentional.
- Annotate the point that matters ("cache shipped") instead of adding a second color scale.

### Common chart recipes

**Line with uncertainty**

```python
ax.plot(x, y, color=ACCENT, linewidth=2, label="median")
ax.fill_between(x, lo, hi, color=ACCENT, alpha=0.16, linewidth=0, label="95% CI")
ax.legend(frameon=False)
```

**Sorted bar with values**

```python
order = np.argsort(values)
bars = ax.barh(np.array(labels)[order], np.array(values)[order], color=ACCENT, height=0.6)
ax.bar_label(bars, fmt="%.0f", padding=4, fontsize=9, color=INK)
ax.set_xlabel("Requests (millions)")
ax.spines[["top", "right", "bottom"]].set_visible(False)
ax.tick_params(axis="x", length=0)
```

**Histogram / distribution**

```python
ax.hist(values, bins="auto", color=ACCENT, edgecolor="white", linewidth=0.6)
ax.set_xlabel("Latency (ms)")
ax.set_ylabel("Requests")
ax.axvline(np.median(values), color=INK, linestyle="--", linewidth=1)
ax.text(np.median(values), ax.get_ylim()[1] * 0.92, " median", fontsize=9, color=INK)
```

**Scatter / relationship**

```python
ax.scatter(x, y, s=18, alpha=0.55, color=ACCENT, edgecolors="none")
# optional: least-squares trend
m, b = np.polyfit(x, y, 1)
ax.plot(np.sort(x), m * np.sort(x) + b, color=INK, linewidth=1.2, linestyle="--")
```

**Heatmap / matrix**

```python
im = ax.imshow(matrix, cmap="viridis", aspect="auto")
fig.colorbar(im, ax=ax, label="Requests")
ax.set_xticks(range(len(cols)), cols, rotation=45, ha="right")
ax.set_yticks(range(len(rows)), rows)
for i in range(len(rows)):
    for j in range(len(cols)):
        ax.text(j, i, f"{matrix[i, j]:.0f}", ha="center", va="center",
                color="white" if matrix[i, j] < matrix.max() * 0.6 else INK, fontsize=8)
```

**Small multiples** (usually better than one crowded chart)

```python
fig, axes = plt.subplots(1, 3, figsize=(9, 3), sharey=True, layout="constrained")
for ax, (name, frame) in zip(axes, groups.items()):
    ax.plot(frame["x"], frame["y"], color=ACCENT, linewidth=1.6)
    ax.set_title(name, fontsize=10, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
```

**Box / violin comparison**

```python
ax.boxplot(data, tick_labels=labels, widths=0.55, showfliers=False,
           medianprops={"color": ACCENT, "linewidth": 1.6})
ax.set_ylabel("Latency (ms)")
```

`tick_labels=` is matplotlib ≥ 3.9; on older versions use `labels=`.

**Time axis**

```python
import matplotlib.dates as mdates
ax.xaxis.set_major_locator(mdates.AutoDateLocator())
ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(ax.xaxis.get_major_locator()))
fig.autofmt_xdate()
```

**Log scale** — always label it (`ax.set_yscale("log")` + axis title "ms (log scale)"); log axes
hide zero and exaggerate small differences to non-experts.

## Color

Use a colorblind-safe qualitative palette (Okabe–Ito):

```python
OKABE_ITO = ["#000000", "#E69F00", "#56B4E9", "#009E73",
             "#F0E442", "#0072B2", "#D55E00", "#CC79A7"]
```

Sequential: `viridis`, `cividis`, `Blues`. Diverging: `RdBu`/`coolwarm` centered at zero.
Avoid `jet`/rainbow. Use ≤ 6 categorical colors; beyond that, group or facet. For print,
ensure the figure still reads in grayscale (vary lightness, not just hue).

## CJK labels

Matplotlib does not ship CJK glyphs. Point it at a font that exists, and verify:

```python
import matplotlib
matplotlib.rcParams["font.sans-serif"] = [
    "Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei",
    "PingFang SC", "Hiragino Sans GB", "WenQuanYi Zen Hei", "DejaVu Sans",
]
matplotlib.rcParams["axes.unicode_minus"] = False   # minus sign from a CJK font often missing

from matplotlib import font_manager
font_manager.findfont("Noto Sans CJK SC", fallback_to_default=False)  # raises if absent
```

If nothing is installed, either install a CJK font or keep labels in English and say why. Tofu
boxes render silently — look at the PNG.

## seaborn

Use it for statistical defaults, not for a different visual language. Keep matplotlib for the
final tweaks.

```python
import seaborn as sns
sns.set_theme(context="paper", style="ticks", palette="deep",
              rc={"axes.spines.top": False, "axes.spines.right": False})

ax = sns.lineplot(data=df, x="date", y="latency_ms", hue="region",
                  errorbar=("ci", 95), linewidth=1.6)
sns.barplot(data=df, x="group", y="score", errorbar=("ci", 95), capsize=0.1, ax=ax)
sns.histplot(data=df, x="latency_ms", bins=40, kde=True, ax=ax)
sns.heatmap(matrix, annot=True, fmt=".2f", cmap="viridis", linewidths=0.5, ax=ax)
```

- `errorbar=` replaced `ci=` in seaborn 0.12; state what the band means in the caption.
- Bar plots with error bars hide the distribution — for small n, show points or a box/violin.
- `sns.set_theme(style="whitegrid")` is fine on screen; remove the vertical grid for print.

## plotly (interactive HTML, optional static)

```python
import plotly.express as px

fig = px.line(df, x="date", y="latency_ms", color="region",
              labels={"latency_ms": "Latency (ms)"},
              title="p95 latency by region")
fig.update_layout(template="plotly_white", legend_title_text="",
                  margin=dict(l=40, r=20, t=48, b=40))
fig.write_html("latency.html", include_plotlyjs="cdn")   # small file, needs network
# fig.write_html("latency.html", include_plotlyjs=True) # self-contained, larger
```

- For a PNG/SVG you need `kaleido`: `fig.write_image("latency.svg", scale=2)`. Kaleido 1.x
  requires a Chrome install; if that fails, screenshot the HTML headlessly (see `js-ts.md`).
- `include_plotlyjs="cdn"` means the HTML breaks offline; use `True` for a portable artifact.
- Plotly's defaults are heavy for print. For papers, use matplotlib.

## Graphviz / DOT

DOT is ideal for pipelines, dependency graphs, and hierarchies: the layout engine does the hard
work, and the text is reviewable. You only need the `dot` binary — no Python package.

```python
import subprocess, pathlib

dot = """
digraph pipeline {
  rankdir=LR;
  graph [fontname="Helvetica", nodesep=0.35, ranksep=0.5, bgcolor="white"];
  node  [shape=box, style="rounded,filled", fillcolor="#EEF4FF",
         color="#9DB8F2", fontname="Helvetica", fontsize=11, margin="0.14,0.08"];
  edge  [color="#8A94A6", arrowsize=0.7, fontname="Helvetica", fontsize=9];

  raw     [label="raw/*.csv"];
  clean   [label="clean.py"];
  train   [label="train.py", fillcolor="#F3EEFF", color="#B9A6F0"];
  metrics [label="metrics.json", shape=note, fillcolor="#F9FAFB"];
  model   [label="model.pt"];

  raw -> clean -> train;
  train -> metrics [label="eval"];
  train -> model;
}
"""
pathlib.Path("pipeline.dot").write_text(dot, encoding="utf-8")
subprocess.run(["dot", "-Tsvg", "pipeline.dot", "-o", "pipeline.svg"], check=True)
subprocess.run(["dot", "-Tpng", "-Gdpi=200", "pipeline.dot", "-o", "pipeline.png"], check=True)
```

- Engines: `dot` (directed, layered — pipelines/DAGs), `neato`/`fdp` (force-directed), `circo`
  (circular), `twopi` (radial). Set the engine with `-K<engine>` or the `engine=` argument.
- `rankdir=LR|TB`; `splines=ortho|polyline|true`; `nodesep`/`ranksep` for spacing.
- Clusters: `subgraph cluster_api { label="services/api"; color="#D5DAE1"; style="rounded"; api; db; }`.
- HTML-like labels for tables: `label=<<b>API</b><br/><font point-size="9">orders</font>>`.
- Escape `&` as `&amp;`, `<`/`>` in plain labels; quote labels containing spaces/punctuation.
- CJK: `fontname="Noto Sans CJK SC"` on graph/node/edge; verify the output.
- `shape=cylinder` for databases, `shape=note` for artifacts, `shape=box3d` for packages,
  `style="rounded,filled"`, `penwidth=1.6` for emphasis.
- The Python `graphviz` package (`graphviz.Digraph`) is a thin wrapper that requires the binary
  too. Prefer writing DOT directly unless the project already uses the package.

## networkx (analysis + layout)

Use networkx when the graph itself is computed (dependencies, communities, centrality), not just
drawn. For static DAGs, Graphviz usually looks better.

```python
import networkx as nx
import matplotlib.pyplot as plt

G = nx.DiGraph()
G.add_edges_from([("raw", "clean"), ("clean", "train"), ("train", "model")])
pos = nx.spring_layout(G, seed=42, k=0.9)

fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
nx.draw_networkx_nodes(G, pos, node_size=1400, node_color="#EEF4FF",
                       edgecolors="#9DB8F2", linewidths=1.2, ax=ax)
nx.draw_networkx_edges(G, pos, arrows=True, arrowstyle="-|>", arrowsize=14,
                       edge_color="#8A94A6", width=1.4, ax=ax)
nx.draw_networkx_labels(G, pos, font_size=9, font_color="#1F2937", ax=ax)
ax.set_axis_off()
```

- Fix the layout seed (`seed=42`); otherwise the figure changes every run.
- > 100 nodes: don't draw the hairball. Filter by degree/community, aggregate, or show a table.
- For Graphviz-quality layout, `nx.nx_agraph.graphviz_layout` needs pygraphviz; alternatively
  export edges to DOT and let `dot` lay it out.

## Cloud / architecture diagrams (`diagrams`)

```bash
pip install diagrams   # requires Graphviz
```

```python
from diagrams import Diagram, Cluster
from diagrams.onprem.compute import Server
from diagrams.onprem.database import PostgreSQL
from diagrams.onprem.network import Internet

with Diagram("Order path", filename="order-path", outformat="svg", show=False,
             graph_attr={"fontname": "Helvetica", "splines": "ortho"}):
    with Cluster("services"):
        api = Server("orders-api")
        db = PostgreSQL("orders")
    Internet("client") >> api >> db
```

Use only when the diagram is genuinely about cloud/provider icons; otherwise labeled boxes are
clearer and don't drag in provider-specific shapes.

## Data integrity checks

The figure is only as good as the numbers. Do these inside the script:

```python
df = pd.read_csv("data/orders.csv", parse_dates=["date"])
assert {"date", "region", "latency_ms"} <= set(df.columns), "unexpected schema"
assert df["latency_ms"].notna().all(), "NaNs in latency"
assert (df["latency_ms"] >= 0).all(), "negative latency"

n = len(df)
span = f"{df.date.min():%Y-%m-%d} to {df.date.max():%Y-%m-%d}"
print(f"n={n}, span={span}, regions={df.region.nunique()}")
```

Save next to the script, not the shell's cwd — otherwise `python scripts/fig.py` writes to the
repo root and the next person cannot find the figure. The same rule applies to every artifact
and data file the script touches:

```python
from pathlib import Path
OUT = Path(__file__).resolve().parent
fig.savefig(OUT / "orders.png", bbox_inches="tight")
print("wrote", OUT / "orders.png")
```

- Never retype numbers from a table into the plotting code; read the source.
- Aggregate explicitly (`df.groupby(...).agg(...)`) and state the aggregation in the axis label.
- If you filter, print how many rows were dropped and why.
- Put the source path and date in the figure footnote and in the delivery note.

## Verify

```python
from PIL import Image
im = Image.open("orders.png")
print(im.size, im.mode)
assert im.size[0] >= 800 and im.size[1] >= 400, "figure too small"
```

Then **open the PNG with the `read` tool and look at it**. Check: clipped labels, overlapping
ticks, tofu glyphs, legend covering data, empty axes, wrong units, a 0–1 y-axis for counts.

## Pitfalls

| Symptom | Cause / fix |
|---|---|
| `RuntimeError: Invalid DISPLAY` or a hanging script | `plt.show()` on headless; use `Agg` and `savefig` |
| Output lands in the wrong folder | `savefig("x.png")` is cwd-relative; build paths from `Path(__file__).parent` |
| Labels cut off | `bbox_inches="tight"`, `layout="constrained"`, or shorten/rotate ticks |
| Tofu boxes for Chinese | no CJK font; set `font.sans-serif` and verify with `findfont` |
| Minus signs become boxes | `axes.unicode_minus = False` with CJK fonts |
| PDF text not editable in Illustrator | `pdf.fonttype = 42`, avoid rasterizing |
| Blurry slide image | export PNG at `dpi=300` or use SVG/PDF |
| Colors indistinguishable in print | use Okabe–Ito and vary lightness; test grayscale |
| Plotly PNG fails | install `kaleido` (and Chrome for Kaleido 1.x) or screenshot the HTML |
| Graphviz `syntax error` | unquoted label with `:`/`-`/spaces, unescaped `<`/`&`, or missing semicolon |
| Huge graph hairball | filter/aggregate, switch to a matrix or table, or split by subsystem |
| Figure changes every run | unseeded layout (`spring_layout`) or unsorted dict iteration |
| Numbers don't match the report | hand-typed data or a stale CSV; read the source and print the span |

## Delivery checklist

- [ ] Script reads the real data and prints `n`, date range, and output path.
- [ ] Dependencies are declared; the command is in the delivery note.
- [ ] Output is vector (SVG/PDF) for docs/paper, high-DPI PNG for slides/README.
- [ ] Fonts render (CJK checked), axes labeled, units present, source/n noted.
- [ ] The rendered image was opened and inspected, not just generated.
