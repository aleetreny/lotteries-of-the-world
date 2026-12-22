#!/usr/bin/env python3
"""Deep forensic fingerprinting of the 4 Wave-2 anomalies:
1. lt_jega (bonus ball correlation, exact changepoints, pattern/digit/mod tests, lag-1, raw structure)
2. lv_keno (R/D/V cross-correlation, within-day & lag-1 overlap, year-by-year session breakdown, mod/digit tests)
3. ci_loto_bonheur_5_90 (full 90-ball table, repdigits/digits/bits, entryHash changepoint, Pos 1..10, lag-1, RNG signature)
4. au_super_66 (CUSUM changepoint, inter-barrel correlation, within-draw cross-barrel dependence, lag-1, digit physics)
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2, pearsonr, spearmanr

REPO = Path("/Users/alejandrotreny/Proyectos/lottery")


def exact_chi2_wor(counts: np.ndarray, n_draws: int, k: int, n_pool: int) -> tuple[float, float]:
    exp = n_draws * k / n_pool
    naive = float(np.sum((counts - exp) ** 2 / exp))
    exact = naive * (n_pool - 1.0) / (n_pool - k)
    return exact, float(chi2.sf(exact, df=n_pool - 1))


def exact_chi2_wr(counts: np.ndarray, total_trials: int, n_pool: int) -> tuple[float, float]:
    exp = total_trials / n_pool
    stat = float(np.sum((counts - exp) ** 2 / exp))
    return stat, float(chi2.sf(stat, df=n_pool - 1))


def parse_nums(s: str) -> list[int]:
    if not isinstance(s, str) or not s.strip():
        return []
    return json.loads(s)


def main() -> None:
    draws = pd.read_parquet(REPO / "data/curated/draws.parquet")

    # =========================================================================
    # 1. LITHUANIA lt_jega — BONUS BALL, EXACT CHANGEPOINT, STRUCTURE
    # =========================================================================
    print("=" * 80)
    print("1. LITHUANIA lt_jega DEEP FINGERPRINTS")
    print("=" * 80)
    lt = draws[draws["game_id"] == "lt_jega"].sort_values(["draw_date", "draw_id"]).copy()
    lt["nums"] = lt["main_numbers"].apply(parse_nums)
    lt["bnums"] = lt["bonus_numbers"].apply(parse_nums)

    # Check if bonus ball EVER overlaps with main balls
    overlap_b = sum(1 for _, r in lt.iterrows() if set(r["nums"]) & set(r["bnums"]))
    print(f"Main∩Bonus overlap count: {overlap_b}/{len(lt)} (confirms 7th ball from same 30-ball drum!)")

    # Test bonus ball uniformity by period & correlation with main balls in 2006-2009!
    for label, d1, d2 in [
        ("1996-2005", "1996-01-01", "2005-12-31"),
        ("2006-2009", "2006-01-01", "2009-12-31"),
        ("2010-2026", "2010-01-01", "2026-12-31"),
    ]:
        g = lt[(lt["draw_date"] >= d1) & (lt["draw_date"] <= d2)]
        mc = np.zeros(30, dtype=int)
        bc = np.zeros(30, dtype=int)
        tc = np.zeros(30, dtype=int)
        for _, r in g.iterrows():
            for v in r["nums"]:
                mc[v - 1] += 1
                tc[v - 1] += 1
            for v in r["bnums"]:
                bc[v - 1] += 1
                tc[v - 1] += 1
        mstat, mp = exact_chi2_wor(mc, len(g), 6, 30)
        bstat, bp = exact_chi2_wor(bc, len(g), 1, 30)
        tstat, tp = exact_chi2_wor(tc, len(g), 7, 30)
        r_mb, p_mb = pearsonr(mc, bc)
        print(f"  {label} (n={len(g):4d}): MAIN chi2={mstat:6.2f} (p={mp:.2e}) | BONUS chi2={bstat:5.2f} (p={bp:.3f}) | 7-BALL chi2={tstat:6.2f} (p={tp:.2e}) | r(main,bonus)={r_mb:+.3f} (p={p_mb:.3f})")

    # Check 2006-2009 by quarter & exact monthly scan around 2005-10..2006-06 and 2009-09..2010-09
    # Compute correlation between yearly 30-ball vectors across 2006, 2007, 2008, 2009, 2010!
    yr_vecs = {}
    for yr in [2005, 2006, 2007, 2008, 2009, 2010, 2011]:
        g = lt[lt["draw_year"] == yr]
        c = np.zeros(30, dtype=int)
        for arr in g["nums"]:
            for v in arr:
                c[v - 1] += 1
        yr_vecs[yr] = c
    print("\n  Pairwise Pearson r of 30-ball frequency vectors across years (lt_jega):")
    yrs = [2005, 2006, 2007, 2008, 2009, 2010, 2011]
    print("       " + " ".join(f"{y:>6d}" for y in yrs))
    for y1 in yrs:
        row_s = f"  {y1} "
        for y2 in yrs:
            r, _ = pearsonr(yr_vecs[y1], yr_vecs[y2])
            row_s += f"{r:+6.2f} "
        print(row_s)

    # Check lag-1 repeat & consecutive pairs & residue mod 2,3,5,6,10 in 2006-2009!
    w06 = lt[(lt["draw_year"] >= 2006) & (lt["draw_year"] <= 2009)].reset_index(drop=True)
    reps = [len(set(w06.loc[i, "nums"]) & set(w06.loc[i - 1, "nums"])) for i in range(1, len(w06))]
    print(f"\n  lt_jega 2006-2009 lag-1 repeat mean={np.mean(reps):.4f} (theo=1.2000), max={max(reps)}, dist={dict(pd.Series(reps).value_counts().sort_index())}")
    # Check day of week in 2006-2009 vs 2005 vs 2010
    w06["dow"] = pd.to_datetime(w06["draw_date"]).dt.day_name()
    print("  2006-2009 draws by day-of-week:", w06["dow"].value_counts().to_dict())
    # Check specific sample draws from 2006, 2007, 2008, 2009 to cross-verify against web!
    print("  Sample lt_jega draws for external cross-check:")
    for d in ["2006-01-02", "2006-06-15", "2007-03-10", "2007-12-22", "2008-05-15", "2008-10-27", "2009-04-01", "2009-12-31", "2010-01-02"]:
        m = lt[lt["draw_date"] >= d].head(1)
        if len(m):
            r = m.iloc[0]
            print(f"    {r.draw_date} (#{r.draw_number}): main={r.main_numbers} bonus={r.bonus_numbers}")

    # Check exact date where bias begins and ends using hot-set {21,25,30,17,26,13,22,3,5} vs cold-set {16,24,27,19,7,12,28,8,20}
    hot_lt = {21, 25, 30, 17, 26, 13, 22, 3, 5}
    cold_lt = {16, 24, 27, 19, 7, 12, 28, 8, 20}
    print("\n  Quarterly hot-9 minus cold-9 count per draw in lt_jega (2005..2011, theo=0.00):")
    sub_lt = lt[(lt["draw_year"] >= 2005) & (lt["draw_year"] <= 2011)].copy()
    sub_lt["q"] = pd.to_datetime(sub_lt["draw_date"]).dt.to_period("Q").astype(str)
    sub_lt["diff"] = sub_lt["nums"].apply(lambda a: sum(v in hot_lt for v in a) - sum(v in cold_lt for v in a))
    for q, grp in sub_lt.groupby("q"):
        print(f"    {q}: n={len(grp):2d}, mean(hot9-cold9)={grp['diff'].mean():+.3f}")

    # =========================================================================
    # 2. LATVIA lv_keno — SESSION CORRELATIONS, WITHIN-DAY OVERLAP, EXACT CHANGEPOINTS
    # =========================================================================
    print("\n" + "=" * 80)
    print("2. LATVIA lv_keno DEEP FINGERPRINTS")
    print("=" * 80)
    lv = draws[draws["game_id"] == "lv_keno"].sort_values(["draw_date", "draw_id"]).copy()
    lv["nums"] = lv["main_numbers"].apply(parse_nums)
    lv["sess"] = lv["extra_label"].apply(lambda s: json.loads(s).get("session", "") if isinstance(s, str) and s.strip() else "")

    # Check correlation between R, D, V sessions in 2011-2016!
    w_lv = lv[(lv["draw_year"] >= 2011) & (lv["draw_year"] <= 2016)]
    s_vecs = {}
    for s in ["R", "D", "V"]:
        g = w_lv[w_lv["sess"] == s]
        c = np.zeros(62, dtype=int)
        for arr in g["nums"]:
            for v in arr:
                c[v - 1] += 1
        s_vecs[s] = c
    print("  lv_keno 2011-2016 pairwise Pearson r across R, D, V 62-ball frequency vectors:")
    for s1, s2 in [("R", "D"), ("R", "V"), ("D", "V")]:
        r, p = pearsonr(s_vecs[s1], s_vecs[s2])
        print(f"    r({s1}, {s2}) = {r:+.4f} (p={p:.3e})")

    # Check year-by-year session chi2 AND pairwise r(R,D), r(R,V), r(D,V) for 2008..2025!
    print("\n  Year-by-year lv_keno by session (chi2 for R, D, V + pairwise correlations):")
    for yr in range(2008, 2026):
        g = lv[lv["draw_year"] == yr]
        sv = {}
        stats = []
        for s in ["R", "D", "V"]:
            sg = g[g["sess"] == s]
            c = np.zeros(62, dtype=int)
            for arr in sg["nums"]:
                for v in arr:
                    c[v - 1] += 1
            sv[s] = c
            st, pv = exact_chi2_wor(c, len(sg), 20, 62) if len(sg) >= 50 else (0, 1)
            stats.append(f"{s}:{st:5.1f}({pv:.1e})")
        r_rd = pearsonr(sv["R"], sv["D"])[0]
        r_rv = pearsonr(sv["R"], sv["V"])[0]
        r_dv = pearsonr(sv["D"], sv["V"])[0]
        print(f"    {yr}: {' '.join(stats)} | r(R,D)={r_rd:+.2f} r(R,V)={r_rv:+.2f} r(D,V)={r_dv:+.2f}")

    # WAIT A SECOND! Check year-to-year correlation of 62-ball vectors for lv_keno (2010..2019)!
    print("\n  Pairwise Pearson r of yearly 62-ball vectors (lv_keno 2010..2019):")
    lyv = {}
    for yr in range(2010, 2020):
        g = lv[lv["draw_year"] == yr]
        c = np.zeros(62, dtype=int)
        for arr in g["nums"]:
            for v in arr:
                c[v - 1] += 1
        lyv[yr] = c
    yrs2 = list(range(2010, 2020))
    print("       " + " ".join(f"{y:>6d}" for y in yrs2))
    for y1 in yrs2:
        print(f"  {y1} " + " ".join(f"{pearsonr(lyv[y1], lyv[y2])[0]:+6.2f}" for y2 in yrs2))

    # Check WITHIN-DAY overlap (R∩D, D∩V, R∩V) and CONSECUTIVE-DAY same-session overlap in 2012-2013 vs 2024-2025!
    print("\n  lv_keno within-day & consecutive-day overlap (theo = 20*20/62 = 6.4516):")
    for label, y1, y2 in [("2008-2010", 2008, 2010), ("2012-2013", 2012, 2013), ("2015-2016", 2015, 2016), ("2018-2019", 2018, 2019), ("2023-2025", 2023, 2025)]:
        g = lv[(lv["draw_year"] >= y1) & (lv["draw_year"] <= y2)]
        by_day = {}
        for _, r in g.iterrows():
            by_day.setdefault(r["draw_date"], {})[r["sess"]] = set(r["nums"])
        ov_rd, ov_dv, ov_rv, ov_rr_next = [], [], [], []
        dates = sorted(by_day.keys())
        for i, d in enumerate(dates):
            m = by_day[d]
            if "R" in m and "D" in m:
                ov_rd.append(len(m["R"] & m["D"]))
            if "D" in m and "V" in m:
                ov_dv.append(len(m["D"] & m["V"]))
            if "R" in m and "V" in m:
                ov_rv.append(len(m["R"] & m["V"]))
            if i > 0 and "R" in m and "R" in by_day[dates[i - 1]]:
                ov_rr_next.append(len(m["R"] & by_day[dates[i - 1]]["R"]))
        print(f"    {label}: R∩D={np.mean(ov_rd):.3f}, D∩V={np.mean(ov_dv):.3f}, R∩V={np.mean(ov_rv):.3f}, R(t)∩R(t-1)={np.mean(ov_rr_next):.3f}")

    # Sample lv_keno draws from 2012, 2013, 2015, 2016 for external verification!
    print("  Sample lv_keno draws for external cross-check:")
    for d in ["2012-06-15", "2013-03-15", "2015-07-01", "2016-10-01", "2024-06-15"]:
        for _, r in lv[lv["draw_date"] == d].iterrows():
            print(f"    {r.draw_date} {r.sess}: {r.main_numbers}")

    # =========================================================================
    # 3. IVORY COAST LONACI Digital — FULL 90-BALL SPECTRUM, REPDIGITS, HASHES, TIMELINE
    # =========================================================================
    print("\n" + "=" * 80)
    print("3. IVORY COAST LONACI DIGITAL DEEP FINGERPRINTS")
    print("=" * 80)
    ci = draws[draws["game_id"] == "ci_loto_bonheur_5_90"].sort_values(["draw_date", "draw_id"]).copy()
    ci["nums"] = ci["main_numbers"].apply(parse_nums)
    ci["ord_nums"] = ci["main_numbers_drawn_order"].apply(parse_nums)
    ci["meta"] = ci["extra_label"].apply(lambda s: json.loads(s) if isinstance(s, str) and s.strip() else {})
    ci["draw_name"] = ci["meta"].apply(lambda d: d.get("draw_name", ""))
    ci["mach_nums"] = ci["meta"].apply(lambda d: d.get("machine_numbers", []))
    ci["has_hash"] = ci["meta"].apply(lambda d: "entry_hash" in d)
    ci["is_digital"] = ci["draw_name"].str.contains("Digital", case=False, na=False)

    dig = ci[ci["is_digital"]].copy()
    dig23 = dig[dig["draw_year"] >= 2023].copy()

    # Check full 90-ball WIN + MACH combined counts (10 distinct balls drawn per draw!) in 2023-2026
    c_win = np.zeros(90, dtype=int)
    c_mach = np.zeros(90, dtype=int)
    c_all10 = np.zeros(90, dtype=int)
    for _, r in dig23.iterrows():
        for v in r["nums"]:
            c_win[v - 1] += 1
            c_all10[v - 1] += 1
        for v in r["mach_nums"]:
            c_mach[v - 1] += 1
            c_all10[v - 1] += 1
    wstat, wp = exact_chi2_wor(c_win, len(dig23), 5, 90)
    mstat, mp = exact_chi2_wor(c_mach, len(dig23), 5, 90)
    astat, ap = exact_chi2_wor(c_all10, len(dig23), 10, 90)
    print(f"  Digital 2023-2026 (n={len(dig23)}): WIN chi2={wstat:.1f} (p={wp:.2e}) | MACH chi2={mstat:.1f} (p={mp:.2e}) | ALL-10 chi2={astat:.1f} (p={ap:.2e})")

    # Print TOP 20 HOT & BOTTOM 20 COLD balls in ALL-10 (2023-2026)!
    exp10 = len(dig23) * 10 / 90
    sd10 = np.sqrt(len(dig23) * (10 / 90) * (1 - 10 / 90))
    ranked = sorted([((c_all10[i] - exp10) / sd10, i + 1, int(c_win[i]), int(c_mach[i]), int(c_all10[i])) for i in range(90)], reverse=True)
    print(f"  ALL-10 exp={exp10:.1f}, sd={sd10:.2f}")
    print("  Top 20 HOT (ball, win, mach, total, z):")
    for z, b, w, m, t in ranked[:20]:
        print(f"    Ball {b:2d}: win={w:3d} mach={m:3d} tot={t:3d} (z={z:+.2f})")
    print("  Bottom 20 COLD (ball, win, mach, total, z):")
    for z, b, w, m, t in ranked[-20:]:
        print(f"    Ball {b:2d}: win={w:3d} mach={m:3d} tot={t:3d} (z={z:+.2f})")

    # Test structural hypotheses on ALL-10 counts (2023-2026):
    # (a) Repdigits {11,22,33,44,55,66,77,88} vs others
    repdigits = {11, 22, 33, 44, 55, 66, 77, 88}
    rep_tot = sum(c_all10[b - 1] for b in repdigits)
    rep_exp = exp10 * len(repdigits)
    print(f"\n  Hypothesis A — Repdigits {sorted(repdigits)}: obs={rep_tot}, exp={rep_exp:.1f}, ratio={rep_tot/rep_exp:.4f} (per-ball mean={rep_tot/8:.1f} vs non-rep {(c_all10.sum()-rep_tot)/82:.1f})")
    # (b) Tens digit (0..9) and Units digit (0..9)
    units = np.zeros(10, dtype=int)
    tens = np.zeros(10, dtype=int)
    for b in range(1, 91):
        units[b % 10] += c_all10[b - 1]
        tens[b // 10] += c_all10[b - 1]
    ustat, up = exact_chi2_wr(units, int(units.sum()), 10)
    print(f"  Hypothesis B — Units digit 0..9: {units.tolist()}, chi2={ustat:.2f}, p={up:.3e}")
    print(f"  Hypothesis C — Tens bucket (0=1..9, 1=10..19, ..., 8=80..89, 9=90): {tens.tolist()}")
    # Normalize tens bucket by number of balls in bucket (9, 10, 10, ..., 10, 1)
    tb_sizes = [9, 10, 10, 10, 10, 10, 10, 10, 10, 1]
    print("  Tens bucket mean count per ball:", [round(tens[i] / tb_sizes[i], 1) for i in range(10)])
    # (c) Mod 9, Mod 10, Mod 11, Mod 8, Mod 16, Ball value linear trend (1..90)!
    r_lin, p_lin = pearsonr(np.arange(1, 91), c_all10)
    print(f"  Hypothesis D — Linear trend ball number 1..90 vs count: r={r_lin:+.4f} (p={p_lin:.3e})")
    for mod in [2, 3, 5, 8, 9, 11, 15, 18]:
        mc = [np.mean([c_all10[b - 1] for b in range(1, 91) if b % mod == r]) for r in range(mod)]
        print(f"    mod {mod:2d} mean per ball: {[round(x, 1) for x in mc]}")

    # Check WHEN entryHash started and compare BEFORE vs AFTER entryHash!
    hashed = dig[dig["has_hash"]]
    print(f"\n  LONACI Digital entryHash span: {hashed.draw_date.min()}..{hashed.draw_date.max()} (n={len(hashed)})")
    # Also check Digital 22h & Digital Reveil 8h correlation with Digital 21h/23h/7h!
    c_core = np.zeros(90, dtype=int)
    for _, r in dig23[dig23["draw_name"].isin(["Digital 21h", "Digital 23h", "Digital Reveil 7h"])].iterrows():
        for v in r["nums"] + r["mach_nums"]:
            c_core[v - 1] += 1
    for dname in ["Digital 22h", "Digital Reveil 8h", "Special Weekend 1h", "Special Weekend 3h"]:
        g = ci[ci["draw_name"] == dname]
        c_sub = np.zeros(90, dtype=int)
        for _, r in g.iterrows():
            for v in r["nums"] + r["mach_nums"]:
                c_sub[v - 1] += 1
        r_s, p_s = pearsonr(c_core, c_sub)
        print(f"  Correlation of {dname:20s} (n={len(g):4d}) ALL-10 with Core Digital (21h/23h/7h): r={r_s:+.4f} (p={p_s:.3e})")

    # Check Classic standardDraws ALL-10 pooled correlation with Core Digital!
    classic = ci[~ci["is_digital"] & ~ci["draw_name"].isin(["Special Weekend 1h", "Special Weekend 3h", "Nuit Etoilee"])]
    c_cl = np.zeros(90, dtype=int)
    for _, r in classic.iterrows():
        for v in r["nums"]:
            c_cl[v - 1] += 1
    r_cl, p_cl = pearsonr(c_core, c_cl)
    cl_st, cl_p = exact_chi2_wor(c_cl, len(classic), 5, 90)
    print(f"  Classic non-Digital (n={len(classic)}): WIN chi2={cl_st:.2f} (p={cl_p:.3f}) | r(Classic, CoreDigital)={r_cl:+.4f} (p={p_cl:.3f})")

    # Check monthly start of Digital bias in 2022-03..2023-12 using top-15 vs bottom-15 (out-of-sample from 2024-2026!)
    dig2426 = dig[dig["draw_year"] >= 2024]
    c2426 = np.zeros(90, dtype=int)
    for _, r in dig2426.iterrows():
        for v in r["nums"] + r["mach_nums"]:
            c2426[v - 1] += 1
    top15 = set(np.argsort(c2426)[-15:] + 1)
    bot15 = set(np.argsort(c2426)[:15] + 1)
    print(f"\n  Out-of-sample check: Top-15 (2024-2026)={sorted(top15)} vs Bot-15={sorted(bot15)}")
    for yr in [2022, 2023, 2024, 2025, 2026]:
        for q in [1, 2, 3, 4]:
            m1, m2 = (q - 1) * 3 + 1, q * 3
            g = dig[(dig["draw_date"] >= f"{yr}-{m1:02d}-01") & (dig["draw_date"] <= f"{yr}-{m2:02d}-31")]
            if len(g) < 20:
                continue
            diffs = [sum(v in top15 for v in r["nums"] + r["mach_nums"]) - sum(v in bot15 for v in r["nums"] + r["mach_nums"]) for _, r in g.iterrows()]
            print(f"    {yr}-Q{q}: n={len(g):3d} | mean(top15-bot15 in 10 balls) = {np.mean(diffs):+.3f}")

    # =========================================================================
    # 4. AUSTRALIA au_super_66 — EXACT CHANGEPOINTS, INTER-BARREL CORRELATION, INDEPENDENCE
    # =========================================================================
    print("\n" + "=" * 80)
    print("4. AUSTRALIA au_super_66 DEEP FINGERPRINTS")
    print("=" * 80)
    au = draws[draws["game_id"] == "au_super_66"].sort_values(["draw_date", "draw_id"]).reset_index(drop=True)
    au["ord"] = au["main_numbers_drawn_order"].apply(parse_nums)

    # Pairwise correlation of 10-digit vectors across Barrels 1..6 during 1991-2005!
    au91 = au[(au["draw_year"] >= 1991) & (au["draw_year"] <= 2005)]
    bvecs = np.zeros((6, 10), dtype=int)
    for arr in au91["ord"]:
        for pos in range(6):
            bvecs[pos, arr[pos]] += 1
    print("  au_super_66 (1991-2005) pairwise Pearson r across 6 barrels' 10-digit counts:")
    rs = []
    for i in range(6):
        row = f"    B{i+1}: "
        for j in range(6):
            r = pearsonr(bvecs[i], bvecs[j])[0]
            if j > i:
                rs.append(r)
            row += f"{r:+6.2f} "
        print(row)
    print(f"  Mean off-diagonal inter-barrel correlation (1991-2005): r_mean = {np.mean(rs):+.4f} (15 pairs, {(np.array(rs)>0).sum()}/15 positive!)")

    # Compare with 2006-2026 inter-barrel correlation!
    au06 = au[au["draw_year"] >= 2006]
    bvecs06 = np.zeros((6, 10), dtype=int)
    for arr in au06["ord"]:
        for pos in range(6):
            bvecs06[pos, arr[pos]] += 1
    rs06 = [pearsonr(bvecs06[i], bvecs06[j])[0] for i in range(6) for j in range(i + 1, 6)]
    print(f"  Mean off-diagonal inter-barrel correlation (2006-2026): r_mean = {np.mean(rs06):+.4f} ({(np.array(rs06)>0).sum()}/15 positive)")

    # Test within-draw barrel independence in 1991-2005: do adjacent barrels match more often than 10%?
    same_adj = []
    same_any_pair = []
    for arr in au91["ord"]:
        same_adj.append(sum(arr[i] == arr[i + 1] for i in range(5)))
        same_any_pair.append(sum(arr[i] == arr[j] for i in range(6) for j in range(i + 1, 6)))
    print(f"  1991-2005 within-draw adjacent matches: mean={np.mean(same_adj):.4f} (theo=0.5000); all-15 pairs: mean={np.mean(same_any_pair):.4f} (theo=1.5000)")

    # Test lag-1 repeat per barrel in 1991-2005
    lag1 = []
    ords = au91["ord"].tolist()
    for i in range(1, len(ords)):
        lag1.append(sum(ords[i][p] == ords[i - 1][p] for p in range(6)))
    print(f"  1991-2005 lag-1 same-barrel digit repeat: mean={np.mean(lag1):.4f} (theo=0.6000)")

    # Exact CUSUM / changepoint scan on (count of {1,2} minus count of {0,8}) across all 2,094 draws!
    au["d12_minus_08"] = au["ord"].apply(lambda a: sum(v in (1, 2) for v in a) - sum(v in (0, 8) for v in a))
    # Scan best window [i, j] maximizing z-score of d12_minus_08 (and pooled chi2)
    vals = au["d12_minus_08"].to_numpy()
    cs = np.concatenate([[0], np.cumsum(vals)])
    # Evaluate 5-year rolling windows and find exact break years
    print("\n  au_super_66 exact start/end scan (year-by-year mean(d12 - d08) per draw, theo=0.00):")
    for yr, grp in au.groupby("draw_year"):
        m = grp["d12_minus_08"].mean()
        bar = "+" * int(max(0, round(m * 10))) + "-" * int(max(0, round(-m * 10)))
        print(f"    {yr}: n={len(grp):2d}, mean(d12-d08)={m:+.3f} {bar}")

    # Sample 1991-2005 Super 66 draws for external cross-check (e.g. Trove newspapers / OzLotteries / Tatts)
    print("\n  Sample au_super_66 draws (1991-2005) for external cross-check:")
    for d in ["1991-06-01", "1993-07-03", "1995-03-04", "1998-08-01", "2000-01-01", "2002-06-01", "2005-01-01", "2006-01-07"]:
        m = au[au["draw_date"] >= d].head(1)
        if len(m):
            r = m.iloc[0]
            print(f"    Draw #{r.draw_number} ({r.draw_date}): {''.join(str(x) for x in r.ord)}")


if __name__ == "__main__":
    main()
