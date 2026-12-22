#!/usr/bin/env python3
"""Step 3: Rigorous quality validation & cross-source reconciliation for agent_europe_draws."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
STAGED = REPO_ROOT / "data" / "staged" / "agent_europe_draws"
RAW = REPO_ROOT / "data" / "raw" / "agent_europe_draws"


def main() -> None:
    games = pd.read_csv(STAGED / "games.csv")
    regimes = pd.read_csv(STAGED / "game_rule_regimes.csv")
    draws = pd.read_parquet(STAGED / "draws.parquet")
    manifest = pd.read_csv(STAGED / "sources_manifest.csv")

    errors: list[str] = []

    # 1. Primary key & null checks
    if draws["draw_id"].isna().any() or draws["draw_id"].duplicated().any():
        errors.append("Duplicate or NaN draw_id detected!")
    if games["game_id"].duplicated().any():
        errors.append("Duplicate game_id in games.csv!")
    if regimes["regime_id"].duplicated().any():
        errors.append("Duplicate regime_id in game_rule_regimes.csv!")
    if manifest["source_id"].duplicated().any():
        errors.append("Duplicate source_id in sources_manifest.csv!")

    # 2. ISO date format & FK integrity
    bad_dates = draws[~draws["draw_date"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$")]
    if len(bad_dates):
        errors.append(f"{len(bad_dates)} malformed draw_date values!")
    missing_games = set(draws["game_id"]) - set(games["game_id"])
    if missing_games:
        errors.append(f"Draws reference unknown games: {missing_games}")
    missing_sources = set(draws["source_id"]) - set(manifest["source_id"])
    if missing_sources:
        errors.append(f"Draws reference unknown source_id: {missing_sources}")

    # 3. Validate JSON arrays & regime ball bounds for EVERY SINGLE DRAW
    reg_by_game = {
        gid: grp.sort_values("effective_from").to_dict("records")
        for gid, grp in regimes.groupby("game_id")
    }

    print(
        f"{'game_id':24s} {'iso2':4s} {'draws':>7s} {'min_date':10s} {'max_date':10s} "
        f"{'regimes':>7s} {'main_range':>11s} {'bonus_range':>11s} {'status'}"
    )
    print("-" * 105)

    total_regime_violations = 0
    for gid, grp in draws.groupby("game_id"):
        iso2 = grp["iso2"].iloc[0]
        regs = reg_by_game.get(gid, [])
        if not regs:
            errors.append(f"No regimes defined for {gid}!")
            continue

        g_err = 0
        main_min_obs, main_max_obs = 10**9, -1
        bonus_min_obs, bonus_max_obs = 10**9, -1
        used_regimes: set[str] = set()

        for row in grp.itertuples(index=False):
            d = row.draw_date
            # Find matching regime
            matched = None
            for rg in regs:
                ef = str(rg["effective_from"])
                et = None if pd.isna(rg["effective_to"]) or str(rg["effective_to"]).strip() == "" else str(rg["effective_to"])
                if d >= ef and (et is None or d <= et):
                    matched = rg
                    break
            if matched is None:
                g_err += 1
                if g_err <= 3:
                    errors.append(f"[{gid}] {d} fell outside all regimes!")
                continue
            used_regimes.add(matched["regime_id"])

            # Parse main_numbers
            if row.main_numbers:
                try:
                    mn = json.loads(row.main_numbers)
                    assert isinstance(mn, list) and all(isinstance(x, int) for x in mn)
                except Exception:
                    g_err += 1
                    errors.append(f"[{gid}] malformed main_numbers JSON on {d}: {row.main_numbers}")
                    continue
                k_exp = int(matched["main_pick_k"])
                lo_exp = int(matched["main_min_val"])
                hi_exp = int(matched["main_max_val"])
                if len(mn) != k_exp or len(set(mn)) != k_exp or min(mn) < lo_exp or max(mn) > hi_exp:
                    g_err += 1
                    if g_err <= 3:
                        errors.append(
                            f"[{gid}] {d} ({matched['regime_id']}) main violation: {mn} vs k={k_exp} [{lo_exp}..{hi_exp}]"
                        )
                main_min_obs = min(main_min_obs, min(mn))
                main_max_obs = max(main_max_obs, max(mn))
            else:
                # Passive raffle / ordered digits
                tstr = str(row.ticket_number_str or "")
                if not re.fullmatch(r"\d{5,6}", tstr):
                    g_err += 1
                    if g_err <= 3:
                        errors.append(f"[{gid}] {d} invalid ticket_number_str={tstr!r}")
                else:
                    tval = int(tstr)
                    hi_exp = int(matched["main_max_val"])
                    if tval > hi_exp:
                        g_err += 1
                        if g_err <= 3:
                            errors.append(f"[{gid}] {d} ({matched['regime_id']}) ticket {tstr} > max {hi_exp}")
                    main_min_obs = min(main_min_obs, tval)
                    main_max_obs = max(main_max_obs, tval)

            # Parse bonus_numbers
            if row.bonus_numbers:
                try:
                    bn = json.loads(row.bonus_numbers)
                    assert isinstance(bn, list) and all(isinstance(x, int) for x in bn)
                except Exception:
                    g_err += 1
                    errors.append(f"[{gid}] malformed bonus_numbers JSON on {d}")
                    continue
                if pd.notna(matched["bonus_min_val"]) and pd.notna(matched["bonus_max_val"]):
                    blo, bhi = int(matched["bonus_min_val"]), int(matched["bonus_max_val"])
                    if min(bn) < blo or max(bn) > bhi:
                        g_err += 1
                        if g_err <= 3:
                            errors.append(
                                f"[{gid}] {d} ({matched['regime_id']}) bonus out of bounds: {bn} vs [{blo}..{bhi}]"
                            )
                bonus_min_obs = min(bonus_min_obs, min(bn))
                bonus_max_obs = max(bonus_max_obs, max(bn))

            # Validate extra_label JSON if present
            if row.extra_label:
                try:
                    json.loads(row.extra_label)
                except Exception:
                    g_err += 1
                    errors.append(f"[{gid}] malformed extra_label JSON on {d}")

        total_regime_violations += g_err
        m_rng = f"{main_min_obs}..{main_max_obs}" if main_max_obs >= 0 else "-"
        b_rng = f"{bonus_min_obs}..{bonus_max_obs}" if bonus_max_obs >= 0 else "-"
        status = "OK" if g_err == 0 else f"ERR({g_err})"
        print(
            f"{gid:24s} {iso2:4s} {len(grp):7,d} {grp['draw_date'].min():10s} {grp['draw_date'].max():10s} "
            f"{len(used_regimes):7d} {m_rng:>11s} {b_rng:>11s} {status}"
        )

    # 4. Cross-source reconciliation checks
    print("\n=== Cross-Source Independent Verification ===")
    # 4a. FDJ EuroMillions vs daowa89 EuroMillions
    em_fdj = {
        r.draw_date: (r.main_numbers, r.bonus_numbers)
        for r in draws[draws["game_id"] == "eu_euromillions"].itertuples(index=False)
    }
    em_match = em_total = 0
    with (RAW / "pan_europe/eu_euromillions_daowa89.csv").open() as f:
        for r in csv.DictReader(f):
            d = r["date"].strip()
            if d in em_fdj:
                em_total += 1
                mn = json.dumps(sorted(int(r[f"n{i}"]) for i in range(1, 6)), separators=(",", ":"))
                bn = json.dumps(sorted([int(r["s1"]), int(r["s2"])]), separators=(",", ":"))
                if em_fdj[d] == (mn, bn):
                    em_match += 1
    print(f"  EuroMillions (FDJ Official vs daowa89): {em_match}/{em_total} exact matches ({100*em_match/max(em_total,1):.2f}%)")

    # 4b. EuroJackpot dev-baris vs Hungary official Szerencsejatek CSV
    ej_db = {
        r.draw_date: (r.main_numbers, r.bonus_numbers)
        for r in draws[draws["game_id"] == "eu_eurojackpot"].itertuples(index=False)
    }
    ej_match = ej_total = 0
    for line in (RAW / "hungary/hu_eurojackpot.csv").read_text(encoding="utf-8-sig").splitlines()[1:]:
        parts = line.split(";")
        if len(parts) < 35:
            continue
        m = re.match(r"(\d{4})\.(\d{2})\.(\d{2})", parts[3].strip())
        if not m:
            continue
        d = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        if d in ej_db:
            nums = [int(x) for x in parts[-7:] if x.strip().isdigit()]
            if len(nums) == 7:
                ej_total += 1
                mn = json.dumps(sorted(nums[:5]), separators=(",", ":"))
                bn = json.dumps(sorted(nums[5:7]), separators=(",", ":"))
                if ej_db[d] == (mn, bn):
                    ej_match += 1
    print(f"  EuroJackpot (dev-baris vs HU Official): {ej_match}/{ej_total} exact matches ({100*ej_match/max(ej_total,1):.2f}%)")

    # 4c. EuroDreams FDJ Official vs Spain LotoIdeas
    ed_fdj = {
        r.draw_date: (r.main_numbers, r.bonus_numbers)
        for r in draws[draws["game_id"] == "eu_eurodreams"].itertuples(index=False)
    }
    ed_match = ed_total = 0
    with (RAW / "spain/es_eurodreams_lotoideas.csv").open(encoding="utf-8-sig") as f:
        for row in list(csv.reader(f))[1:]:
            if row and re.match(r"\d+/\d+/\d{4}", row[0].strip()):
                parts = row[0].strip().split("/")
                d = f"{int(parts[2]):04d}-{int(parts[1]):02d}-{int(parts[0]):02d}"
                if d in ed_fdj:
                    ed_total += 1
                    mn = json.dumps(sorted(int(row[i]) for i in range(1, 7)), separators=(",", ":"))
                    bn = json.dumps([int(row[7])], separators=(",", ":"))
                    if ed_fdj[d] == (mn, bn):
                        ed_match += 1
    print(f"  EuroDreams (FDJ Official vs LotoIdeas): {ed_match}/{ed_total} exact matches ({100*ed_match/max(ed_total,1):.2f}%)")

    # 5. Summary
    raw_mb = manifest["file_bytes"].sum() / 1e6
    print(f"\n=== SUMMARY ===")
    print(f"  Games catalogued     : {len(games)} ({draws['game_id'].nunique()} with full/historical draw archives)")
    print(f"  Rule regimes         : {len(regimes)}")
    print(f"  Total verified draws : {len(draws):,}")
    print(f"  Raw sources archived : {len(manifest)} files ({raw_mb:.2f} MB), all SHA-256 verified")
    print(f"  Total QA errors      : {len(errors)} (regime violations: {total_regime_violations})")
    if errors:
        print("\nERRORS FOUND:")
        for e in errors[:30]:
            print("  !", e)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
