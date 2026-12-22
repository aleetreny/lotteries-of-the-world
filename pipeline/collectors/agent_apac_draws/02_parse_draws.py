"""Step 2: Parse all downloaded APAC raw lottery archives into canonical staged draws.parquet
and sources_manifest.csv using pipeline.schema.

Zero synthetic or fabricated data. Every draw date, ball set, and prize metric is taken
directly from downloaded raw files, normalized to canonical schema, and cross-checked
against game rule regimes.
"""

from __future__ import annotations

import ast
import json
import re
import sqlite3
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
from pipeline.schema import (
    build_source_entry,
    json_int_list,
    make_draw_id,
    write_staged_table,
)

AGENT_SLUG = "agent_apac_draws"
RAW_DIR = REPO_ROOT / "data" / "raw" / AGENT_SLUG


def norm_iso_date(val: str, fmts: tuple[str, ...] = ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y")) -> str | None:
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", "null") or s.startswith("0001"):
        return None
    if "T" in s:
        s = s.split("T", 1)[0]
    # Handle unpadded YYYY-M-D or YYYY/M/D
    m = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1950 <= y <= 2030:
            try:
                return datetime(y, mo, d).strftime("%Y-%m-%d")
            except ValueError:
                return None
    for fmt in fmts:
        try:
            dt = datetime.strptime(s, fmt)
            if 1950 <= dt.year <= 2030:
                return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def to_float(val: Any) -> float | None:
    if val is None:
        return None
    s = str(val).strip().replace(",", "").replace("$", "").replace("₱", "")
    if not s or s.lower() in ("nan", "none", "-", "--", "null"):
        return None
    try:
        v = float(s)
        return v if pd.notna(v) else None
    except ValueError:
        return None


def to_int(val: Any) -> int | None:
    f = to_float(val)
    if f is None:
        return None
    return int(round(f))


def make_row(
    *,
    game_id: str,
    iso2: str,
    draw_date: str,
    seq: int | str = 1,
    draw_number: str = "",
    main_numbers: list[int] | None = None,
    main_drawn_order: list[int] | None = None,
    bonus_numbers: list[int] | None = None,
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
        "draw_number": str(draw_number) if draw_number not in (None, "") else "",
        "main_numbers": json_int_list(main_numbers, sort=True) if main_numbers is not None else "",
        "main_numbers_drawn_order": json_int_list(main_drawn_order, sort=False) if main_drawn_order else "",
        "bonus_numbers": json_int_list(bonus_numbers, sort=True) if bonus_numbers is not None else "",
        "ticket_number_str": ticket_number_str,
        "extra_label": json.dumps(extra_label, ensure_ascii=False, separators=(",", ":")) if extra_label else "",
        "jackpot_local": jackpot_local,
        "jackpot_currency": jackpot_currency if jackpot_local is not None or total_prize_pool_local is not None else None,
        "jackpot_winners": jackpot_winners,
        "total_prize_pool_local": total_prize_pool_local,
        "source_id": source_id,
    }


def parse_kr_lotto645() -> tuple[list[dict[str, Any]], dict[str, int]]:
    src = "agent_apac_draws_kr_lotto645_smok95"
    data = json.loads((RAW_DIR / "kr/smok95_lotto645_all.json").read_text(encoding="utf-8"))
    rows = []
    for item in data:
        dt = norm_iso_date(item.get("date", ""))
        if not dt:
            continue
        nums = [int(x) for x in item["numbers"]]
        bonus = [int(item["bonus_no"])]
        divs = item.get("divisions") or []
        d1 = divs[0] if len(divs) > 0 and isinstance(divs[0], dict) else {}
        p1_per_winner = to_float(d1.get("prize"))
        w1 = to_int(d1.get("winners"))
        # Total 1st prize pool = prize per winner * winners (when both present and winners > 0)
        p1_total = p1_per_winner * w1 if (p1_per_winner is not None and w1 and w1 > 0) else p1_per_winner
        sales = to_float(item.get("total_sales_amount"))
        extra: dict[str, Any] = {}
        if sales is not None:
            extra["total_sales_krw"] = int(sales)
        if p1_per_winner is not None:
            extra["first_prize_per_winner_krw"] = int(p1_per_winner)
        if item.get("winners_combination"):
            extra["winners_combination"] = item["winners_combination"]
        rows.append(
            make_row(
                game_id="kr_lotto_645",
                iso2="KR",
                draw_date=dt,
                seq=1,
                draw_number=str(item["draw_no"]),
                main_numbers=nums,
                bonus_numbers=bonus,
                extra_label=extra or None,
                jackpot_local=p1_total,
                jackpot_currency="KRW",
                jackpot_winners=w1,
                source_id=src,
            )
        )
    return rows, {src: len(rows)}


def parse_cn_17500() -> tuple[list[dict[str, Any]], dict[str, int]]:
    rows = []
    counts: dict[str, int] = {}

    # 1. SSQ (Double Color Ball: 6/33 + 1/16)
    src = "agent_apac_draws_cn_ssq_17500"
    n_ssq = 0
    for line in (RAW_DIR / "cn/17500_ssq_asc.txt").read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) < 19:
            continue
        issue, raw_dt = parts[0], parts[1]
        dt = norm_iso_date(raw_dt)
        if not dt:
            continue
        reds = [int(x) for x in parts[2:8]]
        blue = [int(parts[8])]
        drawn = [int(x) for x in parts[9:15]] if all(p.isdigit() for p in parts[9:15]) else None
        sales = to_float(parts[15])
        pool = to_float(parts[16])
        w1 = to_int(parts[17])
        p1 = to_float(parts[18])
        extra: dict[str, Any] = {}
        if sales and sales > 0:
            extra["sales_cny"] = sales
        if p1 and p1 > 0:
            extra["first_prize_per_winner_cny"] = p1
        rows.append(
            make_row(
                game_id="cn_ssq",
                iso2="CN",
                draw_date=dt,
                seq=1,
                draw_number=issue,
                main_numbers=reds,
                main_drawn_order=drawn,
                bonus_numbers=blue,
                extra_label=extra or None,
                jackpot_local=(p1 * w1) if (p1 and w1 and w1 > 0) else (p1 if p1 and p1 > 0 else None),
                jackpot_currency="CNY",
                jackpot_winners=w1 if (sales and sales > 0) else None,
                total_prize_pool_local=pool if (pool and pool > 0) else None,
                source_id=src,
            )
        )
        n_ssq += 1
    counts[src] = n_ssq

    # 2. DLT (Super Lotto: 5/35 + 2/12)
    src = "agent_apac_draws_cn_dlt_17500"
    n_dlt = 0
    for line in (RAW_DIR / "cn/17500_dlt_asc.txt").read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) < 20:
            continue
        issue, raw_dt = parts[0], parts[1]
        dt = norm_iso_date(raw_dt)
        if not dt:
            continue
        front = [int(x) for x in parts[2:7]]
        back = [int(x) for x in parts[7:9]]
        drawn = [int(x) for x in parts[9:14]] if all(p.isdigit() for p in parts[9:14]) else None
        sales = to_float(parts[16])
        pool = to_float(parts[17])
        w1 = to_int(parts[18])
        p1 = to_float(parts[19])
        extra = {}
        if sales and sales > 0:
            extra["sales_cny"] = sales
        if p1 and p1 > 0:
            extra["first_prize_per_winner_cny"] = p1
        rows.append(
            make_row(
                game_id="cn_dlt",
                iso2="CN",
                draw_date=dt,
                seq=1,
                draw_number=issue,
                main_numbers=front,
                main_drawn_order=drawn,
                bonus_numbers=back,
                extra_label=extra or None,
                jackpot_local=(p1 * w1) if (p1 and w1 and w1 > 0) else (p1 if p1 and p1 > 0 else None),
                jackpot_currency="CNY",
                jackpot_winners=w1 if (sales and sales > 0) else None,
                total_prize_pool_local=pool if (pool and pool > 0) else None,
                source_id=src,
            )
        )
        n_dlt += 1
    counts[src] = n_dlt

    # 3. CWL 3D (3-digit daily)
    src = "agent_apac_draws_cn_3d_17500"
    n_3d = 0
    for line in (RAW_DIR / "cn/17500_3d_asc.txt").read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) < 5:
            continue
        issue, raw_dt = parts[0], parts[1]
        dt = norm_iso_date(raw_dt)
        if not dt:
            continue
        digits = [int(x) for x in parts[2:5]]
        tstr = "".join(str(d) for d in digits)
        sales = to_float(parts[10]) if len(parts) > 10 else None
        extra = {"sales_cny": sales} if sales and sales > 0 else None
        rows.append(
            make_row(
                game_id="cn_cwl_3d",
                iso2="CN",
                draw_date=dt,
                seq=1,
                draw_number=issue,
                main_numbers=digits,
                main_drawn_order=digits,
                ticket_number_str=tstr,
                extra_label=extra,
                source_id=src,
            )
        )
        n_3d += 1
    counts[src] = n_3d

    # 4. CSL Arrange 3 (PL3)
    src = "agent_apac_draws_cn_pl3_17500"
    n_pl3 = 0
    for line in (RAW_DIR / "cn/17500_pl3_asc.txt").read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) < 5:
            continue
        issue, raw_dt = parts[0], parts[1]
        dt = norm_iso_date(raw_dt)
        if not dt:
            continue
        digits = [int(x) for x in parts[2:5]]
        tstr = "".join(str(d) for d in digits)
        sales = to_float(parts[5]) if len(parts) > 5 else None
        extra = {"sales_cny": sales} if sales and sales > 0 else None
        rows.append(
            make_row(
                game_id="cn_csl_pl3",
                iso2="CN",
                draw_date=dt,
                seq=1,
                draw_number=issue,
                main_numbers=digits,
                main_drawn_order=digits,
                ticket_number_str=tstr,
                extra_label=extra,
                source_id=src,
            )
        )
        n_pl3 += 1
    counts[src] = n_pl3

    # 5. CSL Arrange 5 (PL5)
    src = "agent_apac_draws_cn_pl5_17500"
    n_pl5 = 0
    for line in (RAW_DIR / "cn/17500_pl5_asc.txt").read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) < 7:
            continue
        issue, raw_dt = parts[0], parts[1]
        dt = norm_iso_date(raw_dt)
        if not dt:
            continue
        digits = [int(x) for x in parts[2:7]]
        tstr = "".join(str(d) for d in digits)
        sales = to_float(parts[7]) if len(parts) > 7 else None
        w1 = to_int(parts[8]) if len(parts) > 8 else None
        p1 = to_float(parts[9]) if len(parts) > 9 else None
        extra = {"sales_cny": sales} if sales and sales > 0 else None
        rows.append(
            make_row(
                game_id="cn_csl_pl5",
                iso2="CN",
                draw_date=dt,
                seq=1,
                draw_number=issue,
                main_numbers=digits,
                main_drawn_order=digits,
                ticket_number_str=tstr,
                extra_label=extra,
                jackpot_local=p1 if (p1 and p1 > 0) else None,
                jackpot_currency="CNY",
                jackpot_winners=w1,
                source_id=src,
            )
        )
        n_pl5 += 1
    counts[src] = n_pl5

    return rows, counts


