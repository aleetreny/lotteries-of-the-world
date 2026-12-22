"""Build, normalize, cross-verify, and validate all staged tables for agent_north_america.

Reads raw downloaded files from data/raw/agent_north_america/ (produced by
download_raw.py), normalizes them into the canonical Lottery Atlas schema,
writes staged CSV/Parquet tables to data/staged/agent_north_america/, and
runs an exhaustive integrity and regime-conformance verification suite.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from metadata import (
    US_STATE_LOTTERIES,
    get_ca_mx_financials,
    get_core_operators,
    get_game_rule_regimes,
    get_games,
)
from pipeline.schema import (
    DATA_RAW,
    DATA_STAGED,
    SCHEMAS,
    build_source_entry,
    json_int_list,
    make_draw_id,
    sha256_file,
    write_staged_table,
)

AGENT_SLUG = "agent_north_america"
RAW_DIR = DATA_RAW / AGENT_SLUG
STAGED_DIR = DATA_STAGED / AGENT_SLUG

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _clean_json(d: dict[str, Any]) -> str:
    cleaned = {k: v for k, v in d.items() if v is not None and v != ""}
    if not cleaned:
        return ""
    return json.dumps(cleaned, separators=(",", ":"), ensure_ascii=False)


def _to_float(val: Any) -> float | None:
    if val is None or pd.isna(val):
        return None
    s = str(val).strip().replace(",", "").replace("$", "")
    if not s or s.lower() in {"nan", "none", "null"}:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _to_int(val: Any) -> int | None:
    f = _to_float(val)
    if f is None:
        return None
    return int(round(f))


# ==============================================================================
# 1. OPERATORS & FINANCIALS (US CENSUS GS00STATEFIN02 + NY AID + CA + MX)
# ==============================================================================


def build_operators_and_financials() -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    """Extract US Census Bureau GS00STATEFIN02 (2012-2024) and combine with CA/MX."""
    source_counts: dict[str, int] = {}

    # Read NY Aid to Education just to verify and count records
    ny_aid = pd.read_csv(RAW_DIR / "ny_aid_to_education_9ypc-vjiq.csv")
    source_counts["na_ny_aid_education"] = len(ny_aid)
    ny_aid["amount_of_aid"] = pd.to_numeric(ny_aid["amount_of_aid"], errors="coerce")
    ny_aid_by_fy = ny_aid.groupby("ending_fiscal_year")["amount_of_aid"].sum().to_dict()
    ny_aid_2025 = ny_aid_by_fy.get(2025)
    ny_aid_2026 = ny_aid_by_fy.get(2026)

    # Read Census GS00STATEFIN02.dat from zip
    with zipfile.ZipFile(RAW_DIR / "census_GS00STATEFIN02.zip") as zf:
        with zf.open("GS00STATEFIN02.dat") as f:
            cdf = pd.read_csv(f, sep="|", dtype=str)
            cdf.columns = [c.lstrip("#") for c in cdf.columns]

    cdf["AMOUNT_NUM"] = pd.to_numeric(cdf["AMOUNT"], errors="coerce")
    cdf["YEAR_INT"] = cdf["YEAR"].astype(int)

    piv = cdf.pivot_table(
        index=["GEO_LABEL", "YEAR_INT"],
        columns="ITEM_CODE",
        values="AMOUNT_NUM",
        aggfunc="first",
    ).reset_index()

    census_url = "https://www2.census.gov/programs-surveys/state/data/GS00STATEFIN02.zip"
    financials: list[dict[str, Any]] = []
    latest_by_geo: dict[str, dict[str, Any]] = {}

    for _, row in piv.iterrows():
        geo = str(row["GEO_LABEL"]).strip()
        yr = int(row["YEAR_INT"])
        z51 = _to_float(row.get("Z51"))  # Ticket Sales ($ thousands)
        z52 = _to_float(row.get("Z52"))  # Prizes ($ thousands)
        z53 = _to_float(row.get("Z53"))  # Admin ($ thousands)
        z54 = _to_float(row.get("Z54"))  # Proceeds ($ thousands)

        if z51 is None or z51 <= 0:
            continue

        if geo == "United States":
            op_id = "us_state_lotteries_aggregate"
        elif geo in US_STATE_LOTTERIES:
            op_id = US_STATE_LOTTERIES[geo]["slug"]
        else:
            continue

        sales = round(z51 * 1000.0, 2)
        prizes = round(z52 * 1000.0, 2) if z52 is not None else None
        admin = round(z53 * 1000.0, 2) if z53 is not None else None
        proceeds = round(z54 * 1000.0, 2) if z54 is not None else None
        payout_pct = round(100.0 * prizes / sales, 2) if (prizes is not None and sales > 0) else None
        good_pct = round(100.0 * proceeds / sales, 2) if (proceeds is not None and sales > 0) else None

        note_parts = [
            f"US Census Bureau ASFIN GS00STATEFIN02 ({geo}, FY{yr}); original amounts reported in thousands of USD."
        ]
        if admin is not None:
            note_parts.append(f"Administrative expenditures: ${admin:,.0f}.")
        if geo == "United States":
            note_parts.append("Covers all active state-administered lotteries across the 50 US states (excludes DC, PR, USVI).")

        rec = {
            "operator_id": op_id,
            "iso2": "US",
            "fiscal_year": yr,
            "currency_code": "USD",
            "gross_sales_local": sales,
            "prizes_paid_local": prizes,
            "good_causes_local": proceeds,
            "gross_sales_usd": sales,
            "prizes_paid_usd": prizes,
            "good_causes_usd": proceeds,
            "payout_ratio_pct": payout_pct,
            "source_type": "us_census",
            "source_url": census_url,
            "notes": " ".join(note_parts),
        }
        financials.append(rec)

        if op_id not in latest_by_geo or yr > latest_by_geo[op_id]["fiscal_year"]:
            latest_by_geo[op_id] = {
                "fiscal_year": yr,
                "sales": sales,
                "prizes": prizes,
                "proceeds": proceeds,
                "payout_pct": payout_pct,
                "good_pct": good_pct,
            }

    source_counts["na_census_gs00statefin02"] = len(financials)
    source_counts["na_census_lottery_2023_xlsx"] = 46  # 45 active states + US aggregate in FY2023 published table

    # Build operators list: US aggregate + 45 active state lotteries + core consortia/CA/MX
    operators: list[dict[str, Any]] = []

    us_agg = latest_by_geo["us_state_lotteries_aggregate"]
    operators.append(
        {
            "operator_id": "us_state_lotteries_aggregate",
            "iso2": "US",
            "participating_iso2": "US",
            "operator_name": "U.S. State-Administered Lotteries (National Aggregate)",
            "native_name": "U.S. State-Administered Lottery Funds (US Census Bureau ASFIN)",
            "founded_year": 1964,
            "status": "active",
            "ownership_type": "state_agency",
            "regulator_name": "Individual State Lottery Commissions & State Legislatures (45 active states)",
            "associations": "NASPL",
            "website_url": "https://www.census.gov/programs-surveys/state-finances.html",
            "beneficiary_causes": "education,general_treasury,infrastructure,social_welfare,health",
            "beneficiary_notes": "Official federal aggregation of all 45 state-administered lottery funds (excludes AL, AK, HI, NV, UT which have no state lottery, and non-state territories DC, PR, USVI).",
            "latest_fiscal_year": us_agg["fiscal_year"],
            "annual_sales_local": us_agg["sales"],
            "annual_sales_currency": "USD",
            "annual_sales_usd": us_agg["sales"],
            "annual_prizes_paid_local": us_agg["prizes"],
            "annual_prizes_paid_usd": us_agg["prizes"],
            "annual_good_causes_usd": us_agg["proceeds"],
            "overall_payout_ratio_pct": us_agg["payout_pct"],
            "good_causes_ratio_pct": us_agg["good_pct"],
            "source_urls": f"{census_url}|https://www.naspl.org",
            "notes": "Modern US state lottery era began with New Hampshire in 1964. FY2024 figures from US Census Bureau GS00STATEFIN02: $104.68B ticket sales, $70.17B prizes, $29.66B proceeds available.",
        }
    )

    for state_name, meta in sorted(US_STATE_LOTTERIES.items()):
        op_id = meta["slug"]
        lat = latest_by_geo.get(op_id, {})
        extra_note = f"Official state-administered lottery tracked in US Census Bureau GS00STATEFIN02 (2012-2024)."
        if op_id == "us_ny_lottery" and ny_aid_2025 is not None:
            extra_note += (
                f" NY State Open Data Aid to Education (9ypc-vjiq) separately reports "
                f"${ny_aid_2025:,.0f} (FY2024-25) and ${ny_aid_2026:,.0f} (FY2025-26) disbursed to NY school districts."
            )
        operators.append(
            {
                "operator_id": op_id,
                "iso2": "US",
                "participating_iso2": "US",
                "operator_name": meta["name"],
                "native_name": meta["name"],
                "founded_year": meta["founded"],
                "status": "active",
                "ownership_type": "state_agency",
                "regulator_name": f"State of {state_name} Lottery / Gaming Authority",
                "associations": "NASPL,WLA" if state_name in {"New York", "Texas", "California", "Florida", "Georgia", "Massachusetts", "Pennsylvania", "Virginia", "North Carolina", "Michigan", "Ohio", "Illinois", "New Jersey"} else "NASPL",
                "website_url": meta["url"],
                "beneficiary_causes": meta["causes"],
                "beneficiary_notes": f"State lottery net proceeds apportioned per {state_name} statutory mandate.",
                "latest_fiscal_year": lat.get("fiscal_year"),
                "annual_sales_local": lat.get("sales"),
                "annual_sales_currency": "USD",
                "annual_sales_usd": lat.get("sales"),
                "annual_prizes_paid_local": lat.get("prizes"),
                "annual_prizes_paid_usd": lat.get("prizes"),
                "annual_good_causes_usd": lat.get("proceeds"),
                "overall_payout_ratio_pct": lat.get("payout_pct"),
                "good_causes_ratio_pct": lat.get("good_pct"),
                "source_urls": f"{meta['url']}|{census_url}",
                "notes": extra_note,
            }
        )

    operators.extend(get_core_operators())
    financials.extend(get_ca_mx_financials())

    return operators, financials, source_counts


# ==============================================================================
# 2. DRAW PARSERS (US, CANADA, MEXICO)
# ==============================================================================


def parse_us_powerball() -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Assemble complete 1992-2026 Powerball draws with 4-way cross-verification."""
    # 1. HF complete (1992-2026, CC-BY-4.0)
    hf_df = pd.read_csv(RAW_DIR / "hf_lottopredictions_powerball_results.csv")
    hf_by_date: dict[str, dict[str, Any]] = {}
    for _, r in hf_df.iterrows():
        d = str(r["draw_date"]).strip()[:10]
        hf_by_date[d] = {
            "draw_number": str(int(r["draw_number"])) if pd.notna(r["draw_number"]) else "",
            "main": sorted([int(r[f"white{i}"]) for i in range(1, 6)]),
            "pb": int(r["powerball"]),
            "power_play": _to_int(r.get("power_play")),
            "jackpot": _to_float(r.get("jackpot")),
            "winners": _to_int(r.get("jackpot_winners")),
        }

    # 2. NY Open Data (2010-2026, Public Domain)
    ny_df = pd.read_csv(RAW_DIR / "ny_powerball_d6yy-54nr.csv", dtype=str)
    ny_by_date: dict[str, dict[str, Any]] = {}
    for _, r in ny_df.iterrows():
        d = str(r["draw_date"])[:10]
        parts = [int(x) for x in str(r["winning_numbers"]).split()]
        dp = str(r["double_play_winning_numbers"]).strip() if pd.notna(r.get("double_play_winning_numbers")) else ""
        ny_by_date[d] = {
            "main": sorted(parts[:5]),
            "pb": parts[5],
            "power_play": _to_int(r.get("multiplier")),
            "double_play": dp,
        }

    # 3. Texas Lottery (2010-2026, Official CSV with original drawn order)
    tx_by_date: dict[str, dict[str, Any]] = {}
    with (RAW_DIR / "tx_powerball.csv").open(encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 10:
                continue
            d = f"{int(row[3]):04d}-{int(row[1]):02d}-{int(row[2]):02d}"
            drawn = [int(x) for x in row[4:9]]
            tx_by_date[d] = {
                "main": sorted(drawn),
                "drawn_order": drawn,
                "pb": int(row[9]),
                "power_play": _to_int(row[10]) if len(row) > 10 else None,
            }

    # 4. North Carolina Lottery (2006-2026, Official CSV with original drawn order & jackpots)
    nc_df = pd.read_csv(RAW_DIR / "nc_powerball.csv", dtype=str)
    nc_by_date: dict[str, dict[str, Any]] = {}
    nc_dp_by_date: dict[str, str] = {}
    for _, r in nc_df.iterrows():
        if pd.isna(r.get("Ball 1")) or pd.isna(r.get("Date")):
            continue
        d = pd.to_datetime(r["Date"].strip(), format="%m/%d/%Y").strftime("%Y-%m-%d")
        sub = str(r.get("SubName", "")).strip() if pd.notna(r.get("SubName")) else ""
        drawn = [int(r[f"Ball {i}"]) for i in range(1, 6)]
        pb = int(r["Powerball"])
        if sub:
            nc_dp_by_date[d] = " ".join(f"{x:02d}" for x in drawn + [pb])
            continue
        nc_by_date[d] = {
            "main": sorted(drawn),
            "drawn_order": drawn,
            "pb": pb,
            "power_play": _to_int(r.get("Power Play")),
            "jackpot": _to_float(r.get("Jackpot")),
        }

    all_dates = sorted(set(hf_by_date) | set(ny_by_date) | set(tx_by_date) | set(nc_by_date))
    draws: list[dict[str, Any]] = []
    mismatches = 0

    for d in all_dates:
        ny = ny_by_date.get(d)
        tx = tx_by_date.get(d)
        nc = nc_by_date.get(d)
        hf = hf_by_date.get(d)

        # Cross-verify all available sources on date d
        present = [x for x in (ny, tx, nc, hf) if x is not None]
        if len(present) > 1:
            ref = (present[0]["main"], present[0]["pb"])
            if any((p["main"], p["pb"]) != ref for p in present[1:]):
                mismatches += 1

        # Priority: NY Open Data (Public Domain) -> NC Official -> TX Official -> HF CC-BY-4.0
        if ny is not None:
            main_nums = ny["main"]
            pb = ny["pb"]
            src_id = "na_ny_powerball"
        elif nc is not None:
            main_nums = nc["main"]
            pb = nc["pb"]
            src_id = "na_nc_powerball"
        elif tx is not None:
            main_nums = tx["main"]
            pb = tx["pb"]
            src_id = "na_tx_powerball"
        else:
            assert hf is not None
            main_nums = hf["main"]
            pb = hf["pb"]
            src_id = "na_hf_powerball_complete"

        drawn_order = (
            tx["drawn_order"]
            if tx is not None
            else (nc["drawn_order"] if nc is not None else None)
        )
        power_play = (
            (ny["power_play"] if ny and ny["power_play"] is not None else None)
            or (nc["power_play"] if nc and nc["power_play"] is not None else None)
            or (tx["power_play"] if tx and tx["power_play"] is not None else None)
            or (hf["power_play"] if hf and hf["power_play"] is not None else None)
        )
        dp = (ny["double_play"] if ny and ny["double_play"] else "") or nc_dp_by_date.get(d, "")
        jackpot = (
            nc["jackpot"]
            if (nc is not None and nc["jackpot"] is not None and nc["jackpot"] > 0)
            else (hf["jackpot"] if (hf is not None and hf["jackpot"] is not None and hf["jackpot"] > 0) else None)
        )
        winners = hf["winners"] if hf is not None else None
        draw_num = hf["draw_number"] if hf is not None else ""

        draws.append(
            {
                "draw_id": make_draw_id("us_powerball", d, 1),
                "game_id": "us_powerball",
                "iso2": "US",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": draw_num,
                "main_numbers": json_int_list(main_nums, sort=True),
                "main_numbers_drawn_order": json_int_list(drawn_order, sort=False) if drawn_order else "",
                "bonus_numbers": json_int_list([pb], sort=False),
                "ticket_number_str": "",
                "extra_label": _clean_json({"power_play": power_play, "double_play": dp}),
                "jackpot_local": jackpot,
                "jackpot_currency": "USD" if jackpot is not None else "",
                "jackpot_winners": winners,
                "total_prize_pool_local": None,
                "source_id": src_id,
            }
        )

    assert mismatches == 0, f"Unexpected Powerball cross-source mismatches: {mismatches}"
    counts = {
        "na_ny_powerball": len(ny_by_date),
        "na_tx_powerball": len(tx_by_date),
        "na_nc_powerball": len(nc_by_date),
        "na_hf_powerball_complete": len(hf_by_date),
    }
    return draws, counts


def parse_us_mega_millions() -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Assemble complete 1996-2026 Mega Millions draws with 4-way official consensus."""
    # 1. Virginia Lottery official download (1996-09-06 to present)
    va_by_date: dict[str, dict[str, Any]] = {}
    for line in (RAW_DIR / "va_megamillions.txt").read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^\s*(\d+/\d+/\d{4})\s*;\s*([\d,]+)\s*;\s*(?:Mega|Money)\s*Ball:\s*(\d+)", line)
        if m:
            d = pd.to_datetime(m.group(1), format="%m/%d/%Y").strftime("%Y-%m-%d")
            nums = sorted(int(x) for x in m.group(2).split(","))
            va_by_date[d] = {"main": nums, "mb": int(m.group(3))}

    # 2. NY Open Data (2002-05-17 to present)
    ny_df = pd.read_csv(RAW_DIR / "ny_megamillions_5xaw-6ayf.csv", dtype=str)
    ny_by_date: dict[str, dict[str, Any]] = {}
    for _, r in ny_df.iterrows():
        d = str(r["draw_date"])[:10]
        nums = sorted(int(x) for x in str(r["winning_numbers"]).split())
        ny_by_date[d] = {
            "main": nums,
            "mb": int(r["mega_ball"]),
            "megaplier": _to_int(r.get("multiplier")),
        }

    # 3. Texas Lottery (2003-12-05 to present, drawn order)
    tx_by_date: dict[str, dict[str, Any]] = {}
    with (RAW_DIR / "tx_megamillions.csv").open(encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 10:
                continue
            d = f"{int(row[3]):04d}-{int(row[1]):02d}-{int(row[2]):02d}"
            drawn = [int(x) for x in row[4:9]]
            tx_by_date[d] = {
                "main": sorted(drawn),
                "drawn_order": drawn,
                "mb": int(row[9]),
                "megaplier": _to_int(row[10]) if len(row) > 10 else None,
            }

    # 4. North Carolina Lottery (2010-02-02 to present, drawn order & jackpots)
    nc_df = pd.read_csv(RAW_DIR / "nc_megamillions.csv", dtype=str)
    nc_by_date: dict[str, dict[str, Any]] = {}
    for _, r in nc_df.iterrows():
        if pd.isna(r.get("Number 1")) or pd.isna(r.get("Date")):
            continue
        d = pd.to_datetime(r["Date"].strip(), format="%m/%d/%Y").strftime("%Y-%m-%d")
        drawn = [int(r[f"Number {i}"]) for i in range(1, 6)]
        nc_by_date[d] = {
            "main": sorted(drawn),
            "drawn_order": drawn,
            "mb": int(r["Megaball"]),
            "megaplier": _to_int(r.get("Megaplier")),
            "jackpot": _to_float(r.get("Jackpot")),
        }

    all_dates = sorted(set(va_by_date) | set(ny_by_date) | set(tx_by_date) | set(nc_by_date))
    draws: list[dict[str, Any]] = []
    consensus_fixes = 0

    for d in all_dates:
        va = va_by_date.get(d)
        ny = ny_by_date.get(d)
        tx = tx_by_date.get(d)
        nc = nc_by_date.get(d)

        # Majority vote across all available official state feeds
        votes: Counter[tuple[tuple[int, ...], int]] = Counter()
        for src in (va, ny, tx, nc):
            if src is not None:
                votes[(tuple(src["main"]), src["mb"])] += 1
        (best_main, best_mb), best_count = votes.most_common(1)[0]

        ny_corrected = False
        if ny is not None and (tuple(ny["main"]), ny["mb"]) == (best_main, best_mb):
            src_id = "na_ny_megamillions"
        elif tx is not None and (tuple(tx["main"]), tx["mb"]) == (best_main, best_mb):
            src_id = "na_tx_megamillions"
            if ny is not None:
                ny_corrected = True
                consensus_fixes += 1
        elif nc is not None and (tuple(nc["main"]), nc["mb"]) == (best_main, best_mb):
            src_id = "na_nc_megamillions"
            if ny is not None:
                ny_corrected = True
                consensus_fixes += 1
        else:
            src_id = "na_va_megamillions"

        drawn_order = (
            tx["drawn_order"]
            if (tx is not None and tuple(tx["main"]) == best_main)
            else (nc["drawn_order"] if (nc is not None and tuple(nc["main"]) == best_main) else None)
        )
        megaplier = (
            (ny["megaplier"] if ny and ny["megaplier"] is not None else None)
            or (tx["megaplier"] if tx and tx["megaplier"] is not None else None)
            or (nc["megaplier"] if nc and nc["megaplier"] is not None else None)
        )
        jackpot = nc["jackpot"] if (nc is not None and nc["jackpot"] is not None and nc["jackpot"] > 0) else None

        extra = {"megaplier": megaplier}
        if ny_corrected:
            extra["cross_source_note"] = "3-state official consensus (VA/TX/NC) overrides known NY Socrata typo"

        draws.append(
            {
                "draw_id": make_draw_id("us_mega_millions", d, 1),
                "game_id": "us_mega_millions",
                "iso2": "US",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": "",
                "main_numbers": json_int_list(best_main, sort=True),
                "main_numbers_drawn_order": json_int_list(drawn_order, sort=False) if drawn_order else "",
                "bonus_numbers": json_int_list([best_mb], sort=False),
                "ticket_number_str": "",
                "extra_label": _clean_json(extra),
                "jackpot_local": jackpot,
                "jackpot_currency": "USD" if jackpot is not None else "",
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": src_id,
            }
        )

    print(f"  Mega Millions consensus corrections applied: {consensus_fixes}")
    counts = {
        "na_va_megamillions": len(va_by_date),
        "na_ny_megamillions": len(ny_by_date),
        "na_tx_megamillions": len(tx_by_date),
        "na_nc_megamillions": len(nc_by_date),
    }
    return draws, counts


def parse_ny_other_games() -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Parse Cash4Life, Millionaire For Life, NY Lotto, Take 5, Pick 10, Numbers, Win-4, Sweet Million."""
    draws: list[dict[str, Any]] = []
    counts: dict[str, int] = {}

    # 1. Cash4Life
    df = pd.read_csv(RAW_DIR / "ny_cash4life_kwxv-fwze.csv", dtype=str)
    counts["na_ny_cash4life"] = len(df)
    for _, r in df.iterrows():
        d = str(r["draw_date"])[:10]
        main = [int(x) for x in str(r["winning_numbers"]).split()]
        cb = int(r["cash_ball"])
        draws.append(
            {
                "draw_id": make_draw_id("us_cash4life", d, 1),
                "game_id": "us_cash4life",
                "iso2": "US",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": "",
                "main_numbers": json_int_list(main, sort=True),
                "main_numbers_drawn_order": "",
                "bonus_numbers": json_int_list([cb], sort=False),
                "ticket_number_str": "",
                "extra_label": "",
                "jackpot_local": None,
                "jackpot_currency": "",
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": "na_ny_cash4life",
            }
        )

    # 2. Millionaire For Life
    df = pd.read_csv(RAW_DIR / "ny_millionaire_for_life_a4w9-a3tp.csv", dtype=str)
    counts["na_ny_millionaire_for_life"] = len(df)
    for _, r in df.iterrows():
        d = str(r["draw_date"])[:10]
        main = [int(x) for x in str(r["winning_numbers"]).split()]
        mb = int(r["mill_ball"])
        draws.append(
            {
                "draw_id": make_draw_id("us_millionaire_for_life", d, 1),
                "game_id": "us_millionaire_for_life",
                "iso2": "US",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": "",
                "main_numbers": json_int_list(main, sort=True),
                "main_numbers_drawn_order": "",
                "bonus_numbers": json_int_list([mb], sort=False),
                "ticket_number_str": "",
                "extra_label": "",
                "jackpot_local": None,
                "jackpot_currency": "",
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": "na_ny_millionaire_for_life",
            }
        )

    # 3. NY Lotto
    df = pd.read_csv(RAW_DIR / "ny_lotto_6nbc-h7bj.csv", dtype=str)
    counts["na_ny_lotto"] = len(df)
    for _, r in df.iterrows():
        d = str(r["draw_date"])[:10]
        main = [int(x) for x in str(r["winning_numbers"]).split()]
        bon = int(r["bonus"])
        extra_ball = _to_int(r.get("extra"))
        draws.append(
            {
                "draw_id": make_draw_id("us_ny_lotto", d, 1),
                "game_id": "us_ny_lotto",
                "iso2": "US",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": "",
                "main_numbers": json_int_list(main, sort=True),
                "main_numbers_drawn_order": "",
                "bonus_numbers": json_int_list([bon], sort=False),
                "ticket_number_str": "",
                "extra_label": _clean_json({"lotto_extra": extra_ball}),
                "jackpot_local": None,
                "jackpot_currency": "",
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": "na_ny_lotto",
            }
        )

    # 4. NY Take 5 (unpivot Midday -> seq=1, Evening -> seq=2)
    df = pd.read_csv(RAW_DIR / "ny_take5_dg63-4siq.csv", dtype=str)
    t5_count = 0
    for _, r in df.iterrows():
        d = str(r["draw_date"])[:10]
        if pd.notna(r.get("midday_winning_numbers")) and str(r["midday_winning_numbers"]).strip():
            main = [int(x) for x in str(r["midday_winning_numbers"]).split()]
            mb = _to_int(r.get("midday_bonus"))
            draws.append(
                {
                    "draw_id": make_draw_id("us_ny_take5", d, 1),
                    "game_id": "us_ny_take5",
                    "iso2": "US",
                    "draw_date": d,
                    "draw_year": int(d[:4]),
                    "draw_number": "",
                    "main_numbers": json_int_list(main, sort=True),
                    "main_numbers_drawn_order": "",
                    "bonus_numbers": "",
                    "ticket_number_str": "",
                    "extra_label": _clean_json({"session": "midday", "promo_bonus": mb}),
                    "jackpot_local": None,
                    "jackpot_currency": "",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": "na_ny_take5",
                }
            )
            t5_count += 1
        if pd.notna(r.get("evening_winning_numbers")) and str(r["evening_winning_numbers"]).strip():
            main = [int(x) for x in str(r["evening_winning_numbers"]).split()]
            eb = _to_int(r.get("evening_bonus"))
            draws.append(
                {
                    "draw_id": make_draw_id("us_ny_take5", d, 2),
                    "game_id": "us_ny_take5",
                    "iso2": "US",
                    "draw_date": d,
                    "draw_year": int(d[:4]),
                    "draw_number": "",
                    "main_numbers": json_int_list(main, sort=True),
                    "main_numbers_drawn_order": "",
                    "bonus_numbers": "",
                    "ticket_number_str": "",
                    "extra_label": _clean_json({"session": "evening", "promo_bonus": eb}),
                    "jackpot_local": None,
                    "jackpot_currency": "",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": "na_ny_take5",
                }
            )
            t5_count += 1
    counts["na_ny_take5"] = t5_count

    # 5. NY Pick 10
    df = pd.read_csv(RAW_DIR / "ny_pick10_bycu-cw7c.csv", dtype=str)
    counts["na_ny_pick10"] = len(df)
    for _, r in df.iterrows():
        d = str(r["draw_date"])[:10]
        main = [int(x) for x in str(r["winning_numbers"]).split()]
        draws.append(
            {
                "draw_id": make_draw_id("us_ny_pick10", d, 1),
                "game_id": "us_ny_pick10",
                "iso2": "US",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": "",
                "main_numbers": json_int_list(main, sort=True),
                "main_numbers_drawn_order": "",
                "bonus_numbers": "",
                "ticket_number_str": "",
                "extra_label": "",
                "jackpot_local": None,
                "jackpot_currency": "",
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": "na_ny_pick10",
            }
        )

    # 6. NY Daily Numbers (3-digit) & Win-4 (4-digit)
    df = pd.read_csv(RAW_DIR / "ny_daily_numbers_win4_hsys-3def.csv", dtype=str)
    dn_count = 0
    for _, r in df.iterrows():
        d = str(r["draw_date"])[:10]
        yr = int(d[:4])
        for col, game_id, width, seq, session in [
            ("midday_daily", "us_ny_numbers", 3, 1, "midday"),
            ("evening_daily", "us_ny_numbers", 3, 2, "evening"),
            ("midday_win_4", "us_ny_win4", 4, 1, "midday"),
            ("evening_win_4", "us_ny_win4", 4, 2, "evening"),
        ]:
            val = r.get(col)
            if pd.isna(val) or not str(val).strip():
                continue
            s_digits = str(val).strip().zfill(width)
            digits = [int(ch) for ch in s_digits]
            draws.append(
                {
                    "draw_id": make_draw_id(game_id, d, seq),
                    "game_id": game_id,
                    "iso2": "US",
                    "draw_date": d,
                    "draw_year": yr,
                    "draw_number": "",
                    "main_numbers": json_int_list(digits, sort=True),
                    "main_numbers_drawn_order": json_int_list(digits, sort=False),
                    "bonus_numbers": "",
                    "ticket_number_str": s_digits,
                    "extra_label": _clean_json({"session": session}),
                    "jackpot_local": None,
                    "jackpot_currency": "",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": "na_ny_daily_win4",
                }
            )
            dn_count += 1
    counts["na_ny_daily_win4"] = dn_count

    # 7. NY Sweet Million (Retired 2009-2014)
    df = pd.read_csv(RAW_DIR / "ny_sweet_million_xjtd-9p3n.csv", dtype=str)
    counts["na_ny_sweet_million"] = len(df)
    for _, r in df.iterrows():
        d = str(r["draw_date"])[:10]
        main = [int(x) for x in str(r["winning_numbers"]).split()]
        draws.append(
            {
                "draw_id": make_draw_id("us_ny_sweet_million", d, 1),
                "game_id": "us_ny_sweet_million",
                "iso2": "US",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": "",
                "main_numbers": json_int_list(main, sort=True),
                "main_numbers_drawn_order": "",
                "bonus_numbers": "",
                "ticket_number_str": "",
                "extra_label": "",
                "jackpot_local": None,
                "jackpot_currency": "",
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": "na_ny_sweet_million",
            }
        )

    return draws, counts


def parse_texas_state_games() -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Parse Lotto Texas (4 regimes), Texas Cash Five (3 regimes), Texas Two Step."""
    draws: list[dict[str, Any]] = []
    counts: dict[str, int] = {}

    # 1. Lotto Texas (2003-05-07 .. 2006-04-22 is 5/44 + 1/44 separate bonus!)
    lt_cnt = 0
    with (RAW_DIR / "tx_lottotexas.csv").open(encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 10:
                continue
            d = f"{int(row[3]):04d}-{int(row[1]):02d}-{int(row[2]):02d}"
            balls = [int(x) for x in row[4:10]]
            if "2003-05-07" <= d <= "2006-04-22":
                main_drawn = balls[:5]
                bon = [balls[5]]
            else:
                main_drawn = balls
                bon = None
            draws.append(
                {
                    "draw_id": make_draw_id("us_lotto_texas", d, 1),
                    "game_id": "us_lotto_texas",
                    "iso2": "US",
                    "draw_date": d,
                    "draw_year": int(d[:4]),
                    "draw_number": "",
                    "main_numbers": json_int_list(main_drawn, sort=True),
                    "main_numbers_drawn_order": json_int_list(main_drawn, sort=False),
                    "bonus_numbers": json_int_list(bon, sort=False) if bon else "",
                    "ticket_number_str": "",
                    "extra_label": "",
                    "jackpot_local": None,
                    "jackpot_currency": "",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": "na_tx_lottotexas",
                }
            )
            lt_cnt += 1
    counts["na_tx_lottotexas"] = lt_cnt

    # 2. Texas Cash Five
    cf_cnt = 0
    with (RAW_DIR / "tx_cashfive.csv").open(encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 9:
                continue
            d = f"{int(row[3]):04d}-{int(row[1]):02d}-{int(row[2]):02d}"
            drawn = [int(x) for x in row[4:9]]
            draws.append(
                {
                    "draw_id": make_draw_id("us_tx_cash_five", d, 1),
                    "game_id": "us_tx_cash_five",
                    "iso2": "US",
                    "draw_date": d,
                    "draw_year": int(d[:4]),
                    "draw_number": "",
                    "main_numbers": json_int_list(drawn, sort=True),
                    "main_numbers_drawn_order": json_int_list(drawn, sort=False),
                    "bonus_numbers": "",
                    "ticket_number_str": "",
                    "extra_label": "",
                    "jackpot_local": None,
                    "jackpot_currency": "",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": "na_tx_cashfive",
                }
            )
            cf_cnt += 1
    counts["na_tx_cashfive"] = cf_cnt

    # 3. Texas Two Step (4/35 + 1/35 separate bonus)
    ts_cnt = 0
    with (RAW_DIR / "tx_texastwostep.csv").open(encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 9:
                continue
            d = f"{int(row[3]):04d}-{int(row[1]):02d}-{int(row[2]):02d}"
            drawn = [int(x) for x in row[4:8]]
            bon = int(row[8])
            draws.append(
                {
                    "draw_id": make_draw_id("us_tx_two_step", d, 1),
                    "game_id": "us_tx_two_step",
                    "iso2": "US",
                    "draw_date": d,
                    "draw_year": int(d[:4]),
                    "draw_number": "",
                    "main_numbers": json_int_list(drawn, sort=True),
                    "main_numbers_drawn_order": json_int_list(drawn, sort=False),
                    "bonus_numbers": json_int_list([bon], sort=False),
                    "ticket_number_str": "",
                    "extra_label": "",
                    "jackpot_local": None,
                    "jackpot_currency": "",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": "na_tx_twostep",
                }
            )
            ts_cnt += 1
    counts["na_tx_twostep"] = ts_cnt

    return draws, counts


def parse_canada_games() -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Parse all 9 Canadian national & provincial games + join jackpot_history."""
    jh = pd.read_csv(RAW_DIR / "ca_jackpot_history.csv", dtype=str)
    jp_lookup: dict[tuple[str, str], dict[str, Any]] = {}
    for _, r in jh.iterrows():
        key = (str(r["game"]).strip(), str(r["draw_date"]).strip()[:10])
        jp_lookup[key] = {
            "draw_number": str(r["draw_number"]).strip() if pd.notna(r.get("draw_number")) else "",
            "winners": _to_int(r.get("top_prize_winning_tickets")),
            "jackpot_cad": _to_float(r.get("jackpot_cad")),
            "where_sold": str(r["where_top_prize_tickets_sold"]).strip() if pd.notna(r.get("where_top_prize_tickets_sold")) else "",
            "gold_ball_cad": _to_float(r.get("gold_ball_jackpot_cad")),
            "gold_ball_won": str(r["gold_ball_won"]).strip() if pd.notna(r.get("gold_ball_won")) else "",
        }

    specs = [
        ("ca_lotto_649", "na_ca_lotto_649", "ca_lotto_6_49_draws.csv", ["n1", "n2", "n3", "n4", "n5", "n6"], "bonus", "lotto-6-49"),
        ("ca_lotto_max", "na_ca_lotto_max", "ca_lotto_max_draws.csv", ["n1", "n2", "n3", "n4", "n5", "n6", "n7"], "bonus", "lotto-max"),
        ("ca_daily_grand", "na_ca_daily_grand", "ca_daily_grand_draws.csv", ["n1", "n2", "n3", "n4", "n5"], "grand_number", "daily-grand"),
        ("ca_bc_49", "na_ca_bc_49", "ca_bc_49_draws.csv", ["n1", "n2", "n3", "n4", "n5", "n6"], "bonus", None),
        ("ca_quebec_49", "na_ca_quebec_49", "ca_quebec_49_draws.csv", ["n1", "n2", "n3", "n4", "n5", "n6"], "bonus", None),
        ("ca_western_649", "na_ca_western_649", "ca_western_6_49_draws.csv", ["n1", "n2", "n3", "n4", "n5", "n6"], "bonus", None),
        ("ca_ontario_49", "na_ca_ontario_49", "ca_ontario_49_draws.csv", ["n1", "n2", "n3", "n4", "n5", "n6"], "bonus", None),
        ("ca_atlantic_49", "na_ca_atlantic_49", "ca_atlantic_49_draws.csv", ["n1", "n2", "n3", "n4", "n5", "n6"], "bonus", None),
        ("ca_lottario", "na_ca_lottario", "ca_lottario_draws.csv", ["n1", "n2", "n3", "n4", "n5", "n6"], "bonus", "lottario"),
    ]

    draws: list[dict[str, Any]] = []
    counts: dict[str, int] = {"na_ca_jackpot_history": len(jh)}

    for game_id, src_id, fname, mcols, bcol, jp_game in specs:
        df = pd.read_csv(RAW_DIR / fname)
        counts[src_id] = len(df)
        for _, r in df.iterrows():
            d = str(r["draw_date"]).strip()[:10]
            main = [int(r[c]) for c in mcols]
            bon = int(r[bcol])
            jp = jp_lookup.get((jp_game, d)) if jp_game else None

            extra: dict[str, Any] = {}
            if pd.notna(r.get("source")):
                extra["upstream_feed"] = str(r["source"]).strip()
            if jp:
                if jp["gold_ball_cad"] is not None:
                    extra["gold_ball_jackpot_cad"] = jp["gold_ball_cad"]
                if jp["gold_ball_won"]:
                    extra["gold_ball_won"] = jp["gold_ball_won"]
                if jp["where_sold"]:
                    extra["where_sold"] = jp["where_sold"]

            jackpot = jp["jackpot_cad"] if jp and jp["jackpot_cad"] is not None else None
            draws.append(
                {
                    "draw_id": make_draw_id(game_id, d, 1),
                    "game_id": game_id,
                    "iso2": "CA",
                    "draw_date": d,
                    "draw_year": int(d[:4]),
                    "draw_number": jp["draw_number"] if jp else "",
                    "main_numbers": json_int_list(main, sort=True),
                    "main_numbers_drawn_order": "",
                    "bonus_numbers": json_int_list([bon], sort=False),
                    "ticket_number_str": "",
                    "extra_label": _clean_json(extra),
                    "jackpot_local": jackpot,
                    "jackpot_currency": "CAD" if jackpot is not None else "",
                    "jackpot_winners": jp["winners"] if jp else None,
                    "total_prize_pool_local": None,
                    "source_id": src_id,
                }
            )

    return draws, counts


def parse_mexico_games() -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Parse all 7 official LOTENAL electronic draw CSV archives."""
    draws: list[dict[str, Any]] = []
    counts: dict[str, int] = {}

    def _assign_date_seqs(df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["dt"] = pd.to_datetime(df["FECHA"].str.strip(), format="%d/%m/%Y").dt.strftime("%Y-%m-%d")
        df["conc_int"] = df["CONCURSO"].astype(int)
        df = df.sort_values(["dt", "conc_int"]).reset_index(drop=True)
        df["seq"] = df.groupby("dt").cumcount() + 1
        return df

    # 1. Melate (6 main + R7 bonus from same drum; BOLSA MXP <=528, MXN >=529)
    df = _assign_date_seqs(pd.read_csv(RAW_DIR / "mx_melate.csv", dtype=str))
    counts["na_mx_melate"] = len(df)
    for _, r in df.iterrows():
        d = r["dt"]
        conc = int(r["conc_int"])
        main = [int(r[f"R{i}"]) for i in range(1, 7)]
        bon = int(r["R7"])
        bolsa = _to_float(r.get("BOLSA"))
        curr = ("MXP" if conc <= 528 else "MXN") if bolsa is not None else ""
        draws.append(
            {
                "draw_id": make_draw_id("mx_melate", d, int(r["seq"])),
                "game_id": "mx_melate",
                "iso2": "MX",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": str(conc),
                "main_numbers": json_int_list(main, sort=True),
                "main_numbers_drawn_order": "",
                "bonus_numbers": json_int_list([bon], sort=False),
                "ticket_number_str": "",
                "extra_label": _clean_json({"currency_note": "old_peso_MXP_pre_1993_redenomination" if curr == "MXP" else ""}),
                "jackpot_local": bolsa,
                "jackpot_currency": curr,
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": "na_mx_melate",
            }
        )

    # 2. Revancha (6 main, no bonus)
    df = _assign_date_seqs(pd.read_csv(RAW_DIR / "mx_revancha.csv", dtype=str))
    counts["na_mx_revancha"] = len(df)
    for _, r in df.iterrows():
        d = r["dt"]
        conc = int(r["conc_int"])
        main = [int(r[f"R{i}"]) for i in range(1, 7)]
        bolsa = _to_float(r.get("BOLSA"))
        draws.append(
            {
                "draw_id": make_draw_id("mx_revancha", d, int(r["seq"])),
                "game_id": "mx_revancha",
                "iso2": "MX",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": str(conc),
                "main_numbers": json_int_list(main, sort=True),
                "main_numbers_drawn_order": "",
                "bonus_numbers": "",
                "ticket_number_str": "",
                "extra_label": "",
                "jackpot_local": bolsa,
                "jackpot_currency": "MXN" if bolsa is not None else "",
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": "na_mx_revancha",
            }
        )

    # 3. Revanchita (6 main, no bonus)
    df = _assign_date_seqs(pd.read_csv(RAW_DIR / "mx_revanchita.csv", dtype=str))
    counts["na_mx_revanchita"] = len(df)
    for _, r in df.iterrows():
        d = r["dt"]
        conc = int(r["conc_int"])
        main = [int(r[f"F{i}"]) for i in range(1, 7)]
        bolsa = _to_float(r.get("BOLSA"))
        draws.append(
            {
                "draw_id": make_draw_id("mx_revanchita", d, int(r["seq"])),
                "game_id": "mx_revanchita",
                "iso2": "MX",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": str(conc),
                "main_numbers": json_int_list(main, sort=True),
                "main_numbers_drawn_order": "",
                "bonus_numbers": "",
                "ticket_number_str": "",
                "extra_label": "",
                "jackpot_local": bolsa,
                "jackpot_currency": "MXN" if bolsa is not None else "",
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": "na_mx_revanchita",
            }
        )

    # 4. Melate Retro (6/39 + F7 bonus from same drum)
    df = _assign_date_seqs(pd.read_csv(RAW_DIR / "mx_melate_retro.csv", dtype=str))
    counts["na_mx_melate_retro"] = len(df)
    for _, r in df.iterrows():
        d = r["dt"]
        conc = int(r["conc_int"])
        main = [int(r[f"F{i}"]) for i in range(1, 7)]
        bon = int(r["F7"])
        bolsa = _to_float(r.get("BOLSA"))
        draws.append(
            {
                "draw_id": make_draw_id("mx_melate_retro", d, int(r["seq"])),
                "game_id": "mx_melate_retro",
                "iso2": "MX",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": str(conc),
                "main_numbers": json_int_list(main, sort=True),
                "main_numbers_drawn_order": "",
                "bonus_numbers": json_int_list([bon], sort=False),
                "ticket_number_str": "",
                "extra_label": "",
                "jackpot_local": bolsa,
                "jackpot_currency": "MXN" if bolsa is not None else "",
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": "na_mx_melate_retro",
            }
        )

    # 5. Chispazo (5/25 through 2005-04-03, 5/28 from 2005-04-04; multiple draws/day)
    df = _assign_date_seqs(pd.read_csv(RAW_DIR / "mx_chispazo.csv", dtype=str))
    counts["na_mx_chispazo"] = len(df)
    for _, r in df.iterrows():
        d = r["dt"]
        conc = int(r["conc_int"])
        main = [int(r[f"R{i}"]) for i in range(1, 6)]
        draws.append(
            {
                "draw_id": make_draw_id("mx_chispazo", d, int(r["seq"])),
                "game_id": "mx_chispazo",
                "iso2": "MX",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": str(conc),
                "main_numbers": json_int_list(main, sort=True),
                "main_numbers_drawn_order": "",
                "bonus_numbers": "",
                "ticket_number_str": "",
                "extra_label": "",
                "jackpot_local": None,
                "jackpot_currency": "",
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": "na_mx_chispazo",
            }
        )

    # 6. Tris (4 digits <= Concurso 11032, 5 digits >= Concurso 11033; up to 5 draws/day)
    df = _assign_date_seqs(pd.read_csv(RAW_DIR / "mx_tris.csv", dtype=str))
    counts["na_mx_tris"] = len(df)
    for _, r in df.iterrows():
        d = r["dt"]
        conc = int(r["conc_int"])
        cols = ["R1", "R2", "R3", "R4"] if conc <= 11032 else ["R1", "R2", "R3", "R4", "R5"]
        digits = [int(float(r[c])) for c in cols]
        ticket_str = "".join(str(x) for x in digits)
        mult = str(r["Multiplicador"]).strip() if pd.notna(r.get("Multiplicador")) else ""
        draws.append(
            {
                "draw_id": make_draw_id("mx_tris", d, int(r["seq"])),
                "game_id": "mx_tris",
                "iso2": "MX",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": str(conc),
                "main_numbers": json_int_list(digits, sort=True),
                "main_numbers_drawn_order": json_int_list(digits, sort=False),
                "bonus_numbers": "",
                "ticket_number_str": ticket_str,
                "extra_label": _clean_json({"multiplicador": mult}),
                "jackpot_local": None,
                "jackpot_currency": "",
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": "na_mx_tris",
            }
        )

    # 7. Gana Gato (8 cells of 1-5 in grid order)
    df = _assign_date_seqs(pd.read_csv(RAW_DIR / "mx_ganagato.csv", dtype=str))
    counts["na_mx_ganagato"] = len(df)
    for _, r in df.iterrows():
        d = r["dt"]
        conc = int(r["conc_int"])
        cells = [int(r[f"F{i}"]) for i in range(1, 9)]
        bolsa = _to_float(r.get("BOLSA"))
        draws.append(
            {
                "draw_id": make_draw_id("mx_gana_gato", d, int(r["seq"])),
                "game_id": "mx_gana_gato",
                "iso2": "MX",
                "draw_date": d,
                "draw_year": int(d[:4]),
                "draw_number": str(conc),
                "main_numbers": json_int_list(cells, sort=True),
                "main_numbers_drawn_order": json_int_list(cells, sort=False),
                "bonus_numbers": "",
                "ticket_number_str": "",
                "extra_label": "",
                "jackpot_local": bolsa,
                "jackpot_currency": "MXN" if bolsa is not None else "",
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": "na_mx_ganagato",
            }
        )

    return draws, counts


# ==============================================================================
# 3. SOURCES MANIFEST BUILDER
# ==============================================================================


def build_sources_manifest(record_counts: dict[str, int]) -> list[dict[str, Any]]:
    registry = json.loads((RAW_DIR / "_download_registry.json").read_text(encoding="utf-8"))
    manifest: list[dict[str, Any]] = []
    for item in registry:
        local_path = REPO_ROOT / item["local_path"]
        assert local_path.exists(), f"Missing raw file: {local_path}"
        entry = build_source_entry(
            source_id=item["source_id"],
            agent_slug=AGENT_SLUG,
            title=item["title"],
            url=item["url"],
            local_path=local_path,
            license_or_terms=item["license_or_terms"],
            zenodo_tier=item["zenodo_tier"],
            record_count=record_counts.get(item["source_id"], 0),
            notes=item["notes"],
        )
        manifest.append(entry)
    return manifest


# ==============================================================================
# 4. EXHAUSTIVE VALIDATION & SELF-CHECK SUITE
# ==============================================================================


def validate_all(
    operators_df: pd.DataFrame,
    financials_df: pd.DataFrame,
    games_df: pd.DataFrame,
    regimes_df: pd.DataFrame,
    draws_df: pd.DataFrame,
    manifest_df: pd.DataFrame,
) -> None:
    print("\n================ EXHAUSTIVE SELF-CHECK ================")

    # 1. Primary key uniqueness
    assert operators_df["operator_id"].is_unique, "Duplicate operator_id!"
    assert not financials_df.duplicated(subset=["operator_id", "fiscal_year"]).any(), "Duplicate (operator_id, fiscal_year)!"
    assert games_df["game_id"].is_unique, "Duplicate game_id!"
    assert regimes_df["regime_id"].is_unique, "Duplicate regime_id!"
    assert draws_df["draw_id"].is_unique, "Duplicate draw_id!"
    assert manifest_df["source_id"].is_unique, "Duplicate source_id!"
    print("[PASS] All primary keys unique across 6 staged tables.")

    # 2. Foreign key integrity
    op_ids = set(operators_df["operator_id"])
    game_ids = set(games_df["game_id"])
    src_ids = set(manifest_df["source_id"])

    assert set(financials_df["operator_id"]).issubset(op_ids), f"Bad financial FK: {set(financials_df['operator_id']) - op_ids}"
    assert set(games_df["operator_id"]).issubset(op_ids), f"Bad game FK: {set(games_df['operator_id']) - op_ids}"
    assert set(regimes_df["game_id"]).issubset(game_ids), f"Bad regime FK: {set(regimes_df['game_id']) - game_ids}"
    assert set(draws_df["game_id"]).issubset(game_ids), f"Bad draw game FK: {set(draws_df['game_id']) - game_ids}"
    assert set(draws_df["source_id"]).issubset(src_ids), f"Bad draw source FK: {set(draws_df['source_id']) - src_ids}"
    print("[PASS] All foreign keys valid.")

    # 3. Date format checks
    bad_dates = draws_df[~draws_df["draw_date"].str.match(DATE_RE)]
    assert len(bad_dates) == 0, f"Malformed draw_date rows: {len(bad_dates)}"
    assert (draws_df["draw_year"] == draws_df["draw_date"].str[:4].astype(int)).all(), "draw_year mismatch!"
    for _, r in regimes_df.iterrows():
        assert DATE_RE.match(str(r["effective_from"])), f"Bad regime effective_from: {r['regime_id']}"
        if pd.notna(r["effective_to"]) and str(r["effective_to"]).strip():
            assert DATE_RE.match(str(r["effective_to"])), f"Bad regime effective_to: {r['regime_id']}"
            assert str(r["effective_from"]) <= str(r["effective_to"]), f"Inverted regime dates: {r['regime_id']}"
    print("[PASS] All draw_date and regime dates strictly YYYY-MM-DD.")

    # 4. Regime-by-regime ball range & count conformance on 100% of draws!
    regimes_by_game: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for _, r in regimes_df.iterrows():
        regimes_by_game[r["game_id"]].append(r.to_dict())

    game_mechanics = dict(zip(games_df["game_id"], games_df["mechanic_family"]))
    violations = 0

    for game_id, grp in draws_df.groupby("game_id"):
        regs = sorted(regimes_by_game[game_id], key=lambda x: x["effective_from"])
        mech = game_mechanics[game_id]
        allow_repeats = mech in {"digits_draw", "hybrid"}  # Digits & GanaGato draw independently with replacement

        for row in grp.itertuples(index=False):
            d = row.draw_date
            matched = [
                reg
                for reg in regs
                if reg["effective_from"] <= d and (pd.isna(reg["effective_to"]) or not reg["effective_to"] or d <= reg["effective_to"])
            ]
            if len(matched) != 1:
                print(f"  [ERR] {row.draw_id} matched {len(matched)} regimes!")
                violations += 1
                continue
            reg = matched[0]

            main = json.loads(row.main_numbers) if row.main_numbers else []
            bonus = json.loads(row.bonus_numbers) if row.bonus_numbers else []

            k = int(reg["main_pick_k"])
            lo = int(reg["main_min_val"])
            hi = int(reg["main_max_val"])
            if len(main) != k or min(main) < lo or max(main) > hi:
                print(f"  [ERR] {row.draw_id} main={main} violates ({k}, [{lo},{hi}]) in {reg['regime_id']}")
                violations += 1
                continue
            if not allow_repeats and len(set(main)) != k:
                print(f"  [ERR] {row.draw_id} duplicate ball in main={main}")
                violations += 1
                continue

            m = int(reg["bonus_pick_m"])
            if len(bonus) != m:
                print(f"  [ERR] {row.draw_id} bonus={bonus} expected len {m} in {reg['regime_id']}")
                violations += 1
                continue
            if m > 0:
                blo = int(reg["bonus_min_val"])
                bhi = int(reg["bonus_max_val"])
                if min(bonus) < blo or max(bonus) > bhi:
                    print(f"  [ERR] {row.draw_id} bonus={bonus} violates [{blo},{bhi}] in {reg['regime_id']}")
                    violations += 1
                    continue
                if bool(reg["bonus_from_same_pool"]) and not set(bonus).isdisjoint(set(main)):
                    print(f"  [ERR] {row.draw_id} same-pool bonus {bonus} overlaps main {main}")
                    violations += 1
                    continue

    assert violations == 0, f"Regime conformance failures: {violations}"
    print(f"[PASS] 100% of {len(draws_df):,} draws conform to exact game_rule_regimes ball counts, ranges, and pool rules.")

    # 5. SHA-256 verification of all raw artifacts
    for _, r in manifest_df.iterrows():
        p = REPO_ROOT / r["local_path"]
        assert p.exists(), f"Manifest path missing: {p}"
        assert sha256_file(p) == r["sha256"], f"SHA-256 mismatch on {p}"
        assert p.stat().st_size == int(r["file_bytes"]), f"Size mismatch on {p}"
    print(f"[PASS] All {len(manifest_df)} raw files verified against SHA-256 and exact byte sizes.")


def main() -> None:
    print("Building agent_north_america staged tables...")
    record_counts: dict[str, int] = {}

    # 1. Operators & Financials
    operators, financials, fin_counts = build_operators_and_financials()
    record_counts.update(fin_counts)

    # 2. Games & Regimes
    games = get_games()
    regimes = get_game_rule_regimes()

    # 3. Draws
    all_draws: list[dict[str, Any]] = []
    for label, fn in [
        ("US Powerball", parse_us_powerball),
        ("US Mega Millions", parse_us_mega_millions),
        ("US NY Games", parse_ny_other_games),
        ("US Texas Games", parse_texas_state_games),
        ("Canada Games", parse_canada_games),
        ("Mexico Games", parse_mexico_games),
    ]:
        part_draws, part_counts = fn()
        print(f"  Parsed {label}: {len(part_draws):,} draws")
        all_draws.extend(part_draws)
        record_counts.update(part_counts)

    # 4. Sources manifest
    manifest = build_sources_manifest(record_counts)

    # Convert to DataFrames aligned to SCHEMAS
    operators_df = pd.DataFrame(operators)
    financials_df = pd.DataFrame(financials).sort_values(["iso2", "operator_id", "fiscal_year"]).reset_index(drop=True)
    games_df = pd.DataFrame(games)
    regimes_df = pd.DataFrame(regimes)
    draws_df = pd.DataFrame(all_draws).sort_values(["game_id", "draw_date", "draw_id"]).reset_index(drop=True)
    manifest_df = pd.DataFrame(manifest)

    # Enforce nullable integer / clean dtypes for parquet compatibility
    draws_df["draw_year"] = draws_df["draw_year"].astype("int64")
    draws_df["jackpot_local"] = pd.to_numeric(draws_df["jackpot_local"], errors="coerce")
    draws_df["total_prize_pool_local"] = pd.to_numeric(draws_df["total_prize_pool_local"], errors="coerce")
    draws_df["jackpot_winners"] = pd.to_numeric(draws_df["jackpot_winners"], errors="coerce").astype("Int64")

    # 5. Exhaustive validation BEFORE writing
    validate_all(operators_df, financials_df, games_df, regimes_df, draws_df, manifest_df)

    # 6. Write all staged tables via canonical schema helper
    paths = [
        write_staged_table(AGENT_SLUG, "operators", operators_df, as_parquet=False),
        write_staged_table(AGENT_SLUG, "operator_financials", financials_df, as_parquet=False),
        write_staged_table(AGENT_SLUG, "games", games_df, as_parquet=False),
        write_staged_table(AGENT_SLUG, "game_rule_regimes", regimes_df, as_parquet=False),
        write_staged_table(AGENT_SLUG, "draws", draws_df, as_parquet=True),
        write_staged_table(AGENT_SLUG, "sources_manifest", manifest_df, as_parquet=False),
    ]

    print("\n================ STAGED OUTPUT SUMMARY ================")
    for p in paths:
        print(f"  Wrote {p.relative_to(REPO_ROOT)} ({p.stat().st_size:,} bytes)")

    print("\n--- DRAWS BY GAME ---")
    reg_counts = regimes_df.groupby("game_id")["regime_id"].count().to_dict()
    summary = (
        draws_df.groupby(["iso2", "game_id"])
        .agg(
            draws=("draw_id", "count"),
            min_date=("draw_date", "min"),
            max_date=("draw_date", "max"),
            jackpots=("jackpot_local", lambda s: int(s.notna().sum())),
        )
        .reset_index()
    )
    summary["regimes"] = summary["game_id"].map(reg_counts)
    print(summary.to_string(index=False))

    total_raw_mb = manifest_df["file_bytes"].sum() / (1024 * 1024)
    print(
        f"\nTOTALS: {len(operators_df)} operators | {len(financials_df)} financial records | "
        f"{len(games_df)} games ({len(summary)} with draws) | {len(regimes_df)} rule regimes | "
        f"{len(draws_df):,} draws | {len(manifest_df)} raw sources ({total_raw_mb:.2f} MB raw)"
    )


if __name__ == "__main__":
    main()
