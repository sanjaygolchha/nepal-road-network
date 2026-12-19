"""Elevation along road lines, from the free public Terrain Tiles on AWS (SRTM and similar, about 30 m grid; no key).

elevations(line) -> metres above sea level every STEP metres along a [(lon, lat), ...] line. Standard library only.
"""
import math, struct, time, urllib.request, zlib
from concurrent.futures import ThreadPoolExecutor

URL = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'
Z, STEP = 12, 100
_tiles = {}


def _png_rows(data):
    """Minimal decoder for 8-bit RGB / RGBA, non-interlaced PNG."""
    assert data[:8] == b'\x89PNG\r\n\x1a\n', 'not a PNG'
    p, idat = 8, b''
    while p < len(data):
        n, typ = struct.unpack('>I4s', data[p:p + 8]); body = data[p + 8:p + 8 + n]; p += 12 + n
        if typ == b'IHDR': w, h, depth, color, _, _, lace = struct.unpack('>IIBBBBB', body)
        elif typ == b'IDAT': idat += body
    assert depth == 8 and color in (2, 6) and not lace, 'unexpected PNG type'
    bpp = 3 if color == 2 else 4; raw = zlib.decompress(idat); stride = w * bpp; prev = bytearray(stride); rows = []
    for y in range(h):
        f = raw[y * (stride + 1)]; row = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = row[i - bpp] if i >= bpp else 0; b = prev[i]; c = prev[i - bpp] if i >= bpp else 0
            if f == 1: row[i] = (row[i] + a) & 255
            elif f == 2: row[i] = (row[i] + b) & 255
            elif f == 3: row[i] = (row[i] + (a + b) // 2) & 255
            elif f == 4:
                q = a + b - c; pa, pb, pc = abs(q - a), abs(q - b), abs(q - c)
                row[i] = (row[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append([row[k] * 256 + row[k + 1] + row[k + 2] / 256 - 32768 for k in range(0, stride, bpp)]); prev = row
    return rows


def _load(key):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(URL.format(z=Z, x=key[0], y=key[1]), timeout=60) as r:
                return key, r.read()
        except Exception:
            if attempt == 3: raise
            time.sleep(2 * (attempt + 1))


def _pixel(lon, lat):
    n = 256 * 2 ** Z; s = math.sin(math.radians(lat))
    return (lon + 180) / 360 * n - .5, (.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n - .5


def _at(px, py):
    x0, y0 = math.floor(px), math.floor(py); fx, fy = px - x0, py - y0
    v = lambda x, y: _tiles[(x // 256, y // 256)][y % 256][x % 256]
    return (v(x0, y0) * (1 - fx) + v(x0 + 1, y0) * fx) * (1 - fy) + (v(x0, y0 + 1) * (1 - fx) + v(x0 + 1, y0 + 1) * fx) * fy


def _dist(a, b):
    k = math.cos(math.radians((a[1] + b[1]) / 2))
    return 111195 * math.hypot((b[0] - a[0]) * k, b[1] - a[1])


def elevations(line):
    """Elevation (rounded metres) at equal steps of about STEP metres, first and last point included; and the exact step."""
    cum = [0]
    for a, b in zip(line, line[1:]): cum.append(cum[-1] + _dist(a, b))
    n = max(1, round(cum[-1] / STEP)); step = cum[-1] / n; pts = []; j = 0
    for i in range(n + 1):
        d = min(i * step, cum[-1])
        while j < len(line) - 2 and cum[j + 1] < d: j += 1
        t = (d - cum[j]) / ((cum[j + 1] - cum[j]) or 1)
        pts.append(_pixel(line[j][0] + (line[j + 1][0] - line[j][0]) * t, line[j][1] + (line[j + 1][1] - line[j][1]) * t))
    need = {((math.floor(x) + dx) // 256, (math.floor(y) + dy) // 256) for x, y in pts for dx in (0, 1) for dy in (0, 1)} - set(_tiles)
    with ThreadPoolExecutor(12) as ex:
        for key, data in ex.map(_load, sorted(need)): _tiles[key] = _png_rows(data)
    out = [round(_at(x, y)) for x, y in pts]
    while len(_tiles) > 400: _tiles.pop(next(iter(_tiles)))   # bound memory
    return out, step