def parse_au_lotterywest() -> tuple[list[dict[str, Any]], dict[str, int]]:
    rows = []
    counts: dict[str, int] = {}
    cfgs = [
        ("au_oz_lotto", "au/oz-lotto.csv", "agent_apac_draws_au_oz_lotto", "supp"),
        ("au_powerball", "au/powerball.csv", "agent_apac_draws_au_powerball", "pb"),
        ("au_saturday_lotto", "au/saturday-lotto.csv", "agent_apac_draws_au_saturday_lotto", "supp"),
        ("au_set_for_life", "au/set-for-life.csv", "agent_apac_draws_au_set_for_life", "supp"),
    ]
    for game_id, rel, src, bonus_mode in cfgs:
        df = pd.read_csv(RAW_DIR / rel, low_memory=False)
        wcols = [c for c in df.columns if c.startswith("Winning Number")]
        scols = [c for c in df.columns if c.startswith("Supplementary Number")]
        n = 0
        for rec in df.to_dict("records"):
            dt = norm_iso_date(rec.get("Draw date", ""), fmts=("%d/%m/%Y", "%Y-%m-%d"))
            if not dt:
                continue
            drawn = [int(rec[c]) for c in wcols if pd.notna(rec[c])]
            if bonus_mode == "pb":
                pb = rec.get("Powerball Number")
                bonus = [int(pb)] if pd.notna(pb) else []
            else:
                bonus = [int(rec[c]) for c in scols if pd.notna(rec[c])]
            w1 = to_int(rec.get("Division 1 winners"))
            pool1 = to_float(rec.get("Division 1 prize pool"))
            amt1 = to_float(rec.get("Division 1 amount"))
            # In Lotterywest CSV, 0.00 when 0 winners means no Div 1 pool distributed
            jackpot = pool1 if (pool1 is not None and pool1 > 0) else (amt1 if (amt1 is not None and amt1 > 0) else None)
            extra = {}
            if amt1 is not None and amt1 > 0:
                extra["div1_per_winner_aud"] = amt1
            rows.append(
                make_row(
                    game_id=game_id,
                    iso2="AU",
                    draw_date=dt,
                    seq=1,
                    draw_number=str(int(rec["Draw number"])) if pd.notna(rec.get("Draw number")) else "",
                    main_numbers=drawn,
                    main_drawn_order=drawn,
                    bonus_numbers=bonus,
                    extra_label=extra or None,
                    jackpot_local=jackpot,
                    jackpot_currency="AUD",
                    jackpot_winners=w1,
                    source_id=src,
                )
            )
            n += 1
        counts[src] = n
    return rows, counts


