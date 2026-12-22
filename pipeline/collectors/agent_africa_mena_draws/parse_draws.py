"""Parse, harmonize, and validate all downloaded Africa, MENA, and Eastern Europe draw archives.

Reads raw artifacts from data/raw/agent_africa_mena_draws/ and writes:
- data/staged/agent_africa_mena_draws/draws.parquet
- data/staged/agent_africa_mena_draws/_parsed_source_counts.json (consumed by build_metadata_tables.py)
"""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import (
    DATA_RAW,
    DATA_STAGED,
    json_int_list,
    make_draw_id,
    write_staged_table,
)

AGENT_SLUG = "agent_africa_mena_draws"
RAW_DIR = DATA_RAW / AGENT_SLUG
STAGED_DIR = DATA_STAGED / AGENT_SLUG
STAGED_DIR.mkdir(parents=True, exist_ok=True)


def make_row(
    *,
    game_id: str,
    iso2: str,
    draw_date: str,
    seq: int | str = 1,
    draw_number: str = "",
    main_nums: list[int] | None = None,
    drawn_order: list[int] | None = None,
    bonus_nums: list[int] | None = None,
    ticket_number_str: str = "",
    extra_label: dict[str, Any] | None = None,
    jackpot_local: float | None = None,
    jackpot_currency: str | None = None,
    jackpot_winners: int | None = None,
    total_prize_pool_local: float | None = None,
    source_id: str,
) -> dict[str, Any]:
    return {
        "draw_id": make_draw_id(game_id, draw_date, seq),
        "game_id": game_id,
        "iso2": iso2,
        "draw_date": draw_date,
        "draw_year": int(draw_date[:4]),
        "draw_number": str(draw_number).strip(),
        "main_numbers": json_int_list(main_nums, sort=True) if main_nums else "",
        "main_numbers_drawn_order": json_int_list(drawn_order, sort=False) if drawn_order else "",
        "bonus_numbers": json_int_list(bonus_nums, sort=True) if bonus_nums else "",
        "ticket_number_str": ticket_number_str,
        "extra_label": json.dumps(extra_label, ensure_ascii=False, separators=(",", ":")) if extra_label else "",
        "jackpot_local": jackpot_local,
        "jackpot_currency": jackpot_currency if jackpot_local is not None else None,
        "jackpot_winners": jackpot_winners,
        "total_prize_pool_local": total_prize_pool_local,
        "source_id": source_id,
    }


