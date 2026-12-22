"""Parse, validate, and stage all Wave-5 Official US East & South Lottery draw archives.

Emits exclusively inside data/staged/agent_w5_us_official_east_south/:
- draws.parquet (100% official primary sources, regime-validated, zero duplicates)
- sources_manifest.csv (100% SHA-256 verified, 0 orphan raw files, exact record_count)

Strictly read-only on data/db/lottery_atlas.duckdb (used only to verify exact game_id & game_rule_regimes).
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
from zoneinfo import ZoneInfo

import duckdb
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import (
    DATA_DB,
    DATA_RAW,
    DATA_STAGED,
    json_int_list,
    make_draw_id,
    sha256_file,
    write_staged_table,
)

AGENT_SLUG = "agent_w5_us_official_east_south"
RAW_DIR = DATA_RAW / AGENT_SLUG
STAGED_DIR = DATA_STAGED / AGENT_SLUG
COLLECTOR_DIR = Path(__file__).resolve().parent
NY_TZ = ZoneInfo("America/New_York")


def mk_row(
    game_id: str,
    draw_date: str,
    seq: int | str = 1,
    draw_number: str = "",
    main: list[int] | None = None,
    drawn_order: list[int] | None = None,
    bonus: list[int] | None = None,
    ticket_str: str = "",
    extra: dict[str, Any] | None = None,
    jackpot: float | None = None,
    winners: int | None = None,
    total_pool: float | None = None,
    source_id: str = "",
    sort_main: bool = True,
) -> dict[str, Any]:
    return {
        "draw_id": make_draw_id(game_id, draw_date, seq),
        "game_id": game_id,
        "iso2": "US",
        "draw_date": draw_date,
        "draw_year": int(draw_date[:4]),
        "draw_number": str(draw_number).strip() if draw_number not in (None, "") else "",
        "main_numbers": json_int_list(main, sort=sort_main) if main is not None else "",
        "main_numbers_drawn_order": json_int_list(drawn_order, sort=False) if drawn_order is not None else "",
        "bonus_numbers": json_int_list(bonus, sort=False) if bonus else "",
        "ticket_number_str": ticket_str,
        "extra_label": json.dumps(extra, separators=(",", ":"), ensure_ascii=False) if extra else "",
        "jackpot_local": round(float(jackpot), 2) if jackpot is not None and jackpot > 0 else None,
        "jackpot_currency": "USD" if (jackpot is not None and jackpot > 0) else "",
        "jackpot_winners": int(winners) if winners is not None else None,
        "total_prize_pool_local": round(float(total_pool), 2) if total_pool is not None and total_pool > 0 else None,
        "source_id": source_id,
    }


def _parse_money(val: Any) -> float | None:
    if val is None:
        return None
    s = str(val).replace("$", "").replace(",", "").strip()
    if not s:
        return None
    try:
        x = float(s)
        return x if x > 0 else None
    except ValueError:
        return None


def _parse_int_opt(val: Any) -> int | None:
    if val is None:
        return None
    s = str(val).replace(",", "").strip()
    if not s:
        return None
    try:
        return int(s)
    except ValueError:
        return None


def _epoch_ms_to_ny_date(ms_val: int | float) -> str:
    return datetime.fromtimestamp(float(ms_val) / 1000.0, NY_TZ).strftime("%Y-%m-%d")


def _yy_to_iso(mmddyy: str) -> str:
    mm_s, dd_s, yy_s = mmddyy.strip().split("/")
    yy = int(yy_s)
    yr = (1900 + yy) if yy >= 70 else (2000 + yy)
    return f"{yr:04d}-{int(mm_s):02d}-{int(dd_s):02d}"


# ---------------------------------------------------------------------------
# 1. FLORIDA CASH POP (Official PDF)
# ---------------------------------------------------------------------------
def parse_fl_cash_pop() -> list[dict[str, Any]]:
    pdf_path = RAW_DIR / "fl_cash_pop.pdf"
    txt = subprocess.run(["pdftotext", "-layout", str(pdf_path), "-"], capture_output=True, text=True, check=True).stdout
    sessions = ["morning", "matinee", "afternoon", "evening", "late_night"]
    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    date_pat = re.compile(r"^\s*(\d{1,2}/\d{1,2}/\d{4})\s+(.+)$")

    # Track column center x-positions from header lines to handle any partial days safely
    col_x: list[int] = []
    for line in txt.splitlines():
        if "Morning" in line and "Matinee" in line and "Afternoon" in line:
            xs = []
            for label in ("Morning", "Matinee", "Afternoon", "Evening", "Late Night"):
                idx = line.find(label)
                if idx >= 0:
                    xs.append(idx + len(label) // 2)
            if len(xs) == 5:
                col_x = xs
            continue
        m = date_pat.match(line)
        if not m:
            continue
        iso = datetime.strptime(m.group(1), "%m/%d/%Y").strftime("%Y-%m-%d")
        rest = m.group(2)
        num_matches = list(re.finditer(r"\b(\d{1,2})\b", rest))
        if len(num_matches) == 5:
            pairs = [(sessions[i], int(num_matches[i].group(1))) for i in range(5)]
        elif col_x and num_matches:
            pairs = []
            offset = m.start(2)
            for nm in num_matches:
                center = offset + (nm.start() + nm.end()) // 2
                best_i = min(range(5), key=lambda i: abs(col_x[i] - center))
                pairs.append((sessions[best_i], int(nm.group(1))))
        else:
            continue
        for sess, num in pairs:
            if not (1 <= num <= 15) or (iso, sess) in seen:
                continue
            seen.add((iso, sess))
            rows.append(
                mk_row(
                    "us_fl_cash_pop", iso, seq=sess, main=[num],
                    extra={"session": sess}, source_id="w5_fl_cash_pop",
                )
            )
    return rows


# ---------------------------------------------------------------------------
# 2. NORTH CAROLINA CASH POP (Official HTML archive)
# ---------------------------------------------------------------------------
def parse_nc_cash_pop() -> list[dict[str, Any]]:
    data = json.loads((RAW_DIR / "nc_cash_pop.json").read_text(encoding="utf-8"))
    slot_map = {
        "morning buzz": "morning_buzz",
        "lunch rush": "lunch_rush",
        "clock out cash": "clock_out",
        "primetime pop": "primetime",
        "midnight money": "midnight",
    }
    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for r in data.get("draws", []):
        iso = datetime.strptime(r["draw_date_raw"].strip(), "%Y, %b %d").strftime("%Y-%m-%d")
        sess = slot_map.get(r["slot_name"].strip().lower())
        if not sess or (iso, sess) in seen:
            continue
        num = int(r["pop"])
        if not (1 <= num <= 15):
            continue
        seen.add((iso, sess))
        extra: dict[str, Any] = {"session": sess}
        tw = _parse_int_opt(r.get("total_winners_raw"))
        if tw is not None:
            extra["total_winners"] = tw
        tp = _parse_money(r.get("total_payout_raw"))
        rows.append(
            mk_row(
                "us_nc_cash_pop", iso, seq=sess, main=[num],
                extra=extra, total_pool=tp, source_id="w5_nc_cash_pop",
            )
        )
    return rows


# ---------------------------------------------------------------------------
# 3. LOUISIANA (All 5 official CSVs)
# ---------------------------------------------------------------------------
def parse_louisiana() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # Easy 5 (5/37)
    seen: set[str] = set()
    with (RAW_DIR / "la_easy_5.csv").open(encoding="utf-8", errors="ignore") as f:
        for r in csv.DictReader(f):
            iso = (r.get("e5_drawing_date") or "").strip()[:10]
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", iso) or iso in seen:
                continue
            nums = [int(r[f"e5_number_{i}"].strip()) for i in range(1, 6)]
            seen.add(iso)
            jp = _parse_money(r.get("e5_jackpot"))
            rows.append(mk_row("us_la_easy_5", iso, seq=1, main=nums, jackpot=jp, source_id="w5_la_easy_5"))

    # Lotto (6/44 -> 6/40 -> 6/42)
    seen = set()
    with (RAW_DIR / "la_lotto.csv").open(encoding="utf-8", errors="ignore") as f:
        for r in csv.DictReader(f):
            iso = (r.get("lotto_drawing_date") or "").strip()[:10]
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", iso) or iso in seen:
                continue
            nums = [int(r[f"lotto_number_{i}"].strip()) for i in range(1, 7)]
            seen.add(iso)
            jp = _parse_money(r.get("lotto_jacpot") or r.get("lotto_jackpot"))
            rows.append(mk_row("us_la_lotto", iso, seq=1, main=nums, jackpot=jp, source_id="w5_la_lotto"))

    # Pick 3, Pick 4, Pick 5
    for fname, gid, sid, prefix, k in [
        ("la_pick_3.csv", "us_la_pick_3", "w5_la_pick_3", "p3", 3),
        ("la_pick_4.csv", "us_la_pick_4", "w5_la_pick_4", "p4", 4),
        ("la_pick_5.csv", "us_la_pick_5", "w5_la_pick_5", "p5", 5),
    ]:
        seen = set()
        with (RAW_DIR / fname).open(encoding="utf-8", errors="ignore") as f:
            for r in csv.DictReader(f):
                iso = (r.get(f"{prefix}_drawing_date") or "").strip()[:10]
                if not re.match(r"^\d{4}-\d{2}-\d{2}$", iso) or iso in seen:
                    continue
                digs = [int(r[f"{prefix}_number_{i}"].strip()) for i in range(1, k + 1)]
                seen.add(iso)
                rows.append(
                    mk_row(
                        gid, iso, seq=1, main=digs, drawn_order=digs,
                        ticket_str="".join(str(d) for d in digs), source_id=sid, sort_main=False,
                    )
                )
    return rows


# ---------------------------------------------------------------------------
# 4. PENNSYLVANIA (All 7 official JSON APIs)
# ---------------------------------------------------------------------------
def parse_pennsylvania() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # Digits games: Pick 2, Pick 3, Pick 4, Pick 5
    for fname, gid, sid, k in [
        ("pa_pick_2.json", "us_pa_pick_2", "w5_pa_pick_2", 2),
        ("pa_pick_3.json", "us_pa_pick_3", "w5_pa_pick_3", 3),
        ("pa_pick_4.json", "us_pa_pick_4", "w5_pa_pick_4", 4),
        ("pa_pick_5.json", "us_pa_pick_5", "w5_pa_pick_5", 5),
    ]:
        items = json.loads((RAW_DIR / fname).read_text(encoding="utf-8")).get("items", [])
        seen: set[tuple[str, str]] = set()
        for it in items:
            alias = (it.get("alias") or "").lower()
            sess = "midday" if alias.endswith("day") else "evening"
            dr = it.get("drawing") or {}
            iso = (dr.get("date") or "")[:10]
            digs = dr.get("mainNumbers") or []
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", iso) or len(digs) != k:
                continue
            if (iso, sess) in seen:
                continue
            seen.add((iso, sess))
            digs_int = [int(x) for x in digs]
            extra: dict[str, Any] = {"session": sess}
            if dr.get("wildBall") is not None:
                extra["wild_ball"] = int(dr["wildBall"])
            rows.append(
                mk_row(
                    gid, iso, seq=sess, draw_number=str(dr.get("id") or ""),
                    main=digs_int, drawn_order=digs_int,
                    ticket_str="".join(str(d) for d in digs_int),
                    extra=extra, source_id=sid, sort_main=False,
                )
            )

    # Matrix games: Treasure Hunt, Cash 5, Match 6
    for fname, gid, sid, k, wkey, akey in [
        ("pa_treasure_hunt.json", "us_pa_treasure_hunt", "w5_pa_treasure_hunt", 5, "numberofWinners5", "AmountReceived5"),
        ("pa_cash_5.json", "us_pa_cash_5", "w5_pa_cash_5", 5, "numberofWinners5", "AmountReceived5"),
        ("pa_match_6.json", "us_pa_match_6", "w5_pa_match_6", 6, "numberofWinners66", "AmountReceived66"),
    ]:
        items = json.loads((RAW_DIR / fname).read_text(encoding="utf-8")).get("items", [])
        seen_d: set[str] = set()
        for it in items:
            dr = it.get("drawing") or {}
            iso = (dr.get("date") or "")[:10]
            nums = dr.get("mainNumbers") or []
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", iso) or len(nums) != k or iso in seen_d:
                continue
            seen_d.add(iso)
            po = dr.get("payouts") or {}
            winners = _parse_int_opt(po.get(wkey))
            amt_each = _parse_money(po.get(akey))
            # If multiple winners split the top prize, total jackpot = winners * per-winner share;
            # if 0 or 1 winner, AmountReceived is the draw's advertised top prize!
            jp = None
            if amt_each is not None:
                jp = amt_each * winners if (winners is not None and winners > 1) else amt_each
            rows.append(
                mk_row(
                    gid, iso, seq=1, draw_number=str(dr.get("id") or ""),
                    main=[int(x) for x in nums], jackpot=jp, winners=winners, source_id=sid,
                )
            )
    return rows


# ---------------------------------------------------------------------------
# 5. NEW JERSEY (All 4 official JSON APIs)
# ---------------------------------------------------------------------------
def parse_new_jersey() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # Pick 3 & Pick 4 (Midday + Evening + optional Fireball)
    for fname, gid, sid, k in [
        ("nj_pick_3.json", "us_nj_pick_3", "w5_nj_pick_3", 3),
        ("nj_pick_4.json", "us_nj_pick_4", "w5_nj_pick_4", 4),
    ]:
        draws = json.loads((RAW_DIR / fname).read_text(encoding="utf-8")).get("draws", [])
        seen: set[tuple[str, str]] = set()
        for dr in draws:
            iso = _epoch_ms_to_ny_date(dr["drawTime"])
            sess_raw = (dr.get("name") or "").strip().lower()
            sess = "midday" if "mid" in sess_raw else "evening"
            if (iso, sess) in seen:
                continue
            reg = None
            fb_val = None
            for res in dr.get("results") or []:
                dt = (res.get("drawType") or "").strip().lower()
                if dt == "regular" and reg is None:
                    reg = res.get("primary") or []
                elif dt == "fireball":
                    for tok in res.get("primary") or []:
                        m = re.match(r"FB-(\d)", str(tok))
                        if m:
                            fb_val = int(m.group(1))
            if not reg:
                continue
            # NJ stores either ["742"] (single k-char string) or ["7","4","2"]
            raw_str = "".join(str(x).strip() for x in reg if re.match(r"^\d+$", str(x).strip()))
            if len(raw_str) != k:
                continue
            digs = [int(c) for c in raw_str]
            seen.add((iso, sess))
            extra: dict[str, Any] = {"session": sess}
            if fb_val is not None:
                extra["fireball"] = fb_val
            rows.append(
                mk_row(
                    gid, iso, seq=sess, draw_number=str(dr.get("id") or ""),
                    main=digs, drawn_order=digs, ticket_str=raw_str,
                    extra=extra, source_id=sid, sort_main=False,
                )
            )

    # Jersey Cash 5 & Pick 6
    for fname, gid, sid, k, top_tiers in [
        ("nj_cash_5.json", "us_nj_cash_5", "w5_nj_cash_5", 5, {"5/5"}),
        ("nj_pick_6.json", "us_nj_pick_6", "w5_nj_pick_6", 6, {"6/6 ANNU", "6/6 CASH"}),
    ]:
        draws = json.loads((RAW_DIR / fname).read_text(encoding="utf-8")).get("draws", [])
        seen_d: set[str] = set()
        for dr in draws:
            iso = _epoch_ms_to_ny_date(dr["drawTime"])
            if iso in seen_d:
                continue
            reg_res = None
            for res in dr.get("results") or []:
                if (res.get("drawType") or "").strip().lower() == "regular":
                    reg_res = res
                    break
            if not reg_res:
                continue
            prim = reg_res.get("primary") or []
            nums = [int(x) for x in prim if re.match(r"^\d+$", str(x).strip())]
            if len(nums) != k:
                continue
            seen_d.add(iso)
            extra_d: dict[str, Any] = {}
            mult = reg_res.get("multiplier")
            if mult is not None and int(mult) > 0:
                extra_d["xtra"] = int(mult)
            # Jackpot in cents -> USD
            est_jp = dr.get("estimatedJackpot")
            jp = (float(est_jp) / 100.0) if (est_jp is not None and float(est_jp) > 0) else None
            # Only report jackpot_winners if ANY regular prize tier recorded shareCount > 0 (never impute 0 on unrecorded legacy eras!)
            reg_pts = [pt for pt in (dr.get("prizeTiers") or []) if (pt.get("drawType") or "").strip().lower() == "regular"]
            total_shares_all_tiers = sum(int(pt.get("shareCount") or 0) for pt in reg_pts)
            winners = None
            if total_shares_all_tiers > 0:
                matched_top = [pt for pt in reg_pts if (pt.get("name") or "").strip() in top_tiers]
                if matched_top:
                    winners = sum(int(pt.get("shareCount") or 0) for pt in matched_top)
            rows.append(
                mk_row(
                    gid, iso, seq=1, draw_number=str(dr.get("id") or ""),
                    main=nums, extra=extra_d or None, jackpot=jp, winners=winners, source_id=sid,
                )
            )
    return rows


# ---------------------------------------------------------------------------
# 6. GEORGIA (4 Active Official JSON APIs)
# ---------------------------------------------------------------------------
def parse_georgia() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # Cash 3, Cash 4, Georgia Five
    for fname, gid, sid, k in [
        ("ga_cash_3.json", "us_ga_cash_3", "w5_ga_cash_3", 3),
        ("ga_cash_4.json", "us_ga_cash_4", "w5_ga_cash_4", 4),
        ("ga_georgia_five.json", "us_ga_georgia_five", "w5_ga_georgia_five", 5),
    ]:
        draws = json.loads((RAW_DIR / fname).read_text(encoding="utf-8")).get("draws", [])
        seen: set[tuple[str, str]] = set()
        for dr in draws:
            iso = _epoch_ms_to_ny_date(dr["drawTime"])
            sess_raw = (dr.get("name") or "").strip().lower()
            if "mid" in sess_raw:
                sess = "midday"
            elif "night" in sess_raw:
                sess = "night"
            else:
                sess = "evening"
            if (iso, sess) in seen:
                continue
            reg = None
            for res in dr.get("results") or []:
                if (res.get("drawType") or "").strip().lower() == "regular":
                    reg = res.get("primary") or []
                    break
            if not reg:
                continue
            raw_str = "".join(str(x).strip() for x in reg if re.match(r"^\d+$", str(x).strip()))
            if len(raw_str) != k:
                continue
            digs = [int(c) for c in raw_str]
            seen.add((iso, sess))
            rows.append(
                mk_row(
                    gid, iso, seq=sess, draw_number=str(dr.get("id") or ""),
                    main=digs, drawn_order=digs, ticket_str=raw_str,
                    extra={"session": sess}, source_id=sid, sort_main=False,
                )
            )

    # Georgia Fantasy 5
    draws = json.loads((RAW_DIR / "ga_fantasy_5.json").read_text(encoding="utf-8")).get("draws", [])
    seen_f5: set[str] = set()
    for dr in draws:
        iso = _epoch_ms_to_ny_date(dr["drawTime"])
        if iso in seen_f5:
            continue
        reg = None
        for res in dr.get("results") or []:
            if (res.get("drawType") or "").strip().lower() == "regular":
                reg = res.get("primary") or []
                break
        if not reg:
            continue
        nums = [int(x) for x in reg if re.match(r"^\d+$", str(x).strip())]
        if len(nums) != 5:
            continue
        seen_f5.add(iso)
        est_jp = dr.get("estimatedJackpot")
        jp = (float(est_jp) / 100.0) if (est_jp is not None and float(est_jp) > 0) else None
        reg_pts = [pt for pt in (dr.get("prizeTiers") or []) if (pt.get("drawType") or "").strip().lower() == "regular"]
        total_shares = sum(int(pt.get("shareCount") or 0) for pt in reg_pts)
        winners = None
        if total_shares > 0:
            top = [pt for pt in reg_pts if (pt.get("name") or "").strip() == "5/5"]
            if top:
                winners = sum(int(pt.get("shareCount") or 0) for pt in top)
        rows.append(
            mk_row(
                "us_ga_fantasy_5", iso, seq=1, draw_number=str(dr.get("id") or ""),
                main=nums, jackpot=jp, winners=winners, source_id="w5_ga_fantasy_5",
            )
        )
    return rows


# ---------------------------------------------------------------------------
# 7. DELAWARE (All 4 official Search-Winners archives)
# ---------------------------------------------------------------------------
def parse_delaware() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    for fname, gid, sid, k in [
        ("de_play_3.json", "us_de_play_3", "w5_de_play_3", 3),
        ("de_play_4.json", "us_de_play_4", "w5_de_play_4", 4),
        ("de_play_5.json", "us_de_play_5", "w5_de_play_5", 5),
    ]:
        draws = json.loads((RAW_DIR / fname).read_text(encoding="utf-8")).get("draws", [])
        seen: set[tuple[str, str]] = set()
        for dr in draws:
            iso = dr["draw_date"]
            sess = (dr.get("session") or "night").strip().lower()
            digs = dr.get("numbers") or []
            if len(digs) != k or (iso, sess) in seen:
                continue
            seen.add((iso, sess))
            rows.append(
                mk_row(
                    gid, iso, seq=sess, main=digs, drawn_order=digs,
                    ticket_str="".join(str(d) for d in digs),
                    extra={"session": sess}, source_id=sid, sort_main=False,
                )
            )

    draws_mw = json.loads((RAW_DIR / "de_multi_win_lotto.json").read_text(encoding="utf-8")).get("draws", [])
    seen_mw: set[str] = set()
    for dr in draws_mw:
        iso = dr["draw_date"]
        nums = dr.get("numbers") or []
        if len(nums) != 6 or iso in seen_mw:
            continue
        seen_mw.add(iso)
        rows.append(mk_row("us_de_multi_win_lotto", iso, seq=1, main=nums, source_id="w5_de_multi_win_lotto"))
    return rows


# ---------------------------------------------------------------------------
# 8. VERMONT / TRI-STATE (All 4 official POST archives)
# ---------------------------------------------------------------------------
def parse_vermont_tristate() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    row_pat = re.compile(
        r'<div class="matchingNumbers[^"]*"[^>]*>\s*'
        r'<span class=["\']date[^"\']*["\']>([^<]+)</span>\s*'
        r'<div class="numberRow"[^>]*>(.*?)</div>',
        re.S,
    )
    span_pat = re.compile(r'<span class="([^"]*)"[^>]*>\s*(\d{1,2})\s*</span>')

    # 1. Gimme 5 (5/39)
    seen_g5: set[str] = set()
    html = (RAW_DIR / "vt_tristate_gimme_5.html").read_text(encoding="utf-8", errors="ignore")
    for m in row_pat.finditer(html):
        dm = re.search(r"(\d{1,2}/\d{1,2}/\d{2})", m.group(1))
        if not dm:
            continue
        iso = _yy_to_iso(dm.group(1))
        nums = [int(sm.group(2)) for sm in span_pat.finditer(m.group(2))]
        if len(nums) != 5 or iso in seen_g5:
            continue
        seen_g5.add(iso)
        rows.append(mk_row("us_tristate_gimme_5", iso, seq=1, main=nums, source_id="w5_vt_tristate_gimme_5"))

    # 2. Megabucks Plus (5/41 + 1/6 Megaball marked specialOutline)
    seen_mb: set[str] = set()
    html = (RAW_DIR / "vt_tristate_megabucks.html").read_text(encoding="utf-8", errors="ignore")
    for m in row_pat.finditer(html):
        dm = re.search(r"(\d{1,2}/\d{1,2}/\d{2})", m.group(1))
        if not dm:
            continue
        iso = _yy_to_iso(dm.group(1))
        main_nums: list[int] = []
        bonus_nums: list[int] = []
        for sm in span_pat.finditer(m.group(2)):
            cls, val = sm.group(1), int(sm.group(2))
            if "special" in cls.lower():
                bonus_nums.append(val)
            else:
                main_nums.append(val)
        if len(main_nums) != 5 or len(bonus_nums) != 1 or iso in seen_mb:
            continue
        seen_mb.add(iso)
        rows.append(
            mk_row(
                "us_tristate_megabucks", iso, seq=1,
                main=main_nums, bonus=bonus_nums, source_id="w5_vt_tristate_megabucks",
            )
        )

    # 3. Pick 3 & Pick 4 (Day & Evening)
    for fname, gid, sid, k in [
        ("vt_tristate_pick_3.html", "us_tristate_pick_3", "w5_vt_tristate_pick_3", 3),
        ("vt_tristate_pick_4.html", "us_tristate_pick_4", "w5_vt_tristate_pick_4", 4),
    ]:
        seen_p: set[tuple[str, str]] = set()
        html = (RAW_DIR / fname).read_text(encoding="utf-8", errors="ignore")
        for m in row_pat.finditer(html):
            lbl = m.group(1).strip()
            dm = re.search(r"(\d{1,2}/\d{1,2}/\d{2})", lbl)
            if not dm:
                continue
            iso = _yy_to_iso(dm.group(1))
            sess = "day" if "day" in lbl.lower() else "evening"
            digs = [int(sm.group(2)) for sm in span_pat.finditer(m.group(2))]
            if len(digs) != k or (iso, sess) in seen_p:
                continue
            seen_p.add((iso, sess))
            rows.append(
                mk_row(
                    gid, iso, seq=sess, main=digs, drawn_order=digs,
                    ticket_str="".join(str(d) for d in digs),
                    extra={"session": sess}, source_id=sid, sort_main=False,
                )
            )
    return rows


# ---------------------------------------------------------------------------
# 9. MISSISSIPPI (All 4 official HTML archives)
# ---------------------------------------------------------------------------
def parse_mississippi() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # Cash 3 & Cash 4
    for fname, gid, sid, k in [
        ("ms_cash_3.json", "us_ms_cash_3", "w5_ms_cash_3", 3),
        ("ms_cash_4.json", "us_ms_cash_4", "w5_ms_cash_4", 4),
    ]:
        draws = json.loads((RAW_DIR / fname).read_text(encoding="utf-8")).get("draws", [])
        seen: set[tuple[str, str]] = set()
        for dr in draws:
            d_raw = dr["date_raw"].strip()
            dm = re.match(r"^(\d{2}/\d{2}/\d{4})(?:\s+(MID|EVE|MIDDAY|EVENING))?$", d_raw, re.I)
            if not dm:
                continue
            iso = datetime.strptime(dm.group(1), "%m/%d/%Y").strftime("%Y-%m-%d")
            tag = (dm.group(2) or "EVE").upper()
            sess = "midday" if tag.startswith("MID") else "evening"
            digs = dr.get("numbers") or []
            if len(digs) != k or (iso, sess) in seen:
                continue
            seen.add((iso, sess))
            extra: dict[str, Any] = {"session": sess}
            if dr.get("fireball") is not None:
                extra["fireball"] = int(dr["fireball"])
            rows.append(
                mk_row(
                    gid, iso, seq=sess, main=digs, drawn_order=digs,
                    ticket_str="".join(str(d) for d in digs),
                    extra=extra, source_id=sid, sort_main=False,
                )
            )

    # Cash Pop (Midday & Evening)
    draws_cp = json.loads((RAW_DIR / "ms_cash_pop.json").read_text(encoding="utf-8")).get("draws", [])
    seen_cp: set[tuple[str, str]] = set()
    for dr in draws_cp:
        d_raw = dr["date_raw"].strip()
        dm = re.match(r"^(\d{2}/\d{2}/\d{4})(?:\s+(MID|EVE|MIDDAY|EVENING))?$", d_raw, re.I)
        if not dm:
            continue
        iso = datetime.strptime(dm.group(1), "%m/%d/%Y").strftime("%Y-%m-%d")
        tag = (dm.group(2) or "EVE").upper()
        sess = "midday" if tag.startswith("MID") else "evening"
        nums = dr.get("numbers") or []
        if len(nums) != 1 or not (1 <= nums[0] <= 15) or (iso, sess) in seen_cp:
            continue
        seen_cp.add((iso, sess))
        rows.append(
            mk_row(
                "us_ms_cash_pop", iso, seq=sess, main=nums,
                extra={"session": sess}, source_id="w5_ms_cash_pop",
            )
        )

    # Match 5 (5/35)
    draws_m5 = json.loads((RAW_DIR / "ms_match_5.json").read_text(encoding="utf-8")).get("draws", [])
    seen_m5: set[str] = set()
    for dr in draws_m5:
        dm = re.match(r"^(\d{2}/\d{2}/\d{4})", dr["date_raw"].strip())
        if not dm:
            continue
        iso = datetime.strptime(dm.group(1), "%m/%d/%Y").strftime("%Y-%m-%d")
        nums = dr.get("numbers") or []
        if len(nums) != 5 or iso in seen_m5:
            continue
        seen_m5.add(iso)
        rows.append(mk_row("us_ms_match_5", iso, seq=1, main=nums, source_id="w5_ms_match_5"))
    return rows


# ---------------------------------------------------------------------------
# 10. DISTRICT OF COLUMBIA (DC 3, DC 4, DC 5)
# ---------------------------------------------------------------------------
def parse_dc() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for fname, gid, sid, k in [
        ("dc_3.json", "us_dc_dc_3", "w5_dc_dc_3", 3),
        ("dc_4.json", "us_dc_dc_4", "w5_dc_dc_4", 4),
        ("dc_5.json", "us_dc_dc_5", "w5_dc_dc_5", 5),
    ]:
        draws = json.loads((RAW_DIR / fname).read_text(encoding="utf-8")).get("draws", [])
        seen: set[tuple[str, str]] = set()
        for dr in draws:
            try:
                iso = datetime.strptime(dr["date_raw"].strip(), "%B %d, %Y").strftime("%Y-%m-%d")
            except ValueError:
                continue
            dt_lbl = dr["draw_time"].strip().lower()
            if "1:50" in dt_lbl or "mid" in dt_lbl:
                sess = "midday"
            elif "11:30" in dt_lbl or "night" in dt_lbl:
                sess = "night"
            else:
                sess = "evening"
            digs = [int(x) for x in re.findall(r"\d", dr["numbers_raw"])]
            if len(digs) != k or (iso, sess) in seen:
                continue
            seen.add((iso, sess))
            rows.append(
                mk_row(
                    gid, iso, seq=sess, main=digs, drawn_order=digs,
                    ticket_str="".join(str(d) for d in digs),
                    extra={"session": sess, "draw_time": dr["draw_time"].strip()},
                    source_id=sid, sort_main=False,
                )
            )
    return rows


# ---------------------------------------------------------------------------
# 11. CONNECTICUT (All 4 official JSON APIs, 2021-07..present)
# ---------------------------------------------------------------------------
def parse_connecticut() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # Cash 5 (5/35) & Classic Lotto! (6/44)
    for fname, gid, sid, k in [
        ("ct_cash5.json", "us_ct_cash_5", "w5_ct_cash_5", 5),
        ("ct_lotto.json", "us_ct_lotto", "w5_ct_lotto", 6),
    ]:
        draws = json.loads((RAW_DIR / fname).read_text(encoding="utf-8")).get("draws", [])
        seen_d: set[str] = set()
        for dr in draws:
            iso = (dr.get("drawDate") or "")[:10]
            nums = dr.get("whiteBalls") or dr.get("numbers") or []
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", iso) or len(nums) != k or iso in seen_d:
                continue
            seen_d.add(iso)
            rows.append(
                mk_row(
                    gid, iso, seq=1, draw_number=str(dr.get("drawId") or ""),
                    main=[int(x) for x in nums], source_id=sid,
                )
            )

    # Play 3 & Play 4 (Day & Night + Wild Ball)
    for fname, gid, sid, sess, k in [
        ("ct_play3day.json", "us_ct_play_3", "w5_ct_play_3_day", "day", 3),
        ("ct_play3night.json", "us_ct_play_3", "w5_ct_play_3_night", "night", 3),
        ("ct_play4day.json", "us_ct_play_4", "w5_ct_play_4_day", "day", 4),
        ("ct_play4night.json", "us_ct_play_4", "w5_ct_play_4_night", "night", 4),
    ]:
        draws = json.loads((RAW_DIR / fname).read_text(encoding="utf-8")).get("draws", [])
        seen_p: set[tuple[str, str]] = set()
        for dr in draws:
            iso = (dr.get("drawDate") or "")[:10]
            digs = dr.get("whiteBalls") or []
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", iso) or len(digs) != k or (iso, sess) in seen_p:
                continue
            seen_p.add((iso, sess))
            digs_int = [int(x) for x in digs]
            extra: dict[str, Any] = {"session": sess}
            if dr.get("multiplier") is not None:
                extra["wild_ball"] = int(dr["multiplier"])
            rows.append(
                mk_row(
                    gid, iso, seq=sess, draw_number=str(dr.get("drawId") or ""),
                    main=digs_int, drawn_order=digs_int,
                    ticket_str="".join(str(d) for d in digs_int),
                    extra=extra, source_id=sid, sort_main=False,
                )
            )
    return rows


# ---------------------------------------------------------------------------
# 12. MAINE CASH POP (Official rolling 2-year HTML)
# ---------------------------------------------------------------------------
def parse_maine_cash_pop() -> list[dict[str, Any]]:
    html = (RAW_DIR / "me_cash_pop_history.html").read_text(encoding="utf-8", errors="ignore")
    sess_map = {
        "early bird": "early_bird",
        "brunch": "brunch",
        "matinee": "matinee",
        "supper time": "supper_time",
        "night owl": "night_owl",
    }
    tr_pat = re.compile(
        r"<tr[^>]*>\s*<td>\s*(\d{2}/\d{2}/\d{4})\s*</td>\s*"
        r"<td>\s*([^<]+?)\s*</td>\s*<td>\s*(\d{1,2})\s*</td>\s*<td>\s*(\d+)\s*</td>",
        re.S,
    )
    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for m in tr_pat.finditer(html):
        iso = datetime.strptime(m.group(1), "%m/%d/%Y").strftime("%Y-%m-%d")
        sess = sess_map.get(m.group(2).strip().lower())
        num = int(m.group(3))
        dnum = m.group(4).strip()
        if not sess or not (1 <= num <= 15) or (iso, sess) in seen:
            continue
        seen.add((iso, sess))
        rows.append(
            mk_row(
                "us_me_cash_pop", iso, seq=sess, draw_number=dnum,
                main=[num], extra={"session": sess}, source_id="w5_me_cash_pop",
            )
        )
    return rows


# ---------------------------------------------------------------------------
# 13. RHODE ISLAND (Official JSON API, rolling 1-year)
# ---------------------------------------------------------------------------
def parse_rhode_island() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # The Numbers (4 digits, Midday & Evening)
    draws = json.loads((RAW_DIR / "ri_numbers.json").read_text(encoding="utf-8")).get("draws", [])
    seen: set[tuple[str, str]] = set()
    for dr in draws:
        iso = _epoch_ms_to_ny_date(dr["drawTime"])
        sess_raw = (dr.get("name") or "").strip().lower()
        sess = "midday" if "mid" in sess_raw else "evening"
        if (iso, sess) in seen:
            continue
        reg = None
        for res in dr.get("results") or []:
            if (res.get("drawType") or "").strip().lower() == "regular":
                reg = res.get("primary") or []
                break
        if not reg:
            continue
        raw_str = "".join(str(x).strip() for x in reg if re.match(r"^\d+$", str(x).strip()))
        if len(raw_str) != 4:
            continue
        digs = [int(c) for c in raw_str]
        seen.add((iso, sess))
        rows.append(
            mk_row(
                "us_ri_numbers", iso, seq=sess, draw_number=str(dr.get("id") or ""),
                main=digs, drawn_order=digs, ticket_str=raw_str,
                extra={"session": sess}, source_id="w5_ri_numbers", sort_main=False,
            )
        )

    # Wild Money (5/38 + 1/38 same-pool Extra ball in tertiary)
    draws_wm = json.loads((RAW_DIR / "ri_wild_money.json").read_text(encoding="utf-8")).get("draws", [])
    seen_wm: set[str] = set()
    for dr in draws_wm:
        iso = _epoch_ms_to_ny_date(dr["drawTime"])
        if iso in seen_wm:
            continue
        reg_res = None
        for res in dr.get("results") or []:
            if (res.get("drawType") or "").strip().lower() == "regular":
                reg_res = res
                break
        if not reg_res:
            continue
        nums = [int(x) for x in (reg_res.get("primary") or []) if re.match(r"^\d+$", str(x).strip())]
        bonus = [int(x) for x in (reg_res.get("tertiary") or []) if re.match(r"^\d+$", str(x).strip())]
        if len(nums) != 5 or len(bonus) != 1:
            continue
        seen_wm.add(iso)
        reg_pts = [pt for pt in (dr.get("prizeTiers") or []) if (pt.get("drawType") or "").strip().lower() == "regular"]
        total_shares = sum(int(pt.get("shareCount") or 0) for pt in reg_pts)
        winners = None
        jp = None
        top = [pt for pt in reg_pts if (pt.get("name") or "").strip() == "5/5"]
        if top:
            if total_shares > 0:
                winners = sum(int(pt.get("shareCount") or 0) for pt in top)
            sa = top[0].get("shareAmount")
            if sa is not None and float(sa) > 0:
                jp = (float(sa) / 100.0) * (winners if (winners and winners > 1) else 1)
        rows.append(
            mk_row(
                "us_ri_wild_money", iso, seq=1, draw_number=str(dr.get("id") or ""),
                main=nums, bonus=bonus, jackpot=jp, winners=winners, source_id="w5_ri_wild_money",
            )
        )
    return rows


# ---------------------------------------------------------------------------
# QUALITY GATES AGAINST DUCKDB REGIMES (READ-ONLY)
# ---------------------------------------------------------------------------
def validate_draws(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    con = duckdb.connect(str(DATA_DB / "lottery_atlas.duckdb"), read_only=True)
    games_meta = {
        r[0]: r[1]
        for r in con.execute("SELECT game_id, mechanic_family FROM games").fetchall()
    }
    regimes_by_game: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in con.execute("""
        SELECT game_id, regime_id, effective_from, effective_to,
               main_pick_k, main_pool_n, main_min_val, main_max_val,
               bonus_pick_m, bonus_pool_b, bonus_from_same_pool, bonus_min_val, bonus_max_val
        FROM game_rule_regimes
        WHERE main_pick_k IS NOT NULL AND main_min_val IS NOT NULL AND main_max_val IS NOT NULL
        ORDER BY game_id, effective_from
    """).fetchall():
        regimes_by_game[r[0]].append({
            "regime_id": r[1],
            "effective_from": r[2] or "0001-01-01",
            "effective_to": r[3] or "9999-12-31",
            "main_pick_k": int(r[4]),
            "main_pool_n": int(r[5]),
            "main_min_val": int(r[6]),
            "main_max_val": int(r[7]),
            "bonus_pick_m": int(r[8] or 0),
            "bonus_pool_b": int(r[9] or 0),
            "bonus_from_same_pool": bool(r[10]),
            "bonus_min_val": int(r[11]) if r[11] is not None else None,
            "bonus_max_val": int(r[12]) if r[12] is not None else None,
        })
    con.close()

    valid: list[dict[str, Any]] = []
    seen_draw_ids: set[str] = set()
    rejected: Counter[str] = Counter()
    earlier_than_regime: dict[str, tuple[str, str]] = {}

    for row in rows:
        gid = row["game_id"]
        did = row["draw_id"]
        dt = row["draw_date"]
        if gid not in games_meta:
            rejected[f"{gid}:unknown_game_id"] += 1
            continue
        if did in seen_draw_ids:
            rejected[f"{gid}:duplicate_draw_id"] += 1
            continue
        mech = games_meta[gid]
        regs = regimes_by_game.get(gid, [])
        if not regs:
            rejected[f"{gid}:no_regime"] += 1
            continue

        # Match regime by date; if earlier than first regime_from (e.g. official archive extends earlier than LC),
        # validate against the first regime's pool rules and log for regime effective_from extension!
        matched_reg = None
        for reg in regs:
            if reg["effective_from"] <= dt <= reg["effective_to"]:
                matched_reg = reg
                break
        if matched_reg is None:
            if dt < regs[0]["effective_from"]:
                matched_reg = regs[0]
                prev_min = earlier_than_regime.get(gid, ("9999-12-31", regs[0]["effective_from"]))[0]
                if dt < prev_min:
                    earlier_than_regime[gid] = (dt, regs[0]["effective_from"])
            else:
                rejected[f"{gid}:outside_regime_date:{dt}"] += 1
                continue

        nums = json.loads(row["main_numbers"]) if row["main_numbers"] else []
        if len(nums) != matched_reg["main_pick_k"]:
            rejected[f"{gid}:wrong_pick_k"] += 1
            continue
        if any(n < matched_reg["main_min_val"] or n > matched_reg["main_max_val"] for n in nums):
            rejected[f"{gid}:ball_out_of_range"] += 1
            continue

        if mech == "digits_draw":
            if len(row["ticket_number_str"]) != matched_reg["main_pick_k"]:
                rejected[f"{gid}:bad_ticket_str"] += 1
                continue
        else:
            if len(set(nums)) != len(nums):
                rejected[f"{gid}:duplicate_main_ball"] += 1
                continue
            if nums != sorted(nums):
                rejected[f"{gid}:unsorted_main"] += 1
                continue

        b_pick = matched_reg["bonus_pick_m"]
        b_nums = json.loads(row["bonus_numbers"]) if row["bonus_numbers"] else []
        if b_pick > 0:
            if len(b_nums) != b_pick:
                rejected[f"{gid}:wrong_bonus_k"] += 1
                continue
            if any(b < matched_reg["bonus_min_val"] or b > matched_reg["bonus_max_val"] for b in b_nums):
                rejected[f"{gid}:bonus_out_of_range"] += 1
                continue
            if matched_reg["bonus_from_same_pool"] and set(b_nums).intersection(nums):
                rejected[f"{gid}:bonus_overlaps_same_pool"] += 1
                continue

        seen_draw_ids.add(did)
        valid.append(row)

    # Check for anomalous same-day cross-session identical draws (like GA Cash 4 LC bug!)
    by_gd: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(list)
    for r in valid:
        by_gd[(r["game_id"], r["draw_date"])].append((r["draw_id"], r["main_numbers"]))
    dup_session_stats: dict[str, tuple[int, int]] = defaultdict(lambda: (0, 0))
    for (gid, _), items in by_gd.items():
        if len(items) > 1:
            tot, same = dup_session_stats[gid]
            tot += 1
            vals = [v for _, v in items]
            if len(set(vals)) < len(vals):
                same += 1
            dup_session_stats[gid] = (tot, same)

    return valid, {
        "rejected": dict(rejected),
        "earlier_than_regime": earlier_than_regime,
        "multi_session_same_num_rates": {
            g: f"{s}/{t} ({100.0*s/t:.2f}%)" for g, (t, s) in sorted(dup_session_stats.items()) if t > 0
        },
    }


def main() -> None:
    print("Parsing all 13 official East & South US states...", flush=True)
    all_rows: list[dict[str, Any]] = []
    parsers = [
        ("FL Cash Pop", parse_fl_cash_pop),
        ("NC Cash Pop", parse_nc_cash_pop),
        ("Louisiana (5 games)", parse_louisiana),
        ("Pennsylvania (7 games)", parse_pennsylvania),
        ("New Jersey (4 games)", parse_new_jersey),
        ("Georgia (4 games)", parse_georgia),
        ("Delaware (4 games)", parse_delaware),
        ("Vermont/Tri-State (4 games)", parse_vermont_tristate),
        ("Mississippi (4 games)", parse_mississippi),
        ("DC (3 games)", parse_dc),
        ("Connecticut (4 games)", parse_connecticut),
        ("Maine Cash Pop", parse_maine_cash_pop),
        ("Rhode Island (2 games)", parse_rhode_island),
    ]
    for label, fn in parsers:
        part = fn()
        print(f"  [PARSED] {label:30s} -> {len(part):7,d} rows", flush=True)
        all_rows.extend(part)

    valid_rows, qc = validate_draws(all_rows)
    print(f"\nQuality Gate: {len(valid_rows):,d} valid / {len(all_rows):,d} parsed (rejected: {len(all_rows) - len(valid_rows)})", flush=True)
    if qc["rejected"]:
        print("  Rejected breakdown:", qc["rejected"], flush=True)
    if qc["earlier_than_regime"]:
        print("  Games extending earlier than current DuckDB regime effective_from:", qc["earlier_than_regime"], flush=True)
    print("  Multi-session identical-number rate check (should match random 1/N chance):")
    for g, rate in qc["multi_session_same_num_rates"].items():
        print(f"    {g:28s}: {rate}")

    # Load all partial manifests, update exact record_count, verify 100% raw file coverage!
    manifest_rows: list[dict[str, Any]] = []
    for mfile in ("_manifest_direct.json", "_manifest_pa_nj_ga.json", "_manifest_nc_ms_dc.json", "_manifest_delaware.json"):
        mp = COLLECTOR_DIR / mfile
        if mp.exists():
            manifest_rows.extend(json.loads(mp.read_text(encoding="utf-8")))

    counts_by_sid = Counter(r["source_id"] for r in valid_rows)
    registered_paths: set[Path] = set()
    final_manifest: list[dict[str, Any]] = []
    for entry in manifest_rows:
        sid = entry["source_id"]
        rel = entry["local_path"]
        p = (REPO_ROOT / rel).resolve()
        if not p.exists() or p.stat().st_size == 0:
            raise RuntimeError(f"Missing or empty raw file in manifest: {p}")
        entry["sha256"] = sha256_file(p)
        entry["file_bytes"] = p.stat().st_size
        entry["record_count"] = int(counts_by_sid.get(sid, 0))
        if entry["record_count"] == 0:
            raise RuntimeError(f"Manifest source {sid} produced 0 valid records!")
        registered_paths.add(p)
        final_manifest.append(entry)

    # Verify ZERO orphan files in data/raw/agent_w5_us_official_east_south/
    disk_files = {p.resolve() for p in RAW_DIR.rglob("*") if p.is_file()}
    orphans = disk_files - registered_paths
    if orphans:
        raise RuntimeError(f"Found unregistered orphan files in {RAW_DIR}: {orphans}")

    # Sort draws deterministically and write staged Parquet + manifest CSV!
    df_draws = pd.DataFrame(valid_rows).sort_values(["game_id", "draw_date", "draw_id"]).reset_index(drop=True)
    p_draws = write_staged_table(AGENT_SLUG, "draws", df_draws, as_parquet=True)
    p_man = write_staged_table(AGENT_SLUG, "sources_manifest", final_manifest, as_parquet=False)

    print(f"\nSTAGED SUCCESSFULLY:")
    print(f"  {p_draws.relative_to(REPO_ROOT)} ({len(df_draws):,d} draws, {df_draws['game_id'].nunique()} games)")
    print(f"  {p_man.relative_to(REPO_ROOT)} ({len(final_manifest)} verified raw files, 0 orphans)")

    # Print per-game summary table
    print("\n=== PER-GAME SUMMARY ===")
    for gid, grp in df_draws.groupby("game_id"):
        w_cnt = int(grp["jackpot_winners"].notna().sum())
        jp_cnt = int(grp["jackpot_local"].notna().sum())
        print(
            f"  {gid:30s} | {len(grp):6,d} draws | {grp['draw_date'].min()}..{grp['draw_date'].max()} | "
            f"jp={jp_cnt:5d} | win={w_cnt:5d}"
        )


if __name__ == "__main__":
    main()
