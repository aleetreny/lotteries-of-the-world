#!/usr/bin/env python3
"""Module 4f: Download South Africa PowerBall 2022-2026 (full 5+1 main-ball-verified) from CombinacionGanadora.

LotteryExtreme's ZA PowerBall page omits the 5 main balls in HTML, so fetching CombinacionGanadora
guarantees 100% EXACT main_numbers + PowerBall verification for za_powerball as well!
Writes ONLY inside data/raw/agent_w4_winner_counts_and_jackpots_surge/.
"""

from __future__ import annotations

import gzip
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import importlib.util
from pipeline.schema import DATA_RAW, sha256_file

spec = importlib.util.spec_from_file_location(
    "m4d",
    REPO_ROOT / "pipeline/collectors/agent_w4_winner_counts_and_jackpots_surge/04d_download_cg_intl.py",
)
m4d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m4d)

AGENT_SLUG = "agent_w4_winner_counts_and_jackpots_surge"
RAW_DIR = (DATA_RAW / AGENT_SLUG).resolve()
CG_DIR = RAW_DIR / "cg"
CG_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    con = duckdb.connect(str(REPO_ROOT / "data/db/lottery_atlas.duckdb"), read_only=True)
    dates = [
        str(r[0])
        for r in con.execute(
            "SELECT DISTINCT draw_date FROM draws WHERE game_id = 'za_powerball' AND draw_date >= '2022-01-01' ORDER BY draw_date"
        ).fetchall()
    ]
    url_tpl = "https://www.combinacionganadora.com/za/powerball-sudafrica/resultados/{date}/"
    print(f"[za_powerball] Fetching {len(dates)} dates (2022..2026) from CombinacionGanadora...", flush=True)
    t0 = time.time()
    draws = []
    n403 = 0
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(m4d.fetch_cg_page, dt, url_tpl): dt for dt in dates}
        for fut in as_completed(futs):
            res = fut.result()
            if res is not None:
                if res.get("error") == 403:
                    n403 += 1
                else:
                    draws.append(res)
    if n403 >= 5 or not draws:
        print(f"[ABORT za_powerball] ok={len(draws)} 403={n403}", flush=True)
        return
    draws.sort(key=lambda x: x["draw_date"])
    out_p = CG_DIR / "za_powerball_cg.json.gz"
    with gzip.open(out_p, "wt", encoding="utf-8") as gz:
        json.dump({
            "game_id": "za_powerball",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "requested_dates": len(dates),
            "draws": draws,
        }, gz, ensure_ascii=False)
    meta = [{
        "source_id": f"{AGENT_SLUG}_za_powerball_cg",
        "title": "South Africa National Lottery PowerBall 2022-2026 prize breakdown archive (CombinacionGanadora)",
        "url": "https://www.combinacionganadora.com/za/powerball-sudafrica/",
        "local_path": str(out_p.relative_to(REPO_ROOT)),
        "sha256": sha256_file(out_p),
        "license_or_terms": "Public factual draw results & winner breakdown tables",
        "zenodo_tier": "public_facts_only",
        "notes": f"Fetched {len(draws)}/{len(dates)} main-ball-verified ZA PowerBall draw pages.",
    }]
    (RAW_DIR / "_meta_m4f.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"-> Saved {out_p.relative_to(REPO_ROOT)} ({len(draws)} draws in {time.time()-t0:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