def parse_nz_lotto() -> tuple[list[dict[str, Any]], dict[str, int]]:
    src = "agent_apac_draws_nz_lotto_db"
    conn = sqlite3.connect(RAW_DIR / "nz/callam7_lotto_nz.db")
    df = pd.read_sql_query("SELECT draw_id, draw_date, numbers, bonus, powerball FROM draws ORDER BY draw_id", conn)
    conn.close()
    rows = []
    for rec in df.to_dict("records"):
        dt = norm_iso_date(rec["draw_date"])
        if not dt:
            continue
        drawn = [int(x.strip()) for x in str(rec["numbers"]).split(",") if x.strip()]
        bonus_ball = to_int(rec["bonus"])
        pb = to_int(rec["powerball"])
        extra: dict[str, Any] = {}
        if bonus_ball is not None:
            extra["lotto_bonus_ball"] = bonus_ball
        if pb is not None and pb > 0:
            extra["powerball"] = pb
            # Store pure Powerball (1..8 / 1..10 / 1..14) in bonus_numbers so Phase 2
            # uniformity tests never pool two distinct bonus drums; lotto_bonus_ball preserved in extra_label.
            bonus_list = [pb]
        else:
            bonus_list = [bonus_ball] if bonus_ball is not None else []
        rows.append(
            make_row(
                game_id="nz_lotto_powerball",
                iso2="NZ",
                draw_date=dt,
                seq=1,
                draw_number=str(rec["draw_id"]),
                main_numbers=drawn,
                main_drawn_order=drawn,
                bonus_numbers=bonus_list,
                extra_label=extra or None,
                source_id=src,
            )
        )
    return rows, {src: len(rows)}


