"""Export real road shapes for every segment in site/network.json.

Input : HOT OSM Nepal roads GeoPackage (path as first argument, default roads.gpkg)
Output: site/geo/segments.geojson  (one LineString per segment id "a-b", plus one Point per place)
        osm-pipeline/shapes_report.txt
        osm-pipeline/profiles.json     (elevation every ~100 m along each built road; grades.py turns it into site/geo/grades.json)
Standard library only (sqlite3, struct, heapq), so it runs anywhere Python 3 runs.
"""
import sqlite3, struct, math, heapq, json, sys, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from coords import P  # hand-checked lon/lat for place ids
from elevation import elevations

GPKG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'roads.gpkg')
NET = json.load(open(os.path.join(ROOT, 'site', 'network.json'), encoding='utf-8'))
OUT = os.path.join(ROOT, 'site', 'geo', 'segments.geojson')
CLS = {'motorway': 1.0, 'trunk': 1.0, 'trunk_link': 1.0, 'primary': 1.0, 'primary_link': 1.0,
       'secondary': 1.1, 'secondary_link': 1.1, 'tertiary': 1.3, 'tertiary_link': 1.3,
       'road': 1.6, 'unclassified': 1.6, 'track': 2.2, 'construction': 1.2, 'proposed': 1.5}
PLANNED_ONLY = {'construction', 'proposed'}  # usable only when tracing an under-construction / planned segment
t0 = time.time()
log = lambda *a: print(round(time.time() - t0, 1), *a, flush=True)


def parse(b):
    flags = b[3]; env = (flags >> 1) & 7; off = 8 + {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[env]
    w = b[off:]; bo = '<' if w[0] == 1 else '>'; typ = struct.unpack(bo + 'I', w[1:5])[0]
    dims = 3 if (1000 < typ < 2000) or typ & 0x80000000 else 2
    base = typ % 1000 if typ < 0x80000000 else typ & 0xFFFF

    def ls(p, bo):
        n = struct.unpack(bo + 'I', w[p:p + 4])[0]; p += 4; pts = []
        for _ in range(n):
            x, y = struct.unpack(bo + 'dd', w[p:p + 16]); pts.append((x, y)); p += 8 * dims
        return pts, p
    if base == 2: return [ls(5, bo)[0]]
    if base == 5:
        n = struct.unpack(bo + 'I', w[5:9])[0]; p = 9; out = []
        for _ in range(n):
            bo2 = '<' if w[p] == 1 else '>'; p += 5; pts, p = ls(p, bo2); out.append(pts)
        return out
    return []


def hav(a, b):
    R = 6371.0; la1, lo1 = math.radians(a[1]), math.radians(a[0]); la2, lo2 = math.radians(b[1]), math.radians(b[0])
    return 2 * R * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))


# ---- read roads (detect table and geometry column)
c = sqlite3.connect(GPKG)
tables = [r[0] for r in c.execute("select table_name from gpkg_contents where data_type='features'")]
table = 'roads' if 'roads' in tables else tables[0]
gcol = c.execute("select column_name from gpkg_geometry_columns where table_name=?", (table,)).fetchone()[0]
cols = [r[1] for r in c.execute(f'pragma table_info("{table}")')]
log('table', table, 'geom', gcol, 'cols', cols[:20])
q = f'select "{gcol}", highway from "{table}" where highway in (%s)' % ','.join("'%s'" % k for k in CLS)
ways = []
for g, hw in c.execute(q):
    if not g: continue
    for pts in parse(g):
        if len(pts) > 1: ways.append(([(round(x, 6), round(y, 6)) for x, y in pts], hw))
log('ways', len(ways), 'construction/proposed:', sum(1 for _, h in ways if h in PLANNED_ONLY))

# ---- graph: nodes are shared or end points; each edge keeps its point list
cnt = {}
for pts, _ in ways:
    for i, p in enumerate(pts): cnt[p] = cnt.get(p, 0) + (2 if i in (0, len(pts) - 1) else 1)
SEG = []; adj = {}
for pts, hw in ways:
    w = CLS[hw]; seg = 0.0; start = 0
    for i in range(1, len(pts)):
        seg += hav(pts[i - 1], pts[i])
        if cnt[pts[i]] > 1 or i == len(pts) - 1:
            k = len(SEG); SEG.append((seg, w, pts[start:i + 1], hw in PLANNED_ONLY))
            adj.setdefault(pts[start], []).append((pts[i], k)); adj.setdefault(pts[i], []).append((pts[start], k))
            start = i; seg = 0.0
del ways, cnt
log('graph nodes', len(adj), 'edges', len(SEG))

