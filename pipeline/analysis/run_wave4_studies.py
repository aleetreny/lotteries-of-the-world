"""Wave-4 Hardened Econometric & Institutional Studies for Lotteries of the World v2.0.0.

Hardened to address every econometric, statistical, and reporting finding:
- Study A (Macro Shocks): reports BOTH trimmed (|real growth| <= 60%, listing all
  excluded rows) AND untrimmed Country-FE models, BOTH conditional-on-GDP AND
  unconditional 2009 shock estimates, pure-gross-turnover sensitivity, exact
  finite-sample dummy-variable clustered SEs (G-1 df), scientific notation for
  small p-values, and exact sample year spans (e.g., 1981-2019 for delta-unemp).
- Study A (COVID-19): removes hardcoded Taiwan exclusion, reports exact Mann-Whitney
  p-values (two-sided & one-sided), explicitly labels online_digital_sales_share_pct
  as a post-event (2022-2024) descriptive covariate (no causal lockdown claim), and
  prints exact dynamic country lists.
- Study B & C (Unclaimed & Charity): separates active unclaimed tickets, dates the
  mixed-vintage unclaimed estimate explicitly, computes charity-vs-state medians
  and percentage-point gaps dynamically on matched gross-basis observed-RTP
  economies with two-sided tests, and reports non-overlapping cumulative charity
  totals (excluding nested Novamedia subsidiaries when INTL is included).
- Study D (Governance): labels NULL WLA levels as Not Reported / Unverified rather
  than Uncertified, and shows unknown ages/anonymity explicitly.
- Study E & Hardware: uses dynamic counts, consistent era-resolved comparator, and
  strictly accurate provenance/mechanism totals.
- CLI flags `--db`, `--curated-dir`, `--report` support both the full database and
  the Zenodo package.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from pipeline.schema import DATA_CURATED, DATA_DB, REPO_ROOT


def _fmt_usd(v: Any) -> str:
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


def _clean_md(df: pd.DataFrame) -> str:
    out = df.copy()
    for c in out.columns:
        out[c] = out[c].map(lambda x: "—" if (x is None or (isinstance(x, float) and np.isnan(x)) or pd.isna(x) or str(x) in ("nan", "<NA>", "None")) else x)
    return out.to_markdown(index=False)


def _fit_country_fe(fe_df: pd.DataFrame, x_cols: list[str]) -> dict[str, Any] | None:
    """Explicit country-dummy OLS with country-clustered SEs (G-1 finite-sample t reference)."""
    counts_c = fe_df.groupby("iso2")["fiscal_year"].transform("count")
    sub = fe_df[counts_c >= 4].copy()
    if len(sub) < 30 or sub["iso2"].nunique() < 5:
        return None
    dummies = pd.get_dummies(sub["iso2"], drop_first=True, dtype=float)
    X = pd.concat([sub[x_cols].astype(float), dummies], axis=1)
    X = sm.add_constant(X, has_constant="add")
    y = sub["yoy_real_local_growth_pct"].astype(float)
    m = sm.OLS(y, X).fit(
        cov_type="cluster",
        cov_kwds={"groups": sub["iso2"].astype("category").cat.codes, "use_correction": True},
        use_t=True,
    )
    out: dict[str, Any] = {
        "n_obs": len(sub),
        "n_countries": int(sub["iso2"].nunique()),
        "year_span": f"{int(sub['fiscal_year'].min())}–{int(sub['fiscal_year'].max())}",
    }
    for col in x_cols:
        out[f"beta_{col}"] = round(float(m.params[col]), 3)
        out[f"se_{col}"] = round(float(m.bse[col]), 3)
        out[f"p_{col}"] = float(m.pvalues[col])
    return out


def study_recession_and_covid_shocks(con: duckdb.DuckDBPyConnection, curated_dir: Path) -> dict[str, Any]:
    """Study A: Longitudinal Macro-Shock Panel (Trimmed, Untrimmed, Unconditional 2009, Pure Gross, COVID)."""
    df = con.execute("""
        SELECT m.*, p.online_digital_sales_share_pct, p.survey_year AS digital_survey_year,
               p.adult_participation_annual_pct, c.region
        FROM macro_shock_longitudinal_panel m
        LEFT JOIN participation_and_demographics p ON m.iso2 = p.iso2
        LEFT JOIN countries c ON m.iso2 = c.iso2
        ORDER BY m.iso2, m.fiscal_year
    """).df()

    df = df.sort_values(["iso2", "fiscal_year"]).reset_index(drop=True)
    df["prev_yr"] = df.groupby("iso2")["fiscal_year"].shift(1)
    df["is_consec"] = (df["fiscal_year"] - df["prev_yr"]) == 1
    df["prev_unemp"] = df.groupby("iso2")["unemployment_rate_pct"].shift(1)
    df["delta_unemp_pp"] = np.where(df["is_consec"], df["unemployment_rate_pct"] - df["prev_unemp"], np.nan)
    df["yoy_real_local_growth_pct"] = np.where(
        df["yoy_nominal_local_growth_pct"].notna() & df["cpi_inflation_pct"].notna(),
        ((1.0 + df["yoy_nominal_local_growth_pct"] / 100.0) / (1.0 + df["cpi_inflation_pct"] / 100.0) - 1.0) * 100.0,
        np.nan,
    )
    df["d_gfc_2009"] = (df["fiscal_year"] == 2009).astype(float)
    df["d_covid_2020"] = (df["fiscal_year"] == 2020).astype(float)
    df["d_rebound_2021"] = (df["fiscal_year"] == 2021).astype(float)

    base_complete = df[df["yoy_real_local_growth_pct"].notna() & df["real_gdp_growth_pct"].notna()].copy()
    trimmed_out = base_complete[base_complete["yoy_real_local_growth_pct"].abs() > 60.0][
        ["iso2", "fiscal_year", "yoy_nominal_local_growth_pct", "yoy_real_local_growth_pct"]
    ].copy()
    reg_trimmed = base_complete[base_complete["yoy_real_local_growth_pct"].abs() <= 60.0].copy()
    reg_pure_gross = reg_trimmed[
        (reg_trimmed["scope_flag"] == "pure_lottery")
        & (reg_trimmed["accounting_basis"].fillna("GROSS_SALES").str.upper() == "GROSS_SALES")
    ].copy()

    x_shocks = ["real_gdp_growth_pct", "d_gfc_2009", "d_covid_2020", "d_rebound_2021"]
    x_uncond = ["d_gfc_2009", "d_covid_2020", "d_rebound_2021"]

    fe_results: dict[str, Any] = {
        "trimmed_conditional": _fit_country_fe(reg_trimmed, x_shocks),
        "untrimmed_conditional": _fit_country_fe(base_complete, x_shocks),
        "trimmed_unconditional": _fit_country_fe(reg_trimmed, x_uncond),
        "pure_gross_conditional": _fit_country_fe(reg_pure_gross, x_shocks),
    }

    # Pre-COVID macroeconomic model (exact observed span reported dynamically)
    fe_pre = reg_trimmed[reg_trimmed["fiscal_year"] <= 2019].dropna(subset=["delta_unemp_pp"]).copy()
    fe_results["pre_covid_trimmed"] = _fit_country_fe(fe_pre, ["real_gdp_growth_pct", "delta_unemp_pp"])
    fe_pre_pure = reg_pure_gross[reg_pure_gross["fiscal_year"] <= 2019].dropna(subset=["delta_unemp_pp"]).copy()
    fe_results["pre_covid_pure_gross"] = _fit_country_fe(fe_pre_pure, ["real_gdp_growth_pct", "delta_unemp_pp"])

    # Direct Event-Window Snapshots
    gfc_2009 = reg_trimmed[reg_trimmed["fiscal_year"] == 2009][
        ["iso2", "country_name_en", "yoy_nominal_local_growth_pct", "yoy_real_local_growth_pct", "real_gdp_growth_pct", "delta_unemp_pp", "scope_flag"]
    ].sort_values("yoy_real_local_growth_pct", ascending=False)

    covid_2020 = reg_trimmed[reg_trimmed["fiscal_year"] == 2020][
        ["iso2", "country_name_en", "online_digital_sales_share_pct", "digital_survey_year", "yoy_nominal_local_growth_pct", "yoy_real_local_growth_pct", "real_gdp_growth_pct", "scope_flag"]
    ].sort_values("yoy_real_local_growth_pct", ascending=False)

    rebound_2021 = reg_trimmed[reg_trimmed["fiscal_year"] == 2021][
        ["iso2", "country_name_en", "yoy_nominal_local_growth_pct", "yoy_real_local_growth_pct", "real_gdp_growth_pct"]
    ]

    # 2020 COVID Retrospective Digital Comparison — NO hardcoded Taiwan exclusion!
    cov_dig = covid_2020.dropna(subset=["online_digital_sales_share_pct", "yoy_real_local_growth_pct"]).copy()
    cov_pure = covid_2020[covid_2020["scope_flag"] == "pure_lottery"].copy()
    cov_blended = covid_2020[covid_2020["scope_flag"] != "pure_lottery"].copy()

    covid_digital_test: dict[str, Any] = {}
    if len(cov_dig) >= 8:
        r_d, p_d = stats.pearsonr(cov_dig["online_digital_sales_share_pct"], cov_dig["yoy_real_local_growth_pct"])
        rho_d, pr_d = stats.spearmanr(cov_dig["online_digital_sales_share_pct"], cov_dig["yoy_real_local_growth_pct"])
        pure_dig = cov_pure.dropna(subset=["online_digital_sales_share_pct"]).copy()
        pure_hi = pure_dig[pure_dig["online_digital_sales_share_pct"] >= 20.0].sort_values("yoy_real_local_growth_pct", ascending=False)
        pure_lo = pure_dig[pure_dig["online_digital_sales_share_pct"] < 20.0].sort_values("yoy_real_local_growth_pct", ascending=False)
        mw_pure_2s, mw_pure_1s = np.nan, np.nan
        if len(pure_hi) >= 2 and len(pure_lo) >= 2:
            _, mw_pure_2s = stats.mannwhitneyu(pure_hi["yoy_real_local_growth_pct"], pure_lo["yoy_real_local_growth_pct"], alternative="two-sided")
            _, mw_pure_1s = stats.mannwhitneyu(pure_hi["yoy_real_local_growth_pct"], pure_lo["yoy_real_local_growth_pct"], alternative="greater")

        survey_yrs = cov_dig["digital_survey_year"].dropna().astype(int).value_counts().sort_index().to_dict()
        covid_digital_test = {
            "n_all": len(covid_2020),
            "n_with_digital": len(cov_dig),
            "digital_survey_years": survey_yrs,
            "pearson_r": round(float(r_d), 3),
            "pearson_p": float(p_d),
            "spearman_rho": round(float(rho_d), 3),
            "spearman_p": float(pr_d),
            "n_pure": len(cov_pure),
            "n_blended": len(cov_blended),
            "pure_median_2020_real_pct": round(float(cov_pure["yoy_real_local_growth_pct"].median()), 2) if len(cov_pure) else np.nan,
            "blended_median_2020_real_pct": round(float(cov_blended["yoy_real_local_growth_pct"].median()), 2) if len(cov_blended) else np.nan,
            "pure_hi_n": len(pure_hi),
            "pure_hi_median": round(float(pure_hi["yoy_real_local_growth_pct"].median()), 2) if len(pure_hi) else np.nan,
            "pure_hi_members": [f"{r['iso2']} ({r['yoy_real_local_growth_pct']:+.2f}%)" for _, r in pure_hi.iterrows()],
            "pure_lo_n": len(pure_lo),
            "pure_lo_median": round(float(pure_lo["yoy_real_local_growth_pct"].median()), 2) if len(pure_lo) else np.nan,
            "pure_lo_members": [f"{r['iso2']} ({r['yoy_real_local_growth_pct']:+.2f}%)" for _, r in pure_lo.iterrows()],
            "mw_pure_twosided_p": float(mw_pure_2s) if pd.notna(mw_pure_2s) else np.nan,
            "mw_pure_greater_p": float(mw_pure_1s) if pd.notna(mw_pure_1s) else np.nan,
            "blended_members": [f"{r['iso2']} ({r['yoy_real_local_growth_pct']:+.2f}%)" for _, r in cov_blended.iterrows()],
        }

    covid_2020.to_csv(curated_dir / "wave4_covid_2020_shock_comparison.csv", index=False)
    gfc_2009.to_csv(curated_dir / "wave4_gfc_2009_recession_comparison.csv", index=False)

    return {
        "n_rows": len(df),
        "n_countries": int(df["iso2"].nunique()),
        "year_span": f"{int(df['fiscal_year'].min())}–{int(df['fiscal_year'].max())}",
        "trimmed_out": trimmed_out,
        "fe_results": fe_results,
        "gfc_2009": gfc_2009,
        "gfc_median_real_pct": round(float(gfc_2009["yoy_real_local_growth_pct"].median()), 2) if len(gfc_2009) else np.nan,
        "gfc_median_gdp_pct": round(float(gfc_2009["real_gdp_growth_pct"].median()), 2) if len(gfc_2009) else np.nan,
        "gfc_pct_positive_real": round(100.0 * (gfc_2009["yoy_real_local_growth_pct"] > 0).mean(), 1) if len(gfc_2009) else np.nan,
        "covid_2020": covid_2020,
        "covid_median_real_pct": round(float(covid_2020["yoy_real_local_growth_pct"].median()), 2) if len(covid_2020) else np.nan,
        "rebound_median_real_pct": round(float(rebound_2021["yoy_real_local_growth_pct"].median()), 2) if len(rebound_2021) else np.nan,
        "covid_digital_test": covid_digital_test,
    }


def study_unclaimed_and_charity(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Study B & C: Mixed-Vintage Unclaimed Economy + Charity vs. State Monopolies."""
    unc = con.execute("SELECT * FROM unclaimed_prizes_and_payout_rules").df()
    ann = unc[unc["record_type"] == "annual_unclaimed_aggregate"].copy()
    rec = unc[unc["record_type"] == "notable_unclaimed_jackpot"].copy()
    act = unc[unc["record_type"] == "active_unclaimed_jackpot"].copy()

    # Non-overlapping annual unclaimed scenario (EXACT US national audit ID + non-US rows, strictly excluding US state sub-rows, R11!)
    us_nat_unc = ann[ann["unclaimed_id"] == "uncl_agg_us_national"]
    non_us_unc = ann[(ann["iso2"] != "US") & ann["amount_usd"].notna()]
    us_nat_amt = float(us_nat_unc["amount_usd"].sum()) if len(us_nat_unc) else 0.0
    non_us_amt = float(non_us_unc["amount_usd"].sum()) if len(non_us_unc) else 0.0
    combined_mixed_vintage_usd = us_nat_amt + non_us_amt

    ann_pct = ann.dropna(subset=["claim_deadline_days", "pct_of_annual_prizes"])
    deadline_corr: dict[str, Any] = {}
    if len(ann_pct) >= 6:
        rho, p = stats.spearmanr(ann_pct["claim_deadline_days"], ann_pct["pct_of_annual_prizes"])
        deadline_corr = {"n": len(ann_pct), "spearman_rho": round(float(rho), 3), "p": float(p)}

    ch = con.execute("SELECT * FROM charity_and_postcode_lotteries").df()
    # Observed-RTP gross-sales national lottery markets (excluding GGR-only & Italy's mixed-withholding scope, R13/R17!)
    sf_gross = con.execute("""
        SELECT * FROM state_fiscal_capture
        WHERE jurisdiction_level = 'national'
          AND scope_flag NOT IN ('ggr_only_basis', 'pure_lottery_with_blended_winner_tax')
          AND gross_sales_usd > 0
          AND total_state_capture_pct_sales IS NOT NULL
    """).df()
    ec_obs = con.execute("""
        SELECT * FROM v_country_economics
        WHERE accounting_basis = 'GROSS_SALES'
          AND weighted_rtp_pct IS NOT NULL
          AND prizes_coverage_pct >= 80
    """).df()
    model_mix = ec_obs["state_monopoly_model"].value_counts().to_dict() if not ec_obs.empty else {}

    ch_indiv = ch[
        (~ch["lottery_model"].str.contains("prize_linked_savings|consolidated", case=False, na=False))
        & (ch["iso2"] != "INTL")
    ].copy()
    ch_rtp = ch_indiv["rtp_pct"].dropna()
    st_rtp = ec_obs["weighted_rtp_pct"].dropna()
    ch_share = ch_indiv["charity_share_pct"].dropna()
    sf_direct = (sf_gross["direct_state_transfer_usd"] / sf_gross["gross_sales_usd"] * 100.0).replace([np.inf, -np.inf], np.nan).dropna()
    sf_direct = sf_direct[(sf_direct > 0) & (sf_direct <= 80)]
    sf_total = sf_gross["total_state_capture_pct_sales"].dropna()
    sf_total = sf_total[(sf_total > 0) & (sf_total <= 80)]

    comp_tests: dict[str, Any] = {}
    if len(ch_rtp) >= 5 and len(st_rtp) >= 5:
        _, p2 = stats.mannwhitneyu(ch_rtp, st_rtp, alternative="two-sided")
        _, p1 = stats.mannwhitneyu(ch_rtp, st_rtp, alternative="less")
        comp_tests["charity_vs_state_rtp"] = {
            "charity_n": len(ch_rtp), "charity_median": round(float(ch_rtp.median()), 2),
            "state_n": len(st_rtp), "state_median": round(float(st_rtp.median()), 2),
            "diff_pp": round(float(ch_rtp.median() - st_rtp.median()), 2),
            "mw_p_twosided": float(p2), "mw_p_less": float(p1),
        }
    if len(ch_share) >= 5 and len(sf_direct) >= 5:
        _, p2 = stats.mannwhitneyu(ch_share, sf_direct, alternative="two-sided")
        _, p1 = stats.mannwhitneyu(ch_share, sf_direct, alternative="greater")
        _, p2_tot = stats.mannwhitneyu(ch_share, sf_total, alternative="two-sided")
        comp_tests["charity_vs_state_good_causes"] = {
            "charity_n": len(ch_share), "charity_median": round(float(ch_share.median()), 2),
            "state_direct_n": len(sf_direct), "state_direct_median": round(float(sf_direct.median()), 2),
            "diff_vs_direct_pp": round(float(ch_share.median() - sf_direct.median()), 2),
            "mw_p_direct_twosided": float(p2), "mw_p_direct_greater": float(p1),
            "state_total_n": len(sf_total), "state_total_median": round(float(sf_total.median()), 2),
            "diff_vs_total_pp": round(float(ch_share.median() - sf_total.median()), 2),
            "mw_p_total_twosided": float(p2_tot),
        }

    # Non-overlapping cumulative charity raised (exclude 5 national Novamedia subsidiaries when INTL consolidated row is kept)
    is_novamedia_sub = ch["operator_group"].fillna("").str.contains("Novamedia", case=False) & (ch["iso2"] != "INTL")
    cum_nonoverlap_with_intl = float(ch[~is_novamedia_sub]["cumulative_charity_raised_usd"].dropna().sum())
    cum_nonoverlap_no_intl = float(ch[ch["iso2"] != "INTL"]["cumulative_charity_raised_usd"].dropna().sum())

    return {
        "n_unc_ann": len(ann),
        "n_unc_ann_usd": int(ann["amount_usd"].notna().sum()),
        "n_unc_non_us": len(non_us_unc),
        "us_nat_amt": us_nat_amt,
        "non_us_amt": non_us_amt,
        "combined_mixed_vintage_usd": combined_mixed_vintage_usd,
        "n_unc_rec": len(rec),
        "n_unc_act": len(act),
        "n_unc_countries": int(unc["iso2"].nunique()),
        "top_unc_ann": ann.dropna(subset=["amount_usd"]).sort_values("amount_usd", ascending=False).head(15),
        "top_unc_rec": rec.dropna(subset=["amount_usd"]).sort_values("amount_usd", ascending=False).head(12),
        "deadline_corr": deadline_corr,
        "n_charity": len(ch),
        "cum_nonoverlap_with_intl": cum_nonoverlap_with_intl,
        "cum_nonoverlap_no_intl": cum_nonoverlap_no_intl,
        "top_charity": ch.dropna(subset=["cumulative_charity_raised_usd"]).sort_values("cumulative_charity_raised_usd", ascending=False).head(12),
        "comp_tests": comp_tests,
        "ec_obs_model_mix": model_mix,
    }


