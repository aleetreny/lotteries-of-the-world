#!/usr/bin/env python3
"""Fetch independent second-source verification artifacts for lt_jega & au_super_66
and run exact changepoint / mechanistic checks on lt_jega & ci_loto_bonheur_5_90."""
from __future__ import annotations

import json
import re
import ssl
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2

REPO = Path("/Users/alejandrotreny/Proyectos/lottery")
RAW = REPO / "data/raw/agent_w3_hardware_rng_and_forensics"
RAW.mkdir(parents=True, exist_ok=True)
CTX = ssl.create_default_context()
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def fetch(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read().decode("utf-8", "ignore")


def main() -> None:
    draws = pd.read_parquet(REPO / "data/curated/draws.parquet")

    # -------------------------------------------------------------------------
    # 1. Inspect loterijos.net/jega-loto/rezultatai URL pattern for 2006-2009!
    # -------------------------------------------------------------------------
    print("=== 1. PROBING loterijos.net/jega-loto/rezultatai ===")
    html_jega = fetch("https://www.loterijos.net/jega-loto/rezultatai")
    (RAW / "loterijos_net_jega_index.html").write_text(html_jega, encoding="utf-8")
    links = sorted(set(re.findall(r'href=["\']([^"\']*jega[^"\']*)["\']', html_jega, re.I)))
    print(f"Saved index ({len(html_jega)}b). Sample jega links ({len(links)}):", links[:20])
    # Look for pagination or draw number URLs
    draw_links = sorted(set(re.findall(r'href=["\']([^"\']*(?:tiraz|rezultatai/|\?p=|page)[^"\']*)["\']', html_jega, re.I)))
    print("Pagination/draw links:", draw_links[:20])

    # Try fetching specific draw URLs if pattern matches e.g. /jega-loto/rezultatai/1798 or similar
    lt = draws[draws["game_id"] == "lt_jega"].copy()
    lt_by_num = {str(r["draw_number"]): (r["draw_date"], json.loads(r["main_numbers"]), json.loads(r["bonus_numbers"])) for _, r in lt.iterrows()}

    # Probe URL patterns for draw 1798
    cand_urls = [
        "https://www.loterijos.net/jega-loto/rezultatai/1798",
        "https://www.loterijos.net/jega-loto/tirazas/1798",
        "https://www.loterijos.net/jega-loto/1798",
        "https://www.loterijos.net/jega-loto/rezultatai?tirazas=1798",
    ]
    working_pattern = None
    for cu in cand_urls:
        try:
            body = fetch(cu)
            if "1798" in body and ("2006" in body or "29" in body):
                print(f"  WORKING PATTERN: {cu} ({len(body)}b)")
                working_pattern = cu.replace("1798", "{num}")
                break
        except Exception as e:
            print(f"  Miss {cu}: {e}")

    # Also search html_jega for any exact link containing an 8xxx draw number
    m_draws = re.findall(r'href=["\']([^"\']*/(?:jega-loto/)?[^"\']*\d{4}[^"\']*)["\']', html_jega, re.I)
    print("Detected numeric draw links in index:", m_draws[:15])

    if working_pattern is None and m_draws:
        # Derive pattern from first detected numeric draw link
        sample_link = m_draws[0]
        if sample_link.startswith("/"):
            sample_link = "https://www.loterijos.net" + sample_link
        m_num = re.search(r"(\d{4,5})", sample_link)
        if m_num:
            working_pattern = sample_link.replace(m_num.group(1), "{num}")
            print("Derived working pattern:", working_pattern)

    if working_pattern:
        # Verify 25 stratified draws spanning 2005..2019 (heavy focus on 2006-2009!)
        test_nums = [
            "1771", "1798", "1850", "1900", "1939", "2000", "2050", "2100",
            "2169", "2240", "2300", "2415", "2480", "2539", "2600", "2680",
            "2750", "2814", "2900", "3000", "3049", "3100", "3500", "4500", "5554",
        ]
        verified_rows = []
        for num in test_nums:
            url = working_pattern.format(num=num)
            try:
                body = fetch(url)
                # Extract date YYYY-MM-DD and balls
                dt_m = re.search(r"(20\d{2}-\d{2}-\d{2})", body)
                # Extract title or ball spans/lis
                # Let's save first fetched page to inspect exact HTML tags
                if len(verified_rows) == 0:
                    (RAW / f"loterijos_net_jega_draw_{num}.html").write_text(body, encoding="utf-8")
                verified_rows.append({"draw_number": num, "url": url, "date_match": dt_m.group(1) if dt_m else "", "html_len": len(body), "snippet": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))[:600]})
                time.sleep(0.25)
            except Exception as e:
                print(f"  Draw {num} err: {e}")
        print(f"Fetched {len(verified_rows)} loterijos.net draw pages! First snippet:")
        if verified_rows:
            print(" ", verified_rows[0]["snippet"][:400])
        (RAW / "loterijos_net_jega_2005_2018_crosscheck.json").write_text(json.dumps(verified_rows, indent=2, ensure_ascii=False), encoding="utf-8")

    # -------------------------------------------------------------------------
    # 2. Cross-check australia.national-lottery.com Super 66 (2010 archive control)
    # -------------------------------------------------------------------------
    print("\n=== 2. CROSS-CHECKING australia.national-lottery.com SUPER 66 (2010) ===")
    try:
        s66_2010 = fetch("https://australia.national-lottery.com/super-66/results-archive-2010")
        (RAW / "aus_natlot_super66_2010.html").write_text(s66_2010, encoding="utf-8")
        print(f"Saved aus_natlot_super66_2010.html ({len(s66_2010)}b)")
        # Parse dates and 6 digits
        au = draws[draws["game_id"] == "au_super_66"].copy()
        au["str6"] = au["main_numbers_drawn_order"].apply(lambda s: "".join(str(x) for x in json.loads(s)))
        au_map = dict(zip(au["draw_date"], au["str6"]))
        # Find rows in HTML
        rows_m = re.findall(r'href="/super-66/results/(\d{2})-(\d{2})-(\d{4})"[^>]*>.*?</tr>', s66_2010, re.S)
        # Simpler: extract each <tr> containing /super-66/results/
        trs = re.findall(r"<tr[^>]*>.*?/super-66/results/(\d{2})-(\d{2})-(\d{4}).*?</tr>", s66_2010, re.S)
        print(f"Found {len(trs)} rows in 2010 HTML archive")
        matches, total = 0, 0
        for tr_full in re.findall(r"<tr[^>]*>.*?</tr>", s66_2010, re.S):
            dm = re.search(r"/super-66/results/(\d{2})-(\d{2})-(\d{4})", tr_full)
            if not dm:
                continue
            iso_d = f"{dm.group(3)}-{dm.group(2)}-{dm.group(1)}"
            balls = re.findall(r'<li[^>]*class="[^"]*ball[^"]*"[^>]*>\s*(\d)\s*</li>', tr_full)
            if len(balls) == 6 and iso_d in au_map:
                total += 1
                s6 = "".join(balls)
                if s6 == au_map[iso_d]:
                    matches += 1
                else:
                    print(f"  MISMATCH {iso_d}: natlot={s6} vs lw={au_map[iso_d]}")
        print(f"Super 66 2010 cross-check (australia.national-lottery.com vs Lotterywest): {matches}/{total} exact 6-digit matches!")
    except Exception as e:
        print("Error fetching aus_natlot_super66_2010:", e)

    # -------------------------------------------------------------------------
    # 3. Exact day-level changepoint in lt_jega (Feb-Mar 2006) & end date (2018-2019)
    # -------------------------------------------------------------------------
    print("\n=== 3. EXACT DAILY CHANGEPOINT IN lt_jega (2006 & 2018-2019) ===")
    lt = draws[draws["game_id"] == "lt_jega"].sort_values(["draw_date", "draw_id"]).reset_index(drop=True)
    lt["nums"] = lt["main_numbers"].apply(json.loads)
    lt["b"] = lt["bonus_numbers"].apply(lambda s: json.loads(s)[0])
    # Score each draw: +1 if bonus in {3,4,7,8,11,12,15,16,19,20,23,24,27,28} else -1
    # More sharply, use exact column score: (b-1)%4 in {0,1} vs {2,3}
    grpB = {b for b in range(1, 31) if b % 4 in (3, 0)}
    lt["bon_B"] = lt["b"].apply(lambda x: 1 if x in grpB else 0)
    lt["main_A"] = lt["nums"].apply(lambda arr: sum(x not in grpB for x in arr))
    # Scan exact changepoint around 2005-12-01..2006-05-01 using max-t split on 2005-01..2007-12
    sub06 = lt[(lt["draw_date"] >= "2005-01-01") & (lt["draw_date"] <= "2007-12-31")].reset_index(drop=True)
    best_score, best_idx = -1, -1
    # Combine bonus-in-B (centered at 14/30) and main-in-A (centered at 6*16/30)
    sig = (sub06["bon_B"] - 14 / 30).to_numpy() + (sub06["main_A"] - 6 * 16 / 30).to_numpy() / 2.0
    cs = np.concatenate([[0], np.cumsum(sig)])
    for i in range(50, len(sub06) - 50):
        m1 = cs[i] / i
        m2 = (cs[-1] - cs[i]) / (len(sub06) - i)
        se = np.sqrt(1.0 / i + 1.0 / (len(sub06) - i))
        t = (m2 - m1) / se
        if t > best_score:
            best_score, best_idx = t, i
    cp_row = sub06.loc[best_idx]
    print(f"  Sharpest onset changepoint in lt_jega: Draw #{cp_row.draw_number} ({cp_row.draw_date}), split-t={best_score:.2f}")
    # Print 30-draw rolling windows around cp_row
    for offset in [-120, -90, -60, -30, 0, 30, 60, 90, 120]:
        s = max(0, best_idx + offset)
        e = min(len(sub06), s + 30)
        w = sub06.iloc[s:e]
        print(f"    {w.draw_date.iloc[0]}..{w.draw_date.iloc[-1]} (#{w.draw_number.iloc[0]}..#{w.draw_number.iloc[-1]}): BON_in_B={100*w.bon_B.mean():5.1f}% MAIN_in_A={100*w.main_A.mean()/6:5.1f}%")

    # Also check exact end changepoint in 2015-2021
    sub18 = lt[(lt["draw_date"] >= "2014-01-01") & (lt["draw_date"] <= "2021-12-31")].reset_index(drop=True)
    sig2 = (sub18["bon_B"] - 14 / 30).to_numpy() + (sub18["main_A"] - 6 * 16 / 30).to_numpy() / 2.0
    cs2 = np.concatenate([[0], np.cumsum(sig2)])
    best2, idx2 = -1, -1
    for i in range(100, len(sub18) - 100):
        m1 = cs2[i] / i
        m2 = (cs2[-1] - cs2[i]) / (len(sub18) - i)
        t = (m1 - m2) / np.sqrt(1.0 / i + 1.0 / (len(sub18) - i))
        if t > best2:
            best2, idx2 = t, i
    cp2 = sub18.loc[idx2]
    print(f"  Sharpest offset changepoint in lt_jega (2014-2021): Draw #{cp2.draw_number} ({cp2.draw_date}), split-t={best2:.2f}")


if __name__ == "__main__":
    main()
