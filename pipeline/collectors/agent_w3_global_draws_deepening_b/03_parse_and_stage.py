#!/usr/bin/env python3
"""Step 3: Parse all Tier-1 & Tier-2 raw archives, enrich Wave-1/2 winner counts, and write staged tables.

Writes strictly inside data/staged/agent_w3_global_draws_deepening_b/:
  - draws.parquet
  - games.csv
  - game_rule_regimes.csv
  - sources_manifest.csv
"""

from __future__ import annotations

import gzip
import io
import json
import re
import sys
import zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from metadata_catalog import NEW_GAMES, NEW_REGIMES
from pipeline.schema import (
    DATA_CURATED,
    DATA_RAW,
    build_source_entry,
    json_int_list,
    make_draw_id,
    write_staged_table,
)

AGENT_SLUG = "agent_w3_global_draws_deepening_b"
RAW_DIR = DATA_RAW / AGENT_SLUG
MAX_DATE = "2026-12-22"
MIN_DATE = "1955-01-01"
HELSINKI = ZoneInfo("Europe/Helsinki")

MONTH_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
    "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def valid_date(dt: str | None) -> bool:
    if not dt or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", dt):
        return False
    return MIN_DATE <= dt <= MAX_DATE


def make_row(
    game_id: str,
    iso2: str,
    draw_date: str,
    seq: int | str,
    source_id: str,
    *,
    draw_id: str | None = None,
    draw_number: str = "",
    main_numbers: list[int] | None = None,
    main_drawn_order: list[int] | None = None,
    bonus_numbers: list[int] | None = None,
    ticket_number_str: str = "",
    extra_label: dict[str, Any] | str | None = None,
    jackpot_local: float | None = None,
    jackpot_currency: str = "",
    jackpot_winners: int | None = None,
    total_prize_pool_local: float | None = None,
    main_numbers_raw: str | None = None,
    bonus_numbers_raw: str | None = None,
) -> dict[str, Any]:
    if isinstance(extra_label, dict):
        cleaned_ex = {k: v for k, v in extra_label.items() if v is not None and v != ""}
        ex_str = json.dumps(cleaned_ex, separators=(",", ":"), ensure_ascii=False) if cleaned_ex else ""
    else:
        ex_str = str(extra_label or "").strip()
    return {
        "draw_id": draw_id or make_draw_id(game_id, draw_date, seq),
        "game_id": game_id,
        "iso2": iso2,
        "draw_date": draw_date,
        "draw_year": int(draw_date[:4]),
        "draw_number": str(draw_number or "").strip(),
        "main_numbers": main_numbers_raw if main_numbers_raw is not None else json_int_list(main_numbers, sort=True),
        "main_numbers_drawn_order": json_int_list(main_drawn_order, sort=False) if main_drawn_order else "",
        "bonus_numbers": bonus_numbers_raw if bonus_numbers_raw is not None else json_int_list(bonus_numbers, sort=True),
        "ticket_number_str": str(ticket_number_str or "").strip(),
        "extra_label": ex_str,
        "jackpot_local": float(jackpot_local) if jackpot_local is not None else None,
        "jackpot_currency": jackpot_currency if (jackpot_local is not None or total_prize_pool_local is not None) else "",
        "jackpot_winners": int(jackpot_winners) if jackpot_winners is not None else None,
        "total_prize_pool_local": float(total_prize_pool_local) if total_prize_pool_local is not None else None,
        "source_id": source_id,
    }


def safe_float(val: Any) -> float | None:
    if val is None:
        return None
    s = str(val).strip().replace(",", "").replace(" ", "")
    if not s or s in {"-", "--", "—", "nan", "None", "null"}:
        return None
    try:
        v = float(s)
        return v if v >= 0 else None
    except ValueError:
        return None


def safe_int(val: Any) -> int | None:
    if val is None:
        return None
    s = str(val).strip().replace(",", "").replace(" ", "")
    if not s or s in {"-", "--", "—", "nan", "None", "null"}:
        return None
    try:
        f = float(s)
        if f >= 0 and abs(f - round(f)) < 1e-6:
            return int(round(f))
    except ValueError:
        pass
    return None


def parse_de_date(val: Any, sheet_year: int) -> str | None:
    if pd.isna(val):
        return None
    if isinstance(val, (datetime, pd.Timestamp)):
        return val.strftime("%Y-%m-%d")
    s = str(val).strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.match(r"^(\d{1,2})\.(\d{1,2})\.(\d{2,4})?$", s)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
        yi = int(y) if y else sheet_year
        if yi < 100:
            yi = 1900 + yi if yi >= 50 else 2000 + yi
        try:
            return datetime(yi, mo, d).strftime("%Y-%m-%d")
        except ValueError:
            return None
    return None


def parse_de_int_or_jp(val: Any) -> int | None:
    if pd.isna(val):
        return None
    s = str(val).strip().lower()
    if s in {"", "-", "—", "keine werte", '"', "nan"}:
        return None
    if any(k in s for k in ("jp", "unbesetzt", "jackpot", "entf")):
        return 0
    s_clean = re.sub(r"[.,\s]", "", s)
    if re.fullmatch(r"\d+", s_clean):
        return int(s_clean)
    try:
        f = float(s.replace(",", "."))
        if f >= 0 and abs(f - round(f)) < 1e-6:
            return int(round(f))
    except Exception:
        pass
    return None


def parse_de_float(val: Any) -> float | None:
    if pd.isna(val):
        return None
    if isinstance(val, (int, float)):
        return float(val) if pd.notna(val) and val >= 0 else None
    s = str(val).strip().replace("€", "").replace("DM", "").replace("EUR", "").strip()
    if not s or s in {"-", '"'} or "keine" in s.lower():
        return None
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        v = float(s)
        return v if v >= 0 else None
    except Exception:
        return None


def parse_any_date(text: str) -> str | None:
    # YYYY-MM-DD
    m = re.search(r"\b(19\d{2}|20\d{2})-(\d{2})-(\d{2})\b", text)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    # (MM/DD/YYYY) in parentheses (Mozambique!)
    m = re.search(r"\((\d{2})/(\d{2})/(19\d{2}|20\d{2})\)", text)
    if m:
        return f"{m.group(3)}-{m.group(1)}-{m.group(2)}"
    # DD.MM.YYYY or DD/MM/YYYY
    m = re.search(r"\b(\d{1,2})[./](\d{1,2})[./](19\d{2}|20\d{2})\b", text)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    # DD Mon YYYY (e.g., 16 Jan 2014 or 21 October 2025)
    m = re.search(r"\b(\d{1,2})\s+([A-Za-z]+)\s+(19\d{2}|20\d{2})\b", text)
    if m:
        d, mon_s, y = int(m.group(1)), m.group(2).lower(), int(m.group(3))
        mo = MONTH_MAP.get(mon_s)
        if mo and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    return None


