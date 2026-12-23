"""Download official bulk CSV/XLSX/HTML state lottery archives (West & Midwest).

100% official primary state agency sources ONLY:
- Colorado Lottery (coloradolottery.com): official XLSX full history (Lotto+, Cash 5, Pick 3)
- New Mexico Lottery (nmlotterydynamic.sks.com): official CSV full history (Roadrunner Cash, Pick 3/Plus, Pick 4/Plus, Lotto America)
- Idaho Lottery (idaholottery.com): official HTML full history (Idaho Cash, Pick 3, Pick 4)
- Michigan Lottery (api.michiganlottery.com): official CSV full history (Lotto 47, Fantasy 5, Daily 3, Daily 4, Daily Keno)
- Wisconsin Lottery (wilottery.com): official CSV full history (Megabucks, SuperCash!, Badger 5, All or Nothing, Pick 3, Pick 4)
- Ohio Lottery (api-solutions.ohiolottery.com): official Annual CSV Exports 2000-2026 (Pick 3, Pick 4, Pick 5, Classic Lotto, Rolling Cash 5)

Writes strictly inside data/raw/agent_w5_us_official_west_midwest/.
"""

from __future__ import annotations

import csv
import io
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path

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


def fetch_bytes(session: requests.Session, url: str, timeout: int = 45, headers: dict[str, str] | None = None) -> bytes:
    for attempt in range(1, 5):
        try:
            r = session.get(url, timeout=timeout, headers=headers)
            r.raise_for_status()
            return r.content
        except Exception as exc:
            if attempt == 4:
                raise
            time.sleep(1.5 * attempt)
    raise RuntimeError(f"Unreachable for {url}")


def download_colorado() -> None:
    print("\n=== 1. COLORADO LOTTERY OFFICIAL XLSX ARCHIVES ===", flush=True)
    s = make_session()
    specs = [
        ("co_lotto.xlsx", "https://www.coloradolottery.com/en/player-tools/winning-history/?game=lotto&timeframe=sincestart&xlsx=1"),
        ("co_cash5.xlsx", "https://www.coloradolottery.com/en/player-tools/winning-history/?game=cash5&timeframe=sincestart&xlsx=1"),
        ("co_pick3.xlsx", "https://www.coloradolottery.com/en/player-tools/winning-history/?game=pick3&timeframe=sincestart&xlsx=1"),
    ]
    for fname, url in specs:
        out = RAW_DIR / fname
        if out.exists() and out.stat().st_size > 10_000:
            print(f"  [SKIP] {fname:26s} | {out.stat().st_size:,} B", flush=True)
            continue
        data = fetch_bytes(s, url, timeout=90)
        if data[:2] != b"PK":
            raise RuntimeError(f"CO {fname} did not return XLSX zip magic bytes (got {data[:20]!r})")
        out.write_bytes(data)
        print(f"  [OK]   {fname:26s} | {len(data):,} B", flush=True)


def download_new_mexico() -> None:
    print("\n=== 2. NEW MEXICO LOTTERY OFFICIAL CSV ARCHIVES ===", flush=True)
    s = make_session()
    base = "https://nmlotterydynamic.sks.com/rts/games/pastdrawings/csv/"
    specs = [
        ("nm_roadrunnercash.csv", f"{base}?game=roadrunnercash&starty=1998&startm=1&startd=1&endy=2026&endm=12&endd=31&sort=numerical"),
        ("nm_pick3.csv", f"{base}?game=pick3&starty=2000&startm=1&startd=1&endy=2021&endm=6&endd=30&sort=numerical"),
        ("nm_pick3plus.csv", f"{base}?game=pick3plus&starty=2021&startm=6&startd=1&endy=2026&endm=12&endd=31&sort=numerical"),
        ("nm_pick4.csv", f"{base}?game=pick4&starty=2019&startm=1&startd=1&endy=2021&endm=6&endd=30&sort=numerical"),
        ("nm_pick4plus.csv", f"{base}?game=pick4plus&starty=2021&startm=6&startd=1&endy=2026&endm=12&endd=31&sort=numerical"),
        ("nm_lottoamerica.csv", f"{base}?game=lottoamerica&starty=2017&startm=11&startd=1&endy=2026&endm=12&endd=31&sort=numerical"),
        ("nm_hotlotto.csv", f"{base}?game=hotlotto&starty=2002&startm=1&startd=1&endy=2026&endm=12&endd=31&sort=numerical"),
    ]
    for fname, url in specs:
        out = RAW_DIR / fname
        if out.exists() and out.stat().st_size > 10_000:
            print(f"  [SKIP] {fname:26s} | {out.stat().st_size:,} B", flush=True)
            continue
        data = b""
        for attempt in range(1, 5):
            data = fetch_bytes(s, url, timeout=45)
            text = data.decode("utf-8", errors="replace")
            if text.lstrip().startswith("Game,Draw") and len(text.splitlines()) > 100:
                break
            time.sleep(2.0 * attempt)
        text = data.decode("utf-8", errors="replace")
        if not text.lstrip().startswith("Game,Draw") or len(text.splitlines()) <= 100:
            raise RuntimeError(f"NM {fname} incomplete response ({len(data)} B): {text[:120]!r}")
        out.write_bytes(data)
        n_lines = len(text.splitlines()) - 1
        print(f"  [OK]   {fname:26s} | {len(data):,} B | {n_lines:,} rows", flush=True)


