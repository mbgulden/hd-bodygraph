"""Run 739 research: renderer geometry re-check.
Parse box src/geometry.ts + engine matrix_mapper.py; verify against
RUBRIC-visual-accuracy.md CEN-02/03/04, CHN-01/02, CHN-05.
Reports: shape/type/coord equality, 64-gate set, gate->center ownership
(engine GATE_CENTER vs rubric CEN-04 table), point-in-shape + nearest-center
for every gate, 36 channel pairs + endpoint equality (CHN-02).
"""
import re, sys, math
sys.path.insert(0, "/home/ubuntu/work/OpenHumanDesignMCP/hd-mcp-server/src")
from matrix_mapper import GATE_CENTER, CHANNELS

src = open("/home/ubuntu/work/hd-bodygraph/src/geometry.ts").read()

# --- parse CENTER_SHAPES ---
shapes = {}
for m in re.finditer(r"\{ name: '(\w+)',\s+type: '([\w-]+)',\s+cx:\s*(\d+), cy:\s*(\d+), w:\s*(\d+), h:\s*(\d+) \}", src):
    name, typ, cx, cy, w, h = m.groups()
    shapes[name] = dict(type=typ, cx=int(cx), cy=int(cy), w=int(w), h=int(h))
print("centers parsed:", len(shapes))

rubric_shapes = {
    'Head': ('triangle-up', 410, 85), 'Ajna': ('triangle-down', 410, 187),
    'Throat': ('rectangle', 410, 304), 'G': ('diamond', 410, 437),
    'Ego': ('triangle-up', 525, 374), 'Sacral': ('rectangle', 410, 596),
    'SolarPlexus': ('triangle-left', 620, 520), 'Spleen': ('triangle-right', 200, 520),
    'Root': ('rectangle', 410, 720),
}
bad = []
for name, (typ, cx, cy) in rubric_shapes.items():
    s = shapes.get(name)
    if not s: bad.append((name, "MISSING")); continue
    if (s['type'], s['cx'], s['cy']) != (typ, cx, cy):
        bad.append((name, (s['type'], s['cx'], s['cy']), "want", (typ, cx, cy)))
print("CEN-02/03 shape+coord mismatches:", bad if bad else "NONE (9/9)")

# --- parse GATE_POSITIONS ---
gates = {}
for m in re.finditer(r"\{ gate:\s*(\d+), x:\s*(\d+), y:\s*(\d+) \}", src):
    g, x, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    gates[g] = (x, y)
print("gates parsed:", len(gates), "set == 1..64:", set(gates) == set(range(1, 65)))

# --- rubric CEN-04 table vs engine GATE_CENTER ---
rubric_cen04 = {
    'Head': [61, 63, 64], 'Ajna': [4, 11, 17, 24, 43, 47],
    'Throat': [8, 12, 16, 20, 23, 31, 33, 35, 45, 56, 62],
    'G': [1, 2, 7, 10, 13, 15, 25, 46], 'Ego': [21, 26, 40, 51],
    'Sacral': [3, 5, 9, 14, 27, 29, 34, 42, 59],
    'Spleen': [18, 28, 32, 44, 48, 50, 57],
    'SolarPlexus': [6, 22, 30, 36, 37, 49, 55],
    'Root': [19, 38, 39, 41, 52, 53, 54, 58, 60],
}
eng = {}
for g, c in GATE_CENTER.items():
    eng.setdefault(c, []).append(g)
# normalize engine center names to rubric names
norm = {'Heart/Ego': 'Ego', 'Solar Plexus': 'SolarPlexus'}
eng2 = {}
for c, gs in eng.items():
    eng2[norm.get(c, c)] = sorted(gs)
mism = []
for center, gs in rubric_cen04.items():
    if sorted(gs) != eng2.get(center):
        mism.append((center, sorted(gs), eng2.get(center)))
print("CEN-04 rubric table vs engine GATE_CENTER mismatches:", mism if mism else "NONE (64/64)")
print("engine GATE_CENTER raw keys:", sorted(eng.keys()))

# --- point-in-shape + nearest-center per gate ---
def inside(name, x, y):
    s = shapes[name]; cx, cy, w, h = s['cx'], s['cy'], s['w'], s['h']
    t = s['type']
    if t == 'rectangle':
        return abs(x - cx) <= w / 2 and abs(y - cy) <= h / 2
    if t == 'diamond':
        return abs(x - cx) / (w / 2) + abs(y - cy) / (h / 2) <= 1.0
    if t == 'triangle-up':
        # apex (cx, cy-0.6h), base y=cy+0.4h, half-width grows linearly
        if y < cy - 0.6 * h or y > cy + 0.4 * h: return False
        frac = (y - (cy - 0.6 * h)) / h
        return abs(x - cx) <= frac * w / 2
    if t == 'triangle-down':
        # mirror of triangle-up: apex (cx, cy+0.6h), flat top y=cy-0.4h,
        # half-width shrinks linearly from top to tip
        if y < cy - 0.4 * h or y > cy + 0.6 * h: return False
        frac = ((cy + 0.6 * h) - y) / h
        return abs(x - cx) <= frac * w / 2
    if t == 'triangle-right':  # flat left edge x=cx-0.4w, tip x=cx+0.6w
        if x < cx - 0.4 * w or x > cx + 0.6 * w: return False
        frac = (x - (cx - 0.4 * w)) / w
        return abs(y - cy) <= frac * h / 2
    if t == 'triangle-left':  # tip x=cx-0.6w, flat right edge x=cx+0.4w
        if x < cx - 0.6 * w or x > cx + 0.4 * w: return False
        frac = ((cx + 0.4 * w) - x) / w
        return abs(y - cy) <= frac * h / 2
    return False

