#!/usr/bin/env python3
"""Deep dive #2: Crack lt_jega r(main,bonus)=-0.84, check Trove au_super_66 match,
inspect lv_keno 2011-2016 ball structure, inspect LONACI Digital entryHash & pos 1..10."""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2, pearsonr

REPO = Path("/Users/alejandrotreny/Proyectos/lottery")


def exact_chi2_wor(counts: np.ndarray, n_draws: int, k: int, n_pool: int) -> tuple[float, float]:
    exp = n_draws * k / n_pool
    naive = float(np.sum((counts - exp) ** 2 / exp))
    exact = naive * (n_pool - 1.0) / (n_pool - k)
    return exact, float(chi2.sf(exact, df=n_pool - 1))


def parse_nums(s: str) -> list[int]:
    if not isinstance(s, str) or not s.strip():
        return []
    return json.loads(s)


def main() -> None:
    draws = pd.read_parquet(REPO / "data/curated/draws.parquet")

    # =========================================================================
    # 1. CRACK LITHUANIA lt_jega r(main, bonus) = -0.840 & -0.709!!
    # =========================================================================
    print("=" * 80)
    print("1. CRACKING LITHUANIA lt_jega MAIN vs BONUS MYSTERY")
    print("=" * 80)
    lt = draws[draws["game_id"] == "lt_jega"].sort_values(["draw_date", "draw_id"]).copy()
    lt["nums"] = lt["main_numbers"].apply(parse_nums)
    lt["b"] = lt["bonus_numbers"].apply(lambda s: parse_nums(s)[0] if parse_nums(s) else None)

    for label, d1, d2 in [("1996-2005", "1996-01-01", "2005-12-31"),
                          ("2006-2009", "2006-01-01", "2009-12-31"),
                          ("2010-2018", "2010-01-01", "2018-12-31"),
                          ("2019-2026", "2019-01-01", "2026-12-31")]:
        g = lt[(lt["draw_date"] >= d1) & (lt["draw_date"] <= d2)]
        mc = np.zeros(30, dtype=int)
        bc = np.zeros(30, dtype=int)
        for _, r in g.iterrows():
            for v in r["nums"]:
                mc[v - 1] += 1
            bc[int(r["b"]) - 1] += 1
        mstat, mp = exact_chi2_wor(mc, len(g), 6, 30)
        bstat, bp = exact_chi2_wor(bc, len(g), 1, 30)
        tc = mc + bc
        tstat, tp = exact_chi2_wor(tc, len(g), 7, 30)
        r_mb, p_mb = pearsonr(mc, bc)
        print(f"\n[{label}] n={len(g)} | MAIN chi2={mstat:.1f} (p={mp:.2e}) | BONUS chi2={bstat:.1f} (p={bp:.2e}) | 7-BALL chi2={tstat:.1f} (p={tp:.2e}) | r(M,B)={r_mb:+.3f}")
        # Check where bonus sits relative to sorted main (rank 0..6)
        ranks = [sum(v < r["b"] for v in r["nums"]) for _, r in g.iterrows()]
        print("  Bonus rank among 7 sorted balls (0=smallest..6=largest, uniform=14.3% each):",
              {k: round(100 * v / len(g), 1) for k, v in pd.Series(ranks).value_counts().sort_index().items()})
        if label in ("2006-2009", "2010-2018", "2019-2026"):
            print("  Ball | Main  (exp)  | Bonus (exp) | Total7 (exp) | B/(M+B) share (theo 14.3%)")
            em, eb, et = len(g) * 6 / 30, len(g) / 30, len(g) * 7 / 30
            for i in range(30):
                sh = 100 * bc[i] / max(1, tc[i])
                if abs(sh - 14.3) > 3.5 or label == "2006-2009":
                    print(f"   {i+1:2d}  | {mc[i]:4d} ({em:5.1f}) | {bc[i]:4d} ({eb:5.1f}) | {tc[i]:4d} ({et:5.1f}) | {sh:5.1f}%")

    # Year-by-year r(main, bonus) and 7-ball chi2!
    print("\nYear-by-year lt_jega: MAIN chi2, BONUS chi2, 7-BALL chi2, r(M,B):")
    for yr, g in lt.groupby("draw_year"):
        mc = np.zeros(30, dtype=int)
        bc = np.zeros(30, dtype=int)
        for _, r in g.iterrows():
            for v in r["nums"]:
                mc[v - 1] += 1
            bc[int(r["b"]) - 1] += 1
        ms, mp = exact_chi2_wor(mc, len(g), 6, 30)
        bs, bp = exact_chi2_wor(bc, len(g), 1, 30)
        ts, tp = exact_chi2_wor(mc + bc, len(g), 7, 30)
        rmb = pearsonr(mc, bc)[0]
        print(f"  {yr} (n={len(g):3d}): MAIN={ms:6.1f}({mp:.1e}) | BON={bs:5.1f}({bp:.1e}) | ALL7={ts:5.1f}({tp:.1e}) | r(M,B)={rmb:+.2f}")

    # Inspect raw LotteryExtreme JSON for lt_jega around 2005-12, 2006-01, 2010-01, 2018-01, 2025-01!
    with gzip.open(REPO / "data/raw/agent_w2_europe_draws_expansion/lithuania/lt_jega_1996_2026_le.json.gz", "rt") as f:
        lt_raw = json.load(f)
    print("\nRaw lt_jega JSON sample months:")
    for mk in ["2005-12", "2006-01", "2007-06", "2010-01", "2018-01", "2025-01"]:
        if mk in lt_raw["months"]:
            print(f"  Month {mk}:", str(lt_raw["months"][mk])[:400])

    # =========================================================================
    # 2. CHECK AU SUPER 66 AGAINST TROVE CANBERRA TIMES DRAWS!
    # =========================================================================
    print("\n" + "=" * 80)
    print("2. AUSTRALIA au_super_66 TROVE CROSS-CHECK & EXACT CHANGEPOINT")
    print("=" * 80)
    au = draws[draws["game_id"] == "au_super_66"].sort_values(["draw_date", "draw_id"]).copy()
    au["ord"] = au["main_numbers_drawn_order"].apply(parse_nums)
    au["str6"] = au["ord"].apply(lambda a: "".join(str(x) for x in a))
    for label, target_date, target_num in [
        ("Trove 1991-01-20 (Sat Jan 19)", "1991-01-19", "063666"),
        ("Trove Draw 1017 1991-04-21 (Sat Apr 20)", "1991-04-20", "124552"),
        ("Trove Draw 1499 1995-12-03 (Sat Dec 2)", "1995-12-02", "542161"),
    ]:
        m = au[au["draw_date"] == target_date]
        if len(m):
            r = m.iloc[0]
            print(f"  {label}: Lotterywest Draw #{r.draw_number} ({r.draw_date}) = {r.str6} vs Trove = {target_num} -> MATCH={r.str6 == target_num}")
        else:
            print(f"  {label}: not found on {target_date}")

    # Test digit ink/shape/symmetry hypothesis and exact changepoint in au_super_66
    # Maximize 2-sample chi2 split or CUSUM on {1,2} vs {0,8} across draws
    au = au.reset_index(drop=True)
    # Check exact start and end year of high {1,2} - {0,8}
    for y_start in [1986, 1987, 1990, 1991]:
        for y_end in [2004, 2005, 2006]:
            sub = au[(au["draw_year"] >= y_start) & (au["draw_year"] <= y_end)]
            c = np.zeros(10, dtype=int)
            for arr in sub["ord"]:
                for v in arr:
                    c[v] += 1
            exp = len(sub) * 6 / 10
            st = float(np.sum((c - exp) ** 2 / exp))
            pv = float(chi2.sf(st, df=9))
            print(f"  Window {y_start}-{y_end} (n={len(sub):3d}): chi2={st:6.2f}, p={pv:.3e}, counts={c.tolist()}")

    # =========================================================================
    # 3. LATVIA lv_keno 2011-2016 STRUCTURE (BALL PATTERN / RACKS / MOD / NEIGHBORS)
    # =========================================================================
    print("\n" + "=" * 80)
    print("3. LATVIA lv_keno 2011-2016 BALL-LEVEL PROFILE")
    print("=" * 80)
    lv = draws[draws["game_id"] == "lv_keno"].sort_values(["draw_date", "draw_id"]).copy()
    lv["nums"] = lv["main_numbers"].apply(parse_nums)
    w_lv = lv[(lv["draw_year"] >= 2011) & (lv["draw_year"] <= 2016)]
    c = np.zeros(62, dtype=int)
    for arr in w_lv["nums"]:
        for v in arr:
            c[v - 1] += 1
    exp = len(w_lv) * 20 / 62
    sd = np.sqrt(len(w_lv) * (20 / 62) * (1 - 20 / 62))
    print(f"  lv_keno 2011-2016 (n={len(w_lv)}), exp={exp:.1f}, sd={sd:.2f}")
    print("  Ball z-scores (1..62, 10 per line):")
    for i in range(62):
        z = (c[i] - exp) / sd
        print(f"{i+1:2d}:{z:+5.2f}", end="\n" if (i + 1) % 10 == 0 or i == 61 else " ")
    # Test linear trend, tens/units, mod 2..10, rack-of-10!
    r_lin, p_lin = pearsonr(np.arange(1, 63), c)
    print(f"  Linear trend 1..62: r={r_lin:+.3f} (p={p_lin:.3e})")
    for b_start, b_end in [(1, 10), (11, 20), (21, 30), (31, 40), (41, 50), (51, 62)]:
        sub_c = c[b_start - 1 : b_end]
        print(f"    Range {b_start:2d}-{b_end:2d}: mean={sub_c.mean():.1f} (z_mean={(sub_c.mean()-exp)/(sd/np.sqrt(len(sub_c))):+.2f})")

    # =========================================================================
    # 4. LONACI DIGITAL: PRE/POST entryHash, POSITIONS 1..10, EXACT STRUCTURE
    # =========================================================================
    print("\n" + "=" * 80)
    print("4. LONACI DIGITAL — POSITIONS 1..10, HASH PERIOD, REPDIGITS BY YEAR")
    print("=" * 80)
    ci = draws[draws["game_id"] == "ci_loto_bonheur_5_90"].sort_values(["draw_date", "draw_id"]).copy()
    ci["nums"] = ci["main_numbers"].apply(parse_nums)
    ci["ord"] = ci["main_numbers_drawn_order"].apply(parse_nums)
    ci["meta"] = ci["extra_label"].apply(lambda s: json.loads(s) if isinstance(s, str) and s.strip() else {})
    ci["draw_name"] = ci["meta"].apply(lambda d: d.get("draw_name", ""))
    ci["mach"] = ci["meta"].apply(lambda d: d.get("machine_numbers", []))
    ci["has_hash"] = ci["meta"].apply(lambda d: "entry_hash" in d)
    ci["is_digital"] = ci["draw_name"].str.contains("Digital", case=False, na=False)

    repdigits = {11, 22, 33, 44, 55, 66, 77, 88}
    dig = ci[ci["is_digital"]].copy()
    print("  LONACI Digital repdigits {11,22..88} share by YEAR (expected = 8/90 = 8.89%):")
    for yr, g in dig.groupby("draw_year"):
        tot = 0
        rep = 0
        for _, r in g.iterrows():
            all10 = r["nums"] + r["mach"]
            tot += len(all10)
            rep += sum(v in repdigits for v in all10)
        z = (rep - tot * 8 / 90) / np.sqrt(tot * (8 / 90) * (82 / 90))
        print(f"    {yr}: n={len(g):4d}, rep={rep:4d}/{tot:5d} ({100*rep/tot:5.2f}%, exp 8.89%, z={z:+.2f})")

    # Check specifically the 72 entryHash draws in Dec 2026!
    hd = dig[dig["has_hash"]]
    tot_h = sum(len(r["nums"]) + len(r["mach"]) for _, r in hd.iterrows())
    rep_h = sum(sum(v in repdigits for v in r["nums"] + r["mach"]) for _, r in hd.iterrows())
    print(f"  LONACI entryHash draws (2026-12-04..22, n={len(hd)}): rep={rep_h}/{tot_h} ({100*rep_h/tot_h:.2f}%, exp 8.89%)")

    # Check Classic draws repdigit share as control!
    cl = ci[~ci["is_digital"] & ~ci["draw_name"].str.contains("Special Weekend|Nuit", case=False, na=False)]
    tot_c = sum(len(r["nums"]) for _, r in cl.iterrows())
    rep_c = sum(sum(v in repdigits for v in r["nums"]) for _, r in cl.iterrows())
    print(f"  LONACI Classic draws (n={len(cl)}): rep={rep_c}/{tot_c} ({100*rep_c/tot_c:.2f}%, exp 8.89%)")

    # Check Special Weekend 1h & 3h repdigit share!
    sw = ci[ci["draw_name"].str.contains("Special Weekend", case=False, na=False)]
    tot_s = sum(len(r["nums"]) + len(r["mach"]) for _, r in sw.iterrows())
    rep_s = sum(sum(v in repdigits for v in r["nums"] + r["mach"]) for _, r in sw.iterrows())
    z_s = (rep_s - tot_s * 8 / 90) / np.sqrt(tot_s * (8 / 90) * (82 / 90))
    print(f"  LONACI Special Weekend 1h/3h (n={len(sw)}): rep={rep_s}/{tot_s} ({100*rep_s/tot_s:.2f}%, exp 8.89%, z={z_s:+.2f})")

    # Check POSITIONS 1..5 in WIN and 1..5 in MACH for repdigits AND for ball 19/88/90/44!
    dig23 = dig[dig["draw_year"] >= 2023]
    print("\n  LONACI Digital (2023-2026) repdigit share by drawn position (W1..W5, M1..M5, exp=8.89%):")
    for label, col in [("WIN", "ord"), ("MACH", "mach")]:
        for pos in range(5):
            vals = [r[col][pos] for _, r in dig23.iterrows() if len(r[col]) == 5]
            rep_p = sum(v in repdigits for v in vals)
            c_p = np.zeros(90, dtype=int)
            for v in vals:
                c_p[v - 1] += 1
            st_p = float(np.sum((c_p - len(vals) / 90) ** 2 / (len(vals) / 90)))
            pv_p = float(chi2.sf(st_p, df=89))
            top3 = sorted([(int(c_p[i]), i + 1) for i in range(90)], reverse=True)[:3]
            print(f"    {label} Pos {pos+1}: n={len(vals)}, rep={100*rep_p/len(vals):5.2f}%, chi2={st_p:6.1f} (p={pv_p:.2e}), top3={top3}")

    # Check within-draw co-occurrence of repdigits in LONACI Digital 2023-2026!
    rep_per_draw = [sum(v in repdigits for v in r["nums"] + r["mach"]) for _, r in dig23.iterrows()]
    print(f"  Repdigits per 10-ball Digital draw (mean={np.mean(rep_per_draw):.3f}, exp=0.889): dist={dict(pd.Series(rep_per_draw).value_counts().sort_index())}")


if __name__ == "__main__":
    main()
