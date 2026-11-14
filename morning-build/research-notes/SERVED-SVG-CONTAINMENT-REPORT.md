# SERVED-SVG-CONTAINMENT-REPORT.md

Status: COMPLETE (task t_d5aa01b3, run 2203, ned; final state 2026-11-14 ~06:50Z UTC, well inside the 80% report deadline)
Date: 2026-11-14
Companion deliverables: `morning-build/served_svg_containment_check.py` (the check itself),
annotated `morning-build/run739_geom_verify.py` (TS self-consistency only, math untouched).

## Question

Does the run-739 "containment" claim hold in product truth — the SVG the morning
server actually serves at :8124 — or did it run only against the frozen dev-mode
text of `src/geometry.ts`?

Answer: the run-739 containment section runs entirely against the TS geometry
(820x900, consumed only by `src/renderer.ts`), which is why it flags 35/64 gates
outside their own center shape. The served product SVG passes 64/64 with 0 gates
outside. Jimmy's run-944 ruling: checker-target defect, not a product defect, not
an anchor defect. This task builds the served-SVG check that the ruling says the
containment test "belongs on".

## Method

1. **Fetch the served chart SVG.** `POST /api/chart` on `http://100.83.32.92:8124`
   with each fixture's birth data. The endpoint answers with a JSON envelope
   `{chart, svg, meta, sensitivity}`; the product SVG is the `svg` string
   (51,185 B for Michael, 51,605 B for Einstein; both carry
   `viewBox="-14 0 848 1425"`).
   - Access note: this box IS 100.83.32.92 (tailscale0) and the :8124 server is
     local (python3 `server.py`, cwd `morning/`), so the check connects directly.
     The script still derives the tunnel proxy from `$HTTPS_PROXY` by swapping
     port 3128 to 3130 when the variable is set (the remote-run case named by the
     task); it is unset in this shell, so direct access is what ran.
2. **Parse the 9 `id="center-*"` paths** into polygons. All coordinate pairs in
   path order are kept as vertices, Q control points included (same
   approximation as the run-944 check). That makes the test polygon slightly
   larger than the true curved path; the minimum-margin gates (49 at 5.8 px, 26
   at 6.0, 61/63/64 at 6.4, 6 at 6.7) all sit on straight segments where the
   approximation is exact, so the 0-outside result is robust to it.
3. **Parse the 64 gate positions.** Every `<g id="gate-N">` carries a
   `<text x= y=>` — that text anchor is the canonical position (identical between
   the raw frozen template `morning/bodygraph-template-v9.svg` and the served
   SVG; verified on gates 2/6/30/38). Defined gates additionally carry a
   cosmetic ellipse badge painted at (x, y − 7.4) by server.py
   (`V9_TEXT_BASELINE_DY = 7.4`, L321-324) — a painting detail, not geometry;
   the check uses the text anchor in both cases.
4. **Ray-cast point-in-polygon** of every gate against its CEN-04 owner center,
   using the same ownership table the run-739 verifier carries (RUBRIC-visual-
   accuracy.md CEN-04).
5. **Per-gate minimum distance-to-edge** in px (point-to-segment, over all edges
   of the owner polygon).
6. Exit 0 if and only if 0 gates are outside on BOTH fixtures.

Fixtures: michael = 1989-12-10 17:07, Simi Valley CA (the run-944 reference
chart); einstein = 1879-03-14 11:30, Ulm, Germany.

## Result

- **michael: 0 / 64 gates outside their owner center. PASS.**
  Minimum distance-to-edge 5.8 px (gate 49); tightest: 49=5.8, 26=6.0,
  61=6.4, 63=6.4, 64=6.4, 6=6.7, 32=8.9, 28=9.3.
- **einstein: 0 / 64 gates outside their owner center. PASS.**
  Identical margin profile (template geometry is birth-data-independent, as
  expected — only coloring/badges change between charts).
- Exit code 0. `RESULT: PASS (0 gates outside on both fixtures)`.

This reproduces Jimmy's run-944 numbers on the Michael chart exactly (0 outside,
5.8 px minimum at gate 49, 51,185 B served).

## Margins table (px, both fixtures identical)

| gate | owner       | margin | gate | owner        | margin |
|-----:|-------------|-------:|-----:|--------------|-------:|
| 1 | g | 26.4 | 33 | throat | 22.3 |
| 2 | g | 20.0 | 34 | sacral | 23.5 |
| 3 | sacral | 17.5 | 35 | throat | 29.3 |
| 4 | ajna | 28.5 | 36 | solarplexus | 19.5 |
| 5 | sacral | 32.3 | 37 | solarplexus | 28.4 |
| 6 | solarplexus | 6.7 | 38 | root | 18.7 |
| 7 | g | 18.7 | 39 | root | 19.3 |
| 8 | throat | 22.3 | 40 | ego | 12.3 |
| 9 | sacral | 17.5 | 41 | root | 19.3 |
| 10 | g | 18.2 | 42 | sacral | 17.5 |
| 11 | ajna | 14.7 | 43 | ajna | 14.8 |
| 12 | throat | 29.3 | 44 | spleen | 26.5 |
| 13 | g | 21.4 | 45 | throat | 29.3 |
| 14 | sacral | 32.3 | 46 | g | 13.2 |
| 15 | g | 10.5 | 47 | ajna | 28.5 |
| 16 | throat | 29.7 | 48 | spleen | 18.6 |
| 17 | ajna | 16.4 | 49 | solarplexus | 5.8 |
| 18 | spleen | 10.7 | 50 | spleen | 14.6 |
| 19 | root | 19.3 | 51 | ego | 21.1 |
| 20 | throat | 29.7 | 52 | root | 37.6 |
| 21 | ego | 20.9 | 53 | root | 37.6 |
| 22 | solarplexus | 27.2 | 54 | root | 18.7 |
| 23 | throat | 37.4 | 55 | solarplexus | 10.3 |
| 24 | ajna | 28.5 | 56 | throat | 37.4 |
| 25 | g | 18.9 | 57 | spleen | 26.6 |
| 26 | ego | 6.0 | 58 | root | 18.7 |
| 27 | sacral | 23.5 | 59 | sacral | 23.5 |
| 28 | spleen | 9.3 | 60 | root | 37.6 |
| 29 | sacral | 32.3 | 61 | head | 6.4 |
| 30 | solarplexus | 15.6 | 62 | throat | 37.4 |
| 31 | throat | 22.3 | 63 | head | 6.4 |
| 32 | spleen | 8.9 | 64 | head | 6.4 |

