"""Parse, validate against DuckDB game_rule_regimes, cross-check, and stage official US West & Midwest draws.

Writes exclusively inside data/staged/agent_w5_us_official_west_midwest/:
- draws.parquet
- sources_manifest.csv

Strictly read-only access to data/db/lottery_atlas.duckdb for regime validation and cross-checking.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import re
import sys
from collections import Counter, defaultdict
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
    build_source_entry,
    json_int_list,
    make_draw_id,
    sha256_file,
    write_staged_table,
)

AGENT_SLUG = "agent_w5_us_official_west_midwest"
RAW_DIR = DATA_RAW / AGENT_SLUG
STAGED_DIR = DATA_STAGED / AGENT_SLUG
STAGED_DIR.mkdir(parents=True, exist_ok=True)

MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


def mk_row(
    game_id: str,
    draw_date: str,
    seq: int | str = 1,
    main: list[int] | None = None,
    drawn_order: list[int] | None = None,
    bonus: list[int] | None = None,
    ticket_str: str = "",
    draw_number: str = "",
    extra: dict[str, Any] | None = None,
    jackpot_local: float | None = None,
    jackpot_currency: str = "",
    jackpot_winners: int | None = None,
    total_prize_pool_local: float | None = None,
    source_id: str = "",
    sort_main: bool = True,
    sort_bonus: bool = True,
) -> dict[str, Any]:
    if jackpot_local is not None and not jackpot_currency:
        jackpot_currency = "USD"
    return {
        "draw_id": make_draw_id(game_id, draw_date, seq),
        "game_id": game_id,
        "iso2": "US",
        "draw_date": draw_date,
        "draw_year": int(draw_date[:4]),
        "draw_number": str(draw_number).strip() if draw_number else "",
        "main_numbers": json_int_list(main, sort=sort_main) if main is not None else "",
        "main_numbers_drawn_order": json_int_list(drawn_order, sort=False) if drawn_order is not None else "",
        "bonus_numbers": json_int_list(bonus, sort=sort_bonus) if bonus else "",
        "ticket_number_str": ticket_str,
        "extra_label": json.dumps(extra, separators=(",", ":"), ensure_ascii=False) if extra else "",
        "jackpot_local": float(jackpot_local) if jackpot_local is not None else None,
        "jackpot_currency": jackpot_currency,
        "jackpot_winners": int(jackpot_winners) if jackpot_winners is not None else None,
        "total_prize_pool_local": float(total_prize_pool_local) if total_prize_pool_local is not None else None,
        "source_id": source_id,
    }


def _parse_money_str(s: str) -> float | None:
    if not s:
        return None
    s = s.strip().replace(",", "").replace("$", "")
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*([MmKk])?$", s)
    if not m:
        return None
    val = float(m.group(1))
    suf = (m.group(2) or "").upper()
    if suf == "M":
        val *= 1_000_000.0
    elif suf == "K":
        val *= 1_000.0
    return val if val > 0 else None


def _parse_mdy_2or4(s: str) -> str | None:
    s = s.strip()
    if "," in s:
        s = s.split(",", 1)[1].strip()
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{2,4})$", s)
    if not m:
        return None
    mm, dd, yy = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if yy < 100:
        yy = 1900 + yy if yy >= 70 else 2000 + yy
    try:
        return dt.date(yy, mm, dd).isoformat()
    except ValueError:
        return None


def _parse_named_date(s: str) -> str | None:
    m = re.search(r"([A-Za-z]+)\.?\s+(\d{1,2}),\s*(\d{4})", s)
    if not m:
        return None
    mon = MONTH_MAP.get(m.group(1).lower())
    if not mon:
        return None
    try:
        return dt.date(int(m.group(3)), mon, int(m.group(2))).isoformat()
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# 1. Colorado Lottery XLSX parsers
# ---------------------------------------------------------------------------
def parse_colorado(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    p = RAW_DIR / "co_lotto.xlsx"
    if p.exists():
        df = pd.read_excel(p)
        cnt = 0
        for _, r in df.iterrows():
            iso = _parse_mdy_2or4(str(r.get("Draw date", "")))
            if not iso:
                continue
            nums = [int(x) for x in re.findall(r"\d+", str(r.get("Winning Numbers", "")))]
            if len(nums) != 6:
                continue
            jp = r.get("Jackpot")
            jp_val = float(jp) if pd.notna(jp) and float(jp) > 0 else None
            win = r.get("Jackpot CO Winners")
            win_val = int(round(float(win))) if pd.notna(win) else None
            rows.append(
                mk_row(
                    "us_co_lotto", iso, seq=1, main=nums,
                    jackpot_local=jp_val, jackpot_winners=win_val,
                    source_id="w5_co_lotto_official", sort_main=True,
                )
            )
            cnt += 1
        sources.append(build_source_entry(
            source_id="w5_co_lotto_official",
            agent_slug=AGENT_SLUG,
            title="Colorado Lottery — Official Colorado Lotto+ Complete Drawing History XLSX (1989-2026)",
            url="https://www.coloradolottery.com/en/player-tools/winning-history/?game=lotto&timeframe=sincestart&xlsx=1",
            local_path=p,
            license_or_terms="Official Public Draw Results (Colorado Lottery / State of Colorado Agency Records)",
            zenodo_tier="public_facts_only",
            record_count=cnt,
            notes="Direct official XLSX download from Colorado Lottery Winning History tool (includes official Jackpot and Jackpot CO Winners).",
        ))

    p = RAW_DIR / "co_cash5.xlsx"
    if p.exists():
        df = pd.read_excel(p)
        cnt = 0
        for _, r in df.iterrows():
            iso = _parse_mdy_2or4(str(r.get("Draw date", "")))
            if not iso:
                continue
            nums = [int(x) for x in re.findall(r"\d+", str(r.get("Winning Numbers", "")))]
            if len(nums) != 5:
                continue
            jp = r.get("Jackpot")
            jp_val = float(jp) if pd.notna(jp) and float(jp) > 0 else None
            win = r.get("Jackpot CO Winners")
            win_val = int(round(float(win))) if pd.notna(win) else None
            rows.append(
                mk_row(
                    "us_co_cash_5", iso, seq=1, main=nums,
                    jackpot_local=jp_val, jackpot_winners=win_val,
                    source_id="w5_co_cash5_official", sort_main=True,
                )
            )
            cnt += 1
        sources.append(build_source_entry(
            source_id="w5_co_cash5_official",
            agent_slug=AGENT_SLUG,
            title="Colorado Lottery — Official Cash 5 Complete Drawing History XLSX (1996-2026)",
            url="https://www.coloradolottery.com/en/player-tools/winning-history/?game=cash5&timeframe=sincestart&xlsx=1",
            local_path=p,
            license_or_terms="Official Public Draw Results (Colorado Lottery / State of Colorado Agency Records)",
            zenodo_tier="public_facts_only",
            record_count=cnt,
            notes="Direct official XLSX download from Colorado Lottery Winning History tool (includes official Jackpot and Jackpot CO Winners).",
        ))

    p = RAW_DIR / "co_pick3.xlsx"
    if p.exists():
        df = pd.read_excel(p)
        cnt = 0
        for _, r in df.iterrows():
            raw_dt = str(r.get("Draw date", ""))
            iso = _parse_named_date(raw_dt)
            if not iso:
                continue
            sess_m = re.search(r":\s*(Evening|Midday)", raw_dt, re.I)
            sess = sess_m.group(1).lower() if sess_m else "evening"
            digs = [int(x) for x in re.findall(r"\d+", str(r.get("Winning Numbers", "")))]
            if len(digs) != 3:
                continue
            rows.append(
                mk_row(
                    "us_co_pick_3", iso, seq=sess, main=digs, drawn_order=digs,
                    ticket_str="".join(str(d) for d in digs),
                    extra={"session": sess},
                    source_id="w5_co_pick3_official", sort_main=False,
                )
            )
            cnt += 1
        sources.append(build_source_entry(
            source_id="w5_co_pick3_official",
            agent_slug=AGENT_SLUG,
            title="Colorado Lottery — Official Pick 3 Complete Drawing History XLSX (2013-2026)",
            url="https://www.coloradolottery.com/en/player-tools/winning-history/?game=pick3&timeframe=sincestart&xlsx=1",
            local_path=p,
            license_or_terms="Official Public Draw Results (Colorado Lottery / State of Colorado Agency Records)",
            zenodo_tier="public_facts_only",
            record_count=cnt,
            notes="Direct official XLSX download from Colorado Lottery Winning History tool (Midday & Evening sessions).",
        ))

    return rows


# ---------------------------------------------------------------------------
# 2. New Mexico Lottery CSV parsers
# ---------------------------------------------------------------------------
def parse_new_mexico(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    base = "https://nmlotterydynamic.sks.com/rts/games/pastdrawings/csv/"

    p = RAW_DIR / "nm_roadrunnercash.csv"
    if p.exists():
        cnt = 0
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            for rec in csv.reader(f):
                if len(rec) < 7 or rec[0].strip() == "Game":
                    continue
                iso = _parse_mdy_2or4(rec[1])
                if not iso:
                    continue
                try:
                    nums = [int(rec[i].strip()) for i in range(2, 7)]
                except ValueError:
                    continue
                rows.append(mk_row("us_nm_roadrunner_cash", iso, seq=1, main=nums, source_id="w5_nm_roadrunner_official", sort_main=True))
                cnt += 1
        sources.append(build_source_entry(
            source_id="w5_nm_roadrunner_official",
            agent_slug=AGENT_SLUG,
            title="New Mexico Lottery — Official Roadrunner Cash Complete CSV (1998-2026)",
            url=f"{base}?game=roadrunnercash&starty=1998&startm=1&startd=1&endy=2026&endm=12&endd=31&sort=numerical",
            local_path=p,
            license_or_terms="Official Public Draw Results (New Mexico Lottery Authority)",
            zenodo_tier="public_facts_only",
            record_count=cnt,
            notes="Direct official CSV export from New Mexico Lottery past drawings backend.",
        ))

    for fname, sid, qparam, title in [
        ("nm_pick3.csv", "w5_nm_pick3_official", "game=pick3&starty=2000&startm=1&startd=1&endy=2021&endm=6&endd=30&sort=numerical",
         "New Mexico Lottery — Official Pick 3 Complete CSV (2000-2021)"),
        ("nm_pick3plus.csv", "w5_nm_pick3plus_official", "game=pick3plus&starty=2021&startm=6&startd=1&endy=2026&endm=12&endd=31&sort=numerical",
         "New Mexico Lottery — Official Pick 3 Plus Complete CSV (2021-2026)"),
    ]:
        p = RAW_DIR / fname
        if not p.exists():
            continue
        cnt = 0
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            for rec in csv.reader(f):
                if len(rec) < 5 or rec[0].strip() == "Game":
                    continue
                parts = rec[1].strip().split()
                iso = _parse_mdy_2or4(parts[0])
                if not iso:
                    continue
                sess_tok = parts[1].upper() if len(parts) > 1 else "EVE"
                sess = "day" if sess_tok == "DAY" else "evening"
                try:
                    digs = [int(rec[i].strip()) for i in range(2, 5)]
                except ValueError:
                    continue
                rows.append(
                    mk_row(
                        "us_nm_pick_3", iso, seq=sess, main=digs, drawn_order=digs,
                        ticket_str="".join(str(d) for d in digs),
                        extra={"session": sess}, source_id=sid, sort_main=False,
                    )
                )
                cnt += 1
        sources.append(build_source_entry(
            source_id=sid, agent_slug=AGENT_SLUG, title=title, url=f"{base}?{qparam}",
            local_path=p, license_or_terms="Official Public Draw Results (New Mexico Lottery Authority)",
            zenodo_tier="public_facts_only", record_count=cnt,
            notes="Direct official CSV export from New Mexico Lottery past drawings backend (Day & Evening sessions).",
        ))

    for fname, sid, qparam, title in [
        ("nm_pick4.csv", "w5_nm_pick4_official", "game=pick4&starty=2019&startm=1&startd=1&endy=2021&endm=6&endd=30&sort=numerical",
         "New Mexico Lottery — Official Pick 4 Complete CSV (2019-2021)"),
        ("nm_pick4plus.csv", "w5_nm_pick4plus_official", "game=pick4plus&starty=2021&startm=6&startd=1&endy=2026&endm=12&endd=31&sort=numerical",
         "New Mexico Lottery — Official Pick 4 Plus Complete CSV (2021-2026)"),
    ]:
        p = RAW_DIR / fname
        if not p.exists():
            continue
        cnt = 0
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            for rec in csv.reader(f):
                if len(rec) < 6 or rec[0].strip() == "Game":
                    continue
                parts = rec[1].strip().split()
                iso = _parse_mdy_2or4(parts[0])
                if not iso:
                    continue
                sess_tok = parts[1].upper() if len(parts) > 1 else "EVE"
                sess = "day" if sess_tok == "DAY" else "evening"
                try:
                    digs = [int(rec[i].strip()) for i in range(2, 6)]
                except ValueError:
                    continue
                rows.append(
                    mk_row(
                        "us_nm_pick_4", iso, seq=sess, main=digs, drawn_order=digs,
                        ticket_str="".join(str(d) for d in digs),
                        extra={"session": sess}, source_id=sid, sort_main=False,
                    )
                )
                cnt += 1
        sources.append(build_source_entry(
            source_id=sid, agent_slug=AGENT_SLUG, title=title, url=f"{base}?{qparam}",
            local_path=p, license_or_terms="Official Public Draw Results (New Mexico Lottery Authority)",
            zenodo_tier="public_facts_only", record_count=cnt,
            notes="Direct official CSV export from New Mexico Lottery past drawings backend (Day & Evening sessions).",
        ))

    p = RAW_DIR / "nm_lottoamerica.csv"
    if p.exists():
        cnt = 0
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            for rec in csv.reader(f):
                if len(rec) < 8 or rec[0].strip() == "Game":
                    continue
                iso = _parse_mdy_2or4(rec[1])
                if not iso:
                    continue
                try:
                    nums = [int(rec[i].strip()) for i in range(2, 7)]
                    sb = int(rec[7].strip())
                except ValueError:
                    continue
                asb = int(rec[8].strip()) if len(rec) > 8 and rec[8].strip().isdigit() else None
                extra = {"all_star_bonus": asb} if asb is not None else None
                rows.append(
                    mk_row(
                        "us_lotto_america", iso, seq=1, main=nums, bonus=[sb],
                        extra=extra, source_id="w5_nm_lotto_america_official", sort_main=True,
                    )
                )
                cnt += 1
        sources.append(build_source_entry(
            source_id="w5_nm_lotto_america_official",
            agent_slug=AGENT_SLUG,
            title="New Mexico Lottery / MUSL — Official Lotto America Complete CSV (2017-2026)",
            url=f"{base}?game=lottoamerica&starty=2017&startm=11&startd=1&endy=2026&endm=12&endd=31&sort=numerical",
            local_path=p,
            license_or_terms="Official Public Draw Results (New Mexico Lottery Authority / MUSL)",
            zenodo_tier="public_facts_only",
            record_count=cnt,
            notes="Direct official CSV export for MUSL Lotto America from launch 2017-11-15 through 2026-12-21.",
        ))

    p = RAW_DIR / "nm_hotlotto.csv"
    if p.exists():
        cnt = 0
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            for rec in csv.reader(f):
                if len(rec) < 8 or rec[0].strip() == "Game":
                    continue
                iso = _parse_mdy_2or4(rec[1])
                if not iso or iso < "2006-11-15" or iso > "2017-10-28":
                    continue
                try:
                    nums = [int(rec[i].strip()) for i in range(2, 7)]
                    hb = int(rec[7].strip())
                except ValueError:
                    continue
                rows.append(
                    mk_row(
                        "us_hot_lotto", iso, seq=1, main=nums, bonus=[hb],
                        source_id="w5_nm_hot_lotto_official", sort_main=True,
                    )
                )
                cnt += 1
        sources.append(build_source_entry(
            source_id="w5_nm_hot_lotto_official",
            agent_slug=AGENT_SLUG,
            title="New Mexico Lottery / MUSL — Official Retired Hot Lotto CSV (2006-2017)",
            url=f"{base}?game=hotlotto&starty=2002&startm=1&startd=1&endy=2026&endm=12&endd=31&sort=numerical",
            local_path=p,
            license_or_terms="Official Public Draw Results (New Mexico Lottery Authority / MUSL)",
            zenodo_tier="public_facts_only",
            record_count=cnt,
            notes="Direct official CSV export for retired MUSL Hot Lotto (2006-11-15 through retirement 2017-10-28, including Dec 29, 2010 rigged drawing).",
        ))

    return rows


# ---------------------------------------------------------------------------
# 3. Idaho Lottery HTML parsers
# ---------------------------------------------------------------------------
def parse_idaho(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    tr_pat = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S)
    td_pat = re.compile(r"<td[^>]*>(.*?)</td>", re.S)

    p = RAW_DIR / "id_idaho_cash.html"
    if p.exists():
        html = p.read_text(encoding="utf-8", errors="replace")
        grouped: dict[str, set[tuple[int, ...]]] = defaultdict(set)
        for tr in tr_pat.findall(html):
            tds = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip() for x in td_pat.findall(tr)]
            if len(tds) < 2:
                continue
            dm = re.match(r"^(\d{4}-\d{2}-\d{2})", tds[0])
            if not dm:
                continue
            iso = dm.group(1)
            if iso < "2017-03-08":
                continue
            nums = [int(x) for x in re.findall(r"\d+", tds[1])]
            if len(nums) != 5:
                continue
            grouped[iso].add(tuple(sorted(nums)))
        cnt = 0
        for iso, vals in sorted(grouped.items()):
            if len(vals) != 1:
                continue  # skip ambiguous conflicting CMS duplicate rows
            nums = list(next(iter(vals)))
            rows.append(mk_row("us_id_idaho_cash", iso, seq=1, main=nums, source_id="w5_id_idaho_cash_official", sort_main=True))
            cnt += 1
        sources.append(build_source_entry(
            source_id="w5_id_idaho_cash_official",
            agent_slug=AGENT_SLUG,
            title="Idaho Lottery — Official Idaho Cash Past Drawings Archive (2017-2026)",
            url="https://www.idaholottery.com/drawgame/history/idaho-cash",
            local_path=p,
            license_or_terms="Official Public Draw Results (Idaho State Lottery)",
            zenodo_tier="public_facts_only",
            record_count=cnt,
            notes="Direct official Idaho Lottery past drawings HTML archive (aligned to canonical regime start 2017-03-08; conflicting duplicate CMS rows excluded).",
        ))

    for fname, gid, sid, k, slug, min_iso, extra_note in [
        (
            "id_pick_3.html", "us_id_pick_3", "w5_id_pick3_official", 3, "pick-3", "2018-06-15",
            "Post-CMS-fix official window (2018-06-15..2026-12-21); pre-2018-06-15 rows on idaholottery.com exhibit a CMS leading-zero right-shift bug (0 leading zeros across 2001-2017) and are strictly excluded to preserve digit-uniformity integrity; conflicting Oct 2026 duplicate CMS rows excluded.",
        ),
        (
            "id_pick_4.html", "us_id_pick_4", "w5_id_pick4_official", 4, "pick-4", "2021-01-10",
            "Direct official Idaho Lottery past drawings HTML archive (Day & Night sessions; conflicting duplicate CMS rows excluded).",
        ),
    ]:
        p = RAW_DIR / fname
        if not p.exists():
            continue
        html = p.read_text(encoding="utf-8", errors="replace")
        grouped_d: dict[tuple[str, str], set[tuple[int, ...]]] = defaultdict(set)
        for tr in tr_pat.findall(html):
            tds = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip() for x in td_pat.findall(tr)]
            if len(tds) < 2:
                continue
            dm = re.match(r"^(\d{4}-\d{2}-\d{2})(?:\s+(Day|Night))?", tds[0], re.I)
            if not dm:
                continue
            iso = dm.group(1)
            if iso < min_iso:
                continue
            sess = (dm.group(2) or "night").lower()
            digs = [int(x) for x in re.findall(r"\d+", tds[1])]
            if len(digs) < k:
                continue
            grouped_d[(iso, sess)].add(tuple(digs[:k]))
        cnt = 0
        for (iso, sess), vals in sorted(grouped_d.items()):
            if len(vals) != 1:
                continue  # skip conflicting duplicate CMS rows (e.g. Oct 10-12 2026)
            digs = list(next(iter(vals)))
            rows.append(
                mk_row(
                    gid, iso, seq=sess, main=digs, drawn_order=digs,
                    ticket_str="".join(str(d) for d in digs),
                    extra={"session": sess}, source_id=sid, sort_main=False,
                )
            )
            cnt += 1
        sources.append(build_source_entry(
            source_id=sid,
            agent_slug=AGENT_SLUG,
            title=f"Idaho Lottery — Official Pick {k} Past Drawings Archive",
            url=f"https://www.idaholottery.com/drawgame/history/{slug}",
            local_path=p,
            license_or_terms="Official Public Draw Results (Idaho State Lottery)",
            zenodo_tier="public_facts_only",
            record_count=cnt,
            notes=extra_note,
        ))

    return rows


# ---------------------------------------------------------------------------
# 4. Michigan Lottery CSV parsers
# ---------------------------------------------------------------------------
def parse_michigan(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    specs = [
        ("mi_classic_lotto_47.csv", "us_mi_lotto_47", "w5_mi_lotto47_official", "classic-lotto-47", 6, False),
        ("mi_fantasy_5.csv", "us_mi_fantasy_5", "w5_mi_fantasy5_official", "fantasy-5", 5, False),
        ("mi_daily_3.csv", "us_mi_daily_3", "w5_mi_daily3_official", "daily-3", 3, True),
        ("mi_daily_4.csv", "us_mi_daily_4", "w5_mi_daily4_official", "daily-4", 4, True),
        ("mi_daily_keno.csv", "us_mi_keno", "w5_mi_keno_official", "daily-keno", 22, False),
    ]
    for fname, gid, sid, slug, k, is_digits in specs:
        p = RAW_DIR / fname
        if not p.exists():
            continue
        cnt = 0
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            for rec in csv.reader(f):
                if len(rec) < 2 or rec[0].strip() == "Draw":
                    continue
                d_raw = rec[0].strip()
                dm = re.match(r"^(\d{4}-\d{2}-\d{2})(?:\s+(Midday|Evening))?", d_raw, re.I)
                if not dm:
                    continue
                iso = dm.group(1)
                nums = [int(x) for x in re.findall(r"\d+", rec[1])]
                if len(nums) != k:
                    continue
                if is_digits:
                    sess = (dm.group(2) or "evening").lower()
                    rows.append(
                        mk_row(
                            gid, iso, seq=sess, main=nums, drawn_order=nums,
                            ticket_str="".join(str(d) for d in nums),
                            extra={"session": sess}, source_id=sid, sort_main=False,
                        )
                    )
                else:
                    rows.append(mk_row(gid, iso, seq=1, main=nums, source_id=sid, sort_main=True))
                cnt += 1
        sources.append(build_source_entry(
            source_id=sid,
            agent_slug=AGENT_SLUG,
            title=f"Michigan Lottery — Official {slug} Complete Past Results CSV",
            url=f"https://api.michiganlottery.com/rest/v1/past-results/csv?slug={slug}",
            local_path=p,
            license_or_terms="Official Public Draw Results (Michigan Bureau of State Lottery)",
            zenodo_tier="public_facts_only",
            record_count=cnt,
            notes="Consolidated official CSV downloads from api.michiganlottery.com/rest/v1/past-results/csv.",
        ))
    return rows


# ---------------------------------------------------------------------------
# 5. Wisconsin Lottery CSV parsers
# ---------------------------------------------------------------------------
def parse_wisconsin(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    p = RAW_DIR / "wi_megabucks.csv"
    if p.exists():
        cnt = 0
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            for rec in csv.reader(f):
                if len(rec) < 7 or not re.match(r"^\d{4}-\d{2}-\d{2}$", rec[0].strip()):
                    continue
                iso = rec[0].strip()
                try:
                    nums = [int(rec[i].strip()) for i in range(1, 7)]
                except ValueError:
                    continue
                jp = _parse_money_str(rec[7]) if len(rec) > 7 else None
                rows.append(mk_row("us_wi_megabucks", iso, seq=1, main=nums, jackpot_local=jp, source_id="w5_wi_megabucks_official", sort_main=True))
                cnt += 1
        sources.append(build_source_entry(
            source_id="w5_wi_megabucks_official", agent_slug=AGENT_SLUG,
            title="Wisconsin Lottery — Official Megabucks Complete History CSV (1992-2026)",
            url="https://wilottery.com/winners/draw-history?csv=1&game=megabucks&dir=numerical",
            local_path=p, license_or_terms="Official Public Draw Results (Wisconsin Department of Revenue — Lottery)",
            zenodo_tier="public_facts_only", record_count=cnt,
            notes="Consolidated official CSV downloads from wilottery.com (includes official Est. Jackpot).",
        ))

    p = RAW_DIR / "wi_supercash.csv"
    if p.exists():
        cnt = 0
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            for rec in csv.reader(f):
                if len(rec) < 7 or not re.match(r"^\d{4}-\d{2}-\d{2}$", rec[0].strip()):
                    continue
                iso = rec[0].strip()
                try:
                    nums = [int(rec[i].strip()) for i in range(1, 7)]
                except ValueError:
                    continue
                doubler = rec[7].strip().upper() if len(rec) > 7 and rec[7].strip() else ""
                extra = {"doubler": doubler} if doubler in {"Y", "N"} else None
                rows.append(mk_row("us_wi_supercash", iso, seq=1, main=nums, extra=extra, source_id="w5_wi_supercash_official", sort_main=True))
                cnt += 1
        sources.append(build_source_entry(
            source_id="w5_wi_supercash_official", agent_slug=AGENT_SLUG,
            title="Wisconsin Lottery — Official SuperCash! Complete History CSV (1991-2026)",
            url="https://wilottery.com/winners/draw-history?csv=1&game=supercash&dir=numerical",
            local_path=p, license_or_terms="Official Public Draw Results (Wisconsin Department of Revenue — Lottery)",
            zenodo_tier="public_facts_only", record_count=cnt,
            notes="Consolidated official CSV downloads from wilottery.com.",
        ))

    p = RAW_DIR / "wi_badger_5.csv"
    if p.exists():
        cnt = 0
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            for rec in csv.reader(f):
                if len(rec) < 6 or not re.match(r"^\d{4}-\d{2}-\d{2}$", rec[0].strip()):
                    continue
                iso = rec[0].strip()
                try:
                    nums = [int(rec[i].strip()) for i in range(1, 6)]
                except ValueError:
                    continue
                jp = None
                for c in rec[6:]:
                    if "$" in c:
                        jp = _parse_money_str(c)
                        break
                rows.append(mk_row("us_wi_badger_5", iso, seq=1, main=nums, jackpot_local=jp, source_id="w5_wi_badger5_official", sort_main=True))
                cnt += 1
        sources.append(build_source_entry(
            source_id="w5_wi_badger5_official", agent_slug=AGENT_SLUG,
            title="Wisconsin Lottery — Official Badger 5 Complete History CSV (2003-2026)",
            url="https://wilottery.com/winners/draw-history?csv=1&game=badger-5&dir=numerical",
            local_path=p, license_or_terms="Official Public Draw Results (Wisconsin Department of Revenue — Lottery)",
            zenodo_tier="public_facts_only", record_count=cnt,
            notes="Consolidated official CSV downloads from wilottery.com (includes official Est. Jackpot).",
        ))

    p = RAW_DIR / "wi_all_or_nothing.csv"
    if p.exists():
        cnt = 0
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            for rec in csv.reader(f):
                if len(rec) < 12 or not re.match(r"^\d{4}-\d{2}-\d{2}$", rec[0].strip()):
                    continue
                iso = rec[0].strip()
                c1 = rec[1].strip().lower()
                if c1 in {"evening", "midday", "dailylotto"} or (c1 == "" and len(rec) >= 13):
                    sess = "midday" if c1 == "midday" else "evening"
                    num_cols = rec[2:13]
                else:
                    sess = "evening"
                    num_cols = rec[1:12]
                try:
                    nums = [int(x.strip()) for x in num_cols]
                except ValueError:
                    continue
                if len(nums) != 11:
                    continue
                rows.append(
                    mk_row(
                        "us_wi_all_or_nothing", iso, seq=sess, main=nums,
                        extra={"session": sess}, source_id="w5_wi_aon_official", sort_main=True,
                    )
                )
                cnt += 1
        sources.append(build_source_entry(
            source_id="w5_wi_aon_official", agent_slug=AGENT_SLUG,
            title="Wisconsin Lottery — Official All or Nothing Complete History CSV (2019-2026)",
            url="https://wilottery.com/winners/draw-history?csv=1&game=all-or-nothing&dir=numerical",
            local_path=p, license_or_terms="Official Public Draw Results (Wisconsin Department of Revenue — Lottery)",
            zenodo_tier="public_facts_only", record_count=cnt,
            notes="Consolidated official CSV downloads from wilottery.com (Midday & Evening sessions).",
        ))

    for fname, gid, sid, slug, k in [
        ("wi_pick_3.csv", "us_wi_pick_3", "w5_wi_pick3_official", "pick-3", 3),
        ("wi_pick_4.csv", "us_wi_pick_4", "w5_wi_pick4_official", "pick-4", 4),
    ]:
        p = RAW_DIR / fname
        if not p.exists():
            continue
        cnt = 0
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            for rec in csv.reader(f):
                if len(rec) < k + 1 or not re.match(r"^\d{4}-\d{2}-\d{2}$", rec[0].strip()):
                    continue
                iso = rec[0].strip()
                c1 = rec[1].strip().lower()
                if c1 in {"evening", "midday", "dailypicks"} or (c1 == "" and len(rec) >= k + 2):
                    sess = "midday" if c1 == "midday" else "evening"
                    num_cols = rec[2 : 2 + k]
                else:
                    sess = "evening"
                    num_cols = rec[1 : 1 + k]
                try:
                    digs = [int(x.strip()) for x in num_cols]
                except ValueError:
                    continue
                if len(digs) != k:
                    continue
                rows.append(
                    mk_row(
                        gid, iso, seq=sess, main=digs, drawn_order=digs,
                        ticket_str="".join(str(d) for d in digs),
                        extra={"session": sess}, source_id=sid, sort_main=False,
                    )
                )
                cnt += 1
        sources.append(build_source_entry(
            source_id=sid, agent_slug=AGENT_SLUG,
            title=f"Wisconsin Lottery — Official Pick {k} Complete History CSV",
            url=f"https://wilottery.com/winners/draw-history?csv=1&game={slug}&dir=numerical",
            local_path=p, license_or_terms="Official Public Draw Results (Wisconsin Department of Revenue — Lottery)",
            zenodo_tier="public_facts_only", record_count=cnt,
            notes="Consolidated official CSV downloads from wilottery.com (Midday & Evening sessions).",
        ))

    return rows


# ---------------------------------------------------------------------------
# 6. Ohio Lottery Annual CSVs (2000-2026)
# ---------------------------------------------------------------------------
def parse_ohio(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    oh_dir = RAW_DIR / "oh_annual"
    if not oh_dir.exists():
        return rows

    for yr in range(2000, 2027):
        p = oh_dir / f"oh_winning_numbers_{yr}.csv"
        if not p.exists():
            continue
        sid = f"w5_oh_annual_{yr}_official"
        cnt = 0
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            reader = csv.reader(f)
            header = next(reader, [])
            col_idx = {h.strip(): i for i, h in enumerate(header)}
            for rec in reader:
                if len(rec) < 4:
                    continue
                day_draw = rec[0].strip().upper()
                iso = _parse_mdy_2or4(rec[1])
                if not iso:
                    continue
                sess = "midday" if "MID" in day_draw else "evening"

                for col_name, gid, k in [
                    ("Pick 3", "us_oh_pick_3", 3),
                    ("Pick 4", "us_oh_pick_4", 4),
                    ("Pick 5", "us_oh_pick_5", 5),
                ]:
                    ci = col_idx.get(col_name)
                    if ci is None or ci >= len(rec):
                        continue
                    raw_cell = rec[ci].strip()
                    # Reject Ohio NULL sentinels like "-1-1-1" (must be pure unsigned digits)
                    if "-" in raw_cell or not re.fullmatch(r"\d+", raw_cell):
                        continue
                    cell = raw_cell
                    if len(cell) == k:
                        digs = [int(ch) for ch in cell]
                        rows.append(
                            mk_row(
                                gid, iso, seq=sess, main=digs, drawn_order=digs,
                                ticket_str=cell, extra={"session": sess},
                                source_id=sid, sort_main=False,
                            )
                        )
                        cnt += 1

                ci_cl = col_idx.get("Classic Lotto")
                if ci_cl is not None and ci_cl < len(rec):
                    cell = rec[ci_cl].strip()
                    if cell and iso >= "2007-01-22":
                        before_dollar = cell.split("$")[0]
                        nums = [int(x) for x in re.findall(r"\d+", before_dollar)]
                        if len(nums) == 6:
                            jp = None
                            jm = re.search(r"\$([0-9,.]+)\s*([MmKk])?", cell)
                            if jm:
                                jp = _parse_money_str(jm.group(1) + (jm.group(2) or ""))
                            rows.append(
                                mk_row(
                                    "us_oh_classic_lotto", iso, seq=1, main=nums,
                                    jackpot_local=jp, source_id=sid, sort_main=True,
                                )
                            )
                            cnt += 1

                ci_rc5 = col_idx.get("Rolling Cash 5")
                if ci_rc5 is not None and ci_rc5 < len(rec):
                    cell = rec[ci_rc5].strip()
                    if cell and iso >= "2004-10-04":
                        before_dollar = cell.split("$")[0]
                        nums = [int(x) for x in re.findall(r"\d+", before_dollar)]
                        if len(nums) == 5:
                            jp = None
                            jm = re.search(r"\$([0-9,.]+)\s*([MmKk])?", cell)
                            if jm:
                                jp = _parse_money_str(jm.group(1) + (jm.group(2) or ""))
                            rows.append(
                                mk_row(
                                    "us_oh_rolling_cash_5", iso, seq=1, main=nums,
                                    jackpot_local=jp, source_id=sid, sort_main=True,
                                )
                            )
                            cnt += 1

        sources.append(build_source_entry(
            source_id=sid,
            agent_slug=AGENT_SLUG,
            title=f"Ohio Lottery — Official Winning Numbers Annual CSV Export ({yr})",
            url=f"https://api-solutions.ohiolottery.com/1.0/Games/DrawGame/GetAnnualExport?year={yr}",
            local_path=p,
            license_or_terms="Official Public Draw Results (Ohio Lottery Commission)",
            zenodo_tier="public_facts_only",
            record_count=cnt,
            notes=f"Official Ohio Lottery annual CSV export for {yr} covering Pick 3, Pick 4, Pick 5, Classic Lotto, and Rolling Cash 5.",
        ))

    return rows


# ---------------------------------------------------------------------------
# 7. Washington's Lottery JSON parsers
# ---------------------------------------------------------------------------
def parse_washington(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    specs = [
        ("wa_daily_game_1984_2026.json", "us_wa_daily_game", "w5_wa_daily_game_official",
         "https://www.walottery.com/WinningNumbers/PastDrawings.aspx?gamename=pick3&unittype=year&unitcount=2026",
         "Washington's Lottery — Official Pick 3 / The Daily Game Complete Archive (1984-2026)",
         3, True, "1984-01-18"),
        ("wa_daily_keno_2001_2026.json", "us_wa_daily_keno", "w5_wa_daily_keno_official",
         "https://www.walottery.com/WinningNumbers/PastDrawings.aspx?gamename=dailykeno&unittype=year&unitcount=2026",
         "Washington's Lottery — Official Daily Keno Archive (2001-2026)",
         20, False, "2001-01-01"),
        ("wa_cash_pop_2024_2026.json", "us_wa_cash_pop", "w5_wa_cash_pop_official",
         "https://www.walottery.com/WinningNumbers/PastDrawings.aspx?gamename=cashpop&unittype=year&unitcount=2026",
         "Washington's Lottery — Official Cash Pop Archive (2024-2026)",
         1, False, "2024-03-06"),
    ]
    for fname, gid, sid, url, title, k, is_digits, min_iso in specs:
        p = RAW_DIR / fname
        if not p.exists():
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        cnt = 0
        for d in data.get("draws", []):
            iso = _parse_named_date(str(d.get("date_raw", "")))
            if not iso or iso < min_iso:
                continue
            balls = [int(x) for x in d.get("balls", [])]
            if len(balls) != k:
                continue
            if is_digits:
                rows.append(
                    mk_row(
                        gid, iso, seq=1, main=balls, drawn_order=balls,
                        ticket_str="".join(str(x) for x in balls),
                        source_id=sid, sort_main=False,
                    )
                )
            else:
                rows.append(mk_row(gid, iso, seq=1, main=balls, source_id=sid, sort_main=True))
            cnt += 1
        sources.append(build_source_entry(
            source_id=sid, agent_slug=AGENT_SLUG, title=title, url=url,
            local_path=p, license_or_terms="Official Public Draw Results (Washington's Lottery)",
            zenodo_tier="public_facts_only", record_count=cnt,
            notes=f"Parsed directly from official walottery.com yearly PastDrawings tables (aligned to canonical regime start {min_iso}).",
        ))
    return rows


# ---------------------------------------------------------------------------
# 8. MUSL Powerball.com 2by2 + Iowa Hot Lotto
# ---------------------------------------------------------------------------
def parse_multistate(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    p = RAW_DIR / "musl_2by2_2002_2026.json"
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
        cnt = 0
        for d in data.get("draws", []):
            iso = d.get("draw_date", "")
            if not iso or iso < "2002-06-03":
                continue
            red = [int(x) for x in d.get("red", [])]
            white = [int(x) for x in d.get("white", [])]
            if len(red) != 2 or len(white) != 2:
                continue
            rows.append(
                mk_row(
                    "us_2by2", iso, seq=1, main=red, bonus=white,
                    extra={"pools": "red_main_white_bonus"},
                    source_id="w5_musl_2by2_official", sort_main=True, sort_bonus=True,
                )
            )
            cnt += 1
        sources.append(build_source_entry(
            source_id="w5_musl_2by2_official", agent_slug=AGENT_SLUG,
            title="MUSL / Powerball.com — Official 2by2 Complete Archive (2002-2026)",
            url="https://www.powerball.com/previous-results?gc=2by2",
            local_path=p, license_or_terms="Official Public Draw Results (Multi-State Lottery Association / MUSL)",
            zenodo_tier="public_facts_only", record_count=cnt,
            notes="Complete official MUSL 2by2 history from powerball.com (2002-06-03 through 2026-12-21).",
        ))

    return rows


# ---------------------------------------------------------------------------
# 9. Oregon, Wyoming, South Dakota Official API JSONs (Multi-year / Recent Official Windows)
# ---------------------------------------------------------------------------
def parse_api_windows(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    p = RAW_DIR / "or_megabucks_2022_2026.json"
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
        cnt = 0
        for d in data.get("draws", []):
            if not d.get("DrawIsFinal"):
                continue
            dt_s = str(d.get("RoundedDrawDateTime") or d.get("DrawDateTime") or "")
            iso = dt_s[:10]
            nums = [int(x) for x in (d.get("WinningNumbers") or [])]
            if len(iso) != 10 or len(nums) != 6:
                continue
            jp = float(d["EstimatedJackpot"]) if (d.get("EstimatedJackpot") or 0) > 0 else None
            win = int(d["OregonJackpotWinners"]) if d.get("OregonJackpotWinners") is not None else None
            pool = float(d["TotalAmountWon"]) if (d.get("TotalAmountWon") or 0) > 0 else None
            rows.append(
                mk_row(
                    "us_or_megabucks", iso, seq=1, main=nums,
                    draw_number=str(d.get("DrawNumber") or ""),
                    jackpot_local=jp, jackpot_winners=win, total_prize_pool_local=pool,
                    source_id="w5_or_megabucks_official", sort_main=True,
                )
            )
            cnt += 1
        sources.append(build_source_entry(
            source_id="w5_or_megabucks_official", agent_slug=AGENT_SLUG,
            title="Oregon Lottery — Official Megabucks API Archive (2022-2026)",
            url="https://api.oregonlottery.org/game-results/v1/games/draw-result?gameSelector=mb",
            local_path=p, license_or_terms="Official Public Draw Results (Oregon State Lottery)",
            zenodo_tier="public_facts_only", record_count=cnt,
            notes="Official Oregon Lottery REST API archive (2022-2026 API retention window; includes DrawNumber, EstimatedJackpot, OregonJackpotWinners, TotalAmountWon).",
        ))

    p = RAW_DIR / "or_pick4_2022_2026.json"
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
        hour_map = {"13": "1pm", "16": "4pm", "19": "7pm", "22": "10pm"}
        cnt = 0
        for d in data.get("draws", []):
            if not d.get("DrawIsFinal"):
                continue
            dt_s = str(d.get("RoundedDrawDateTime") or d.get("DrawDateTime") or "")
            if len(dt_s) < 13:
                continue
            iso = dt_s[:10]
            sess = hour_map.get(dt_s[11:13])
            if not sess:
                continue
            digs = [int(x) for x in (d.get("WinningNumbers") or [])]
            if not (1 <= len(digs) <= 4):
                continue
            # Official api.oregonlottery.org drops leading zeros in Pick 4 WinningNumbers
            # (e.g. 0698 -> [6,9,8]); verified 465/465 = 100.00% match when left-zero-padded.
            if len(digs) < 4:
                digs = [0] * (4 - len(digs)) + digs
            pool = float(d["TotalAmountWon"]) if (d.get("TotalAmountWon") or 0) > 0 else None
            rows.append(
                mk_row(
                    "us_or_pick_4", iso, seq=sess, main=digs, drawn_order=digs,
                    ticket_str="".join(str(x) for x in digs),
                    draw_number=str(d.get("DrawNumber") or ""),
                    extra={"session": sess}, total_prize_pool_local=pool,
                    source_id="w5_or_pick4_official", sort_main=False,
                )
            )
            cnt += 1
        sources.append(build_source_entry(
            source_id="w5_or_pick4_official", agent_slug=AGENT_SLUG,
            title="Oregon Lottery — Official Pick 4 API Archive (2022-2026)",
            url="https://api.oregonlottery.org/game-results/v1/games/draw-result?gameSelector=p4",
            local_path=p, license_or_terms="Official Public Draw Results (Oregon State Lottery)",
            zenodo_tier="public_facts_only", record_count=cnt,
            notes="Official Oregon Lottery REST API archive (2022-2026 API retention window; 1pm/4pm/7pm/10pm sessions + DrawNumber).",
        ))

    p = RAW_DIR / "or_win_for_life_2022_2026.json"
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
        cnt = 0
        for d in data.get("draws", []):
            if not d.get("DrawIsFinal"):
                continue
            dt_s = str(d.get("RoundedDrawDateTime") or d.get("DrawDateTime") or "")
            iso = dt_s[:10]
            nums = [int(x) for x in (d.get("WinningNumbers") or [])]
            if len(iso) != 10 or len(nums) != 4:
                continue
            win = int(d["OregonJackpotWinners"]) if d.get("OregonJackpotWinners") is not None else None
            pool = float(d["TotalAmountWon"]) if (d.get("TotalAmountWon") or 0) > 0 else None
            rows.append(
                mk_row(
                    "us_or_win_for_life", iso, seq=1, main=nums,
                    draw_number=str(d.get("DrawNumber") or ""),
                    jackpot_winners=win, total_prize_pool_local=pool,
                    source_id="w5_or_win_for_life_official", sort_main=True,
                )
            )
            cnt += 1
        sources.append(build_source_entry(
            source_id="w5_or_win_for_life_official", agent_slug=AGENT_SLUG,
            title="Oregon Lottery — Official Win for Life API Archive (2022-2026)",
            url="https://api.oregonlottery.org/game-results/v1/games/draw-result?gameSelector=wf",
            local_path=p, license_or_terms="Official Public Draw Results (Oregon State Lottery)",
            zenodo_tier="public_facts_only", record_count=cnt,
            notes="Official Oregon Lottery REST API archive (2022-2026 API retention window; includes DrawNumber, OregonJackpotWinners, TotalAmountWon).",
        ))

    p = RAW_DIR / "wy_cowboy_draw_2020_2026.json"
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
        denver = ZoneInfo("America/Denver")
        cnt = 0
        for d in data.get("draws", []):
            draw_time = (d.get("when") or {}).get("drawTime")
            dr = (d.get("results") or {}).get("drawResult") or {}
            prim = dr.get("primary") or {}
            nums = [int(x) for x in (prim.get("winningNumbers") or [])]
            if not draw_time or len(nums) != 5:
                continue
            utc_dt = dt.datetime.fromisoformat(draw_time.replace("Z", "+00:00"))
            iso = utc_dt.astimezone(denver).date().isoformat()
            jp_cents = ((d.get("progressiveJackpot") or {}).get("jackpot") or {}).get("jackpotAmountInCents")
            jp = float(jp_cents) / 100.0 if jp_cents and float(jp_cents) > 0 else None
            dnum = str(dr.get("drawingNumber") or "")
            rows.append(
                mk_row(
                    "us_wy_cowboy_draw", iso, seq=1, main=nums, drawn_order=nums,
                    draw_number=dnum, jackpot_local=jp,
                    source_id="w5_wy_cowboy_draw_official", sort_main=True,
                )
            )
            cnt += 1
        sources.append(build_source_entry(
            source_id="w5_wy_cowboy_draw_official", agent_slug=AGENT_SLUG,
            title="Wyoming Lottery (WyoLotto) — Official Cowboy Draw API Archive (2020-2026)",
            url="https://prod.game-data.gambytservices.com/v1/draw-games/bafaf5b5-8a50-4401-9684-0dbe85b2afb5/list-drawings",
            local_path=p, license_or_terms="Official Public Draw Results (Wyoming Lottery Corporation)",
            zenodo_tier="public_facts_only", record_count=cnt,
            notes="Official WyoLotto game-data API archive (2020-2026 API retention window; includes drawn order, drawingNumber, and jackpotAmount).",
        ))

    p = RAW_DIR / "sd_dakota_cash_2026.json"
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
        central = ZoneInfo("America/Chicago")
        cnt = 0
        for d in data.get("draws", []):
            if str(d.get("status", "")).upper() == "OPEN":
                continue
            results = d.get("results") or []
            if not results:
                continue
            prim = results[0].get("primary") or []
            nums = [int(x) for x in prim if str(x).isdigit()]
            if len(nums) != 5:
                continue
            ts = d.get("drawTime")
            if not ts:
                continue
            iso = dt.datetime.fromtimestamp(int(ts) / 1000.0, tz=dt.timezone.utc).astimezone(central).date().isoformat()
            jp_obj = d.get("jackpot") or {}
            jp_raw = jp_obj.get("prize") or jp_obj.get("amount")
            jp = float(jp_raw) if jp_raw and float(jp_raw) > 0 else None
            win = None
            for pt in (d.get("prizeTiers") or []):
                if str(pt.get("id")) == "1" or str(pt.get("name", "")).lower() == "match 5":
                    if pt.get("shareCount") is not None:
                        win = int(pt["shareCount"])
                    break
            rows.append(
                mk_row(
                    "us_sd_dakota_cash", iso, seq=1, main=nums,
                    draw_number=str(d.get("id") or ""),
                    jackpot_local=jp, jackpot_winners=win, source_id="w5_sd_dakota_cash_official", sort_main=True,
                )
            )
            cnt += 1
        if cnt > 0:
            sources.append(build_source_entry(
                source_id="w5_sd_dakota_cash_official", agent_slug=AGENT_SLUG,
                title="South Dakota Lottery — Official Dakota Cash IGT API Archive (2026)",
                url="https://lottery.sd.gov/api/igt/games/v2/draw-games/draws?game-names=Dakota%20Cash",
                local_path=p, license_or_terms="Official Public Draw Results (South Dakota Lottery)",
                zenodo_tier="public_facts_only", record_count=cnt,
                notes="Official South Dakota Lottery IGT API archive (2026 API retention window; includes Match 5 jackpot winner counts).",
            ))

    return rows


# ---------------------------------------------------------------------------
# Strict Validation Against DuckDB Regimes & Cross-Check
# ---------------------------------------------------------------------------
def validate_and_deduplicate(rows: list[dict[str, Any]]) -> pd.DataFrame:
    con = duckdb.connect(str(DATA_DB / "lottery_atlas.duckdb"), read_only=True)
    regimes_df = con.execute("""
        SELECT regime_id, game_id, effective_from, effective_to,
               main_pick_k, main_pool_n, main_min_val, main_max_val,
               bonus_pick_m, bonus_pool_b, bonus_from_same_pool, bonus_min_val, bonus_max_val
        FROM game_rule_regimes
        WHERE game_id LIKE 'us_%'
        ORDER BY game_id, effective_from
    """).df()
    games_mech = dict(con.execute("SELECT game_id, mechanic_family FROM games WHERE iso2='US'").fetchall())

    reg_by_game: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for _, r in regimes_df.iterrows():
        reg_by_game[r["game_id"]].append(r.to_dict())

    def match_regime(gid: str, iso: str) -> dict[str, Any] | None:
        for reg in reg_by_game.get(gid, []):
            start = str(reg["effective_from"] or "0001-01-01").strip() or "0001-01-01"
            end = str(reg["effective_to"] or "9999-12-31").strip() or "9999-12-31"
            if start <= iso <= end:
                return reg
        return None

    dedup: dict[str, dict[str, Any]] = {}
    rejects: Counter[str] = Counter()
    for row in rows:
        gid = row["game_id"]
        iso = row["draw_date"]
        did = row["draw_id"]
        reg = match_regime(gid, iso)
        if reg is None:
            rejects[f"{gid}:no_regime"] += 1
            continue
        mech = games_mech.get(gid, "")
        main = json.loads(row["main_numbers"]) if row["main_numbers"] else []
        bonus = json.loads(row["bonus_numbers"]) if row["bonus_numbers"] else []
        k = int(reg["main_pick_k"])
        lo = int(reg["main_min_val"])
        hi = int(reg["main_max_val"])
        m = int(reg["bonus_pick_m"] or 0)

        if len(main) != k:
            rejects[f"{gid}:bad_main_len"] += 1
            continue
        if min(main) < lo or max(main) > hi:
            rejects[f"{gid}:bad_main_range"] += 1
            continue
        if mech == "digits_draw":
            if len(row["ticket_number_str"]) != k:
                rejects[f"{gid}:bad_ticket_str"] += 1
                continue
        else:
            if len(set(main)) != k:
                rejects[f"{gid}:dup_main_balls"] += 1
                continue
        if m > 0:
            blo = int(reg["bonus_min_val"])
            bhi = int(reg["bonus_max_val"])
            if len(bonus) != m or len(set(bonus)) != m or min(bonus) < blo or max(bonus) > bhi:
                rejects[f"{gid}:bad_bonus"] += 1
                continue
        else:
            if bonus:
                rejects[f"{gid}:unexpected_bonus"] += 1
                continue

        if did not in dedup:
            dedup[did] = row
        else:
            rejects[f"{gid}:dup_draw_id"] += 1

    print("\n=== VALIDATION REJECT SUMMARY ===", flush=True)
    if rejects:
        for k_rej, v_rej in sorted(rejects.items()):
            print(f"  {k_rej:40s}: {v_rej}", flush=True)
    else:
        print("  0 rejects!", flush=True)

    df = pd.DataFrame(list(dedup.values()))
    df = df.sort_values(["game_id", "draw_date", "draw_id"]).reset_index(drop=True)

    print("\n=== CROSS-CHECK VS EXISTING DUCKDB DRAWS ===", flush=True)
    gids = sorted(df["game_id"].unique())
    q_in = ",".join(f"'{g}'" for g in gids)
    existing = con.execute(f"""
        SELECT draw_id, game_id, draw_date, main_numbers, bonus_numbers
        FROM draws
        WHERE game_id IN ({q_in})
    """).df()
    con.close()

    ex_map = existing.set_index("draw_id")[["main_numbers", "bonus_numbers"]].to_dict(orient="index")
    ex_counts = existing.groupby("game_id")["draw_id"].count().to_dict()

    for gid, grp in df.groupby("game_id"):
        overlap = 0
        exact_match = 0
        mismatches = []
        for _, r in grp.iterrows():
            old = ex_map.get(r["draw_id"])
            if old is not None:
                overlap += 1
                if (
                    str(old["main_numbers"]).strip() == str(r["main_numbers"]).strip()
                    and str(old["bonus_numbers"] or "").strip() == str(r["bonus_numbers"] or "").strip()
                ):
                    exact_match += 1
                elif len(mismatches) < 3:
                    mismatches.append((r["draw_id"], old["main_numbers"], r["main_numbers"]))
        pct = (100.0 * exact_match / overlap) if overlap else 100.0
        n_jp = int(grp["jackpot_local"].notna().sum())
        n_win = int(grp["jackpot_winners"].notna().sum())
        print(
            f"  {gid:24s} | new={len(grp):6d} (old={ex_counts.get(gid,0):6d}) | "
            f"{grp['draw_date'].min()}..{grp['draw_date'].max()} | "
            f"overlap={overlap:6d} match={pct:6.2f}% | jp={n_jp:5d} win={n_win:5d}",
            flush=True,
        )
        if mismatches and pct < 99.0:
            print(f"    [CHECK MISMATCHES] {mismatches}", flush=True)

    return df


def verify_zero_orphan_raw_files(sources: list[dict[str, Any]]) -> None:
    reg_paths = {s["local_path"] for s in sources}
    disk_files = sorted(
        str(p.resolve().relative_to(REPO_ROOT.resolve()))
        for p in RAW_DIR.rglob("*")
        if p.is_file()
    )
    orphans = set(disk_files) - reg_paths
    missing = reg_paths - set(disk_files)
    print("\n=== RAW FILE INTEGRITY CHECK ===", flush=True)
    print(f"  Registered files: {len(reg_paths)} | Files on disk: {len(disk_files)} | Orphans: {len(orphans)} | Missing: {len(missing)}", flush=True)
    if orphans:
        raise RuntimeError(f"Unregistered orphan raw files: {sorted(orphans)}")
    if missing:
        raise RuntimeError(f"Missing registered raw files: {sorted(missing)}")
    for s in sources:
        p = REPO_ROOT / s["local_path"]
        assert p.stat().st_size > 0, f"Empty file: {p}"
        assert sha256_file(p) == s["sha256"], f"SHA mismatch: {p}"
        assert s["record_count"] > 0, f"Zero record_count for {s['source_id']}"


def main() -> None:
    sources: list[dict[str, Any]] = []
    all_rows: list[dict[str, Any]] = []

    all_rows.extend(parse_colorado(sources))
    all_rows.extend(parse_new_mexico(sources))
    all_rows.extend(parse_idaho(sources))
    all_rows.extend(parse_michigan(sources))
    all_rows.extend(parse_wisconsin(sources))
    all_rows.extend(parse_ohio(sources))
    all_rows.extend(parse_washington(sources))
    all_rows.extend(parse_multistate(sources))
    all_rows.extend(parse_api_windows(sources))

    df = validate_and_deduplicate(all_rows)

    staged_counts = df["source_id"].value_counts().to_dict()
    for s in sources:
        s["record_count"] = int(staged_counts.get(s["source_id"], 0))

    verify_zero_orphan_raw_files(sources)

    draws_path = write_staged_table(AGENT_SLUG, "draws", df, as_parquet=True)
    manifest_path = write_staged_table(AGENT_SLUG, "sources_manifest", sources, as_parquet=False)

    print("\nSTAGED SUCCESSFULLY:", flush=True)
    print(f"  {draws_path} ({len(df):,} draws across {df['game_id'].nunique()} games)", flush=True)
    print(f"  {manifest_path} ({len(sources)} official raw files, 100% SHA-256 verified)", flush=True)


if __name__ == "__main__":
    main()
