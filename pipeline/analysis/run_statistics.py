"""Regime-aware statistical distribution & comparative analysis engine for Lottery Atlas.

Implements exact without-replacement finite-population chi-square corrections (Joe 1993),
exact hypergeometric sum & lag-1 repeat expectations, consecutive-pair combinatorics,
passive-ticket ending-digit (terminaciones) uniformity, and Benjamini-Hochberg FDR control.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from pipeline.schema import DATA_CURATED, DATA_DB, REPO_ROOT


def _parse_int_list(s: Any) -> list[int]:
    if s is None or (isinstance(s, float) and math.isnan(s)):
        return []
    txt = str(s).strip()
    if not txt:
        return []
    try:
        vals = json.loads(txt)
        if isinstance(vals, list):
            return [int(x) for x in vals]
    except Exception:
        pass
    return []


def analyze_matrix_regime(
    game_id: str,
    regime_id: str,
    iso2: str,
    game_name: str,
    sub_df: pd.DataFrame,
    reg_meta: dict[str, Any] | None,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Run exact finite-population uniformity & structural diagnostics for a matrix draw regime."""
    parsed_main = [lst for lst in (_parse_int_list(x) for x in sub_df["main_numbers"]) if lst]
    if len(parsed_main) < 20:
        return None, []

    # Determine expected k and [min_val, max_val] from regime metadata or empirical mode
    k_counts = Counter(len(x) for x in parsed_main)
    emp_k = k_counts.most_common(1)[0][0]
    if reg_meta and pd.notna(reg_meta.get("main_pick_k")) and int(reg_meta["main_pick_k"]) > 0:
        k = int(reg_meta["main_pick_k"])
    else:
        k = emp_k

    # Special handling for games with distinct positional domains or upstream sorted-union formatting:
    # 1) Canadian WCLC Western Extra (7-dig) & ALC TAG (6-dig): pos 0 is officially 1..6, pos 1..end are 0..9.
    #    Test the uniform 0..9 positions (pos 1..end) cleanly so pos 0's 1..6 rule does not trigger a false positive.
    # 2) WCLC Western Lightning Lotto: upstream CSV sorted all 6 balls ascending starting Oct 2025, putting b6 in bonus.
    #    Test the true 6-of-49 without-replacement union (main + bonus) cleanly.
    if game_id in {"ca_western_extra", "ca_atlantic_tag"}:
        tix_valid = [
            (idx, [int(ch) for ch in str(t).strip()[1:]])
            for idx, t in zip(sub_df.index, sub_df["ticket_number_str"])
            if str(t).strip().isdigit() and len(str(t).strip()) == k
        ]
        if len(tix_valid) < 20:
            return None, []
        valid_indices = [p[0] for p in tix_valid]
        valid_main = [p[1] for p in tix_valid]
        k = k - 1
    elif game_id == "ca_western_lightning_lotto":
        union_valid = []
        for idx, m_str, b_str in zip(sub_df.index, sub_df["main_numbers"], sub_df["bonus_numbers"]):
            m_lst = _parse_int_list(m_str)
            b_lst = _parse_int_list(b_str)
            comb = sorted(set(m_lst + b_lst))
            if len(comb) == 6:
                union_valid.append((idx, comb))
        if len(union_valid) < 20:
            return None, []
        valid_indices = [p[0] for p in union_valid]
        valid_main = [p[1] for p in union_valid]
        k = 6
    else:
        # Filter to valid length-k draws inside regime
        valid_indices = []
        valid_main = []
        for idx, lst in zip(sub_df.index, (_parse_int_list(x) for x in sub_df["main_numbers"])):
            if len(lst) == k:
                valid_indices.append(idx)
                valid_main.append(lst)

    if len(valid_main) < 20:
        return None, []

    all_flat = [b for draw in valid_main for b in draw]
    min_obs, max_obs = min(all_flat), max(all_flat)

    if reg_meta and pd.notna(reg_meta.get("main_min_val")) and pd.notna(reg_meta.get("main_max_val")):
        min_v = int(reg_meta["main_min_val"])
        max_v = int(reg_meta["main_max_val"])
    elif reg_meta and pd.notna(reg_meta.get("main_pool_n")) and int(reg_meta["main_pool_n"]) > 0:
        min_v = 0 if min_obs == 0 else 1
        max_v = min_v + int(reg_meta["main_pool_n"]) - 1
    else:
        min_v = 0 if min_obs == 0 else 1
        max_v = max_obs

    # Check if all balls within [min_v, max_v] and without replacement
    in_range_pairs = [
        (idx, draw) for idx, draw in zip(valid_indices, valid_main)
        if all(min_v <= b <= max_v for b in draw)
    ]
    n_excluded = len(valid_main) - len(in_range_pairs)
    if len(in_range_pairs) < 20:
        return None, []

    in_idx = [p[0] for p in in_range_pairs]
    draws_clean = [p[1] for p in in_range_pairs]
    n = len(draws_clean)
    pool_n = max_v - min_v + 1
    without_replacement = all(len(set(d)) == k for d in draws_clean)

    # 1. Exact Main Ball Uniformity Test
    counts = Counter(b for d in draws_clean for b in d)
    obs = np.array([counts.get(v, 0) for v in range(min_v, max_v + 1)], dtype=float)
    exp = n * k / pool_n

    naive_chi2 = float(np.sum((obs - exp) ** 2 / exp))
    if game_id == "jp_bingo_5" and pool_n == 40 and k == 8:
        # Stratified 8 independent 1-of-5 blocks (1..5, 6..10, ..., 36..40): sum of 8 independent chi2(4) => exact df=32, corr=1.0
        corr_factor = 1.0
        exact_chi2 = naive_chi2
        df_main = 32
    elif without_replacement and pool_n > k:
        # Exact Joe (1993) / Boland-Pawitan without-replacement correction: (N-1)/(N-k)
        corr_factor = (pool_n - 1.0) / (pool_n - k)
        exact_chi2 = naive_chi2 * corr_factor
        df_main = pool_n - 1
    else:
        corr_factor = 1.0
        exact_chi2 = naive_chi2
        df_main = pool_n - 1
    p_main_exact = float(stats.chi2.sf(exact_chi2, df_main)) if df_main > 0 else np.nan
    p_main_naive = float(stats.chi2.sf(naive_chi2, df_main)) if df_main > 0 else np.nan

    # Per-ball marginal binomial z-scores (exact marginal variance n*p*(1-p) where p=k/N!)
    p_ball = k / pool_n if without_replacement else (1.0 / pool_n)
    sd_ball = math.sqrt(n * p_ball * (1.0 - p_ball)) if without_replacement else math.sqrt(n * k * p_ball * (1.0 - p_ball))
    z_balls = (obs - exp) / sd_ball if sd_ball > 0 else np.zeros_like(obs)
    balls_range = np.arange(min_v, max_v + 1)
    hottest_idx = int(np.argmax(obs))
    coldest_idx = int(np.argmin(obs))

    ball_freq_rows = []
    for v, c_val, z_val in zip(balls_range, obs, z_balls):
        ball_freq_rows.append({
            "game_id": game_id,
            "regime_id": regime_id,
            "iso2": iso2,
            "ball_type": "main",
            "ball_value": int(v),
            "observed_count": int(c_val),
            "expected_count": round(float(exp), 3),
            "n_draws": n,
            "z_score": round(float(z_val), 4),
            "rel_freq_pct": round(100.0 * float(c_val) / n, 4),
        })

    # 2. Sum of main balls vs exact hypergeometric expectation
    sums = np.array([sum(d) for d in draws_clean], dtype=float)
    theo_sum_mean = k * (min_v + max_v) / 2.0
    if without_replacement and pool_n > 1:
        theo_sum_var = k * ((pool_n ** 2 - 1.0) / 12.0) * ((pool_n - k) / (pool_n - 1.0))
    else:
        theo_sum_var = k * ((pool_n ** 2 - 1.0) / 12.0)
    theo_sum_std = math.sqrt(max(theo_sum_var, 1e-12))
    obs_sum_mean = float(np.mean(sums))
    obs_sum_std = float(np.std(sums, ddof=1))
    z_sum_mean = (obs_sum_mean - theo_sum_mean) / (theo_sum_std / math.sqrt(n))
    p_sum_mean = float(2.0 * stats.norm.sf(abs(z_sum_mean)))

    # 3. Consecutive adjacent pairs (x, x+1) in sorted draw
    adj_counts = np.array(
        [sum(1 for a, b in zip(sorted(d), sorted(d)[1:]) if b - a == 1) for d in draws_clean],
        dtype=float,
    )
    obs_adj_mean = float(np.mean(adj_counts))
    theo_adj_mean = (k * (k - 1.0) / pool_n) if (without_replacement and pool_n > 0) else np.nan
    pct_draws_with_consec = float(100.0 * np.mean(adj_counts > 0))

    # 4. Lag-1 ball repeat across consecutive chronological draws
    sorted_sub = sub_df.loc[in_idx].sort_values(["draw_date", "draw_id"])
    chron_sets = [set(_parse_int_list(x)) for x in sorted_sub["main_numbers"]]
    repeats = np.array([len(a & b) for a, b in zip(chron_sets, chron_sets[1:])], dtype=float)
    obs_lag1_mean = float(np.mean(repeats)) if len(repeats) > 0 else np.nan
    if without_replacement and pool_n > 1:
        theo_lag1_mean = (k * k) / pool_n
        theo_lag1_var = (k * k * (pool_n - k) ** 2) / (pool_n * pool_n * (pool_n - 1.0))
        z_lag1 = (obs_lag1_mean - theo_lag1_mean) / math.sqrt(max(theo_lag1_var, 1e-12) / max(len(repeats), 1))
        p_lag1 = float(2.0 * stats.norm.sf(abs(z_lag1)))
    else:
        theo_lag1_mean = np.nan
        z_lag1 = np.nan
        p_lag1 = np.nan

    # 5. Odd ratio & Low-half ratio
    odd_frac = float(np.mean([sum(1 for b in d if b % 2 == 1) / k for d in draws_clean]))
    theo_odd_frac = sum(1 for v in range(min_v, max_v + 1) if v % 2 == 1) / pool_n
    mid = (min_v + max_v) / 2.0
    low_frac = float(np.mean([sum(1 for b in d if b <= mid) / k for d in draws_clean]))

    # 6. Bonus ball uniformity (if present and from an independent lottery drum)
    # Note: Spanish La Primitiva & BonoLoto store [complementario (1..49 main drum), reintegro (0..9 separate drum)]
    # so we test ONLY the separate-drum reintegro (index 1, 0..9). Lototurf's first bonus is a live horse race (not a uniform drum).
    bonus_chi2 = np.nan
    bonus_p = np.nan
    bonus_n_draws = 0
    bonus_m = 0
    bonus_pool_b = 0
    parsed_bonus = [lst for lst in (_parse_int_list(x) for x in sub_df.loc[in_idx, "bonus_numbers"]) if lst]
    if len(parsed_bonus) >= 20:
        b_len_mode = Counter(len(x) for x in parsed_bonus).most_common(1)[0][0]
        b_same_pool = bool(reg_meta.get("bonus_from_same_pool")) if reg_meta and pd.notna(reg_meta.get("bonus_from_same_pool")) else False
        b_clean = [x for x in parsed_bonus if len(x) == b_len_mode]

        # Special clean separation for dual-drum Spanish games: extract pure 0..9 Reintegro drum
        override_bounds: tuple[int, int] | None = None
        skip_non_drum = False
        if game_id in {"es_la_primitiva", "es_bonoloto", "es_el_gordo_primitiva"} and b_len_mode == 2:
            b_clean = [[x[1]] for x in b_clean]
            b_len_mode = 1
            b_same_pool = False
            override_bounds = (0, 9)
        elif game_id == "do_leidsa_loto_mas" and b_len_mode == 1:
            # Single bonus column in W2 is Loto Mas (1..12), separate from Super Mas (1..15)
            override_bounds = (1, 12)
        elif game_id == "es_lototurf":
            if b_len_mode == 2:
                # Index 0 is a live horse race (non-uniform field sizes); index 1 is 0..9 Reintegro drum
                b_clean = [[x[1]] for x in b_clean]
                b_len_mode = 1
                b_same_pool = False
                override_bounds = (0, 9)
            else:
                # Single bonus is live horse race winner, not a uniform ball drum
                skip_non_drum = True

        if len(b_clean) >= 20 and not b_same_pool and not skip_non_drum:
            b_flat = [b for draw in b_clean for b in draw]
            if override_bounds is not None:
                b_min, b_max = override_bounds
            else:
                b_min = int(reg_meta["bonus_min_val"]) if (reg_meta and pd.notna(reg_meta.get("bonus_min_val"))) else (0 if min(b_flat) == 0 else 1)
                b_max = int(reg_meta["bonus_max_val"]) if (reg_meta and pd.notna(reg_meta.get("bonus_max_val"))) else max(b_flat)
            b_in = [d for d in b_clean if all(b_min <= x <= b_max for x in d)]
            b_pool = b_max - b_min + 1
            if len(b_in) >= 20 and b_pool > 1:
                b_counts = Counter(x for d in b_in for x in d)
                b_obs = np.array([b_counts.get(v, 0) for v in range(b_min, b_max + 1)], dtype=float)
                b_exp = len(b_in) * b_len_mode / b_pool
                b_raw = float(np.sum((b_obs - b_exp) ** 2 / b_exp))
                b_wo = all(len(set(d)) == b_len_mode for d in b_in)
                b_corr = ((b_pool - 1.0) / (b_pool - b_len_mode)) if (b_wo and b_pool > b_len_mode) else 1.0
                bonus_chi2 = b_raw * b_corr
                bonus_p = float(stats.chi2.sf(bonus_chi2, b_pool - 1))
                bonus_n_draws = len(b_in)
                bonus_m = b_len_mode
                bonus_pool_b = b_pool
                b_p = b_len_mode / b_pool if b_wo else 1.0 / b_pool
                b_sd = math.sqrt(len(b_in) * b_p * (1.0 - b_p)) if b_wo else math.sqrt(len(b_in) * b_len_mode * b_p * (1.0 - b_p))
                for v, c_val in zip(range(b_min, b_max + 1), b_obs):
                    ball_freq_rows.append({
                        "game_id": game_id,
                        "regime_id": regime_id,
                        "iso2": iso2,
                        "ball_type": "bonus",
                        "ball_value": int(v),
                        "observed_count": int(c_val),
                        "expected_count": round(float(b_exp), 3),
                        "n_draws": len(b_in),
                        "z_score": round(float((c_val - b_exp) / b_sd), 4) if b_sd > 0 else 0.0,
                        "rel_freq_pct": round(100.0 * float(c_val) / len(b_in), 4),
                    })

    dates = sub_df.loc[in_idx, "draw_date"]
    stat_row = {
        "game_id": game_id,
        "regime_id": regime_id,
        "iso2": iso2,
        "game_name": game_name,
        "analysis_type": "matrix_balls",
        "n_draws": n,
        "n_excluded_out_of_regime": n_excluded,
        "first_draw_date": str(dates.min()),
        "last_draw_date": str(dates.max()),
        "main_pick_k": k,
        "main_pool_n": pool_n,
        "main_range": f"{min_v}-{max_v}",
        "without_replacement": without_replacement,
        "chi2_correction_factor": round(corr_factor, 4),
        "main_chi2_exact": round(exact_chi2, 4),
        "main_chi2_naive": round(naive_chi2, 4),
        "main_df": df_main,
        "main_p_value": p_main_exact,
        "main_p_value_naive": p_main_naive,
        "hottest_ball": int(balls_range[hottest_idx]),
        "hottest_count": int(obs[hottest_idx]),
        "hottest_z": round(float(z_balls[hottest_idx]), 3),
        "coldest_ball": int(balls_range[coldest_idx]),
        "coldest_count": int(obs[coldest_idx]),
        "coldest_z": round(float(z_balls[coldest_idx]), 3),
        "max_abs_ball_z": round(float(np.max(np.abs(z_balls))), 3),
        "sum_obs_mean": round(obs_sum_mean, 3),
        "sum_theo_mean": round(theo_sum_mean, 3),
        "sum_obs_std": round(obs_sum_std, 3),
        "sum_theo_std": round(theo_sum_std, 3),
        "sum_mean_z": round(float(z_sum_mean), 3),
        "sum_mean_p": p_sum_mean,
        "consec_pairs_obs_mean": round(obs_adj_mean, 4),
        "consec_pairs_theo_mean": round(float(theo_adj_mean), 4) if pd.notna(theo_adj_mean) else np.nan,
        "pct_draws_with_consec": round(pct_draws_with_consec, 2),
        "lag1_repeat_obs_mean": round(obs_lag1_mean, 4) if pd.notna(obs_lag1_mean) else np.nan,
        "lag1_repeat_theo_mean": round(float(theo_lag1_mean), 4) if pd.notna(theo_lag1_mean) else np.nan,
        "lag1_repeat_z": round(float(z_lag1), 3) if pd.notna(z_lag1) else np.nan,
        "lag1_repeat_p": p_lag1,
        "odd_frac_obs": round(odd_frac, 4),
        "odd_frac_theo": round(theo_odd_frac, 4),
        "low_half_frac_obs": round(low_frac, 4),
        "bonus_n_draws": bonus_n_draws,
        "bonus_pick_m": bonus_m,
        "bonus_pool_b": bonus_pool_b,
        "bonus_chi2_exact": round(float(bonus_chi2), 4) if pd.notna(bonus_chi2) else np.nan,
        "bonus_p_value": bonus_p,
    }
    return stat_row, ball_freq_rows


