# Render a chart with the Python canonical renderer

`renderer/render_bodygraph.py` is the canonical pure-function SVG renderer for this repo (decision recorded in the module header, task t_97e70f92). It consumes real `ChartData` shapes (including object-shaped activations, which the TS library renderer mishandles), carries the full 36/36 channel pair set, and uses the CEN-07 palette. Running it with no arguments renders a built-in demo vector and writes `renderer/demo-vector1.svg`.

## Sub-features

- `bg-noargs-demo` — running with no arguments renders the built-in demo vector to `renderer/demo-vector1.svg` (exit 0).
- `bg-defined-centers` — defined centers appear as filled shapes in the CEN-07 palette (one per defined center).
- `bg-gate-pills` — all 64 gate pills render (inactive + personality + design + both-sides split).
- `bg-channel-lines` — defined channels render as paths between their two gate endpoints.
- `bg-pure-function` — `render_bodygraph()` is importable as a pure function (stdlib-only, no I/O on import).

## How to get to it (user POV)

- Run from the repo root: `python3 renderer/render_bodygraph.py` — no arguments, writes `renderer/demo-vector1.svg`.
- Import the module: `from renderer.render_bodygraph import render_bodygraph` (or `import sys; sys.path.insert(0, 'renderer'); import render_bodygraph`) and call the pure function with a `ChartData` dict.

## Driving it with python

Preconditions:

- Python 3 available on the box (no pip install required — stdlib only).
- Work from the repo root `/home/ubuntu/work/hd-bodygraph`.

- **No-args demo render.** Run `python3 renderer/render_bodygraph.py`. Exit 0; stdout includes `OK  wrote /home/ubuntu/work/hd-bodygraph/renderer/demo-vector1.svg (45301 chars)` plus a summary line with center count, defined centers list, channel count, and gate-pill breakdown.
- **Verify the SVG on disk.** Run `sha256sum renderer/demo-vector1.svg` and confirm the file is non-empty. The SVG is standalone and self-contained (xmlns, viewBox present).
- **Determinism.** Re-run the no-args command and compare the sha256 of `renderer/demo-vector1.svg`. The hashes are identical.
- **Import the pure function.** Run `python3 -c "import sys; sys.path.insert(0,'renderer'); from render_bodygraph import render_bodygraph; print(type(render_bodygraph))"`. Prints `<class 'function'>`; no side effects on import.

## Gotchas

- This is **not** the same renderer as `renderToSVG` (viewBox `0 0 820 900`) or `render-cli.mjs` → `render-pro.mjs` (viewBox `0 0 820 960`). The Python renderer uses its own geometry and viewBox — never diff its SVG against the TS or CLI surfaces.
- The module header contains the full canonical-renderer decision record (why neither TS library nor render-pro.mjs is canonical, and why this Python module is). Do not "fix" the decision without re-running the render-off.
- The demo vector is built in — a changed demo vector (e.g., a new test fixture) will change the output SVG. Record the sha256 before and after any change to the demo data.
- The CEN-08 palette is locked in writing in the module header. A "both-sides" gate renders as black/red split, never a third color. If a re-render shows a third fill color on a both-side gate, the palette lock was violated.
- `bridge.py` calls into this module's render path (via the Node renderer, not directly via this Python function) — see the bridge feature file for that path.
