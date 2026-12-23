"""Download direct official US East & South state lottery archives.

Covers 100% official primary endpoints:
- Florida Lottery: Cash Pop official PDF archive (files.floridalottery.com)
- Louisiana Lottery: Official single-file CSV archives for Easy 5, Lotto, Pick 3, Pick 4, Pick 5
- Connecticut Lottery: Official JSON API (ctlottery.org/api/winning-numbers, 2021-07 to present)
- Maine State Lottery: Official Cash Pop HTML history (mainelottery.com)
- Vermont Lottery (Tri-State): Official complete historical POST archives for Gimme 5, Megabucks, Pick 3, Pick 4
- Rhode Island Lottery: Official ConvenienceCloud JSON API (2025-12 to present)
- Delaware Lottery: Official 1994-2014 PDFs + 2015-2026 Excel archives + Dec 2026 web tables
"""

from __future__ import annotations

import datetime
import json
import os
import re
import subprocess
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
    "Accept": "*/*",
}


def make_session(extra_headers: dict[str, str] | None = None) -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    if extra_headers:
        s.headers.update(extra_headers)
    return s


def fetch_bytes(session: requests.Session, url: str, timeout: int = 45, min_bytes: int = 20) -> bytes:
    for attempt in range(1, 4):
        try:
            r = session.get(url, timeout=timeout)
            r.raise_for_status()
            if len(r.content) < min_bytes:
                raise ValueError(f"Empty/tiny response ({len(r.content)} B) from {url}")
            return r.content
        except Exception:
            if attempt == 3:
                raise
            time.sleep(1.5 * attempt)
    raise RuntimeError("unreachable")


def download_fl_cash_pop(manifest: list[dict[str, Any]]) -> None:
    print("\n=== 1. FLORIDA CASH POP OFFICIAL PDF ===", flush=True)
    url = "https://files.floridalottery.com/exptkt/cash-pop_winning-numbers-history.pdf"
    out = RAW_DIR / "fl_cash_pop.pdf"
    if not (out.exists() and out.stat().st_size > 10_000):
        subprocess.run(["curl", "-sSL", "-m", "45", "-o", str(out), url], check=True)
    if out.read_bytes()[:5] != b"%PDF-":
        out.unlink(missing_ok=True)
        raise RuntimeError("FL Cash Pop download is not a valid PDF")
    print(f"  [OK] {out.name:36s} | {out.stat().st_size:,} B", flush=True)
    manifest.append(
        build_source_entry(
            source_id="w5_fl_cash_pop",
            agent_slug=AGENT_SLUG,
            title="Florida Lottery — Official Cash Pop Winning Numbers History PDF (2022-present)",
            url=url,
            local_path=out,
            license_or_terms="Official Public Draw Results (Florida Lottery State Agency Records)",
            zenodo_tier="public_facts_only",
            notes="Official Florida Lottery live PDF archive for Cash Pop (Morning/Matinee/Afternoon/Evening/Late Night).",
        )
    )


def download_louisiana_csvs(manifest: list[dict[str, Any]]) -> None:
    print("\n=== 2. LOUISIANA LOTTERY OFFICIAL CSVs ===", flush=True)
    s = make_session()
    games = [
        ("w5_la_easy_5", "la_easy_5.csv", "https://louisianalottery.com/csv/easy-5.csv", "Louisiana Lottery — Official Easy 5 CSV (2007-present)"),
        ("w5_la_lotto", "la_lotto.csv", "https://louisianalottery.com/csv/lotto.csv", "Louisiana Lottery — Official Lotto CSV (1992-present)"),
        ("w5_la_pick_3", "la_pick_3.csv", "https://louisianalottery.com/csv/pick-3.csv", "Louisiana Lottery — Official Pick 3 CSV (1992-present)"),
        ("w5_la_pick_4", "la_pick_4.csv", "https://louisianalottery.com/csv/pick-4.csv", "Louisiana Lottery — Official Pick 4 CSV (1999-present)"),
        ("w5_la_pick_5", "la_pick_5.csv", "https://louisianalottery.com/csv/pick-5.csv", "Louisiana Lottery — Official Pick 5 CSV (2021-present)"),
    ]
    for sid, fname, url, title in games:
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 1000):
            data = fetch_bytes(s, url, timeout=30)
            out.write_bytes(data)
        print(f"  [OK] {fname:36s} | {out.stat().st_size:,} B", flush=True)
        manifest.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url=url,
                local_path=out,
                license_or_terms="Official Public Draw Results (Louisiana Lottery Corporation)",
                zenodo_tier="public_facts_only",
                notes="Direct official single-file CSV archive from louisianalottery.com/csv/.",
            )
        )


