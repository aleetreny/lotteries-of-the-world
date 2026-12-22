"""Step 5: Standalone integrity, SHA-256, deduplication, and Wave-1-vs-Wave-2 summary validator."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_CURATED, DATA_DB, DATA_STAGED, SCHEMAS, sha256_file

AGENT_SLUG = "agent_w2_apac_africa_expansion"
STAGED = DATA_STAGED / AGENT_SLUG


def main() -> None:
    draws = pd.read_parquet(STAGED / "draws.parquet")
    games = pd.read_csv(STAGED / "games.csv", dtype=str, keep_default_na=False)
    regimes = pd.read_csv(STAGED / "game_rule_regimes.csv", dtype=str, keep_default_na=False)
    sources = pd.read_csv(STAGED / "sources_manifest.csv", dtype=str, keep_default_na=False)

    # 1. Exact schema check
    assert list(draws.columns) == SCHEMAS["draws"], "draws schema mismatch"
    assert list(games.columns) == SCHEMAS["games"], "games schema mismatch"
    assert list(regimes.columns) == SCHEMAS["game_rule_regimes"], "game_rule_regimes schema mismatch"
    assert list(sources.columns) == SCHEMAS["sources_manifest"], "sources_manifest schema mismatch"
    print("[PASS] All 4 staged tables match canonical SCHEMAS.")

    # 2. Zero duplicates & valid YYYY-MM-DD
    assert draws["draw_id"].is_unique, f"Duplicate draw_ids: {len(draws) - draws['draw_id'].nunique()}"
    bad_dates = draws[~draws["draw_date"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$")]
    assert len(bad_dates) == 0, f"Invalid draw_dates: {len(bad_dates)}"
    assert (draws["draw_date"] >= "1970-01-01").all() and (draws["draw_date"] <= "2026-12-31").all()
    print(f"[PASS] Zero duplicate draw_ids; all {len(draws):,} dates valid YYYY-MM-DD.")

    # 3. Referential integrity: every game_id exists in Wave 1 curated games OR our new games.csv
    cur_games = pd.read_csv(DATA_CURATED / "games.csv", dtype=str, keep_default_na=False)
    cur_ops = pd.read_csv(DATA_CURATED / "operators.csv", dtype=str, keep_default_na=False)
    cur_countries = pd.read_csv(DATA_CURATED / "countries.csv", dtype=str, keep_default_na=False)
    all_gids = set(cur_games["game_id"]) | set(games["game_id"])
    all_ops = set(cur_ops["operator_id"])
    all_iso = set(cur_countries["iso2"])

    orphan_games = set(draws["game_id"]) - all_gids
    assert not orphan_games, f"Orphan game_ids in draws: {orphan_games}"
    orphan_ops = set(games["operator_id"]) - all_ops
    assert not orphan_ops, f"Orphan operator_ids in games: {orphan_ops}"
    orphan_iso = (set(draws["iso2"]) | set(games["iso2"])) - all_iso
    assert not orphan_iso, f"Orphan iso2 codes: {orphan_iso}"
    print(f"[PASS] Referential integrity verified across {draws['game_id'].nunique()} games and {draws['iso2'].nunique()} countries.")

    # 4. SHA-256 verification on 100% of sources_manifest
    total_bytes = 0
    for _, r in sources.iterrows():
        p = REPO_ROOT / r["local_path"]
        assert p.exists(), f"Missing raw file: {p}"
        actual = sha256_file(p)
        assert actual == r["sha256"], f"SHA mismatch on {p}"
        total_bytes += p.stat().st_size
    assert set(draws["source_id"]).issubset(set(sources["source_id"]))
    print(f"[PASS] 100% SHA-256 verified across {len(sources)} raw artifacts ({total_bytes / (1024*1024):.2f} MB).")

    # 5. Wave 1 vs Wave 2 comparison report
    con = duckdb.connect(str(DATA_DB / "lottery_atlas.duckdb"), read_only=True)
    w1 = con.execute("""
        SELECT game_id, COUNT(*) AS w1_n, MIN(draw_date) AS w1_min, MAX(draw_date) AS w1_max
        FROM draws GROUP BY game_id
    """).fetchdf().set_index("game_id")
    # Also verify zero overlap of draw_id with Wave 1
    w1_ids = set(con.execute("SELECT draw_id FROM draws").fetchdf()["draw_id"])
    con.close()
    id_overlap = set(draws["draw_id"]) & w1_ids
    assert not id_overlap, f"Found {len(id_overlap)} draw_id collisions with Wave 1: {list(id_overlap)[:5]}"
    print("[PASS] Zero draw_id collisions with Wave 1 DuckDB.")

    print("\n=== WAVE 2 EXPANSION SUMMARY TABLE ===")
    rows = []
    for gid, grp in draws.groupby("game_id"):
        iso2 = grp["iso2"].iloc[0]
        n_new = len(grp)
        mn_new, mx_new = grp["draw_date"].min(), grp["draw_date"].max()
        if gid in w1.index:
            w1_n = int(w1.loc[gid, "w1_n"])
            w1_span = f"{w1.loc[gid, 'w1_min']}..{w1.loc[gid, 'w1_max']}"
            comb_min = min(str(w1.loc[gid, "w1_min"]), mn_new)
            comb_max = max(str(w1.loc[gid, "w1_max"]), mx_new)
            status = "EXTENDED"
        else:
            w1_n = 0
            w1_span = "—"
            comb_min, comb_max = mn_new, mx_new
            status = "NEW_ARCHIVE"
        sids = ",".join(sorted(grp["source_id"].unique()))
        rows.append({
            "iso2": iso2,
            "game_id": gid,
            "status": status,
            "w1_n": w1_n,
            "w2_added": n_new,
            "combined_n": w1_n + n_new,
            "old_span": w1_span,
            "new_combined_span": f"{comb_min}..{comb_max}",
        })
    summary = pd.DataFrame(rows).sort_values(["iso2", "game_id"])
    print(summary.to_string(index=False))
    print(f"\nTOTAL Wave 2 draws added: {len(draws):,} across {len(summary)} games ({draws['iso2'].nunique()} countries).")
    print(f"TOTAL raw bytes (manifest): {total_bytes / (1024*1024):.2f} MB.")


if __name__ == "__main__":
    main()