def dist_to_center(name, x, y):
    s = shapes[name]
    return math.hypot(x - s['cx'], y - s['cy'])

gate_owner = {}
for center, gs in rubric_cen04.items():
    for g in gs: gate_owner[g] = center

# --- containment: TS-geometry self-consistency only (ANNOTATED, t_d5aa01b3) ---
# The outside_own / nearest_other block below tests the TS geometry in
# src/geometry.ts (820x900) against its OWN CENTER_SHAPES. That is a
# self-consistency check on a dev-mode layout whose only consumer is
# src/renderer.ts — it is NOT product truth. The live morning product renders
# the frozen v9 template (bodygraph-template-v9.svg, 848x1425), and the
# containment check that bears on the shipped chart is
# morning-build/served_svg_containment_check.py (runs against the served
# /api/chart SVG). Jimmy run-944 ruling: the 35-count here is a
# checker-target defect (interface gates placed at center edges by design in
# the TS layout), not a product defect and not an anchor defect. Do not move
# any gate anchor to make this section pass. Math below untouched.
outside_own = []
nearest_other = []
for g in sorted(gates):
    x, y = gates[g]
    own = gate_owner[g]
    if not inside(own, x, y):
        outside_own.append(g)
    near = min(shapes, key=lambda n: dist_to_center(n, x, y))
    if near != own:
        nearest_other.append((g, own, near, round(dist_to_center(own, x, y), 1), round(dist_to_center(near, x, y), 1)))
print("gates NOT inside their own center shape:", outside_own, "count", len(outside_own))
print("gates whose NEAREST center != owner:", nearest_other)

# --- parse CHANNEL_PATHS ---
paths = []
for m in re.finditer(r"\{ gates: \[\s*(\d+),\s*(\d+)\], path: '([^']+)' \}", src):
    a, b, p = int(m.group(1)), int(m.group(2)), m.group(3)
    paths.append((a, b, p))
print("channels parsed:", len(paths))
rubric_chn = [(1,8),(2,14),(3,60),(4,63),(5,15),(6,59),(7,31),(9,52),(10,20),(10,34),
    (10,57),(11,56),(12,22),(13,33),(16,48),(17,62),(18,58),(19,49),(20,34),(20,57),
    (21,45),(23,43),(24,61),(25,51),(26,44),(27,50),(28,38),(29,46),(30,41),(32,54),
    (34,57),(35,36),(37,40),(39,55),(42,53),(47,64)]
got = {tuple(sorted((a, b))) for a, b, _ in paths}
print("CHN-01 pair-set mismatches:", (set(rubric_chn) ^ got) if set(rubric_chn) != got else "NONE (36/36)")

# CHN-02: path endpoints == gate positions
def endpoints(p):
    nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", p)]
    return (nums[0], nums[1]), (nums[-2], nums[-1])
ep_bad = []
for a, b, p in paths:
    (sx, sy), (ex, ey) = endpoints(p)
    ga, gb = gates[a], gates[b]
    ok = ((sx, sy) == ga and (ex, ey) == gb) or ((sx, sy) == gb and (ex, ey) == ga)
    if not ok:
        ep_bad.append((a, b, (sx, sy), ga, (ex, ey), gb))
print("CHN-02 endpoint mismatches:", ep_bad if ep_bad else "NONE (36/36)")

# channel center-pairs vs rubric (derive from CEN-04 ownership)
chn_center_bad = []
rubric_centers = {(1,8):('G','Throat'),(2,14):('G','Sacral'),(3,60):('Sacral','Root'),(4,63):('Ajna','Head'),
    (5,15):('Sacral','G'),(6,59):('SolarPlexus','Sacral'),(7,31):('G','Throat'),(9,52):('Sacral','Root'),
    (10,20):('G','Throat'),(10,34):('G','Sacral'),(10,57):('G','Spleen'),(11,56):('Ajna','Throat'),
    (12,22):('Throat','SolarPlexus'),(13,33):('G','Throat'),(16,48):('Throat','Spleen'),
    (17,62):('Ajna','Throat'),(18,58):('Spleen','Root'),(19,49):('Root','SolarPlexus'),
    (20,34):('Throat','Sacral'),(20,57):('Throat','Spleen'),(21,45):('Ego','Throat'),
    (23,43):('Throat','Ajna'),(24,61):('Ajna','Head'),(25,51):('G','Ego'),(26,44):('Ego','Spleen'),
    (27,50):('Sacral','Spleen'),(28,38):('Spleen','Root'),(29,46):('Sacral','G'),
    (30,41):('SolarPlexus','Root'),(32,54):('Spleen','Root'),(34,57):('Sacral','Spleen'),
    (35,36):('Throat','SolarPlexus'),(37,40):('SolarPlexus','Ego'),(39,55):('Root','SolarPlexus'),
    (42,53):('Sacral','Root'),(47,64):('Ajna','Head')}
for a, b, _ in paths:
    key = tuple(sorted((a, b)))
    want = set(rubric_centers[key])
    gotc = {gate_owner[a], gate_owner[b]}
    if want != gotc:
        chn_center_bad.append((key, want, gotc))
print("CHN-01 center-pair mismatches:", chn_center_bad if chn_center_bad else "NONE (36/36)")

m = re.search(r"SPINE_Y = \{ top: (\d+), bottom: (\d+) \}", src)
print("SPINE_Y:", m.groups() if m else "NOT FOUND", "(rubric: top 119 bottom 688)")
print("VIEWBOX:", re.search(r"VIEWBOX = \{ width: (\d+), height: (\d+) \}", src).groups())
