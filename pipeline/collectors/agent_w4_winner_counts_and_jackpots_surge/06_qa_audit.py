#!/usr/bin/env python3
"""Module 6: Comprehensive Read-Only QA Audit & Study 3 Coalescing Verification.

Performs 6 strict verification checks on:
  data/staged/agent_w4_winner_counts_and_jackpots_surge/draws.parquet
  data/staged/agent_w4_winner_counts_and_jackpots_surge/sources_manifest.csv
against read-only data/curated/ and data/db/lottery_atlas.duckdb.
NEVER modifies curated/ or db/!
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import duckdb
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_CURATED, DATA_STAGED, SCHEMAS, sha256_file

AGENT_SLUG = "agent_w4_winner_counts_and_jackpots_surge"
STAGED_DIR = DATA_STAGED / AGENT_SLUG


def main() -> None:
    draws_path = STAGED_DIR / "draws.parquet"
    manifest_path = STAGED_DIR / "sources_manifest.csv"
    assert draws_path.exists(), f"Missing {draws_path}"
    assert manifest_path.exists(), f"Missing {manifest_path}"

    staged = pd.read_parquet(draws_path)
    manifest = pd.read_csv(manifest_path)
    cur_draws = pd.read_parquet(DATA_CURATED / "draws.parquet")
    games = pd.read_parquet(DATA_CURATED / "games.parquet")
    regimes = pd.read_parquet(DATA_CURATED / "game_rule_regimes.parquet")

    print("=" * 90)
    print("WAVE 4-3 AUTOMATED QA AUDIT (READ-ONLY)")
    print("=" * 90)

    # 1. Schema & Uniqueness
    assert list(staged.columns) == SCHEMAS["draws"], f"Schema mismatch: {list(staged.columns)}"
    assert list(manifest.columns) == SCHEMAS["sources_manifest"], f"Manifest schema mismatch: {list(manifest.columns)}"
    assert staged["draw_id"].is_unique, "FAIL: duplicate draw_id in staged draws!"
    print(f"[PASS 1] Schema & uniqueness: {len(staged):,} unique staged rows, {len(manifest)} manifest sources.")

    # 2. Foreign Key match to games
    valid_gids = set(games["game_id"].astype(str))
    staged_gids = set(staged["game_id"].astype(str))
    orphan_gids = staged_gids - valid_gids
    assert not orphan_gids, f"FAIL: orphan game_ids: {orphan_gids}"
    # Verify iso2 matches games table
    g_iso = dict(zip(games["game_id"].astype(str), games["iso2"].astype(str)))
    iso_mism = staged[staged["game_id"].map(g_iso) != staged["iso2"]]
    assert len(iso_mism) == 0, f"FAIL: iso2 mismatch on {len(iso_mism)} rows"
    print(f"[PASS 2] Game FK & ISO2 check: 100% match across {len(staged_gids)} games ({staged['iso2'].nunique()} countries).")

    # 3. 100% Ball-Verification & Zero-Collision Check against data/curated/draws.parquet
    cur_by_did = cur_draws.set_index("draw_id")[["game_id", "draw_date", "main_numbers"]].to_dict(orient="index")
    cur_gd_set = set(zip(cur_draws["game_id"].astype(str), cur_draws["draw_date"].astype(str)))

    n_coalesced = 0
    n_new = 0
    ball_mismatches = []
    date_mismatches = []
    gid_mismatches = []
    new_collisions = []
    regime_violations = []

    # Build regime lookup per game
    reg_by_gid: dict[str, list[dict]] = {}
    for rec in regimes.to_dict(orient="records"):
        reg_by_gid.setdefault(str(rec["game_id"]), []).append(rec)

    for rec in staged.to_dict(orient="records"):
        did = str(rec["draw_id"])
        gid = str(rec["game_id"])
        dt = str(rec["draw_date"])
        mn = str(rec["main_numbers"])
        if did in cur_by_did:
            n_coalesced += 1
            c = cur_by_did[did]
            if str(c["game_id"]) != gid:
                gid_mismatches.append((did, gid, c["game_id"]))
            if str(c["draw_date"]) != dt:
                date_mismatches.append((did, dt, c["draw_date"]))
            if str(c["main_numbers"]) != mn:
                ball_mismatches.append((did, mn, c["main_numbers"]))
        else:
            n_new += 1
            if (gid, dt) in cur_gd_set:
                new_collisions.append((did, gid, dt))
            # Check regime bounds
            nums = json.loads(mn)
            matched_reg = None
            for rg in reg_by_gid.get(gid, []):
                ef = str(rg.get("effective_from") or "1800-01-01")
                et = str(rg.get("effective_to") or "2099-12-31")
                if et in ("", "None", "nan"):
                    et = "2099-12-31"
                if ef <= dt <= et:
                    matched_reg = rg
                    break
            if not matched_reg:
                regime_violations.append((did, gid, dt, "no_regime"))
            else:
                k = int(matched_reg["main_pick_k"])
                n_max = int(matched_reg["main_pool_n"])
                n_min = int(matched_reg.get("main_pool_min") or 1) if pd.notna(matched_reg.get("main_pool_min")) else 1
                if len(nums) != k or len(set(nums)) != k or min(nums) < n_min or max(nums) > n_max:
                    regime_violations.append((did, gid, dt, f"balls={nums} vs {k}/{n_min}..{n_max}"))

    assert not gid_mismatches, f"FAIL: game_id mismatches: {gid_mismatches[:5]}"
    assert not date_mismatches, f"FAIL: draw_date mismatches: {date_mismatches[:5]}"
    assert not ball_mismatches, f"FAIL: main_numbers mismatches: {ball_mismatches[:5]}"
    assert not new_collisions, f"FAIL: new draw_id collides on existing (game_id, draw_date): {new_collisions[:5]}"
    assert not regime_violations, f"FAIL: new draw regime violations: {regime_violations[:5]}"
    print(f"[PASS 3] 100% Ball & Regime Lock: {n_coalesced:,} coalesced (0 ball mismatches!) + {n_new:,} gap-fill draws (0 collisions, 0 regime violations).")

    # 4. Numeric & Anti-Bias Sanity Checks
    jw_ser = staged["jackpot_winners"].dropna()
    assert (jw_ser >= 0).all(), "FAIL: negative jackpot_winners"
    assert (jw_ser <= 5000).all(), f"FAIL: implausible jackpot_winners > 5000"
    jl_ser = staged["jackpot_local"].dropna()
    assert (jl_ser > 0).all(), "FAIL: non-positive jackpot_local"
    tpp_ser = staged["total_prize_pool_local"].dropna()
    assert (tpp_ser > 0).all(), "FAIL: non-positive total_prize_pool_local"
    print(f"[PASS 4] Numeric bounds: jw in [{int(jw_ser.min())}, {int(jw_ser.max())}] (n={len(jw_ser):,}), jl n={len(jl_ser):,}, tpp n={len(tpp_ser):,}.")

    # 5. Provenance & SHA-256 Audit
    staged_sids = set(staged["source_id"].astype(str))
    manifest_sids = set(manifest["source_id"].astype(str))
    orphan_sids = staged_sids - manifest_sids
    assert not orphan_sids, f"FAIL: orphan source_ids not in manifest: {orphan_sids}"
    unused_sids = manifest_sids - staged_sids
    assert not unused_sids, f"FAIL: unused manifest source_ids: {unused_sids}"
    src_counts = staged["source_id"].value_counts().to_dict()
    sha_ok = 0
    for rec in manifest.to_dict(orient="records"):
        sid = str(rec["source_id"])
        p = REPO_ROOT / str(rec["local_path"])
        assert p.exists(), f"FAIL: missing raw file {p}"
        live_sha = sha256_file(p)
        assert live_sha == str(rec["sha256"]), f"FAIL: SHA mismatch for {sid}"
        assert int(rec["record_count"]) == int(src_counts[sid]), f"FAIL: count mismatch for {sid}: {rec['record_count']} vs {src_counts[sid]}"
        sha_ok += 1
    print(f"[PASS 5] Provenance & SHA-256: {sha_ok}/{len(manifest)} (100%) verified, 0 orphan source_ids, exact record_counts.")

    # 6. Read-Only In-Memory Coalescing & Study 3 Impact Simulation
    print("\n--- READ-ONLY COALESCING & STUDY 3 SIMULATION ---")
    # Before stats
    before_jw = cur_draws[cur_draws["jackpot_winners"].notna()]
    before_isos = sorted(before_jw["iso2"].unique())
    before_jw_by_game = before_jw.groupby("game_id").size().to_dict()

    # Exact build_database.py coalescing simulation
    comb = pd.concat([cur_draws, staged], ignore_index=True)
    comb["_rich"] = (
        comb["jackpot_winners"].notna().astype(int) * 4
        + comb["jackpot_local"].notna().astype(int) * 2
        + comb["total_prize_pool_local"].notna().astype(int)
        + (comb["main_numbers_drawn_order"].fillna("").astype(str).str.len() > 2).astype(int)
        + (comb["extra_label"].fillna("").astype(str).str.len() > 0).astype(int)
    )
    comb = comb.sort_values(["draw_id", "_rich"], ascending=[True, False])
    # Coalesce first non-null per draw_id for key enrichment columns
    dedup = comb.drop_duplicates(subset=["draw_id"], keep="first").copy()
    # Backfill nulls from lower-richness rows with same draw_id
    for col in ["jackpot_winners", "jackpot_local", "jackpot_currency", "total_prize_pool_local", "main_numbers_drawn_order"]:
        non_empty = comb[comb[col].notna() & (comb[col].astype(str) != "")].drop_duplicates("draw_id", keep="first").set_index("draw_id")[col]
        mask_empty = dedup[col].isna() | (dedup[col].astype(str) == "")
        dedup.loc[mask_empty, col] = dedup.loc[mask_empty, "draw_id"].map(non_empty)

    after_jw = dedup[dedup["jackpot_winners"].notna()]
    after_isos = sorted(after_jw["iso2"].unique())
    new_isos = sorted(set(after_isos) - set(before_isos))
    after_jw_by_game = after_jw.groupby("game_id").size().to_dict()

    # Verify ZERO regressions on existing games
    regressions = []
    for gid, cnt_b in before_jw_by_game.items():
        cnt_a = after_jw_by_game.get(gid, 0)
        if cnt_a < cnt_b:
            regressions.append((gid, cnt_b, cnt_a))
    assert not regressions, f"FAIL: jw count regression on {regressions}"

    print(f"[PASS 6] Zero regressions! Curated draws: {len(cur_draws):,} -> {len(dedup):,} (+{len(dedup)-len(cur_draws):,} gap-fill)")
    print(f"         Draws with jackpot_winners: {len(before_jw):,} -> {len(after_jw):,} (+{len(after_jw)-len(before_jw):,} NET NEW!)")
    print(f"         Jurisdictions with jackpot_winners: {len(before_isos)} -> {len(after_isos)} (+{len(new_isos)} BRAND-NEW!)")
    print(f"         Newly unlocked jurisdictions ({len(new_isos)}): {new_isos}")

    # Study 3 qualification check (matching run_novel_studies.py criteria)
    con = duckdb.connect(":memory:")
    con.register("dedup", dedup)
    con.register("cur_draws", cur_draws)
    con.register("games", games)
    con.register("regimes", regimes)

    def study3_stats(tbl_name: str) -> tuple[int, int, list[tuple]]:
        q = f"""
            WITH latest_r AS (
                SELECT game_id, MAX(main_pool_n) AS main_pool_n, MAX(main_pick_k) AS main_pick_k
                FROM regimes GROUP BY 1
            )
            SELECT g.iso2, g.game_id, COUNT(*) AS n_jw,
                   SUM(CASE WHEN d.jackpot_winners > 0 THEN 1 ELSE 0 END) AS n_won,
                   ROUND(100.0 * SUM(CASE WHEN d.jackpot_winners = 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS roll_pct
            FROM {tbl_name} d
            JOIN games g ON d.game_id = g.game_id
            JOIN latest_r r ON g.game_id = r.game_id
            WHERE d.jackpot_winners IS NOT NULL
              AND r.main_pool_n >= 33 AND r.main_pick_k BETWEEN 5 AND 7
              AND g.mechanic_family IN ('matrix_draw', 'matrix_plus_bonus')
            GROUP BY 1, 2
            HAVING COUNT(*) >= 100 AND SUM(CASE WHEN d.jackpot_winners > 0 THEN 1 ELSE 0 END) >= 25
            ORDER BY 1, 3 DESC
        """
        rows = con.execute(q).fetchall()
        isos = sorted(set(r[0] for r in rows))
        return len(isos), len(rows), rows

    b_iso_n, b_g_n, b_rows = study3_stats("cur_draws")
    a_iso_n, a_g_n, a_rows = study3_stats("dedup")
    b_gset = set(r[1] for r in b_rows)
    new_s3_games = [r for r in a_rows if r[1] not in b_gset]
    print(f"\n=== STUDY 3 QUALIFICATION (>=100 jw draws & >=25 won draws, pool>=33, k in 5..7) ===")
    print(f"  BEFORE: {b_iso_n} jurisdictions, {b_g_n} games")
    print(f"  AFTER:  {a_iso_n} jurisdictions, {a_g_n} games (+{a_iso_n - b_iso_n} jurisdictions, +{a_g_n - b_g_n} games!)")
    print("  Newly Study-3-qualified games:")
    for r in new_s3_games:
        print(f"    {r[0]} | {r[1]:28s} | n_jw={r[2]:5d} | n_won={r[3]:4d} | roll={r[4]:5.1f}%")

    print("\nALL 6 QA GATES PASSED 100%!")


if __name__ == "__main__":
    main()