# ---- largest connected component
comp = {}; sizes = {}; cid = 0
for s in adj:
    if s in comp: continue
    cid += 1; st = [s]; comp[s] = cid; n = 0
    while st:
        u = st.pop(); n += 1
        for v, _ in adj[u]:
            if v not in comp: comp[v] = cid; st.append(v)
    sizes[cid] = n
BIG = max(sizes, key=sizes.get)

# ---- snap each place to the nearest main road node (as in snap.py)
N, INFO, E = NET['N'], NET['INFO'], NET['E']
pos = {k: P.get(k) or (INFO[k]['lon'], INFO[k]['lat']) for k in N}
grid = {}
for p, es in adj.items():
    if comp[p] != BIG: continue
    if all(SEG[k][3] for _, k in es): continue
    best = min(SEG[k][1] for _, k in es if not SEG[k][3])
    grid.setdefault((int(p[0] * 20), int(p[1] * 20)), []).append((p, best))
snap = {}
for k, pt in pos.items():
    gx, gy = int(pt[0] * 20), int(pt[1] * 20); cand = []
    for dx in (-2, -1, 0, 1, 2):
        for dy in (-2, -1, 0, 1, 2): cand += grid.get((gx + dx, gy + dy), [])
    main = [(hav(pt, p), p) for p, w in cand if w <= 1.3]; anyc = [(hav(pt, p), p) for p, w in cand]
    m = min(main) if main else (99, None); a = min(anyc) if anyc else (99, None)
    best = m if m[0] <= 4 or m[0] <= a[0] + 1 else a
    snap[k] = best[1] if best[0] < 20 else None
log('snapped', sum(1 for v in snap.values() if v), 'of', len(snap))


minor = {}   # segment id -> km on tertiary or smaller roads
STRICT = {'tan-rmd', 'kha-crk'}   # keep to the highway: a tertiary short cut would otherwise win


def route(a, b, limit, planned=False):
    """Cheapest path. Built roads use normal weights. For a planned segment, roads under
    construction / proposed are preferred and existing roads cost 3x, so the path follows
    the new alignment where OSM has it."""
    s, t = snap.get(a), snap.get(b)
    if not s or not t: return None
    dist = {s: 0}; prev = {}; pq = [(0, s)]; seen = set()
    while pq:
        d, u = heapq.heappop(pq)
        if u in seen: continue
        seen.add(u)
        if u == t: break
        if d > limit: return None
        for v, k in adj[u]:
            con = SEG[k][3]
            if con and not planned: continue
            w = SEG[k][1] * (3 if a + '-' + b in STRICT and SEG[k][1] > 1.2 else 1)
            nd = d + SEG[k][0] * (1.0 if con else (3.0 if planned else w))
            if nd < dist.get(v, 1e18): dist[v] = nd; prev[v] = (u, k); heapq.heappush(pq, (nd, v))
    if t not in prev: return None
    line = [t]; L = 0.0; C = 0.0; x = t; minor[a + '-' + b] = 0
    while x != s:
        u, k = prev[x]; pts = SEG[k][2]; minor[a + '-' + b] += SEG[k][0] if SEG[k][1] > 1.2 else 0; L += SEG[k][0]; C += SEG[k][0] if SEG[k][3] else 0
        seq = pts if pts[-1] == x else pts[::-1]   # seq runs u -> x
        line.extend(reversed(seq[:-1])); x = u
    line.reverse()
    return line, L, C


def simplify(pts, tol=0.0003):
    if len(pts) < 3: return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True; st = [(0, len(pts) - 1)]
    while st:
        i, j = st.pop(); (x1, y1), (x2, y2) = pts[i], pts[j]; dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy) or 1e-12
        far, idx = 0, None
        for k in range(i + 1, j):
            d = abs(dy * pts[k][0] - dx * pts[k][1] + x2 * y1 - y2 * x1) / L
            if d > far: far, idx = d, k
        if idx is not None and far > tol: keep[idx] = True; st += [(i, idx), (idx, j)]
    return [p for p, k in zip(pts, keep) if k]


rnd = lambda pts: [[round(x, 5), round(y, 5)] for x, y in pts]
CELL = 0.002  # ~200 m grid used to compare shapes
cells = lambda pts: {(int(x / CELL), int(y / CELL)) for x, y in pts}


def densify(pts, step=0.001):
    out = [pts[0]]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / step))
        out += [(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n) for i in range(1, n + 1)]
    return out


def deviation(pts, a, b):
    """largest distance of the path from the straight a-b line, as a share of the a-b length"""
    (x1, y1), (x2, y2) = a, b; L = math.hypot(x2 - x1, y2 - y1) or 1e-9
    return max(abs((y2 - y1) * x - (x2 - x1) * y + x2 * y1 - y2 * x1) / L for x, y in pts) / L


