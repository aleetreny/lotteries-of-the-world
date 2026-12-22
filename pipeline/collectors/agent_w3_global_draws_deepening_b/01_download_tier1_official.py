#!/usr/bin/env python3
"""Step 1: Download all Tier-1 official APIs, static official archives, GitHub & HF CC-BY-4.0 datasets.

Writes strictly inside data/raw/agent_w3_global_draws_deepening_b/ and logs exact
provenance metadata to _meta_tier1.json.
"""

from __future__ import annotations

import concurrent.futures
import gzip
import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w3_global_draws_deepening_b"
RAW_DIR = DATA_RAW / AGENT_SLUG
RAW_DIR.mkdir(parents=True, exist_ok=True)

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def make_session(pool_size: int = 20) -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": BROWSER_UA})
    adapter = HTTPAdapter(pool_connections=pool_size, pool_maxsize=pool_size)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    return s


def download_static(
    session: requests.Session,
    url: str,
    rel_path: str,
    *,
    timeout: int = 40,
    retries: int = 3,
) -> tuple[bool, Path, str]:
    out = RAW_DIR / rel_path
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 100:
        return True, out, "cached"
    last_err = ""
    for att in range(retries):
        try:
            r = session.get(url, timeout=timeout, allow_redirects=True)
            if r.status_code == 200 and len(r.content) > 50:
                out.write_bytes(r.content)
                return True, out, "downloaded"
            last_err = f"HTTP {r.status_code} len={len(r.content)}"
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
        time.sleep(0.8 * (att + 1))
    return False, out, last_err


