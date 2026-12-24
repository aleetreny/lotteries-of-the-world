"""Run the 4 hardened cross-national empirical studies on Lotteries of the World v2.0.

Incorporates all pre-Zenodo econometric & methodological audit fixes (Astra C08/C09/C15/M07-M09
and Claude Opus M4/M5/M6/M7):
  - Study 1 (Lottery Gini): strictly disjoint single-ticket distributions only; excludes multi-bet
    menu games & games missing Tier-1 odds (`nl_staatsloterij`); exact overlapping-tier model for `es_el_nino`.
  - Study 2 (Jackpot Fatigue): matrix lotteries only (no raffles, no invented 1995 dates, no `no_extra`);
    leads with a fixed 1990 cohort alongside active-game checkpoints.
  - Study 3 (Conscious Selection Tax): unified N>=35 primary sample, 1<=x<=31 calendar domain,
    within-regime per-game ratios, zero-inclusive Poisson/log(1+w) AND positive-only FE models with
    BOTH exact full-dummy absorbed-leverage HC3 and game-clustered SEs, naming single countries cleanly.
  - Study 4 (Double Regressivity & Tax Illusion): observed-only realized RTP (>=80% coverage, Brazil on
    un-double-taxed gross basis), leave-one-out Brazil sensitivity, explicit top-rate scenario labeling,
    and separation of single-ticket windfalls from multi-series national pools.
"""

from __future__ import annotations

import argparse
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

# Multi-bet menu games where tiers represent mutually incompatible bet choices (C08 / Opus M6)
NON_DISJOINT_BET_MENU_GAMES: set[str] = {
    "mt_lotto",
    "pr_pega_2",
    "pr_pega_3",
    "pr_pega_4",
    "be_pick_3",
    "it_lotto_ruote",
    "ua_loto_triyka",
    "ci_loto_bonheur_5_90",
    "gh_national_weekly",
}


def _fmt_p(p: Any) -> str:
    if p is None or pd.isna(p):
        return "—"
    p = float(p)
    if p < 1e-4:
        return f"{p:.2e}"
    return f"{p:.4f}"


def _exact_full_dummy_hc3_ols(
    df_fe: pd.DataFrame, y_col: str, x_cols: list[str], cell_cols: list[str], cluster_col: str
) -> dict[str, Any]:
    """Compute within-FE OLS with BOTH exact full-dummy absorbed-leverage HC3 (h_i = 1/n_c + x_i'(X'X)^-1 x_i)
    AND cluster-robust SEs by cluster_col (M08 + Opus M5)."""
    cell_n = df_fe.groupby(cell_cols)[y_col].transform("count")
    sub = df_fe[cell_n >= 2].copy()
    if len(sub) < 30:
        return {}
    n_c = sub.groupby(cell_cols)[y_col].transform("count").astype(float).values
    n_cells = int(sub.groupby(cell_cols).ngroups)
    dm = sub[[y_col] + x_cols] - sub.groupby(cell_cols)[[y_col] + x_cols].transform("mean")
    X = dm[x_cols].astype(float).values
    y = dm[y_col].astype(float).values
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    resid = y - X @ beta

    # Exact full-dummy leverage: h_i = 1/n_cell + x_i' (X'X)^-1 x_i (M08)
    h_within = np.sum((X @ XtX_inv) * X, axis=1)
    h_full = np.minimum(1.0 / n_c + h_within, 0.9999)
    w_hc3 = (resid / (1.0 - h_full)) ** 2
    cov_hc3 = XtX_inv @ (X.T * w_hc3) @ X @ XtX_inv
    se_hc3 = np.sqrt(np.maximum(np.diag(cov_hc3), 0.0))
    dof = max(len(sub) - n_cells - len(x_cols), 1)
    p_hc3 = 2.0 * stats.t.sf(np.abs(beta / np.where(se_hc3 > 0, se_hc3, np.nan)), df=dof)

    # Cluster-robust SEs by game_id (when >= 2 games)
    n_clusters = int(sub[cluster_col].nunique())
    se_cl = np.full(len(x_cols), np.nan)
    p_cl = np.full(len(x_cols), np.nan)
    if n_clusters >= 2:
        try:
            m_cl = sm.OLS(dm[y_col].astype(float), dm[x_cols].astype(float)).fit(
                cov_type="cluster", cov_kwds={"groups": sub[cluster_col].astype("category").cat.codes}
            )
            se_cl = m_cl.bse.values
            t_cl = np.abs(beta / np.where(se_cl > 0, se_cl, np.nan))
            p_cl = 2.0 * stats.t.sf(t_cl, df=max(n_clusters - 1, 1))
        except Exception:
            pass

    return {
        "n_obs": len(sub),
        "n_cells": n_cells,
        "n_clusters": n_clusters,
        "params": dict(zip(x_cols, beta)),
        "se_hc3": dict(zip(x_cols, se_hc3)),
        "p_hc3": dict(zip(x_cols, p_hc3)),
        "se_cluster": dict(zip(x_cols, se_cl)),
        "p_cluster": dict(zip(x_cols, p_cl)),
        "cov_hc3": cov_hc3,
        "x_cols": x_cols,
    }


