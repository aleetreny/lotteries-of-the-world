#!/usr/bin/env python3
"""Step 4: Strict QA & integrity validator for agent_w3_global_draws_deepening_b."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_CURATED, DATA_STAGED, sha256_file

AGENT_SLUG = "agent_w3_global_draws_deepening_b"
STAGED = DATA_STAGED / AGENT_SLUG
ENRICHED_EXISTING_GAMES = {"de_lotto_6aus49", "pl_mini_lotto", "eu_eurodreams", "za_powerball"}


def main() -> None:
    draws = pd.read_parquet(STAGED / "draws.parquet")
    new_games = pd.read_csv(STAGED / "games.csv")
    new_regimes = pd.read_csv(STAGED / "game_rule_regimes.csv")
    manifest = pd.read_csv(STAGED / "sources_manifest.csv")

    cur_games = pd.read_csv(DATA_CURATED / "games.csv")
    cur_regimes = pd.read_csv(DATA_CURATED / "game_rule_regimes.csv")
    cur_ops = pd.read_csv(DATA_CURATED / "operators.csv")
    cur_countries = pd.read_csv(DATA_CURATED / "countries.csv")
    cur_draws = pd.read_parquet(DATA_CURATED / "draws.parquet", columns=["draw_id", "game_id", "jackpot_winners", "jackpot_local"])

    errors: list[str] = []

    # 1. Duplicate draw_id check
    dups = int(draws["draw_id"].duplicated().sum())
    if dups:
        errors.append(f"Duplicate draw_ids inside staged draws.parquet: {dups}")

    # 2. Valid YYYY-MM-DD and bounds
    bad_dates = draws[~draws["draw_date"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$")]
    if len(bad_dates):
        errors.append(f"Malformed draw_date rows: {len(bad_dates)}")
    if (draws["draw_date"] > "2026-12-22").any() or (draws["draw_date"] < "1955-01-01").any():
        errors.append("Draw dates out of bounds 1955-01-01..2026-12-22")

    # 3. Zero collisions on game_id & regime_id with Wave 1/2 curated
    g_col = set(new_games["game_id"]) & set(cur_games["game_id"])
    if g_col:
        errors.append(f"Colliding game_ids with curated: {g_col}")
    r_col = set(new_regimes["regime_id"]) & set(cur_regimes["regime_id"])
    if r_col:
        errors.append(f"Colliding regime_ids with curated: {r_col}")

    # 4. Wave 1/2 draw_id collision audit:
    #    - 0 collisions allowed on ANY new game
    #    - Overlapping draw_ids allowed ONLY on ENRICHED_EXISTING_GAMES when enriching NULL winners/jackpots!
    cur_did_set = set(cur_draws["draw_id"])
    ov_df = draws[draws["draw_id"].isin(cur_did_set)]
    bad_ov = ov_df[~ov_df["game_id"].isin(ENRICHED_EXISTING_GAMES)]
    if len(bad_ov):
        errors.append(f"Unintended Wave-1/2 draw_id collisions on non-enrichment games: {len(bad_ov)}")
    empty_enr = ov_df[ov_df["jackpot_winners"].isna() & ov_df["jackpot_local"].isna()]
    if len(empty_enr):
        errors.append(f"Enrichment rows with neither jackpot_winners nor jackpot_local: {len(empty_enr)}")
    # Also ensure every row for ENRICHED_EXISTING_GAMES IS an existing draw_id (no stray synthetic draw_ids)
    enr_all = draws[draws["game_id"].isin(ENRICHED_EXISTING_GAMES)]
    non_match_enr = enr_all[~enr_all["draw_id"].isin(cur_did_set)]
    if len(non_match_enr):
        errors.append(f"Enrichment game rows not matching existing draw_id: {len(non_match_enr)}")

    # 5. Foreign key integrity
    valid_games = set(cur_games["game_id"]) | set(new_games["game_id"])
    if set(draws["game_id"]) - valid_games:
        errors.append(f"Orphan draws.game_id: {set(draws['game_id']) - valid_games}")
    if set(new_games["operator_id"]) - set(cur_ops["operator_id"]):
        errors.append(f"Orphan games.operator_id: {set(new_games['operator_id']) - set(cur_ops['operator_id'])}")
    if set(new_games["iso2"]) - set(cur_countries["iso2"]):
        errors.append(f"Orphan games.iso2: {set(new_games['iso2']) - set(cur_countries['iso2'])}")
    if set(draws["source_id"]) - set(manifest["source_id"]):
        errors.append(f"Orphan draws.source_id: {set(draws['source_id']) - set(manifest['source_id'])}")

    # 6. Regime assignment & strict ball-count / ball-range / uniqueness validation
    all_regimes = pd.concat([cur_regimes, new_regimes], ignore_index=True)
    reg_by_game = {gid: grp.sort_values("effective_from") for gid, grp in all_regimes.groupby("game_id")}
    mech_map = {**dict(zip(cur_games["game_id"], cur_games["mechanic_family"])), **dict(zip(new_games["game_id"], new_games["mechanic_family"]))}

    unassigned = 0
    bad_matrix = 0
    samples: list[str] = []

    for gid, grp in draws.groupby("game_id"):
        regs = reg_by_game.get(gid)
        if regs is None:
            unassigned += len(grp)
            samples.append(f"No regime table for {gid}")
            continue
        reg_list = []
        for _, rr in regs.iterrows():
            s = str(rr["effective_from"]).strip() if pd.notna(rr["effective_from"]) else "0001-01-01"
            e = str(rr["effective_to"]).strip() if pd.notna(rr["effective_to"]) and str(rr["effective_to"]).strip() else "9999-12-31"
            reg_list.append((s, e, rr))

        is_digits = mech_map.get(gid) == "digits_draw"
        for r in grp.itertuples(index=False):
            matched_r = None
            for s, e, rr in reg_list:
                if s <= r.draw_date <= e:
                    matched_r = rr
                    break
            if matched_r is None:
                unassigned += 1
                if len(samples) < 10:
                    samples.append(f"Unassigned {r.draw_id} ({r.draw_date})")
                continue

            k = int(matched_r["main_pick_k"]) if pd.notna(matched_r["main_pick_k"]) else 0
            m_min = int(matched_r["main_min_val"]) if pd.notna(matched_r["main_min_val"]) else 1
            m_max = int(matched_r["main_max_val"]) if pd.notna(matched_r["main_max_val"]) else 0
            bm = int(matched_r["bonus_pick_m"]) if pd.notna(matched_r["bonus_pick_m"]) else 0
            b_min = int(matched_r["bonus_min_val"]) if pd.notna(matched_r["bonus_min_val"]) else 0
            b_max = int(matched_r["bonus_max_val"]) if pd.notna(matched_r["bonus_max_val"]) else 0
            same_pool = bool(matched_r["bonus_from_same_pool"]) if pd.notna(matched_r["bonus_from_same_pool"]) else False

            mn = json.loads(r.main_numbers) if r.main_numbers else []
            bn = json.loads(r.bonus_numbers) if r.bonus_numbers else []

            if k > 0:
                if len(mn) != k or any(not (m_min <= x <= m_max) for x in mn):
                    bad_matrix += 1
                    if len(samples) < 10:
                        samples.append(f"Bad main {r.draw_id}: {mn} vs k={k} [{m_min},{m_max}]")
                elif (not is_digits) and len(set(mn)) != k:
                    bad_matrix += 1
                    if len(samples) < 10:
                        samples.append(f"Duplicate main ball {r.draw_id}: {mn}")

                if bm > 0:
                    if len(bn) != bm or any(not (b_min <= x <= b_max) for x in bn):
                        bad_matrix += 1
                        if len(samples) < 10:
                            samples.append(f"Bad bonus {r.draw_id}: {bn} vs bm={bm} [{b_min},{b_max}]")
                    elif same_pool and (set(mn) & set(bn)):
                        bad_matrix += 1
                        if len(samples) < 10:
                            samples.append(f"Bonus overlap {r.draw_id}: {mn} & {bn}")
                elif len(bn) > 0:
                    bad_matrix += 1
                    if len(samples) < 10:
                        samples.append(f"Unexpected bonus {r.draw_id}: {bn}")

    if unassigned:
        errors.append(f"Unassigned regimes: {unassigned} | samples={samples[:5]}")
    if bad_matrix:
        errors.append(f"Matrix/bound violations: {bad_matrix} | samples={samples[:5]}")

    # 7. SHA-256 verification on 100% of manifest entries
    sha_ok = 0
    total_bytes = 0
    for _, row in manifest.iterrows():
        p = REPO_ROOT / str(row["local_path"])
        if not p.exists():
            errors.append(f"Missing raw file: {row['local_path']}")
        else:
            total_bytes += p.stat().st_size
            if sha256_file(p) != str(row["sha256"]):
                errors.append(f"SHA-256 mismatch: {row['local_path']}")
            else:
                sha_ok += 1

    # Print comprehensive coverage summary
    net_new_df = draws[~draws["draw_id"].isin(cur_did_set)]
    enr_df = draws[draws["draw_id"].isin(cur_did_set)]

    print("=== NEW GAMES ADDED (NET-NEW DRAWS) ===")
    s_new = (
        net_new_df.groupby(["iso2", "game_id"])
        .agg(
            n_draws=("draw_id", "count"),
            min_date=("draw_date", "min"),
            max_date=("draw_date", "max"),
            n_win=("jackpot_winners", lambda s: int(s.notna().sum())),
            n_jp=("jackpot_local", lambda s: int(s.notna().sum())),
        )
        .reset_index()
        .sort_values(["iso2", "game_id"])
    )
    print(s_new.to_string(index=False))

    print("\n=== EXISTING WAVE-1/2 GAMES ENRICHED (COALESCED BY EXACT DRAW_ID) ===")
    s_enr = (
        enr_df.groupby(["iso2", "game_id"])
        .agg(
            n_enriched=("draw_id", "count"),
            min_date=("draw_date", "min"),
            max_date=("draw_date", "max"),
            n_win=("jackpot_winners", lambda s: int(s.notna().sum())),
            n_jp=("jackpot_local", lambda s: int(s.notna().sum())),
        )
        .reset_index()
        .sort_values(["iso2", "game_id"])
    )
    print(s_enr.to_string(index=False))

    cur_draw_isos = set(pd.read_parquet(DATA_CURATED / "draws.parquet", columns=["iso2"])["iso2"].unique())
    new_isos = sorted(set(net_new_df["iso2"].unique()) - cur_draw_isos)

    print(f"\nTOTAL STAGED ROWS      : {len(draws):,}")
    print(f"  Net-new draws        : {len(net_new_df):,} across {net_new_df['game_id'].nunique()} NEW games ({net_new_df['iso2'].nunique()} countries; BRAND-NEW countries: {new_isos})")
    print(f"  Enriched Wave-1/2    : {len(enr_df):,} across {enr_df['game_id'].nunique()} existing games (+{int(enr_df['jackpot_winners'].notna().sum()):,} newly populated winner counts!)")
    print(f"  Total rows w/ winners: {int(draws['jackpot_winners'].notna().sum()):,} across {draws[draws['jackpot_winners'].notna()]['game_id'].nunique()} games ({draws[draws['jackpot_winners'].notna()]['iso2'].nunique()} jurisdictions)")
    print(f"  SHA-256 verified     : {sha_ok}/{len(manifest)} raw files ({total_bytes / 1e6:.2f} MB)")

    if errors:
        print("\n!!! VALIDATION ERRORS FOUND !!!")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    else:
        print("\nALL VALIDATION CHECKS PASSED (0 errors, 0 regime violations, 0 unintended collisions, 100% SHA-256 verified)!")


if __name__ == "__main__":
    main()