APPROX = {k: v for k, v in json.load(open(os.path.join(HERE, 'approx_alignments.json'), encoding='utf-8')).items() if not k.startswith('_')}
feats = []; profiles = {}; rep = []; audit = []; measure = []; n_osm = 0; built = {}  # built: id -> (line, cells)
order = sorted([e for e in E if 'o' not in (e.get('fl') or '')], key=lambda e: any(f in (e.get('fl') or '') for f in 'gux'))
for e in order:   # built roads first, so planned ones can be checked against them
    a, b, fl = e['a'], e['b'], e.get('fl') or ''
    sid = a + '-' + b; nm = f"{N[a][0]}–{N[b][0]} ({e['line']})"
    props = {'id': sid, 'line': e['line'], 'cls': e['cls'], 'fl': fl, 'km': e['km']}
    planned = any(f in fl for f in 'gux')
    r = route(a, b, max(e['km'] * 4, 80), planned)
    ratio = r[1] / max(e['km'], 1) if r else 0
    gap_only = planned and not any(f in fl for f in 'ux')   # road built except a bridge
    if r and e.get('src') != 'osm': measure.append(f"{sid}\t{r[1]:.0f}\t{e['km']}\t{e.get('src')}\t{nm}")
    why = None
    if not r: why = 'no OSM route'
    elif not 0.5 <= ratio <= 2.0: why = f"OSM {r[1]:.0f} km vs {e['km']} km"
    else:
        dense = densify(r[0]); cs = cells(dense)
        if planned:
            other = set().union(*[c for i, (ln, c) in built.items()]) if built else set()
            shared = len(cs & other) / max(len(cs), 1); conshare = r[2] / max(r[1], 1e-9)
            if shared > 0.25: why = f"would run {shared:.0%} along existing highways (construction alignment only {conshare:.0%})"
            elif conshare < 0.3 and not gap_only: why = f"only {conshare:.0%} of the path is mapped as under construction"
            else: audit.append(f"planned ok {nm}: {conshare:.0%} on construction ways, {shared:.0%} shared")
        else:
            for i, (ln, c) in built.items():
                if ln != e['line'] and len(cs & c) / max(len(cs), 1) > 0.6:
                    audit.append(f"CHECK shared path: {nm} runs {len(cs & c) / len(cs):.0%} along {i} ({ln})")
            dv = deviation(r[0], snap[a], snap[b])
            if dv > 0.8 and ratio > 1.4: audit.append(f"CHECK detour: {nm} strays {dv:.1f}x off the direct line, {ratio:.1f}x longer")
            if e['cls'] != 'R' and minor[sid] > max(2, .1 * r[1]): audit.append(f"CHECK minor roads: {nm} uses {minor[sid]:.0f} of {r[1]:.0f} km on tertiary or smaller roads")
            built[sid] = (e['line'], cs)
    if why and planned and sid in APPROX:
        rep.append(f"approximate line {nm}: hand-drawn ({why})")
        props['shape'] = 'approx'; n_osm += 1
        feats.append({'type': 'Feature', 'properties': props, 'geometry': {'type': 'LineString', 'coordinates': rnd([(lon, lat) for lat, lon in APPROX[sid]])}})
        continue
    if why:
        rep.append(f"hidden on Map {nm}{' [planned]' if planned else ''}: {why}"); continue
    props['shape'] = 'planned' if planned else 'osm'; n_osm += 1
    if not planned:   # full-detail line, before simplifying, so hairpins keep their length
        h, step = elevations(r[0]); profiles[sid] = {'step': round(step, 2), 'h': h}
    feats.append({'type': 'Feature', 'properties': props, 'geometry': {'type': 'LineString', 'coordinates': rnd(simplify(r[0]))}})
for k, n in N.items():
    p = snap.get(k) or pos[k]
    feats.append({'type': 'Feature', 'properties': {'id': k, 'name': n[0], 'tier': n[3]},
                  'geometry': {'type': 'Point', 'coordinates': rnd([p])[0]}})
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump({'type': 'FeatureCollection', 'version': NET.get('version'), 'features': feats},
          open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(profiles, open(os.path.join(HERE, 'profiles.json'), 'w', encoding='utf-8'), separators=(',', ':'))
summary = f"segments on OSM shapes: {n_osm}; hidden on Map (no reliable alignment): {len(rep)}; file {os.path.getsize(OUT) // 1024} KB"
open(os.path.join(HERE, 'shapes_report.txt'), 'w', encoding='utf-8').write(summary + '\n\nHIDDEN\n' + '\n'.join(rep) + '\n\nAUDIT\n' + '\n'.join(audit) + '\n\nMEASURED (id, OSM km, network km, source, name)\n' + '\n'.join(measure) + '\n')
log(summary)
