#!/usr/bin/env python3
"""Step 1: Download all raw European & Spanish lottery archives into data/raw/agent_europe_draws/.

Every single file is saved verbatim on disk before parsing, and metadata (URL,
accessed_at, license_or_terms, zenodo_tier) is written to _download_meta.json
for complete SHA-256 provenance tracking in sources_manifest.csv.
"""

from __future__ import annotations

import concurrent.futures
import gzip
import json
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "agent_europe_draws"
RAW_DIR.mkdir(parents=True, exist_ok=True)

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
WIKI_UA = "LotteryAtlasResearchBot/1.0 (Academic Open Data Research; https://zenodo.org)"


def utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def make_session(ua: str = BROWSER_UA) -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": ua})
    return s


def download_file(
    url: str,
    rel_path: str,
    *,
    ua: str = BROWSER_UA,
    timeout: int = 30,
    retries: int = 3,
    force: bool = False,
) -> tuple[bool, Path, int, str]:
    out = RAW_DIR / rel_path
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 0 and not force:
        return True, out, 200, "cached"
    sess = make_session(ua)
    last_err = ""
    for attempt in range(retries):
        try:
            r = sess.get(url, timeout=timeout, allow_redirects=True)
            if r.status_code == 200 and len(r.content) > 0:
                out.write_bytes(r.content)
                return True, out, r.status_code, "downloaded"
            last_err = f"HTTP {r.status_code} len={len(r.content)}"
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
        time.sleep(0.8 * (attempt + 1))
    return False, out, 0, last_err