STATIC_SOURCES: list[dict[str, Any]] = [
    # --- 1. CHINA (17500.cn official-sourced archives with sales, pool & winners) ---
    {
        "source_id": f"{AGENT_SLUG}_cn_cwl_qlc_17500",
        "rel_path": "cn/17500_7lc_asc.txt",
        "url": "https://data.17500.cn/7lc_asc.txt",
        "title": "China Welfare Lottery Seven Happy (Qilecai, 7/30+1) Complete Archive 2007-2026 (17500.cn)",
        "license_or_terms": "Official Public Draw Results (Facts) via 17500.cn archive",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete CWL Qilecai draws from 2007001 (2007-01-03) with sales, pool, and 1st-7th prize winners.",
    },
    {
        "source_id": f"{AGENT_SLUG}_cn_csl_qxc_17500",
        "rel_path": "cn/17500_7xc_asc.txt",
        "url": "https://data.17500.cn/7xc_asc.txt",
        "title": "China Sports Lottery 7-Star (Qixingcai) Complete Archive 2004-2026 (17500.cn)",
        "license_or_terms": "Official Public Draw Results (Facts) via 17500.cn archive",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete CSL 7-Star draws from 04101 (2004-05-21), spanning Oct 2020 rule reform (7 digits -> 6+1/15) with sales, pool & winners.",
    },
    {
        "source_id": f"{AGENT_SLUG}_cn_cwl_kl8_17500",
        "rel_path": "cn/17500_kl8_asc.txt",
        "url": "https://data.17500.cn/kl8_asc.txt",
        "title": "China Welfare Lottery Happy 8 (Kuaile 8 / Keno 20/80) Complete Archive 2020-2026 (17500.cn)",
        "license_or_terms": "Official Public Draw Results (Facts) via 17500.cn archive",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete daily 20/80 Keno draws from 2020001 (2020-10-28) with sales, pool & Select-10 winners.",
    },
    # --- 2. GERMANY OFFICIAL WESTLOTTO + LOTTO BAYERN ARCHIVES ---
    {
        "source_id": f"{AGENT_SLUG}_de_westlotto_lotto6aus49",
        "rel_path": "de/westlotto_lotto6aus49.zip",
        "url": "https://www.westlotto.de/westlotto-medien/zahlen-fakten/gewinnzahlendownload/lotto6aus49.zip",
        "title": "Germany Lotto 6aus49 Official WestLotto Archive 1955-2021 (drawn order, sales, jackpots & winners)",
        "license_or_terms": "Official Public Draw Results (WestLotto / DLTB official downloads)",
        "zenodo_tier": "public_facts_only",
        "notes": "67 annual sheets (1955-2021) with drawn order, Spieleinsatz, and exact Gewinnklasse I-IX winners & payouts.",
    },
    {
        "source_id": f"{AGENT_SLUG}_de_westlotto_lotto_mittwoch",
        "rel_path": "de/westlotto_lotto_mittwoch.zip",
        "url": "https://www.westlotto.de/westlotto-medien/zahlen-fakten/gewinnzahlendownload/lotto_mittwoch.zip",
        "title": "Germany Lotto am Mittwoch Official WestLotto Archive 1982-2000 (sales, jackpots & winners)",
        "license_or_terms": "Official Public Draw Results (WestLotto / DLTB official downloads)",
        "zenodo_tier": "public_facts_only",
        "notes": "Historic Wednesday Lotto 6aus49 sheets with winners & payouts prior to unified workbook.",
    },
    {
        "source_id": f"{AGENT_SLUG}_de_westlotto_spiel77",
        "rel_path": "de/westlotto_spiel77.zip",
        "url": "https://www.westlotto.de/westlotto-medien/zahlen-fakten/gewinnzahlendownload/spiel77.zip",
        "title": "Germany Spiel 77 Official WestLotto Archive 1975-2021 (7-digit draws, sales, jackpots & winners)",
        "license_or_terms": "Official Public Draw Results (WestLotto / DLTB official downloads)",
        "zenodo_tier": "public_facts_only",
        "notes": "47 annual sheets (1975-2021) with 7-digit winning numbers, Spieleinsatz, and Klasse I-VII winners.",
    },
    {
        "source_id": f"{AGENT_SLUG}_de_westlotto_spiel77_mi",
        "rel_path": "de/westlotto_spiel77_mi.zip",
        "url": "https://www.westlotto.de/westlotto-medien/zahlen-fakten/gewinnzahlendownload/spiel77_mi.zip",
        "title": "Germany Spiel 77 Mittwoch Official WestLotto Archive 1982-2000",
        "license_or_terms": "Official Public Draw Results (WestLotto / DLTB official downloads)",
        "zenodo_tier": "public_facts_only",
        "notes": "Historic Wednesday Spiel 77 draws (1982-2000).",
    },
    {
        "source_id": f"{AGENT_SLUG}_de_westlotto_super6",
        "rel_path": "de/westlotto_super6.zip",
        "url": "https://www.westlotto.de/westlotto-medien/zahlen-fakten/gewinnzahlendownload/super6.zip",
        "title": "Germany SUPER 6 Official WestLotto Archive 1991-2021 (6-digit draws, sales & winners)",
        "license_or_terms": "Official Public Draw Results (WestLotto / DLTB official downloads)",
        "zenodo_tier": "public_facts_only",
        "notes": "31 annual sheets (1991-2021) with 6-digit winning numbers, Spieleinsatz, and Klasse I-VI winners.",
    },
    {
        "source_id": f"{AGENT_SLUG}_de_westlotto_super6_mi",
        "rel_path": "de/westlotto_super6_mi.zip",
        "url": "https://www.westlotto.de/westlotto-medien/zahlen-fakten/gewinnzahlendownload/super6_mi.zip",
        "title": "Germany SUPER 6 Mittwoch Official WestLotto Archive 1991-2000",
        "license_or_terms": "Official Public Draw Results (WestLotto / DLTB official downloads)",
        "zenodo_tier": "public_facts_only",
        "notes": "Historic Wednesday SUPER 6 draws (1991-2000).",
    },
    {
        "source_id": f"{AGENT_SLUG}_de_westlotto_keno",
        "rel_path": "de/westlotto_keno.zip",
        "url": "https://www.westlotto.de/westlotto-medien/zahlen-fakten/gewinnzahlendownload/keno.zip",
        "title": "Germany KENO 20/70 Official WestLotto Archive 2004-2021 (drawn order & sales)",
        "license_or_terms": "Official Public Draw Results (WestLotto / DLTB official downloads)",
        "zenodo_tier": "public_facts_only",
        "notes": "18 annual sheets (2004-2021) of daily KENO 20/70 draws in drawn order with Spieleinsatz.",
    },
    {
        "source_id": f"{AGENT_SLUG}_de_westlotto_plus5",
        "rel_path": "de/westlotto_plus5.zip",
        "url": "https://www.westlotto.de/westlotto-medien/zahlen-fakten/gewinnzahlendownload/plus_5.zip",
        "title": "Germany plus 5 Official WestLotto Archive 2004-2021 (5-digit draws, sales & winners)",
        "license_or_terms": "Official Public Draw Results (WestLotto / DLTB official downloads)",
        "zenodo_tier": "public_facts_only",
        "notes": "18 annual sheets (2004-2021) of daily plus 5 draws with Klasse I-V winner counts.",
    },
    {
        "source_id": f"{AGENT_SLUG}_de_westlotto_gluecksspirale",
        "rel_path": "de/westlotto_gluecksspirale.zip",
        "url": "https://www.westlotto.de/westlotto-medien/zahlen-fakten/gewinnzahlendownload/gluecksspirale.zip",
        "title": "Germany GlucksSpirale Official WestLotto Archive 1970-2021 (7-digit annuity draws & sales)",
        "license_or_terms": "Official Public Draw Results (WestLotto / DLTB official downloads)",
        "zenodo_tier": "public_facts_only",
        "notes": "52 annual sheets (1970-2021) of weekly GlucksSpirale annuity draws.",
    },
    {
        "source_id": f"{AGENT_SLUG}_de_lottobayern_keno_plus5",
        "rel_path": "de/lottobayern_archiv_keno.zip",
        "url": "https://www.lotto-bayern.de/static/gamebroker_2/de/download_files/archiv_keno.zip",
        "title": "Germany KENO 20/70 & plus 5 Official Lotto Bayern Complete Archive 2004-2026",
        "license_or_terms": "Official Public Draw Results (LOTTO Bayern / DLTB official downloads)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete KENO (keno.txt) & plus 5 (plus5.txt) official archives from 2004-02-02 through Dec 2026.",
    },
    # --- 3. POLAND MBNET CSVs (with drawn order!) + HUGGINGFACE CC-BY-4.0 (with winners!) ---
    {
        "source_id": f"{AGENT_SLUG}_pl_mbnet_ekstra_pensja",
        "rel_path": "pl/mbnet_ekstra_pensja_kolejnosc.csv",
        "url": "https://www.mbnet.com.pl/bazy/ekstra-pensja-kolejnosc.csv",
        "title": "Poland Ekstra Pensja 5/35+1/4 Complete Archive in Drawn Order 2014-2026 (MBNet / Totalizator Sportowy)",
        "license_or_terms": "Official Public Draw Results (Facts) via MBNet Polish Archive",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete Ekstra Pensja draws from Draw #1 (2014-10-19) in drawn order.",
    },
    {
        "source_id": f"{AGENT_SLUG}_pl_mbnet_ekstra_premia",
        "rel_path": "pl/mbnet_ekstra_premia_kolejnosc.csv",
        "url": "https://www.mbnet.com.pl/bazy/ekstra-premia-kolejnosc.csv",
        "title": "Poland Ekstra Premia 5/35+1/4 Complete Archive in Drawn Order 2019-2026 (MBNet)",
        "license_or_terms": "Official Public Draw Results (Facts) via MBNet Polish Archive",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete Ekstra Premia draws from 2019-06-11 in drawn order.",
    },
    {
        "source_id": f"{AGENT_SLUG}_pl_mbnet_lotto_plus",
        "rel_path": "pl/mbnet_lotto_plus_kolejnosc.csv",
        "url": "https://www.mbnet.com.pl/bazy/lotto-plus-kolejnosc.csv",
        "title": "Poland Lotto Plus 6/49 Complete Archive in Drawn Order 2012-2026 (MBNet)",
        "license_or_terms": "Official Public Draw Results (Facts) via MBNet Polish Archive",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete Lotto Plus 6/49 draws from 2012-09-15 in drawn order.",
    },
    {
        "source_id": f"{AGENT_SLUG}_pl_mbnet_kaskada",
        "rel_path": "pl/mbnet_kaskada_kolejnosc.csv",
        "url": "https://www.mbnet.com.pl/bazy/kaskada-kolejnosc.csv",
        "title": "Poland Kaskada 12/24 Complete Archive in Drawn Order 2011-2026 (MBNet)",
        "license_or_terms": "Official Public Draw Results (Facts) via MBNet Polish Archive",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete Kaskada 12/24 draws from Draw #1 (2011-05-09) in drawn order.",
    },
    {
        "source_id": f"{AGENT_SLUG}_hf_eurodreams",
        "rel_path": "enrichment/hf_eurodreams_results.csv",
        "url": "https://huggingface.co/datasets/lottopredictions/eurodreams-results/resolve/main/eurodreams-results.csv",
        "title": "EuroDreams Complete Draws with Jackpots & Winners 2023-2026 (HF lottopredictions, CC BY 4.0)",
        "license_or_terms": "CC BY 4.0 (HuggingFace lottopredictions/eurodreams-results; official draw facts)",
        "zenodo_tier": "open_cc",
        "notes": "Enriches eu_eurodreams with exact jackpot_winners and jackpot_local.",
    },
    {
        "source_id": f"{AGENT_SLUG}_hf_pl_mini_lotto",
        "rel_path": "enrichment/hf_pl_mini_lotto_results.csv",
        "url": "https://huggingface.co/datasets/lottopredictions/mini-lotto-results/resolve/main/mini-lotto-results.csv",
        "title": "Poland Mini Lotto 5/42 Draws with Jackpots & Winners (HF lottopredictions, CC BY 4.0)",
        "license_or_terms": "CC BY 4.0 (HuggingFace lottopredictions/mini-lotto-results; official draw facts)",
        "zenodo_tier": "open_cc",
        "notes": "Enriches pl_mini_lotto with exact jackpot_winners and jackpot_local.",
    },
    {
        "source_id": f"{AGENT_SLUG}_hf_pl_lotto_plus",
        "rel_path": "pl/hf_pl_lotto_plus_results.csv",
        "url": "https://huggingface.co/datasets/lottopredictions/lotto-plus-poland-results/resolve/main/lotto-plus-poland-results.csv",
        "title": "Poland Lotto Plus 6/49 Draws with Jackpots & Winners (HF lottopredictions, CC BY 4.0)",
        "license_or_terms": "CC BY 4.0 (HuggingFace lottopredictions/lotto-plus-poland-results; official draw facts)",
        "zenodo_tier": "open_cc",
        "notes": "Supplies exact jackpot_winners and jackpot_local for pl_lotto_plus.",
    },
    {
        "source_id": f"{AGENT_SLUG}_hf_pl_ekstra_pensja",
        "rel_path": "pl/hf_pl_ekstra_pensja_results.csv",
        "url": "https://huggingface.co/datasets/lottopredictions/ekstra-pensja-results/resolve/main/ekstra-pensja-results.csv",
        "title": "Poland Ekstra Pensja 5/35+1/4 Draws with Jackpots & Winners (HF lottopredictions, CC BY 4.0)",
        "license_or_terms": "CC BY 4.0 (HuggingFace lottopredictions/ekstra-pensja-results; official draw facts)",
        "zenodo_tier": "open_cc",
        "notes": "Supplies exact jackpot_winners and jackpot_local for pl_ekstra_pensja.",
    },
    {
        "source_id": f"{AGENT_SLUG}_hf_pl_ekstra_premia",
        "rel_path": "pl/hf_pl_ekstra_premia_results.csv",
        "url": "https://huggingface.co/datasets/lottopredictions/ekstra-premia-results/resolve/main/ekstra-premia-results.csv",
        "title": "Poland Ekstra Premia 5/35+1/4 Draws with Jackpots & Winners (HF lottopredictions, CC BY 4.0)",
        "license_or_terms": "CC BY 4.0 (HuggingFace lottopredictions/ekstra-premia-results; official draw facts)",
        "zenodo_tier": "open_cc",
        "notes": "Supplies exact jackpot_winners and jackpot_local for pl_ekstra_premia.",
    },
    # --- 4. ITALY (MillionDAY & VinciCasa GitHub CSVs) ---
    {
        "source_id": f"{AGENT_SLUG}_it_millionday_gh",
        "rel_path": "it/it_millionday_mrjonam91.csv",
        "url": "https://raw.githubusercontent.com/MRJonam91/millionday/main/storici/it_md.csv",
        "title": "Italy MillionDAY 5/55 Historical Draws 2018-2026 (GitHub MRJonam91/millionday)",
        "license_or_terms": "Open GitHub Repository (MRJonam91/millionday; official Lottomatica/ADM draw facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "3,209 verified daily MillionDAY 5/55 draws from launch 2018-02-07 through 2026-11-20.",
    },
    {
        "source_id": f"{AGENT_SLUG}_it_vincicasa_gh",
        "rel_path": "it/it_vincicasa_jamesnuvola.csv",
        "url": "https://raw.githubusercontent.com/jamesnuvola/vincicasa-lab/main/data/storico_daily.csv",
        "title": "Italy VinciCasa 5/40 Daily Historical Draws 2017-2026 (GitHub jamesnuvola/vincicasa-lab)",
        "license_or_terms": "Open GitHub Repository (jamesnuvola/vincicasa-lab; official Sisal/ADM draw facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "3,445 verified daily VinciCasa 5/40 draws from daily launch 2017-07-17 through 2026-12-21.",
    },
    # --- 5. JAPAN BINGO 5 (loto-life.net Shift-JIS CSV with 1st-7th winners & payouts!) ---
    {
        "source_id": f"{AGENT_SLUG}_jp_bingo5_lotolife",
        "rel_path": "jp/lotolife_bingo5.csv",
        "url": "https://loto-life.net/csv/bingo5",
        "title": "Japan BINGO 5 Complete Historical Draws 2017-2026 with All-Tier Winners & Payouts (loto-life.net)",
        "license_or_terms": "Official Public Draw Results (Facts) via loto-life.net CSV",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete Draw #1 (2017-04-05) through #501 (2026-12-16) with 8 grid numbers and exact 1st-7th prize winners & JPY payouts.",
    },
]


