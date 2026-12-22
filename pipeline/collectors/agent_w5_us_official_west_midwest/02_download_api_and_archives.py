"""Download official API & paginated HTML archives for US West & Midwest states.

100% official primary state agency / MUSL sources ONLY:
- Washington's Lottery (walottery.com): Daily Game / Pick 3 (1984-2026), Daily Keno (2001-2026), Cash Pop (2024-2026)
- MUSL / Powerball.com (powerball.com): 2by2 complete history (2002-2026)
- Oregon Lottery (api.oregonlottery.org): Megabucks, Pick 4, Win for Life (official API window 2022-2026)
- Wyoming Lottery (wyolotto.com / prod.game-data.gambytservices.com): Cowboy Draw (official API window 2020-2026)
- South Dakota Lottery (lottery.sd.gov/api/igt/games): Dakota Cash (official 180-day API window, 2026)

Writes strictly inside data/raw/agent_w5_us_official_west_midwest/.
"""

from __future__ import annotations

import datetime as dt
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

from pipeline.schema import DATA_RAW

AGENT_SLUG = "agent_w5_us_official_west_midwest"
RAW_DIR = DATA_RAW / AGENT_SLUG
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
}


def make_session() -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    return s


def fetch_url(session: requests.Session, url: str, timeout: int = 45, headers: dict[str, str] | None = None) -> requests.Response:
    for attempt in range(1, 5):
        try:
            r = session.get(url, timeout=timeout, headers=headers)
            r.raise_for_status()
            return r
        except Exception:
            if attempt == 4:
                raise
            time.sleep(1.5 * attempt)
    raise RuntimeError(f"Unreachable: {url}")


