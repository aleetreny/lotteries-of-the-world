"""Descarga las imágenes de Wikimedia Commons del manifiesto (reanudable, un solo hilo, ritmo lento).

  web/media/full/<media_id>.webp   hasta 1280 px, para el visor
  web/media/small/<media_id>.webp  560 px, para las galerías

Uso: .venv/bin/python web/tools/fetch_media.py    y después volver a lanzar export_data.py
Respeta Retry-After y para si Wikimedia sigue limitando. Autoría y licencia se muestran junto a cada imagen.
"""
import subprocess, tempfile, time, urllib.error, urllib.request
from pathlib import Path
import duckdb
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "web/media"
FULL, SMALL = OUT / "full", OUT / "small"
for d in (FULL, SMALL): d.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(ROOT / "data/db/lottery_atlas.duckdb"), read_only=True)
bad, limited = [], 0

def get(url):
    global limited
    for attempt in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "static-atlas-builder/1.0 (python-urllib)"}), timeout=60)
            limited = 0; return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(min(180, int(e.headers.get("Retry-After") or 30 * (attempt + 1))))
    limited += 1; raise TimeoutError("429")

for mid, thumb, orig in con.execute("select media_id, coalesce(thumb_url,''), image_url from archival_media_manifest order by thumb_url not like '%/960px-%', media_id").fetchall():
    if (FULL / f"{mid}.webp").exists() and (SMALL / f"{mid}.webp").exists(): continue
    if limited >= 3: print("Wikimedia sigue limitando: reanudar más tarde"); break
    t, o = thumb.split("?")[0], orig.split("?")[0]
    if "/960px-" in t: urls = [t.replace("/960px-", "/1280px-"), t]
    elif "/thumb/" in t: urls = [t]      # TIFF pequeños: su miniatura en JPG
    else:      # el original mide menos de 960 px: Wikimedia pide usar solo sus tamaños estándar, no el original
        head, tail = o.split("/commons/", 1); name = tail.rsplit("/", 1)[1]
        urls = [f"{head}/commons/thumb/{tail}/{w}px-{name}" for w in (500, 330)]
    data = None
    for u in urls:
        try: data = get(u); break
        except Exception as e: err = str(e)
        finally: time.sleep(2.5)
    if not data: bad.append((mid, err)); print(mid, err, flush=True); continue
    try:
        with tempfile.TemporaryDirectory() as d:
            src, png = Path(d, "a"), Path(d, "a.png"); src.write_bytes(data)
            for size, q, dst in ((1400, "80", FULL), (560, "76", SMALL)):      # sips lee JPG/PNG/GIF/TIFF; cwebp comprime
                subprocess.run(["sips", "-s", "format", "png", "--resampleHeightWidthMax", str(size), str(src), "--out", str(png)], check=True, capture_output=True)
                subprocess.run(["cwebp", "-quiet", "-q", q, str(png), "-o", str(dst / f"{mid}.webp")], check=True)
    except Exception as e: bad.append((mid, str(e)[:80]))
print("ok", len(list(FULL.glob("*.webp"))), "fallos", bad)
