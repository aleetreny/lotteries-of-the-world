#!/usr/bin/env python3
"""Deep forensic analysis of the 4 Wave-2 statistical anomalies (read-only on curated & W2 raw)."""
from __future__ import annotations

import gzip
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2

REPO = Path("/Users/alejandrotreny/Proyectos/lottery")
OUT_DIR = REPO / "data/raw/agent_w3_hardware_rng_and_forensics"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def exact_chi2_wor(counts: np.ndarray, n_draws: int, k: int, n_pool: int) -> tuple[float, float, float]:
    """Joe (1993) exact finite-population without-replacement chi-square test."""
    exp = n_draws * k / n_pool
    naive = float(np.sum((counts - exp) ** 2 / exp))
    corr = (n_pool - 1.0) / (n_pool - k)
    exact = naive * corr
    pval = float(chi2.sf(exact, df=n_pool - 1))
    return exact, pval, naive


def exact_chi2_wr(counts: np.ndarray, total_trials: int, n_pool: int) -> tuple[float, float]:
    exp = total_trials / n_pool
    stat = float(np.sum((counts - exp) ** 2 / exp))
    pval = float(chi2.sf(stat, df=n_pool - 1))
    return stat, pval


def parse_nums(s: str) -> list[int]:
    if not isinstance(s, str) or not s.strip():
        return []
    return json.loads(s)