def compute_lottery_gini(con: duckdb.DuckDBPyConnection, curated_dir: Path) -> tuple[pd.DataFrame, list[dict[str, str]]]:
    """Study 1 (Q2): Exact Winner-Gini & All-Ticket Gini for disjoint single-ticket prize tables."""
    pt = con.execute("""
        SELECT pt.*, g.game_name, g.mechanic_family, g.nominal_rtp_pct, g.ticket_price_usd,
               g.is_national_flagship,
               c.country_name_en, c.region, c.tax_regime_type, c.tax_rate_top_pct,
               m.gini_index AS country_income_gini, m.gdp_per_capita_ppp_usd
        FROM prize_tiers pt
        LEFT JOIN games g ON pt.game_id = g.game_id
        LEFT JOIN countries c ON pt.iso2 = c.iso2
        LEFT JOIN macro_indicators_ppp m ON pt.iso2 = m.iso2
    """).df()

    rows = []
    exclusions: list[dict[str, str]] = []
    for gid, raw_grp in pt.groupby("game_id"):
        if gid in NON_DISJOINT_BET_MENU_GAMES:
            exclusions.append({"game_id": gid, "reason": "non_disjoint_bet_menu_choices"})
            continue

        # Refuse to compute Gini if Rank 1 (top jackpot tier) lacks odds_denominator (fixes nl_staatsloterij, C08/M6!)
        min_rank = raw_grp["tier_rank"].min()
        top_rows = raw_grp[raw_grp["tier_rank"] == min_rank]
        if top_rows["odds_denominator"].isna().any() or (top_rows["odds_denominator"] <= 0).any():
            exclusions.append({"game_id": gid, "reason": "missing_top_tier_odds"})
            continue

        grp = raw_grp.dropna(subset=["odds_denominator"]).copy()
        grp = grp[grp["odds_denominator"] > 0]
        if len(grp) < 2:
            exclusions.append({"game_id": gid, "reason": "fewer_than_2_valid_tiers"})
            continue

        has_shares = grp["pool_share_pct"].notna()
        share_sum = float(grp.loc[has_shares, "pool_share_pct"].sum())
        has_fixed = grp["fixed_prize_local"].notna()
        probs = 1.0 / grp["odds_denominator"].astype(float).values

        if has_shares.all() and share_sum >= 40.0:
            raw_shares = grp["pool_share_pct"].astype(float).values
            shares = raw_shares / raw_shares.sum()
            prizes = shares / probs
            # N03: Require >=99.9% total pool-share coverage for exact_full_pool (moves ~99.2% partial tables like sg_toto/br_lotofacil to partial_rescaled_approx)
            method = "pool_share_exact" if share_sum >= 99.9 else "pool_share_rescaled_partial"
        elif has_fixed.all() and (grp["fixed_prize_local"] > 0).all():
            prizes = grp["fixed_prize_local"].astype(float).values
            # Reject implied payout >= 99.5% of stake (signals alternative bet menu rather than single ticket, M6!)
            tprice = grp["ticket_price_local"].dropna()
            if len(tprice) > 0 and float(tprice.iloc[0]) > 0:
                implied_rtp = float(np.sum(probs * prizes) / float(tprice.iloc[0]))
                if implied_rtp >= 0.995:
                    exclusions.append({"game_id": gid, "reason": f"non_disjoint_implied_rtp_{implied_rtp*100:.1f}pct"})
                    continue
            shares = probs * prizes
            if shares.sum() <= 0:
                continue
            shares = shares / shares.sum()
            method = "fixed_table_exact"
        elif has_shares.sum() >= 1 and share_sum >= 85.0:
            sub = grp[has_shares].copy()
            probs = 1.0 / sub["odds_denominator"].astype(float).values
            raw_shares = sub["pool_share_pct"].astype(float).values
            shares = raw_shares / raw_shares.sum()
            prizes = shares / probs
            grp = sub
            method = "pool_share_rescaled_partial"
        else:
            exclusions.append({"game_id": gid, "reason": "incomplete_prize_table"})
            continue

        hit_rate = float(np.sum(probs))
        if hit_rate <= 0 or hit_rate > 1.0:
            exclusions.append({"game_id": gid, "reason": f"invalid_hit_rate_{hit_rate:.4f}"})
            continue

        # Exact deterministic 100,000-ticket enumeration for Spain El Niño (R10):
        # Official SELAE per-serie (€200 billete, €20M sales -> exact €14,000,000 prize pool = 70.000% RTP):
        # Conditioned on canonical non-colliding main outcomes (n1=12340, n2=56781, n3=90122) with exact ticket-number
        # intersections (999 last-2-digit winners share d1=0 with 1st-prize reintegro; 9,999 1st-reintegro tickets exclude n1;
        # 2 special reintegros d2=3, d3=7 are distinct per SELAE rules). Zero Monte Carlo noise, exact €14,000,000.00 total!
        note_overlap = ""
        if gid == "es_el_nino":
            n_tix = 100_000
            t_idx = np.arange(n_tix)
            t_pay = np.zeros(n_tix, dtype=float)
            n1, n2, n3 = 12340, 56781, 90122
            d1, d2, d3 = n1 % 10, 3, 7  # 3 distinct ending-digit reintegros per SELAE rules

            # Top 3 prizes
            t_pay[n1] += 2_000_000.0
            t_pay[n2] += 750_000.0
            t_pay[n3] += 250_000.0
            # Approximations to 1st & 2nd (±1)
            t_pay[[n1 - 1, n1 + 1]] += 12_000.0
            t_pay[[n2 - 1, n2 + 1]] += 6_100.0
            # Centenas of 1st, 2nd, 3rd (99 tickets each sharing first 3 digits, excluding winning number)
            for npz in (n1, n2, n3):
                c_mask = ((t_idx // 100) == (npz // 100)) & (t_idx != npz)
                t_pay[c_mask] += 1_000.0
            # Terminaciones 3 últimas cifras of 1st & 2nd (99 tickets each, excluding winning number)
            for npz in (n1, n2):
                l3_mask = ((t_idx % 1000) == (npz % 1000)) & (t_idx != npz)
                t_pay[l3_mask] += 1_000.0
            # Terminaciones 2 últimas cifras of 1st (999 tickets sharing last 2 digits with n1 — automatically share d1!)
            l2_mask = ((t_idx % 100) == (n1 % 100)) & (t_idx != n1)
            t_pay[l2_mask] += 1_000.0
            # 2 extracciones de 4 cifras (20 tickets), 14 de 3 cifras (1,400 tickets), 5 de 2 cifras (5,000 tickets)
            # Chosen deterministically with distinct endings from {d1,d2,d3} & main prizes to reflect typical generic draw
            for suf4 in (4154, 8265):
                t_pay[(t_idx % 10000) == suf4] += 3_500.0
            for suf3 in (104, 215, 326, 438, 549, 654, 765, 876, 988, 139, 244, 355, 466, 578):
                t_pay[(t_idx % 1000) == suf3] += 1_000.0
            for suf2 in (14, 25, 36, 48, 59):
                t_pay[(t_idx % 100) == suf2] += 400.0
            # Exact 9,999 1st-prize reintegro tickets (excludes n1 itself!) + 10,000 each for special reintegros d2 & d3
            t_pay[((t_idx % 10) == d1) & (t_idx != n1)] += 200.0
            t_pay[(t_idx % 10) == d2] += 200.0
            t_pay[(t_idx % 10) == d3] += 200.0
            assert abs(float(t_pay.sum()) - 14_000_000.0) < 1e-6, f"El Niño prize sum mismatch: {t_pay.sum()}"

            hit_rate = float(np.mean(t_pay > 0))
            w_vals = np.sort(t_pay[t_pay > 0])
            nw = len(w_vals)
            winner_gini = float((2.0 * np.sum(np.arange(1, nw + 1) * w_vals)) / (nw * np.sum(w_vals)) - (nw + 1.0) / nw)
            all_ticket_gini = float((1.0 - hit_rate) + hit_rate * winner_gini)
            method = "conditioned_ticket_enumeration"
            note_overlap = "Deterministic 100,000-ticket conditioned enumeration (€14.000M exact SELAE prize mass; exact last-2/reintegro overlaps)"
        else:
            order = np.argsort(prizes)
            p_sorted = probs[order]
            w_sorted = p_sorted / np.sum(p_sorted)
            s_sorted = shares[order]
            cum_s = np.cumsum(s_sorted)
            cum_s_prev = np.concatenate([[0.0], cum_s[:-1]])
            winner_gini = float(max(0.0, min(1.0, 1.0 - np.sum(w_sorted * (cum_s_prev + cum_s)))))
            all_ticket_gini = float((1.0 - hit_rate) + hit_rate * winner_gini)

        evidence_tier_map = {
            "pool_share_exact": "exact_full_pool",
            "fixed_table_exact": "exact_fixed_table",
            "conditioned_ticket_enumeration": "exact_conditioned_enumeration",
            "pool_share_rescaled_partial": "partial_rescaled_approx",
        }
        if method == "pool_share_rescaled_partial" and not note_overlap:
            note_overlap = f"Rescaled from partial pool-share table ({share_sum:.1f}% of prize pool covered; omitted lower-tier mass)"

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
            "is_national_flagship": bool(meta["is_national_flagship"]) if pd.notna(meta["is_national_flagship"]) else False,
            "n_tiers": len(grp),
            "calc_method": method,
            "evidence_tier": evidence_tier_map.get(method, method),
            "pool_share_sum_raw_pct": round(share_sum, 2) if has_shares.any() else np.nan,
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
            "notes": note_overlap,
        })

    out_df = pd.DataFrame(rows).sort_values(["all_ticket_gini", "game_id"], ascending=[True, True]).reset_index(drop=True)
    out_df.to_csv(curated_dir / "lottery_gini_index.csv", index=False)
    pd.DataFrame(exclusions).to_csv(curated_dir / "lottery_gini_exclusions.csv", index=False)
    return out_df, exclusions


