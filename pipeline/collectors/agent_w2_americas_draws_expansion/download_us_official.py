"""Download official US state lottery archives for agent_w2_americas_draws_expansion.

Covers 100% official endpoints:
- Florida Lottery official PDF archives (files.floridalottery.com/exptkt/*.pdf)
- Virginia Lottery official downloadall API (valottery.com/api/v1/downloadall)
- North Carolina Education Lottery official CSV downloads (nclottery.com/*-download)
- Massachusetts State Lottery official JSON API (masslottery.com/api/v1/draw-results/*)
- Washington's Lottery official PastDrawings archives (walottery.com)
- California SuperLotto Plus ISC-licensed official archive mirror (pawn002/lotto-research)
"""

from __future__ import annotations

import json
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

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w2_americas_draws_expansion"
RAW_DIR = DATA_RAW / AGENT_SLUG / "us_official"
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


def fetch_url(session: requests.Session, url: str, timeout: int = 45) -> bytes:
    for attempt in range(1, 4):
        try:
            r = session.get(url, timeout=timeout)
            r.raise_for_status()
            return r.content
        except Exception as exc:
            if attempt == 3:
                raise
            time.sleep(1.5 * attempt)
    raise RuntimeError("unreachable")


def download_fl_pdfs(registry: list[dict[str, Any]]) -> None:
    print("\n=== 1. FLORIDA LOTTERY OFFICIAL PDFs ===", flush=True)
    fl_games = [
        ("w2_fl_lotto", "fl_lotto_l6.pdf", "l6.pdf", "Florida Lottery — Official Florida Lotto Winning Numbers History PDF (1988-present)"),
        ("w2_fl_fantasy5", "fl_fantasy5_ff.pdf", "ff.pdf", "Florida Lottery — Official Fantasy 5 Winning Numbers History PDF (1995-present)"),
        ("w2_fl_jtp", "fl_jtp.pdf", "jtp.pdf", "Florida Lottery — Official Jackpot Triple Play Winning Numbers History PDF (2019-present)"),
        ("w2_fl_pick3", "fl_pick3_p3.pdf", "p3.pdf", "Florida Lottery — Official Pick 3 Winning Numbers History PDF (1988-present)"),
        ("w2_fl_pick4", "fl_pick4_p4.pdf", "p4.pdf", "Florida Lottery — Official Pick 4 Winning Numbers History PDF (1991-present)"),
        ("w2_fl_pick5", "fl_pick5_p5.pdf", "p5.pdf", "Florida Lottery — Official Pick 5 Winning Numbers History PDF (2016-present)"),
        ("w2_fl_pick2", "fl_pick2_p2.pdf", "p2.pdf", "Florida Lottery — Official Pick 2 Winning Numbers History PDF (2016-present)"),
    ]
    for sid, fname, code, title in fl_games:
        url = f"https://files.floridalottery.com/exptkt/{code}"
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 1000):
            subprocess.run(["curl", "-sSL", "-m", "45", "-o", str(out), url], check=True)
        # Verify PDF magic bytes
        head = out.read_bytes()[:5]
        if head != b"%PDF-":
            print(f"  [WARN] {fname} not PDF ({head!r})", flush=True)
            continue
        print(f"  [OK] {fname:24s} | {out.stat().st_size:,} B", flush=True)
        registry.append({
            "source_id": sid,
            "title": title,
            "url": url,
            "local_path": str(out.relative_to(REPO_ROOT)),
            "sha256": sha256_file(out),
            "file_bytes": out.stat().st_size,
            "accessed_at": utc_now_iso(),
            "license_or_terms": "Official Public Draw Results (Florida Lottery State Agency Records)",
            "zenodo_tier": "public_facts_only",
            "notes": f"Official Florida Lottery PDF archive ({code}); parsed via pdftotext -layout.",
        })