## The ruling, in my own words

Run 944, ruled by Jimmy first-hand (2026-11-13 ~06:07-06:20 UTC): the 35/64
containment failure in `run739_geom_verify.py` is a **checker-target defect**.
The verifier tests the TS geometry file against its own center shapes — a
dev-mode 820x900 layout whose only consumer is the legacy `src/renderer.ts` —
and that layout places interface gates at center edges by design (Head 61/63/64
3 px below the Head base; Ajna top row 2 px above its flat top; Spleen/
SolarPlexus columns along flat edges; gate pills are 22x14 rects centered on
the anchor, so edge-placed pills straddle the boundary by construction). The
shipped product renders the frozen v9 template (848x1425), where every gate
sits inside its owner center with at least 5.8 px of margin. Therefore: no gate
anchor moves anywhere (not geometry.ts, not renderer.ts, not the v9 template,
not server.py); the containment check that counts for the product is the served-
SVG check this task builds, and it passes 64/64.

## The 2026-11-12 "re-confirmed" annotation (5/29/46/53/62) — provenance

The task body references a 2026-11-12 note calling the "5/29/46/53/62" set
"re-confirmed". First-hand search, this pass: the tuple (in any of the forms
"5/29/46/53/62", "5, 29, 46, 53, 62", "46, 53, 62") appears **nowhere on the
box** — not in `hd-bodygraph/` (full tree + full git history via `git log
--all -S`), not in the OKF checkout, not in the muse journal (daily 2026-11-12
recap + journal MCP search), not in the kanban DB (tasks, comments, events),
not in this or the orchestrator profile's session history. The only 2026-11-12
dated record where 53 and 62 appear adjacent is
`research-notes/2026-11-12-mandala-wheel-sequence.md` (line 41: `... 39, 53, 62,
56 ...` inside the published 64-gate wheel order, verified against Dendora) —
that is wheel-order research, a different topic, and the tuple is not a
contiguous segment of that sequence. Conclusion: the referenced annotation
could not be located; it is carried by the task body itself, not by a note in
the repo. It does not affect this task's result: the containment numbers
above are first-hand from the live served SVG this pass, and they reproduce
the run-944 first-hand evidence exactly.

## AC evidence

- AC1: `python3 morning-build/served_svg_containment_check.py` — Michael
  fixture: "gates outside owner center: 0 / 64 (none)", "minimum
  distance-to-edge: 5.8 px (gate 49)". Exit 0.
- AC2: same run, Einstein fixture: 0 / 64 outside, exit 0 (not Michael-specific).
- AC3: `run739_geom_verify.py` containment section carries the annotation
  (grep-verified: "TS-geometry self-consistency only", "NOT product truth",
  "served_svg_containment_check.py" all present, one each); re-run output is
  byte-identical to the pre-annotation baseline (35 outside, CEN-02/03 NONE
  9/9, CEN-04 NONE 64/64, CHN-01/02 NONE 36/36, CHN-01 center-pair NONE 36/36).
- AC4: this report.
- AC5: regression via the corrected box copy (Jimmy comment 3996: run
  `morning/run134_check.py`, not the local-mirror name `run739_check.py`):
  tail of the run,
  ```
  PASS (e) banned words 0 — hits=[]
  PASS (e) forbidden number 0
  PASS (f) token #F6F1E7
  PASS (f) token #738675
  PASS (f) token #2F3631
  PASS (f) token Playfair
  PASS (f) token Outfit
  PASS (f) funnel $19/$59/$29
  PASS (f) Sovereign Container present
  PASS (f) Austin example place
  PASS (f) no switcher control — count=1
  PASS S2 /api/mandala 200 — status=200 svg=67402
  PASS S2 /api/transit 200 — status=200 svg=57267
  PASS (d) check_v9_render.py — exit=0 tail='ALL CHECKS PASSED'
  OVERALL: PASS
  ```

## Constraint compliance

- No changes to geometry.ts, renderer.ts, the v9 template, server.py,
  page.html, or app.js. No gate anchor moved anywhere. No product deploy, no
  service restart. (Branch working tree also carries pre-existing uncommitted
  edits to `bridge.py` / `render-cli.mjs` from other lanes; left untouched.)
- Banned-words check on this report + the checker script: 0 hits
  (real/real/real/honest/666).
- The checker reads the SERVED SVG center paths, not geometry.ts values.
