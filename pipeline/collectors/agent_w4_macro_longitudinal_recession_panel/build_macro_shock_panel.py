import shutil
"""Master reproducible ETL pipeline for Agent W4-4 (`agent_w4_macro_longitudinal_recession_panel`).

Assembles:
  1. `data/staged/agent_w4_macro_longitudinal_recession_panel/macro_shock_longitudinal_panel.csv`
     (20 canonical columns from `pipeline/schema.py`, covering 44 economies, 1973-2026)
  2. `data/staged/agent_w4_macro_longitudinal_recession_panel/operator_financials.csv`
     (14 canonical columns, strictly emitting ONLY newly verified historical `(operator_id, fiscal_year)`
      records absent from `data/curated/operator_financials.csv` and matching canonical `operator_id`s)
  3. `data/staged/agent_w4_macro_longitudinal_recession_panel/sources_manifest.csv`
     (12 canonical columns with 100% SHA-256 verification of every raw file used)

Usage:
    .venv/bin/python pipeline/collectors/agent_w4_macro_longitudinal_recession_panel/build_macro_shock_panel.py
"""
from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
from pipeline.schema import (  # noqa: E402
    DATA_CURATED,
    DATA_RAW,
    DATA_STAGED,
    build_source_entry,
    write_staged_table,
)

AGENT_SLUG = "agent_w4_macro_longitudinal_recession_panel"
RAW_DIR = DATA_RAW / AGENT_SLUG
STAGED_DIR = DATA_STAGED / AGENT_SLUG
COLLECTOR_DIR = Path(__file__).resolve().parent


# ---------------------------------------------------------------------------
# 1. Macro Baselines (World Bank API v2 + IMF WEO + BLS CPI-U + BIS TWD FX)
# ---------------------------------------------------------------------------
def load_macro_baselines() -> dict[str, Any]:
    """Load WB, IMF WEO, BLS CPI-U, and BIS TWD FX strictly from raw files on disk."""
    wb_files = {
        "gdp_growth": "wb_gdp_growth_NY_GDP_MKTP_KD_ZG.json",
        "unemployment": "wb_unemployment_SL_UEM_TOTL_ZS.json",
        "cpi_inflation": "wb_cpi_inflation_FP_CPI_TOTL_ZG.json",
        "gdp_nominal_usd": "wb_gdp_nominal_NY_GDP_MKTP_CD.json",
        "population": "wb_population_SP_POP_TOTL.json",
        "fx": "wb_fx_official_PA_NUS_FCRF.json",
    }
    wb: dict[str, dict[str, dict[int, float]]] = {}
    for key, fn in wb_files.items():
        payload = json.loads((RAW_DIR / fn).read_text(encoding="utf-8"))
        d: dict[str, dict[int, float]] = {}
        for row in payload["data"]:
            val = row.get("value")
            if val is None:
                continue
            iso3 = row["countryiso3code"]
            yr = int(row["date"])
            d.setdefault(iso3, {})[yr] = float(val)
        wb[key] = d

    imf_files = {
        "gdp_growth": ("imf_weo_NGDP_RPCH.json", 1.0),
        "unemployment": ("imf_weo_LUR.json", 1.0),
        "cpi_inflation": ("imf_weo_PCPIPCH.json", 1.0),
        "gdp_nominal_usd": ("imf_weo_NGDPD.json", 1e9),  # IMF NGDPD is in billions USD
        "population": ("imf_weo_LP.json", 1e6),          # IMF LP is in millions
    }
    imf: dict[str, dict[str, dict[int, float]]] = {}
    for key, (fn, mult) in imf_files.items():
        payload = json.loads((RAW_DIR / fn).read_text(encoding="utf-8"))
        ind_code = next(iter(payload["values"].keys()))
        raw_map = payload["values"][ind_code]
        d = {}
        for iso3, yr_map in raw_map.items():
            for yr_s, val in yr_map.items():
                if val is None or val == "":
                    continue
                d.setdefault(iso3, {})[int(yr_s)] = float(val) * mult
        imf[key] = d

    # BLS CPI-U All Urban Consumers (CUUR0000SA0, 1970-2025)
    bls_raw = json.loads((RAW_DIR / "bls_CUUR0000SA0_CPIAUCNS_1970_2025.json").read_text(encoding="utf-8"))
    by_yr: dict[int, list[float]] = {}
    for obs in bls_raw["data"]:
        period = str(obs.get("period", ""))
        if not period.startswith("M") or period == "M13":
            continue
        val_s = str(obs.get("value", "")).strip()
        try:
            v = float(val_s)
        except ValueError:
            continue  # skips BLS '-' placeholder (e.g. 2025 M10)
        by_yr.setdefault(int(obs["year"]), []).append(v)
    bls_cpi = {yr: sum(vs) / len(vs) for yr, vs in by_yr.items() if vs}
    assert 2025 in bls_cpi and 1973 in bls_cpi, "BLS CPI-U must span 1973-2025"

    # BIS Official Annual TWD/USD FX (1996-2025)
    bis_df = pd.read_csv(RAW_DIR / "bis_fx_twd_annual.csv")
    bis_twd_fx = {int(r["TIME_PERIOD"]): float(r["OBS_VALUE"]) for _, r in bis_df.iterrows()}

    return {"wb": wb, "imf": imf, "bls_cpi": bls_cpi, "bis_twd_fx": bis_twd_fx}


def get_fx(iso3: str, currency: str, year: int, macro: dict[str, Any]) -> tuple[float, str]:
    """Return (local_per_usd, fx_source_tag)."""
    if currency == "USD":
        return 1.0, "USD_PAR"
    if currency == "TWD":
        fx_yr = min(year, max(macro["bis_twd_fx"]))
        return macro["bis_twd_fx"][fx_yr], f"BIS_TWD_{fx_yr}"
    if currency == "EUR":
        emu = macro["wb"]["fx"]["EMU"]
        fx_yr = min(year, max(emu))
        return emu[fx_yr], f"WB_EMU_{fx_yr}"
    d = macro["wb"]["fx"].get(iso3, {})
    if year in d:
        return d[year], f"WB_{iso3}_{year}"
    if year == 2026 and 2025 in d:
        return d[2025], f"WB_{iso3}_2025_FY2526"
    raise KeyError(f"Missing FX for iso3={iso3} currency={currency} year={year}")


def get_macro_fields(iso3: str, year: int, macro: dict[str, Any]) -> tuple[dict[str, float | None], list[str]]:
    """Lookup 5 macro fields with World Bank primary, IMF WEO fallback for TWN & 2025/2026 gaps."""
    out: dict[str, float | None] = {}
    notes_tags: list[str] = []
    imf_used = []
    for k in ["gdp_growth", "unemployment", "cpi_inflation", "gdp_nominal_usd", "population"]:
        val = macro["wb"][k].get(iso3, {}).get(year)
        if val is None:
            val = macro["imf"][k].get(iso3, {}).get(year)
            if val is not None:
                imf_used.append(k)
        out[k] = round(val, 4) if (val is not None and k in ("gdp_growth", "unemployment", "cpi_inflation")) else (
            round(val, 2) if val is not None else None
        )
    if imf_used:
        notes_tags.append(f"IMF WEO fallback for {','.join(imf_used)} ({year})")
    return out, notes_tags