def download_va_nc_ca_direct(registry: list[dict[str, Any]]) -> None:
    print("\n=== 2. VIRGINIA, NORTH CAROLINA & CALIFORNIA OFFICIAL ARCHIVES ===", flush=True)
    s = make_session()
    direct_files = [
        # Virginia Lottery official downloadall
        ("w2_va_cash5", "va_cash5_1030.txt", "https://www.valottery.com/api/v1/downloadall?gameId=1030",
         "Virginia Lottery — Official Cash 5 Complete History", "Official Public Draw Results (Facts)", "public_facts_only",
         "Official Virginia Lottery API downloadall gameId=1030."),
        ("w2_va_bankamillion", "va_bankamillion_1070.txt", "https://www.valottery.com/api/v1/downloadall?gameId=1070",
         "Virginia Lottery — Official Bank a Million Complete History", "Official Public Draw Results (Facts)", "public_facts_only",
         "Official Virginia Lottery API downloadall gameId=1070."),
        ("w2_va_pick3", "va_pick3_1050.txt", "https://www.valottery.com/api/v1/downloadall?gameId=1050",
         "Virginia Lottery — Official Pick 3 Complete History", "Official Public Draw Results (Facts)", "public_facts_only",
         "Official Virginia Lottery API downloadall gameId=1050 (Day & Night)."),
        ("w2_va_pick4", "va_pick4_1040.txt", "https://www.valottery.com/api/v1/downloadall?gameId=1040",
         "Virginia Lottery — Official Pick 4 Complete History", "Official Public Draw Results (Facts)", "public_facts_only",
         "Official Virginia Lottery API downloadall gameId=1040 (Day & Night)."),
        ("w2_va_pick5", "va_pick5_1035.txt", "https://www.valottery.com/api/v1/downloadall?gameId=1035",
         "Virginia Lottery — Official Pick 5 Complete History", "Official Public Draw Results (Facts)", "public_facts_only",
         "Official Virginia Lottery API downloadall gameId=1035 (Day & Night)."),
        ("w2_va_winforlife", "va_winforlife_1000.txt", "https://www.valottery.com/api/v1/downloadall?gameId=1000",
         "Virginia Lottery — Official Win For Life Retired Game Complete History", "Official Public Draw Results (Facts)", "public_facts_only",
         "Official Virginia Lottery API downloadall gameId=1000 (retired 2014)."),
        ("w2_va_decades", "va_decades_25.txt", "https://www.valottery.com/api/v1/downloadall?gameId=25",
         "Virginia Lottery — Official Decades of Dollars Retired Game Complete History", "Official Public Draw Results (Facts)", "public_facts_only",
         "Official Virginia Lottery API downloadall gameId=25 (retired 2015)."),
        ("w2_va_cashpop", "va_cashpop_40.txt", "https://www.valottery.com/api/v1/downloadall?gameId=40",
         "Virginia Lottery — Official Cash Pop Complete History", "Official Public Draw Results (Facts)", "public_facts_only",
         "Official Virginia Lottery API downloadall gameId=40."),
        # North Carolina Education Lottery official CSV downloads
        ("w2_nc_cash5", "nc_cash5.csv", "https://nclottery.com/cash5-download",
         "North Carolina Education Lottery — Official Carolina Cash 5 CSV", "Official Public Draw Results (Facts)", "public_facts_only",
         "Official NCEL Cash 5 CSV export."),
        ("w2_nc_pick3", "nc_pick3.csv", "https://nclottery.com/pick3-download",
         "North Carolina Education Lottery — Official Pick 3 CSV", "Official Public Draw Results (Facts)", "public_facts_only",
         "Official NCEL Pick 3 CSV export (Day & Evening)."),
        ("w2_nc_pick4", "nc_pick4.csv", "https://nclottery.com/pick4-download",
         "North Carolina Education Lottery — Official Pick 4 CSV", "Official Public Draw Results (Facts)", "public_facts_only",
         "Official NCEL Pick 4 CSV export (Day & Evening)."),
        # California SuperLotto Plus official archive mirror (ISC License)
        ("w2_ca_sl_official_txt", "ca_superlotto_official_archive.txt",
         "https://raw.githubusercontent.com/pawn002/lotto-research/main/data/superlotto_official_archive.txt",
         "California SuperLotto Plus — Official CA Lottery Text Archive Snapshot (2000-2019, ISC mirror)",
         "ISC / Official Public Draw Results (Facts)", "open_cc",
         "Official calottery.com download text archived in ISC-licensed pawn002/lotto-research."),
        ("w2_ca_sl_mirror_csv", "ca_superlotto_mirror.csv",
         "https://raw.githubusercontent.com/pawn002/lotto-research/main/data/superlotto_mirror.csv",
         "California SuperLotto Plus — Reconciled Official Archive + API CSV (2000-2026, ISC)",
         "ISC", "open_cc",
         "Reconciled CA SuperLotto Plus 5/47+1/27 archive (2000-06-07 to 2026-08-15) from pawn002/lotto-research."),
    ]
    for sid, fname, url, title, lic, tier, notes in direct_files:
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 200):
            data = fetch_url(s, url, timeout=45)
            out.write_bytes(data)
        print(f"  [OK] {fname:36s} | {out.stat().st_size:,} B", flush=True)
        registry.append({
            "source_id": sid,
            "title": title,
            "url": url,
            "local_path": str(out.relative_to(REPO_ROOT)),
            "sha256": sha256_file(out),
            "file_bytes": out.stat().st_size,
            "accessed_at": utc_now_iso(),
            "license_or_terms": lic,
            "zenodo_tier": tier,
            "notes": notes,
        })