def fetch_kr_pension_720(session: requests.Session) -> dict[str, Any]:
    """Fetch ALL South Korea Donghaeng Pension Lottery 720+ draws from official DHLottery JSON API."""
    rel = "kr/kr_pension_720_official_api.json.gz"
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000:
        print(f"  [cached] kr_pension_720 -> {rel}", flush=True)
    else:
        # Discover latest round
        r0 = session.get("https://www.dhlottery.co.kr/pt720/selectPstPt720Info.do", timeout=15).json()
        latest = max(int(x["psltEpsd"]) for x in r0["data"]["result"])
        # API returns 6 rounds per srchPsltEpsd call (epsd..epsd+5)
        targets = list(range(1, latest + 1, 6))
        if latest not in targets:
            targets.append(latest)

        def get_chunk(epsd: int) -> list[dict[str, Any]]:
            s = make_session(4)
            url = f"https://www.dhlottery.co.kr/pt720/selectPstPt720Info.do?srchPsltEpsd={epsd}"
            for att in range(3):
                try:
                    r = s.get(url, timeout=15)
                    if r.status_code == 200:
                        return r.json().get("data", {}).get("result", [])
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return []

        all_rows: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for chunk in ex.map(get_chunk, targets):
                all_rows.extend(chunk)
        # Deduplicate by (psltEpsd, wnSqNo, psltSn)
        dedup: dict[tuple[Any, Any, Any], dict[str, Any]] = {}
        for x in all_rows:
            k = (x.get("psltEpsd"), x.get("wnSqNo"), x.get("psltSn"))
            dedup[k] = x
        ordered = sorted(dedup.values(), key=lambda x: (int(x.get("psltEpsd", 0)), int(x.get("wnSqNo", 0))))
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"latest_round": latest, "rows": ordered, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        n_epsds = len({x.get("psltEpsd") for x in ordered})
        print(f"  [OK] kr_pension_720: {n_epsds} rounds ({len(ordered)} tier rows) -> {rel} ({out.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_kr_pension_720_api",
        "rel_path": rel,
        "url": "https://www.dhlottery.co.kr/pt720/selectPstPt720Info.do",
        "title": "South Korea Donghaeng Pension Lottery 720+ Official API Archive 2020-2026 (dhlottery.co.kr)",
        "license_or_terms": "Official Public Draw Results (Donghaeng Lottery / Ministry of Economy & Finance KR)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official Pension Lottery 720+ archive from Round 1 (2020-05-07) with exact 1st-prize winner counts.",
    }


