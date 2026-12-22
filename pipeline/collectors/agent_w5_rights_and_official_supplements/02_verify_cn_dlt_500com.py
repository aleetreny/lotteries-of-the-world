"""Task 2 (M11, M19): Archive live 500.com cn_dlt history & cross-check 962 draws.

Downloads live https://datachart.500.com/dlt/history/newinc/history.php?start=07001&end=13101
into data/raw/agent_w5_rights_and_official_supplements/cn_dlt_500com_07001_13101.html,
parses all 962 draws (07001..13101), cross-checks every draw against DuckDB
(data/db/lottery_atlas.duckdb, read-only), and independently verifies the 2007-2013
front-drum block-5 (balls 29-35) chi-square & sum anomaly.
"""

from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import duckdb
import requests
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_DB, DATA_RAW, build_source_entry, utc_now_iso

AGENT_SLUG = "agent_w5_rights_and_official_supplements"
RAW_DIR = DATA_RAW / AGENT_SLUG
OUT_JSON = Path(__file__).resolve().parent / "cn_dlt_500com_verification.json"
URL_500COM = "https://datachart.500.com/dlt/history/newinc/history.php?start=07001&end=13101"
USER_AGENT = "LotteryAtlasResearch/1.0 (+https://github.com/lottery-atlas)"


