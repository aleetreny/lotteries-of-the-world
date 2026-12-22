"""Fetch official World Bank v2 tax, GDP, government revenue, and FX baselines into agent_w4_complete_fiscal_profit_prize_tiers raw folder."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
AGENT_SLUG = "agent_w4_complete_fiscal_profit_prize_tiers"
RAW_DIR = REPO_ROOT / "data" / "raw" / AGENT_SLUG
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "LotteryAtlasResearch/1.0 (academic open dataset; mailto:research@lottery-atlas.org)"}


def fetch_wb_indicator(indicator: str, filename: str) -> Path:
    all_rows = []
    page = 1
    meta = None
    while True:
        url = (
            f"https://api.worldbank.org/v2/country/all/indicator/{indicator}"
            f"?date=2015:2026&format=json&per_page=10000&page={page}"
        )
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        if not isinstance(payload, list) or len(payload) < 2:
            raise RuntimeError(f"Unexpected WB response for {indicator}: {payload}")
        meta = payload[0]
        rows = payload[1] or []
        all_rows.extend(rows)
        pages = int(meta.get("pages", 1))
        if page >= pages:
            break
        page += 1
    dest = RAW_DIR / filename
    dest.write_text(json.dumps([meta, all_rows], ensure_ascii=False), encoding="utf-8")
    print(f"Saved WB {indicator} -> {dest.name}: {len(all_rows):,} rows ({meta.get('pages')} page(s))")
    return dest


def main() -> None:
    wb_indicators = [
        ("GC.TAX.TOTL.GD.ZS", "wb_tax_rev_pct_gdp_GC_TAX_TOTL_GD_ZS.json"),
        ("GC.REV.XGRT.GD.ZS", "wb_gov_rev_excl_grants_pct_gdp_GC_REV_XGRT_GD_ZS.json"),
        ("NY.GDP.MKTP.CD", "wb_gdp_current_usd_NY_GDP_MKTP_CD.json"),
        ("PA.NUS.FCRF", "wb_fx_official_PA_NUS_FCRF.json"),
    ]
    for ind, fname in wb_indicators:
        fetch_wb_indicator(ind, fname)


if __name__ == "__main__":
    main()
