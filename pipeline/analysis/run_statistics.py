"""Regime-aware statistical distribution & comparative analysis engine for Lotteries of the World v2.0.

Implements Joe's (1993) exact without-replacement finite-population chi-square correction,
design-specific stratified moments (Japan Bingo 5), restricted leading-digit suffix tests
(WCLC Western Extra, ALC TAG, Loto-Québec La Mini), corrected lag-1 intersections on
transformed arrays, exact exclusion accounting, and Benjamini-Hochberg FDR control across
main, bonus, sum-of-balls, and lag-1 test families. Tests primary non-shared draw records only.
"""

from __future__ import annotations

import argparse
import json
import math
import re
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


def _parse_draw_num_sort_key(val: Any) -> tuple[int, int, str]:
    """Return (has_numeric_flag, numeric_val, raw_str) where has_numeric_flag=0 if numeric else 1."""
    s = str(val or "").strip()
    m = re.match(r"^(\d+)", s)
    return (0, int(m.group(1)), s) if m else (1, 10**9, s)


_SESSION_MINUTES: dict[str, int] = {
    "early_bird": 495, "early bird": 495, "early": 495,
    "morning": 540, "morning_buzz": 540, "morning buzz": 540, "am": 540,
    "breakfast": 540, "coffee": 540, "r": 540, "am_draw": 540, "1": 540,
    "brunch": 675,
    "midday": 780, "day": 780, "noon": 780, "lunch": 780, "lunch_rush": 780, "lunch rush": 780, "midi": 780, "d": 780, "dia": 840,
    "matinee": 855,
    "afternoon": 960, "drive": 960, "mid-afternoon": 960, "rush": 960,
    "clock_out": 1020, "clock out": 1020,
    "supper_time": 1095, "suppertime": 1095, "supper": 1095,
    "evening": 1140, "eve": 1140, "v": 1140, "pm": 1140,
    "prime": 1200, "primetime": 1200, "prime_time": 1200, "prime time": 1200, "soir": 1200,
    "noche": 1260,
    "night": 1350, "late": 1350, "late_night": 1350, "late night": 1350, "after_hours": 1350,
    "night_owl": 1395, "night owl": 1395,
    "midnight": 1439,
}


def _parse_clock_minutes(s: str) -> int | None:
    """Parse clock strings like '01:00 PM', '7:50pm', '10pm', '14:30', '13:00:00' into minutes since midnight (0..1439)."""
    txt = str(s or "").strip().lower()
    if not txt:
        return None
    m12 = re.match(r"^(\d{1,2})(?::(\d{2}))?(?::\d{2})?\s*(am|pm)$", txt)
    if m12:
        hr = int(m12.group(1))
        mn = int(m12.group(2) or 0)
        ap = m12.group(3)
        if hr == 12:
            hr = 0
        if ap == "pm":
            hr += 12
        return hr * 60 + mn
    m24 = re.match(r"^(\d{1,2}):(\d{2})(?::\d{2})?$", txt)
    if m24:
        return int(m24.group(1)) * 60 + int(m24.group(2))
    return None


def _extract_intraday_minutes(extra_label: Any) -> int | None:
    """Extract chronological intraday minute offset from extra_label JSON draw_time or session (M04)."""
    txt = str(extra_label or "").strip()
    if not txt:
        return None
    try:
        obj = json.loads(txt)
    except Exception:
        obj = None
    if isinstance(obj, dict):
        for key in ("draw_time", "time", "session_time"):
            if obj.get(key):
                cm = _parse_clock_minutes(str(obj[key]))
                if cm is not None:
                    return cm
        sess = str(obj.get("session") or obj.get("draw_name") or "").strip().lower()
        if sess:
            cm = _parse_clock_minutes(sess)
            if cm is not None:
                return cm
            if sess in _SESSION_MINUTES:
                return _SESSION_MINUTES[sess]
            for kw, mins in (
                ("early_bird", 495), ("morning_buzz", 540), ("brunch", 675), ("lunch_rush", 780),
                ("matinee", 855), ("clock_out", 1020), ("supper_time", 1095), ("suppertime", 1095),
                ("primetime", 1200), ("prime_time", 1200), ("night_owl", 1395), ("midnight", 1439),
                ("morning", 540), ("midday", 780), ("noon", 780), ("midi", 780), ("day", 780),
                ("afternoon", 960), ("evening", 1140), ("soir", 1200), ("noche", 1260), ("night", 1350),
            ):
                if kw in sess:
                    return mins
    return None