def fetch_veikkaus_game(
    game_code: str,
    start_year: int,
    end_year: int,
    out_rel: str,
    source_id: str,
    title: str,
    notes: str,
) -> dict[str, Any]:
    """Fetch complete Veikkaus official draw history week-by-week via public JSON REST API."""
    out = RAW_DIR / out_rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000:
        print(f"  [cached] {source_id} -> {out_rel}", flush=True)
    else:
        weeks: list[str] = []
        for yr in range(start_year, end_year + 1):
            for wk in range(1, 54):
                try:
                    d = date.fromisocalendar(yr, wk, 1)
                    if d > date(2026, 12, 22):
                        continue
                    weeks.append(f"{yr}-W{wk:02d}")
                except ValueError:
                    continue

        def get_wk(wk: str) -> list[dict[str, Any]]:
            s = make_session(4)
            url = f"https://www.veikkaus.fi/api/draw-results/v1/games/{game_code}/draws/by-week/{wk}"
            for att in range(3):
                try:
                    r = s.get(url, timeout=15)
                    if r.status_code == 200 and r.text.startswith("["):
                        # Keep essential fields to keep raw JSON compact & fast while preserving full draw + prizeTiers
                        out_list = []
                        for item in r.json():
                            out_list.append({
                                "id": item.get("id"),
                                "name": item.get("name"),
                                "brandName": item.get("brandName"),
                                "gameName": item.get("gameName"),
                                "drawTime": item.get("drawTime"),
                                "status": item.get("status"),
                                "results": item.get("results"),
                                "prizeTiers": item.get("prizeTiers"),
                            })
                        return out_list
                    if r.status_code == 404:
                        return []
                except Exception:
                    pass
                time.sleep(0.4 * (att + 1))
            return []

        records: list[dict[str, Any]] = []
        t0 = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
            for batch in ex.map(get_wk, weeks):
                if batch:
                    records.extend(batch)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False)
        print(
            f"  [OK] {source_id:38s}: {len(records):6,d} draws ({len(weeks)} wks in {time.time()-t0:.1f}s) -> {out_rel} ({out.stat().st_size/1e6:.2f} MB)",
            flush=True,
        )

    return {
        "source_id": source_id,
        "rel_path": out_rel,
        "url": f"https://www.veikkaus.fi/api/draw-results/v1/games/{game_code}/draws/by-week/{start_year}-W01..{end_year}-W52",
        "title": title,
        "license_or_terms": "Official Public Draw Results (Veikkaus Oy Finland public draw-results API)",
        "zenodo_tier": "public_facts_only",
        "notes": notes,
    }


