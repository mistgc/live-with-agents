# JS/TS cheatsheet

JS/TS is the right medium when the visual ships to a browser (docs site, dashboard, app),
needs interaction (hover, zoom, filter), or must be a crisp, embeddable SVG. It is also the
fastest path to a **dependency-free** diagram when exact layout matters and you don't want a
full charting library.

Three delivery shapes, pick one before writing code:

| Shape | Use when | Output |
|---|---|---|
| **Hand-authored SVG** | static, exact placement, few nodes, no interactivity | `.svg` (+ optional `.html` wrapper) |
| **HTML + chart library** | charts that need axes/scales/tooltips or a data-driven dashboard | `.html`, screenshot/PDF |
| **Node script → SVG/PNG** | batch regeneration in CI, no browser at view time | `.svg`/`.png` via SSR or headless Chromium |

First check the project: `package.json` may already pin ECharts, Chart.js, D3, Vega-Lite,
React Flow, Cytoscape, or a design system. Use the installed library and version; do not add a
second charting stack for one figure. If there is no `package.json`, prefer a single HTML file
with a pinned CDN import, or a Node script with an explicit `package.json`.

## Contents

[SVG](#hand-authored-svg-zero-dependencies) · [ECharts](#echarts) · [Chart.js](#chartjs) ·
[Vega-Lite](#vega-lite) · [D3](#d3) · [Graph editors](#interactive-nodegraph-editors) ·
[Headless export](#headless-export) · [Mermaid.js](#mermaidjs-in-a-page) · [TypeScript](#typescript-notes) ·
[Gotchas](#gotchas) · [Checklist](#delivery-checklist)

## Hand-authored SVG (zero dependencies)

Best for small architecture/flow diagrams where you want exact coordinates and no build step.
The browser, GitHub, and every doc tool render it.

```html
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 200" role="img"
     aria-labelledby="title desc" font-family="Inter, 'Noto Sans CJK SC', 'Microsoft YaHei', sans-serif">
  <title id="title">Order request path</title>
  <desc id="desc">Browser calls orders-api, which writes to Postgres.</desc>
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5"
            markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="#8A94A6"/>
    </marker>
  </defs>
  <rect width="720" height="200" fill="#FFFFFF"/>

  <g>
    <rect x="40" y="70" width="150" height="60" rx="8" fill="#F2F4F7" stroke="#B8C0CC"/>
    <text x="115" y="100" text-anchor="middle" dominant-baseline="middle"
          font-size="14" fill="#1F2937">Web client</text>
  </g>
  <g>
    <rect x="285" y="70" width="150" height="60" rx="8" fill="#EEF4FF" stroke="#9DB8F2"/>
    <text x="360" y="100" text-anchor="middle" dominant-baseline="middle"
          font-size="14" fill="#1F2937">orders-api</text>
  </g>
  <g>
    <rect x="530" y="70" width="150" height="60" rx="8" fill="#F3EEFF" stroke="#B9A6F0"/>
    <text x="605" y="100" text-anchor="middle" dominant-baseline="middle"
          font-size="14" fill="#1F2937">Postgres</text>
  </g>

  <line x1="195" y1="100" x2="278" y2="100" stroke="#8A94A6" stroke-width="2"
        marker-end="url(#arrow)"/>
  <text x="236" y="88" text-anchor="middle" font-size="11" fill="#5A626E">POST /orders</text>

  <line x1="440" y1="100" x2="523" y2="100" stroke="#8A94A6" stroke-width="2"
        marker-end="url(#arrow)"/>
  <text x="481" y="88" text-anchor="middle" font-size="11" fill="#5A626E">INSERT</text>
</svg>
```

SVG rules that prevent most breakage:

- Always set `viewBox`; set `width`/`height` only if the consumer needs a fixed size.
- Coordinates are absolute inside `viewBox`; no layout engine. Use a grid (e.g. columns every
  180 px, rows every 120 px) and align manually.
- `text-anchor="middle"` centers horizontally; vertical centering with
  `dominant-baseline="middle"` works in browsers but is less portable in some converters —
  for a print pipeline, position text with an explicit `dy` offset instead.
- Multi-line text needs `<tspan x="..." dy="1.2em">`; SVG has no wrapping.
- Use `rx` on `<rect>` for rounded corners; `fill="none"` for outlines.
- Define arrowheads once in `<defs><marker>` and reference with `marker-end="url(#arrow)"`.
  `orient="auto-start-reverse"` lets one marker serve both ends.
- Keep fonts as a stack; don't reference a font file that won't travel with the SVG. For CJK,
  include `'Noto Sans CJK SC', 'Microsoft YaHei', 'PingFang SC'`.
- Accessibility: `<title>` + `<desc>` + `role="img"` + `aria-labelledby`; also add a real alt
  string wherever the SVG is embedded.
- Inline SVG (in HTML) can be styled by the page; `<img src="x.svg">` cannot. Inline only when
  you need CSS/JS interactivity.

If the diagram is data-driven (nodes/edges from JSON), generate the SVG from a small script
(Node or Python) that loops the spec — don't hand-edit 60 shapes.

## ECharts

Excellent defaults, SVG or canvas renderer, graph/sankey/treemap series, and **server-side SVG
rendering** with no browser. Current major: v6.

```html
<!doctype html>
<html lang="en"><meta charset="utf-8">
<body style="margin:0;background:#fff">
  <div id="chart" style="width:900px;height:420px"></div>
  <script src="https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js"></script>
  <script>
    const chart = echarts.init(document.getElementById('chart'), null, { renderer: 'svg' });
    // Attach before setOption: with animation:false the event can fire synchronously.
    chart.on('finished', () => { window.__chartReady = true; });
    chart.setOption({
      animation: false,
      color: ['#2563EB', '#8A94A6'],
      textStyle: { fontFamily: "Inter, 'Noto Sans CJK SC', 'Microsoft YaHei', sans-serif",
                   color: '#1F2937' },
      title: { text: 'p95 latency by week', left: 8, textStyle: { fontSize: 16 } },
      tooltip: { trigger: 'axis' },
      legend: { right: 8, top: 8, icon: 'roundRect' },
      grid: { left: 56, right: 24, top: 64, bottom: 44 },
      xAxis: { type: 'category', data: ['W1', 'W2', 'W3', 'W4'], axisTick: { show: false } },
      yAxis: { type: 'value', name: 'ms', splitLine: { lineStyle: { color: '#E5E7EB' } } },
      series: [
        { name: 'before', type: 'line', data: [780, 760, 720, 710], symbol: 'circle',
          symbolSize: 6, lineStyle: { width: 2 } },
        { name: 'after', type: 'line', data: [790, 520, 480, 460], symbol: 'circle',
          symbolSize: 6, lineStyle: { width: 2 } }
      ]
    });
    // Fallback for charts that render without emitting `finished`.
    requestAnimationFrame(() => requestAnimationFrame(() => { window.__chartReady = true; }));
  </script>
</body></html>
```

- `renderer: 'svg'` for crisp text and selectable output; `canvas` for very large datasets.
- `animation: false` for any figure you will screenshot; otherwise wait for the `finished` event.
- `graph` / `sankey` / `treemap` / `sunburst` series cover relationship and flow diagrams. For
  node-link graphs set `layout: 'none'` if you have real coordinates (e.g. from the repo).
- Vue/React integration: `echarts.init(ref)` in `onMounted`/`useEffect`, `chart.dispose()` on
  unmount, `chart.resize()` on container resize. Do not call `init` twice on the same element.
- ECharts' default palette is bright; override `color` with the project palette. Its default
  title/axis sizes are also large for print — set `textStyle.fontSize` and title size explicitly.

**Node-side SVG, no browser** (requires `npm i echarts`):

```js
const fs = require('node:fs');
const echarts = require('echarts');

const chart = echarts.init(null, null, {
  renderer: 'svg', ssr: true, width: 900, height: 420,
});
chart.setOption({ animation: false, /* same option object */ });
fs.writeFileSync('chart.svg', chart.renderToSVGString());
chart.dispose();
```

SSR output is a string; there is no layout/paint step and no interactivity. For a PNG, either
screenshot the HTML or convert the SVG (`resvg`, ImageMagick, or a browser).

## Chart.js

Simplest API for conventional charts; canvas-based, so text is not selectable and export is
raster.

```html
<canvas id="chart" width="900" height="420"></canvas>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js"></script>
<script>
  new Chart(document.getElementById('chart'), {
    type: 'bar',
    data: {
      labels: ['W1', 'W2', 'W3', 'W4'],
      datasets: [{ label: 'p95 (ms)', data: [780, 760, 720, 710],
                   backgroundColor: '#2563EB', borderRadius: 4 }]
    },
    options: {
      animation: false,
      responsive: false,          // fixed size for a reproducible screenshot
      devicePixelRatio: 2,        // crisp PNG on a 1x viewport
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, grid: { color: '#E5E7EB' },
             title: { display: true, text: 'Latency (ms)' } },
        x: { grid: { display: false } }
      }
    }
  });
  // Let the canvas paint before the export script captures it.
  requestAnimationFrame(() => { window.__chartReady = true; });
</script>
```

- `responsive: true` + a parent with no height is the classic "canvas is 0 px tall" bug. Give the
  wrapper an explicit size or set `responsive:false`.
- When the chart is created inside an async callback, set the ready flag after the first
  paint (`requestAnimationFrame`); setting it synchronously can capture an empty canvas.
- Canvas cannot use CSS for data labels; add the `chartjs-plugin-datalabels` plugin only if the
  project already includes it.
- For a vector version, use ECharts/Vega-Lite/SVG instead — Chart.js has no SVG renderer.

## Vega-Lite

A declarative grammar: one JSON spec, no imperative drawing, easy to regenerate and review.
Good for faceted/aggregated charts that live in docs.

```json
{
  "$schema": "https://vega.github.io/schema/vega-lite/v6.json",
  "width": 560,
  "height": 320,
  "data": {
    "values": [
      {"week": "W1", "variant": "before", "p95": 780},
      {"week": "W1", "variant": "after", "p95": 790},
      {"week": "W2", "variant": "before", "p95": 760},
      {"week": "W2", "variant": "after", "p95": 520}
    ]
  },
  "mark": {"type": "line", "point": true, "strokeWidth": 2},
  "encoding": {
    "x": {"field": "week", "type": "ordinal", "title": "Week"},
    "y": {"field": "p95", "type": "quantitative", "title": "Latency (ms)",
          "scale": {"zero": false}},
    "color": {"field": "variant", "type": "nominal", "title": null,
              "scale": {"range": ["#8A94A6", "#2563EB"]}}
  },
  "config": {
    "view": {"stroke": null},
    "axis": {"grid": false},
    "font": "Inter"
  }
}
```

Render:

```bash
# SVG via the bundled CLI (no browser; needs vega + vega-lite)
npx -y --package vega --package vega-lite vl2svg spec.vl.json chart.svg

# PNG needs a canvas build; prefer SVG then convert, or screenshot the HTML
npx -y --package vega --package vega-lite --package canvas vl2png spec.vl.json chart.png
```

- `data.values` is fine for a small figure; for real data use `"url": "data/orders.csv"` and note
  that the CLI resolves the URL relative to the spec. `file://` restrictions do not apply to the
  Node CLI, but do apply to a browser page.
- Use `transform` (`aggregate`, `filter`, `calculate`, `window`) so the figure is computed from
  data, not pre-baked numbers.
- `mark` can be an object or `{"type": "bar"}`; `encoding` drives axes/legends. Facet with
  `facet`/`row`/`column` instead of hand-placing subplots.
- `vega-embed` in the browser: `vegaEmbed('#el', spec, { actions: false, renderer: 'svg' })`.

## D3

Use D3 when the layout or interaction is genuinely custom (force graph, hierarchy, brushing,
transitions). If a standard chart library can draw it, D3 is extra code for the same result.

```js
import * as d3 from 'https://cdn.jsdelivr.net/npm/d3@7/+esm';

const data = [{name: 'W1', value: 780}, {name: 'W2', value: 460}];
const width = 560, height = 320, margin = {top: 24, right: 24, bottom: 40, left: 56};

const svg = d3.select('#chart').append('svg')
  .attr('viewBox', `0 0 ${width} ${height}`)
  .attr('font-family', 'Inter, sans-serif');

const x = d3.scaleBand().domain(data.map(d => d.name))
  .range([margin.left, width - margin.right]).padding(0.25);
const y = d3.scaleLinear().domain([0, d3.max(data, d => d.value)]).nice()
  .range([height - margin.bottom, margin.top]);

svg.append('g').attr('transform', `translate(0,${height - margin.bottom})`)
  .call(d3.axisBottom(x).tickSize(0));
svg.append('g').attr('transform', `translate(${margin.left},0)`)
  .call(d3.axisLeft(y).ticks(4));

svg.append('g').selectAll('rect').data(data).join('rect')
  .attr('x', d => x(d.name)).attr('y', d => y(d.value))
  .attr('width', x.bandwidth()).attr('height', d => y(0) - y(d.value))
  .attr('rx', 4).attr('fill', '#2563EB');
```

- v7 API: `selection.join()` replaces enter/update/exit boilerplate.
- Scales are the source of truth for positions; never hard-code pixel positions that a scale
  already computes.
- D3 does not provide axes styling, tooltips, or legends for free. Budget for that code.

## Interactive node/graph editors

If the deliverable is a graph the user can drag/expand (not a static figure), use the stack the
project already has:

- **React Flow** — node/edge editor with custom React nodes; good for workflow builders.
- **Cytoscape.js** — large graph analysis/visualization, layouts, filtering.
- **vis-network / sigma.js** — networks with many nodes.

These are application components, not figure generators. Confirm with the user that an
interactive editor is actually wanted; a static SVG is usually the better deliverable for docs.

## Headless export

Install once per machine:

```bash
npx -y playwright@1.65.2 install chromium
```

Quick screenshot of a local HTML file:

```bash
npx -y playwright@1.65.2 screenshot \
  --viewport-size="1200,800" --wait-for-timeout=1200 --full-page \
  chart.html chart.png
```

For delivery-quality export, use a script (2x scale, fonts/charts settled, transparent option):

```js
// export.mjs — node export.mjs chart.html chart.png
import { chromium } from 'playwright';
import { pathToFileURL } from 'node:url';
import path from 'node:path';

const [input, output] = process.argv.slice(2);
const browser = await chromium.launch();          // or { channel: 'chrome' } to reuse a system Chrome
const page = await browser.newPage({
  viewport: { width: 1200, height: 800 },
  deviceScaleFactor: 2,
});
await page.goto(pathToFileURL(path.resolve(input)).href, { waitUntil: 'load' });
await page.evaluate(() => document.fonts.ready);           // avoid clipped/reflowed labels
await page.waitForFunction(() => window.__chartReady === true, null, { timeout: 15000 });
await page.screenshot({ path: output, fullPage: true, omitBackground: true });
// PDF alternative: await page.pdf({ path: 'chart.pdf', printBackground: true, format: 'A4' });
await browser.close();
```

- Set `window.__chartReady = true` in the page after the chart's `finished`/render promise.
  Screenshotting mid-animation produces half-drawn bars and moving labels.
- `omitBackground: true` requires the page/body background to be transparent.
- `deviceScaleFactor: 2` gives a 2x PNG; for print, `page.pdf()` with `printBackground: true`
  and a viewport sized to the figure.
- For a static file with `fetch('data.json')`, `file://` blocks the request: inline the data, or
  serve it (`python -m http.server 8000`) and use `http://localhost:8000/...`.

## Mermaid.js in a page

Useful when the docs page should render diagrams live. Pin the version and keep the source in a
`<pre class="mermaid">` block so it remains text:

```html
<pre class="mermaid">
flowchart LR
  A[Client] --> B[API] --> C[(DB)]
</pre>
<script type="module">
  import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@12/dist/mermaid.esm.min.mjs';
  mermaid.initialize({ startOnLoad: true, theme: 'base',
    themeVariables: { fontFamily: "Inter, 'Noto Sans CJK SC', sans-serif" } });
</script>
```

For injected content, call `await mermaid.run({ nodes: [el] })` after insertion. Prefer
pre-rendering to SVG with `mmdc` for performance and stable screenshots; see `mermaid.md`.

## TypeScript notes

- One-off scripts: `npx tsx chart.ts` (no build step). Or `node --experimental-strip-types` on
  recent Node; keep the syntax simple.
- In a project, follow its `tsconfig` and bundler. Type the data and the chart option:
  `import type { EChartsOption } from 'echarts';`, `import type { ChartConfiguration } from 'chart.js';`,
  `import type { TopLevelSpec } from 'vega-lite';`.
- `as const` on literal config objects preserves narrow types without casting.
- Don't add a bundler for a single figure. A `.mjs` script plus pinned deps is easier to run and
  review.

## Gotchas

| Symptom | Cause / fix |
|---|---|
| Blank page / chart | script error before render; check the console (Playwright: `page.on('console')`) |
| CDN import fails offline | vendor the file locally or use an npm dependency + bundler |
| Screenshot is blurry | `deviceScaleFactor`/`--scale`; canvas `devicePixelRatio` |
| Half-drawn chart in screenshot | animation still running; set `animation:false` or wait for `finished` |
| `waitForFunction(__chartReady)` times out | `finished` fired before the listener (common with `animation:false`); attach before `setOption`, add a rAF fallback |
| Text clipped after export | web font loaded after layout; await `document.fonts.ready`, re-render |
| CJK shows boxes | font stack lacks an installed CJK font; add one and verify in the PNG |
| Canvas is 0 px tall | `responsive:true` with no sized parent; set explicit width/height |
| Transparent PNG is white | page body has a background; set it transparent and use `omitBackground` |
| `file://` data fetch blocked | inline data or serve over HTTP |
| SVG `<img>` looks wrong | external CSS/fonts don't apply to `<img>`; inline the SVG or embed styles |
| Chart mutates on hover in the screenshot | tooltip/pointer at 0,0; move the mouse away or disable `tooltip.show` |
| ECharts SSR renders empty | missing `width`/`height` in `init` options, or `ssr` not set |
| Vega-Lite PNG fails on install | native `canvas` build; use `vl2svg` then convert, or screenshot |

## Delivery checklist

- [ ] Source is one re-runnable file (HTML/MJS/TS) with pinned versions.
- [ ] Data is read from the repo or inlined with provenance — not copied from a slide.
- [ ] Output is SVG for docs/print, PNG at ≥ 2x for slides, HTML only when interactivity is the point.
- [ ] The rendered file was screenshotted and visually checked (overflow, overlap, fonts).
- [ ] Alt text / `<title>` exists; colors pass contrast and work in grayscale.
