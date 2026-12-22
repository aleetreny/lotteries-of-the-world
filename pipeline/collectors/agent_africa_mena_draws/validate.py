"""Rigorous self-check & integrity validator for Agent 6 (agent_africa_mena_draws)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, DATA_STAGED, SCHEMAS, sha256_file

AGENT_SLUG = "agent_africa_mena_draws"
STAGED = DATA_STAGED / AGENT_SLUG
RAW = DATA_RAW / AGENT_SLUG

ENUMS = {
    ("countries", "has_national_lottery"): {"yes", "subnational_only", "regional_supranational", "prohibited", "historical_only", "none_known"},
    ("countries", "state_monopoly_model"): {"state_agency", "state_owned_corp", "single_concession", "multi_operator_licensed", "subnational_monopolies", "prohibited", "other", "unknown"},
    ("countries", "tax_regime_type"): {"tax_free", "flat_withholding", "threshold_withholding", "progressive_income", "mixed", "not_applicable", "unknown"},
    ("countries", "confidence_grade"): {"A", "B", "C"},
    ("operators", "status"): {"active", "defunct", "merged", "concession_transferred"},
    ("operators", "ownership_type"): {"state_agency", "state_owned_enterprise", "private_concession", "public_private_partnership", "charity_trust", "interstate_consortium", "other"},
    ("operator_financials", "source_type"): {"annual_report", "wla_compendium", "el_statistics", "us_census", "regulator_report", "ministry_finance", "academic", "other"},
    ("games", "mechanic_family"): {"matrix_draw", "matrix_plus_bonus", "passive_raffle_ticket", "digits_draw", "keno_style", "annuity_matrix", "regional_wheels", "hybrid"},
    ("games", "draw_mechanism"): {"mechanical_air_mix", "mechanical_gravity_pick", "golden_drum_bombos", "digital_rng", "mixed_historical", "unknown"},
    ("games", "status"): {"active", "retired", "rebranded"},
    ("games", "jackpot_structure"): {"pari_mutuel_rollover", "capped_rollover", "fixed_prize_table", "guaranteed_annuity", "hybrid"},
    ("historical_timeline", "category"): {"origin_foundation", "royal_charter_law", "cultural_tradition", "mechanic_innovation", "financial_milestone", "scandal_anomaly", "prohibition_reform", "supranational_launch", "modernization"},
    ("sources_manifest", "zenodo_tier"): {"open_public_domain", "open_cc", "public_facts_only", "needs_review"},
}


def main() -> int:
    errors: list[str] = []

    tables: dict[str, pd.DataFrame] = {}
    for tname, cols in SCHEMAS.items():
        p = STAGED / (f"{tname}.parquet" if tname == "draws" else f"{tname}.csv")
        if not p.exists():
            errors.append(f"Missing required staged table: {p}")
            continue
        df = pd.read_parquet(p) if tname == "draws" else pd.read_csv(p, keep_default_na=False)
        if list(df.columns) != cols:
            errors.append(f"[{tname}] column mismatch: got {list(df.columns)} != expected {cols}")
        tables[tname] = df

    # 1. Primary Key uniqueness
    pks = {
        "countries": ["iso2"],
        "operators": ["operator_id"],
        "operator_financials": ["operator_id", "fiscal_year"],
        "games": ["game_id"],
        "game_rule_regimes": ["regime_id"],
        "historical_timeline": ["event_id"],
        "draws": ["draw_id"],
        "sources_manifest": ["source_id"],
    }
    for tname, pk_cols in pks.items():
        df = tables[tname]
        dups = df.duplicated(subset=pk_cols).sum()
        if dups > 0:
            errors.append(f"[{tname}] {dups} duplicate PKs on {pk_cols}")

    # 2. Strict Enum validation
    for (tname, col), allowed in ENUMS.items():
        df = tables[tname]
        vals = set(str(v) for v in df[col].dropna() if str(v).strip() != "")
        bad = vals - allowed
        if bad:
            errors.append(f"[{tname}.{col}] invalid enum values: {bad}")

    # 3. Foreign Key validation
    c_iso = set(tables["countries"]["iso2"])
    op_ids = set(tables["operators"]["operator_id"])
    g_ids = set(tables["games"]["game_id"])
    src_ids = set(tables["sources_manifest"]["source_id"])

    if not set(tables["operators"]["iso2"]).issubset(c_iso):
        errors.append(f"operators.iso2 missing in countries: {set(tables['operators']['iso2']) - c_iso}")
    if not set(tables["operator_financials"]["operator_id"]).issubset(op_ids):
        errors.append(f"operator_financials.operator_id missing: {set(tables['operator_financials']['operator_id']) - op_ids}")
    if not set(tables["games"]["operator_id"]).issubset(op_ids):
        errors.append(f"games.operator_id missing: {set(tables['games']['operator_id']) - op_ids}")
    if not set(tables["game_rule_regimes"]["game_id"]).issubset(g_ids):
        errors.append(f"game_rule_regimes.game_id missing: {set(tables['game_rule_regimes']['game_id']) - g_ids}")
    if not set(tables["draws"]["game_id"]).issubset(g_ids):
        errors.append(f"draws.game_id missing in games: {set(tables['draws']['game_id']) - g_ids}")
    if not set(tables["draws"]["source_id"]).issubset(src_ids):
        errors.append(f"draws.source_id missing in sources_manifest: {set(tables['draws']['source_id']) - src_ids}")
    if not set(tables["draws"]["iso2"]).issubset(c_iso):
        errors.append(f"draws.iso2 missing in countries: {set(tables['draws']['iso2']) - c_iso}")

    # 4. SHA-256 verification for every manifest row
    total_raw_bytes = 0
    for _, r in tables["sources_manifest"].iterrows():
        p = REPO_ROOT / r["local_path"]
        if not p.exists():
            errors.append(f"Manifest file missing on disk: {r['local_path']}")
            continue
        actual_sha = sha256_file(p)
        actual_bytes = p.stat().st_size
        total_raw_bytes += actual_bytes
        if actual_sha != r["sha256"]:
            errors.append(f"SHA-256 mismatch for {r['source_id']}: {actual_sha} != {r['sha256']}")
        if int(r["file_bytes"]) != actual_bytes:
            errors.append(f"Byte size mismatch for {r['source_id']}: {actual_bytes} != {r['file_bytes']}")

    # 5. Regime-level draw validation on all draws!
    regimes_by_game: dict[str, list[dict]] = {}
    for _, r in tables["game_rule_regimes"].iterrows():
        regimes_by_game.setdefault(r["game_id"], []).append(r.to_dict())

    draws_df = tables["draws"]
    regime_unmatched = 0
    ball_violations: list[str] = []
    date_violations = 0
    for row in draws_df.itertuples(index=False):
        dt = str(row.draw_date)
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", dt) or dt > "2026-12-22" or int(dt[:4]) != int(row.draw_year):
            date_violations += 1
            continue
        regs = regimes_by_game.get(row.game_id, [])
        matched = [
            rg for rg in regs
            if rg["effective_from"] <= dt and (not rg["effective_to"] or dt <= rg["effective_to"])
        ]
        if len(matched) != 1:
            regime_unmatched += 1
            if len(ball_violations) < 10:
                ball_violations.append(f"Regime match count={len(matched)} for {row.draw_id} ({dt})")
            continue
        rg = matched[0]
        if rg["main_pick_k"] != "" and pd.notna(rg["main_pick_k"]):
            k_exp = int(float(rg["main_pick_k"]))
            min_v = int(float(rg["main_min_val"]))
            max_v = int(float(rg["main_max_val"]))
            nums = json.loads(row.main_numbers) if row.main_numbers else []
            if len(nums) != k_exp or len(set(nums)) != k_exp or min(nums) < min_v or max(nums) > max_v:
                if len(ball_violations) < 15:
                    ball_violations.append(f"Main ball violation {row.draw_id} ({rg['regime_id']}): {nums} expected k={k_exp} in [{min_v},{max_v}]")
            if row.bonus_numbers:
                bnums = json.loads(row.bonus_numbers)
                bmin = int(float(rg["bonus_min_val"])) if rg["bonus_min_val"] != "" else 1
                bmax = int(float(rg["bonus_max_val"])) if rg["bonus_max_val"] != "" else max_v
                bsame = str(rg["bonus_from_same_pool"]).lower() == "true"
                if min(bnums) < bmin or max(bnums) > bmax or (bsame and any(b in nums for b in bnums)):
                    if len(ball_violations) < 15:
                        ball_violations.append(f"Bonus ball violation {row.draw_id} ({rg['regime_id']}): bonus={bnums} main={nums} range=[{bmin},{bmax}] same={bsame}")
        else:
            # Passive ticket game
            if not row.ticket_number_str or not str(row.ticket_number_str).isdigit():
                if len(ball_violations) < 15:
                    ball_violations.append(f"Invalid passive ticket {row.draw_id}: {row.ticket_number_str!r}")

    if date_violations:
        errors.append(f"{date_violations} draws with invalid date/year")
    if regime_unmatched:
        errors.append(f"{regime_unmatched} draws failed unique regime assignment")
    if ball_violations:
        errors.append(f"Ball/regime violations ({len(ball_violations)} shown): " + " ; ".join(ball_violations[:8]))

    # 6. Famous anomaly spot-checks!
    sa_pb_2020 = draws_df[(draws_df["game_id"] == "za_powerball") & (draws_df["draw_date"] == "2020-12-01")]
    if len(sa_pb_2020) != 1 or sa_pb_2020.iloc[0]["main_numbers"] != "[5,6,7,8,9]" or sa_pb_2020.iloc[0]["bonus_numbers"] != "[10]":
        errors.append(f"Spot check failed for SA PowerBall 2020-12-01: {sa_pb_2020.to_dict(orient='records')}")

    print(f"=== VALIDATION SUMMARY ({AGENT_SLUG}) ===")
    print(f"  Raw archive bytes verified (SHA-256): {total_raw_bytes:,} B ({total_raw_bytes/(1024*1024):.2f} MB) across {len(tables['sources_manifest'])} files")
    print(f"  Total draws validated against exact regimes: {len(draws_df):,}")
    print(f"  Countries audited: {len(tables['countries'])} (prohibited={(tables['countries']['has_national_lottery']=='prohibited').sum()}, active_yes={(tables['countries']['has_national_lottery']=='yes').sum()})")
    print(f"  SA PowerBall 2020-12-01 spot-check: {sa_pb_2020.iloc[0]['main_numbers']} + PB {sa_pb_2020.iloc[0]['bonus_numbers']} (drawn order: {sa_pb_2020.iloc[0]['main_numbers_drawn_order']})")
    if errors:
        print("\n!!! ERRORS FOUND !!!")
        for e in errors:
            print("  -", e)
        return 1
    print("\nALL CHECKS PASSED WITH ZERO ERRORS!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
