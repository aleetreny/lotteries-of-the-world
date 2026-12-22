#!/usr/bin/env python3
"""Deep dive #3:
1. Dissect lt_jega mod-4 / rack / main-vs-bonus exact changepoints & structure
2. Dissect lv_keno 10-ball block (1-10, 11-20, 21-30, 31-40, 41-50, 51-62) changepoints
3. Dissect LONACI Digital 9x10 (tens x units) heatmap & exact start/end changepoints
4. Inspect loterijos.net & australia.national-lottery.com HTML structure to pull independent cross-check draws
"""
from __future__ import annotations

import json
import re
import ssl
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2

REPO = Path("/Users/alejandrotreny/Proyectos/lottery")
RAW_OUT = REPO / "data/raw/agent_w3_hardware_rng_and_forensics"
RAW_OUT.mkdir(parents=True, exist_ok=True)


def parse_nums(s: str) -> list[int]:
    if not isinstance(s, str) or not s.strip():
        return []
    return json.loads(s)


def main() -> None:
    draws = pd.read_parquet(REPO / "data/curated/draws.parquet")

    # =========================================================================
    # 1. LITHUANIA lt_jega — MOD-4 / BLOCK STRUCTURE & EXACT CHANGEPOINTS
    # =========================================================================
    print("=" * 80)
    print("1. LITHUANIA lt_jega — BALL-BY-BALL BONUS SHARE & MOD-4 STRUCTURE")
    print("=" * 80)
    lt = draws[draws["game_id"] == "lt_jega"].sort_values(["draw_date", "draw_id"]).copy()
    lt["nums"] = lt["main_numbers"].apply(parse_nums)
    lt["b"] = lt["bonus_numbers"].apply(lambda s: parse_nums(s)[0] if parse_nums(s) else -1)

    # Check exact residue mod 4 of BONUS ball and MAIN balls by year (2004..2020)!
    # Group A = {b : b % 4 in (1, 2)} (16 balls: 1,2, 5,6, 9,10, 13,14, 17,18, 21,22, 25,26, 29,30 -> exp 53.33%)
    # Group B = {b : b % 4 in (3, 0)} (14 balls: 3,4, 7,8, 11,12, 15,16, 19,20, 23,24, 27,28 -> exp 46.67%)
    grpA = {b for b in range(1, 31) if b % 4 in (1, 2)}
    grpB = {b for b in range(1, 31) if b % 4 in (3, 0)}
    print("  Year-by-year BONUS in Group B {3,4,7,8,11,12,15,16,19,20,23,24,27,28} (exp=14/30=46.7%) & MAIN in Group A (exp=16/30=53.3%):")
    for yr, g in lt.groupby("draw_year"):
        b_in_B = sum(v in grpB for v in g["b"])
        m_in_A = sum(sum(v in grpA for v in arr) for arr in g["nums"])
        tot_m = len(g) * 6
        # Also check exact mod 4 counts of BONUS ball: r=1, r=2, r=3, r=0
        r_b = [sum(v % 4 == r for v in g["b"]) for r in (1, 2, 3, 0)]
        # Also check high (>15) vs low (<=15) in Group B for bonus
        b_hiB = sum((v in grpB and v >= 15) for v in g["b"])
        b_hiA = sum((v in grpA and v >= 13) for v in g["b"])
        print(f"    {yr} (n={len(g):3d}): BON_in_B={100*b_in_B/len(g):5.1f}% (exp 46.7%) | MAIN_in_A={100*m_in_A/tot_m:5.1f}% (exp 53.3%) | BON mod4 (1,2,3,0)={r_b} | hiB={b_hiB:3d} hiA={b_hiA:3d}")

    # Check exact monthly changepoint in 2005-10..2006-06 and 2017-07..2019-06!
    print("\n  Exact MONTHLY scan of lt_jega (2005-10..2006-06) — BON_in_B% & MAIN_in_A%:")
    lt["ym"] = lt["draw_date"].str.slice(0, 7)
    for ym, g in lt[(lt["ym"] >= "2005-10") & (lt["ym"] <= "2006-06")].groupby("ym"):
        b_in_B = 100 * sum(v in grpB for v in g["b"]) / len(g)
        m_in_A = 100 * sum(sum(v in grpA for v in arr) for arr in g["nums"]) / (len(g) * 6)
        print(f"    {ym} (n={len(g):2d}): BON_in_B={b_in_B:5.1f}% | MAIN_in_A={m_in_A:5.1f}%")

    # WAIT A SECOND! Check if it's mod 4 or SPECIFIC ball ranges (e.g., 1..15 vs 16..30, or 1..30 matrix)!
    w0618 = lt[(lt["draw_year"] >= 2006) & (lt["draw_year"] <= 2018)]
    mc = np.zeros(30, dtype=int)
    bc = np.zeros(30, dtype=int)
    for _, r in w0618.iterrows():
        for v in r["nums"]:
            mc[v - 1] += 1
        bc[r["b"] - 1] += 1
    print("\n  lt_jega 2006-2018 (n=4099) 30-ball B/(M+B) grid arranged in rows of 4 (1..4, 5..8, ..., 29..30):")
    print("  (Theoretical B/(M+B) = 1/7 = 14.29%)")
    for start in range(1, 31, 4):
        cells = []
        for b in range(start, min(start + 4, 31)):
            sh = 100 * bc[b - 1] / (mc[b - 1] + bc[b - 1])
            cells.append(f"{b:2d}:{sh:5.1f}%(M={mc[b-1]:3d},B={bc[b-1]:3d})")
        print("    " + " | ".join(cells))

    # Also test rows of 5, 6, 3, 2!
    print("\n  lt_jega 2006-2018 mean B/(M+B)% by residue modulo k=2..10:")
    sh_arr = np.array([100 * bc[i] / (mc[i] + bc[i]) for i in range(30)])
    for mod in [2, 3, 4, 5, 6, 7, 8, 10]:
        vals = [round(float(np.mean([sh_arr[b - 1] for b in range(1, 31) if (b - 1) % mod == r])), 2) for r in range(mod)]
        print(f"    (ball-1) % {mod:2d}: {vals}")

    # =========================================================================
    # 2. LATVIA lv_keno — 10-BALL BLOCKS BY YEAR (2001..2026)
    # =========================================================================
    print("\n" + "=" * 80)
    print("2. LATVIA lv_keno — 10-BALL BLOCKS BY YEAR (2001..2026)")
    print("=" * 80)
    lv = draws[draws["game_id"] == "lv_keno"].sort_values(["draw_date", "draw_id"]).copy()
    lv["nums"] = lv["main_numbers"].apply(parse_nums)
    blocks = [("01-10", 1, 10), ("11-20", 11, 20), ("21-30", 21, 30), ("31-40", 31, 40), ("41-50", 41, 50), ("51-62", 51, 62)]
    print("  Year |   n  |  01-10 |  11-20 |  21-30 |  31-40 |  41-50 |  51-62 | (Obs/Exp ratios)")
    for yr, g in lv.groupby("draw_year"):
        c = np.zeros(62, dtype=int)
        for arr in g["nums"]:
            for v in arr:
                c[v - 1] += 1
        exp_per_ball = len(g) * 20 / 62
        ratios = [c[a - 1 : b].mean() / exp_per_ball for _, a, b in blocks]
        print(f"  {yr} | {len(g):4d} | " + " | ".join(f"{r:6.3f}" for r in ratios))

    # =========================================================================
    # 3. LONACI DIGITAL — 9x10 HEATMAP (TENS x UNITS) & EXACT MONTHLY TIMELINE
    # =========================================================================
    print("\n" + "=" * 80)
    print("3. LONACI DIGITAL (2023-2026) — 9x10 MATRIX (TENS x UNITS) OF ALL-10 Z-SCORES")
    print("=" * 80)
    ci = draws[draws["game_id"] == "ci_loto_bonheur_5_90"].sort_values(["draw_date", "draw_id"]).copy()
    ci["nums"] = ci["main_numbers"].apply(parse_nums)
    ci["meta"] = ci["extra_label"].apply(lambda s: json.loads(s) if isinstance(s, str) and s.strip() else {})
    ci["draw_name"] = ci["meta"].apply(lambda d: d.get("draw_name", ""))
    ci["mach"] = ci["meta"].apply(lambda d: d.get("machine_numbers", []))
    ci["is_digital"] = ci["draw_name"].str.contains("Digital", case=False, na=False)

    dig23 = ci[ci["is_digital"] & (ci["draw_year"] >= 2023)]
    c90 = np.zeros(90, dtype=int)
    for _, r in dig23.iterrows():
        for v in r["nums"] + r["mach"]:
            c90[v - 1] += 1
    exp10 = len(dig23) * 10 / 90
    sd10 = np.sqrt(len(dig23) * (10 / 90) * (80 / 90))
    print("  Row = Tens (0..8), Col = Units (1..9, 0 -> +10):")
    print("  Row  | " + " ".join(f"  u={u}  " for u in [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]))
    for row in range(9):
        cells = []
        for idx, u in enumerate([1, 2, 3, 4, 5, 6, 7, 8, 9, 0]):
            ball = row * 10 + (u if u != 0 else 10)
            z = (c90[ball - 1] - exp10) / sd10
            cells.append(f"{ball:2d}:{z:+4.1f}")
        print(f"  {row*10+1:2d}-{row*10+10:2d} | " + " ".join(cells))

    # Test pair-wise correlation between WIN/MACH bias of Digital 21h/23h/7h and Dec 2026 hashed draws!
    # Also check exact monthly z-score of repdigits {11,22..88} from 2022-04 to 2026-12!
    rep = {11, 22, 33, 44, 55, 66, 77, 88}
    dig = ci[ci["is_digital"]].copy()
    dig["ym"] = dig["draw_date"].str.slice(0, 7)
    print("\n  LONACI Digital monthly repdigits% (exp=8.89%) around 2023-01..2024-06 and 2026-06..2026-12:")
    for ym, g in dig.groupby("ym"):
        if ("2023-01" <= ym <= "2024-06") or (ym >= "2026-06"):
            tot = sum(len(r["nums"]) + len(r["mach"]) for _, r in g.iterrows())
            rc = sum(sum(v in rep for v in r["nums"] + r["mach"]) for _, r in g.iterrows())
            c_m = np.zeros(90, dtype=int)
            for _, r in g.iterrows():
                for v in r["nums"] + r["mach"]:
                    c_m[v - 1] += 1
            b19, b88 = int(c_m[18]), int(c_m[87])
            exp_b = tot / 90
            print(f"    {ym} (n={len(g):3d}): rep={100*rc/tot:5.2f}% | b19={b19:2d} b88={b88:2d} (exp {exp_b:.1f})")

    # =========================================================================
    # 4. FETCH LINKS FROM loterijos.net & australia.national-lottery.com
    # =========================================================================
    print("\n" + "=" * 80)
    print("4. PROBING OPEN VERIFICATION MIRRORS (loterijos.net & australia.national-lottery.com)")
    print("=" * 80)
    ctx = ssl.create_default_context()
    for name, url in [
        ("loterijos_net", "https://www.loterijos.net/"),
        ("aus_natlot_s66", "https://australia.national-lottery.com/super-66/results"),
        ("aus_natlot_s66_arch", "https://australia.national-lottery.com/super-66/results-archive-2002"),
        ("aus_natlot_s66_arch2", "https://australia.national-lottery.com/super-66/past-results"),
    ]:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"})
            with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
                html = resp.read().decode("utf-8", "ignore")
                links = sorted(set(re.findall(r'href=["\']([^"\']*(?:jega|super-66|archive|rezult|tiraz)[^"\']*)["\']', html, re.I)))
                print(f"  [OK {resp.status}] {name}: len={len(html)}, matching links={links[:25]}")
        except Exception as e:
            print(f"  [ERR] {name}: {e}")


if __name__ == "__main__":
    main()