# ---------------------------------------------------------------------------
# 1. Static / direct raw downloads
# ---------------------------------------------------------------------------
STATIC_SOURCES: list[dict[str, Any]] = [
    # --- SPAIN ---
    {
        "source_id": "agent_europe_draws_es_el_gordo_wiki",
        "rel_path": "spain/es_el_gordo_navidad_wiki.json",
        "url": "https://es.wikipedia.org/w/api.php?action=parse&page=Anexo:Sorteo_Extraordinario_de_Navidad&prop=text&format=json",
        "title": "Spain El Gordo de Navidad historical winning numbers (1812-2026) via Wikipedia ES",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia; underlying official SELAE draw facts are public facts)",
        "zenodo_tier": "open_cc",
        "ua": WIKI_UA,
    },
    {
        "source_id": "agent_europe_draws_es_el_nino_html",
        "rel_path": "spain/es_el_nino_estadisticas.html",
        "url": "https://www.decimosdeloterias.es/loteria-del-nino/estadisticas/",
        "title": "Spain Sorteo Extraordinario del Nino historical first prizes (1908-2026)",
        "license_or_terms": "Official Public Draw Results (Facts) via DecimosDeLoterias archive",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_es_primitiva_1985_2012",
        "rel_path": "spain/es_la_primitiva_1985_2012.csv",
        "url": "https://docs.google.com/spreadsheets/d/e/2PACX-1vTov1BuA0nkVGTS48arpPFkc9cG7B40Xi3BfY6iqcWTrMwCBg5b50-WwvnvaR6mxvFHbDBtYFKg5IsJ/pub?gid=0&single=true&output=csv",
        "title": "Spain La Primitiva historical draws 1985-2012 (LotoIdeas open sheet)",
        "license_or_terms": "Official Public Draw Results (Facts) via LotoIdeas public CSV",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_es_primitiva_2013_2026",
        "rel_path": "spain/es_la_primitiva_2013_2026.csv",
        "url": "https://docs.google.com/spreadsheets/d/e/2PACX-1vTov1BuA0nkVGTS48arpPFkc9cG7B40Xi3BfY6iqcWTrMwCBg5b50-WwvnvaR6mxvFHbDBtYFKg5IsJ/pub?gid=1&single=true&output=csv",
        "title": "Spain La Primitiva historical draws 2013-2026 (LotoIdeas open sheet)",
        "license_or_terms": "Official Public Draw Results (Facts) via LotoIdeas public CSV",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_es_bonoloto_2013_2026",
        "rel_path": "spain/es_bonoloto_2013_2026.csv",
        "url": "https://docs.google.com/spreadsheets/d/e/2PACX-1vQALTRaLDFfhXOAQmeONPqmFKm9yOiQ4W97rhWgR41BZ7czFsjK5YktD6fnETKHGB9YUnyQ4XBSbhZx/pub?gid=0&single=true&output=csv",
        "title": "Spain BonoLoto historical draws 2013-2026 (LotoIdeas open sheet)",
        "license_or_terms": "Official Public Draw Results (Facts) via LotoIdeas public CSV",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_es_bonoloto_1988_2012",
        "rel_path": "spain/es_bonoloto_1988_2012.csv",
        "url": "https://docs.google.com/spreadsheets/d/e/2PACX-1vQALTRaLDFfhXOAQmeONPqmFKm9yOiQ4W97rhWgR41BZ7czFsjK5YktD6fnETKHGB9YUnyQ4XBSbhZx/pub?gid=1&single=true&output=csv",
        "title": "Spain BonoLoto historical draws 1988-2012 (LotoIdeas open sheet)",
        "license_or_terms": "Official Public Draw Results (Facts) via LotoIdeas public CSV",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_es_gordo_primitiva",
        "rel_path": "spain/es_el_gordo_primitiva_2005_2026.csv",
        "url": "https://docs.google.com/spreadsheets/d/e/2PACX-1vRR678qNlN_3p2dAxRG0LULS6EYmBbEmpfVhCEmsYky6eiuEH3o_mCRc4c2_EevPru_3BJfSV0QwpG8/pub?output=csv",
        "title": "Spain El Gordo de la Primitiva historical draws 2005-2026 (LotoIdeas open sheet)",
        "license_or_terms": "Official Public Draw Results (Facts) via LotoIdeas public CSV",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_es_lototurf",
        "rel_path": "spain/es_lototurf_2005_2026.csv",
        "url": "https://docs.google.com/spreadsheets/d/e/2PACX-1vSQxwVULcm6WNNgABV5yWBAqb-McS26NFgiEbm5qmWoiDYA4Yk4Yxqa5gS1jnRRUiEFPXb_yf7utD8G/pub?output=csv",
        "title": "Spain Lototurf historical draws 2005-2026 (LotoIdeas open sheet)",
        "license_or_terms": "Official Public Draw Results (Facts) via LotoIdeas public CSV",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_es_eurodreams_xcheck",
        "rel_path": "spain/es_eurodreams_lotoideas.csv",
        "url": "https://docs.google.com/spreadsheets/d/e/2PACX-1vTZzm-CTUj3li4EdfW1ImthPdc0AGIymq8tbuwPiqjW0OL4F1MWO5G6PfPEtNvLJcY8MpJo4apayTip/pub?output=csv",
        "title": "EuroDreams draws 2023-2026 via LotoIdeas (cross-verification mirror)",
        "license_or_terms": "Official Public Draw Results (Facts) via LotoIdeas public CSV",
        "zenodo_tier": "public_facts_only",
    },
    # --- FRANCE & PAN-EUROPEAN (FDJ OFFICIAL 24 ZIPS) ---
    *[
        {
            "source_id": f"agent_europe_draws_fdj_{slug}_{code}",
            "rel_path": f"france_fdj/fdj_{slug}_{code}.zip",
            "url": f"https://www.sto.api.fdj.fr/anonymous/service-draw-info/v3/documentations/1a2b3c4d-9876-4562-b3fc-2c963f66{code}",
            "title": f"FDJ Official Historical Archive ZIP: {desc}",
            "license_or_terms": "Official Public Draw Results (FDJ France Open Historical Archives)",
            "zenodo_tier": "public_facts_only",
        }
        for slug, code, desc in [
            ("loto", "afl6", "Loto 1976-2008"),
            ("loto", "afm6", "Nouveau Loto 2008-2017"),
            ("loto", "afn6", "Loto 2017-2019"),
            ("loto", "afo6", "Loto Feb-Nov 2019"),
            ("loto", "afp6", "Loto Nov 2019-2026"),
            ("superloto", "afh6", "Super Loto 1996-2008"),
            ("superloto", "afi6", "Nouveau Super Loto 2009-2017"),
            ("superloto", "afj6", "Super Loto 2017-2018"),
            ("superloto", "afk6", "Super Loto 2019-2026"),
            ("grandloto", "aff6", "Loto de Noel 2017-2018"),
            ("grandloto", "afg6", "Grand Loto 2019-2025"),
            ("euromillions", "afa8", "EuroMillions 2004-2011 (2/9 stars)"),
            ("euromillions", "afa9", "EuroMillions 2011-2014 (2/11 stars)"),
            ("euromillions", "afb6", "EuroMillions 2014-2016 (2/11 stars)"),
            ("euromillions", "afc6", "EuroMillions 2016-2019 (2/12 stars)"),
            ("euromillions", "afd6", "EuroMillions 2019-2020 (2/12 stars)"),
            ("euromillions", "afe6", "EuroMillions 2020-2026 (2/12 stars)"),
            ("eurodreams", "afa5", "EuroDreams 2023-2026"),
            ("keno", "afq6", "Keno 1993-2013"),
            ("keno", "afr6", "Keno Gagnant a Vie 2013-2018"),
            ("keno", "afs6", "Keno 2018-2020"),
            ("keno", "aft6", "Keno 2020-2025"),
            ("keno", "bft6", "Keno 2025-2026 (16/56)"),
            ("crescendo", "afa7", "Crescendo 2025-2026"),
        ]
    ],
    # --- EUROJACKPOT & GERMANY & AUSTRIA ---
    {
        "source_id": "agent_europe_draws_eu_eurojackpot_devbaris",
        "rel_path": "pan_europe/eu_eurojackpot_devbaris.csv",
        "url": "https://raw.githubusercontent.com/dev-baris/lottery-archive/main/eu/eurojackpot/results.csv",
        "title": "EuroJackpot complete draw history 2012-2026 (dev-baris/lottery-archive)",
        "license_or_terms": "MIT License (GitHub dev-baris/lottery-archive; official draw facts)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "agent_europe_draws_eu_euromillions_daowa_xcheck",
        "rel_path": "pan_europe/eu_euromillions_daowa89.csv",
        "url": "https://raw.githubusercontent.com/daowa89/lottery-archive/main/eu/euromillions/results.csv",
        "title": "EuroMillions 2004-2026 cross-verification mirror (daowa89/lottery-archive)",
        "license_or_terms": "MIT License (GitHub daowa89/lottery-archive; official draw facts)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "agent_europe_draws_de_lotto6aus49",
        "rel_path": "germany/de_lotto_6aus49_daowa89.csv",
        "url": "https://raw.githubusercontent.com/daowa89/lottery-archive/main/de/lotto_6aus49/results.csv",
        "title": "Germany Lotto 6aus49 complete draw archive 1955-2026 (daowa89/lottery-archive)",
        "license_or_terms": "MIT License (GitHub daowa89/lottery-archive; official draw facts)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "agent_europe_draws_at_lotto6aus45",
        "rel_path": "austria/at_lotto_6aus45_daowa89.csv",
        "url": "https://raw.githubusercontent.com/daowa89/lottery-archive/main/at/lotto_6aus45/results.csv",
        "title": "Austria Lotto 6aus45 complete draw archive 1986-2026 (daowa89/lottery-archive)",
        "license_or_terms": "MIT License (GitHub daowa89/lottery-archive; official draw facts)",
        "zenodo_tier": "open_cc",
    },
    # --- ITALY ---
    {
        "source_id": "agent_europe_draws_it_lotto_storico",
        "rel_path": "italy/it_lotto_storico_1939_2026.zip",
        "url": "https://www.brightstarlottery.it/STORICO_ESTRAZIONI_LOTTO/storico.zip",
        "title": "Italy Gioco del Lotto official historical wheel archive 1939-2026 (Brightstar/IGT)",
        "license_or_terms": "Official Public Draw Results (Brightstar Lottery / ADM Italy)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_it_superenalotto_draws",
        "rel_path": "italy/it_superenalotto_draws.csv",
        "url": "https://raw.githubusercontent.com/federicodiluca/la-scimmia-vince/main/data/superenalotto/draws.csv",
        "title": "Italy SuperEnalotto complete draw history 1997-2026 (federicodiluca/la-scimmia-vince)",
        "license_or_terms": "Open GitHub Repository (official Sisal draw facts)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_it_superenalotto_pools",
        "rel_path": "italy/it_superenalotto_pools.csv",
        "url": "https://raw.githubusercontent.com/federicodiluca/la-scimmia-vince/main/data/superenalotto/pools.csv",
        "title": "Italy SuperEnalotto jackpots & prize pools 1997-2026 (federicodiluca/la-scimmia-vince)",
        "license_or_terms": "Open GitHub Repository (official Sisal draw facts)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_it_superenalotto_prizes",
        "rel_path": "italy/it_superenalotto_prizes.csv",
        "url": "https://raw.githubusercontent.com/federicodiluca/la-scimmia-vince/main/data/superenalotto/prizes.csv",
        "title": "Italy SuperEnalotto prize winners breakdown 1997-2026 (federicodiluca/la-scimmia-vince)",
        "license_or_terms": "Open GitHub Repository (official Sisal draw facts)",
        "zenodo_tier": "public_facts_only",
    },
    # --- UK ---
    {
        "source_id": "agent_europe_draws_gb_lotto_merseyworld",
        "rel_path": "uk/gb_lotto_merseyworld_1994_2026.html",
        "url": "http://lottery.merseyworld.com/cgi-bin/lottery?days=2&Machine=Z&Ballset=0&order=0&show=1&year=0&display=CSV",
        "title": "UK National Lottery Lotto complete draw history 1994-2026 (Merseyworld Archive)",
        "license_or_terms": "Official Public Draw Results (Facts) via Merseyworld Lottery Archive",
        "zenodo_tier": "public_facts_only",
    },
    # --- SWITZERLAND ---
    {
        "source_id": "agent_europe_draws_ch_swisslotto",
        "rel_path": "switzerland/ch_swisslotto_1970_2016.csv",
        "url": "https://raw.githubusercontent.com/damoiser/swisslos/master/swisslotto_numbers.csv",
        "title": "Switzerland Swiss Lotto historical draws 1970-2016 (damoiser/swisslos)",
        "license_or_terms": "Open GitHub Repository (official Swisslos draw facts)",
        "zenodo_tier": "public_facts_only",
    },
    # --- HUNGARY (OFFICIAL SZERENCSEJATEK ZRT CSVs) ---
    {
        "source_id": "agent_europe_draws_hu_otos",
        "rel_path": "hungary/hu_otos.csv",
        "url": "https://bet.szerencsejatek.hu/cmsfiles/otos.csv",
        "title": "Hungary Otoslotto (5/90) official archive 1957-2026 (Szerencsejatek Zrt)",
        "license_or_terms": "Official Public Draw Results (Szerencsejatek Zrt open CSV)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_hu_hatos",
        "rel_path": "hungary/hu_hatos.csv",
        "url": "https://bet.szerencsejatek.hu/cmsfiles/hatos.csv",
        "title": "Hungary Hatoslotto (6/45) official archive 1988-2026 (Szerencsejatek Zrt)",
        "license_or_terms": "Official Public Draw Results (Szerencsejatek Zrt open CSV)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_hu_skandi",
        "rel_path": "hungary/hu_skandi.csv",
        "url": "https://bet.szerencsejatek.hu/cmsfiles/skandi.csv",
        "title": "Hungary Skandinav lotto (7/35) official archive 1999-2026 (Szerencsejatek Zrt)",
        "license_or_terms": "Official Public Draw Results (Szerencsejatek Zrt open CSV)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_hu_keno",
        "rel_path": "hungary/hu_keno.csv",
        "url": "https://bet.szerencsejatek.hu/cmsfiles/keno.csv",
        "title": "Hungary Keno (20/80) official archive 1996-2026 (Szerencsejatek Zrt)",
        "license_or_terms": "Official Public Draw Results (Szerencsejatek Zrt open CSV)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_hu_joker",
        "rel_path": "hungary/hu_joker.csv",
        "url": "https://bet.szerencsejatek.hu/cmsfiles/joker.csv",
        "title": "Hungary Joker (6-digit) official archive 1995-2026 (Szerencsejatek Zrt)",
        "license_or_terms": "Official Public Draw Results (Szerencsejatek Zrt open CSV)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_hu_eurojackpot_xcheck",
        "rel_path": "hungary/hu_eurojackpot.csv",
        "url": "https://bet.szerencsejatek.hu/cmsfiles/eurojackpot.csv",
        "title": "EuroJackpot official Hungarian archive 2014-2026 (Szerencsejatek Zrt; cross-check + prizes)",
        "license_or_terms": "Official Public Draw Results (Szerencsejatek Zrt open CSV)",
        "zenodo_tier": "public_facts_only",
    },
    # --- POLAND (TOTALIZATOR SPORTOWY via MBNET) ---
    {
        "source_id": "agent_europe_draws_pl_lotto",
        "rel_path": "poland/pl_dl_lotto_1957_2026.txt",
        "url": "http://www.mbnet.com.pl/dl.txt",
        "title": "Poland Lotto 6/49 (Duzy Lotek) complete archive 1957-2026 (mbnet.com.pl / Totalizator Sportowy)",
        "license_or_terms": "Official Public Draw Results (Facts) via MBNet Polish Archive",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_pl_minilotto",
        "rel_path": "poland/pl_el_minilotto_1976_2026.txt",
        "url": "http://www.mbnet.com.pl/el.txt",
        "title": "Poland Mini Lotto 5/42 complete archive 1976-2026 (mbnet.com.pl / Totalizator Sportowy)",
        "license_or_terms": "Official Public Draw Results (Facts) via MBNet Polish Archive",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "agent_europe_draws_pl_multimulti",
        "rel_path": "poland/pl_ml_multimulti_1996_2026.txt",
        "url": "http://www.mbnet.com.pl/ml.txt",
        "title": "Poland Multi Multi 20/80 complete archive 1996-2026 (mbnet.com.pl / Totalizator Sportowy)",
        "license_or_terms": "Official Public Draw Results (Facts) via MBNet Polish Archive",
        "zenodo_tier": "public_facts_only",
    },
]