def _extract_wheel(extra_label: Any) -> str:
    """Extract independent parallel sub-series key (regional wheel or independent simultaneous drum such as HU Skandináv mechanical/manual)."""
    txt = str(extra_label or "").strip()
    if not txt:
        return ""
    try:
        obj = json.loads(txt)
        if isinstance(obj, dict):
            if obj.get("wheel"):
                return str(obj["wheel"])
            if obj.get("draw_type"):
                return str(obj["draw_type"])
    except Exception:
        pass
    return ""


def analyze_matrix_regime(
    game_id: str,
    regime_id: str,
    iso2: str,
    game_name: str,
    sub_df: pd.DataFrame,
    reg_meta: dict[str, Any] | None,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Run finite-population uniformity & structural diagnostics for a matrix/digits draw regime."""
    total_raw_rows = len(sub_df)
    parsed_main = [lst for lst in (_parse_int_list(x) for x in sub_df["main_numbers"]) if lst]
    if len(parsed_main) < 20:
        return None, []

    k_counts = Counter(len(x) for x in parsed_main)
    emp_k = k_counts.most_common(1)[0][0]
    if reg_meta and pd.notna(reg_meta.get("main_pick_k")) and int(reg_meta["main_pick_k"]) > 0:
        k = int(reg_meta["main_pick_k"])
    else:
        k = emp_k

    # Special positional/format handling:
    # 1) WCLC Western Extra (7-dig), ALC TAG (6-dig), Loto-Québec La Mini (6-dig):
    #    leading digit is restricted (1..6 for Extra/TAG, 1..9 for La Mini); test uniform 0..9 positions (pos 1..end).
    # 2) WCLC Western Lightning Lotto: upstream CSV sorted all 6 balls ascending starting 2025-09-30, putting b6 in bonus.
    #    Test the true 6-of-49 without-replacement union (main + bonus) cleanly.
    if game_id in {"ca_western_extra", "ca_atlantic_tag", "ca_quebec_la_mini"}:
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

    in_range_pairs = [
        (idx, draw) for idx, draw in zip(valid_indices, valid_main)
        if all(min_v <= b <= max_v for b in draw)
    ]
    # Count BOTH length-mismatch exclusions (e.g. ru_russian_lotto stopping-rule draws) AND range exclusions (M05/m3)
    n_excluded = total_raw_rows - len(in_range_pairs)
    if len(in_range_pairs) < 20:
        return None, []

    in_idx = [p[0] for p in in_range_pairs]
    draws_clean = [p[1] for p in in_range_pairs]
    transformed_by_idx = {idx: draw for idx, draw in in_range_pairs}
    n = len(draws_clean)
    pool_n = max_v - min_v + 1
    is_bingo5 = (game_id == "jp_bingo_5" and pool_n == 40 and k == 8)
    without_replacement = all(len(set(d)) == k for d in draws_clean)

    # 1. Main Ball Uniformity Test (exact finite-population variance adjustment; asymptotic chi-square p-value)
    counts = Counter(b for d in draws_clean for b in d)
    obs = np.array([counts.get(v, 0) for v in range(min_v, max_v + 1)], dtype=float)
    exp = n * k / pool_n

    naive_chi2 = float(np.sum((obs - exp) ** 2 / exp))
    if is_bingo5:
        corr_factor = 1.0
        exact_chi2 = naive_chi2
        df_main = 32
    elif without_replacement and pool_n > k:
        corr_factor = (pool_n - 1.0) / (pool_n - k)
        exact_chi2 = naive_chi2 * corr_factor
        df_main = pool_n - 1
    else:
        corr_factor = 1.0
        exact_chi2 = naive_chi2
        df_main = pool_n - 1
    p_main_exact = float(stats.chi2.sf(exact_chi2, df_main)) if df_main > 0 else np.nan
    p_main_naive = float(stats.chi2.sf(naive_chi2, df_main)) if df_main > 0 else np.nan

    p_ball = (1.0 / 5.0) if is_bingo5 else (k / pool_n if without_replacement else 1.0 / pool_n)
    sd_ball = (
        math.sqrt(n * p_ball * (1.0 - p_ball))
        if (without_replacement or is_bingo5)
        else math.sqrt(n * k * p_ball * (1.0 - p_ball))
    )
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
            "slot_freq_pct": round(100.0 * float(c_val) / (n * k), 4),
        })

    # 2. Sum of main balls vs exact design-specific expectation (M05: stratified Bingo 5 SD = 4.0)
    sums = np.array([sum(d) for d in draws_clean], dtype=float)
    theo_sum_mean = k * (min_v + max_v) / 2.0
    if is_bingo5:
        # 8 independent Uniform({1..5}) blocks: Var = 8 * (5^2 - 1)/12 = 16.0 => SD = 4.0
        theo_sum_var = 16.0
    elif without_replacement and pool_n > 1:
        theo_sum_var = k * ((pool_n ** 2 - 1.0) / 12.0) * ((pool_n - k) / (pool_n - 1.0))
    else:
        theo_sum_var = k * ((pool_n ** 2 - 1.0) / 12.0)
    theo_sum_std = math.sqrt(max(theo_sum_var, 1e-12))
    obs_sum_mean = float(np.mean(sums))
    obs_sum_std = float(np.std(sums, ddof=1))
    z_sum_mean = (obs_sum_mean - theo_sum_mean) / (theo_sum_std / math.sqrt(n))
    p_sum_mean = float(2.0 * stats.norm.sf(abs(z_sum_mean)))

    # 3. Consecutive adjacent pairs (x, x+1) in sorted draw (M05: Bingo 5 exact 7/25 = 0.28)
    adj_counts = np.array(
        [sum(1 for a, b in zip(sorted(d), sorted(d)[1:]) if b - a == 1) for d in draws_clean],
        dtype=float,
    )
    obs_adj_mean = float(np.mean(adj_counts))
    if is_bingo5:
        theo_adj_mean = 7.0 / 25.0
    elif without_replacement and pool_n > 0:
        theo_adj_mean = k * (k - 1.0) / pool_n
    else:
        theo_adj_mean = np.nan
    pct_draws_with_consec = float(100.0 * np.mean(adj_counts > 0))

    # 4. Lag-1 ball repeat across consecutive chronological draws using TRANSFORMED arrays (C06 + M04!)
    #    Strict chronological ordering: independent sub-series (wheel/draw_type) -> draw_date -> intraday time/session -> numeric draw_number.
    #    If ANY draw_date inside a sub-series contains >1 draw whose within-day order is NOT fully resolved
    #    (neither distinct parsed intraday minutes nor distinct numeric draw_numbers for every row on that date),
    #    exclude BOTH intra-day pairs AND cross-day transitions touching that ambiguous date so ZERO pairs ever rely on draw_id!
    sub_in = sub_df.loc[in_idx].copy()
    sub_in["_wheel"] = sub_in["extra_label"].map(_extract_wheel)
    sub_in["_dn_key"] = sub_in["draw_number"].map(_parse_draw_num_sort_key)
    sub_in["_intra_min"] = sub_in["extra_label"].map(_extract_intraday_minutes)
    sub_in["_has_dn"] = sub_in["_dn_key"].map(lambda x: x[0] == 0)
    sub_in["_dn_num"] = sub_in["_dn_key"].map(lambda x: x[1])
    sub_in["_intra_sort"] = sub_in["_intra_min"].map(lambda x: int(x) if pd.notna(x) else 10**9)
    sub_in = sub_in.sort_values(["_wheel", "draw_date", "_intra_sort", "_dn_num", "draw_id"])
    repeats_list: list[int] = []
    for _wh, wgrp in sub_in.groupby("_wheel", sort=False):
        # Identify every date inside this sub-series whose intra-day ordering is ambiguous
        ambiguous_dates: set[str] = set()
        for dt_v, dgrp in wgrp.groupby("draw_date", sort=False):
            if len(dgrp) <= 1:
                continue
            ims = dgrp["_intra_min"]
            all_time_resolved = ims.notna().all() and (ims.nunique() == len(dgrp))
            all_dn_resolved = dgrp["_has_dn"].all() and (dgrp["_dn_num"].nunique() == len(dgrp))
            if not (all_time_resolved or all_dn_resolved):
                ambiguous_dates.add(str(dt_v))
        rows_meta = list(zip(wgrp.index, wgrp["draw_date"].astype(str)))
        for (idx_a, dt_a), (idx_b, dt_b) in zip(rows_meta, rows_meta[1:]):
            if dt_a in ambiguous_dates or dt_b in ambiguous_dates:
                continue
            repeats_list.append(len(set(transformed_by_idx[idx_a]) & set(transformed_by_idx[idx_b])))
    repeats = np.array(repeats_list, dtype=float)
    obs_lag1_mean = float(np.mean(repeats)) if len(repeats) > 0 else np.nan
    if is_bingo5 and len(repeats) > 0:
        theo_lag1_mean = 8.0 * 0.2
        theo_lag1_var = 8.0 * 0.2 * 0.8  # 1.28 (M05)
        z_lag1 = (obs_lag1_mean - theo_lag1_mean) / math.sqrt(theo_lag1_var / len(repeats))
        p_lag1 = float(2.0 * stats.norm.sf(abs(z_lag1)))
    elif without_replacement and pool_n > 1 and len(repeats) > 0:
        theo_lag1_mean = (k * k) / pool_n
        theo_lag1_var = (k * k * (pool_n - k) ** 2) / (pool_n * pool_n * (pool_n - 1.0))
        z_lag1 = (obs_lag1_mean - theo_lag1_mean) / math.sqrt(max(theo_lag1_var, 1e-12) / len(repeats))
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

    # 6. Bonus ball uniformity (independent drums only; never test same-pool or live horse races)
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

        override_bounds: tuple[int, int] | None = None
        skip_non_drum = False
        if game_id in {"es_la_primitiva", "es_bonoloto", "es_el_gordo_primitiva"} and b_len_mode == 2:
            b_clean = [[x[1]] for x in b_clean]
            b_len_mode = 1
            b_same_pool = False
            override_bounds = (0, 9)
        elif game_id == "do_leidsa_loto_mas" and b_len_mode == 1:
            override_bounds = (1, 12)
        elif game_id == "es_lototurf":
            if b_len_mode == 2:
                b_clean = [[x[1]] for x in b_clean]
                b_len_mode = 1
                b_same_pool = False
                override_bounds = (0, 9)
            else:
                skip_non_drum = True
        elif game_id == "it_superenalotto" and b_len_mode == 2:
            # Position 0 is same-pool Jolly (1..90); position 1 is independent SuperStar (1..90) (C07)
            b_clean = [[x[1]] for x in b_clean]
            b_len_mode = 1
            b_same_pool = False
            override_bounds = (1, 90)
        elif game_id == "ca_western_lightning_lotto":
            # Sorted 6-ball union makes bonus slot non-independent (C06/M14)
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
                        "slot_freq_pct": round(100.0 * float(c_val) / (len(b_in) * b_len_mode), 4),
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
        "min_expected_cell_count": round(float(exp), 3),
        "chi2_asymptotic_valid": bool(exp >= 5.0),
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
        "n_exact_repeated_tickets": np.nan,
        "odd_frac_obs": round(odd_frac, 4),
        "odd_frac_theo": round(theo_odd_frac, 4),
        "low_half_frac_obs": round(low_frac, 4),
        "bonus_n_draws": bonus_n_draws,
        "bonus_pick_m": bonus_m,
        "bonus_pool_b": bonus_pool_b,
        "bonus_chi2_exact": round(float(bonus_chi2), 4) if pd.notna(bonus_chi2) else np.nan,
        "bonus_p_value": bonus_p,
        "bonus_chi2_asymptotic_valid": bool(bonus_n_draws > 0 and bonus_pool_b > 0 and (bonus_n_draws * bonus_m / bonus_pool_b) >= 5.0) if pd.notna(bonus_p) else None,
    }
    return stat_row, ball_freq_rows


def analyze_passive_tickets(
    game_id: str,
    regime_id: str,
    iso2: str,
    game_name: str,
    sub_df: pd.DataFrame,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Analyze ending digits (terminaciones 0-9) strictly segmented by (game_id, regime_id) (R16)."""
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

    ticket_counts = Counter(tickets)
    repeated_tickets = {k: v for k, v in ticket_counts.items() if v > 1}

    term_rows = []
    for d in range(10):
        term_rows.append({
            "game_id": game_id,
            "regime_id": regime_id,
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
        "regime_id": regime_id,
        "iso2": iso2,
        "game_name": game_name,
        "analysis_type": "passive_ending_digit",
        "n_draws": n,
        "n_excluded_out_of_regime": len(sub_df) - n,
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
        "min_expected_cell_count": round(float(exp), 3),
        "chi2_asymptotic_valid": bool(exp >= 5.0),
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
        "lag1_repeat_obs_mean": np.nan,
        "lag1_repeat_theo_mean": np.nan,
        "lag1_repeat_z": np.nan,
        "lag1_repeat_p": np.nan,
        "n_exact_repeated_tickets": float(len(repeated_tickets)),
        "odd_frac_obs": round(float(np.mean([d % 2 == 1 for d in last_digits])), 4),
        "odd_frac_theo": 0.5,
        "low_half_frac_obs": round(float(np.mean([d <= 4 for d in last_digits])), 4),
        "bonus_n_draws": 0,
        "bonus_pick_m": 0,
        "bonus_pool_b": 0,
        "bonus_chi2_exact": np.nan,
        "bonus_p_value": np.nan,
        "bonus_chi2_asymptotic_valid": None,
    }
    return summary, term_rows


def run_stats(db_path: Path = DATA_DB / "lottery_atlas.duckdb", curated_dir: Path = DATA_CURATED) -> pd.DataFrame:
    con = duckdb.connect(str(db_path))

    # Filter strictly to primary non-shared event records (M15/M06)
    draws = con.execute("SELECT * FROM draws WHERE is_primary_record IS TRUE").df()
    games = con.execute("SELECT * FROM games").df()
    regimes = con.execute("SELECT * FROM game_rule_regimes").df()

    game_lookup = games.set_index("game_id").to_dict(orient="index") if not games.empty else {}
    regime_lookup = regimes.set_index("regime_id").to_dict(orient="index") if not regimes.empty else {}

    stat_rows: list[dict[str, Any]] = []
    ball_rows: list[dict[str, Any]] = []
    term_rows: list[dict[str, Any]] = []

    if not draws.empty:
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

        passive_draws = draws[(draws["ticket_number_str"].fillna("").str.strip() != "") & (draws["game_id"].isin(passive_gids))]
        for (gid, rid), grp in passive_draws.groupby(["game_id", "regime_id"], dropna=False):
            rid_str = str(rid) if pd.notna(rid) and str(rid).strip() else f"{gid}_unassigned"
            gmeta = game_lookup.get(gid, {})
            iso2 = str(gmeta.get("iso2") or grp["iso2"].iloc[0])
            gname = str(gmeta.get("game_name") or gid)
            srow, trows = analyze_passive_tickets(gid, rid_str, iso2, gname, grp)
            if srow is not None:
                stat_rows.append(srow)
                term_rows.extend(trows)

    stats_df = pd.DataFrame(stat_rows)
    if not stats_df.empty:
        for pcol, qcol, rcol in [
            ("main_p_value", "main_q_value_fdr", "reject_uniform_fdr_05"),
            ("bonus_p_value", "bonus_q_value_fdr", "reject_bonus_uniform_fdr_05"),
            ("sum_mean_p", "sum_q_value_fdr", "reject_sum_fdr_05"),
            ("lag1_repeat_p", "lag1_q_value_fdr", "reject_lag1_fdr_05"),
        ]:
            valid = stats_df[pcol].notna()
            stats_df[qcol] = np.nan
            stats_df[rcol] = False
            if valid.sum() > 0:
                rej, qv, _, _ = multipletests(stats_df.loc[valid, pcol], alpha=0.05, method="fdr_bh")
                stats_df.loc[valid, qcol] = qv
                stats_df.loc[valid, rcol] = rej

        stats_df = stats_df.sort_values(["main_p_value", "n_draws", "regime_id"], ascending=[True, False, True]).reset_index(drop=True)

    balls_df = pd.DataFrame(ball_rows)
    terms_df = pd.DataFrame(term_rows)

    curated_dir.mkdir(parents=True, exist_ok=True)
    stats_df.to_csv(curated_dir / "draw_statistics.csv", index=False)
    stats_df.to_parquet(curated_dir / "draw_statistics.parquet", index=False)
    balls_df.to_csv(curated_dir / "ball_frequencies.csv", index=False)
    balls_df.to_parquet(curated_dir / "ball_frequencies.parquet", index=False)
    terms_df.to_csv(curated_dir / "terminaciones_statistics.csv", index=False)
    terms_df.to_parquet(curated_dir / "terminaciones_statistics.parquet", index=False)

    if not stats_df.empty:
        con.execute("CREATE OR REPLACE TABLE draw_statistics AS SELECT * FROM read_parquet(?)", [(curated_dir / "draw_statistics.parquet").as_posix()])
        con.execute("""
            CREATE OR REPLACE VIEW v_hardware_vs_uniformity AS
            SELECT
                ds.game_id, ds.regime_id, ds.iso2, ds.game_name, ds.analysis_type, ds.n_draws,
                ds.first_draw_date, ds.last_draw_date, ds.main_chi2_exact, ds.main_df,
                CASE WHEN ds.main_df > 0 THEN ds.main_chi2_exact / ds.main_df ELSE NULL END AS reduced_chi2,
                ds.main_p_value, ds.main_q_value_fdr, ds.reject_uniform_fdr_05,
                hw.draw_mechanism_type, hw.machine_manufacturer, hw.machine_model,
                hw.ball_material, hw.ball_weight_grams, hw.n_ball_sets_rotated,
                hw.rng_migration_year, hw.independent_audit_body
            FROM draw_statistics ds
            LEFT JOIN draw_hardware_and_rng hw ON ds.game_id = hw.game_id
            ORDER BY ds.main_p_value ASC NULLS LAST, ds.regime_id ASC
        """)
    if not balls_df.empty:
        con.execute("CREATE OR REPLACE TABLE ball_frequencies AS SELECT * FROM read_parquet(?)", [(curated_dir / "ball_frequencies.parquet").as_posix()])
    if not terms_df.empty:
        con.execute("CREATE OR REPLACE TABLE terminaciones_statistics AS SELECT * FROM read_parquet(?)", [(curated_dir / "terminaciones_statistics.parquet").as_posix()])

    print(f"Analyzed {len(stats_df)} primary game-regimes across {stats_df['game_id'].nunique() if not stats_df.empty else 0} games.")
    if not stats_df.empty:
        print(f"  Main BH-FDR q < 0.05:  {int(stats_df['reject_uniform_fdr_05'].sum())}/{len(stats_df)} (raw p<0.05: {int((stats_df['main_p_value'] < 0.05).sum())})")
        print(f"  Bonus BH-FDR q < 0.05: {int(stats_df['reject_bonus_uniform_fdr_05'].sum())}/{int(stats_df['bonus_p_value'].notna().sum())}")
        print(f"  Sum BH-FDR q < 0.05:   {int(stats_df['reject_sum_fdr_05'].sum())}/{int(stats_df['sum_mean_p'].notna().sum())}")
        print(f"  Lag-1 BH-FDR q < 0.05: {int(stats_df['reject_lag1_fdr_05'].sum())}/{int(stats_df['lag1_repeat_p'].notna().sum())}")
    con.close()
    return stats_df


def main() -> None:
    parser = argparse.ArgumentParser(description="Run regime-segmented lottery uniformity diagnostics.")
    parser.add_argument("--db", type=Path, default=DATA_DB / "lottery_atlas.duckdb")
    parser.add_argument("--curated-dir", type=Path, default=DATA_CURATED)
    args = parser.parse_args()
    run_stats(db_path=args.db, curated_dir=args.curated_dir)


if __name__ == "__main__":
    main()
