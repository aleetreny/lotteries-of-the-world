"""Discover exact available archive years and sample data-ball structures
on LotteryCorner for all candidate Wave-4 US state lottery slugs.
"""

from __future__ import annotations

import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,*/*",
    "Accept-Encoding": "gzip, deflate",
}

_TL = threading.local()


def get_session() -> requests.Session:
    s = getattr(_TL, "s", None)
    if s is None:
        s = requests.Session()
        s.headers.update(HEADERS)
        _TL.s = s
    return s


SLUGS: list[str] = [
    # --- 19 MISSING US JURISDICTIONS ---
    # AR
    "ar/natural-state-jackpot", "ar/lotto",
    "ar/cash-3-evening", "ar/cash-3-midday",
    "ar/cash-4-evening", "ar/cash-4-midday",
    # DC
    "dc/dc-2-evening", "dc/dc-2-midday",
    "dc/dc-3-evening", "dc/dc-3-midday",
    "dc/dc-4-evening", "dc/dc-4-midday",
    "dc/dc-5-evening", "dc/dc-5-midday",
    # ID
    "id/idaho-cash", "id/weekly-grand", "id/5-star-draw",
    "id/pick-3-day", "id/pick-3-night",
    "id/pick-4-day", "id/pick-4-night",
    # IA
    "ia/pick-3-evening", "ia/pick-3-midday",
    "ia/pick-4-evening", "ia/pick-4-midday",
    # KS
    "ks/super-cash", "ks/pick-3", "ks/pick-3-evening",
    # ME (state-exclusive Cash Pop)
    "me/cash-pop-early-bird", "me/cash-pop-brunch", "me/cash-pop-matinee",
    "me/cash-pop-supper-time", "me/cash-pop-night-owl",
    # MS
    "ms/match-5",
    "ms/cash-3-evening", "ms/cash-3-midday",
    "ms/cash-4-evening", "ms/cash-4-midday",
    "ms/cash-pop-midday", "ms/cash-pop-evening",
    # MT
    "mt/montana-cash", "mt/big-sky-bonus",
    # NE
    "ne/pick-5", "ne/pick-3", "ne/pick-4", "ne/myday",
    # NH (Tri-State Megabucks + Pick 3 + Pick 4 hosted in Concord, NH)
    "nh/tri-state-megabucks-plus", "nh/tri-state-megabucks",
    "nh/tri-state-pick-3-day", "nh/tri-state-pick-3-evening",
    "nh/tri-state-pick-4-day", "nh/tri-state-pick-4-evening",
    # NM
    "nm/road-runner-cash",
    "nm/pick-3-plus-day", "nm/pick-3-plus-evening",
    "nm/pick-4-plus-day", "nm/pick-4-plus-evening",
    # ND (2by2 attributed once to ND; KS/NE/WY have own exclusive games)
    "nd/2by2",
    # OK
    "ok/cash-5", "ok/pick-3",
    # RI
    "ri/wild-money", "ri/numbers-game-evening", "ri/numbers-game-midday",
    # SD
    "sd/dakota-cash",
    # TN
    "tn/tennessee-cash", "tn/daily-tennessee-jackpot",
    "tn/cash-3-morning", "tn/cash-3-midday", "tn/cash-3-evening",
    "tn/cash-4-morning", "tn/cash-4-midday", "tn/cash-4-evening",
    # VT (Tri-State Gimme 5 attributed once to VT)
    "vt/gimme-5",
    # WV
    "wv/cash-25", "wv/daily-3", "wv/daily-4",
    # WY
    "wy/cowboy-draw",

    # --- MUSL MULTI-STATE (attributed once to us_musl_powerball) ---
    "ks/lotto-america", "ok/hot-lotto", "mt/wild-card-2",

    # --- EXISTING US STATES: BRAND-NEW HIGH-VOLUME MISSING GAMES ONLY ---
    # MI
    "mi/daily-3-evening", "mi/daily-3-midday",
    "mi/daily-4-evening", "mi/daily-4-midday",
    "mi/keno", "mi/poker-lotto",
    # WA
    "wa/daily-game", "wa/daily-keno", "wa/cash-pop",
    # CT
    "ct/play3-day", "ct/play3-night",
    "ct/play4-day", "ct/play4-night",
    # DE
    "de/play-3-day", "de/play-3-night",
    "de/play-4-day", "de/play-4-night",
    "de/play-5-day", "de/play-5",
    # KY
    "ky/pick-3-evening", "ky/pick-3-midday",
    "ky/pick-4-evening", "ky/pick-4-midday",
    # LA
    "la/pick-3", "la/pick-4", "la/pick-5",
    # MO
    "mo/pick-3-evening", "mo/pick-3-midday",
    "mo/pick-4-evening", "mo/pick-4-midday",
    "mo/mo-millions",
    # SC
    "sc/pick-3-evening", "sc/pick-3-midday",
    "sc/pick-4-evening", "sc/pick-4-midday",
    # WI
    "wi/pick-3-evening", "wi/pick-3-midday",
    "wi/pick-4-evening", "wi/pick-4-midday",
    # OR
    "or/pick-4-1pm", "or/pick-4-4pm", "or/pick-4-7pm", "or/pick-4-10pm",
    # OH
    "oh/pick-5-evening", "oh/pick-5-midday",
    # MD
    "md/pick-5-evening", "md/pick-5-midday",
    # GA
    "ga/georgia-five-evening", "ga/georgia-five-midday",
    # AZ
    "az/pick-3-evening", "az/pick-3-midday",
    "az/pick-4-evening", "az/pick-4-midday",
    # CO
    "co/pick-3", "co/pick-3-midday",
    # IN
    "in/quick-draw-evening", "in/quick-draw-midday",
    # FL (Cash Pop)
    "fl/cash-pop-morning", "fl/cash-pop-matinee", "fl/cash-pop-afternoon",
    "fl/cash-pop-evening", "fl/cash-pop-late-night",
    # NC (Cash Pop)
    "nc/cash-pop-morning-buzz", "nc/cash-pop-lunch-rush", "nc/cash-pop-clock-out-cash",
    "nc/cash-pop-primetime-pop", "nc/cash-pop-midnight-money",
]


def probe_slug(slug: str) -> dict[str, Any]:
    s = get_session()
    time.sleep(0.1)
    url = f"https://www.lotterycorner.com/{slug}"
    try:
        r = s.get(url, timeout=20)
        html = r.text
        # Also if retired, try /2015
        if r.status_code != 200 or "lgh-row" not in html:
            r2 = s.get(f"{url}/2015", timeout=20)
            if r2.status_code == 200 and "lgh-row" in r2.text:
                html = r2.text
                r = r2
        # Extract all archive year links matching /{slug}/YYYY
        years = sorted({int(y) for y in re.findall(rf'/{re.escape(slug)}/(\d{{4}})', html)})
        # Extract first sample row's data-ball tuples
        sample = []
        parts = re.split(r'<li class="lgh-row"[^>]*>', html)[1:3]
        for raw_block in parts:
            end_idx = raw_block.find("</ul></div></div>")
            block = raw_block[: end_idx + 17] if end_idx != -1 else raw_block[:2500]
            tm = re.search(r'<time[^>]*dateTime="(\d{4}-\d{2}-\d{2})"', block, re.I)
            balls = re.findall(
                r'<li[^>]*data-ball="([^"]*)"[^>]*>\s*(?:<span[^>]*>)?\s*([^<]+?)\s*(?:</span>)?\s*</li>',
                block,
                re.S | re.I,
            )
            sample.append({
                "date": tm.group(1) if tm else None,
                "balls": [(bt.strip(), v.strip()) for bt, v in balls],
            })
        return {
            "slug": slug,
            "status": r.status_code,
            "min_year": min(years) if years else None,
            "max_year": max(years) if years else None,
            "n_years": len(years),
            "sample": sample[:1],
        }
    except Exception as e:
        return {"slug": slug, "status": -1, "error": str(e)}


def main() -> None:
    t0 = time.time()
    results = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(probe_slug, sl): sl for sl in SLUGS}
        for fut in as_completed(futs):
            results.append(fut.result())
    by_slug = {r["slug"]: r for r in results}
    out_path = Path("data/raw/agent_w4_all_50_us_states_complete/_discovery.json")
    out_path.write_text(json.dumps([by_slug[s] for s in SLUGS], indent=2), encoding="utf-8")
    for s in SLUGS:
        r = by_slug[s]
        samp = r.get("sample", [])
        bstr = str(samp[0]["balls"]) if samp else "NONE"
        dstr = samp[0]["date"] if samp else ""
        print(
            f"{s:32s} | st={r.get('status'):3} | yrs={str(r.get('min_year')):4s}..{str(r.get('max_year')):4s} "
            f"({r.get('n_years',0):2d}) | {dstr:10s} | {bstr[:90]}"
        )
    print(f"\nDone {len(SLUGS)} slugs in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
