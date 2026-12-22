#!/usr/bin/env python3
"""Download and verify the ENTIRE 2006-2009 Lithuania Jėga window from independent source loterijos.net
against Wave-2 LotteryExtreme archive (1,252 draws!)."""
from __future__ import annotations

import json
import re
import ssl
import time
import urllib.request
from pathlib import Path

import pandas as pd

REPO = Path("/Users/alejandrotreny/Proyectos/lottery")
RAW = REPO / "data/raw/agent_w3_hardware_rng_and_forensics"
RAW.mkdir(parents=True, exist_ok=True)
CTX = ssl.create_default_context()
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
        return r.read().decode("utf-8", "ignore")


def parse_page(html: str) -> list[dict]:
    """Parse loterijos.net archive page -> list of {date, draw_number, main, bonus}."""
    # Strip tags cleanly preserving tokens, or match block by block
    # First let's inspect exact card markup via regex on date + tirazo nr + numbers
    # Sample text: "2026-12-21 Data 8808 Tiražo nr. 2 3 7 8 16 29 10 Rezultatai"
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text)
    pattern = re.compile(
        r"(\d{4}-\d{2}-\d{2})\s+Data\s+(\d+)\s+Tiražo nr\.\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)"
    )
    rows = []
    for m in pattern.finditer(text):
        dt = m.group(1)
        dnum = m.group(2)
        nums = [int(m.group(i)) for i in range(3, 10)]
        rows.append({
            "draw_date": dt,
            "draw_number": dnum,
            "main_numbers": sorted(nums[:6]),
            "bonus_number": nums[6],
        })
    return rows


def main() -> None:
    # First test page 1 and locate exact page range for 2005-12..2010-01!
    p1 = parse_page(fetch("https://loterijos.net/jega-loto/archyvas?page=1"))
    print(f"Page 1 parsed {len(p1)} rows: {p1[0]} .. {p1[-1]}")
    per_page = len(p1)
    # 8808 total draws; 2009-12-31 is draw #3049 -> offset from 8808 = 5759 -> page ~ 5759/30 + 1 = 193
    # 2006-01-02 is draw #1798 -> offset from 8808 = 7010 -> page ~ 7010/30 + 1 = 235
    all_rows = []
    # Fetch pages 190..237 (48 pages -> ~1,440 draws covering late 2005 through early 2010!)
    for pg in range(190, 238):
        url = f"https://loterijos.net/jega-loto/archyvas?page={pg}"
        html = fetch(url)
        rows = parse_page(html)
        all_rows.extend(rows)
        if pg in (190, 200, 210, 220, 230, 237):
            rng = f"{rows[0]['draw_date']}..{rows[-1]['draw_date']}" if rows else "EMPTY"
            print(f"  Page {pg}: {len(rows)} rows ({rng})")
        time.sleep(0.15)

    out_path = RAW / "loterijos_net_jega_2005_2010_full.json"
    out_path.write_text(json.dumps(all_rows, indent=2), encoding="utf-8")
    print(f"Saved {len(all_rows)} rows to {out_path}")

    # Cross-verify EVERY SINGLE DRAW in 2006-2009 against curated draws.parquet (LotteryExtreme)!
    draws = pd.read_parquet(REPO / "data/curated/draws.parquet")
    lt = draws[(draws["game_id"] == "lt_jega") & (draws["draw_year"] >= 2006) & (draws["draw_year"] <= 2009)].copy()
    ln_map = {r["draw_date"]: r for r in all_rows}
    ln_by_num = {str(r["draw_number"]): r for r in all_rows}

    matched_all7 = 0
    matched_main6 = 0
    matched_bonus = 0
    missing = 0
    mismatches = []
    for _, row in lt.iterrows():
        dt = row["draw_date"]
        dnum = str(row["draw_number"])
        m_le = sorted(json.loads(row["main_numbers"]))
        b_le = json.loads(row["bonus_numbers"])[0]
        rec = ln_map.get(dt) or ln_by_num.get(dnum)
        if rec is None:
            missing += 1
            continue
        ok_m = rec["main_numbers"] == m_le
        ok_b = rec["bonus_number"] == b_le
        if ok_m:
            matched_main6 += 1
        if ok_b:
            matched_bonus += 1
        if ok_m and ok_b:
            matched_all7 += 1
        else:
            mismatches.append((dt, dnum, m_le, b_le, rec["main_numbers"], rec["bonus_number"]))

    print("\n" + "=" * 72)
    print(f"LITHUANIA JĖGA 2006-2009 FULL DUAL-SOURCE CROSS-VERIFICATION (n={len(lt)})")
    print("=" * 72)
    print(f"  Found in loterijos.net: {len(lt) - missing}/{len(lt)} (missing={missing})")
    print(f"  Exact 6-main match:     {matched_main6}/{len(lt) - missing}")
    print(f"  Exact bonus match:      {matched_bonus}/{len(lt) - missing}")
    print(f"  Exact ALL-7 match:      {matched_all7}/{len(lt) - missing}")
    print(f"  Mismatches:             {len(mismatches)}")
    for mm in mismatches[:10]:
        print("   MISMATCH:", mm)


if __name__ == "__main__":
    main()
