"""Fetch live macroeconomic baselines (World Bank API v2, FRED CPIAUCNS & FX, IMF DataMapper for Taiwan)
into data/raw/agent_w4_macro_longitudinal_recession_panel/.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "agent_w4_macro_longitudinal_recession_panel"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "LotteryAtlas/1.0 (Academic Open-Data Research; Zenodo)"}

# Comprehensive ISO3 list covering all target economies + major global lottery markets
TARGET_ISO3 = [
    "USA", "GBR", "JPN", "CHN", "FRA", "DEU", "ESP", "ITA", "KOR", "BRA",
    "CAN", "AUS", "NZL", "FIN", "NOR", "SWE", "DNK", "CHE", "NLD", "BEL",
    "IRL", "PRT", "AUT", "POL", "GRC", "CZE", "HUN", "HKG", "SGP", "THA",
    "ZAF", "COL", "ISR", "TUR", "RUS", "CHL", "MEX", "PHL", "MYS", "VNM",
    "IND", "ARG", "PER", "URY", "CRI", "PAN", "DOM", "ROU", "BGR", "HRV",
    "SVK", "SVN", "EST", "LVA", "LTU", "LUX", "MLT", "CYP", "ISL", "MAR",
    "GHA", "CIV", "MUS", "JAM", "EMU",
]

WB_INDICATORS = {
    "wb_gdp_growth_NY_GDP_MKTP_KD_ZG": "NY.GDP.MKTP.KD.ZG",
    "wb_unemployment_SL_UEM_TOTL_ZS": "SL.UEM.TOTL.ZS",
    "wb_cpi_inflation_FP_CPI_TOTL_ZG": "FP.CPI.TOTL.ZG",
    "wb_gdp_nominal_NY_GDP_MKTP_CD": "NY.GDP.MKTP.CD",
    "wb_population_SP_POP_TOTL": "SP.POP.TOTL",
    "wb_fx_official_PA_NUS_FCRF": "PA.NUS.FCRF",
}


def get_with_retry(url: str, timeout: int = 45, retries: int = 4) -> requests.Response:
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, headers=HEADERS, timeout=timeout)
            r.raise_for_status()
            return r
        except Exception as exc:
            last_err = exc
            print(f"  [retry {attempt}/{retries}] {url[:90]} -> {exc}", file=sys.stderr)
            time.sleep(2 * attempt)
    raise RuntimeError(f"Failed {url}: {last_err}")


def fetch_wb_indicator(slug: str, code: str) -> Path:
    out_path = RAW_DIR / f"{slug}.json"
    all_rows = []
    # Query in chunks of 25 countries so each API response is tiny & fast
    for i in range(0, len(TARGET_ISO3), 25):
        chunk = ";".join(TARGET_ISO3[i : i + 25])
        page = 1
        while True:
            url = (
                f"https://api.worldbank.org/v2/country/{chunk}/indicator/{code}"
                f"?date=1970:2025&format=json&per_page=2000&page={page}"
            )
            r = get_with_retry(url, timeout=45)
            data = r.json()
            if not isinstance(data, list) or len(data) < 2:
                raise RuntimeError(f"Unexpected WB response for {code}: {str(data)[:200]}")
            meta = data[0]
            rows = data[1] or []
            all_rows.extend(rows)
            pages = int(meta.get("pages", 1))
            if page >= pages:
                break
            page += 1
        time.sleep(0.15)
    payload = {
        "indicator": code,
        "countries": TARGET_ISO3,
        "date_range": "1970:2025",
        "record_count": len(all_rows),
        "data": all_rows,
    }
    out_path.write_text(json.dumps(payload), encoding="utf-8")
    non_null = sum(1 for row in all_rows if row.get("value") is not None)
    print(f"[WB] {code}: {len(all_rows)} rows ({non_null} non-null) -> {out_path.name}")
    return out_path


def fetch_url(url: str, filename: str) -> Path:
    out_path = RAW_DIR / filename
    r = get_with_retry(url, timeout=45)
    out_path.write_bytes(r.content)
    print(f"[DL] {filename}: {len(r.content):,} bytes from {url}")
    return out_path


def main() -> None:
    for slug, code in WB_INDICATORS.items():
        fetch_wb_indicator(slug, code)

    # FRED US CPI-U All Urban Consumers (CPIAUCNS) for real 2025 USD deflation
    fetch_url(
        "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS",
        "fred_CPIAUCNS_us_cpi_u.csv",
    )
    # FRED FX series (to cover Eurozone EUR/USD 1999-2025, Taiwan TWD/USD 1983-2025, etc.)
    for series_id, fname in [
        ("DEXUSEU", "fred_DEXUSEU_usd_per_eur.csv"),
        ("DEXTAUS", "fred_DEXTAUS_twd_per_usd.csv"),
        ("DEXUSUK", "fred_DEXUSUK_usd_per_gbp.csv"),
        ("DEXCHUS", "fred_DEXCHUS_cny_per_usd.csv"),
        ("DEXJPUS", "fred_DEXJPUS_jpy_per_usd.csv"),
        ("DEXUSAL", "fred_DEXUSAL_usd_per_aud.csv"),
        ("DEXUSNZ", "fred_DEXUSNZ_usd_per_nzd.csv"),
        ("DEXCAUS", "fred_DEXCAUS_cad_per_usd.csv"),
        ("DEXKOUS", "fred_DEXKOUS_krw_per_usd.csv"),
        ("DEXSZUS", "fred_DEXSZUS_chf_per_usd.csv"),
        ("DEXNOUS", "fred_DEXNOUS_nok_per_usd.csv"),
        ("DEXSDUS", "fred_DEXSDUS_sek_per_usd.csv"),
        ("DEXDNUS", "fred_DEXDNUS_dkk_per_usd.csv"),
        ("DEXBZUS", "fred_DEXBZUS_brl_per_usd.csv"),
        ("DEXHKUS", "fred_DEXHKUS_hkd_per_usd.csv"),
        ("DEXSIUS", "fred_DEXSIUS_sgd_per_usd.csv"),
        ("DEXSFUS", "fred_DEXSFUS_zar_per_usd.csv"),
        ("DEXTHUS", "fred_DEXTHUS_thb_per_usd.csv"),
        ("DEXMXUS", "fred_DEXMXUS_mxn_per_usd.csv"),
        ("DEXMAUS", "fred_DEXMAUS_myr_per_usd.csv"),
    ]:
        try:
            fetch_url(
                f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}",
                fname,
            )
        except Exception as exc:
            print(f"[WARN] FRED {series_id} failed: {exc}", file=sys.stderr)

    # IMF DataMapper for Taiwan (TWN) + 2025 WEO estimates for all target countries
    for ind in ["NGDP_RPCH", "LUR", "PCPIPCH", "NGDPD", "LP"]:
        imf_url = f"https://www.imf.org/external/datamapper/api/v1/{ind}"
        try:
            fetch_url(imf_url, f"imf_weo_{ind}.json")
        except Exception as exc:
            print(f"[WARN] IMF {ind} failed: {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
