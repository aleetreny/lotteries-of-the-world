#!/usr/bin/env python3
"""Batch 2 forensic verification & mechanistic dissection:
1. Canada ca_ontario_daily_keno: Full 2015-2025 verification (~7,500 draws!) vs ca.lottonumbers.com
2. Canada ca_quebec_banco: Multi-year verification directly vs OFFICIAL loteries.lotoquebec.com (+ ca.lottonumbers.com)
3. Ukraine ua_keno: Full mechanistic dissection by extraction position (1..20), Lototron machine (А/Б), ball set (1..4), and 1-row mismatch inspection
4. Germany de_spiel_77: Exact Wednesday Pos 2..7 changepoint vs ZDF Mainz relocation + tube-by-tube stats
"""
from __future__ import annotations

import csv
import io
import json
import math
import re
import time
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup
from scipy import stats

REPO = Path("/Users/alejandrotreny/Proyectos/lottery")
RAW_DIR = REPO / "data/raw/agent_w4_complete_hardware_participation_prices"
HDR = {"User-Agent": "LotteryAtlasResearchBot/1.0 (open scientific audit)"}


def parse_ca_ln_daily_keno_year(yr: int) -> list[dict[str, Any]]:
    url = f"https://ca.lottonumbers.com/ontario/daily-keno/numbers/{yr}"
    r = requests.get(url, headers=HDR, timeout=25)
    if r.status_code != 200:
        return []
    soup = BeautifulSoup(r.text, "html.parser")
    rows = []
    for tr in soup.find_all("tr"):
        dt_td = tr.select_one("td.date-row")
        if not dt_td:
            continue
        dt_txt = dt_td.get_text(" ", strip=True)
        m_dt = re.search(
            r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),?\s+(\d{4})",
            dt_txt,
        )
        if not m_dt:
            continue
        dt_str = pd.to_datetime(f"{m_dt.group(1)} {m_dt.group(2)} {m_dt.group(3)}").strftime("%Y-%m-%d")
        for sess, title in [("midday", "Midday Numbers"), ("evening", "Evening Numbers")]:
            td = tr.find("td", attrs={"data-title": title})
            if not td:
                continue
            balls = [int(li.get_text(strip=True)) for li in td.select("li.ball") if li.get_text(strip=True).isdigit()]
            if len(balls) == 20:
                rows.append({"draw_date": dt_str, "session": sess, "balls": sorted(balls)})
    return rows


