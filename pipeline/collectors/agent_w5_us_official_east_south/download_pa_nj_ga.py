"""Download paginated official JSON API archives for PA, NJ, and GA.

Covers 100% official state lottery REST JSON APIs:
- Pennsylvania Lottery (palottery.pa.gov/api/v1/lottery/games/{alias}/drawings/search) — ALL 7 games since launch (1977-2026)
- New Jersey Lottery (njlottery.com/api/v1/draw-games/draws) — ALL 4 games since launch (1975-2026)
- Georgia Lottery (gas-v2.p1.awc.lotteryservices.net/api/v2/draw-games/draws) — Cash 3, Cash 4, Fantasy 5 (2003-2026), Georgia Five (2010-2026)
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.parse import quote

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, build_source_entry

AGENT_SLUG = "agent_w5_us_official_east_south"
RAW_DIR = DATA_RAW / AGENT_SLUG
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}


def get_json(session: requests.Session, url: str, timeout: int = 30) -> Any:
    for attempt in range(1, 5):
        try:
            r = session.get(url, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except Exception:
            if attempt == 4:
                raise
            time.sleep(1.0 * attempt)
    raise RuntimeError("unreachable")


def download_pennsylvania(manifest: list[dict[str, Any]]) -> None:
    print("\n=== 1. PENNSYLVANIA LOTTERY OFFICIAL JSON API (ALL 7 GAMES) ===", flush=True)
    # Note: querying pick{2,3,4,5}day returns BOTH day and evening drawings in PA's API!
    pa_games = [
        ("w5_pa_pick_2", "pa_pick_2.json", "pick2day", "Pennsylvania Lottery — Official Pick 2 Complete API (2015-present)"),
        ("w5_pa_pick_3", "pa_pick_3.json", "pick3day", "Pennsylvania Lottery — Official Pick 3 Complete API (1977-present)"),
        ("w5_pa_pick_4", "pa_pick_4.json", "pick4day", "Pennsylvania Lottery — Official Pick 4 Complete API (1980-present)"),
        ("w5_pa_pick_5", "pa_pick_5.json", "pick5day", "Pennsylvania Lottery — Official Pick 5 Complete API (2008-present)"),
        ("w5_pa_treasure_hunt", "pa_treasure_hunt.json", "treasurehunt", "Pennsylvania Lottery — Official Treasure Hunt Complete API (2007-present)"),
        ("w5_pa_cash_5", "pa_cash_5.json", "cash5", "Pennsylvania Lottery — Official Cash 5 Complete API (1992-present)"),
        ("w5_pa_match_6", "pa_match_6.json", "match6", "Pennsylvania Lottery — Official Match 6 Complete API (2004-present)"),
    ]

    for sid, fname, alias, title in pa_games:
        out = RAW_DIR / fname
        base_url = f"https://www.palottery.pa.gov/api/v1/lottery/games/{alias}/drawings/search"
        if not (out.exists() and out.stat().st_size > 5000):
            s0 = requests.Session()
            s0.headers.update(HEADERS)
            first = get_json(s0, f"{base_url}?pageSize=100&page=1")
            page_count = int(first.get("pageCount") or 1)
            total_expected = int(first.get("totalCount") or 0)
            all_items: list[dict[str, Any]] = list(first.get("items", []))

            def fetch_page(p: int) -> list[dict[str, Any]]:
                sess = requests.Session()
                sess.headers.update(HEADERS)
                d = get_json(sess, f"{base_url}?pageSize=100&page={p}")
                return d.get("items", [])

            if page_count > 1:
                with ThreadPoolExecutor(max_workers=10) as ex:
                    futs = {ex.submit(fetch_page, p): p for p in range(2, page_count + 1)}
                    for fut in as_completed(futs):
                        all_items.extend(fut.result())

            # Deduplicate by (alias, drawing.id, drawing.date)
            seen = set()
            dedup = []
            for it in all_items:
                dr = it.get("drawing") or {}
                k = (it.get("alias"), dr.get("id"), dr.get("date"))
                if k not in seen:
                    seen.add(k)
                    dedup.append(it)
            dedup.sort(key=lambda x: ((x.get("drawing") or {}).get("date", ""), str(x.get("alias", ""))))
            out.write_text(
                json.dumps({"alias": alias, "totalCount": total_expected, "items": dedup}, ensure_ascii=False),
                encoding="utf-8",
            )
            print(f"  [OK] {fname:28s} | {len(dedup):6d}/{total_expected:6d} draws ({page_count} pages) | {out.stat().st_size:,} B", flush=True)
        else:
            n = len(json.loads(out.read_text(encoding="utf-8")).get("items", []))
            print(f"  [CACHE] {fname:25s} | {n:6d} draws | {out.stat().st_size:,} B", flush=True)

        manifest.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url=f"{base_url}?pageSize=100",
                local_path=out,
                license_or_terms="Official Public Draw Results (Pennsylvania Lottery, PA Department of Revenue)",
                zenodo_tier="public_facts_only",
                notes=f"Consolidated official palottery.pa.gov JSON API archive ({alias}).",
            )
        )


def _month_windows(start_year: int, end_year: int, step_months: int) -> list[tuple[int, int]]:
    now_ms = int(datetime.datetime.now(datetime.timezone.utc).timestamp() * 1000) + 86_400_000
    wins: list[tuple[int, int]] = []
    yr, mo = start_year, 1
    while yr <= end_year:
        dt0 = datetime.datetime(yr, mo, 1, tzinfo=datetime.timezone.utc)
        nyr = yr + (mo - 1 + step_months) // 12
        nmo = ((mo - 1 + step_months) % 12) + 1
        dt1 = datetime.datetime(nyr, nmo, 1, tzinfo=datetime.timezone.utc)
        ms0 = int(dt0.timestamp() * 1000)
        ms1 = min(int(dt1.timestamp() * 1000), now_ms)
        if ms0 < now_ms:
            wins.append((ms0, ms1))
        yr, mo = nyr, nmo
    return wins


def download_new_jersey(manifest: list[dict[str, Any]]) -> None:
    print("\n=== 2. NEW JERSEY LOTTERY OFFICIAL JSON API (ALL 4 GAMES) ===", flush=True)
    nj_games = [
        ("w5_nj_pick_3", "nj_pick_3.json", "Pick 3", 1975, 6, "New Jersey Lottery — Official Pick-3 Complete API (1975-present)"),
        ("w5_nj_pick_4", "nj_pick_4.json", "Pick 4", 1977, 6, "New Jersey Lottery — Official Pick-4 Complete API (1977-present)"),
        ("w5_nj_pick_6", "nj_pick_6.json", "Pick 6", 1980, 12, "New Jersey Lottery — Official Pick-6 Complete API (1980-present)"),
        ("w5_nj_cash_5", "nj_cash_5.json", "Cash 5", 1992, 6, "New Jersey Lottery — Official Jersey Cash 5 Complete API (1992-present)"),
    ]
    end_yr = datetime.date.today().year

    for sid, fname, gname, y0, step_mo, title in nj_games:
        out = RAW_DIR / fname
        qname = quote(gname)
        if not (out.exists() and out.stat().st_size > 5000):
            wins = _month_windows(y0, end_yr, step_mo)

            def fetch_win(win: tuple[int, int]) -> list[dict[str, Any]]:
                ms0, ms1 = win
                sess = requests.Session()
                sess.headers.update(HEADERS)
                rows: list[dict[str, Any]] = []
                page = 0
                while True:
                    url = (
                        f"https://www.njlottery.com/api/v1/draw-games/draws/page"
                        f"?game-names={qname}&date-from={ms0}&date-to={ms1}&size=200&page={page}"
                    )
                    d = get_json(sess, url, timeout=30)
                    dr = d.get("draws", [])
                    if not dr:
                        break
                    rows.extend(dr)
                    if int(d.get("nextItems") or 0) <= 0 or page > 20:
                        break
                    page += 1
                return rows

            all_draws: list[dict[str, Any]] = []
            with ThreadPoolExecutor(max_workers=8) as ex:
                for batch in ex.map(fetch_win, wins):
                    all_draws.extend(batch)

            seen: dict[tuple[str, str], dict[str, Any]] = {}
            for dr in all_draws:
                if not dr.get("results"):
                    continue
                k = (str(dr.get("id")), str(dr.get("drawTime")))
                seen[k] = dr
            dedup = sorted(seen.values(), key=lambda x: (int(x.get("drawTime") or 0), str(x.get("id"))))
            out.write_text(json.dumps({"gameName": gname, "draws": dedup}, ensure_ascii=False), encoding="utf-8")
            print(f"  [OK] {fname:28s} | {len(dedup):6d} draws ({len(wins)} windows) | {out.stat().st_size:,} B", flush=True)
        else:
            n = len(json.loads(out.read_text(encoding="utf-8")).get("draws", []))
            print(f"  [CACHE] {fname:25s} | {n:6d} draws | {out.stat().st_size:,} B", flush=True)

        manifest.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url=f"https://www.njlottery.com/api/v1/draw-games/draws?game-names={qname}",
                local_path=out,
                license_or_terms="Official Public Draw Results (New Jersey Lottery, NJ Dept. of the Treasury)",
                zenodo_tier="public_facts_only",
                notes=f"Consolidated official njlottery.com JSON API archive ({gname}, {y0}-present).",
            )
        )


def download_georgia(manifest: list[dict[str, Any]]) -> None:
    print("\n=== 3. GEORGIA LOTTERY OFFICIAL JSON API (4 ACTIVE GAMES) ===", flush=True)
    # Require external API header configuration (zero embedded key literals in repository code).
    ga_key = os.environ.get("GA_LOTTERY_ESA_API_KEY", "").strip()
    if not ga_key:
        raise RuntimeError(
            "GA_LOTTERY_ESA_API_KEY environment variable is required to re-download live Georgia Lottery API feeds "
            "(not needed for staging-only database rebuilds)."
        )
    ga_headers = {**HEADERS, "x-esa-api-key": ga_key}
    ga_games = [
        ("w5_ga_cash_3", "ga_cash_3.json", "CASH 3", 2003, 1, "Georgia Lottery — Official Cash 3 API (2003-present)"),
        ("w5_ga_cash_4", "ga_cash_4.json", "CASH 4", 2003, 1, "Georgia Lottery — Official Cash 4 API (2003-present)"),
        ("w5_ga_fantasy_5", "ga_fantasy_5.json", "FANTASY 5", 2003, 3, "Georgia Lottery — Official Fantasy 5 API (2003-present)"),
        ("w5_ga_georgia_five", "ga_georgia_five.json", "GEORGIA FIVE", 2010, 1, "Georgia Lottery — Official Georgia Five Complete API (2010-present)"),
    ]
    end_yr = datetime.date.today().year

    for sid, fname, gname, y0, step_mo, title in ga_games:
        out = RAW_DIR / fname
        qname = quote(gname)
        if not (out.exists() and out.stat().st_size > 5000):
            wins = _month_windows(y0, end_yr, step_mo)

            def fetch_win_recursive(ms0: int, ms1: int, sess: requests.Session) -> list[dict[str, Any]]:
                url = (
                    f"https://gas-v2.p1.awc.lotteryservices.net/api/v2/draw-games/draws"
                    f"?game-names={qname}&date-from={ms0}&date-to={ms1}&size=200"
                )
                d = get_json(sess, url, timeout=30)
                dr = d.get("draws", [])
                # GA API caps each response at 100 items; bisect date range if nextItems > 0!
                if int(d.get("nextItems") or 0) > 0 and (ms1 - ms0) > 86_400_000:
                    mid = (ms0 + ms1) // 2
                    return fetch_win_recursive(ms0, mid, sess) + fetch_win_recursive(mid, ms1, sess)
                return dr

            def worker(win: tuple[int, int]) -> list[dict[str, Any]]:
                sess = requests.Session()
                sess.headers.update(ga_headers)
                return fetch_win_recursive(win[0], win[1], sess)

            all_draws: list[dict[str, Any]] = []
            with ThreadPoolExecutor(max_workers=8) as ex:
                for batch in ex.map(worker, wins):
                    all_draws.extend(batch)

            seen: dict[str, dict[str, Any]] = {}
            for dr in all_draws:
                if not dr.get("results"):
                    continue
                seen[str(dr.get("id"))] = dr
            dedup = sorted(seen.values(), key=lambda x: (int(x.get("drawTime") or 0), str(x.get("id"))))
            out.write_text(json.dumps({"gameName": gname, "draws": dedup}, ensure_ascii=False), encoding="utf-8")
            print(f"  [OK] {fname:28s} | {len(dedup):6d} draws ({len(wins)} windows) | {out.stat().st_size:,} B", flush=True)
        else:
            n = len(json.loads(out.read_text(encoding="utf-8")).get("draws", []))
            print(f"  [CACHE] {fname:25s} | {n:6d} draws | {out.stat().st_size:,} B", flush=True)

        manifest.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url=f"https://gas-v2.p1.awc.lotteryservices.net/api/v2/draw-games/draws?game-names={qname}",
                local_path=out,
                license_or_terms="Official Public Draw Results (Georgia Lottery Corporation)",
                zenodo_tier="public_facts_only",
                notes=f"Consolidated official Georgia Lottery JSON API archive ({gname}, {y0}-present; exact official sessions).",
            )
        )


def main() -> None:
    manifest: list[dict[str, Any]] = []
    download_pennsylvania(manifest)
    download_new_jersey(manifest)
    download_georgia(manifest)

    reg_path = Path(__file__).resolve().parent / "_manifest_pa_nj_ga.json"
    reg_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nPA/NJ/GA API downloads complete: {len(manifest)} official files saved.", flush=True)


if __name__ == "__main__":
    main()
