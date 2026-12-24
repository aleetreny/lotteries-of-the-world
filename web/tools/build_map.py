"""Mapa del mundo (Natural Earth 1:50m, dominio público) en proyección Equal Earth -> web/art/world.json

  .venv/bin/python web/tools/build_map.py ne_50m_admin_0_countries.geojson
{ w, h, c: {ISO2: trazado SVG}, p: {ISO2: [x, y]} }  p: territorios tan pequeños que se dibujan como punto.
"""
import json, math, sys
from pathlib import Path
W, S3 = 2000, math.sqrt(3)
def raw(lon, lat):
    a = math.asin(S3 / 2 * math.sin(math.radians(lat))); A = (1.340264, -.081106, .000893, .003796); a2 = a * a; a6 = a2 ** 3
    return (2 * S3 * math.radians(lon) * math.cos(a) / (3 * (A[0] + 3 * A[1] * a2 + a6 * (7 * A[2] + 9 * A[3] * a2))), a * (A[0] + A[1] * a2 + a6 * (A[2] + A[3] * a2)))
XM = raw(180, 0)[0]; K = W / (2 * XM); TOP = raw(0, 84)[1]
def proj(lon, lat):
    # el corte del mapa pasa por el Pacífico (11° E de centro) para no partir Rusia
    l = lon - 11
    if l < -180: l += 360
    if l > 180: l -= 360
    x, y = raw(l, lat); return ((x + XM) * K, (TOP - y) * K)
def dp(p, e):
    if len(p) < 3: return p
    (x1, y1), (x2, y2) = p[0], p[-1]; d = math.hypot(x2 - x1, y2 - y1); m = i = 0
    for k in range(1, len(p) - 1):
        q = math.hypot(p[k][0] - x1, p[k][1] - y1) if d < 1e-9 else abs((x2 - x1) * (y1 - p[k][1]) - (x1 - p[k][0]) * (y2 - y1)) / d
        if q > m: m, i = q, k
    return dp(p[:i + 1], e)[:-1] + dp(p[i:], e) if m > e else [p[0], p[-1]]
area = lambda p: abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) / 2
shapes, pts = {}, {}
for f in json.load(open(sys.argv[1], encoding="utf-8"))["features"]:
    q = f["properties"]; i = q["ISO_A2_EH"]
    if i == "AQ": continue
    if q["ADMIN"] in ("Northern Cyprus", "Somaliland", "Kosovo"): i = {"Northern Cyprus": "", "Somaliland": "SO", "Kosovo": "XK"}[q["ADMIN"]]
    g = f["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]; tot, d = 0, ""
    for poly in polys:
        for r, ring in enumerate(poly):
            p = [proj(*c[:2]) for c in ring]
            if max(x for x, _ in p) - min(x for x, _ in p) > W * .8: p = [((x - W if x > W / 2 else x), y) for x, y in p]
            a = area(p)
            if a < 2.2 and not (len(polys) == 1): continue
            tot += a if not r else 0; s = dp(p[:len(p) // 2 + 1], .55)[:-1] + dp(p[len(p) // 2:], .55)[:-1]
            if len(s) > 2: d += "M" + "L".join(f"{x:.0f} {y:.0f}" if a > 400 else f"{x:.1f} {y:.1f}" for x, y in s) + "Z"
    k = i if len(i) == 2 and i.isalpha() else "_" + q["ADM0_A3"]
    if d: shapes[k] = shapes.get(k, "") + d
    if tot < 45 and not k.startswith("_"): x, y = proj(q["LABEL_X"], q["LABEL_Y"]); pts[k] = [round(x, 1), round(y, 1)]
H = round((TOP - raw(0, -57)[1]) * K)
pts["GI"] = [round(v, 1) for v in proj(-5.35, 36.14)]
out = Path(__file__).resolve().parents[1] / "art/world.json"; out.write_text(json.dumps({"w": W, "h": H, "c": shapes, "p": pts}, separators=(",", ":")))
print(H, len(shapes), len(pts), out.stat().st_size, [k for k in shapes if k.startswith("_")])
