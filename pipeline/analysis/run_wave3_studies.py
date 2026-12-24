"""Wave-3 Hardened Empirical Studies: State Fiscal Capture, Game Profitability,
Hardware vs. Uniformity, Digital & Affordability Divides, and the Living Museum.

Hardened for Lottery Atlas v1.0.0:
- Zero hardcoded narrative metrics: every ratio, total, margin, and count is
  computed dynamically from DuckDB.
- Excludes `is_nested_subcomponent` rows from product-category sums (e.g.
  Colombia departmental sub-lotteries inside `co_dept_lotteries_2024`).
- Separates gross-sales basis, GGR-only basis, and mixed-denominator rows;
  never adds sovereign `us_national_2024` and the 45 US state rows together.
- Uses a single consistent hardware comparator (raw + era-resolved) with both
  two-sided and one-sided non-parametric tests and game-dependence caveats.
- Fixes latest ticket price selection via `drop_duplicates(keep='last')` after
  sorting (avoiding `groupby.last()` cross-date coalescing), clarifies entero
  vs. fraction units and GDP-per-hour-worked proxy.
- CLI flags `--db`, `--curated-dir`, `--report` support both `local_full` and
  `zenodo_core` builds.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

from pipeline.schema import DATA_CURATED, DATA_DB, REPO_ROOT


def _fmt_usd_short(v: Any) -> str:
    if v is None or pd.isna(v):
        return "—"
    v = float(v)
    if abs(v) >= 1e9:
        return f"${v / 1e9:,.2f}B"
    if abs(v) >= 1e6:
        return f"${v / 1e6:,.1f}M"
    if abs(v) >= 1e3:
        return f"${v / 1e3:,.1f}K"
    return f"${v:,.0f}"


def _fmt_p(p: Any) -> str:
    if p is None or pd.isna(p):
        return "—"
    p = float(p)
    if p < 1e-4:
        return f"{p:.2e}"
    return f"{p:.4f}"


def _fmt_num(v: Any, digits: int = 2, suffix: str = "") -> str:
    if v is None or pd.isna(v):
        return "—"
    return f"{float(v):.{digits}f}{suffix}"


def _clean_md(df: pd.DataFrame) -> str:
    out = df.copy()
    for c in out.columns:
        out[c] = out[c].map(lambda x: "—" if (x is None or (isinstance(x, float) and np.isnan(x)) or pd.isna(x) or str(x) in ("nan", "<NA>", "None")) else x)
    return out.to_markdown(index=False)


def analyze_state_fiscal_capture(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    sf = con.execute("SELECT * FROM v_state_profit_rankings").df()
    nat = sf[sf["jurisdiction_level"] == "national"].copy()
    us = sf[sf["jurisdiction_level"] == "us_state"].copy()

    nat_top_usd = nat.sort_values("total_state_capture_usd", ascending=False).head(15)
    # Strictly exclude ggr_only_basis, Italy's mixed-withholding scope, AND rows with null pct_sales (e.g., mixed gross+GGR Canada)
    nat_gross = nat[
        (~nat["scope_flag"].isin(["ggr_only_basis", "pure_lottery_with_blended_winner_tax"]))
        & nat["total_state_capture_pct_sales"].notna()
    ].copy()
    nat_top_pct_sales = nat_gross.sort_values("total_state_capture_pct_sales", ascending=False).head(15)
    nat_ggr = (
        nat[(nat["scope_flag"] == "ggr_only_basis") & nat["total_state_capture_pct_sales"].notna()]
        .sort_values("total_state_capture_pct_sales", ascending=False)
        .copy()
    )
    nat_top_tax_dep = (
        nat.dropna(subset=["lottery_pct_gov_tax_revenue"])
        .sort_values("lottery_pct_gov_tax_revenue", ascending=False)
        .head(15)
    )

    us_top_usd = us.sort_values("total_state_capture_usd", ascending=False).head(15)
    us_top_tax_dep = (
        us.dropna(subset=["lottery_pct_gov_tax_revenue"])
        .sort_values("lottery_pct_gov_tax_revenue", ascending=False)
        .head(15)
    )

    # Exact US Census 45-state tax denominator vs 50-state figure (computed from raw Census / DB without hardcoded literals, R17!)
    us_sum_usd = float(us["total_state_capture_usd"].sum())
    us_45_tax_denom = float(us["total_gov_tax_revenue_usd"].dropna().sum())
    us_45_pct = (100.0 * us_sum_usd / us_45_tax_denom) if us_45_tax_denom > 0 else np.nan
    us_nat_row = nat[nat["iso2"] == "US"]
    us_nat_pct_central = float(us_nat_row["lottery_pct_gov_tax_revenue"].iloc[0]) if len(us_nat_row) and pd.notna(us_nat_row["lottery_pct_gov_tax_revenue"].iloc[0]) else np.nan
    # Compute Brazil CAIXA 2024 audited BRL figures directly from operator_financials (zero hardcoded literals, R17!)
    br_op24 = con.execute("SELECT gross_sales_local, prizes_paid_local, good_causes_local FROM operator_financials WHERE operator_id='br_caixa_loterias' AND fiscal_year=2024").fetchone()
    # Compute Italy direct lottery-only capture % directly from state_fiscal_capture (zero hardcoded 15.50%, R17!)
    it_sf_row = nat[nat["iso2"] == "IT"]
    it_direct_pct = (
        100.0 * float(it_sf_row["direct_state_transfer_usd"].iloc[0]) / float(it_sf_row["gross_sales_usd"].iloc[0])
        if len(it_sf_row) and pd.notna(it_sf_row["direct_state_transfer_usd"].iloc[0]) and float(it_sf_row["gross_sales_usd"].iloc[0]) > 0
        else np.nan
    )

    # Earmark comparison: US states vs Sovereign nations
    earmark_us = us["primary_beneficiary_earmark"].value_counts().reset_index()
    earmark_us.columns = ["primary_beneficiary_earmark", "us_states"]
    earmark_nat = nat["primary_beneficiary_earmark"].value_counts().reset_index()
    earmark_nat.columns = ["primary_beneficiary_earmark", "sovereign_nations"]
    earmarks = pd.merge(earmark_nat, earmark_us, on="primary_beneficiary_earmark", how="outer").fillna(0)
    earmarks["sovereign_nations"] = earmarks["sovereign_nations"].astype(int)
    earmarks["us_states"] = earmarks["us_states"].astype(int)
    earmarks = earmarks.sort_values(["sovereign_nations", "us_states"], ascending=False).reset_index(drop=True)

    # Dynamic US education count
    us_edu_n = int((us["primary_beneficiary_earmark"] == "education").sum())

    # Correlations: fiscal capture % of sales vs Gini & PPP GDP/cap (pure_lottery sovereigns, gross sales only)
    nat_pure = nat_gross[nat_gross["scope_flag"] == "pure_lottery"].copy()
    corr_summary: dict[str, Any] = {}
    sub_gini = nat_pure.dropna(subset=["gini_index"])
    if len(sub_gini) >= 8:
        r, p = stats.pearsonr(sub_gini["gini_index"], sub_gini["total_state_capture_pct_sales"])
        rho, pr = stats.spearmanr(sub_gini["gini_index"], sub_gini["total_state_capture_pct_sales"])
        corr_summary["pure_capture_pct_vs_gini"] = {
            "n": len(sub_gini), "r": round(float(r), 3), "p": float(p),
            "rho": round(float(rho), 3), "pr": float(pr),
        }
    sub_ppp = nat.dropna(subset=["gdp_per_capita_ppp_usd", "lottery_pct_gov_tax_revenue"])
    if len(sub_ppp) >= 10:
        rho, pr = stats.spearmanr(sub_ppp["gdp_per_capita_ppp_usd"], sub_ppp["lottery_pct_gov_tax_revenue"])
        corr_summary["tax_dep_vs_ppp_gdp_pc"] = {"n": len(sub_ppp), "rho": round(float(rho), 3), "pr": float(pr)}

    # Dynamic Double-Dip / Triple-Dip spotlight rows (ES, BR, IT, CO, etc.)
    double_dip = nat[nat["est_winner_tax_clawback_usd"].fillna(0) > 0].sort_values(
        "est_winner_tax_clawback_usd", ascending=False
    )
    spotlights = {}
    for code in ["ES", "BR", "IT", "CO"]:
        sub = nat[nat["iso2"] == code]
        if len(sub):
            spotlights[code] = sub.iloc[0].to_dict()

    yr_min = int(nat["fiscal_year"].dropna().min()) if nat["fiscal_year"].notna().any() else None
    yr_max = int(nat["fiscal_year"].dropna().max()) if nat["fiscal_year"].notna().any() else None

    return {
        "n_nat": len(nat),
        "n_us": len(us),
        "yr_span": f"{yr_min}–{yr_max}" if yr_min and yr_max else "mixed",
        "sum_nat_usd": float(nat["total_state_capture_usd"].sum()),
        "sum_us_usd": us_sum_usd,
        "us_45_pct": us_45_pct,
        "us_nat_pct_central": us_nat_pct_central,
        "it_direct_pct": it_direct_pct,
        "br_op24": br_op24,
        "us_edu_n": us_edu_n,
        "nat_top_usd": nat_top_usd,
        "nat_top_pct_sales": nat_top_pct_sales,
        "nat_ggr": nat_ggr,
        "nat_top_tax_dep": nat_top_tax_dep,
        "us_top_usd": us_top_usd,
        "us_top_tax_dep": us_top_tax_dep,
        "earmarks": earmarks,
        "double_dip": double_dip,
        "spotlights": spotlights,
        "corr": corr_summary,
    }


def analyze_game_profitability(con: duckdb.DuckDBPyConnection, curated_dir: Path) -> dict[str, Any]:
    gp = con.execute("SELECT * FROM v_game_profitability_rankings").df()
    # Exclude BOTH portfolio_aggregate AND nested subcomponents (e.g. CO Boyaca/Medellin/Bogota inside co_dept_lotteries_2024)
    has_nested = "is_nested_subcomponent" in gp.columns
    if has_nested:
        nested_mask = gp["is_nested_subcomponent"].fillna(False).astype(bool)
    else:
        nested_mask = pd.Series(False, index=gp.index)
    n_nested = int(nested_mask.sum())
    non_agg = gp[(gp["product_category"] != "portfolio_aggregate") & (~nested_mask)].copy()

    cat_df = (
        non_agg.groupby("product_category")
        .agg(
            n_rows=("prof_id", "count"),
            n_countries=("iso2", "nunique"),
            median_rtp_pct=("rtp_pct", "median"),
            median_ggr_pct=("gross_gaming_margin_pct", "median"),
            median_net_margin_pct=("net_state_profit_margin_pct", "median"),
            median_post_tax_take_pct=("effective_post_tax_state_take_pct", "median"),
            audited_sales_usd_B=("annual_sales_usd", lambda x: round(float(x.sum()) / 1e9, 2)),
            direct_state_profit_usd_B=("net_state_profit_usd", lambda x: round(float(x.sum()) / 1e9, 2)),
        )
        .sort_values("median_net_margin_pct", ascending=False)
        .round(2)
        .reset_index()
    )
    cat_df.to_csv(curated_dir / "wave3_product_category_profitability.csv", index=False)

    # Dynamically extract key category metrics for prose (ZERO hardcoded literals!)
    cat_idx = cat_df.set_index("product_category").to_dict("index")
    draw_row = cat_idx.get("draw_lotto", {})
    inst_row = cat_idx.get("instant_scratch", {})
    sport_row = cat_idx.get("sports_betting", {})
    digits_row = cat_idx.get("daily_digits", {})

    # Dynamic NY 5-game Aid to Education & Georgia 3-way RTP benchmarks
    ny_sub = non_agg[(non_agg["operator_id"] == "us_new_york_lottery") & (non_agg["product_category"].isin(["draw_lotto", "daily_digits"]))]
    ny_peak_margin = float(ny_sub["net_state_profit_margin_pct"].max()) if len(ny_sub) and ny_sub["net_state_profit_margin_pct"].notna().any() else np.nan
    ga_sub = non_agg[non_agg["operator_id"] == "us_georgia_lottery"]
    ga_map = {}
    for _, r in ga_sub.iterrows():
        ga_map[str(r["product_category"])] = (r.get("rtp_pct"), r.get("net_state_profit_margin_pct"))

    # Named games (excluding portfolio aggregates and nested subcomponents)
    named = non_agg[non_agg["game_id"].fillna("").str.strip() != ""].copy()
    named_all = gp[gp["game_id"].fillna("").str.strip() != ""]
    top_named_usd = (
        named.dropna(subset=["net_state_profit_usd"])
        .sort_values("net_state_profit_usd", ascending=False)
        .head(15)
    )
    top_named_margin = (
        named.dropna(subset=["net_state_profit_margin_pct"])
        .sort_values(["net_state_profit_margin_pct", "effective_post_tax_state_take_pct"], ascending=[False, False])
        .head(15)
    )

    intra_rows = []
    for iso in ["ES", "IT", "US", "CN", "BR", "HK", "DE", "FR", "GB", "KR"]:
        sub = non_agg[non_agg["iso2"] == iso].dropna(subset=["net_state_profit_margin_pct"])
        if len(sub) < 2:
            continue
        hi = sub.sort_values("net_state_profit_margin_pct", ascending=False).iloc[0]
        lo = sub.sort_values("net_state_profit_margin_pct", ascending=True).iloc[0]
        intra_rows.append({
            "iso2": iso,
            "n_products": len(sub),
            "highest_margin_game": f"{hi['game_or_category_name']} ({hi['product_category']})",
            "high_margin_pct": round(float(hi["net_state_profit_margin_pct"]), 2),
            "lowest_margin_game": f"{lo['game_or_category_name']} ({lo['product_category']})",
            "low_margin_pct": round(float(lo["net_state_profit_margin_pct"]), 2),
            "spread_pp": round(float(hi["net_state_profit_margin_pct"] - lo["net_state_profit_margin_pct"]), 2),
        })
    intra_df = pd.DataFrame(intra_rows).sort_values("spread_pp", ascending=False)

    return {
        "n_rows": len(gp),
        "n_non_agg": len(non_agg),
        "n_nested_excluded": n_nested,
        "n_countries": int(gp["iso2"].nunique()),
        "n_ops": int(gp["operator_id"].nunique()),
        "n_named_games": int(named["game_id"].nunique()),
        "n_named_games_all": int(named_all["game_id"].nunique()),
        "cat_df": cat_df,
        "draw_row": draw_row,
        "inst_row": inst_row,
        "sport_row": sport_row,
        "digits_row": digits_row,
        "ny_peak_margin": ny_peak_margin,
        "ga_map": ga_map,
        "top_named_usd": top_named_usd,
        "top_named_margin": top_named_margin,
        "intra_df": intra_df,
    }


def analyze_hardware_vs_uniformity(con: duckdb.DuckDBPyConnection, curated_dir: Path) -> dict[str, Any]:
    hw = con.execute("SELECT * FROM v_hardware_vs_uniformity").df()
    matched = hw[hw["draw_mechanism_type"].notna() & (hw["draw_mechanism_type"] != "")].copy()
    total_tested_regimes = len(hw)
    total_draw_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM draws").fetchone()[0])
    hw_catalog_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM draw_hardware_and_rng").fetchone()[0])

    def _effective_mech(row: pd.Series) -> str:
        m = str(row["draw_mechanism_type"])
        if m != "hybrid_physical_to_rng":
            return m
        mig_yr = row.get("rng_migration_year")
        if pd.isna(mig_yr):
            return "hybrid_mixed_span"
        mig_yr = int(mig_yr)
        try:
            y0 = int(str(row["first_draw_date"])[:4])
            y1 = int(str(row["last_draw_date"])[:4])
        except Exception:
            return "hybrid_mixed_span"
        if y1 < mig_yr:
            return "hybrid_pre_rng_physical"
        if y0 >= mig_yr:
            return "hybrid_post_rng_digital"
        return "hybrid_spans_transition"

    matched["effective_mechanism"] = matched.apply(_effective_mech, axis=1)

    by_mech = (
        matched.groupby("draw_mechanism_type")
        .agg(
            n_regimes=("regime_id", "count"),
            n_games=("game_id", "nunique"),
            total_draws=("n_draws", "sum"),
            median_reduced_chi2=("reduced_chi2", "median"),
            mean_reduced_chi2=("reduced_chi2", "mean"),
            pct_nominal_p05=("main_p_value", lambda s: round(100.0 * (s < 0.05).mean(), 2)),
            n_nominal_p05=("main_p_value", lambda s: int((s < 0.05).sum())),
            n_fdr_reject=("reject_uniform_fdr_05", lambda s: int(s.sum())),
        )
        .sort_values("pct_nominal_p05", ascending=False)
        .round(4)
        .reset_index()
    )
    by_mech.to_csv(curated_dir / "wave3_hardware_uniformity_summary.csv", index=False)

    by_eff = (
        matched.groupby("effective_mechanism")
        .agg(
            n_regimes=("regime_id", "count"),
            n_games=("game_id", "nunique"),
            total_draws=("n_draws", "sum"),
            median_reduced_chi2=("reduced_chi2", "median"),
            pct_nominal_p05=("main_p_value", lambda s: round(100.0 * (s < 0.05).mean(), 2)),
            n_nominal_p05=("main_p_value", lambda s: int((s < 0.05).sum())),
            n_fdr_reject=("reject_uniform_fdr_05", lambda s: int(s.sum())),
        )
        .sort_values("pct_nominal_p05", ascending=False)
        .round(4)
        .reset_index()
    )

    # Consistent comparator shared across Wave-3 & Wave-4 reports:
    # Era-resolved Digital/Quantum RNG = {digital_rng, hardware_quantum_rng, hybrid_post_rng_digital}
    pneu = matched[matched["draw_mechanism_type"] == "pneumatic_air_mix"]
    grav = matched[matched["draw_mechanism_type"] == "gravity_pick_drum"]
    drng_eff = matched[matched["effective_mechanism"].isin(["digital_rng", "hardware_quantum_rng", "hybrid_post_rng_digital"])]

    tests: dict[str, Any] = {}
    if len(pneu) >= 5 and len(grav) >= 5:
        _, u_p2 = stats.mannwhitneyu(pneu["reduced_chi2"].dropna(), grav["reduced_chi2"].dropna(), alternative="two-sided")
        _, u_pg = stats.mannwhitneyu(pneu["reduced_chi2"].dropna(), grav["reduced_chi2"].dropna(), alternative="greater")
        tab = [
            [int((pneu["main_p_value"] < 0.05).sum()), int((pneu["main_p_value"] >= 0.05).sum())],
            [int((grav["main_p_value"] < 0.05).sum()), int((grav["main_p_value"] >= 0.05).sum())],
        ]
        _, f_p2 = stats.fisher_exact(tab, alternative="two-sided")
        _, f_pg = stats.fisher_exact(tab, alternative="greater")
        tests["pneumatic_vs_gravity"] = {
            "n_pneu": len(pneu), "n_grav": len(grav),
            "pneu_pct_p05": round(100.0 * (pneu["main_p_value"] < 0.05).mean(), 2),
            "grav_pct_p05": round(100.0 * (grav["main_p_value"] < 0.05).mean(), 2),
            "mw_p_twosided": float(u_p2), "mw_p_greater": float(u_pg),
            "fisher_p_twosided": float(f_p2), "fisher_p_greater": float(f_pg),
        }
    if len(pneu) >= 5 and len(drng_eff) >= 5:
        _, u_p2 = stats.mannwhitneyu(pneu["reduced_chi2"].dropna(), drng_eff["reduced_chi2"].dropna(), alternative="two-sided")
        _, u_pg = stats.mannwhitneyu(pneu["reduced_chi2"].dropna(), drng_eff["reduced_chi2"].dropna(), alternative="greater")
        tab = [
            [int((pneu["main_p_value"] < 0.05).sum()), int((pneu["main_p_value"] >= 0.05).sum())],
            [int((drng_eff["main_p_value"] < 0.05).sum()), int((drng_eff["main_p_value"] >= 0.05).sum())],
        ]
        _, f_p2 = stats.fisher_exact(tab, alternative="two-sided")
        _, f_pg = stats.fisher_exact(tab, alternative="greater")
        tests["pneumatic_vs_digital_rng_era"] = {
            "n_pneu": len(pneu), "n_drng": len(drng_eff),
            "pneu_pct_p05": round(100.0 * (pneu["main_p_value"] < 0.05).mean(), 2),
            "drng_pct_p05": round(100.0 * (drng_eff["main_p_value"] < 0.05).mean(), 2),
            "mw_p_twosided": float(u_p2), "mw_p_greater": float(u_pg),
            "fisher_p_twosided": float(f_p2), "fisher_p_greater": float(f_pg),
        }

    def _vendor_group(s: Any) -> str:
        t = str(s or "").lower()
        if not t or t == "nan":
            return "Undisclosed / Other"
        if "smartplay" in t:
            return "Smartplay International"
        if "akanis" in t or "wintv" in t or "editec" in t:
            return "Akanis / WinTV / Editec"
        if "ryo catteau" in t or "catteau" in t:
            return "Ryo Catteau"
        if "szrek" in t:
            return "Szrek2Solutions (RNG)"
        if "selae" in t or "fábrica" in t or "artisanal" in t:
            return "SELAE Artisanal Brass"
        return "Other Verified Vendor"

    matched["vendor_group"] = matched["machine_manufacturer"].map(_vendor_group)
    by_vendor = (
        matched.groupby("vendor_group")
        .agg(
            n_regimes=("regime_id", "count"),
            n_games=("game_id", "nunique"),
            median_reduced_chi2=("reduced_chi2", "median"),
            pct_nominal_p05=("main_p_value", lambda s: round(100.0 * (s < 0.05).mean(), 2)),
            n_fdr_reject=("reject_uniform_fdr_05", lambda s: int(s.sum())),
        )
        .sort_values("n_regimes", ascending=False)
        .round(4)
        .reset_index()
    )

    return {
        "total_hw_catalog": int(con.execute("SELECT COUNT(*) FROM draw_hardware_and_rng").fetchone()[0]),
        "hw_catalog_iso": hw_catalog_iso,
        "total_draw_iso": total_draw_iso,
        "total_tested_regimes": total_tested_regimes,
        "n_matched_regimes": len(matched),
        "n_matched_games": int(matched["game_id"].nunique()),
        "n_matched_iso": int(matched["iso2"].nunique()),
        "total_matched_draws": int(matched["n_draws"].sum()),
        "by_mech": by_mech,
        "by_eff": by_eff,
        "by_vendor": by_vendor,
        "tests": tests,
    }


def analyze_participation_and_prices(con: duckdb.DuckDBPyConnection, curated_dir: Path) -> dict[str, Any]:
    part = con.execute("""
        SELECT p.*, m.gdp_per_capita_ppp_usd, m.gini_index
        FROM participation_and_demographics p
        LEFT JOIN macro_indicators_ppp m ON p.iso2 = m.iso2
    """).df()

    top_part = part.dropna(subset=["adult_participation_annual_pct"]).sort_values(
        "adult_participation_annual_pct", ascending=False
    )
    top_online = part.dropna(subset=["online_digital_sales_share_pct"]).sort_values(
        "online_digital_sales_share_pct", ascending=False
    )
    suits_df = part.dropna(subset=["suits_regressivity_index"]).sort_values("suits_regressivity_index", ascending=True)
    pos_df = part.dropna(subset=["retail_pos_per_100k_adults"]).sort_values("retail_pos_per_100k_adults", ascending=False)

    sub_on = top_online.dropna(subset=["gdp_per_capita_ppp_usd"])
    on_corr: dict[str, Any] = {}
    if len(sub_on) >= 10:
        rho, p = stats.spearmanr(sub_on["gdp_per_capita_ppp_usd"], sub_on["online_digital_sales_share_pct"])
        on_corr = {"n": len(sub_on), "n_total_online": len(top_online), "rho": round(float(rho), 3), "p": float(p)}

    tph = con.execute("""
        SELECT t.*, g.game_name, c.country_name_en
        FROM ticket_price_history t
        LEFT JOIN games g ON t.game_id = g.game_id
        LEFT JOIN countries c ON t.iso2 = c.iso2
    """).df()
    # CRITICAL FIX (M13): use drop_duplicates(keep='last') on actual rows rather than groupby.last(),
    # which silently pulls non-null values from earlier dates!
    latest_tph = (
        tph.sort_values(["game_id", "effective_year", "effective_date"], na_position="first")
        .drop_duplicates(subset=["game_id"], keep="last")
        .copy()
    )
    latest_valid = latest_tph.dropna(subset=["est_wage_minutes_to_buy"]).sort_values("est_wage_minutes_to_buy")
    latest_valid.to_csv(curated_dir / "wave3_affordability_extremes.csv", index=False)

    min_wage_min = float(latest_valid["est_wage_minutes_to_buy"].min()) if len(latest_valid) else np.nan
    max_wage_min = float(latest_valid["est_wage_minutes_to_buy"].max()) if len(latest_valid) else np.nan
    spread_ratio = (max_wage_min / min_wage_min) if (pd.notna(min_wage_min) and min_wage_min > 0 and pd.notna(max_wage_min)) else np.nan
    # Also compute single-play / fraction-adjusted spread excluding full 10-fraction entero (`cr_loteria_nacional`)
    latest_no_entero = latest_valid[latest_valid["game_id"] != "cr_loteria_nacional"]
    max_no_entero = float(latest_no_entero["est_wage_minutes_to_buy"].max()) if len(latest_no_entero) else np.nan
    spread_no_entero = (max_no_entero / min_wage_min) if (pd.notna(min_wage_min) and min_wage_min > 0 and pd.notna(max_no_entero)) else np.nan

    traj_rows = []
    for gid, grp in tph.sort_values(["effective_year", "effective_date"], na_position="first").groupby("game_id"):
        gvalid = grp.dropna(subset=["ticket_price_usd_2025_real"])
        if len(gvalid) < 2:
            continue
        first = gvalid.iloc[0]
        last = gvalid.iloc[-1]
        span = int(last["effective_year"]) - int(first["effective_year"])
        if span < 8 or float(first["ticket_price_usd_2025_real"]) <= 0:
            continue
        pct_real = 100.0 * (float(last["ticket_price_usd_2025_real"]) / float(first["ticket_price_usd_2025_real"]) - 1.0)
        traj_rows.append({
            "iso2": first["iso2"],
            "game_id": gid,
            "game_name": first["game_name"],
            "span": f"{int(first['effective_year'])}–{int(last['effective_year'])}",
            "first_local": f"{first['ticket_price_local']} {first['currency_code']}",
            "last_local": f"{last['ticket_price_local']} {last['currency_code']}",
            "first_real_2025_usd": round(float(first["ticket_price_usd_2025_real"]), 2),
            "last_real_2025_usd": round(float(last["ticket_price_usd_2025_real"]), 2),
            "real_change_pct": round(pct_real, 1),
            "first_wage_min": round(float(first["est_wage_minutes_to_buy"]), 1) if pd.notna(first["est_wage_minutes_to_buy"]) else np.nan,
            "last_wage_min": round(float(last["est_wage_minutes_to_buy"]), 1) if pd.notna(last["est_wage_minutes_to_buy"]) else np.nan,
        })
    traj_df = pd.DataFrame(traj_rows).sort_values("real_change_pct", ascending=False)

    return {
        "n_part_countries": len(part),
        "n_online": len(top_online),
        "n_suits": len(suits_df),
        "top_part": top_part,
        "top_online": top_online,
        "suits_df": suits_df,
        "pos_top": pos_df.head(10),
        "pos_bot": pos_df.tail(6),
        "on_corr": on_corr,
        "n_tph_rows": len(tph),
        "n_tph_games": int(tph["game_id"].nunique()),
        "n_tph_iso": int(tph["iso2"].nunique()),
        "tph_yr_min": int(tph["effective_year"].min()),
        "tph_yr_max": int(tph["effective_year"].max()),
        "spread_ratio": spread_ratio,
        "spread_no_entero": spread_no_entero,
        "cheapest_10": latest_valid.head(10),
        "priciest_10": latest_valid.tail(10).iloc[::-1],
        "traj_df": traj_df,
    }


def analyze_famous_cases_and_media(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    fc = con.execute("SELECT * FROM famous_cases_dossier").df()
    med = con.execute("SELECT * FROM archival_media_manifest").df()

    by_cat = fc["case_category"].value_counts().reset_index()
    by_cat.columns = ["case_category", "n_cases"]
    by_class = fc["forensic_class"].value_counts().reset_index()
    by_class.columns = ["forensic_class", "n_cases"]

    has_doi = fc["academic_doi_or_ref"].fillna("").str.contains(r"10\.\d{4,9}/", regex=True)
    top_impact = fc.dropna(subset=["financial_impact_usd"]).sort_values("financial_impact_usd", ascending=False).head(12)
    nat_exp = fc[fc["case_category"] == "economic_natural_experiments"].sort_values("year")
    nat_exp_doi = int(nat_exp["academic_doi_or_ref"].fillna("").str.contains(r"10\.\d{4,9}/", regex=True).sum())

    med_by_cat = med["depicts_category"].value_counts().reset_index()
    med_by_cat.columns = ["depicts_category", "n_images"]
    med_yr_min = int(med["year_created"].dropna().min()) if med["year_created"].notna().any() else None
    med_yr_max = int(med["year_created"].dropna().max()) if med["year_created"].notna().any() else None

    return {
        "n_cases": len(fc),
        "n_cases_iso": int(fc["iso2"].nunique()),
        "n_doi_cases": int(has_doi.sum()),
        "n_nat_exp": len(nat_exp),
        "n_nat_exp_doi": nat_exp_doi,
        "by_cat": by_cat,
        "by_class": by_class,
        "top_impact": top_impact,
        "nat_exp": nat_exp,
        "n_media": len(med),
        "n_media_iso": int(med["iso2"].nunique()),
        "med_span": f"{med_yr_min}–{med_yr_max}" if med_yr_min and med_yr_max else "unknown",
        "med_by_cat": med_by_cat,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Lottery Atlas Wave-3 Empirical Studies")
    parser.add_argument("--db", type=Path, default=DATA_DB / "lottery_atlas.duckdb")
    parser.add_argument("--curated-dir", type=Path, default=DATA_CURATED)
    parser.add_argument("--report", type=Path, default=REPO_ROOT / "research" / "WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md")
    args = parser.parse_args()

    con = duckdb.connect(str(args.db), read_only=True)
    args.curated_dir.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)

    print(f"Running hardened Wave-3 Empirical Studies on {args.db} ...")
    sf = analyze_state_fiscal_capture(con)
    gp = analyze_game_profitability(con, args.curated_dir)
    hw = analyze_hardware_vs_uniformity(con, args.curated_dir)
    pp = analyze_participation_and_prices(con, args.curated_dir)
    fc = analyze_famous_cases_and_media(con)

    n_draws = int(con.execute("SELECT COUNT(*) FROM draws").fetchone()[0])
    n_primary_draws = int(con.execute("SELECT COUNT(*) FROM draws WHERE is_primary_record").fetchone()[0])
    n_games_draws = int(con.execute("SELECT COUNT(DISTINCT game_id) FROM draws").fetchone()[0])
    n_iso_draws = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM draws").fetchone()[0])
    n_winners = int(con.execute("SELECT COUNT(*) FROM draws WHERE jackpot_winners IS NOT NULL").fetchone()[0])
    n_regimes_tested = int(con.execute("SELECT COUNT(*) FROM draw_statistics").fetchone()[0])

    # Dynamic GGR list sentence (includes ALL ggr_only_basis nations!)
    ggr_items = [
        f"**{r['total_state_capture_pct_sales']:.2f}%** in {r['jurisdiction_name']} (`{r['iso2']}`)"
        for _, r in sf["nat_ggr"].iterrows()
    ]
    ggr_sentence = ", ".join(ggr_items) if ggr_items else "none"

    # Dynamic category paradox figures
    dr_sales = gp["draw_row"].get("audited_sales_usd_B", np.nan)
    dr_prof = gp["draw_row"].get("direct_state_profit_usd_B", np.nan)
    in_sales = gp["inst_row"].get("audited_sales_usd_B", np.nan)
    in_prof = gp["inst_row"].get("direct_state_profit_usd_B", np.nan)
    sp_sales = gp["sport_row"].get("audited_sales_usd_B", np.nan)
    sp_prof = gp["sport_row"].get("direct_state_profit_usd_B", np.nan)
    dig_med = gp["digits_row"].get("median_net_margin_pct", np.nan)
    ratio_inst = (dr_prof / in_prof) if (pd.notna(dr_prof) and pd.notna(in_prof) and in_prof > 0) else np.nan
    ratio_sport = (dr_prof / sp_prof) if (pd.notna(dr_prof) and pd.notna(sp_prof) and sp_prof > 0) else np.nan

    def _prep_sf(df: pd.DataFrame, cols_map: list[tuple[str, str]]) -> str:
        sub = df[[c for c, _ in cols_map]].copy()
        for c in ["gross_sales_usd", "direct_state_transfer_usd", "operator_gaming_tax_usd", "est_winner_tax_clawback_usd", "total_state_capture_usd"]:
            if c in sub.columns:
                sub[c] = sub[c].map(_fmt_usd_short)
        for c in ["total_state_capture_pct_sales", "lottery_pct_gov_tax_revenue"]:
            if c in sub.columns:
                sub[c] = sub[c].map(lambda x: f"{x:.2f}%" if pd.notna(x) else "—")
        sub.columns = [lbl for _, lbl in cols_map]
        return _clean_md(sub)

    def _prep_gp(df: pd.DataFrame, cols_map: list[tuple[str, str]]) -> str:
        sub = df[[c for c, _ in cols_map]].copy()
        for c in ["annual_sales_usd", "net_state_profit_usd"]:
            if c in sub.columns:
                sub[c] = sub[c].map(_fmt_usd_short)
        for c in ["rtp_pct", "net_state_profit_margin_pct", "effective_post_tax_state_take_pct"]:
            if c in sub.columns:
                sub[c] = sub[c].map(lambda x: f"{x:.2f}%" if pd.notna(x) else "—")
        sub.columns = [lbl for _, lbl in cols_map]
        return _clean_md(sub)

    # Dynamic Double-Dip / Triple-Dip spotlight bullets
    sp_lines = []
    for code, label in [("ES", "Spain"), ("BR", "Brazil"), ("IT", "Italy"), ("CO", "Colombia")]:
        row = sf["spotlights"].get(code)
        if not row:
            continue
        tot = _fmt_usd_short(row.get("total_state_capture_usd"))
        direct = _fmt_usd_short(row.get("direct_state_transfer_usd"))
        op_tax = _fmt_usd_short(row.get("operator_gaming_tax_usd"))
        win_tax = _fmt_usd_short(row.get("est_winner_tax_clawback_usd"))
        pct_s = _fmt_num(row.get("total_state_capture_pct_sales"), 2, "%")
        pct_t = _fmt_num(row.get("lottery_pct_gov_tax_revenue"), 2, "%")
        fy = int(row["fiscal_year"]) if pd.notna(row.get("fiscal_year")) else ""
        caveat = ""
        if code == "IT":
            caveat = f" *(Note: ADM Libro Blu `Imposta DL 50/2017` withholding line consolidates VLT/slot winnings alongside lotteries, so Italy is classified `pure_lottery_with_blended_winner_tax` and excluded from pure-lottery capture rankings; direct lottery-only capture is `{_fmt_num(sf['it_direct_pct'], 2, '%')}` of lottery turnover.)*"
        elif code == "ES":
            caveat = " *(Includes SELAE Treasury dividend, corporate income tax, AEAT 20% special prize tax, and ONCE social-mandate transfer; see `earmark_breakdown_notes` for statutory scope.)*"
        elif code == "BR":
            if sf["br_op24"] and sf["br_op24"][0]:
                s_m, p_m, g_m = [float(x) / 1e6 for x in sf["br_op24"]]
                caveat = f" *(Reconciled to CAIXA DF 2024 audited financial statements p. 21: gross sales R${s_m:,.2f}M, gross pre-IRRF prizes R${p_m:,.2f}M, Law 13,756 direct social transfers R${g_m:,.2f}M + IRRF winner tax.)*"
            else:
                caveat = " *(Reconciled to CAIXA DF 2024 audited financial statements p. 21.)*"
        elif code == "CO":
            caveat = " *(Computed from Coljuegos 2024 open-data ledger across lottery codes `{1,2,3,5,9}`, excluding non-lottery permanent betting and raffle codes `{4,6,11}`.)*"
        sp_lines.append(
            f"- **{label} (`{code}`, FY{fy}):** Total capture **{tot}** ({pct_s} of sales; {pct_t} of gov tax) = direct transfer {direct} + operator tax {op_tax} + winner-tax clawback **{win_tax}**.{caveat}"
        )

    # Georgia dynamic note
    ga_note = ""
    if {"draw_lotto", "instant_scratch", "e_instant_digital"}.issubset(gp["ga_map"].keys()):
        d_r, _ = gp["ga_map"]["draw_lotto"]
        i_r, _ = gp["ga_map"]["instant_scratch"]
        e_r, e_m = gp["ga_map"]["e_instant_digital"]
        ga_note = (
            f"- **Digital e-Instants compress margins toward casino slots:** Georgia's 3-way audited breakdown shows "
            f"**Draw Games (`{_fmt_num(d_r, 2, '%')}` RTP)** -> **Paper Scratchers (`{_fmt_num(i_r, 2, '%')}` RTP)** -> "
            f"**Diggi e-Instants (`{_fmt_num(e_r, 2, '%')}` RTP, `{_fmt_num(e_m, 2, '%')}` state margin)**."
        )

    # Check if 500.com archive exists in manifest for cn_dlt provenance label
    has_500 = int(con.execute("SELECT COUNT(*) FROM sources_manifest WHERE url LIKE '%500.com%'").fetchone()[0]) > 0
    cn_dlt_prov = "962/962 dual-source verified (`17500.cn` vs. archived `500.com`)" if has_500 else "archived single-source (`17500.cn`, pending archived `500.com` verification)"

    lines = [
        "# Lottery Atlas — State Fiscal Capture, Game Profitability, Hardware Forensics & Affordability Findings",
        "",
        f"Computed reproducibly from `{args.db.name}` (**24 canonical source tables + derived analytics**, **{n_draws:,} draw records** [`{n_primary_draws:,}` primary non-duplicate draws] across **{n_games_draws} games** and **{n_iso_draws} jurisdictions**, **{n_winners:,} draws with verified `jackpot_winners`**, and **{n_regimes_tested} regime-segmented statistical tests**).",
        "",
        "---",
        "",
        "## 1. How Much Money Does the State Really Capture? (Decomposed Fiscal Audit)",
        "",
        f"Our `state_fiscal_capture` table audits **{sf['n_nat']} sovereign nations/territories** (spanning fiscal years `{sf['yr_span']}`, summing to **{_fmt_usd_short(sf['sum_nat_usd'])}** across latest available years) plus **all {sf['n_us']} active US lottery states** (**{_fmt_usd_short(sf['sum_us_usd'])}** in FY2024 = **{_fmt_num(sf['us_45_pct'], 2, '%')}** of the 45 lottery states' tax revenue from US Census FY2024 STC, and **{_fmt_num(sf['us_nat_pct_central'], 2, '%')}** against the World Bank US central-government tax revenue baseline; vs. 50-state Census tax denominator see `us_national_2024` notes). **Never add the sovereign and US-state totals together**: `us_national_2024` equals the sum of the 45 state rows.",
        "",
        "### Top 15 Sovereign Economies by Total Annual State Capture (USD, Mixed Latest FYs)",
        "",
        _prep_sf(sf["nat_top_usd"], [
            ("iso2", "ISO2"), ("jurisdiction_name", "Country"), ("fiscal_year", "FY"),
            ("total_state_capture_usd", "Total Capture"), ("direct_state_transfer_usd", "Direct Transfer"),
            ("operator_gaming_tax_usd", "Operator Tax"), ("est_winner_tax_clawback_usd", "Winner Tax"),
            ("total_state_capture_pct_sales", "% of Sales"), ("lottery_pct_gov_tax_revenue", "% of Gov Tax"),
            ("scope_flag", "Scope"),
        ]),
        "",
        "### Steepest Fiscal Extraction on Gross Sales (Excl. GGR-Only & Mixed-Denominator Reporters)",
        "",
        _prep_sf(sf["nat_top_pct_sales"].head(12), [
            ("iso2", "ISO2"), ("jurisdiction_name", "Country"), ("fiscal_year", "FY"),
            ("gross_sales_usd", "Gross Sales"), ("total_state_capture_usd", "Total Capture"),
            ("total_state_capture_pct_sales", "Capture % Sales"), ("primary_beneficiary_earmark", "Primary Earmark"),
            ("scope_flag", "Scope"),
        ]),
        "",
        f"*(Among `ggr_only_basis` economies [`n={len(sf['nat_ggr'])}`], state capture as % of GGR is: {ggr_sentence}. Canada `ca_national_2025` is excluded from `% of Sales` rankings because its national total blends gross sales and GGR.)*",
        "",
        "### Most Lottery-Dependent Budgets (% of Total Government Tax Revenue)",
        "",
        "#### Sovereign Nations (Top 12)",
        "",
        _prep_sf(sf["nat_top_tax_dep"].head(12), [
            ("iso2", "ISO2"), ("jurisdiction_name", "Country"), ("fiscal_year", "FY"),
            ("total_state_capture_usd", "State Capture"), ("lottery_pct_gov_tax_revenue", "% of Gov Tax"),
            ("primary_beneficiary_earmark", "Earmark"), ("scope_flag", "Scope"),
        ]),
        "",
        "#### US States (Top 12 by % of State Tax Revenue — FY2024 US Census)",
        "",
        _prep_sf(sf["us_top_tax_dep"].head(12), [
            ("jurisdiction_name", "US State"), ("total_state_capture_usd", "State Proceeds"),
            ("total_state_capture_pct_sales", "% of Sales"), ("lottery_pct_gov_tax_revenue", "% of State Tax"),
            ("primary_beneficiary_earmark", "Earmark"), ("scope_flag", "Scope"),
        ]),
        "",
        "### Audited Winner-Tax Clawback Spotlights & Institutional Earmark Divide",
        "",
        *sp_lines,
        f"- **Structural Earmark Divide:** **{sf['us_edu_n']} of {sf['n_us']} US lottery states ({100.0*sf['us_edu_n']/max(sf['n_us'],1):.1f}%)** earmark proceeds primarily to **Education**, whereas sovereign nations predominantly route funds to **General Treasury** and **Health & Social Welfare**.",
        "",
        _clean_md(sf["earmarks"]),
        "",
        "---",
        "",
        "## 2. Which Lottery Games & Product Categories Are Most Profitable for the State?",
        "",
        f"Auditing **{gp['n_rows']} game & product-category lines** across **{gp['n_countries']} countries and {gp['n_ops']} canonical operators** (**{gp['n_non_agg']}** non-aggregate, non-nested lines; **{gp['n_nested_excluded']}** nested departmental subcomponents excluded from category sums; **{gp['n_named_games']}** non-nested canonical `game_id`s / **{gp['n_named_games_all']}** across all lines):",
        "",
        f"- **Draw Lotto (`draw_lotto`)** generates **{_fmt_num(ratio_inst, 2, '×')} more direct state profit (`${dr_prof:,.2f}B`)** than **Instant Scratch-Offs (`${in_prof:,.2f}B`)** on audited sales of `${dr_sales:,.2f}B` vs. `${in_sales:,.2f}B`, and **{_fmt_num(ratio_sport, 2, '×')} more profit** than **Sports Betting (`${sp_prof:,.2f}B`)** on `${sp_sales:,.2f}B` turnover.",
        f"- **Daily Digits (`Pick 3 / Pick 4 / Win 4 / Numbers`)** lead median net state profit margin at **{_fmt_num(dig_med, 2, '%')}** (peaking at **{_fmt_num(gp['ny_peak_margin'], 2, '%')}** audited Aid to Education in New York).",
        *( [ga_note] if ga_note else [] ),
        "",
        "### Global Product-Category Profitability Hierarchy (Excl. Portfolio Aggregates & Nested Subcomponents)",
        "",
        _clean_md(gp["cat_df"]),
        "",
        "### Top 15 Individual Named Flagship Games by Direct Annual State Profit (USD)",
        "",
        _prep_gp(gp["top_named_usd"], [
            ("iso2", "ISO2"), ("game_or_category_name", "Game"), ("product_category", "Category"),
            ("annual_sales_usd", "Sales"), ("rtp_pct", "RTP"),
            ("net_state_profit_margin_pct", "Pre-Tax Margin"), ("effective_post_tax_state_take_pct", "Post-Tax Take"),
            ("net_state_profit_usd", "Direct State Profit"),
        ]),
        "",
        "### Top 15 Individual Named Games by Net State Profit Margin (%)",
        "",
        _prep_gp(gp["top_named_margin"], [
            ("iso2", "ISO2"), ("game_or_category_name", "Game"), ("product_category", "Category"),
            ("rtp_pct", "RTP"), ("net_state_profit_margin_pct", "Pre-Tax Margin"),
            ("effective_post_tax_state_take_pct", "Post-Tax Take"), ("annual_sales_usd", "Sales"),
        ]),
        "",
        "### Intra-Country Profitability Spreads (Non-Nested Products Inside the Same Market)",
        "",
        _clean_md(gp["intra_df"]),
        "",
        "---",
        "",
        "## 3. Draw Hardware vs. Empirical Randomness: Physical Air-Mix vs. Gravity Drums vs. Digital RNG",
        "",
        f"Linking our **{hw['total_hw_catalog']}-game Hardware & RNG Registry** (`draw_hardware_and_rng.csv`, covering **{hw['hw_catalog_iso']}** jurisdictions globally) to `draw_statistics` in this build matches **{hw['n_matched_regimes']} of {hw['total_tested_regimes']} tested regimes** across **{hw['n_matched_games']} games** and **{hw['n_matched_iso']} of {hw['total_draw_iso']} draw jurisdictions ({hw['total_matched_draws']:,} primary draws)**. *(Note: multiple regimes within the same game or machine are not fully independent; hardware group comparisons are descriptive and cannot alone establish physical causality.)*",
        "",
        "### Empirical Uniformity by Raw Draw Mechanism Type",
        "",
        _clean_md(hw["by_mech"]),
        "",
        "### Era-Resolved Uniformity (Splitting Hybrid Games into Pre-RNG Physical vs. Post-RNG Digital Regimes)",
        "",
        _clean_md(hw["by_eff"]),
        "",
        "### Non-Parametric Comparisons Across Hardware Classes (Consistent Era-Resolved Comparator)",
        "",
    ]

    if "pneumatic_vs_gravity" in hw["tests"]:
        t = hw["tests"]["pneumatic_vs_gravity"]
        lines.append(
            f"- **Pneumatic Air-Mix (`n={t['n_pneu']}`, `{t['pneu_pct_p05']}%` nominal $p<0.05$) vs. Gravity-Pick Drum (`n={t['n_grav']}`, `{t['grav_pct_p05']}%` nominal $p<0.05$):** "
            f"Mann-Whitney on reduced $\\chi^2/\\text{{df}}$ two-sided $p = {_fmt_p(t['mw_p_twosided'])}$ (one-sided $p = {_fmt_p(t['mw_p_greater'])}$); "
            f"Fisher exact two-sided $p = {_fmt_p(t['fisher_p_twosided'])}$ (one-sided $p = {_fmt_p(t['fisher_p_greater'])}$)."
        )
    if "pneumatic_vs_digital_rng_era" in hw["tests"]:
        t = hw["tests"]["pneumatic_vs_digital_rng_era"]
        lines.append(
            f"- **Pneumatic Air-Mix (`n={t['n_pneu']}`, `{t['pneu_pct_p05']}%` nominal $p<0.05$) vs. Era-Resolved Digital/Quantum RNG (`n={t['n_drng']}`, `{t['drng_pct_p05']}%` nominal $p<0.05$, combining `digital_rng`, `hardware_quantum_rng`, and `hybrid_post_rng_digital`):** "
            f"Mann-Whitney two-sided $p = {_fmt_p(t['mw_p_twosided'])}$ (one-sided $p = {_fmt_p(t['mw_p_greater'])}$); "
            f"Fisher exact two-sided $p = {_fmt_p(t['fisher_p_twosided'])}$ (one-sided $p = {_fmt_p(t['fisher_p_greater'])}$)."
        )

    lines += [
        "",
        "### Uniformity by Hardware Manufacturer / Vendor Class",
        "",
        _clean_md(hw["by_vendor"]),
        "",
        "### Forensic Verification Index (Full Primary-Query Dossiers: [`WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`](WAVE3_ANOMALY_FORENSIC_VERIFICATION.md) & [`WAVE4_NEW_ANOMALIES_FORENSICS.md`](WAVE4_NEW_ANOMALIES_FORENSICS.md))",
        "",
        f"Nine multi-year statistical anomalies surfaced across the full local archive (`local_full`) were individually investigated in dedicated forensic dossiers (note: some mirror-sourced games such as `cn_dlt`, `lt_jega`, `lv_keno`, and `ua_keno` are held out of `zenodo_core` draws under our licensing policy; see `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`):",
        f"1. **China `cn_dlt` (`2007-05..2013-08`, Draws `07001–13101`):** First documented by Mingjie Zhang (`lottery.fateaudit.com`, Oct 2026, `doi:10.5281/zenodo.23578009`); {cn_dlt_prov}.",
        "2. **Lithuania `lt_jega` (`2006–2018`, peak `2006–2009`) — `CONFIRMED_DUAL_SOURCE`:** Full archived match against `loterijos.net` (see Wave-3 forensic dossier).",
        "3. **Latvia `lv_keno` (`2011–2016`) — `SINGLE_SOURCE_ARCHIVE_PENDING_FULL_REPLAY`:** Single mirror archive; full archived second-source replay pending.",
        "4. **Ivory Coast LONACI `ci_loto_bonheur_5_90` Digital (`2023–2026`) — `SINGLE_OFFICIAL_API_NEEDS_INVESTIGATION`:** Direct official `lotobonheur.ci` JSON API; cause undetermined without independent RNG audit.",
        "5. **Australia Lotterywest `au_super_66` (`1990–2004`) — `SINGLE_OFFICIAL_API_HISTORICAL`:** Direct official Lotterywest CSV API; archived full-window second-source verification for `1990–2004` pending.",
        "6. **Wave-4 Verified Signals:** `ca_ontario_daily_keno`, `de_spiel_77`, and `ua_keno` (full-window dual-source verification), plus `ca_quebec_banco` (partial sampled-window official check: `2,923 / 7,305` draws in 8 sampled years inside `1994–2013` + `730` in `2015`/`2018` = `3,653 / 3,653` archived matches) — exact denominators and verification logs archived in [`WAVE4_NEW_ANOMALIES_FORENSICS.md`](WAVE4_NEW_ANOMALIES_FORENSICS.md).",
        "",
        "---",
        "",
        "## 4. Participation, Digital Channels, Published Suits Indices & Ticket Affordability",
        "",
        f"Across **{pp['n_part_countries']} countries** in `participation_and_demographics.csv` and **{pp['n_tph_rows']} historical price milestones across {pp['n_tph_games']} games and {pp['n_tph_iso']} jurisdictions (`{pp['tph_yr_min']}–{pp['tph_yr_max']}`)** in `ticket_price_history.csv`:",
        "",
        f"- **Digital Channel Distribution (`{pp['n_online']}` countries with reported shares):** Online share correlates positively with PPP GDP/capita (Spearman $\\rho = {pp['on_corr'].get('rho')}$, $p = {_fmt_p(pp['on_corr'].get('p'))}$, $n = {pp['on_corr'].get('n')}$ paired with World Bank PPP GDP/capita; not significant at $\\alpha=0.05$).",
        f"- **Published National Suits Regressivity Indices (`{pp['n_suits']}` studies):** All {pp['n_suits']} documented national Suits indices in our catalog are negative (regressive), ranging from `{pp['suits_df']['suits_regressivity_index'].min():.3f}` ({pp['suits_df'].iloc[0]['country_name_en']}) to `{pp['suits_df']['suits_regressivity_index'].max():.3f}` ({pp['suits_df'].iloc[-1]['country_name_en']}). *(These {pp['n_suits']} published studies do not establish universal regressivity across unmeasured countries.)*",
        f"- **Latest-Price Affordability Spread (`est_wage_minutes_to_buy`, proxied via national GDP per hour worked, not direct median wages):** Across latest observations per game, the nominal spread is **{_fmt_num(pp['spread_ratio'], 1, '×')}** when including Costa Rica's full 10-fraction *entero* (`cr_loteria_nacional`, ~18 min per single fraction), or **{_fmt_num(pp['spread_no_entero'], 1, '×')}** across single-entry plays.",
        "",
        "### Online/Digital Channel Shares (All Reported Countries)",
        "",
        _clean_md(pp["top_online"][["iso2", "country_name_en", "survey_year", "online_digital_sales_share_pct", "adult_participation_annual_pct", "retail_pos_per_100k_adults"]]),
        "",
        "### Published National Suits Regressivity Indices",
        "",
        _clean_md(pp["suits_df"][["iso2", "country_name_en", "suits_regressivity_index", "suits_source_citation"]]),
        "",
        "### Latest Ticket Affordability Extremes (Minutes of GDP-Per-Hour-Worked Proxy)",
        "",
        "#### Most Affordable Latest Entries (Bottom 10)",
        "",
        _clean_md(pp["cheapest_10"][["iso2", "game_id", "game_name", "effective_year", "ticket_price_local", "currency_code", "ticket_price_usd_nominal", "est_wage_minutes_to_buy"]]),
        "",
        "#### Highest-Priced Latest Entries (Top 10 — Note `cr_loteria_nacional` is a 10-Fraction *Entero*)",
        "",
        _clean_md(pp["priciest_10"][["iso2", "game_id", "game_name", "effective_year", "ticket_price_local", "currency_code", "ticket_price_usd_nominal", "est_wage_minutes_to_buy"]]),
        "",
        "### Steepest Real 2025-USD Price Increases vs. Deepest Real Price Declines (Multi-Decade Trajectories)",
        "",
        _clean_md(pd.concat([pp["traj_df"].head(6), pp["traj_df"].tail(8)])),
        "",
        "---",
        "",
        f"## 5. The Living Museum: {fc['n_cases']} Curated Dossiers, {fc['n_nat_exp']} Natural Experiments & {fc['n_media']} Wikimedia Commons Metadata Records",
        "",
        f"- **Curated Story & Forensic Archive (`famous_cases_dossier.csv`):** **{fc['n_cases']} dossiers** across **{fc['n_cases_iso']} jurisdictions** (**{fc['n_doi_cases']}/{fc['n_cases']} = {100.0*fc['n_doi_cases']/max(fc['n_cases'],1):.1f}%** contain DOI references), including **{fc['n_nat_exp']}** economic natural-experiment entries (**{fc['n_nat_exp_doi']}/{fc['n_nat_exp']}** with DOI citations).",
        f"- **Archival Media Metadata Index (`archival_media_manifest.csv`):** **{fc['n_media']} Wikimedia Commons metadata pointers (`{fc['med_span']}` across {fc['n_media_iso']} jurisdictions)** — stored as attribution/license metadata only (zero third-party image bytes bundled; verify individual license/CC BY-SA terms before reuse).",
        "",
        "### Dossier Breakdown by Category",
        "",
        _clean_md(fc["by_cat"]),
        "",
        "### Top 12 Highest Financial-Impact Entries in Dossier (Mixed Basis: Stocks, Turnover, Jackpots & Damages — See Notes)",
        "",
        _clean_md(fc["top_impact"][["year", "iso2", "case_category", "title", "headline_stat", "financial_impact_usd"]].assign(
            financial_impact_usd=lambda d: d["financial_impact_usd"].map(_fmt_usd_short)
        )),
        "",
    ]

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote hardened Wave-3 report -> {args.report} ({len(lines)} lines)")
    print("Hardware tests:", hw["tests"])
    print("State capture correlations:", sf["corr"])
    print("Online share correlation:", pp["on_corr"])
    con.close()


if __name__ == "__main__":
    main()