def download_connecticut_api(manifest: list[dict[str, Any]]) -> None:
    print("\n=== 3. CONNECTICUT LOTTERY OFFICIAL JSON API ===", flush=True)
    s = make_session()
    today = datetime.date.today().strftime("%Y-%m-%d")
    games = [
        ("w5_ct_cash_5", "ct_cash5.json", "cash5", "Connecticut Lottery — Official Cash5 API (2021-07 to present)"),
        ("w5_ct_lotto", "ct_lotto.json", "lotto", "Connecticut Lottery — Official Classic Lotto! API (2021-07 to present)"),
        ("w5_ct_play_3_day", "ct_play3day.json", "play3day", "Connecticut Lottery — Official Play3 Day API (2021-07 to present)"),
        ("w5_ct_play_3_night", "ct_play3night.json", "play3night", "Connecticut Lottery — Official Play3 Night API (2021-07 to present)"),
        ("w5_ct_play_4_day", "ct_play4day.json", "play4day", "Connecticut Lottery — Official Play4 Day API (2021-07 to present)"),
        ("w5_ct_play_4_night", "ct_play4night.json", "play4night", "Connecticut Lottery — Official Play4 Night API (2021-07 to present)"),
    ]
    for sid, fname, slug, title in games:
        url = f"https://www.ctlottery.org/api/winning-numbers?game={slug}&from=2021-01-01&to={today}"
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 1000):
            # Fetch in 2-year windows to ensure no 2000-row cap truncation
            all_draws: list[dict[str, Any]] = []
            seen: set[tuple[str, str]] = set()
            for y0 in (2021, 2023, 2025):
                y1 = min(y0 + 1, int(today[:4]))
                w_url = f"https://www.ctlottery.org/api/winning-numbers?game={slug}&from={y0}-01-01&to={y1}-12-31"
                d = json.loads(fetch_bytes(s, w_url, timeout=30).decode("utf-8"))
                for row in d.get("draws", []):
                    k = (str(row.get("drawDate")), str(row.get("drawId")))
                    if k not in seen:
                        seen.add(k)
                        all_draws.append(row)
            all_draws.sort(key=lambda x: str(x.get("drawDate", "")))
            out.write_text(json.dumps({"game": slug, "draws": all_draws}, ensure_ascii=False), encoding="utf-8")
        n = len(json.loads(out.read_text(encoding="utf-8")).get("draws", []))
        print(f"  [OK] {fname:36s} | {n:5d} draws | {out.stat().st_size:,} B", flush=True)
        manifest.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url=url,
                local_path=out,
                license_or_terms="Official Public Draw Results (Connecticut Lottery Corporation)",
                zenodo_tier="public_facts_only",
                notes=f"Official ctlottery.org JSON API (retains draws from 2021-07-01 onward; {n} draws).",
            )
        )


def download_maine_cash_pop(manifest: list[dict[str, Any]]) -> None:
    print("\n=== 4. MAINE CASH POP OFFICIAL HISTORY HTML ===", flush=True)
    s = make_session()
    url = "https://www.mainelottery.com/games/CashPOP_History.shtml"
    out = RAW_DIR / "me_cash_pop_history.html"
    if not (out.exists() and out.stat().st_size > 10_000):
        out.write_bytes(fetch_bytes(s, url, timeout=30))
    print(f"  [OK] {out.name:36s} | {out.stat().st_size:,} B", flush=True)
    manifest.append(
        build_source_entry(
            source_id="w5_me_cash_pop",
            agent_slug=AGENT_SLUG,
            title="Maine State Lottery — Official Cash Pop Rolling 2-Year History",
            url=url,
            local_path=out,
            license_or_terms="Official Public Draw Results (Maine State Lottery)",
            zenodo_tier="public_facts_only",
            notes="Official mainelottery.com CashPOP_History.shtml (rolling 2-year official history).",
        )
    )


