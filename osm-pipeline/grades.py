"""osm-pipeline/profiles.json (raw elevations along each road) -> site/geo/grades.json, read by the road info popup.

Per segment, in the direction a -> b: avg = (climb + descent) / length in %, max = steepest sustained gradient in % over WINDOW metres
(the top 2% of windows is ignored: those are mostly map or elevation errors), up / dn = total climb / descent (m), a / z = height of the two
ends (m). The elevation grid is about 30 m, so short sharp ramps are not visible and all values are approximate.
Left out: places in MISPLACED, roads whose mapped length is far from the network km, and results steeper than LIMIT (not believable).
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
LIMIT, TOP = 16, .02
MISPLACED = {'kha', 'brh', 'rmd'}   # Khadichaur, Barhabise, Ramdi sit on the wrong road in segments.geojson (found Dec 2026)
TUNNELS = {'nau-ktm': (11900, 14600)}   # metres from a: Nagdhunga tunnel; the elevation data shows the hill above it
WINDOW, SMOOTH, DEAD = 1000, 500, 15   # metres: gradient window, smoothing length, ignored wiggle in climb totals


def smooth(h, step):
    med = [sorted(h[max(0, i - 2):i + 3])[len(h[max(0, i - 2):i + 3]) // 2] for i in range(len(h))]   # drops bridge and gorge spikes
    r = max(1, round(SMOOTH / step / 2))
    out = []
    for i in range(len(med)):
        k = min(r, i, len(med) - 1 - i); w = med[i - k:i + k + 1]; out.append(sum(w) / len(w))
    return out


def grades(h, step):
    s = smooth(h, step); n = min(max(1, round(WINDOW / step)), len(s) - 1)
    g = sorted((abs(s[i + n] - s[i]) / (n * step) * 100 for i in range(len(s) - n)), reverse=True); mx = g[int(len(g) * TOP)]
    up = dn = 0; ref = s[0]
    for v in s[1:] + [None]:
        if v is None: v = s[-1]
        elif abs(v - ref) < DEAD: continue
        if v > ref: up += v - ref
        else: dn += ref - v
        ref = v
    avg = (up + dn) / (step * (len(h) - 1)) * 100
    return {'avg': round(avg, 1), 'max': round(max(mx, avg), 1), 'up': round(up), 'dn': round(dn), 'a': h[0], 'z': h[-1]}


if __name__ == '__main__':
    src = json.load(open(os.path.join(HERE, 'profiles.json'), encoding='utf-8'))
    net = json.load(open(os.path.join(HERE, '..', 'site', 'network.json'), encoding='utf-8'))
    km = {e['a'] + '-' + e['b']: e['km'] for e in net['E']}; out = {}; skipped = []
    for k, v in src.items():
        h, step = list(v['h']), v['step']
        if k in TUNNELS:
            i, j = (min(len(h) - 1, round(m / step)) for m in TUNNELS[k])
            for x in range(i, j + 1): h[x] = round(h[i] + (h[j] - h[i]) * (x - i) / (j - i))
        g = grades(h, step)
        if k in km and not set(k.split('-')) & MISPLACED and .85 < step * (len(h) - 1) / 1000 / max(km[k], .1) < 1.18 and g['max'] <= LIMIT: out[k] = g
        else: skipped.append(k)
    print('left out:', ' '.join(skipped))
    with open(os.path.join(HERE, '..', 'site', 'geo', 'grades.json'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n' + ',\n'.join(f'"{k}":{json.dumps(v, separators=(",", ":"))}' for k, v in out.items()) + '\n}\n')
    print('grades for', len(out), 'segments')
