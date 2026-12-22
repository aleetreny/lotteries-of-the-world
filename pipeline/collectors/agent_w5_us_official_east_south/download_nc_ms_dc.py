"""Download paginated official HTML archives for NC Cash Pop, Mississippi (all 4), and DC (DC 3/4/5).

All records are parsed directly from 100% official state lottery websites and consolidated into
1 structured JSON file per game under data/raw/agent_w5_us_official_east_south/.
"""

from __future__ import annotations

import datetime
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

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
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def get_html(session: requests.Session, url: str, timeout: int = 30) -> str:
    for attempt in range(1, 5):
        try:
            r = session.get(url, timeout=timeout)
            r.raise_for_status()
            return r.text
        except Exception:
            if attempt == 4:
                raise
            time.sleep(1.2 * attempt)
    raise RuntimeError("unreachable")


def download_nc_cash_pop(manifest: list[dict[str, Any]]) -> None:
    print("\n=== 1. NORTH CAROLINA CASH POP OFFICIAL ARCHIVE ===", flush=True)
    out = RAW_DIR / "nc_cash_pop.json"
    if not (out.exists() and out.stat().st_size > 5000):
        # Binary search for exact last non-empty page on nclottery.com/cash-pop?p=N
        s0 = requests.Session()
        s0.headers.update(HEADERS)
        row_pat = re.compile(
            r'lblDrawDate">([^<]+)<.*?lblSlotTime">([^<]+)<.*?lblSlotName">([^<]+)<'
            r'.*?lblPop"[^>]*>(\d+)<.*?lblTotalWinners">([^<]*)<.*?lblTotalPayout">([^<]*)<',
            re.S,
        )
        lo, hi = 1, 200
        while lo < hi:
            mid = (lo + hi + 1) // 2
            html = get_html(s0, f"https://nclottery.com/cash-pop?p={mid}")
            if row_pat.search(html):
                lo = mid
            else:
                hi = mid - 1
        max_page = lo
        print(f"  NC Cash Pop detected {max_page} official pages...", flush=True)

        def fetch_page(p: int) -> list[dict[str, Any]]:
            sess = requests.Session()
            sess.headers.update(HEADERS)
            html = get_html(sess, f"https://nclottery.com/cash-pop?p={p}")
            rows = []
            for m in row_pat.finditer(html):
                rows.append({
                    "draw_date_raw": m.group(1).strip(),
                    "slot_time": m.group(2).strip(),
                    "slot_name": m.group(3).strip(),
                    "pop": int(m.group(4)),
                    "total_winners_raw": m.group(5).strip(),
                    "total_payout_raw": m.group(6).strip(),
                })
            return rows

        all_rows: list[dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=8) as ex:
            for batch in ex.map(fetch_page, range(1, max_page + 1)):
                all_rows.extend(batch)

        seen = set()
        dedup = []
        for r in all_rows:
            k = (r["draw_date_raw"], r["slot_name"])
            if k not in seen:
                seen.add(k)
                dedup.append(r)
        out.write_text(json.dumps({"pages": max_page, "draws": dedup}, ensure_ascii=False), encoding="utf-8")
        print(f"  [OK] nc_cash_pop.json             | {len(dedup):6d} draws ({max_page} pages) | {out.stat().st_size:,} B", flush=True)
    else:
        n = len(json.loads(out.read_text(encoding="utf-8")).get("draws", []))
        print(f"  [CACHE] nc_cash_pop.json          | {n:6d} draws | {out.stat().st_size:,} B", flush=True)

    manifest.append(
        build_source_entry(
            source_id="w5_nc_cash_pop",
            agent_slug=AGENT_SLUG,
            title="North Carolina Education Lottery — Official Cash Pop Complete History (2024-present)",
            url="https://nclottery.com/cash-pop",
            local_path=out,
            license_or_terms="Official Public Draw Results (North Carolina Education Lottery)",
            zenodo_tier="public_facts_only",
            notes="Consolidated official nclottery.com/cash-pop?p=1..N HTML archive including total winners and total payout.",
        )
    )