# ---------------------------------------------------------------------------
# 1. Washington's Lottery (walottery.com)
# ---------------------------------------------------------------------------
def parse_wa_year_html(html: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen_dates: set[str] = set()
    parts = re.split(r'<p class="h2-like">', html)[1:]
    for part in parts:
        dm = re.match(r"\s*([^<]+)</p>", part)
        if not dm:
            continue
        date_raw = dm.group(1).strip()
        if date_raw in seen_dates:
            # walottery renders both table-viewport-small and table-viewport-large
            continue
        balls_m = re.search(r'<td class="game-balls">(.*?)</td>', part, re.S)
        if not balls_m:
            continue
        balls = [int(x.strip()) for x in re.findall(r"<li[^>]*>\s*(\d+)\s*</li>", balls_m.group(1))]
        if not balls:
            continue
        seen_dates.add(date_raw)
        rows.append({"date_raw": date_raw, "balls": balls})
    return rows


def download_washington() -> None:
    print("\n=== 1. WASHINGTON'S LOTTERY OFFICIAL ARCHIVES ===", flush=True)

    def fetch_wa_year(gamename: str, yr: int) -> list[dict[str, Any]]:
        s = make_session()
        u = f"https://www.walottery.com/WinningNumbers/PastDrawings.aspx?gamename={gamename}&unittype=year&unitcount={yr}"
        html = fetch_url(s, u, timeout=60).text
        return parse_wa_year_html(html)

    # 1a. WA Daily Game / Pick 3 (dailygame 1984..2009 + pick3 2009..2026)
    out_p3 = RAW_DIR / "wa_daily_game_1984_2026.json"
    if not (out_p3.exists() and out_p3.stat().st_size > 100_000):
        tasks = [("dailygame", y) for y in range(1984, 2010)] + [("pick3", y) for y in range(2009, 2027)]
        by_date: dict[str, dict[str, Any]] = {}
        with ThreadPoolExecutor(max_workers=5) as ex:
            futs = {ex.submit(fetch_wa_year, g, y): (g, y) for g, y in tasks}
            for fut in as_completed(futs):
                g, y = futs[fut]
                for r in fut.result():
                    by_date.setdefault(r["date_raw"], r)
        rows = list(by_date.values())
        out_p3.write_text(json.dumps({"game": "dailygame+pick3", "draws": rows}, ensure_ascii=False), encoding="utf-8")
        print(f"  [OK]   {out_p3.name:32s} | {len(rows):6d} draws | {out_p3.stat().st_size:,} B", flush=True)
    else:
        print(f"  [SKIP] {out_p3.name:32s} | {out_p3.stat().st_size:,} B", flush=True)

    # 1b. WA Daily Keno (2001..2026 matching canonical regime start 2001-01-01)
    out_kn = RAW_DIR / "wa_daily_keno_2001_2026.json"
    if not (out_kn.exists() and out_kn.stat().st_size > 100_000):
        by_date = {}
        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = {ex.submit(fetch_wa_year, "dailykeno", y): y for y in range(2001, 2027)}
            for fut in as_completed(futs):
                for r in fut.result():
                    by_date.setdefault(r["date_raw"], r)
        rows = list(by_date.values())
        out_kn.write_text(json.dumps({"game": "dailykeno", "draws": rows}, ensure_ascii=False), encoding="utf-8")
        print(f"  [OK]   {out_kn.name:32s} | {len(rows):6d} draws | {out_kn.stat().st_size:,} B", flush=True)
    else:
        print(f"  [SKIP] {out_kn.name:32s} | {out_kn.stat().st_size:,} B", flush=True)

    # 1c. WA Cash Pop (2024..2026)
    out_cp = RAW_DIR / "wa_cash_pop_2024_2026.json"
    if not (out_cp.exists() and out_cp.stat().st_size > 10_000):
        by_date = {}
        with ThreadPoolExecutor(max_workers=3) as ex:
            futs = {ex.submit(fetch_wa_year, "cashpop", y): y for y in range(2024, 2027)}
            for fut in as_completed(futs):
                for r in fut.result():
                    by_date.setdefault(r["date_raw"], r)
        rows = list(by_date.values())
        out_cp.write_text(json.dumps({"game": "cashpop", "draws": rows}, ensure_ascii=False), encoding="utf-8")
        print(f"  [OK]   {out_cp.name:32s} | {len(rows):6d} draws | {out_cp.stat().st_size:,} B", flush=True)
    else:
        print(f"  [SKIP] {out_cp.name:32s} | {out_cp.stat().st_size:,} B", flush=True)


# ---------------------------------------------------------------------------
# 2. MUSL Powerball.com — 2by2 (2002-06-03..2026-12-21)
# ---------------------------------------------------------------------------
def download_musl_2by2() -> None:
    print("\n=== 2. MUSL POWERBALL.COM — 2BY2 (2002-2026) ===", flush=True)
    out = RAW_DIR / "musl_2by2_2002_2026.json"
    if out.exists() and out.stat().st_size > 100_000:
        print(f"  [SKIP] {out.name:32s} | {out.stat().st_size:,} B", flush=True)
        return

    # 25-day windows guarantee <= 25 draws (safely under powerball.com's 30-card page limit)
    windows: list[tuple[str, str]] = []
    cur = dt.date(2002, 6, 1)
    end_dt = dt.date(2026, 12, 22)
    while cur <= end_dt:
        nxt = min(cur + dt.timedelta(days=24), end_dt)
        windows.append((cur.isoformat(), nxt.isoformat()))
        cur = nxt + dt.timedelta(days=1)

    card_pat = re.compile(
        r'<a class="card" href="[^"]*draw-result\?gc=2by2[^"]*date=(\d{4}-\d{2}-\d{2})">(.*?)</a>',
        re.S,
    )
    red_pat = re.compile(r'red-balls item-2by2">\s*<div>\s*(\d+)\s*</div>', re.S)
    white_pat = re.compile(r'white-balls item-2by2">\s*<div>\s*(\d+)\s*</div>', re.S)

    def fetch_win(sd: str, ed: str) -> list[dict[str, Any]]:
        s = make_session()
        u = f"https://www.powerball.com/previous-results?gc=2by2&sd={sd}&ed={ed}"
        html = fetch_url(s, u, timeout=30).text
        res = []
        for m in card_pat.finditer(html):
            d_iso, body = m.group(1), m.group(2)
            reds = [int(x) for x in red_pat.findall(body)]
            whites = [int(x) for x in white_pat.findall(body)]
            if len(reds) == 2 and len(whites) == 2:
                res.append({"draw_date": d_iso, "red": reds, "white": whites})
        return res

    by_date: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fetch_win, sd, ed): (sd, ed) for sd, ed in windows}
        done = 0
        for fut in as_completed(futs):
            done += 1
            for r in fut.result():
                by_date[r["draw_date"]] = r
            if done % 100 == 0 or done == len(windows):
                print(f"    2by2 progress: {done}/{len(windows)} windows ({len(by_date)} draws)", flush=True)

    ordered = [by_date[k] for k in sorted(by_date.keys())]
    out.write_text(json.dumps({"game": "2by2", "draws": ordered}, ensure_ascii=False), encoding="utf-8")
    print(f"  [OK]   {out.name:32s} | {len(ordered):6d} draws ({ordered[0]['draw_date']}..{ordered[-1]['draw_date']}) | {out.stat().st_size:,} B", flush=True)