def check_github_licenses() -> dict[str, str]:
    sess = make_session(WIKI_UA)
    out = {}
    for repo in [
        "daowa89/lottery-archive",
        "dev-baris/lottery-archive",
        "federicodiluca/la-scimmia-vince",
        "damoiser/swisslos",
    ]:
        found = "Unspecified (Official public draw facts)"
        for br in ["main", "master"]:
            for fn in ["LICENSE", "LICENSE.md", "LICENSE.txt"]:
                r = sess.get(f"https://raw.githubusercontent.com/{repo}/{br}/{fn}", timeout=8)
                if r.status_code == 200 and len(r.text) > 20:
                    first = " ".join(r.text.splitlines()[:3]).strip()
                    found = first[:120]
                    break
            if found != "Unspecified (Official public draw facts)":
                break
        out[repo] = found
    return out


def fetch_yearly_html_bundle(
    name: str,
    url_template: str,
    years: range,
    out_rel: str,
    title: str,
    license_or_terms: str,
    max_workers: int = 8,
) -> dict[str, Any]:
    """Fetch yearly archive HTML pages and bundle them as a gzipped JSON dict {year: html}."""
    out = RAW_DIR / out_rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000:
        print(f"  [cached] {name} -> {out_rel}")
        return {
            "source_id": f"agent_europe_draws_{name}",
            "rel_path": out_rel,
            "url": url_template.format(year=f"{years.start}-{years.stop - 1}"),
            "title": title,
            "license_or_terms": license_or_terms,
            "zenodo_tier": "public_facts_only",
            "accessed_at": utc_now(),
        }

    def _get(yr: int) -> tuple[int, str | None]:
        sess = make_session()
        url = url_template.format(year=yr)
        for attempt in range(3):
            try:
                r = sess.get(url, timeout=20)
                if r.status_code == 200:
                    return yr, r.text
            except Exception:
                pass
            time.sleep(0.5 * (attempt + 1))
        return yr, None

    pages: dict[str, str] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        for yr, html in ex.map(_get, list(years)):
            if html:
                pages[str(yr)] = html
    with gzip.open(out, "wt", encoding="utf-8") as f:
        json.dump(pages, f)
    print(f"  [ok] {name}: {len(pages)}/{len(years)} years -> {out_rel} ({out.stat().st_size/1e6:.2f} MB)")
    return {
        "source_id": f"agent_europe_draws_{name}",
        "rel_path": out_rel,
        "url": url_template.format(year=f"{years.start}-{years.stop - 1}"),
        "title": title,
        "license_or_terms": license_or_terms,
        "zenodo_tier": "public_facts_only",
        "accessed_at": utc_now(),
    }