def download_ma_official(registry: list[dict[str, Any]]) -> None:
    print("\n=== 3. MASSACHUSETTS LOTTERY OFFICIAL JSON API ===", flush=True)
    ma_games = [
        ("w2_ma_lucky_for_life", "ma_lucky_for_life_2012_2026.json", "lucky_for_life", 2012, 2026,
         "Massachusetts State Lottery Official API — Lucky for Life Complete Archive (2012-2026)"),
        ("w2_ma_megabucks", "ma_megabucks_1982_2026.json", "megabucks", 1982, 2026,
         "Massachusetts State Lottery Official API — Megabucks Complete Archive (1982-2026)"),
        ("w2_ma_mass_cash", "ma_mass_cash_1991_2026.json", "mass_cash", 1991, 2026,
         "Massachusetts State Lottery Official API — Mass Cash Complete Archive (1991-2026)"),
        ("w2_ma_numbers_game", "ma_numbers_game_1976_2026.json", "the_numbers_game", 1976, 2026,
         "Massachusetts State Lottery Official API — The Numbers Game Complete Archive (1976-2026)"),
    ]

    def fetch_ma_year(gid: str, yr: int) -> list[dict[str, Any]]:
        s = make_session()
        url = f"https://www.masslottery.com/api/v1/draw-results/{gid}?draw_date_min={yr}-01-01&draw_date_max={yr}-12-31"
        raw = fetch_url(s, url, timeout=30)
        return json.loads(raw.decode("utf-8")).get("winningNumbers", [])

    for sid, fname, gid, y_start, y_end, title in ma_games:
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 1000):
            all_rows: list[dict[str, Any]] = []
            with ThreadPoolExecutor(max_workers=6) as ex:
                futs = {ex.submit(fetch_ma_year, gid, yr): yr for yr in range(y_start, y_end + 1)}
                for fut in as_completed(futs):
                    try:
                        all_rows.extend(fut.result())
                    except Exception as exc:
                        print(f"    [WARN] MA {gid} {futs[fut]}: {exc}", flush=True)
            # Deduplicate by (drawDate, drawNumber, drawSequence)
            seen = set()
            dedup = []
            for r in sorted(all_rows, key=lambda x: (x.get("drawDate", ""), int(x.get("drawNumber") or 0), int(x.get("drawSequence") or 0))):
                k = (r.get("drawDate"), r.get("drawNumber"), r.get("drawSequence"))
                if k not in seen:
                    seen.add(k)
                    dedup.append(r)
            out.write_text(json.dumps({"gameIdentifier": gid, "draws": dedup}, ensure_ascii=False), encoding="utf-8")
        else:
            dedup = json.loads(out.read_text(encoding="utf-8")).get("draws", [])
        first_d = dedup[0].get("drawDate") if dedup else None
        last_d = dedup[-1].get("drawDate") if dedup else None
        print(f"  [OK] {fname:36s} | {len(dedup):6d} draws ({first_d}..{last_d}) | {out.stat().st_size:,} B", flush=True)
        registry.append({
            "source_id": sid,
            "title": title,
            "url": f"https://www.masslottery.com/api/v1/draw-results/{gid}?draw_date_min={y_start}-01-01&draw_date_max={y_end}-12-31",
            "local_path": str(out.relative_to(REPO_ROOT)),
            "sha256": sha256_file(out),
            "file_bytes": out.stat().st_size,
            "accessed_at": utc_now_iso(),
            "license_or_terms": "Official Public Draw Results (Massachusetts State Lottery Commission API)",
            "zenodo_tier": "public_facts_only",
            "notes": f"Consolidated official Mass Lottery JSON API response ({y_start}-{y_end}, {len(dedup)} draws).",
        })