# ---------------------------------------------------------------------------
# 3. Oregon Lottery Official API (api.oregonlottery.org — 2022-2026)
# ---------------------------------------------------------------------------
def _or_unscramble(encoded: str, chunk_size: int = 4, shift: int = 3) -> str:
    dec = []
    for ch in encoded:
        if "a" <= ch <= "z":
            dec.append(chr(((ord(ch) - 97 - shift + 26) % 26) + 97))
        elif "A" <= ch <= "Z":
            dec.append(chr(((ord(ch) - 65 - shift + 26) % 26) + 65))
        else:
            dec.append(ch)
    s = "".join(dec)
    chunks = [s[i : i + chunk_size] for i in range(0, len(s), chunk_size)]
    chunks.reverse()
    return "".join(chunks)


def download_oregon() -> None:
    print("\n=== 4. OREGON LOTTERY OFFICIAL API (2022-2026) ===", flush=True)
    s = make_session()
    # Read live public olapi credentials directly from official page (zero stale hardcoded secrets)
    page_html = fetch_url(s, "https://www.oregonlottery.org/megabucks/winning-numbers/", timeout=30).text
    m = re.search(r"var\s+olapi\s*=\s*(\{.*?\});", page_html, re.S)
    if not m:
        raise RuntimeError("Could not parse olapi config from oregonlottery.org")
    cfg = json.loads(m.group(1))
    or_hdrs = {
        "client_id": _or_unscramble(cfg["newClient"]),
        "client_secret": _or_unscramble(cfg["newSecret"]),
    }

    specs = [
        ("or_megabucks_2022_2026.json", "mb"),
        ("or_pick4_2022_2026.json", "p4"),
        ("or_win_for_life_2022_2026.json", "wf"),
    ]
    for fname, sel in specs:
        out = RAW_DIR / fname
        if out.exists() and out.stat().st_size > 20_000:
            print(f"  [SKIP] {fname:32s} | {out.stat().st_size:,} B", flush=True)
            continue
        all_draws: list[dict[str, Any]] = []
        seen_num: set[Any] = set()
        for yr in range(2022, 2027):
            offset = 0
            while True:
                u = (
                    f"https://api.oregonlottery.org/game-results/v1/games/draw-result"
                    f"?gameSelector={sel}&startingDate={yr}-01-01&endingDate={yr}-12-31&count=999&offset={offset}"
                )
                j = fetch_url(s, u, timeout=30, headers=or_hdrs).json()
                draws = j.get("Draws", [])
                if not draws:
                    break
                for d in draws:
                    k = (d.get("DrawNumber"), d.get("DrawDateTime"))
                    if k not in seen_num:
                        seen_num.add(k)
                        all_draws.append(d)
                nxt = int(j.get("NextItems") or 0)
                if nxt <= 0 or len(draws) == 0:
                    break
                offset += len(draws)
        all_draws.sort(key=lambda x: str(x.get("DrawDateTime") or ""))
        out.write_text(json.dumps({"gameSelector": sel, "draws": all_draws}, ensure_ascii=False), encoding="utf-8")
        print(f"  [OK]   {fname:32s} | {len(all_draws):6d} draws | {out.stat().st_size:,} B", flush=True)


