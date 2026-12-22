"""Download complete official-mirror historical draw archives for all 10 Brazil Caixa lotteries.

Note on source: Caixa Econômica Federal's direct endpoint
`https://servicebus2.caixa.gov.br/portaldeloterias/api/resultados/download`
enforces Azion/ShieldSquare anti-bot WAF (HTTP 403) outside Brazil / automated clients.
We therefore fetch the complete unmodified Caixa JSON records from the open-source
Caixa API mirror `https://loteriascaixa-api.herokuapp.com/api/<game>`
(maintained by guto-alves/loterias-api, syncing directly from Caixa's portaldeloterias API).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "agent_latam_draws" / "brazil_caixa"
RAW_DIR.mkdir(parents=True, exist_ok=True)

BASE_URL = "https://loteriascaixa-api.herokuapp.com/api"
GAMES = [
    "megasena",
    "quina",
    "lotofacil",
    "lotomania",
    "duplasena",
    "timemania",
    "diadesorte",
    "supersete",
    "maismilionaria",
    "federal",
]


def download_all() -> None:
    session = requests.Session()
    session.headers.update({"User-Agent": "LotteryAtlas-Research/1.0 (+https://zenodo.org)"})
    summary = []
    for slug in GAMES:
        url = f"{BASE_URL}/{slug}"
        out_path = RAW_DIR / f"{slug}.json"
        for attempt in range(3):
            try:
                resp = session.get(url, timeout=120)
                resp.raise_for_status()
                data = resp.json()
                if not isinstance(data, list) or len(data) == 0:
                    raise ValueError(f"Unexpected payload for {slug}: type={type(data)}, len={len(data) if isinstance(data, list) else 'n/a'}")
                out_path.write_bytes(resp.content)
                dates = [d.get("data") for d in data if d.get("data")]
                concursos = [d.get("concurso") for d in data if d.get("concurso") is not None]
                mb = out_path.stat().st_size / (1024 * 1024)
                print(
                    f"[OK] {slug:15s} | draws={len(data):5d} | concursos={min(concursos)}..{max(concursos)} | "
                    f"first={dates[-1] if dates else '?'} last={dates[0] if dates else '?'} | {mb:.2f} MB",
                    flush=True,
                )
                summary.append((slug, len(data), mb))
                break
            except Exception as exc:
                print(f"[WARN] {slug} attempt {attempt+1} failed: {exc}", flush=True)
                time.sleep(2 * (attempt + 1))
        else:
            print(f"[FAIL] {slug} could not be downloaded", flush=True)
            sys.exit(1)

    tot_draws = sum(x[1] for x in summary)
    tot_mb = sum(x[2] for x in summary)
    print(f"\nTOTAL BRAZIL CAIXA: {len(summary)} games, {tot_draws:,} concursos, {tot_mb:.2f} MB")


if __name__ == "__main__":
    download_all()