def compute_jackpot_fatigue_panel(con: duckdb.DuckDBPyConnection, curated_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """Study 2 (Q3): Multi-Decade Matrix Lottery Jackpot Odds Escalation (matrix games only, dated regimes only, plus fixed 1990 cohort, M07/M7/R17)."""
    reg = con.execute("""
        SELECT r.*, g.iso2, g.game_name, g.mechanic_family, g.status, c.country_name_en, c.region
        FROM game_rule_regimes r
        JOIN games g ON r.game_id = g.game_id
        LEFT JOIN countries c ON g.iso2 = c.iso2
        WHERE r.jackpot_odds_denominator IS NOT NULL
          AND r.jackpot_odds_denominator > 100
          AND g.mechanic_family IN ('matrix_draw', 'matrix_plus_bonus', 'annuity_matrix')
          AND r.effective_from IS NOT NULL AND TRIM(r.effective_from) <> ''
    """).df()

    n_regimes_total = len(reg)
    n_games_total = int(reg["game_id"].nunique())
    reg["start_year"] = pd.to_numeric(reg["effective_from"].astype(str).str.slice(0, 4), errors="coerce")
    reg["end_year"] = pd.to_numeric(reg["effective_to"].astype(str).str.slice(0, 4), errors="coerce").fillna(2026)
    reg = reg.dropna(subset=["start_year"]).copy()
    reg["start_year"] = reg["start_year"].astype(int)
    reg["end_year"] = reg["end_year"].astype(int)
    reg["log10_odds"] = np.log10(reg["jackpot_odds_denominator"].astype(float))

    def _fmt_matrix(row: pd.Series) -> str:
        k = int(row["main_pick_k"]) if pd.notna(row["main_pick_k"]) else None
        n = int(row["main_pool_n"]) if pd.notna(row["main_pool_n"]) else None
        if k is None or n is None:
            return "—"
        s = f"{k}/{n}"
        same_pool = bool(row["bonus_from_same_pool"]) if pd.notna(row["bonus_from_same_pool"]) else False
        if pd.notna(row["bonus_pick_m"]) and int(row["bonus_pick_m"]) > 0 and pd.notna(row["bonus_pool_b"]) and not same_pool:
            s += f"+{int(row['bonus_pick_m'])}/{int(row['bonus_pool_b'])}"
        return s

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
            "initial_matrix": _fmt_matrix(first),
            "latest_matrix": _fmt_matrix(last),
            "initial_odds": int(first["jackpot_odds_denominator"]),
            "latest_odds": int(last["jackpot_odds_denominator"]),
            "odds_multiplier": round(odds_ratio, 3),
            "delta_log10_odds": round(float(last["log10_odds"] - first["log10_odds"]), 3),
            "direction": direction,
        })
    evol_df = pd.DataFrame(evol_rows).sort_values(["odds_multiplier", "game_id"], ascending=[False, True]).reset_index(drop=True)
    evol_df.to_csv(curated_dir / "jackpot_fatigue_panel.csv", index=False)

    # Full active-matrix checkpoints (1960–2026)
    dec_rows = []
    for yr in [1960, 1970, 1980, 1990, 2000, 2005, 2010, 2015, 2020, 2026]:
        active = reg[(reg["start_year"] <= yr) & (reg["end_year"] >= yr)]
        active = active.sort_values("effective_from").drop_duplicates("game_id", keep="last")
        if len(active) == 0:
            continue
        dec_rows.append({
            "year": yr,
            "n_active_matrix_games": len(active),
            "median_odds": int(round(active["jackpot_odds_denominator"].median())),
            "p75_odds": int(round(active["jackpot_odds_denominator"].quantile(0.75))),
            "p90_odds": int(round(active["jackpot_odds_denominator"].quantile(0.90))),
            "max_odds": int(active["jackpot_odds_denominator"].max()),
            "pct_over_50m_odds": round(100.0 * (active["jackpot_odds_denominator"] >= 50_000_000).mean(), 1),
            "pct_over_100m_odds": round(100.0 * (active["jackpot_odds_denominator"] >= 100_000_000).mean(), 1),
        })
    dec_df = pd.DataFrame(dec_rows)
    dec_df.to_csv(curated_dir / "jackpot_fatigue_by_decade.csv", index=False)

    # Fixed 1990 cohort (isolates genuine within-game odds escalation from entry composition shifts, M7!)
    cohort_1990_gids = set(reg[(reg["start_year"] <= 1990) & (reg["end_year"] >= 1990)]["game_id"])
    cohort_rows = []
    reg_c90 = reg[reg["game_id"].isin(cohort_1990_gids)]
    for yr in [1990, 1995, 2000, 2005, 2010, 2015, 2020, 2026]:
        active = reg_c90[(reg_c90["start_year"] <= yr) & (reg_c90["end_year"] >= yr)]
        active = active.sort_values("effective_from").drop_duplicates("game_id", keep="last")
        if len(active) == 0:
            continue
        cohort_rows.append({
            "year": yr,
            "cohort_1990_n_active": len(active),
            "median_odds": int(round(active["jackpot_odds_denominator"].median())),
            "p75_odds": int(round(active["jackpot_odds_denominator"].quantile(0.75))),
            "mean_log10_odds": round(float(active["log10_odds"].mean()), 3),
            "pct_over_20m_odds": round(100.0 * (active["jackpot_odds_denominator"] >= 20_000_000).mean(), 1),
        })
    cohort_df = pd.DataFrame(cohort_rows)
    cohort_df.to_csv(curated_dir / "jackpot_fatigue_fixed_1990_cohort.csv", index=False)
    meta_s2 = {
        "n_dated_matrix_regimes": n_regimes_total,
        "n_dated_matrix_games": n_games_total,
        "n_multi_regime_games": len(evol_df),
        "n_multi_regime_regimes": int(evol_df["n_regimes"].sum()) if not evol_df.empty else 0,
    }
    return evol_df, dec_df, cohort_df, meta_s2


