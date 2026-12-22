#!/usr/bin/env python3
"""Independent multi-source draw-by-draw verification for Wave-4 forensic anomalies:
1. Ukraine ua_keno: Full 9,386-draw CSV cross-check vs lotorezultaty.com.ua (+ official unl.ua API check) + drawn-order analysis
2. Germany de_spiel_77: Full 2000-2013 cross-check vs dielottozahlende.net (Wednesday vs Saturday)
3. Canada ca_ontario_daily_keno & ca_quebec_banco: Probe open secondary Canadian archives (ca.lottonumbers.com, lotterycanada.com, lotoquebec.com, olg.ca)

Strictly polite HTTP GETs with transparent scientific User-Agent; ZERO WAF/CAPTCHA bypasses.
"""
from __future__ import annotations

import csv
import io
import json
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
RAW_DIR.mkdir(parents=True, exist_ok=True)
HDR = {"User-Agent": "LotteryAtlasResearchBot/1.0 (open scientific audit)"}


def verify_ua_keno(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    print("=== [1] Verifying UA Keno vs lotorezultaty.com.ua full CSV + unl.ua API ===")
    csv_url = "https://lotorezultaty.com.ua/?unl_export=csv&unl_game=keno"
    r = requests.get(csv_url, headers=HDR, timeout=30)
    r.raise_for_status()
    out_csv = RAW_DIR / "ua_keno_lotorezultaty.csv"
    out_csv.write_bytes(r.content)
    print(f"  Saved {out_csv.name} ({len(r.content):,} bytes)")

    text = r.content.decode("utf-8-sig", errors="replace")
    lines = text.splitlines()
    print("  First 3 lines:", lines[:3])

    # Parse CSV (detect delimiter)
    delim = ";" if lines[0].count(";") >= lines[0].count(",") else ","
    reader = csv.reader(io.StringIO(text), delimiter=delim)
    header = next(reader, [])
    sec_by_date: dict[str, tuple[str, list[int]]] = {}
    sec_by_num: dict[int, tuple[str, list[int]]] = {}
    drawn_order_rows: list[tuple[str, list[int]]] = []

    for row in reader:
        if len(row) < 3:
            continue
        # Find draw number, date (DD.MM.YYYY or YYYY-MM-DD), and 20 integers
        joined = " ".join(row)
        m_dt = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", joined)
        if m_dt:
            d_iso = f"{m_dt.group(3)}-{m_dt.group(2)}-{m_dt.group(1)}"
        else:
            m_iso = re.search(r"(\d{4}-\d{2}-\d{2})", joined)
            if not m_iso:
                continue
            d_iso = m_iso.group(1)
        try:
            draw_no = int(re.sub(r"\D", "", row[0]))
        except Exception:
            draw_no = -1
        # Extract 20 ball numbers from remaining columns
        ball_tokens = []
        for cell in row[2:]:
            for tok in re.findall(r"\d+", cell):
                ball_tokens.append(int(tok))
        if len(ball_tokens) >= 20:
            balls_order = ball_tokens[:20]
            sec_by_date[d_iso] = (str(draw_no), balls_order)
            if draw_no > 0:
                sec_by_num[draw_no] = (d_iso, balls_order)
            drawn_order_rows.append((d_iso, balls_order))

    print(f"  Parsed {len(sec_by_date):,} secondary UA Keno draws (min={min(sec_by_date)}, max={max(sec_by_date)})")

    # Compare against DuckDB ua_keno
    db_df = con.execute("""
        SELECT draw_date, draw_number, main_numbers FROM draws
        WHERE game_id = 'ua_keno' ORDER BY draw_date
    """).df()
    matched_dates = 0
    exact_20_matches = 0
    mismatches = []
    for _, row in db_df.iterrows():
        d = row["draw_date"]
        db_balls = sorted(json.loads(row["main_numbers"]))
        if d in sec_by_date:
            matched_dates += 1
            sec_balls = sorted(sec_by_date[d][1])
            if db_balls == sec_balls:
                exact_20_matches += 1
            else:
                if len(mismatches) < 15:
                    mismatches.append({"date": d, "db": db_balls, "sec": sec_balls})

    # Analyze drawn order (Pos 1..20) in lotorezultaty if unordered!
    is_sorted_count = sum(1 for _, bl in drawn_order_rows if bl == sorted(bl))
    drawn_order_stats: dict[str, Any] = {
        "n_rows": len(drawn_order_rows),
        "n_sorted_rows": is_sorted_count,
    }
    if len(drawn_order_rows) > 1000 and is_sorted_count < len(drawn_order_rows) * 0.5:
        # True drawn order preserved!! Check early (Pos 1-5) vs late (Pos 16-20) correlation!
        early = np.zeros(80, dtype=np.int64)
        late = np.zeros(80, dtype=np.int64)
        first10 = np.zeros(80, dtype=np.int64)
        last10 = np.zeros(80, dtype=np.int64)
        pos1 = np.zeros(80, dtype=np.int64)
        for _, bl in drawn_order_rows:
            if bl == sorted(bl):
                continue
            pos1[bl[0] - 1] += 1
            for b in bl[:5]:
                early[b - 1] += 1
            for b in bl[15:20]:
                late[b - 1] += 1
            for b in bl[:10]:
                first10[b - 1] += 1
            for b in bl[10:20]:
                last10[b - 1] += 1
        r_el, p_el = stats.pearsonr(early, late)
        r_hl, p_hl = stats.pearsonr(first10, last10)
        ch_p1, pv_p1 = stats.chisquare(pos1)
        drawn_order_stats.update({
            "true_drawn_order_rows": len(drawn_order_rows) - is_sorted_count,
            "r_pos1_5_vs_pos16_20": round(float(r_el), 4),
            "p_pos1_5_vs_pos16_20": float(p_el),
            "r_first10_vs_last10": round(float(r_hl), 4),
            "p_first10_vs_last10": float(p_hl),
            "pos1_chi2": round(float(ch_p1), 2),
            "pos1_p": float(pv_p1),
        })

    # Also test official unl.ua public API endpoints cleanly
    unl_api_check = {}
    for ep in [
        "https://unl.ua/api/results",
        "https://unl.ua/api/result/keno",
        "https://unl.ua/api/games/keno",
        "https://unl.ua/api/drawstatistic-table?game=keno",
    ]:
        try:
            ru = requests.get(ep, headers=HDR, timeout=10)
            unl_api_check[ep] = {"status": ru.status_code, "len": len(ru.text), "sample": ru.text[:250]}
        except Exception as e:
            unl_api_check[ep] = {"error": str(e)}

    res = {
        "db_total": len(db_df),
        "secondary_total": len(sec_by_date),
        "matched_dates": matched_dates,
        "exact_20_matches": exact_20_matches,
        "mismatch_count": matched_dates - exact_20_matches,
        "mismatches_sample": mismatches,
        "drawn_order_analysis": drawn_order_stats,
        "unl_api_probe": unl_api_check,
    }
    print(f"  MATCHES: {exact_20_matches:,} / {matched_dates:,} (mismatches={matched_dates - exact_20_matches})")
    print(f"  Drawn-order stats: {drawn_order_stats}")
    return res


def verify_de_spiel77(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    print("\n=== [2] Verifying DE Spiel 77 (2000-2013) vs dielottozahlende.net ===")
    sec_draws: dict[str, dict[str, str]] = {}
    for yr in range(2000, 2014):
        url = f"https://www.dielottozahlende.net/lotto-6-aus-49/spiel77/year/{yr}"
        r = requests.get(url, headers=HDR, timeout=15)
        if r.status_code != 200:
            print(f"  {yr}: HTTP {r.status_code}")
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        txt = soup.get_text(" | ", strip=True)
        # Pattern: Spiel77 am (Mittwoch|Samstag) den DD.MM.YYYY | d | d | d | d | d | d | d
        matches = re.findall(
            r"Spiel77 am (Mittwoch|Samstag) den (\d{2})\.(\d{2})\.(\d{4})\s*\|\s*(\d)\s*\|\s*(\d)\s*\|\s*(\d)\s*\|\s*(\d)\s*\|\s*(\d)\s*\|\s*(\d)\s*\|\s*(\d)",
            txt,
        )
        n_valid = 0
        for dow, dd, mm, yyyy, *digs in matches:
            num_str = "".join(digs)
            if num_str == "0000000":
                continue  # dielottozahlende placeholder for missing date
            d_iso = f"{yyyy}-{mm}-{dd}"
            sec_draws[d_iso] = {"dow": dow, "number": num_str}
            n_valid += 1
        print(f"  {yr}: parsed {n_valid} non-placeholder draws from dielottozahlende.net")
        time.sleep(0.25)

    out_json = RAW_DIR / "de_spiel77_dielottozahlende_2000_2013.json"
    out_json.write_text(json.dumps(sec_draws, indent=2), encoding="utf-8")

    db_df = con.execute("""
        SELECT draw_date, ticket_number_str FROM draws
        WHERE game_id = 'de_spiel_77' AND draw_date >= '2000-01-01' AND draw_date <= '2013-12-31'
        ORDER BY draw_date
    """).df()
    db_df["dow"] = pd.to_datetime(db_df["draw_date"]).dt.day_name()

    stats_by_dow = {"Wednesday": {"overlap": 0, "exact": 0, "mismatches": []},
                    "Saturday": {"overlap": 0, "exact": 0, "mismatches": []}}
    for _, row in db_df.iterrows():
        d = row["draw_date"]
        dow = row["dow"]
        if d in sec_draws and dow in stats_by_dow:
            stats_by_dow[dow]["overlap"] += 1
            db_num = str(row["ticket_number_str"]).zfill(7)[-7:]
            sec_num = sec_draws[d]["number"]
            if db_num == sec_num:
                stats_by_dow[dow]["exact"] += 1
            else:
                if len(stats_by_dow[dow]["mismatches"]) < 10:
                    stats_by_dow[dow]["mismatches"].append({"date": d, "db": db_num, "sec": sec_num})

    print("  DE Spiel 77 Cross-Check (2000-2013):")
    for dow, st in stats_by_dow.items():
        print(f"    {dow:9s}: {st['exact']} / {st['overlap']} exact (mismatches={len(st['mismatches'])})")
    return {"secondary_total_2000_2013": len(sec_draws), "by_dow": stats_by_dow}


def probe_canada_archives() -> dict[str, Any]:
    print("\n=== [3] Probing open Canadian secondary archives for Daily Keno & Banco ===")
    probes = [
        ("ca_ln_on_keno_2021", "https://ca.lottonumbers.com/ontario/daily-keno/numbers/2021"),
        ("ca_ln_on_keno_mid_2021", "https://ca.lottonumbers.com/ontario/daily-keno-midday/numbers/2021"),
        ("ca_ln_on_keno_eve_2021", "https://ca.lottonumbers.com/ontario/daily-keno-evening/numbers/2021"),
        ("ca_ln_qc_banco_2010", "https://ca.lottonumbers.com/quebec/banco/numbers/2010"),
        ("ca_ln_qc_banco_2005", "https://ca.lottonumbers.com/quebec/banco/numbers/2005"),
        ("lc_on_keno_2021_res", "https://www.lotterycanada.com/ontario-daily-keno-results/2021"),
        ("lc_qc_banco_2010_res", "https://www.lotterycanada.com/quebec-banco-results/2010"),
        ("loto_qc_banco", "https://loteries.lotoquebec.com/en/lotteries/banco?annee=2010"),
        ("loto_qc_banco_csv", "https://loteries.lotoquebec.com/en/lotteries/banco?annee=2010&widget=resultats-anterieurs&noProduit=205"),
        ("le_on_keno", "https://www.lotteryextreme.com/canada/ontario_daily_keno-results"),
        ("le_qc_banco", "https://www.lotteryextreme.com/canada/quebec_banco-results"),
    ]
    out = {}
    for name, url in probes:
        try:
            r = requests.get(url, headers=HDR, timeout=12, allow_redirects=True)
            out[name] = {"status": r.status_code, "len": len(r.text), "final": r.url}
            print(f"  {name:24s}: HTTP {r.status_code}, len={len(r.text):7d}, final={r.url[:80]}")
        except Exception as e:
            out[name] = {"error": str(e)}
            print(f"  {name:24s}: ERR {e}")
    return out


def main() -> None:
    con = duckdb.connect(str(REPO / "data/db/lottery_atlas.duckdb"), read_only=True)
    res = {
        "ua_keno": verify_ua_keno(con),
        "de_spiel_77": verify_de_spiel77(con),
        "canada_probes": probe_canada_archives(),
    }
    (RAW_DIR / "wave4_secondary_verification_batch1.json").write_text(
        json.dumps(res, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
