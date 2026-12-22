#!/usr/bin/env python3
"""Step 3: Strict self-validation of staged Wave 2 European expansion tables."""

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

AGENT_SLUG = "agent_w2_europe_draws_expansion"
STAGED = DATA_STAGED / AGENT_SLUG


def main() -> None:
    draws = pd.read_parquet(STAGED / "draws.parquet")
    new_games = pd.read_csv(STAGED / "games.csv")
    new_regimes = pd.read_csv(STAGED / "game_rule_regimes.csv")
    manifest = pd.read_csv(STAGED / "sources_manifest.csv")

    cur_games = pd.read_csv(DATA_CURATED / "games.csv")
    cur_regimes = pd.read_csv(DATA_CURATED / "game_rule_regimes.csv")
    cur_ops = pd.read_csv(DATA_CURATED / "operators.csv")
    cur_countries = pd.read_csv(DATA_CURATED / "countries.csv")

    errors: list[str] = []

    # 1. Zero duplicate draw_ids
    dup_ids = draws["draw_id"].duplicated().sum()
    if dup_ids:
        errors.append(f"Duplicate draw_ids: {dup_ids}")

    # 2. Valid YYYY-MM-DD dates & bounds
    bad_dates = draws[~draws["draw_date"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$")]
    if len(bad_dates):
        errors.append(f"Invalid date format rows: {len(bad_dates)}")
    if (draws["draw_date"] > "2026-12-22").any() or (draws["draw_date"] < "1871-01-01").any():
        errors.append("Draw dates outside 1871-01-01..2026-12-22")

    # 3. No colliding game_ids or regime_ids with Wave 1 curated
    g_collide = set(new_games["game_id"]) & set(cur_games["game_id"])
    if g_collide:
        errors.append(f"Colliding new game_ids with curated: {g_collide}")
    r_collide = set(new_regimes["regime_id"]) & set(cur_regimes["regime_id"])
    if r_collide:
        errors.append(f"Colliding new regime_ids with curated: {r_collide}")

    # 4. All FKs valid (game_id, operator_id, iso2, source_id)
    valid_games = set(cur_games["game_id"]) | set(new_games["game_id"])
    orphan_g = set(draws["game_id"]) - valid_games
    if orphan_g:
        errors.append(f"Orphan draws.game_id: {orphan_g}")
    orphan_ops = set(new_games["operator_id"]) - set(cur_ops["operator_id"])
    if orphan_ops:
        errors.append(f"Orphan games.operator_id: {orphan_ops}")
    orphan_iso = set(new_games["iso2"]) - set(cur_countries["iso2"])
    if orphan_iso:
        errors.append(f"Orphan games.iso2: {orphan_iso}")
    orphan_src = set(draws["source_id"]) - set(manifest["source_id"])
    if orphan_src:
        errors.append(f"Orphan draws.source_id: {orphan_src}")

    # 5. Combined regime assignment & strict ball-range validation
    all_regimes = pd.concat([cur_regimes, new_regimes], ignore_index=True)
    reg_by_game = {gid: grp.sort_values("effective_from") for gid, grp in all_regimes.groupby("game_id")}

    unassigned = 0
    bad_matrix = 0
    bad_samples: list[str] = []

    for gid, grp in draws.groupby("game_id"):
        regs = reg_by_game.get(gid)
        if regs is None:
            unassigned += len(grp)
            bad_samples.append(f"No regimes at all for {gid}")
            continue
        reg_list = []
        for _, rr in regs.iterrows():
            s = str(rr["effective_from"]).strip() if pd.notna(rr["effective_from"]) else "0001-01-01"
            e = str(rr["effective_to"]).strip() if pd.notna(rr["effective_to"]) and str(rr["effective_to"]).strip() else "9999-12-31"
            reg_list.append((s, e, rr))

        for r in grp.itertuples(index=False):
            matched_r = None
            for s, e, rr in reg_list:
                if s <= r.draw_date <= e:
                    matched_r = rr
                    break
            if matched_r is None:
                unassigned += 1
                if len(bad_samples) < 10:
                    bad_samples.append(f"Unassigned {r.draw_id} ({r.draw_date})")
                continue

            # Validate balls against matched regime
            k = int(matched_r["main_pick_k"]) if pd.notna(matched_r["main_pick_k"]) else 0
            m_min = int(matched_r["main_min_val"]) if pd.notna(matched_r["main_min_val"]) else 1
            m_max = int(matched_r["main_max_val"]) if pd.notna(matched_r["main_max_val"]) else 0
            bm = int(matched_r["bonus_pick_m"]) if pd.notna(matched_r["bonus_pick_m"]) else 0
            b_min = int(matched_r["bonus_min_val"]) if pd.notna(matched_r["bonus_min_val"]) else 0
            b_max = int(matched_r["bonus_max_val"]) if pd.notna(matched_r["bonus_max_val"]) else 0
            same_pool = bool(matched_r["bonus_from_same_pool"]) if pd.notna(matched_r["bonus_from_same_pool"]) else False

            if k > 0:
                mn = json.loads(r.main_numbers) if r.main_numbers else []
                if len(mn) != k or len(set(mn)) != k or any(not (m_min <= x <= m_max) for x in mn):
                    bad_matrix += 1
                    if len(bad_samples) < 10:
                        bad_samples.append(f"Bad main {r.draw_id}: {mn} vs k={k} [{m_min},{m_max}]")
                bn = json.loads(r.bonus_numbers) if r.bonus_numbers else []
                if bm > 0:
                    # Allow es_la_primitiva / es_el_gordo_primitiva where r01/r02 have comp+reint
                    if len(bn) != bm or any(not (b_min <= x <= b_max) for x in bn):
                        bad_matrix += 1
                        if len(bad_samples) < 10:
                            bad_samples.append(f"Bad bonus {r.draw_id}: {bn} vs bm={bm} [{b_min},{b_max}]")
                    elif same_pool and (set(mn) & set(bn)):
                        bad_matrix += 1
                        if len(bad_samples) < 10:
                            bad_samples.append(f"Bonus overlap {r.draw_id}: {mn} & {bn}")
            else:
                # Passive ticket
                if not re.fullmatch(r"\d{5}", str(r.ticket_number_str or "")):
                    bad_matrix += 1
                    if len(bad_samples) < 10:
                        bad_samples.append(f"Bad ticket {r.draw_id}: {r.ticket_number_str!r}")

    if unassigned:
        errors.append(f"Unassigned regimes: {unassigned} | samples={bad_samples[:5]}")
    if bad_matrix:
        errors.append(f"Matrix/bound violations: {bad_matrix} | samples={bad_samples[:5]}")

    # 6. Verify 100% SHA-256 on sources_manifest
    sha_ok = 0
    for _, row in manifest.iterrows():
        p = REPO_ROOT / str(row["local_path"])
        if not p.exists():
            errors.append(f"Missing raw file: {row['local_path']}")
        elif sha256_file(p) != str(row["sha256"]):
            errors.append(f"SHA-256 mismatch: {row['local_path']}")
        else:
            sha_ok += 1

    # 7. Landmark verification checks
    rs_glitch = draws[(draws["game_id"] == "rs_loto_7_39") & (draws["draw_date"] == "2015-07-28")]
    if len(rs_glitch) != 1 or rs_glitch.iloc[0]["main_numbers"] != "[4,6,12,13,21,27,33]":
        errors.append(f"Serbia 2015-07-28 glitch draw missing or wrong: {rs_glitch.to_dict(orient='records')}")

    # Print full coverage table
    print("=== WAVE 2 EUROPEAN EXPANSION COVERAGE SUMMARY ===")
    summary = (
        draws.groupby(["iso2", "game_id"])
        .agg(
            n_draws=("draw_id", "count"),
            min_date=("draw_date", "min"),
            max_date=("draw_date", "max"),
            n_jp=("jackpot_local", lambda s: s.notna().sum()),
            n_win=("jackpot_winners", lambda s: s.notna().sum()),
        )
        .reset_index()
        .sort_values(["iso2", "game_id"])
    )
    print(summary.to_string(index=False))
    print(f"\nTotal staged rows: {len(draws):,} across {draws['game_id'].nunique()} games ({draws['iso2'].nunique()} jurisdictions)")
    print(f"SHA-256 verified raw artifacts: {sha_ok}/{len(manifest)}")
    print(f"Serbia 2015-07-28 Kolo 59 verified: {rs_glitch[['draw_id','draw_number','main_numbers','main_numbers_drawn_order']].to_dict(orient='records')}")

    if errors:
        print("\n!!! VALIDATION ERRORS FOUND !!!")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    else:
        print("\nALL VALIDATION CHECKS PASSED (0 errors, 0 regime violations, 100% SHA-256 verified)!")


if __name__ == "__main__":
    main()
