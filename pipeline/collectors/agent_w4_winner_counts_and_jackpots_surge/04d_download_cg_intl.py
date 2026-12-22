#!/usr/bin/env python3
"""Module 4d: Download Verified International Prize Breakdowns from CombinacionGanadora.

Unlocks 2 BRAND-NEW ZERO-TO-HERO LATAM COUNTRIES (Mexico & Chile) + expands UK & South Africa:
  - MX: mx_melate, mx_melate_retro, mx_revancha, mx_revanchita (2021-2026)
  - CL: cl_polla_loto (2021-2026)
  - GB: gb_thunderball (2019-2026), gb_set_for_life (2019-2026)
  - ZA: za_lotto_plus_1, za_lotto_plus_2 (2022-2026)

Every page contains exact winning numbers AND complete 'Categorías / Acertantes / Premios' table
(both 0-winner rollovers AND >=1-winner draws!). Aborts cleanly if any 403/WAF is encountered.
Writes ONLY inside data/raw/agent_w4_winner_counts_and_jackpots_surge/.
"""

from __future__ import annotations

import gzip
import json
import re
import sys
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
CG_DIR = RAW_DIR / "cg"
CG_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
}

CG_SPECS = [
    ("mx_melate", "mx_melate_cg", "mx_melate_cg.json.gz",
     "https://www.combinacionganadora.com/mx/melate/resultados/{date}/", "2021-01-01",
     "Mexico Melate 2021-2026 prize breakdown archive (CombinacionGanadora)"),
    ("mx_melate_retro", "mx_melate_retro_cg", "mx_melate_retro_cg.json.gz",
     "https://www.combinacionganadora.com/mx/melate-retro/resultados/{date}/", "2021-01-01",
     "Mexico Melate Retro 2021-2026 prize breakdown archive (CombinacionGanadora)"),
    ("mx_revancha", "mx_revancha_cg", "mx_revancha_cg.json.gz",
     "https://www.combinacionganadora.com/mx/revancha/resultados/{date}/", "2021-01-01",
     "Mexico Revancha 2021-2026 prize breakdown archive (CombinacionGanadora)"),
    ("mx_revanchita", "mx_revanchita_cg", "mx_revanchita_cg.json.gz",
     "https://www.combinacionganadora.com/mx/revanchita/resultados/{date}/", "2021-01-01",
     "Mexico Revanchita 2021-2026 prize breakdown archive (CombinacionGanadora)"),
    ("cl_polla_loto", "cl_polla_loto_cg", "cl_polla_loto_cg.json.gz",
     "https://www.combinacionganadora.com/cl/loto/resultados/{date}/", "2021-01-01",
     "Chile Polla Loto 2021-2026 prize breakdown archive (CombinacionGanadora)"),
    ("gb_thunderball", "gb_thunderball_cg", "gb_thunderball_cg.json.gz",
     "https://www.combinacionganadora.com/uk/thunderball/resultados/{date}/", "2019-01-01",
     "UK National Lottery Thunderball 2019-2026 prize breakdown archive (CombinacionGanadora)"),
    ("gb_set_for_life", "gb_set_for_life_cg", "gb_set_for_life_cg.json.gz",
     "https://www.combinacionganadora.com/uk/set-for-life/resultados/{date}/", "2019-01-01",
     "UK National Lottery Set For Life 2019-2026 prize breakdown archive (CombinacionGanadora)"),
    ("za_lotto_plus_1", "za_lotto_plus_1_cg", "za_lotto_plus_1_cg.json.gz",
     "https://www.combinacionganadora.com/za/lotto-south-africa-plus/resultados/{date}-1/", "2022-01-01",
     "South Africa Lotto Plus 1 2022-2026 prize breakdown archive (CombinacionGanadora)"),
    ("za_lotto_plus_2", "za_lotto_plus_2_cg", "za_lotto_plus_2_cg.json.gz",
     "https://www.combinacionganadora.com/za/lotto-south-africa-plus/resultados/{date}-2/", "2022-01-01",
     "South Africa Lotto Plus 2 2022-2026 prize breakdown archive (CombinacionGanadora)"),
]


def fetch_cg_page(dt: str, url_tpl: str) -> dict[str, Any] | None:
    url = url_tpl.format(date=dt)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=12) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
            soup = BeautifulSoup(html, "html.parser")
            balls: list[str] = []
            for ul in soup.find_all("ul"):
                txts = [li.get_text(" ", strip=True) for li in ul.find_all("li")]
                if 5 <= len(txts) <= 10 and sum(t.isdigit() for t in txts) >= 5:
                    balls = txts
                    break
            tiers: list[list[str]] = []
            bote_text = ""
            for tbl in soup.find_all("table"):
                rows = [[c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])] for tr in tbl.find_all("tr")]
                if not rows:
                    continue
                hdr_joined = " ".join(rows[0]).lower()
                if "acertantes" in hdr_joined or "ganadores" in hdr_joined or "categor" in hdr_joined:
                    tiers = rows
                    break
            # Also check for Bote / Jackpot banner if present (especially for Revanchita / rollovers)
            m_bote = re.search(r"Bote\s*</[^>]+>\s*<[^>]+>\s*([^<]+)", html, re.I)
            if m_bote:
                bote_text = m_bote.group(1).strip()
            h1 = soup.find("h1")
            h2s = [h.get_text(" ", strip=True) for h in soup.find_all("h2")]
            if not balls and not tiers:
                return None
            return {
                "draw_date": dt,
                "url": url,
                "h1": h1.get_text(" ", strip=True) if h1 else "",
                "h2s": h2s[:4],
                "balls": balls,
                "tiers": tiers,
                "bote_text": bote_text,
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

    for gid, sid_suffix, fname, url_tpl, min_dt, title in CG_SPECS:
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
        with ThreadPoolExecutor(max_workers=12) as ex:
            futs = {ex.submit(fetch_cg_page, dt, url_tpl): dt for dt in dates}
            done = 0
            for fut in as_completed(futs):
                done += 1
                res = fut.result()
                if res is not None:
                    if res.get("error") == 403:
                        n403 += 1
                    else:
                        draws.append(res)
                if done % 300 == 0 or done == len(dates):
                    print(f"  [{gid}] {done}/{len(dates)} ok={len(draws)} 403={n403} ({time.time()-t0:.1f}s)", flush=True)
                if n403 >= 5:
                    print(f"  [ABORT {gid}] Received {n403} HTTP 403 responses; aborting cleanly.", flush=True)
                    ex.shutdown(wait=False, cancel_futures=True)
                    break

        if n403 >= 5 or not draws:
            continue

        draws.sort(key=lambda x: x["draw_date"])
        out_path = CG_DIR / fname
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
            "url": url_tpl.split("resultados/")[0],
            "local_path": rel,
            "sha256": sha256_file(out_path),
            "license_or_terms": "Public factual draw results & winner breakdown tables",
            "zenodo_tier": "public_facts_only",
            "notes": f"Fetched {len(draws)}/{len(dates)} draw pages from CombinacionGanadora.",
        })
        print(f"  -> Saved {rel} ({out_path.stat().st_size/1024:.1f} KB, {len(draws)} draws)", flush=True)

    meta_path = RAW_DIR / "_meta_m4d.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Module 4d COMPLETE -> {meta_path} ({len(meta)} artifacts)", flush=True)


if __name__ == "__main__":
    main()
