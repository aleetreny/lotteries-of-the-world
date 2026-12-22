#!/usr/bin/env python3
"""Step 1: Download all raw Wave 2 European draw archives into data/raw/agent_w2_europe_draws_expansion/.

Every raw artifact is saved verbatim (or as gzipped structured raw payload for paginated
APIs/HTML tables) before parsing, and full metadata is written to _download_meta.json
for SHA-256 provenance registration in sources_manifest.csv.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import gzip
import json
import re
import sys
import time
from datetime import date
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter

REPO_ROOT = Path(__file__).resolve().parents[3]
AGENT_SLUG = "agent_w2_europe_draws_expansion"
RAW_DIR = REPO_ROOT / "data" / "raw" / AGENT_SLUG
RAW_DIR.mkdir(parents=True, exist_ok=True)

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def make_session(pool_size: int = 16) -> requests.Session:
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
    timeout: int = 30,
    retries: int = 3,
    force: bool = False,
) -> tuple[bool, Path, str]:
    out = RAW_DIR / rel_path
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 100 and not force:
        return True, out, "cached"
    last_err = ""
    for attempt in range(retries):
        try:
            r = session.get(url, timeout=timeout, allow_redirects=True)
            if r.status_code == 200 and len(r.content) > 0:
                out.write_bytes(r.content)
                return True, out, "downloaded"
            last_err = f"HTTP {r.status_code} len={len(r.content)}"
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
        time.sleep(0.8 * (attempt + 1))
    return False, out, last_err


# ---------------------------------------------------------------------------
# Group A: Direct static files (GitHub, HuggingFace, official archives)
# ---------------------------------------------------------------------------
STATIC_SOURCES: list[dict[str, Any]] = [
    {
        "source_id": f"{AGENT_SLUG}_it_lotto_1871_2016_silop",
        "rel_path": "italy/it_lotto_1871_2016_silop.csv",
        "url": "http://www.silop.it/archivi/lottoItalia/archivio_dal1871_al08032016.csv",
        "title": "Italy Gioco del Lotto historical wheel archive 1871-2016 (Silop archival compilation)",
        "license_or_terms": "Official Public Draw Results (Italian State Lotto historical draw facts, 1871-2016)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": f"{AGENT_SLUG}_es_gordo_primitiva_1993_2026_xlsx",
        "rel_path": "spain/es_el_gordo_primitiva_1993_2026_lotoideas.xlsx",
        "url": "https://docs.google.com/spreadsheets/d/e/2PACX-1vRR678qNlN_3p2dAxRG0LULS6EYmBbEmpfVhCEmsYky6eiuEH3o_mCRc4c2_EevPru_3BJfSV0QwpG8/pub?output=xlsx",
        "title": "Spain El Gordo de la Primitiva complete multi-sheet archive 1993-2026 (LotoIdeas; includes 1993-2005 6/49 r01)",
        "license_or_terms": "Official Public Draw Results (SELAE draw facts via LotoIdeas open spreadsheet)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": f"{AGENT_SLUG}_se_lottohistorik_db",
        "rel_path": "sweden/se_lottohistorik_raw.db",
        "url": "https://raw.githubusercontent.com/frekelof/Lottohistorik/main/lottohistorik_raw.db",
        "title": "Sweden Svenska Spel Lotto historical SQLite archive 1980-2024 (frekelof/Lottohistorik)",
        "license_or_terms": "Open GitHub Repository (frekelof/Lottohistorik; official Svenska Spel draw facts)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": f"{AGENT_SLUG}_cz_sportka_csv",
        "rel_path": "czechia/cz_sportka_1994_2026.csv",
        "url": "https://raw.githubusercontent.com/jerry00769/Sportka/main/sportka.csv",
        "title": "Czechia Sazka Sportka 6/49 historical draw archive 1994-2026 (jerry00769/Sportka)",
        "license_or_terms": "Open GitHub Repository (jerry00769/Sportka; official Sazka/Allwyn draw facts)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": f"{AGENT_SLUG}_pt_totoloto_jsc_jsonl",
        "rel_path": "portugal/pt_totoloto_jsc_history.jsonl",
        "url": "https://raw.githubusercontent.com/hmiguel/jsc-history/main/totoloto.jsonl",
        "title": "Portugal Jogos Santa Casa Totoloto 5/49+1/13 archive 2011-2026 (hmiguel/jsc-history)",
        "license_or_terms": "Open GitHub Repository (hmiguel/jsc-history; official Jogos Santa Casa draw facts)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": f"{AGENT_SLUG}_rs_loto7_github_csv",
        "rel_path": "serbia/rs_loto7_github_results.csv",
        "url": "https://raw.githubusercontent.com/forsing/Loto7-arhiva-Srbija/main/results.csv",
        "title": "Serbia Loto 7/39 cross-verification archive 2012-2026 (forsing/Loto7-arhiva-Srbija)",
        "license_or_terms": "Open GitHub Repository (forsing/Loto7-arhiva-Srbija; official State Lottery of Serbia draw facts)",
        "zenodo_tier": "public_facts_only",
    },
    # --- HuggingFace CC BY 4.0 Jackpot/Winner Enrichment ---
    {
        "source_id": f"{AGENT_SLUG}_hf_euromillions",
        "rel_path": "enrichment/hf_euromillions_results.csv",
        "url": "https://huggingface.co/datasets/lottopredictions/euromillions-results/resolve/main/euromillions-results.csv",
        "title": "EuroMillions complete draws with advertised jackpots & winners 2004-2026 (HF lottopredictions, CC BY 4.0)",
        "license_or_terms": "CC BY 4.0 (HuggingFace lottopredictions/euromillions-results; official draw facts)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": f"{AGENT_SLUG}_hf_eurojackpot",
        "rel_path": "enrichment/hf_eurojackpot_results.csv",
        "url": "https://huggingface.co/datasets/lottopredictions/eurojackpot-results/resolve/main/eurojackpot-results.csv",
        "title": "Eurojackpot complete draws with advertised jackpots & winners 2012-2026 (HF lottopredictions, CC BY 4.0)",
        "license_or_terms": "CC BY 4.0 (HuggingFace lottopredictions/eurojackpot-results; official draw facts)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": f"{AGENT_SLUG}_hf_la_primitiva",
        "rel_path": "enrichment/hf_la_primitiva_results.csv",
        "url": "https://huggingface.co/datasets/lottopredictions/la-primitiva-results/resolve/main/la-primitiva-results.csv",
        "title": "Spain La Primitiva draws with advertised jackpots & winners (HF lottopredictions, CC BY 4.0)",
        "license_or_terms": "CC BY 4.0 (HuggingFace lottopredictions/la-primitiva-results; official draw facts)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": f"{AGENT_SLUG}_hf_el_gordo_primitiva",
        "rel_path": "enrichment/hf_el_gordo_primitiva_results.csv",
        "url": "https://huggingface.co/datasets/lottopredictions/elgordodelaprimitiva-results/resolve/main/elgordodelaprimitiva-results.csv",
        "title": "Spain El Gordo de la Primitiva draws with jackpots & winners (HF lottopredictions, CC BY 4.0)",
        "license_or_terms": "CC BY 4.0 (HuggingFace lottopredictions/elgordodelaprimitiva-results; official draw facts)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": f"{AGENT_SLUG}_hf_pl_lotto",
        "rel_path": "enrichment/hf_pl_lotto_results.csv",
        "url": "https://huggingface.co/datasets/lottopredictions/lotto-poland-results/resolve/main/lotto-poland-results.csv",
        "title": "Poland Lotto 6/49 draws with jackpots & winners (HF lottopredictions, CC BY 4.0)",
        "license_or_terms": "CC BY 4.0 (HuggingFace lottopredictions/lotto-poland-results; official draw facts)",
        "zenodo_tier": "open_cc",
    },
    # --- Official FDJ EuroMillions 2016-2026 ZIPs (for official winner/payout verification) ---
    *[
        {
            "source_id": f"{AGENT_SLUG}_fdj_em_{code}",
            "rel_path": f"enrichment/fdj_euromillions_{code}.zip",
            "url": f"https://www.sto.api.fdj.fr/anonymous/service-draw-info/v3/documentations/1a2b3c4d-9876-4562-b3fc-2c963f66{code}",
            "title": f"FDJ Official EuroMillions Archive ZIP ({desc}) for Tier-1 winner & payout verification",
            "license_or_terms": "Official Public Draw Results (FDJ France Open Historical Archives)",
            "zenodo_tier": "public_facts_only",
        }
        for code, desc in [
            ("afc6", "2016-2019"),
            ("afd6", "2019-2020"),
            ("afe6", "2020-2026"),
        ]
    ],
]


# ---------------------------------------------------------------------------
# Group B: Official Operator / REST API Paginated Downloads
# ---------------------------------------------------------------------------
def fetch_slovenia_loto(session: requests.Session, force: bool = False) -> dict[str, Any]:
    rel = "slovenia/si_loto_1991_2026.json.gz"
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000 and not force:
        print(f"  [cached] si_loto -> {rel}", flush=True)
    else:
        def fetch_year(yr: int) -> tuple[int, list[dict[str, Any]]]:
            s = make_session(4)
            draws: list[dict[str, Any]] = []
            seen_dates: set[str] = set()
            for page in range(1, 8):
                url = f"https://www.loterija.si/loto/rezultati?year={yr}&page={page}"
                html = ""
                for att in range(3):
                    try:
                        r = s.get(url, timeout=18)
                        if r.status_code == 200:
                            html = r.text
                            break
                    except Exception:
                        pass
                    time.sleep(0.5 * (att + 1))
                if not html:
                    break
                soup = BeautifulSoup(html, "html.parser")
                loto_pane = soup.select_one("#loto")
                if not loto_pane:
                    break
                elems = loto_pane.select(".archive-element")
                if not elems:
                    break
                added = 0
                for el in elems:
                    d_el = el.select_one("h3.date, .date")
                    if not d_el:
                        continue
                    d_txt = d_el.get_text(" ", strip=True)
                    if str(yr) not in d_txt:
                        continue
                    prim = [n.get_text(strip=True) for n in el.select(".number.bg-prim")]
                    add = []
                    for n in el.select(".number.additional, .number.bg-second"):
                        # Strip sr-only text
                        for sr in n.select(".sr-only"):
                            sr.decompose()
                        val = n.get_text(strip=True)
                        if val:
                            add.append(val)
                    key = f"{d_txt}|{','.join(prim)}|{','.join(add)}"
                    if key in seen_dates:
                        continue
                    seen_dates.add(key)
                    draws.append({"date_raw": d_txt, "main": prim, "bonus": add})
                    added += 1
                if added == 0:
                    break
            return yr, draws

        by_year: dict[str, list[dict[str, Any]]] = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for yr, drs in ex.map(fetch_year, range(1991, 2027)):
                by_year[str(yr)] = drs
        total = sum(len(v) for v in by_year.values())
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"years": by_year, "total_raw": total, "accessed_at": utc_now()}, f, ensure_ascii=False)
        print(f"  [OK] si_loto: {total:,} draws across {len(by_year)} years -> {rel} ({out.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_si_loto_official",
        "rel_path": rel,
        "url": "https://www.loterija.si/loto/rezultati?year=1991..2026",
        "title": "Slovenia Loterija Slovenije Loto official archive 1991-2026 (7/39+1 and 6/44+1)",
        "license_or_terms": "Official Public Draw Results (Loterija Slovenije d.d.)",
        "zenodo_tier": "public_facts_only",
        "accessed_at": utc_now(),
    }


def fetch_spain_once_cupon(force: bool = False) -> dict[str, Any]:
    rel = "spain/es_once_cupon_1996_2026.json.gz"
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000 and not force:
        print(f"  [cached] es_once_cupon -> {rel}", flush=True)
    else:
        ym_list: list[tuple[int, int]] = []
        for yr in range(1996, 2027):
            for mo in range(1, 13):
                ym_list.append((yr, mo))

        def fetch_ym(ym: tuple[int, int]) -> tuple[str, list[dict[str, Any]]]:
            yr, mo = ym
            s = make_session(4)
            url = f"https://www.juegosonce.es/historico-resultados-cupones-once?mes={mo:02d}&anio={yr}"
            html = ""
            for att in range(3):
                try:
                    r = s.get(url, timeout=18)
                    if r.status_code == 200:
                        html = r.text
                        break
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            if not html:
                return f"{yr:04d}-{mo:02d}", []
            soup = BeautifulSoup(html, "html.parser")
            records: list[dict[str, Any]] = []
            # Each draw is inside a div with class ORD, VIE, DOM, BON, EXT, etc. containing span.num
            for sp in soup.select("span.num"):
                num_txt = sp.get_text(strip=True)
                if not re.fullmatch(r"\d{5}", num_txt):
                    continue
                # Walk up to card container with date
                cur = sp
                card_cls = ""
                for _ in range(8):
                    if cur is None:
                        break
                    txt = cur.get_text(" ", strip=True)
                    if re.search(r"\b\d{1,2}\s+de\s+[a-záéíóú]+", txt, re.I):
                        card_cls = " ".join(cur.get("class") or [])
                        break
                    cur = cur.parent
                if cur is None:
                    continue
                card_txt = re.sub(r"\s+", " ", cur.get_text(" | ", strip=True))
                seq_el = cur.select_one("span.sequence")
                serie = seq_el.get_text(strip=True) if seq_el else ""
                records.append({
                    "ym": f"{yr:04d}-{mo:02d}",
                    "card_class": card_cls,
                    "number": num_txt,
                    "serie": serie,
                    "text": card_txt[:220],
                })
            return f"{yr:04d}-{mo:02d}", records

        by_ym: dict[str, list[dict[str, Any]]] = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            for ym_s, recs in ex.map(fetch_ym, ym_list):
                if recs:
                    by_ym[ym_s] = recs
        total = sum(len(v) for v in by_ym.values())
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"months": by_ym, "total_raw": total, "accessed_at": utc_now()}, f, ensure_ascii=False)
        print(f"  [OK] es_once_cupon: {total:,} records across {len(by_ym)} months -> {rel} ({out.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_es_once_official",
        "rel_path": rel,
        "url": "https://www.juegosonce.es/historico-resultados-cupones-once?mes=01..12&anio=1996..2026",
        "title": "Spain ONCE official historical Cupón archive 1996-2026 (Cupón Diario, Cuponazo, Sueldazo, Extraordinarios)",
        "license_or_terms": "Official Public Draw Results (ONCE — Organización Nacional de Ciegos Españoles)",
        "zenodo_tier": "public_facts_only",
        "accessed_at": utc_now(),
    }


def fetch_serbia_lotostatistika(force: bool = False) -> dict[str, Any]:
    rel = "serbia/rs_lotostatistika_wp_posts.json.gz"
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000 and not force:
        print(f"  [cached] rs_lotostatistika -> {rel}", flush=True)
    else:
        s = make_session(10)
        r0 = s.get("https://lotostatistika.rs/wp-json/wp/v2/posts", params={"per_page": 100, "page": 1, "_fields": "id,date,title,content"}, timeout=20)
        total_pages = int(r0.headers.get("X-WP-TotalPages", "1"))
        all_posts: list[dict[str, Any]] = []
        if r0.status_code == 200:
            all_posts.extend(r0.json())

        def fetch_page(p: int) -> list[dict[str, Any]]:
            ss = make_session(4)
            for att in range(3):
                try:
                    rr = ss.get(
                        "https://lotostatistika.rs/wp-json/wp/v2/posts",
                        params={"per_page": 100, "page": p, "_fields": "id,date,title,content"},
                        timeout=20,
                    )
                    if rr.status_code == 200:
                        return rr.json()
                except Exception:
                    pass
                time.sleep(0.8 * (att + 1))
            return []

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            for batch in ex.map(fetch_page, range(2, total_pages + 1)):
                all_posts.extend(batch)

        # Strip HTML cleanly to save disk space while keeping full draw text
        slim = []
        for p in all_posts:
            title = p.get("title", {}).get("rendered", "")
            content = re.sub(r"<[^>]+>", " ", p.get("content", {}).get("rendered", ""))
            content = re.sub(r"\s+", " ", content).strip()
            slim.append({"id": p.get("id"), "post_date": p.get("date"), "title": title, "text": content[:600]})

        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"total_pages": total_pages, "posts": slim, "accessed_at": utc_now()}, f, ensure_ascii=False)
        print(f"  [OK] rs_lotostatistika: {len(slim):,} WP posts across {total_pages} pages -> {rel} ({out.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_rs_lotostatistika_wp",
        "rel_path": rel,
        "url": "https://lotostatistika.rs/wp-json/wp/v2/posts",
        "title": "Serbia Loto 7/39 historical draw archive 2008-2026 in drawn order (lotostatistika.rs WP REST API; incl. 2015-07-28 Kolo 59)",
        "license_or_terms": "Official Public Draw Results (State Lottery of Serbia draw facts via lotostatistika.rs)",
        "zenodo_tier": "public_facts_only",
        "accessed_at": utc_now(),
    }


def fetch_veikkaus_eurojackpot(force: bool = False) -> dict[str, Any]:
    rel = "enrichment/veikkaus_eurojackpot_2012_2026.json.gz"
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000 and not force:
        print(f"  [cached] veikkaus_ej -> {rel}", flush=True)
    else:
        weeks: list[str] = []
        for yr in range(2012, 2027):
            for wk in range(1, 54):
                try:
                    d = date.fromisocalendar(yr, wk, 1)
                    if d < date(2012, 3, 19) or d > date(2026, 12, 22):
                        continue
                    weeks.append(f"{yr}-W{wk:02d}")
                except ValueError:
                    continue

        def get_wk(wk: str) -> list[dict[str, Any]]:
            s = make_session(4)
            url = f"https://www.veikkaus.fi/api/draw-results/v1/games/EJACKPOT/draws/by-week/{wk}"
            for att in range(3):
                try:
                    r = s.get(url, timeout=15)
                    if r.status_code == 200 and r.text.startswith("["):
                        return r.json()
                    if r.status_code == 404:
                        return []
                except Exception:
                    pass
                time.sleep(0.4 * (att + 1))
            return []

        records: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=14) as ex:
            for batch in ex.map(get_wk, weeks):
                if batch:
                    records.extend(batch)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False)
        print(f"  [OK] veikkaus_ej: {len(records):,} draws ({len(weeks)} weeks) -> {rel} ({out.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_veikkaus_eurojackpot_api",
        "rel_path": rel,
        "url": "https://www.veikkaus.fi/api/draw-results/v1/games/EJACKPOT/draws/by-week/2012-W12..2026-W51",
        "title": "Eurojackpot official Veikkaus Finland API archive 2012-2026 with jackpots & prize tiers",
        "license_or_terms": "Official Public Draw Results (Veikkaus Oy Finland public draw-results API)",
        "zenodo_tier": "public_facts_only",
        "accessed_at": utc_now(),
    }


# ---------------------------------------------------------------------------
# Group C: Lottolyzer Open Paginated Archives
# ---------------------------------------------------------------------------
def fetch_lottolyzer(slug: str, rel: str, source_id: str, title: str, max_pages_hint: int = 35, force: bool = False) -> dict[str, Any]:
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000 and not force:
        print(f"  [cached] lottolyzer {slug} -> {rel}", flush=True)
    else:
        s = make_session(10)

        def fetch_page(p: int) -> tuple[int, list[list[str]]]:
            url = f"https://en.lottolyzer.com/history/{slug}/page/{p}/per-page/50/summary-view"
            for att in range(3):
                try:
                    r = s.get(url, timeout=20)
                    if r.status_code == 200:
                        soup = BeautifulSoup(r.text, "html.parser")
                        rows = []
                        for tr in soup.select("table#summary-table tbody tr"):
                            cells = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
                            if cells and cells[0] != "No records found":
                                rows.append(cells)
                        return p, rows
                except Exception:
                    pass
                time.sleep(0.8 * (att + 1))
            return p, []

        # Binary search exact last non-empty page
        lo, hi = 1, max_pages_hint
        while fetch_page(hi)[1]:
            lo = hi
            hi = int(hi * 1.5) + 5
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if fetch_page(mid)[1]:
                lo = mid
            else:
                hi = mid - 1
        total_pages = lo
        pages_map: dict[int, list[list[str]]] = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            for p, rows in ex.map(fetch_page, range(1, total_pages + 1)):
                pages_map[p] = rows
        ordered = []
        for p in range(1, total_pages + 1):
            ordered.extend(pages_map.get(p, []))
        payload = {
            "slug": slug,
            "base_url": f"https://en.lottolyzer.com/history/{slug}/page/1/per-page/50/summary-view",
            "total_pages": total_pages,
            "row_count": len(ordered),
            "accessed_at": utc_now(),
            "rows": ordered,
        }
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        print(f"  [OK] lottolyzer {slug}: {len(ordered):,} rows across {total_pages} pages -> {rel} ({out.stat().st_size:,} B)", flush=True)

    return {
        "source_id": source_id,
        "rel_path": rel,
        "url": f"https://en.lottolyzer.com/history/{slug}/page/1/per-page/50/summary-view",
        "title": title,
        "license_or_terms": "Official Public Draw Results (Facts) via Lottolyzer",
        "zenodo_tier": "public_facts_only",
        "accessed_at": utc_now(),
    }


# ---------------------------------------------------------------------------
# Group D: LotteryExtreme Monthly Archives (non-CAPTCHA POST)
# ---------------------------------------------------------------------------
def _iter_ym(start_ym: tuple[int, int], end_ym: tuple[int, int]) -> list[tuple[int, int]]:
    out = []
    y, m = start_ym
    ey, em = end_ym
    while (y, m) <= (ey, em):
        out.append((y, m))
        m += 1
        if m > 12:
            m = 1
            y += 1
    return out


def fetch_lotteryextreme(
    path: str,
    ym_list: list[tuple[int, int]],
    form_kind: str,
    rel: str,
    source_id: str,
    title: str,
    workers: int = 8,
    force: bool = False,
) -> dict[str, Any]:
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://www.lotteryextreme.com/{path}"
    if out.exists() and out.stat().st_size > 1000 and not force:
        print(f"  [cached] LE {path} -> {rel}", flush=True)
    else:
        s = make_session(workers + 4)

        def fetch_one(ym: tuple[int, int]) -> tuple[str, str]:
            y, m = ym
            ym_str = f"{y:04d}-{m:02d}"
            if form_kind == "mode_month":
                data = {"mode": "month", "year_month": ym_str}
            elif form_kind == "rok_msc":
                data = {"data_rok": str(y), "data_msc": str(m)}
            elif form_kind == "rokmsc":
                data = {"tryb": "rokmsc", "_month": str(m), "_year": str(y)}
            elif form_kind == "xmiesiac":
                data = {"tryb": "xmiesiac", "data_m": str(m), "data_r": str(y)}
            else:
                raise ValueError(form_kind)

            for att in range(3):
                try:
                    r = s.post(url, data=data, timeout=20)
                    if r.status_code == 200:
                        soup = BeautifulSoup(r.text, "html.parser")
                        # Prefer standard result tables; fallback to untagged result tables containing draw dates
                        tbls = soup.select("table.results2, table.results3, table.results, table.lotterygame2")
                        if not tbls:
                            # Find tables without class that contain draw data (IE, SE, BG 6/42)
                            cand = []
                            for t in soup.find_all("table"):
                                cls = t.get("class") or []
                                if cls:
                                    continue
                                txt = t.get_text(" ", strip=True)
                                if (
                                    (str(y) in txt)
                                    and ("LotteryExtreme.com" not in txt[:80])
                                    and len(txt) > 30
                                ):
                                    cand.append(t)
                            # Keep innermost/non-wrapper tables
                            tbls = [t for t in cand if not any(other in t.descendants for other in cand if other is not t)]
                        chunk = "\n".join(str(t) for t in tbls)
                        return ym_str, chunk
                except Exception:
                    pass
                time.sleep(0.8 * (att + 1))
            return ym_str, ""

        months_map: dict[str, str] = {}
        t0 = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for ym_str, chunk in ex.map(fetch_one, ym_list):
                if chunk:
                    months_map[ym_str] = chunk
        dt = time.time() - t0
        payload = {
            "path": path,
            "url": url,
            "form_kind": form_kind,
            "requested_months": len(ym_list),
            "months_collected": len(months_map),
            "accessed_at": utc_now(),
            "months": {k: months_map[k] for k in sorted(months_map)},
        }
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        print(
            f"  [OK] LE {path:30s}: {len(months_map):3d}/{len(ym_list):3d} mos in {dt:5.1f}s -> {rel} ({out.stat().st_size:,} B)",
            flush=True,
        )

    return {
        "source_id": source_id,
        "rel_path": rel,
        "url": url,
        "title": title,
        "license_or_terms": "Official Public Draw Results (Facts) via LotteryExtreme",
        "zenodo_tier": "public_facts_only",
        "accessed_at": utc_now(),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--only", type=str, default="", help="Comma-separated groups: static,official,lottolyzer,le")
    args = parser.parse_args()
    groups = set(args.only.split(",")) if args.only else {"static", "official", "lottolyzer", "le"}

    meta_path = RAW_DIR / "_download_meta.json"
    existing_meta: dict[str, dict[str, Any]] = {}
    if meta_path.exists():
        for e in json.loads(meta_path.read_text(encoding="utf-8")):
            existing_meta[e["source_id"]] = e

    def save_meta(entry: dict[str, Any]) -> None:
        existing_meta[entry["source_id"]] = entry
        ordered = [existing_meta[k] for k in sorted(existing_meta)]
        meta_path.write_text(json.dumps(ordered, indent=2, ensure_ascii=False), encoding="utf-8")

    session = make_session(16)

    if "static" in groups:
        print("\n=== GROUP A: Static files (GitHub / HuggingFace / Silop 1871 / LotoIdeas / FDJ) ===", flush=True)
        for src in STATIC_SOURCES:
            ok, path, status = download_static(session, src["url"], src["rel_path"], force=args.force)
            sz = path.stat().st_size if path.exists() else 0
            print(f"  [{'OK  ' if ok else 'FAIL'}] {src['source_id']:48s} {status} ({sz:,} B)", flush=True)
            if ok:
                save_meta({
                    "source_id": src["source_id"],
                    "rel_path": src["rel_path"],
                    "url": src["url"],
                    "title": src["title"],
                    "license_or_terms": src["license_or_terms"],
                    "zenodo_tier": src["zenodo_tier"],
                    "accessed_at": utc_now(),
                })

    if "official" in groups:
        print("\n=== GROUP B: Official Operator / REST APIs (Slovenia, Spain ONCE, Serbia, Veikkaus EJ) ===", flush=True)
        save_meta(fetch_slovenia_loto(session, force=args.force))
        save_meta(fetch_spain_once_cupon(force=args.force))
        save_meta(fetch_serbia_lotostatistika(force=args.force))
        save_meta(fetch_veikkaus_eurojackpot(force=args.force))

    if "lottolyzer" in groups:
        print("\n=== GROUP C: Lottolyzer Paginated Archives (Switzerland, UK Set For Life, Netherlands) ===", flush=True)
        save_meta(fetch_lottolyzer(
            "switzerland/swiss-lotto",
            "switzerland/ch_swiss_lotto_lottolyzer.json.gz",
            f"{AGENT_SLUG}_ch_swiss_lotto_lottolyzer",
            "Switzerland Swiss Lotto 6/42+1/6 archive 2013-2026 (Lottolyzer; fills 2016-12..2026-12 gap)",
            max_pages_hint=32,
            force=args.force,
        ))
        save_meta(fetch_lottolyzer(
            "united-kingdom/set-for-life-uk",
            "uk/gb_set_for_life_lottolyzer.json.gz",
            f"{AGENT_SLUG}_gb_set_for_life_lottolyzer",
            "UK National Lottery Set For Life complete archive 2019-2026 (Lottolyzer; fills 2021 & 2024-2026)",
            max_pages_hint=20,
            force=args.force,
        ))
        save_meta(fetch_lottolyzer(
            "netherlands/netherlands-lotto",
            "netherlands/nl_lotto_lottolyzer.json.gz",
            f"{AGENT_SLUG}_nl_lotto_lottolyzer",
            "Netherlands Lotto 6/45 archive 2017-2026 (Lottolyzer cross-verification mirror)",
            max_pages_hint=15,
            force=args.force,
        ))

    if "le" in groups:
        print("\n=== GROUP D: LotteryExtreme Monthly Archives (14 European National Games) ===", flush=True)
        le_jobs = [
            ("belgium/lotto-results", _iter_ym((1978, 2), (2026, 12)), "mode_month", "belgium/be_lotto_1978_2026_le.json.gz", f"{AGENT_SLUG}_be_lotto_le", "Belgium Nationale Loterij Lotto complete archive 1978-2026 (LotteryExtreme)"),
            ("portugal/totoloto-results", _iter_ym((1985, 3), (2026, 12)), "mode_month", "portugal/pt_totoloto_1985_2026_le.json.gz", f"{AGENT_SLUG}_pt_totoloto_le", "Portugal Jogos Santa Casa Totoloto complete archive 1985-2026 (LotteryExtreme)"),
            ("slovakia/loto-results", _iter_ym((1957, 4), (2026, 12)), "mode_month", "slovakia/sk_loto_1957_2026_le.json.gz", f"{AGENT_SLUG}_sk_loto_le", "Slovakia TIPOS LOTO 6/49 archive 1957-2026 (LotteryExtreme)"),
            ("greece/joker-results", _iter_ym((2003, 1), (2026, 12)), "mode_month", "greece/gr_tzoker_2003_2026_le.json.gz", f"{AGENT_SLUG}_gr_tzoker_le", "Greece OPAP Tzoker 5/45+1/20 archive 2003-2026 (LotteryExtreme)"),
            ("greece/lotto-results", _iter_ym((2000, 1), (2026, 12)), "mode_month", "greece/gr_lotto_2000_2026_le.json.gz", f"{AGENT_SLUG}_gr_lotto_le", "Greece OPAP Lotto 6/49 archive 2000-2026 (LotteryExtreme)"),
            ("netherlands/lotto-results", _iter_ym((2010, 1), (2026, 12)), "mode_month", "netherlands/nl_lotto_2010_2026_le.json.gz", f"{AGENT_SLUG}_nl_lotto_le", "Netherlands Nederlandse Loterij Lotto 6/45 archive 2010-2026 (LotteryExtreme)"),
            ("denmark/lotto-results", _iter_ym((2012, 1), (2026, 12)), "mode_month", "denmark/dk_lotto_2012_2026_le.json.gz", f"{AGENT_SLUG}_dk_lotto_le", "Denmark Danske Spil Lotto 7/36+1 archive 2012-2026 (LotteryExtreme)"),
            ("iceland/lotto-results", _iter_ym((2000, 1), (2026, 12)), "mode_month", "iceland/is_lotto_2000_2026_le.json.gz", f"{AGENT_SLUG}_is_lotto_le", "Iceland Islensk Getspa Lotto archive 2000-2026 (LotteryExtreme)"),
            ("lithuania/jega-results", _iter_ym((1996, 9), (2026, 12)), "mode_month", "lithuania/lt_jega_1996_2026_le.json.gz", f"{AGENT_SLUG}_lt_jega_le", "Lithuania Olifeja Jega 6/30 archive 1996-2026 (LotteryExtreme)"),
            ("Latvia/keno-results", _iter_ym((2001, 1), (2026, 12)), "mode_month", "latvia/lv_keno_2001_2026_le.json.gz", f"{AGENT_SLUG}_lv_keno_le", "Latvia Latvijas Loto Keno 20/62 archive 2001-2026 (LotteryExtreme)"),
            ("estonia/keno-results", _iter_ym((2014, 1), (2026, 12)), "mode_month", "estonia/ee_keno_2014_2026_le.json.gz", f"{AGENT_SLUG}_ee_keno_le", "Estonia Eesti Loto Keno 20/64 archive 2014-2026 (LotteryExtreme)"),
            ("ireland/lotto-results", _iter_ym((2017, 1), (2017, 12)) + _iter_ym((2020, 1), (2026, 12)), "rok_msc", "ireland/ie_lotto_gaps_2017_2020_2026_le.json.gz", f"{AGENT_SLUG}_ie_lotto_le", "Ireland National Lottery Lotto gap-fill 2017 & 2020-2026 (LotteryExtreme)"),
            ("sweden/lotto-results", _iter_ym((2024, 9), (2026, 12)), "rokmsc", "sweden/se_lotto_2024_2026_le.json.gz", f"{AGENT_SLUG}_se_lotto_le", "Sweden Svenska Spel Lotto 1 & 2 2024-2026 continuation (LotteryExtreme)"),
            ("bulgaria/642-results", _iter_ym((2016, 1), (2026, 12)), "xmiesiac", "bulgaria/bg_toto_6_42_2016_2026_le.json.gz", f"{AGENT_SLUG}_bg_toto_6_42_le", "Bulgaria Sports Totalizator Toto 2 6/42 archive 2016-2026 (LotteryExtreme)"),
        ]
        for path, ym_list, fkind, rel, sid, title in le_jobs:
            save_meta(fetch_lotteryextreme(path, ym_list, fkind, rel, sid, title, workers=8, force=args.force))

    print(f"\nAll requested download groups finished! Total registered artifacts: {len(existing_meta)}", flush=True)


if __name__ == "__main__":
    main()