def download_vermont_tristate(manifest: list[dict[str, Any]]) -> None:
    print("\n=== 5. VERMONT / TRI-STATE OFFICIAL POST ARCHIVES ===", flush=True)
    s = make_session()
    today_us = datetime.date.today().strftime("%m/%d/%Y")
    games = [
        ("w5_vt_tristate_gimme_5", "vt_tristate_gimme_5.html", "gimme-5", "05/01/2013",
         "Vermont Lottery — Official Tri-State Gimme 5 Complete Archive (2013-present)"),
        ("w5_vt_tristate_megabucks", "vt_tristate_megabucks.html", "megabucks", "07/01/2009",
         "Vermont Lottery — Official Tri-State Megabucks Complete Archive (2009-present)"),
        ("w5_vt_tristate_pick_3", "vt_tristate_pick_3.html", "pick-3", "01/01/1980",
         "Vermont Lottery — Official Tri-State Pick 3 Complete Archive (1980-present)"),
        ("w5_vt_tristate_pick_4", "vt_tristate_pick_4.html", "pick-4", "01/01/1985",
         "Vermont Lottery — Official Tri-State Pick 4 Complete Archive (1985-present)"),
    ]
    for sid, fname, slug, from_dt, title in games:
        url = f"https://vtlottery.com/games/{slug}/view-past-winning-numbers"
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 100_000):
            r = s.post(url, data={"fromDate": from_dt, "toDate": today_us}, timeout=120)
            r.raise_for_status()
            out.write_bytes(r.content)
        print(f"  [OK] {fname:36s} | {out.stat().st_size:,} B", flush=True)
        manifest.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url=url,
                local_path=out,
                license_or_terms="Official Public Draw Results (Vermont Lottery / Tri-State Lotto Commission)",
                zenodo_tier="public_facts_only",
                notes=f"Official POST archive from vtlottery.com ({from_dt}..{today_us}).",
            )
        )


def download_rhode_island_api(manifest: list[dict[str, Any]]) -> None:
    print("\n=== 6. RHODE ISLAND LOTTERY OFFICIAL JSON API ===", flush=True)
    # Require external API header configuration (zero embedded key literals in repository code).
    ri_key = os.environ.get("RI_LOTTERY_ESA_API_KEY", "").strip()
    if not ri_key:
        raise RuntimeError(
            "RI_LOTTERY_ESA_API_KEY environment variable is required to re-download live Rhode Island API feeds "
            "(not needed for staging-only database rebuilds)."
        )
    s = make_session({"x-esa-api-key": ri_key})
    now_ms = int(datetime.datetime.now(datetime.timezone.utc).timestamp() * 1000)

    def fetch_ri_game(game_name: str) -> list[dict[str, Any]]:
        # Fetch month-by-month from Jan 2025 to Dec 2026 (max ~62 draws/mo < 100 API cap)
        seen: dict[str, dict[str, Any]] = {}
        for yr in (2025, 2026):
            for mo in range(1, 13):
                dt0 = datetime.datetime(yr, mo, 1, tzinfo=datetime.timezone.utc)
                dt1 = (
                    datetime.datetime(yr + 1, 1, 1, tzinfo=datetime.timezone.utc)
                    if mo == 12
                    else datetime.datetime(yr, mo + 1, 1, tzinfo=datetime.timezone.utc)
                )
                ms0 = int(dt0.timestamp() * 1000)
                ms1 = min(int(dt1.timestamp() * 1000), now_ms + 86_400_000)
                if ms0 > now_ms:
                    continue
                url = (
                    f"https://ris.p1.awc.lotteryservices.net/api/v2/draw-games/draws"
                    f"?game-names={requests.utils.quote(game_name)}&date-from={ms0}&date-to={ms1}&size=200"
                )
                d = json.loads(fetch_bytes(s, url, timeout=20, min_bytes=2).decode("utf-8"))
                for dr in d.get("draws", []):
                    if dr.get("results"):
                        seen[str(dr.get("id"))] = dr
        return sorted(seen.values(), key=lambda x: int(x.get("drawTime") or 0))

    for sid, fname, gname, title in [
        ("w5_ri_numbers", "ri_numbers.json", "Numbers", "Rhode Island Lottery — Official The Numbers API (rolling 1-year)"),
        ("w5_ri_wild_money", "ri_wild_money.json", "Wild Money", "Rhode Island Lottery — Official Wild Money API (rolling 1-year)"),
    ]:
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 1000):
            draws = fetch_ri_game(gname)
            out.write_text(json.dumps({"gameName": gname, "draws": draws}, ensure_ascii=False), encoding="utf-8")
        n = len(json.loads(out.read_text(encoding="utf-8")).get("draws", []))
        print(f"  [OK] {fname:36s} | {n:5d} draws | {out.stat().st_size:,} B", flush=True)
        manifest.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url=f"https://ris.p1.awc.lotteryservices.net/api/v2/draw-games/draws?game-names={requests.utils.quote(gname)}",
                local_path=out,
                license_or_terms="Official Public Draw Results (Rhode Island Lottery)",
                zenodo_tier="public_facts_only",
                notes=f"Official Rhode Island Lottery IGT API (retains rolling ~1-year window; {n} draws).",
            )
        )


