"""Download complete official Delaware Lottery history via delottery.com Search-Winners.

Covers all 4 Delaware games cleanly from launch through present:
- Play 3 (Day & Night, li-sun / li-moon badges)
- Play 4 (Day & Night, li-sun / li-moon badges)
- Play 5 (Day & Night, li-sun / li-moon badges)
- Multi-Win Lotto (2005-present)

Strictly verifies returned row year == requested year (since out-of-range years fall back to current year).
"""

from __future__ import annotations

import datetime
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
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

TR_PAT = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S)
DATE_PAT = re.compile(r'data-label="Date">\s*(\d{2}/\d{2}/\d{2})\s*<')
BALL_PAT = re.compile(r"<li[^>]*>\s*(\d{1,2})\s*</li>")


def fetch_html(sess: requests.Session, url: str) -> str:
    for attempt in range(1, 5):
        try:
            r = sess.get(url, timeout=25)
            r.raise_for_status()
            return r.text
        except Exception:
            if attempt == 4:
                raise
            time.sleep(1.0 * attempt)
    raise RuntimeError("unreachable")


def parse_de_month(html: str, expected_year: int, expected_month: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    yy_exp = expected_year % 100
    for trm in TR_PAT.finditer(html):
        tr = trm.group(1)
        dm = DATE_PAT.search(tr)
        if not dm:
            continue
        mm_s, dd_s, yy_s = dm.group(1).split("/")
        if int(yy_s) != yy_exp or int(mm_s) != expected_month:
            continue
        iso = f"{expected_year:04d}-{int(mm_s):02d}-{int(dd_s):02d}"
        nums = [int(x) for x in BALL_PAT.findall(tr)]
        if not nums:
            continue
        sess_name = ""
        if "li-sun" in tr:
            sess_name = "day"
        elif "li-moon" in tr:
            sess_name = "night"
        rows.append({"draw_date": iso, "session": sess_name, "numbers": nums})
    return rows


def find_earliest_year(gcode: str, y_lo: int, y_hi: int) -> int:
    sess = requests.Session()
    sess.headers.update(HEADERS)
    # Linear probe by 2-year steps from y_lo upward, then refine by 1
    for yr in range(y_lo, y_hi + 1):
        # Check Dec of yr (since games may launch mid-year)
        html = fetch_html(sess, f"https://www.delottery.com/Winning-Numbers/Search-Winners/{yr}/12/{gcode}")
        if parse_de_month(html, yr, 12):
            return yr
    return y_hi


def main() -> None:
    manifest: list[dict[str, Any]] = []
    end_yr = datetime.date.today().year
    end_mo = datetime.date.today().month

    games = [
        ("w5_de_play_3", "de_play_3.json", "Play3", 1975, "Delaware Lottery — Official Play 3 Complete Archive"),
        ("w5_de_play_4", "de_play_4.json", "Play4", 1979, "Delaware Lottery — Official Play 4 Complete Archive"),
        ("w5_de_play_5", "de_play_5.json", "Play5", 2024, "Delaware Lottery — Official Play 5 Complete Archive"),
        ("w5_de_multi_win_lotto", "de_multi_win_lotto.json", "MultiWin", 2005, "Delaware Lottery — Official Multi-Win Lotto Complete Archive"),
    ]

    for sid, fname, gcode, probe_lo, title in games:
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 2000):
            y0 = find_earliest_year(gcode, probe_lo, end_yr)
            ym_list = [
                (yr, mo)
                for yr in range(y0, end_yr + 1)
                for mo in range(1, 13)
                if (yr, mo) <= (end_yr, end_mo)
            ]
            print(f"  DE {gcode:9s}: earliest_year={y0}, fetching {len(ym_list)} months...", flush=True)

            def worker(ym: tuple[int, int]) -> list[dict[str, Any]]:
                yr, mo = ym
                sess = requests.Session()
                sess.headers.update(HEADERS)
                u = f"https://www.delottery.com/Winning-Numbers/Search-Winners/{yr}/{mo:02d}/{gcode}"
                return parse_de_month(fetch_html(sess, u), yr, mo)

            all_rows: list[dict[str, Any]] = []
            with ThreadPoolExecutor(max_workers=10) as ex:
                for batch in ex.map(worker, ym_list):
                    all_rows.extend(batch)

            seen = set()
            dedup = []
            for r in all_rows:
                k = (r["draw_date"], r["session"], tuple(r["numbers"]))
                if k not in seen:
                    seen.add(k)
                    dedup.append(r)
            dedup.sort(key=lambda x: (x["draw_date"], x["session"]))
            first_d = dedup[0]["draw_date"] if dedup else None
            last_d = dedup[-1]["draw_date"] if dedup else None
            out.write_text(json.dumps({"game": gcode, "draws": dedup}, ensure_ascii=False), encoding="utf-8")
            print(f"  [OK] {fname:28s} | {len(dedup):6d} draws ({first_d}..{last_d}) | {out.stat().st_size:,} B", flush=True)
        else:
            d = json.loads(out.read_text(encoding="utf-8")).get("draws", [])
            print(f"  [CACHE] {fname:25s} | {len(d):6d} draws | {out.stat().st_size:,} B", flush=True)

        manifest.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url=f"https://www.delottery.com/Winning-Numbers/Search-Winners/{end_yr}/{end_mo:02d}/{gcode}",
                local_path=out,
                license_or_terms="Official Public Draw Results (Delaware State Lottery)",
                zenodo_tier="public_facts_only",
                notes=f"Consolidated official delottery.com/Winning-Numbers/Search-Winners monthly archive ({gcode}).",
            )
        )

    reg_path = Path(__file__).resolve().parent / "_manifest_delaware.json"
    reg_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nDelaware downloads complete: {len(manifest)} official files saved.", flush=True)


if __name__ == "__main__":
    main()