def main() -> None:
    draws = pd.read_parquet(REPO / "data/curated/draws.parquet")

    # =========================================================================
    # 1. LITHUANIA lt_jega
    # =========================================================================
    print("=" * 80)
    print("1. LITHUANIA lt_jega (6/30)")
    print("=" * 80)
    lt = draws[draws["game_id"] == "lt_jega"].sort_values(["draw_date", "draw_id"]).copy()
    lt["nums"] = lt["main_numbers"].apply(parse_nums)
    lt["bnums"] = lt["bonus_numbers"].apply(parse_nums)
    lt["k"] = lt["nums"].apply(len)
    lt["min_v"] = lt["nums"].apply(lambda x: min(x) if x else None)
    lt["max_v"] = lt["nums"].apply(lambda x: max(x) if x else None)
    lt["uniq_k"] = lt["nums"].apply(lambda x: len(set(x)))
    lt["num_sig"] = lt["main_numbers"]
    print(f"Total rows: {len(lt)}, unique draw_dates: {lt['draw_date'].nunique()}, k values: {lt['k'].value_counts().to_dict()}")
    print(f"min_v={lt['min_v'].min()}, max_v={lt['max_v'].max()}, non-unique draws: {(lt['uniq_k'] != lt['k']).sum()}")

    # Check exact consecutive/global duplicates
    lt["same_as_prev"] = lt["num_sig"] == lt["num_sig"].shift(1)
    print(f"Consecutive identical main_numbers: {lt['same_as_prev'].sum()}")
    print(f"Duplicate main_numbers overall: {lt['num_sig'].duplicated().sum()}")
    if lt["num_sig"].duplicated().sum() > 0:
        dups = lt[lt["num_sig"].duplicated(keep=False)].sort_values(["num_sig", "draw_date"])
        print("Sample duplicate main_numbers in lt_jega (top 20):")
        print(dups[["draw_date", "draw_number", "main_numbers", "bonus_numbers"]].head(20).to_string())

    print("\nYear-by-year lt_jega uniformity (1..30):")
    for yr, grp in lt.groupby("draw_year"):
        c = np.zeros(30, dtype=int)
        for arr in grp["nums"]:
            for v in arr:
                if 1 <= v <= 30:
                    c[v - 1] += 1
        stat, p, _ = exact_chi2_wor(c, len(grp), 6, 30)
        hot = int(np.argmax(c) + 1)
        cold = int(np.argmin(c) + 1)
        exp = len(grp) * 6 / 30
        b_cnt = grp["bnums"].apply(len).sum()
        print(f"  {yr}: n={len(grp):3d} | chi2={stat:7.2f} | p={p:10.3e} | hot={hot:2d}({c[hot-1]:3d}/{exp:.1f}) cold={cold:2d}({c[cold-1]:3d}) | bonus_present={b_cnt}")

    # Inspect 2005-2010 in detail (by quarter / half-year + exact ball counts)
    sub06 = lt[(lt["draw_date"] >= "2005-01-01") & (lt["draw_date"] <= "2011-12-31")].copy()
    sub06["ym"] = sub06["draw_date"].str.slice(0, 7)
    print("\nlt_jega 2006-2009 exact ball counts (1..30):")
    w0609 = lt[(lt["draw_year"] >= 2006) & (lt["draw_year"] <= 2009)]
    c0609 = np.zeros(30, dtype=int)
    for arr in w0609["nums"]:
        for v in arr:
            c0609[v - 1] += 1
    exp0609 = len(w0609) * 6 / 30
    sd0609 = np.sqrt(len(w0609) * (6 / 30) * (1 - 6 / 30))
    for b in range(1, 31):
        z = (c0609[b - 1] - exp0609) / sd0609
        print(f"  Ball {b:2d}: {c0609[b-1]:3d} (exp {exp0609:.1f}, z={z:+.2f})", end="\n" if b % 5 == 0 else " | ")

    # Check raw lt_jega json.gz structure
    with gzip.open(REPO / "data/raw/agent_w2_europe_draws_expansion/lithuania/lt_jega_1996_2026_le.json.gz", "rt") as f:
        lt_raw = json.load(f)
    print(f"\nRaw lt_jega type={type(lt_raw)}, len={len(lt_raw) if hasattr(lt_raw, '__len__') else 'N/A'}")
    if isinstance(lt_raw, list):
        print("Sample raw lt_jega records around 2006-01, 2007-06, 2009-12, 2010-01:")
        for target in ["2005-12", "2006-01", "2006-06", "2007-06", "2008-06", "2009-06", "2009-12", "2010-01"]:
            matches = [r for r in lt_raw if target in str(r)][:2]
            for m in matches:
                print(" ", m)
    elif isinstance(lt_raw, dict):
        print("Raw keys:", list(lt_raw.keys())[:10])

    # Check exact changepoint month in lt_jega (2005-2010)
    print("\nlt_jega half-year scan (2004-2011) + hot balls (e.g., 1..15 vs 16..30, odd/even, top hot balls):")
    for yr in range(2004, 2012):
        for half, (m1, m2) in [("H1", ("01", "06")), ("H2", ("07", "12"))]:
            g = lt[(lt["draw_date"] >= f"{yr}-{m1}-01") & (lt["draw_date"] <= f"{yr}-{m2}-31")]
            if len(g) < 10:
                continue
            c = np.zeros(30, dtype=int)
            for arr in g["nums"]:
                for v in arr:
                    c[v - 1] += 1
            stat, p, _ = exact_chi2_wor(c, len(g), 6, 30)
            top3 = sorted([(c[i], i + 1) for i in range(30)], reverse=True)[:3]
            bot3 = sorted([(c[i], i + 1) for i in range(30)])[:3]
            print(f"  {yr}-{half}: n={len(g):3d} | chi2={stat:6.2f} | p={p:9.2e} | top3={top3} | bot3={bot3}")

    # =========================================================================
    # 2. LATVIA lv_keno
    # =========================================================================
    print("\n" + "=" * 80)
    print("2. LATVIA lv_keno (20/62)")
    print("=" * 80)
    lv = draws[draws["game_id"] == "lv_keno"].sort_values(["draw_date", "draw_id"]).copy()
    lv["nums"] = lv["main_numbers"].apply(parse_nums)
    lv["k"] = lv["nums"].apply(len)
    lv["min_v"] = lv["nums"].apply(lambda x: min(x) if x else None)
    lv["max_v"] = lv["nums"].apply(lambda x: max(x) if x else None)
    lv["num_sig"] = lv["main_numbers"]
    print(f"Total rows: {len(lv)}, unique dates: {lv['draw_date'].nunique()}, k={lv['k'].value_counts().to_dict()}")
    print(f"min_v={lv['min_v'].min()}, max_v={lv['max_v'].max()}, dup main_numbers={lv['num_sig'].duplicated().sum()}")
    if lv["num_sig"].duplicated().sum() > 0:
        print("Duplicate lv_keno draws:")
        print(lv[lv["num_sig"].duplicated(keep=False)][["draw_date", "draw_id", "extra_label", "main_numbers"]].head(15).to_string())

    print("\nYear-by-year lv_keno uniformity (1..62):")
    for yr, grp in lv.groupby("draw_year"):
        c = np.zeros(62, dtype=int)
        for arr in grp["nums"]:
            for v in arr:
                if 1 <= v <= 62:
                    c[v - 1] += 1
        stat, p, _ = exact_chi2_wor(c, len(grp), 20, 62)
        hot = int(np.argmax(c) + 1)
        cold = int(np.argmin(c) + 1)
        exp = len(grp) * 20 / 62
        sess = grp["extra_label"].value_counts().to_dict()
        print(f"  {yr}: n={len(grp):4d} | chi2={stat:7.2f} | p={p:10.3e} | hot={hot:2d}({c[hot-1]:4d}/{exp:.1f}) cold={cold:2d}({c[cold-1]:4d}) | sessions={len(sess)}")

    print("\nlv_keno 2011-2016 exact ball counts (1..62) sorted by z-score (top 12 hot & top 12 cold):")
    w1116 = lv[(lv["draw_year"] >= 2011) & (lv["draw_year"] <= 2016)]
    c1116 = np.zeros(62, dtype=int)
    for arr in w1116["nums"]:
        for v in arr:
            c1116[v - 1] += 1
    exp1116 = len(w1116) * 20 / 62
    sd1116 = np.sqrt(len(w1116) * (20 / 62) * (1 - 20 / 62))
    zlist = [((c1116[i] - exp1116) / sd1116, i + 1, int(c1116[i])) for i in range(62)]
    zlist.sort(reverse=True)
    print(f"  Window n={len(w1116)}, exp={exp1116:.1f}, sd={sd1116:.2f}")
    print("  Top 12 HOT:", [(b, cnt, round(z, 2)) for z, b, cnt in zlist[:12]])
    print("  Top 12 COLD:", [(b, cnt, round(z, 2)) for z, b, cnt in zlist[-12:]])
    # Also check by session in 2011-2016!
    print("  Breakdown by session (extra_label) in 2011-2016:")
    for sess, grp in w1116.groupby("extra_label"):
        c = np.zeros(62, dtype=int)
        for arr in grp["nums"]:
            for v in arr:
                c[v - 1] += 1
        stat, p, _ = exact_chi2_wor(c, len(grp), 20, 62)
        print(f"    session={sess!r}: n={len(grp):4d} | chi2={stat:7.2f} | p={p:.3e} | hot={int(np.argmax(c)+1)} cold={int(np.argmin(c)+1)}")

    print("\nlv_keno half-year scan (2009-2018):")
    for yr in range(2009, 2019):
        for half, (m1, m2) in [("H1", ("01", "06")), ("H2", ("07", "12"))]:
            g = lv[(lv["draw_date"] >= f"{yr}-{m1}-01") & (lv["draw_date"] <= f"{yr}-{m2}-31")]
            if len(g) < 20:
                continue
            c = np.zeros(62, dtype=int)
            for arr in g["nums"]:
                for v in arr:
                    c[v - 1] += 1
            stat, p, _ = exact_chi2_wor(c, len(g), 20, 62)
            print(f"  {yr}-{half}: n={len(g):4d} | chi2={stat:6.2f} | p={p:9.2e} | hot={int(np.argmax(c)+1)}({c.max()}) cold={int(np.argmin(c)+1)}({c.min()})")

    with gzip.open(REPO / "data/raw/agent_w2_europe_draws_expansion/latvia/lv_keno_2001_2026_le.json.gz", "rt") as f:
        lv_raw = json.load(f)
    print(f"\nRaw lv_keno type={type(lv_raw)}, len={len(lv_raw) if hasattr(lv_raw, '__len__') else 'N/A'}")
    if isinstance(lv_raw, list):
        for target in ["2010-12", "2011-01", "2013-06", "2016-12", "2017-01"]:
            matches = [r for r in lv_raw if target in str(r)][:2]
            for m in matches:
                print(" ", m)

    # =========================================================================
    # 3. IVORY COAST ci_loto_bonheur_5_90
    # =========================================================================
    print("\n" + "=" * 80)
    print("3. IVORY COAST ci_loto_bonheur_5_90 (Official LONACI JSON API)")
    print("=" * 80)
    ci = draws[draws["game_id"] == "ci_loto_bonheur_5_90"].sort_values(["draw_date", "draw_id"]).copy()
    ci["nums"] = ci["main_numbers"].apply(parse_nums)
    ci["ord_nums"] = ci["main_numbers_drawn_order"].apply(parse_nums)
    ci["meta"] = ci["extra_label"].apply(lambda s: json.loads(s) if isinstance(s, str) and s.strip() else {})
    ci["draw_name"] = ci["meta"].apply(lambda d: d.get("draw_name", ""))
    ci["bucket"] = ci["meta"].apply(lambda d: d.get("bucket", ""))
    ci["mach_nums"] = ci["meta"].apply(lambda d: d.get("machine_numbers", []))
    ci["has_hash"] = ci["meta"].apply(lambda d: "entry_hash" in d)
    ci["is_digital"] = ci["draw_name"].str.contains("Digital", case=False, na=False)

    print("By bucket & draw_name (main winning numbers):")
    for (bucket, dname), grp in ci.groupby(["bucket", "draw_name"]):
        c = np.zeros(90, dtype=int)
        for arr in grp["nums"]:
            for v in arr:
                if 1 <= v <= 90:
                    c[v - 1] += 1
        stat, p, _ = exact_chi2_wor(c, len(grp), 5, 90)
        # Also test machine_numbers if present
        m_grp = grp[grp["mach_nums"].apply(len) == 5]
        mp_str = "N/A"
        if len(m_grp) >= 20:
            mc = np.zeros(90, dtype=int)
            for arr in m_grp["mach_nums"]:
                for v in arr:
                    if 1 <= v <= 90:
                        mc[v - 1] += 1
            mstat, mp, _ = exact_chi2_wor(mc, len(m_grp), 5, 90)
            mp_str = f"n={len(m_grp)} chi2={mstat:.1f} p={mp:.2e} hot={int(np.argmax(mc)+1)}"
        top3 = sorted([(c[i], i + 1) for i in range(90)], reverse=True)[:3]
        print(f"  {bucket:14s} | {dname:20s} | n={len(grp):4d} ({grp.draw_date.min()}..{grp.draw_date.max()}) | win chi2={stat:6.1f} p={p:9.2e} top3={top3} | mach: {mp_str}")

    # Deep dive into Digital draws by year & month + check exact duplicates, entry_hash, overlap with machine_numbers, drawn order!
    dig = ci[ci["is_digital"]].copy()
    print(f"\nDigital draws total: {len(dig)}, dates={dig.draw_date.min()}..{dig.draw_date.max()}, with_hash={dig['has_hash'].sum()}")
    print("Digital draws by YEAR:")
    for yr, grp in dig.groupby("draw_year"):
        c = np.zeros(90, dtype=int)
        for arr in grp["nums"]:
            for v in arr:
                c[v - 1] += 1
        stat, p, _ = exact_chi2_wor(c, len(grp), 5, 90)
        mc = np.zeros(90, dtype=int)
        m_grp = grp[grp["mach_nums"].apply(len) == 5]
        for arr in m_grp["mach_nums"]:
            for v in arr:
                mc[v - 1] += 1
        mstat, mp, _ = exact_chi2_wor(mc, len(m_grp), 5, 90) if len(m_grp) >= 20 else (0, 1, 0)
        top5 = sorted([(c[i], i + 1) for i in range(90)], reverse=True)[:5]
        mtop5 = sorted([(mc[i], i + 1) for i in range(90)], reverse=True)[:5]
        print(f"  {yr}: n={len(grp):4d} | WIN chi2={stat:7.1f} p={p:9.2e} top5={top5} | MACH chi2={mstat:6.1f} p={mp:9.2e} top5={mtop5}")

    print("\nDigital draws by HALF-YEAR (2022-2026) — WINNING & MACHINE:")
    for yr in range(2022, 2027):
        for half, (m1, m2) in [("H1", ("01", "06")), ("H2", ("07", "12"))]:
            grp = dig[(dig["draw_date"] >= f"{yr}-{m1}-01") & (dig["draw_date"] <= f"{yr}-{m2}-31")]
            if len(grp) < 20:
                continue
            c = np.zeros(90, dtype=int)
            for arr in grp["nums"]:
                for v in arr:
                    c[v - 1] += 1
            stat, p, _ = exact_chi2_wor(c, len(grp), 5, 90)
            top3 = sorted([(c[i], i + 1) for i in range(90)], reverse=True)[:3]
            bot3 = sorted([(c[i], i + 1) for i in range(90)])[:3]
            print(f"  {yr}-{half}: n={len(grp):4d} | chi2={stat:6.1f} p={p:9.2e} | top3={top3} | bot3={bot3}")

    # Check if winning & machine numbers in Digital draws share the SAME ball bias! (Correlation of ball frequencies!)
    c_win = np.zeros(90, dtype=int)
    c_mach = np.zeros(90, dtype=int)
    overlap_cnt = 0
    for _, row in dig.iterrows():
        for v in row["nums"]:
            c_win[v - 1] += 1
        for v in row["mach_nums"]:
            c_mach[v - 1] += 1
        if set(row["nums"]) & set(row["mach_nums"]):
            overlap_cnt += 1
    r_wm = float(np.corrcoef(c_win, c_mach)[0, 1])
    print(f"\nDigital WIN vs MACH ball-frequency Pearson r = {r_wm:+.4f}, draws with WIN∩MACH non-empty = {overlap_cnt}/{len(dig)}")

    # Check correlation across the 3 Digital games (Digital 21h, Digital 23h, Digital Reveil 7h)
    freqs = {}
    for dname in ["Digital 21h", "Digital 23h", "Digital Reveil 7h"]:
        grp = dig[dig["draw_name"] == dname]
        c = np.zeros(90, dtype=int)
        for arr in grp["nums"]:
            for v in arr:
                c[v - 1] += 1
        freqs[dname] = c
    print("Pairwise correlation of 90-ball frequency vectors across Digital sub-games:")
    names = list(freqs.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            r = float(np.corrcoef(freqs[names[i]], freqs[names[j]])[0, 1])
            print(f"  r({names[i]}, {names[j]}) = {r:+.4f}")

    # Check positional order (pos 1..5) in Digital draws + duplicate check + lag-1 repeat
    print("Digital draws positional distribution (pos 1..5 in drawn_order):")
    for pos in range(5):
        pc = np.zeros(90, dtype=int)
        valid = 0
        for arr in dig["ord_nums"]:
            if len(arr) == 5:
                pc[arr[pos] - 1] += 1
                valid += 1
        stat, p = exact_chi2_wr(pc, valid, 90)
        top3 = sorted([(pc[i], i + 1) for i in range(90)], reverse=True)[:3]
        print(f"  Pos {pos+1}: n={valid} | chi2={stat:6.1f} | p={p:9.2e} | top3={top3}")
    print(f"Digital exact duplicate main_numbers: {dig['main_numbers'].duplicated().sum()}")

    # Check raw LONACI JSON sample entries
    with open(REPO / "data/raw/agent_w2_apac_africa_expansion/ci/lonaci_loto_bonheur_all_months.json") as f:
        ci_raw = json.load(f)
    print(f"Raw LONACI JSON type={type(ci_raw)}, keys/len={len(ci_raw)}")
    if isinstance(ci_raw, dict):
        k0 = list(ci_raw.keys())[-1]
        print(f"Sample raw LONACI key={k0}, subkeys={list(ci_raw[k0].keys()) if isinstance(ci_raw[k0], dict) else type(ci_raw[k0])}")
        # inspect a digital draw entry raw structure
        txt = json.dumps(ci_raw[k0])[:1200]
        print("Raw snippet:", txt)

    # =========================================================================
    # 4. AUSTRALIA au_super_66
    # =========================================================================
    print("\n" + "=" * 80)
    print("4. AUSTRALIA au_super_66 (Official Lotterywest CSV)")
    print("=" * 80)
    au = draws[draws["game_id"] == "au_super_66"].sort_values(["draw_date", "draw_id"]).copy()
    au["nums"] = au["main_numbers"].apply(parse_nums)
    au["ord_nums"] = au["main_numbers_drawn_order"].apply(parse_nums)
    print(f"Total rows: {len(au)}, dates={au.draw_date.min()}..{au.draw_date.max()}, ord_nums valid={(au['ord_nums'].apply(len)==6).sum()}")

    # Period breakdown: 1986-1990, 1991-2005, 2006-2026 + POSITIONAL BREAKDOWN!
    for label, d1, d2 in [
        ("ALL 1986-2026", "1986-01-01", "2026-12-31"),
        ("1986-1990", "1986-01-01", "1990-12-31"),
        ("1991-2005", "1991-01-01", "2005-12-31"),
        ("2006-2026", "2006-01-01", "2026-12-31"),
    ]:
        g = au[(au["draw_date"] >= d1) & (au["draw_date"] <= d2)]
        all_c = np.zeros(10, dtype=int)
        for arr in g["ord_nums"]:
            for v in arr:
                all_c[v] += 1
        stat, p = exact_chi2_wr(all_c, len(g) * 6, 10)
        print(f"\n  [{label}] n={len(g)} (draws {g.draw_number.iloc[0]}..{g.draw_number.iloc[-1]}): POOLED chi2={stat:.2f}, p={p:.3e}")
        print(f"    Pooled counts 0..9: {all_c.tolist()} (exp={len(g)*6/10:.1f})")
        for pos in range(6):
            pc = np.zeros(10, dtype=int)
            for arr in g["ord_nums"]:
                pc[arr[pos]] += 1
            pstat, pp = exact_chi2_wr(pc, len(g), 10)
            hot = int(np.argmax(pc))
            cold = int(np.argmin(pc))
            print(f"    Barrel/Pos {pos+1}: chi2={pstat:6.2f} p={pp:9.3e} | counts={pc.tolist()} | hot={hot}({pc[hot]}) cold={cold}({pc[cold]})")

    # Fine-grained year-by-year scan for au_super_66 (1986..2026) — especially digits 1 & 2 share and chi2!
    print("\nYear-by-year au_super_66 (share of digits {1,2} vs expected 20.0%, and {0,8} vs 20.0%):")
    for yr, grp in au.groupby("draw_year"):
        c = np.zeros(10, dtype=int)
        for arr in grp["ord_nums"]:
            for v in arr:
                c[v] += 1
        tot = int(c.sum())
        stat, p = exact_chi2_wr(c, tot, 10)
        p12 = 100.0 * (c[1] + c[2]) / tot
        p08 = 100.0 * (c[0] + c[8]) / tot
        print(f"  {yr}: n={len(grp):2d} | chi2={stat:5.2f} p={p:.3f} | d1+d2={p12:5.1f}% | d0+d8={p08:5.1f}% | counts={c.tolist()}")

    # Also check raw CSV header & sample lines of lw_2115_super66.csv
    raw_s66 = REPO / "data/raw/agent_w2_apac_africa_expansion/au/lw_2115_super66.csv"
    print("\nRaw Lotterywest Super 66 CSV first 5 & 1991/2005 transition lines:")
    s66_df = pd.read_csv(raw_s66)
    print("Columns:", s66_df.columns.tolist(), "shape:", s66_df.shape)
    print(s66_df.head(5).to_string())
    print(s66_df.tail(5).to_string())


if __name__ == "__main__":
    main()
