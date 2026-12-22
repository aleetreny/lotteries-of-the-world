#!/usr/bin/env python3
"""Module 4c: Download Complete South Africa National Lottery Prize Breakdowns from LotteryExtreme.

Unlocks AFRICA (previously 0 jurisdictions with jackpot_winners in Lottery Atlas!) across:
  - za_lotto (2000-2026, 27 years, all ~2,653 draws!)
  - za_powerball (2015-2026, ~1,200 draws!)
  - za_daily_lotto (2019-2026, ~2,837 draws!)

Every page includes winning numbers, exact per-tier winners (0 and >=1), payout per winner,
total winners, total sales, total prize pool, and rollover amount.
Writes ONLY inside data/raw/agent_w4_winner_counts_and_jackpots_surge/.
"""

from __future__ import annotations

import gzip
import json
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file

AGENT_SLUG = "agent_w4_winner_counts_and_jackpots_surge"
RAW_DIR = (DATA_RAW / AGENT_SLUG).resolve()
LE_DIR = RAW_DIR / "le"
LE_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

ZA_SPECS = [
    ("za_lotto", "za_lotto_le", "za_lotto_winners_2000_2026.json.gz",
     "https://www.lotteryextreme.com/south-africa/lotto/results/{date}", "2000-01-01",
     "South Africa National Lottery Lotto 2000-2026 prize breakdown archive (LotteryExtreme)"),
    ("za_powerball", "za_powerball_le", "za_powerball_winners_2015_2026.json.gz",
     "https://www.lotteryextreme.com/south-africa/powerball/results/{date}", "2015-01-01",
     "South Africa National Lottery PowerBall 2015-2026 prize breakdown archive (LotteryExtreme)"),
    ("za_daily_lotto", "za_daily_lotto_le", "za_daily_lotto_winners_2019_2026.json.gz",
     "https://www.lotteryextreme.com/south-africa/daily-lotto/results/{date}", "2019-01-01",
     "South Africa National Lottery Daily Lotto 2019-2026 prize breakdown archive (LotteryExtreme)"),
]

_lock = threading.Lock()


def fetch_le_page(dt: str, url_tpl: str) -> dict[str, Any] | None:
    url = url_tpl.format(date=dt)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=15) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
            soup = BeautifulSoup(html, "html.parser")
            headers = [h.get_text(" ", strip=True) for h in soup.find_all(["h1", "h2", "h3"])]
            ball_lists = []
            for ul in soup.find_all("ul"):
                items = [li.get_text(" ", strip=True) for li in ul.find_all("li")]
                if items and any(it.isdigit() or it[:2].isdigit() for it in items[:4]):
                    ball_lists.append(items)
            tables = []
            for tbl in soup.find_all("table"):
                rows = []
                for tr in tbl.find_all("tr"):
                    cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
                    if cells:
                        rows.append(cells)
                if rows:
                    tables.append(rows)
            return {
                "draw_date": dt,
                "url": url,
                "headers": headers,
                "ball_lists": ball_lists,
                "tables": tables,
            }
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return None
            if e.code == 403:
                return {"error": 403, "draw_date": dt}
            time.sleep(0.5 * (attempt + 1))
        except Exception:
            time.sleep(0.5 * (attempt + 1))
    return None


def main() -> None:
    con = duckdb.connect(str(REPO_ROOT / "data/db/lottery_atlas.duckdb"), read_only=True)
    meta: list[dict[str, Any]] = []

    for gid, sid_suffix, fname, url_tpl, min_dt, title in ZA_SPECS:
        dates = [
            str(r[0])
            for r in con.execute(
                "SELECT DISTINCT draw_date FROM draws WHERE game_id = ? AND draw_date >= ? ORDER BY draw_date",
                [gid, min_dt],
            ).fetchall()
        ]
        print(f"[{gid}] Fetching {len(dates)} dates ({min_dt}..2026)...", flush=True)
        t0 = time.time()
        draws: list[dict[str, Any]] = []
        n403 = 0
        with ThreadPoolExecutor(max_workers=14) as ex:
            futs = {ex.submit(fetch_le_page, dt, url_tpl): dt for dt in dates}
            done = 0
            for fut in as_completed(futs):
                done += 1
                res = fut.result()
                if res is not None:
                    if res.get("error") == 403:
                        n403 += 1
                    else:
                        draws.append(res)
                if done % 500 == 0 or done == len(dates):
                    print(f"  [{gid}] {done}/{len(dates)} ok={len(draws)} 403={n403} ({time.time()-t0:.1f}s)", flush=True)
                if n403 >= 5:
                    print(f"  [ABORT {gid}] Received {n403} HTTP 403 responses; aborting cleanly.", flush=True)
                    ex.shutdown(wait=False, cancel_futures=True)
                    break

        if n403 >= 5:
            continue

        draws.sort(key=lambda x: x["draw_date"])
        out_path = LE_DIR / fname
        payload = {
            "game_id": gid,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "requested_dates": len(dates),
            "draws": draws,
        }
        with gzip.open(out_path, "wt", encoding="utf-8") as gz:
            json.dump(payload, gz, ensure_ascii=False)
        rel = str(out_path.relative_to(REPO_ROOT))
        meta.append({
            "source_id": f"{AGENT_SLUG}_{sid_suffix}",
            "title": title,
            "url": url_tpl.split("/results/")[0] + "/results-history",
            "local_path": rel,
            "sha256": sha256_file(out_path),
            "license_or_terms": "Public factual draw results & winner breakdown tables",
            "zenodo_tier": "public_facts_only",
            "notes": f"Fetched {len(draws)}/{len(dates)} draw pages from LotteryExtreme South Africa.",
        })
        print(f"  -> Saved {rel} ({out_path.stat().st_size/1024:.1f} KB, {len(draws)} draws)", flush=True)

    meta_path = RAW_DIR / "_meta_m4c.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Module 4c COMPLETE -> {meta_path} ({len(meta)} artifacts)", flush=True)


if __name__ == "__main__":
    main()
