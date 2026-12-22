"""Collect World Bank PPP, Gini, and demographic indicators for Lottery Atlas Wave 2.

Downloads raw JSON responses directly from the official World Bank REST API v2,
stores them under data/raw/agent_w2_global_financials_ppp/, and builds
data/staged/agent_w2_global_financials_ppp/macro_indicators_ppp.csv.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import (  # noqa: E402
    DATA_CURATED,
    DATA_RAW,
    build_source_entry,
    write_staged_table,
)

AGENT_SLUG = "agent_w2_global_financials_ppp"
RAW_DIR = DATA_RAW / AGENT_SLUG

WB_INDICATORS = [
    ("wb_gdp_ppp", "NY.GDP.MKTP.PP.CD", "2015:2025", "GDP, PPP (current international $)"),
    ("wb_gdp_pcap_ppp", "NY.GDP.PCAP.PP.CD", "2015:2025", "GDP per capita, PPP (current international $)"),
    ("wb_ppp_factor", "PA.NUS.PPP", "2015:2025", "PPP conversion factor, GDP (LCU per international $)"),
    ("wb_gini", "SI.POV.GINI", "2000:2025", "Gini index (World Bank estimate)"),
    ("wb_pop_1564", "SP.POP.1564.TO.ZS", "2015:2025", "Population ages 15-64 (% of total population)"),
    ("wb_pop_65up", "SP.POP.65UP.TO.ZS", "2015:2025", "Population ages 65 and above (% of total population)"),
    ("wb_urban_pct", "SP.URB.TOTL.IN.ZS", "2015:2025", "Urban population (% of total population)"),
]


def fetch_wb_indicator(slug: str, code: str, date_range: str) -> tuple[str, Path, list[dict[str, Any]]]:
    url = f"https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&per_page=20000&date={date_range}"
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    payload = resp.json()
    meta = payload[0]
    records = payload[1] or []
    pages = int(meta.get("pages", 1))
    for page in range(2, pages + 1):
        r2 = requests.get(f"{url}&page={page}", timeout=60)
        r2.raise_for_status()
        p2 = r2.json()
        if len(p2) > 1 and p2[1]:
            records.extend(p2[1])
    out_path = RAW_DIR / f"{slug}_{code.replace('.', '_')}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({"meta": meta, "records": records}, ensure_ascii=False), encoding="utf-8")
    return url, out_path, records


def fetch_wb_countries() -> tuple[str, Path, list[dict[str, Any]]]:
    url = "https://api.worldbank.org/v2/country?format=json&per_page=500"
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    payload = resp.json()
    records = payload[1] or []
    out_path = RAW_DIR / "wb_countries_metadata.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return url, out_path, records


def latest_by_iso3(records: list[dict[str, Any]]) -> dict[str, tuple[float, int]]:
    out: dict[str, tuple[float, int]] = {}
    for rec in records:
        iso3 = str(rec.get("countryiso3code") or "").strip().upper()
        val = rec.get("value")
        yr_str = str(rec.get("date") or "").strip()
        if not iso3 or len(iso3) != 3 or val is None or not yr_str.isdigit():
            continue
        yr = int(yr_str)
        fval = float(val)
        if iso3 not in out or yr > out[iso3][1]:
            out[iso3] = (fval, yr)
    return out


def series_by_iso3(records: list[dict[str, Any]]) -> dict[str, dict[int, float]]:
    out: dict[str, dict[int, float]] = {}
    for rec in records:
        iso3 = str(rec.get("countryiso3code") or "").strip().upper()
        val = rec.get("value")
        yr_str = str(rec.get("date") or "").strip()
        if not iso3 or len(iso3) != 3 or val is None or not yr_str.isdigit():
            continue
        out.setdefault(iso3, {})[int(yr_str)] = float(val)
    return out


def main() -> list[dict[str, Any]]:
    manifest_entries: list[dict[str, Any]] = []

    c_url, c_path, wb_countries = fetch_wb_countries()
    iso3_to_iso2_wb: dict[str, str] = {}
    sovereign_iso3s: set[str] = set()
    for c in wb_countries:
        iso3 = str(c.get("id") or "").strip().upper()
        iso2 = str(c.get("iso2Code") or "").strip().upper()
        reg = (c.get("region") or {}).get("value", "")
        if reg == "Aggregates":
            continue
        if len(iso3) == 3 and len(iso2) == 2:
            iso3_to_iso2_wb[iso3] = iso2
            sovereign_iso3s.add(iso3)

    manifest_entries.append(
        build_source_entry(
            source_id=f"{AGENT_SLUG}_wb_countries",
            agent_slug=AGENT_SLUG,
            title="World Bank Country Metadata (ISO2/ISO3 mapping)",
            url=c_url,
            local_path=c_path,
            license_or_terms="CC BY 4.0 (World Bank Open Data)",
            zenodo_tier="open_cc",
            record_count=len(sovereign_iso3s),
            notes="Official World Bank REST API v2 country directory excluding regional aggregates.",
        )
    )

    # Also align with curated countries.csv ISO3/ISO2 universe
    curated_countries = pd.read_csv(DATA_CURATED / "countries.csv", dtype=str, keep_default_na=False)
    iso3_to_iso2_cur: dict[str, str] = {}
    for _, r in curated_countries.iterrows():
        i3 = str(r["iso3"]).strip().upper()
        i2 = str(r["iso2"]).strip().upper()
        if len(i3) == 3 and len(i2) == 2 and i2 != "INTL":
            iso3_to_iso2_cur[i3] = i2

    raw_data: dict[str, list[dict[str, Any]]] = {}
    for slug, code, drange, title in WB_INDICATORS:
        url, path, recs = fetch_wb_indicator(slug, code, drange)
        raw_data[code] = recs
        non_null_countries = len(latest_by_iso3(recs))
        manifest_entries.append(
            build_source_entry(
                source_id=f"{AGENT_SLUG}_{slug}",
                agent_slug=AGENT_SLUG,
                title=f"World Bank Indicator {code}: {title}",
                url=url,
                local_path=path,
                license_or_terms="CC BY 4.0 (World Bank Open Data)",
                zenodo_tier="open_cc",
                record_count=non_null_countries,
                notes=f"Downloaded directly from World Bank API v2 ({drange}).",
            )
        )

    gdp_ppp = latest_by_iso3(raw_data["NY.GDP.MKTP.PP.CD"])
    gdp_pcap_ppp = latest_by_iso3(raw_data["NY.GDP.PCAP.PP.CD"])
    ppp_fx = latest_by_iso3(raw_data["PA.NUS.PPP"])
    gini = latest_by_iso3(raw_data["SI.POV.GINI"])
    pop_1564 = series_by_iso3(raw_data["SP.POP.1564.TO.ZS"])
    pop_65up = series_by_iso3(raw_data["SP.POP.65UP.TO.ZS"])
    urban = latest_by_iso3(raw_data["SP.URB.TOTL.IN.ZS"])

    all_iso3 = sorted(sovereign_iso3s | set(iso3_to_iso2_cur.keys()))
    rows: list[dict[str, Any]] = []
    source_url = "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.PP.CD;NY.GDP.PCAP.PP.CD;PA.NUS.PPP;SI.POV.GINI;SP.POP.1564.TO.ZS;SP.POP.65UP.TO.ZS;SP.URB.TOTL.IN.ZS"

    for iso3 in all_iso3:
        iso2 = iso3_to_iso2_cur.get(iso3) or iso3_to_iso2_wb.get(iso3)
        if not iso2 or len(iso2) != 2:
            continue

        gp = gdp_ppp.get(iso3)
        gpc = gdp_pcap_ppp.get(iso3)
        pfx = ppp_fx.get(iso3)
        gi = gini.get(iso3)
        urb = urban.get(iso3)

        # Compute adult_pop_15plus_pct from matching year in 15-64 + 65+
        adult_pct = None
        adult_yr = None
        s1 = pop_1564.get(iso3, {})
        s2 = pop_65up.get(iso3, {})
        common_yrs = sorted(set(s1.keys()) & set(s2.keys()), reverse=True)
        if common_yrs:
            adult_yr = common_yrs[0]
            adult_pct = round(s1[adult_yr] + s2[adult_yr], 4)

        if all(x is None for x in (gp, gpc, pfx, gi, adult_pct, urb)):
            continue

        # Reference macro_ppp_year = year of gdp_ppp or gdp_pcap_ppp or ppp_fx or urban or adult
        ref_yr = (
            (gp[1] if gp else None)
            or (gpc[1] if gpc else None)
            or (pfx[1] if pfx else None)
            or (urb[1] if urb else None)
            or adult_yr
        )

        rows.append(
            {
                "iso2": iso2,
                "iso3": iso3,
                "gdp_ppp_usd": round(gp[0], 2) if gp else None,
                "gdp_per_capita_ppp_usd": round(gpc[0], 2) if gpc else None,
                "ppp_conversion_factor": round(pfx[0], 6) if pfx else None,
                "gini_index": round(gi[0], 2) if gi else None,
                "gini_year": gi[1] if gi else None,
                "adult_pop_15plus_pct": adult_pct,
                "urban_pop_pct": round(urb[0], 4) if urb else None,
                "macro_ppp_year": ref_yr,
                "source_url": source_url,
            }
        )

    out_csv = write_staged_table(AGENT_SLUG, "macro_indicators_ppp", rows)
    df = pd.DataFrame(rows)
    print(f"Wrote {len(df)} countries to {out_csv}")
    print(f"  GDP PPP non-null: {df['gdp_ppp_usd'].notna().sum()}")
    print(f"  GDP per capita PPP non-null: {df['gdp_per_capita_ppp_usd'].notna().sum()}")
    print(f"  PPP conversion factor non-null: {df['ppp_conversion_factor'].notna().sum()}")
    print(f"  Gini index non-null: {df['gini_index'].notna().sum()}")
    print(f"  Adult pop 15+ % non-null: {df['adult_pop_15plus_pct'].notna().sum()}")
    print(f"  Urban pop % non-null: {df['urban_pop_pct'].notna().sum()}")

    # Save WB manifest fragment for unified manifest assembly
    mf_path = RAW_DIR / "_wb_manifest.json"
    mf_path.write_text(json.dumps(manifest_entries, indent=2), encoding="utf-8")
    return manifest_entries


if __name__ == "__main__":
    main()