def download_idaho() -> None:
    print("\n=== 3. IDAHO LOTTERY OFFICIAL HTML ARCHIVES ===", flush=True)
    s = make_session()
    specs = [
        ("id_idaho_cash.html", "https://www.idaholottery.com/drawgame/history/idaho-cash"),
        ("id_pick_3.html", "https://www.idaholottery.com/drawgame/history/pick-3"),
        ("id_pick_4.html", "https://www.idaholottery.com/drawgame/history/pick-4"),
    ]
    for fname, url in specs:
        out = RAW_DIR / fname
        if out.exists() and out.stat().st_size > 100_000:
            print(f"  [SKIP] {fname:26s} | {out.stat().st_size:,} B", flush=True)
            continue
        data = fetch_bytes(s, url, timeout=60)
        if b"<tr" not in data:
            raise RuntimeError(f"ID {fname} missing HTML table rows")
        out.write_bytes(data)
        print(f"  [OK]   {fname:26s} | {len(data):,} B", flush=True)


def download_michigan() -> None:
    print("\n=== 4. MICHIGAN LOTTERY OFFICIAL CSV ARCHIVES ===", flush=True)
    # Chunked by multi-year windows to stay safely below MI's server-side row cap,
    # then merged with canonical header and deduplicated into one clean official CSV per game.
    specs = [
        ("mi_classic_lotto_47.csv", "classic-lotto-47", 2005, 2026, 22),
        ("mi_fantasy_5.csv", "fantasy-5", 2004, 2026, 4),
        ("mi_daily_3.csv", "daily-3", 1984, 2026, 3),
        ("mi_daily_4.csv", "daily-4", 1984, 2026, 3),
        ("mi_daily_keno.csv", "daily-keno", 2001, 2026, 4),
    ]

    def fetch_mi_chunk(slug: str, y0: int, y1: int) -> list[list[str]]:
        s = make_session()
        u = f"https://api.michiganlottery.com/rest/v1/past-results/csv?slug={slug}&startDate={y0}-01-01&endDate={y1}-12-31"
        raw = fetch_bytes(s, u, timeout=45).decode("utf-8-sig", errors="replace")
        reader = list(csv.reader(io.StringIO(raw)))
        if not reader or not reader[0] or reader[0][0].strip() != "Draw":
            raise RuntimeError(f"MI {slug} {y0}-{y1} unexpected CSV header: {reader[:1]}")
        return reader[1:]

    for fname, slug, y_start, y_end, step in specs:
        out = RAW_DIR / fname
        if out.exists() and out.stat().st_size > 10_000:
            print(f"  [SKIP] {fname:26s} | {out.stat().st_size:,} B", flush=True)
            continue
        windows = [(y, min(y + step - 1, y_end)) for y in range(y_start, y_end + 1, step)]
        all_rows: dict[str, list[str]] = {}
        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = {ex.submit(fetch_mi_chunk, slug, y0, y1): (y0, y1) for y0, y1 in windows}
            for fut in as_completed(futs):
                chunk_rows = fut.result()
                for row in chunk_rows:
                    if len(row) < 2 or not row[0].strip():
                        continue
                    draw_key = row[0].strip()
                    sec = row[2].strip() if len(row) > 2 else ""
                    if draw_key not in all_rows:
                        all_rows[draw_key] = [draw_key, row[1].strip(), sec]
        ordered = [all_rows[k] for k in sorted(all_rows.keys(), reverse=True)]
        with out.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Draw", "Winning Numbers", "Secondary Winning Numbers"])
            w.writerows(ordered)
        print(f"  [OK]   {fname:26s} | {out.stat().st_size:,} B | {len(ordered):,} rows", flush=True)