def download_mississippi(manifest: list[dict[str, Any]]) -> None:
    print("\n=== 2. MISSISSIPPI LOTTERY OFFICIAL ARCHIVE (ALL 4 GAMES) ===", flush=True)
    ms_games = [
        ("w5_ms_cash_3", "ms_cash_3.json", "csh3", "Mississippi Lottery — Official Cash 3 Complete History (2020-present)"),
        ("w5_ms_cash_4", "ms_cash_4.json", "csh4", "Mississippi Lottery — Official Cash 4 Complete History (2022-present)"),
        ("w5_ms_match_5", "ms_match_5.json", "mm5", "Mississippi Lottery — Official Match 5 Complete History (2021-present)"),
        ("w5_ms_cash_pop", "ms_cash_pop.json", "cpop", "Mississippi Lottery — Official Cash Pop Complete History (2022-present)"),
    ]
    tr_pat = re.compile(
        r'<tr[^>]*class=["\']?numbers-table-tr["\']?[^>]*>.*?'
        r'col-drawing-date[^>]*>([^<]+)<.*?'
        r'col-winning-numbers[^>]*>(.*?)</td>',
        re.S,
    )
    ball_pat = re.compile(r'<i([^>]*)>(\d+)</i>')

    for sid, fname, gcode, title in ms_games:
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 2000):
            s0 = requests.Session()
            s0.headers.update(HEADERS)
            h1 = get_html(s0, f"https://www.mslottery.com/browse-winning-numbers?paged=1&game={gcode}")
            pages = [int(x) for x in re.findall(r"paged=(\d+)", h1)]
            max_p = max(pages) if pages else 1

            def parse_html(html: str) -> list[dict[str, Any]]:
                rows = []
                for m in tr_pat.finditer(html):
                    d_raw = m.group(1).strip()
                    cell = m.group(2)
                    nums: list[int] = []
                    fb: int | None = None
                    for bm in ball_pat.finditer(cell):
                        attrs, val = bm.group(1), int(bm.group(2))
                        if "fireball" in attrs.lower():
                            fb = val
                        else:
                            nums.append(val)
                    if nums:
                        rows.append({"date_raw": d_raw, "numbers": nums, "fireball": fb})
                return rows

            all_rows = parse_html(h1)

            def fetch_page(p: int) -> list[dict[str, Any]]:
                sess = requests.Session()
                sess.headers.update(HEADERS)
                return parse_html(get_html(sess, f"https://www.mslottery.com/browse-winning-numbers?paged={p}&game={gcode}"))

            if max_p > 1:
                with ThreadPoolExecutor(max_workers=8) as ex:
                    for batch in ex.map(fetch_page, range(2, max_p + 1)):
                        all_rows.extend(batch)

            seen = set()
            dedup = []
            for r in all_rows:
                k = (r["date_raw"], tuple(r["numbers"]))
                if k not in seen:
                    seen.add(k)
                    dedup.append(r)
            out.write_text(json.dumps({"game": gcode, "pages": max_p, "draws": dedup}, ensure_ascii=False), encoding="utf-8")
            print(f"  [OK] {fname:28s} | {len(dedup):6d} draws ({max_p} pages) | {out.stat().st_size:,} B", flush=True)
        else:
            n = len(json.loads(out.read_text(encoding="utf-8")).get("draws", []))
            print(f"  [CACHE] {fname:25s} | {n:6d} draws | {out.stat().st_size:,} B", flush=True)

        manifest.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url=f"https://www.mslottery.com/browse-winning-numbers/?game={gcode}",
                local_path=out,
                license_or_terms="Official Public Draw Results (Mississippi Lottery Corporation)",
                zenodo_tier="public_facts_only",
                notes=f"Consolidated official mslottery.com browse-winning-numbers archive ({gcode}).",
            )
        )