def run() -> list[dict[str, Any]]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    raw_path = RAW_DIR / "cn_dlt_500com_07001_13101.html"

    sess = requests.Session()
    sess.headers.update({"User-Agent": USER_AGENT})
    resp = sess.get(URL_500COM, timeout=30)
    resp.raise_for_status()
    raw_bytes = resp.content
    if len(raw_bytes) < 50_000:
        raise ValueError(f"Unexpectedly short 500.com response: {len(raw_bytes)} bytes")

    html_text = raw_bytes.decode("gb18030", errors="replace")
    soup = BeautifulSoup(html_text, "html.parser")
    tbody = soup.find("tbody", {"id": "tdata"})
    if tbody is None:
        raise ValueError("500.com HTML missing <tbody id='tdata'> table")

    parsed_500: dict[str, dict[str, Any]] = {}
    for tr in tbody.find_all("tr"):
        tds = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(tds) >= 15 and re.match(r"^\d{5}$", tds[0]):
            issue = tds[0]
            front = sorted(int(x) for x in tds[1:6])
            back = sorted(int(x) for x in tds[6:8])
            draw_date = tds[14]
            parsed_500[issue] = {
                "draw_date": draw_date,
                "main_numbers": front,
                "bonus_numbers": back,
            }

    if len(parsed_500) != 962:
        raise ValueError(f"Expected 962 draws from 500.com (07001..13101), got {len(parsed_500)}")

    # Save verified raw HTML only after parsing passes validation
    raw_path.write_bytes(raw_bytes)

    # Cross-check against DuckDB (read-only)
    con = duckdb.connect(str(DATA_DB / "lottery_atlas.duckdb"), read_only=True)
    db_rows = con.execute(
        """
        SELECT draw_number, draw_date, main_numbers, bonus_numbers, source_id
        FROM draws
        WHERE game_id = 'cn_dlt'
          AND CAST(draw_number AS INT) BETWEEN 7001 AND 13101
        ORDER BY CAST(draw_number AS INT)
        """
    ).fetchall()
    con.close()

    exact_all = 0
    exact_balls = 0
    date_mismatches: list[dict[str, Any]] = []
    ball_mismatches: list[dict[str, Any]] = []
    missing_in_500: list[str] = []

    db_issues = set()
    for draw_num, draw_date, main_str, bonus_str, _src_id in db_rows:
        issue = str(draw_num).zfill(5)
        db_issues.add(issue)
        m_db = sorted(json.loads(main_str))
        b_db = sorted(json.loads(bonus_str))
        rec_500 = parsed_500.get(issue)
        if rec_500 is None:
            missing_in_500.append(issue)
            continue
        if m_db == rec_500["main_numbers"] and b_db == rec_500["bonus_numbers"]:
            exact_balls += 1
            if draw_date == rec_500["draw_date"]:
                exact_all += 1
            else:
                date_mismatches.append(
                    {"issue": issue, "db_date": draw_date, "500com_date": rec_500["draw_date"]}
                )
        else:
            ball_mismatches.append(
                {
                    "issue": issue,
                    "db_main": m_db,
                    "db_bonus": b_db,
                    "500com_main": rec_500["main_numbers"],
                    "500com_bonus": rec_500["bonus_numbers"],
                }
            )

    extra_in_500 = sorted(set(parsed_500) - db_issues)

    # Independent replication of front-drum (1..35) frequency & block-5 (29..35) anomaly from 500.com alone
    front_counts = Counter(b for rec in parsed_500.values() for b in rec["main_numbers"])
    n = len(parsed_500)
    expected_per_ball = n * 5 / 35.0  # 137.428571...
    block5_counts = {b: front_counts[b] for b in range(29, 36)}
    block5_sum = sum(block5_counts.values())
    block5_expected = n * 5 * (7 / 35.0)  # 962.0
    # Exact hypergeometric variance per draw: 5 * (7/35) * (28/35) * (35-5)/(35-1)
    block5_var = n * 5 * (7 / 35.0) * (28 / 35.0) * (30 / 34.0)
    block5_z = (block5_sum - block5_expected) / math.sqrt(block5_var)
    # Exact without-replacement chi-square (multiplying standard Pearson by (N-1)/(N-k) = 34/30)
    pearson_stat = sum((front_counts[b] - expected_per_ball) ** 2 / expected_per_ball for b in range(1, 36))
    hypergeom_chi2 = pearson_stat * (34.0 / 30.0)

    sorted_issues = sorted(parsed_500.keys())
    verification = {
        "generated_at": utc_now_iso(),
        "audit_blockers_addressed": ["M11 (Opus)", "M19 (Astra)"],
        "source_url": URL_500COM,
        "local_raw_path": str(raw_path.relative_to(REPO_ROOT)),
        "window_first_issue": sorted_issues[0],
        "window_first_date": parsed_500[sorted_issues[0]]["draw_date"],
        "window_last_issue": sorted_issues[-1],
        "window_last_date": parsed_500[sorted_issues[-1]]["draw_date"],
        "parsed_500com_draws": len(parsed_500),
        "duckdb_draws_in_window": len(db_rows),
        "exact_date_and_balls_matches": exact_all,
        "exact_balls_matches": exact_balls,
        "date_mismatches": date_mismatches,
        "ball_mismatches": ball_mismatches,
        "missing_in_500com": missing_in_500,
        "extra_in_500com": extra_in_500,
        "independent_500com_replication": {
            "n_draws": n,
            "front_drum_chi2_hypergeom_df34": round(hypergeom_chi2, 4),
            "block5_balls_29_35_counts": block5_counts,
            "block5_sum_observed": block5_sum,
            "block5_sum_expected": block5_expected,
            "block5_z_score_hypergeom": round(block5_z, 4),
            "balls_1_28_mean": round(sum(front_counts[b] for b in range(1, 29)) / 28.0, 4),
            "block5_pct_elevation_range_vs_1_28_mean": [
                round(100.0 * (min(block5_counts.values()) / (sum(front_counts[b] for b in range(1, 29)) / 28.0) - 1.0), 2),
                round(100.0 * (max(block5_counts.values()) / (sum(front_counts[b] for b in range(1, 29)) / 28.0) - 1.0), 2),
            ],
        },
    }
    OUT_JSON.write_text(json.dumps(verification, indent=2, ensure_ascii=False), encoding="utf-8")

    manifest_entry = build_source_entry(
        source_id="w5_cn_dlt_500com_07001_13101",
        agent_slug=AGENT_SLUG,
        title="China Super Lotto (DLT) Secondary Verification Archive — 500.com Draws 07001–13101 (2007-05-30 to 2013-08-31)",
        url=URL_500COM,
        local_path=raw_path,
        license_or_terms="Third-Party Chinese Sports Lottery Portal (500.com) — Secondary Verification Reference Only (Official Draw Facts; NOT for bulk redistribution)",
        zenodo_tier="public_facts_only",
        record_count=len(parsed_500),
        notes=(
            f"Live verification archive confirming {exact_all}/{len(db_rows)} exact matches (date, front 5 balls, back 2 balls) "
            f"against primary 17500.cn draws in DuckDB for draws 07001–13101 (block-5 sum={block5_sum}, z={block5_z:.4f})."
        ),
    )
    return [manifest_entry]


if __name__ == "__main__":
    rows = run()
    print(f"Task 2 complete: {rows[0]['record_count']} draws archived & cross-checked; written to {OUT_JSON.name}")
