"""Download Mexico, South America, Central America & Caribbean draw expansions.

Closes zero-draw and stale gaps across 10 LATAM/Caribbean jurisdictions:
- Colombia: Baloto & Revancha 2017-2021 (baloto-analisis), official Lotería de Santander
  Open Data (datos.gov.co 4zwu-ra3f), plus 2024-2026 Lotería de Bogotá & Boyacá.
- Mexico: Official LOTENAL Progol.csv & Protouch.csv archived + iconic passive raffles
  (Sorteo Mayor, Sorteo Superior, Sorteo Zodíaco, Sorteo Magno / Gordo de Navidad).
- Argentina: Loto Plus (Tradicional, Match, Desquite, Sale o Sale) & Brinco.
- Chile: Deeper Kino (14/25) & Polla Loto late-2026 extension.
- Uruguay: Deeper 5 de Oro (2025-2026 fill + extension).
- Jamaica: Supreme Ventures Lotto (6/39 + bonus).
- Costa Rica: JPS Lotto (5/41).
- Panama: Lotería Nacional de Beneficencia (Dominical + Miercolito).
- Ecuador: Lotería Nacional (5-digit passive ticket).
- Dominican Republic: Deeper LEIDSA Loto Más & Loto Real (2025-2026).
"""

from __future__ import annotations

import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w2_americas_draws_expansion"
RAW_DIR = DATA_RAW / AGENT_SLUG / "latam"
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


def fetch_bytes(session: requests.Session, url: str, timeout: int = 45) -> bytes:
    for attempt in range(1, 4):
        try:
            r = session.get(url, timeout=timeout)
            r.raise_for_status()
            return r.content
        except Exception:
            if attempt == 3:
                raise
            time.sleep(1.5 * attempt)
    raise RuntimeError("unreachable")


def download_direct_latam(registry: list[dict[str, Any]]) -> None:
    print("=== 1. COLOMBIA & MEXICO DIRECT OFFICIAL / OPEN ARCHIVES ===", flush=True)
    s = make_session()

    # 1a. Colombia Baloto 2017-2021 + full CSV
    direct = [
        ("w2_co_baloto_2017_2021", "co_baloto_historico_2017_2021.json",
         "https://raw.githubusercontent.com/luisepolomercado/baloto-analisis/master/data/historico_2017_2021.json",
         "Colombia Baloto & Revancha — Historical Archive (2017-04-22 to 2021, r02 launch)",
         "Public Draw Results (Facts; compiled from official Baloto records)", "public_facts_only",
         "Closes Baloto & Baloto Revancha 2017-04-22 to 2021-04-28 gap."),
        ("w2_co_baloto_full_csv", "co_baloto_resultados_2017_2026.csv",
         "https://raw.githubusercontent.com/luisepolomercado/baloto-analisis/master/baloto_resultados.csv",
         "Colombia Baloto & Revancha — Unified Historical CSV (2017-2026)",
         "Public Draw Results (Facts; compiled from official Baloto records)", "public_facts_only",
         "Full 5/43+1/16 Baloto & Revancha CSV with sorteo numbers from 2017-04-22 onward."),
        ("w2_mx_progol_csv", "mx_lotenal_progol.csv",
         "https://www.loterianacional.gob.mx/Documentos/Historicos/Progol.csv",
         "Lotería Nacional (México) — Archivo Histórico Oficial Progol (1993-2026)",
         "Official Public Draw Results (Mexican Government Open Historical Archive)", "public_facts_only",
         "Official LOTENAL historical CSV for Progol (archived raw for provenance; sports pool, excluded from matrix ball draws)."),
        ("w2_mx_protouch_csv", "mx_lotenal_protouch.csv",
         "https://www.loterianacional.gob.mx/Documentos/Historicos/Protouch.csv",
         "Lotería Nacional (México) — Archivo Histórico Oficial Protouch (1988-2026)",
         "Official Public Draw Results (Mexican Government Open Historical Archive)", "public_facts_only",
         "Official LOTENAL historical CSV for Protouch (archived raw for provenance; sports pool, excluded from matrix ball draws)."),
    ]
    for sid, fname, url, title, lic, tier, notes in direct:
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 200):
            out.write_bytes(fetch_bytes(s, url, timeout=45))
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

    # 1b. Colombia Official datos.gov.co Lotería de Santander (4zwu-ra3f) Premio Mayor rows
    out_san = RAW_DIR / "co_santander_mayor_4zwu_ra3f.json"
    url_san = "https://www.datos.gov.co/resource/4zwu-ra3f.json?%24limit=50000&%24where=lower(premio)%20like%20%27%25mayor%25%27"
    if not (out_san.exists() and out_san.stat().st_size > 200):
        out_san.write_bytes(fetch_bytes(s, url_san, timeout=60))
    san_rows = json.loads(out_san.read_text(encoding="utf-8"))
    print(f"  [OK] {out_san.name:36s} | {len(san_rows)} rows | {out_san.stat().st_size:,} B", flush=True)
    registry.append({
        "source_id": "w2_co_santander_socrata",
        "title": "Colombia Datos Abiertos (datos.gov.co 4zwu-ra3f) — Resultados Premio Mayor Lotería de Santander",
        "url": url_san,
        "local_path": str(out_san.relative_to(REPO_ROOT)),
        "sha256": sha256_file(out_san),
        "file_bytes": out_san.stat().st_size,
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Colombia Datos Abiertos / Public Domain (Official Government Open Data)",
        "zenodo_tier": "open_public_domain",
        "notes": f"Official Socrata export of Lotería de Santander Premio Mayor results ({len(san_rows)} rows).",
    })