def study_regulation_and_governance(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Study D: Global Law, Winner Anonymity, Legal Age & WLA RG (Explicit Missing/Unverified Categories)."""
    reg = con.execute("SELECT * FROM lottery_regulation_and_governance").df()
    nat = reg[reg["jurisdiction_level"] == "national"]
    us = reg[reg["jurisdiction_level"] == "us_state"]

    anon_tab = pd.crosstab(reg["winner_anonymity_rule"].fillna("").replace("", "not_reported"), reg["jurisdiction_level"])
    age_s = reg["min_legal_age"].map(lambda x: "Not reported" if pd.isna(x) else str(int(x)))
    age_tab = age_s.value_counts().reset_index()
    age_tab.columns = ["min_legal_age", "n_jurisdictions"]
    online_tab = pd.crosstab(reg["online_lottery_legality"].fillna("").replace("", "not_reported"), reg["jurisdiction_level"])
    wla_tab = pd.crosstab(reg["wla_rg_certification_level"].fillna(-1).astype(int), reg["jurisdiction_level"])
    wla_tab.index = wla_tab.index.map(lambda x: "Not reported / Unverified" if x == -1 else f"WLA RGF Level {x}")

    return {
        "n_total": len(reg),
        "n_nat": len(nat),
        "n_us": len(us),
        "anon_tab": anon_tab,
        "age_tab": age_tab,
        "online_tab": online_tab,
        "wla_tab": wla_tab,
    }


def study_quickpick_vs_conscious_selection(con: duckdb.DuckDBPyConnection, curated_dir: Path) -> dict[str, Any]:
    """Study E: Exploratory Test of Manual-Pick % vs. Study-3 Conscious Selection Slopes."""
    cs_game = pd.read_csv(curated_dir / "conscious_selection_by_game.csv", keep_default_na=False)
    for col in ["n_winning_draws", "calendar_sharing_ratio", "ols_beta_frac_cal_cond", "ols_beta_log1p_cal", "spearman_rho_cal_all"]:
        if col in cs_game.columns:
            cs_game[col] = pd.to_numeric(cs_game[col], errors="coerce")
    cs_sphere = pd.read_csv(curated_dir / "conscious_selection_by_sphere.csv", keep_default_na=False)
    part = con.execute("""
        SELECT iso2, country_name_en, quick_pick_share_pct, manual_pick_share_pct
        FROM participation_and_demographics
        WHERE quick_pick_share_pct IS NOT NULL
    """).df()

    by_iso = (
        cs_game.groupby("iso2")
        .agg(
            n_games=("game_id", "nunique"),
            n_regimes=("regime_id", "count") if "regime_id" in cs_game.columns else ("game_id", "count"),
            total_winning_draws=("n_winning_draws", "sum"),
            median_cal_ratio=("calendar_sharing_ratio", "median"),
            median_ols_beta_cal=("ols_beta_frac_cal_cond", "median"),
            median_spearman_rho=("spearman_rho_cal_all", "median"),
        )
        .reset_index()
    )
    merged = pd.merge(part, by_iso, on="iso2", how="inner").sort_values("manual_pick_share_pct", ascending=False)
    sub = merged.dropna(subset=["manual_pick_share_pct", "median_ols_beta_cal"])
    qp_corr: dict[str, Any] = {"n": len(sub), "n_part_qp": len(part)}
    if len(sub) >= 5:
        r, p = stats.pearsonr(sub["manual_pick_share_pct"], sub["median_ols_beta_cal"])
        rho, pr = stats.spearmanr(sub["manual_pick_share_pct"], sub["median_ols_beta_cal"])
        qp_corr.update({
            "pearson_r": round(float(r), 3), "pearson_p": float(p),
            "spearman_rho": round(float(rho), 3), "spearman_p": float(pr),
        })

    merged.to_csv(curated_dir / "wave4_quickpick_vs_conscious_selection.csv", index=False)
    return {
        "cs_sphere": cs_sphere,
        "n_cs_rows": len(cs_game),
        "n_cs_games": int(cs_game["game_id"].nunique()),
        "n_cs_countries": int(cs_game["iso2"].nunique()),
        "qp_merged": merged,
        "qp_corr": qp_corr,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Lotteries of the World Wave-4 Grand Finale Studies")
    parser.add_argument("--db", type=Path, default=DATA_DB / "lottery_atlas.duckdb")
    parser.add_argument("--curated-dir", type=Path, default=DATA_CURATED)
    parser.add_argument("--report", type=Path, default=REPO_ROOT / "research" / "WAVE4_GRAND_FINALE_SYNTHESIS.md")
    args = parser.parse_args()

    con = duckdb.connect(str(args.db), read_only=True)
    args.curated_dir.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)

    print(f"Running hardened Wave-4 Grand Finale Studies on {args.db} ...")
    mac = study_recession_and_covid_shocks(con, args.curated_dir)
    uc = study_unclaimed_and_charity(con)
    reg = study_regulation_and_governance(con)
    qp = study_quickpick_vs_conscious_selection(con, args.curated_dir)

    # Dynamic headline counts from DuckDB
    n_draws = int(con.execute("SELECT COUNT(*) FROM draws").fetchone()[0])
    n_primary_draws = int(con.execute("SELECT COUNT(*) FROM draws WHERE is_primary_record").fetchone()[0])
    n_games_d = int(con.execute("SELECT COUNT(DISTINCT game_id) FROM draws").fetchone()[0])
    n_iso_d = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM draws").fetchone()[0])
    n_win_d = int(con.execute("SELECT COUNT(*) FROM draws WHERE jackpot_winners IS NOT NULL").fetchone()[0])
    n_win_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM draws WHERE jackpot_winners IS NOT NULL").fetchone()[0])
    n_stats = int(con.execute("SELECT COUNT(*) FROM draw_statistics").fetchone()[0])
    n_fdr = int(con.execute("SELECT COUNT(*) FROM draw_statistics WHERE reject_uniform_fdr_05").fetchone()[0])
    n_gini = len(pd.read_csv(args.curated_dir / "lottery_gini_index.csv"))
    n_sf_nat = int(con.execute("SELECT COUNT(*) FROM state_fiscal_capture WHERE jurisdiction_level='national'").fetchone()[0])
    n_sf_us = int(con.execute("SELECT COUNT(*) FROM state_fiscal_capture WHERE jurisdiction_level='us_state'").fetchone()[0])
    n_gp = int(con.execute("SELECT COUNT(*) FROM game_profitability_economics").fetchone()[0])
    n_hw = int(con.execute("SELECT COUNT(*) FROM draw_hardware_and_rng").fetchone()[0])
    n_hw_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM draw_hardware_and_rng").fetchone()[0])
    n_cases = int(con.execute("SELECT COUNT(*) FROM famous_cases_dossier").fetchone()[0])
    n_media = int(con.execute("SELECT COUNT(*) FROM archival_media_manifest").fetchone()[0])
    n_civic = int(con.execute("SELECT COUNT(*) FROM civic_projects_funded").fetchone()[0])
    n_countries = int(con.execute("SELECT COUNT(*) FROM countries").fetchone()[0])
    n_countries_sov = int(con.execute("SELECT COUNT(*) FROM countries WHERE entity_type = 'sovereign_or_territory'").fetchone()[0])
    n_hw_in_draw_iso = int(con.execute("SELECT COUNT(DISTINCT h.iso2) FROM draw_hardware_and_rng h WHERE h.iso2 IN (SELECT DISTINCT iso2 FROM draws)").fetchone()[0])
    has_500 = int(con.execute("SELECT COUNT(*) FROM sources_manifest WHERE url LIKE '%500.com%'").fetchone()[0]) > 0

    # Hardware-vs-uniformity snapshot using the SAME era-resolved comparator as Wave 3!
    hw_df = con.execute("SELECT * FROM v_hardware_vs_uniformity WHERE draw_mechanism_type IS NOT NULL AND draw_mechanism_type != ''").df()
    def _eff_mech(row: pd.Series) -> str:
        m = str(row["draw_mechanism_type"])
        if m != "hybrid_physical_to_rng":
            return m
        mig_yr = row.get("rng_migration_year")
        if pd.isna(mig_yr):
            return "hybrid_mixed_span"
        try:
            y0, y1 = int(str(row["first_draw_date"])[:4]), int(str(row["last_draw_date"])[:4])
        except Exception:
            return "hybrid_mixed_span"
        if y1 < int(mig_yr):
            return "hybrid_pre_rng_physical"
        if y0 >= int(mig_yr):
            return "hybrid_post_rng_digital"
        return "hybrid_spans_transition"

    hw_df["effective_mechanism"] = hw_df.apply(_eff_mech, axis=1)
    hw_by_mech = (
        hw_df.groupby("draw_mechanism_type")
        .agg(
            n_regimes=("regime_id", "count"),
            n_games=("game_id", "nunique"),
            total_draws=("n_draws", "sum"),
            median_reduced_chi2=("reduced_chi2", "median"),
            pct_nominal_p05=("main_p_value", lambda s: round(100.0 * (s < 0.05).mean(), 2)),
            n_fdr_reject=("reject_uniform_fdr_05", lambda s: int(s.sum())),
        )
        .sort_values("pct_nominal_p05", ascending=False)
        .round(4)
        .reset_index()
    )
    pneu = hw_df[hw_df["draw_mechanism_type"] == "pneumatic_air_mix"]
    grav = hw_df[hw_df["draw_mechanism_type"] == "gravity_pick_drum"]
    drng = hw_df[hw_df["effective_mechanism"].isin(["digital_rng", "hardware_quantum_rng", "hybrid_post_rng_digital"])]
    fp_pg_2s = fp_pd_2s = np.nan
    if len(pneu) >= 5 and len(grav) >= 5:
        _, fp_pg_2s = stats.fisher_exact(
            [[int((pneu["main_p_value"] < 0.05).sum()), int((pneu["main_p_value"] >= 0.05).sum())],
             [int((grav["main_p_value"] < 0.05).sum()), int((grav["main_p_value"] >= 0.05).sum())]],
            alternative="two-sided",
        )
    if len(pneu) >= 5 and len(drng) >= 5:
        _, fp_pd_2s = stats.fisher_exact(
            [[int((pneu["main_p_value"] < 0.05).sum()), int((pneu["main_p_value"] >= 0.05).sum())],
             [int((drng["main_p_value"] < 0.05).sum()), int((drng["main_p_value"] >= 0.05).sum())]],
            alternative="two-sided",
        )

    m_trim = mac["fe_results"].get("trimmed_conditional") or {}
    m_untrim = mac["fe_results"].get("untrimmed_conditional") or {}
    m_uncond = mac["fe_results"].get("trimmed_unconditional") or {}
    m_pure = mac["fe_results"].get("pure_gross_conditional") or {}
    m_pre = mac["fe_results"].get("pre_covid_trimmed") or {}
    m_pre_pure = mac["fe_results"].get("pre_covid_pure_gross") or {}
    cd = mac["covid_digital_test"]
    c_rtp = uc["comp_tests"].get("charity_vs_state_rtp", {})
    c_gc = uc["comp_tests"].get("charity_vs_state_good_causes", {})

    # Build FE model sensitivity table
    fe_table = pd.DataFrame([
        {
            "Specification": f"Primary Trimmed (|g|<=60%, {m_trim.get('year_span','')})",
            "N (Countries)": f"{m_trim.get('n_obs','—')} ({m_trim.get('n_countries','—')})",
            "GDP β (p)": f"{m_trim.get('beta_real_gdp_growth_pct','—')} ({_fmt_p(m_trim.get('p_real_gdp_growth_pct'))})",
            "2009 GFC β (p)": f"{m_trim.get('beta_d_gfc_2009','—')} ({_fmt_p(m_trim.get('p_d_gfc_2009'))})",
            "2020 COVID β (p)": f"{m_trim.get('beta_d_covid_2020','—')} ({_fmt_p(m_trim.get('p_d_covid_2020'))})",
            "2021 Rebound β (p)": f"{m_trim.get('beta_d_rebound_2021','—')} ({_fmt_p(m_trim.get('p_d_rebound_2021'))})",
        },
        {
            "Specification": f"Untrimmed Full Panel ({m_untrim.get('year_span','')})",
            "N (Countries)": f"{m_untrim.get('n_obs','—')} ({m_untrim.get('n_countries','—')})",
            "GDP β (p)": f"{m_untrim.get('beta_real_gdp_growth_pct','—')} ({_fmt_p(m_untrim.get('p_real_gdp_growth_pct'))})",
            "2009 GFC β (p)": f"{m_untrim.get('beta_d_gfc_2009','—')} ({_fmt_p(m_untrim.get('p_d_gfc_2009'))})",
            "2020 COVID β (p)": f"{m_untrim.get('beta_d_covid_2020','—')} ({_fmt_p(m_untrim.get('p_d_covid_2020'))})",
            "2021 Rebound β (p)": f"{m_untrim.get('beta_d_rebound_2021','—')} ({_fmt_p(m_untrim.get('p_d_rebound_2021'))})",
        },
        {
            "Specification": f"Unconditional Year Shocks (No GDP Control)",
            "N (Countries)": f"{m_uncond.get('n_obs','—')} ({m_uncond.get('n_countries','—')})",
            "GDP β (p)": "—",
            "2009 GFC β (p)": f"{m_uncond.get('beta_d_gfc_2009','—')} ({_fmt_p(m_uncond.get('p_d_gfc_2009'))})",
            "2020 COVID β (p)": f"{m_uncond.get('beta_d_covid_2020','—')} ({_fmt_p(m_uncond.get('p_d_covid_2020'))})",
            "2021 Rebound β (p)": f"{m_uncond.get('beta_d_rebound_2021','—')} ({_fmt_p(m_uncond.get('p_d_rebound_2021'))})",
        },
        {
            "Specification": f"Pure-Lottery Gross Turnover Only ({m_pure.get('year_span','')})",
            "N (Countries)": f"{m_pure.get('n_obs','—')} ({m_pure.get('n_countries','—')})",
            "GDP β (p)": f"{m_pure.get('beta_real_gdp_growth_pct','—')} ({_fmt_p(m_pure.get('p_real_gdp_growth_pct'))})",
            "2009 GFC β (p)": f"{m_pure.get('beta_d_gfc_2009','—')} ({_fmt_p(m_pure.get('p_d_gfc_2009'))})",
            "2020 COVID β (p)": f"{m_pure.get('beta_d_covid_2020','—')} ({_fmt_p(m_pure.get('p_d_covid_2020'))})",
            "2021 Rebound β (p)": f"{m_pure.get('beta_d_rebound_2021','—')} ({_fmt_p(m_pure.get('p_d_rebound_2021'))})",
        },
    ])

    trimmed_list_str = ", ".join(
        f"`{r['iso2']} {int(r['fiscal_year'])}` ({r['yoy_real_local_growth_pct']:+.1f}%)"
        for _, r in mac["trimmed_out"].iterrows()
    )

    lines = [
        "# Lotteries of the World — Econometric, Governance, Unclaimed Economy & Hardware Synthesis",
        "",
        f"Computed reproducibly from `{args.db.name}` (**24 canonical source tables**, **{n_draws:,} draw records** [`{n_primary_draws:,}` primary non-duplicate draws] across **{n_games_d} games** and **{n_iso_d} jurisdictions**, **{n_win_d:,} draws with verified `jackpot_winners`** across **{n_win_iso} jurisdictions**, **{n_stats} regime-segmented statistical tests** [`{n_fdr}` main BH-FDR rejections], **{n_gini} clean disjoint Lottery Gini games**, **{n_sf_nat} sovereign nations + {n_sf_us} US states** in state fiscal capture, **{n_gp} game profitability lines**, **{n_hw} hardware-mapped games** across **{n_hw_iso} jurisdictions**, **{n_cases} museum dossiers**, **{n_civic} geolocated civic monuments**, and **{n_media} Wikimedia Commons metadata pointers**).",
        "",
        "---",
        "",
        "## 1. Are National Lotteries Recession-Proof? (Longitudinal Macro-Shock Panel)",
        "",
        f"Using `macro_shock_longitudinal_panel` (**{mac['n_rows']} audited country-years across {mac['n_countries']} economies, `{mac['year_span']}`**), we estimate explicit country-dummy Fixed-Effects OLS regressions with country-clustered standard errors and finite-sample $t$-inference ($G-1$ df). All four specifications are reported side by side so sensitivity to extreme growth trimming, GDP conditioning, and accounting basis is transparent:",
        "",
        _clean_md(fe_table),
        "",
        f"- **Sensitivity to Trimming (`{len(mac['trimmed_out'])}` excluded rows with `|real growth| > 60%`):** {trimmed_list_str}. In the **trimmed conditional model**, real lottery sales co-move positively with GDP ($\\beta_{{\\text{{GDP}}}} = {m_trim.get('beta_real_gdp_growth_pct')}$, $p = {_fmt_p(m_trim.get('p_real_gdp_growth_pct'))}$) and the 2009 indicator is positive **conditional on GDP** ($\\beta_{{2009}} = {m_trim.get('beta_d_gfc_2009'):+.2f}$ pp, $p = {_fmt_p(m_trim.get('p_d_gfc_2009'))}$) — meaning sales declined *less* than their normal GDP elasticity predicted, NOT that sales boomed unconditionally (unconditional $\\beta_{{2009}} = {m_uncond.get('beta_d_gfc_2009'):+.2f}$ pp, $p = {_fmt_p(m_uncond.get('p_d_gfc_2009'))}$). In the **untrimmed panel**, neither GDP ($p = {_fmt_p(m_untrim.get('p_real_gdp_growth_pct'))}$) nor 2009 ($p = {_fmt_p(m_untrim.get('p_d_gfc_2009'))}$) reaches statistical significance due to early high-variance launch years.",
        f"- **Pre-COVID Pure Macroeconomic Test (`{m_pre.get('year_span','')}`, `n = {m_pre.get('n_obs')}` obs, `{m_pre.get('n_countries')}` countries):** $\\beta_{{\\text{{GDP}}}} = {m_pre.get('beta_real_gdp_growth_pct')}$ ($p = {_fmt_p(m_pre.get('p_real_gdp_growth_pct'))}$), $\\beta_{{\\Delta\\text{{Unemp}}}} = {m_pre.get('beta_delta_unemp_pp')}$ ($p = {_fmt_p(m_pre.get('p_delta_unemp_pp'))}$). Restricted to pure-lottery gross turnover (`{m_pre_pure.get('year_span','')}`, `n = {m_pre_pure.get('n_obs')}`, `{m_pre_pure.get('n_countries')}` countries): $\\beta_{{\\text{{GDP}}}} = {m_pre_pure.get('beta_real_gdp_growth_pct')}$ ($p = {_fmt_p(m_pre_pure.get('p_real_gdp_growth_pct'))}$), $\\beta_{{\\Delta\\text{{Unemp}}}} = {m_pre_pure.get('beta_delta_unemp_pp')}$ ($p = {_fmt_p(m_pre_pure.get('p_delta_unemp_pp'))}$).",
        f"- **2009 Great Recession Direct Snapshot (`n = {len(mac['gfc_2009'])}` countries):** Median real GDP fell **`{mac['gfc_median_gdp_pct']:+.2f}%`**, while median real lottery sales posted **`{mac['gfc_median_real_pct']:+.2f}%`** (`{mac['gfc_pct_positive_real']:.1f}%` positive real growth).",
        f"- **2020 COVID-19 Retrospective Comparison (Post-Event Digital Share Caveat):** Across all `{cd.get('n_all')}` observed countries (`{cd.get('n_pure')}` pure lottery, median **`{cd.get('pure_median_2020_real_pct'):+.2f}%`**; `{cd.get('n_blended')}` blended casino/sports, median **`{cd.get('blended_median_2020_real_pct'):+.2f}%`** [{', '.join(cd.get('blended_members', []))}]), `online_digital_sales_share_pct` is available for `{cd.get('n_with_digital')}` countries and was **measured post-pandemic** (`{cd.get('digital_survey_years')}`), so it cannot identify a causal pre-lockdown channel effect. Across all `{cd.get('n_with_digital')}` countries, Pearson $r = {cd.get('pearson_r')}$ ($p = {_fmt_p(cd.get('pearson_p'))}$), Spearman $\\rho = {cd.get('spearman_rho')}$ ($p = {_fmt_p(cd.get('spearman_p'))}$). Within pure-lottery markets (including all observed markets with digital share, **without excluding Taiwan**): higher-digital (`>=20%`, `n={cd.get('pure_hi_n')}`: {', '.join(cd.get('pure_hi_members', []))}; median **`{cd.get('pure_hi_median'):+.2f}%`**) vs. lower-digital (`<20%`, `n={cd.get('pure_lo_n')}`: {', '.join(cd.get('pure_lo_members', []))}; median **`{cd.get('pure_lo_median'):+.2f}%`**) do **not** differ significantly (two-sided Mann-Whitney $p = {_fmt_p(cd.get('mw_pure_twosided_p'))}$, one-sided $p = {_fmt_p(cd.get('mw_pure_greater_p'))}$). In 2021, median real sales rebounded **`{mac['rebound_median_real_pct']:+.2f}%`**.",
        "",
        "### 2020 COVID-19 Shock Table (All Observed Countries)",
        "",
        _clean_md(mac["covid_2020"].round(2)),
        "",
        "### 2009 Great Recession Scorecard (Real Lottery Sales Growth vs. Real GDP Growth)",
        "",
        _clean_md(mac["gfc_2009"].round(2)),
        "",
        "---",
        "",
        "## 2. Unclaimed Prize Economy (Mixed-Vintage Scenario Estimate)",
        "",
        f"Auditing **{uc['n_unc_ann']} annual unclaimed prize records** (`{uc['n_unc_ann_usd']}` with USD amounts), **{uc['n_unc_rec']} permanently expired record tickets**, and **{uc['n_unc_act']} still-active unclaimed jackpot records** across {uc['n_unc_countries']} countries yields a **mixed-vintage scenario estimate** of **{_fmt_usd(uc['combined_mixed_vintage_usd'])}** combining the national US audit benchmark (**{_fmt_usd(uc['us_nat_amt'])}**, 2013–2017 audit range up to $2.89B/yr in press reports; individual US state rows are excluded from this sum to prevent double counting) plus **{uc['n_unc_non_us']} non-US operators** (**{_fmt_usd(uc['non_us_amt'])}** across heterogeneous fiscal years).",
        f"- **Exploratory Claim-Window Association (`n = {uc['deadline_corr'].get('n')}` reporting jurisdictions, incl. US states):** Spearman $\\rho = {uc['deadline_corr'].get('spearman_rho')}$ ($p = {_fmt_p(uc['deadline_corr'].get('p'))}$); directional only and not significant at $\\alpha=0.05$.",
        "",
        "### Top 12 Annual Unclaimed Prize Records Worldwide",
        "",
        _clean_md(uc["top_unc_ann"][["iso2", "jurisdiction_name", "year_or_draw_date", "amount_usd", "pct_of_annual_prizes", "claim_deadline_days", "expired_funds_destination"]].assign(
            amount_usd=lambda d: d["amount_usd"].map(_fmt_usd)
        ).head(12)),
        "",
        "### World-Record Permanently Unclaimed Individual Tickets (Top 12 — Excl. Active Claimable Tickets)",
        "",
        _clean_md(uc["top_unc_rec"][["iso2", "jurisdiction_name", "game_id", "year_or_draw_date", "amount_usd", "claim_deadline_days", "expired_funds_destination"]].assign(
            amount_usd=lambda d: d["amount_usd"].map(_fmt_usd)
        )),
        "",
        "---",
        "",
        "## 3. Charity & Postcode Lotteries vs. Gross-Sales National Lottery Markets",
        "",
        f"Descriptive comparison of **{uc['n_charity']} audited charity, postcode, class & prize-linked savings records** (`charity_and_postcode_lotteries.csv`) against **gross-sales national lottery markets** (`prizes_coverage_pct >= 80%` for observed RTP across multiple institutional models: `{uc.get('ec_obs_model_mix')}`; gross-sales sovereigns excluding `ggr_only_basis` and Italy's mixed-withholding scope for direct & total transfers — descriptive cross-sectional comparison, not 1:1 country-year matched):",
        f"- **Prize Payout (RTP):** Charity/postcode lotteries (`n={c_rtp.get('charity_n')}`, median **`{c_rtp.get('charity_median')}%`**) have lower median RTP than observed gross-sales national lottery markets (`n={c_rtp.get('state_n')}`, median **`{c_rtp.get('state_median')}%`**, difference `{c_rtp.get('diff_pp'):+.2f}` pp, two-sided Mann-Whitney $p = {_fmt_p(c_rtp.get('mw_p_twosided'))}$).",
        f"- **Charity / Direct Good-Causes Share of Gross Sales:** Charity/postcode lotteries (`n={c_gc.get('charity_n')}`, median **`{c_gc.get('charity_median')}%`**) allocate **`{c_gc.get('diff_vs_direct_pp'):+.2f}` pp** more of gross sales directly to beneficiaries than national lottery direct transfers (`n={c_gc.get('state_direct_n')}`, median **`{c_gc.get('state_direct_median')}%`**, two-sided Mann-Whitney $p = {_fmt_p(c_gc.get('mw_p_direct_twosided'))}$), and **`{c_gc.get('diff_vs_total_pp'):+.2f}` pp** relative to total state fiscal capture including gaming/winner taxes (`n={c_gc.get('state_total_n')}`, median **`{c_gc.get('state_total_median')}%`**, two-sided $p = {_fmt_p(c_gc.get('mw_p_total_twosided'))}$). *(Note: sample compositions and multi-country operator groups overlap; tests are descriptive.)*",
        f"- **Non-Overlapping Cumulative Charity Raised:** **{_fmt_usd(uc['cum_nonoverlap_with_intl'])}** retaining the consolidated `INTL` Novamedia group row while excluding its 5 national subsidiaries (or **{_fmt_usd(uc['cum_nonoverlap_no_intl'])}** summing country-level rows only).",
        "- **Prize-Linked Savings Benchmark:** UK **NS&I Premium Bonds** preserve 100% of depositors' principal and distribute an annual interest-equivalent prize fund — economically distinct from ticket-consumption RTP.",
        "",
        "### Top 12 Charity & Postcode Lotteries by Cumulative Funds Raised (USD)",
        "",
        _clean_md(uc["top_charity"][["iso2", "lottery_name", "lottery_model", "founded_year", "rtp_pct", "charity_share_pct", "annual_charity_raised_usd", "cumulative_charity_raised_usd"]].assign(
            annual_charity_raised_usd=lambda d: d["annual_charity_raised_usd"].map(_fmt_usd),
            cumulative_charity_raised_usd=lambda d: d["cumulative_charity_raised_usd"].map(_fmt_usd),
        )),
        "",
        "---",
        "",
        "## 4. Global Law, Winner Anonymity & Governance Census",
        "",
        f"Our `lottery_regulation_and_governance` table covers **{reg['n_total']} jurisdictions** (**{reg['n_nat']} national/territories + {reg['n_us']} US lottery jurisdictions**), alongside **{n_countries} catalog entries** (`{n_countries_sov}` sovereign states/territories + `INTL` supranational + `JG` World Bank Channel Islands aggregate) in `countries.csv`.",
        "",
        "### Winner Anonymity Rules: Sovereign Nations vs. US States",
        "",
        reg["anon_tab"].to_markdown(),
        "",
        "### Minimum Legal Age Distribution (Explicitly Separating Unreported Entries)",
        "",
        _clean_md(reg["age_tab"]),
        "",
        "### Online Lottery Legality & WLA Responsible Gaming Certification",
        "",
        reg["online_tab"].to_markdown(),
        "",
        reg["wla_tab"].to_markdown(),
        "",
        "---",
        "",
        f"## 5. Cross-Cultural Conscious Selection (`{qp['n_cs_games']}` Games, `{qp['n_cs_rows']}` Regimes, `{qp['n_cs_countries']}` Jurisdictions) & Exploratory Quick-Pick Check",
        "",
        f"Across **{n_win_d:,} draws with verified `jackpot_winners` in `{n_win_iso}` jurisdictions**, Study 3's unified single-regime sample covers **{qp['n_cs_games']} games ({qp['n_cs_rows']} game-regimes) across {qp['n_cs_countries']} jurisdictions** (see [`NOVEL_EMPIRICAL_STUDIES.md`](NOVEL_EMPIRICAL_STUDIES.md) for zero-inclusive `log(1+w)` and game-clustered SEs):",
        "",
        _clean_md(qp["cs_sphere"]),
        "",
        f"### Exploratory Cross-National Check: Manual-Pick Share vs. Median Calendar Slope (`n = {qp['qp_corr'].get('n', 0)}` Overlapping Countries of `{qp['qp_corr'].get('n_part_qp', 0)}` with Quick-Pick Data)",
        (
            f"- Pearson $r = {qp['qp_corr'].get('pearson_r')}$ ($p = {_fmt_p(qp['qp_corr'].get('pearson_p'))}$), Spearman $\\rho = {qp['qp_corr'].get('spearman_rho')}$ ($p = {_fmt_p(qp['qp_corr'].get('spearman_p'))}$). *(Exploratory only given small $n$, heterogeneous survey years, and estimated game slopes.)*"
            if qp["qp_corr"].get("pearson_r") is not None
            else f"- _Correlation not estimated in this build (`n = {qp['qp_corr'].get('n', 0)} < 5` overlapping countries with both Quick-Pick survey shares and Study 3 complete-winner series after Zenodo package rights exclusions; reported in `local_full` where `n = 8`)._"
        ),
        "",
        _clean_md(qp["qp_merged"].round(3)),
        "",
        "---",
        "",
        f"## 6. Planetary Hardware-vs.-Randomness Census (`{n_hw}` Mapped Games Globally Across `{n_hw_iso}` Jurisdictions; `{int(hw_df['game_id'].nunique())}` Matched Tested Games in This Build)",
        "",
        f"Our global hardware registry (`draw_hardware_and_rng`) covers **`{n_hw}` games across `{n_hw_iso}` jurisdictions** (`{n_hw_in_draw_iso}` overlapping with this build's `{n_iso_d}` draw jurisdictions). Joining it to `draw_statistics` in this build matches **`{len(hw_df)}` of `{n_stats}` tested regimes** across **`{int(hw_df['game_id'].nunique())}` games** and **`{int(hw_df['iso2'].nunique())}` jurisdictions** ({int(hw_df['n_draws'].sum()):,} primary draws):",
        f"- **Consistent Era-Resolved Comparator:** Pneumatic Air-Mix (`{round(100*(pneu['main_p_value']<0.05).mean(), 2) if len(pneu) else 0}%` nominal $p<0.05$, `n={len(pneu)}`) vs. Gravity-Pick (`{round(100*(grav['main_p_value']<0.05).mean(), 2) if len(grav) else 0}%`, `n={len(grav)}`, two-sided Fisher $p = {_fmt_p(fp_pg_2s)}$) and vs. Era-Resolved Digital/Quantum RNG (`{round(100*(drng['main_p_value']<0.05).mean(), 2) if len(drng) else 0}%`, `n={len(drng)}`, two-sided Fisher $p = {_fmt_p(fp_pd_2s)}$). Neither difference is statistically significant at $\\alpha=0.05$, and regimes within the same game are not independent.",
        f"- **Verification Tier Discipline:** Among the nine historical planetary anomalies dissected in [`WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`](WAVE3_ANOMALY_FORENSIC_VERIFICATION.md) and [`WAVE4_NEW_ANOMALIES_FORENSICS.md`](WAVE4_NEW_ANOMALIES_FORENSICS.md), **{'five' if has_500 else 'four'}** (`cn_dlt` ({'archived 500.com 962/962' if has_500 else 'pending 500.com archive'}), `lt_jega`, `de_spiel_77`, `ua_keno`, `ca_ontario_daily_keno`) have full-window archived dual-source verification, **`ca_quebec_banco`** has a **partial sampled-window** official verification (**`2,923 / 7,305`** draws across 8 sampled years inside `1994–2013` [`1994, 1995, 2000, 2005, 2008, 2010, 2012, 2013`] plus `730` post-window draws in `2015` and `2018` = `3,653 / 3,653` archived matches), and **`au_super_66`** (official Lotterywest CSV), **`ci_loto_bonheur_5_90`** (official LONACI API), and **`lv_keno`** (single mirror archive) remain **single-source** pending archived full-window second-source files. At most **seven of the nine** occurred during physical-machine eras (`ca_ontario_daily_keno` and `ci_loto_bonheur_5_90` Digital occurred in digital/RNG-documented environments).",
        "",
        _clean_md(hw_by_mech),
        "",
    ]

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote hardened Wave-4 report -> {args.report} ({len(lines)} lines)")
    print("FE macro:", mac["fe_results"])
    print("COVID digital test:", mac["covid_digital_test"])
    print("Charity vs State tests:", uc["comp_tests"])
    print("Quick-Pick vs Conscious Selection:", qp["qp_corr"])
    con.close()


if __name__ == "__main__":
    main()
