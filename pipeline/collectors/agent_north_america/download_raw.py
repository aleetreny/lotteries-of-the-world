"""Reproducible raw data downloader for agent_north_america (Lottery Atlas).

Downloads authoritative official government open-data exports, state/national
lottery CSVs, US Census Bureau State Government Finances lottery datasets,
and verified CC-BY-4.0 / MIT open archives into data/raw/agent_north_america/.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_north_america"
RAW_DIR = DATA_RAW / AGENT_SLUG
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
}

SOURCES: list[dict[str, Any]] = [
    # --- UNITED STATES: NY STATE OPEN DATA (SOCRATA — PUBLIC DOMAIN / OPEN DATA) ---
    {
        "source_id": "na_ny_powerball",
        "filename": "ny_powerball_d6yy-54nr.csv",
        "title": "NY State Open Data — Lottery Powerball Winning Numbers (Beginning 2010)",
        "url": "https://data.ny.gov/resource/d6yy-54nr.csv?$limit=50000",
        "license_or_terms": "NY Open Data / Public Domain (Official State Government Data)",
        "zenodo_tier": "open_public_domain",
        "notes": "Official NY State Open Data Socrata export (dataset d6yy-54nr); includes Power Play multiplier and Double Play.",
    },
    {
        "source_id": "na_ny_megamillions",
        "filename": "ny_megamillions_5xaw-6ayf.csv",
        "title": "NY State Open Data — Lottery Mega Millions Winning Numbers (Beginning 2002)",
        "url": "https://data.ny.gov/resource/5xaw-6ayf.csv?$limit=50000",
        "license_or_terms": "NY Open Data / Public Domain (Official State Government Data)",
        "zenodo_tier": "open_public_domain",
        "notes": "Official NY State Open Data Socrata export (dataset 5xaw-6ayf); includes Megaplier multiplier.",
    },
    {
        "source_id": "na_ny_cash4life",
        "filename": "ny_cash4life_kwxv-fwze.csv",
        "title": "NY State Open Data — Lottery Cash 4 Life Winning Numbers (2014-2026, Retired)",
        "url": "https://data.ny.gov/resource/kwxv-fwze.csv?$limit=50000",
        "license_or_terms": "NY Open Data / Public Domain (Official State Government Data)",
        "zenodo_tier": "open_public_domain",
        "notes": "Complete historical archive of Cash4Life (2014-06-16 to 2026-02-21 retirement); dataset kwxv-fwze.",
    },
    {
        "source_id": "na_ny_millionaire_for_life",
        "filename": "ny_millionaire_for_life_a4w9-a3tp.csv",
        "title": "NY State Open Data — Lottery Millionaire For Life Winning Numbers (Beginning 2026)",
        "url": "https://data.ny.gov/resource/a4w9-a3tp.csv?$limit=50000",
        "license_or_terms": "NY Open Data / Public Domain (Official State Government Data)",
        "zenodo_tier": "open_public_domain",
        "notes": "Official NY Open Data Socrata export (dataset a4w9-a3tp); launched 2026-02-22 replacing Cash4Life.",
    },
    {
        "source_id": "na_ny_lotto",
        "filename": "ny_lotto_6nbc-h7bj.csv",
        "title": "NY State Open Data — Lottery NY Lotto Winning Numbers (Beginning 2001)",
        "url": "https://data.ny.gov/resource/6nbc-h7bj.csv?$limit=50000",
        "license_or_terms": "NY Open Data / Public Domain (Official State Government Data)",
        "zenodo_tier": "open_public_domain",
        "notes": "Official NY Open Data Socrata export (dataset 6nbc-h7bj); 6/59 + bonus ball from same drum.",
    },
    {
        "source_id": "na_ny_take5",
        "filename": "ny_take5_dg63-4siq.csv",
        "title": "NY State Open Data — Lottery Take 5 Winning Numbers (Beginning 1992)",
        "url": "https://data.ny.gov/resource/dg63-4siq.csv?$limit=50000",
        "license_or_terms": "NY Open Data / Public Domain (Official State Government Data)",
        "zenodo_tier": "open_public_domain",
        "notes": "Official NY Open Data Socrata export (dataset dg63-4siq); includes Evening and Midday draws.",
    },
    {
        "source_id": "na_ny_pick10",
        "filename": "ny_pick10_bycu-cw7c.csv",
        "title": "NY State Open Data — Lottery Pick 10 Winning Numbers (Beginning 1987)",
        "url": "https://data.ny.gov/resource/bycu-cw7c.csv?$limit=50000",
        "license_or_terms": "NY Open Data / Public Domain (Official State Government Data)",
        "zenodo_tier": "open_public_domain",
        "notes": "Official NY Open Data Socrata export (dataset bycu-cw7c); daily 20/80 Keno-style draw.",
    },
    {
        "source_id": "na_ny_daily_win4",
        "filename": "ny_daily_numbers_win4_hsys-3def.csv",
        "title": "NY State Open Data — Lottery Daily Numbers / Win-4 Winning Numbers (Beginning 1980)",
        "url": "https://data.ny.gov/resource/hsys-3def.csv?$limit=50000",
        "license_or_terms": "NY Open Data / Public Domain (Official State Government Data)",
        "zenodo_tier": "open_public_domain",
        "notes": "Official NY Open Data Socrata export (dataset hsys-3def); Midday & Evening 3-digit Numbers and 4-digit Win-4.",
    },
    {
        "source_id": "na_ny_sweet_million",
        "filename": "ny_sweet_million_xjtd-9p3n.csv",
        "title": "NY State Open Data — Lottery Sweet Million Winning Numbers (2009-2014, Retired)",
        "url": "https://data.ny.gov/resource/xjtd-9p3n.csv?$limit=50000",
        "license_or_terms": "NY Open Data / Public Domain (Official State Government Data)",
        "zenodo_tier": "open_public_domain",
        "notes": "Official NY Open Data Socrata export (dataset xjtd-9p3n); retired 6/40 NY game.",
    },
    {
        "source_id": "na_ny_aid_education",
        "filename": "ny_aid_to_education_9ypc-vjiq.csv",
        "title": "NY State Open Data — Lottery Aid to Education (Beginning 2002)",
        "url": "https://data.ny.gov/resource/9ypc-vjiq.csv?$limit=50000",
        "license_or_terms": "NY Open Data / Public Domain (Official State Government Data)",
        "zenodo_tier": "open_public_domain",
        "notes": "Official NY Lottery annual Aid to Education disbursements by fiscal year and school district.",
    },
    # --- UNITED STATES: TEXAS LOTTERY OFFICIAL CSVs ---
    {
        "source_id": "na_tx_powerball",
        "filename": "tx_powerball.csv",
        "title": "Texas Lottery Commission — Official Powerball Winning Numbers CSV (2010-present)",
        "url": "https://www.texaslottery.com/export/sites/lottery/Games/Powerball/Winning_Numbers/powerball.csv",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Official Texas Lottery CSV preserving original ball drawn order; used for cross-verification and drawn_order.",
    },
    {
        "source_id": "na_tx_megamillions",
        "filename": "tx_megamillions.csv",
        "title": "Texas Lottery Commission — Official Mega Millions Winning Numbers CSV (2003-present)",
        "url": "https://www.texaslottery.com/export/sites/lottery/Games/Mega_Millions/Winning_Numbers/megamillions.csv",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Official Texas Lottery CSV preserving original ball drawn order; used for cross-verification and drawn_order.",
    },
    {
        "source_id": "na_tx_lottotexas",
        "filename": "tx_lottotexas.csv",
        "title": "Texas Lottery Commission — Official Lotto Texas Winning Numbers CSV (1992-present)",
        "url": "https://www.texaslottery.com/export/sites/lottery/Games/Lotto_Texas/Winning_Numbers/lottotexas.csv",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official Lotto Texas archive since 1992-11-14 across all 4 matrix regimes (6/50, 6/54, 5/44+1/44, 6/54).",
    },
    {
        "source_id": "na_tx_cashfive",
        "filename": "tx_cashfive.csv",
        "title": "Texas Lottery Commission — Official Cash Five Winning Numbers CSV (1995-present)",
        "url": "https://www.texaslottery.com/export/sites/lottery/Games/Cash_Five/Winning_Numbers/cashfive.csv",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official Texas Cash Five archive since 1995-10-13 across 5/39, 5/37, and 5/35 regimes.",
    },
    {
        "source_id": "na_tx_twostep",
        "filename": "tx_texastwostep.csv",
        "title": "Texas Lottery Commission — Official Texas Two Step Winning Numbers CSV (2001-present)",
        "url": "https://www.texaslottery.com/export/sites/lottery/Games/Texas_Two_Step/Winning_Numbers/texastwostep.csv",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official Texas Two Step archive since 2001-05-18 (4/35 + 1/35).",
    },
    # --- UNITED STATES: NORTH CAROLINA & VIRGINIA OFFICIAL STATE LOTTERY ARCHIVES ---
    {
        "source_id": "na_nc_powerball",
        "filename": "nc_powerball.csv",
        "title": "North Carolina Education Lottery — Official Powerball CSV (2006-present, with Jackpots & Drawn Order)",
        "url": "https://nclottery.com/powerball-download",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Official NCEL CSV covering 2006-05-31 to present with original drawn order, Power Play, Double Play, and advertised jackpots.",
    },
    {
        "source_id": "na_nc_megamillions",
        "filename": "nc_megamillions.csv",
        "title": "North Carolina Education Lottery — Official Mega Millions CSV (2010-present, with Jackpots & Drawn Order)",
        "url": "https://nclottery.com/mega-millions-download",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Official NCEL CSV covering 2010-02-02 to present with original drawn order, Megaplier, and advertised jackpots.",
    },
    {
        "source_id": "na_va_megamillions",
        "filename": "va_megamillions.txt",
        "title": "Virginia Lottery — Official Complete Mega Millions / The Big Game History (1996-present)",
        "url": "https://www.valottery.com/api/v1/downloadall?gameId=15",
        "license_or_terms": "Official Public Draw Results (Facts)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official Virginia Lottery download covering every drawing since The Big Game launch on 1996-09-06.",
    },
    # --- UNITED STATES: OPEN CC-BY-4.0 / MIT HISTORICAL POWERBALL & JACKPOT ARCHIVES ---
    {
        "source_id": "na_hf_powerball_complete",
        "filename": "hf_lottopredictions_powerball_results.csv",
        "title": "Hugging Face (lottopredictions/powerball-results) — Complete Powerball Archive (1992-present, CC-BY-4.0)",
        "url": "https://huggingface.co/datasets/lottopredictions/powerball-results/resolve/main/powerball-results.csv",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "Used for pre-2006 Powerball (1992-04-22 to 2006-05-27) plus draw_number and jackpot_winners; cross-verified against official NY/TX/NC CSVs across 2006-2026.",
    },
    # --- UNITED STATES: US CENSUS BUREAU OFFICIAL PUBLIC DOMAIN FINANCIALS ---
    {
        "source_id": "na_census_gs00statefin02",
        "filename": "census_GS00STATEFIN02.zip",
        "title": "US Census Bureau — Annual Survey of State Government Finances: Income and Apportionment of State-Administered Lottery Funds (GS00STATEFIN02, 2012-2024)",
        "url": "https://www2.census.gov/programs-surveys/state/data/GS00STATEFIN02.zip",
        "license_or_terms": "Public Domain (US Federal Government Work, 17 U.S.C. § 105)",
        "zenodo_tier": "open_public_domain",
        "notes": "Authoritative federal government panel of ticket sales, prizes awarded, administration expenses, and proceeds available for all US states and US aggregate.",
    },
    {
        "source_id": "na_census_lottery_2023_xlsx",
        "filename": "census_2023_lottery_table.xlsx",
        "title": "US Census Bureau — 2023 Income and Apportionment of State-Administered Lottery Funds Table (XLSX)",
        "url": "https://www2.census.gov/programs-surveys/state/tables/2023/2023%20Lottery%20Table.xlsx",
        "license_or_terms": "Public Domain (US Federal Government Work, 17 U.S.C. § 105)",
        "zenodo_tier": "open_public_domain",
        "notes": "Official published Census Excel summary table for FY2023 US state lottery finances.",
    },
    # --- CANADA: HUGGING FACE LOTTIZEN OFFICIAL-SOURCE CC-BY-4.0 ARCHIVES ---
    {
        "source_id": "na_ca_lotto_649",
        "filename": "ca_lotto_6_49_draws.csv",
        "title": "Canada Lottery Draw History (lottizen, CC-BY-4.0) — Lotto 6/49 Complete Archive (1982-present)",
        "url": "https://huggingface.co/datasets/lottizen/canada-lottery-draw-history/resolve/main/lotto_6_49_draws.csv",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "Compiled from official WCLC inception archives, Loto-Quebec, and BCLC PlayNow feeds; 1982-06-12 to present.",
    },
    {
        "source_id": "na_ca_lotto_max",
        "filename": "ca_lotto_max_draws.csv",
        "title": "Canada Lottery Draw History (lottizen, CC-BY-4.0) — Lotto Max Complete Archive (2009-present)",
        "url": "https://huggingface.co/datasets/lottizen/canada-lottery-draw-history/resolve/main/lotto_max_draws.csv",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "Compiled from official WCLC, Loto-Quebec, and PlayNow feeds; spans 7/49 (2009-2019), 7/50 (2019-2026), and 7/52 (2026-04-14+).",
    },
    {
        "source_id": "na_ca_daily_grand",
        "filename": "ca_daily_grand_draws.csv",
        "title": "Canada Lottery Draw History (lottizen, CC-BY-4.0) — Daily Grand Complete Archive (2016-present)",
        "url": "https://huggingface.co/datasets/lottizen/canada-lottery-draw-history/resolve/main/daily_grand_draws.csv",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "Compiled from official WCLC, Loto-Quebec, and PlayNow feeds; 5/49 + 1/7 Grand Number since 2016-10-20.",
    },
    {
        "source_id": "na_ca_jackpot_history",
        "filename": "ca_jackpot_history.csv",
        "title": "Canada Lottery Jackpot History (lottizen, CC-BY-4.0) — Lotto 6/49, Lotto Max & Daily Grand Jackpots",
        "url": "https://huggingface.co/datasets/lottizen/canada-lottery-jackpot-history/resolve/main/jackpot_history.csv",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "Official-sourced jackpot amounts, winners, and Gold Ball jackpots for Canadian national lotteries.",
    },
    {
        "source_id": "na_ca_bc_49",
        "filename": "ca_bc_49_draws.csv",
        "title": "Canada Lottery Draw History (lottizen, CC-BY-4.0) — BC/49 Archive (1992-present)",
        "url": "https://huggingface.co/datasets/lottizen/canada-lottery-draw-history/resolve/main/bc_49_draws.csv",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "BCLC provincial 6/49 + bonus archive compiled from PlayNow official history (1992-01-29 to present).",
    },
    {
        "source_id": "na_ca_quebec_49",
        "filename": "ca_quebec_49_draws.csv",
        "title": "Canada Lottery Draw History (lottizen, CC-BY-4.0) — Québec 49 Archive (1997-present)",
        "url": "https://huggingface.co/datasets/lottizen/canada-lottery-draw-history/resolve/main/quebec_49_draws.csv",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "Loto-Québec provincial 6/49 + bonus archive compiled from Loto-Québec official feed (1997-10-01 to present).",
    },
    {
        "source_id": "na_ca_western_649",
        "filename": "ca_western_6_49_draws.csv",
        "title": "Canada Lottery Draw History (lottizen, CC-BY-4.0) — Western 649 Archive (1999-present)",
        "url": "https://huggingface.co/datasets/lottizen/canada-lottery-draw-history/resolve/main/western_6_49_draws.csv",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "WCLC regional 6/49 + bonus archive compiled from WCLC inception feed (1999-02-10 to present).",
    },
    {
        "source_id": "na_ca_ontario_49",
        "filename": "ca_ontario_49_draws.csv",
        "title": "Canada Lottery Draw History (lottizen, CC-BY-4.0) — Ontario 49 Archive (2010-present)",
        "url": "https://huggingface.co/datasets/lottizen/canada-lottery-draw-history/resolve/main/ontario_49_draws.csv",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "OLG provincial 6/49 + bonus archive (2010-04-07 to present).",
    },
    {
        "source_id": "na_ca_atlantic_49",
        "filename": "ca_atlantic_49_draws.csv",
        "title": "Canada Lottery Draw History (lottizen, CC-BY-4.0) — Atlantic 49 Archive (2015-present)",
        "url": "https://huggingface.co/datasets/lottizen/canada-lottery-draw-history/resolve/main/atlantic_49_draws.csv",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "ALC regional 6/49 + bonus archive compiled from ALC official feed (2015-11-04 to present).",
    },
    {
        "source_id": "na_ca_lottario",
        "filename": "ca_lottario_draws.csv",
        "title": "Canada Lottery Draw History (lottizen, CC-BY-4.0) — Ontario Lottario Archive (2010-present)",
        "url": "https://huggingface.co/datasets/lottizen/canada-lottery-draw-history/resolve/main/lottario_draws.csv",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "OLG Lottario 6/45 + bonus archive (2010-04-03 to present).",
    },
    # --- MEXICO: OFFICIAL LOTERIA NACIONAL (LOTENAL) GOVERNMENT CSV ARCHIVES ---
    {
        "source_id": "na_mx_melate",
        "filename": "mx_melate.csv",
        "title": "Lotería Nacional (México) — Archivo Histórico Oficial Melate (1984-present)",
        "url": "https://www.loterianacional.gob.mx/Documentos/Historicos/Melate.csv",
        "license_or_terms": "Official Public Draw Results (Mexican Government Open Historical Archive)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official Melate archive from Concurso 1 (1984) across all matrix regimes (6/39, 6/44, 6/47, 6/51, 6/56) with BOLSA.",
    },
    {
        "source_id": "na_mx_revancha",
        "filename": "mx_revancha.csv",
        "title": "Lotería Nacional (México) — Archivo Histórico Oficial Melate Revancha",
        "url": "https://www.loterianacional.gob.mx/Documentos/Historicos/Revancha.csv",
        "license_or_terms": "Official Public Draw Results (Mexican Government Open Historical Archive)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official Melate Revancha archive with BOLSA jackpots.",
    },
    {
        "source_id": "na_mx_revanchita",
        "filename": "mx_revanchita.csv",
        "title": "Lotería Nacional (México) — Archivo Histórico Oficial Melate Revanchita",
        "url": "https://www.loterianacional.gob.mx/Documentos/Historicos/Revanchita.csv",
        "license_or_terms": "Official Public Draw Results (Mexican Government Open Historical Archive)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official Melate Revanchita archive with BOLSA jackpots.",
    },
    {
        "source_id": "na_mx_melate_retro",
        "filename": "mx_melate_retro.csv",
        "title": "Lotería Nacional (México) — Archivo Histórico Oficial Melate Retro (6/39 + Adicional)",
        "url": "https://www.loterianacional.gob.mx/Documentos/Historicos/Melate-Retro.csv",
        "license_or_terms": "Official Public Draw Results (Mexican Government Open Historical Archive)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official Melate Retro archive (classic 6/39 + 1 bonus ball format) with BOLSA.",
    },
    {
        "source_id": "na_mx_chispazo",
        "filename": "mx_chispazo.csv",
        "title": "Lotería Nacional (México) — Archivo Histórico Oficial Chispazo (5/28)",
        "url": "https://www.loterianacional.gob.mx/Documentos/Historicos/Chispazo.csv",
        "license_or_terms": "Official Public Draw Results (Mexican Government Open Historical Archive)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official Chispazo archive (5/28 daily draws, 12,400+ draws).",
    },
    {
        "source_id": "na_mx_tris",
        "filename": "mx_tris.csv",
        "title": "Lotería Nacional (México) — Archivo Histórico Oficial Tris (5-Digit Daily)",
        "url": "https://www.loterianacional.gob.mx/Documentos/Historicos/Tris.csv",
        "license_or_terms": "Official Public Draw Results (Mexican Government Open Historical Archive)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official Tris archive (5-digit daily draws 00000-99999, 37,100+ draws).",
    },
    {
        "source_id": "na_mx_ganagato",
        "filename": "mx_ganagato.csv",
        "title": "Lotería Nacional (México) — Archivo Histórico Oficial Gana Gato",
        "url": "https://www.loterianacional.gob.mx/Documentos/Historicos/GanaGato.csv",
        "license_or_terms": "Official Public Draw Results (Mexican Government Open Historical Archive)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official Gana Gato archive (8 positions of 1-5 with BOLSA).",
    },
]


def download_all(force: bool = False) -> None:
    session = requests.Session()
    session.headers.update(HEADERS)

    registry: list[dict[str, Any]] = []
    total_bytes = 0
    failed: list[tuple[str, str]] = []

    for src in SOURCES:
        out_path = RAW_DIR / src["filename"]
        sid = src["source_id"]
        url = src["url"]

        if out_path.exists() and out_path.stat().st_size > 0 and not force:
            print(f"[SKIP] {sid}: {out_path.name} ({out_path.stat().st_size:,} bytes)")
        else:
            ok = False
            last_err = ""
            for attempt in range(1, 4):
                try:
                    t0 = time.time()
                    r = session.get(url, timeout=60)
                    r.raise_for_status()
                    content = r.content
                    if len(content) < 50:
                        raise ValueError(f"Suspiciously small payload ({len(content)} bytes)")
                    # Guard against HTML error pages for CSV/TXT targets
                    if out_path.suffix.lower() in {".csv", ".txt"}:
                        head_l = content[:200].decode("utf-8", errors="ignore").lower()
                        if "<html" in head_l or "<!doctype html" in head_l:
                            raise ValueError(f"Received HTML instead of data file: {head_l[:100]!r}")
                    out_path.write_bytes(content)
                    dt = time.time() - t0
                    print(f"[OK]   {sid}: {out_path.name} ({len(content):,} bytes in {dt:.1f}s)")
                    ok = True
                    break
                except Exception as exc:
                    last_err = str(exc)
                    time.sleep(1.5 * attempt)
            if not ok:
                print(f"[FAIL] {sid}: {last_err}")
                failed.append((sid, last_err))
                continue

        size = out_path.stat().st_size
        total_bytes += size
        registry.append(
            {
                **src,
                "local_path": str(out_path.relative_to(REPO_ROOT)),
                "sha256": sha256_file(out_path),
                "file_bytes": size,
                "accessed_at": utc_now_iso(),
            }
        )

    reg_path = RAW_DIR / "_download_registry.json"
    reg_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    print(f"\nDownloaded/verified {len(registry)}/{len(SOURCES)} files, total {total_bytes / (1024*1024):.2f} MB.")
    if failed:
        print("FAILED SOURCES:", failed)
        sys.exit(1)


if __name__ == "__main__":
    download_all(force="--force" in sys.argv)