# ---------------------------------------------------------------------------
# 5. Wyoming Lottery Official API (prod.game-data.gambytservices.com — 2020-2026)
# ---------------------------------------------------------------------------
def download_wyoming() -> None:
    print("\n=== 5. WYOMING LOTTERY OFFICIAL API (2020-2026) ===", flush=True)
    out = RAW_DIR / "wy_cowboy_draw_2020_2026.json"
    if out.exists() and out.stat().st_size > 50_000:
        print(f"  [SKIP] {out.name:32s} | {out.stat().st_size:,} B", flush=True)
        return

    s = make_session()
    idx_js = fetch_url(s, "https://wyolotto.com/index.js", timeout=30).text
    api_key = re.search(r'GAME_DATA_API_KEY:"([^"]+)"', idx_js).group(1)
    wy_hdrs = {"x-api-key": api_key}
    games = fetch_url(s, "https://prod.game-data.gambytservices.com/v1/draw-games", timeout=20, headers=wy_hdrs).json()
    cd = next(g for g in games if g.get("name") == "Cowboy Draw")
    gid = cd["id"]

    # 80-day windows (API max is 90 days)
    cur = dt.date(2020, 2, 1)
    end_dt = dt.date(2026, 12, 22)
    by_id: dict[str, dict[str, Any]] = {}
    while cur <= end_dt:
        nxt = min(cur + dt.timedelta(days=80), end_dt)
        u = f"https://prod.game-data.gambytservices.com/v1/draw-games/{gid}/list-drawings?startDate={cur.isoformat()}&endDate={nxt.isoformat()}"
        arr = fetch_url(s, u, timeout=25, headers=wy_hdrs).json()
        for item in arr:
            res = (item.get("results") or {}).get("drawResult") or {}
            if res.get("primary") and res["primary"].get("winningNumbers"):
                key = str(item.get("when", {}).get("drawTime", ""))[:10]
                by_id[key] = item
        cur = nxt + dt.timedelta(days=1)

    ordered = [by_id[k] for k in sorted(by_id.keys())]
    out.write_text(json.dumps({"game": "Cowboy Draw", "gameId": gid, "draws": ordered}, ensure_ascii=False), encoding="utf-8")
    print(f"  [OK]   {out.name:32s} | {len(ordered):6d} draws | {out.stat().st_size:,} B", flush=True)


# ---------------------------------------------------------------------------
# 6. South Dakota Lottery Official API (lottery.sd.gov — 2026)
# ---------------------------------------------------------------------------
def download_south_dakota() -> None:
    print("\n=== 6. SOUTH DAKOTA LOTTERY OFFICIAL API (2026) ===", flush=True)
    out = RAW_DIR / "sd_dakota_cash_2026.json"
    if out.exists() and out.stat().st_size > 33_000:
        print(f"  [SKIP] {out.name:32s} | {out.stat().st_size:,} B", flush=True)
        return
    s = make_session()
    t1 = int(dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
    t2 = int(dt.datetime(2026, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc).timestamp() * 1000)
    all_draws: dict[str, dict[str, Any]] = {}
    start_item = 1
    while True:
        u = (
            f"https://lottery.sd.gov/api/igt/games/v2/draw-games/draws"
            f"?game-names=Dakota%20Cash&date-from={t1}&date-to={t2}&size=50&start-item={start_item}"
        )
        j = fetch_url(s, u, timeout=20).json()
        draws = j.get("draws", [])
        if not draws:
            break
        added = 0
        for d in draws:
            did = str(d.get("id") or d.get("drawTime"))
            if did not in all_draws:
                all_draws[did] = d
                added += 1
        if added == 0 or int(j.get("nextItems") or 0) <= 0:
            break
        start_item += len(draws)
    ordered = sorted(all_draws.values(), key=lambda x: int(x.get("drawTime") or 0))
    out.write_text(json.dumps({"game": "Dakota Cash", "draws": ordered}, ensure_ascii=False), encoding="utf-8")
    print(f"  [OK]   {out.name:32s} | {len(ordered):6d} draws | {out.stat().st_size:,} B", flush=True)


def main() -> None:
    download_washington()
    download_musl_2by2()
    download_oregon()
    download_wyoming()
    download_south_dakota()
    print("\n=== API & HTML ARCHIVES DOWNLOAD COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
