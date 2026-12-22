"""Step 1: Download all direct CSV, JSON, Parquet, and static HTML sources for Wave 2 APAC/Africa/Eurasia."""

from __future__ import annotations

import concurrent.futures
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w2_apac_africa_expansion"
RAW_DIR = DATA_RAW / AGENT_SLUG
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

DIRECT_FILES: list[dict[str, Any]] = [
    # --- AUSTRALIA: Official Lotterywest CSV API (through Dec 2026) ---
    {
        "source_id": f"{AGENT_SLUG}_au_lw_oz_lotto",
        "subdir": "au",
        "filename": "lw_5130_oz_lotto.csv",
        "title": "Australia Oz Lotto Official Complete CSV (Lotterywest API 1994-2026)",
        "url": "https://api.lotterywest.wa.gov.au/api/v1/games/5130/results-csv",
        "license_or_terms": "Official Public Draw Results (Facts) — Lotterywest API",
        "zenodo_tier": "public_facts_only",
        "notes": "Direct official Lotterywest API CSV through Dec 2026.",
    },
    {
        "source_id": f"{AGENT_SLUG}_au_lw_powerball",
        "subdir": "au",
        "filename": "lw_5132_powerball.csv",
        "title": "Australia Powerball Official Complete CSV (Lotterywest API 1996-2026)",
        "url": "https://api.lotterywest.wa.gov.au/api/v1/games/5132/results-csv",
        "license_or_terms": "Official Public Draw Results (Facts) — Lotterywest API",
        "zenodo_tier": "public_facts_only",
        "notes": "Direct official Lotterywest API CSV through Dec 2026.",
    },
    {
        "source_id": f"{AGENT_SLUG}_au_lw_saturday_lotto",
        "subdir": "au",
        "filename": "lw_5127_saturday_lotto.csv",
        "title": "Australia Saturday Lotto Official Complete CSV (Lotterywest API 1986-2026)",
        "url": "https://api.lotterywest.wa.gov.au/api/v1/games/5127/results-csv",
        "license_or_terms": "Official Public Draw Results (Facts) — Lotterywest API",
        "zenodo_tier": "public_facts_only",
        "notes": "Direct official Lotterywest API CSV through Dec 2026.",
    },
    {
        "source_id": f"{AGENT_SLUG}_au_lw_set_for_life",
        "subdir": "au",
        "filename": "lw_5237_set_for_life.csv",
        "title": "Australia Set for Life Official Complete CSV (Lotterywest API 2015-2026)",
        "url": "https://api.lotterywest.wa.gov.au/api/v1/games/5237/results-csv",
        "license_or_terms": "Official Public Draw Results (Facts) — Lotterywest API",
        "zenodo_tier": "public_facts_only",
        "notes": "Direct official Lotterywest API CSV through Dec 2026.",
    },
    {
        "source_id": f"{AGENT_SLUG}_au_lw_monday_lotto",
        "subdir": "au",
        "filename": "lw_5128_monday_lotto.csv",
        "title": "Australia Monday Lotto Official CSV (Lotterywest API 2006-2024)",
        "url": "https://api.lotterywest.wa.gov.au/api/v1/games/5128/results-csv",
        "license_or_terms": "Official Public Draw Results (Facts) — Lotterywest API",
        "zenodo_tier": "public_facts_only",
        "notes": "Pre-rebrand Monday Lotto draws (#2508-#4390) preceding Weekday Windfall.",
    },
    {
        "source_id": f"{AGENT_SLUG}_au_lw_wednesday_lotto",
        "subdir": "au",
        "filename": "lw_5129_wednesday_lotto.csv",
        "title": "Australia Wednesday Lotto Official CSV (Lotterywest API 2006-2024)",
        "url": "https://api.lotterywest.wa.gov.au/api/v1/games/5129/results-csv",
        "license_or_terms": "Official Public Draw Results (Facts) — Lotterywest API",
        "zenodo_tier": "public_facts_only",
        "notes": "Pre-rebrand Wednesday Lotto draws (#2509-#4391) preceding Weekday Windfall.",
    },
    {
        "source_id": f"{AGENT_SLUG}_au_lw_weekday_windfall",
        "subdir": "au",
        "filename": "lw_5303_millionaire_medley_weekday_windfall.csv",
        "title": "Australia Weekday Windfall / Millionaire Medley Official CSV (Lotterywest API 2024-2026)",
        "url": "https://api.lotterywest.wa.gov.au/api/v1/games/5303/results-csv",
        "license_or_terms": "Official Public Draw Results (Facts) — Lotterywest API",
        "zenodo_tier": "public_facts_only",
        "notes": "National Mon/Wed/Fri Weekday Windfall draws (#4392-#4797, branded Millionaire Medley in WA).",
    },
    {
        "source_id": f"{AGENT_SLUG}_au_lw_super66",
        "subdir": "au",
        "filename": "lw_2115_super66.csv",
        "title": "Australia Super 66 Official Complete CSV (Lotterywest API 1986-2026)",
        "url": "https://api.lotterywest.wa.gov.au/api/v1/games/2115/results-csv",
        "license_or_terms": "Official Public Draw Results (Facts) — Lotterywest API",
        "zenodo_tier": "public_facts_only",
        "notes": "Weekly 6-digit add-on draw (Draws #553-#4739).",
    },
    {
        "source_id": f"{AGENT_SLUG}_au_lw_cash3",
        "subdir": "au",
        "filename": "lw_2116_cash3.csv",
        "title": "Australia Lotterywest Cash 3 Official Complete CSV (1998-2026)",
        "url": "https://api.lotterywest.wa.gov.au/api/v1/games/2116/results-csv",
        "license_or_terms": "Official Public Draw Results (Facts) — Lotterywest API",
        "zenodo_tier": "public_facts_only",
        "notes": "Daily 3-digit Lotterywest draw (Draws #1-#10271).",
    },
    # --- THAILAND: Pre-2006 + 2025-2026 ---
    {
        "source_id": f"{AGENT_SLUG}_th_glo_huayreview_hf",
        "subdir": "th",
        "filename": "huayreview_thai_lottery_results.csv",
        "title": "Thailand Government Lottery Results Dataset 2010-2026 (HuggingFace huayreview, CC-BY-4.0)",
        "url": "https://huggingface.co/datasets/huayreview/thai-lottery-results/resolve/main/thai-lottery-results.csv",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "CC-BY-4.0 dataset with official GLO PDF links covering 2010-03-01 to 2026-12-01.",
    },
    {
        "source_id": f"{AGENT_SLUG}_th_glo_zugetor_1995_2016",
        "subdir": "th",
        "filename": "zugetor_thLotto_38_59.csv",
        "title": "Thailand Government Lottery Historical Archive 1995-2016 (BE 2538-2559, zugetor GitHub)",
        "url": "https://raw.githubusercontent.com/zugetor/Machine-Learning-for-thai-Lottery/master/thLotto_38-59.csv",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror",
        "zenodo_tier": "public_facts_only",
        "notes": "Extends Thai GLO back to 1995-01-16 (BE 2538); overlap 2006-2016 cross-checked against Wave 1.",
    },
    {
        "source_id": f"{AGENT_SLUG}_th_glo_myhora_2569",
        "subdir": "th",
        "filename": "myhora_result_2569.html",
        "title": "Thailand Government Lottery 2026 Annual Results (MyHora BE 2569)",
        "url": "https://www.myhora.com/lottery/result-2569.aspx",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Provides final 2026-12-16 draw completing 2026.",
    },
    # --- JAPAN: Numbers 3 & Numbers 4 (1994-2026) ---
    {
        "source_id": f"{AGENT_SLUG}_jp_numbers3_mkmode",
        "subdir": "jp",
        "filename": "mkmode_NUMBERS3_ALL.csv",
        "title": "Japan Takarakuji Numbers 3 Complete Historical Archive 1994-2026 (mk-mode.com)",
        "url": "https://www.mk-mode.com/rails/loto/NUMBERS3_ALL.csv",
        "license_or_terms": "Official Public Draw Results (Facts) via mk-mode.com archive",
        "zenodo_tier": "public_facts_only",
        "notes": "Draws #1 (1994-10-07) through #7141 (2026-12-22), Shift-JIS CSV with payouts & sales.",
    },
    {
        "source_id": f"{AGENT_SLUG}_jp_numbers4_mkmode",
        "subdir": "jp",
        "filename": "mkmode_NUMBERS4_ALL.csv",
        "title": "Japan Takarakuji Numbers 4 Complete Historical Archive 1994-2026 (mk-mode.com)",
        "url": "https://www.mk-mode.com/rails/loto/NUMBERS4_ALL.csv",
        "license_or_terms": "Official Public Draw Results (Facts) via mk-mode.com archive",
        "zenodo_tier": "public_facts_only",
        "notes": "Draws #1 (1994-10-07) through #7141 (2026-12-22), Shift-JIS CSV with payouts & sales.",
    },
    # --- HONG KONG: Mark Six 2026 catchup ---
    {
        "source_id": f"{AGENT_SLUG}_hk_marksix_nfd_2026",
        "subdir": "hk",
        "filename": "nfd_marksix_2026.html",
        "title": "Hong Kong Mark Six 2026 Draw Results (nfd.com.tw)",
        "url": "http://www.nfd.com.tw/house/year/2026.htm",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Extends hk_mark_six from 2026-06-25 through 2026-12-19 with exact dates.",
    },
    # --- PHILIPPINES: PCSO late-2026 2D/3D/4D/6D catchup (CC-BY-4.0) ---
    {
        "source_id": f"{AGENT_SLUG}_ph_pcso_lottotayo_hf",
        "subdir": "ph",
        "filename": "lottotayo_pcso_draws.parquet",
        "title": "Philippines PCSO Lotto Results Dataset 2024-2026 (HuggingFace lottotayo, CC-BY-4.0)",
        "url": "https://huggingface.co/datasets/lottotayo/pcso-lotto-results/resolve/main/draws.parquet",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "Extends ph_2d_ez2, ph_3d_swertres, ph_4d_lotto, ph_6d_lotto through 2026-12-21.",
    },
    # --- SOUTH AFRICA: Daily Lotto Plus + Lotto Plus 2 & PowerBall Plus catchup ---
    {
        "source_id": f"{AGENT_SLUG}_za_daily_lotto_plus_af",
        "subdir": "za",
        "filename": "africanlottery_sa_daily_lotto_plus.csv",
        "title": "South Africa Daily Lotto Plus Historical CSV 2025-2026 (africanlottery.net)",
        "url": "https://www.africanlottery.net/download/sa_daily_lotto_plus.csv",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Launch draws #2382 (2025-09-21) through #2633 (2026-05-31) with RNG metadata.",
    },
    {
        "source_id": f"{AGENT_SLUG}_za_daily_lotto_plus_2026",
        "subdir": "za",
        "filename": "lottery_co_za_daily_lotto_plus_2026.html",
        "title": "South Africa Daily Lotto Plus 2026 Complete Results (lottery.co.za)",
        "url": "https://www.lottery.co.za/daily-lotto-plus/results/2026",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Covers 2026 Daily Lotto Plus through Dec 2026 with draw numbers & jackpots.",
    },
    {
        "source_id": f"{AGENT_SLUG}_za_lotto_plus_2_2026",
        "subdir": "za",
        "filename": "lottery_co_za_lotto_plus_2_2026.html",
        "title": "South Africa Lotto Plus 2 2026 Complete Results (lottery.co.za)",
        "url": "https://www.lottery.co.za/lotto-plus-2/results/2026",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Closes June-Dec 2026 gap for za_lotto_plus_2 through Draw #2708 (2026-12-19).",
    },
    {
        "source_id": f"{AGENT_SLUG}_za_powerball_plus_2026",
        "subdir": "za",
        "filename": "lottery_co_za_powerball_plus_2026.html",
        "title": "South Africa PowerBall Plus 2026 Complete Results (lottery.co.za)",
        "url": "https://www.lottery.co.za/powerball-plus/results/2026",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Closes June-Dec 2026 gap for za_powerball_plus through Draw #1782 (2026-12-18).",
    },
    # --- TURKEY: Pre-2020 Super Loto 6/54 archive (2007-2018) ---
    {
        "source_id": f"{AGENT_SLUG}_tr_super_loto_pre2020",
        "subdir": "tr",
        "filename": "erseler_superloto_2007_2018.json",
        "title": "Turkey Super Loto 6/54 Pre-2020 Archive 2007-2018 (erseler/scrap-superloto GitHub)",
        "url": "https://raw.githubusercontent.com/erseler/scrap-superloto/master/output.json",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (erseler)",
        "zenodo_tier": "public_facts_only",
        "notes": "562 draws from Draw #1 (2007-10-25) through 2018-07-26 under legacy 6/54 regime, with drawn order & jackpots.",
    },
    # --- RUSSIA: Gosloto 6/45 (14,985 draws!) + Gosloto 5/36 ---
    {
        "source_id": f"{AGENT_SLUG}_ru_gosloto_6_45_csv",
        "subdir": "ru",
        "filename": "lotodetective_6x45_2020_2026.csv",
        "title": "Russia Sportloto/Gosloto 6/45 Historical CSV 2020-2026 (lotodetective.ru)",
        "url": "https://lotodetective.ru/api/export/csv",
        "license_or_terms": "Official Public Draw Results (Facts) via lotodetective.ru CSV API",
        "zenodo_tier": "public_facts_only",
        "notes": "14,985 draws (#4853 on 2020-01-01 through #19837 on 2026-12-22).",
    },
    {
        "source_id": f"{AGENT_SLUG}_ru_gosloto_5_36_lotoarh",
        "subdir": "ru",
        "filename": "lotoarh_5x36.html",
        "title": "Russia Sportloto/Gosloto 5/36 Draw Results Archive (lotoarh.org)",
        "url": "https://lotoarh.org/arhiv/5-iz-36/",
        "license_or_terms": "Official Public Draw Results (Facts) via lotoarh.org",
        "zenodo_tier": "public_facts_only",
        "notes": "100 verified recent Stoloto 5/36 (+ 1/4 bonus) draws in drawn order.",
    },
    # --- AZERBAIJAN: Azerlotereya 6/40 ---
    {
        "source_id": f"{AGENT_SLUG}_az_loto_6_40_lotterytexts",
        "subdir": "az",
        "filename": "lotterytexts_az_6_40.html",
        "title": "Azerbaijan Azerlotereya 6/40 Historical Draw Results (lotterytexts.com)",
        "url": "https://www.lotterytexts.com/azerbaijan/6-40",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Historical Azerlotereya 6/40 draws prior to transition to Meqa 5/36.",
    },
]


