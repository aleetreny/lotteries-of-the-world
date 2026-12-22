#!/usr/bin/env python3
"""Deep statistical & forensic dissection of the 4 Wave-3 newly flagged BH-FDR anomalies:
1. ca_ontario_daily_keno (OLG Ontario Daily Keno 20/70, 2014-2026)
2. de_spiel_77 (WestLotto Official Spiel 77 7-digit, 1975-2022) + sister control de_super_6 (1991-2022)
3. ca_quebec_banco (Loto-Québec Banco 20/70, 1989-2026)
4. ua_keno (Ukraine UNL Keno 20/80, 2001-2026)

Read-only against data/db/lottery_atlas.duckdb; writes diagnostic JSON to
data/raw/agent_w4_complete_hardware_participation_prices/wave4_anomalies_stats.json.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

REPO = Path("/Users/alejandrotreny/Proyectos/lottery")
OUT_JSON = REPO / "data/raw/agent_w4_complete_hardware_participation_prices/wave4_anomalies_stats.json"


def joe_chi2_matrix(ball_lists: list[list[int]], n_pool: int, k_pick: int) -> dict[str, Any]:
    """Exact Joe (1993) without-replacement chi-square test for k-of-N draws."""
    m = len(ball_lists)
    if m == 0:
        return {"n_draws": 0}
    counts = np.zeros(n_pool, dtype=np.int64)
    for bl in ball_lists:
        for b in bl:
            if 1 <= b <= n_pool:
                counts[b - 1] += 1
    exp = m * k_pick / n_pool
    # Exact variance of count_i: m * p * (1-p), where p = k/N
    # Pearson chi2 = sum((O-E)^2 / E); Joe correction multiplies by (N-1)/(N-k)
    pearson = float(np.sum((counts - exp) ** 2 / exp))
    joe_factor = (n_pool - 1.0) / (n_pool - k_pick)
    chi2_exact = pearson * joe_factor
    df = n_pool - 1
    p_val = float(stats.chi2.sf(chi2_exact, df))
    sd = math.sqrt(m * (k_pick / n_pool) * (1.0 - k_pick / n_pool))
    z = (counts - exp) / sd
    top_idx = np.argsort(z)[::-1][:5]
    bot_idx = np.argsort(z)[:5]
    return {
        "n_draws": m,
        "expected_per_ball": round(exp, 2),
        "chi2_exact": round(chi2_exact, 4),
        "df": df,
        "p_value": p_val,
        "counts": counts.tolist(),
        "z_scores": [round(float(x), 3) for x in z],
        "hottest": [(int(i + 1), int(counts[i]), round(float(z[i]), 3)) for i in top_idx],
        "coldest": [(int(i + 1), int(counts[i]), round(float(z[i]), 3)) for i in bot_idx],
    }


def block_10_profile(counts: list[int], n_draws: int, n_pool: int, k_pick: int) -> list[dict[str, Any]]:
    """10-ball block summary with exact hypergeometric variance."""
    arr = np.array(counts, dtype=float)
    out = []
    for start in range(1, n_pool + 1, 10):
        end = min(start + 9, n_pool)
        b_size = end - start + 1
        obs = float(arr[start - 1 : end].sum())
        exp = n_draws * k_pick * b_size / n_pool
        # Exact variance of sum of balls in a block of size B in 1 draw of k from N:
        # Hypergeometric(N, B, k) variance = k * (B/N) * (1 - B/N) * (N - k) / (N - 1)
        var1 = k_pick * (b_size / n_pool) * (1.0 - b_size / n_pool) * (n_pool - k_pick) / (n_pool - 1.0)
        z = (obs - exp) / math.sqrt(n_draws * var1)
        out.append({
            "block": f"{start:02d}-{end:02d}",
            "obs": int(obs),
            "exp": round(exp, 1),
            "ratio": round(obs / exp, 4),
            "z": round(float(z), 3),
        })
    return out


def lag1_and_sum_tests(ball_lists: list[list[int]], n_pool: int, k_pick: int) -> dict[str, Any]:
    """Lag-1 repeat overlap & draw-sum hypergeometric mean test."""
    m = len(ball_lists)
    if m < 2:
        return {}
    sets = [set(x) for x in ball_lists]
    overlaps = [len(sets[i] & sets[i - 1]) for i in range(1, m)]
    obs_ov = float(np.mean(overlaps))
    exp_ov = k_pick * k_pick / n_pool
    # Exact variance of Hypergeometric(N, k, k):
    var_ov = k_pick * (k_pick / n_pool) * (1.0 - k_pick / n_pool) * (n_pool - k_pick) / (n_pool - 1.0)
    z_ov = (obs_ov - exp_ov) / math.sqrt(var_ov / (m - 1))
    p_ov = float(2.0 * stats.norm.sf(abs(z_ov)))

    sums = [sum(x) for x in ball_lists]
    obs_sum = float(np.mean(sums))
    exp_sum = k_pick * (n_pool + 1) / 2.0
    # Variance of sum of k distinct draws from 1..N: k*(N+1)*(N-k)/12
    var_sum = k_pick * (n_pool + 1.0) * (n_pool - k_pick) / 12.0
    z_sum = (obs_sum - exp_sum) / math.sqrt(var_sum / m)
    p_sum = float(2.0 * stats.norm.sf(abs(z_sum)))

    # Exact duplicate consecutive draws & exact duplicate anywhere
    tuples = [tuple(sorted(x)) for x in ball_lists]
    consec_dups = sum(1 for i in range(1, m) if tuples[i] == tuples[i - 1])
    total_unique = len(set(tuples))

    return {
        "n_draws": m,
        "lag1_obs_mean": round(obs_ov, 4),
        "lag1_exp_mean": round(exp_ov, 4),
        "lag1_z": round(float(z_ov), 3),
        "lag1_p": p_ov,
        "sum_obs_mean": round(obs_sum, 3),
        "sum_exp_mean": round(exp_sum, 3),
        "sum_z": round(float(z_sum), 3),
        "sum_p": p_sum,
        "consec_exact_dups": consec_dups,
        "total_exact_dups": m - total_unique,
    }


def analyze_ontario_daily_keno(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    df = con.execute("""
        SELECT draw_id, draw_date, draw_year, main_numbers, extra_label, source_id
        FROM draws
        WHERE game_id = 'ca_ontario_daily_keno'
        ORDER BY draw_date, extra_label
    """).df()
    df["balls"] = df["main_numbers"].map(json.loads)
    df["session"] = df["extra_label"].map(lambda s: json.loads(s)["session"] if s else "")
    df["ym"] = df["draw_date"].str.slice(0, 7)
    df["qtr"] = df["draw_date"].map(lambda d: f"{d[:4]}-Q{(int(d[5:7])-1)//3 + 1}")

    overall = joe_chi2_matrix(df["balls"].tolist(), 70, 20)

    # By year
    by_year = {}
    for yr, g in df.groupby("draw_year"):
        res = joe_chi2_matrix(g["balls"].tolist(), 70, 20)
        by_year[int(yr)] = {
            "n": res["n_draws"],
            "chi2": res["chi2_exact"],
            "p": res["p_value"],
            "c33": res["counts"][32],
            "z33": res["z_scores"][32],
            "hottest": res["hottest"][:3],
            "coldest": res["coldest"][:3],
        }

    # By quarter (2019-2026)
    by_qtr = {}
    for q, g in df[df["draw_year"] >= 2019].groupby("qtr"):
        res = joe_chi2_matrix(g["balls"].tolist(), 70, 20)
        by_qtr[q] = {
            "n": res["n_draws"],
            "chi2": res["chi2_exact"],
            "p": res["p_value"],
            "z33": res["z_scores"][32],
            "top_ball": res["hottest"][0],
            "bot_ball": res["coldest"][0],
        }

    # Pre (2014-2019), Anomaly (2020-Q2..2024-Q4), Post (2025-2026)
    pre_df = df[df["draw_date"] < "2020-04-01"]
    anom_df = df[(df["draw_date"] >= "2020-04-01") & (df["draw_date"] <= "2024-12-31")]
    post_df = df[df["draw_date"] >= "2025-01-01"]

    pre_res = joe_chi2_matrix(pre_df["balls"].tolist(), 70, 20)
    anom_res = joe_chi2_matrix(anom_df["balls"].tolist(), 70, 20)
    post_res = joe_chi2_matrix(post_df["balls"].tolist(), 70, 20)

    # Midday vs Evening in anomaly window
    mid_anom = joe_chi2_matrix(anom_df[anom_df["session"] == "midday"]["balls"].tolist(), 70, 20)
    eve_anom = joe_chi2_matrix(anom_df[anom_df["session"] == "evening"]["balls"].tolist(), 70, 20)
    r_me, p_me = stats.pearsonr(mid_anom["counts"], eve_anom["counts"])

    # Midday vs Evening in pre & post
    mid_pre = joe_chi2_matrix(pre_df[pre_df["session"] == "midday"]["balls"].tolist(), 70, 20)
    eve_pre = joe_chi2_matrix(pre_df[pre_df["session"] == "evening"]["balls"].tolist(), 70, 20)
    r_me_pre, p_me_pre = stats.pearsonr(mid_pre["counts"], eve_pre["counts"])

    mid_post = joe_chi2_matrix(post_df[post_df["session"] == "midday"]["balls"].tolist(), 70, 20)
    eve_post = joe_chi2_matrix(post_df[post_df["session"] == "evening"]["balls"].tolist(), 70, 20)
    r_me_post, p_me_post = stats.pearsonr(mid_post["counts"], eve_post["counts"])

    # Exact changepoint scan using anomaly-window signed profile weight w_b = z_b (learned on 2021-2023 core)
    core_df = df[(df["draw_date"] >= "2021-01-01") & (df["draw_date"] <= "2023-12-31")]
    core_res = joe_chi2_matrix(core_df["balls"].tolist(), 70, 20)
    w = np.array(core_res["z_scores"])
    # Score every draw by dot product of indicator vector with w (standardized)
    scores = np.array([sum(w[b - 1] for b in bl) for bl in df["balls"]])
    df["profile_score"] = scores
    monthly = df.groupby("ym").agg(
        n=("draw_id", "count"),
        mean_score=("profile_score", "mean"),
        b33_rate=("balls", lambda s: np.mean([33 in x for x in s])),
    ).reset_index()

    # Daily changepoint near 2020-01..2020-07 and 2024-07..2025-03
    onset_sub = df[(df["draw_date"] >= "2019-06-01") & (df["draw_date"] <= "2021-01-01")].reset_index(drop=True)
    best_on = (0.0, "")
    s_on = onset_sub["profile_score"].values
    for idx in range(50, len(s_on) - 50):
        t_stat, _ = stats.ttest_ind(s_on[idx:], s_on[:idx], equal_var=False)
        if t_stat > best_on[0]:
            best_on = (float(t_stat), onset_sub.loc[idx, "draw_date"])

    offset_sub = df[(df["draw_date"] >= "2024-01-01") & (df["draw_date"] <= "2026-06-01")].reset_index(drop=True)
    best_off = (0.0, "")
    s_off = offset_sub["profile_score"].values
    for idx in range(50, len(s_off) - 50):
        t_stat, _ = stats.ttest_ind(s_off[:idx], s_off[idx:], equal_var=False)
        if t_stat > best_off[0]:
            best_off = (float(t_stat), offset_sub.loc[idx, "draw_date"])

    # Within-day Midday-Evening overlap in anomaly window
    piv = anom_df.pivot_table(index="draw_date", columns="session", values="balls", aggfunc="first").dropna()
    same_day_ov = [len(set(r["midday"]) & set(r["evening"])) for _, r in piv.iterrows()]

    # Check exact mod-k patterns in anomaly window
    mod_tests = {}
    c_arr = np.array(anom_res["counts"])
    for mod in [2, 3, 4, 5, 7, 10]:
        groups = [c_arr[[i for i in range(70) if i % mod == r]].mean() for r in range(mod)]
        mod_tests[f"mod_{mod}"] = [round(float(x), 1) for x in groups]

    # Check if there are duplicate draws anywhere or missing dates
    all_dups = lag1_and_sum_tests(df["balls"].tolist(), 70, 20)
    anom_indep = lag1_and_sum_tests(anom_df["balls"].tolist(), 70, 20)
    # Also check year-by-year correlations between 2020-Q2..2020-Q4, 2021, 2022, 2023, 2024
    yr_vecs = {}
    for yr in [2020, 2021, 2022, 2023, 2024]:
        sub = anom_df[anom_df["draw_year"] == yr]
        yr_vecs[yr] = joe_chi2_matrix(sub["balls"].tolist(), 70, 20)["counts"]
    yr_corrs = {}
    yrs = [2020, 2021, 2022, 2023, 2024]
    for i in range(len(yrs)):
        for j in range(i + 1, len(yrs)):
            r_ij, p_ij = stats.pearsonr(yr_vecs[yrs[i]], yr_vecs[yrs[j]])
            yr_corrs[f"{yrs[i]}_vs_{yrs[j]}"] = {"r": round(float(r_ij), 4), "p": float(p_ij)}

    # Sample dates across 2020-2024 for external verification
    sample_dates = [
        "2020-05-15", "2020-09-15", "2021-03-15", "2021-06-01", "2021-11-10",
        "2022-04-20", "2022-10-05", "2023-03-15", "2023-08-22",
        "2024-02-14", "2024-07-04", "2024-11-20", "2025-03-15"
    ]
    sample_draws = df[df["draw_date"].isin(sample_dates)][["draw_date", "session", "main_numbers"]].to_dict(orient="records")

    return {
        "n_total": len(df),
        "date_min": df["draw_date"].min(),
        "date_max": df["draw_date"].max(),
        "overall": {k: v for k, v in overall.items() if k not in ("counts", "z_scores")},
        "pre_2014_2020Q1": {k: v for k, v in pre_res.items() if k not in ("counts", "z_scores")},
        "anom_2020Q2_2024Q4": {
            **{k: v for k, v in anom_res.items() if k not in ("counts", "z_scores")},
            "c33": anom_res["counts"][32],
            "z33": anom_res["z_scores"][32],
            "blocks_10": block_10_profile(anom_res["counts"], anom_res["n_draws"], 70, 20),
            "midday_chi2": mid_anom["chi2_exact"],
            "midday_p": mid_anom["p_value"],
            "evening_chi2": eve_anom["chi2_exact"],
            "evening_p": eve_anom["p_value"],
            "r_midday_evening": round(float(r_me), 4),
            "p_midday_evening": float(p_me),
            "same_day_overlap_mean": round(float(np.mean(same_day_ov)), 4),
            "same_day_overlap_exp": round(20 * 20 / 70, 4),
            "mod_means": mod_tests,
            "indep_tests": anom_indep,
        },
        "post_2025_2026": {
            **{k: v for k, v in post_res.items() if k not in ("counts", "z_scores")},
            "blocks_10": block_10_profile(post_res["counts"], post_res["n_draws"], 70, 20),
            "r_midday_evening": round(float(r_me_post), 4),
            "p_midday_evening": float(p_me_post),
        },
        "r_midday_evening_pre": round(float(r_me_pre), 4),
        "onset_changepoint": {"max_t": round(best_on[0], 3), "date": best_on[1]},
        "offset_changepoint": {"max_t": round(best_off[0], 3), "date": best_off[1]},
        "year_by_year": by_year,
        "quarter_2019_2026": by_qtr,
        "monthly_2019_10_to_2025_06": monthly[(monthly["ym"] >= "2019-10") & (monthly["ym"] <= "2025-06")].round(4).to_dict(orient="records"),
        "inter_year_corrs_2020_2024": yr_corrs,
        "all_indep_tests": all_dups,
        "sample_draws": sample_draws,
    }


def analyze_de_spiel77_and_super6(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    s77 = con.execute("""
        SELECT draw_id, draw_date, draw_year, ticket_number_str, source_id
        FROM draws WHERE game_id = 'de_spiel_77' ORDER BY draw_date
    """).df()
    s6 = con.execute("""
        SELECT draw_id, draw_date, draw_year, ticket_number_str, source_id
        FROM draws WHERE game_id = 'de_super_6' ORDER BY draw_date
    """).df()

    def digit_stats(df: pd.DataFrame, n_digits: int) -> dict[str, Any]:
        strs = df["ticket_number_str"].astype(str).str.zfill(n_digits).tolist()
        m = len(strs)
        if m == 0:
            return {"n": 0}
        mat = np.array([[int(c) for c in s[-n_digits:]] for s in strs])
        pooled = np.bincount(mat.ravel(), minlength=10)
        exp_p = m * n_digits / 10.0
        chi2_p, p_p = stats.chisquare(pooled)
        tubes = {}
        tube_vecs = []
        for pos in range(n_digits):
            c = np.bincount(mat[:, pos], minlength=10)
            ch, pv = stats.chisquare(c)
            tubes[f"pos_{pos+1}"] = {"counts": c.tolist(), "chi2": round(float(ch), 3), "p": float(pv)}
            tube_vecs.append(c)
        # Pairwise inter-tube correlations
        pair_rs = []
        for i in range(n_digits):
            for j in range(i + 1, n_digits):
                r_ij, _ = stats.pearsonr(tube_vecs[i], tube_vecs[j])
                pair_rs.append(float(r_ij))
        # Lag-1 same-position match rate
        lag1_matches = float(np.mean(mat[1:] == mat[:-1])) if m > 1 else None
        # Within-draw adjacent tube match rate
        adj_matches = float(np.mean(mat[:, 1:] == mat[:, :-1]))
        return {
            "n_draws": m,
            "pooled_counts": pooled.tolist(),
            "pooled_exp": round(exp_p, 2),
            "pooled_chi2": round(float(chi2_p), 4),
            "pooled_p": float(p_p),
            "pooled_z": [round(float((pooled[d] - exp_p) / math.sqrt(exp_p * 0.9)), 3) for d in range(10)],
            "tubes": tubes,
            "inter_tube_mean_r": round(float(np.mean(pair_rs)), 4),
            "inter_tube_pos_pairs": f"{sum(1 for r in pair_rs if r > 0)}/{len(pair_rs)}",
            "lag1_same_pos_rate": round(lag1_matches, 5) if lag1_matches is not None else None,
            "adj_tube_match_rate": round(adj_matches, 5),
        }

    s77["dow"] = pd.to_datetime(s77["draw_date"]).dt.day_name()
    s6["dow"] = pd.to_datetime(s6["draw_date"]).dt.day_name()

    # Year by year digit 2+9 share (expected = 20.0%) and chi2
    by_yr = {}
    for yr, g in s77.groupby("draw_year"):
        st = digit_stats(g, 7)
        tot = st["n_draws"] * 7
        d29 = (st["pooled_counts"][2] + st["pooled_counts"][9]) / tot
        by_yr[int(yr)] = {
            "n": st["n_draws"],
            "chi2": st["pooled_chi2"],
            "p": st["pooled_p"],
            "d2": st["pooled_counts"][2],
            "d9": st["pooled_counts"][9],
            "d29_pct": round(100 * d29, 2),
            "counts": st["pooled_counts"],
        }

    # Changepoint scan on d29 count per draw (expected = 1.4 per 7-digit draw)
    s77["d29_cnt"] = s77["ticket_number_str"].astype(str).str.zfill(7).map(lambda s: sum(c in "29" for c in s))
    # Find best contiguous window [i, j) minimizing d29_cnt z-score
    arr = s77["d29_cnt"].values.astype(float)
    cs = np.concatenate([[0.0], np.cumsum(arr - 1.4)])
    # Scan starts and ends in steps of 10 draws (min length 100)
    best_win = (0.0, 0, 0)
    n_tot = len(arr)
    for i in range(0, n_tot - 100, 5):
        for j in range(i + 100, n_tot + 1, 5):
            L = j - i
            diff = cs[j] - cs[i]
            # var of d29_cnt per draw = 7 * 0.2 * 0.8 = 1.12
            z = diff / math.sqrt(L * 1.12)
            if z < best_win[0]:
                best_win = (float(z), i, j)
    # Refine around best_win +- 25 draws
    b_i0, b_j0 = best_win[1], best_win[2]
    for i in range(max(0, b_i0 - 25), min(n_tot - 50, b_i0 + 25)):
        for j in range(max(i + 50, b_j0 - 25), min(n_tot + 1, b_j0 + 25)):
            L = j - i
            z = (cs[j] - cs[i]) / math.sqrt(L * 1.12)
            if z < best_win[0]:
                best_win = (float(z), i, j)

    opt_start_date = s77.iloc[best_win[1]]["draw_date"]
    opt_end_date = s77.iloc[best_win[2] - 1]["draw_date"]

    # Era comparisons
    era_pre = digit_stats(s77[s77["draw_date"] < "1999-01-01"], 7)
    era_99_06 = digit_stats(s77[(s77["draw_date"] >= "1999-01-01") & (s77["draw_date"] <= "2006-12-31")], 7)
    era_opt = digit_stats(s77.iloc[best_win[1] : best_win[2]], 7)
    era_07_14 = digit_stats(s77[(s77["draw_date"] >= "2007-01-01") & (s77["draw_date"] <= "2014-12-31")], 7)
    era_15_22 = digit_stats(s77[s77["draw_date"] >= "2015-01-01"], 7)

    # Wednesday vs Saturday split inside 1999-2006 and inside optimal window!
    sub99 = s77[(s77["draw_date"] >= "1999-01-01") & (s77["draw_date"] <= "2006-12-31")]
    sub_opt = s77.iloc[best_win[1] : best_win[2]]
    wed_99 = digit_stats(sub99[sub99["dow"] == "Wednesday"], 7)
    sat_99 = digit_stats(sub99[sub99["dow"] == "Saturday"], 7)
    wed_opt = digit_stats(sub_opt[sub_opt["dow"] == "Wednesday"], 7)
    sat_opt = digit_stats(sub_opt[sub_opt["dow"] == "Saturday"], 7)

    # Exact same dates in Super 6!
    dates_99 = set(sub99["draw_date"])
    s6_same99 = digit_stats(s6[s6["draw_date"].isin(dates_99)], 6)
    dates_opt = set(sub_opt["draw_date"])
    s6_same_opt = digit_stats(s6[s6["draw_date"].isin(dates_opt)], 6)
    s6_all = digit_stats(s6, 6)

    # Sample draws from 1999-2006 for external cross-check
    sample_dates = [
        "1999-06-05", "2000-03-18", "2001-05-12", "2002-09-07",
        "2003-11-15", "2004-04-17", "2005-07-09", "2006-02-18",
        "2001-05-16", "2004-04-21",
    ]
    samples = s77[s77["draw_date"].isin(sample_dates)][["draw_date", "dow", "ticket_number_str"]].to_dict(orient="records")

    return {
        "n_total": len(s77),
        "date_min": s77["draw_date"].min(),
        "date_max": s77["draw_date"].max(),
        "overall": digit_stats(s77, 7),
        "optimal_d29_window": {
            "start_date": opt_start_date,
            "end_date": opt_end_date,
            "z_d29": round(best_win[0], 3),
            "n_draws": best_win[2] - best_win[1],
            "stats": era_opt,
            "wednesday": wed_opt,
            "saturday": sat_opt,
            "super6_same_dates": s6_same_opt,
        },
        "era_1975_1998": era_pre,
        "era_1999_2006": era_99_06,
        "era_1999_2006_wed": wed_99,
        "era_1999_2006_sat": sat_99,
        "era_1999_2006_super6_control": s6_same99,
        "era_2007_2014": era_07_14,
        "era_2015_2022": era_15_22,
        "super6_overall": s6_all,
        "year_by_year": by_yr,
        "sample_draws": samples,
    }


def analyze_quebec_banco(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    df = con.execute("""
        SELECT draw_id, draw_date, draw_year, main_numbers, source_id
        FROM draws WHERE game_id = 'ca_quebec_banco' ORDER BY draw_date
    """).df()
    df["balls"] = df["main_numbers"].map(json.loads)

    overall = joe_chi2_matrix(df["balls"].tolist(), 70, 20)
    by_year = {}
    for yr, g in df.groupby("draw_year"):
        r = joe_chi2_matrix(g["balls"].tolist(), 70, 20)
        by_year[int(yr)] = {
            "n": r["n_draws"],
            "chi2": r["chi2_exact"],
            "p": r["p_value"],
            "hottest": r["hottest"][:2],
            "coldest": r["coldest"][:2],
        }

    # Era comparisons: 1989-1993, 1994-2013, 1994-2016-02 (physical boulier era!), 2014-2016-02, 2016-02..2026 (RNG era!), 2014-2026
    eras = {
        "1989_1993": df[df["draw_date"] < "1994-01-01"],
        "1994_2013": df[(df["draw_date"] >= "1994-01-01") & (df["draw_date"] <= "2013-12-31")],
        "1994_2016Feb": df[(df["draw_date"] >= "1994-01-01") & (df["draw_date"] < "2016-02-22")],
        "1989_2016Feb": df[df["draw_date"] < "2016-02-22"],
        "2014_2016Feb": df[(df["draw_date"] >= "2014-01-01") & (df["draw_date"] < "2016-02-22")],
        "2014_2026": df[df["draw_date"] >= "2014-01-01"],
        "2016Feb_2026": df[df["draw_date"] >= "2016-02-22"],
    }
    era_stats = {}
    for name, sub in eras.items():
        r = joe_chi2_matrix(sub["balls"].tolist(), 70, 20)
        era_stats[name] = {
            **{k: v for k, v in r.items() if k not in ("counts", "z_scores")},
            "blocks_10": block_10_profile(r["counts"], r["n_draws"], 70, 20),
            "indep": lag1_and_sum_tests(sub["balls"].tolist(), 70, 20),
        }

    # Split half correlation inside 1994-2013 (1994-2003 vs 2004-2013)
    h1 = joe_chi2_matrix(df[(df["draw_year"] >= 1994) & (df["draw_year"] <= 2003)]["balls"].tolist(), 70, 20)
    h2 = joe_chi2_matrix(df[(df["draw_year"] >= 2004) & (df["draw_year"] <= 2013)]["balls"].tolist(), 70, 20)
    r_halves, p_halves = stats.pearsonr(h1["counts"], h2["counts"])

    # Also check 5-year rolling windows
    five_yr = {}
    for start_y in range(1989, 2025, 5):
        sub = df[(df["draw_year"] >= start_y) & (df["draw_year"] < start_y + 5)]
        r = joe_chi2_matrix(sub["balls"].tolist(), 70, 20)
        five_yr[f"{start_y}_{start_y+4}"] = {
            "n": r["n_draws"], "chi2": r["chi2_exact"], "p": r["p_value"],
            "hottest": r["hottest"][:2], "coldest": r["coldest"][:2],
        }

    # Changepoint on profile score learned from 1994-2013
    r94_13 = joe_chi2_matrix(eras["1994_2013"]["balls"].tolist(), 70, 20)
    w = np.array(r94_13["z_scores"])
    df["score"] = [sum(w[b - 1] for b in bl) for bl in df["balls"]]
    yr_score = df.groupby("draw_year")["score"].mean().round(3).to_dict()

    # Check if bias correlates with linear ball number (1..70) or 10-ball block or mod-k
    r_lin, p_lin = stats.pearsonr(np.arange(1, 71), r94_13["counts"])

    sample_dates = ["1995-06-15", "2000-07-01", "2005-05-10", "2010-08-20", "2013-11-15", "2018-04-10"]
    samples = df[df["draw_date"].isin(sample_dates)][["draw_date", "main_numbers"]].to_dict(orient="records")

    return {
        "n_total": len(df),
        "date_min": df["draw_date"].min(),
        "date_max": df["draw_date"].max(),
        "overall": {k: v for k, v in overall.items() if k not in ("counts", "z_scores")},
        "eras": era_stats,
        "split_half_1994_2003_vs_2004_2013": {"r": round(float(r_halves), 4), "p": float(p_halves)},
        "linear_ball_corr_1994_2013": {"r": round(float(r_lin), 4), "p": float(p_lin)},
        "five_yr_blocks": five_yr,
        "year_by_year": by_year,
        "yearly_profile_score": yr_score,
        "sample_draws": samples,
    }


def analyze_ua_keno(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    df = con.execute("""
        SELECT draw_id, draw_date, draw_year, draw_number, main_numbers, source_id
        FROM draws WHERE game_id = 'ua_keno' ORDER BY draw_date
    """).df()
    df["balls"] = df["main_numbers"].map(json.loads)

    overall = joe_chi2_matrix(df["balls"].tolist(), 80, 20)
    by_year = {}
    for yr, g in df.groupby("draw_year"):
        r = joe_chi2_matrix(g["balls"].tolist(), 80, 20)
        by_year[int(yr)] = {
            "n": r["n_draws"],
            "chi2": r["chi2_exact"],
            "p": r["p_value"],
            "hottest": r["hottest"][:3],
            "coldest": r["coldest"][:3],
        }

    # Check 5-year windows and split halves
    five_yr = {}
    for start_y in [2001, 2006, 2011, 2016, 2021]:
        sub = df[(df["draw_year"] >= start_y) & (df["draw_year"] <= start_y + 4)]
        r = joe_chi2_matrix(sub["balls"].tolist(), 80, 20)
        five_yr[f"{start_y}_{start_y+4}"] = {
            "n": r["n_draws"], "chi2": r["chi2_exact"], "p": r["p_value"],
            "hottest": r["hottest"][:3], "coldest": r["coldest"][:3],
        }

    # Check 2022-2026 war-era vs 2001-2021 pre-war!
    pre22 = joe_chi2_matrix(df[df["draw_year"] <= 2021]["balls"].tolist(), 80, 20)
    post22 = joe_chi2_matrix(df[df["draw_year"] >= 2022]["balls"].tolist(), 80, 20)
    r_pre_post, p_pre_post = stats.pearsonr(pre22["counts"], post22["counts"])

    # Check 2001-2010 vs 2011-2020 vs 2021-2026
    d1 = joe_chi2_matrix(df[(df["draw_year"] >= 2001) & (df["draw_year"] <= 2010)]["balls"].tolist(), 80, 20)
    d2 = joe_chi2_matrix(df[(df["draw_year"] >= 2011) & (df["draw_year"] <= 2020)]["balls"].tolist(), 80, 20)
    d3 = joe_chi2_matrix(df[df["draw_year"] >= 2021]["balls"].tolist(), 80, 20)
    r12, p12 = stats.pearsonr(d1["counts"], d2["counts"])
    r23, p23 = stats.pearsonr(d2["counts"], d3["counts"])
    r13, p13 = stats.pearsonr(d1["counts"], d3["counts"])

    # Check consecutive/exact duplicates & ball count anomalies
    ball_lens = df["balls"].map(len).value_counts().to_dict()
    indep = lag1_and_sum_tests(df["balls"].tolist(), 80, 20)
    # Check duplicate dates or exact identical rows
    dup_sets = df[df["main_numbers"].duplicated(keep=False)][["draw_date", "draw_number", "main_numbers"]].to_dict(orient="records")

    # Check 10-ball block profile overall & by decade
    blocks_all = block_10_profile(overall["counts"], overall["n_draws"], 80, 20)
    r_lin, p_lin = stats.pearsonr(np.arange(1, 81), overall["counts"])

    # Sample draws across eras for official unl.ua verification
    sample_dates = [
        "2001-04-11", "2005-06-15", "2010-08-10", "2015-05-20",
        "2018-09-12", "2020-07-04", "2022-05-15", "2024-06-10", "2025-11-15", "2026-12-20"
    ]
    samples = df[df["draw_date"].isin(sample_dates)][["draw_date", "draw_number", "main_numbers"]].to_dict(orient="records")

    return {
        "n_total": len(df),
        "date_min": df["draw_date"].min(),
        "date_max": df["draw_date"].max(),
        "ball_lens": {str(k): int(v) for k, v in ball_lens.items()},
        "overall": {k: v for k, v in overall.items() if k not in ("counts", "z_scores")},
        "blocks_10_overall": blocks_all,
        "linear_ball_corr_overall": {"r": round(float(r_lin), 4), "p": float(p_lin)},
        "indep_tests": indep,
        "exact_duplicate_draws": dup_sets[:20],
        "n_exact_dup_rows": len(dup_sets),
        "pre2022_vs_post2022": {
            "pre2022": {k: v for k, v in pre22.items() if k not in ("counts", "z_scores")},
            "post2022": {k: v for k, v in post22.items() if k not in ("counts", "z_scores")},
            "r": round(float(r_pre_post), 4),
            "p": float(p_pre_post),
        },
        "decades": {
            "2001_2010": {k: v for k, v in d1.items() if k not in ("counts", "z_scores")},
            "2011_2020": {k: v for k, v in d2.items() if k not in ("counts", "z_scores")},
            "2021_2026": {k: v for k, v in d3.items() if k not in ("counts", "z_scores")},
            "r_d1_d2": {"r": round(float(r12), 4), "p": float(p12)},
            "r_d2_d3": {"r": round(float(r23), 4), "p": float(p23)},
            "r_d1_d3": {"r": round(float(r13), 4), "p": float(p13)},
        },
        "five_yr_blocks": five_yr,
        "year_by_year": by_year,
        "sample_draws": samples,
    }


def main() -> None:
    con = duckdb.connect(str(REPO / "data/db/lottery_atlas.duckdb"), read_only=True)
    results = {
        "ca_ontario_daily_keno": analyze_ontario_daily_keno(con),
        "de_spiel_77": analyze_de_spiel77_and_super6(con),
        "ca_quebec_banco": analyze_quebec_banco(con),
        "ua_keno": analyze_ua_keno(con),
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")

    # Print clean summary
    print("=== 1. CA ONTARIO DAILY KENO ===")
    ok = results["ca_ontario_daily_keno"]
    print(f"Total={ok['n_total']} ({ok['date_min']}..{ok['date_max']}), overall chi2={ok['overall']['chi2_exact']}, p={ok['overall']['p_value']:.3e}")
    print(f"Pre (<2020-04): n={ok['pre_2014_2020Q1']['n_draws']}, chi2={ok['pre_2014_2020Q1']['chi2_exact']}, p={ok['pre_2014_2020Q1']['p_value']:.4f}, r(M,E)={ok['r_midday_evening_pre']}")
    an = ok["anom_2020Q2_2024Q4"]
    print(f"Anom (2020Q2..2024Q4): n={an['n_draws']}, chi2={an['chi2_exact']}, p={an['p_value']:.3e}, #33={an['c33']} (z={an['z33']}), r(M,E)={an['r_midday_evening']} (p={an['p_midday_evening']:.3e})")
    print(f"Post (2025..2026): n={ok['post_2025_2026']['n_draws']}, chi2={ok['post_2025_2026']['chi2_exact']}, p={ok['post_2025_2026']['p_value']:.4f}, r(M,E)={ok['post_2025_2026']['r_midday_evening']}")
    print(f"Changepoints: onset={ok['onset_changepoint']}, offset={ok['offset_changepoint']}")
    print("Blocks 10 (anom):", an["blocks_10"])
    print("Inter-year corrs (2020-2024):", ok["inter_year_corrs_2020_2024"])
    print("Indep tests (anom):", an["indep_tests"])
    print("Quarters:", {k: (v["n"], v["chi2"], f"{v['p']:.2e}", v["z33"]) for k, v in ok["quarter_2019_2026"].items()})

    print("\n=== 2. DE SPIEL 77 (+ SUPER 6 CONTROL) ===")
    s77 = results["de_spiel_77"]
    print(f"Total={s77['n_total']} ({s77['date_min']}..{s77['date_max']}), overall chi2={s77['overall']['pooled_chi2']}, p={s77['overall']['pooled_p']:.3e}")
    opt = s77["optimal_d29_window"]
    print(f"Optimal d2+d9 window: {opt['start_date']}..{opt['end_date']} (n={opt['n_draws']}, z_d29={opt['z_d29']}), chi2={opt['stats']['pooled_chi2']}, p={opt['stats']['pooled_p']:.3e}, inter-tube r={opt['stats']['inter_tube_mean_r']} ({opt['stats']['inter_tube_pos_pairs']})")
    print(f"  Opt Wed: n={opt['wednesday']['n_draws']}, chi2={opt['wednesday']['pooled_chi2']}, p={opt['wednesday']['pooled_p']:.3e}, z2={opt['wednesday']['pooled_z'][2]}, z9={opt['wednesday']['pooled_z'][9]}")
    print(f"  Opt Sat: n={opt['saturday']['n_draws']}, chi2={opt['saturday']['pooled_chi2']}, p={opt['saturday']['pooled_p']:.3e}, z2={opt['saturday']['pooled_z'][2]}, z9={opt['saturday']['pooled_z'][9]}")
    print(f"  Opt Super 6 control: n={opt['super6_same_dates']['n_draws']}, chi2={opt['super6_same_dates']['pooled_chi2']}, p={opt['super6_same_dates']['pooled_p']:.4f}")
    print(f"1999-2006: n={s77['era_1999_2006']['n_draws']}, chi2={s77['era_1999_2006']['pooled_chi2']}, p={s77['era_1999_2006']['pooled_p']:.3e}, inter-tube r={s77['era_1999_2006']['inter_tube_mean_r']} ({s77['era_1999_2006']['inter_tube_pos_pairs']})")
    print(f"  1999-2006 Wed: n={s77['era_1999_2006_wed']['n_draws']}, p={s77['era_1999_2006_wed']['pooled_p']:.3e}, counts={s77['era_1999_2006_wed']['pooled_counts']}")
    print(f"  1999-2006 Sat: n={s77['era_1999_2006_sat']['n_draws']}, p={s77['era_1999_2006_sat']['pooled_p']:.3e}, counts={s77['era_1999_2006_sat']['pooled_counts']}")
    print(f"  1999-2006 Super 6 control: n={s77['era_1999_2006_super6_control']['n_draws']}, chi2={s77['era_1999_2006_super6_control']['pooled_chi2']}, p={s77['era_1999_2006_super6_control']['pooled_p']:.4f}")
    print("Year-by-year d29% (1995-2015):", {y: (v["n"], v["d29_pct"], f"{v['p']:.3f}") for y, v in s77["year_by_year"].items() if 1995 <= y <= 2015})

    print("\n=== 3. CA QUEBEC BANCO ===")
    qb = results["ca_quebec_banco"]
    print(f"Total={qb['n_total']} ({qb['date_min']}..{qb['date_max']}), overall chi2={qb['overall']['chi2_exact']}, p={qb['overall']['p_value']:.3e}")
    for k, v in qb["eras"].items():
        print(f"  Era {k:14s}: n={v['n_draws']:5d}, chi2={v['chi2_exact']:7.2f}, p={v['p_value']:.3e}, hottest={v['hottest'][:2]}, coldest={v['coldest'][:2]}")
    print("Split half 1994-2003 vs 2004-2013:", qb["split_half_1994_2003_vs_2004_2013"], "linear_corr:", qb["linear_ball_corr_1994_2013"])
    print("5-yr blocks:", {k: (v["n"], v["chi2"], f"{v['p']:.3e}") for k, v in qb["five_yr_blocks"].items()})
    print("Blocks 10 (1994-2013):", qb["eras"]["1994_2013"]["blocks_10"])

    print("\n=== 4. UA KENO ===")
    ua = results["ua_keno"]
    print(f"Total={ua['n_total']} ({ua['date_min']}..{ua['date_max']}), overall chi2={ua['overall']['chi2_exact']}, p={ua['overall']['p_value']:.3e}, dups={ua['n_exact_dup_rows']}")
    print("Indep:", ua["indep_tests"])
    print("Blocks 10:", ua["blocks_10_overall"])
    print("Linear corr:", ua["linear_ball_corr_overall"])
    print("Decades:", {k: (v["n_draws"], v["chi2_exact"], f"{v['p_value']:.3e}") for k, v in ua["decades"].items() if isinstance(v, dict) and "n_draws" in v})
    print("Decade corrs:", ua["decades"]["r_d1_d2"], ua["decades"]["r_d2_d3"], ua["decades"]["r_d1_d3"])
    print("5-yr blocks:", {k: (v["n"], v["chi2"], f"{v['p']:.3e}") for k, v in ua["five_yr_blocks"].items()})


if __name__ == "__main__":
    main()