def download_delaware_archives(manifest: list[dict[str, Any]]) -> None:
    print("\n=== 7. DELAWARE LOTTERY OFFICIAL 1994-2026 ARCHIVES ===", flush=True)
    s = make_session()
    de_dir = RAW_DIR / "delaware"
    de_dir.mkdir(parents=True, exist_ok=True)

    # Discover exact official links from https://www.delottery.com/Winning-Numbers/Past-Numbers
    past_url = "https://www.delottery.com/Winning-Numbers/Past-Numbers"
    html = fetch_bytes(s, past_url, timeout=30).decode("utf-8", errors="ignore")
    all_links = sorted(set(re.findall(r"https?://[^\s\"'<>]+\.(?:xlsx|pdf)", html, re.I)))

    # Pick: 1994-2014 PDFs (21 files) + 2015-2026 XLSX files (12 files) = 33 annual official files!
    chosen: list[tuple[int, str]] = []
    seen_years: set[int] = set()
    # First add all 2015-2026 .xlsx
    for u in all_links:
        if u.lower().endswith(".xlsx"):
            ym = re.search(r"(201[5-9]|202[0-6])", u)
            if ym:
                yr = int(ym.group(1))
                if yr not in seen_years:
                    seen_years.add(yr)
                    chosen.append((yr, u))
    # Then add 1994-2014 .pdf (and any missing year if any)
    for u in all_links:
        if u.lower().endswith(".pdf"):
            ym = re.search(r"(199[4-9]|200\d|201[0-4])", u)
            if ym:
                yr = int(ym.group(1))
                if yr not in seen_years:
                    seen_years.add(yr)
                    chosen.append((yr, u))
    chosen.sort()

    def dl_one(item: tuple[int, str]) -> tuple[int, str, Path]:
        yr, u = item
        ext = ".xlsx" if u.lower().endswith(".xlsx") else ".pdf"
        out = de_dir / f"de_{yr}{ext}"
        if not (out.exists() and out.stat().st_size > 1000):
            sess = make_session()
            out.write_bytes(fetch_bytes(sess, u, timeout=45))
        return yr, u, out

    with ThreadPoolExecutor(max_workers=8) as ex:
        results = sorted(ex.map(dl_one, chosen), key=lambda x: x[0])

    for yr, u, out in results:
        print(f"  [OK] {out.name:36s} | {out.stat().st_size:,} B", flush=True)
        manifest.append(
            build_source_entry(
                source_id=f"w5_de_archive_{yr}",
                agent_slug=AGENT_SLUG,
                title=f"Delaware Lottery — Official {yr} Annual Winning Numbers Archive",
                url=u,
                local_path=out,
                license_or_terms="Official Public Draw Results (Delaware State Lottery)",
                zenodo_tier="public_facts_only",
                notes=f"Official annual archive published via delottery.com/Winning-Numbers/Past-Numbers ({yr}).",
            )
        )

    # Also fetch Dec 2026 web tables (since 2026 xlsx ends at Nov 2026)
    for gcode in ("Play3", "Play4", "Play5", "MultiWin"):
        u = f"https://www.delottery.com/Winning-Numbers/Search-Winners/2026/12/{gcode}"
        out = de_dir / f"de_2026_12_{gcode.lower()}.html"
        if not (out.exists() and out.stat().st_size > 2000):
            out.write_bytes(fetch_bytes(s, u, timeout=30))
        print(f"  [OK] {out.name:36s} | {out.stat().st_size:,} B", flush=True)
        manifest.append(
            build_source_entry(
                source_id=f"w5_de_2026_12_{gcode.lower()}",
                agent_slug=AGENT_SLUG,
                title=f"Delaware Lottery — Official December 2026 {gcode} Winning Numbers",
                url=u,
                local_path=out,
                license_or_terms="Official Public Draw Results (Delaware State Lottery)",
                zenodo_tier="public_facts_only",
                notes=f"Official December 2026 draw table from delottery.com ({gcode}).",
            )
        )


def main() -> None:
    manifest: list[dict[str, Any]] = []
    download_fl_cash_pop(manifest)
    download_louisiana_csvs(manifest)
    download_connecticut_api(manifest)
    download_maine_cash_pop(manifest)
    download_vermont_tristate(manifest)
    download_rhode_island_api(manifest)

    reg_path = Path(__file__).resolve().parent / "_manifest_direct.json"
    reg_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nDirect downloads complete: {len(manifest)} official files saved.", flush=True)


if __name__ == "__main__":
    main()