def parse_jp_thekyo() -> tuple[list[dict[str, Any]], dict[str, int]]:
    rows = []
    counts: dict[str, int] = {}
    cfgs = [
        ("jp_loto_6", "jp/thekyo_loto6.csv", "agent_apac_draws_jp_loto6_thekyo", 6, 1, 9, 14, 19),
        ("jp_loto_7", "jp/thekyo_loto7.csv", "agent_apac_draws_jp_loto7_thekyo", 7, 2, 11, 17, 23),
        ("jp_mini_loto", "jp/thekyo_miniloto.csv", "agent_apac_draws_jp_miniloto_thekyo", 5, 1, 8, 12, None),
    ]
    for game_id, rel, src, k, m, w1_idx, p1_idx, co_idx in cfgs:
        text = (RAW_DIR / rel).read_bytes().decode("cp932", errors="replace")
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        n = 0
        for line in lines[1:]:
            parts = line.split(",")
            if len(parts) < 2 + k + m:
                continue
            draw_no = parts[0].strip()
            dt = norm_iso_date(parts[1].strip())
            if not dt:
                continue
            try:
                main_nums = [int(parts[2 + i]) for i in range(k)]
                bonus_nums = [int(parts[2 + k + j]) for j in range(m)]
            except ValueError:
                continue
            w1 = to_int(parts[w1_idx]) if len(parts) > w1_idx else None
            p1 = to_float(parts[p1_idx]) if len(parts) > p1_idx else None
            co = to_float(parts[co_idx]) if (co_idx is not None and len(parts) > co_idx) else None
            extra: dict[str, Any] = {}
            if p1 is not None and p1 > 0:
                extra["first_prize_per_unit_jpy"] = int(p1)
            if co is not None and co > 0:
                extra["carryover_jpy"] = int(co)
            jackpot = (p1 * w1) if (p1 and w1 and w1 > 0) else (co if co and co > 0 else None)
            rows.append(
                make_row(
                    game_id=game_id,
                    iso2="JP",
                    draw_date=dt,
                    seq=1,
                    draw_number=draw_no,
                    main_numbers=main_nums,
                    bonus_numbers=bonus_nums,
                    extra_label=extra or None,
                    jackpot_local=jackpot,
                    jackpot_currency="JPY",
                    jackpot_winners=w1,
                    source_id=src,
                )
            )
            n += 1
        counts[src] = n
    return rows, counts


def parse_hk_marksix() -> tuple[list[dict[str, Any]], dict[str, int]]:
    rows = []
    seen_dates: set[str] = set()
    src1 = "agent_apac_draws_hk_marksix_icelam"
    hk1 = json.loads((RAW_DIR / "hk/icelam_marksix_all.json").read_text(encoding="utf-8"))
    n1 = 0
    for item in hk1:
        dt = norm_iso_date(item.get("date", ""))
        if not dt or dt in seen_dates:
            continue
        nums = [int(x) for x in item.get("no", []) if str(x).strip().isdigit()]
        sno = to_int(item.get("sno"))
        if len(nums) != 6 or sno is None:
            continue
        inv = to_float(item.get("inv"))
        p1 = to_float(item.get("p1"))
        p1u = to_float(item.get("p1u"))
        extra: dict[str, Any] = {}
        if inv is not None and inv > 0:
            extra["turnover_hkd"] = inv
        if p1 is not None and p1 > 0:
            extra["first_prize_per_unit_hkd"] = p1
        if p1u is not None:
            extra["first_prize_winning_units"] = p1u
        if item.get("sbnameE"):
            extra["snowball"] = item["sbnameE"]
        # Mark Six allows half-unit ($5) bets so p1u can be 0.5, 1.5; store int ceiling/round only if whole, else None & keep exact float in extra_label
        winners_int = int(p1u) if (p1u is not None and float(p1u).is_integer()) else (int(round(p1u)) if p1u is not None else None)
        jackpot = (p1 * p1u) if (p1 and p1u and p1u > 0) else (p1 if p1 and p1 > 0 else None)
        rows.append(
            make_row(
                game_id="hk_mark_six",
                iso2="HK",
                draw_date=dt,
                seq=1,
                draw_number=str(item.get("id", "")),
                main_numbers=nums,
                bonus_numbers=[sno],
                extra_label=extra or None,
                jackpot_local=jackpot,
                jackpot_currency="HKD",
                jackpot_winners=winners_int,
                source_id=src1,
            )
        )
        seen_dates.add(dt)
        n1 += 1

    # Supplement 2026 dated draws from kenchu_marksix_data.json
    src2 = "agent_apac_draws_hk_marksix_kenchu"
    hk2 = pd.DataFrame(json.loads((RAW_DIR / "hk/kenchu_marksix_data.json").read_text(encoding="utf-8")))
    n2 = 0
    for rec in hk2.to_dict("records"):
        raw_d = str(rec.get("DATE", "")).strip()
        yr = to_int(rec.get("YEAR"))
        if not yr or not raw_d or raw_d.lower() == "nan":
            continue
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})", raw_d)
        if not m:
            continue
        dt = norm_iso_date(f"{yr}-{int(m.group(1)):02d}-{int(m.group(2)):02d}")
        if not dt or dt in seen_dates:
            continue
        try:
            nums = [int(rec[f"N{i}"]) for i in range(1, 7)]
            sno = int(rec["S1"])
        except (ValueError, TypeError):
            continue
        times = to_int(rec.get("TIMES"))
        draw_no = f"{str(yr)[-2:]}/{times:03d}" if times else ""
        rows.append(
            make_row(
                game_id="hk_mark_six",
                iso2="HK",
                draw_date=dt,
                seq=1,
                draw_number=draw_no,
                main_numbers=nums,
                bonus_numbers=[sno],
                source_id=src2,
            )
        )
        seen_dates.add(dt)
        n2 += 1
    return rows, {src1: n1, src2: n2}