def parse_lotteryguru_page(html: str) -> list[dict[str, Any]]:
    """Parse every draw card from a lotteryguru.com results-history page."""
    draws: list[dict[str, Any]] = []
    if not html or "lg-line" not in html:
        return draws
    # Split on <div class="columns ... lg-line">
    chunks = re.split(r'<div[^>]*class="[^"]*lg-line[^"]*"[^>]*>', html)[1:]
    for ch in chunks:
        # Stop chunk at next major wrapper or jackpot/banner if needed (first 2500 chars covers the card)
        card = ch[:2500]
        dm = re.search(r"<strong>\s*(\d{1,2}\s+[A-Za-z]+)\s*</strong>\s*(\d{4})", card)
        if not dm:
            continue
        date_raw = f"{dm.group(1).strip()} {dm.group(2).strip()}"
        iso_date = None
        for fmt in ("%d %b %Y", "%d %B %Y"):
            try:
                iso_date = datetime.strptime(date_raw, fmt).strftime("%Y-%m-%d")
                break
            except ValueError:
                pass
        if not iso_date:
            continue

        # Collect all <ul> ball groups inside the card (some games like Panama have multiple <ul> for 1st/2nd/3rd prize!)
        ul_blocks = re.findall(r'<ul[^>]*class="([^"]*lg-numbers[^"]*)"[^>]*>(.*?)</ul>', card, re.S)
        if not ul_blocks:
            continue
        groups: list[dict[str, Any]] = []
        for ul_cls, ul_inner in ul_blocks:
            main_vals: list[str] = []
            bonus_vals: list[str] = []
            for li_cls, val in re.findall(r'<li[^>]*class="([^"]*)"[^>]*>\s*([^<]+?)\s*</li>', ul_inner, re.S):
                v = val.strip()
                if not v:
                    continue
                li_l = li_cls.lower()
                if any(k in li_l for k in ("bonus", "extra", "strong", "special", "star", "super", "power", "plus", "lg-number-additional")):
                    bonus_vals.append(v)
                elif "lg-number" in li_l:
                    main_vals.append(v)
            if main_vals or bonus_vals:
                groups.append({"ul_class": ul_cls, "main": main_vals, "bonus": bonus_vals})
        if not groups:
            continue

        # Also check any text label (e.g., Zodiac sign for Mexico Sorteo Zodíaco or serie for Colombia!)
        extra_text = []
        for tm in re.findall(r'<li[^>]*class="[^"]*lg-(?:sign|zodiac|serie|text|letter)[^"]*"[^>]*>\s*([^<]+?)\s*</li>', card, re.S | re.I):
            extra_text.append(tm.strip())

        draws.append({
            "draw_date": iso_date,
            "groups": groups,
            "extra_text": extra_text if extra_text else None,
        })
    return draws


