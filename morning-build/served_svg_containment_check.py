#!/usr/bin/env python3
"""served_svg_containment_check.py — product-truth gate-containment check.

Port of the run739 gate-containment check from the src/geometry.ts anchors to
the SVG the morning product actually serves (frozen v9 template, :8124).

Why this exists: run739_geom_verify.py tests the TS geometry (820x900, consumed
only by the legacy src/renderer.ts) and flags 35/64 gates outside their own
center shape. The served product SVG (viewBox -14 0 848 1425, frozen v9
artwork) has all 64 gates inside their owner centers. Jimmy's run-944 ruling
(2026-11-13): checker-target defect, not a product defect and not an anchor
defect. Product truth is the served SVG — that is what this script checks.

Method:
  1. POST /api/chart (fixture birth data) -> served chart SVG
  2. Parse the 9 id="center-*" paths into polygons (path coordinate pairs in
     order; Q control points included as vertices — same approximation as
     run-944, so the test polygon is slightly larger than the true curve; the
     minimum-margin gates sit on straight segments where it is exact)
  3. Parse the 64 <g id="gate-N"><text x= y=> label positions
  4. Ray-cast point-in-polygon of every gate vs its CEN-04 owner center
  5. Per-gate minimum distance to the owner polygon edges (px)
  Exit 0 if and only if 0 gates are outside on BOTH fixtures.

Fixtures:
  michael  : 1989-12-10 17:07, Simi Valley CA   (run-944 reference chart)
  einstein : 1879-03-14 11:30, Ulm, Germany

Access: box-local direct to http://100.83.32.92:8124 (this box IS 100.83.32.92
on tailscale0; the :8124 server is local). When HTTPS_PROXY is set (remote-run
case), derive the tunnel proxy per the task by swapping port 3128 to 3130.

Read-only: fetches, parses, reports. No files written, no anchors touched.
"""
import json
import math
import os
import re
import sys
import urllib.request

BASE = "http://100.83.32.92:8124"

FIXTURES = {
    "michael":  {"name": "Michael",  "date": "1989-12-10", "time": "17:07", "place": "Simi Valley CA"},
    "einstein": {"name": "Einstein", "date": "1879-03-14", "time": "11:30", "place": "Ulm, Germany"},
}

# CEN-04 gate->center ownership (RUBRIC-visual-accuracy.md; identical table to
# run739_geom_verify.py). Keys are the served SVG center ids (center-<key>).
CEN04 = {
    "head":        [61, 63, 64],
    "ajna":        [4, 11, 17, 24, 43, 47],
    "throat":      [8, 12, 16, 20, 23, 31, 33, 35, 45, 56, 62],
    "g":           [1, 2, 7, 10, 13, 15, 25, 46],
    "ego":         [21, 26, 40, 51],
    "sacral":      [3, 5, 9, 14, 27, 29, 34, 42, 59],
    "spleen":      [18, 28, 32, 44, 48, 50, 57],
    "solarplexus": [6, 22, 30, 36, 37, 49, 55],
    "root":        [19, 38, 39, 41, 52, 53, 54, 58, 60],
}


def _tunnel_proxy():
    """Derive the tunnel proxy from $HTTPS_PROXY (3128 -> 3130) if present."""
    p = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if not p:
        return None
    return re.sub(r":3128$", ":3130", p)


def fetch_svg(fx):
    """POST /api/chart with the fixture's birth data; return the served SVG.

    The endpoint answers with a JSON envelope {chart, svg, meta, sensitivity};
    the product SVG is the 'svg' string.
    """
    payload = json.dumps(fx).encode()
    req = urllib.request.Request(
        BASE + "/api/chart", data=payload,
        headers={"Content-Type": "application/json"},
    )
    proxy = _tunnel_proxy()
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({"http": proxy} if proxy else {}))
    with opener.open(req, timeout=120) as r:
        body = json.loads(r.read().decode())
    svg = body["svg"]
    if "center-" not in svg or 'id="gate-1"' not in svg:
        raise SystemExit("ERROR: /api/chart svg field missing center/gate markup")
    return svg