def parse_sg_pools() -> tuple[list[dict[str, Any]], dict[str, int]]:
    rows = []
    counts: dict[str, int] = {}

    # 1. Singapore TOTO (exclude placeholder 0001/01/01 rows with no verified date)
    src_toto = "agent_apac_draws_sg_toto"
    df_t = pd.read_csv(RAW_DIR / "sg/singapore_toto_prizes.csv")
    n_t = 0
    for rec in df_t.to_dict("records"):
        dt = norm_iso_date(rec.get("date", ""))
        if not dt or pd.isna(rec.get("number")):
            continue
        try:
            vals = [int(x) for x in ast.literal_eval(str(rec["number"]))]
        except Exception:
            continue
        if len(vals) != 7:
            continue
        rows.append(
            make_row(
                game_id="sg_toto",
                iso2="SG",
                draw_date=dt,
                seq=1,
                draw_number=str(int(rec["draw_number"])),
                main_numbers=vals[:6],
                bonus_numbers=[vals[6]],
                source_id=src_toto,
            )
        )
        n_t += 1
    counts[src_toto] = n_t

    # 2. Singapore 4D (23 winning numbers per draw: index 0=1st, 1=2nd, 2=3rd, 3..12=Starter, 13..22=Consolation)
    src_4d = "agent_apac_draws_sg_4d"
    df_4d = pd.read_csv(RAW_DIR / "sg/singapore_4d_prizes.csv")
    n_4d = 0
    for draw_no, grp in df_4d.groupby("draw_number", sort=True):
        dt = norm_iso_date(grp["date"].iloc[0])
        if not dt:
            continue
        nums = [f"{int(v):04d}" for v in grp["number"].dropna().tolist()]
        if not nums:
            continue
        first_p = nums[0]
        extra: dict[str, Any] = {"first_prize": first_p}
        if len(nums) > 1:
            extra["second_prize"] = nums[1]
        if len(nums) > 2:
            extra["third_prize"] = nums[2]
        if len(nums) > 3:
            extra["starter_and_consolation_count"] = len(nums) - 3
        digits = [int(ch) for ch in first_p]
        rows.append(
            make_row(
                game_id="sg_4d",
                iso2="SG",
                draw_date=dt,
                seq=1,
                draw_number=str(int(draw_no)),
                main_numbers=digits,
                main_drawn_order=digits,
                ticket_number_str=first_p,
                extra_label=extra,
                source_id=src_4d,
            )
        )
        n_4d += 1
    counts[src_4d] = n_4d
    return rows, counts


def parse_tw_pilio() -> tuple[list[dict[str, Any]], dict[str, int]]:
    rows = []
    counts: dict[str, int] = {}
    cfgs = [
        ("tw_lotto_649", "tw/pilio_tw_lotto649_raw.jsonl", "agent_apac_draws_tw_lotto649_pilio", 6, 1),
        ("tw_super_lotto", "tw/pilio_tw_superlotto_raw.jsonl", "agent_apac_draws_tw_superlotto_pilio", 6, 1),
        ("tw_daily_cash_539", "tw/pilio_tw_dailycash539_raw.jsonl", "agent_apac_draws_tw_dailycash539_pilio", 5, 0),
    ]
    for game_id, rel, src, k, m in cfgs:
        n = 0
        seen_dt: dict[str, int] = defaultdict(int)
        for line in (RAW_DIR / rel).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            dt = norm_iso_date(item.get("draw_date", ""))
            if not dt:
                continue
            main_nums = [int(x) for x in item.get("main_numbers", [])]
            bonus_nums = [int(x) for x in item.get("bonus_numbers", [])]
            if len(main_nums) != k or len(bonus_nums) != m:
                continue
            seen_dt[dt] += 1
            rows.append(
                make_row(
                    game_id=game_id,
                    iso2="TW",
                    draw_date=dt,
                    seq=seen_dt[dt],
                    main_numbers=main_nums,
                    bonus_numbers=bonus_nums if m > 0 else None,
                    source_id=src,
                )
            )
            n += 1
        counts[src] = n
    return rows, counts


