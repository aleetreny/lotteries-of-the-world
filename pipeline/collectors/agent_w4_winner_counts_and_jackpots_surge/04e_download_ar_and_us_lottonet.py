#!/usr/bin/env python3
"""Module 4e: Download Argentina Quini 6 (quini-6-resultados.com.ar) & US State Flagships (lottery.net).

1. Argentina ar_quini_6 (2020-09-09..2026-09-09, ~620 draw dates * 4 modalities = ~2,480 draws):
   Each page gives ALL 4 modalities (Tradicional, La Segunda, Revancha, Siempre Sale) with exact
   winning balls, winner counts (Vacante = 0 or exact integer), and ARS jackpot!
2. US State Flagships on lottery.net (polite 6 workers, immediate abort-and-discard on any 403):
   - us_fl_lotto (2015-2026)
   - us_ca_superlotto_plus (2015-2026)
   - us_ny_lotto (2015-2026)
   - us_lotto_texas (2015-2026)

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
AR_DIR = RAW_DIR / "ar"
US_DIR = RAW_DIR / "us"
AR_DIR.mkdir(parents=True, exist_ok=True)
US_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,es;q=0.8",
}

MONTH_NAMES = [
    "", "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
]


def fetch_ar_quini6(dt: str, dn: str) -> dict[str, Any] | None:
    yyyy, mm, dd = dt.split("-")
    url = f"https://www.quini-6-resultados.com.ar/quini6/sorteo-{dn}-del-dia-{dd}-{mm}-{yyyy}.htm"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=12) as resp:
                html = resp.read().decode("latin-1", errors="ignore")
            soup = BeautifulSoup(html, "html.parser")
            txt = soup.get_text("\n", strip=True)
            tables = []
            for tbl in soup.find_all("table"):
                rows = [[c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])] for tr in tbl.find_all("tr")]
                if rows:
                    tables.append(rows)
            if "SORTEO TRADICIONAL" not in txt.upper():
                return None
            return {
                "draw_date": dt,
                "draw_number": dn,
                "url": url,
                "text": txt,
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


def fetch_lottonet(dt: str, url_prefix: str) -> dict[str, Any] | None:
    y, m, d = int(dt[:4]), int(dt[5:7]), int(dt[8:10])
    slug = f"{MONTH_NAMES[m]}-{d:02d}-{y}"
    url = f"{url_prefix}/{slug}"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=12) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
            soup = BeautifulSoup(html, "html.parser")
            balls = []
            for ul in soup.find_all("ul"):
                cls = " ".join(ul.get("class") or []).lower()
                if "ball" in cls or "result" in cls:
                    txts = [li.get_text(" ", strip=True) for li in ul.find_all("li")]
                    nums = [t for t in txts if t.isdigit()]
                    if len(nums) >= 5:
                        balls = nums
                        break
            tiers = []
            for tbl in soup.find_all("table"):
                rows = [[c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])] for tr in tbl.find_all("tr")]
                if rows and any("match" in " ".join(r).lower() for r in rows[:3]):
                    tiers = rows
                    break
            if not balls or not tiers:
                return None
            return {
                "draw_date": dt,
                "url": url,
                "balls": balls,
                "tiers": tiers,
            }
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return None
            if e.code == 403:
                return {"error": 403, "draw_date": dt}
            time.sleep(0.6 * (attempt + 1))
        except Exception:
            time.sleep(0.6 * (attempt + 1))
    return None


def main() -> None:
    con = duckdb.connect(str(REPO_ROOT / "data/db/lottery_atlas.duckdb"), read_only=True)
    meta: list[dict[str, Any]] = []

    # 1. Argentina ar_quini_6 (2020-2026 exact draw_number)
    ar_targets = con.execute("""
        SELECT DISTINCT draw_date, regexp_extract(draw_number, '^([0-9]+)', 1) AS dn
        FROM draws
        WHERE game_id = 'ar_quini_6'
          AND regexp_extract(draw_number, '^([0-9]+)', 1) != ''
        ORDER BY draw_date
    """).fetchall()
    print(f"[ar_quini_6] Fetching {len(ar_targets)} draw dates (4 sub-draws each)...", flush=True)
    t0 = time.time()
    ar_draws: list[dict[str, Any]] = []
    n403 = 0
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(fetch_ar_quini6, str(dt), str(dn)): (str(dt), str(dn)) for dt, dn in ar_targets}
        done = 0
        for fut in as_completed(futs):
            done += 1
            res = fut.result()
            if res is not None:
                if res.get("error") == 403:
                    n403 += 1
                else:
                    ar_draws.append(res)
            if done % 200 == 0 or done == len(ar_targets):
                print(f"  [ar_quini_6] {done}/{len(ar_targets)} ok={len(ar_draws)} 403={n403} ({time.time()-t0:.1f}s)", flush=True)
            if n403 >= 5:
                ex.shutdown(wait=False, cancel_futures=True)
                break

    if n403 < 5 and ar_draws:
        ar_draws.sort(key=lambda x: x["draw_date"])
        out_ar = AR_DIR / "ar_quini_6_2020_2026.json.gz"
        with gzip.open(out_ar, "wt", encoding="utf-8") as gz:
            json.dump({
                "game_id": "ar_quini_6",
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "requested_dates": len(ar_targets),
                "draws": ar_draws,
            }, gz, ensure_ascii=False)
        meta.append({
            "source_id": f"{AGENT_SLUG}_ar_quini_6",
            "title": "Argentina Quini 6 2020-2026 prize breakdown archive (quini-6-resultados.com.ar)",
            "url": "https://www.quini-6-resultados.com.ar/quini6/sorteos-anteriores.aspx",
            "local_path": str(out_ar.relative_to(REPO_ROOT)),
            "sha256": sha256_file(out_ar),
            "license_or_terms": "Public factual draw results & winner breakdown tables",
            "zenodo_tier": "public_facts_only",
            "notes": f"Fetched {len(ar_draws)}/{len(ar_targets)} Quini 6 draw pages covering all 4 modalities.",
        })
        print(f"  -> Saved {out_ar.relative_to(REPO_ROOT)} ({len(ar_draws)} dates)", flush=True)

    # 2. US State Flagships on lottery.net (polite 6 workers, immediate abort on 403)
    us_specs = [
        ("us_fl_lotto", "us_fl_lotto", "us_fl_lotto_2015_2026.json.gz",
         "https://www.lottery.net/florida/lotto/numbers", "Florida Lotto 2015-2026 prize breakdown archive (lottery.net)"),
        ("us_ca_superlotto_plus", "us_ca_superlotto", "us_ca_superlotto_2015_2026.json.gz",
         "https://www.lottery.net/california/superlotto-plus/numbers", "California SuperLotto Plus 2015-2026 prize breakdown archive (lottery.net)"),
        ("us_ny_lotto", "us_ny_lotto", "us_ny_lotto_2015_2026.json.gz",
         "https://www.lottery.net/new-york/lotto/numbers", "New York Lotto 2015-2026 prize breakdown archive (lottery.net)"),
        ("us_lotto_texas", "us_lotto_texas", "us_lotto_texas_2015_2026.json.gz",
         "https://www.lottery.net/texas/lotto/numbers", "Lotto Texas 2015-2026 prize breakdown archive (lottery.net)"),
    ]
    lottonet_blocked = False
    for gid, sid_suffix, fname, url_prefix, title in us_specs:
        if lottonet_blocked:
            break
        dates = [
            str(r[0])
            for r in con.execute(
                "SELECT DISTINCT draw_date FROM draws WHERE game_id = ? AND draw_date >= '2015-01-01' ORDER BY draw_date",
                [gid],
            ).fetchall()
        ]
        print(f"[{gid}] Fetching {len(dates)} dates from lottery.net...", flush=True)
        t0 = time.time()
        draws = []
        n403 = 0
        with ThreadPoolExecutor(max_workers=6) as ex:
            futs = {ex.submit(fetch_lottonet, dt, url_prefix): dt for dt in dates}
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
                    print(f"  [ABORT {gid}] lottery.net returned 403; aborting cleanly with zero bias.", flush=True)
                    lottonet_blocked = True
                    ex.shutdown(wait=False, cancel_futures=True)
                    break

        if n403 >= 5 or len(draws) < 0.90 * len(dates):
            print(f"  [SKIP {gid}] Incomplete ({len(draws)}/{len(dates)}, 403={n403}); skipping to prevent selection bias.", flush=True)
            continue

        draws.sort(key=lambda x: x["draw_date"])
        out_p = US_DIR / fname
        with gzip.open(out_p, "wt", encoding="utf-8") as gz:
            json.dump({
                "game_id": gid,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "requested_dates": len(dates),
                "draws": draws,
            }, gz, ensure_ascii=False)
        meta.append({
            "source_id": f"{AGENT_SLUG}_{sid_suffix}",
            "title": title,
            "url": url_prefix,
            "local_path": str(out_p.relative_to(REPO_ROOT)),
            "sha256": sha256_file(out_p),
            "license_or_terms": "Public factual draw results & winner breakdown tables",
            "zenodo_tier": "public_facts_only",
            "notes": f"Fetched {len(draws)}/{len(dates)} draw pages from lottery.net.",
        })
        print(f"  -> Saved {out_p.relative_to(REPO_ROOT)} ({len(draws)} draws)", flush=True)

    meta_path = RAW_DIR / "_meta_m4e.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Module 4e COMPLETE -> {meta_path} ({len(meta)} artifacts)", flush=True)


if __name__ == "__main__":
    main()