def fetch_norsk_tipping_lotto(out_rel: str = "norway/no_lotto_1986_2026.json.gz") -> dict[str, Any]:
    """Fetch complete Norwegian Lotto 1986-2026 from official Norsk Tipping API in 14-week chunks."""
    out = RAW_DIR / out_rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000:
        print(f"  [cached] no_lotto -> {out_rel}")
    else:
        chunks: list[tuple[str, str]] = []
        cur = date(1986, 4, 1)
        end = date(2026, 12, 22)
        while cur <= end:
            nxt = min(cur + timedelta(days=98), end)  # <= 15 weeks
            chunks.append((cur.isoformat(), nxt.isoformat()))
            cur = nxt + timedelta(days=1)

        def _get(rng: tuple[str, str]) -> list[dict[str, Any]]:
            sess = make_session()
            url = f"https://api.norsk-tipping.no/LotteryGameInfo/v2/api/results/lotto?fromDate={rng[0]}&toDate={rng[1]}"
            for attempt in range(3):
                try:
                    r = sess.get(url, timeout=15)
                    if r.status_code == 200:
                        return r.json().get("gameResult", [])
                except Exception:
                    pass
                time.sleep(0.5 * (attempt + 1))
            return []

        all_draws: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            for batch in ex.map(_get, chunks):
                all_draws.extend(batch)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump(all_draws, f)
        print(f"  [ok] no_lotto: {len(all_draws)} raw records ({len(chunks)} chunks) -> {out_rel} ({out.stat().st_size/1e6:.2f} MB)")

    return {
        "source_id": "agent_europe_draws_no_lotto_api",
        "rel_path": out_rel,
        "url": "https://api.norsk-tipping.no/LotteryGameInfo/v2/api/results/lotto?fromDate=1986-04-01&toDate=2026-12-22",
        "title": "Norway Lotto official API archive 1986-2026 (Norsk Tipping AS)",
        "license_or_terms": "Official Public Draw Results (Norsk Tipping AS public API)",
        "zenodo_tier": "public_facts_only",
        "accessed_at": utc_now(),
    }