def parse_float_opt(val: str | None) -> float | None:
    if val is None:
        return None
    s = str(val).strip().replace(" ", "")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def parse_int_opt(val: str | None) -> int | None:
    if val is None:
        return None
    s = str(val).strip()
    if not s:
        return None
    try:
        return int(float(s))
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# 1. SOUTH AFRICA (africanlottery.net CSVs)
# ---------------------------------------------------------------------------
def parse_south_africa(source_counts: Counter) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    specs = [
        ("za_sa_lotto.csv", "za_lotto", f"{AGENT_SLUG}_za_sa_lotto", 6, True),
        ("za_sa_lotto_plus_1.csv", "za_lotto_plus_1", f"{AGENT_SLUG}_za_sa_lotto_plus_1", 6, True),
        ("za_sa_lotto_plus_2.csv", "za_lotto_plus_2", f"{AGENT_SLUG}_za_sa_lotto_plus_2", 6, True),
        ("za_sa_powerball.csv", "za_powerball", f"{AGENT_SLUG}_za_sa_powerball", 5, True),
        ("za_sa_powerball_plus.csv", "za_powerball_plus", f"{AGENT_SLUG}_za_sa_powerball_plus", 5, True),
        ("za_sa_daily_lotto.csv", "za_daily_lotto", f"{AGENT_SLUG}_za_sa_daily_lotto", 5, False),
    ]
    for fname, game_id, sid, k_main, has_bonus in specs:
        p = RAW_DIR / fname
        seen_dates: set[str] = set()
        with p.open(encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = [c.strip() for c in line.split(",")]
                if len(parts) < 2 + k_main + (1 if has_bonus else 0):
                    continue
                draw_no = parts[0].lstrip("0") or "0"
                try:
                    dt = datetime.strptime(parts[1], "%d.%m.%Y").strftime("%Y-%m-%d")
                except ValueError:
                    continue
                if dt in seen_dates:
                    continue
                try:
                    main_raw = [int(x) for x in parts[2 : 2 + k_main]]
                    bonus = [int(parts[2 + k_main])] if has_bonus else []
                except ValueError:
                    continue
                if len(set(main_raw)) != k_main:
                    continue
                # Regime-aware pool bounds validation
                if "lotto_plus" in game_id or game_id == "za_lotto":
                    if dt <= "2017-07-29":
                        max_main = 49
                    elif dt <= "2025-09-20":
                        max_main = 52
                    else:
                        max_main = 58
                elif "powerball" in game_id:
                    max_main = 45 if dt <= "2018-06-15" else 50
                else:
                    max_main = 36
                if min(main_raw) < 1 or max(main_raw) > max_main:
                    continue
                if has_bonus:
                    max_b = 20 if "powerball" in game_id else max_main
                    if bonus[0] < 1 or bonus[0] > max_b:
                        continue
                    if "powerball" not in game_id and bonus[0] in main_raw:
                        continue

                meta_parts = [x for x in parts[2 + k_main + (1 if has_bonus else 0) :] if x and x != "NA"]
                extra = {"draw_machine_meta": " | ".join(meta_parts)} if meta_parts else None
                # Preserve drawn order when unsorted
                drawn_ord = main_raw if main_raw != sorted(main_raw) else None

                seen_dates.add(dt)
                rows.append(
                    make_row(
                        game_id=game_id,
                        iso2="ZA",
                        draw_date=dt,
                        draw_number=draw_no,
                        main_nums=main_raw,
                        drawn_order=drawn_ord,
                        bonus_nums=bonus or None,
                        extra_label=extra,
                        source_id=sid,
                    )
                )
                source_counts[sid] += 1
    return rows


# ---------------------------------------------------------------------------
# 2. GHANA (Official NLA JSON API — West African 5/90)
# ---------------------------------------------------------------------------
GH_GAME_MAP = {
    "MONDAY SPECIAL": "gh_monday_special",
    "LUCKY TUESDAY": "gh_lucky_tuesday",
    "MID WEEK": "gh_midweek",
    "FORTUNE THURSDAY": "gh_fortune_thursday",
    "FRIDAY BONANZA": "gh_friday_bonanza",
    "NATIONAL": "gh_national_weekly",
    "SUNDAY ASEDA": "gh_sunday_aseda",
    "MONDAY NOON RUSH": "gh_noon_rush",
    "TUESDAY NOON RUSH": "gh_noon_rush",
    "WEDNESDAY NOON RUSH": "gh_noon_rush",
    "THURSDAY NOON RUSH": "gh_noon_rush",
    "FRIDAY NOON RUSH": "gh_noon_rush",
    "SATURDAY NOON RUSH": "gh_noon_rush",
    "VAG MONDAY": "gh_vag_590",
    "VAG TUESDAY": "gh_vag_590",
    "VAG WEDNESDAY": "gh_vag_590",
    "VAG THURSDAY": "gh_vag_590",
    "VAG FRIDAY": "gh_vag_590",
    "VAG SATURDAY": "gh_vag_590",
}


def parse_ghana(source_counts: Counter) -> list[dict[str, Any]]:
    sid = f"{AGENT_SLUG}_gh_nla_api"
    data = json.loads((RAW_DIR / "gh_nla_past_winning.json").read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str, int]] = set()
    skipped_bad = 0

    for rec in data:
        draw_name = str(rec.get("draw", "")).strip().upper()
        game_id = GH_GAME_MAP.get(draw_name)
        if not game_id:
            continue
        raw_res = str(rec.get("results", "")).strip()
        # Reject malformed dot-separated typos like '46,43,81,7.27.22,87'
        if "." in raw_res:
            skipped_bad += 1
            continue
        nums = [int(x) for x in re.findall(r"\d+", raw_res)]
        if len(nums) != 5 or len(set(nums)) != 5 or min(nums) < 1 or max(nums) > 90:
            skipped_bad += 1
            continue
        # Reject verified NLA database test/seed placeholder rows '1,2,3,4,5'
        if nums == [1, 2, 3, 4, 5]:
            skipped_bad += 1
            continue
        dt_str = str(rec.get("drawdate", ""))[:10]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", dt_str):
            skipped_bad += 1
            continue
        draw_no = str(rec.get("drawNo", "")).strip()

        seq = 1
        while (game_id, dt_str, seq) in seen_keys:
            seq += 1
        seen_keys.add((game_id, dt_str, seq))

        extra = {"nla_draw_label": draw_name, "gametype": str(rec.get("gametype", "")).strip()}
        rows.append(
            make_row(
                game_id=game_id,
                iso2="GH",
                draw_date=dt_str,
                seq=seq,
                draw_number=draw_no,
                main_nums=nums,
                drawn_order=nums,
                extra_label=extra,
                source_id=sid,
            )
        )
        source_counts[sid] += 1

    print(f"  [GH] parsed {len(rows):,} valid 5/90 draws (filtered {skipped_bad} malformed/test rows)")
    return rows