def verify_ontario_daily_keno(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    print("=== [1] Cross-verifying CA Ontario Daily Keno (2015-2025) vs ca.lottonumbers.com ===")
    all_sec = []
    for yr in range(2015, 2026):
        yr_rows = parse_ca_ln_daily_keno_year(yr)
        print(f"  {yr}: parsed {len(yr_rows)} draws from ca.lottonumbers.com")
        all_sec.extend(yr_rows)
        time.sleep(0.25)

    out_path = RAW_DIR / "ca_ontario_daily_keno_lottonumbers_2015_2025.json"
    out_path.write_text(json.dumps(all_sec), encoding="utf-8")

    db_df = con.execute("""
        SELECT draw_date, main_numbers, extra_label
        FROM draws WHERE game_id = 'ca_ontario_daily_keno' AND draw_year BETWEEN 2015 AND 2025
    """).df()
    db_map: dict[tuple[str, str], list[int]] = {}
    db_by_date: dict[str, list[list[int]]] = {}
    for _, row in db_df.iterrows():
        sess = json.loads(row["extra_label"])["session"]
        bl = sorted(json.loads(row["main_numbers"]))
        db_map[(row["draw_date"], sess)] = bl
        db_by_date.setdefault(row["draw_date"], []).append(bl)

    exact_match = 0
    same_date_other_session = 0
    true_mismatch = 0
    missing_in_db = 0
    by_year_cmp: dict[int, dict[str, int]] = {}
    sample_mismatches = []

    for rec in all_sec:
        yr = int(rec["draw_date"][:4])
        st = by_year_cmp.setdefault(yr, {"total_sec": 0, "exact": 0, "swapped_sess": 0, "mismatch": 0, "missing_db": 0})
        st["total_sec"] += 1
        key = (rec["draw_date"], rec["session"])
        if key in db_map:
            if db_map[key] == rec["balls"]:
                exact_match += 1
                st["exact"] += 1
            elif rec["balls"] in db_by_date.get(rec["draw_date"], []):
                same_date_other_session += 1
                st["swapped_sess"] += 1
            else:
                true_mismatch += 1
                st["mismatch"] += 1
                if len(sample_mismatches) < 15:
                    sample_mismatches.append({"date": rec["draw_date"], "sess": rec["session"], "db": db_map[key], "sec": rec["balls"]})
        elif rec["draw_date"] in db_by_date:
            if rec["balls"] in db_by_date[rec["draw_date"]]:
                exact_match += 1
                st["exact"] += 1
            else:
                true_mismatch += 1
                st["mismatch"] += 1
        else:
            missing_in_db += 1
            st["missing_db"] += 1

    # Compute exact uniformity test DIRECTLY on ca.lottonumbers.com independent archive!!
    sec_df = pd.DataFrame(all_sec)
    sec_chi2_by_yr = {}
    for yr, g in sec_df.groupby(sec_df["draw_date"].str.slice(0, 4)):
        c = np.zeros(70, dtype=np.int64)
        for bl in g["balls"]:
            for b in bl:
                c[b - 1] += 1
        exp = len(g) * 20 / 70.0
        chi2 = float(np.sum((c - exp) ** 2 / exp)) * 69.0 / 50.0
        p = float(stats.chi2.sf(chi2, 69))
        sec_chi2_by_yr[int(yr)] = {"n": len(g), "chi2": round(chi2, 2), "p": p, "c33": int(c[32]), "exp": round(exp, 1)}

    # Pooled 2020-2024 directly on ca.lottonumbers.com!
    g20_24 = sec_df[(sec_df["draw_date"] >= "2020-04-01") & (sec_df["draw_date"] <= "2024-12-31")]
    c20_24 = np.zeros(70, dtype=np.int64)
    for bl in g20_24["balls"]:
        for b in bl:
            c20_24[b - 1] += 1
    exp_a = len(g20_24) * 20 / 70.0
    chi2_a = float(np.sum((c20_24 - exp_a) ** 2 / exp_a)) * 69.0 / 50.0
    p_a = float(stats.chi2.sf(chi2_a, 69))

    print(f"  TOTAL sec={len(all_sec)}: exact={exact_match}, swapped_sess={same_date_other_session}, MISMATCH={true_mismatch}, missing_db={missing_in_db}")
    for y, s in sorted(by_year_cmp.items()):
        sc = sec_chi2_by_yr.get(y, {})
        print(f"    {y}: exact={s['exact']:3d}, swap={s['swapped_sess']:3d}, MISMATCH={s['mismatch']:3d}, miss={s['missing_db']:2d} | LN-own chi2={sc.get('chi2')} p={sc.get('p',1):.3e} c33={sc.get('c33')}/{sc.get('exp')}")
    print(f"  ca.lottonumbers.com OWN 2020Q2..2024Q4: n={len(g20_24)}, chi2={chi2_a:.2f}, p={p_a:.3e}, c33={c20_24[32]}/{exp_a:.1f}")
    return {
        "total_sec": len(all_sec),
        "exact_match": exact_match,
        "swapped_session": same_date_other_session,
        "true_mismatch": true_mismatch,
        "missing_in_db": missing_in_db,
        "by_year": by_year_cmp,
        "sec_own_chi2_by_year": sec_chi2_by_yr,
        "sec_own_2020Q2_2024Q4": {"n": len(g20_24), "chi2": round(chi2_a, 2), "p": p_a, "c33": int(c20_24[32]), "exp": round(exp_a, 1)},
        "sample_mismatches": sample_mismatches,
    }


def verify_quebec_banco_official(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    print("\n=== [2] Cross-verifying CA Quebec Banco vs OFFICIAL loteries.lotoquebec.com & ca.lottonumbers.com ===")
    # Probe Banco noProduit cleanly (official Loto-Québec product IDs 201..220)
    banco_pid = None
    for pid in [204, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 201, 202, 203]:
        url = f"https://loteries.lotoquebec.com/en/lotteries/banco?annee=2010&widget=resultats-anterieurs&noProduit={pid}"
        r = requests.get(url, headers=HDR, timeout=12)
        if r.status_code == 200 and len(r.text) > 10000:
            soup = BeautifulSoup(r.text, "html.parser")
            trs = soup.find_all("tr")
            if len(trs) > 50:
                sample_td = trs[2].get_text(" ", strip=True)
                nums = re.findall(r"\b\d{1,2}\b", sample_td)
                if len(nums) >= 20:
                    banco_pid = pid
                    print(f"  Found OFFICIAL Loto-Québec Banco noProduit={pid}! Sample: {sample_td[:120]}")
                    break

    sec_by_date: dict[str, list[int]] = {}
    per_yr_parsed: dict[int, Any] = {}
    source_used = ""
    if banco_pid is not None:
        source_used = f"official_lotoquebec_noProduit_{banco_pid}"
        for yr in [1994, 1995, 2000, 2005, 2008, 2010, 2012, 2013, 2015, 2018]:
            url = f"https://loteries.lotoquebec.com/en/lotteries/banco?annee={yr}&widget=resultats-anterieurs&noProduit={banco_pid}"
            r = requests.get(url, headers=HDR, timeout=20)
            if r.status_code != 200:
                per_yr_parsed[yr] = f"HTTP {r.status_code}"
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            cnt = 0
            for tr in soup.find_all("tr"):
                tds = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
                if len(tds) < 2:
                    continue
                m_dt = re.search(r"(\d{4}-\d{2}-\d{2})", tds[0])
                if not m_dt:
                    continue
                nums = [int(x) for x in re.findall(r"\b\d{1,2}\b", tds[1])]
                if len(nums) >= 20:
                    sec_by_date[m_dt.group(1)] = sorted(nums[:20])
                    cnt += 1
            per_yr_parsed[yr] = cnt
            print(f"  Official Loto-Québec Banco {yr}: parsed {cnt} draws")
            time.sleep(0.25)
    else:
        source_used = "ca_lottonumbers_quebec_banco"
        for yr in [2010, 2011, 2012, 2013, 2014, 2015, 2018]:
            url = f"https://ca.lottonumbers.com/quebec/banco/numbers/{yr}"
            r = requests.get(url, headers=HDR, timeout=20)
            if r.status_code != 200:
                per_yr_parsed[yr] = f"HTTP {r.status_code}"
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            cnt = 0
            for tr in soup.find_all("tr"):
                dt_td = tr.select_one("td.date-row")
                if not dt_td:
                    continue
                m_dt = re.search(r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),?\s+(\d{4})", dt_td.get_text(" ", strip=True))
                if not m_dt:
                    continue
                dt_str = pd.to_datetime(f"{m_dt.group(1)} {m_dt.group(2)} {m_dt.group(3)}").strftime("%Y-%m-%d")
                balls = [int(li.get_text(strip=True)) for li in tr.select("li.ball") if li.get_text(strip=True).isdigit()]
                if len(balls) >= 20:
                    sec_by_date[dt_str] = sorted(balls[:20])
                    cnt += 1
            per_yr_parsed[yr] = cnt
            print(f"  ca.lottonumbers.com Banco {yr}: parsed {cnt} draws")
            time.sleep(0.25)

    out_path = RAW_DIR / "ca_quebec_banco_verified_years.json"
    out_path.write_text(json.dumps({"source": source_used, "draws": sec_by_date}), encoding="utf-8")

    db_df = con.execute("SELECT draw_date, main_numbers FROM draws WHERE game_id = 'ca_quebec_banco'").df()
    db_map = {r["draw_date"]: sorted(json.loads(r["main_numbers"])) for _, r in db_df.iterrows()}

    overlap = 0
    exact = 0
    mismatches = []
    by_yr: dict[int, dict[str, int]] = {}
    for d, bl in sorted(sec_by_date.items()):
        yr = int(d[:4])
        st = by_yr.setdefault(yr, {"overlap": 0, "exact": 0, "mismatch": 0})
        if d in db_map:
            overlap += 1
            st["overlap"] += 1
            if db_map[d] == bl:
                exact += 1
                st["exact"] += 1
            else:
                st["mismatch"] += 1
                if len(mismatches) < 12:
                    mismatches.append({"date": d, "db": db_map[d], "sec": bl})

    print(f"  Banco matches ({source_used}): {exact} / {overlap} (mismatches={overlap - exact})")
    print("  By year:", by_yr)
    return {"source": source_used, "per_yr_parsed": per_yr_parsed, "overlap": overlap, "exact": exact, "by_year": by_yr, "mismatches": mismatches}


def dissect_ua_keno_machine_order(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    print("\n=== [3] Mechanistic Dissection of UA Keno (Machine А/Б, Ball Set 1..4, Extraction Order 1..20) ===")
    csv_path = RAW_DIR / "ua_keno_lotorezultaty.csv"
    text = csv_path.read_text(encoding="utf-8-sig", errors="replace")
    reader = csv.reader(io.StringIO(text), delimiter=";")
    header = next(reader)
    rows = []
    for row in reader:
        if len(row) < 6:
            continue
        draw_no = int(row[0])
        d_iso = row[1][:10]
        balls = [int(x) for x in row[2].split()]
        machine = row[4].strip()
        ball_set = row[5].strip()
        if len(balls) == 20:
            rows.append({
                "draw_no": draw_no, "draw_date": d_iso, "year": int(d_iso[:4]),
                "balls": balls, "machine": machine, "ball_set": ball_set,
            })
    df = pd.DataFrame(rows).sort_values("draw_date").reset_index(drop=True)
    print(f"  Loaded {len(df)} UA Keno rows; machines={df['machine'].value_counts().to_dict()}, sets={df['ball_set'].value_counts().to_dict()}")

    db_df = con.execute("SELECT draw_date, draw_number, main_numbers FROM draws WHERE game_id='ua_keno'").df()
    db_map = {r["draw_date"]: sorted(json.loads(r["main_numbers"])) for _, r in db_df.iterrows()}
    single_mismatch = []
    for _, r in df.iterrows():
        if r["draw_date"] in db_map and sorted(r["balls"]) != db_map[r["draw_date"]]:
            single_mismatch.append({"date": r["draw_date"], "draw_no": int(r["draw_no"]), "db": db_map[r["draw_date"]], "sec": sorted(r["balls"])})
    print("  1-row mismatch vs DuckDB:", single_mismatch)

    pos_stats = {}
    mat = np.array(df["balls"].tolist(), dtype=np.int64)
    for pos in range(20):
        c = np.bincount(mat[:, pos], minlength=81)[1:]
        ch, p = stats.chisquare(c)
        r_lin, _ = stats.pearsonr(np.arange(1, 81), c)
        pos_stats[f"pos_{pos+1:02d}"] = {
            "chi2": round(float(ch), 2), "p": float(p),
            "r_linear_1_80": round(float(r_lin), 4),
            "mean_ball": round(float(mat[:, pos].mean()), 2),
        }
    print("  Position-by-position chi2 & mean ball (theo mean=40.50):")
    for k, v in pos_stats.items():
        print(f"    {k}: chi2={v['chi2']:6.2f}, p={v['p']:.2e}, r_lin={v['r_linear_1_80']:+.3f}, mean={v['mean_ball']:.2f}")

    mach_stats = {}
    for m_val, g in df.groupby("machine"):
        if len(g) < 50:
            continue
        c = np.zeros(80, dtype=np.int64)
        for bl in g["balls"]:
            for b in bl:
                c[b - 1] += 1
        exp = len(g) * 20 / 80.0
        chi2 = float(np.sum((c - exp) ** 2 / exp)) * 79.0 / 60.0
        p = float(stats.chi2.sf(chi2, 79))
        p1 = np.bincount([bl[0] for bl in g["balls"]], minlength=81)[1:]
        ch1, pv1 = stats.chisquare(p1)
        mach_stats[str(m_val or "UNRECORDED")] = {
            "n": len(g), "min_d": g["draw_date"].min(), "max_d": g["draw_date"].max(),
            "all20_chi2": round(chi2, 2), "all20_p": p,
            "pos1_chi2": round(float(ch1), 2), "pos1_p": float(pv1),
        }
    print("  By Lototron machine:")
    for k, v in mach_stats.items():
        print(f"    Machine {k:10s}: n={v['n']:4d} ({v['min_d']}..{v['max_d']}), all20 chi2={v['all20_chi2']:6.2f} (p={v['all20_p']:.2e}), pos1 chi2={v['pos1_chi2']:6.2f} (p={v['pos1_p']:.2e})")

    pos1_by_yr = {}
    for yr, g in df.groupby("year"):
        p1 = np.bincount([bl[0] for bl in g["balls"]], minlength=81)[1:]
        ch1, pv1 = stats.chisquare(p1)
        pos1_by_yr[int(yr)] = {"n": len(g), "pos1_chi2": round(float(ch1), 2), "pos1_p": float(pv1), "mean_pos1": round(float(np.mean([bl[0] for bl in g["balls"]])), 2)}
    print("  Pos 1 significant years (p < 0.05):")
    for yr, v in pos1_by_yr.items():
        if v["pos1_p"] < 0.05:
            print(f"    {yr}: n={v['n']:3d}, pos1_chi2={v['pos1_chi2']:6.2f}, p={v['pos1_p']:.2e}, mean_pos1={v['mean_pos1']:.2f}")

    set_stats = {}
    for bs, g in df.groupby("ball_set"):
        if len(g) < 50:
            continue
        c = np.zeros(80, dtype=np.int64)
        for bl in g["balls"]:
            for b in bl:
                c[b - 1] += 1
        exp = len(g) * 20 / 80.0
        chi2 = float(np.sum((c - exp) ** 2 / exp)) * 79.0 / 60.0
        p = float(stats.chi2.sf(chi2, 79))
        p1 = np.bincount([bl[0] for bl in g["balls"]], minlength=81)[1:]
        ch1, pv1 = stats.chisquare(p1)
        set_stats[str(bs or "UNRECORDED")] = {
            "n": len(g), "all20_chi2": round(chi2, 2), "all20_p": p,
            "pos1_chi2": round(float(ch1), 2), "pos1_p": float(pv1),
        }
    print("  By Ball Set:", set_stats)

    p1_all = np.bincount(mat[:, 0], minlength=81)[1:]
    p1_blocks = []
    for s in range(1, 81, 10):
        obs = int(p1_all[s - 1 : s + 9].sum())
        exp = len(df) * 10 / 80.0
        z = (obs - exp) / math.sqrt(len(df) * 0.125 * 0.875)
        p1_blocks.append({"block": f"{s:02d}-{s+9:02d}", "obs": obs, "exp": round(exp, 1), "z": round(z, 2)})
    print("  Pos 1 10-ball blocks:", p1_blocks)

    # Check if Machine A vs Machine B correlate on all-20 and Pos 1!
    cA = np.zeros(80); cB = np.zeros(80)
    for bl in df[df["machine"] == "А"]["balls"]:
        for b in bl: cA[b - 1] += 1
    for bl in df[df["machine"] == "Б"]["balls"]:
        for b in bl: cB[b - 1] += 1
    rAB, pAB = stats.pearsonr(cA, cB)
    print(f"  Machine А vs Б all-20 corr: r={rAB:+.4f}, p={pAB:.3e}")

    return {
        "n_rows": len(df),
        "single_mismatch": single_mismatch,
        "pos_stats": pos_stats,
        "mach_stats": mach_stats,
        "set_stats": set_stats,
        "pos1_blocks": p1_blocks,
        "pos1_by_year": pos1_by_yr,
        "r_mach_A_vs_B": {"r": round(float(rAB), 4), "p": float(pAB)},
    }


def dissect_de_spiel77_exact_changepoint(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    print("\n=== [4] DE Spiel 77 Exact Wednesday Pos 2..7 Changepoint Scan ===")
    s77 = con.execute("SELECT draw_date, ticket_number_str FROM draws WHERE game_id='de_spiel_77' ORDER BY draw_date").df()
    s77["dow"] = pd.to_datetime(s77["draw_date"]).dt.day_name()
    wed = s77[s77["dow"] == "Wednesday"].reset_index(drop=True)
    wed["p27_d29"] = wed["ticket_number_str"].astype(str).str.zfill(7).map(lambda s: sum(c in "29" for c in s[1:]))
    arr = wed["p27_d29"].values.astype(float)
    best = (0.0, 0, "")
    for idx in range(50, len(arr) - 50):
        t_stat, _ = stats.ttest_ind(arr[idx:], arr[:idx], equal_var=False)
        if t_stat > best[0]:
            best = (float(t_stat), idx, wed.loc[idx, "draw_date"])
    print(f"  Optimal Wednesday Pos 2..7 offset changepoint: {best[2]} (idx={best[1]}, max_t={best[0]:.3f})")

    out = {"optimal_offset_changepoint": {"date": best[2], "max_t": round(best[0], 3)}}
    for name, d_end in [("2000-12..2010-12", "2010-12-31"), ("2000-12..2012-12", "2012-12-31"), ("2000-12..2013-06 (ZDF Mainz)", "2013-06-30")]:
        sub = wed[wed["draw_date"] <= d_end]
        after = wed[wed["draw_date"] > d_end]
        m_pre = np.array([[int(c) for c in str(s).zfill(7)[-7:]] for s in sub["ticket_number_str"]])
        m_aft = np.array([[int(c) for c in str(s).zfill(7)[-7:]] for s in after["ticket_number_str"]])
        c1 = np.bincount(m_pre[:, 0], minlength=10)
        c27 = np.bincount(m_pre[:, 1:].ravel(), minlength=10)
        ch1, p1 = stats.chisquare(c1)
        ch27, p27 = stats.chisquare(c27)
        c27_aft = np.bincount(m_aft[:, 1:].ravel(), minlength=10)
        ch_aft, p_aft = stats.chisquare(c27_aft)
        t_signs = []
        for pos in range(1, 7):
            cp = np.bincount(m_pre[:, pos], minlength=10)
            exp = len(sub) / 10.0
            t_signs.append({"pos": pos + 1, "d2": int(cp[2]), "d9": int(cp[9]), "exp": round(exp, 1)})
        out[name] = {
            "n_wed_pre": len(sub), "pos1_chi2": round(float(ch1), 2), "pos1_p": float(p1),
            "pos2_7_chi2": round(float(ch27), 2), "pos2_7_p": float(p27),
            "pos2_7_counts": c27.tolist(), "pos2_7_exp": round(len(sub) * 0.6, 1),
            "n_wed_after": len(after), "after_pos2_7_chi2": round(float(ch_aft), 2), "after_pos2_7_p": float(p_aft),
            "tube_d2_d9": t_signs,
        }
        print(f"  {name}: n={len(sub)}, Pos1 p={p1:.4f}, Pos2-7 chi2={ch27:.2f} (p={p27:.3e}), d2={c27[2]}, d9={c27[9]} (exp={len(sub)*0.6:.1f}) | After: n={len(after)}, p={p_aft:.4f}")
    return out


def main() -> None:
    con = duckdb.connect(str(REPO / "data/db/lottery_atlas.duckdb"), read_only=True)
    res = {
        "ca_ontario_daily_keno_verify": verify_ontario_daily_keno(con),
        "ca_quebec_banco_verify": verify_quebec_banco_official(con),
        "ua_keno_dissection": dissect_ua_keno_machine_order(con),
        "de_spiel77_changepoint": dissect_de_spiel77_exact_changepoint(con),
    }
    (RAW_DIR / "wave4_secondary_verification_batch2.json").write_text(
        json.dumps(res, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