def fetch_veikkaus_game(
    game_code: str,
    start_year: int,
    end_year: int,
    out_rel: str,
    source_id: str,
    title: str,
) -> dict[str, Any]:
    """Fetch complete Veikkaus official draw history week-by-week via REST API."""
    out = RAW_DIR / out_rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000:
        print(f"  [cached] {source_id} -> {out_rel}")
    else:
        weeks: list[str] = []
        for yr in range(start_year, end_year + 1):
            max_w = 52 if yr == end_year else 53
            for wk in range(1, max_w + 1):
                # Validate week exists in ISO calendar
                try:
                    d = date.fromisocalendar(yr, wk, 1)
                    if d > date(2026, 12, 22):
                        continue
                    weeks.append(f"{yr}-W{wk:02d}")
                except ValueError:
                    continue

        def _get(wk: str) -> list[dict[str, Any]]:
            sess = make_session()
            url = f"https://www.veikkaus.fi/api/draw-results/v1/games/{game_code}/draws/by-week/{wk}"
            for attempt in range(3):
                try:
                    r = sess.get(url, timeout=15)
                    if r.status_code == 200 and r.text.startswith("["):
                        return r.json()
                    if r.status_code == 404:
                        return []
                except Exception:
                    pass
                time.sleep(0.4 * (attempt + 1))
            return []

        records: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
            for batch in ex.map(_get, weeks):
                if batch:
                    records.extend(batch)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump(records, f)
        print(f"  [ok] {source_id}: {len(records)} raw draws ({len(weeks)} weeks) -> {out_rel} ({out.stat().st_size/1e6:.2f} MB)")

    return {
        "source_id": source_id,
        "rel_path": out_rel,
        "url": f"https://www.veikkaus.fi/api/draw-results/v1/games/{game_code}/draws/by-week/{start_year}-W01..{end_year}-W51",
        "title": title,
        "license_or_terms": "Official Public Draw Results (Veikkaus Oy Finland public draw-results API)",
        "zenodo_tier": "public_facts_only",
        "accessed_at": utc_now(),
    }