def parse_centers(svg):
    """The 9 id="center-*" paths -> {center_id: [(x, y), ...]}.

    All coordinate pairs in path order are kept as polygon vertices, Q control
    points included (run-944 approximation).
    """
    centers = {}
    for m in re.finditer(r'<path id="center-([a-z]+)"[^>]*\bd="([^"]+)"', svg):
        d = m.group(2)
        pts = [(float(x), float(y)) for x, y in
               re.findall(r"(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)", d)]
        centers[m.group(1)] = pts
    return centers


def parse_gates(svg):
    """The 64 <g id="gate-N"> label positions -> {gate: (x, y)}.

    Every gate group carries a <text x= y=> (the canonical template anchor).
    Defined gates additionally carry a cosmetic ellipse badge painted at
    (x, y - V9_TEXT_BASELINE_DY=7.4) by server.py — the badge is painting,
    the text anchor is the geometry (see run-944 note: geometry is read from
    the template, the server never invents it).
    """
    gates = {}
    for m in re.finditer(
            r'<g id="gate-(\d+)">(.*?)</g>', svg, re.S):
        t = re.search(
            r'<text x="(-?[\d.]+)" y="(-?[\d.]+)"', m.group(2))
        if t:
            gates[int(m.group(1))] = (float(t.group(1)), float(t.group(2)))
    return gates


def point_in_poly(pt, poly):
    """Ray-cast point-in-polygon."""
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xint = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            if x < xint:
                inside = not inside
    return inside


def _dist_seg(p, a, b):
    px, py = p
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def dist_to_edge(p, poly):
    """Minimum distance from point to any edge of the polygon, in px."""
    return min(_dist_seg(p, poly[i], poly[(i + 1) % len(poly)])
               for i in range(len(poly)))


def check_fixture(label):
    """Run the containment check for one fixture. Return (outside, margins, svg_len)."""
    svg = fetch_svg(FIXTURES[label])
    centers = parse_centers(svg)
    gates = parse_gates(svg)
    if len(centers) != 9:
        raise SystemExit("ERROR: expected 9 center paths, parsed %d (%s)"
                         % (len(centers), sorted(centers)))
    if len(gates) != 64:
        raise SystemExit("ERROR: expected 64 gate labels, parsed %d (%s)"
                         % (len(gates), sorted(gates)))
    owner = {}
    for c, gs in CEN04.items():
        if c not in centers:
            raise SystemExit("ERROR: CEN-04 center id '%s' missing from served SVG" % c)
        for g in gs:
            owner[g] = c
    if sorted(owner) != sorted(gates):
        raise SystemExit("ERROR: CEN-04 ownership does not cover exactly the 64 gates")

    outside = []
    margins = {}
    for g in sorted(gates):
        poly = centers[owner[g]]
        margins[g] = dist_to_edge(gates[g], poly)
        if not point_in_poly(gates[g], poly):
            outside.append(g)

    print("=== fixture: %s ===" % label)
    print("served SVG bytes: %d" % len(svg.encode()))
    vb = re.search(r'viewBox="([^"]+)"', svg)
    print("viewBox: %s" % (vb.group(1) if vb else "n/a"))
    print("gates outside owner center: %d / 64  %s"
          % (len(outside), outside if outside else "(none)"))
    if margins:
        gmin = min(margins, key=margins.get)
        print("minimum distance-to-edge: %.1f px (gate %d)"
              % (margins[gmin], gmin))
        worst = sorted(margins.items(), key=lambda kv: kv[1])[:8]
        print("tightest margins: " +
              ", ".join("%d=%.1f" % (g, m) for g, m in worst))
    print("per-gate margins (px):")
    for g in sorted(margins):
        print("  gate %2d  %-13s  %.1f" % (g, owner[g], margins[g]))
    return outside, margins, len(svg.encode())


def main():
    failures = []
    for label in ("michael", "einstein"):
        try:
            outside, _, _ = check_fixture(label)
        except SystemExit as e:
            print(e)
            failures.append(label)
            continue
        if outside:
            failures.append(label)
        else:
            print("fixture %s: 0 outside -> PASS\n" % label)
    if failures:
        print("RESULT: FAIL (%s)" % ", ".join(failures))
        sys.exit(1)
    print("RESULT: PASS (0 gates outside on both fixtures)")
    sys.exit(0)


if __name__ == "__main__":
    main()