def download_one(item: dict[str, Any]) -> dict[str, Any]:
    out_dir = RAW_DIR / item["subdir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / item["filename"]
    if out_path.exists() and out_path.stat().st_size > 200:
        return {
            **item,
            "status": "ok",
            "local_path": str(out_path.relative_to(REPO_ROOT)),
            "file_bytes": out_path.stat().st_size,
            "sha256": sha256_file(out_path),
            "accessed_at": utc_now_iso(),
        }
    last_err = ""
    for attempt in range(3):
        try:
            r = requests.get(item["url"], headers=HEADERS, timeout=45)
            if r.status_code == 200 and len(r.content) > 100:
                out_path.write_bytes(r.content)
                return {
                    **item,
                    "status": "ok",
                    "local_path": str(out_path.relative_to(REPO_ROOT)),
                    "file_bytes": out_path.stat().st_size,
                    "sha256": sha256_file(out_path),
                    "accessed_at": utc_now_iso(),
                }
            last_err = f"HTTP {r.status_code} ({len(r.content)} B)"
        except Exception as exc:
            last_err = str(exc)
        time.sleep(1.5 * (attempt + 1))
    return {**item, "status": "error", "error": last_err, "accessed_at": utc_now_iso()}


def fetch_jp_nenmatsu_jumbo() -> dict[str, Any]:
    """Fetch 1980-2024 Nenmatsu Jumbo winning-number pages from jabezadvisory.com."""
    out_dir = RAW_DIR / "jp"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "jabezadvisory_nenmatsu_jumbo_1980_2025.json"

    def fetch_year(yr: int) -> dict[str, Any] | None:
        url = f"https://jabezadvisory.com/takarakuji/kuji/yearend{yr}.html"
        for attempt in range(2):
            try:
                r = requests.get(url, headers=HEADERS, timeout=15)
                if r.status_code == 200 and len(r.content) > 500:
                    r.encoding = r.apparent_encoding or "utf-8"
                    soup = BeautifulSoup(r.text, "html.parser")
                    title = soup.title.get_text(" ", strip=True) if soup.title else ""
                    text = soup.get_text("\n", strip=True)
                    return {"year": yr, "url": url, "title": title, "text": text}
                if r.status_code == 404:
                    return None
            except Exception:
                time.sleep(1.0)
        return None

    records = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for res in ex.map(fetch_year, range(1979, 2026)):
            if res is not None:
                records.append(res)

    payload = {
        "source": "jabezadvisory.com",
        "accessed_at": utc_now_iso(),
        "years_fetched": len(records),
        "pages": records,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK ] jp_nenmatsu_jumbo ({len(records)} yearly pages) -> {out_path.name}")
    return {
        "source_id": f"{AGENT_SLUG}_jp_nenmatsu_jumbo_jabez",
        "title": "Japan Nenmatsu Jumbo Takarakuji Annual 1st Prize Archive 1980-2024 (jabezadvisory.com)",
        "url": "https://jabezadvisory.com/takarakuji/kuji/yearend2024.html",
        "status": "ok",
        "local_path": str(out_path.relative_to(REPO_ROOT)),
        "file_bytes": out_path.stat().st_size,
        "sha256": sha256_file(out_path),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via jabezadvisory.com",
        "zenodo_tier": "public_facts_only",
        "notes": f"Collected {len(records)} annual Nenmatsu Jumbo pages.",
    }


def fetch_in_kerala_lottery() -> dict[str, Any]:
    """Fetch Kerala State Lottery Bumper (2018-2026) and recent Weekly result pages from keralalotteries.net."""
    out_dir = RAW_DIR / "in"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "keralalotteries_net_draws.json"

    index_urls = [
        ("bumper_xmas", "https://www.keralalotteries.net/p/xmas-new-year-bumper-lottery-results.html"),
        ("bumper_summer", "https://www.keralalotteries.net/p/kerala-lottery-results-summer-bumper.html"),
        ("bumper_vishu", "https://www.keralalotteries.net/p/kerala-lottery-results-vishu-bumper.html"),
        ("bumper_monsoon", "https://www.keralalotteries.net/p/kerala-lottery-results-monsoon-bumper.html"),
        ("bumper_onam", "https://www.keralalotteries.net/p/onam-thiruvonam-bumper-lottery-results.html"),
        ("bumper_pooja", "https://www.keralalotteries.net/p/kerala-lottery-results-pooja-bumper.html"),
        ("weekly_recent", "https://www.keralalotteries.net/p/kerala-lottery-old-result.html"),
    ]

    result_links: dict[str, dict[str, str]] = {}
    for category, idx_url in index_urls:
        try:
            r = requests.get(idx_url, headers=HEADERS, timeout=20)
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            for tr in soup.select("table tr"):
                txt = tr.get_text(" | ", strip=True)
                m_date = re.search(r"(\d{2})[-./](\d{2})[-./](\d{4})", txt)
                a = tr.find("a", href=True)
                if not a:
                    continue
                href = a["href"].strip()
                if href.startswith("/"):
                    href = "https://www.keralalotteries.net" + href
                if "keralalotteries.net/20" not in href or not href.endswith(".html"):
                    continue
                if "prize-structure" in href.lower():
                    continue
                if href not in result_links:
                    result_links[href] = {
                        "url": href,
                        "category": category,
                        "index_text": txt,
                        "date_hint": f"{m_date.group(3)}-{m_date.group(2)}-{m_date.group(1)}" if m_date else "",
                    }
        except Exception as exc:
            print(f"  [WARN] Kerala index {category}: {exc}")

    print(f"  [Kerala] Discovered {len(result_links)} draw result pages; fetching...")

    def fetch_detail(meta: dict[str, str]) -> dict[str, Any] | None:
        url = meta["url"]
        for attempt in range(2):
            try:
                r = requests.get(url, headers=HEADERS, timeout=18)
                if r.status_code == 200 and len(r.content) > 1000:
                    soup = BeautifulSoup(r.text, "html.parser")
                    title = soup.title.get_text(" ", strip=True) if soup.title else ""
                    body = soup.get_text("\n", strip=True)
                    # Keep focused text around prize section (first 6000 chars of main body)
                    idx = body.find("1st Prize")
                    if idx < 0:
                        idx = body.find("First Prize")
                    snippet = body[max(0, idx - 400) : idx + 2000] if idx >= 0 else body[:2500]
                    return {**meta, "title": title, "snippet": snippet}
            except Exception:
                time.sleep(1.0)
        return None

    pages = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for res in ex.map(fetch_detail, list(result_links.values())):
            if res is not None:
                pages.append(res)

    payload = {
        "source": "keralalotteries.net",
        "accessed_at": utc_now_iso(),
        "total_pages": len(pages),
        "pages": pages,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK ] in_kerala_state_lottery ({len(pages)} draw pages) -> {out_path.name}")
    return {
        "source_id": f"{AGENT_SLUG}_in_kerala_lottery_draws",
        "title": "India Kerala State Lottery Historical Bumper (2018-2026) & Weekly Results (keralalotteries.net)",
        "url": "https://www.keralalotteries.net/p/onam-thiruvonam-bumper-lottery-results.html",
        "status": "ok",
        "local_path": str(out_path.relative_to(REPO_ROOT)),
        "file_bytes": out_path.stat().st_size,
        "sha256": sha256_file(out_path),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via keralalotteries.net",
        "zenodo_tier": "public_facts_only",
        "notes": f"Collected {len(pages)} official Kerala Bumper & weekly draw result bulletins.",
    }


def main() -> None:
    results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(download_one, item) for item in DIRECT_FILES]
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            results.append(res)
            if res["status"] == "ok":
                print(f"[OK ] {res['source_id']:48s} {res['file_bytes']:10,d} B")
            else:
                print(f"[ERR] {res['source_id']:48s} {res.get('error')}")

    results.append(fetch_jp_nenmatsu_jumbo())
    results.append(fetch_in_kerala_lottery())

    results.sort(key=lambda x: x["source_id"])
    log_path = RAW_DIR / "direct_manifest.json"
    log_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    ok_b = sum(r.get("file_bytes", 0) for r in results if r.get("status") == "ok")
    ok_n = sum(1 for r in results if r.get("status") == "ok")
    print(f"\nDirect downloads done: {ok_n}/{len(results)} OK ({ok_b / (1024*1024):.2f} MB) -> {log_path}")


if __name__ == "__main__":
    main()