# ---------------------------------------------------------------------------
# 2. Structured Raw File Parsers (100% Programmatic)
# ---------------------------------------------------------------------------
def run_legacy_binary_extractor() -> dict[str, Any]:
    """Invoke extract_legacy_binary_sources.py via uv to parse .mdb and .xls files."""
    script = COLLECTOR_DIR / "extract_legacy_binary_sources.py"
    cmd = ["uv", "run", "--with", "xlrd", "--with", "access-parser", "python3", str(script)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def parse_us_census_all(legacy: dict[str, Any]) -> dict[int, dict[str, Any]]:
    """Parse US Census Bureau State-Administered Lottery Funds (Z51, excl. commissions) 1973-2024."""
    out: dict[int, dict[str, Any]] = {}

    # 1973-1991 from State_Govt_Finances.mdb (reconciles to exact $1,000 at 1992=19,733,008k)
    url_mdb = "https://www2.census.gov/programs-surveys/gov-finances/datasets/historical/State_Govt_Fin.zip"
    for yr_s, rec in legacy["us_census_mdb"].items():
        yr = int(yr_s)
        if 1973 <= yr <= 1991:
            out[yr] = {
                "sales": rec["sales_usd"],
                "prizes": rec.get("prizes_usd"),
                "proceeds": rec.get("proceeds_usd"),
                "url": url_mdb,
                "raw_file": "us_census_State_Govt_Fin.zip",
                "note": "US Census Historical State Govt Finances MDB (Item Z51 ticket sales excl. commissions, US STATE GOVTS).",
            }

    # 1992-1994 text tables
    for yr, fn in [(1992, "us_census_92stlott.txt"), (1993, "us_census_93stlott.txt"), (1994, "us_census_94stlott.txt")]:
        txt = (RAW_DIR / fn).read_text(errors="ignore")
        for line in txt.splitlines():
            if re.match(r"^\s*(US\s+)?TOTAL\s+[\d,]+", line):
                nums = [float(x.replace(",", "")) * 1000.0 for x in re.findall(r"[\d,]+", line)]
                out[yr] = {
                    "sales": nums[0],
                    "prizes": nums[1],
                    "proceeds": nums[3],
                    "url": f"https://www2.census.gov/govs/state/{fn.replace('us_census_', '')}",
                    "raw_file": fn,
                    "note": f"US Census State-Administered Lottery Funds FY{yr} ({fn}, ticket sales excl. commissions).",
                }
                break

    # 1995-1998 XLS via legacy extractor
    for yr_s, rec in legacy["us_census_xls"].items():
        yr = int(yr_s)
        fn = f"us_census_{str(yr)[2:]}lottery.xls"
        out[yr] = {
            "sales": rec["sales_usd"],
            "prizes": rec.get("prizes_usd"),
            "proceeds": rec.get("proceeds_usd"),
            "url": f"https://www2.census.gov/govs/state/{str(yr)[2:]}lottery.xls",
            "raw_file": fn,
            "note": f"US Census State-Administered Lottery Funds FY{yr} ({fn}, ticket sales excl. commissions).",
        }

    # 1999-2002 CSV
    for yr, fn in [(1999, "us_census_99lottery.csv"), (2000, "us_census_00lottery.csv"), (2001, "us_census_01lottery.csv"), (2002, "us_census_02lottery.csv")]:
        with (RAW_DIR / fn).open("r", encoding="utf-8", errors="ignore") as f:
            for row in csv.reader(f):
                if row and row[0].strip().lower() in ("us total", "united states"):
                    nums = [float(c.replace(",", "").strip()) * 1000.0 for c in row[1:5] if c.strip()]
                    out[yr] = {
                        "sales": nums[0],
                        "prizes": nums[1],
                        "proceeds": nums[3],
                        "url": f"https://www2.census.gov/govs/state/{fn.replace('us_census_', '')}",
                        "raw_file": fn,
                        "note": f"US Census State-Administered Lottery Funds FY{yr} ({fn}, ticket sales excl. commissions).",
                    }
                    break

    # 2003 HTML
    html03 = (RAW_DIR / "us_census_03lottery.html").read_text(errors="ignore")
    m = re.search(r"United States.*?</tr>", html03, re.S)
    assert m, "Failed to parse us_census_03lottery.html"
    nums03 = [float(x.replace(",", "")) * 1000.0 for x in re.findall(r">(\d{1,3}(?:,\d{3})+)</td", m.group(0))]
    out[2003] = {
        "sales": nums03[0],
        "prizes": nums03[1],
        "proceeds": nums03[3],
        "url": "https://www2.census.gov/govs/state/03lottery.html",
        "raw_file": "us_census_03lottery.html",
        "note": "US Census State-Administered Lottery Funds FY2003 (03lottery.html, ticket sales excl. commissions).",
    }

    # 2004 & 2006 PDFs
    for yr, fn in [(2004, "us_census_04lottery.pdf"), (2006, "us_census_06lottery.pdf")]:
        txt = subprocess.check_output([(shutil.which("pdftotext") or "pdftotext"), "-layout", str(RAW_DIR / fn), "-"], text=True, stderr=subprocess.DEVNULL)
        for line in txt.splitlines():
            if "United States" in line and re.search(r"\d{2},\d{3},\d{3}", line):
                nums = [float(x.replace(",", "")) * 1000.0 for x in re.findall(r"\d{1,3}(?:,\d{3})+", line)]
                out[yr] = {
                    "sales": nums[0],
                    "prizes": nums[1],
                    "proceeds": nums[3],
                    "url": f"https://www2.census.gov/govs/state/{fn.replace('us_census_', '')}",
                    "raw_file": fn,
                    "note": f"US Census State-Administered Lottery Funds FY{yr} ({fn}, ticket sales excl. commissions).",
                }
                break

    # 2005, 2007-2011 TXT
    for yr in [2005, 2007, 2008, 2009, 2010, 2011]:
        fn = f"us_census_{str(yr)[2:]}lottery.txt"
        txt = (RAW_DIR / fn).read_text(errors="ignore")
        for line in txt.splitlines():
            if "United States" in line and re.search(r"\d{2},\d{3},\d{3}", line):
                nums = [float(x.replace(",", "")) * 1000.0 for x in re.findall(r"\d{1,3}(?:,\d{3})+", line)]
                out[yr] = {
                    "sales": nums[0],
                    "prizes": nums[1],
                    "proceeds": nums[3] if len(nums) >= 4 else None,
                    "url": f"https://www2.census.gov/govs/state/{str(yr)[2:]}lottery.txt",
                    "raw_file": fn,
                    "note": f"US Census State-Administered Lottery Funds FY{yr} ({fn}, ticket sales excl. commissions).",
                }
                break

    # 2012-2024 ASFIN GS00STATEFIN02 ZIP
    with zipfile.ZipFile(RAW_DIR / "us_census_GS00STATEFIN02_2012_2024.zip") as zf:
        dat = [n for n in zf.namelist() if n.endswith(".dat") or n.endswith(".csv")][0]
        df_us = pd.read_csv(zf.open(dat), sep="|", low_memory=False)
    us_sub = df_us[(df_us["GEO_LABEL"] == "United States") & (df_us["ITEM_CODE"].isin(["Z51", "Z52", "Z54"]))]
    for yr, grp in us_sub.groupby("#YEAR"):
        yr_i = int(yr)
        m_it = dict(zip(grp["ITEM_CODE"], grp["AMOUNT"].astype(float) * 1000.0))
        out[yr_i] = {
            "sales": m_it["Z51"],
            "prizes": m_it.get("Z52"),
            "proceeds": m_it.get("Z54"),
            "url": "https://data.census.gov/table/GOVSSTATEFINTIMESERIES.GS00STATEFIN02",
            "raw_file": "us_census_GS00STATEFIN02_2012_2024.zip",
            "note": f"US Census ASFIN GS00STATEFIN02 FY{yr_i} (United States, Item Z51 ticket sales excl. commissions).",
        }

    assert len(out) == 52 and min(out) == 1973 and max(out) == 2024, f"US years mismatch: {len(out)}"
    return out


def parse_ca_statcan() -> dict[int, float]:
    """Parse StatCan Table 36-10-0124-01 Games of Chance HFCE (GGR, CAD) for complete 4-quarter years 1981-2025."""
    with zipfile.ZipFile(RAW_DIR / "ca_statcan_36100124_detailed_hfce.zip") as zf:
        csv_name = [n for n in zf.namelist() if n.endswith(".csv") and "Meta" not in n][0]
        df = pd.read_csv(zf.open(csv_name), low_memory=False)
    sub = df[
        (df["Estimates"] == "Games of chance")
        & (df["Prices"] == "Current prices")
        & (df["Seasonal adjustment"] == "Unadjusted")
    ].copy()
    sub["yr"] = sub["REF_DATE"].str[:4].astype(int)
    agg = sub.groupby("yr").agg(n=("VALUE", "count"), total=("VALUE", "sum"))
    complete = agg[agg["n"] == 4]
    return {int(yr): round(float(r["total"]) * 1e6, 2) for yr, r in complete.iterrows()}


def parse_au_qgso() -> dict[int, tuple[float, str, str]]:
    """Parse Queensland Treasury Australian Gambling Statistics (40th & 41st ed.) LOTTERIES 1 turnover (AUD).
    Maps FY YYYY-YY+1 to ending calendar year YY+1. Excludes 2009-10 (2010) due to NSW incomplete ('I') data.
    """
    out: dict[int, tuple[float, str, str]] = {}
    specs = [
        ("au_qgso_40th_1998_2024_product_tables.xlsx", "https://www.qgso.qld.gov.au/statistics/theme/society/gambling/australian-gambling-statistics", {1999}),
        ("au_qgso_41st_1999_2025_product_tables.xlsx", "https://www.qgso.qld.gov.au/statistics/theme/society/gambling/australian-gambling-statistics", set(range(2000, 2026)) - {2010}),
    ]
    for fn, url, keep_yrs in specs:
        wb = openpyxl.load_workbook(RAW_DIR / fn, data_only=True)
        sh = wb["LOTTERIES 1"]
        for r in range(7, sh.max_row + 1):
            fy_label = str(sh.cell(r, 1).value or "").strip()
            m = re.match(r"^(\d{4})[–-](\d{2})$", fy_label)
            if not m:
                continue
            start_yr = int(m.group(1))
            end_yr = start_yr + 1
            if end_yr not in keep_yrs:
                continue
            au_val = sh.cell(r, 18).value
            if au_val is not None:
                out[end_yr] = (round(float(au_val) * 1e6, 2), url, f"QGSO Australian Gambling Statistics ({fn}, LOTTERIES 1, FY{fy_label} AUD turnover).")
    assert len(out) == 26 and 2010 not in out, f"AU unexpected len={len(out)}"
    return out


def parse_gb_ukgc_2009_2026() -> dict[int, float]:
    """Parse UKGC Industry Statistics Sep 2026 Sheet 11 (National Lottery ticket sales GBP, FY2008/09-2025/26).
    Corrects known UKGC workbook typo where Row 49 is labeled 'Apr 2023 - Mar 2024' instead of 'Apr 2024 - Mar 2025'.
    """
    wb = openpyxl.load_workbook(RAW_DIR / "gb_ukgc_industry_stats_fy2526_corr.xlsx", data_only=True)
    sh = wb["11"]
    out: dict[int, float] = {}
    for r in range(9, 55):
        lbl = str(sh.cell(r, 1).value or "").strip()
        val = sh.cell(r, 2).value
        if val is None:
            continue
        m = re.match(r"^Apr\s+(\d{4})\s*-\s*Mar\s+(\d{4})$", lbl)
        if not m:
            continue
        end_yr = int(m.group(2))
        if r == 49 and end_yr == 2024:
            # Verified typo in UKGC Excel: R44 is Apr 2023-Mar 2024 (£7,804.46m),
            # R49 is Apr 2024-Mar 2025 (£7,864.94m), confirmed by R54 % Change = +0.8902%.
            end_yr = 2025
        out[end_yr] = round(float(val) * 1e6, 2)
    assert len(out) == 18 and min(out) == 2009 and max(out) == 2026, f"UKGC len={len(out)}"
    return out


def parse_cz_fs_2019_2025() -> dict[int, tuple[float, str, str]]:
    """Parse Czech Financial Administration (Finanční správa) annual lottery stakes (CZK) 2019-2025."""
    file_map = {
        2019: ("cz_fs_Kompletni_tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_he.xlsx", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Kompletni_tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_he.xlsx"),
        2020: ("cz_fs_Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her_rok_2020.xlsx", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her_rok_2020.xlsx"),
        2021: ("cz_fs_Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her-2021.xlsx", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her-2021.xlsx"),
        2022: ("cz_fs_Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her-2022.xlsx", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her-2022.xlsx"),
        2023: ("cz_fs_Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her_za_rok_2-5.xlsx", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her_za_rok_2-5.xlsx"),
        2024: ("cz_fs_Tabulka_souhrne_udaje_dan_z_hazardnich_her_1-4Q_2024.xlsx", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Tabulka_souhrne_udaje_dan_z_hazardnich_her_1-4Q_2024.xlsx"),
        2025: ("cz_fs_Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her_za_rok_2-10.xlsx", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her_za_rok_2-10.xlsx"),
    }
    out: dict[int, tuple[float, str, str]] = {}
    for yr, (fn, url) in file_map.items():
        wb = openpyxl.load_workbook(RAW_DIR / fn, data_only=True)
        sh = wb.active
        total_k_czk = 0.0
        for r in range(3, sh.max_row + 1):
            c1 = str(sh.cell(r, 1).value or "").strip()
            c2 = str(sh.cell(r, 2).value or "").strip()
            if "Kursov" in c1 or "Kurzov" in c1 or "Kursov" in c2 or "Kurzov" in c2:
                break
            if c2 == "Úhrn přijatých vkladů":
                v = sh.cell(r, 7).value
                if v is not None:
                    total_k_czk += float(v)
        assert total_k_czk > 10_000_000, f"CZ {yr} total too small: {total_k_czk}"
        out[yr] = (round(total_k_czk * 1000.0, 2), url, fn)
    return out


def parse_co_coljuegos() -> dict[int, float]:
    """Parse Colombia Coljuegos open data (datos.gov.co 2zg4-ahca) annual departmental lottery sales (COP).
    Excludes 2017, 2019, 2020 due to documented upstream 1000x data-entry corruption in Socrata source rows.
    """
    rows = json.loads((RAW_DIR / "co_coljuegos_ventas_loterias_2zg4_ahca.json").read_text(encoding="utf-8"))
    by_yr: dict[int, float] = {}
    for rec in rows:
        yr_s = str(rec.get("a_o", "")).strip()
        v_s = str(rec.get("ventas", "")).replace("$", "").replace(",", "").strip()
        if not yr_s.isdigit() or not v_s:
            continue
        yr = int(yr_s)
        if yr in (2017, 2019, 2020) or yr < 2012 or yr > 2025:
            continue
        try:
            v = float(v_s)
        except ValueError:
            continue
        by_yr[yr] = by_yr.get(yr, 0.0) + v
    return {yr: round(v, 2) for yr, v in sorted(by_yr.items())}


def parse_tw_mof() -> dict[int, float]:
    """Parse Taiwan MOF Welfare Lottery sales (TWD, excl. Sports Lottery col 8) for ROC 108-114 (2019-2025)."""
    lines = (RAW_DIR / "tw_mof_welfare_lottery_data.csv").read_text(encoding="utf-8-sig").splitlines()
    out: dict[int, float] = {}
    for line in lines[1:]:
        parts = [p.strip() for p in line.split("\t") if p.strip()]
        if len(parts) < 8 or not parts[0].isdigit():
            continue
        yr = int(parts[0]) + 1911
        # Cols 1..7 are pure welfare lottery games (excl. col 8 運動彩券 Sports Lottery), in 億元 (1e8 TWD)
        total_yi = sum(float(parts[i]) for i in range(1, 8))
        out[yr] = round(total_yi * 1e8, 2)
    assert len(out) == 7 and min(out) == 2019 and max(out) == 2025, f"TW unexpected: {out}"
    return out


def parse_cn_gotohui_welfare() -> dict[int, float]:
    """Parse China Welfare Lottery historical sales (CNY, 1987-2015) from archived MOF/CWL table."""
    soup = BeautifulSoup((RAW_DIR / "cn_gotohui_lottery_history.html").read_text(errors="ignore"), "lxml")
    tbl = soup.find_all("table")[0]
    out: dict[int, float] = {}
    for tr in tbl.find_all("tr")[1:]:
        tds = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(tds) >= 3 and tds[1].isdigit() and tds[2]:
            yr = int(tds[1])
            if 1987 <= yr <= 2015:
                out[yr] = round(float(tds[2]) * 1e8, 2)  # 亿元 = 1e8 CNY
    assert len(out) == 29 and min(out) == 1987 and max(out) == 2015, f"CN gotohui len={len(out)}"
    return out


# ---------------------------------------------------------------------------
# 3. Master Country Panel Assembly (44 Economies)
# ---------------------------------------------------------------------------
def build_panel_and_operator_rows(
    macro: dict[str, Any],
    legacy: dict[str, Any],
    curated_fin: pd.DataFrame,
    countries_df: pd.DataFrame,
    operators_df: pd.DataFrame,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    """Build raw panel observations, new operator_financials observations, and raw-file record counts."""
    iso2_to_meta = {
        r["iso2"]: {"iso3": r["iso3"], "name": r["country_name_en"]}
        for _, r in countries_df.iterrows()
    }
    valid_ops = set(operators_df["operator_id"])
    existing_curated_keys = set(zip(curated_fin["operator_id"], curated_fin["fiscal_year"].astype(int)))

    def cur_val(oid: str, yr: int) -> tuple[float, str]:
        sub = curated_fin[(curated_fin["operator_id"] == oid) & (curated_fin["fiscal_year"] == yr)]
        assert len(sub) == 1, f"Expected 1 curated row for ({oid}, {yr}), found {len(sub)}"
        r = sub.iloc[0]
        return float(r["gross_sales_local"]), str(r["source_url"])

    panel_raw: list[dict[str, Any]] = []
    op_fin_new: list[dict[str, Any]] = []
    file_counts: dict[str, int] = {}

    def bump(fn: str | list[str]) -> None:
        fns = [fn] if isinstance(fn, str) else fn
        for f in fns:
            file_counts[f] = file_counts.get(f, 0) + 1

    def add_panel(
        iso2: str,
        yr: int,
        currency: str,
        sales_local: float,
        scope_flag: str,
        accounting_basis: str,
        source_url: str,
        notes: str,
        raw_files: str | list[str] | None = None,
        break_yoy: bool = False,
    ) -> None:
        panel_raw.append({
            "iso2": iso2,
            "fiscal_year": int(yr),
            "currency_code": currency,
            "lottery_sales_local": round(float(sales_local), 2),
            "scope_flag": scope_flag,
            "accounting_basis": accounting_basis,
            "source_url": source_url,
            "notes": notes,
            "_break_yoy": break_yoy,
        })
        if raw_files:
            bump(raw_files)

    def add_op_fin(
        operator_id: str,
        iso2: str,
        yr: int,
        currency: str,
        gross_sales_local: float,
        basis: str,
        source_type: str,
        source_url: str,
        notes: str,
        prizes_paid_local: float | None = None,
        good_causes_local: float | None = None,
    ) -> None:
        assert operator_id in valid_ops, f"Invalid operator_id: {operator_id}"
        if (operator_id, int(yr)) in existing_curated_keys:
            return
        iso3 = iso2_to_meta[iso2]["iso3"]
        fx, _ = get_fx(iso3, currency, int(yr), macro)
        sales_usd = round(gross_sales_local / fx, 2)
        prizes_usd = round(prizes_paid_local / fx, 2) if prizes_paid_local is not None else None
        good_usd = round(good_causes_local / fx, 2) if good_causes_local is not None else None
        payout_pct = round((prizes_paid_local / gross_sales_local) * 100.0, 2) if (
            prizes_paid_local is not None and gross_sales_local > 0
        ) else None
        basis_prefix = f"[BASIS: {basis}] " if not notes.startswith("[BASIS:") else ""
        op_fin_new.append({
            "operator_id": operator_id,
            "iso2": iso2,
            "fiscal_year": int(yr),
            "currency_code": currency,
            "gross_sales_local": round(float(gross_sales_local), 2),
            "prizes_paid_local": round(float(prizes_paid_local), 2) if prizes_paid_local is not None else None,
            "good_causes_local": round(float(good_causes_local), 2) if good_causes_local is not None else None,
            "gross_sales_usd": sales_usd,
            "prizes_paid_usd": prizes_usd,
            "good_causes_usd": good_usd,
            "payout_ratio_pct": payout_pct,
            "source_type": source_type,
            "source_url": source_url,
            "notes": f"{basis_prefix}{notes}",
        })
        existing_curated_keys.add((operator_id, int(yr)))

    # ---- 1. US (1973-2024, 52 consecutive yrs, pure_lottery, GROSS_SALES, USD) ----
    us_data = parse_us_census_all(legacy)
    for yr, rec in sorted(us_data.items()):
        add_panel("US", yr, "USD", rec["sales"], "pure_lottery", "GROSS_SALES", rec["url"], rec["note"], rec["raw_file"])
        if yr <= 2011:
            add_op_fin(
                "us_state_lotteries_aggregate", "US", yr, "USD", rec["sales"], "GROSS_SALES",
                "government_statistics", rec["url"], rec["note"],
                prizes_paid_local=rec.get("prizes"), good_causes_local=rec.get("proceeds"),
            )

    # ---- 2. CA (1981-2025, 45 consecutive yrs, blended_casino_sports, GGR_REVENUE, CAD) ----
    ca_url = "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3610012401"
    for yr, val in sorted(parse_ca_statcan().items()):
        add_panel(
            "CA", yr, "CAD", val, "blended_casino_sports", "GGR_REVENUE", ca_url,
            f"Statistics Canada Table 36-10-0124-01 Household Final Consumption Expenditure on 'Games of chance' (current prices, unadjusted 4Q sum = net GGR expenditure, FY{yr}).",
            "ca_statcan_36100124_detailed_hfce.zip",
        )

    # ---- 3. CN (1987-2015, 2018-2025, 37 yrs, pure_lottery, GROSS_SALES, CNY — China Welfare Lottery) ----
    cn_gh_url = "https://www.gotohui.com/finance/show-189439"
    for yr, val in sorted(parse_cn_gotohui_welfare().items()):
        note = f"China Welfare Lottery (CWL) national gross ticket sales FY{yr} (MOF/CWL historical series via gotohui archive; pure lottery excluding Sports Lottery)."
        add_panel("CN", yr, "CNY", val, "pure_lottery", "GROSS_SALES", cn_gh_url, note, "cn_gotohui_lottery_history.html")
        add_op_fin("cn_welfare_lottery", "CN", yr, "CNY", val, "GROSS_SALES", "government_statistics", cn_gh_url, note)
    for yr in range(2018, 2026):
        val, url = cur_val("cn_welfare_lottery", yr)
        raw_f = "cn_mof_2024_welfare_fund.html" if yr == 2024 else None
        url_use = "https://zhs.mof.gov.cn/zhengcefabu/202508/t20250828_3970977.htm" if yr == 2024 else url
        add_panel(
            "CN", yr, "CNY", val, "pure_lottery", "GROSS_SALES", url_use,
            f"China Welfare Lottery (CWL) official PRC MOF / CWL CSR annual sales FY{yr} (pure lottery; 2016-2017 gap omitted, no interpolation).",
            raw_f,
        )
    # Also emit cn_mof_lotteries_aggregate (2008-2018) from verified China LotSynergy AR p.1 citing PRC MOF
    cn_tot_url = "http://www.chinalotsynergy.com/cf/pdf/cbe153925f2546938fbdc16c9da7aea7.pdf"
    cn_tot_yi = {
        2008: 1060.13, 2009: 1324.79, 2010: 1662.48, 2011: 2215.82, 2012: 2615.24,
        2013: 3093.25, 2014: 3823.78, 2015: 3678.84, 2016: 3946.41, 2017: 4266.69, 2018: 5114.72,
    }
    for yr, yi in cn_tot_yi.items():
        add_op_fin(
            "cn_mof_lotteries_aggregate", "CN", yr, "CNY", yi * 1e8, "GROSS_SALES", "annual_report",
            cn_tot_url, f"PRC MOF national total lottery sales (Welfare + Sports) FY{yr} = CNY {yi:.2f}B (China LotSynergy Annual Report p.1 citing MOF).",
        )
        bump("cn_chinalotsynergy_ar.pdf")

    # ---- 4. JP (1989-2020, 2024, 33 yrs, pure_lottery, GROSS_SALES, JPY — Takarakuji) ----
    jp_soumu_url = "https://www.soumu.go.jp/main_content/000781378.pdf"
    jp_oku = {
        1989: 5828, 1990: 6333, 1991: 6693, 1992: 7124, 1993: 7297, 1994: 7677, 1995: 8285,
        1996: 7848, 1997: 7797, 1998: 8077, 1999: 9291, 2000: 9548, 2001: 10731, 2002: 10924,
        2003: 10695, 2004: 10743, 2005: 11047, 2006: 10939, 2007: 10442, 2008: 10420, 2009: 9876,
        2010: 9190, 2011: 10044, 2012: 9135, 2013: 9445, 2014: 9007, 2015: 9154, 2016: 8452,
        2017: 7866, 2018: 8046, 2019: 7931, 2020: 8160,
    }
    for yr, oku in jp_oku.items():
        val = oku * 1e8
        note = f"Japan Ministry of Internal Affairs & Communications (MIC/Soumu) Takarakuji FY{yr} (Apr {yr}-Mar {yr+1}) gross sales JPY {oku:,}B (jp_soumu_system_000781378.pdf p.5)."
        add_panel("JP", yr, "JPY", val, "pure_lottery", "GROSS_SALES", jp_soumu_url, note, "jp_soumu_system_000781378.pdf")
        add_op_fin("jp_takarakuji", "JP", yr, "JPY", val, "GROSS_SALES", "government_statistics", jp_soumu_url, note)
    add_panel(
        "JP", 2024, "JPY", 7598 * 1e8, "pure_lottery", "GROSS_SALES",
        "https://www.takarakuji-official.jp/about/proceeds/top.html",
        "Official Takarakuji FY2024 (Reiwa 6, Apr 2024-Mar 2025) gross sales JPY 759.8B (jp_takarakuji_proceeds_fy24.html; 2021-2023 gap omitted).",
        "jp_takarakuji_proceeds_fy24.html",
    )

    # ---- 5. KR (1984-2011, 2022-2025, 32 yrs, pure_lottery, GROSS_SALES, KRW) ----
    kr_nabo_url = "https://korea.nabo.go.kr/board/file/down.do?fid=10431"
    kr_eok = {
        1984: 752, 1985: 707, 1986: 777, 1987: 764, 1988: 752, 1989: 741, 1990: 1070,
        1991: 1835, 1992: 1730, 1993: 2341, 1994: 3370, 1995: 4200, 1996: 3775, 1997: 3663,
        1998: 3209, 1999: 4191, 2000: 5087, 2001: 7217, 2002: 9796, 2003: 42342, 2004: 34595,
        2005: 28438, 2006: 25940, 2007: 23809, 2008: 23940, 2009: 24712, 2010: 25255, 2011: 30805,
    }
    for yr, eok in kr_eok.items():
        add_panel(
            "KR", yr, "KRW", eok * 1e8, "pure_lottery", "GROSS_SALES", kr_nabo_url,
            f"National Assembly Budget Office (NABO) Lottery Policy Report Table 4 p.27 citing Korea MOEF Lottery Commission: FY{yr} total lottery sales KRW {eok:,}00M (2003 spike reflects Dec 2002 Lotto 6/45 launch).",
            "kr_nabo_lottery_report.pdf",
        )
    for yr in (2022, 2023, 2024, 2025):
        val, url = cur_val("kr_donghaeng_lottery", yr)
        add_panel(
            "KR", yr, "KRW", val, "pure_lottery", "GROSS_SALES", url,
            f"Korea MOEF Lottery Commission / Donghaeng Lottery official FY{yr} national lottery sales (2012-2021 omitted pending unshifted primary series).",
        )

    # ---- 6. AU (1999-2009, 2011-2025, 26 yrs, pure_lottery, GROSS_SALES, AUD) ----
    for yr, (val, url, note) in sorted(parse_au_qgso().items()):
        fn = "au_qgso_40th_1998_2024_product_tables.xlsx" if yr == 1999 else "au_qgso_41st_1999_2025_product_tables.xlsx"
        add_panel("AU", yr, "AUD", val, "pure_lottery", "GROSS_SALES", url, note, fn)

    # ---- 7. GB (2003-2026, 24 consecutive FYs 2002/03-2025/26, pure_lottery, GROSS_SALES, GBP) ----
    gb_early = {
        2003: (4575.0, "gb_nlc_ar_2004_05.pdf", "https://www.gov.uk/government/publications/national-lottery-commission-annual-report-and-accounts-2004-to-2005", "NLC AR 2004/05 p.26/30 (FY2002/03 £4,575.0M)"),
        2004: (4615.0, "gb_nlc_ar_2004_05.pdf", "https://www.gov.uk/government/publications/national-lottery-commission-annual-report-and-accounts-2004-to-2005", "NLC AR 2004/05 p.26/30 (FY2003/04 £4,615.0M)"),
        2005: (4766.0, "gb_nlc_ar_2004_05.pdf", "https://www.gov.uk/government/publications/national-lottery-commission-annual-report-and-accounts-2004-to-2005", "NLC AR 2004/05 p.26/30 (FY2004/05 £4,766.0M)"),
        2006: (5013.0, "gb_nlc_ar_2006_07.pdf", "https://www.gov.uk/government/publications/national-lottery-commission-annual-report-and-accounts-2006-to-2007", "NLC AR 2006/07 p.44 (FY2005/06 £5,013.0M)"),
        2007: (4911.4, "gb_nlc_ar_2006_07.pdf", "https://www.gov.uk/government/publications/national-lottery-commission-annual-report-and-accounts-2006-to-2007", "NLC AR 2006/07 p.44 (FY2006/07 £4,911.4M)"),
        2008: (4966.3, "gb_nlc_ar_2008_09.pdf", "https://www.gov.uk/government/publications/the-national-lottery-commission-annual-report-and-accounts-2008-to-2009", "NLC AR 2008/09 p.19 (FY2007/08 £4,966.3M; reconciles identically at FY2008/09 £5,149.1M)"),
    }
    for yr, (m_gbp, fn, url, desc) in gb_early.items():
        val = m_gbp * 1e6
        add_panel("GB", yr, "GBP", val, "pure_lottery", "GROSS_SALES", url, f"UK National Lottery gross ticket sales {desc}.", fn)
        add_op_fin("gb_national_lottery", "GB", yr, "GBP", val, "GROSS_SALES", "regulator_report", url, f"UK National Lottery gross ticket sales {desc}.")
    ukgc_url = "https://www.gamblingcommission.gov.uk/statistics-and-research/publication/industry-statistics-september-2026"
    for yr, val in sorted(parse_gb_ukgc_2009_2026().items()):
        extra = " Uses 2025 WB FX and CPI_2025=1.0 baseline for FY2025/26 (Apr 2025-Mar 2026)." if yr == 2026 else ""
        add_panel(
            "GB", yr, "GBP", val, "pure_lottery", "GROSS_SALES", ukgc_url,
            f"UKGC Industry Statistics (Sep 2026) Sheet 11: UK National Lottery ticket sales FY{yr-1}/{str(yr)[2:]}.{extra}",
            "gb_ukgc_industry_stats_fy2526_corr.xlsx",
        )

    # ---- 8. CZ (2000-2016, 2019-2025, 24 yrs, pure_lottery, GROSS_SALES, CZK) ----
    cz_mfcr_early = {
        2000: (6908.5, "cz_mfcr_loterii_2005.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2001: (6166.1, "cz_mfcr_loterii_2005.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2002: (6808.1, "cz_mfcr_loterii_2005.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2003: (6963.4, "cz_mfcr_loterii_2005.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2004: (6019.3, "cz_mfcr_loterii_2005.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2005: (6921.7, "cz_mfcr_loterii_2008.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2006: (7564.4, "cz_mfcr_loterii_2008.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2007: (7256.9, "cz_mfcr_loterii_2008.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2008: (7456.8, "cz_mfcr_loterii_2010.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2009: (7282.2, "cz_mfcr_loterii_2010.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2010: (6840.5, "cz_mfcr_loterii_2011.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2011: (3950.2, "cz_mfcr_loterii_2011.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2012: (6648.2, "cz_mfcr_results_2017.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2013: (8289.8, "cz_mfcr_results_2017.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2014: (9284.0, "cz_mfcr_results_2017.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2015: (11163.1, "cz_mfcr_results_2017.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
        2016: (11986.8, "cz_mfcr_results_2017.html", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy"),
    }
    for yr, (m_czk, fn, url) in cz_mfcr_early.items():
        extra = " Steep drop reflects Sazka insolvency/bankruptcy proceedings in 2011." if yr == 2011 else ""
        add_panel(
            "CZ", yr, "CZK", m_czk * 1e6, "pure_lottery", "GROSS_SALES", url,
            f"Czech Ministry of Finance (MFCR) official pure-lottery stakes (§ 2 písm. a-d, FY{yr} = CZK {m_czk:,.1f}M, {fn}).{extra}",
            fn,
        )
    for yr, (val, url, fn) in sorted(parse_cz_fs_2019_2025().items()):
        add_panel(
            "CZ", yr, "CZK", val, "pure_lottery", "GROSS_SALES", url,
            f"Czech Financial Administration (Finanční správa) gambling tax summary FY{yr}: total pure-lottery stakes (internet + retail, {fn}; 2017-2018 gap omitted).",
            fn,
        )

    # ---- 9. FI (2003-2015 GROSS_SALES, 2017-2025 GGR_REVENUE, 22 yrs, blended_casino_sports, EUR) ----
    fi_pre = {
        2003: (1159.0, "fi_veikkaus_ar_2007.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2007_suomi.pdf"),
        2004: (1260.8, "fi_veikkaus_ar_2007.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2007_suomi.pdf"),
        2005: (1315.8, "fi_veikkaus_ar_2007.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2007_suomi.pdf"),
        2006: (1361.210, "fi_veikkaus_ar_2007.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2007_suomi.pdf"),
        2007: (1391.360, "fi_veikkaus_ar_2007.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2007_suomi.pdf"),
        2008: (1474.759, "fi_veikkaus_ar_2010.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2010.pdf"),
        2009: (1557.634, "fi_veikkaus_ar_2010.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2010.pdf"),
        2010: (1689.902, "fi_veikkaus_ar_2010.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2010.pdf"),
        2011: (1792.700, "fi_veikkaus_ar_2013.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2013.pdf"),
        2012: (1775.812, "fi_veikkaus_ar_2013.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2013.pdf"),
        2013: (1858.365, "fi_veikkaus_ar_2013.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2013.pdf"),
        2014: (1959.489, "fi_veikkaus_ar_2015.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2015_suomi.pdf"),
        2015: (2095.306, "fi_veikkaus_ar_2015.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2015_suomi.pdf"),
    }
    for yr, (m_eur, fn, url) in fi_pre.items():
        val = m_eur * 1e6
        note = f"Pre-merger Veikkaus Oy (lotteries & sports pools) FY{yr} turnover (Liikevaihto) EUR {m_eur:,.3f}M ({fn})."
        add_panel("FI", yr, "EUR", val, "blended_casino_sports", "GROSS_SALES", url, note, fn)
        add_op_fin("fi_veikkaus", "FI", yr, "EUR", val, "GROSS_SALES", "annual_report", url, note)
    fi_post = {
        2017: (1777.8, "fi_veikkaus_ar_2017.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-04/veikkaus_vuosiraportti_2017.pdf"),
        2018: (1759.0, "fi_veikkaus_ar_2018.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-04/veikkaus_vuosiraportti_2018.pdf"),
        2019: (1690.7, "fi_veikkaus_ar_2020.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-04/vuosi_-ja-vastuullisuusraportti_2020.pdf"),
        2020: (1260.3, "fi_veikkaus_ar_2020.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-04/vuosi_-ja-vastuullisuusraportti_2020.pdf"),
        2021: (1100.052, "fi_veikkaus_ar_2022.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-04/veikkaus_vuosi_ja-vastuullisuusraportti_2022_lowres.pdf"),
        2022: (1070.585, "fi_veikkaus_ar_2022.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-04/veikkaus_vuosi_ja-vastuullisuusraportti_2022_lowres.pdf"),
        2023: (1032.004, "fi_veikkaus_ar_2023.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-04/Veikkaus_Vuosi_ja_vastuullisuusraportti_2023.pdf"),
        2024: (959.1, "fi_veikkaus_ar_2025.pdf", "https://www.veikkausgroup.com/sites/default/files/2026-04/Veikkaus_Annual_and_Sustainability_Report_2025_FINAL.pdf"),
        2025: (936.3, "fi_veikkaus_ar_2025.pdf", "https://www.veikkausgroup.com/sites/default/files/2026-04/Veikkaus_Annual_and_Sustainability_Report_2025_FINAL.pdf"),
    }
    for yr, (m_eur, fn, url) in fi_post.items():
        val = m_eur * 1e6
        note = f"Post-merger Veikkaus Oy (Veikkaus + RAY + Fintoto merged 2017-01-01) FY{yr} GGR (Pelikate) EUR {m_eur:,.3f}M ({fn})."
        add_panel("FI", yr, "EUR", val, "blended_casino_sports", "GGR_REVENUE", url, note, fn, break_yoy=(yr == 2017))
        add_op_fin("fi_veikkaus", "FI", yr, "EUR", val, "GGR_REVENUE", "annual_report", url, note)

    # ---- 10. FR (1999-2010, 2018-2024, 19 yrs, blended_casino_sports, GROSS_SALES, EUR — FDJ) ----
    fr_senat_url = "https://www.senat.fr/rap/r06-058/r06-058.html"
    fr_ofdt_url = "https://www.ofdt.fr/odj/FDJ_2010.pdf"
    fr_early = {
        1999: (5761.0, "fr_senat_trucy_2006_r06_058.html", fr_senat_url),
        2000: (6535.0, "fr_senat_trucy_2006_r06_058.html", fr_senat_url),
        2001: (7010.0, "fr_senat_trucy_2006_r06_058.html", fr_senat_url),
        2002: (7430.0, "fr_senat_trucy_2006_r06_058.html", fr_senat_url),
        2003: (7787.0, "fr_senat_trucy_2006_r06_058.html", fr_senat_url),
        2004: (8552.0, "fr_senat_trucy_2006_r06_058.html", fr_senat_url),
        2005: (8920.0, "fr_senat_trucy_2006_r06_058.html", fr_senat_url),
        2006: (9473.0, "fr_ofdt_fdj_2010.pdf", fr_ofdt_url),
        2007: (9306.0, "fr_ofdt_fdj_2010.pdf", fr_ofdt_url),
        2008: (9203.0, "fr_ofdt_fdj_2010.pdf", fr_ofdt_url),
        2009: (9997.0, "fr_ofdt_fdj_2010.pdf", fr_ofdt_url),
        2010: (10551.0, "fr_ofdt_fdj_2010.pdf", fr_ofdt_url),
    }
    for yr, (m_eur, fn, url) in fr_early.items():
        val = m_eur * 1e6
        note = f"Française des Jeux (FDJ) total stakes (Mises) FY{yr} = EUR {m_eur:,.0f}M ({fn})."
        add_panel("FR", yr, "EUR", val, "blended_casino_sports", "GROSS_SALES", url, note, fn)
        add_op_fin("fr_fdj", "FR", yr, "EUR", val, "GROSS_SALES", "government_statistics", url, note)
    fr_recent_raw = {
        2018: "fr_fdj_deu_2019.pdf", 2019: "fr_fdj_deu_2019.pdf", 2020: "fr_fdj_pr_2020.pdf",
        2021: "fr_fdj_pr_2021.pdf", 2022: "fr_fdj_pr_2022.pdf",
    }
    for yr in range(2018, 2025):
        val, url = cur_val("fr_fdj", yr)
        add_panel(
            "FR", yr, "EUR", val, "blended_casino_sports", "GROSS_SALES", url,
            f"FDJ Group total stakes (Mises) FY{yr} (audited URD/PR; 2011-2017 gap omitted).",
            fr_recent_raw.get(yr),
        )

    # ---- 11. NO (2009-2025, 17 consecutive yrs, blended_casino_sports, GGR_REVENUE, NOK — Norsk Tipping incl. Extra) ----
    no_url = "https://lottstift.no/om-oss/tall-og-fakta/omsetning-i-pengespill/"
    no_mnok = {
        2009: (5252.0, "no_lottstift_norske_pengespel_2015.pdf"),  # 4777 + 475 Extra
        2010: (5588.0, "no_lottstift_norske_pengespel_2015.pdf"),  # 5125 + 463 Extra
        2011: (5808.0, "no_lottstift_norske_pengespel_2015.pdf"),  # 5351 + 457 Extra
        2012: (6302.0, "no_lottstift_norske_pengespel_2018.pdf"),
        2013: (6361.0, "no_lottstift_norske_pengespel_2018.pdf"),
        2014: (6727.0, "no_lottstift_norske_pengespel_2018.pdf"),
        2015: (7234.0, "no_lottstift_norske_pengespel_2018.pdf"),
        2016: (7680.0, "no_lottstift_norske_pengespel_2018.pdf"),
        2017: (7835.0, "no_lottstift_norske_pengespel_2018.pdf"),
        2018: (8142.0, "no_lottstift_norske_pengespel_2024.pdf"),
        2019: (8156.0, "no_lottstift_norske_pengespel_2025.pdf"),
        2020: (8510.0, "no_lottstift_norske_pengespel_2025.pdf"),
        2021: (8669.0, "no_lottstift_norske_pengespel_2025.pdf"),
        2022: (8989.0, "no_lottstift_norske_pengespel_2025.pdf"),
        2023: (9270.0, "no_lottstift_norske_pengespel_2025.pdf"),
        2024: (10237.0, "no_lottstift_norske_pengespel_2025.pdf"),
        2025: (10236.0, "no_lottstift_norske_pengespel_2025.pdf"),
    }
    for yr, (mnok, fn) in no_mnok.items():
        val = mnok * 1e6
        note = f"Lotteri- og stiftelsestilsynet (Lottstift): Norsk Tipping (incl. Extra) Netto omsetning (GGR) FY{yr} = NOK {mnok:,.0f}M ({fn}). Digital/mobile share rose from 51% (2017) to 78% (2020) and 90% (2025)."
        add_panel("NO", yr, "NOK", val, "blended_casino_sports", "GGR_REVENUE", no_url, note, fn)
        add_op_fin("no_norsk_tipping", "NO", yr, "NOK", val, "GGR_REVENUE", "regulator_report", no_url, note)

    # ---- 12. SE (2009-2025, 17 consecutive yrs, blended_casino_sports, GGR_REVENUE, SEK — Svenska Spel) ----
    se_url = "https://om.svenskaspel.se/ekonomi/finansiella-rapporter/"
    se_msek = {
        2009: (9905.0, "se_svenska_spel_bokslut_2010.pdf"),
        2010: (9624.0, "se_svenska_spel_bokslut_2010.pdf"),
        2011: (9687.0, "se_svenska_spel_bokslut_2012.pdf"),
        2012: (9815.0, "se_svenska_spel_bokslut_2012.pdf"),
        2013: (9729.0, "se_svenska_spel_bokslut_2014.pdf"),
        2014: (8941.0, "se_svenska_spel_bokslut_2014.pdf"),
        2015: (8961.0, "se_svenska_spel_bokslut_2016.pdf"),
        2016: (8993.0, "se_svenska_spel_bokslut_2016.pdf"),
        2017: (8980.0, "se_svenska_spel_ar_2019.pdf"),
        2018: (8784.0, "se_svenska_spel_ar_2019.pdf"),
        2019: (8579.0, "se_svenska_spel_ar_2019.pdf"),
        2020: (7674.0, "se_svenska_spel_ar_2024.pdf"),
        2021: (8144.0, "se_svenska_spel_ar_2024.pdf"),
        2022: (8036.0, "se_svenska_spel_ar_2024.pdf"),
        2023: (8029.0, "se_svenska_spel_ar_2024.pdf"),
        2024: (7737.0, "se_svenska_spel_ar_2024.pdf"),
        2025: (7693.0, "se_svenska_spel_bokslut_2025.pdf"),  # Continuing operations after Casino Cosmopol closure (restated 2024 = 7573 MSEK)
    }
    for yr, (msek, fn) in se_msek.items():
        val = msek * 1e6
        extra = " Continuing operations excl. discontinued Casino Cosmopol (like-for-like restated 2024 = SEK 7,573M, +1.58% YoY; YoY left null across scope break)." if yr == 2025 else ""
        note = f"AB Svenska Spel Group Net Gaming Revenue (Nettospelintäkter / GGR) FY{yr} = SEK {msek:,.0f}M ({fn}).{extra}"
        add_panel("SE", yr, "SEK", val, "blended_casino_sports", "GGR_REVENUE", se_url, note, fn, break_yoy=(yr == 2025))
        add_op_fin("se_svenska_spel", "SE", yr, "SEK", val, "GGR_REVENUE", "annual_report", se_url, note)

    # ---- 13. GR (2009-2025, 17 consecutive yrs, blended_casino_sports, GGR_REVENUE, EUR — OPAP) ----
    gr_url_ir = "https://investors.opap.gr/en/results-and-news/annual-reports"
    gr_meur = {
        2009: (1781.0, "gr_opap_ar_2013.pdf", gr_url_ir),
        2010: (1654.0, "gr_opap_ar_2013.pdf", gr_url_ir),
        2011: (1413.0, "gr_opap_ar_2013.pdf", gr_url_ir),
        2012: (1302.110, "gr_opap_ar_2013.pdf", gr_url_ir),
        2013: (1219.923, "gr_opap_ar_2013.pdf", gr_url_ir),
        2014: (1377.679, "gr_opap_ar_2015.pdf", gr_url_ir),
        2015: (1399.671, "gr_opap_ar_2015.pdf", gr_url_ir),
        2016: (1397.565, "gr_opap_ar_2017.pdf", "https://investors.opap.gr/~/media/Files/O/Opap-IR/18-05-2020/2017%20Integrated%20Annual%20Report.pdf"),
        2017: (1455.514, "gr_opap_ar_2017.pdf", "https://investors.opap.gr/~/media/Files/O/Opap-IR/18-05-2020/2017%20Integrated%20Annual%20Report.pdf"),
        2018: (1547.015, "gr_opap_ar_2019.pdf", gr_url_ir),
        2019: (1619.896, "gr_opap_ar_2020.pdf", "https://investors.opap.gr/~/media/Files/O/Opap-IR/06022020/Integrated%20Report%202020%2016062021%20compressed.pdf"),
        2020: (1129.783, "gr_opap_ar_2020.pdf", "https://investors.opap.gr/~/media/Files/O/Opap-IR/06022020/Integrated%20Report%202020%2016062021%20compressed.pdf"),
        2021: (1538.843, "gr_opap_ar_2022.pdf", gr_url_ir),
        2022: (1938.985, "gr_opap_ar_2022.pdf", gr_url_ir),
        2023: (2087.710, "gr_opap_fs_2024.pdf", gr_url_ir),
        2024: (2296.170, "gr_opap_fs_2024.pdf", gr_url_ir),
    }
    for yr, (meur, fn, url) in gr_meur.items():
        val = meur * 1e6
        note = f"OPAP S.A. Audited Consolidated Group GGR FY{yr} = EUR {meur:,.3f}M ({fn}; Greece & Cyprus consolidated)."
        add_panel("GR", yr, "EUR", val, "blended_casino_sports", "GGR_REVENUE", url, note, fn)
        add_op_fin("gr_opap", "GR", yr, "EUR", val, "GGR_REVENUE", "annual_report", url, note)
    val_gr25, url_gr25 = cur_val("gr_opap", 2025)
    add_panel("GR", 2025, "EUR", val_gr25, "blended_casino_sports", "GGR_REVENUE", url_gr25, "Allwyn International AG Annual Report 2025 (Greece & Cyprus / OPAP segment GGR = EUR 2,408.0M).", "eu_allwyn_ar_2025.pdf")

    # ---- 14. DK (2010-2025, 16 consecutive yrs, blended_casino_sports, GGR_REVENUE, DKK — Danske Spil) ----
    dk_url = "https://danskespil.dk/"
    dk_mdkk = {
        2010: (3761.0, "dk_danske_spil_ar_2014.pdf"),
        2011: (3904.0, "dk_danske_spil_ar_2014.pdf"),
        2012: (4117.0, "dk_danske_spil_ar_2014.pdf"),
        2013: (4469.0, "dk_danske_spil_ar_2014.pdf"),
        2014: (4473.0, "dk_danske_spil_ar_2014.pdf"),
        2015: (4701.0, "dk_danske_spil_ar_2016.pdf"),
        2016: (4900.0, "dk_danske_spil_ar_2016.pdf"),
        2017: (4910.0, "dk_danske_spil_ar_2020.pdf"),
        2018: (5078.0, "dk_danske_spil_ar_2020.pdf"),
        2019: (4997.0, "dk_danske_spil_ar_2020.pdf"),
        2020: (4736.0, "dk_danske_spil_ar_2020.pdf"),
        2021: (4830.0, "dk_danske_spil_ar_2025.pdf"),
        2022: (4975.0, "dk_danske_spil_ar_2025.pdf"),
        2023: (5040.0, "dk_danske_spil_ar_2025.pdf"),
        2024: (5256.0, "dk_danske_spil_ar_2025.pdf"),
        2025: (5158.0, "dk_danske_spil_ar_2025.pdf"),
    }
    for yr, (mdkk, fn) in dk_mdkk.items():
        val = mdkk * 1e6
        note = f"Danske Spil A/S Audited Group Nominal GGR (Bruttospilleindtægt / BSI) FY{yr} = DKK {mdkk:,.0f}M ({fn})."
        add_panel("DK", yr, "DKK", val, "blended_casino_sports", "GGR_REVENUE", dk_url, note, fn)
        add_op_fin("dk_danske_spil", "DK", yr, "DKK", val, "GGR_REVENUE", "annual_report", dk_url, note)

    # ---- 15. LV (2010-2025, 16 consecutive yrs, pure_lottery, GROSS_SALES, EUR — IAUI / Latvijas Loto) ----
    lv_url = "https://data.gov.lv/dati/dataset/b3685094-de2f-40e3-adf2-cf8c1853d87c/resource/9a8a7a39-f63e-49a2-9af0-0dd717d9c4fe/download/izlozes_neto_2010_2025.xls"
    for yr_s, rec in sorted(legacy["lv_iaui_izlozes"].items()):
        yr = int(yr_s)
        val = rec["sales_eur"]
        note = f"Latvia IAUI open data (data.gov.lv): pure lottery sales (numbers EUR {rec['numbers_eur']:,.2f} + instant EUR {rec['instant_eur']:,.2f} = EUR {val:,.2f}; Latvijas Loto state monopoly, FY{yr}; pre-2014 LVL reported in EUR by IAUI)."
        add_panel("LV", yr, "EUR", val, "pure_lottery", "GROSS_SALES", lv_url, note, "lv_iaui_izlozes_2010_2025.xls")
        add_op_fin("lv_latvijas_loto", "LV", yr, "EUR", val, "GROSS_SALES", "regulator_report", lv_url, note)

    # ---- 16. HK (2013-2026, 14 consecutive FYs 2012/13-2025/26, pure_lottery, GROSS_SALES, HKD — HKJC Mark Six) ----
    hk_mhkd = {
        2013: (7627.0, "hk_hkjc_ar_1213.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-1213.pdf"),
        2014: (7910.0, "hk_hkjc_ar_1314.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-1314.pdf"),
        2015: (7780.0, "hk_hkjc_ar_1415.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-1415.pdf"),
        2016: (8548.0, "hk_hkjc_ar_1516.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-1516.pdf"),
        2017: (8014.0, "hk_hkjc_ar_1617.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-1617.pdf"),
        2018: (8113.0, "hk_hkjc_ar_1718.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-1718.pdf"),
        2019: (8465.0, "hk_hkjc_ar_1819.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-1819.pdf"),
        2020: (5161.0, "hk_hkjc_ar_1920.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-1920.pdf"),
        2021: (3390.0, "hk_hkjc_ar_2021.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-2021.pdf"),
        2022: (5850.0, "hk_hkjc_ar_2122.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-2122.pdf"),
        2023: (7560.0, "hk_hkjc_ar_2223.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-2223.pdf"),
        2024: (8562.0, "hk_hkjc_ar_2324.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-2324.pdf"),
        2025: (8993.0, "hk_hkjc_ar_2425.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-2425.pdf"),
        2026: (9372.0, "hk_hkjc_ar_2526.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-reports/2526/annual-report-2526.pdf"),
    }
    for yr, (mhkd, fn, url) in hk_mhkd.items():
        val = mhkd * 1e6
        extra = " Mark Six draws suspended Feb-Sep 2020 during COVID-19." if yr in (2020, 2021) else ""
        if yr == 2026:
            extra += " Uses 2025 WB FX and CPI_2025=1.0 baseline for FY2025/26 (Jul 2025-Jun 2026)."
        note = f"HKJC Audited Annual Report FY{yr-1}/{str(yr)[2:]}: Mark Six Lottery amounts wagered = HKD {mhkd:,.0f}M ({fn}).{extra}"
        add_panel("HK", yr, "HKD", val, "pure_lottery", "GROSS_SALES", url, note, fn)
        add_op_fin("hk_hkjc", "HK", yr, "HKD", val, "GROSS_SALES", "annual_report", url, note)

    # ---- 17. BR (2009-2017, 2020-2024, 14 yrs, pure_lottery, GROSS_SALES, BRL — CAIXA Loterias) ----
    br_url_rep = "https://www.caixa.gov.br/downloads/caixa-loterias/repasses_arrecadacao_final_homologado.pdf"
    br_url_val = "https://www.caixa.gov.br/downloads/caixa-loterias/valores_arrecadados_v2B.PDF"
    br_url_mf = "https://www.gov.br/gestao/pt-br/central-de-conteudo/publicacoes/boletins/boletim-acompanhamento-loterias/arquivos/2018/boletim-de-acompanhamento-do-mercado-de-loteria-janeiro-2018"
    br_early = {
        2009: (7.36, "br_caixa_repasses_arrecadacao.pdf", br_url_rep),
        2010: (8.81, "br_caixa_repasses_arrecadacao.pdf", br_url_rep),
        2011: (9.73, "br_caixa_repasses_arrecadacao.pdf", br_url_rep),
        2012: (10.49, "br_caixa_repasses_arrecadacao.pdf", br_url_rep),
        2013: (11.42, "br_caixa_valores_arrecadados.pdf", br_url_val),
        2014: (13.53, "br_caixa_valores_arrecadados.pdf", br_url_val),
        2015: (14.91, "br_caixa_valores_arrecadados.pdf", br_url_val),
        2016: (12.84, "br_mf_boletim_loterias_2018.pdf", br_url_mf),
        2017: (13.88, "br_mf_boletim_loterias_2018.pdf", br_url_mf),
    }
    for yr, (b_brl, fn, url) in br_early.items():
        val = b_brl * 1e9
        note = f"CAIXA Econômica Federal / Ministério da Fazenda official Federal Lottery gross collection (Arrecadação) FY{yr} = BRL {b_brl:.2f}B ({fn})."
        add_panel("BR", yr, "BRL", val, "pure_lottery", "GROSS_SALES", url, note, fn)
        add_op_fin("br_caixa_loterias", "BR", yr, "BRL", val, "GROSS_SALES", "annual_report", url, note)
    for yr in range(2020, 2025):
        val, url = cur_val("br_caixa_loterias", yr)
        add_panel("BR", yr, "BRL", val, "pure_lottery", "GROSS_SALES", url, f"CAIXA Loterias official annual gross sales FY{yr} (2018-2019 gap omitted).")

    # ---- 18. IT (2012-2024, 13 consecutive yrs, pure_lottery, GROSS_SALES, EUR — ADM Libro Blu) ----
    it_meur = {
        2012: (17764.0, "it_adm_libro_blu_2014.pdf", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2021"),
        2013: (17321.0, "it_adm_libro_blu_2014.pdf", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2021"),
        2014: (17259.0, "it_adm_libro_blu_2016.pdf", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2021"),
        2015: (17195.0, "it_adm_libro_blu_2016.pdf", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2021"),
        2016: (18653.0, "it_adm_libro_blu_2018.pdf", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2021"),
        2017: (18117.0, "it_adm_libro_blu_2018.pdf", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2021"),
        2018: (18804.0, "it_adm_libro_blu_2018.pdf", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2021"),
        2019: (19184.74, "it_adm_libro_blu_2021_appendice.pdf", "https://www.adm.gov.it/portale/documents/20182/77358098/Libro-Blu2021-Appendice-2nov2022-prot.pdf/1ad0d6b3-a02e-9ae1-7b1e-d866b3389548"),
        2020: (15835.18, "it_adm_libro_blu_2021_appendice.pdf", "https://www.adm.gov.it/portale/documents/20182/77358098/Libro-Blu2021-Appendice-2nov2022-prot.pdf/1ad0d6b3-a02e-9ae1-7b1e-d866b3389548"),
        2021: (22098.88, "it_adm_libro_blu_2024_appendice.pdf", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2024"),
        2022: (20865.67, "it_adm_libro_blu_2024_appendice.pdf", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2024"),
        2023: (22016.83, "it_adm_libro_blu_2024_appendice.pdf", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2024"),
        2024: (22679.39, "it_adm_libro_blu_2024_appendice.pdf", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2024"),
    }
    for yr, (meur, fn, url) in it_meur.items():
        add_panel(
            "IT", yr, "EUR", meur * 1e6, "pure_lottery", "GROSS_SALES", url,
            f"ADM Libro Blu official pure-lottery gross stakes (Raccolta: Lotto + Lotterie + Giochi numerici a totalizzatore, physical + online) FY{yr} = EUR {meur:,.2f}M ({fn}).",
            fn,
        )

    # ---- 19. IE (2008, 2013, 2015-2025, 13 yrs, pure_lottery, GROSS_SALES, EUR) ----
    ie_meur = {
        2008: (840.0, "ie_lottery_report_2018.pdf", "http://jimpowereconomics.ie/wp-content/uploads/2018/11/LOTTERY-REPORT-An-assessment-of-the-online-gambling-market-in-Ireland-1.pdf", "An Post National Lottery peak pre-crisis sales"),
        2013: (635.0, "ie_lottery_report_2018.pdf", "http://jimpowereconomics.ie/wp-content/uploads/2018/11/LOTTERY-REPORT-An-assessment-of-the-online-gambling-market-in-Ireland-1.pdf", "An Post National Lottery post-austerity trough"),
        2015: (670.4, "ie_rnl_ar_2021.pdf", "https://www.rnl.ie/assets/PDFs/annual-reports/Annual-Report-2021-English.pdf", "ORNL Annual Report 2021 (Premier Lotteries Ireland)"),
        2016: (750.2, "ie_rnl_ar_2021.pdf", "https://www.rnl.ie/assets/PDFs/annual-reports/Annual-Report-2021-English.pdf", "ORNL Annual Report 2021"),
        2017: (800.2, "ie_rnl_ar_2021.pdf", "https://www.rnl.ie/assets/PDFs/annual-reports/Annual-Report-2021-English.pdf", "ORNL Annual Report 2021"),
        2018: (805.0, "ie_rnl_ar_2021.pdf", "https://www.rnl.ie/assets/PDFs/annual-reports/Annual-Report-2021-English.pdf", "ORNL Annual Report 2021"),
        2019: (884.5, "ie_rnl_ar_2021.pdf", "https://www.rnl.ie/assets/PDFs/annual-reports/Annual-Report-2021-English.pdf", "ORNL Annual Report 2021"),
        2020: (918.9, "ie_rnl_ar_2021.pdf", "https://www.rnl.ie/assets/PDFs/annual-reports/Annual-Report-2021-English.pdf", "ORNL Annual Report 2021"),
        2021: (1053.7, "ie_rnl_ar_2021.pdf", "https://www.rnl.ie/assets/PDFs/annual-reports/Annual-Report-2021-English.pdf", "ORNL Annual Report 2021"),
        2022: (884.1, "ie_rnl_ar_2025.pdf", "https://www.rnl.ie/assets/PDFs/annual-reports/ORNL-Annual-Report-2025-English.pdf", "ORNL Annual Report 2025"),
        2023: (829.4, "ie_rnl_ar_2025.pdf", "https://www.rnl.ie/assets/PDFs/annual-reports/ORNL-Annual-Report-2025-English.pdf", "ORNL Annual Report 2025"),
        2024: (855.7, "ie_rnl_ar_2025.pdf", "https://www.rnl.ie/assets/PDFs/annual-reports/ORNL-Annual-Report-2025-English.pdf", "ORNL Annual Report 2025"),
        2025: (871.6, "ie_rnl_ar_2025.pdf", "https://www.rnl.ie/assets/PDFs/annual-reports/ORNL-Annual-Report-2025-English.pdf", "ORNL Annual Report 2025"),
    }
    for yr, (meur, fn, url, desc) in ie_meur.items():
        val = meur * 1e6
        note = f"Ireland National Lottery gross ticket sales FY{yr} = EUR {meur:,.1f}M ({desc}, {fn})."
        add_panel("IE", yr, "EUR", val, "pure_lottery", "GROSS_SALES", url, note, fn)
        if 2015 <= yr <= 2019:
            add_op_fin("ie_premier_lotteries", "IE", yr, "EUR", val, "GROSS_SALES", "regulator_report", url, note)

    # ---- 20. BE (2014-2025, 12 consecutive yrs, pure_lottery, GROSS_SALES, EUR — Nationale Loterij) ----
    be_url = "https://www.nationale-loterij.be/content/dam/opp/corporate/about-us/our-document-and-publication/annual-reports/nl/jaarverslag-nationale-loterij-2025-nl.pdf"
    be_meur = {
        2014: 1186.0, 2015: 1140.0, 2016: 1142.0, 2017: 1238.0, 2018: 1292.0, 2019: 1408.0,
        2020: 1404.0, 2021: 1529.0, 2022: 1494.0, 2023: 1490.0, 2024: 1553.0, 2025: 1666.0,
    }
    for yr, meur in be_meur.items():
        val = meur * 1e6
        note = f"Nationale Loterij / Loterie Nationale Belgium Jaarverslag 2025 p.82: pure lottery stakes (excl. Scooore sports betting) FY{yr} = EUR {meur:,.0f}M."
        add_panel("BE", yr, "EUR", val, "pure_lottery", "GROSS_SALES", be_url, note, "be_nationale_loterij_ar_2025.pdf")
        add_op_fin("be_nationale_loterij", "BE", yr, "EUR", val, "GROSS_SALES", "annual_report", be_url, note)

    # ---- 21. CO (2012-2016, 2018, 2021-2025, 11 yrs, pure_lottery, GROSS_SALES, COP — Coljuegos) ----
    co_url = "https://www.datos.gov.co/resource/2zg4-ahca.json"
    for yr, val in parse_co_coljuegos().items():
        add_panel(
            "CO", yr, "COP", val, "pure_lottery", "GROSS_SALES", co_url,
            f"Colombia Coljuegos / datos.gov.co (2zg4-ahca) departmental lottery gross sales FY{yr} (2017, 2019, 2020 excluded due to upstream 1000x Socrata entry corruption).",
            "co_coljuegos_ventas_loterias_2zg4_ahca.json",
        )

    # ---- 22. HU (2014-2024, 11 consecutive yrs, blended_casino_sports, GROSS_SALES, HUF — Szerencsejáték) ----
    hu_early = {
        2014: (304510.0, "hu_sz_ar_2016.pdf", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180807094403/annual-report-2016.pdf"),
        2015: (351468.0, "hu_sz_ar_2016.pdf", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180807094403/annual-report-2016.pdf"),
        2016: (386366.0, "hu_sz_ar_2016.pdf", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180807094403/annual-report-2016.pdf"),
        2017: (436679.0, "hu_sz_ar_2018.pdf", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180801093739/szrt-2018-eves-jelentes-eng-0324.pdf"),
        2018: (491127.0, "hu_sz_ar_2018.pdf", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180801093739/szrt-2018-eves-jelentes-eng-0324.pdf"),
        2019: (542600.0, "hu_sz_sr_2019.pdf", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180801093739/szzrt-sustainability-report-2019-eng-fin.1.pdf"),
        2020: (575400.0, "hu_sz_sr_2020.pdf", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180801093739/szzrt-fenntarthatosagi-jelentes-2020-3.pdf"),
        2021: (701400.0, "hu_sz_sr_2021.pdf", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180801093739/szzrt-fenntarthatosagi-jelentes-200x200-hun-2021.pdf"),
    }
    for yr, (mhuf, fn, url) in hu_early.items():
        val = mhuf * 1e6
        note = f"Szerencsejáték Zrt. official sales revenue (Árbevétel, lotteries + sports betting) FY{yr} = HUF {mhuf:,.0f}M ({fn})."
        add_panel("HU", yr, "HUF", val, "blended_casino_sports", "GROSS_SALES", url, note, fn)
        add_op_fin("hu_szerencsejatek", "HU", yr, "HUF", val, "GROSS_SALES", "annual_report", url, note)
    for yr in (2022, 2023, 2024):
        val, url = cur_val("hu_szerencsejatek", yr)
        fn = "hu_sz_sr_2022.pdf" if yr == 2022 else None
        add_panel("HU", yr, "HUF", val, "blended_casino_sports", "GROSS_SALES", url, f"Szerencsejáték Zrt. Annual Report FY{yr} consolidated sales revenue.", fn)

    # ---- 23. PL (2016-2025, 10 consecutive yrs, pure_lottery, GROSS_SALES, PLN — Poland MF) ----
    pl_kpln = {
        2016: (4576334.0, "pl_mf_hazard_2017.pdf", "https://api.dane.gov.pl/media/resources/20200120/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2017_r..pdf"),
        2017: (4641623.0, "pl_mf_hazard_2017.pdf", "https://api.dane.gov.pl/media/resources/20200120/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2017_r..pdf"),
        2018: (4916376.0, "pl_mf_hazard_2018.pdf", "https://api.dane.gov.pl/media/resources/20191029/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2018_r_.pdf"),
        2019: (5307604.0, "pl_mf_hazard_2019.pdf", "https://api.dane.gov.pl/media/resources/20201001/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2019_r..pdf"),
        2020: (5290874.0, "pl_mf_hazard_2020.pdf", "https://api.dane.gov.pl/media/resources/20211007/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2020_roku.pdf"),
        2021: (5994420.0, "pl_mf_hazard_2021.pdf", "https://api.dane.gov.pl/media/resources/20221013/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2021_roku.pdf"),
        2022: (6755650.0, "pl_mf_hazard_2022.pdf", "https://api.dane.gov.pl/media/resources/20231020/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2022_roku.pdf"),
        2023: (7480957.0, "pl_mf_hazard_2023.pdf", "https://api.dane.gov.pl/media/resources/20241015/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2023_roku.pdf"),
        2024: (8618830.0, "pl_mf_hazard_2024.pdf", "https://api.dane.gov.pl/media/resources/20251015/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2024_roku.pdf"),
        2025: (9687259.0, "pl_mf_hazard_2025.pdf", "https://api.dane.gov.pl/media/resources/20260930/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_roku_2025.pdf"),
    }
    for yr, (kpln, fn, url) in pl_kpln.items():
        add_panel(
            "PL", yr, "PLN", kpln * 1000.0, "pure_lottery", "GROSS_SALES", url,
            f"Poland Ministry of Finance Gambling Act Report FY{yr}: pure lottery revenue (Gry liczbowe + Loterie pieniężne, excl. Total Casino online slots) = PLN {kpln:,.0f}k ({fn}).",
            fn,
        )

    # ---- 24. ES (2017-2025, 9 consecutive yrs, pure_lottery, GROSS_SALES, EUR — SELAE + ONCE) ----
    es_url_cj = "https://cejuego.com/publicaciones/"
    es_selae_once = {
        2017: (8918.0, 1982.0, "es_cejuego_anuario_2022.pdf"),
        2018: (9000.0, 2161.0, "es_cejuego_anuario_2022.pdf"),
        2019: (9257.0, 2255.0, "es_cejuego_anuario_2023.pdf"),
        2020: (7687.0, 1615.0, "es_cejuego_anuario_2024.pdf"),
        2021: (9359.0, 2150.0, "es_cejuego_anuario_2024.pdf"),
        2022: (9687.0, 2426.0, "es_cejuego_anuario_2024.pdf"),
        2023: (9956.0, 2624.0, "es_cejuego_anuario_2024.pdf"),
    }
    for yr, (selae_m, once_m, fn) in es_selae_once.items():
        tot = (selae_m + once_m) * 1e6
        add_panel(
            "ES", yr, "EUR", tot, "pure_lottery", "GROSS_SALES", es_url_cj,
            f"Spain national public lottery gross sales (SELAE EUR {selae_m:,.0f}M + ONCE EUR {once_m:,.0f}M = EUR {selae_m+once_m:,.0f}M, CEJUEGO Anuario del Juego {fn}).",
            fn,
        )
        if yr in (2017, 2018):
            add_op_fin("es_selae", "ES", yr, "EUR", selae_m * 1e6, "GROSS_SALES", "industry_report", es_url_cj, f"SELAE gross sales FY{yr} = EUR {selae_m:,.0f}M (CEJUEGO {fn}).")
        if yr <= 2022:
            add_op_fin("es_once", "ES", yr, "EUR", once_m * 1e6, "GROSS_SALES", "industry_report", es_url_cj, f"ONCE gross sales FY{yr} = EUR {once_m:,.0f}M (CEJUEGO {fn}).")
    for yr in (2024, 2025):
        s_val, s_url = cur_val("es_selae", yr)
        o_val, _ = cur_val("es_once", yr)
        add_panel(
            "ES", yr, "EUR", s_val + o_val, "pure_lottery", "GROSS_SALES", s_url,
            f"Spain national public lottery gross sales FY{yr}: SELAE EUR {s_val/1e6:,.1f}M + ONCE EUR {o_val/1e6:,.1f}M = EUR {(s_val+o_val)/1e6:,.1f}M (official operator releases).",
        )

    # ---- 25. CH (2012-2015, 2018-2019, 2023-2025, 9 yrs, blended_casino_sports, GGR_REVENUE, CHF — Swisslos + Loro) ----
    swisslos_chf = {
        2009: (528224403.0, "ch_swisslos_ar_2010.pdf", "https://www.swisslos.ch/en/information/company/annual-reports.html"),
        2010: (504428104.0, "ch_swisslos_ar_2010.pdf", "https://www.swisslos.ch/en/information/company/annual-reports.html"),
        2012: (532239014.0, "ch_swisslos_ar_2013.pdf", "https://www.swisslos.ch/en/information/company/annual-reports.html"),
        2013: (533591829.0, "ch_swisslos_ar_2013.pdf", "https://www.swisslos.ch/en/information/company/annual-reports.html"),
        2014: (568331094.0, "ch_swisslos_ar_2015.pdf", "https://www.swisslos.ch/en/information/company/annual-reports.html"),
        2015: (518563445.0, "ch_swisslos_ar_2015.pdf", "https://www.swisslos.ch/en/information/company/annual-reports.html"),
        2018: (555399824.0, "ch_swisslos_ar_2019.pdf", "https://www.swisslos.ch/en/information/company/annual-reports.html"),
        2019: (594736460.0, "ch_swisslos_ar_2019.pdf", "https://www.swisslos.ch/en/information/company/annual-reports.html"),
        2023: (738153115.0, "ch_swisslos_ar_2024.pdf", "https://www.swisslos.ch/en/information/company/annual-reports.html"),
        2024: (812106987.0, "ch_swisslos_ar_2024.pdf", "https://www.swisslos.ch/en/information/company/annual-reports.html"),
        2025: (776000000.0, None, "https://www.swisslos.ch/"),
    }
    loro_chf = {
        2012: (367024827.0, "ch_loro_rf_2013.pdf", "https://www.loro.ch/"),
        2013: (377735251.0, "ch_loro_rf_2013.pdf", "https://www.loro.ch/"),
        2014: (387641965.0, "ch_loro_rf_2015.pdf", "https://www.loro.ch/"),
        2015: (376822634.0, "ch_loro_rf_2015.pdf", "https://www.loro.ch/"),
        2016: (398339061.0, "ch_loro_rf_2017.pdf", "https://www.loro.ch/files/rapport-financier-2017.pdf"),
        2017: (386486537.0, "ch_loro_rf_2017.pdf", "https://www.loro.ch/files/rapport-financier-2017.pdf"),
        2018: (387962508.0, "ch_loro_rf_2019.pdf", "https://www.loro.ch/"),
        2019: (408057622.0, "ch_loro_rf_2019.pdf", "https://www.loro.ch/"),
        2020: (374287881.0, "ch_loro_rf_2021.pdf", "https://www.loro.ch/files/rapport-financier-2021.pdf"),
        2021: (396991259.0, "ch_loro_rf_2021.pdf", "https://www.loro.ch/files/rapport-financier-2021.pdf"),
        2023: (420708008.0, "ch_loro_rf_2023.pdf", "https://www.loro.ch/files/rapport-financier-2023.pdf"),
        2024: (438235241.0, "ch_loro_rf_2025.pdf", "https://ra.loro.ch/documents/RF2025-FR.pdf"),
        2025: (429824985.0, "ch_loro_rf_2025.pdf", "https://ra.loro.ch/documents/RF2025-FR.pdf"),
    }
    for yr, (val, fn, url) in swisslos_chf.items():
        if fn:
            add_op_fin("ch_swisslos", "CH", yr, "CHF", val, "GGR_REVENUE", "annual_report", url, f"Swisslos Audited Geschäftsbericht FY{yr}: Bruttospielertrag (BSE/GGR) CHF {val:,.0f} ({fn}).")
            bump(fn)
    for yr, (val, fn, url) in loro_chf.items():
        add_op_fin("ch_loterie_romande", "CH", yr, "CHF", val, "GGR_REVENUE", "annual_report", url, f"Loterie Romande Audited Rapport Financier FY{yr}: Produit brut des jeux (PBJ/GGR) CHF {val:,.0f} ({fn}).")
        bump(fn)
    for yr in sorted(set(swisslos_chf) & set(loro_chf)):
        sv, sfn, surl = swisslos_chf[yr]
        lv, lfn, _ = loro_chf[yr]
        rfs = [x for x in (sfn, lfn) if x]
        add_panel(
            "CH", yr, "CHF", sv + lv, "blended_casino_sports", "GGR_REVENUE", surl,
            f"Switzerland national intercantonal GGR (Swisslos BSE CHF {sv/1e6:,.2f}M + Loterie Romande PBJ CHF {lv/1e6:,.2f}M = CHF {(sv+lv)/1e6:,.2f}M; audited annual reports).",
            rfs,
        )

    # ---- 26. ZA (2002, 2006, 2008, 2010, 2012-2015, 2024, 9 yrs, pure_lottery, GROSS_SALES, ZAR — NLC) ----
    za_url = "https://www.nlcsa.org.za/"
    za_bzar = {
        2002: (3.497, "za_nlc_ar_2002.pdf", "NLC AR FY2001/02 ticket sales R3.497B."),
        2006: (4.400, "za_nlc_ar_2006.pdf", "NLC AR FY2005/06 ticket sales R4.40B."),
        2008: (1.600, "za_nlc_ar_2008.pdf", "NLC AR FY2007/08 partial year (7-month lottery suspension during Uthingo-to-Gidani transition) R1.60B."),
        2010: (4.700, "za_nlc_ar_2010.pdf", "NLC AR FY2009/10 ticket sales R4.70B."),
        2012: (4.900, "za_nlc_ar_2012_13.pdf", "NLC AR FY2011/12 comparative ticket sales R4.90B."),
        2013: (4.700, "za_nlc_ar_2012_13.pdf", "NLC AR FY2012/13 ticket sales R4.70B."),
        2014: (4.594, "za_nlc_ar_2015.pdf", "NLC AR FY2013/14 comparative ticket sales R4.594B."),
        2015: (4.559, "za_nlc_ar_2015.pdf", "NLC AR FY2014/15 ticket sales R4.559B."),
        2024: (7.280, "za_nlc_ar_2024.pdf", "NLC AR FY2023/24 ticket sales R7.28B (Ithuba National Lottery operator)."),
    }
    for yr, (bzar, fn, desc) in za_bzar.items():
        add_panel("ZA", yr, "ZAR", bzar * 1e9, "pure_lottery", "GROSS_SALES", za_url, f"South Africa National Lotteries Commission (NLC): {desc} ({fn}).", fn)

    # ---- 27. NL (2014-2021, 8 consecutive yrs, pure_lottery, GGR_REVENUE, EUR — KSA Marktscan 2022) ----
    nl_url = "https://kansspelautoriteit.nl/sites/default/files/marktscan_landgebonden_kansspelen_najaar_2022.pdf"
    nl_meur = {2014: 897.0, 2015: 1099.0, 2016: 1106.0, 2017: 1186.0, 2018: 1232.0, 2019: 1164.0, 2020: 1098.0, 2021: 1131.0}
    for yr, meur in nl_meur.items():
        add_panel(
            "NL", yr, "EUR", meur * 1e6, "pure_lottery", "GGR_REVENUE", nl_url,
            f"Kansspelautoriteit (KSA) Marktscan Landgebonden Kansspelen Najaar 2022 Figuur 0.1 p.4: total licensed Dutch lotteries GGR (BSR) FY{yr} = EUR {meur:,.0f}M.",
            "nl_ksa_marktscan_2022.pdf",
        )

    # ---- 28. DE (2019-2025, 7 consecutive yrs, pure_lottery, GROSS_SALES, EUR — DLTB) ----
    for yr in range(2019, 2026):
        val, url = cur_val("de_dltb", yr)
        add_panel("DE", yr, "EUR", val, "pure_lottery", "GROSS_SALES", url, f"Deutscher Lotto- und Totoblock (DLTB) 16 state lotteries aggregate gross stakes FY{yr} (cross-verified against GGL Jahresberichte GGR).")
    # Cross-check files recorded in manifest via DLTB GGL 2017-2018 GGR if desired — emit 2017-2018 GGL GGR in operator_financials with explicit GGR basis
    de_ggl_early = {
        2017: (3584.0, "de_ggl_jahresreport_2017.pdf", "https://www.gluecksspiel-behoerde.de/images/pdf/jahresreport_2017.pdf"),
        2018: (3730.0, "de_ggl_jahresreport_2020.pdf", "https://www.gluecksspiel-behoerde.de/images/pdf/jahresreport_2020_klein.pdf"),
    }
    for yr, (meur, fn, url) in de_ggl_early.items():
        add_op_fin("de_dltb", "DE", yr, "EUR", meur * 1e6, "GGR_REVENUE", "regulator_report", url, f"GGL / Gemeinsame Geschäftsstelle Glücksspiel Jahresreport: DLTB GGR (Bruttospielertrag) FY{yr} = EUR {meur:,.0f}M ({fn}).")
        bump(fn)

    # ---- 29. TW (2019-2025, 7 consecutive yrs, pure_lottery, GROSS_SALES, TWD — MOF Welfare Lottery) ----
    tw_url = "https://service.mof.gov.tw/public/Data/statistic/d3.js/demo/other01/data.csv"
    for yr, val in sorted(parse_tw_mof().items()):
        note = f"Taiwan Ministry of Finance official Public Welfare Lottery gross sales FY{yr} (ROC {yr-1911}, excl. Sports Lottery; tw_mof_welfare_lottery_data.csv)."
        add_panel("TW", yr, "TWD", val, "pure_lottery", "GROSS_SALES", tw_url, note, "tw_mof_welfare_lottery_data.csv")
        add_op_fin("tw_taiwan_lottery", "TW", yr, "TWD", val, "GROSS_SALES", "government_statistics", tw_url, note)

    # ---- 30. SG (2019-2025, 7 consecutive FYs 2018/19-2024/25, blended_casino_sports, GROSS_SALES, SGD — Singapore Pools) ----
    sg_url = "https://www.singaporepools.com.sg/"
    sg_bsgd = {
        2019: (8.40, "sg_pools_ar_2019_2020.pdf"),
        2020: (8.90, "sg_pools_ar_2019_2020.pdf"),
        2021: (7.07, "sg_pools_ar_2020_2021.pdf"),
        2022: (10.10, "sg_pools_ar_2021_2022.pdf"),
        2023: (11.40, "sg_pools_ar_2022_2023.pdf"),
        2024: (12.20, "sg_pools_ar_2023_2024.pdf"),
        2025: (12.70, "sg_pools_ar_2425.pdf"),
    }
    for yr, (bsgd, fn) in sg_bsgd.items():
        val = bsgd * 1e9
        extra = " Sharp FY2020/21 drop reflects Singapore Circuit Breaker suspension of lottery draws & outlets Apr-Jun 2020." if yr == 2021 else ""
        note = f"Singapore Pools Annual Report FY{yr-1}/{str(yr)[2:]} (Apr-Mar): total betting & lottery turnover SGD {bsgd:.2f}B ({fn}).{extra}"
        add_panel("SG", yr, "SGD", val, "blended_casino_sports", "GROSS_SALES", sg_url, note, fn)
        add_op_fin("sg_singapore_pools", "SG", yr, "SGD", val, "GROSS_SALES", "annual_report", sg_url, note)

    # ---- 31. NZ (2020-2024, 5 consecutive FYs 2019/20-2023/24, pure_lottery, GGR_REVENUE, NZD — DIA) ----
    nz_url = "https://www.dia.govt.nz/gambling-statistics-expenditure"
    nz_mnzd = {2020: 631.0, 2021: 694.0, 2022: 654.0, 2023: 710.0, 2024: 792.0}
    for yr, mnzd in nz_mnzd.items():
        add_panel(
            "NZ", yr, "NZD", mnzd * 1e6, "pure_lottery", "GGR_REVENUE", nz_url,
            f"New Zealand Department of Internal Affairs (DIA) Gambling Expenditure Statistics FY{yr-1}/{str(yr)[2:]}: NZ Lotteries Commission (Lotto NZ) player expenditure (GGR) = NZD {mnzd:,.0f}M.",
            "nz_dia_gambling_expenditure_page.html",
        )
    # Also emit verified Lotto NZ FY2022/23 actual gross ticket sales into operator_financials.csv
    add_op_fin(
        "nz_lotto_nz", "NZ", 2023, "NZD", 1520.4e6, "GROSS_SALES", "annual_report",
        "https://mylotto.co.nz/about-us/reports-and-statements",
        "Lotto NZ Integrated Report FY2024/25 p.10 (actual historical comparison): FY2022/23 ticket sales NZD 1,520.4M (nz_lotto_ir_2425.pdf).",
    )
    bump("nz_lotto_ir_2425.pdf")

    # ---- 32. LU (2021-2025, 5 consecutive yrs, pure_lottery, GGR_REVENUE, EUR — Loterie Nationale) ----
    lu_meur = {
        2021: (54.783, "lu_loterie_ra_2023.pdf", "https://entreprise.loterie.lu/wp-content/uploads/2024/06/LN_rapport-annuel-2023_FINAL.pdf"),
        2022: (63.583, "lu_loterie_ra_2023.pdf", "https://entreprise.loterie.lu/wp-content/uploads/2024/06/LN_rapport-annuel-2023_FINAL.pdf"),
        2023: (76.843, "lu_loterie_ra_2023.pdf", "https://entreprise.loterie.lu/wp-content/uploads/2024/06/LN_rapport-annuel-2023_FINAL.pdf"),
        2024: (90.998, "lu_loterie_ra_2024.pdf", "https://entreprise.loterie.lu/wp-content/uploads/2025/06/LN_rapport-annuel-2024_web.pdf"),
        2025: (99.235, "lu_loterie_ra_2025.pdf", "https://entreprise.loterie.lu/wp-content/uploads/2026/06/LN_rapport-annuel-2025_FINAL2.pdf"),
    }
    for yr, (meur, fn, url) in lu_meur.items():
        val = meur * 1e6
        note = f"Loterie Nationale Luxembourg Audited Rapport Annuel FY{yr}: Revenu brut des jeux (RBJ/GGR) = EUR {meur:,.3f}M ({fn})."
        add_panel("LU", yr, "EUR", val, "pure_lottery", "GGR_REVENUE", url, note, fn)
        add_op_fin("lu_loterie_nationale", "LU", yr, "EUR", val, "GGR_REVENUE", "annual_report", url, note)

    # ---- 33. IL (2022-2025, 4 yrs, pure_lottery, GROSS_SALES, ILS — Mifal HaPayis) ----
    for yr in range(2022, 2026):
        val, url = cur_val("il_mifal_hapayis", yr)
        add_panel("IL", yr, "ILS", val, "pure_lottery", "GROSS_SALES", url, f"Mifal HaPayis (Israel National Lottery) audited annual ticket sales FY{yr}.")

    # ---- 34. RU (2021-2024, 4 yrs, pure_lottery, GGR_REVENUE, RUB — Stoloto) ----
    for yr in range(2021, 2025):
        val, url = cur_val("ru_stoloto", yr)
        add_panel("RU", yr, "RUB", val, "pure_lottery", "GGR_REVENUE", url, f"Stoloto (Russian state lotteries distributor) RAS annual revenue (GGR/commission basis) FY{yr}.")

    # ---- 35. PT (2022-2024, 3 yrs, pure_lottery, GROSS_SALES, EUR — SCML Jogos Santa Casa) ----
    pt_url = "https://www.jogossantacasa.pt/"
    for yr, meur in [(2022, 3065.0), (2023, 3130.0), (2024, 3143.0)]:
        val = meur * 1e6
        note = f"SCML Jogos Santa Casa Relatório e Contas 2024: Vendas Brutas dos Jogos FY{yr} = EUR {meur:,.0f}M (pt_scml_jogos_2024.pdf)."
        add_panel("PT", yr, "EUR", val, "pure_lottery", "GROSS_SALES", pt_url, note, "pt_scml_jogos_2024.pdf")
        if yr == 2022:
            add_op_fin("pt_jogos_santa_casa", "PT", yr, "EUR", val, "GROSS_SALES", "annual_report", pt_url, note)

    # ---- 36. AT (2023 pure_lottery, 2024-2025 blended_casino_sports, 3 yrs, GGR_REVENUE, EUR) ----
    for yr in (2023, 2024, 2025):
        val, url = cur_val("at_austrian_lotteries", yr)
        if yr == 2023:
            add_panel("AT", yr, "EUR", val, "pure_lottery", "GGR_REVENUE", url, "Österreichische Lotterien FY2023 Lotteries-segment GGR EUR 946.8M (Casinos Austria Group).")
        else:
            add_panel(
                "AT", yr, "EUR", val, "blended_casino_sports", "GGR_REVENUE", url,
                f"Allwyn International AG Annual Report 2025: Austria segment (Casinos Austria + Austrian Lotteries) FY{yr} GGR EUR {val/1e6:,.1f}M (scope break vs 2023 lotteries-only; YoY null for 2024).",
                "eu_allwyn_ar_2025.pdf", break_yoy=(yr == 2024),
            )

    # ---- 37. PH (2023-2025, 3 yrs, pure_lottery, GROSS_SALES, PHP — PCSO) ----
    for yr in (2023, 2024, 2025):
        val, url = cur_val("ph_pcso", yr)
        add_panel("PH", yr, "PHP", val, "pure_lottery", "GROSS_SALES", url, f"Philippine Charity Sweepstakes Office (PCSO) official annual gross retail sales FY{yr}.")

    # ---- 38. CL (2022-2024, 3 yrs, pure_lottery, GROSS_SALES, CLP — Polla Chilena) ----
    for yr in (2022, 2023, 2024):
        val, url = cur_val("cl_polla_chilena", yr)
        add_panel("CL", yr, "CLP", val, "pure_lottery", "GROSS_SALES", url, f"Polla Chilena de Beneficencia S.A. audited CMF annual gross sales FY{yr} (primary national state lottery).")

    # ---- 39. MU (2022-2024, 3 yrs, pure_lottery, GROSS_SALES, MUR — Lottotech) ----
    for yr in (2022, 2023, 2024):
        val, url = cur_val("mu_lottotech", yr)
        add_panel("MU", yr, "MUR", val, "pure_lottery", "GROSS_SALES", url, f"Lottotech Ltd (Mauritius National Lottery) SEM audited annual gross ticket turnover FY{yr}.")

    # ---- 40-44. Additional Verified National Monopoly Multi-Year Panels (2 yrs each: TH, JM, MT, BG, CI) ----
    extra_curated = [
        ("TH", "th_glo", (2024, 2025), "THB", "pure_lottery", "GROSS_SALES", "Government Lottery Office (GLO Thailand) official annual ticket sales"),
        ("JM", "jm_supreme_ventures_limited_svl", (2023, 2024), "JMD", "blended_casino_sports", "GROSS_SALES", "Supreme Ventures Limited (Jamaica) JSE audited consolidated gaming income"),
        ("MT", "mt_national_lottery", (2023, 2024), "EUR", "blended_casino_sports", "GROSS_SALES", "IZI Group / National Lottery plc (Malta) audited annual turnover"),
        ("BG", "bg_bulgarian_sports_totalizator", (2023, 2024), "BGN", "pure_lottery", "GROSS_SALES", "Bulgarian Sports Totalizator (BST) annual state lottery revenue"),
        ("CI", "ci_lonaci", (2023, 2024), "XOF", "blended_casino_sports", "GROSS_SALES", "LONACI (Loterie Nationale de Côte d'Ivoire) official annual turnover"),
    ]
    for iso2, oid, yrs, curr, scope, basis, desc in extra_curated:
        for yr in yrs:
            val, url = cur_val(oid, yr)
            add_panel(iso2, yr, curr, val, scope, basis, url, f"{desc} FY{yr}.")

    # -----------------------------------------------------------------------
    # Compute USD, Real 2025 USD, YoY Growth, Macro Join, % GDP, Per Capita
    # -----------------------------------------------------------------------
    panel_raw.sort(key=lambda r: (r["iso2"], r["fiscal_year"]))
    cpi_2025 = macro["bls_cpi"][2025]
    final_panel: list[dict[str, Any]] = []
    prev_by_iso: dict[str, dict[str, Any]] = {}

    for rec in panel_raw:
        iso2 = rec["iso2"]
        yr = rec["fiscal_year"]
        curr = rec["currency_code"]
        sales_local = rec["lottery_sales_local"]
        iso3 = iso2_to_meta[iso2]["iso3"]
        cname = iso2_to_meta[iso2]["name"]

        fx, fx_tag = get_fx(iso3, curr, yr, macro)
        sales_usd = round(sales_local / fx, 2)
        cpi_yr = macro["bls_cpi"].get(yr, cpi_2025)  # 2026 uses CPI_2025 baseline (documented in notes)
        sales_real_2025_usd = round(sales_usd * (cpi_2025 / cpi_yr), 2)

        # Strict YoY nominal local growth: ONLY if consecutive yr-1 exists with identical scope, basis, currency, and no structural break
        yoy: float | None = None
        prev = prev_by_iso.get(iso2)
        if (
            prev is not None
            and prev["fiscal_year"] == yr - 1
            and prev["scope_flag"] == rec["scope_flag"]
            and prev["accounting_basis"] == rec["accounting_basis"]
            and prev["currency_code"] == curr
            and not rec["_break_yoy"]
            and prev["lottery_sales_local"] > 0
        ):
            yoy = round(((sales_local / prev["lottery_sales_local"]) - 1.0) * 100.0, 4)

        m_fields, m_tags = get_macro_fields(iso3, yr, macro)
        gdp_usd = m_fields["gdp_nominal_usd"]
        pop = m_fields["population"]
        sales_pct_gdp = round((sales_usd / gdp_usd) * 100.0, 5) if (gdp_usd and gdp_usd > 0) else None
        sales_per_cap = round(sales_usd / pop, 2) if (pop and pop > 0) else None

        note_full = rec["notes"]
        if m_tags:
            note_full = f"{note_full} [{'; '.join(m_tags)}]"

        final_panel.append({
            "panel_id": f"{iso2.lower()}_{yr}",
            "iso2": iso2,
            "country_name_en": cname,
            "fiscal_year": yr,
            "currency_code": curr,
            "lottery_sales_local": sales_local,
            "lottery_sales_usd": sales_usd,
            "lottery_sales_real_2025_usd": sales_real_2025_usd,
            "yoy_nominal_local_growth_pct": yoy,
            "scope_flag": rec["scope_flag"],
            "accounting_basis": rec["accounting_basis"],
            "real_gdp_growth_pct": m_fields["gdp_growth"],
            "unemployment_rate_pct": m_fields["unemployment"],
            "cpi_inflation_pct": m_fields["cpi_inflation"],
            "gdp_nominal_usd": gdp_usd,
            "population": pop,
            "sales_pct_gdp": sales_pct_gdp,
            "sales_per_capita_usd": sales_per_cap,
            "source_url": rec["source_url"],
            "notes": note_full,
        })
        prev_by_iso[iso2] = rec

    op_fin_new.sort(key=lambda r: (r["operator_id"], r["fiscal_year"]))
    return final_panel, op_fin_new, file_counts


# ---------------------------------------------------------------------------
# 4. Sources Manifest Builder (100% SHA-256 Verified)
# ---------------------------------------------------------------------------
def build_sources_manifest(file_counts: dict[str, int], total_panel_rows: int) -> list[dict[str, Any]]:
    """Build exact sources_manifest rows for every raw file consumed by the panel."""
    # Exact metadata catalog for every raw file referenced
    meta_catalog: dict[str, tuple[str, str, str, str]] = {
        # Macro baselines
        "wb_gdp_growth_NY_GDP_MKTP_KD_ZG.json": ("World Bank WDI Real GDP Growth (NY.GDP.MKTP.KD.ZG, 1970-2025)", "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?date=1970:2025&format=json", "CC-BY-4.0 (World Bank Open Data)", "open_cc"),
        "wb_unemployment_SL_UEM_TOTL_ZS.json": ("World Bank WDI Unemployment Rate (SL.UEM.TOTL.ZS, 1970-2025)", "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?date=1970:2025&format=json", "CC-BY-4.0 (World Bank Open Data)", "open_cc"),
        "wb_cpi_inflation_FP_CPI_TOTL_ZG.json": ("World Bank WDI CPI Inflation (FP.CPI.TOTL.ZG, 1970-2025)", "https://api.worldbank.org/v2/country/all/indicator/FP.CPI.TOTL.ZG?date=1970:2025&format=json", "CC-BY-4.0 (World Bank Open Data)", "open_cc"),
        "wb_gdp_nominal_NY_GDP_MKTP_CD.json": ("World Bank WDI Nominal GDP USD (NY.GDP.MKTP.CD, 1970-2025)", "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.CD?date=1970:2025&format=json", "CC-BY-4.0 (World Bank Open Data)", "open_cc"),
        "wb_population_SP_POP_TOTL.json": ("World Bank WDI Total Population (SP.POP.TOTL, 1970-2025)", "https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?date=1970:2025&format=json", "CC-BY-4.0 (World Bank Open Data)", "open_cc"),
        "wb_fx_official_PA_NUS_FCRF.json": ("World Bank WDI Official Exchange Rate (PA.NUS.FCRF, 1970-2025)", "https://api.worldbank.org/v2/country/all/indicator/PA.NUS.FCRF?date=1970:2025&format=json", "CC-BY-4.0 (World Bank Open Data)", "open_cc"),
        "bls_CUUR0000SA0_CPIAUCNS_1970_2025.json": ("US BLS CPI-U All Urban Consumers (CUUR0000SA0, 1970-2025)", "https://api.bls.gov/publicAPI/v2/timeseries/data/CUUR0000SA0", "US Government Public Domain", "open_public_domain"),
        "bis_fx_twd_annual.csv": ("BIS Annual Exchange Rates TWD/USD (WS_XRU, 1996-2025)", "https://stats.bis.org/api/v2/data/dataflow/BIS/WS_XRU/1.0/A.TW.TWD.A?format=csv", "BIS Open Data Terms", "open_cc"),
        "imf_weo_NGDP_RPCH.json": ("IMF World Economic Outlook DataMapper Real GDP Growth (NGDP_RPCH)", "https://www.imf.org/external/datamapper/api/v1/NGDP_RPCH", "IMF Copyright / Public Statistical Facts", "public_facts_only"),
        "imf_weo_LUR.json": ("IMF World Economic Outlook DataMapper Unemployment Rate (LUR)", "https://www.imf.org/external/datamapper/api/v1/LUR", "IMF Copyright / Public Statistical Facts", "public_facts_only"),
        "imf_weo_PCPIPCH.json": ("IMF World Economic Outlook DataMapper CPI Inflation (PCPIPCH)", "https://www.imf.org/external/datamapper/api/v1/PCPIPCH", "IMF Copyright / Public Statistical Facts", "public_facts_only"),
        "imf_weo_NGDPD.json": ("IMF World Economic Outlook DataMapper Nominal GDP USD (NGDPD)", "https://www.imf.org/external/datamapper/api/v1/NGDPD", "IMF Copyright / Public Statistical Facts", "public_facts_only"),
        "imf_weo_LP.json": ("IMF World Economic Outlook DataMapper Population (LP)", "https://www.imf.org/external/datamapper/api/v1/LP", "IMF Copyright / Public Statistical Facts", "public_facts_only"),
        # US Census
        "us_census_State_Govt_Fin.zip": ("US Census Bureau Historical State Government Finances MDB (1973-1991 Z51)", "https://www2.census.gov/programs-surveys/gov-finances/datasets/historical/State_Govt_Fin.zip", "US Government Public Domain", "open_public_domain"),
        "us_census_GS00STATEFIN02_2012_2024.zip": ("US Census Bureau ASFIN Time Series GS00STATEFIN02 (2012-2024 Z51)", "https://data.census.gov/table/GOVSSTATEFINTIMESERIES.GS00STATEFIN02", "US Government Public Domain", "open_public_domain"),
        # Canada
        "ca_statcan_36100124_detailed_hfce.zip": ("Statistics Canada Table 36-10-0124-01 Detailed HFCE Games of Chance (1981-2025)", "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3610012401", "Statistics Canada Open Licence", "open_cc"),
        # China
        "cn_gotohui_lottery_history.html": ("China Welfare Lottery Historical Annual Sales Archive (1987-2015, MOF/CWL)", "https://www.gotohui.com/finance/show-189439", "Public Statistical Facts", "public_facts_only"),
        "cn_mof_2024_welfare_fund.html": ("PRC Ministry of Finance 2024 National Lottery Public Welfare Fund Announcement", "https://zhs.mof.gov.cn/zhengcefabu/202508/t20250828_3970977.htm", "Official Government Statistical Release", "public_facts_only"),
        "cn_chinalotsynergy_ar.pdf": ("China LotSynergy Annual Report (PRC MOF National Lottery Totals 2008-2018)", "http://www.chinalotsynergy.com/cf/pdf/cbe153925f2546938fbdc16c9da7aea7.pdf", "Corporate Annual Report / Public Facts", "public_facts_only"),
        # Japan
        "jp_soumu_system_000781378.pdf": ("Japan MIC (Soumu) Takarakuji System Overview & Sales History FY1989-FY2020", "https://www.soumu.go.jp/main_content/000781378.pdf", "Japanese Government Open Public Statistics", "public_facts_only"),
        "jp_takarakuji_proceeds_fy24.html": ("Takarakuji Official FY2024 (Reiwa 6) Sales & Proceeds Statement", "https://www.takarakuji-official.jp/about/proceeds/top.html", "Public Statistical Facts", "public_facts_only"),
        # South Korea
        "kr_nabo_lottery_report.pdf": ("Korea National Assembly Budget Office (NABO) Lottery Sales Report (1984-2011)", "https://korea.nabo.go.kr/board/file/down.do?fid=10431", "Korea Public Government Report", "public_facts_only"),
        # Australia
        "au_qgso_40th_1998_2024_product_tables.xlsx": ("Queensland Treasury QGSO Australian Gambling Statistics 40th Ed. Product Tables", "https://www.qgso.qld.gov.au/statistics/theme/society/gambling/australian-gambling-statistics", "CC-BY-4.0 (Queensland Government)", "open_cc"),
        "au_qgso_41st_1999_2025_product_tables.xlsx": ("Queensland Treasury QGSO Australian Gambling Statistics 41st Ed. Product Tables", "https://www.qgso.qld.gov.au/statistics/theme/society/gambling/australian-gambling-statistics", "CC-BY-4.0 (Queensland Government)", "open_cc"),
        # UK
        "gb_nlc_ar_2004_05.pdf": ("UK National Lottery Commission Annual Report & Accounts 2004/05", "https://www.gov.uk/government/publications/national-lottery-commission-annual-report-and-accounts-2004-to-2005", "UK Open Government Licence v3.0", "open_cc"),
        "gb_nlc_ar_2006_07.pdf": ("UK National Lottery Commission Annual Report & Accounts 2006/07", "https://www.gov.uk/government/publications/national-lottery-commission-annual-report-and-accounts-2006-to-2007", "UK Open Government Licence v3.0", "open_cc"),
        "gb_nlc_ar_2008_09.pdf": ("UK National Lottery Commission Annual Report & Accounts 2008/09", "https://www.gov.uk/government/publications/the-national-lottery-commission-annual-report-and-accounts-2008-to-2009", "UK Open Government Licence v3.0", "open_cc"),
        "gb_ukgc_industry_stats_fy2526_corr.xlsx": ("UK Gambling Commission Industry Statistics September 2026 Workbook", "https://www.gamblingcommission.gov.uk/statistics-and-research/publication/industry-statistics-september-2026", "UK Open Government Licence v3.0", "open_cc"),
        # Czechia
        "cz_mfcr_loterii_2005.html": ("Czech Ministry of Finance Lottery Results Archive (2000-2004)", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy", "Czech Government Open Public Statistics", "public_facts_only"),
        "cz_mfcr_loterii_2008.html": ("Czech Ministry of Finance Lottery Results Archive (2005-2007)", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy", "Czech Government Open Public Statistics", "public_facts_only"),
        "cz_mfcr_loterii_2010.html": ("Czech Ministry of Finance Lottery Results Archive (2008-2009)", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy", "Czech Government Open Public Statistics", "public_facts_only"),
        "cz_mfcr_loterii_2011.html": ("Czech Ministry of Finance Lottery Results Archive (2010-2011)", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy", "Czech Government Open Public Statistics", "public_facts_only"),
        "cz_mfcr_results_2017.html": ("Czech Ministry of Finance Gambling Statistics Summary (2012-2016)", "https://www.mfcr.cz/cs/kontrola-a-regulace/hazardni-hry/statistiky-a-prehledy", "Czech Government Open Public Statistics", "public_facts_only"),
        "cz_fs_Kompletni_tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_he.xlsx": ("Czech Financial Administration Gambling Tax Statistics 2019", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Kompletni_tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_he.xlsx", "Czech Government Open Public Data", "open_public_domain"),
        "cz_fs_Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her_rok_2020.xlsx": ("Czech Financial Administration Gambling Tax Statistics 2020", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her_rok_2020.xlsx", "Czech Government Open Public Data", "open_public_domain"),
        "cz_fs_Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her-2021.xlsx": ("Czech Financial Administration Gambling Tax Statistics 2021", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her-2021.xlsx", "Czech Government Open Public Data", "open_public_domain"),
        "cz_fs_Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her-2022.xlsx": ("Czech Financial Administration Gambling Tax Statistics 2022", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her-2022.xlsx", "Czech Government Open Public Data", "open_public_domain"),
        "cz_fs_Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her_za_rok_2-5.xlsx": ("Czech Financial Administration Gambling Tax Statistics 2023", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her_za_rok_2-5.xlsx", "Czech Government Open Public Data", "open_public_domain"),
        "cz_fs_Tabulka_souhrne_udaje_dan_z_hazardnich_her_1-4Q_2024.xlsx": ("Czech Financial Administration Gambling Tax Statistics 2024", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Tabulka_souhrne_udaje_dan_z_hazardnich_her_1-4Q_2024.xlsx", "Czech Government Open Public Data", "open_public_domain"),
        "cz_fs_Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her_za_rok_2-10.xlsx": ("Czech Financial Administration Gambling Tax Statistics 2025", "https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her_za_rok_2-10.xlsx", "Czech Government Open Public Data", "open_public_domain"),
        # Finland
        "fi_veikkaus_ar_2007.pdf": ("Veikkaus Oy Annual Report 2007 (FY2003-2007)", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2007_suomi.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "fi_veikkaus_ar_2010.pdf": ("Veikkaus Oy Annual Report 2010 (FY2008-2010)", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2010.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "fi_veikkaus_ar_2013.pdf": ("Veikkaus Oy Annual Report 2013 (FY2011-2013)", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2013.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "fi_veikkaus_ar_2015.pdf": ("Veikkaus Oy Annual Report 2015 (FY2014-2015)", "https://www.veikkausgroup.com/sites/default/files/2025-05/vuosiraportti_2015_suomi.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "fi_veikkaus_ar_2017.pdf": ("Veikkaus Oy Annual Report 2017 (Post-Merger)", "https://www.veikkausgroup.com/sites/default/files/2025-04/veikkaus_vuosiraportti_2017.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "fi_veikkaus_ar_2018.pdf": ("Veikkaus Oy Annual Report 2018", "https://www.veikkausgroup.com/sites/default/files/2025-04/veikkaus_vuosiraportti_2018.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "fi_veikkaus_ar_2020.pdf": ("Veikkaus Oy Annual & Sustainability Report 2020", "https://www.veikkausgroup.com/sites/default/files/2025-04/vuosi_-ja-vastuullisuusraportti_2020.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "fi_veikkaus_ar_2022.pdf": ("Veikkaus Oy Annual & Sustainability Report 2022", "https://www.veikkausgroup.com/sites/default/files/2025-04/veikkaus_vuosi_ja-vastuullisuusraportti_2022_lowres.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "fi_veikkaus_ar_2023.pdf": ("Veikkaus Oy Annual & Sustainability Report 2023", "https://www.veikkausgroup.com/sites/default/files/2025-04/Veikkaus_Vuosi_ja_vastuullisuusraportti_2023.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "fi_veikkaus_ar_2025.pdf": ("Veikkaus Oy Annual & Sustainability Report 2025", "https://www.veikkausgroup.com/sites/default/files/2026-04/Veikkaus_Annual_and_Sustainability_Report_2025_FINAL.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        # France
        "fr_senat_trucy_2006_r06_058.html": ("French Senate Trucy Report (2006) FDJ Stakes 1999-2005", "https://www.senat.fr/rap/r06-058/r06-058.html", "French Parliamentary Public Report", "public_facts_only"),
        "fr_ofdt_fdj_2010.pdf": ("OFDT Observatoire des Jeux FDJ Overview 2010 (FY2006-2010)", "https://www.ofdt.fr/odj/FDJ_2010.pdf", "French Public Observatory Report", "public_facts_only"),
        "fr_fdj_deu_2019.pdf": ("FDJ Group Universal Registration Document 2019 (FY2018-2019)", "https://www.groupefdj.com", "Corporate Regulatory Filing / Public Facts", "public_facts_only"),
        "fr_fdj_pr_2020.pdf": ("FDJ Group FY2020 Full-Year Results Press Release", "https://www.groupefdj.com", "Corporate Press Release / Public Facts", "public_facts_only"),
        "fr_fdj_pr_2021.pdf": ("FDJ Group FY2021 Full-Year Results Press Release", "https://www.groupefdj.com", "Corporate Press Release / Public Facts", "public_facts_only"),
        "fr_fdj_pr_2022.pdf": ("FDJ Group FY2022 Full-Year Results Press Release", "https://www.groupefdj.com", "Corporate Press Release / Public Facts", "public_facts_only"),
        # Norway
        "no_lottstift_norske_pengespel_2015.pdf": ("Norwegian Gaming Authority (Lottstift) Pengespelmarknaden 2015 (2009-2015)", "https://lottstift.no/om-oss/tall-og-fakta/omsetning-i-pengespill/", "Norwegian Public Regulator Report (NLOD)", "open_cc"),
        "no_lottstift_norske_pengespel_2018.pdf": ("Norwegian Gaming Authority (Lottstift) Pengespelmarknaden 2018 (2012-2018)", "https://lottstift.no/om-oss/tall-og-fakta/omsetning-i-pengespill/", "Norwegian Public Regulator Report (NLOD)", "open_cc"),
        "no_lottstift_norske_pengespel_2024.pdf": ("Norwegian Gaming Authority (Lottstift) Pengespelmarknaden 2024 (2018-2024)", "https://lottstift.no/om-oss/tall-og-fakta/omsetning-i-pengespill/", "Norwegian Public Regulator Report (NLOD)", "open_cc"),
        "no_lottstift_norske_pengespel_2025.pdf": ("Norwegian Gaming Authority (Lottstift) Pengespelmarknaden 2025 (2019-2025)", "https://lottstift.no/om-oss/tall-og-fakta/omsetning-i-pengespill/", "Norwegian Public Regulator Report (NLOD)", "open_cc"),
        # Sweden
        "se_svenska_spel_bokslut_2010.pdf": ("AB Svenska Spel Year-End Report 2010 (FY2009-2010)", "https://om.svenskaspel.se/ekonomi/finansiella-rapporter/", "State Operator Financial Report / Public Facts", "public_facts_only"),
        "se_svenska_spel_bokslut_2012.pdf": ("AB Svenska Spel Year-End Report 2012 (FY2011-2012)", "https://om.svenskaspel.se/ekonomi/finansiella-rapporter/", "State Operator Financial Report / Public Facts", "public_facts_only"),
        "se_svenska_spel_bokslut_2014.pdf": ("AB Svenska Spel Year-End Report 2014 (FY2013-2014)", "https://om.svenskaspel.se/ekonomi/finansiella-rapporter/", "State Operator Financial Report / Public Facts", "public_facts_only"),
        "se_svenska_spel_bokslut_2016.pdf": ("AB Svenska Spel Year-End Report 2016 (FY2015-2016)", "https://om.svenskaspel.se/ekonomi/finansiella-rapporter/", "State Operator Financial Report / Public Facts", "public_facts_only"),
        "se_svenska_spel_ar_2019.pdf": ("AB Svenska Spel Annual & Sustainability Report 2019 (FY2017-2019)", "https://om.svenskaspel.se/ekonomi/finansiella-rapporter/", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "se_svenska_spel_ar_2024.pdf": ("AB Svenska Spel Annual & Sustainability Report 2024 (FY2020-2024)", "https://om.svenskaspel.se/ekonomi/finansiella-rapporter/", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "se_svenska_spel_bokslut_2025.pdf": ("AB Svenska Spel Year-End Report 2025 (Continuing Operations)", "https://om.svenskaspel.se/ekonomi/finansiella-rapporter/", "State Operator Financial Report / Public Facts", "public_facts_only"),
        # Greece + Allwyn
        "gr_opap_ar_2013.pdf": ("OPAP S.A. Annual Report 2013 (FY2009-2013)", "https://investors.opap.gr/en/results-and-news/annual-reports", "Corporate Annual Report / Public Facts", "public_facts_only"),
        "gr_opap_ar_2015.pdf": ("OPAP S.A. Annual Report 2015 (FY2014-2015)", "https://investors.opap.gr/en/results-and-news/annual-reports", "Corporate Annual Report / Public Facts", "public_facts_only"),
        "gr_opap_ar_2017.pdf": ("OPAP S.A. Integrated Annual Report 2017 (FY2016-2017)", "https://investors.opap.gr/~/media/Files/O/Opap-IR/18-05-2020/2017%20Integrated%20Annual%20Report.pdf", "Corporate Annual Report / Public Facts", "public_facts_only"),
        "gr_opap_ar_2019.pdf": ("OPAP S.A. Annual Report 2019 (FY2018)", "https://investors.opap.gr/en/results-and-news/annual-reports", "Corporate Annual Report / Public Facts", "public_facts_only"),
        "gr_opap_ar_2020.pdf": ("OPAP S.A. Integrated Report 2020 (FY2019-2020)", "https://investors.opap.gr/~/media/Files/O/Opap-IR/06022020/Integrated%20Report%202020%2016062021%20compressed.pdf", "Corporate Annual Report / Public Facts", "public_facts_only"),
        "gr_opap_ar_2022.pdf": ("OPAP S.A. Annual Report 2022 (FY2021-2022)", "https://investors.opap.gr/en/results-and-news/annual-reports", "Corporate Annual Report / Public Facts", "public_facts_only"),
        "gr_opap_fs_2024.pdf": ("OPAP S.A. Audited Financial Statements 2024 (FY2023-2024)", "https://investors.opap.gr/en/results-and-news/annual-reports", "Audited Financial Report / Public Facts", "public_facts_only"),
        "eu_allwyn_ar_2025.pdf": ("Allwyn International AG Annual Report 2025 (OPAP GR & Austria segments)", "https://investors.opap.gr/en/results-and-news/annual-reports", "Corporate Annual Report / Public Facts", "public_facts_only"),
        # Denmark
        "dk_danske_spil_ar_2014.pdf": ("Danske Spil A/S Annual Report 2014 (FY2010-2014)", "https://danskespil.dk/", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "dk_danske_spil_ar_2016.pdf": ("Danske Spil A/S Annual Report 2016 (FY2015-2016)", "https://danskespil.dk/", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "dk_danske_spil_ar_2020.pdf": ("Danske Spil A/S Annual Report 2020 (FY2017-2020)", "https://danskespil.dk/", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "dk_danske_spil_ar_2025.pdf": ("Danske Spil A/S Annual Report 2025 (FY2021-2025)", "https://danskespil.dk/", "State Operator Annual Report / Public Facts", "public_facts_only"),
        # Latvia
        "lv_iaui_izlozes_2010_2025.xls": ("Latvia IAUI Lotteries Statistics 2010-2025 (data.gov.lv)", "https://data.gov.lv/dati/dataset/b3685094-de2f-40e3-adf2-cf8c1853d87c/resource/9a8a7a39-f63e-49a2-9af0-0dd717d9c4fe/download/izlozes_neto_2010_2025.xls", "CC0-1.0 / Latvia Open Data Portal", "open_public_domain"),
        # Brazil
        "br_caixa_repasses_arrecadacao.pdf": ("CAIXA Loterias Official Collection & Social Transfers (2009-2012)", "https://www.caixa.gov.br/downloads/caixa-loterias/repasses_arrecadacao_final_homologado.pdf", "Brazilian Public Bank Statistical Release", "public_facts_only"),
        "br_caixa_valores_arrecadados.pdf": ("CAIXA Loterias Annual Collection Summary (2013-2015)", "https://www.caixa.gov.br/downloads/caixa-loterias/valores_arrecadados_v2B.PDF", "Brazilian Public Bank Statistical Release", "public_facts_only"),
        "br_mf_boletim_loterias_2018.pdf": ("Brazil Ministry of Finance Lottery Market Monitoring Bulletin Jan 2018 (2016-2017)", "https://www.gov.br/gestao/pt-br/central-de-conteudo/publicacoes/boletins/boletim-acompanhamento-loterias/arquivos/2018/boletim-de-acompanhamento-do-mercado-de-loteria-janeiro-2018", "Brazilian Government Public Report", "public_facts_only"),
        # Italy
        "it_adm_libro_blu_2014.pdf": ("Italy ADM Libro Blu 2014 (Pure Lottery Raccolta 2012-2013)", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2021", "Italian Public Agency Statistical Report", "public_facts_only"),
        "it_adm_libro_blu_2016.pdf": ("Italy ADM Libro Blu 2016 (Pure Lottery Raccolta 2014-2015)", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2021", "Italian Public Agency Statistical Report", "public_facts_only"),
        "it_adm_libro_blu_2018.pdf": ("Italy ADM Libro Blu 2018 (Pure Lottery Raccolta 2016-2018)", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2021", "Italian Public Agency Statistical Report", "public_facts_only"),
        "it_adm_libro_blu_2021_appendice.pdf": ("Italy ADM Libro Blu 2021 Appendice Statistica (2019-2020)", "https://www.adm.gov.it/portale/documents/20182/77358098/Libro-Blu2021-Appendice-2nov2022-prot.pdf/1ad0d6b3-a02e-9ae1-7b1e-d866b3389548", "Italian Public Agency Statistical Report", "public_facts_only"),
        "it_adm_libro_blu_2024_appendice.pdf": ("Italy ADM Libro Blu 2024 Appendice Statistica (2021-2024)", "https://www.adm.gov.it/portale/libro-blu-organizzazione-statistiche-e-attivita-anno-2024", "Italian Public Agency Statistical Report", "public_facts_only"),
        # Ireland
        "ie_lottery_report_2018.pdf": ("Jim Power Economics Ireland National Lottery Report 2018 (FY2008 & FY2013)", "http://jimpowereconomics.ie/wp-content/uploads/2018/11/LOTTERY-REPORT-An-assessment-of-the-online-gambling-market-in-Ireland-1.pdf", "Public Economic Report / Statistical Facts", "public_facts_only"),
        "ie_rnl_ar_2021.pdf": ("Office of the Regulator of the National Lottery (Ireland) Annual Report 2021 (2015-2021)", "https://www.rnl.ie/assets/PDFs/annual-reports/Annual-Report-2021-English.pdf", "Irish Public Regulator Report", "public_facts_only"),
        "ie_rnl_ar_2025.pdf": ("Office of the Regulator of the National Lottery (Ireland) Annual Report 2025 (2022-2025)", "https://www.rnl.ie/assets/PDFs/annual-reports/ORNL-Annual-Report-2025-English.pdf", "Irish Public Regulator Report", "public_facts_only"),
        # Belgium
        "be_nationale_loterij_ar_2025.pdf": ("Nationale Loterij Belgium Jaarverslag 2025 (12-Year Pure Lottery Stakes 2014-2025)", "https://www.nationale-loterij.be/content/dam/opp/corporate/about-us/our-document-and-publication/annual-reports/nl/jaarverslag-nationale-loterij-2025-nl.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        # Colombia
        "co_coljuegos_ventas_loterias_2zg4_ahca.json": ("Colombia Coljuegos Departmental Lottery Sales Open Data (datos.gov.co 2zg4-ahca)", "https://www.datos.gov.co/resource/2zg4-ahca.json", "Colombia Open Government Data", "open_public_domain"),
        # Hungary
        "hu_sz_ar_2016.pdf": ("Szerencsejáték Zrt. Annual Report 2016 (FY2014-2016)", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180807094403/annual-report-2016.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "hu_sz_ar_2018.pdf": ("Szerencsejáték Zrt. Annual Report 2018 (FY2017-2018)", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180801093739/szrt-2018-eves-jelentes-eng-0324.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "hu_sz_sr_2019.pdf": ("Szerencsejáték Zrt. Sustainability Report 2019", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180801093739/szzrt-sustainability-report-2019-eng-fin.1.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "hu_sz_sr_2020.pdf": ("Szerencsejáték Zrt. Sustainability Report 2020", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180801093739/szzrt-fenntarthatosagi-jelentes-2020-3.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "hu_sz_sr_2021.pdf": ("Szerencsejáték Zrt. Sustainability Report 2021", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180801093739/szzrt-fenntarthatosagi-jelentes-200x200-hun-2021.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "hu_sz_sr_2022.pdf": ("Szerencsejáték Zrt. Sustainability Report 2022", "https://rolunk.szerencsejatek.hu/uploads/files/original/static_page/20180801093739/szzrt-fenntarthatosagi-jelentes-200x200-hun-2022.pdf", "State Operator Annual Report / Public Facts", "public_facts_only"),
        # Spain
        "es_cejuego_anuario_2022.pdf": ("CEJUEGO Anuario del Juego en España 2022 (SELAE & ONCE 2017-2018)", "https://cejuego.com/publicaciones/", "Public Industry Yearbook / Statistical Facts", "public_facts_only"),
        "es_cejuego_anuario_2023.pdf": ("CEJUEGO Anuario del Juego en España 2023 (SELAE & ONCE 2019)", "https://cejuego.com/publicaciones/", "Public Industry Yearbook / Statistical Facts", "public_facts_only"),
        "es_cejuego_anuario_2024.pdf": ("CEJUEGO Anuario del Juego en España 2024 (SELAE & ONCE 2020-2023)", "https://cejuego.com/publicaciones/", "Public Industry Yearbook / Statistical Facts", "public_facts_only"),
        # Switzerland
        "ch_swisslos_ar_2010.pdf": ("Swisslos Geschäftsbericht 2010 (FY2009-2010 BSE)", "https://www.swisslos.ch/en/information/company/annual-reports.html", "Operator Annual Report / Public Facts", "public_facts_only"),
        "ch_swisslos_ar_2013.pdf": ("Swisslos Geschäftsbericht 2013 (FY2012-2013 BSE)", "https://www.swisslos.ch/en/information/company/annual-reports.html", "Operator Annual Report / Public Facts", "public_facts_only"),
        "ch_swisslos_ar_2015.pdf": ("Swisslos Geschäftsbericht 2015 (FY2014-2015 BSE)", "https://www.swisslos.ch/en/information/company/annual-reports.html", "Operator Annual Report / Public Facts", "public_facts_only"),
        "ch_swisslos_ar_2019.pdf": ("Swisslos Geschäftsbericht 2019 (FY2018-2019 BSE)", "https://www.swisslos.ch/en/information/company/annual-reports.html", "Operator Annual Report / Public Facts", "public_facts_only"),
        "ch_swisslos_ar_2024.pdf": ("Swisslos Geschäftsbericht 2024 (FY2023-2024 BSE)", "https://www.swisslos.ch/en/information/company/annual-reports.html", "Operator Annual Report / Public Facts", "public_facts_only"),
        "ch_loro_rf_2013.pdf": ("Loterie Romande Rapport Financier 2013 (FY2012-2013 PBJ)", "https://www.loro.ch/", "Operator Annual Report / Public Facts", "public_facts_only"),
        "ch_loro_rf_2015.pdf": ("Loterie Romande Rapport Financier 2015 (FY2014-2015 PBJ)", "https://www.loro.ch/", "Operator Annual Report / Public Facts", "public_facts_only"),
        "ch_loro_rf_2017.pdf": ("Loterie Romande Rapport Financier 2017 (FY2016-2017 PBJ)", "https://www.loro.ch/files/rapport-financier-2017.pdf", "Operator Annual Report / Public Facts", "public_facts_only"),
        "ch_loro_rf_2019.pdf": ("Loterie Romande Rapport Financier 2019 (FY2018-2019 PBJ)", "https://www.loro.ch/", "Operator Annual Report / Public Facts", "public_facts_only"),
        "ch_loro_rf_2021.pdf": ("Loterie Romande Rapport Financier 2021 (FY2020-2021 PBJ)", "https://www.loro.ch/files/rapport-financier-2021.pdf", "Operator Annual Report / Public Facts", "public_facts_only"),
        "ch_loro_rf_2023.pdf": ("Loterie Romande Rapport Financier 2023 (FY2023 PBJ)", "https://www.loro.ch/files/rapport-financier-2023.pdf", "Operator Annual Report / Public Facts", "public_facts_only"),
        "ch_loro_rf_2025.pdf": ("Loterie Romande Rapport Financier 2025 (FY2024-2025 PBJ)", "https://ra.loro.ch/documents/RF2025-FR.pdf", "Operator Annual Report / Public Facts", "public_facts_only"),
        # South Africa
        "za_nlc_ar_2002.pdf": ("South Africa National Lotteries Board Annual Report 2002", "https://www.nlcsa.org.za/", "South African Public Regulator Report", "public_facts_only"),
        "za_nlc_ar_2006.pdf": ("South Africa National Lotteries Board Annual Report 2006", "https://www.nlcsa.org.za/", "South African Public Regulator Report", "public_facts_only"),
        "za_nlc_ar_2008.pdf": ("South Africa National Lotteries Board Annual Report 2008", "https://www.nlcsa.org.za/", "South African Public Regulator Report", "public_facts_only"),
        "za_nlc_ar_2010.pdf": ("South Africa National Lotteries Board Annual Report 2010", "https://www.nlcsa.org.za/", "South African Public Regulator Report", "public_facts_only"),
        "za_nlc_ar_2012_13.pdf": ("South Africa National Lotteries Board Annual Report 2012/13", "https://www.nlcsa.org.za/", "South African Public Regulator Report", "public_facts_only"),
        "za_nlc_ar_2015.pdf": ("South Africa National Lotteries Commission Annual Report 2014/15", "https://www.nlcsa.org.za/", "South African Public Regulator Report", "public_facts_only"),
        "za_nlc_ar_2024.pdf": ("South Africa National Lotteries Commission Annual Report 2023/24", "https://www.nlcsa.org.za/", "South African Public Regulator Report", "public_facts_only"),
        # Netherlands, Germany, Taiwan, Singapore, NZ, Luxembourg, Portugal
        "nl_ksa_marktscan_2022.pdf": ("Kansspelautoriteit (KSA) Marktscan Landgebonden Kansspelen Najaar 2022 (2014-2021)", "https://kansspelautoriteit.nl/sites/default/files/marktscan_landgebonden_kansspelen_najaar_2022.pdf", "Dutch Public Regulator Report (CC0)", "open_public_domain"),
        "de_ggl_jahresreport_2017.pdf": ("Germany GGL / Gemeinsame Geschäftsstelle Glücksspiel Jahresreport 2017", "https://www.gluecksspiel-behoerde.de/images/pdf/jahresreport_2017.pdf", "German Public Regulator Report", "public_facts_only"),
        "de_ggl_jahresreport_2020.pdf": ("Germany GGL / Gemeinsame Geschäftsstelle Glücksspiel Jahresreport 2020", "https://www.gluecksspiel-behoerde.de/images/pdf/jahresreport_2020_klein.pdf", "German Public Regulator Report", "public_facts_only"),
        "tw_mof_welfare_lottery_data.csv": ("Taiwan Ministry of Finance Public Welfare Lottery Annual Sales Dataset (2019-2025)", "https://service.mof.gov.tw/public/Data/statistic/d3.js/demo/other01/data.csv", "Taiwan Open Government Data License v1.0", "open_cc"),
        "sg_pools_ar_2019_2020.pdf": ("Singapore Pools Annual Report FY2019/20 (incl. FY2018/19)", "https://www.singaporepools.com.sg/", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "sg_pools_ar_2020_2021.pdf": ("Singapore Pools Annual Report FY2020/21", "https://www.singaporepools.com.sg/", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "sg_pools_ar_2021_2022.pdf": ("Singapore Pools Annual Report FY2021/22", "https://www.singaporepools.com.sg/", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "sg_pools_ar_2022_2023.pdf": ("Singapore Pools Annual Report FY2022/23", "https://www.singaporepools.com.sg/", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "sg_pools_ar_2023_2024.pdf": ("Singapore Pools Annual Report FY2023/24", "https://www.singaporepools.com.sg/", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "sg_pools_ar_2425.pdf": ("Singapore Pools Annual Report FY2024/25", "https://www.singaporepools.com.sg/", "State Operator Annual Report / Public Facts", "public_facts_only"),
        "nz_dia_gambling_expenditure_page.html": ("New Zealand DIA Gambling Expenditure Statistics (FY2019/20-FY2023/24)", "https://www.dia.govt.nz/gambling-statistics-expenditure", "CC-BY-4.0 (NZ Crown Copyright)", "open_cc"),
        "nz_lotto_ir_2425.pdf": ("Lotto New Zealand Integrated Report FY2024/25 (FY2022/23 actual sales)", "https://mylotto.co.nz/about-us/reports-and-statements", "NZ Crown Entity Annual Report", "public_facts_only"),
        "lu_loterie_ra_2023.pdf": ("Loterie Nationale Luxembourg Rapport Annuel 2023 (FY2021-2023 RBJ)", "https://entreprise.loterie.lu/wp-content/uploads/2024/06/LN_rapport-annuel-2023_FINAL.pdf", "Public Foundation Annual Report / Public Facts", "public_facts_only"),
        "lu_loterie_ra_2024.pdf": ("Loterie Nationale Luxembourg Rapport Annuel 2024 (FY2024 RBJ)", "https://entreprise.loterie.lu/wp-content/uploads/2025/06/LN_rapport-annuel-2024_web.pdf", "Public Foundation Annual Report / Public Facts", "public_facts_only"),
        "lu_loterie_ra_2025.pdf": ("Loterie Nationale Luxembourg Rapport Annuel 2025 (FY2025 RBJ)", "https://entreprise.loterie.lu/wp-content/uploads/2026/06/LN_rapport-annuel-2025_FINAL2.pdf", "Public Foundation Annual Report / Public Facts", "public_facts_only"),
        "pt_scml_jogos_2024.pdf": ("SCML Jogos Santa Casa Relatório e Contas 2024 (FY2022-2024 Gross Sales)", "https://www.jogossantacasa.pt/", "Operator Annual Report / Public Facts", "public_facts_only"),
    }

    # Add pattern-based entries for US 1992-2011, HK 1213-2526, PL 2017-2025
    for yr in range(1992, 2012):
        yy = str(yr)[2:]
        ext = "stlott.txt" if yr <= 1994 else ("lottery.xls" if yr <= 1998 else ("lottery.csv" if yr <= 2002 else ("lottery.html" if yr == 2003 else ("lottery.pdf" if yr in (2004, 2006) else "lottery.txt"))))
        fn = f"us_census_{yy}{ext}"
        meta_catalog[fn] = (
            f"US Census Bureau State-Administered Lottery Funds FY{yr}",
            f"https://www2.census.gov/govs/state/{yy}{ext}",
            "US Government Public Domain",
            "open_public_domain",
        )
    for yr in range(2013, 2027):
        span = f"{str(yr-1)[2:]}{str(yr)[2:]}"
        fn = f"hk_hkjc_ar_{span}.pdf"
        url = (
            "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-reports/2526/annual-report-2526.pdf"
            if yr == 2026
            else f"https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-{span}.pdf"
        )
        meta_catalog[fn] = (
            f"Hong Kong Jockey Club Audited Annual Report FY{yr-1}/{str(yr)[2:]} (Mark Six Wagered)",
            url,
            "Corporate Annual Report / Public Facts",
            "public_facts_only",
        )
    pl_urls = {
        2017: "https://api.dane.gov.pl/media/resources/20200120/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2017_r..pdf",
        2018: "https://api.dane.gov.pl/media/resources/20191029/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2018_r_.pdf",
        2019: "https://api.dane.gov.pl/media/resources/20201001/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2019_r..pdf",
        2020: "https://api.dane.gov.pl/media/resources/20211007/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2020_roku.pdf",
        2021: "https://api.dane.gov.pl/media/resources/20221013/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2021_roku.pdf",
        2022: "https://api.dane.gov.pl/media/resources/20231020/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2022_roku.pdf",
        2023: "https://api.dane.gov.pl/media/resources/20241015/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2023_roku.pdf",
        2024: "https://api.dane.gov.pl/media/resources/20251015/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_2024_roku.pdf",
        2025: "https://api.dane.gov.pl/media/resources/20260930/Informacja_o_realizacji_ustawy_o_grach_hazardowych_w_roku_2025.pdf",
    }
    for yr, url in pl_urls.items():
        meta_catalog[f"pl_mf_hazard_{yr}.pdf"] = (
            f"Poland Ministry of Finance Gambling Act Annual Report {yr}",
            url,
            "CC0-1.0 (dane.gov.pl Polish Open Government Data)",
            "open_public_domain",
        )

    macro_fns = [
        "wb_gdp_growth_NY_GDP_MKTP_KD_ZG.json", "wb_unemployment_SL_UEM_TOTL_ZS.json",
        "wb_cpi_inflation_FP_CPI_TOTL_ZG.json", "wb_gdp_nominal_NY_GDP_MKTP_CD.json",
        "wb_population_SP_POP_TOTL.json", "wb_fx_official_PA_NUS_FCRF.json",
        "bls_CUUR0000SA0_CPIAUCNS_1970_2025.json", "bis_fx_twd_annual.csv",
        "imf_weo_NGDP_RPCH.json", "imf_weo_LUR.json", "imf_weo_PCPIPCH.json",
        "imf_weo_NGDPD.json", "imf_weo_LP.json",
    ]
    used_fns = sorted(set(macro_fns) | set(file_counts.keys()))
    manifest_rows: list[dict[str, Any]] = []
    for fn in used_fns:
        p = RAW_DIR / fn
        assert p.exists(), f"Missing raw file for manifest: {p}"
        assert fn in meta_catalog, f"Missing metadata catalog entry for {fn}"
        title, url, lic, tier = meta_catalog[fn]
        rc = total_panel_rows if fn in macro_fns else file_counts.get(fn, 0)
        sid = f"w4_4_{re.sub(r'[^a-z0-9]+', '_', p.stem.lower()).strip('_')}"
        manifest_rows.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url=url,
                local_path=p,
                license_or_terms=lic,
                zenodo_tier=tier,
                record_count=rc,
                notes="Verified SHA-256 checksum; used in macro_shock_longitudinal_panel / operator_financials.",
            )
        )
    return manifest_rows


def main() -> None:
    print("[1/5] Loading macro baselines (WB + IMF WEO + BLS CPI-U + BIS TWD FX)...")
    macro = load_macro_baselines()
    print(f"      BLS CPI-U years: {min(macro['bls_cpi'])}-{max(macro['bls_cpi'])} (CPI_2025={macro['bls_cpi'][2025]:.3f})")

    print("[2/5] Extracting legacy binary raw files (.mdb / .xls) via uv...")
    legacy = run_legacy_binary_extractor()
    print(f"      US MDB={len(legacy['us_census_mdb'])} yrs, US XLS={len(legacy['us_census_xls'])} yrs, LV IAUI={len(legacy['lv_iaui_izlozes'])} yrs")

    print("[3/5] Loading canonical curated reference tables (read-only)...")
    curated_fin = pd.read_csv(DATA_CURATED / "operator_financials.csv")
    countries_df = pd.read_csv(DATA_CURATED / "countries.csv")
    operators_df = pd.read_csv(DATA_CURATED / "operators.csv")

    print("[4/5] Assembling macro_shock_longitudinal_panel & new operator_financials...")
    panel_rows, op_fin_rows, file_counts = build_panel_and_operator_rows(
        macro, legacy, curated_fin, countries_df, operators_df
    )
    manifest_rows = build_sources_manifest(file_counts, len(panel_rows))

    print("[5/5] Writing staged CSVs via pipeline/schema.py...")
    p_panel = write_staged_table(AGENT_SLUG, "macro_shock_longitudinal_panel", panel_rows)
    p_opfin = write_staged_table(AGENT_SLUG, "operator_financials", op_fin_rows)
    p_manif = write_staged_table(AGENT_SLUG, "sources_manifest", manifest_rows)

    print(f"  -> {p_panel} ({len(panel_rows)} rows across {len({r['iso2'] for r in panel_rows})} economies)")
    print(f"  -> {p_opfin} ({len(op_fin_rows)} new historical operator-year rows)")
    print(f"  -> {p_manif} ({len(manifest_rows)} SHA-256 verified raw files)")


if __name__ == "__main__":
    main()