def collect_lotteryguru_game(
    sid: str,
    fname: str,
    title: str,
    path: str,
    max_pages: int,
    registry: list[dict[str, Any]],
    min_expected_bytes: int = 8000,
) -> None:
    out = RAW_DIR / fname
    existing: list[dict[str, Any]] = []
    if out.exists() and out.stat().st_size > 200:
        try:
            existing = json.loads(out.read_text(encoding="utf-8")).get("draws", [])
        except Exception:
            existing = []

    if out.exists() and out.stat().st_size >= min_expected_bytes and len(existing) >= 80:
        dedup = existing
    else:
        all_rows: list[dict[str, Any]] = list(existing)
        base_url = f"https://lotteryguru.com{path}"
        s = make_session()
        empty_streak = 0
        for p in range(1, max_pages + 1):
            url = base_url if p == 1 else f"{base_url}?page={p}"
            rows: list[dict[str, Any]] = []
            for attempt in range(1, 5):
                try:
                    time.sleep(0.55 if attempt == 1 else 2.5 * attempt)
                    r = s.get(url, timeout=25)
                    if r.status_code == 200:
                        rows = parse_lotteryguru_page(r.text)
                        if rows:
                            break
                        # If page has valid lg-header but truly 0 cards (past end of archive), stop retrying
                        if "lg-line" not in r.text and "lotteryguru" in r.text.lower() and p > 2 and attempt >= 2:
                            break
                    elif r.status_code in (429, 503):
                        time.sleep(4.0 * attempt)
                except Exception:
                    time.sleep(2.0 * attempt)
            if rows:
                all_rows.extend(rows)
                empty_streak = 0
            else:
                empty_streak += 1
                if empty_streak >= 2 and p > 2:
                    break

        # Deduplicate by (draw_date, json(groups))
        seen = set()
        dedup = []
        for r in sorted(all_rows, key=lambda x: x["draw_date"]):
            k = (r["draw_date"], json.dumps(r["groups"], sort_keys=True))
            if k not in seen:
                seen.add(k)
                dedup.append(r)
        out.write_text(
            json.dumps({"source_id": sid, "base_url": base_url, "draws": dedup}, ensure_ascii=False),
            encoding="utf-8",
        )

    first_d = dedup[0]["draw_date"] if dedup else None
    last_d = dedup[-1]["draw_date"] if dedup else None
    print(f"  [OK] {fname:38s} | {len(dedup):4d} draws ({first_d}..{last_d}) | {out.stat().st_size:,} B", flush=True)
    if dedup:
        registry.append({
            "source_id": sid,
            "title": title,
            "url": f"https://lotteryguru.com{path}",
            "local_path": str(out.relative_to(REPO_ROOT)),
            "sha256": sha256_file(out),
            "file_bytes": out.stat().st_size,
            "accessed_at": utc_now_iso(),
            "license_or_terms": "Public Draw Results (Facts; compiled via LotteryGuru archive)",
            "zenodo_tier": "public_facts_only",
            "notes": f"Historical draw results across pages 1-{max_pages} ({len(dedup)} unique draws, {first_d} to {last_d}).",
        })