def download_dc_lottery(manifest: list[dict[str, Any]]) -> None:
    print("\n=== 3. DC LOTTERY OFFICIAL ARCHIVE (DC 3, DC 4, DC 5) ===", flush=True)
    dc_games = [
        ("w5_dc_dc_3", "dc_3.json", 10, 1983, "DC Lottery — Official DC 3 Complete History (1983-present)"),
        ("w5_dc_dc_4", "dc_4.json", 11, 1985, "DC Lottery — Official DC 4 Complete History (1985-present)"),
        ("w5_dc_dc_5", "dc_5.json", 12, 2009, "DC Lottery — Official DC 5 Complete History (2009-present)"),
    ]
    end_yr = datetime.date.today().year
    tbody_pat = re.compile(r"<tbody[^>]*>(.*?)</tbody>", re.S)
    tr_pat = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S)
    td_pat = re.compile(r"<td[^>]*>(.*?)</td>", re.S)

    def parse_dc_table(html: str) -> list[dict[str, Any]]:
        tb = tbody_pat.search(html)
        if not tb:
            return []
        rows = []
        for trm in tr_pat.finditer(tb.group(1)):
            tds = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", td)).strip() for td in td_pat.findall(trm.group(1))]
            if len(tds) >= 3:
                rows.append({"date_raw": tds[0], "draw_time": tds[1], "numbers_raw": tds[2]})
        return rows

    for sid, fname, gid, y0, title in dc_games:
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 5000):
            def fetch_year(yr: int) -> list[dict[str, Any]]:
                sess = requests.Session()
                sess.headers.update(HEADERS)
                d_min = f"{yr}-01-01"
                d_max = f"{yr}-12-31"
                base = (
                    f"https://dclottery.com/winning-numbers/past-draw-numbers"
                    f"?game={gid}&drawing_date=custom_range&date%5Bmin%5D={d_min}&date%5Bmax%5D={d_max}"
                )
                rows: list[dict[str, Any]] = []
                page = 0
                while True:
                    html = get_html(sess, f"{base}&page={page}", timeout=30)
                    batch = parse_dc_table(html)
                    if not batch:
                        break
                    rows.extend(batch)
                    # Check if a next page link exists (page=page+1)
                    if f"page={page + 1}" not in html:
                        break
                    page += 1
                    if page > 60:
                        break
                return rows

            years = list(range(y0, end_yr + 1))
            all_rows: list[dict[str, Any]] = []
            with ThreadPoolExecutor(max_workers=8) as ex:
                for batch in ex.map(fetch_year, years):
                    all_rows.extend(batch)

            seen = set()
            dedup = []
            for r in all_rows:
                k = (r["date_raw"], r["draw_time"], r["numbers_raw"])
                if k not in seen:
                    seen.add(k)
                    dedup.append(r)
            out.write_text(json.dumps({"game_id_dc": gid, "years": [y0, end_yr], "draws": dedup}, ensure_ascii=False), encoding="utf-8")
            print(f"  [OK] {fname:28s} | {len(dedup):6d} draws ({y0}-{end_yr}) | {out.stat().st_size:,} B", flush=True)
        else:
            n = len(json.loads(out.read_text(encoding="utf-8")).get("draws", []))
            print(f"  [CACHE] {fname:25s} | {n:6d} draws | {out.stat().st_size:,} B", flush=True)

        manifest.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url=f"https://dclottery.com/winning-numbers/past-draw-numbers?game={gid}",
                local_path=out,
                license_or_terms="Official Public Draw Results (DC Office of Lottery and Gaming)",
                zenodo_tier="public_facts_only",
                notes=f"Consolidated official dclottery.com archive (game={gid}, {y0}-{end_yr}; includes all daily sessions).",
            )
        )


def main() -> None:
    manifest: list[dict[str, Any]] = []
    download_nc_cash_pop(manifest)
    download_mississippi(manifest)
    download_dc_lottery(manifest)

    reg_path = Path(__file__).resolve().parent / "_manifest_nc_ms_dc.json"
    reg_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nNC/MS/DC downloads complete: {len(manifest)} official files saved.", flush=True)


if __name__ == "__main__":
    main()