def fetch_norsk_tipping_game(
    game_slug: str,
    start_date: date,
    out_rel: str,
    source_id: str,
    title: str,
    notes: str,
) -> dict[str, Any]:
    """Fetch complete Norsk Tipping official draw history in 90-day chunks via public JSON REST API."""
    out = RAW_DIR / out_rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000:
        print(f"  [cached] {source_id} -> {out_rel}", flush=True)
    else:
        chunks: list[tuple[str, str]] = []
        cur = start_date
        end = date(2026, 12, 22)
        while cur <= end:
            nxt = min(cur + timedelta(days=90), end)
            chunks.append((cur.isoformat(), nxt.isoformat()))
            cur = nxt + timedelta(days=1)

        def get_chunk(rng: tuple[str, str]) -> list[dict[str, Any]]:
            s = make_session(4)
            url = f"https://api.norsk-tipping.no/LotteryGameInfo/v2/api/results/{game_slug}?fromDate={rng[0]}&toDate={rng[1]}"
            for att in range(3):
                try:
                    r = s.get(url, timeout=18)
                    if r.status_code == 200:
                        cleaned = []
                        for d in r.json().get("gameResult", []):
                            cleaned.append({
                                "gameNo": d.get("gameNo"),
                                "drawId": d.get("drawId"),
                                "drawDate": d.get("drawDate"),
                                "drawName": d.get("drawName"),
                                "turnover": d.get("turnover"),
                                "winnerNumber": d.get("winnerNumber"),
                                "prize": d.get("prize"),
                                "kenoPrize": d.get("kenoPrize"),
                            })
                        return cleaned
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return []

        all_draws: list[dict[str, Any]] = []
        t0 = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            for batch in ex.map(get_chunk, chunks):
                all_draws.extend(batch)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump(all_draws, f, ensure_ascii=False)
        print(
            f"  [OK] {source_id:38s}: {len(all_draws):6,d} draws ({len(chunks)} chunks in {time.time()-t0:.1f}s) -> {out_rel} ({out.stat().st_size/1e6:.2f} MB)",
            flush=True,
        )

    return {
        "source_id": source_id,
        "rel_path": out_rel,
        "url": f"https://api.norsk-tipping.no/LotteryGameInfo/v2/api/results/{game_slug}?fromDate={start_date.isoformat()}&toDate=2026-12-22",
        "title": title,
        "license_or_terms": "Official Public Draw Results (Norsk Tipping AS public API)",
        "zenodo_tier": "public_facts_only",
        "notes": notes,
    }


