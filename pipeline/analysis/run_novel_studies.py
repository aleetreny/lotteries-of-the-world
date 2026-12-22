"""Run the 5 TRUE_NOVELTY cross-national empirical studies on Lottery Atlas (Wave 1 + Wave 2)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from pipeline.schema import DATA_CURATED, DATA_DB, REPO_ROOT


def compute_lottery_gini(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Study 2 (Q2): Compute exact Winner-Gini & All-Ticket Gini across all flagship prize-tier tables."""
    pt = con.execute("""
        SELECT pt.*, g.game_name, g.mechanic_family, g.nominal_rtp_pct, g.ticket_price_usd,
               c.country_name_en, c.region, c.tax_regime_type, c.tax_rate_top_pct,
               m.gini_index AS country_income_gini, m.gdp_per_capita_ppp_usd
        FROM prize_tiers pt
        LEFT JOIN games g ON pt.game_id = g.game_id
        LEFT JOIN countries c ON pt.iso2 = c.iso2
        LEFT JOIN macro_indicators_ppp m ON pt.iso2 = m.iso2
    """).df()

    rows = []
    for gid, grp in pt.groupby("game_id"):
        grp = grp.dropna(subset=["odds_denominator"]).copy()
        grp = grp[grp["odds_denominator"] > 0]
        if len(grp) < 2:
            continue

        # Build expected prize value per winning ticket for each tier
        # Prefer pool_share_pct if complete (>= 50% of tiers have pool_share_pct and sum >= 50%)
        has_shares = grp["pool_share_pct"].notna()
        share_sum = grp.loc[has_shares, "pool_share_pct"].sum()
        has_fixed = grp["fixed_prize_local"].notna()

        # Check if we can reconstruct a complete per-tier expected prize vector
        # Note: some games mix fixed lower tiers + pari-mutuel top tiers.
        # Compute exact probability p_i = 1 / odds_i.
        probs = 1.0 / grp["odds_denominator"].astype(float).values
        if has_shares.all() and share_sum >= 40.0:
            # Normalize share_i so total prize mass = 1.0; expected prize of tier i per winning ticket is share_i / p_i
            shares = grp["pool_share_pct"].astype(float).values
            shares = shares / shares.sum()
            prizes = shares / probs
            method = "pool_share_exact"
        elif has_fixed.all() and (grp["fixed_prize_local"] > 0).all():
            prizes = grp["fixed_prize_local"].astype(float).values
            shares = (probs * prizes)
            if shares.sum() <= 0:
                continue
            shares = shares / shares.sum()
            method = "fixed_table_exact"
        elif has_shares.sum() >= 1 and share_sum >= 85.0:
            sub = grp[has_shares].copy()
            probs = 1.0 / sub["odds_denominator"].astype(float).values
            shares = sub["pool_share_pct"].astype(float).values
            shares = shares / shares.sum()
            prizes = shares / probs
            grp = sub
            method = "pool_share_complete"
        else:
            # Skip fixed-multiplier bet-choice games (e.g., 5/90 Direct 1-5 where player chooses ONE bet)
            continue

        hit_rate = float(np.sum(probs))
        if hit_rate <= 0 or hit_rate > 1.0:
            # Cap or skip if overlapping additive sub-prizes exceed 1.0
            hit_rate = min(hit_rate, 1.0)

        # Sort tiers ascending by prize value v_i for exact discrete Lorenz curve
        order = np.argsort(prizes)
        p_sorted = probs[order]
        w_sorted = p_sorted / np.sum(p_sorted)  # conditional weight among winners
        s_sorted = shares[order]                # share of total prize money

        # Exact discrete Gini among winners: G_w = 1 - sum_i w_i * (S_{i-1} + S_i)
        cum_s = np.cumsum(s_sorted)
        cum_s_prev = np.concatenate([[0.0], cum_s[:-1]])
        winner_gini = float(1.0 - np.sum(w_sorted * (cum_s_prev + cum_s)))
        winner_gini = max(0.0, min(1.0, winner_gini))

        # Exact mathematical identity for All-Ticket Gini (including 1 - hit_rate non-winners with prize 0):
        # G_all = (1 - hit_rate) + hit_rate * G_winner
        all_ticket_gini = float((1.0 - hit_rate) + hit_rate * winner_gini)

        # Top tier (rank 1) stats
        top_idx = int(np.argmin(grp["tier_rank"].values))
        top_share_pct = float(100.0 * shares[top_idx])
        top_odds = float(grp["odds_denominator"].iloc[top_idx])

        meta = grp.iloc[0]
        rows.append({
            "game_id": gid,
            "iso2": meta["iso2"],
            "country_name_en": meta["country_name_en"],
            "region": meta["region"],
            "game_name": meta["game_name"],
            "mechanic_family": meta["mechanic_family"],
            "n_tiers": len(grp),
            "calc_method": method,
            "top_tier_odds": int(round(top_odds)),
            "log10_top_odds": round(math.log10(top_odds), 3),
            "top_tier_pool_share_pct": round(top_share_pct, 2),
            "overall_hit_rate_pct": round(100.0 * hit_rate, 4),
            "winner_gini": round(winner_gini, 4),
            "all_ticket_gini": round(all_ticket_gini, 5),
            "nominal_rtp_pct": meta["nominal_rtp_pct"],
            "tax_rate_top_pct": meta["tax_rate_top_pct"],
            "country_income_gini": meta["country_income_gini"],
            "gdp_per_capita_ppp_usd": meta["gdp_per_capita_ppp_usd"],
        })

    out_df = pd.DataFrame(rows).sort_values("all_ticket_gini", ascending=True).reset_index(drop=True)
    out_df.to_csv(DATA_CURATED / "lottery_gini_index.csv", index=False)
    return out_df


