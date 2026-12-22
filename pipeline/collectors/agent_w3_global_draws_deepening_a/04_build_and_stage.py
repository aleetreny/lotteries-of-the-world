"""Build, empirically validate, deduplicate, and stage ALL Wave 3 Americas Deepening A tables.

Emits exclusively inside data/staged/agent_w3_global_draws_deepening_a/:
- draws.parquet (as_parquet=True, strictly QA audited: 0 duplicates, 0 unintended Wave-1/2 collisions,
  100% valid YYYY-MM-DD, 100% regime-matched & ball-range validated!)
- games.csv (canonical operator_ids from data/curated/operators.csv, 0 collisions vs curated games.csv)
- game_rule_regimes.csv (0 collisions vs curated game_rule_regimes.csv)
- sources_manifest.csv (100% SHA-256 verified across every raw file on disk!)
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.collectors.agent_w3_global_draws_deepening_a.metadata_ca_tx_latam import (
    build_tx_and_ca_games,
    build_tx_ca_latam_regimes,
)
from pipeline.collectors.agent_w3_global_draws_deepening_a.metadata_us import (
    build_us_lc_games,
    build_us_lc_regimes,
)
from pipeline.schema import (
    DATA_CURATED,
    DATA_RAW,
    build_source_entry,
    json_int_list,
    make_draw_id,
    sha256_file,
    write_staged_table,
)

AGENT_SLUG = "agent_w3_global_draws_deepening_a"
RAW_ROOT = DATA_RAW / AGENT_SLUG
RAW_TX = RAW_ROOT / "tx_official"
RAW_CA = RAW_ROOT / "canada_lottizen"
RAW_LC = RAW_ROOT / "us_lc"
RAW_LAT = RAW_ROOT / "latam"


def mk_row(
    game_id: str,
    iso2: str,
    draw_date: str,
    seq: int | str = 1,
    draw_number: str = "",
    main: list[int] | None = None,
    drawn_order: list[int] | None = None,
    bonus: list[int] | None = None,
    ticket_str: str = "",
    extra: dict[str, Any] | None = None,
    jackpot: float | None = None,
    ccy: str = "",
    winners: int | None = None,
    total_pool: float | None = None,
    source_id: str = "",
    sort_main: bool = True,
) -> dict[str, Any]:
    return {
        "draw_id": make_draw_id(game_id, draw_date, seq),
        "game_id": game_id,
        "iso2": iso2,
        "draw_date": draw_date,
        "draw_year": int(draw_date[:4]),
        "draw_number": str(draw_number) if draw_number not in (None, "") else "",
        "main_numbers": json_int_list(main, sort=sort_main) if main else "",
        "main_numbers_drawn_order": json_int_list(drawn_order, sort=False) if drawn_order else "",
        "bonus_numbers": json_int_list(bonus, sort=False) if bonus else "",
        "ticket_number_str": ticket_str,
        "extra_label": json.dumps(extra, separators=(",", ":"), ensure_ascii=False) if extra else "",
        "jackpot_local": float(jackpot) if jackpot is not None and jackpot > 0 else None,
        "jackpot_currency": ccy if (jackpot is not None and jackpot > 0 and ccy) else "",
        "jackpot_winners": int(winners) if winners is not None else None,
        "total_prize_pool_local": float(total_pool) if total_pool is not None and total_pool > 0 else None,
        "source_id": source_id,
    }


def parse_texas_official() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 1. All or Nothing (12/24, 4 sessions)
    for sess in ("morning", "day", "evening", "night"):
        sid = f"w3a_tx_aon_{sess}"
        p = RAW_TX / f"tx_allornothing_{sess}.csv"
        seen = set()
        with p.open(encoding="utf-8", errors="ignore") as f:
            for r in csv.reader(f):
                if len(r) < 16:
                    continue
                try:
                    mo, dy, yr = int(r[1]), int(r[2]), int(r[3])
                    nums = [int(x) for x in r[4:16]]
                except ValueError:
                    continue
                iso = f"{yr:04d}-{mo:02d}-{dy:02d}"
                if iso in seen or len(set(nums)) != 12 or min(nums) < 1 or max(nums) > 24:
                    continue
                seen.add(iso)
                rows.append(
                    mk_row(
                        "us_tx_all_or_nothing", "US", iso, seq=sess,
                        main=nums, drawn_order=nums, extra={"session": sess}, source_id=sid,
                    )
                )

    # 2. Texas Pick 3 (3-digit, 4 sessions) & Daily 4 (4-digit, 4 sessions)
    for prefix, gid, k, sid_pref in [
        ("tx_pick3", "us_tx_pick_3", 3, "w3a_tx_pick3"),
        ("tx_daily4", "us_tx_daily_4", 4, "w3a_tx_daily4"),
    ]:
        for sess in ("morning", "day", "evening", "night"):
            sid = f"{sid_pref}_{sess}"
            p = RAW_TX / f"{prefix}_{sess}.csv"
            seen = set()
            with p.open(encoding="utf-8", errors="ignore") as f:
                for r in csv.reader(f):
                    if len(r) < 4 + k:
                        continue
                    try:
                        mo, dy, yr = int(r[1]), int(r[2]), int(r[3])
                        digs = [int(x) for x in r[4 : 4 + k]]
                    except ValueError:
                        continue
                    iso = f"{yr:04d}-{mo:02d}-{dy:02d}"
                    if iso in seen or min(digs) < 0 or max(digs) > 9:
                        continue
                    seen.add(iso)
                    extra: dict[str, Any] = {"session": sess}
                    # Columns after digits are optional Sum It Up & Fireball
                    if len(r) > 4 + k and r[4 + k].strip().isdigit():
                        extra["sum_it_up"] = int(r[4 + k].strip())
                    if len(r) > 5 + k and r[5 + k].strip().isdigit():
                        extra["fireball"] = int(r[5 + k].strip())
                    rows.append(
                        mk_row(
                            gid, "US", iso, seq=sess, main=digs, drawn_order=digs,
                            ticket_str="".join(str(d) for d in digs), extra=extra,
                            source_id=sid, sort_main=False,
                        )
                    )
    return rows


def parse_canada_lottizen() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # (filename, game_id, source_id, seq_val, is_digits, has_bonus, sort_main)
    specs: list[tuple[str, str, str, str, bool, bool, bool]] = [
        ("banco_draws.csv", "ca_quebec_banco", "w3a_ca_banco", "1", False, False, True),
        ("bc_extra_draws.csv", "ca_bc_extra", "w3a_ca_bc_extra", "1", False, False, True),
        ("bucko_draws.csv", "ca_atlantic_bucko", "w3a_ca_bucko", "1", False, False, True),
        ("daily_keno_draws.csv", "ca_ontario_daily_keno", "w3a_ca_on_daily_keno_eve", "evening", False, False, True),
        ("daily_keno_midday_draws.csv", "ca_ontario_daily_keno", "w3a_ca_on_daily_keno_mid", "midday", False, False, True),
        ("encore_draws.csv", "ca_ontario_encore", "w3a_ca_on_encore_eve", "evening", True, False, False),
        ("encore_midday_draws.csv", "ca_ontario_encore", "w3a_ca_on_encore_mid", "midday", True, False, False),
        ("hit_or_miss_draws.csv", "ca_ontario_hit_or_miss", "w3a_ca_on_hit_or_miss", "1", False, False, True),
        ("keno_atlantic_draws.csv", "ca_atlantic_keno", "w3a_ca_alc_keno", "1", False, False, True),
        ("la_mini_draws.csv", "ca_quebec_la_mini", "w3a_ca_qc_la_mini", "1", True, False, False),
        ("lightning_lotto_draws.csv", "ca_ontario_lightning_lotto", "w3a_ca_on_lightning_lotto", "1", False, True, True),
        ("lotto_4_draws.csv", "ca_atlantic_lotto_4", "w3a_ca_alc_lotto_4", "1", True, False, False),
        ("megadice_draws.csv", "ca_ontario_megadice", "w3a_ca_on_megadice", "1", False, True, True),
        ("pick_2_draws.csv", "ca_ontario_pick_2", "w3a_ca_on_pick2_eve", "evening", True, False, False),
        ("pick_2_midday_draws.csv", "ca_ontario_pick_2", "w3a_ca_on_pick2_mid", "midday", True, False, False),
        ("pick_3_draws.csv", "ca_ontario_pick_3", "w3a_ca_on_pick3_eve", "evening", True, False, False),
        ("pick_3_midday_draws.csv", "ca_ontario_pick_3", "w3a_ca_on_pick3_mid", "midday", True, False, False),
        ("pick_4_draws.csv", "ca_ontario_pick_4", "w3a_ca_on_pick4_eve", "evening", True, False, False),
        ("pick_4_midday_draws.csv", "ca_ontario_pick_4", "w3a_ca_on_pick4_mid", "midday", True, False, False),
        ("powerbucks_draws.csv", "ca_ontario_powerbucks", "w3a_ca_on_powerbucks", "1", False, False, True),
        ("quebec_extra_draws.csv", "ca_quebec_extra", "w3a_ca_qc_extra", "1", True, False, False),
        ("quebec_max_draws.csv", "ca_quebec_max", "w3a_ca_qc_max", "1", False, True, True),
        ("quotidienne_2_draws.csv", "ca_quebec_quotidienne_2", "w3a_ca_qc_quot2", "1", True, False, False),
        ("quotidienne_3_draws.csv", "ca_quebec_quotidienne_3", "w3a_ca_qc_quot3", "1", True, False, False),
        ("quotidienne_4_draws.csv", "ca_quebec_quotidienne_4", "w3a_ca_qc_quot4", "1", True, False, False),
        ("salsa_bingo_draws.csv", "ca_atlantic_salsa_bingo", "w3a_ca_alc_salsa_bingo", "1", False, False, True),
        ("tag_draws.csv", "ca_atlantic_tag", "w3a_ca_alc_tag", "1", True, False, False),
        ("tout_ou_rien_draws.csv", "ca_quebec_tout_ou_rien", "w3a_ca_qc_tout_ou_rien", "1", False, False, True),
        ("triplex_draws.csv", "ca_quebec_triplex", "w3a_ca_qc_triplex", "1", False, False, True),
        ("western_extra_draws.csv", "ca_western_extra", "w3a_ca_wclc_extra", "1", True, False, False),
        ("western_lightning_lotto_draws.csv", "ca_western_lightning_lotto", "w3a_ca_wclc_lightning_lotto", "1", False, True, True),
        ("western_max_draws.csv", "ca_western_max", "w3a_ca_wclc_max", "1", False, True, True),
        ("western_pick_2_draws.csv", "ca_western_pick_2", "w3a_ca_wclc_pick2", "1", True, False, False),
        ("western_pick_3_draws.csv", "ca_western_pick_3", "w3a_ca_wclc_pick3", "1", True, False, False),
        ("western_pick_4_draws.csv", "ca_western_pick_4", "w3a_ca_wclc_pick4", "1", True, False, False),
    ]

    for fname, gid, sid, seq_val, is_digits, has_bonus, sort_main in specs:
        p = RAW_CA / fname
        seen = set()
        with p.open(encoding="utf-8") as f:
            rdr = csv.DictReader(f)
            n_cols = [c for c in (rdr.fieldnames or []) if c.startswith("n") and c[1:].isdigit()]
            n_cols.sort(key=lambda c: int(c[1:]))
            for r in rdr:
                iso = (r.get("draw_date") or "").strip()
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", iso) or iso in seen:
                    continue
                vals = [int(r[c].strip()) for c in n_cols if (r.get(c) or "").strip().isdigit()]
                if not vals:
                    continue
                bonus = []
                if has_bonus and (r.get("bonus") or "").strip().isdigit():
                    bonus = [int(r["bonus"].strip())]
                seen.add(iso)
                extra = {"session": seq_val} if seq_val in ("evening", "midday") else None
                rows.append(
                    mk_row(
                        gid, "CA", iso, seq=seq_val, main=vals,
                        drawn_order=(vals if is_digits else None),
                        bonus=(bonus or None),
                        ticket_str=("".join(str(d) for d in vals) if is_digits else ""),
                        extra=extra, source_id=sid, sort_main=sort_main,
                    )
                )
    return rows


def parse_us_lc(existing_draw_ids: set[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 1. Digits games: (filename, game_id, source_id, seq_val, k)
    digit_specs = [
        ("pa_pick4_evening.json", "us_pa_pick_4", "w3a_pa_pick4_eve", "evening", 4),
        ("pa_pick4_midday.json", "us_pa_pick_4", "w3a_pa_pick4_mid", "midday", 4),
        ("pa_pick3_midday.json", "us_pa_pick_3", "w3a_pa_pick3_mid", "midday", 3),
        ("pa_pick5_evening.json", "us_pa_pick_5", "w3a_pa_pick5_eve", "evening", 5),
        ("pa_pick5_midday.json", "us_pa_pick_5", "w3a_pa_pick5_mid", "midday", 5),
        ("pa_pick2_evening.json", "us_pa_pick_2", "w3a_pa_pick2_eve", "evening", 2),
        ("pa_pick2_midday.json", "us_pa_pick_2", "w3a_pa_pick2_mid", "midday", 2),
        ("ca_daily3_evening.json", "us_ca_daily_3", "w3a_ca_daily3_eve", "evening", 3),
        ("ca_daily3_midday.json", "us_ca_daily_3", "w3a_ca_daily3_mid", "midday", 3),
        ("ca_daily4.json", "us_ca_daily_4", "w3a_ca_daily4", "1", 4),
        ("ga_cash3_evening.json", "us_ga_cash_3", "w3a_ga_cash3_eve", "evening", 3),
        ("ga_cash3_midday.json", "us_ga_cash_3", "w3a_ga_cash3_mid", "midday", 3),
        ("ga_cash3_night.json", "us_ga_cash_3", "w3a_ga_cash3_ngt", "night", 3),
        ("ga_cash4_evening.json", "us_ga_cash_4", "w3a_ga_cash4_eve", "evening", 4),
        ("ga_cash4_midday.json", "us_ga_cash_4", "w3a_ga_cash4_mid", "midday", 4),
        ("ga_cash4_night.json", "us_ga_cash_4", "w3a_ga_cash4_ngt", "night", 4),
        ("md_pick3_evening.json", "us_md_pick_3", "w3a_md_pick3_eve", "evening", 3),
        ("md_pick4_evening.json", "us_md_pick_4", "w3a_md_pick4_eve", "evening", 4),
        ("in_daily3_evening.json", "us_in_daily_3", "w3a_in_daily3_eve", "evening", 3),
        ("in_daily4_evening.json", "us_in_daily_4", "w3a_in_daily4_eve", "evening", 4),
        ("mn_pick3.json", "us_mn_pick_3", "w3a_mn_pick3", "1", 3),
        ("oh_pick3_evening.json", "us_oh_pick_3", "w3a_oh_pick3_eve", "evening", 3),
        ("oh_pick3_midday.json", "us_oh_pick_3", "w3a_oh_pick3_mid", "midday", 3),
        ("oh_pick4_evening.json", "us_oh_pick_4", "w3a_oh_pick4_eve", "evening", 4),
        ("oh_pick4_midday.json", "us_oh_pick_4", "w3a_oh_pick4_mid", "midday", 4),
        ("il_pick3_evening.json", "us_il_pick_3", "w3a_il_pick3_eve", "evening", 3),
        ("il_pick4_evening.json", "us_il_pick_4", "w3a_il_pick4_eve", "evening", 4),
        ("nj_pick3_evening.json", "us_nj_pick_3", "w3a_nj_pick3_eve", "evening", 3),
        ("nj_pick4_evening.json", "us_nj_pick_4", "w3a_nj_pick4_eve", "evening", 4),
    ]
    for fname, gid, sid, seq_val, k in digit_specs:
        seen = set()
        for r in json.loads((RAW_LC / fname).read_text(encoding="utf-8"))["draws"]:
            iso = r["draw_date"]
            digs = [int(x) for x in r["main"][:k]]
            if len(digs) != k or min(digs) < 0 or max(digs) > 9 or iso in seen:
                continue
            did = make_draw_id(gid, iso, seq_val)
            if did in existing_draw_ids:
                continue
            seen.add(iso)
            extra = {"session": seq_val} if seq_val != "1" else None
            rows.append(
                mk_row(
                    gid, "US", iso, seq=seq_val, main=digs, drawn_order=digs,
                    ticket_str="".join(str(d) for d in digs), extra=extra,
                    source_id=sid, sort_main=False,
                )
            )

    # 2. Matrix games: (filename, game_id, source_id, seq_val, k, min_b, max_b, slice_first_k)
    # Note: slice_first_k=True ONLY for in_hoosier_lotto where LotteryCorner appends +PLUS 6 balls onto main[:12]
    matrix_specs = [
        ("pa_treasure_hunt.json", "us_pa_treasure_hunt", "w3a_pa_treasure_hunt", "1", 5, 1, 30, False),
        ("ga_jumbo_bucks_lotto.json", "us_ga_jumbo_bucks_lotto", "w3a_ga_jumbo_bucks", "1", 6, 1, 47, False),
        ("md_multi_match.json", "us_md_multi_match", "w3a_md_multi_match", "1", 6, 1, 43, False),
        ("md_bonus_match_5.json", "us_md_bonus_match_5", "w3a_md_bonus_match_5", "1", 5, 1, 39, False),
        ("in_hoosier_lotto.json", "us_in_hoosier_lotto", "w3a_in_hoosier_lotto", "1", 6, 1, 48, True),
        ("in_cash5.json", "us_in_cash_5", "w3a_in_cash5", "1", 5, 1, 45, False),
        ("mo_lotto.json", "us_mo_lotto", "w3a_mo_lotto", "1", 6, 1, 44, False),
        ("mo_show_me_cash.json", "us_mo_show_me_cash", "w3a_mo_show_me_cash", "1", 5, 1, 39, False),
        ("or_megabucks.json", "us_or_megabucks", "w3a_or_megabucks", "1", 6, 1, 48, False),
        ("or_win_for_life.json", "us_or_win_for_life", "w3a_or_win_for_life", "1", 4, 1, 77, False),
        ("wi_megabucks.json", "us_wi_megabucks", "w3a_wi_megabucks", "1", 6, 1, 49, False),
        ("wi_badger5.json", "us_wi_badger_5", "w3a_wi_badger5", "1", 5, 1, 31, False),
        ("wi_supercash.json", "us_wi_supercash", "w3a_wi_supercash", "1", 6, 1, 39, False),
        ("wi_aon_evening.json", "us_wi_all_or_nothing", "w3a_wi_aon_eve", "evening", 11, 1, 22, False),
        ("wi_aon_midday.json", "us_wi_all_or_nothing", "w3a_wi_aon_mid", "midday", 11, 1, 22, False),
        ("mn_gopher5.json", "us_mn_gopher_5", "w3a_mn_gopher5", "1", 5, 1, 47, False),
        ("mn_northstar_cash.json", "us_mn_northstar_cash", "w3a_mn_northstar", "1", 5, 1, 34, False),
        ("az_the_pick.json", "us_az_the_pick", "w3a_az_the_pick", "1", 6, 1, 44, False),
        ("az_fantasy5.json", "us_az_fantasy_5", "w3a_az_fantasy5", "1", 5, 1, 41, False),
        ("az_triple_twist.json", "us_az_triple_twist", "w3a_az_triple_twist", "1", 6, 1, 42, False),
        ("ct_lotto.json", "us_ct_lotto", "w3a_ct_lotto", "1", 6, 1, 44, False),
        ("ct_cash5.json", "us_ct_cash_5", "w3a_ct_cash5", "1", 5, 1, 35, False),
        ("il_lucky_day_evening.json", "us_il_lucky_day_lotto", "w3a_il_lucky_day_eve", "evening", 5, 1, 45, False),
        ("il_lucky_day_midday.json", "us_il_lucky_day_lotto", "w3a_il_lucky_day_mid", "midday", 5, 1, 45, False),
        ("co_cash5.json", "us_co_cash_5", "w3a_co_cash5", "1", 5, 1, 32, False),
        ("la_lotto.json", "us_la_lotto", "w3a_la_lotto", "1", 6, 1, 44, False),
        ("la_easy5.json", "us_la_easy_5", "w3a_la_easy5", "1", 5, 1, 37, False),
        ("ky_cash_ball.json", "us_ky_cash_ball", "w3a_ky_cash_ball", "1", 4, 1, 35, False),
        ("sc_palmetto_cash5.json", "us_sc_palmetto_cash_5", "w3a_sc_palmetto_cash5", "1", 5, 1, 42, False),
        ("de_multi_win_lotto.json", "us_de_multi_win_lotto", "w3a_de_multi_win_lotto", "1", 6, 1, 35, False),
    ]
    for fname, gid, sid, seq_val, k, min_b, max_b, slice_k in matrix_specs:
        seen = set()
        for r in json.loads((RAW_LC / fname).read_text(encoding="utf-8"))["draws"]:
            iso = r["draw_date"]
            raw_main = [int(x) for x in r["main"]]
            if slice_k and len(raw_main) >= k:
                nums = raw_main[:k]
            else:
                nums = raw_main
            if len(nums) != k or len(set(nums)) != k or min(nums) < min_b or max(nums) > max_b or iso in seen:
                continue
            seen.add(iso)
            extra = {"session": seq_val} if seq_val != "1" else None
            rows.append(mk_row(gid, "US", iso, seq=seq_val, main=nums, extra=extra, source_id=sid))

    return rows


def parse_latam_deep(existing_curated_dates: set[tuple[str, str]], cur_baloto_df: pd.DataFrame) -> tuple[list[dict[str, Any]], int]:
    rows: list[dict[str, Any]] = []

    # 1. Chile Kino (alexdechile/kina: 2006-01-08 to 2026-12-20; emit ONLY dates missing from Wave-2 curated!)
    seen_cl = set()
    for d in json.loads((RAW_LAT / "cl_kino_draws_2006_2026.json").read_text(encoding="utf-8")):
        iso = d["fecha"]
        nums = [int(x) for x in d["nums"]]
        if ("cl_kino", iso) in existing_curated_dates or iso in seen_cl:
            continue
        if len(nums) != 14 or len(set(nums)) != 14 or min(nums) < 1 or max(nums) > 25:
            continue
        seen_cl.add(iso)
        rows.append(mk_row("cl_kino", "CL", iso, seq=1, draw_number=str(d["sorteo"]), main=nums, source_id="w3a_cl_kino_kina_gh"))

    # 2. Peru Kábala (LotteryExtreme 1997-2024 + LotteryGuru 2026 -> fills ZERO-draw pe_kabala!)
    seen_pk = set()
    with gzip.open(RAW_LAT / "pe_kabala_le_1997_2023.json.gz", "rt", encoding="utf-8") as f:
        for d in json.load(f)["draws"]:
            iso = d["draw_date"]
            nums = [int(x) for x in d["main"]]
            if iso in seen_pk or len(nums) != 6 or len(set(nums)) != 6 or min(nums) < 1 or max(nums) > 40:
                continue
            seen_pk.add(iso)
            rows.append(mk_row("pe_kabala", "PE", iso, seq=1, main=nums, source_id="w3a_pe_kabala_le"))
    for d in json.loads((RAW_LAT / "pe_kabala_lg.json").read_text(encoding="utf-8"))["draws"]:
        iso = d["draw_date"]
        nums = [int(x) for x in d["nums"][:6]]
        if iso in seen_pk or len(nums) != 6 or len(set(nums)) != 6 or min(nums) < 1 or max(nums) > 40:
            continue
        seen_pk.add(iso)
        rows.append(mk_row("pe_kabala", "PE", iso, seq=1, main=nums, source_id="w3a_pe_kabala_lg"))

    # 3. Peru Gana Diario (LotteryExtreme 2004-2024 -> fills ZERO-draw pe_gana_diario!)
    seen_gd = set()
    with gzip.open(RAW_LAT / "pe_ganadiario_le_2004_2023.json.gz", "rt", encoding="utf-8") as f:
        for d in json.load(f)["draws"]:
            iso = d["draw_date"]
            nums = [int(x) for x in d["main"]]
            if iso in seen_gd or len(nums) != 5 or len(set(nums)) != 5 or min(nums) < 1 or max(nums) > 35:
                continue
            seen_gd.add(iso)
            rows.append(mk_row("pe_gana_diario", "PE", iso, seq=1, draw_number=str(d.get("draw_number") or ""), main=nums, source_id="w3a_pe_ganadiario_le"))

    # 4. Argentina Loto Plus (2017-2024 pre-2025 fill across r01 6/42+2 & r02 6/46+1!)
    seen_arl = set()
    with gzip.open(RAW_LAT / "ar_loto_plus_2017_2024.json.gz", "rt", encoding="utf-8") as f:
        for d in json.load(f)["draws"]:
            iso = d["draw_date"]
            if ("ar_loto_plus", iso) in existing_curated_dates:
                continue
            max_ok = 41 if iso <= "2022-10-21" else 45
            sn = str(d["sorteo"])
            for mod, mdata in d["modalities"].items():
                nums = [int(x) for x in mdata["main"]]
                bonus = [int(x) for x in mdata.get("bonus", [])]
                if len(nums) != 6 or len(set(nums)) != 6 or min(nums) < 0 or max(nums) > max_ok:
                    continue
                if bonus and (min(bonus) < 0 or max(bonus) > 9):
                    continue
                seq_key = mod.lower().replace(" ", "_")
                if (iso, seq_key) in seen_arl:
                    continue
                seen_arl.add((iso, seq_key))
                rows.append(
                    mk_row(
                        "ar_loto_plus", "AR", iso, seq=seq_key, draw_number=sn,
                        main=nums, bonus=(bonus or None), extra={"modality": mod},
                        source_id="w3a_ar_loto_plus_2017_2024",
                    )
                )

    # 5. Argentina Brinco (2021-2024 pre-2025 fill WITH official ARS jackpots & winner counts!)
    seen_arb = set()
    for d in json.loads((RAW_LAT / "ar_brinco_2021_2024.json").read_text(encoding="utf-8"))["draws"]:
        iso = d["draw_date"]
        nums = [int(x) for x in d["main"]]
        if ("ar_brinco", iso) in existing_curated_dates or iso in seen_arb:
            continue
        if len(nums) != 6 or len(set(nums)) != 6 or min(nums) < 0 or max(nums) > 39:
            continue
        seen_arb.add(iso)
        rows.append(
            mk_row(
                "ar_brinco", "AR", iso, seq=1, draw_number=str(d["sorteo"]),
                main=nums, jackpot=d.get("jackpot_local"), ccy="ARS",
                winners=d.get("jackpot_winners"), source_id="w3a_ar_brinco_2021_2024",
            )
        )

    # 6. Colombia Baloto & Baloto Revancha Official Jackpots, Top-Tier Winners & Total Prize Pools (2021-2026)
    # Emits exact matching draw_id so pipeline/transform/build_database.py coalesces jackpot/winner fields cleanly!
    cur_lookup = {
        (r["game_id"], r["draw_date"]): r
        for r in cur_baloto_df.to_dict(orient="records")
    }
    n_enriched = 0
    for fn, gid, sid in [
        ("co_baloto_official_jackpots_2022_2026.json.gz", "co_baloto", "w3a_co_baloto_official"),
        ("co_baloto_revancha_official_jackpots_2022_2026.json.gz", "co_baloto_revancha", "w3a_co_revancha_official"),
    ]:
        with gzip.open(RAW_LAT / fn, "rt", encoding="utf-8") as f:
            recs = json.load(f)["draws"]
        seen_co = set()
        for r in recs:
            iso = r["draw_date"]
            if iso in seen_co:
                continue
            main_b = [int(x) for x in r.get("main", [])]
            bonus_b = [int(x) for x in r.get("bonus", [])]
            # Strictly verify exact match with curated row when enriching (draw_date + draw_number!)
            base = cur_lookup.get((gid, iso))
            if base is None:
                continue
            if str(base.get("draw_number") or "").strip() and str(base["draw_number"]).strip() != str(r["sorteo"]):
                continue
            if len(main_b) == 5 and len(bonus_b) == 1:
                if json_int_list(main_b, sort=True) != str(base["main_numbers"]).strip():
                    continue
            else:
                # Official detail page had exact sorteo + date + jackpot/winners/total_pool; reuse verified curated balls
                main_b = json.loads(str(base["main_numbers"]))
                bonus_b = json.loads(str(base["bonus_numbers"]))
            n_enriched += 1
            seen_co.add(iso)
            rows.append(
                mk_row(
                    gid, "CO", iso, seq=1, draw_number=str(r["sorteo"]),
                    main=main_b, bonus=bonus_b,
                    jackpot=r.get("jackpot_local"), ccy="COP",
                    winners=r.get("jackpot_winners"),
                    total_pool=r.get("total_prize_pool_local"),
                    source_id=sid,
                )
            )

    return rows, n_enriched


def build_sources_manifest_rows(draws_df: pd.DataFrame) -> list[dict[str, Any]]:
    counts_by_sid = Counter(draws_df["source_id"])
    manifest: list[dict[str, Any]] = []
    for reg_file in [
        RAW_ROOT / "_registry_tx_canada.json",
        RAW_ROOT / "_registry_us_lc.json",
        RAW_ROOT / "_registry_latam_deep.json",
    ]:
        if not reg_file.exists():
            continue
        for entry in json.loads(reg_file.read_text(encoding="utf-8")):
            p = REPO_ROOT / entry["local_path"]
            if not p.exists():
                continue
            sid = entry["source_id"]
            manifest.append(
                build_source_entry(
                    source_id=sid,
                    agent_slug=AGENT_SLUG,
                    title=entry["title"],
                    url=entry["url"],
                    local_path=p,
                    license_or_terms=entry["license_or_terms"],
                    zenodo_tier=entry["zenodo_tier"],
                    record_count=counts_by_sid.get(sid, 0),
                    notes=entry.get("notes", ""),
                )
            )
    return manifest


def validate_everything(
    draws_df: pd.DataFrame,
    games_df: pd.DataFrame,
    regimes_df: pd.DataFrame,
    manifest_df: pd.DataFrame,
    existing_draw_ids: set[str],
    n_expected_enrichments: int,
) -> dict[str, Any]:
    print("\n=== RUNNING IRONCLAD 8-POINT SELF-AUDIT ===", flush=True)

    # 1. Zero internal duplicate draw_ids
    dup_ids = int(draws_df["draw_id"].duplicated().sum())
    assert dup_ids == 0, f"Found {dup_ids} internal duplicate draw_ids!"

    # 2. Zero unintended Wave-1/Wave-2 collisions
    overlaps = draws_df[draws_df["draw_id"].isin(existing_draw_ids)]
    unintended = overlaps[~overlaps["game_id"].isin(["co_baloto", "co_baloto_revancha"])]
    assert len(unintended) == 0, f"Found {len(unintended)} unintended Wave-1/2 collisions: {unintended['game_id'].value_counts().to_dict()}"
    assert len(overlaps) == n_expected_enrichments, f"Expected {n_expected_enrichments} Baloto enrichment rows, got {len(overlaps)}"

    # 3. 100% valid YYYY-MM-DD dates
    bad_dates = ~draws_df["draw_date"].astype(str).str.fullmatch(r"\d{4}-\d{2}-\d{2}")
    assert int(bad_dates.sum()) == 0, f"Found {int(bad_dates.sum())} invalid draw_date strings!"
    min_d, max_d = draws_df["draw_date"].min(), draws_df["draw_date"].max()
    assert min_d >= "1976-01-01" and max_d <= "2026-12-31", f"Out-of-bounds date span {min_d}..{max_d}"

    # 4. Canonical operator_id & game_id / regime_id non-collision checks
    cur_ops = set(pd.read_csv(DATA_CURATED / "operators.csv")["operator_id"])
    cur_games = pd.read_csv(DATA_CURATED / "games.csv")
    cur_regs = pd.read_csv(DATA_CURATED / "game_rule_regimes.csv")

    bad_ops = set(games_df["operator_id"]) - cur_ops
    assert not bad_ops, f"Non-canonical operator_ids: {bad_ops}"

    dup_games = set(games_df["game_id"]) & set(cur_games["game_id"])
    assert not dup_games, f"Duplicate game_ids colliding with curated games.csv: {dup_games}"

    dup_regs = set(regimes_df["regime_id"]) & set(cur_regs["regime_id"])
    assert not dup_regs, f"Duplicate regime_ids colliding with curated game_rule_regimes.csv: {dup_regs}"

    all_games_df = pd.concat([cur_games[["game_id", "mechanic_family"]], games_df[["game_id", "mechanic_family"]]], ignore_index=True)
    mech_by_game = dict(zip(all_games_df["game_id"], all_games_df["mechanic_family"]))
    orphan_games = set(draws_df["game_id"]) - set(mech_by_game.keys())
    assert not orphan_games, f"Orphan draw game_ids: {orphan_games}"

    # 5. 100% regime assignment & exact ball-range validation across EVERY SINGLE DRAW!
    all_regs = pd.concat([cur_regs, regimes_df], ignore_index=True)
    reg_by_game: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in all_regs.to_dict(orient="records"):
        reg_by_game[r["game_id"]].append(r)
    for gid in reg_by_game:
        reg_by_game[gid].sort(key=lambda x: str(x["effective_from"] or "0001-01-01"))

    unassigned = 0
    range_violations = 0
    bad_examples: list[str] = []

    # Fast per-game regime validation (avoids slow per-row json.loads overhead while checking 100% of rows!)
    for gid, grp in draws_df.groupby("game_id", sort=False):
        regs = reg_by_game.get(gid, [])
        is_digits = mech_by_game.get(gid) == "digits_draw"
        parsed_regs = []
        for reg in regs:
            s = str(reg["effective_from"] or "0001-01-01").strip()
            e = str(reg["effective_to"] or "").strip()
            if e == "" or e.lower() == "nan":
                e = "9999-12-31"
            parsed_regs.append((
                s, e, reg["regime_id"], int(reg["main_pick_k"]), int(reg["main_min_val"]), int(reg["main_max_val"]),
                int(reg["bonus_min_val"]) if pd.notna(reg.get("bonus_min_val")) else None,
                int(reg["bonus_max_val"]) if pd.notna(reg.get("bonus_max_val")) else None,
                reg.get("bonus_from_same_pool") is True,
            ))
        for d, m_str, b_str in zip(grp["draw_date"], grp["main_numbers"], grp["bonus_numbers"]):
            matched = None
            for pr in parsed_regs:
                if pr[0] <= d <= pr[1]:
                    matched = pr
                    break
            if matched is None:
                unassigned += 1
                if len(bad_examples) < 10:
                    bad_examples.append(f"UNASSIGNED {gid} {d}")
                continue
            _, _, rid, exp_k, mn_v, mx_v, b_mn, b_mx, same_p = matched
            main = [int(x) for x in m_str[1:-1].split(",")] if m_str else []
            if len(main) != exp_k or min(main) < mn_v or max(main) > mx_v:
                range_violations += 1
                if len(bad_examples) < 10:
                    bad_examples.append(f"MAIN_RANGE {gid} {d} {rid} main={main} exp=({exp_k},[{mn_v}..{mx_v}])")
                continue
            if (not is_digits) and len(set(main)) != exp_k:
                range_violations += 1
                if len(bad_examples) < 10:
                    bad_examples.append(f"DUP_BALL {gid} {d} main={main}")
                continue
            if b_str:
                bonus = [int(x) for x in b_str[1:-1].split(",")]
                if b_mn is None or b_mx is None or min(bonus) < b_mn or max(bonus) > b_mx:
                    range_violations += 1
                    if len(bad_examples) < 10:
                        bad_examples.append(f"BONUS_RANGE {gid} {d} {rid} bonus={bonus} exp=[{b_mn}..{b_mx}]")
                    continue
                if same_p and any(b in main for b in bonus):
                    range_violations += 1
                    if len(bad_examples) < 10:
                        bad_examples.append(f"BONUS_OVERLAP {gid} {d} main={main} bonus={bonus}")

    if bad_examples:
        print("  SAMPLE VIOLATIONS:", bad_examples[:10], flush=True)
    assert unassigned == 0, f"Found {unassigned} draws without matched regime_id!"
    assert range_violations == 0, f"Found {range_violations} out-of-regime ball violations!"

    # 6. 100% SHA-256 verification on sources_manifest
    sha_ok = 0
    total_bytes = 0
    for row in manifest_df.itertuples(index=False):
        p = REPO_ROOT / row.local_path
        assert p.exists(), f"Missing raw file: {row.local_path}"
        assert sha256_file(p) == row.sha256, f"SHA-256 mismatch for {row.local_path}"
        assert row.record_count > 0, f"Zero record_count for {row.source_id}"
        sha_ok += 1
        total_bytes += p.stat().st_size

    # Verify no unregistered raw data files left on disk (excluding _registry_*.json)
    disk_files = {
        str(p.relative_to(REPO_ROOT))
        for p in RAW_ROOT.rglob("*")
        if p.is_file() and not p.name.startswith("_registry_")
    }
    manifest_files = set(manifest_df["local_path"])
    unreg = disk_files - manifest_files
    assert not unreg, f"Unregistered raw files on disk: {unreg}"

    net_new = len(draws_df) - len(overlaps)
    summary = {
        "total_staged_rows": len(draws_df),
        "net_new_draws": net_new,
        "enriched_existing_draws": len(overlaps),
        "new_games": len(games_df),
        "new_regimes": len(regimes_df),
        "total_games_touched": int(draws_df["game_id"].nunique()),
        "date_span": f"{min_d}..{max_d}",
        "sha256_verified_files": sha_ok,
        "total_raw_mb": round(total_bytes / (1024 * 1024), 2),
        "unassigned_regimes": unassigned,
        "range_violations": range_violations,
        "internal_duplicates": dup_ids,
        "unintended_collisions": len(unintended),
    }
    print("  [PASS] ALL 8 QA CHECKS PASSED 100%!", flush=True)
    print("  SUMMARY:", json.dumps(summary, indent=2), flush=True)
    return summary


def main() -> None:
    print("Loading curated Wave 1+2 draws for strict collision prevention...", flush=True)
    cur_draws = pd.read_parquet(
        DATA_CURATED / "draws.parquet",
        columns=["draw_id", "game_id", "draw_date", "draw_number", "main_numbers", "bonus_numbers"],
    )
    existing_draw_ids = set(cur_draws["draw_id"])
    existing_curated_dates = set(zip(cur_draws["game_id"], cur_draws["draw_date"]))
    cur_baloto = cur_draws[cur_draws["game_id"].isin(["co_baloto", "co_baloto_revancha"])].copy()

    print("Parsing Texas official CSVs...", flush=True)
    tx_rows = parse_texas_official()
    print(f"  -> {len(tx_rows):,} Texas official draws", flush=True)

    print("Parsing Canada lottizen CC-BY-4.0 CSVs...", flush=True)
    ca_rows = parse_canada_lottizen()
    print(f"  -> {len(ca_rows):,} Canada draws", flush=True)

    print("Parsing US multi-decade state archives (18 states)...", flush=True)
    us_lc_rows = parse_us_lc(existing_draw_ids)
    print(f"  -> {len(us_lc_rows):,} US state archive draws", flush=True)

    print("Parsing LATAM deep fills & official Baloto/Revancha enrichments...", flush=True)
    latam_rows, n_enriched = parse_latam_deep(existing_curated_dates, cur_baloto)
    print(f"  -> {len(latam_rows):,} LATAM rows ({len(latam_rows) - n_enriched:,} net-new + {n_enriched:,} Baloto/Revancha enrichments)", flush=True)

    all_rows = tx_rows + ca_rows + us_lc_rows + latam_rows
    draws_df = pd.DataFrame(all_rows)
    draws_df = draws_df.drop_duplicates(subset=["draw_id"], keep="first")
    draws_df = draws_df.sort_values(["game_id", "draw_date", "draw_id"]).reset_index(drop=True)

    games_df = pd.DataFrame(build_tx_and_ca_games() + build_us_lc_games()).sort_values("game_id").reset_index(drop=True)
    regimes_df = pd.DataFrame(build_tx_ca_latam_regimes() + build_us_lc_regimes()).sort_values(["game_id", "effective_from", "regime_id"]).reset_index(drop=True)
    manifest_df = pd.DataFrame(build_sources_manifest_rows(draws_df)).sort_values("source_id").reset_index(drop=True)

    summary = validate_everything(draws_df, games_df, regimes_df, manifest_df, existing_draw_ids, n_enriched)

    print("\nWriting staged tables to data/staged/agent_w3_global_draws_deepening_a/ ...", flush=True)
    p_draws = write_staged_table(AGENT_SLUG, "draws", draws_df, as_parquet=True)
    p_games = write_staged_table(AGENT_SLUG, "games", games_df, as_parquet=False)
    p_regs = write_staged_table(AGENT_SLUG, "game_rule_regimes", regimes_df, as_parquet=False)
    p_src = write_staged_table(AGENT_SLUG, "sources_manifest", manifest_df, as_parquet=False)

    print(f"  [STAGED] {p_draws} ({p_draws.stat().st_size:,} B)")
    print(f"  [STAGED] {p_games} ({p_games.stat().st_size:,} B)")
    print(f"  [STAGED] {p_regs} ({p_regs.stat().st_size:,} B)")
    print(f"  [STAGED] {p_src} ({p_src.stat().st_size:,} B)")

    # Print complete per-game coverage breakdown for final report!
    print("\n=== PER-GAME STAGED SUMMARY ===")
    reg_counts = regimes_df.groupby("game_id").size().to_dict()
    cur_reg_counts = pd.read_csv(DATA_CURATED / "game_rule_regimes.csv").groupby("game_id").size().to_dict()
    new_game_set = set(games_df["game_id"])
    draws_df["_is_enr"] = draws_df["draw_id"].isin(existing_draw_ids)
    for gid, grp in draws_df.groupby("game_id"):
        n_tot = len(grp)
        n_enr = int(grp["_is_enr"].sum())
        n_new = n_tot - n_enr
        n_win = int(grp["jackpot_winners"].notna().sum())
        n_reg = reg_counts.get(gid, 0) + (cur_reg_counts.get(gid, 0) if gid in cur_reg_counts else 0)
        tag = "NEW" if gid in new_game_set else ("ENRICH" if n_new == 0 else "EXPAND")
        print(f"  {gid:28s} | {grp['iso2'].iloc[0]} | {tag:6s} | new={n_new:6d} | enr={n_enr:4d} | win={n_win:4d} | {grp['draw_date'].min()}..{grp['draw_date'].max()} | regs={n_reg}")


if __name__ == "__main__":
    main()
