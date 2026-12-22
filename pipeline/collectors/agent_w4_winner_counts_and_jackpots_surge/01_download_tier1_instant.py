#!/usr/bin/env python3
"""Module 1: Instant Tier-1 Official PDFs, HuggingFace CC-BY-4.0 Datasets & Bulk Official JSON APIs.

Downloads and caches strictly inside data/raw/agent_w4_winner_counts_and_jackpots_surge/:
  1. USA Mega Millions (HF lottopredictions/mega-millions-results, CC BY 4.0) — 2000-2026
  2. Austria Lotto 6aus45 (Official Win2day / Oesterreichische Lotterien PDFs) — 1986-2026 (ALL 40 years!)
  3. Belgium Lotto (Official Nationale Loterij public v4 API — recent draws + totalSales/wagers)
  4. New Zealand Lotto & Powerball (Official Lotto NZ Pathway API — recent 2025-2026 draws)
"""

from __future__ import annotations

import concurrent.futures
import gzip
import json
import sys
import time
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w4_winner_counts_and_jackpots_surge"
RAW_DIR = DATA_RAW / AGENT_SLUG
RAW_DIR.mkdir(parents=True, exist_ok=True)

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def make_session(pool_size: int = 16) -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": BROWSER_UA})
    adapter = HTTPAdapter(pool_connections=pool_size, pool_maxsize=pool_size)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    return s


def download_static(session: requests.Session, url: str, rel_path: str, timeout: int = 45) -> tuple[bool, Path, str]:
    out = RAW_DIR / rel_path
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 200:
        return True, out, "cached"
    last_err = ""
    for att in range(3):
        try:
            r = session.get(url, timeout=timeout, allow_redirects=True)
            if r.status_code == 200 and len(r.content) > 200:
                out.write_bytes(r.content)
                return True, out, "downloaded"
            last_err = f"HTTP {r.status_code} len={len(r.content)}"
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
        time.sleep(0.8 * (att + 1))
    return False, out, last_err


def fetch_static_tier1(session: requests.Session) -> list[dict[str, Any]]:
    sources: list[dict[str, Any]] = [
        {
            "source_id": f"{AGENT_SLUG}_us_mega_millions_hf",
            "rel_path": "us/hf_mega_millions_results.csv",
            "url": "https://huggingface.co/datasets/lottopredictions/mega-millions-results/resolve/main/mega-millions-results.csv",
            "title": "USA Mega Millions Complete Historical Draws with Jackpots & Winners 1996-2026 (HF lottopredictions, CC BY 4.0)",
            "license_or_terms": "CC BY 4.0 (HuggingFace lottopredictions/mega-millions-results; official draw facts)",
            "zenodo_tier": "open_cc",
            "notes": "Enriches us_mega_millions with exact jackpot_winners (0 and >=1) and USD jackpot_local across 2000-2026 (2,766 draws).",
        },
        {
            "source_id": f"{AGENT_SLUG}_at_win2day_1986_2010",
            "rel_path": "at/lotto-ergebnisse-1986-2010.pdf",
            "url": "https://statics.win2day.at/media-nopagespeed/lotto-ergebnisse-1986-2010.pdf",
            "title": "Austria Lotto 6aus45 Official Archive 1986-2010 with Sechser Winners, Quotas & Drawn Order (win2day / Oesterreichische Lotterien)",
            "license_or_terms": "Official Public Draw Results (Oesterreichische Lotterien / win2day.at Classification: PUBLIC)",
            "zenodo_tier": "public_facts_only",
            "notes": "Official Austrian Lotteries PDF archive covering 1986-09-07 through 2010-05-05 with exact 6er winners (incl. JP/DJP rollovers), ATS/EUR quotas, and drawn order.",
        },
        {
            "source_id": f"{AGENT_SLUG}_at_win2day_2010_2017",
            "rel_path": "at/lotto-ergebnisse-2010-2017.pdf",
            "url": "https://statics.win2day.at/media-nopagespeed/lotto-ergebnisse-2010-2017.pdf",
            "title": "Austria Lotto 6aus45 Official Archive 2010-2017 with Sechser Winners, Quotas & Drawn Order (win2day / Oesterreichische Lotterien)",
            "license_or_terms": "Official Public Draw Results (Oesterreichische Lotterien / win2day.at Classification: PUBLIC)",
            "zenodo_tier": "public_facts_only",
            "notes": "Official Austrian Lotteries PDF archive covering 2010-2017 with exact 6er winners, EUR quotas, and drawn order.",
        },
    ]
    for yr in range(2017, 2027):
        sources.append({
            "source_id": f"{AGENT_SLUG}_at_win2day_{yr}",
            "rel_path": f"at/NN_W2D_STAT_Lotto_{yr}.pdf",
            "url": f"https://statics.win2day.at/media/NN_W2D_STAT_Lotto_{yr}.pdf",
            "title": f"Austria Lotto 6aus45 Official Annual Statistics {yr} with Sechser Winners & Quotas (win2day)",
            "license_or_terms": "Official Public Draw Results (Oesterreichische Lotterien / win2day.at Classification: PUBLIC)",
            "zenodo_tier": "public_facts_only",
            "notes": f"Official Austrian Lotteries {yr} PDF archive with exact 6er winners (incl. JP/DJP/nJP rollovers), EUR prizes, and drawn order.",
        })

    manifest: list[dict[str, Any]] = []
    for src in sources:
        ok, p, msg = download_static(session, src["url"], src["rel_path"])
        print(f"  [{'OK' if ok else 'FAIL'}] {src['source_id']:36s} ({msg}, {p.stat().st_size if ok else 0:,} B)", flush=True)
        if ok:
            manifest.append({
                **src,
                "local_path": str(p.relative_to(REPO_ROOT)),
                "file_bytes": p.stat().st_size,
                "sha256": sha256_file(p),
                "accessed_at": utc_now_iso(),
            })
    return manifest