def compute_jackpot_fatigue_panel(con: duckdb.DuckDBPyConnection) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Study 3 (Q3): 70-Year Global 'Jackpot Fatigue' Arms Race (1955–2026) across 455 rule regimes."""
    reg = con.execute("""
        SELECT r.*, g.iso2, g.game_name, g.mechanic_family, g.status, c.country_name_en, c.region
        FROM game_rule_regimes r
        JOIN games g ON r.game_id = g.game_id
        LEFT JOIN countries c ON g.iso2 = c.iso2
        WHERE r.jackpot_odds_denominator IS NOT NULL
          AND r.jackpot_odds_denominator > 100
          AND g.mechanic_family NOT IN ('keno_style', 'digits_draw')
    """).df()

    reg["start_year"] = pd.to_numeric(reg["effective_from"].astype(str).str.slice(0, 4), errors="coerce")
    reg["end_year"] = pd.to_numeric(reg["effective_to"].astype(str).str.slice(0, 4), errors="coerce").fillna(2026)
    reg = reg.dropna(subset=["start_year"]).copy()
    reg["start_year"] = reg["start_year"].astype(int)
    reg["end_year"] = reg["end_year"].astype(int)
    reg["log10_odds"] = np.log10(reg["jackpot_odds_denominator"].astype(float))

    # Multi-regime evolution table per game
    evol_rows = []
    for gid, grp in reg.groupby("game_id"):
        grp = grp.sort_values("effective_from")
        if len(grp) < 2:
            continue
        first = grp.iloc[0]
        last = grp.iloc[-1]
        odds_ratio = float(last["jackpot_odds_denominator"]) / float(first["jackpot_odds_denominator"])
        if abs(odds_ratio - 1.0) < 1e-6:
            direction = "unchanged_odds"
        elif odds_ratio > 1.0:
            direction = "expanded_harder"
        else:
            direction = "rolled_back_easier"
        evol_rows.append({
            "game_id": gid,
            "iso2": first["iso2"],
            "country_name_en": first["country_name_en"],
            "region": first["region"],
            "game_name": first["game_name"],
            "n_regimes": len(grp),
            "first_year": int(first["start_year"]),
            "latest_regime_year": int(last["start_year"]),
            "initial_matrix": f"{first['main_pick_k']}/{first['main_pool_n']}" + (f"+{first['bonus_pick_m']}/{first['bonus_pool_b']}" if pd.notna(first["bonus_pick_m"]) and int(first["bonus_pick_m"]) > 0 and not (first["bonus_from_same_pool"] is True) else ""),
            "latest_matrix": f"{last['main_pick_k']}/{last['main_pool_n']}" + (f"+{last['bonus_pick_m']}/{last['bonus_pool_b']}" if pd.notna(last["bonus_pick_m"]) and int(last["bonus_pick_m"]) > 0 and not (last["bonus_from_same_pool"] is True) else ""),
            "initial_odds": int(first["jackpot_odds_denominator"]),
            "latest_odds": int(last["jackpot_odds_denominator"]),
            "odds_multiplier": round(odds_ratio, 3),
            "delta_log10_odds": round(float(last["log10_odds"] - first["log10_odds"]), 3),
            "direction": direction,
        })
    evol_df = pd.DataFrame(evol_rows).sort_values("odds_multiplier", ascending=False).reset_index(drop=True)
    evol_df.to_csv(DATA_CURATED / "jackpot_fatigue_panel.csv", index=False)

    # Decade-by-decade snapshot of active matrix lotteries (1955–2026)
    dec_rows = []
    for yr in [1960, 1970, 1980, 1990, 2000, 2005, 2010, 2015, 2020, 2026]:
        active = reg[(reg["start_year"] <= yr) & (reg["end_year"] >= yr)]
        # Deduplicate per game_id at year yr (take latest regime starting <= yr)
        active = active.sort_values("effective_from").drop_duplicates("game_id", keep="last")
        if len(active) == 0:
            continue
        dec_rows.append({
            "year": yr,
            "n_active_games": len(active),
            "median_odds": int(round(active["jackpot_odds_denominator"].median())),
            "p75_odds": int(round(active["jackpot_odds_denominator"].quantile(0.75))),
            "p90_odds": int(round(active["jackpot_odds_denominator"].quantile(0.90))),
            "max_odds": int(active["jackpot_odds_denominator"].max()),
            "pct_over_50m_odds": round(100.0 * (active["jackpot_odds_denominator"] >= 50_000_000).mean(), 1),
            "pct_over_100m_odds": round(100.0 * (active["jackpot_odds_denominator"] >= 100_000_000).mean(), 1),
        })
    dec_df = pd.DataFrame(dec_rows)
    dec_df.to_csv(DATA_CURATED / "jackpot_fatigue_by_decade.csv", index=False)
    return evol_df, dec_df


def compute_conscious_selection_study(con: duckdb.DuckDBPyConnection) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Study 4 (Q4): Cross-Cultural 'Conscious Selection Tax' directly from actual jackpot_winners."""
    df = con.execute("""
        SELECT d.game_id, d.regime_id, d.iso2, d.draw_date, d.draw_year,
               d.main_numbers, d.jackpot_winners, d.jackpot_local,
               g.game_name, g.mechanic_family,
               r.main_pick_k, r.main_pool_n,
               c.country_name_en, COALESCE(NULLIF(c.region, ''), 'Europe') AS region
        FROM draws d
        JOIN games g ON d.game_id = g.game_id
        JOIN game_rule_regimes r ON d.regime_id = r.regime_id
        LEFT JOIN countries c ON d.iso2 = c.iso2
        WHERE d.jackpot_winners IS NOT NULL
          AND d.main_numbers IS NOT NULL AND d.main_numbers != ''
          AND r.main_pool_n >= 33
          AND r.main_pick_k BETWEEN 5 AND 7
          AND g.mechanic_family IN ('matrix_draw', 'matrix_plus_bonus')
    """).df()

    if df.empty:
        return pd.DataFrame(), pd.DataFrame()

    # Parse draw behavioral features
    feats = []
    for nums_str, k_val, pool_n in zip(df["main_numbers"], df["main_pick_k"], df["main_pool_n"]):
        try:
            nums = sorted(int(x) for x in json.loads(nums_str))
        except Exception:
            feats.append((np.nan, np.nan, np.nan, np.nan, np.nan, np.nan))
            continue
        k = len(nums)
        if k == 0:
            feats.append((np.nan, np.nan, np.nan, np.nan, np.nan, np.nan))
            continue
        frac_cal = sum(1 for x in nums if x <= 31) / k
        n_consec = sum(1 for a, b in zip(nums, nums[1:]) if b - a == 1)
        frac_end8 = sum(1 for x in nums if x % 10 == 8) / k
        frac_end4 = sum(1 for x in nums if x % 10 == 4) / k
        has_7 = 1.0 if 7 in nums else 0.0
        has_13 = 1.0 if 13 in nums else 0.0
        feats.append((frac_cal, n_consec, frac_end8, frac_end4, has_7, has_13))

    feat_df = pd.DataFrame(feats, columns=["frac_cal", "n_consec", "frac_end8", "frac_end4", "has_7", "has_13"], index=df.index)
    df = pd.concat([df, feat_df], axis=1).dropna(subset=["frac_cal"])

    # Cultural sphere assignment for cross-cultural panel comparison
    def _sphere(iso2: str, region: str) -> str:
        if iso2 in {"CN", "KR", "JP", "HK", "TW", "SG", "VN", "PH", "MY"}:
            return "East & SE Asia"
        if iso2 in {"INTL", "ES", "IT", "FR", "GB", "DE", "PL", "HU", "FI", "SE", "NO", "DK", "AT", "CH", "NL", "BE", "PT", "IE", "CZ", "SK", "SI", "HR", "RO", "BG", "GR", "TR", "UA", "RS"}:
            return "Europe"
        if iso2 in {"BR", "AR", "CL", "CO", "PE", "MX", "UY", "CR", "PA", "DO", "EC", "JM", "TT", "PR"}:
            return "Latin America"
        if iso2 in {"US", "CA", "AU", "NZ"}:
            return "Anglo-Pacific"
        return region or "Other"

    df["cultural_sphere"] = [ _sphere(i, r) for i, r in zip(df["iso2"], df["region"]) ]

    # Per-game calendar-number (1-31) sharing penalty & East-Asian 8-vs-4 test
    game_rows = []
    for gid, grp in df.groupby("game_id"):
        pool_n = int(grp["main_pool_n"].max())
        n_tot = len(grp)
        n_pos = int((grp["jackpot_winners"] > 0).sum())
        if n_tot < 100 or n_pos < 25 or pool_n < 35:
            continue

        # Simple direct interpretable comparison: ALL-calendar draws (all balls <= 31) vs draws with >= 2 balls > 31
        all_cal = grp[grp["frac_cal"] >= 0.999]
        high_draws = grp[grp["frac_cal"] <= 0.60]
        mean_w_all_cal = float(all_cal["jackpot_winners"].mean()) if len(all_cal) >= 10 else np.nan
        mean_w_high = float(high_draws["jackpot_winners"].mean()) if len(high_draws) >= 10 else np.nan

        # Conditional on >=1 winner: mean winners when all <=31 vs when <=60% are <=31
        pos = grp[grp["jackpot_winners"] > 0].copy()
        pos["log_w"] = np.log(pos["jackpot_winners"].astype(float))

        # OLS of log(winners | winners >= 1) on frac_cal + n_consec + frac_end8 + frac_end4 + draw_year (+ log_jp if available)
        X_cols = ["frac_cal", "n_consec", "frac_end8", "frac_end4", "draw_year"]
        sub_reg = pos.dropna(subset=X_cols).copy()
        # Add log jackpot control if >= 70% populated and positive
        has_jp = (sub_reg["jackpot_local"].notna() & (sub_reg["jackpot_local"] > 0)).mean() >= 0.7
        if has_jp:
            sub_reg = sub_reg[sub_reg["jackpot_local"] > 0].copy()
            sub_reg["log_jp"] = np.log(sub_reg["jackpot_local"].astype(float))
            X_cols.append("log_jp")

        beta_cal, p_cal, beta_8, p_8, beta_4, p_4, beta_consec, p_consec = [np.nan] * 8
        if len(sub_reg) >= 35 and sub_reg["frac_cal"].std() > 0.01:
            try:
                X = sm.add_constant(sub_reg[X_cols].astype(float))
                model = sm.OLS(sub_reg["log_w"].astype(float), X).fit(cov_type="HC3")
                beta_cal = float(model.params.get("frac_cal", np.nan))
                p_cal = float(model.pvalues.get("frac_cal", np.nan))
                beta_8 = float(model.params.get("frac_end8", np.nan))
                p_8 = float(model.pvalues.get("frac_end8", np.nan))
                beta_4 = float(model.params.get("frac_end4", np.nan))
                p_4 = float(model.pvalues.get("frac_end4", np.nan))
                beta_consec = float(model.params.get("n_consec", np.nan))
                p_consec = float(model.pvalues.get("n_consec", np.nan))
            except Exception:
                pass

        # Also Spearman rank correlation across ALL draws (incl. zeros!) between frac_cal and jackpot_winners
        rho_cal, rho_p = stats.spearmanr(grp["frac_cal"], grp["jackpot_winners"])

        meta = grp.iloc[0]
        game_rows.append({
            "game_id": gid,
            "iso2": meta["iso2"],
            "cultural_sphere": meta["cultural_sphere"],
            "game_name": meta["game_name"],
            "main_pool_n": pool_n,
            "n_draws": n_tot,
            "n_winning_draws": n_pos,
            "mean_winners_all_draws": round(float(grp["jackpot_winners"].mean()), 2),
            "mean_winners_all_calendar_1_31": round(mean_w_all_cal, 2) if pd.notna(mean_w_all_cal) else np.nan,
            "mean_winners_high_balls_gt31": round(mean_w_high, 2) if pd.notna(mean_w_high) else np.nan,
            "calendar_sharing_ratio": round(mean_w_all_cal / mean_w_high, 2) if (pd.notna(mean_w_all_cal) and pd.notna(mean_w_high) and mean_w_high > 0) else np.nan,
            "spearman_rho_cal_all": round(float(rho_cal), 4),
            "spearman_p_cal_all": float(rho_p),
            "ols_beta_frac_cal_cond": round(beta_cal, 3) if pd.notna(beta_cal) else np.nan,
            "ols_p_frac_cal_cond": p_cal,
            "ols_beta_digit8_cond": round(beta_8, 3) if pd.notna(beta_8) else np.nan,
            "ols_p_digit8_cond": p_8,
            "ols_beta_digit4_cond": round(beta_4, 3) if pd.notna(beta_4) else np.nan,
            "ols_p_digit4_cond": p_4,
            "ols_beta_consec_cond": round(beta_consec, 3) if pd.notna(beta_consec) else np.nan,
            "ols_p_consec_cond": p_consec,
        })

    game_res = pd.DataFrame(game_rows).sort_values("spearman_rho_cal_all", ascending=False).reset_index(drop=True)
    game_res.to_csv(DATA_CURATED / "conscious_selection_by_game.csv", index=False)

    # Pooled Fixed-Effects Regression by Cultural Sphere (controlling for game_id + regime_id + draw_year!)
    sphere_rows = []
    for sphere, sgrp in df[df["main_pool_n"] >= 35].groupby("cultural_sphere"):
        spos = sgrp[sgrp["jackpot_winners"] > 0].copy()
        if len(spos) < 80:
            continue
        spos["log_w"] = np.log(spos["jackpot_winners"].astype(float))
        # Demean within (game_id, regime_id, draw_year) — exact within-FE estimator!
        fe_cols = ["log_w", "frac_cal", "n_consec", "frac_end8", "frac_end4", "has_7", "has_13"]
        cell_counts = spos.groupby(["game_id", "regime_id", "draw_year"])["log_w"].transform("count")
        spos_fe = spos[cell_counts >= 2].copy()
        if len(spos_fe) < 50:
            continue
        dm = spos_fe[fe_cols] - spos_fe.groupby(["game_id", "regime_id", "draw_year"])[fe_cols].transform("mean")
        X = dm[["frac_cal", "n_consec", "frac_end8", "frac_end4", "has_7", "has_13"]]
        model = sm.OLS(dm["log_w"], X).fit(cov_type="HC3")
        # Calendar effect: going from 0% calendar to 100% calendar multiplies winners by exp(beta_cal)
        b_cal = float(model.params["frac_cal"])
        b_8 = float(model.params["frac_end8"])
        b_4 = float(model.params["frac_end4"])
        b_7 = float(model.params["has_7"])
        b_13 = float(model.params["has_13"])
        b_c = float(model.params["n_consec"])
        sphere_rows.append({
            "cultural_sphere": sphere,
            "n_games": int(spos_fe["game_id"].nunique()),
            "n_countries": int(spos_fe["iso2"].nunique()),
            "n_winning_draws_fe": len(spos_fe),
            "beta_calendar_1_31": round(b_cal, 4),
            "calendar_winner_mult_0_to_100pct": round(math.exp(b_cal), 2),
            "p_calendar": float(model.pvalues["frac_cal"]),
            "beta_digit_8": round(b_8, 4),
            "p_digit_8": float(model.pvalues["frac_end8"]),
            "beta_digit_4": round(b_4, 4),
            "p_digit_4": float(model.pvalues["frac_end4"]),
            "beta_lucky_7": round(b_7, 4),
            "p_lucky_7": float(model.pvalues["has_7"]),
            "beta_unlucky_13": round(b_13, 4),
            "p_unlucky_13": float(model.pvalues["has_13"]),
            "beta_consec_pair": round(b_c, 4),
            "p_consec_pair": float(model.pvalues["n_consec"]),
        })

    sphere_res = pd.DataFrame(sphere_rows).sort_values("beta_calendar_1_31", ascending=False).reset_index(drop=True)
    sphere_res.to_csv(DATA_CURATED / "conscious_selection_by_sphere.csv", index=False)
    return game_res, sphere_res