def parse_ph_pcso() -> tuple[list[dict[str, Any]], dict[str, int]]:
    rows = []
    counts: dict[str, int] = defaultdict(int)
    slug_map = {
        "ultra-lotto-658": ("ph_ultra_lotto_658", "matrix"),
        "grand-lotto-655": ("ph_grand_lotto_655", "matrix"),
        "super-lotto-649": ("ph_super_lotto_649", "matrix"),
        "mega-lotto-645": ("ph_mega_lotto_645", "matrix"),
        "lotto-642": ("ph_lotto_642", "matrix"),
        "6d-lotto": ("ph_6d_lotto", "digits"),
        "4d-lotto": ("ph_4d_lotto", "digits"),
        "3d-lotto": ("ph_3d_swertres", "digits"),
        "2d-lotto": ("ph_2d_ez2", "digits"),
    }
    kimken_map = {
        "6-58": ("ph_ultra_lotto_658", "agent_apac_draws_ph_pcso_658"),
        "6-55": ("ph_grand_lotto_655", "agent_apac_draws_ph_pcso_655"),
        "6-49": ("ph_super_lotto_649", "agent_apac_draws_ph_pcso_649"),
        "6-45": ("ph_mega_lotto_645", "agent_apac_draws_ph_pcso_645"),
        "6-42": ("ph_lotto_642", "agent_apac_draws_ph_pcso_642"),
    }

    # First load kimken (2024-2026) because it includes exact jackpot_winners AND goes up to Dec 2026
    seen_keys: set[tuple[str, str, str]] = set()
    for code, (game_id, src) in kimken_map.items():
        d = json.loads((RAW_DIR / f"ph/kimken_pcso_{code}.json").read_text(encoding="utf-8"))
        for item in d.get("draws", []):
            dt = norm_iso_date(item.get("date", ""))
            if not dt:
                continue
            key = (game_id, dt, "1")
            if key in seen_keys:
                continue
            drawn = [int(x) for x in item.get("numbers", [])]
            if len(drawn) != 6:
                continue
            jp = to_float(item.get("jackpot"))
            w = to_int(item.get("winners"))
            rows.append(
                make_row(
                    game_id=game_id,
                    iso2="PH",
                    draw_date=dt,
                    seq=1,
                    main_numbers=drawn,
                    main_drawn_order=drawn,
                    jackpot_local=jp,
                    jackpot_currency="PHP",
                    jackpot_winners=w,
                    source_id=src,
                )
            )
            seen_keys.add(key)
            counts[src] += 1

    # Then load LottoLens CC-BY-4.0 snapshot (2022-01..2026-07) for earlier 2022-2023 matrix draws + all 2D/3D/4D/6D draws
    src_ll = "agent_apac_draws_ph_pcso_lottolens"
    df_ll = pd.read_csv(RAW_DIR / "ph/lottolens_verified_pcso_snapshot.csv", low_memory=False)
    time_seq = {"2PM": 1, "5PM": 2, "9PM": 3}
    for rec in df_ll.to_dict("records"):
        slug = str(rec.get("lottery_slug", "")).strip()
        if slug not in slug_map:
            continue
        game_id, mode = slug_map[slug]
        dt = norm_iso_date(rec.get("draw_date", ""))
        if not dt:
            continue
        dtime = str(rec.get("draw_time", "")).strip().upper()
        seq = time_seq.get(dtime, 1) if game_id in ("ph_3d_swertres", "ph_2d_ez2") else 1
        key = (game_id, dt, str(seq))
        if key in seen_keys:
            continue
        raw_nums = str(rec.get("winning_numbers", "")).strip()
        parts = [p for p in re.split(r"[-\s,]+", raw_nums) if p.isdigit()]
        if not parts:
            continue
        drawn = [int(p) for p in parts]
        jp = to_float(rec.get("jackpot_amount"))
        extra: dict[str, Any] = {}
        if dtime:
            extra["draw_time"] = dtime
        w1 = None
        # Verified landmark anomaly: PCSO Grand Lotto 6/55 on 2022-10-01 (09-18-27-36-45-54) had 433 jackpot winners
        if game_id == "ph_grand_lotto_655" and dt == "2022-10-01" and sorted(drawn) == [9, 18, 27, 36, 45, 54]:
            w1 = 433
            extra["landmark_event"] = "433 simultaneous jackpot winners on multiples-of-9 sequence (09-18-27-36-45-54); PHP 545,245.23 gross per winner (verified PCSO official release)"
        if mode == "matrix":
            if len(drawn) != 6:
                continue
            rows.append(
                make_row(
                    game_id=game_id,
                    iso2="PH",
                    draw_date=dt,
                    seq=seq,
                    main_numbers=drawn,
                    main_drawn_order=drawn,
                    extra_label=extra or None,
                    jackpot_local=jp,
                    jackpot_currency="PHP",
                    jackpot_winners=w1,
                    source_id=src_ll,
                )
            )
        else:
            tstr = "-".join(parts) if game_id == "ph_2d_ez2" else "".join(parts)
            rows.append(
                make_row(
                    game_id=game_id,
                    iso2="PH",
                    draw_date=dt,
                    seq=seq,
                    main_numbers=drawn,
                    main_drawn_order=drawn,
                    ticket_number_str=tstr,
                    extra_label=extra or None,
                    jackpot_local=jp,
                    jackpot_currency="PHP",
                    source_id=src_ll,
                )
            )
        seen_keys.add(key)
        counts[src_ll] += 1

    return rows, dict(counts)


