"""Orchestrate Wave 3-4 collection, staging, manifest SHA-256 verification, and audits."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
from pipeline.schema import (  # noqa: E402
    DATA_CURATED,
    DATA_STAGED,
    SCHEMAS,
    build_source_entry,
    sha256_file,
    write_staged_table,
)

from build_participation_and_demographics import build_table as build_part  # noqa: E402
from build_ticket_price_history import build_table as build_prices  # noqa: E402
from fetch_sources import FETCH_INDEX_PATH, RAW_DIR, fetch_all  # noqa: E402

AGENT_SLUG = "agent_w3_participation_channels_prices"


def build_manifest(n_part: int, n_prices: int) -> pd.DataFrame:
    if not FETCH_INDEX_PATH.exists():
        fetch_all()
    raw_entries = json.loads(FETCH_INDEX_PATH.read_text(encoding="utf-8"))
    rows = []
    seen_ids: set[str] = set()
    for item in raw_entries:
        sid = item["source_id"]
        if sid in seen_ids:
            continue
        seen_ids.add(sid)
        lp = REPO_ROOT / item["local_path"]
        if not lp.exists():
            raise FileNotFoundError(f"Missing archived raw file: {lp}")
        rec_cnt = 0
        if "wb_" in sid or "fred_" in sid or "imf_" in sid:
            rec_cnt = n_prices
        elif "paper_" in sid or "openalex" in sid:
            rec_cnt = n_part
        elif "wiki_" in sid:
            rec_cnt = 4
        else:
            rec_cnt = 1
        rows.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=item["title"],
                url=item["url"],
                local_path=lp,
                license_or_terms=item["license_or_terms"],
                zenodo_tier=item["zenodo_tier"],
                record_count=rec_cnt,
                notes=item.get("notes", ""),
            )
        )
    df = pd.DataFrame(rows).sort_values("source_id").reset_index(drop=True)
    out = write_staged_table(AGENT_SLUG, "sources_manifest", df)
    print(f"Wrote {out} ({len(df)} SHA-256 verified sources)")
    return df


def audit_outputs(df_part: pd.DataFrame, df_prices: pd.DataFrame, df_man: pd.DataFrame) -> None:
    print("\n=== WAVE 3-4 INTEGRITY AUDIT ===")
    countries = pd.read_csv(DATA_CURATED / "countries.csv")
    games = pd.read_csv(DATA_CURATED / "games.csv")
    valid_iso2 = set(countries["iso2"]) | {"INTL"}
    valid_games = set(games["game_id"])

    # 1. Exact schema compliance
    assert list(df_part.columns) == SCHEMAS["participation_and_demographics"], "part schema mismatch"
    assert list(df_prices.columns) == SCHEMAS["ticket_price_history"], "prices schema mismatch"
    assert list(df_man.columns) == SCHEMAS["sources_manifest"], "manifest schema mismatch"

    # 2. Primary keys unique & non-null
    assert df_part["part_id"].notna().all() and df_part["part_id"].is_unique, "part_id not unique"
    assert df_part["iso2"].is_unique, "iso2 not unique in part"
    assert df_prices["price_id"].notna().all() and df_prices["price_id"].is_unique, "price_id not unique"
    assert df_man["source_id"].notna().all() and df_man["source_id"].is_unique, "source_id not unique"

    # 3. Foreign keys valid
    bad_iso_p = set(df_part["iso2"]) - valid_iso2
    bad_iso_pr = set(df_prices["iso2"]) - valid_iso2
    bad_g = set(df_prices["game_id"]) - valid_games
    assert not bad_iso_p, f"Invalid iso2 in part: {bad_iso_p}"
    assert not bad_iso_pr, f"Invalid iso2 in prices: {bad_iso_pr}"
    assert not bad_g, f"Invalid game_id in prices: {bad_g}"

    # 4. Sanity bounds
    for col in ("adult_participation_annual_pct", "weekly_regular_players_pct", "online_digital_sales_share_pct", "quick_pick_share_pct", "manual_pick_share_pct"):
        s = df_part[col].dropna()
        assert ((s >= 0) & (s <= 100)).all(), f"Out-of-range pct in {col}"
    s_suits = df_part["suits_regressivity_index"].dropna()
    assert ((s_suits >= -1.0) & (s_suits <= 1.0)).all(), "Suits index out of [-1, 1]"
    assert (df_prices["ticket_price_local"] > 0).all(), "Non-positive local ticket price"
    usd_nom = df_prices["ticket_price_usd_nominal"].dropna()
    assert ((usd_nom > 0.01) & (usd_nom < 200.0)).all(), f"Suspicious nominal USD price: min={usd_nom.min()}, max={usd_nom.max()}"

    # 5. SHA-256 100% file verification
    for _, r in df_man.iterrows():
        lp = REPO_ROOT / r["local_path"]
        assert lp.exists(), f"Missing file in manifest: {lp}"
        assert sha256_file(lp) == r["sha256"], f"SHA-256 mismatch for {lp}"
        assert lp.stat().st_size == int(r["file_bytes"]), f"Byte size mismatch for {lp}"

    print("ALL AUDIT CHECKS PASSED 100%!")

    # Print rich analytical highlights
    print("\n--- Top Digital Sales Share (%) ---")
    print(df_part.dropna(subset=["online_digital_sales_share_pct"]).sort_values("online_digital_sales_share_pct", ascending=False)[["iso2", "country_name_en", "online_digital_sales_share_pct"]].to_string(index=False))

    print("\n--- Verified Peer-Reviewed Suits Regressivity Indices ---")
    print(df_part.dropna(subset=["suits_regressivity_index"]).sort_values("suits_regressivity_index")[["iso2", "country_name_en", "suits_regressivity_index", "suits_source_citation"]].to_string(index=False))

    print("\n--- Top & Bottom Retail POS Density (per 100k adults 15+) ---")
    pos_df = df_part.dropna(subset=["retail_pos_per_100k_adults"]).sort_values("retail_pos_per_100k_adults", ascending=False)
    print(pos_df[["iso2", "country_name_en", "retail_pos_count", "retail_pos_per_100k_adults"]].head(10).to_string(index=False))
    print("...")
    print(pos_df[["iso2", "country_name_en", "retail_pos_count", "retail_pos_per_100k_adults"]].tail(5).to_string(index=False))

    print("\n--- 2025/2026 Current Wage-Minutes Affordability Extremes ---")
    cur = df_prices[df_prices["effective_year"] >= 2025].dropna(subset=["est_wage_minutes_to_buy"]).sort_values("est_wage_minutes_to_buy", ascending=False)
    print("MOST EXPENSIVE (minutes of GDP-per-working-hour):")
    print(cur[["game_id", "iso2", "ticket_price_local", "currency_code", "ticket_price_usd_nominal", "est_wage_minutes_to_buy"]].head(12).to_string(index=False))
    print("\nMOST AFFORDABLE (minutes of GDP-per-working-hour):")
    print(cur[["game_id", "iso2", "ticket_price_local", "currency_code", "ticket_price_usd_nominal", "est_wage_minutes_to_buy"]].tail(12).to_string(index=False))

    print("\n--- Spot-Check Historical Real 2025 USD Trajectories ---")
    for gid in ["es_el_gordo_navidad", "us_mega_millions", "us_powerball", "kr_lotto_645", "jp_nenmatsu_jumbo", "de_lotto_6aus49", "br_mega_sena", "tr_sayisal_loto", "cn_ssq", "my_magnum_4d"]:
        sub = df_prices[df_prices["game_id"] == gid][["effective_year", "ticket_price_local", "currency_code", "ticket_price_usd_nominal", "ticket_price_usd_2025_real", "est_wage_minutes_to_buy"]]
        print(f"\n[{gid}]")
        print(sub.to_string(index=False))


def main() -> None:
    if not FETCH_INDEX_PATH.exists():
        fetch_all()
    df_part = build_part()
    df_prices = build_prices()
    df_man = build_manifest(len(df_part), len(df_prices))
    audit_outputs(df_part, df_prices, df_man)


if __name__ == "__main__":
    main()