# ---------------------------------------------------------------------------
# 3. ISRAEL (Mifal HaPayis Lotto 1968-2026 + 777 2011-2013)
# ---------------------------------------------------------------------------
def parse_israel(source_counts: Counter) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # Step A: Load 1968-2022 baseline (TimeSerieser)
    sid_ts = f"{AGENT_SLUG}_il_israeli_lottery_1968_2022"
    lotto_by_date: dict[str, dict[str, Any]] = {}
    with (RAW_DIR / "il_israeli_lottery_1968_2022.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            try:
                dt = datetime.strptime(r["Date"].strip(), "%d/%m/%Y").strftime("%Y-%m-%d")
                nums = [int(r[c]) for c in ["A", "B", "C", "D", "E", "F"]]
            except Exception:
                continue
            if len(set(nums)) != 6 or min(nums) < 1 or max(nums) > 49:
                continue
            lotto_by_date[dt] = {
                "draw_number": r["Game"].strip(),
                "main_nums": sorted(nums),
                "bonus_nums": None,
                "jackpot_winners": None,
                "source_id": sid_ts,
            }

    # Step B: Enrich 1994-2013 with Strong/Bonus Number & jackpot winners from eladc/pylotto Lotto.csv
    sid_el = f"{AGENT_SLUG}_il_eladc_lotto_1994_2013"
    el_matches = 0
    el_added = 0
    with (RAW_DIR / "il_eladc_lotto_1994_2013.csv").open(encoding="cp1255", errors="replace") as f:
        rd = csv.reader(f)
        next(rd, None)
        for row in rd:
            if len(row) < 9:
                continue
            try:
                dt_obj = datetime.strptime(row[1].strip(), "%d/%m/%y")
                if dt_obj.year > 2026:
                    dt_obj = dt_obj.replace(year=dt_obj.year - 100)
                dt = dt_obj.strftime("%Y-%m-%d")
                nums = sorted(int(x) for x in row[2:8])
                bonus = int(row[8])
                winners = parse_int_opt(row[9]) if len(row) > 9 else None
                double_winners = parse_int_opt(row[10]) if len(row) > 10 else None
                total_w = None
                if winners is not None:
                    total_w = winners + (double_winners or 0)
            except Exception:
                continue
            if len(set(nums)) != 6 or min(nums) < 1 or max(nums) > 49:
                continue
            if dt in lotto_by_date:
                # Verify main numbers match before enriching
                if lotto_by_date[dt]["main_nums"] == nums:
                    lotto_by_date[dt]["bonus_nums"] = [bonus]
                    lotto_by_date[dt]["jackpot_winners"] = total_w
                    lotto_by_date[dt]["source_id"] = sid_el
                    el_matches += 1
            else:
                lotto_by_date[dt] = {
                    "draw_number": row[0].strip(),
                    "main_nums": nums,
                    "bonus_nums": [bonus],
                    "jackpot_winners": total_w,
                    "source_id": sid_el,
                }
                el_added += 1

    # Step C: Enrich 2013-05..2022-05 with Strong Number & append 2022-05..2026-12 from LotteryExtreme
    sid_lx = f"{AGENT_SLUG}_il_lotteryextreme_2013_2026"
    lx_data = json.loads((RAW_DIR / "il_lotteryextreme_2013_2026.json").read_text(encoding="utf-8"))
    lx_enriched = 0
    lx_added = 0
    for ym, html in lx_data["months"].items():
        soup = BeautifulSoup(html, "html.parser")
        trs = soup.select("tr")
        cur_date = None
        cur_draw = ""
        for tr in trs:
            cx = tr.select_one("td.cx")
            if cx:
                txt = cx.get_text(" ", strip=True)
                m_dt = re.search(r"(\d{2}\.\d{2}\.\d{4})", txt)
                m_dr = re.search(r"Draw\s+(\d+)", txt)
                if m_dt:
                    cur_date = datetime.strptime(m_dt.group(1), "%d.%m.%Y").strftime("%Y-%m-%d")
                    cur_draw = m_dr.group(1) if m_dr else ""
                continue
            c1 = tr.select_one("td.c1")
            if c1 and cur_date:
                nums_all = [int(x) for x in re.findall(r"\d+", c1.get_text(" ", strip=True))]
                if len(nums_all) == 7:
                    main6 = sorted(nums_all[:6])
                    strong = nums_all[6]
                    if len(set(main6)) == 6 and 1 <= min(main6) and max(main6) <= 37 and 1 <= strong <= 7:
                        if cur_date in lotto_by_date:
                            if lotto_by_date[cur_date]["main_nums"] == main6 and lotto_by_date[cur_date]["bonus_nums"] is None:
                                lotto_by_date[cur_date]["bonus_nums"] = [strong]
                                lotto_by_date[cur_date]["source_id"] = sid_lx
                                lx_enriched += 1
                        else:
                            lotto_by_date[cur_date] = {
                                "draw_number": cur_draw,
                                "main_nums": main6,
                                "bonus_nums": [strong],
                                "jackpot_winners": None,
                                "source_id": sid_lx,
                            }
                            lx_added += 1
                cur_date = None

    for dt in sorted(lotto_by_date):
        rec = lotto_by_date[dt]
        rows.append(
            make_row(
                game_id="il_lotto",
                iso2="IL",
                draw_date=dt,
                draw_number=rec["draw_number"],
                main_nums=rec["main_nums"],
                bonus_nums=rec["bonus_nums"],
                jackpot_winners=rec["jackpot_winners"],
                source_id=rec["source_id"],
            )
        )
        source_counts[rec["source_id"]] += 1

    print(
        f"  [IL Lotto] total={len(lotto_by_date):,} (eladc matched={el_matches}, added={el_added}; "
        f"lx enriched={lx_enriched}, added={lx_added})"
    )

    # Step D: Israel 777 (17/70 Keno-style, 2011-2013)
    sid_777 = f"{AGENT_SLUG}_il_eladc_777_2011_2013"
    seen_777: dict[str, int] = defaultdict(int)
    cnt_777 = 0
    with (RAW_DIR / "il_eladc_777_2011_2013.csv").open(encoding="cp1255", errors="replace") as f:
        rd = csv.reader(f)
        next(rd, None)
        for row in rd:
            if len(row) < 19:
                continue
            try:
                dt_obj = datetime.strptime(row[0].strip(), "%d/%m/%y")
                if dt_obj.year > 2026:
                    dt_obj = dt_obj.replace(year=dt_obj.year - 100)
                dt = dt_obj.strftime("%Y-%m-%d")
                draw_no = row[1].strip()
                nums = sorted(int(x) for x in row[2:19])
                winners = parse_int_opt(row[19]) if len(row) > 19 else None
            except Exception:
                continue
            if len(set(nums)) != 17 or min(nums) < 1 or max(nums) > 70:
                continue
            seen_777[dt] += 1
            rows.append(
                make_row(
                    game_id="il_777",
                    iso2="IL",
                    draw_date=dt,
                    seq=seen_777[dt],
                    draw_number=draw_no,
                    main_nums=nums,
                    jackpot_winners=winners,
                    source_id=sid_777,
                )
            )
            source_counts[sid_777] += 1
            cnt_777 += 1
    print(f"  [IL 777] total={cnt_777:,}")
    return rows


# ---------------------------------------------------------------------------
# 4. TURKEY (Milli Piyango / Sisal Sans 1996-2026)
# ---------------------------------------------------------------------------
def parse_turkey(source_counts: Counter) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 4a. Sayisal Loto 6/49 historical (1996-2016)
    sid_old = f"{AGENT_SLUG}_tr_sayisal_1996_2016"
    seen_sayisal: set[str] = set()
    with (RAW_DIR / "tr_sayisal_1996_2016.csv").open(encoding="utf-8-sig", errors="replace") as f:
        for row in csv.reader(f):
            if len(row) < 8:
                continue
            dstr = row[0].strip()
            if not re.match(r"^\d{8}$", dstr):
                continue
            dt = f"{dstr[:4]}-{dstr[4:6]}-{dstr[6:8]}"
            if dt in seen_sayisal:
                continue
            try:
                nums = [int(x) for x in row[2:8]]
            except ValueError:
                continue
            if len(set(nums)) != 6 or min(nums) < 1 or max(nums) > 49:
                continue
            seen_sayisal.add(dt)
            loc = row[8].strip() if len(row) > 8 else ""
            # Only explicit "Devir" marks a verified rollover (0 jackpot winners); "Yok" or blank denotes unreported,
            # and named winning cities indicate >=1 winner with exact ticket count unreported.
            w_cnt = 0 if loc == "Devir" else None
            extra = {"winner_location": loc} if loc and loc not in ("Devir", "Yok") else None
            rows.append(
                make_row(
                    game_id="tr_sayisal_loto",
                    iso2="TR",
                    draw_date=dt,
                    draw_number=row[1].strip(),
                    main_nums=nums,
                    jackpot_winners=w_cnt,
                    extra_label=extra,
                    source_id=sid_old,
                )
            )
            source_counts[sid_old] += 1

    # 4b. Cilgin Sayisal Loto 6/90 + Joker + SuperStar (2020-2026)
    sid_csl = f"{AGENT_SLUG}_tr_cilgin_sayisal_2020_2026"
    with (RAW_DIR / "tr_cilgin_sayisal_2020_2026.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            dt = r["tarih"].strip()
            if dt in seen_sayisal:
                continue
            nums = [int(r[f"sayi{i}"]) for i in range(1, 7)]
            if len(set(nums)) != 6 or min(nums) < 1 or max(nums) > 90:
                continue
            joker = parse_int_opt(r.get("joker"))
            superstar = parse_int_opt(r.get("superstar"))
            bonus = [joker] if joker is not None else []
            extra = {}
            if superstar is not None:
                extra["superstar"] = superstar
            jp = parse_float_opt(r.get("k6_ikramiye")) or parse_float_opt(r.get("k6_devir"))
            winners = parse_int_opt(r.get("k6_kazanan"))
            seen_sayisal.add(dt)
            rows.append(
                make_row(
                    game_id="tr_sayisal_loto",
                    iso2="TR",
                    draw_date=dt,
                    draw_number=r["cekilis"].strip(),
                    main_nums=nums,
                    drawn_order=nums if nums != sorted(nums) else None,
                    bonus_nums=bonus or None,
                    extra_label=extra or None,
                    jackpot_local=jp,
                    jackpot_currency="TRY",
                    jackpot_winners=winners,
                    source_id=sid_csl,
                )
            )
            source_counts[sid_csl] += 1

    # 4c. Super Loto 6/60 (2020-2026)
    sid_sl = f"{AGENT_SLUG}_tr_super_loto_2020_2026"
    seen_sl: set[str] = set()
    with (RAW_DIR / "tr_super_loto_2020_2026.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            dt = r["tarih"].strip()
            if dt in seen_sl:
                continue
            nums = [int(r[f"sayi{i}"]) for i in range(1, 7)]
            if len(set(nums)) != 6 or min(nums) < 1 or max(nums) > 60:
                continue
            jp = parse_float_opt(r.get("k6_ikramiye")) or parse_float_opt(r.get("k6_devir"))
            winners = parse_int_opt(r.get("k6_kazanan"))
            seen_sl.add(dt)
            rows.append(
                make_row(
                    game_id="tr_super_loto",
                    iso2="TR",
                    draw_date=dt,
                    draw_number=r["cekilis"].strip(),
                    main_nums=nums,
                    drawn_order=nums,
                    jackpot_local=jp,
                    jackpot_currency="TRY",
                    jackpot_winners=winners,
                    source_id=sid_sl,
                )
            )
            source_counts[sid_sl] += 1

    # 4d. Sans Topu 5/34 + 1/14 (2020-2026)
    sid_st = f"{AGENT_SLUG}_tr_sans_topu_2020_2026"
    seen_st: set[str] = set()
    with (RAW_DIR / "tr_sans_topu_2020_2026.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            dt = r["tarih"].strip()
            if dt in seen_st:
                continue
            nums = [int(r[f"sayi{i}"]) for i in range(1, 6)]
            st_ball = parse_int_opt(r.get("sans_topu"))
            if len(set(nums)) != 5 or min(nums) < 1 or max(nums) > 34 or st_ball is None or not (1 <= st_ball <= 14):
                continue
            jp = parse_float_opt(r.get("k5_1_ikramiye")) or parse_float_opt(r.get("k5_1_devir"))
            winners = parse_int_opt(r.get("k5_1_kazanan"))
            seen_st.add(dt)
            rows.append(
                make_row(
                    game_id="tr_sans_topu",
                    iso2="TR",
                    draw_date=dt,
                    draw_number=r["cekilis"].strip(),
                    main_nums=nums,
                    drawn_order=nums,
                    bonus_nums=[st_ball],
                    jackpot_local=jp,
                    jackpot_currency="TRY",
                    jackpot_winners=winners,
                    source_id=sid_st,
                )
            )
            source_counts[sid_st] += 1

    # 4e. On Numara 22/80 (2020-2026)
    sid_on = f"{AGENT_SLUG}_tr_on_numara_2020_2026"
    seen_on: set[str] = set()
    with (RAW_DIR / "tr_on_numara_2020_2026.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            dt = r["tarih"].strip()
            if dt in seen_on:
                continue
            nums = [int(r[f"sayi{i}"]) for i in range(1, 23)]
            if len(set(nums)) != 22 or min(nums) < 1 or max(nums) > 80:
                continue
            jp = parse_float_opt(r.get("k10_ikramiye")) or parse_float_opt(r.get("k10_devir"))
            winners = parse_int_opt(r.get("k10_kazanan"))
            seen_on.add(dt)
            rows.append(
                make_row(
                    game_id="tr_on_numara",
                    iso2="TR",
                    draw_date=dt,
                    draw_number=r["cekilis"].strip(),
                    main_nums=nums,
                    jackpot_local=jp,
                    jackpot_currency="TRY",
                    jackpot_winners=winners,
                    source_id=sid_on,
                )
            )
            source_counts[sid_on] += 1

    # 4f. Milli Piyango Passive Ticket Top Prize per Draw (2020-2026, incl. Yilbasi)
    sid_mp = f"{AGENT_SLUG}_tr_milli_piyango_2020_2026"
    best_by_date: dict[str, tuple[float, str, str, str]] = {}
    with (RAW_DIR / "tr_milli_piyango_2020_2026.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            dt = r["tarih"].strip()
            nums_raw = r["numaralar"].strip().split()
            if len(nums_raw) != 1 or not nums_raw[0].isdigit() or len(nums_raw[0]) < 6:
                continue
            cat = r["kategori"].strip()
            m_amt = re.search(r"(\d[\d\.]*)\s*TL", cat)
            amt = float(m_amt.group(1).replace(".", "")) if m_amt else 0.0
            prev = best_by_date.get(dt)
            if prev is None or amt > prev[0]:
                best_by_date[dt] = (amt, r["cekilis"].strip(), nums_raw[0], cat)

    for dt in sorted(best_by_date):
        amt, cek, tkt, cat = best_by_date[dt]
        extra = {"category": cat, "is_yilbasi_new_year": dt.endswith("-12-31"), "ticket_digits": len(tkt)}
        rows.append(
            make_row(
                game_id="tr_milli_piyango",
                iso2="TR",
                draw_date=dt,
                draw_number=cek,
                ticket_number_str=tkt,
                extra_label=extra,
                jackpot_local=amt if amt > 0 else None,
                jackpot_currency="TRY",
                source_id=sid_mp,
            )
        )
        source_counts[sid_mp] += 1

    print(f"  [TR] parsed {len(rows):,} total draws across 5 games")
    return rows


# ---------------------------------------------------------------------------
# 5. LEBANON (Loto Libanais 6/42+1, 2002-2026)
# ---------------------------------------------------------------------------
def parse_lebanon(source_counts: Counter) -> list[dict[str, Any]]:
    sid = f"{AGENT_SLUG}_lb_loto_libanais"
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    with (RAW_DIR / "lb_loto_libanais_raw.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            try:
                dt = datetime.strptime(r["date"].strip(), "%d/%m/%Y").strftime("%Y-%m-%d")
                main6 = [int(r[f"ball{i}"]) for i in range(1, 7)]
                bonus = int(r["ball7"])
            except Exception:
                continue
            if dt in seen:
                continue
            if len(set(main6)) != 6 or min(main6) < 1 or max(main6) > 42:
                continue
            if not (1 <= bonus <= 42) or bonus in main6:
                continue
            seen.add(dt)
            rows.append(
                make_row(
                    game_id="lb_loto_libanais",
                    iso2="LB",
                    draw_date=dt,
                    draw_number=r["draw_number"].strip(),
                    main_nums=main6,
                    drawn_order=main6,
                    bonus_nums=[bonus],
                    source_id=sid,
                )
            )
            source_counts[sid] += 1
    print(f"  [LB] parsed {len(rows):,} draws")
    return rows


# ---------------------------------------------------------------------------
# 6. UAE, BULGARIA, UKRAINE (Lottolyzer JSONs)
# ---------------------------------------------------------------------------
def parse_lottolyzer_all(source_counts: Counter) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    specs = [
        ("ae_lottolyzer_lucky_day.json", "ae_lucky_day", "AE", f"{AGENT_SLUG}_ae_lucky_day", 6, 31, True, 12),
        ("bg_lottolyzer_toto_6_49.json", "bg_toto_6_49", "BG", f"{AGENT_SLUG}_bg_toto_6_49", 6, 49, False, 0),
        ("ua_lottolyzer_super_loto.json", "ua_super_loto", "UA", f"{AGENT_SLUG}_ua_super_loto", 6, 52, False, 0),
        ("ua_lottolyzer_loto_maxima.json", "ua_loto_maxima", "UA", f"{AGENT_SLUG}_ua_loto_maxima", 5, 45, False, 0),
    ]
    for fname, game_id, iso2, sid, k_main, n_pool, has_bonus, b_pool in specs:
        data = json.loads((RAW_DIR / fname).read_text(encoding="utf-8"))
        seen: set[str] = set()
        cnt = 0
        for cells in data["rows"]:
            if len(cells) < 3:
                continue
            draw_no = cells[0].strip()
            dt = cells[1].strip()
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", dt) or dt in seen:
                continue
            nums = [int(x) for x in re.findall(r"\d+", cells[2])]
            if len(nums) != k_main or len(set(nums)) != k_main or min(nums) < 1 or max(nums) > n_pool:
                continue
            bonus = None
            if has_bonus:
                b_vals = [int(x) for x in re.findall(r"\d+", cells[3])] if len(cells) > 3 else []
                if len(b_vals) != 1 or not (1 <= b_vals[0] <= b_pool):
                    continue
                bonus = b_vals
            seen.add(dt)
            rows.append(
                make_row(
                    game_id=game_id,
                    iso2=iso2,
                    draw_date=dt,
                    draw_number=draw_no,
                    main_nums=nums,
                    bonus_nums=bonus,
                    source_id=sid,
                )
            )
            source_counts[sid] += 1
            cnt += 1
        print(f"  [{iso2} {game_id}] parsed {cnt:,} draws")
    return rows


# ---------------------------------------------------------------------------
# 7. ROMANIA (loto49.ro HTML tables: 6/49, 5/40, Joker)
# ---------------------------------------------------------------------------
def _extract_ro_td_records(html_path: Path, expected_tail: int = 6) -> list[list[str]]:
    """Extract sequential (date, c1..cN) records from loto49.ro tables even when <tr> tags are omitted."""
    soup = BeautifulSoup(html_path.read_text(encoding="utf-8", errors="replace"), "html.parser")
    tbl = soup.find("table")
    if not tbl:
        return []
    tds = [td.get_text(" ", strip=True) for td in tbl.find_all("td")]
    out: list[list[str]] = []
    i = 0
    n = len(tds)
    while i < n:
        if re.match(r"^\d{4}-\d{2}-\d{2}$", tds[i]) and i + expected_tail < n:
            out.append(tds[i : i + 1 + expected_tail])
            i += 1 + expected_tail
        else:
            i += 1
    return out


def parse_romania(source_counts: Counter) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 7a. Loto 6/49 across 7 HTML pages (1993-2026)
    seen_649: set[str] = set()
    loto49_pages = [
        ("ro_loto49_1993_2000.html", f"{AGENT_SLUG}_ro_loto49_1993_2000"),
        ("ro_loto49_2001_2005.html", f"{AGENT_SLUG}_ro_loto49_2001_2005"),
        ("ro_loto49_2006_2010.html", f"{AGENT_SLUG}_ro_loto49_2006_2010"),
        ("ro_loto49_2011_2015.html", f"{AGENT_SLUG}_ro_loto49_2011_2015"),
        ("ro_loto49_2016_2019.html", f"{AGENT_SLUG}_ro_loto49_2016_2019"),
        ("ro_loto49_2020_2023.html", f"{AGENT_SLUG}_ro_loto49_2020_2023"),
        ("ro_loto49_2024_2026.html", f"{AGENT_SLUG}_ro_loto49_2024_2026"),
    ]
    cnt_649 = 0
    for fname, sid in loto49_pages:
        for cells in _extract_ro_td_records(RAW_DIR / fname, expected_tail=6):
            dt = cells[0]
            if dt in seen_649:
                continue
            try:
                nums = [int(x) for x in cells[1:7]]
            except ValueError:
                continue
            if len(set(nums)) != 6 or min(nums) < 1 or max(nums) > 49:
                continue
            seen_649.add(dt)
            rows.append(
                make_row(
                    game_id="ro_loto_6_49",
                    iso2="RO",
                    draw_date=dt,
                    main_nums=nums,
                    drawn_order=nums,
                    source_id=sid,
                )
            )
            source_counts[sid] += 1
            cnt_649 += 1

    # 7b. Joker (5/45 + 1/20, 2016-2026)
    sid_j = f"{AGENT_SLUG}_ro_joker_2016_2026"
    seen_j: set[str] = set()
    cnt_j = 0
    for cells in _extract_ro_td_records(RAW_DIR / "ro_joker_2016_2026.html", expected_tail=6):
        dt = cells[0]
        if dt in seen_j:
            continue
        try:
            nums = [int(x) for x in cells[1:6]]
            m_j = re.search(r"(\d+)", cells[6])
            if not m_j:
                continue
            joker = int(m_j.group(1))
        except ValueError:
            continue
        if len(set(nums)) != 5 or min(nums) < 1 or max(nums) > 45 or not (1 <= joker <= 20):
            continue
        seen_j.add(dt)
        rows.append(
            make_row(
                game_id="ro_joker",
                iso2="RO",
                draw_date=dt,
                main_nums=nums,
                drawn_order=nums,
                bonus_nums=[joker],
                source_id=sid_j,
            )
        )
        source_counts[sid_j] += 1
        cnt_j += 1

    # 7c. Loto 5/40 (6 balls drawn from 40, 1995-2026)
    sid_540 = f"{AGENT_SLUG}_ro_loto540_1995_2026"
    seen_540: set[str] = set()
    cnt_540 = 0
    for cells in _extract_ro_td_records(RAW_DIR / "ro_loto540_1995_2026.html", expected_tail=6):
        dt = cells[0]
        if dt in seen_540:
            continue
        try:
            nums = [int(x) for x in cells[1:7]]
        except ValueError:
            continue
        if len(set(nums)) != 6 or min(nums) < 1 or max(nums) > 40:
            continue
        seen_540.add(dt)
        rows.append(
            make_row(
                game_id="ro_loto_5_40",
                iso2="RO",
                draw_date=dt,
                main_nums=nums,
                drawn_order=nums,
                source_id=sid_540,
            )
        )
        source_counts[sid_540] += 1
        cnt_540 += 1

    print(f"  [RO] parsed Loto 6/49={cnt_649:,}, Joker={cnt_j:,}, Loto 5/40={cnt_540:,}")
    return rows


# ---------------------------------------------------------------------------
# 8. CROATIA (Hrvatska Lutrija Loto 7 & Loto 6 via LotteryExtreme 2015-2026)
# ---------------------------------------------------------------------------
def parse_croatia(source_counts: Counter) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 8a. Loto 7 (r01: 7/39 to 2018-10-10; r02: 7/35 + 1 same-pool bonus from 2018-10-13)
    sid7 = f"{AGENT_SLUG}_hr_loto7"
    data7 = json.loads((RAW_DIR / "hr_lotteryextreme_loto7_2015_2026.json").read_text(encoding="utf-8"))
    seen7: set[str] = set()
    cnt7 = 0
    for ym, html in data7["months"].items():
        soup = BeautifulSoup(html, "html.parser")
        cur_date = None
        cur_draw = ""
        for tr in soup.select("tr"):
            cx = tr.select_one("td.cx")
            if cx:
                txt = cx.get_text(" ", strip=True)
                m_dt = re.search(r"(\d{2}\.\d{2}\.\d{4})", txt)
                m_dr = re.search(r"\((\d+)\)", txt)
                if m_dt:
                    cur_date = datetime.strptime(m_dt.group(1), "%d.%m.%Y").strftime("%Y-%m-%d")
                    cur_draw = m_dr.group(1) if m_dr else ""
                continue
            c1 = tr.select_one("td.c1")
            if c1 and cur_date:
                if cur_date not in seen7:
                    txt = c1.get_text(" ", strip=True)
                    # Split before "Joker:" so 6-digit Joker isn't mistaken for a ball!
                    parts_j = txt.split("Joker:")
                    ball_part = parts_j[0]
                    joker_val = parts_j[1].strip() if len(parts_j) > 1 else ""
                    nums_all = [int(x) for x in re.findall(r"\d+", ball_part)]
                    if cur_date <= "2018-10-10":
                        # Old 7/39 regime (sometimes 7 numbers, sometimes 7+1 supplementary in early 2015)
                        if len(nums_all) in (7, 8):
                            main7 = sorted(nums_all[:7])
                            bonus = [nums_all[7]] if len(nums_all) == 8 and nums_all[7] not in main7 and 1 <= nums_all[7] <= 39 else None
                            if len(set(main7)) == 7 and 1 <= min(main7) and max(main7) <= 39:
                                seen7.add(cur_date)
                                extra = {"super7_or_joker": joker_val} if joker_val else None
                                rows.append(
                                    make_row(
                                        game_id="hr_loto_7",
                                        iso2="HR",
                                        draw_date=cur_date,
                                        draw_number=cur_draw,
                                        main_nums=main7,
                                        bonus_nums=bonus,
                                        extra_label=extra,
                                        source_id=sid7,
                                    )
                                )
                                source_counts[sid7] += 1
                                cnt7 += 1
                    else:
                        # Modern 7/35 + 1 same-pool bonus regime (from 2018-10-13)
                        if len(nums_all) == 8:
                            main7 = sorted(nums_all[:7])
                            b = nums_all[7]
                            if len(set(main7)) == 7 and 1 <= min(main7) and max(main7) <= 35 and 1 <= b <= 35 and b not in main7:
                                seen7.add(cur_date)
                                extra = {"joker": joker_val} if joker_val else None
                                rows.append(
                                    make_row(
                                        game_id="hr_loto_7",
                                        iso2="HR",
                                        draw_date=cur_date,
                                        draw_number=cur_draw,
                                        main_nums=main7,
                                        bonus_nums=[b],
                                        extra_label=extra,
                                        source_id=sid7,
                                    )
                                )
                                source_counts[sid7] += 1
                                cnt7 += 1
                cur_date = None

    # 8b. Loto 6 (6/45 + 1 same-pool bonus)
    sid6 = f"{AGENT_SLUG}_hr_loto6"
    data6 = json.loads((RAW_DIR / "hr_lotteryextreme_loto6_2015_2026.json").read_text(encoding="utf-8"))
    seen6: set[str] = set()
    cnt6 = 0
    for ym, html in data6["months"].items():
        soup = BeautifulSoup(html, "html.parser")
        cur_date = None
        cur_draw = ""
        for tr in soup.select("tr"):
            cx = tr.select_one("td.cx")
            if cx:
                txt = cx.get_text(" ", strip=True)
                m_dt = re.search(r"(\d{2}\.\d{2}\.\d{4})", txt)
                m_dr = re.search(r"\((\d+)\)", txt)
                if m_dt:
                    cur_date = datetime.strptime(m_dt.group(1), "%d.%m.%Y").strftime("%Y-%m-%d")
                    cur_draw = m_dr.group(1) if m_dr else ""
                continue
            c1 = tr.select_one("td.c1")
            if c1 and cur_date:
                if cur_date not in seen6:
                    txt = c1.get_text(" ", strip=True)
                    parts_j = txt.split("Joker:")
                    ball_part = parts_j[0]
                    joker_val = parts_j[1].strip() if len(parts_j) > 1 else ""
                    nums_all = [int(x) for x in re.findall(r"\d+", ball_part)]
                    if len(nums_all) == 7:
                        main6 = sorted(nums_all[:6])
                        b = nums_all[6]
                        if len(set(main6)) == 6 and 1 <= min(main6) and max(main6) <= 45 and 1 <= b <= 45 and b not in main6:
                            seen6.add(cur_date)
                            extra = {"joker": joker_val} if joker_val else None
                            rows.append(
                                make_row(
                                    game_id="hr_loto_6",
                                    iso2="HR",
                                    draw_date=cur_date,
                                    draw_number=cur_draw,
                                    main_nums=main6,
                                    bonus_nums=[b],
                                    extra_label=extra,
                                    source_id=sid6,
                                )
                            )
                            source_counts[sid6] += 1
                            cnt6 += 1
                cur_date = None

    print(f"  [HR] parsed Loto 7={cnt7:,}, Loto 6={cnt6:,}")
    return rows


def main() -> None:
    source_counts: Counter = Counter()
    all_rows: list[dict[str, Any]] = []

    all_rows.extend(parse_south_africa(source_counts))
    all_rows.extend(parse_ghana(source_counts))
    all_rows.extend(parse_israel(source_counts))
    all_rows.extend(parse_turkey(source_counts))
    all_rows.extend(parse_lebanon(source_counts))
    all_rows.extend(parse_lottolyzer_all(source_counts))
    all_rows.extend(parse_romania(source_counts))
    all_rows.extend(parse_croatia(source_counts))

    df = pd.DataFrame(all_rows)
    # Deduplicate draw_id strictly
    before = len(df)
    df = df.drop_duplicates(subset=["draw_id"], keep="first").sort_values(["game_id", "draw_date", "draw_id"]).reset_index(drop=True)
    after = len(df)
    if before != after:
        print(f"WARNING: deduplicated {before - after} duplicate draw_ids")

    out_path = write_staged_table(AGENT_SLUG, "draws", df, as_parquet=True)
    counts_path = RAW_DIR / "_parsed_source_counts.json"
    counts_path.write_text(json.dumps(dict(source_counts), indent=2), encoding="utf-8")

    print(f"\n=== WROTE {len(df):,} TOTAL DRAWS -> {out_path} ({out_path.stat().st_size:,} B) ===")
    summary = (
        df.groupby(["iso2", "game_id"])
        .agg(draws=("draw_id", "count"), min_date=("draw_date", "min"), max_date=("draw_date", "max"))
        .reset_index()
    )
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