# ===========================================================================
# PARSERS — TIER 1
# ===========================================================================
def parse_china(src_counts: dict[str, int]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 1. Qilecai (7/30 + 1 same pool)
    sid = f"{AGENT_SLUG}_cn_cwl_qlc_17500"
    for line in (RAW_DIR / "cn/17500_7lc_asc.txt").read_text(encoding="utf-8", errors="replace").splitlines():
        t = line.strip().split()
        if len(t) < 10 or not valid_date(t[1]):
            continue
        main = [int(x) for x in t[2:9]]
        bonus = [int(t[9])]
        if len(set(main)) != 7 or any(not (1 <= x <= 30) for x in main) or not (1 <= bonus[0] <= 30) or bonus[0] in main:
            continue
        sales = safe_float(t[10]) if len(t) > 10 else None
        pool = safe_float(t[11]) if len(t) > 11 else None
        w1 = safe_int(t[12]) if len(t) > 12 else None
        p1 = safe_float(t[13]) if len(t) > 13 else None
        rows.append(make_row(
            "cn_cwl_qlc", "CN", t[1], 1, sid,
            draw_number=t[0], main_numbers=main, bonus_numbers=bonus,
            extra_label={"sales_cny": sales},
            jackpot_local=p1 if (p1 and p1 > 0) else None,
            jackpot_currency="CNY",
            jackpot_winners=w1,
            total_prize_pool_local=pool if (pool and pool > 0) else None,
        ))
        src_counts[sid] += 1

    # 2. 7-Star (Qixingcai: r01 7 digits 0-9 through 2020-10-09 -> r02 6 digits 0-9 + 1 bonus 0-14 from 2020-10-11)
    sid = f"{AGENT_SLUG}_cn_csl_qxc_17500"
    for line in (RAW_DIR / "cn/17500_7xc_asc.txt").read_text(encoding="utf-8", errors="replace").splitlines():
        t = line.strip().split()
        if len(t) < 9 or not valid_date(t[1]):
            continue
        dt = t[1]
        vals = [int(x) for x in t[2:9]]
        sales = safe_float(t[9]) if len(t) > 9 else None
        pool = safe_float(t[10]) if len(t) > 10 else None
        w1 = safe_int(t[11]) if len(t) > 11 else None
        p1 = safe_float(t[12]) if len(t) > 12 else None
        if dt <= "2020-10-09":
            if any(not (0 <= x <= 9) for x in vals):
                continue
            rows.append(make_row(
                "cn_csl_qxc", "CN", dt, 1, sid,
                draw_number=t[0], main_numbers=vals, main_drawn_order=vals,
                ticket_number_str="".join(str(x) for x in vals),
                extra_label={"sales_cny": sales},
                jackpot_local=p1 if (p1 and p1 > 0) else None,
                jackpot_currency="CNY",
                jackpot_winners=w1,
                total_prize_pool_local=pool if (pool and pool > 0) else None,
            ))
        else:
            front, back = vals[:6], vals[6]
            if any(not (0 <= x <= 9) for x in front) or not (0 <= back <= 14):
                continue
            rows.append(make_row(
                "cn_csl_qxc", "CN", dt, 1, sid,
                draw_number=t[0], main_numbers=front, main_drawn_order=front, bonus_numbers=[back],
                ticket_number_str="".join(str(x) for x in front) + f"+{back:02d}",
                extra_label={"sales_cny": sales},
                jackpot_local=p1 if (p1 and p1 > 0) else None,
                jackpot_currency="CNY",
                jackpot_winners=w1,
                total_prize_pool_local=pool if (pool and pool > 0) else None,
            ))
        src_counts[sid] += 1

    # 3. Happy 8 (Keno 20/80)
    sid = f"{AGENT_SLUG}_cn_cwl_kl8_17500"
    for line in (RAW_DIR / "cn/17500_kl8_asc.txt").read_text(encoding="utf-8", errors="replace").splitlines():
        t = line.strip().split()
        if len(t) < 22 or not valid_date(t[1]):
            continue
        main = [int(x) for x in t[2:22]]
        if len(set(main)) != 20 or any(not (1 <= x <= 80) for x in main):
            continue
        sales = safe_float(t[22]) if len(t) > 22 else None
        pool = safe_float(t[23]) if len(t) > 23 else None
        w1 = safe_int(t[24]) if len(t) > 24 else None
        p1 = safe_float(t[25]) if len(t) > 25 else None
        rows.append(make_row(
            "cn_cwl_kl8", "CN", t[1], 1, sid,
            draw_number=t[0], main_numbers=main,
            extra_label={"sales_cny": sales if (sales and sales > 0) else None},
            jackpot_local=p1 if (p1 and p1 > 0) else None,
            jackpot_currency="CNY",
            jackpot_winners=w1,
            total_prize_pool_local=pool if (pool and pool > 0) else None,
        ))
        src_counts[sid] += 1

    return rows


def parse_veikkaus(src_counts: dict[str, int]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def ts_date(ms: int) -> str:
        return datetime.fromtimestamp(ms / 1000.0, tz=HELSINKI).strftime("%Y-%m-%d")

    # 1. fi_keno (20/70, up to 3 draws/day)
    sid = f"{AGENT_SLUG}_fi_keno_api"
    data = json.loads(gzip.open(RAW_DIR / "fi/fi_keno_2002_2026.json.gz", "rt", encoding="utf-8").read())
    by_dt: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen_id: set[Any] = set()
    for d in data:
        if d.get("id") in seen_id or not d.get("results"):
            continue
        seen_id.add(d.get("id"))
        dt = ts_date(d["drawTime"])
        if valid_date(dt):
            by_dt[dt].append(d)
    for dt, items in sorted(by_dt.items()):
        items.sort(key=lambda x: (x.get("drawTime", 0), str(x.get("id", ""))))
        for seq, d in enumerate(items, 1):
            r0 = d["results"][0]
            main = [int(x) for x in r0.get("primary", [])]
            if len(main) != 20 or len(set(main)) != 20 or any(not (1 <= x <= 70) for x in main):
                continue
            sec = [int(x) for x in r0.get("secondary", []) if str(x).isdigit() and int(x) > 0]
            # Top prize tier winner count (11/11 or 10/10)
            w_top = None
            pts = d.get("prizeTiers") or []
            if pts:
                top_tier = pts[0]
                if top_tier.get("shareCount") is not None:
                    w_top = int(top_tier["shareCount"])
            rows.append(make_row(
                "fi_keno", "FI", dt, seq, sid,
                draw_number=str(d.get("id", "")),
                main_numbers=main,
                extra_label={
                    "brand": d.get("brandName") or d.get("name"),
                    "kunkkunumero": sec[0] if sec else None,
                    "top_tier_name": pts[0].get("name") if pts else None,
                },
                jackpot_winners=w_top,
            ))
            src_counts[sid] += 1

    # 2. fi_jokeri (6 digits 1978-01-07..1982-01-02; 7 digits 1982-01-09..2026-12-19)
    sid = f"{AGENT_SLUG}_fi_jokeri_api"
    data = json.loads(gzip.open(RAW_DIR / "fi/fi_jokeri_1978_2026.json.gz", "rt", encoding="utf-8").read())
    by_dt = defaultdict(list)
    seen_id = set()
    for d in data:
        if d.get("id") in seen_id or not d.get("results"):
            continue
        seen_id.add(d.get("id"))
        dt = ts_date(d["drawTime"])
        if valid_date(dt):
            by_dt[dt].append(d)
    for dt, items in sorted(by_dt.items()):
        items.sort(key=lambda x: (x.get("drawTime", 0), str(x.get("id", ""))))
        for seq, d in enumerate(items, 1):
            digs = [int(x) for x in d["results"][0].get("primary", [])]
            exp_len = 6 if dt <= "1982-01-02" else 7
            if len(digs) != exp_len or any(not (0 <= x <= 9) for x in digs):
                continue
            pts = d.get("prizeTiers") or []
            w_top = int(pts[0]["shareCount"]) if (pts and pts[0].get("shareCount") is not None) else None
            amt = (float(pts[0]["shareAmount"]) / 100.0) if (pts and pts[0].get("shareAmount") and float(pts[0]["shareAmount"]) > 0) else None
            rows.append(make_row(
                "fi_jokeri", "FI", dt, seq, sid,
                draw_number=str(d.get("id", "")),
                main_numbers=digs, main_drawn_order=digs,
                ticket_number_str="".join(str(x) for x in digs),
                extra_label={"brand": d.get("brandName") or d.get("name")},
                jackpot_local=amt, jackpot_currency="EUR",
                jackpot_winners=w_top,
            ))
            src_counts[sid] += 1

    # 3. fi_kaikki_tai_ei_mitaan (12/24, Onnenapila 1..4 from 2018-10-01)
    sid = f"{AGENT_SLUG}_fi_aon_api"
    data = json.loads(gzip.open(RAW_DIR / "fi/fi_aon_2017_2026.json.gz", "rt", encoding="utf-8").read())
    seen_dt: set[str] = set()
    for d in sorted(data, key=lambda x: x.get("drawTime", 0)):
        if not d.get("results"):
            continue
        dt = ts_date(d["drawTime"])
        if not valid_date(dt) or dt in seen_dt:
            continue
        r0 = d["results"][0]
        main = [int(x) for x in r0.get("primary", [])]
        sec = [int(x) for x in r0.get("secondary", []) if str(x).isdigit()]
        if len(main) != 12 or len(set(main)) != 12 or any(not (1 <= x <= 24) for x in main):
            continue
        if dt <= "2018-09-30":
            bonus = []
        else:
            if len(sec) != 1 or not (1 <= sec[0] <= 4):
                continue
            bonus = sec
        seen_dt.add(dt)
        pts = d.get("prizeTiers") or []
        w_top = int(pts[0]["shareCount"]) if (pts and pts[0].get("shareCount") is not None) else None
        rows.append(make_row(
            "fi_kaikki_tai_ei_mitaan", "FI", dt, 1, sid,
            draw_number=str(d.get("id", "")),
            main_numbers=main, bonus_numbers=bonus,
            jackpot_winners=w_top,
        ))
        src_counts[sid] += 1

    return rows


def parse_norsk_tipping(src_counts: dict[str, int]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 1. no_keno (20/70 in drawn order)
    sid = f"{AGENT_SLUG}_no_keno_api"
    data = json.loads(gzip.open(RAW_DIR / "no/no_keno_2007_2026.json.gz", "rt", encoding="utf-8").read())
    seen: set[str] = set()
    for d in sorted(data, key=lambda x: (str(x.get("drawDate", "")), x.get("drawId", 0))):
        dt = str(d.get("drawDate", ""))[:10]
        if not valid_date(dt) or dt in seen:
            continue
        wn = sorted([x for x in (d.get("winnerNumber") or []) if x.get("type") == 1 and str(x.get("number", "")).isdigit()], key=lambda x: x.get("drawOrder", 0))
        ord_nums = [int(x["number"]) for x in wn]
        if len(ord_nums) != 20 or len(set(ord_nums)) != 20 or any(not (1 <= x <= 70) for x in ord_nums):
            continue
        seen.add(dt)
        # Extract level-10 (10/10) winners if present in kenoPrize
        w10 = None
        for kp in (d.get("kenoPrize") or []):
            for kl in (kp.get("kenoLevel") or []):
                for cs in (kl.get("correctSelectionsKeno") or []):
                    if cs.get("numberOfCorrectSelections") == 10 and cs.get("numberOfWinners") is not None:
                        w10 = int(cs["numberOfWinners"])
                        break
        turn = safe_float(d.get("turnover"))
        rows.append(make_row(
            "no_keno", "NO", dt, 1, sid,
            draw_number=str(d.get("drawId", "")),
            main_numbers=ord_nums, main_drawn_order=ord_nums,
            extra_label={"turnover_nok": turn if (turn and turn > 0) else None},
            jackpot_winners=w10,
        ))
        src_counts[sid] += 1

    # 2. no_extra (47/75 in drawn order + 6 Extra-kandidaten)
    sid = f"{AGENT_SLUG}_no_extra_api"
    data = json.loads(gzip.open(RAW_DIR / "no/no_extra_1996_2026.json.gz", "rt", encoding="utf-8").read())
    seen = set()
    for d in sorted(data, key=lambda x: (str(x.get("drawDate", "")), x.get("drawId", 0))):
        dt = str(d.get("drawDate", ""))[:10]
        if not valid_date(dt) or dt in seen:
            continue
        wn = d.get("winnerNumber") or []
        t1 = sorted([x for x in wn if x.get("type") == 1 and str(x.get("number", "")).isdigit()], key=lambda x: x.get("drawOrder", 0))
        t3 = sorted([x for x in wn if x.get("type") == 3 and str(x.get("number", "")).isdigit()], key=lambda x: x.get("drawOrder", 0))
        ord_nums = [int(x["number"]) for x in t1]
        cand = [int(x["number"]) for x in t3]
        if len(ord_nums) != 47 or len(set(ord_nums)) != 47 or any(not (1 <= x <= 75) for x in ord_nums):
            continue
        seen.add(dt)
        w_brett, v_brett = None, None
        for p in (d.get("prize") or []):
            nm = str(p.get("name", "")).lower()
            if "første brett" in nm or "forste brett" in nm:
                w_brett = safe_int(p.get("winners"))
                v_brett = safe_float(p.get("value"))
                break
        turn = safe_float(d.get("turnover"))
        rows.append(make_row(
            "no_extra", "NO", dt, 1, sid,
            draw_number=str(d.get("drawId", "")),
            main_numbers=ord_nums, main_drawn_order=ord_nums,
            extra_label={
                "extra_kandidaten": cand if cand else None,
                "turnover_nok": turn if (turn and turn > 0) else None,
            },
            jackpot_local=v_brett if (v_brett and v_brett > 0) else None,
            jackpot_currency="NOK",
            jackpot_winners=w_brett,
        ))
        src_counts[sid] += 1

    return rows


def parse_germany(curated_de: pd.DataFrame, src_counts: dict[str, int]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 1. Lotto Bayern archiv_keno.zip -> de_keno & de_plus_5 (2004-02-02..2026-12-21)
    sid_lb = f"{AGENT_SLUG}_de_lottobayern_keno_plus5"
    with zipfile.ZipFile(RAW_DIR / "de/lottobayern_archiv_keno.zip") as zf:
        # keno.txt
        seen_k: set[str] = set()
        for ln in zf.read("keno.txt").decode("latin1", errors="replace").splitlines()[1:]:
            parts = ln.strip().split("\t")
            if len(parts) < 24:
                continue
            try:
                dt = f"{int(parts[2]):04d}-{int(parts[1]):02d}-{int(parts[0]):02d}"
                ord_nums = [int(x) for x in parts[4:24]]
            except ValueError:
                continue
            if not valid_date(dt) or dt in seen_k:
                continue
            if len(set(ord_nums)) != 20 or any(not (1 <= x <= 70) for x in ord_nums):
                continue
            seen_k.add(dt)
            rows.append(make_row(
                "de_keno", "DE", dt, 1, sid_lb,
                draw_number=parts[3].strip(),
                main_numbers=ord_nums, main_drawn_order=ord_nums,
            ))
            src_counts[sid_lb] += 1

        # plus5.txt
        seen_p: set[str] = set()
        for ln in zf.read("plus5.txt").decode("latin1", errors="replace").splitlines()[1:]:
            parts = ln.strip().split("\t")
            if len(parts) < 5:
                continue
            try:
                dt = f"{int(parts[2]):04d}-{int(parts[1]):02d}-{int(parts[0]):02d}"
            except ValueError:
                continue
            num_s = parts[4].strip()
            if not valid_date(dt) or dt in seen_p or not re.fullmatch(r"\d{1,5}", num_s):
                continue
            num_s = num_s.zfill(5)
            digs = [int(ch) for ch in num_s]
            seen_p.add(dt)
            rows.append(make_row(
                "de_plus_5", "DE", dt, 1, sid_lb,
                draw_number=parts[3].strip(),
                main_numbers=digs, main_drawn_order=digs,
                ticket_number_str=num_s,
            ))
            src_counts[sid_lb] += 1

    # 2. WestLotto Spiel 77 (1975-2022) & SUPER 6 (1991-2022)
    def parse_wl_digits(zip_rel: str, game_id: str, n_digits: int, sid: str) -> None:
        with zipfile.ZipFile(RAW_DIR / zip_rel) as zf:
            xl = pd.ExcelFile(io.BytesIO(zf.read(zf.namelist()[0])))
            by_dt: dict[str, dict[str, Any]] = {}
            for sn in xl.sheet_names:
                m_yr = re.search(r"(\d{2,4})$", sn)
                if not m_yr:
                    continue
                yr = int(m_yr.group(1))
                if yr < 100:
                    yr = 1900 + yr if yr >= 50 else 2000 + yr
                df = pd.read_excel(xl, sheet_name=sn, header=None)
                hdr = {
                    c: " ".join(str(df.iloc[r, c]) for r in range(min(8, len(df))) if pd.notna(df.iloc[r, c])).lower()
                    for c in range(min(22, df.shape[1]))
                }
                has_z = any("ziehung" in hdr.get(c, "") for c in range(4))
                d0 = 3 if has_z else 2
                eins_c = next((c for c in range(d0 + n_digits, min(15, df.shape[1])) if "spieleinsatz" in hdr.get(c, "")), None)
                for r in range(5, len(df)):
                    dt = parse_de_date(df.iloc[r, 1], yr)
                    if not valid_date(dt):
                        continue
                    digs = []
                    for c in range(d0, d0 + n_digits):
                        v = df.iloc[r, c]
                        if pd.notna(v):
                            try:
                                vi = int(float(v))
                                if 0 <= vi <= 9:
                                    digs.append(vi)
                            except Exception:
                                pass
                    if len(digs) != n_digits:
                        continue
                    w = parse_de_int_or_jp(df.iloc[r, eins_c + 1]) if (eins_c is not None and eins_c + 1 < df.shape[1]) else None
                    eins = parse_de_float(df.iloc[r, eins_c]) if eins_c is not None else None
                    jp = None
                    ccy = "DEM" if dt < "2002-01-01" else "EUR"
                    if game_id == "de_spiel_77" and eins_c is not None:
                        if eins_c + 2 < df.shape[1]:
                            jp = parse_de_float(df.iloc[r, eins_c + 2])
                        if jp is None and eins_c + 3 < df.shape[1]:
                            jp = parse_de_float(df.iloc[r, eins_c + 3])
                    elif game_id == "de_super_6":
                        jp = 100000.0
                    by_dt[dt] = make_row(
                        game_id, "DE", dt, 1, sid,
                        main_numbers=digs, main_drawn_order=digs,
                        ticket_number_str="".join(str(x) for x in digs),
                        extra_label={f"sales_{ccy.lower()}": eins} if eins else None,
                        jackpot_local=jp if (jp and jp > 0) else None,
                        jackpot_currency=ccy,
                        jackpot_winners=w,
                    )
            for dt in sorted(by_dt):
                rows.append(by_dt[dt])
                src_counts[sid] += 1

    parse_wl_digits("de/westlotto_spiel77.zip", "de_spiel_77", 7, f"{AGENT_SLUG}_de_westlotto_spiel77")
    parse_wl_digits("de/westlotto_super6.zip", "de_super_6", 6, f"{AGENT_SLUG}_de_westlotto_super6")

    # 3. WestLotto Lotto 6aus49 (1955-2021) — EXACT BALL-VERIFIED WINNER-COUNT ENRICHMENT on de_lotto_6aus49!
    sid_649 = f"{AGENT_SLUG}_de_westlotto_lotto6aus49"
    cur_map: dict[tuple[str, str], dict[str, Any]] = {}
    for rec in curated_de.to_dict(orient="records"):
        if pd.isna(rec.get("jackpot_winners")):
            cur_map[(str(rec["draw_date"]), str(rec["main_numbers"]))] = rec

    with zipfile.ZipFile(RAW_DIR / "de/westlotto_lotto6aus49.zip") as zf:
        xl = pd.ExcelFile(io.BytesIO(zf.read(zf.namelist()[0])))
        enriched_dids: set[str] = set()
        for sn in xl.sheet_names:
            m_yr = re.search(r"(19\d{2}|20\d{2})", sn)
            if not m_yr:
                continue
            yr = int(m_yr.group(1))
            df = pd.read_excel(xl, sheet_name=sn, header=None)
            hdr = {
                c: " ".join(str(df.iloc[r, c]) for r in range(min(8, len(df))) if pd.notna(df.iloc[r, c])).lower()
                for c in range(min(20, df.shape[1]))
            }
            has_z = any("ziehung" in hdr.get(c, "") for c in range(4))
            b0 = 3 if has_z else 2
            eins_c = next((c for c in range(b0 + 6, min(15, df.shape[1])) if "spieleinsatz" in hdr.get(c, "")), None)
            if eins_c is None:
                continue
            for r in range(5, len(df)):
                dt = parse_de_date(df.iloc[r, 1], yr)
                if not valid_date(dt):
                    continue
                ord_b = []
                for c in range(b0, b0 + 6):
                    v = df.iloc[r, c]
                    if pd.notna(v):
                        try:
                            vi = int(float(v))
                            if 1 <= vi <= 49:
                                ord_b.append(vi)
                        except Exception:
                            pass
                if len(ord_b) != 6 or len(set(ord_b)) != 6:
                    continue
                mn_json = json_int_list(ord_b, sort=True)
                match = cur_map.get((dt, mn_json))
                if not match or match["draw_id"] in enriched_dids:
                    continue
                w = parse_de_int_or_jp(df.iloc[r, eins_c + 1])
                if w is None:
                    continue
                amt = parse_de_float(df.iloc[r, eins_c + 2]) if eins_c + 2 < df.shape[1] else None
                eins = parse_de_float(df.iloc[r, eins_c])
                ccy = "DEM" if dt < "2002-01-01" else "EUR"
                enriched_dids.add(match["draw_id"])
                rows.append(make_row(
                    "de_lotto_6aus49", "DE", dt, 1, sid_649,
                    draw_id=match["draw_id"],
                    draw_number=str(match.get("draw_number") or ""),
                    main_numbers_raw=mn_json,
                    main_drawn_order=ord_b,
                    bonus_numbers_raw=str(match.get("bonus_numbers") or ""),
                    extra_label={f"sales_{ccy.lower()}": eins} if eins else None,
                    jackpot_local=amt if (amt and amt > 0) else None,
                    jackpot_currency=ccy,
                    jackpot_winners=w,
                ))
                src_counts[sid_649] += 1

    return rows


def parse_poland_and_hf(
    curated_mini: pd.DataFrame,
    curated_ed: pd.DataFrame,
    src_counts: dict[str, int],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def load_hf_map(rel: str) -> dict[tuple[str, str], dict[str, Any]]:
        df = pd.read_csv(RAW_DIR / rel)
        m = {}
        num_cols = [c for c in df.columns if re.fullmatch(r"n\d+", c)]
        for rec in df.to_dict(orient="records"):
            dt = str(rec["draw_date"]).strip()[:10]
            nums = [int(rec[c]) for c in num_cols]
            mn = json_int_list(nums, sort=True)
            m[(dt, mn)] = rec
        return m

    # 1. pl_ekstra_pensja (MBNet drawn order + HF winners/jackpots)
    sid_mb = f"{AGENT_SLUG}_pl_mbnet_ekstra_pensja"
    sid_hf = f"{AGENT_SLUG}_hf_pl_ekstra_pensja"
    hf_ep = load_hf_map("pl/hf_pl_ekstra_pensja_results.csv")
    df_ep = pd.read_csv(RAW_DIR / "pl/mbnet_ekstra_pensja_kolejnosc.csv", sep=";", dtype=str, keep_default_na=False)
    seen: set[str] = set()
    for rec in df_ep.to_dict(orient="records"):
        dt = rec["data"].strip()[:10]
        if not valid_date(dt) or dt in seen:
            continue
        ord_m = [int(x) for x in rec["liczby"].split(",") if x.strip().isdigit()]
        b = [int(x) for x in rec["dodatkowe"].split(",") if x.strip().isdigit()]
        if len(ord_m) != 5 or len(set(ord_m)) != 5 or any(not (1 <= x <= 35) for x in ord_m) or len(b) != 1 or not (1 <= b[0] <= 4):
            continue
        seen.add(dt)
        mn_json = json_int_list(ord_m, sort=True)
        hf = hf_ep.get((dt, mn_json))
        w = safe_int(hf.get("jackpot_winners")) if hf else None
        jp = safe_float(hf.get("jackpot")) if hf else None
        if hf:
            src_counts[sid_hf] += 1
        rows.append(make_row(
            "pl_ekstra_pensja", "PL", dt, 1, sid_mb,
            draw_number=rec["numer"].strip(),
            main_numbers=ord_m, main_drawn_order=ord_m, bonus_numbers=b,
            jackpot_local=jp if (jp and jp > 0) else None, jackpot_currency="PLN",
            jackpot_winners=w,
        ))
        src_counts[sid_mb] += 1

    # 2. pl_ekstra_premia
    sid_mb = f"{AGENT_SLUG}_pl_mbnet_ekstra_premia"
    sid_hf = f"{AGENT_SLUG}_hf_pl_ekstra_premia"
    hf_pr = load_hf_map("pl/hf_pl_ekstra_premia_results.csv")
    df_pr = pd.read_csv(RAW_DIR / "pl/mbnet_ekstra_premia_kolejnosc.csv", sep=";", dtype=str, keep_default_na=False)
    seen = set()
    for rec in df_pr.to_dict(orient="records"):
        dt = rec["data"].strip()[:10]
        if not valid_date(dt) or dt in seen:
            continue
        ord_m = [int(x) for x in rec["liczby"].split(",") if x.strip().isdigit()]
        b = [int(x) for x in rec["dodatkowe"].split(",") if x.strip().isdigit()]
        if len(ord_m) != 5 or len(set(ord_m)) != 5 or any(not (1 <= x <= 35) for x in ord_m) or len(b) != 1 or not (1 <= b[0] <= 4):
            continue
        seen.add(dt)
        mn_json = json_int_list(ord_m, sort=True)
        hf = hf_pr.get((dt, mn_json))
        w = safe_int(hf.get("jackpot_winners")) if hf else None
        jp = safe_float(hf.get("jackpot")) if hf else None
        if hf:
            src_counts[sid_hf] += 1
        rows.append(make_row(
            "pl_ekstra_premia", "PL", dt, 1, sid_mb,
            draw_number=rec["numer"].strip(),
            main_numbers=ord_m, main_drawn_order=ord_m, bonus_numbers=b,
            jackpot_local=jp if (jp and jp > 0) else None, jackpot_currency="PLN",
            jackpot_winners=w,
        ))
        src_counts[sid_mb] += 1

    # 3. pl_lotto_plus
    sid_mb = f"{AGENT_SLUG}_pl_mbnet_lotto_plus"
    sid_hf = f"{AGENT_SLUG}_hf_pl_lotto_plus"
    hf_lp = load_hf_map("pl/hf_pl_lotto_plus_results.csv")
    df_lp = pd.read_csv(RAW_DIR / "pl/mbnet_lotto_plus_kolejnosc.csv", sep=";", dtype=str, keep_default_na=False)
    seen = set()
    for rec in df_lp.to_dict(orient="records"):
        dt = rec["data"].strip()[:10]
        if not valid_date(dt) or dt in seen:
            continue
        ord_m = [int(x) for x in rec["liczby"].split(",") if x.strip().isdigit()]
        if len(ord_m) != 6 or len(set(ord_m)) != 6 or any(not (1 <= x <= 49) for x in ord_m):
            continue
        seen.add(dt)
        mn_json = json_int_list(ord_m, sort=True)
        hf = hf_lp.get((dt, mn_json))
        w = safe_int(hf.get("jackpot_winners")) if hf else None
        jp = safe_float(hf.get("jackpot")) if hf else None
        if hf:
            src_counts[sid_hf] += 1
        rows.append(make_row(
            "pl_lotto_plus", "PL", dt, 1, sid_mb,
            draw_number=rec["numer"].strip(),
            main_numbers=ord_m, main_drawn_order=ord_m,
            jackpot_local=jp if (jp and jp > 0) else None, jackpot_currency="PLN",
            jackpot_winners=w,
        ))
        src_counts[sid_mb] += 1

    # 4. pl_kaskada (12/24, up to 2 draws/day)
    sid_ka = f"{AGENT_SLUG}_pl_mbnet_kaskada"
    df_ka = pd.read_csv(RAW_DIR / "pl/mbnet_kaskada_kolejnosc.csv", sep=";", dtype=str, keep_default_na=False)
    by_dt_ka: dict[str, list[dict[str, str]]] = defaultdict(list)
    for rec in df_ka.to_dict(orient="records"):
        dt = rec["data"].strip()[:10]
        if valid_date(dt):
            by_dt_ka[dt].append(rec)
    for dt, items in sorted(by_dt_ka.items()):
        items.sort(key=lambda r: int(r["numer"]) if r["numer"].isdigit() else 0)
        for seq, rec in enumerate(items, 1):
            ord_m = [int(x) for x in rec["liczby"].split(",") if x.strip().isdigit()]
            if len(ord_m) != 12 or len(set(ord_m)) != 12 or any(not (1 <= x <= 24) for x in ord_m):
                continue
            rows.append(make_row(
                "pl_kaskada", "PL", dt, seq, sid_ka,
                draw_number=rec["numer"].strip(),
                main_numbers=ord_m, main_drawn_order=ord_m,
                extra_label={"draw_time": rec.get("godzina", "").strip() or None},
            ))
            src_counts[sid_ka] += 1

    # 5. Enrichment: pl_mini_lotto (HF CC BY 4.0 winners)
    sid_ml = f"{AGENT_SLUG}_hf_pl_mini_lotto"
    hf_ml = load_hf_map("enrichment/hf_pl_mini_lotto_results.csv")
    for rec in curated_mini.to_dict(orient="records"):
        if pd.notna(rec.get("jackpot_winners")):
            continue
        hf = hf_ml.get((str(rec["draw_date"]), str(rec["main_numbers"])))
        if not hf:
            continue
        w = safe_int(hf.get("jackpot_winners"))
        if w is None:
            continue
        jp = safe_float(hf.get("jackpot"))
        rows.append(make_row(
            "pl_mini_lotto", "PL", str(rec["draw_date"]), 1, sid_ml,
            draw_id=str(rec["draw_id"]),
            draw_number=str(rec.get("draw_number") or hf.get("draw_number") or ""),
            main_numbers_raw=str(rec["main_numbers"]),
            jackpot_local=jp if (jp and jp > 0) else None, jackpot_currency="PLN",
            jackpot_winners=w,
        ))
        src_counts[sid_ml] += 1

    # 6. Enrichment: eu_eurodreams (HF CC BY 4.0 winners)
    sid_ed = f"{AGENT_SLUG}_hf_eurodreams"
    hf_ed = load_hf_map("enrichment/hf_eurodreams_results.csv")
    for rec in curated_ed.to_dict(orient="records"):
        if pd.notna(rec.get("jackpot_winners")):
            continue
        hf = hf_ed.get((str(rec["draw_date"]), str(rec["main_numbers"])))
        if not hf:
            continue
        w = safe_int(hf.get("jackpot_winners"))
        if w is None:
            continue
        jp = safe_float(hf.get("jackpot"))
        rows.append(make_row(
            "eu_eurodreams", "INTL", str(rec["draw_date"]), 1, sid_ed,
            draw_id=str(rec["draw_id"]),
            draw_number=str(rec.get("draw_number") or hf.get("draw_number") or ""),
            main_numbers_raw=str(rec["main_numbers"]),
            bonus_numbers_raw=str(rec.get("bonus_numbers") or ""),
            jackpot_local=jp if (jp and jp > 0) else None, jackpot_currency="EUR",
            jackpot_winners=w,
        ))
        src_counts[sid_ed] += 1

    return rows


def parse_italy_japan_korea(src_counts: dict[str, int]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 1. Italy MillionDAY (5/55)
    sid = f"{AGENT_SLUG}_it_millionday_gh"
    df_md = pd.read_csv(RAW_DIR / "it/it_millionday_mrjonam91.csv")
    seen: set[str] = set()
    for rec in df_md.to_dict(orient="records"):
        dt = str(rec["date"]).strip()[:10]
        if not valid_date(dt) or dt in seen:
            continue
        nums = [int(rec[f"n{i}"]) for i in range(1, 6)]
        if len(set(nums)) != 5 or any(not (1 <= x <= 55) for x in nums):
            continue
        seen.add(dt)
        rows.append(make_row("it_millionday", "IT", dt, 1, sid, main_numbers=nums))
        src_counts[sid] += 1

    # 2. Italy VinciCasa (5/40)
    sid = f"{AGENT_SLUG}_it_vincicasa_gh"
    df_vc = pd.read_csv(RAW_DIR / "it/it_vincicasa_jamesnuvola.csv")
    seen = set()
    for rec in df_vc.to_dict(orient="records"):
        dt = str(rec["data"]).strip()[:10]
        if not valid_date(dt) or dt in seen:
            continue
        nums = [int(rec[f"n{i}"]) for i in range(1, 6)]
        if len(set(nums)) != 5 or any(not (1 <= x <= 40) for x in nums):
            continue
        seen.add(dt)
        rows.append(make_row("it_vincicasa", "IT", dt, 1, sid, main_numbers=nums))
        src_counts[sid] += 1

    # 3. Japan BINGO 5 (8/40 structured grid + exact 1st-7th winners & payouts)
    sid = f"{AGENT_SLUG}_jp_bingo5_lotolife"
    txt = (RAW_DIR / "jp/lotolife_bingo5.csv").read_bytes().decode("cp932", errors="replace")
    seen = set()
    for ln in txt.splitlines()[1:]:
        parts = [p.strip() for p in ln.split(",")]
        if len(parts) < 12:
            continue
        dt = parts[1][:10]
        if not valid_date(dt) or dt in seen:
            continue
        try:
            nums = [int(x) for x in parts[2:10]]
        except ValueError:
            continue
        if len(set(nums)) != 8 or any(not (1 <= x <= 40) for x in nums):
            continue
        seen.add(dt)
        w1 = safe_int(parts[10])
        p1 = safe_float(parts[11])
        rows.append(make_row(
            "jp_bingo_5", "JP", dt, 1, sid,
            draw_number=parts[0],
            main_numbers=nums, main_drawn_order=nums,
            jackpot_local=p1 if (p1 and p1 > 0) else None, jackpot_currency="JPY",
            jackpot_winners=w1,
        ))
        src_counts[sid] += 1

    # 4. South Korea Pension Lottery 720+ (Official DHLottery API)
    sid = f"{AGENT_SLUG}_kr_pension_720_api"
    kr = json.loads(gzip.open(RAW_DIR / "kr/kr_pension_720_official_api.json.gz", "rt", encoding="utf-8").read())
    seen_ep: set[int] = set()
    for rec in kr["rows"]:
        if int(rec.get("wnSqNo", 0)) != 1:
            continue
        ep = int(rec["psltEpsd"])
        if ep in seen_ep:
            continue
        ymd = str(rec.get("psltRflYmd", "")).strip()
        if not re.fullmatch(r"\d{8}", ymd):
            continue
        dt = f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:8]}"
        if not valid_date(dt):
            continue
        grp = safe_int(rec.get("wnBndNo"))
        val = str(rec.get("wnRnkVl", "")).strip().zfill(6)
        if grp is None or not (1 <= grp <= 5) or not re.fullmatch(r"\d{6}", val):
            continue
        digs = [int(ch) for ch in val]
        seen_ep.add(ep)
        rows.append(make_row(
            "kr_pension_720", "KR", dt, 1, sid,
            draw_number=str(ep),
            main_numbers=digs, main_drawn_order=digs, bonus_numbers=[grp],
            ticket_number_str=f"{grp}-{val}",
            extra_label={
                "store_winners": safe_int(rec.get("wnStoreCnt")),
                "internet_winners": safe_int(rec.get("wnInternetCnt")),
            },
            jackpot_local=safe_float(rec.get("wnAmt")), jackpot_currency="KRW",
            jackpot_winners=safe_int(rec.get("wnTotalCnt")),
        ))
        src_counts[sid] += 1

    return rows


# ===========================================================================
# PARSERS — TIER 2 (Taiwan Pilio, South Africa ZAR Jackpot Enrichment, LotteryExtreme)
# ===========================================================================
def parse_taiwan(src_counts: dict[str, int]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    date_re_short = re.compile(r"(\d{2})/(\d{2})\s+(\d{2})\(")
    date_re_full = re.compile(r"(20\d{2})/(\d{2})/(\d{2})")

    # 3-Star & 4-Star
    for rel, gid, k, sid in [
        ("tw/pilio_tw_3star.json.gz", "tw_3_star", 3, f"{AGENT_SLUG}_tw_3star_pilio"),
        ("tw/pilio_tw_4star.json.gz", "tw_4_star", 4, f"{AGENT_SLUG}_tw_4star_pilio"),
    ]:
        d = json.loads(gzip.open(RAW_DIR / rel, "rt", encoding="utf-8").read())
        seen: set[str] = set()
        for item in d["rows"]:
            cells = item["cells"]
            if len(cells) < 2:
                continue
            m = date_re_short.search(cells[0])
            if not m:
                continue
            mm, dd, yy = int(m.group(1)), int(m.group(2)), int(m.group(3))
            yyyy = 2000 + yy if yy < 90 else 1900 + yy
            dt = f"{yyyy:04d}-{mm:02d}-{dd:02d}"
            if not valid_date(dt) or dt in seen:
                continue
            # Extract digits BEFORE any '(' note like '(開8次)'
            num_part = cells[1].split("(")[0]
            digs = [int(x) for x in re.findall(r"\d", num_part)]
            if len(digs) != k or any(not (0 <= x <= 9) for x in digs):
                continue
            seen.add(dt)
            rows.append(make_row(
                gid, "TW", dt, 1, sid,
                main_numbers=digs, main_drawn_order=digs,
                ticket_number_str="".join(str(x) for x in digs),
            ))
            src_counts[sid] += 1

    # Win-Win 12/24
    sid = f"{AGENT_SLUG}_tw_winwin_pilio"
    d = json.loads(gzip.open(RAW_DIR / "tw/pilio_tw_winwin.json.gz", "rt", encoding="utf-8").read())
    seen = set()
    for item in d["rows"]:
        cells = item["cells"]
        if len(cells) < 2:
            continue
        m = date_re_full.search(cells[0])
        if not m:
            continue
        dt = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        if not valid_date(dt) or dt < "2018-04-23" or dt in seen:
            continue
        nums = [int(x) for x in re.findall(r"\d+", cells[1])]
        if len(nums) != 12 or len(set(nums)) != 12 or any(not (1 <= x <= 24) for x in nums):
            continue
        seen.add(dt)
        rows.append(make_row("tw_win_win", "TW", dt, 1, sid, main_numbers=nums))
        src_counts[sid] += 1

    return rows


def parse_south_africa_jackpots(curated_za: pd.DataFrame, src_counts: dict[str, int]) -> list[dict[str, Any]]:
    """Enrich curated za_powerball with unbiased ZAR advertised jackpot_local & Roll/Won status (leaving jackpot_winners NULL to prevent selection bias)."""
    rows: list[dict[str, Any]] = []
    sid = f"{AGENT_SLUG}_za_powerball_winners"
    cur_map: dict[tuple[str, str], dict[str, Any]] = {}
    for rec in curated_za.to_dict(orient="records"):
        if pd.isna(rec.get("jackpot_local")):
            cur_map[(str(rec["draw_date"]), str(rec["main_numbers"]))] = rec

    d = json.loads(gzip.open(RAW_DIR / "za/za_powerball_winners_2009_2026.json.gz", "rt", encoding="utf-8").read())
    enriched: set[str] = set()
    for r in d["rows"]:
        dt = parse_any_date(r["date_text"])
        if not valid_date(dt):
            continue
        nums = [int(x) for x in re.findall(r"\d+", r["nums_text"])]
        if len(nums) != 6:
            continue
        mn_json = json_int_list(nums[:5], sort=True)
        match = cur_map.get((dt, mn_json))
        if not match or match["draw_id"] in enriched:
            continue
        jp = safe_float(re.sub(r"[^0-9.]", "", r["jackpot_text"]))
        if jp is None or jp <= 0:
            continue
        status = "Roll" if "roll" in r["status_text"].lower() else "Won"
        enriched.add(match["draw_id"])
        rows.append(make_row(
            "za_powerball", "ZA", dt, 1, sid,
            draw_id=str(match["draw_id"]),
            draw_number=str(match.get("draw_number") or ""),
            main_numbers_raw=mn_json,
            bonus_numbers_raw=str(match.get("bonus_numbers") or ""),
            extra_label={"jackpot_status": status},
            jackpot_local=jp, jackpot_currency="ZAR",
            jackpot_winners=None,
        ))
        src_counts[sid] += 1
    return rows


def iter_le_cy_blocks(rel: str) -> list[tuple[str, str]]:
    """Extract (header_text, body_text) pairs from standard LotteryExtreme .cy rows."""
    d = json.loads(gzip.open(RAW_DIR / rel, "rt", encoding="utf-8").read())
    out: list[tuple[str, str]] = []
    for _, html in sorted(d["months"].items()):
        soup = BeautifulSoup(html, "html.parser")
        for tbl in soup.find_all("table"):
            trs = tbl.find_all("tr", recursive=False)
            if not trs:
                tb = tbl.find("tbody")
                trs = tb.find_all("tr", recursive=False) if tb else tbl.find_all("tr")
            i = 0
            while i < len(trs):
                if "cy" in (trs[i].get("class") or []):
                    hdr = re.sub(r"\s+", " ", trs[i].get_text(" ", strip=True))
                    body = re.sub(r"\s+", " ", trs[i + 1].get_text(" ", strip=True)) if i + 1 < len(trs) else ""
                    out.append((hdr, body))
                    i += 2
                else:
                    i += 1
    return out


def parse_lotteryextreme_all(src_counts: dict[str, int]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def add_grouped(
        gid: str, iso2: str, sid: str,
        raw_items: list[dict[str, Any]],
    ) -> None:
        by_dt: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for it in raw_items:
            by_dt[it["dt"]].append(it)
        for dt, items in sorted(by_dt.items()):
            # Deduplicate identical outcomes within same date
            seen_sig: set[tuple[Any, ...]] = set()
            uniq = []
            for it in sorted(items, key=lambda x: (x.get("sort_key", ""), x.get("draw_number", ""))):
                sig = (it.get("draw_number", ""), tuple(it.get("main") or []), tuple(it.get("bonus") or []), it.get("ticket", ""))
                if sig not in seen_sig:
                    seen_sig.add(sig)
                    uniq.append(it)
            for seq, it in enumerate(uniq, 1):
                rows.append(make_row(
                    gid, iso2, dt, seq, sid,
                    draw_number=it.get("draw_number", ""),
                    main_numbers=it.get("main"),
                    main_drawn_order=it.get("drawn_order"),
                    bonus_numbers=it.get("bonus"),
                    ticket_number_str=it.get("ticket", ""),
                    extra_label=it.get("extra"),
                    jackpot_local=it.get("jackpot_local"),
                    jackpot_currency=it.get("jackpot_currency", ""),
                    jackpot_winners=it.get("jackpot_winners"),
                ))
                src_counts[sid] += 1

    # 1. Luxembourg High 5 (5/32 WITH exact Match 5/5 winners & EUR prize!)
    sid = f"{AGENT_SLUG}_lu_high5_le"
    items = []
    for hdr, body in iter_le_cy_blocks("lu/lu_high5_le.json.gz"):
        dt = parse_any_date(hdr)
        if not valid_date(dt):
            continue
        cut = re.split(r"Match", body, maxsplit=1)[0]
        nums = [int(x) for x in re.findall(r"\b\d+\b", cut)]
        if len(nums) != 5 or len(set(nums)) != 5 or any(not (1 <= x <= 32) for x in nums):
            continue
        w5, p5 = None, None
        m_w = re.search(r"5/5\s+(\d+)\s+([\d.,]+)\s*€", body)
        if m_w:
            w5 = int(m_w.group(1))
            p5 = safe_float(m_w.group(2))
        items.append({"dt": dt, "main": nums, "jackpot_winners": w5, "jackpot_local": p5, "jackpot_currency": "EUR"})
    add_grouped("lu_high_5", "LU", sid, items)

    # 2. Mozambique Mega Jackpot (r01: 6/50 0..49 <= 2021-12-04; r02: 5/30 0..29 >= 2021-12-12)
    sid = f"{AGENT_SLUG}_mz_mega_jackpot_le"
    items = []
    for hdr, body in iter_le_cy_blocks("mz/mz_mega_jackpot_le.json.gz"):
        dt = parse_any_date(hdr)
        if not valid_date(dt):
            continue
        nums = [int(x) for x in re.findall(r"\b\d+\b", body)]
        if dt <= "2021-12-04":
            if len(nums) != 6 or len(set(nums)) != 6 or any(not (0 <= x <= 49) for x in nums):
                continue
        else:
            if len(nums) != 5 or len(set(nums)) != 5 or any(not (0 <= x <= 29) for x in nums):
                continue
        items.append({"dt": dt, "main": nums})
    add_grouped("mz_mega_jackpot", "MZ", sid, items)

    # 3. Standard single-regime matrix / keno / digits LE games
    simple_specs = [
        ("sk/sk_loto535_le.json.gz", "sk_loto_5_35", "SK", f"{AGENT_SLUG}_sk_loto535_le", "matrix", 5, 1, 35, 0, 0, 0),
        ("sk/sk_keno10_le.json.gz", "sk_keno_10", "SK", f"{AGENT_SLUG}_sk_keno10_le", "matrix", 20, 1, 80, 0, 0, 0),
        ("hr/hr_sve_ili_nista_le.json.gz", "hr_sve_ili_nista", "HR", f"{AGENT_SLUG}_hr_sve_ili_nista_le", "matrix", 11, 1, 22, 0, 0, 0),
        ("gr/gr_proto_le.json.gz", "gr_proto", "GR", f"{AGENT_SLUG}_gr_proto_le", "digits", 7, 0, 9, 0, 0, 0),
        ("gr/gr_extra5_le.json.gz", "gr_extra_5", "GR", f"{AGENT_SLUG}_gr_extra5_le", "matrix", 5, 1, 35, 0, 0, 0),
        ("nz/nz_keno_le.json.gz", "nz_keno", "NZ", f"{AGENT_SLUG}_nz_keno_le", "matrix", 20, 1, 80, 0, 0, 0),
        ("nz/nz_bullseye_le.json.gz", "nz_bullseye", "NZ", f"{AGENT_SLUG}_nz_bullseye_le", "digits", 6, 0, 9, 0, 0, 0),
        ("be/be_pick3_le.json.gz", "be_pick_3", "BE", f"{AGENT_SLUG}_be_pick3_le", "digits", 3, 0, 9, 0, 0, 0),
        ("ua/ua_keno_le.json.gz", "ua_keno", "UA", f"{AGENT_SLUG}_ua_keno_le", "matrix", 20, 1, 80, 0, 0, 0),
        ("ua/ua_loto_triyka_le.json.gz", "ua_loto_triyka", "UA", f"{AGENT_SLUG}_ua_loto_triyka_le", "digits", 3, 0, 9, 0, 0, 0),
        ("lt/lt_keno_le.json.gz", "lt_keno", "LT", f"{AGENT_SLUG}_lt_keno_le", "matrix", 20, 1, 60, 0, 0, 0),
        ("lv/lv_latloto_le.json.gz", "lv_latloto_5_38", "LV", f"{AGENT_SLUG}_lv_latloto_le", "matrix_bonus", 5, 1, 38, 1, 1, 10),
        ("lv/lv_dzokers_le.json.gz", "lv_dzokers", "LV", f"{AGENT_SLUG}_lv_dzokers_le", "digits", 6, 0, 9, 0, 0, 0),
        ("ro/ro_noroc_le.json.gz", "ro_noroc", "RO", f"{AGENT_SLUG}_ro_noroc_le", "digits", 7, 0, 9, 0, 0, 0),
    ]
    for rel, gid, iso2, sid, kind, k, mn_v, mx_v, bm, b_min, b_max in simple_specs:
        items = []
        for hdr, body in iter_le_cy_blocks(rel):
            dt = parse_any_date(hdr)
            if not valid_date(dt):
                continue
            cut = re.split(r"(?:Joker|Match|Multiplier|Keno\s+Plus|Super)", body, maxsplit=1)[0]
            nums = [int(x) for x in re.findall(r"\b\d+\b", cut)]
            m_dn = re.search(r"\((\d+)\)", hdr)
            dn = m_dn.group(1) if m_dn else ""
            # Time tag for multi-daily draws
            m_tm = re.search(r"\b(\d{1,2}:\d{2}|\d{1,2}(?:AM|PM))\b", hdr, re.I)
            tm = m_tm.group(1) if m_tm else ""
            sort_k = f"{int(dn):08d}" if dn.isdigit() else tm
            if kind == "matrix":
                if len(nums) != k or len(set(nums)) != k or any(not (mn_v <= x <= mx_v) for x in nums):
                    continue
                items.append({"dt": dt, "draw_number": dn, "sort_key": sort_k, "main": nums, "extra": {"draw_time": tm} if tm else None})
            elif kind == "digits":
                if len(nums) != k or any(not (mn_v <= x <= mx_v) for x in nums):
                    continue
                items.append({
                    "dt": dt, "draw_number": dn, "sort_key": sort_k,
                    "main": nums, "drawn_order": nums, "ticket": "".join(str(x) for x in nums),
                })
            elif kind == "matrix_bonus":
                if len(nums) != k + bm:
                    continue
                m_part, b_part = nums[:k], nums[k:]
                if len(set(m_part)) != k or any(not (mn_v <= x <= mx_v) for x in m_part) or any(not (b_min <= x <= b_max) for x in b_part):
                    continue
                items.append({"dt": dt, "draw_number": dn, "sort_key": sort_k, "main": m_part, "bonus": b_part})
        add_grouped(gid, iso2, sid, items)

    # 4. Slovakia Euromiliony (r01: 7/35+1/5 <= 2013-10-11; r02: 7/33+1/6 >= 2013-10-15)
    sid = f"{AGENT_SLUG}_sk_euromiliony_le"
    items = []
    for hdr, body in iter_le_cy_blocks("sk/sk_euromiliony_le.json.gz"):
        dt = parse_any_date(hdr)
        if not valid_date(dt):
            continue
        cut = re.split(r"Joker", body, maxsplit=1)[0]
        nums = [int(x) for x in re.findall(r"\b\d+\b", cut)]
        if len(nums) != 8:
            continue
        m_part, b_val = nums[:7], nums[7]
        if dt <= "2013-10-11":
            if len(set(m_part)) != 7 or any(not (1 <= x <= 35) for x in m_part) or not (1 <= b_val <= 5):
                continue
        else:
            if len(set(m_part)) != 7 or any(not (1 <= x <= 33) for x in m_part) or not (1 <= b_val <= 6):
                continue
        items.append({"dt": dt, "main": m_part, "bonus": [b_val]})
    add_grouped("sk_euromiliony", "SK", sid, items)

    # 5. Belgium Keno (r01: 20/80 <= 2008-03-08; r02: 20/70 >= 2008-03-10)
    sid = f"{AGENT_SLUG}_be_keno_le"
    items = []
    for hdr, body in iter_le_cy_blocks("be/be_keno_le.json.gz"):
        dt = parse_any_date(hdr)
        if not valid_date(dt):
            continue
        nums = [int(x) for x in re.findall(r"\b\d+\b", body)]
        mx = 80 if dt <= "2008-03-08" else 70
        if len(nums) != 20 or len(set(nums)) != 20 or any(not (1 <= x <= mx) for x in nums):
            continue
        items.append({"dt": dt, "main": nums})
    add_grouped("be_keno", "BE", sid, items)

    # 6. Ireland Daily Million & Daily Million Plus (6/39 + 1 same-pool bonus, twice daily!)
    sid = f"{AGENT_SLUG}_ie_daily_million_le"
    dm_items: list[dict[str, Any]] = []
    dmp_items: list[dict[str, Any]] = []
    d_ie = json.loads(gzip.open(RAW_DIR / "ie/ie_daily_million_le.json.gz", "rt", encoding="utf-8").read())
    for _, html in sorted(d_ie["months"].items()):
        soup = BeautifulSoup(html, "html.parser")
        cur_dt, cur_tm = None, ""
        for tr in soup.find_all("tr"):
            t = re.sub(r"\s+", " ", tr.get_text(" ", strip=True))
            m_d = re.match(r"^(20\d{2}-\d{2}-\d{2})\b(.*)$", t)
            if m_d:
                cur_dt = m_d.group(1)
                m_tm = re.search(r"(\d{1,2}:\d{2}\s*(?:am|pm))", m_d.group(2), re.I)
                cur_tm = m_tm.group(1).lower().replace(" ", "") if m_tm else ""
                continue
            if not cur_dt or not valid_date(cur_dt):
                continue
            if t.startswith("Daily Million Plus"):
                nums = [int(x) for x in re.findall(r"\b\d+\b", t[len("Daily Million Plus"):])]
                if len(nums) == 7:
                    m6, b1 = nums[:6], nums[6]
                    if len(set(m6)) == 6 and all(1 <= x <= 39 for x in m6) and 1 <= b1 <= 39 and b1 not in m6:
                        sk = "1" if "2:00" in cur_tm else "2"
                        dmp_items.append({"dt": cur_dt, "sort_key": sk, "main": m6, "bonus": [b1], "extra": {"draw_time": cur_tm} if cur_tm else None})
            elif t.startswith("Daily Million "):
                nums = [int(x) for x in re.findall(r"\b\d+\b", t[len("Daily Million "):])]
                if len(nums) == 7:
                    m6, b1 = nums[:6], nums[6]
                    if len(set(m6)) == 6 and all(1 <= x <= 39 for x in m6) and 1 <= b1 <= 39 and b1 not in m6:
                        sk = "1" if "2:00" in cur_tm else "2"
                        dm_items.append({"dt": cur_dt, "sort_key": sk, "main": m6, "bonus": [b1], "extra": {"draw_time": cur_tm} if cur_tm else None})
    add_grouped("ie_daily_million", "IE", sid, dm_items)
    add_grouped("ie_daily_million_plus", "IE", sid, dmp_items)

    # 7. Bulgaria Toto 2 5/35 (dual draws per session)
    sid = f"{AGENT_SLUG}_bg_toto_535_le"
    bg_items: list[dict[str, Any]] = []
    d_bg = json.loads(gzip.open(RAW_DIR / "bg/bg_toto_535_le.json.gz", "rt", encoding="utf-8").read())
    pat_bg = re.compile(r"Toto2\s+5/35\s+(\d{2})\.(\d{2})\.(\d{4})\s+(\d)\s*\((\d+)\)\s*(?:Info\s*)?(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)")
    for _, html in sorted(d_bg["months"].items()):
        txt = re.sub(r"\s+", " ", BeautifulSoup(html, "html.parser").get_text(" ", strip=True))
        for m in pat_bg.finditer(txt):
            dt = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
            if not valid_date(dt):
                continue
            sub_draw = m.group(4)
            dn = m.group(5)
            nums = [int(m.group(i)) for i in range(6, 11)]
            if len(set(nums)) == 5 and all(1 <= x <= 35 for x in nums):
                bg_items.append({
                    "dt": dt, "draw_number": f"{dn}-{sub_draw}", "sort_key": sub_draw,
                    "main": nums, "extra": {"sub_draw": int(sub_draw)},
                })
    add_grouped("bg_toto_5_35", "BG", sid, bg_items)

    return rows


def main() -> None:
    print("Loading curated draws subset for ball-verified enrichment...", flush=True)
    cur_draws = pd.read_parquet(
        DATA_CURATED / "draws.parquet",
        columns=["draw_id", "game_id", "draw_date", "draw_number", "main_numbers", "bonus_numbers", "jackpot_local", "jackpot_winners"],
    )
    cur_de = cur_draws[cur_draws["game_id"] == "de_lotto_6aus49"]
    cur_mini = cur_draws[cur_draws["game_id"] == "pl_mini_lotto"]
    cur_ed = cur_draws[cur_draws["game_id"] == "eu_eurodreams"]
    cur_za = cur_draws[cur_draws["game_id"] == "za_powerball"]

    src_counts: dict[str, int] = defaultdict(int)
    all_rows: list[dict[str, Any]] = []

    print("Parsing China (17500.cn)...", flush=True)
    all_rows.extend(parse_china(src_counts))
    print("Parsing Finland Veikkaus official API...", flush=True)
    all_rows.extend(parse_veikkaus(src_counts))
    print("Parsing Norway Norsk Tipping official API...", flush=True)
    all_rows.extend(parse_norsk_tipping(src_counts))
    print("Parsing Germany WestLotto + Lotto Bayern (+ de_lotto_6aus49 winner enrichment)...", flush=True)
    all_rows.extend(parse_germany(cur_de, src_counts))
    print("Parsing Poland MBNet + HuggingFace CC BY 4.0 (+ pl_mini_lotto & eu_eurodreams enrichment)...", flush=True)
    all_rows.extend(parse_poland_and_hf(cur_mini, cur_ed, src_counts))
    print("Parsing Italy (MillionDAY, VinciCasa), Japan (BINGO 5), South Korea (Pension 720+)...", flush=True)
    all_rows.extend(parse_italy_japan_korea(src_counts))
    print("Parsing Taiwan (3-Star, 4-Star, Win-Win 12/24)...", flush=True)
    all_rows.extend(parse_taiwan(src_counts))
    print("Parsing South Africa PowerBall ZAR jackpot enrichment...", flush=True)
    all_rows.extend(parse_south_africa_jackpots(cur_za, src_counts))
    print("Parsing LotteryExtreme 20 European/APAC/African archives...", flush=True)
    all_rows.extend(parse_lotteryextreme_all(src_counts))

    df = pd.DataFrame(all_rows)
    # Strict internal deduplication
    before = len(df)
    df = df.drop_duplicates(subset=["draw_id"], keep="first")
    df = df.drop_duplicates(
        subset=["game_id", "draw_date", "draw_number", "main_numbers", "bonus_numbers", "ticket_number_str", "extra_label"],
        keep="first",
    )
    df = df.sort_values(["game_id", "draw_date", "draw_id"]).reset_index(drop=True)
    print(f"\nParsed {len(df):,} clean draw rows (deduped {before - len(df)} internal dups) across {df['game_id'].nunique()} games!", flush=True)

    # Build clean sources_manifest ONLY for consumed raw artifacts (record_count > 0)
    raw_meta: dict[str, dict[str, Any]] = {}
    for mfile in ["_meta_tier1.json", "_meta_tier2.json"]:
        p = RAW_DIR / mfile
        if p.exists():
            for e in json.loads(p.read_text(encoding="utf-8")):
                raw_meta[e["source_id"]] = e

    manifest_rows = []
    for sid, cnt in sorted(src_counts.items()):
        if cnt <= 0 or sid not in raw_meta:
            continue
        meta = raw_meta[sid]
        local_p = REPO_ROOT / meta["local_path"]
        manifest_rows.append(build_source_entry(
            source_id=sid,
            agent_slug=AGENT_SLUG,
            title=meta["title"],
            url=meta["url"],
            local_path=local_p,
            license_or_terms=meta["license_or_terms"],
            zenodo_tier=meta["zenodo_tier"],
            record_count=cnt,
            notes=meta.get("notes", ""),
        ))

    p_draws = write_staged_table(AGENT_SLUG, "draws", df, as_parquet=True)
    p_games = write_staged_table(AGENT_SLUG, "games", NEW_GAMES, as_parquet=False)
    p_regs = write_staged_table(AGENT_SLUG, "game_rule_regimes", NEW_REGIMES, as_parquet=False)
    p_man = write_staged_table(AGENT_SLUG, "sources_manifest", manifest_rows, as_parquet=False)

    print(f"\nStaged outputs written cleanly:")
    print(f"  draws.parquet          -> {p_draws} ({len(df):,} rows)")
    print(f"  games.csv              -> {p_games} ({len(NEW_GAMES)} new games)")
    print(f"  game_rule_regimes.csv  -> {p_regs} ({len(NEW_REGIMES)} new regimes)")
    print(f"  sources_manifest.csv   -> {p_man} ({len(manifest_rows)} SHA-256 verified sources)")


if __name__ == "__main__":
    main()