def main() -> None:
    registry: list[dict[str, Any]] = []
    download_direct_latam(registry)

    print("\n=== 2. LATAM, CARIBBEAN & MEXICO PASSIVE RAFFLES (LOTTERYGURU 20-PAGE ARCHIVES) ===", flush=True)
    lg_targets = [
        # Jamaica
        ("w2_jm_lotto_lg", "lg_jm_lotto.json", "Jamaica Supreme Ventures Lotto — Historical Results (2025-2026)",
         "/jamaica-lottery-results/jm-lotto/jm-lotto-results-history", 20),
        # Costa Rica
        ("w2_cr_lotto_lg", "lg_cr_lotto.json", "Costa Rica JPS Lotto — Historical Results (2025-2026)",
         "/costa-rica-lottery-results/cr-lotto/cr-lotto-results-history", 20),
        # Panama
        ("w2_pa_dominical_lg", "lg_pa_dominical.json", "Panama LNB Dominical — Historical Results (2025-2026)",
         "/panama-lottery-results/pa-dominical/pa-dominical-results-history", 20),
        ("w2_pa_miercolito_lg", "lg_pa_miercolito.json", "Panama LNB Miercolito — Historical Results (2025-2026)",
         "/panama-lottery-results/pa-miercolito/pa-miercolito-results-history", 20),
        # Ecuador
        ("w2_ec_loteria_lg", "lg_ec_loteria_nacional.json", "Ecuador Lotería Nacional — Historical Results (2025-2026)",
         "/ecuador-lottery-results/ec-loteria-nacional/ec-loteria-nacional-results-history", 20),
        # Dominican Republic
        ("w2_do_loto_mas_lg", "lg_do_loto_mas.json", "Dominican Republic LEIDSA Loto Más — Historical Results (2025-2026)",
         "/dominican-republic-lottery-results/do-loto-mas/do-loto-mas-results-history", 20),
        ("w2_do_loto_real_lg", "lg_do_loto_real.json", "Dominican Republic Lotería Real Loto — Historical Results (2025-2026)",
         "/dominican-republic-lottery-results/do-loto-real/do-loto-real-results-history", 20),
        # Uruguay
        ("w2_uy_5deoro_lg", "lg_uy_5_de_oro.json", "Uruguay 5 de Oro — Historical Results (2025-2026)",
         "/uruguay-lottery-results/uy-5-de-oro/uy-5-de-oro-results-history", 20),
        # Chile
        ("w2_cl_kino_lg", "lg_cl_kino.json", "Chile Lotería de Concepción Kino — Historical Results (2025-2026)",
         "/chile-lottery-results/cl-kino/cl-kino-results-history", 20),
        ("w2_cl_loto_lg", "lg_cl_polla_loto.json", "Chile Polla Chilena Loto — Historical Results (2025-2026)",
         "/chile-lottery-results/cl-loto/cl-loto-results-history", 20),
        # Argentina
        ("w2_ar_brinco_lg", "lg_ar_brinco.json", "Argentina Lotería de Santa Fe Brinco — Historical Results (2025-2026)",
         "/argentina-lottery-results/ar-brinco/ar-brinco-results-history", 20),
        ("w2_ar_loto_trad_lg", "lg_ar_loto_plus_tradicional.json", "Argentina LOTBA Loto Plus Tradicional — Historical Results (2025-2026)",
         "/argentina-lottery-results/ar-loto-plus-tradicional/ar-loto-plus-tradicional-results-history", 20),
        ("w2_ar_loto_match_lg", "lg_ar_loto_plus_match.json", "Argentina LOTBA Loto Plus Match — Historical Results (2025-2026)",
         "/argentina-lottery-results/ar-loto-plus-match/ar-loto-plus-match-results-history", 20),
        ("w2_ar_loto_desq_lg", "lg_ar_loto_plus_desquite.json", "Argentina LOTBA Loto Plus Desquite — Historical Results (2025-2026)",
         "/argentina-lottery-results/ar-loto-plus-desquite/ar-loto-plus-desquite-results-history", 20),
        ("w2_ar_loto_sos_lg", "lg_ar_loto_plus_sale_o_sale.json", "Argentina LOTBA Loto Plus Sale o Sale — Historical Results (2025-2026)",
         "/argentina-lottery-results/ar-loto-plus-sale-o-sale/ar-loto-plus-sale-o-sale-results-history", 20),
        # Mexico Passive Raffles
        ("w2_mx_mayor_lg", "lg_mx_sorteo_mayor.json", "Mexico LOTENAL Sorteo Mayor — Historical Results (2024-2026)",
         "/mexico-lottery-results/mx-lotenal-mayor/mx-lotenal-mayor-results-history", 20),
        ("w2_mx_superior_lg", "lg_mx_sorteo_superior.json", "Mexico LOTENAL Sorteo Superior — Historical Results (2024-2026)",
         "/mexico-lottery-results/mx-lotenal-superior/mx-lotenal-superior-results-history", 20),
        ("w2_mx_zodiaco_lg", "lg_mx_sorteo_zodiaco.json", "Mexico LOTENAL Sorteo Zodíaco — Historical Results (2024-2026)",
         "/mexico-lottery-results/mx-lotenal-zodiaco/mx-lotenal-zodiaco-results-history", 20),
        ("w2_mx_magno_lg", "lg_mx_sorteo_magno.json", "Mexico LOTENAL Sorteo Magno / Gordo de Navidad — Historical Results (2023-2026)",
         "/mexico-lottery-results/mx-lotenal-magno/mx-lotenal-magno-results-history", 20),
        # Colombia Bogota & Boyaca 2024-2026
        ("w2_co_bogota_lg", "lg_co_loteria_bogota.json", "Colombia Lotería de Bogotá — Historical Results (2024-2026)",
         "/colombia-lottery-results/co-loteria-de-bogota/co-loteria-de-bogota-results-history", 20),
        ("w2_co_boyaca_lg", "lg_co_loteria_boyaca.json", "Colombia Lotería de Boyacá — Historical Results (2024-2026)",
         "/colombia-lottery-results/co-loteria-de-boyaca/co-loteria-de-boyaca-results-history", 20),
    ]
    for sid, fname, title, path, mp in lg_targets:
        collect_lotteryguru_game(sid, fname, title, path, mp, registry)

    reg_path = RAW_DIR / "_registry_latam.json"
    reg_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    tot_mb = sum(x["file_bytes"] for x in registry) / (1024 * 1024)
    print(f"\nLATAM & CARIBBEAN DOWNLOAD COMPLETE: {len(registry)} files, {tot_mb:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