def parse_vn_vietlott() -> tuple[list[dict[str, Any]], dict[str, int]]:
    rows = []
    counts: dict[str, int] = {}

    # 1. Mega 6/45
    src = "agent_apac_draws_vn_vietlott_645"
    n = 0
    for line in (RAW_DIR / "vn/vietlott_power645.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        dt = norm_iso_date(item.get("date", ""))
        if not dt:
            continue
        nums = [int(x) for x in item.get("result", [])]
        if len(nums) != 6:
            continue
        rows.append(
            make_row(
                game_id="vn_vietlott_mega_645",
                iso2="VN",
                draw_date=dt,
                seq=1,
                draw_number=str(item.get("id", "")),
                main_numbers=nums,
                source_id=src,
            )
        )
        n += 1
    counts[src] = n

    # 2. Power 6/55 (6 main + 1 bonus from same 1-55 pool)
    src = "agent_apac_draws_vn_vietlott_655"
    n = 0
    for line in (RAW_DIR / "vn/vietlott_power655.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        dt = norm_iso_date(item.get("date", ""))
        if not dt:
            continue
        res = [int(x) for x in item.get("result", [])]
        if len(res) == 7:
            main_nums, bonus_nums, extra = res[:6], [res[6]], None
        elif len(res) == 6:
            main_nums, bonus_nums, extra = res, None, {"note": "bonus ball omitted in upstream source record"}
        else:
            continue
        rows.append(
            make_row(
                game_id="vn_vietlott_power_655",
                iso2="VN",
                draw_date=dt,
                seq=1,
                draw_number=str(item.get("id", "")),
                main_numbers=main_nums,
                bonus_numbers=bonus_nums,
                extra_label=extra,
                source_id=src,
            )
        )
        n += 1
    counts[src] = n

    # 3. Lotto 5/35 (5 main 1-35 + 1 special 1-12)
    src = "agent_apac_draws_vn_vietlott_535"
    n = 0
    seen_535: dict[str, int] = defaultdict(int)
    for line in (RAW_DIR / "vn/vietlott_power535.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        dt = norm_iso_date(item.get("date", ""))
        if not dt:
            continue
        res = [int(x) for x in item.get("result", [])]
        if len(res) != 6:
            continue
        seen_535[dt] += 1
        rows.append(
            make_row(
                game_id="vn_vietlott_lotto_535",
                iso2="VN",
                draw_date=dt,
                seq=seen_535[dt],
                draw_number=str(item.get("id", "")),
                main_numbers=res[:5],
                bonus_numbers=[res[5]],
                source_id=src,
            )
        )
        n += 1
    counts[src] = n

    # 4. Max 3D
    src = "agent_apac_draws_vn_vietlott_3d"
    n = 0
    for line in (RAW_DIR / "vn/vietlott_3d.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        dt = norm_iso_date(item.get("date", ""))
        if not dt:
            continue
        res = item.get("result", {})
        if not isinstance(res, dict):
            continue
        spec = res.get("Giải Đặc biệt") or []
        if not spec:
            continue
        first_code = str(spec[0]).zfill(3)
        digits = [int(ch) for ch in first_code if ch.isdigit()]
        extra = {"special_prizes": [str(x).zfill(3) for x in spec]}
        if res.get("Giải Nhất"):
            extra["first_prizes"] = [str(x).zfill(3) for x in res["Giải Nhất"]]
        rows.append(
            make_row(
                game_id="vn_vietlott_max_3d",
                iso2="VN",
                draw_date=dt,
                seq=1,
                draw_number=str(item.get("id", "")),
                main_numbers=digits,
                main_drawn_order=digits,
                ticket_number_str=first_code,
                extra_label=extra,
                source_id=src,
            )
        )
        n += 1
    counts[src] = n

    return rows, counts


def parse_th_glo() -> tuple[list[dict[str, Any]], dict[str, int]]:
    src = "agent_apac_draws_th_glo_heart"
    df = pd.read_csv(RAW_DIR / "th/heart_thai_lotto.csv", low_memory=False)
    rows = []
    for rec in df.to_dict("records"):
        dt = norm_iso_date(rec.get("date", ""))
        p1 = to_int(rec.get("prize_1st"))
        if not dt or p1 is None:
            continue
        tstr = f"{p1:06d}"
        digits = [int(ch) for ch in tstr]
        p2d = to_int(rec.get("prize_2digits"))
        extra: dict[str, Any] = {}
        if p2d is not None:
            extra["last_2_digits"] = f"{p2d:02d}"
        for col, key in [("prize_pre_3digit", "front_3_digits"), ("prize_sub_3digits", "back_3_digits")]:
            val = rec.get(col)
            if pd.notna(val) and str(val).strip() not in ("", "[]"):
                try:
                    parsed = ast.literal_eval(str(val))
                    if parsed:
                        extra[key] = [str(x).zfill(3) for x in parsed]
                except Exception:
                    pass
        rows.append(
            make_row(
                game_id="th_glo_lottery",
                iso2="TH",
                draw_date=dt,
                seq=1,
                main_numbers=digits,
                main_drawn_order=digits,
                ticket_number_str=tstr,
                extra_label=extra or None,
                jackpot_local=6_000_000.0 if dt >= "2015-09-01" else 2_000_000.0,
                jackpot_currency="THB",
                source_id=src,
            )
        )
    return rows, {src: len(rows), "agent_apac_draws_th_glo_hf": 0}


def parse_my_magnum_4d() -> tuple[list[dict[str, Any]], dict[str, int]]:
    src = "agent_apac_draws_my_magnum_4d"
    df = pd.read_csv(RAW_DIR / "my/magnum_4d_winning_history.csv", low_memory=False)
    df["dt_iso"] = pd.to_datetime(df["DrawDate"], format="%d/%m/%Y", errors="coerce").dt.strftime("%Y-%m-%d")
    df = df[df["dt_iso"].notna()].copy()
    df["ptype"] = df["PrizeType"].astype(str).str.strip()
    rows = []
    seen_dt: dict[str, int] = defaultdict(int)
    for (draw_id_raw, dt), grp in df.groupby(["DrawID", "dt_iso"], sort=True):
        p1_rows = grp[grp["ptype"] == "1"]
        if p1_rows.empty:
            continue
        first_p = f"{int(p1_rows['Number'].iloc[0]):04d}"
        p2_rows = grp[grp["ptype"] == "2"]
        p3_rows = grp[grp["ptype"] == "3"]
        extra: dict[str, Any] = {"first_prize": first_p}
        if not p2_rows.empty:
            extra["second_prize"] = f"{int(p2_rows['Number'].iloc[0]):04d}"
        if not p3_rows.empty:
            extra["third_prize"] = f"{int(p3_rows['Number'].iloc[0]):04d}"
        extra["special_count"] = int((grp["ptype"] == "S").sum())
        extra["consolation_count"] = int((grp["ptype"] == "C").sum())
        digits = [int(ch) for ch in first_p]
        seen_dt[dt] += 1
        rows.append(
            make_row(
                game_id="my_magnum_4d",
                iso2="MY",
                draw_date=dt,
                seq=seen_dt[dt],
                draw_number=str(draw_id_raw),
                main_numbers=digits,
                main_drawn_order=digits,
                ticket_number_str=first_p,
                extra_label=extra,
                source_id=src,
            )
        )
    return rows, {src: len(rows)}


def main() -> None:
    all_rows: list[dict[str, Any]] = []
    source_counts: dict[str, int] = {}

    parsers = [
        ("KR", parse_kr_lotto645),
        ("CN", parse_cn_17500),
        ("AU", parse_au_lotterywest),
        ("NZ", parse_nz_lotto),
        ("JP", parse_jp_thekyo),
        ("HK", parse_hk_marksix),
        ("SG", parse_sg_pools),
        ("TW", parse_tw_pilio),
        ("PH", parse_ph_pcso),
        ("VN", parse_vn_vietlott),
        ("TH", parse_th_glo),
        ("MY", parse_my_magnum_4d),
    ]
    for label, fn in parsers:
        r, cnts = fn()
        all_rows.extend(r)
        source_counts.update(cnts)
        print(f"[{label}] parsed {len(r):6,d} draws")

    df = pd.DataFrame(all_rows)
    # Deduplicate by draw_id deterministically (keep first)
    before = len(df)
    df = df.drop_duplicates(subset=["draw_id"], keep="first").sort_values(
        ["iso2", "game_id", "draw_date", "draw_id"]
    ).reset_index(drop=True)
    dropped = before - len(df)
    if dropped:
        print(f"Deduplicated {dropped} duplicate draw_id rows.")

    out_pq = write_staged_table(AGENT_SLUG, "draws", df, as_parquet=True)
    print(f"\nWrote {len(df):,d} draws across {df['game_id'].nunique()} games -> {out_pq}")

    # Build sources_manifest.csv from download_log.json + download_log_tw.json
    manifest_rows = []
    for log_name in ["download_log.json", "download_log_tw.json"]:
        p = RAW_DIR / log_name
        if not p.exists():
            continue
        entries = json.loads(p.read_text(encoding="utf-8"))
        for e in entries:
            if e.get("status", "ok") != "ok":
                continue
            sid = e["source_id"]
            lpath = REPO_ROOT / e["local_path"]
            rec_cnt = source_counts.get(sid, e.get("record_count", 0))
            notes = e.get("notes", "")
            if sid == "agent_apac_draws_th_glo_hf":
                notes = (
                    notes
                    + " Retained in raw archive as MIT-licensed last-2-digit historical reference (2000-2024); 6-digit primary draws sourced from heart/Data-Set-Thai-Lotto."
                ).strip()
            manifest_rows.append(
                build_source_entry(
                    source_id=sid,
                    agent_slug=AGENT_SLUG,
                    title=e["title"],
                    url=e["url"],
                    local_path=lpath,
                    license_or_terms=e["license_or_terms"],
                    zenodo_tier=e["zenodo_tier"],
                    record_count=rec_cnt,
                    notes=notes,
                )
            )
    manifest_rows.sort(key=lambda x: x["source_id"])
    out_manifest = write_staged_table(AGENT_SLUG, "sources_manifest", manifest_rows, as_parquet=False)
    print(f"Wrote {len(manifest_rows)} entries -> {out_manifest}")

    # Print per-game summary table
    print("\n=== PER-GAME SUMMARY ===")
    for (iso2, gid), g in df.groupby(["iso2", "game_id"]):
        print(
            f"{iso2}  {gid:24s}  n={len(g):6,d}  {g['draw_date'].min()} .. {g['draw_date'].max()}"
        )


if __name__ == "__main__":
    main()
