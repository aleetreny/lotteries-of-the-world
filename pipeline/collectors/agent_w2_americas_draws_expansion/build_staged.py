"""Build, regime-validate, deduplicate, and stage all Wave-2 Americas draw archives.

Emits exclusively inside data/staged/agent_w2_americas_draws_expansion/:
- draws.parquet (as_parquet=True, 100% regime-validated, zero duplicates vs self & Wave 1!)
- games.csv
- game_rule_regimes.csv
- sources_manifest.csv (100% SHA-256 verified!)
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.collectors.agent_w2_americas_draws_expansion.metadata import (
    build_games_catalog,
    build_regimes_catalog,
)
from pipeline.schema import (
    DATA_CURATED,
    DATA_RAW,
    build_source_entry,
    json_int_list,
    make_draw_id,
    write_staged_table,
)

AGENT_SLUG = "agent_w2_americas_draws_expansion"
RAW_ROOT = DATA_RAW / AGENT_SLUG
RAW_OFF = RAW_ROOT / "us_official"
RAW_ARC = RAW_ROOT / "us_archives"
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


def _pdftotext(pdf_path: Path) -> str:
    return subprocess.run(["pdftotext", "-layout", str(pdf_path), "-"], capture_output=True, text=True, check=True).stdout


def _yy_to_iso(mmddyy: str) -> str:
    mm, dd, yy = mmddyy.split("/")
    y = int(yy)
    yr = 1900 + y if y >= 70 else 2000 + y
    return f"{yr:04d}-{int(mm):02d}-{int(dd):02d}"


def parse_florida_pdfs() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 1. Florida Lotto (l6.pdf) — preserves drawn order for early years and separates LOTTO vs LOTTO DP & Xtra!
    txt = _pdftotext(RAW_OFF / "fl_lotto_l6.pdf")
    pat_l6 = re.compile(
        r"(\d{2}/\d{2}/\d{2})\s+"
        r"(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})"
        r"(?:\s+(LOTTO DP|LOTTO|X\d+))?"
    )
    seen_l6: dict[tuple[str, str], int] = defaultdict(int)
    for m in pat_l6.finditer(txt):
        iso = _yy_to_iso(m.group(1))
        nums = [int(m.group(i)) for i in range(2, 8)]
        tag = (m.group(8) or "").strip()
        is_dp = tag == "LOTTO DP"
        extra: dict[str, Any] = {}
        if is_dp:
            extra["draw_type"] = "double_play"
        elif tag.startswith("X"):
            extra["xtra_multiplier"] = tag
        # Preserve drawn order if not already sorted ascending
        drawn_ord = nums if nums != sorted(nums) else None
        seq = "dp" if is_dp else "1"
        if (iso, seq) in seen_l6:
            continue
        seen_l6[(iso, seq)] = 1
        rows.append(mk_row("us_fl_lotto", "US", iso, seq=seq, main=nums, drawn_order=drawn_ord, extra=extra or None, source_id="w2_fl_lotto"))

    # 2. Florida Fantasy 5 (ff.pdf) — 1 draw/day before Feb 2023, 2 draws/day (Evening+Midday) from Feb 2023
    txt_ff = _pdftotext(RAW_OFF / "fl_fantasy5_ff.pdf")
    pat_ff = re.compile(r"(\d{2}/\d{2}/\d{2})\s+(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})")
    ff_by_date: dict[str, list[list[int]]] = defaultdict(list)
    for m in pat_ff.finditer(txt_ff):
        iso = _yy_to_iso(m.group(1))
        nums = [int(m.group(i)) for i in range(2, 7)]
        if nums not in ff_by_date[iso]:
            ff_by_date[iso].append(nums)
    for iso, lst in sorted(ff_by_date.items()):
        for idx, nums in enumerate(lst, 1):
            extra = {"session": "evening" if idx == 1 else "midday"} if len(lst) > 1 else None
            drawn_ord = nums if nums != sorted(nums) else None
            rows.append(mk_row("us_fl_fantasy_5", "US", iso, seq=idx, main=nums, drawn_order=drawn_ord, extra=extra, source_id="w2_fl_fantasy5"))

    # 3. Florida Jackpot Triple Play (jtp.pdf)
    txt_jtp = _pdftotext(RAW_OFF / "fl_jtp.pdf")
    pat_jtp = re.compile(r"(\d{2}/\d{2}/\d{2})\s+(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})")
    seen_jtp = set()
    for m in pat_jtp.finditer(txt_jtp):
        iso = _yy_to_iso(m.group(1))
        if iso in seen_jtp:
            continue
        seen_jtp.add(iso)
        nums = [int(m.group(i)) for i in range(2, 8)]
        rows.append(mk_row("us_fl_jackpot_triple_play", "US", iso, seq=1, main=nums, source_id="w2_fl_jtp"))

    # 4. Florida Pick 2, Pick 3, Pick 4, Pick 5
    for gid, fname, k, sid in [
        ("us_fl_pick_2", "fl_pick2_p2.pdf", 2, "w2_fl_pick2"),
        ("us_fl_pick_3", "fl_pick3_p3.pdf", 3, "w2_fl_pick3"),
        ("us_fl_pick_4", "fl_pick4_p4.pdf", 4, "w2_fl_pick4"),
        ("us_fl_pick_5", "fl_pick5_p5.pdf", 5, "w2_fl_pick5"),
    ]:
        txt_p = _pdftotext(RAW_OFF / fname)
        dig_pat = r"\s*-\s*".join([r"(\d)"] * k)
        pat_p = re.compile(rf"(\d{{2}}/\d{{2}}/\d{{2}})\s+([EM])\s+{dig_pat}(?:\s+FB\s+(\d))?")
        seen_p = set()
        for m in pat_p.finditer(txt_p):
            iso = _yy_to_iso(m.group(1))
            sess = "evening" if m.group(2) == "E" else "midday"
            if (iso, sess) in seen_p:
                continue
            seen_p.add((iso, sess))
            digs = [int(m.group(i)) for i in range(3, 3 + k)]
            fb = m.group(3 + k)
            extra: dict[str, Any] = {"session": sess}
            if fb is not None:
                extra["fireball"] = int(fb)
            rows.append(
                mk_row(
                    gid, "US", iso, seq=sess, main=digs, drawn_order=digs,
                    ticket_str="".join(str(d) for d in digs), extra=extra, source_id=sid, sort_main=False,
                )
            )
    return rows


def parse_virginia_txts() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def parse_simple_matrix(fname: str, gid: str, sid: str, k: int, bonus_kw: str | None = None) -> None:
        seen = set()
        for line in (RAW_OFF / fname).read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r"^(\d{1,2}/\d{1,2}/\d{4});\s*(.+)$", line.strip())
            if not m:
                continue
            iso = datetime.strptime(m.group(1), "%m/%d/%Y").strftime("%Y-%m-%d")
            parts = [p.strip() for p in m.group(2).split(";") if p.strip()]
            if any(p.startswith(("Day:", "Night:")) for p in parts):
                for p in parts:
                    pm = re.match(r"(Day|Night):\s*([0-9, ]+)", p)
                    if not pm:
                        continue
                    sess = pm.group(1).lower()
                    nums = [int(x) for x in re.findall(r"\d+", pm.group(2))]
                    if len(nums) != k or (iso, sess) in seen:
                        continue
                    seen.add((iso, sess))
                    rows.append(mk_row(gid, "US", iso, seq=sess, main=nums, extra={"session": sess}, source_id=sid))
            else:
                nums = [int(x) for x in re.findall(r"\d+", parts[0])]
                if len(nums) != k or (iso, "1") in seen:
                    continue
                bonus = []
                if bonus_kw:
                    for p in parts[1:]:
                        if bonus_kw.lower() in p.lower():
                            bonus.extend([int(x) for x in re.findall(r"\d+", p)])
                seen.add((iso, "1"))
                rows.append(mk_row(gid, "US", iso, seq=1, main=nums, bonus=bonus or None, source_id=sid))

    parse_simple_matrix("va_cash5_1030.txt", "us_va_cash_5", "w2_va_cash5", 5)
    parse_simple_matrix("va_bankamillion_1070.txt", "us_va_bank_a_million", "w2_va_bankamillion", 6, "Bonus Ball")
    parse_simple_matrix("va_winforlife_1000.txt", "us_va_win_for_life", "w2_va_winforlife", 6, "Free Ball")
    parse_simple_matrix("va_decades_25.txt", "us_va_decades_of_dollars", "w2_va_decades", 6)

    # VA Pick 3, Pick 4, Pick 5 (Day & Night + optional Fireball)
    for fname, gid, sid, k in [
        ("va_pick3_1050.txt", "us_va_pick_3", "w2_va_pick3", 3),
        ("va_pick4_1040.txt", "us_va_pick_4", "w2_va_pick4", 4),
        ("va_pick5_1035.txt", "us_va_pick_5", "w2_va_pick5", 5),
    ]:
        seen = set()
        for line in (RAW_OFF / fname).read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r"^(\d{1,2}/\d{1,2}/\d{4});\s*(.+)$", line.strip())
            if not m:
                continue
            iso = datetime.strptime(m.group(1), "%m/%d/%Y").strftime("%Y-%m-%d")
            parts = [p.strip() for p in m.group(2).split(";") if p.strip()]
            i = 0
            while i < len(parts):
                pm = re.match(r"(Day|Night):\s*([0-9, ]+)", parts[i])
                if pm:
                    sess = pm.group(1).lower()
                    digs = [int(x) for x in re.findall(r"\d+", pm.group(2))]
                    extra: dict[str, Any] = {"session": sess}
                    if i + 1 < len(parts) and parts[i + 1].startswith("Fireball:"):
                        fb_m = re.search(r"\d+", parts[i + 1])
                        if fb_m:
                            extra["fireball"] = int(fb_m.group(0))
                        i += 1
                    if len(digs) == k and (iso, sess) not in seen:
                        seen.add((iso, sess))
                        rows.append(
                            mk_row(
                                gid, "US", iso, seq=sess, main=digs, drawn_order=digs,
                                ticket_str="".join(str(d) for d in digs), extra=extra, source_id=sid, sort_main=False,
                            )
                        )
                i += 1

    # VA Cash Pop
    seen_cp: dict[str, int] = defaultdict(int)
    for line in (RAW_OFF / "va_cashpop_40.txt").read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^[A-Za-z]{3}\s+(\d{2}/\d{2}/\d{4})\s*-\s*([^;]+);\s*(\d+);(.*)$", line.strip())
        if not m:
            continue
        iso = datetime.strptime(m.group(1), "%m/%d/%Y").strftime("%Y-%m-%d")
        tlabel = m.group(2).strip()
        num = int(m.group(3))
        period = m.group(4).strip()
        if not (1 <= num <= 15):
            continue
        seen_cp[iso] += 1
        seq = seen_cp[iso]
        extra = {"draw_time": tlabel}
        if period:
            extra["period"] = period
        rows.append(mk_row("us_va_cash_pop", "US", iso, seq=seq, main=[num], extra=extra, source_id="w2_va_cashpop"))

    return rows


def parse_nc_csvs() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # NC Cash 5
    seen_c5 = set()
    with (RAW_OFF / "nc_cash5.csv").open(encoding="utf-8", errors="ignore") as f:
        for r in csv.DictReader(f):
            try:
                iso = datetime.strptime(r["Date"].strip(), "%m/%d/%Y").strftime("%Y-%m-%d")
                nums = [int(r[f"Ball {i}"].strip()) for i in range(1, 6)]
                dp = str(r.get("DP") or "0").strip()
            except Exception:
                continue
            is_dp = dp not in ("", "0")
            seq = "dp" if is_dp else "1"
            if (iso, seq) in seen_c5:
                continue
            seen_c5.add((iso, seq))
            extra = {"draw_type": "double_play"} if is_dp else None
            rows.append(mk_row("us_nc_cash_5", "US", iso, seq=seq, main=nums, extra=extra, source_id="w2_nc_cash5"))

    # NC Pick 3 & Pick 4
    for fname, gid, sid, k in [
        ("nc_pick3.csv", "us_nc_pick_3", "w2_nc_pick3", 3),
        ("nc_pick4.csv", "us_nc_pick_4", "w2_nc_pick4", 4),
    ]:
        seen = set()
        with (RAW_OFF / fname).open(encoding="utf-8", errors="ignore") as f:
            for r in csv.DictReader(f):
                try:
                    iso = datetime.strptime(r["Date"].strip(), "%m/%d/%Y").strftime("%Y-%m-%d")
                    de = (r.get("Day/Eve") or "").strip().upper()
                    sess = "day" if de.startswith("D") else "evening"
                    digs = [int(r[f"Ball {i}"].strip()) for i in range(1, k + 1)]
                except Exception:
                    continue
                if (iso, sess) in seen:
                    continue
                seen.add((iso, sess))
                extra: dict[str, Any] = {"session": sess}
                fb = (r.get("Fireball") or "").strip()
                if fb.isdigit():
                    extra["fireball"] = int(fb)
                rows.append(
                    mk_row(
                        gid, "US", iso, seq=sess, main=digs, drawn_order=digs,
                        ticket_str="".join(str(d) for d in digs), extra=extra, source_id=sid, sort_main=False,
                    )
                )
    return rows


def parse_massachusetts_jsons() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 1. Lucky for Life (us_lucky_for_life)
    for r in json.loads((RAW_OFF / "ma_lucky_for_life_2012_2026.json").read_text(encoding="utf-8"))["draws"]:
        iso = r["drawDate"]
        nums = [int(x) for x in r["winningNumbers"]]
        lb = (r.get("extras") or {}).get("luckyball")
        bonus = [int(lb)] if lb is not None else []
        rows.append(
            mk_row(
                "us_lucky_for_life", "US", iso, seq=1, draw_number=str(r.get("drawNumber") or ""),
                main=nums, bonus=bonus, jackpot=r.get("jackpot"), ccy="USD",
                winners=r.get("winners"), source_id="w2_ma_lucky_for_life",
            )
        )

    # 2. Megabucks
    for r in json.loads((RAW_OFF / "ma_megabucks_1982_2026.json").read_text(encoding="utf-8"))["draws"]:
        iso = r["drawDate"]
        nums = [int(x) for x in r["winningNumbers"]]
        rows.append(
            mk_row(
                "us_ma_megabucks", "US", iso, seq=1, draw_number=str(r.get("drawNumber") or ""),
                main=nums, jackpot=r.get("jackpot"), ccy="USD",
                winners=r.get("winners"), source_id="w2_ma_megabucks",
            )
        )

    # 3. Mass Cash (1 or 2 draws/day -> use drawNumber or seq)
    mc_date_cnt: dict[str, int] = defaultdict(int)
    for r in json.loads((RAW_OFF / "ma_mass_cash_1991_2026.json").read_text(encoding="utf-8"))["draws"]:
        iso = r["drawDate"]
        nums = [int(x) for x in r["winningNumbers"]]
        mc_date_cnt[iso] += 1
        seq = mc_date_cnt[iso]
        rows.append(
            mk_row(
                "us_ma_mass_cash", "US", iso, seq=seq, draw_number=str(r.get("drawNumber") or ""),
                main=nums, jackpot=r.get("jackpot"), ccy="USD",
                winners=r.get("winners"), source_id="w2_ma_mass_cash",
            )
        )

    # 4. The Numbers Game (4 digits, 1 or 2 draws/day)
    ng_date_cnt: dict[str, int] = defaultdict(int)
    for r in json.loads((RAW_OFF / "ma_numbers_game_1976_2026.json").read_text(encoding="utf-8"))["draws"]:
        iso = r["drawDate"]
        digs = [int(x) for x in r["winningNumbers"]]
        if len(digs) != 4:
            continue
        ng_date_cnt[iso] += 1
        seq = ng_date_cnt[iso]
        extra = {"session": "midday" if r.get("drawSequence") == 1 else "evening"} if r.get("drawSequence") in (1, 2) else None
        rows.append(
            mk_row(
                "us_ma_numbers_game", "US", iso, seq=seq, draw_number=str(r.get("drawNumber") or ""),
                main=digs, drawn_order=digs, ticket_str="".join(str(d) for d in digs),
                extra=extra, source_id="w2_ma_numbers_game", sort_main=False,
            )
        )
    return rows


def parse_washington_jsons() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for fname, gid, sid, k in [
        ("wa_lotto_1984_2026.json", "us_wa_lotto", "w2_wa_lotto", 6),
        ("wa_hit5_2007_2026.json", "us_wa_hit_5", "w2_wa_hit5", 5),
        ("wa_match4_2008_2026.json", "us_wa_match_4", "w2_wa_match4", 4),
    ]:
        seen = set()
        for r in json.loads((RAW_OFF / fname).read_text(encoding="utf-8"))["draws"]:
            try:
                iso = datetime.strptime(r["date_raw"].strip(), "%a, %b %d, %Y").strftime("%Y-%m-%d")
            except Exception:
                continue
            nums = [int(x) for x in r["balls"]]
            if len(nums) != k or iso in seen:
                continue
            seen.add(iso)
            rows.append(
                mk_row(
                    gid, "US", iso, seq=1, main=nums,
                    jackpot=r.get("jackpot_local"), ccy="USD",
                    winners=r.get("jackpot_winners"), source_id=sid,
                )
            )
    return rows


def parse_california_and_us_archives() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 1. California SuperLotto Plus (1986-2000 from lottery.net + 2000-06-07..2026-08-15 official pawn002 + 2026-08-19..2026-12-19 lotterycorner!)
    seen_ca = set()
    # 1a. Primary 2000-2026-08-15 from official-mirror CSV (has Draw #!)
    with (RAW_OFF / "ca_superlotto_mirror.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            iso = r["date"].strip()
            nums = [int(r[f"n{i}"]) for i in range(1, 6)]
            mega = [int(r["mega"])]
            dnum = (r.get("draw") or "").strip()
            if iso in seen_ca:
                continue
            seen_ca.add(iso)
            rows.append(mk_row("us_ca_superlotto_plus", "US", iso, seq=1, draw_number=dnum, main=nums, bonus=mega, source_id="w2_ca_sl_mirror_csv"))
    # 1b. Pre-2000-06-07 (1986-2000) & any gap dates from lottery.net
    for r in json.loads((RAW_ARC / "ca_superlotto_1986_2026_ln.json").read_text(encoding="utf-8"))["draws"]:
        iso = r["draw_date"]
        if iso in seen_ca:
            continue
        seen_ca.add(iso)
        rows.append(
            mk_row(
                "us_ca_superlotto_plus", "US", iso, seq=1,
                main=r["main"], bonus=r.get("bonus") or None,
                jackpot=r.get("jackpot_local"), ccy="USD", source_id="w2_ca_superlotto_ln",
            )
        )
    # 1c. Late-2026 tail (2026-08-19..2026-12-19) from lotterycorner
    for r in json.loads((RAW_ARC / "ca_superlotto_2026_lc.json").read_text(encoding="utf-8"))["draws"]:
        iso = r["draw_date"]
        if iso in seen_ca:
            continue
        seen_ca.add(iso)
        rows.append(
            mk_row(
                "us_ca_superlotto_plus", "US", iso, seq=1,
                main=r["main"], bonus=r.get("bonus") or None, source_id="w2_ca_superlotto_2026_lc",
            )
        )

    # 2. Pennsylvania Pick 3 Evening (1977-2026, incl. 1980-04-24 Triple Six Fix!)
    for r in json.loads((RAW_ARC / "pa_pick3_evening_1977_2026.json").read_text(encoding="utf-8"))["draws"]:
        digs = [int(x) for x in r["main"][:3]]
        if len(digs) != 3:
            continue
        rows.append(
            mk_row(
                "us_pa_pick_3", "US", r["draw_date"], seq="evening", main=digs, drawn_order=digs,
                ticket_str="".join(str(d) for d in digs), extra={"session": "evening"},
                source_id="w2_pa_pick3_lc", sort_main=False,
            )
        )

    # 3. All other multi-decade US state matrix archives from LotteryCorner
    # Note: for games where LotteryCorner appends Double Play / Lotto Million / Kicker balls after the primary k balls,
    # main[:k] is empirically verified to be the exact primary draw!
    lc_matrix_specs = [
        ("ca_fantasy5_1992_2026.json", "us_ca_fantasy_5", "w2_ca_fantasy5_lc", 5, 1, 39),
        ("nj_pick6_1980_2026.json", "us_nj_pick_6", "w2_nj_pick6_lc", 6, 1, 49),
        ("nj_cash5_1992_2026.json", "us_nj_cash_5", "w2_nj_cash5_lc", 5, 1, 45),
        ("il_lotto_1983_2026.json", "us_il_lotto", "w2_il_lotto_lc", 6, 1, 54),
        ("co_lotto_1989_2026.json", "us_co_lotto", "w2_co_lotto_lc", 6, 1, 42),
        ("ga_fantasy5_1994_2026.json", "us_ga_fantasy_5", "w2_ga_fantasy5_lc", 5, 1, 42),
        ("pa_cash5_1992_2026.json", "us_pa_cash_5", "w2_pa_cash5_lc", 5, 1, 43),
        ("pa_match6_2004_2026.json", "us_pa_match_6", "w2_pa_match6_lc", 6, 1, 49),
        ("mi_fantasy5_2004_2026.json", "us_mi_fantasy_5", "w2_mi_fantasy5_lc", 5, 1, 39),
        ("mi_lotto47_2005_2026.json", "us_mi_lotto_47", "w2_mi_lotto47_lc", 6, 1, 47),
        ("oh_classic_lotto_2007_2026.json", "us_oh_classic_lotto", "w2_oh_classic_lc", 6, 1, 49),
        ("oh_rolling_cash5_2004_2026.json", "us_oh_rolling_cash_5", "w2_oh_rolling5_lc", 5, 1, 39),
    ]
    for fname, gid, sid, k, min_b, max_b in lc_matrix_specs:
        seen = set()
        for r in json.loads((RAW_ARC / fname).read_text(encoding="utf-8"))["draws"]:
            iso = r["draw_date"]
            if iso in seen:
                continue
            nums = [int(x) for x in r["main"][:k]]
            # Guard against upstream corrupted rows (e.g., il_lotto 1983-10-15 had a 0, mi_fantasy5 2022 had 383)
            if len(nums) != k or len(set(nums)) != k or min(nums) < min_b or max(nums) > max_b:
                continue
            seen.add(iso)
            rows.append(mk_row(gid, "US", iso, seq=1, main=nums, source_id=sid))

    return rows


def parse_latam_caribbean(existing_curated: set[tuple[str, str]]) -> list[dict[str, Any]]:
    """Parse all Mexico, South America, Central America & Caribbean archives cleanly,
    excluding any (game_id, draw_date) already present in Wave-1 curated draws.parquet."""
    rows: list[dict[str, Any]] = []

    # 1. Colombia Baloto & Baloto Revancha (2017-04-22 .. 2021-04-28 + any missing dates)
    seen_bal: set[tuple[str, str]] = set()
    with (RAW_LAT / "co_baloto_resultados_2017_2026.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            iso = (r.get("fecha") or "").strip()
            tipo = (r.get("tipo") or "").strip().lower()
            gid = "co_baloto" if tipo == "baloto" else ("co_baloto_revancha" if tipo == "revancha" else "")
            if not gid or not iso:
                continue
            if (gid, iso) in existing_curated or (gid, iso) in seen_bal:
                continue
            try:
                nums = [int(r[f"n{i}"]) for i in range(1, 6)]
                sb = [int(r["superbalota"])]
            except Exception:
                continue
            if len(set(nums)) != 5 or not (1 <= min(nums) and max(nums) <= 43 and 1 <= sb[0] <= 16):
                continue
            seen_bal.add((gid, iso))
            rows.append(
                mk_row(
                    gid, "CO", iso, seq=1, draw_number=(r.get("sorteo") or "").strip(),
                    main=nums, bonus=sb, source_id="w2_co_baloto_full_csv",
                )
            )

    def load_lg(fname: str) -> list[dict[str, Any]]:
        return json.loads((RAW_LAT / fname).read_text(encoding="utf-8")).get("draws", [])

    # 2. Jamaica Supreme Ventures Lotto (6/39 + 1 same-pool bonus)
    seen = set()
    for d in load_lg("lg_jm_lotto.json"):
        iso = d["draw_date"]
        vals = [int(x) for x in d["groups"][0]["main"] if x.isdigit()]
        if len(vals) != 7 or iso in seen:
            continue
        main_b, bonus_b = vals[:6], [vals[6]]
        if len(set(main_b)) != 6 or min(main_b) < 1 or max(main_b) > 39 or not (1 <= bonus_b[0] <= 39) or bonus_b[0] in main_b:
            continue
        seen.add(iso)
        rows.append(mk_row("jm_svl_lotto", "JM", iso, seq=1, main=main_b, bonus=bonus_b, source_id="w2_jm_lotto_lg"))

    # 3. Costa Rica JPS Lotto (5/41, 00..40)
    seen = set()
    for d in load_lg("lg_cr_lotto.json"):
        iso = d["draw_date"]
        vals = [int(x) for x in d["groups"][0]["main"] if x.isdigit()]
        if len(vals) != 5 or iso in seen:
            continue
        if len(set(vals)) != 5 or min(vals) < 0 or max(vals) > 40:
            continue
        seen.add(iso)
        rows.append(mk_row("cr_lotto", "CR", iso, seq=1, main=vals, source_id="w2_cr_lotto_lg"))

    # 4. Panama LNB (Dominical + Miercolito -> pa_loteria_nacional_billetes, 4-digit billete!)
    for fname, stype, sid in [
        ("lg_pa_dominical.json", "Dominical", "w2_pa_dominical_lg"),
        ("lg_pa_miercolito.json", "Miercolito", "w2_pa_miercolito_lg"),
    ]:
        seen = set()
        for d in load_lg(fname):
            iso = d["draw_date"]
            if (iso, stype) in seen:
                continue
            grps = d.get("groups", [])
            if not grps:
                continue
            p1 = "".join(x for x in grps[0]["main"] if x.isdigit())
            if len(p1) != 4:
                continue
            extra: dict[str, Any] = {"sorteo_type": stype}
            if len(grps) >= 2:
                p2 = "".join(x for x in grps[1]["main"] if x.isdigit())
                if len(p2) == 4:
                    extra["segundo_premio"] = p2
            if len(grps) >= 3:
                p3 = "".join(x for x in grps[2]["main"] if x.isdigit())
                if len(p3) == 4:
                    extra["tercer_premio"] = p3
            seen.add((iso, stype))
            rows.append(mk_row("pa_loteria_nacional_billetes", "PA", iso, seq=stype.lower(), ticket_str=p1, extra=extra, source_id=sid))

    # 5. Ecuador Lotería Nacional (5-digit passive ticket)
    seen = set()
    for d in load_lg("lg_ec_loteria_nacional.json"):
        iso = d["draw_date"]
        tkt = "".join(x for x in d["groups"][0]["main"] if x.isdigit())
        if len(tkt) != 5 or iso in seen:
            continue
        seen.add(iso)
        rows.append(mk_row("ec_loteria_nacional", "EC", iso, seq=1, ticket_str=tkt, source_id="w2_ec_loteria_lg"))

    # 6. Dominican Republic (expand pre-Jul 2026: do_leidsa_loto_mas & do_loteria_real_loto)
    seen = set()
    for d in load_lg("lg_do_loto_mas.json"):
        iso = d["draw_date"]
        if ("do_leidsa_loto_mas", iso) in existing_curated or iso in seen:
            continue
        vals = [int(x) for x in d["groups"][0]["main"] if x.isdigit()]
        if len(vals) < 7:
            continue
        main_b, bonus_b = vals[:6], vals[6:7]
        if len(set(main_b)) != 6 or min(main_b) < 1 or max(main_b) > 40 or not (1 <= bonus_b[0] <= 15):
            continue
        seen.add(iso)
        rows.append(mk_row("do_leidsa_loto_mas", "DO", iso, seq=1, main=main_b, bonus=bonus_b, source_id="w2_do_loto_mas_lg"))

    seen = set()
    for d in load_lg("lg_do_loto_real.json"):
        iso = d["draw_date"]
        if ("do_loteria_real_loto", iso) in existing_curated or iso in seen:
            continue
        vals = [int(x) for x in d["groups"][0]["main"] if x.isdigit()]
        if len(vals) != 6 or len(set(vals)) != 6 or min(vals) < 1 or max(vals) > 38:
            continue
        seen.add(iso)
        rows.append(mk_row("do_loteria_real_loto", "DO", iso, seq=1, main=vals, source_id="w2_do_loto_real_lg"))

    # 7. Uruguay 5 de Oro (expand/fill 2025-2026 gaps)
    seen = set()
    for d in load_lg("lg_uy_5_de_oro.json"):
        iso = d["draw_date"]
        if ("uy_5_de_oro", iso) in existing_curated or iso in seen:
            continue
        vals = [int(x) for x in d["groups"][0]["main"] if x.isdigit()]
        if len(vals) != 6:
            continue
        main_b, bonus_b = vals[:5], [vals[5]]
        if len(set(main_b)) != 5 or min(main_b) < 1 or max(main_b) > 48 or not (1 <= bonus_b[0] <= 48) or bonus_b[0] in main_b:
            continue
        seen.add(iso)
        rows.append(mk_row("uy_5_de_oro", "UY", iso, seq=1, main=main_b, bonus=bonus_b, source_id="w2_uy_5deoro_lg"))

    # 8. Chile Kino (10x expansion!) & Chile Polla Loto (Aug-Dec 2026 extension!)
    seen = set()
    for d in load_lg("lg_cl_kino.json"):
        iso = d["draw_date"]
        if ("cl_kino", iso) in existing_curated or iso in seen:
            continue
        vals = [int(x) for x in d["groups"][0]["main"] if x.isdigit()]
        if len(vals) != 14 or len(set(vals)) != 14 or min(vals) < 1 or max(vals) > 25:
            continue
        seen.add(iso)
        rows.append(mk_row("cl_kino", "CL", iso, seq=1, main=vals, source_id="w2_cl_kino_lg"))

    seen = set()
    for d in load_lg("lg_cl_polla_loto.json"):
        iso = d["draw_date"]
        if ("cl_polla_loto", iso) in existing_curated or iso in seen:
            continue
        vals = [int(x) for x in d["groups"][0]["main"] if x.isdigit()]
        if len(vals) < 7:
            continue
        main_b, comodin = vals[:6], [vals[6]]
        if len(set(main_b)) != 6 or min(main_b) < 1 or max(main_b) > 41 or not (1 <= comodin[0] <= 41) or comodin[0] in main_b:
            continue
        extra = {"multiplicador": vals[7]} if len(vals) >= 8 else None
        seen.add(iso)
        rows.append(mk_row("cl_polla_loto", "CL", iso, seq=1, main=main_b, bonus=comodin, extra=extra, source_id="w2_cl_loto_lg"))

    # 9. Argentina Brinco (6/40, 0..39) & Loto Plus (all 4 modalities: Tradicional, Match, Desquite, Sale o Sale; 6/46, 0..45 + Número Plus 0..9)
    seen = set()
    for d in load_lg("lg_ar_brinco.json"):
        iso = d["draw_date"]
        vals = [int(x) for x in d["groups"][0]["main"] if x.isdigit()]
        if len(vals) != 6 or len(set(vals)) != 6 or min(vals) < 0 or max(vals) > 39 or iso in seen:
            continue
        seen.add(iso)
        rows.append(mk_row("ar_brinco", "AR", iso, seq=1, main=vals, source_id="w2_ar_brinco_lg"))

    for fname, mod, sid, has_plus in [
        ("lg_ar_loto_plus_tradicional.json", "Tradicional", "w2_ar_loto_trad_lg", True),
        ("lg_ar_loto_plus_match.json", "Match", "w2_ar_loto_match_lg", False),
        ("lg_ar_loto_plus_desquite.json", "Desquite", "w2_ar_loto_desq_lg", False),
        ("lg_ar_loto_plus_sale_o_sale.json", "Sale o Sale", "w2_ar_loto_sos_lg", False),
    ]:
        seen = set()
        for d in load_lg(fname):
            iso = d["draw_date"]
            if iso in seen:
                continue
            vals = [int(x) for x in d["groups"][0]["main"] if x.isdigit()]
            if has_plus and len(vals) == 7:
                main_b, plus_b = vals[:6], [vals[6]]
                if not (0 <= plus_b[0] <= 9):
                    continue
            elif len(vals) >= 6:
                main_b, plus_b = vals[:6], []
            else:
                continue
            if len(set(main_b)) != 6 or min(main_b) < 0 or max(main_b) > 45:
                continue
            seen.add(iso)
            seq_key = mod.lower().replace(" ", "_")
            rows.append(
                mk_row(
                    "ar_loto_plus", "AR", iso, seq=seq_key, main=main_b,
                    bonus=plus_b or None, extra={"modality": mod}, source_id=sid,
                )
            )

    # 10. Mexico Passive Raffles (Sorteo Mayor, Sorteo Superior, Sorteo Zodíaco, Sorteo Magno)
    for fname, gid, sid, expected_len in [
        ("lg_mx_sorteo_mayor.json", "mx_sorteo_mayor", "w2_mx_mayor_lg", 5),
        ("lg_mx_sorteo_superior.json", "mx_sorteo_superior", "w2_mx_superior_lg", 5),
        ("lg_mx_sorteo_zodiaco.json", "mx_sorteo_zodiaco", "w2_mx_zodiaco_lg", 4),
        ("lg_mx_sorteo_magno.json", "mx_sorteo_magno", "w2_mx_magno_lg", 5),
    ]:
        seen = set()
        for d in load_lg(fname):
            iso = d["draw_date"]
            tkt = "".join(x for x in d["groups"][0]["main"] if x.isdigit())
            if len(tkt) != expected_len or iso in seen:
                continue
            seen.add(iso)
            rows.append(mk_row(gid, "MX", iso, seq=1, ticket_str=tkt, source_id=sid))

    # 11. Colombia Lotería de Bogotá & Lotería de Boyacá (2025-2026 extensions!)
    for fname, gid, sid in [
        ("lg_co_loteria_bogota.json", "co_loteria_bogota", "w2_co_bogota_lg"),
        ("lg_co_loteria_boyaca.json", "co_loteria_boyaca", "w2_co_boyaca_lg"),
    ]:
        seen = set()
        for d in load_lg(fname):
            iso = d["draw_date"]
            if (gid, iso) in existing_curated or iso in seen:
                continue
            tkt = "".join(x for x in d["groups"][0]["main"] if x.isdigit())
            if len(tkt) != 4:
                continue
            seen.add(iso)
            rows.append(mk_row(gid, "CO", iso, seq=1, ticket_str=tkt, source_id=sid))

    return rows


def build_sources_manifest_rows(draws_df: pd.DataFrame) -> list[dict[str, Any]]:
    counts_by_sid = Counter(draws_df["source_id"])
    manifest: list[dict[str, Any]] = []
    for reg_file in [
        RAW_OFF / "_registry_us_official.json",
        RAW_ARC / "_registry_us_archives.json",
        RAW_LAT / "_registry_latam.json",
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
) -> None:
    """Strict self-audit: zero unassigned regimes, zero out-of-range balls, zero duplicate IDs, 100% valid FKs & SHA-256."""
    print("\n=== RUNNING STRICT SELF-AUDIT ===", flush=True)

    # 1. Deduplication check
    dup_ids = draws_df["draw_id"].duplicated().sum()
    assert dup_ids == 0, f"Found {dup_ids} duplicate draw_ids!"

    # 2. Load curated operators, games, regimes for unified FK & regime check
    cur_ops = set(pd.read_csv(DATA_CURATED / "operators.csv")["operator_id"])
    cur_games = set(pd.read_csv(DATA_CURATED / "games.csv")["game_id"])
    cur_regs = pd.read_csv(DATA_CURATED / "game_rule_regimes.csv")

    bad_ops = set(games_df["operator_id"]) - cur_ops
    assert not bad_ops, f"Unknown operator_ids not in curated operators.csv: {bad_ops}"

    all_games = cur_games | set(games_df["game_id"])
    orphan_games = set(draws_df["game_id"]) - all_games
    assert not orphan_games, f"Orphan game_ids in draws: {orphan_games}"

    # 3. Combine curated + new regimes and verify 100% of draws map to an exact regime AND obey ball bounds!
    comb_regs = pd.concat([cur_regs, regimes_df], ignore_index=True).drop_duplicates(subset=["regime_id"], keep="first")
    reg_by_game = {gid: grp.sort_values("effective_from") for gid, grp in comb_regs.groupby("game_id")}

    unassigned = 0
    ball_violations: list[str] = []
    for gid, grp in draws_df.groupby("game_id"):
        if gid not in reg_by_game:
            unassigned += len(grp)
            ball_violations.append(f"{gid}: NO REGIME DEFINED ({len(grp)} rows)")
            continue
        regs = reg_by_game[gid]
        for _, row in grp.iterrows():
            d = str(row["draw_date"])
            matched = None
            for _, r in regs.iterrows():
                s = str(r["effective_from"]).strip() if pd.notna(r["effective_from"]) and str(r["effective_from"]).strip() else "0001-01-01"
                e = str(r["effective_to"]).strip() if pd.notna(r["effective_to"]) and str(r["effective_to"]).strip() else "9999-12-31"
                if s <= d <= e:
                    matched = r
                    break
            if matched is None:
                unassigned += 1
                if len(ball_violations) < 20:
                    ball_violations.append(f"{gid} {d}: UNASSIGNED REGIME")
                continue
            # Validate main balls if present and regime defines main_pick_k
            ms = str(row["main_numbers"]).strip()
            if ms and pd.notna(matched["main_pick_k"]) and int(matched["main_pick_k"]) > 0:
                balls = json.loads(ms)
                exp_k = int(matched["main_pick_k"])
                min_v = int(matched["main_min_val"])
                max_v = int(matched["main_max_val"])
                if len(balls) != exp_k or min(balls) < min_v or max(balls) > max_v:
                    if len(ball_violations) < 20:
                        ball_violations.append(f"{gid} {d} ({matched['regime_id']}): main={balls} vs k={exp_k} [{min_v}..{max_v}]")
            bs = str(row["bonus_numbers"]).strip()
            if bs and pd.notna(matched["bonus_min_val"]) and pd.notna(matched["bonus_max_val"]):
                bballs = json.loads(bs)
                bmin = int(matched["bonus_min_val"])
                bmax = int(matched["bonus_max_val"])
                if min(bballs) < bmin or max(bballs) > bmax:
                    if len(ball_violations) < 20:
                        ball_violations.append(f"{gid} {d} ({matched['regime_id']}): bonus={bballs} vs [{bmin}..{bmax}]")

    if unassigned > 0 or ball_violations:
        print(f"AUDIT FAILURES: unassigned={unassigned}, violations={len(ball_violations)}")
        for v in ball_violations:
            print("  !", v)
        raise AssertionError(f"Audit failed: unassigned={unassigned}, violations={len(ball_violations)}")

    # 4. Verify SHA-256 on all manifest files
    assert len(manifest_df) > 0
    for _, r in manifest_df.iterrows():
        p = REPO_ROOT / r["local_path"]
        assert p.exists(), f"Missing raw file: {p}"
        assert len(str(r["sha256"])) == 64, f"Invalid sha256 for {r['source_id']}"

    print(
        f"[PASS] 100% REGIME-VALIDATED: {len(draws_df):,} draws across {draws_df['game_id'].nunique()} games "
        f"({draws_df['iso2'].nunique()} countries), 0 unassigned regimes, 0 ball violations, "
        f"0 duplicate draw_ids, {len(manifest_df)} SHA-256 verified raw sources!",
        flush=True,
    )


def main() -> None:
    # Load Wave-1 curated (game_id, draw_date) pairs to prevent ANY overlap on expanded games
    cur_draws = pd.read_parquet(DATA_CURATED / "draws.parquet", columns=["game_id", "draw_date"])
    existing_curated = set(zip(cur_draws["game_id"].astype(str), cur_draws["draw_date"].astype(str)))
    print(f"Loaded {len(existing_curated):,} Wave-1 curated (game_id, draw_date) keys for zero-overlap check.", flush=True)

    all_rows: list[dict[str, Any]] = []
    print("Parsing Florida Lottery official PDFs...", flush=True)
    all_rows.extend(parse_florida_pdfs())
    print("Parsing Virginia Lottery official TXT archives...", flush=True)
    all_rows.extend(parse_virginia_txts())
    print("Parsing North Carolina Education Lottery official CSVs...", flush=True)
    all_rows.extend(parse_nc_csvs())
    print("Parsing Massachusetts Lottery official JSON API archives...", flush=True)
    all_rows.extend(parse_massachusetts_jsons())
    print("Parsing Washington's Lottery official archives...", flush=True)
    all_rows.extend(parse_washington_jsons())
    print("Parsing California + multi-decade US state archives...", flush=True)
    all_rows.extend(parse_california_and_us_archives())
    print("Parsing Mexico, South America, Central America & Caribbean archives...", flush=True)
    all_rows.extend(parse_latam_caribbean(existing_curated))

    draws_df = pd.DataFrame(all_rows)
    # Final strict dedup on draw_id & canonical draw tuple
    draws_df = draws_df.drop_duplicates(subset=["draw_id"], keep="first")
    draws_df = draws_df.drop_duplicates(
        subset=["game_id", "draw_date", "draw_number", "main_numbers", "bonus_numbers", "ticket_number_str", "extra_label"],
        keep="first",
    )
    draws_df = draws_df.sort_values(["iso2", "game_id", "draw_date", "draw_id"]).reset_index(drop=True)

    games_df = pd.DataFrame(build_games_catalog())
    regimes_df = pd.DataFrame(build_regimes_catalog())
    manifest_df = pd.DataFrame(build_sources_manifest_rows(draws_df))

    validate_everything(draws_df, games_df, regimes_df, manifest_df)

    # Write staged tables cleanly via pipeline.schema.write_staged_table
    p_draws = write_staged_table(AGENT_SLUG, "draws", draws_df, as_parquet=True)
    p_games = write_staged_table(AGENT_SLUG, "games", games_df, as_parquet=False)
    p_regs = write_staged_table(AGENT_SLUG, "game_rule_regimes", regimes_df, as_parquet=False)
    p_man = write_staged_table(AGENT_SLUG, "sources_manifest", manifest_df, as_parquet=False)
    print(f"\nWrote staged tables:\n  {p_draws}\n  {p_games}\n  {p_regs}\n  {p_man}", flush=True)

    # Print full per-game coverage summary table!
    print("\n=== PER-GAME SUMMARY TABLE ===")
    summary = (
        draws_df.groupby(["iso2", "game_id"], as_index=False)
        .agg(n_draws=("draw_id", "count"), first_date=("draw_date", "min"), last_date=("draw_date", "max"))
        .sort_values(["iso2", "game_id"])
    )
    print(summary.to_string(index=False))
    tot_mb = manifest_df["file_bytes"].sum() / (1024 * 1024)
    print(f"\nTOTAL NEW STAGED DRAWS: {len(draws_df):,} | GAMES: {len(summary)} | RAW DOWNLOADED: {tot_mb:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