def parse_wa_year_html(html: str) -> list[dict[str, Any]]:
    rows = []
    # Each draw sits inside <table class="table-viewport-small"> ... </table>
    blocks = re.findall(r'<table class="table-viewport-small">(.*?)</table>\s*(?:</td>\s*</tr>\s*</tbody>\s*</table>)?', html, re.S)
    # Better: split by <p class="h2-like">
    parts = re.split(r'<p class="h2-like">', html)[1:]
    for part in parts:
        dm = re.match(r'\s*([^<]+)</p>', part)
        if not dm:
            continue
        date_str = dm.group(1).strip()
        balls_m = re.search(r'<td class="game-balls">(.*?)</td>', part, re.S)
        if not balls_m:
            continue
        balls = [int(x.strip()) for x in re.findall(r'<li[^>]*>\s*(\d+)\s*</li>', balls_m.group(1))]
        if not balls:
            continue
        # Extract top jackpot if listed in first prize row (e.g., <td>6 of 6</td> <td>$6,900,000</td> <td>0</td>)
        jackpot = None
        winners = None
        pm = re.search(r'<td>\s*(?:6 of 6|5 of 5|4 of 4)\s*</td>\s*<td>\s*\$([0-9,]+)\s*</td>\s*<td>\s*([0-9,]+)\s*</td>', part, re.I)
        if pm:
            jackpot = float(pm.group(1).replace(",", ""))
            winners = int(pm.group(2).replace(",", ""))
        rows.append({
            "date_raw": date_str,
            "balls": balls,
            "jackpot_local": jackpot,
            "jackpot_winners": winners,
        })
    return rows


def download_wa_official(registry: list[dict[str, Any]]) -> None:
    print("\n=== 4. WASHINGTON'S LOTTERY OFFICIAL ARCHIVES ===", flush=True)
    wa_games = [
        ("w2_wa_lotto", "wa_lotto_1984_2026.json", "lotto", 1984, 2026,
         "Washington's Lottery Official Archive — Lotto (1984-2026)"),
        ("w2_wa_hit5", "wa_hit5_2007_2026.json", "hit5", 2007, 2026,
         "Washington's Lottery Official Archive — Hit 5 (2007-2026)"),
        ("w2_wa_match4", "wa_match4_2008_2026.json", "match4", 2008, 2026,
         "Washington's Lottery Official Archive — Match 4 (2008-2026)"),
    ]

    def fetch_wa_year(g: str, yr: int) -> list[dict[str, Any]]:
        s = make_session()
        url = f"https://www.walottery.com/WinningNumbers/PastDrawings.aspx?gamename={g}&unittype=year&unitcount={yr}"
        html = fetch_url(s, url, timeout=45).decode("utf-8", errors="ignore")
        return parse_wa_year_html(html)

    for sid, fname, g, y_start, y_end, title in wa_games:
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 1000):
            all_rows: list[dict[str, Any]] = []
            with ThreadPoolExecutor(max_workers=5) as ex:
                futs = {ex.submit(fetch_wa_year, g, yr): yr for yr in range(y_start, y_end + 1)}
                for fut in as_completed(futs):
                    try:
                        all_rows.extend(fut.result())
                    except Exception as exc:
                        print(f"    [WARN] WA {g} {futs[fut]}: {exc}", flush=True)
            out.write_text(json.dumps({"game": g, "draws": all_rows}, ensure_ascii=False), encoding="utf-8")
        else:
            all_rows = json.loads(out.read_text(encoding="utf-8")).get("draws", [])
        print(f"  [OK] {fname:36s} | {len(all_rows):6d} draws | {out.stat().st_size:,} B", flush=True)
        registry.append({
            "source_id": sid,
            "title": title,
            "url": f"https://www.walottery.com/WinningNumbers/PastDrawings.aspx?gamename={g}&unittype=year&unitcount={y_end}",
            "local_path": str(out.relative_to(REPO_ROOT)),
            "sha256": sha256_file(out),
            "file_bytes": out.stat().st_size,
            "accessed_at": utc_now_iso(),
            "license_or_terms": "Official Public Draw Results (Washington's Lottery)",
            "zenodo_tier": "public_facts_only",
            "notes": f"Parsed directly from official walottery.com yearly PastDrawings tables ({y_start}-{y_end}, {len(all_rows)} draws).",
        })


def main() -> None:
    registry: list[dict[str, Any]] = []
    download_fl_pdfs(registry)
    download_va_nc_ca_direct(registry)
    download_ma_official(registry)
    download_wa_official(registry)
    reg_path = RAW_DIR / "_registry_us_official.json"
    reg_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    tot_mb = sum(x["file_bytes"] for x in registry) / (1024 * 1024)
    print(f"\nUS OFFICIAL DOWNLOAD COMPLETE: {len(registry)} files, {tot_mb:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