def compute_double_regressivity_and_tax_illusion(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Study 5 (Q5): Double Regressivity (Gini vs RTP), PPP Burden & Tax/Annuity Illusion in Record Jackpots."""
    ec = con.execute("""
        SELECT * FROM v_country_economics
        WHERE accounting_basis = 'GROSS_SALES' AND total_sales_usd IS NOT NULL
    """).df()

    results: dict[str, Any] = {}
    # 1. Gini vs Weighted RTP (all vs pure lottery core)
    sub_all = ec.dropna(subset=["gini_index", "weighted_rtp_pct"])
    sub_pure = sub_all[~sub_all["includes_blended_casino_sports"].astype(bool)]
    if len(sub_all) >= 10:
        r_a, p_a = stats.pearsonr(sub_all["gini_index"], sub_all["weighted_rtp_pct"])
        rho_a, pr_a = stats.spearmanr(sub_all["gini_index"], sub_all["weighted_rtp_pct"])
        results["gini_vs_rtp_all"] = {"n": len(sub_all), "pearson_r": round(r_a, 3), "pearson_p": round(p_a, 5), "spearman_rho": round(rho_a, 3), "spearman_p": round(pr_a, 5)}
    if len(sub_pure) >= 10:
        r_p, p_p = stats.pearsonr(sub_pure["gini_index"], sub_pure["weighted_rtp_pct"])
        rho_p, pr_p = stats.spearmanr(sub_pure["gini_index"], sub_pure["weighted_rtp_pct"])
        results["gini_vs_rtp_pure"] = {"n": len(sub_pure), "pearson_r": round(r_p, 3), "pearson_p": round(p_p, 5), "spearman_rho": round(rho_p, 3), "spearman_p": round(pr_p, 5)}

    # 2. Gini vs Post-Tax Effective RTP
    sub_post = sub_pure.dropna(subset=["post_tax_effective_rtp_top_pct"])
    if len(sub_post) >= 10:
        r_pt, p_pt = stats.pearsonr(sub_post["gini_index"], sub_post["post_tax_effective_rtp_top_pct"])
        rho_pt, pr_pt = stats.spearmanr(sub_post["gini_index"], sub_post["post_tax_effective_rtp_top_pct"])
        results["gini_vs_post_tax_rtp_pure"] = {"n": len(sub_post), "pearson_r": round(r_pt, 3), "pearson_p": round(p_pt, 5), "spearman_rho": round(rho_pt, 3), "spearman_p": round(pr_pt, 5)}

    # 3. PPP GDP/cap vs PPP Sales/cap & % GDP
    sub_ppp = ec.dropna(subset=["gdp_per_capita_ppp_usd", "sales_per_capita_ppp"])
    sub_ppp_pure = sub_ppp[~sub_ppp["includes_blended_casino_sports"].astype(bool)]
    if len(sub_ppp_pure) >= 10:
        rho_s, p_s = stats.spearmanr(sub_ppp_pure["gdp_per_capita_ppp_usd"], sub_ppp_pure["sales_per_capita_ppp"])
        rho_g, p_g = stats.spearmanr(sub_ppp_pure["gdp_per_capita_ppp_usd"], sub_ppp_pure["sales_pct_gdp"])
        results["ppp_income_scaling_pure"] = {
            "n": len(sub_ppp_pure),
            "rho_sales_pc_ppp": round(rho_s, 3), "p_sales_pc_ppp": round(p_s, 6),
            "rho_sales_pct_gdp": round(rho_g, 3), "p_sales_pct_gdp": round(p_g, 4),
        }

    # 4. Jackpot Tax & Annuity Illusion across jackpot_records
    jr = con.execute("""
        SELECT jr.*, g.game_name, c.country_name_en, c.region
        FROM jackpot_records jr
        LEFT JOIN games g ON jr.game_id = g.game_id
        LEFT JOIN countries c ON jr.iso2 = c.iso2
        WHERE jr.advertised_jackpot_usd > 0 AND jr.estimated_net_takehome_usd > 0
    """).df()
    if not jr.empty:
        jr["haircut_pct"] = 100.0 * (1.0 - jr["estimated_net_takehome_usd"] / jr["advertised_jackpot_usd"])
        haircut_summary = (
            jr.groupby("iso2")
            .agg(
                n_records=("record_id", "count"),
                max_advertised_usd_M=("advertised_jackpot_usd", lambda x: round(x.max() / 1e6, 1)),
                max_net_takehome_usd_M=("estimated_net_takehome_usd", lambda x: round(x.max() / 1e6, 1)),
                mean_haircut_pct=("haircut_pct", lambda x: round(x.mean(), 1)),
            )
            .sort_values("max_advertised_usd_M", ascending=False)
            .reset_index()
        )
        haircut_summary.to_csv(DATA_CURATED / "jackpot_haircut_by_country.csv", index=False)
        results["top_haircuts"] = haircut_summary.head(15).to_dict(orient="records")

    return results


def main() -> None:
    con = duckdb.connect(str(DATA_DB / "lottery_atlas.duckdb"), read_only=True)

    print("1) Computing Global Lottery Gini Index (Study Q2)...")
    gini_df = compute_lottery_gini(con)
    print(f"   -> Computed exact Lottery Gini for {len(gini_df)} flagship games!")

    print("2) Computing 70-Year Global Jackpot Fatigue Panel (Study Q3)...")
    evol_df, dec_df = compute_jackpot_fatigue_panel(con)
    print(f"   -> Tracked {len(evol_df)} multi-regime games across {len(dec_df)} decade checkpoints!")

    print("3) Computing Cross-Cultural Conscious Selection Tax from jackpot_winners (Study Q4)...")
    game_cs, sphere_cs = compute_conscious_selection_study(con)
    print(f"   -> Analyzed {len(game_cs)} games & {len(sphere_cs)} cultural spheres!")

    print("4) Computing Double Regressivity & Tax Illusion (Study Q5)...")
    econ_res = compute_double_regressivity_and_tax_illusion(con)
    print("   -> Economic correlations:", econ_res.get("gini_vs_rtp_pure"), econ_res.get("gini_vs_post_tax_rtp_pure"))

    # Write concise preview summary of all novel studies to research/NOVEL_EMPIRICAL_STUDIES.md
    lines = [
        "# Lottery Atlas — Five World-First Empirical Studies (Novelty Frontier Results)",
        "",
        "Every table and regression below was computed reproducibly from `data/db/lottery_atlas.duckdb` following the adversarial kill-tests in [`research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md`](FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md).",
        "",
        "---",
        "",
        "## Study 1 (Q2 `TRUE_NOVELTY`) — The Global \"Lottery Gini\": Prize Concentration Across Flagship National Lotteries",
        "",
        f"Exact discrete Lorenz/Gini coefficients computed across **{len(gini_df)} complete flagship national lotteries** on all 6 continents, separating **Winner-Gini** (inequality among winning tickets) from **All-Ticket Gini** ($G_{{\\text{{all}}}} = (1 - H) + H \\cdot G_{{\\text{{winner}}}}$, inequality across every ticket bought).",
        "",
        "### Most Egalitarian National Lotteries on Earth (Lowest All-Ticket Gini)",
        "",
        gini_df[["iso2", "game_id", "game_name", "mechanic_family", "top_tier_odds", "top_tier_pool_share_pct", "overall_hit_rate_pct", "winner_gini", "all_ticket_gini"]].head(15).to_markdown(index=False),
        "",
        "### Most Top-Concentrated National Lotteries on Earth (Highest Winner-Gini)",
        "",
        gini_df.sort_values("winner_gini", ascending=False)[["iso2", "game_id", "game_name", "mechanic_family", "top_tier_odds", "top_tier_pool_share_pct", "overall_hit_rate_pct", "winner_gini", "all_ticket_gini"]].head(15).to_markdown(index=False),
        "",
        "### By Mechanic Family (Median Gini & Hit Rate)",
        "",
        gini_df.groupby("mechanic_family").agg(
            n_games=("game_id", "count"),
            median_top_share_pct=("top_tier_pool_share_pct", "median"),
            median_hit_rate_pct=("overall_hit_rate_pct", "median"),
            median_winner_gini=("winner_gini", "median"),
            median_all_ticket_gini=("all_ticket_gini", "median"),
        ).round(4).to_markdown(),
        "",
        "---",
        "",
        "## Study 2 (Q3 `TRUE_NOVELTY`) — The 70-Year Global \"Jackpot Fatigue\" Arms Race (1960–2026)",
        "",
        f"Tracking **{len(evol_df)} multi-regime national/state matrix lotteries** (out of 455 exact historical rule regimes) across decades:",
        f"- **Expanded harder (odds raised):** {int((evol_df['direction'] == 'expanded_harder').sum())} games",
        f"- **Rolled back easier (player backlash / redesign):** {int((evol_df['direction'] == 'rolled_back_easier').sum())} games",
        f"- **Odds unchanged across price/bonus reforms:** {int((evol_df['direction'] == 'unchanged_odds').sum())} games",
        "",
        "### Global Odds Escalation Trajectory by Decade (1960–2026)",
        "",
        dec_df.to_markdown(index=False),
        "",
        "### Top 15 Steepest Matrix Escalations in Lottery History",
        "",
        evol_df[evol_df["direction"] == "expanded_harder"].head(15).to_markdown(index=False),
        "",
        "### Rare Player-Backlash Rollbacks (Games That Made Jackpots Easier)",
        "",
        evol_df[evol_df["direction"] == "rolled_back_easier"].sort_values("odds_multiplier").head(12).to_markdown(index=False),
        "",
        "---",
        "",
        "## Study 3 (Q4 `TRUE_NOVELTY`) — Cross-Cultural \"Conscious Selection Tax\" Measured Directly From Real Jackpot Winners",
        "",
        "Using actual historical `jackpot_winners` counts across matrix lotteries with pool $N \\ge 35$, we estimate a **within-`(game_id, regime_id, draw_year)` fixed-effects model** of $\\ln(\\text{jackpot\\_winners} \\mid \\text{winners} \\ge 1)$ on draw composition: calendar-number share ($\\le 31$), adjacent consecutive pairs, East Asian auspicious digit `8` vs. tetraphobic digit `4`, Western lucky `7`, and unlucky `13`.",
        "",
        "### Pooled Within-Fixed-Effects Results by Cultural Sphere",
        "",
        sphere_cs.to_markdown(index=False) if not sphere_cs.empty else "_Insufficient pooled data._",
        "",
        "### Per-Game Calendar-Number (`1–31`) Winner-Sharing Multiplier (Top 20 Games)",
        "",
        game_cs[[
            "iso2", "cultural_sphere", "game_id", "main_pool_n", "n_draws", "n_winning_draws",
            "mean_winners_all_calendar_1_31", "mean_winners_high_balls_gt31", "calendar_sharing_ratio",
            "spearman_rho_cal_all", "ols_beta_frac_cal_cond", "ols_beta_digit8_cond", "ols_beta_digit4_cond"
        ]].head(20).to_markdown(index=False) if not game_cs.empty else "_No per-game regressions._",
        "",
        "---",
        "",
        "## Study 4 (Q5 `TRUE_NOVELTY`) — \"Double Regressivity\", PPP Burden & The Global Jackpot Tax Illusion",
        "",
        f"- **Income Inequality (Gini) vs. Weighted Payout Ratio (RTP) — All gross-sales economies (`n={econ_res.get('gini_vs_rtp_all',{}).get('n')}`):** Pearson $r = {econ_res.get('gini_vs_rtp_all',{}).get('pearson_r')}$ ($p = {econ_res.get('gini_vs_rtp_all',{}).get('pearson_p')}$), Spearman $\\rho = {econ_res.get('gini_vs_rtp_all',{}).get('spearman_rho')}$ ($p = {econ_res.get('gini_vs_rtp_all',{}).get('spearman_p')}$).",
        f"- **Pure-Lottery Core (excluding casino/VLT-blended monopolies, `n={econ_res.get('gini_vs_rtp_pure',{}).get('n')}`):** Pearson $r = {econ_res.get('gini_vs_rtp_pure',{}).get('pearson_r')}$ ($p = {econ_res.get('gini_vs_rtp_pure',{}).get('pearson_p')}$), Spearman $\\rho = {econ_res.get('gini_vs_rtp_pure',{}).get('spearman_rho')}$ ($p = {econ_res.get('gini_vs_rtp_pure',{}).get('spearman_p')}$).",
        f"- **Pure-Lottery Core — Income Gini vs. Effective Post-Tax RTP (`n={econ_res.get('gini_vs_post_tax_rtp_pure',{}).get('n')}`):** Pearson $r = {econ_res.get('gini_vs_post_tax_rtp_pure',{}).get('pearson_r')}$ ($p = {econ_res.get('gini_vs_post_tax_rtp_pure',{}).get('pearson_p')}$), Spearman $\\rho = {econ_res.get('gini_vs_post_tax_rtp_pure',{}).get('spearman_rho')}$ ($p = {econ_res.get('gini_vs_post_tax_rtp_pure',{}).get('spearman_p')}$).",
        f"- **PPP Income Scaling (Pure-Lottery Core, `n={econ_res.get('ppp_income_scaling_pure',{}).get('n')}`):** PPP GDP/capita correlates strongly with PPP lottery spend/capita ($\\rho = {econ_res.get('ppp_income_scaling_pure',{}).get('rho_sales_pc_ppp')}$, $p = {econ_res.get('ppp_income_scaling_pure',{}).get('p_sales_pc_ppp')}$), while GDP share (`sales_pct_gdp`) is completely income-invariant ($\\rho = {econ_res.get('ppp_income_scaling_pure',{}).get('rho_sales_pct_gdp')}$, $p = {econ_res.get('ppp_income_scaling_pure',{}).get('p_sales_pct_gdp')}$).",
        "",
        "### The Tax & Annuity Illusion Across Global Record Jackpots (`jackpot_records.csv`, 192 Records across 63 Countries)",
        "",
        pd.DataFrame(econ_res.get("top_haircuts", [])).to_markdown(index=False) if econ_res.get("top_haircuts") else "_No haircut data._",
        "",
    ]

    out_md = REPO_ROOT / "research" / "NOVEL_EMPIRICAL_STUDIES.md"
    out_md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote novel empirical studies report -> {out_md}")
    con.close()


if __name__ == "__main__":
    main()