def analyze_passive_tickets(
    game_id: str,
    iso2: str,
    game_name: str,
    sub_df: pd.DataFrame,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Analyze ending digits (terminaciones 0-9), last-2-digits, and exact repeats for passive raffles."""
    tickets = [str(x).strip() for x in sub_df["ticket_number_str"] if str(x).strip().isdigit()]
    if len(tickets) < 20:
        return None, []
    n = len(tickets)
    last_digits = [int(t[-1]) for t in tickets]
    counts = Counter(last_digits)
    obs = np.array([counts.get(d, 0) for d in range(10)], dtype=float)
    exp = n / 10.0
    chi2_val = float(np.sum((obs - exp) ** 2 / exp))
    p_val = float(stats.chi2.sf(chi2_val, 9))
    sd = math.sqrt(n * 0.1 * 0.9)
    z_vals = (obs - exp) / sd

    # Exact repeated full ticket numbers
    ticket_counts = Counter(tickets)
    repeated_tickets = {k: v for k, v in ticket_counts.items() if v > 1}

    term_rows = []
    for d in range(10):
        term_rows.append({
            "game_id": game_id,
            "iso2": iso2,
            "game_name": game_name,
            "ending_digit": d,
            "observed_count": int(obs[d]),
            "expected_count": round(exp, 2),
            "n_draws": n,
            "share_pct": round(100.0 * obs[d] / n, 2),
            "z_score": round(float(z_vals[d]), 3),
        })

    hottest_d = int(np.argmax(obs))
    coldest_d = int(np.argmin(obs))
    summary = {
        "game_id": game_id,
        "regime_id": f"{game_id}_all_terminaciones",
        "iso2": iso2,
        "game_name": game_name,
        "analysis_type": "passive_ending_digit",
        "n_draws": n,
        "n_excluded_out_of_regime": 0,
        "first_draw_date": str(sub_df["draw_date"].min()),
        "last_draw_date": str(sub_df["draw_date"].max()),
        "main_pick_k": 1,
        "main_pool_n": 10,
        "main_range": "0-9 (ending digit)",
        "without_replacement": False,
        "chi2_correction_factor": 1.0,
        "main_chi2_exact": round(chi2_val, 4),
        "main_chi2_naive": round(chi2_val, 4),
        "main_df": 9,
        "main_p_value": p_val,
        "main_p_value_naive": p_val,
        "hottest_ball": hottest_d,
        "hottest_count": int(obs[hottest_d]),
        "hottest_z": round(float(z_vals[hottest_d]), 3),
        "coldest_ball": coldest_d,
        "coldest_count": int(obs[coldest_d]),
        "coldest_z": round(float(z_vals[coldest_d]), 3),
        "max_abs_ball_z": round(float(np.max(np.abs(z_vals))), 3),
        "sum_obs_mean": np.nan,
        "sum_theo_mean": np.nan,
        "sum_obs_std": np.nan,
        "sum_theo_std": np.nan,
        "sum_mean_z": np.nan,
        "sum_mean_p": np.nan,
        "consec_pairs_obs_mean": np.nan,
        "consec_pairs_theo_mean": np.nan,
        "pct_draws_with_consec": np.nan,
        "lag1_repeat_obs_mean": float(len(repeated_tickets)),  # count of exact repeated full numbers
        "lag1_repeat_theo_mean": np.nan,
        "lag1_repeat_z": np.nan,
        "lag1_repeat_p": np.nan,
        "odd_frac_obs": round(float(np.mean([d % 2 == 1 for d in last_digits])), 4),
        "odd_frac_theo": 0.5,
        "low_half_frac_obs": round(float(np.mean([d <= 4 for d in last_digits])), 4),
        "bonus_n_draws": 0,
        "bonus_pick_m": 0,
        "bonus_pool_b": 0,
        "bonus_chi2_exact": np.nan,
        "bonus_p_value": np.nan,
    }
    return summary, term_rows


def main() -> None:
    db_path = DATA_DB / "lottery_atlas.duckdb"
    con = duckdb.connect(str(db_path))

    draws = con.execute("SELECT * FROM draws").df()
    games = con.execute("SELECT * FROM games").df()
    regimes = con.execute("SELECT * FROM game_rule_regimes").df()

    game_lookup = games.set_index("game_id").to_dict(orient="index") if not games.empty else {}
    regime_lookup = regimes.set_index("regime_id").to_dict(orient="index") if not regimes.empty else {}

    stat_rows: list[dict[str, Any]] = []
    ball_rows: list[dict[str, Any]] = []
    term_rows: list[dict[str, Any]] = []

    if not draws.empty:
        # Matrix & digit games grouped by (game_id, regime_id) — exclude passive_raffle_ticket games
        # whose ticket_number_str is analyzed separately below via ending-digit uniformity
        passive_gids = set(games.loc[games["mechanic_family"] == "passive_raffle_ticket", "game_id"]) if not games.empty else set()
        matrix_draws = draws[(draws["main_numbers"].fillna("").str.strip() != "") & (~draws["game_id"].isin(passive_gids))]
        for (gid, rid), grp in matrix_draws.groupby(["game_id", "regime_id"], dropna=False):
            rid_str = str(rid) if pd.notna(rid) and str(rid).strip() else f"{gid}_unassigned"
            gmeta = game_lookup.get(gid, {})
            rmeta = regime_lookup.get(rid_str)
            iso2 = str(gmeta.get("iso2") or grp["iso2"].iloc[0])
            gname = str(gmeta.get("game_name") or gid)
            srow, bfrows = analyze_matrix_regime(gid, rid_str, iso2, gname, grp, rmeta)
            if srow is not None:
                stat_rows.append(srow)
                ball_rows.extend(bfrows)

        # Passive ticket raffles grouped by game_id (ending digit uniformity ONLY for true passive_raffle_ticket games,
        # never double-testing digits_draw games already tested across all digits above!)
        passive_draws = draws[(draws["ticket_number_str"].fillna("").str.strip() != "") & (draws["game_id"].isin(passive_gids))]
        for gid, grp in passive_draws.groupby("game_id"):
            gmeta = game_lookup.get(gid, {})
            iso2 = str(gmeta.get("iso2") or grp["iso2"].iloc[0])
            gname = str(gmeta.get("game_name") or gid)
            srow, trows = analyze_passive_tickets(gid, iso2, gname, grp)
            if srow is not None:
                stat_rows.append(srow)
                term_rows.extend(trows)

    stats_df = pd.DataFrame(stat_rows)
    if not stats_df.empty:
        # Benjamini-Hochberg FDR multiple-testing correction on main uniformity p-values
        valid_p = stats_df["main_p_value"].notna()
        stats_df["main_q_value_fdr"] = np.nan
        stats_df["reject_uniform_fdr_05"] = False
        if valid_p.sum() > 0:
            reject, qvals, _, _ = multipletests(stats_df.loc[valid_p, "main_p_value"], alpha=0.05, method="fdr_bh")
            stats_df.loc[valid_p, "main_q_value_fdr"] = qvals
            stats_df.loc[valid_p, "reject_uniform_fdr_05"] = reject

        valid_bp = stats_df["bonus_p_value"].notna()
        stats_df["bonus_q_value_fdr"] = np.nan
        stats_df["reject_bonus_uniform_fdr_05"] = False
        if valid_bp.sum() > 0:
            reject_b, qvals_b, _, _ = multipletests(stats_df.loc[valid_bp, "bonus_p_value"], alpha=0.05, method="fdr_bh")
            stats_df.loc[valid_bp, "bonus_q_value_fdr"] = qvals_b
            stats_df.loc[valid_bp, "reject_bonus_uniform_fdr_05"] = reject_b

        stats_df = stats_df.sort_values(["main_p_value", "n_draws"], ascending=[True, False]).reset_index(drop=True)

    balls_df = pd.DataFrame(ball_rows)
    terms_df = pd.DataFrame(term_rows)

    stats_df.to_csv(DATA_CURATED / "draw_statistics.csv", index=False)
    stats_df.to_parquet(DATA_CURATED / "draw_statistics.parquet", index=False)
    balls_df.to_csv(DATA_CURATED / "ball_frequencies.csv", index=False)
    balls_df.to_parquet(DATA_CURATED / "ball_frequencies.parquet", index=False)
    terms_df.to_csv(DATA_CURATED / "terminaciones_statistics.csv", index=False)

    # Persist into DuckDB
    if not stats_df.empty:
        con.execute("CREATE OR REPLACE TABLE draw_statistics AS SELECT * FROM read_parquet(?)", [(DATA_CURATED / "draw_statistics.parquet").as_posix()])
        con.execute("""
            CREATE OR REPLACE VIEW v_hardware_vs_uniformity AS
            SELECT
                ds.game_id,
                ds.regime_id,
                ds.iso2,
                ds.game_name,
                ds.analysis_type,
                ds.n_draws,
                ds.first_draw_date,
                ds.last_draw_date,
                ds.main_chi2_exact,
                ds.main_df,
                CASE WHEN ds.main_df > 0 THEN ds.main_chi2_exact / ds.main_df ELSE NULL END AS reduced_chi2,
                ds.main_p_value,
                ds.main_q_value_fdr,
                ds.reject_uniform_fdr_05,
                hw.draw_mechanism_type,
                hw.machine_manufacturer,
                hw.machine_model,
                hw.ball_material,
                hw.ball_weight_grams,
                hw.n_ball_sets_rotated,
                hw.rng_migration_year,
                hw.independent_audit_body
            FROM draw_statistics ds
            LEFT JOIN draw_hardware_and_rng hw ON ds.game_id = hw.game_id
            ORDER BY ds.main_p_value ASC NULLS LAST
        """)
    if not balls_df.empty:
        con.execute("CREATE OR REPLACE TABLE ball_frequencies AS SELECT * FROM read_parquet(?)", [(DATA_CURATED / "ball_frequencies.parquet").as_posix()])
    if not terms_df.empty:
        con.execute("CREATE OR REPLACE TABLE terminaciones_statistics AS SELECT * FROM read_csv_auto(?)", [(DATA_CURATED / "terminaciones_statistics.csv").as_posix()])

    print(f"Analyzed {len(stats_df)} game-regimes across {stats_df['game_id'].nunique() if not stats_df.empty else 0} games.")
    if not stats_df.empty:
        n_raw_sig = int((stats_df["main_p_value"] < 0.05).sum())
        n_fdr_sig = int(stats_df["reject_uniform_fdr_05"].sum())
        print(f"  Raw p < 0.05 (before multiple-testing correction): {n_raw_sig}/{len(stats_df)}")
        print(f"  BH-FDR q < 0.05 (statistically significant departure from uniformity): {n_fdr_sig}/{len(stats_df)}")
    con.close()


if __name__ == "__main__":
    main()