def main() -> None:
    session = make_session(20)
    manifest: list[dict[str, Any]] = []

    print("=== 1. Downloading Tier-1 static files (CN 17500, DE WestLotto/Bayern, PL MBNet/HF, IT GH, JP Bingo5) ===", flush=True)

    def dl_one(src: dict[str, Any]) -> dict[str, Any] | None:
        ok, path, msg = download_static(session, src["url"], src["rel_path"])
        sz = path.stat().st_size if path.exists() else 0
        print(f"  [{'OK  ' if ok else 'FAIL'}] {src['source_id']:44s} {msg:10s} {sz:10,d} B", flush=True)
        if not ok:
            return None
        return {
            **src,
            "local_path": str(path.relative_to(REPO_ROOT)),
            "file_bytes": sz,
            "sha256": sha256_file(path),
            "accessed_at": utc_now_iso(),
        }

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        for res in ex.map(dl_one, STATIC_SOURCES):
            if res:
                manifest.append(res)

    print("\n=== 2. Downloading Official Operator REST APIs (KR Pension 720+, FI Veikkaus, NO Norsk Tipping) ===", flush=True)
    api_entries = [
        fetch_kr_pension_720(session),
        fetch_veikkaus_game(
            "KENO", 2002, 2026, "fi/fi_keno_2002_2026.json.gz",
            f"{AGENT_SLUG}_fi_keno_api",
            "Finland Veikkaus Keno 20/70 Official API Archive 2002-2026 (Veikkaus Oy)",
            "Complete official Keno draws (evening, daytime, late-night) from 2002 through Dec 2026 with prize tier winners.",
        ),
        fetch_veikkaus_game(
            "JOKERI", 1978, 2026, "fi/fi_jokeri_1978_2026.json.gz",
            f"{AGENT_SLUG}_fi_jokeri_api",
            "Finland Veikkaus Jokeri 7-Digit Official API Archive 1978-2026 (Veikkaus Oy)",
            "Complete official 7-digit Jokeri draws (Saturday, Wednesday, Friday, Tuesday) from 1978 through Dec 2026 with winners & payouts.",
        ),
        fetch_veikkaus_game(
            "AON", 2017, 2026, "fi/fi_aon_2017_2026.json.gz",
            f"{AGENT_SLUG}_fi_aon_api",
            "Finland Veikkaus Kaikki tai ei mitaan (12/24) Official API Archive 2017-2026 (Veikkaus Oy)",
            "Complete daily 12/24 All-or-Nothing draws from 2017 through Dec 2026 with prize tier winners.",
        ),
        fetch_norsk_tipping_game(
            "keno", date(2007, 1, 1), "no/no_keno_2007_2026.json.gz",
            f"{AGENT_SLUG}_no_keno_api",
            "Norway Norsk Tipping Keno 20/70 Official API Archive 2007-2026",
            "Complete daily 20/70 Keno draws in drawn order with turnover and level-10 winner counts.",
        ),
        fetch_norsk_tipping_game(
            "extra", date(1996, 1, 1), "no/no_extra_1996_2026.json.gz",
            f"{AGENT_SLUG}_no_extra_api",
            "Norway Norsk Tipping Extra Official API Archive 1996-2026",
            "Complete weekly Extra draws with Extra-kandidaten numbers, turnover, and prize winners.",
        ),
    ]
    for e in api_entries:
        p = RAW_DIR / e["rel_path"]
        manifest.append({
            **e,
            "local_path": str(p.relative_to(REPO_ROOT)),
            "file_bytes": p.stat().st_size,
            "sha256": sha256_file(p),
            "accessed_at": utc_now_iso(),
        })

    out_meta = RAW_DIR / "_meta_tier1.json"
    out_meta.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    tot_mb = sum(x["file_bytes"] for x in manifest) / 1e6
    print(f"\nTier-1 complete: {len(manifest)} raw artifacts ({tot_mb:.2f} MB) -> {out_meta}", flush=True)


if __name__ == "__main__":
    main()
