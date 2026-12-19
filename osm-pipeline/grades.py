"""osm-pipeline/profiles.json (raw elevations along each road) -> site/geo/grades.json, read by the road info popup.

Per segment, in the direction a -> b: max = steepest sustained gradient in % over any WINDOW metres, up / dn = total climb / descent (m),
lo / hi = lowest / highest point (m). The elevation grid is about 30 m, so short sharp ramps are not visible and values are approximate.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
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
    mx = max(abs(s[i + n] - s[i]) / (n * step) for i in range(len(s) - n)) * 100
    up = dn = 0; ref = s[0]
    for v in s[1:] + [None]:
        if v is None: v = s[-1]
        elif abs(v - ref) < DEAD: continue
        if v > ref: up += v - ref
        else: dn += ref - v
        ref = v
    return {'max': round(mx, 1), 'up': round(up), 'dn': round(dn), 'lo': round(min(s)), 'hi': round(max(s))}


if __name__ == '__main__':
    src = json.load(open(os.path.join(HERE, 'profiles.json'), encoding='utf-8'))
    out = {k: grades(v['h'], v['step']) for k, v in src.items()}
    with open(os.path.join(HERE, '..', 'site', 'geo', 'grades.json'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n' + ',\n'.join(f'"{k}":{json.dumps(v, separators=(",", ":"))}' for k, v in out.items()) + '\n}\n')
    print('grades for', len(out), 'segments')