def download_wisconsin() -> None:
    print("\n=== 5. WISCONSIN LOTTERY OFFICIAL CSV ARCHIVES ===", flush=True)
    specs = [
        ("wi_megabucks.csv", "megabucks", 1992, 2026, 3),
        ("wi_supercash.csv", "supercash", 1991, 2026, 2),
        ("wi_badger_5.csv", "badger-5", 2003, 2026, 2),
        ("wi_all_or_nothing.csv", "all-or-nothing", 2019, 2026, 1),
        ("wi_pick_3.csv", "pick-3", 1992, 2026, 2),
        ("wi_pick_4.csv", "pick-4", 1997, 2026, 2),
    ]

    def fetch_wi_chunk(slug: str, y0: int, y1: int) -> tuple[list[str], list[list[str]]]:
        s = make_session()
        u = (
            f"https://wilottery.com/winners/draw-history?csv=1&game={slug}"
            f"&start=01/01/{y0}&end=12/31/{y1}&dir=numerical"
        )
        raw = fetch_bytes(s, u, timeout=60).decode("utf-8-sig", errors="replace")
        rows = list(csv.reader(io.StringIO(raw)))
        if len(rows) < 2 or "Wisconsin Lottery" not in rows[0][0]:
            raise RuntimeError(f"WI {slug} {y0}-{y1} unexpected CSV: {rows[:2]}")
        return rows[1], rows[2:]

    for fname, slug, y_start, y_end, step in specs:
        out = RAW_DIR / fname
        if out.exists() and out.stat().st_size > 10_000:
            print(f"  [SKIP] {fname:26s} | {out.stat().st_size:,} B", flush=True)
            continue
        windows = [(y, min(y + step - 1, y_end)) for y in range(y_start, y_end + 1, step)]
        best_header: list[str] = []
        seen_rows: dict[tuple[str, ...], list[str]] = {}
        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = {ex.submit(fetch_wi_chunk, slug, y0, y1): (y0, y1) for y0, y1 in windows}
            for fut in as_completed(futs):
                hdr, data_rows = fut.result()
                if len(hdr) > len(best_header):
                    best_header = hdr
                for row in data_rows:
                    if not row or not row[0].strip():
                        continue
                    # Key by date + session (if present) + numbers
                    k = tuple(c.strip() for c in row)
                    seen_rows[k] = [c.strip() for c in row]
        # Sort chronologically descending by Draw Date (col 0) and session (col 1 if Midday/Evening)
        ordered = sorted(seen_rows.values(), key=lambda r: (r[0], r[1] if len(r) > 1 else ""), reverse=True)
        with out.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow([f"Wisconsin Lottery - {slug} Winning Numbers (Consolidated Official CSV)"])
            w.writerow(best_header)
            w.writerows(ordered)
        print(f"  [OK]   {fname:26s} | {out.stat().st_size:,} B | {len(ordered):,} rows", flush=True)


def download_ohio() -> None:
    print("\n=== 6. OHIO LOTTERY OFFICIAL ANNUAL CSV EXPORTS (2000-2026) ===", flush=True)
    s = make_session()
    # Read external credentials from environment (zero embedded credentials in repository code).
    # Users authorized to query ohiolottery.com must supply OH_LOTTERY_GUEST_USER and OH_LOTTERY_GUEST_PASSWORD.
    oh_user = os.environ.get("OH_LOTTERY_GUEST_USER", "").strip()
    oh_pass = os.environ.get("OH_LOTTERY_GUEST_PASSWORD", "").strip()
    if not oh_user or not oh_pass:
        raise RuntimeError(
            "OH_LOTTERY_GUEST_USER and OH_LOTTERY_GUEST_PASSWORD environment variables are required "
            "to download fresh Ohio Lottery annual exports (not needed for staging-only database rebuilds)."
        )
    rlog = s.post(
        "https://authapi-solutions.ohiolottery.com/1.0/Authentication/Login",
        json={"userName": oh_user, "password": oh_pass},
        headers={"Content-Type": "application/json-patch+json"},
        timeout=20,
    )
    rlog.raise_for_status()
    token = rlog.json()["data"]["token"]
    auth_hdrs = {"Authorization": f"Bearer {token}"}

    oh_dir = RAW_DIR / "oh_annual"
    oh_dir.mkdir(parents=True, exist_ok=True)
    for yr in range(2000, 2027):
        out = oh_dir / f"oh_winning_numbers_{yr}.csv"
        if out.exists() and out.stat().st_size > 15_000:
            continue
        url = f"https://api-solutions.ohiolottery.com/1.0/Games/DrawGame/GetAnnualExport?year={yr}"
        data = fetch_bytes(s, url, timeout=30, headers=auth_hdrs)
        text = data.decode("utf-8-sig", errors="replace")
        if "Day - Draw" not in text[:120]:
            raise RuntimeError(f"OH {yr} unexpected CSV header: {text[:120]!r}")
        out.write_bytes(data)
        print(f"  [OK]   oh_annual/oh_winning_numbers_{yr}.csv | {len(data):,} B", flush=True)


def main() -> None:
    download_colorado()
    download_new_mexico()
    download_idaho()
    download_michigan()
    download_wisconsin()
    download_ohio()
    print("\n=== BULK EXPORTS DOWNLOAD COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