def main() -> None:
    print("=== Checking GitHub repo LICENSE files ===")
    gh_licenses = check_github_licenses()
    for k, v in gh_licenses.items():
        print(f"  {k}: {v}")

    # Update license strings on GitHub sources from actual repo LICENSE files
    for src in STATIC_SOURCES:
        for repo, lic in gh_licenses.items():
            if repo in src["url"]:
                is_open = any(tok in lic.upper() for tok in ("MIT", "APACHE", "CC0", "CC-BY", "BSD", "UNLICENSE"))
                src["license_or_terms"] = f"{lic} (GitHub {repo}; underlying official draw facts)"
                src["zenodo_tier"] = "open_cc" if is_open else "public_facts_only"

    print(f"\n=== Downloading {len(STATIC_SOURCES)} direct raw archives ===")
    manifest_entries: list[dict[str, Any]] = []

    def _dl(src: dict[str, Any]) -> tuple[dict[str, Any], bool, str]:
        ok, path, status, msg = download_file(
            src["url"],
            src["rel_path"],
            ua=src.get("ua", BROWSER_UA),
        )
        entry = {
            "source_id": src["source_id"],
            "rel_path": src["rel_path"],
            "url": src["url"],
            "title": src["title"],
            "license_or_terms": src["license_or_terms"],
            "zenodo_tier": src["zenodo_tier"],
            "accessed_at": utc_now(),
        }
        return entry, ok, f"{msg} ({path.stat().st_size if path.exists() else 0} bytes)"

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        for entry, ok, info in ex.map(_dl, STATIC_SOURCES):
            flag = "OK  " if ok else "FAIL"
            print(f"  [{flag}] {entry['source_id']:48s} {info}")
            if ok:
                manifest_entries.append(entry)

    print("\n=== Downloading multi-year HTML & official Nordic API archives ===")
    manifest_entries.append(
        fetch_yearly_html_bundle(
            name="gb_thunderball_html",
            url_template="https://www.lottery.co.uk/thunderball/results/archive-{year}",
            years=range(1999, 2027),
            out_rel="uk/gb_thunderball_1999_2026_html.json.gz",
            title="UK National Lottery Thunderball yearly archive HTML 1999-2026 (lottery.co.uk)",
            license_or_terms="Official Public Draw Results (Facts) via lottery.co.uk archive",
            max_workers=8,
        )
    )
    manifest_entries.append(
        fetch_yearly_html_bundle(
            name="gb_set_for_life_html",
            url_template="https://www.lottery.co.uk/set-for-life/results/archive-{year}",
            years=range(2019, 2027),
            out_rel="uk/gb_set_for_life_2019_2026_html.json.gz",
            title="UK National Lottery Set For Life yearly archive HTML 2019-2026 (lottery.co.uk)",
            license_or_terms="Official Public Draw Results (Facts) via lottery.co.uk archive",
            max_workers=8,
        )
    )
    manifest_entries.append(
        fetch_yearly_html_bundle(
            name="ie_lotto_html",
            url_template="https://www.irishlottery.com/archive-{year}",
            years=range(1988, 2027),
            out_rel="ireland/ie_lotto_1988_2026_html.json.gz",
            title="Irish National Lottery Lotto yearly archive HTML 1988-2026 (irishlottery.com)",
            license_or_terms="Official Public Draw Results (Facts) via irishlottery.com archive",
            max_workers=8,
        )
    )
    manifest_entries.append(fetch_norsk_tipping_lotto())
    manifest_entries.append(
        fetch_veikkaus_game(
            game_code="LOTTO",
            start_year=1971,
            end_year=2026,
            out_rel="finland/fi_lotto_1971_2026.json.gz",
            source_id="agent_europe_draws_fi_lotto_api",
            title="Finland Veikkaus Lotto official API archive 1971-2026 (Veikkaus Oy)",
        )
    )
    manifest_entries.append(
        fetch_veikkaus_game(
            game_code="VIKING",
            start_year=1993,
            end_year=2026,
            out_rel="pan_europe/eu_vikinglotto_veikkaus_1993_2026.json.gz",
            source_id="agent_europe_draws_eu_vikinglotto_api",
            title="Pan-Nordic Vikinglotto official API archive 1993-2026 (Veikkaus Oy)",
        )
    )

    meta_path = RAW_DIR / "_download_meta.json"
    meta_path.write_text(json.dumps(manifest_entries, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved download metadata for {len(manifest_entries)} raw artifacts -> {meta_path}")


if __name__ == "__main__":
    main()