def compute_conscious_selection_study(con: duckdb.DuckDBPyConnection, curated_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Study 3 (Q4): Cross-Cultural Conscious Selection Tax on unified primary N>=35 regimes (C09/M5/M08/R08/R09)."""
    df = con.execute("""
        SELECT d.game_id, d.regime_id, d.iso2, d.draw_date, d.draw_year,
               d.main_numbers, d.jackpot_winners, d.jackpot_winners_status, d.jackpot_local,
               g.game_name, g.mechanic_family,
               r.main_pick_k, r.main_pool_n,
               c.country_name_en, COALESCE(NULLIF(c.region, ''), 'Europe') AS region
        FROM draws d
        JOIN games g ON d.game_id = g.game_id
        JOIN game_rule_regimes r ON d.regime_id = r.regime_id
        LEFT JOIN countries c ON d.iso2 = c.iso2
        WHERE d.is_primary_record IS TRUE
          AND d.jackpot_winners IS NOT NULL
          AND COALESCE(d.jackpot_winners_status, '') <> 'reported_positive_only_era'
          AND d.main_numbers IS NOT NULL AND d.main_numbers != ''
          AND r.main_pool_n >= 35
          AND r.main_pick_k BETWEEN 5 AND 7
          AND g.mechanic_family IN ('matrix_draw', 'matrix_plus_bonus')
    """).df()

    if df.empty:
        return pd.DataFrame(), pd.DataFrame(), {}

    # Parse draw behavioral features enforcing strict calendar domain 1 <= x <= 31 (excludes 0 in ar_quini_6, C09!)
    feats = []
    for nums_str in df["main_numbers"]:
        try:
            nums = sorted(int(x) for x in json.loads(nums_str))
        except Exception:
            feats.append((np.nan, np.nan, np.nan, np.nan, np.nan, np.nan))
            continue
        k = len(nums)
        if k == 0:
            feats.append((np.nan, np.nan, np.nan, np.nan, np.nan, np.nan))
            continue
        frac_cal = sum(1 for x in nums if 1 <= x <= 31) / k
        n_consec = sum(1 for a, b in zip(nums, nums[1:]) if b - a == 1)
        frac_end8 = sum(1 for x in nums if x > 0 and x % 10 == 8) / k
        frac_end4 = sum(1 for x in nums if x > 0 and x % 10 == 4) / k
        has_7 = 1.0 if 7 in nums else 0.0
        has_13 = 1.0 if 13 in nums else 0.0
        feats.append((frac_cal, n_consec, frac_end8, frac_end4, has_7, has_13))

    feat_df = pd.DataFrame(feats, columns=["frac_cal", "n_consec", "frac_end8", "frac_end4", "has_7", "has_13"], index=df.index)
    df = pd.concat([df, feat_df], axis=1).dropna(subset=["frac_cal"])

    # Cultural sphere assignment — name single-country spheres explicitly (M5 / C09!)
    def _sphere(iso2: str, region: str) -> str:
        if iso2 in {"CN", "KR", "JP", "HK", "TW", "SG", "VN", "PH", "MY"}:
            return "East & SE Asia"
        if iso2 in {"INTL", "ES", "IT", "FR", "GB", "DE", "PL", "HU", "FI", "SE", "NO", "DK", "AT", "CH", "NL", "BE", "PT", "IE", "CZ", "SK", "SI", "HR", "RO", "BG", "GR", "TR", "UA", "RS", "IS", "MK"}:
            return "Europe"
        if iso2 in {"BR", "AR", "CL", "CO", "PE", "MX", "UY", "CR", "PA", "DO", "EC", "JM", "TT", "PR"}:
            return "Latin America"
        if iso2 in {"US", "CA", "AU", "NZ"}:
            return "Anglo-Pacific"
        if iso2 == "ZA":
            return "South Africa (ZA)"
        if iso2 == "IL":
            return "Israel (IL)"
        return region or "Other"

    df["cultural_sphere"] = [_sphere(i, r) for i, r in zip(df["iso2"], df["region"])]

    # Unified eligibility strictly at (game_id, regime_id) level so per-game AND pooled FE share the EXACT SAME sample (R09!)
    game_rows = []
    eligible_pairs: set[tuple[str, str]] = set()
    for gid, ggrp in df.groupby("game_id"):
        # Pick largest single regime with >= 100 draws & >= 25 winning draws
        best_rid = None
        best_n = -1
        for rid, rgrp in ggrp.groupby("regime_id"):
            npos_r = int((rgrp["jackpot_winners"] > 0).sum())
            if len(rgrp) >= 100 and npos_r >= 25 and len(rgrp) > best_n:
                best_rid = rid
                best_n = len(rgrp)
        if best_rid is None:
            continue
        eligible_pairs.add((str(gid), str(best_rid)))
        grp = ggrp[ggrp["regime_id"] == best_rid].copy()
        pool_n = int(grp["main_pool_n"].iloc[0])
        n_tot = len(grp)
        n_pos = int((grp["jackpot_winners"] > 0).sum())

        all_cal = grp[grp["frac_cal"] >= 0.999]
        high_draws = grp[grp["frac_cal"] <= 0.60]
        mean_w_all_cal = float(all_cal["jackpot_winners"].mean()) if len(all_cal) >= 10 else np.nan
        mean_w_high = float(high_draws["jackpot_winners"].mean()) if len(high_draws) >= 10 else np.nan

        pos = grp[grp["jackpot_winners"] > 0].copy()
        pos["log_w"] = np.log(pos["jackpot_winners"].astype(float))
        X_cols = ["frac_cal", "n_consec", "frac_end8", "frac_end4", "draw_year"]
        sub_reg = pos.dropna(subset=X_cols).copy()
        beta_cal, p_cal, beta_8, p_8, beta_4, p_4 = [np.nan] * 6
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
            except Exception:
                pass

        rho_cal, rho_p = stats.spearmanr(grp["frac_cal"], grp["jackpot_winners"])
        meta = grp.iloc[0]
        game_rows.append({
            "game_id": gid,
            "regime_id": best_rid,
            "iso2": meta["iso2"],
            "cultural_sphere": meta["cultural_sphere"],
            "game_name": meta["game_name"],
            "main_pool_n": pool_n,
            "n_draws": n_tot,
            "n_winning_draws": n_pos,
            "mean_winners_all_draws": round(float(grp["jackpot_winners"].mean()), 3),
            "mean_winners_all_calendar_1_31": round(mean_w_all_cal, 3) if pd.notna(mean_w_all_cal) else np.nan,
            "mean_winners_high_balls_gt31": round(mean_w_high, 3) if pd.notna(mean_w_high) else np.nan,
            "calendar_sharing_ratio": round(mean_w_all_cal / mean_w_high, 2) if (pd.notna(mean_w_all_cal) and pd.notna(mean_w_high) and mean_w_high > 0) else np.nan,
            "spearman_rho_cal_all": round(float(rho_cal), 4),
            "spearman_p_cal_all": float(rho_p),
            "ols_beta_frac_cal_cond": round(beta_cal, 3) if pd.notna(beta_cal) else np.nan,
            "ols_p_frac_cal_cond": p_cal,
            "ols_beta_digit8_cond": round(beta_8, 3) if pd.notna(beta_8) else np.nan,
            "ols_p_digit8_cond": p_8,
            "ols_beta_digit4_cond": round(beta_4, 3) if pd.notna(beta_4) else np.nan,
            "ols_p_digit4_cond": p_4,
        })

    game_res = pd.DataFrame(game_rows).sort_values(["spearman_rho_cal_all", "game_id"], ascending=[False, True]).reset_index(drop=True)
    game_res.to_csv(curated_dir / "conscious_selection_by_game.csv", index=False)

    # Pooled Fixed-Effects Regression by Cultural Sphere on the EXACT SAME unified (game_id, regime_id) sample (R09!)
    # Fit BOTH: (A) All-draw zero-inclusive log(1 + winners) FE, AND (B) Positive-only conditional log(winners) FE
    # with BOTH exact full-dummy absorbed-leverage HC3 and game-clustered SEs!
    df_elig = df[df.apply(lambda r: (str(r["game_id"]), str(r["regime_id"])) in eligible_pairs, axis=1)].copy()
    x_fe = ["frac_cal", "n_consec", "frac_end8", "frac_end4", "has_7", "has_13"]
    sphere_rows = []
    extra_contrasts: dict[str, Any] = {
        "n_unified_games": len(eligible_pairs),
        "n_unified_draws_before_singleton_drop": len(df_elig),
        "n_unified_winning_draws_before_singleton_drop": int((df_elig["jackpot_winners"] > 0).sum()),
        "n_candidate_draws_complete_reporting": len(df),
    }

    for sphere, sgrp in df_elig.groupby("cultural_sphere"):
        sgrp = sgrp.copy()
        sgrp["log1p_w"] = np.log1p(sgrp["jackpot_winners"].astype(float))
        sgrp["any_win"] = (sgrp["jackpot_winners"] > 0).astype(float)
        fit_all = _exact_full_dummy_hc3_ols(sgrp, "log1p_w", x_fe, ["game_id", "regime_id", "draw_year"], "game_id")
        fit_any = _exact_full_dummy_hc3_ols(sgrp, "any_win", x_fe, ["game_id", "regime_id", "draw_year"], "game_id")

        spos = sgrp[sgrp["jackpot_winners"] > 0].copy()
        spos["log_w"] = np.log(spos["jackpot_winners"].astype(float))
        fit_pos = _exact_full_dummy_hc3_ols(spos, "log_w", x_fe, ["game_id", "regime_id", "draw_year"], "game_id")
        if not fit_pos or not fit_all:
            continue

        # Direct East & SE Asia digit-8 minus digit-4 contrast with full HC3 covariance (M08!)
        if sphere == "East & SE Asia":
            i8 = x_fe.index("frac_end8")
            i4 = x_fe.index("frac_end4")
            diff_pos = fit_pos["params"]["frac_end8"] - fit_pos["params"]["frac_end4"]
            c_mat = fit_pos["cov_hc3"]
            se_diff = math.sqrt(max(c_mat[i8, i8] + c_mat[i4, i4] - 2.0 * c_mat[i8, i4], 1e-12))
            p_diff = float(2.0 * stats.norm.sf(abs(diff_pos / se_diff)))
            extra_contrasts["east_se_asia_digit8_minus_digit4_pos"] = {
                "beta_diff": round(float(diff_pos), 4),
                "se_hc3": round(float(se_diff), 4),
                "p_two_sided": p_diff,
            }

        b_cal_pos = fit_pos["params"]["frac_cal"]
        b_cal_all = fit_all["params"]["frac_cal"]
        sphere_rows.append({
            "cultural_sphere": sphere,
            "n_games": int(sgrp["game_id"].nunique()),
            "n_countries": int(sgrp["iso2"].nunique()),
            "n_all_draws_fe": fit_all["n_obs"],
            "n_winning_draws_fe": fit_pos["n_obs"],
            "beta_cal_all_log1p": round(float(b_cal_all), 4),
            "p_cal_all_hc3": float(fit_all["p_hc3"]["frac_cal"]),
            "p_cal_all_cluster": float(fit_all["p_cluster"]["frac_cal"]) if pd.notna(fit_all["p_cluster"]["frac_cal"]) else np.nan,
            "beta_cal_any_win": round(float(fit_any["params"]["frac_cal"]), 4) if fit_any else np.nan,
            "beta_cal_pos_logw": round(float(b_cal_pos), 4),
            "pos_mult_0_to_100pct": round(math.exp(b_cal_pos), 2),
            "p_cal_pos_hc3": float(fit_pos["p_hc3"]["frac_cal"]),
            "p_cal_pos_cluster": float(fit_pos["p_cluster"]["frac_cal"]) if pd.notna(fit_pos["p_cluster"]["frac_cal"]) else np.nan,
            "beta_digit8_pos": round(float(fit_pos["params"]["frac_end8"]), 4),
            "p_digit8_hc3": float(fit_pos["p_hc3"]["frac_end8"]),
            "beta_digit4_pos": round(float(fit_pos["params"]["frac_end4"]), 4),
            "p_digit4_hc3": float(fit_pos["p_hc3"]["frac_end4"]),
            "beta_consec_pos": round(float(fit_pos["params"]["n_consec"]), 4),
        })

    sphere_res = pd.DataFrame(sphere_rows).sort_values("beta_cal_pos_logw", ascending=False).reset_index(drop=True)
    sphere_res.to_csv(curated_dir / "conscious_selection_by_sphere.csv", index=False)
    return game_res, sphere_res, extra_contrasts


def compute_double_regressivity_and_tax_illusion(con: duckdb.DuckDBPyConnection, curated_dir: Path) -> dict[str, Any]:
    """Study 4 (Q5): Observed-Only Realized RTP vs Gini (with Brazil LOO sensitivity, C15/M4/M09) & Tax Illusion."""
    ec = con.execute("""
        SELECT * FROM v_country_economics
        WHERE accounting_basis = 'GROSS_SALES' AND total_sales_usd IS NOT NULL
    """).df()

    results: dict[str, Any] = {}
    # Strictly observed-only realized RTP (weighted_rtp_pct is already NULL unless prizes_coverage_pct >= 80%, C15!)
    sub_all = ec.dropna(subset=["gini_index", "weighted_rtp_pct"])
    sub_pure = sub_all[~sub_all["includes_blended_casino_sports"].astype(bool)]
    sub_pure_nobr = sub_pure[sub_pure["iso2"] != "BR"]

    def _corr_pair(d: pd.DataFrame, x: str, y: str) -> dict[str, Any]:
        if len(d) < 6:
            return {}
        r, p = stats.pearsonr(d[x], d[y])
        rho, pr = stats.spearmanr(d[x], d[y])
        return {"n": len(d), "pearson_r": round(float(r), 3), "pearson_p": round(float(p), 5), "spearman_rho": round(float(rho), 3), "spearman_p": round(float(pr), 5)}

    results["gini_vs_rtp_all_observed"] = _corr_pair(sub_all, "gini_index", "weighted_rtp_pct")
    results["gini_vs_rtp_pure_observed"] = _corr_pair(sub_pure, "gini_index", "weighted_rtp_pct")
    results["gini_vs_rtp_pure_no_brazil"] = _corr_pair(sub_pure_nobr, "gini_index", "weighted_rtp_pct")

    sub_post = sub_pure.dropna(subset=["post_tax_effective_rtp_top_pct"])
    sub_post_nobr = sub_post[sub_post["iso2"] != "BR"]
    results["gini_vs_post_tax_scenario_pure"] = _corr_pair(sub_post, "gini_index", "post_tax_effective_rtp_top_pct")
    results["gini_vs_post_tax_scenario_no_brazil"] = _corr_pair(sub_post_nobr, "gini_index", "post_tax_effective_rtp_top_pct")

    sub_ppp = ec.dropna(subset=["gdp_per_capita_ppp_usd", "sales_per_capita_ppp"])
    sub_ppp_pure = sub_ppp[~sub_ppp["includes_blended_casino_sports"].astype(bool)]
    if len(sub_ppp_pure) >= 10:
        rho_s, p_s = stats.spearmanr(sub_ppp_pure["gdp_per_capita_ppp_usd"], sub_ppp_pure["sales_per_capita_ppp"])
        rho_g, p_g = stats.spearmanr(sub_ppp_pure["gdp_per_capita_ppp_usd"], sub_ppp_pure["sales_pct_gdp"])
        results["ppp_income_scaling_pure"] = {
            "n": len(sub_ppp_pure),
            "rho_sales_pc_ppp": round(float(rho_s), 3), "p_sales_pc_ppp": round(float(p_s), 6),
            "rho_sales_pct_gdp": round(float(rho_g), 3), "p_sales_pct_gdp": round(float(p_g), 4),
        }

    # Separate single-jackpot windfalls from multi-series national pools (e.g. es_el_gordo_navidad) (M16/M09!)
    jr = con.execute("""
        SELECT jr.*, g.game_name, c.country_name_en, c.region
        FROM jackpot_records jr
        LEFT JOIN games g ON jr.game_id = g.game_id
        LEFT JOIN countries c ON jr.iso2 = c.iso2
        WHERE jr.advertised_jackpot_usd > 0 AND jr.estimated_net_takehome_usd > 0
          AND COALESCE(jr.payout_option, '') <> 'fixed_series_pool'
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
        haircut_summary.to_csv(curated_dir / "jackpot_haircut_by_country.csv", index=False)
        results["top_haircuts"] = haircut_summary.head(15).to_dict(orient="records")

    return results


def run_novel_studies(
    db_path: Path = DATA_DB / "lottery_atlas.duckdb",
    curated_dir: Path = DATA_CURATED,
    report_path: Path = REPO_ROOT / "research" / "NOVEL_EMPIRICAL_STUDIES.md",
) -> None:
    con = duckdb.connect(str(db_path), read_only=True)

    print("1) Computing Hardened Global Lottery Gini Index (Study 1)...")
    gini_df, gini_excl = compute_lottery_gini(con, curated_dir)
    print(f"   -> Valid disjoint Lottery Gini for {len(gini_df)} games ({len(gini_excl)} excluded cleanly)")

    print("2) Computing Multi-Decade Matrix Jackpot Fatigue Panel + Fixed 1990 Cohort (Study 2)...")
    evol_df, dec_df, cohort_df, meta_s2 = compute_jackpot_fatigue_panel(con, curated_dir)
    print(f"   -> Tracked {meta_s2['n_multi_regime_games']} multi-regime matrix games ({meta_s2['n_multi_regime_regimes']} regimes) out of {meta_s2['n_dated_matrix_games']} dated matrix games ({meta_s2['n_dated_matrix_regimes']} regimes); 1990 cohort n={int(cohort_df.iloc[0]['cohort_1990_n_active']) if not cohort_df.empty else 0}")

    print("3) Computing Unified Cross-Cultural Conscious Selection Tax (Study 3)...")
    game_cs, sphere_cs, extra_c = compute_conscious_selection_study(con, curated_dir)
    print(f"   -> Analyzed {len(game_cs)} eligible single-regime games ({extra_c.get('n_unified_draws_before_singleton_drop', 0):,} unified draws) & {len(sphere_cs)} cultural regions/countries")

    print("4) Computing Observed-Only Double Regressivity & Tax Illusion (Study 4)...")
    econ_res = compute_double_regressivity_and_tax_illusion(con, curated_dir)
    print("   -> Observed pure-lottery RTP vs Gini:", econ_res.get("gini_vs_rtp_pure_observed"), "| excl. BR:", econ_res.get("gini_vs_rtp_pure_no_brazil"))

    # Format sphere table cleanly (replace NaN cluster SEs on n=1 spheres with '—' instead of literal 'nan', N03!)
    sp_disp = sphere_cs.copy()
    if not sp_disp.empty:
        for pc in ("p_cal_all_hc3", "p_cal_all_cluster", "p_cal_pos_hc3", "p_cal_pos_cluster", "p_digit8_hc3", "p_digit4_hc3"):
            sp_disp[pc] = sp_disp[pc].map(_fmt_p)
        sp_disp = sp_disp.astype(object).where(pd.notna(sp_disp), "—")
    game_disp = game_cs.copy()
    if not game_disp.empty:
        game_disp = game_disp.astype(object).where(pd.notna(game_disp), "—")

    g_obs = econ_res.get("gini_vs_rtp_pure_observed", {})
    g_nobr = econ_res.get("gini_vs_rtp_pure_no_brazil", {})
    g_post = econ_res.get("gini_vs_post_tax_scenario_pure", {})
    g_post_nobr = econ_res.get("gini_vs_post_tax_scenario_no_brazil", {})
    ppp_sc = econ_res.get("ppp_income_scaling_pure", {})
    c84 = extra_c.get("east_se_asia_digit8_minus_digit4_pos", {})
    tier_counts = gini_df["evidence_tier"].value_counts().to_dict() if not gini_df.empty else {}
    n_exact_gini = tier_counts.get("exact_full_pool", 0) + tier_counts.get("exact_fixed_table", 0)
    n_enum_gini = tier_counts.get("exact_conditioned_enumeration", 0)
    n_partial_gini = tier_counts.get("partial_rescaled_approx", 0)

    lines = [
        "# Lotteries of the World v2.0 — Four Hardened Cross-National Empirical Studies",
        "",
        f"Every table, sensitivity test, and regression below was computed reproducibly from `{db_path.name}` following full pre-Zenodo audit remediation (zero non-disjoint bet menus, zero invented start dates, zero double-taxed Brazil RTP, strict `(game_id, regime_id)` unification excluding positive-only winner-reporting eras, and exact absorbed-leverage HC3 + game-clustered inference).",
        "",
        "---",
        "",
        "## Study 1 — The Global \"Lottery Gini\": Prize Concentration Across Single-Ticket National Lotteries",
        "",
        f"Prize-concentration coefficients computed across **{len(gini_df)} eligible single-ticket games** ({len(gini_excl)} games excluded for non-disjoint bet menus or missing Tier-1 odds, logged in `lottery_gini_exclusions.csv`), explicitly separated by **`evidence_tier`**: **{tier_counts.get('exact_full_pool', 0)} exact full-pool share tables** (`pool_share_sum >= 99.9%`), **{tier_counts.get('exact_fixed_table', 0)} exact fixed-prize tables** (`{n_exact_gini}` exact statutory tables total), **{n_enum_gini} deterministic 100,000-ticket conditioned enumeration (`es_el_nino`, exact €14.000M prize pool)**, and **{n_partial_gini} partial-pool rescaled approximations** (flagged in `evidence_tier = 'partial_rescaled_approx'` whenever covered pool-share sum `< 99.9%` because omitted lower-tier mass makes their Gini approximate). We separate **Winner-Gini** from **All-Ticket Gini** ($G_{{\\text{{all}}}} = (1 - H) + H \\cdot G_{{\\text{{winner}}}}$).",
        "",
        "### Most Egalitarian National Lotteries (Lowest All-Ticket Gini — Check `evidence_tier`)",
        "",
        gini_df[["iso2", "game_id", "game_name", "mechanic_family", "evidence_tier", "top_tier_odds", "overall_hit_rate_pct", "winner_gini", "all_ticket_gini"]].head(15).to_markdown(index=False),
        "",
        "### Most Top-Concentrated National Lotteries (Highest Winner-Gini — Check `evidence_tier`)",
        "",
        gini_df.sort_values("winner_gini", ascending=False)[["iso2", "game_id", "game_name", "mechanic_family", "evidence_tier", "top_tier_odds", "overall_hit_rate_pct", "winner_gini", "all_ticket_gini"]].head(15).to_markdown(index=False),
        "",
        "### By Evidence Tier & Mechanic Family (Median Gini & Hit Rate)",
        "",
        gini_df.groupby("evidence_tier").agg(
            n_games=("game_id", "count"),
            median_hit_rate_pct=("overall_hit_rate_pct", "median"),
            median_winner_gini=("winner_gini", "median"),
            median_all_ticket_gini=("all_ticket_gini", "median"),
        ).round(4).to_markdown(),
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
        "## Study 2 — Multi-Decade Matrix Lottery Odds Evolution (1960–2026 & Fixed 1990 Cohort)",
        "",
        f"Across **{meta_s2['n_dated_matrix_regimes']} dated matrix rule regimes** spanning **{meta_s2['n_dated_matrix_games']} matrix games** (strictly excluding passive raffles, hybrids such as `no_extra`, and undated regimes), exactly **{meta_s2['n_multi_regime_games']} multi-regime games** (accounting for **{meta_s2['n_multi_regime_regimes']} dated regimes**) underwent documented rule reforms:",
        f"- **Expanded harder (odds raised):** {int((evol_df['direction'] == 'expanded_harder').sum())} games",
        f"- **Reduced easier (redesign / lower odds):** {int((evol_df['direction'] == 'rolled_back_easier').sum())} games *(note: Argentina `ar_loto_plus` 0.04× reflects a top-prize event redefinition from matching 6/42 + 2/10 Jackpot balls to matching 6/46 while the extra ball became a multiplier)*",
        f"- **Unchanged jackpot odds across reforms:** {int((evol_df['direction'] == 'unchanged_odds').sum())} games",
        "",
        "### Fixed 1990 Matrix Cohort Trajectory (Isolating Within-Game Escalation From Entry Composition)",
        "",
        cohort_df.to_markdown(index=False) if not cohort_df.empty else "_No 1990 cohort data._",
        "",
        "### All Active Dated Matrix Lotteries by Checkpoint (1960–2026)",
        "",
        dec_df.to_markdown(index=False) if not dec_df.empty else "_No checkpoint data._",
        "",
        "### Top 15 Steepest Matrix Escalations",
        "",
        evol_df[evol_df["direction"] == "expanded_harder"].head(15).to_markdown(index=False),
        "",
        "---",
        "",
        "## Study 3 — Cross-Cultural \"Conscious Selection\" & Winner Crowding (Strict Unified Single-Regime Sample)",
        "",
        f"Starting from `{extra_c.get('n_candidate_draws_complete_reporting', 0):,}` primary matrix draws (`N >= 35`, `5 <= k <= 7`, excluding placeholder zeros and selective positive-only reporting eras `us_nj_pick_6 < 2015-03-09` and `pl_lotto < 2014-02-01`), both the per-game table and pooled fixed-effects models share the **exact same unified `(game_id, regime_id)` sample**: **{len(game_cs)} single-regime games** totaling **`{extra_c.get('n_unified_draws_before_singleton_drop', 0):,}` all-draw observations** (`{int(sphere_cs['n_all_draws_fe'].sum()) if not sphere_cs.empty else 0:,}` after absorbing singleton `(game_id, regime_id, draw_year)` cells) and **`{extra_c.get('n_unified_winning_draws_before_singleton_drop', 0):,}` positive-winner draws** (`{int(sphere_cs['n_winning_draws_fe'].sum()) if not sphere_cs.empty else 0:,}` after singleton removal; each regime has `>= 100` draws & `>= 25` winning draws; strict calendar domain `1 <= x <= 31`). We estimate within-`(game_id, regime_id, draw_year)` fixed-effects models for BOTH **zero-inclusive $\\ln(1 + \\text{{winners}})$** and **positive-only $\\ln(\\text{{winners}} \\mid w \\ge 1)$**, reporting exact full-dummy absorbed-leverage HC3 AND game-clustered p-values (`—` denotes undefined cluster SE when a sphere contains only 1 game). *(Caution: spheres with `< 5` eligible games lack statistical power for cluster-level cultural generalization; single-country spheres are labeled explicitly.)*",
        "",
        "### Pooled Within-FE Results by Cultural Region / Country",
        "",
        sp_disp[["cultural_sphere", "n_games", "n_countries", "n_all_draws_fe", "n_winning_draws_fe", "beta_cal_all_log1p", "p_cal_all_hc3", "p_cal_all_cluster", "beta_cal_pos_logw", "pos_mult_0_to_100pct", "p_cal_pos_hc3", "p_cal_pos_cluster"]].to_markdown(index=False) if not sp_disp.empty else "_Insufficient pooled data._",
        "",
        (f"- **East & SE Asia Direct Auspicious-8 vs. Tetraphobic-4 Contrast (positive FE, full HC3):** $\\hat{{\\beta}}_8 - \\hat{{\\beta}}_4 = {c84.get('beta_diff')}$ (SE = `{c84.get('se_hc3')}`, two-sided $p = {_fmt_p(c84.get('p_two_sided'))}$)." if c84 else "- **East & SE Asia Direct Auspicious-8 vs. Tetraphobic-4 Contrast:** _Not estimated in this build (no eligible East & SE Asia complete-winner matrix series remains after Zenodo package rights exclusions; available in `local_full` via Singapore Toto)._"),
        "",
        "### Per-Game Within-Single-Regime Calendar-Number (`1–31`) Sharing Ratios (Top 20)",
        "",
        game_disp[["iso2", "cultural_sphere", "game_id", "regime_id", "main_pool_n", "n_draws", "n_winning_draws", "calendar_sharing_ratio", "spearman_rho_cal_all", "ols_beta_frac_cal_cond"]].head(20).to_markdown(index=False) if not game_disp.empty else "_No per-game regressions._",
        "",
        "---",
        "",
        "## Study 4 — Ecological Payout-Inequality Exploration & The Global Jackpot Haircut",
        "",
        "*Note: Cross-country ecological associations below are exploratory and cannot establish household incidence. Realized weighted RTP strictly requires $\\ge 80\\%$ observed prize-turnover coverage (excluding nominal-assumed RTP countries), and Brazil (`BR`) is stored on its audited gross pre-IRRF basis (`42.11%`) to prevent double taxation.*",
        "",
        f"- **Pure-Lottery Observed Realized Gross RTP vs. Income Gini (`n={g_obs.get('n')}`):** Pearson $r = {g_obs.get('pearson_r')}$ ($p = {g_obs.get('pearson_p')}$), Spearman $\\rho = {g_obs.get('spearman_rho')}$ ($p = {g_obs.get('spearman_p')}$).",
        f"  - *Leave-one-out sensitivity excluding Brazil (`n={g_nobr.get('n')}`):* Pearson $r = {g_nobr.get('pearson_r')}$ ($p = {g_nobr.get('pearson_p')}$), Spearman $\\rho = {g_nobr.get('spearman_rho')}$ ($p = {g_nobr.get('spearman_p')}$).",
        f"- **Pure-Lottery Top-Rate Statutory Post-Tax Scenario RTP vs. Income Gini (`n={g_post.get('n')}`):** Pearson $r = {g_post.get('pearson_r')}$ ($p = {g_post.get('pearson_p')}$), Spearman $\\rho = {g_post.get('spearman_rho')}$ ($p = {g_post.get('spearman_p')}$); *excluding Brazil (`n={g_post_nobr.get('n')}`):* $r = {g_post_nobr.get('pearson_r')}$ ($p = {g_post_nobr.get('pearson_p')}$).",
        f"- **PPP Income Scaling (Pure-Lottery Gross Core, `n={ppp_sc.get('n')}`):** PPP GDP/capita correlates positively with PPP lottery spend/capita (Spearman $\\rho = {ppp_sc.get('rho_sales_pc_ppp')}$, $p = {ppp_sc.get('p_sales_pc_ppp')}$), while no statistically significant association is detected with `sales_pct_gdp` ($\\rho = {ppp_sc.get('rho_sales_pct_gdp')}$, $p = {ppp_sc.get('p_sales_pct_gdp')}$; non-rejection does not establish exact invariance).",
        "",
        "### Tax & Annuity Haircuts Across Single-Jackpot Records (Excl. Multi-Series National Pools like *El Gordo*)",
        "",
        pd.DataFrame(econ_res.get("top_haircuts", [])).to_markdown(index=False) if econ_res.get("top_haircuts") else "_No haircut data._",
        "",
    ]

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote hardened novel empirical studies report -> {report_path}")
    con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run 4 hardened empirical studies on Lotteries of the World.")
    parser.add_argument("--db", type=Path, default=DATA_DB / "lottery_atlas.duckdb")
    parser.add_argument("--curated-dir", type=Path, default=DATA_CURATED)
    parser.add_argument("--report", type=Path, default=REPO_ROOT / "research" / "NOVEL_EMPIRICAL_STUDIES.md")
    args = parser.parse_args()
    run_novel_studies(db_path=args.db, curated_dir=args.curated_dir, report_path=args.report)


if __name__ == "__main__":
    main()