def fetch_be_official_api(session: requests.Session) -> dict[str, Any] | None:
    rel = "be/be_natlot_api_lotto.json.gz"
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 500:
        print(f"  [cached] be_natlot_api -> {rel}", flush=True)
    else:
        all_draws: list[dict[str, Any]] = []
        for page in range(0, 10):
            url = f"https://apim.prd.natlot.be/api/v4/draw-games/draws/page?page={page}&size=250&gameName=Lotto"
            r = session.get(url, timeout=20)
            if r.status_code != 200:
                break
            d = r.json()
            draws = d.get("draws", [])
            if not draws:
                break
            all_draws.extend(draws)
            if not d.get("nextPageUrl") and len(draws) < 250:
                break
        if not all_draws:
            return None
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"draws": all_draws, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        print(f"  [OK] be_natlot_api: {len(all_draws)} draws -> {rel} ({out.stat().st_size:,} B)", flush=True)
    return {
        "source_id": f"{AGENT_SLUG}_be_natlot_api",
        "rel_path": rel,
        "url": "https://apim.prd.natlot.be/api/v4/draw-games/draws/page?page=0&size=250&gameName=Lotto",
        "title": "Belgium Nationale Loterij Official Lotto v4 API Archive (draws, sales & wagers)",
        "license_or_terms": "Official Public Draw Results (Loterie Nationale / Nationale Loterij Belgium public API)",
        "zenodo_tier": "public_facts_only",
        "notes": "Official Belgian National Lottery API draw metadata with totalSales and totalWagersSold.",
        "local_path": str(out.relative_to(REPO_ROOT)),
        "file_bytes": out.stat().st_size,
        "sha256": sha256_file(out),
        "accessed_at": utc_now_iso(),
    }


def fetch_nz_pathway_api(session: requests.Session) -> dict[str, Any] | None:
    rel = "nz/nz_pathway_official_2025_2026.json.gz"
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000:
        print(f"  [cached] nz_pathway_api -> {rel}", flush=True)
    else:
        r0 = session.get("https://pathway.mylotto.co.nz/api/results/v1/results/lotto", timeout=15)
        latest = int(r0.json()["lotto"]["drawNumber"])
        start_dn = 2545

        def get_dn(dn: int) -> dict[str, Any] | None:
            ss = make_session(4)
            for att in range(3):
                try:
                    r = ss.get(f"https://pathway.mylotto.co.nz/api/results/v1/results/lotto/{dn}", timeout=12)
                    if r.status_code == 200:
                        return r.json()
                    if r.status_code == 404:
                        return None
                except Exception:
                    pass
                time.sleep(0.4 * (att + 1))
            return None

        rows: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            for item in ex.map(get_dn, range(start_dn, latest + 1)):
                if item:
                    rows.append(item)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"start_dn": start_dn, "latest": latest, "draws": rows, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        print(f"  [OK] nz_pathway_api: {len(rows)} draws ({start_dn}..{latest}) -> {rel} ({out.stat().st_size:,} B)", flush=True)
    return {
        "source_id": f"{AGENT_SLUG}_nz_pathway_api",
        "rel_path": rel,
        "url": "https://pathway.mylotto.co.nz/api/results/v1/results/lotto",
        "title": "New Zealand Lotto NZ Official Pathway API Archive (2025-2026 Division 1 Winners & Prize Pools)",
        "license_or_terms": "Official Public Draw Results (Lotto New Zealand official Pathway JSON API)",
        "zenodo_tier": "public_facts_only",
        "notes": "Official Lotto NZ JSON draw results with exact Lotto Div 1 & Powerball Div 1 winners, prizes, and totalPrizePool.",
        "local_path": str(out.relative_to(REPO_ROOT)),
        "file_bytes": out.stat().st_size,
        "sha256": sha256_file(out),
        "accessed_at": utc_now_iso(),
    }


def main() -> None:
    session = make_session(16)
    print("=== Module 1: Instant Tier-1 Official PDFs, HF CC-BY-4.0 & Bulk Official APIs ===", flush=True)
    manifest = fetch_static_tier1(session)
    be = fetch_be_official_api(session)
    if be:
        manifest.append(be)
    nz = fetch_nz_pathway_api(session)
    if nz:
        manifest.append(nz)
    meta_path = RAW_DIR / "_meta_m1.json"
    meta_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Module 1 complete: {len(manifest)} artifacts ({sum(x['file_bytes'] for x in manifest)/1e6:.2f} MB) -> {meta_path}", flush=True)


if __name__ == "__main__":
    main()
