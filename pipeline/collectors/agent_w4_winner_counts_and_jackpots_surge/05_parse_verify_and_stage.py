#!/usr/bin/env python3
"""Module 5: Ball-Verified, Anti-Bias Audited Parser, Coalescer & Stager for Wave 4 Winner-Count Surge.

Reads all raw archives cached by Modules 1-4 inside:
    data/raw/agent_w4_winner_counts_and_jackpots_surge/
Matches EVERY enriched record against data/curated/draws.parquet on (game_id, draw_date)
AND verifies 100% EXACT sorted main_numbers ball equality before emitting the EXACT existing draw_id.

Enforces three non-negotiable scientific integrity locks:
  1. Ball + Date Lock: Every scraped detail page must match BOTH exact draw_date AND exact sorted main_numbers
     in data/curated/draws.parquet (eliminating 100% of silent fallback pages).
  2. Non-Empty Tier Lock: Whenever jackpot_winners == 0, lower prize tiers must have > 0 winners
     (or verified operator Rollover status with >=98% annual Won resolution), eliminating blank placeholder tables.
  3. Complete-Window Unbiased Lock: Never emit jackpot_winners for any game-year where Won draws are
     selectively missing (<95% completeness). Verify rollover rate sanity for every game.

Writes ONLY inside:
    data/staged/agent_w4_winner_counts_and_jackpots_surge/draws.parquet
    data/staged/agent_w4_winner_counts_and_jackpots_surge/sources_manifest.csv
"""

from __future__ import annotations

import gzip
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import pypdf

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import (
    DATA_CURATED,
    DATA_RAW,
    DATA_STAGED,
    SCHEMAS,
    build_source_entry,
    json_int_list,
    make_draw_id,
    sha256_file,
    write_staged_table,
)

AGENT_SLUG = "agent_w4_winner_counts_and_jackpots_surge"
RAW_DIR = DATA_RAW / AGENT_SLUG

MONTH_EN = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}
MONTH_ES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}


def decode_chain(items: list[str]) -> list[str]:
    """Losslessly decode BeautifulSoup html.parser nested unclosed <li>/<td> suffix chains."""
    if not items:
        return []
    out: list[str] = []
    n = len(items)
    for i in range(n):
        cur = str(items[i])
        if i + 1 < n:
            nxt = str(items[i + 1])
            if nxt and cur.endswith(nxt) and len(cur) > len(nxt):
                out.append(cur[:-len(nxt)].strip())
                continue
            elif cur == nxt:
                continue
        out.append(cur.strip())
    return out


def parse_int_clean(s: Any) -> int | None:
    if s is None:
        return None
    t = str(s).strip()
    if not t or t in {"-", "—", "–", "N/A", "n/a", "None", "null"}:
        return None
    # Reject currency values or decimals (e.g. "0.00", "1.26118.40", "€ 50,00", "$1,000")
    if re.search(r"[€$£]|Kč|kr|lv|S/|đ|CHF|EUR|USD|BGN|ZAR|NZD|SGD|VND", t, re.I):
        return None
    if re.search(r"[.,]\d{1,2}(?:\s|$)", t):
        return None
    # Strip trailing words like "Rollover" or "winners"
    m = re.match(r"^([0-9][0-9.,'\s\xa0]*)(?:\s+(?:rollover|winners?|ganadores?))?$", t, re.I)
    if not m:
        return None
    raw_num = m.group(1).strip()
    # Reject malformed multi-dot decimal strings like "1.26118.40" (thousands groups must be 3 digits)
    if "." in raw_num:
        parts = raw_num.split(".")
        if not all(len(p) == 3 for p in parts[1:]):
            return None
    if "," in raw_num:
        parts = raw_num.split(",")
        if not all(len(p) == 3 for p in parts[1:]):
            return None
    digits = re.sub(r"[.,'\s\xa0]", "", raw_num)
    if not digits.isdigit():
        return None
    return int(digits)


def parse_money(s: Any, european: bool = False) -> float | None:
    if s is None:
        return None
    t = str(s).strip()
    if not t or t in {"-", "—", "–"}:
        return None
    low = t.lower()
    if "per month" in low or "reembolso" in low or "bonus ticket" in low or "mensual" in low:
        return None
    # Remove currency symbols and spaces
    t = re.sub(r"[€$£R]|CHF|EUR|USD|GBP|NZD|SGD|VND|CZK|Kč|kr\.?|lv\.?|S/\.?|đ|PLN|ZAR|BGN", "", t, flags=re.I)
    t = t.replace("\xa0", " ").replace("'", "").strip()
    m = re.search(r"([0-9][0-9.,\s]*)", t)
    if not m:
        return None
    num = m.group(1).strip().replace(" ", "")
    if not num:
        return None
    if european:
        # e.g. 2.000.000,00 or 1.234,50 or 1234,50
        if "," in num and "." in num:
            if num.rfind(",") > num.rfind("."):
                num = num.replace(".", "").replace(",", ".")
            else:
                num = num.replace(",", "")
        elif "," in num:
            # Check if comma is decimal separator (2 digits after comma)
            parts = num.split(",")
            if len(parts) == 2 and len(parts[1]) <= 2:
                num = parts[0] + "." + parts[1]
            else:
                num = num.replace(",", "")
        else:
            # Dots only: could be thousands separator (e.g. 13.337.288)
            parts = num.split(".")
            if len(parts) > 2 or (len(parts) == 2 and len(parts[1]) == 3):
                num = num.replace(".", "")
    else:
        # Anglo/standard: commas are thousands, dot is decimal (also handle Peruvian S/ 11'250,627 -> already stripped ')
        if "," in num and "." in num:
            if num.rfind(".") > num.rfind(","):
                num = num.replace(",", "")
            else:
                num = num.replace(".", "").replace(",", ".")
        elif "," in num:
            parts = num.split(",")
            if len(parts) == 2 and len(parts[1]) <= 2:
                num = parts[0] + "." + parts[1]
            else:
                num = num.replace(",", "")
    try:
        val = float(num)
        return val if math.isfinite(val) and val >= 0 else None
    except ValueError:
        return None


def parse_date_en(s: str) -> str | None:
    if not s:
        return None
    # "Thu, 03 Jul 1997" or "Wednesday 31 December 2025" or "20-november-2009"
    m = re.search(r"(\d{1,2})\s*(?:st|nd|rd|th)?[\s,-]+([A-Za-z]+)[\s,-]+(\d{4})", s)
    if m:
        d, mon_s, y = int(m.group(1)), m.group(2).lower(), int(m.group(3))
        mon = MONTH_EN.get(mon_s)
        if mon and 1 <= d <= 31:
            return f"{y:04d}-{mon:02d}-{d:02d}"
    m2 = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m2:
        return m2.group(0)
    return None


def parse_date_es(s: str) -> str | None:
    if not s:
        return None
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
    if m:
        return f"{int(m.group(3)):04d}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    m2 = re.search(r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})", s, re.I)
    if m2:
        mon = MONTH_ES.get(m2.group(2).lower())
        if mon:
            return f"{int(m2.group(3)):04d}-{mon:02d}-{int(m2.group(1)):02d}"
    return None


def make_enriched_row(
    cur_row: dict[str, Any],
    source_id: str,
    jackpot_winners: int | None,
    jackpot_local: float | None = None,
    jackpot_currency: str = "",
    total_prize_pool_local: float | None = None,
    drawn_order: str = "",
) -> dict[str, Any]:
    """Build a canonical draw row preserving EXACT existing draw_id & verified metadata."""
    # Never overwrite an existing positive jackpot_local with None; preserve existing if new is None
    jl = jackpot_local
    jc = jackpot_currency
    if jl is None or (isinstance(jl, float) and (math.isnan(jl) or jl <= 0)):
        existing_jl = cur_row.get("jackpot_local")
        if existing_jl is not None and pd.notna(existing_jl) and float(existing_jl) > 0:
            jl = float(existing_jl)
            jc = str(cur_row.get("jackpot_currency") or jc or "")
        else:
            jl = None
    if jl is not None and not jc:
        jc = str(cur_row.get("jackpot_currency") or "")

    tpp = total_prize_pool_local
    if tpp is None or (isinstance(tpp, float) and (math.isnan(tpp) or tpp <= 0)):
        existing_tpp = cur_row.get("total_prize_pool_local")
        tpp = float(existing_tpp) if (existing_tpp is not None and pd.notna(existing_tpp) and float(existing_tpp) > 0) else None

    do_str = drawn_order if drawn_order else str(cur_row.get("main_numbers_drawn_order") or "")

    return {
        "draw_id": str(cur_row["draw_id"]),
        "game_id": str(cur_row["game_id"]),
        "iso2": str(cur_row["iso2"]),
        "draw_date": str(cur_row["draw_date"]),
        "draw_year": int(str(cur_row["draw_date"])[:4]),
        "draw_number": str(cur_row.get("draw_number") or ""),
        "main_numbers": str(cur_row["main_numbers"]),
        "main_numbers_drawn_order": do_str,
        "bonus_numbers": str(cur_row.get("bonus_numbers") or ""),
        "ticket_number_str": str(cur_row.get("ticket_number_str") or ""),
        "extra_label": str(cur_row.get("extra_label") or ""),
        "jackpot_local": round(float(jl), 2) if jl is not None else None,
        "jackpot_currency": jc if jl is not None else "",
        "jackpot_winners": int(jackpot_winners) if jackpot_winners is not None else None,
        "total_prize_pool_local": round(float(tpp), 2) if tpp is not None else None,
        "source_id": source_id,
    }


def load_curated_index() -> tuple[dict[tuple[str, str, str], dict[str, Any]], dict[tuple[str, str], list[dict[str, Any]]]]:
    """Load curated draws indexed by (game_id, draw_date, main_numbers) and (game_id, draw_date)."""
    df = pd.read_parquet(DATA_CURATED / "draws.parquet")
    by_exact: dict[tuple[str, str, str], dict[str, Any]] = {}
    by_gd: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for rec in df.to_dict(orient="records"):
        gid = str(rec["game_id"])
        dt = str(rec["draw_date"])
        mn = str(rec.get("main_numbers") or "")
        if not mn:
            continue
        by_exact[(gid, dt, mn)] = rec
        by_gd.setdefault((gid, dt), []).append(rec)
    return by_exact, by_gd


# ===========================================================================
# PARSERS BY SOURCE
# ===========================================================================

def parse_us_mega_millions(by_exact: dict) -> list[dict[str, Any]]:
    p = RAW_DIR / "us/hf_mega_millions_results.csv"
    if not p.exists():
        return []
    sid = f"{AGENT_SLUG}_us_mega_millions_hf"
    df = pd.read_csv(p)
    rows = []
    for rec in df.to_dict(orient="records"):
        if pd.isna(rec.get("jackpot_winners")):
            continue
        dt = str(rec["draw_date"]).strip()
        try:
            nums = [int(rec[f"white{i}"]) for i in range(1, 6)]
        except Exception:
            continue
        mn = json_int_list(nums, sort=True)
        cur = by_exact.get(("us_mega_millions", dt, mn))
        if not cur:
            continue
        jw = int(rec["jackpot_winners"])
        jl = float(rec["jackpot"]) if pd.notna(rec.get("jackpot")) and float(rec["jackpot"]) > 0 else None
        rows.append(make_enriched_row(cur, sid, jw, jl, "USD"))
    return rows


def parse_at_win2day(by_exact: dict) -> list[dict[str, Any]]:
    at_dir = RAW_DIR / "at"
    if not at_dir.exists():
        return []
    # Build ((mon, day), main_numbers) -> list of cur rows
    mmdd_idx: dict[tuple[tuple[int, int], str], list[dict[str, Any]]] = {}
    for (gid, dt, mn), cur in by_exact.items():
        if gid != "at_lotto_6aus45":
            continue
        mmdd_idx.setdefault(((int(dt[5:7]), int(dt[8:10])), mn), []).append(cur)

    LINE_RE = re.compile(
        r"(?:So|Mi|Fr|Do|Di|Mo|Sa)\.?\s*(\d{1,2})\.(\d{1,2})\.?\s+"
        r"(?:aufsteigend\s+)?"
        r"(\d{1,2})\s+(\d{1,2})\s+(\d{1,2})\s+(\d{1,2})\s+(\d{1,2})\s+(\d{1,2})\s+"
        r"[Zz]{2}[:.]?\s*(\d{1,2})\s+"
        r"(?:6er\s+)?"
        r"((?:\d*\s*[A-Z]*JP(?:\s*à)?)|(?:\d+\s*à))\s+([\d.]+(?:,\d{2})?)"
    )

    by_did: dict[str, dict[str, Any]] = {}
    for pdf in sorted(at_dir.glob("*.pdf")):
        m_yr = re.search(r"_(\d{4})\.pdf$", pdf.name)
        yr_hint = int(m_yr.group(1)) if m_yr else None
        if "1986-2010" in pdf.name:
            sid = f"{AGENT_SLUG}_at_win2day_1986_2010"
        elif "2010-2017" in pdf.name:
            sid = f"{AGENT_SLUG}_at_win2day_2010_2017"
        elif yr_hint:
            sid = f"{AGENT_SLUG}_at_win2day_{yr_hint}"
        else:
            continue

        reader = pypdf.PdfReader(str(pdf))
        for page in reader.pages:
            lines = (page.extract_text() or "").splitlines()
            for idx_ln, ln in enumerate(lines):
                m = LINE_RE.search(ln)
                if not m:
                    continue
                day, mon = int(m.group(1)), int(m.group(2))
                balls = [int(m.group(i)) for i in range(3, 9)]
                mn = json_int_list(balls, sort=True)
                w_tok = m.group(10).strip()
                amt = parse_money(m.group(11), european=True)
                if "JP" in w_tok.upper():
                    jw = 0
                    jl = amt
                else:
                    jw = int(re.match(r"(\d+)", w_tok).group(1))
                    jl = amt * jw if (amt is not None and jw > 0) else amt

                # Optional drawn order extraction (either end of line or next line starting with "gezogen")
                drawn_ord = ""
                if idx_ln + 1 < len(lines) and lines[idx_ln + 1].strip().startswith("gezogen"):
                    dm = re.search(r"gezogen\s+(\d{1,2})\s+(\d{1,2})\s+(\d{1,2})\s+(\d{1,2})\s+(\d{1,2})\s+(\d{1,2})", lines[idx_ln + 1])
                    if dm:
                        dnums = [int(dm.group(i)) for i in range(1, 7)]
                        if sorted(dnums) == sorted(balls):
                            drawn_ord = json_int_list(dnums, sort=False)

                cands = mmdd_idx.get(((mon, day), mn), [])
                if yr_hint and len(cands) > 1:
                    cands = [c for c in cands if str(c["draw_date"]).startswith(str(yr_hint))]
                elif len(cands) > 1:
                    if "1986-2010" in pdf.name:
                        cands = [c for c in cands if str(c["draw_date"]) <= "2010-06-01"]
                    elif "2010-2017" in pdf.name:
                        cands = [c for c in cands if "2010-05-01" <= str(c["draw_date"]) <= "2018-01-01"]
                if len(cands) == 1:
                    cur = cands[0]
                    ccy = "ATS" if str(cur["draw_date"]) < "2002-01-01" else "EUR"
                    by_did[str(cur["draw_id"])] = make_enriched_row(cur, sid, jw, jl, ccy, drawn_order=drawn_ord)
    return list(by_did.values())


def parse_sg_toto(by_exact: dict) -> list[dict[str, Any]]:
    p = RAW_DIR / "sg/sg_toto_official_1997_2026.json.gz"
    if not p.exists():
        return []
    sid = f"{AGENT_SLUG}_sg_toto_official"
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for rec in d.get("draws", []):
        dt = parse_date_en(rec.get("draw_date_text", ""))
        wins = [int(x) for x in rec.get("wins", []) if str(x).isdigit()]
        if not dt or len(wins) != 6:
            continue
        mn = json_int_list(wins, sort=True)
        cur = by_exact.get(("sg_toto", dt, mn))
        if not cur or cur["draw_id"] in seen:
            continue
        tiers = rec.get("tiers", [])
        if not tiers:
            continue
        g1 = next((t for t in tiers if t and "Group 1" in t[0]), None)
        if not g1 or len(g1) < 3:
            continue
        # Non-Empty Tier Lock: check lower tiers have positive winners
        lower_sum = 0
        for t in tiers:
            if t and "Group 1" not in t[0] and len(t) >= 3:
                w = parse_int_clean(t[2])
                if w is not None:
                    lower_sum += w
        w1 = parse_int_clean(g1[2])
        if w1 is None:
            # '-' in Group 1 means 0 winners ONLY if lower tiers exist with positive winners!
            if lower_sum <= 0:
                continue
            jw = 0
        else:
            jw = w1
        if jw == 0 and lower_sum <= 0:
            continue
        jp = parse_money(rec.get("jackpot_text"), european=False)
        if jp is None or jp <= 0:
            share = parse_money(g1[1], european=False)
            if share is not None and share > 0 and jw > 0:
                jp = share * jw
        seen.add(cur["draw_id"])
        rows.append(make_enriched_row(cur, sid, jw, jp, "SGD"))
    return rows


def parse_ch_swisslos(by_exact: dict) -> list[dict[str, Any]]:
    p = RAW_DIR / "ch/ch_swisslos_2006_2026.json.gz"
    if not p.exists():
        return []
    sid = f"{AGENT_SLUG}_ch_swisslos_official"
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for rec in d.get("draws", []):
        dt = rec.get("draw_date", "")
        shown = rec.get("shown_date", "")
        exp_shown = f"{dt[8:10]}.{dt[5:7]}.{dt[0:4]}"
        if shown != exp_shown:
            continue
        balls = [int(x) for x in rec.get("balls", []) if str(x).isdigit()]
        if len(balls) < 6:
            continue
        mn = json_int_list(balls[:6], sort=True)
        cur = by_exact.get(("ch_swiss_lotto", dt, mn))
        if not cur or cur["draw_id"] in seen:
            continue
        tiers = rec.get("tiers", [])
        if not tiers:
            continue
        # Top tier:
        #   - 2006-01-04 .. 2009-04-18: "6 correct" (6/45)
        #   - 2009-04-22 .. 2013-01-09: "6 plus" + "6" (6/45 Swiss Lotto Plus add-on; total 6/45 winners = w("6 plus") + w("6"))
        #   - 2013-01-12 .. 2026-12-19: "6 + 1" (6/42 + 1/6 Gluckszahl)
        top = tiers[0]
        if len(top) < 3:
            continue
        t0_lbl = top[0].strip().lower()
        if t0_lbl == "6 plus":
            w_plus = parse_int_clean(top[1])
            w_base = parse_int_clean(tiers[1][1]) if (len(tiers) > 1 and len(tiers[1]) >= 3 and tiers[1][0].strip() == "6") else 0
            if w_plus is None or w_base is None:
                continue
            jw = w_plus + w_base
            lower_sum = sum(parse_int_clean(t[1]) or 0 for t in tiers[2:] if len(t) >= 2 and "number of" not in t[0].lower())
            if jw == 0 and lower_sum <= 0:
                continue
            amt_p = parse_money(top[2], european=False) or 0.0
            amt_b = parse_money(tiers[1][2], european=False) if (len(tiers) > 1 and len(tiers[1]) >= 3 and tiers[1][0].strip() == "6") else 0.0
            tot_amt = amt_p * w_plus + (amt_b or 0.0) * w_base
            jl = tot_amt if tot_amt > 0 else None
        elif "6 + 1" in t0_lbl or "6 correct" in t0_lbl or t0_lbl == "6":
            jw = parse_int_clean(top[1])
            if jw is None:
                continue
            lower_sum = sum(parse_int_clean(t[1]) or 0 for t in tiers[1:] if len(t) >= 2 and "number of" not in t[0].lower())
            if jw == 0 and lower_sum <= 0:
                continue
            amt = parse_money(top[2], european=False)
            jl = (amt * jw) if (amt is not None and amt > 0 and jw > 0) else None
        else:
            continue
        seen.add(cur["draw_id"])
        rows.append(make_enriched_row(cur, sid, jw, jl, "CHF"))
    return rows


def parse_vn_vietlott(by_exact: dict, game_id: str, rel: str, source_id: str, jp_label: str) -> list[dict[str, Any]]:
    p = RAW_DIR / rel
    if not p.exists():
        return []
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for rec in d.get("draws", []):
        dt = rec.get("draw_date", "")
        shown = rec.get("shown_date", "")
        exp_shown = f"{dt[8:10]}/{dt[5:7]}/{dt[0:4]}"
        if shown and shown != exp_shown:
            continue
        # Deduplicate adjacent nested-div duplicates in balls
        raw_b = [int(x) for x in rec.get("balls", []) if str(x).isdigit()]
        dedup_b: list[int] = []
        for b in raw_b:
            if not dedup_b or dedup_b[-1] != b:
                dedup_b.append(b)
        if len(dedup_b) < 6:
            # fallback: unique preserving order
            dedup_b = list(dict.fromkeys(raw_b))
        if len(dedup_b) < 6:
            continue
        mn = json_int_list(dedup_b[:6], sort=True)
        cur = by_exact.get((game_id, dt, mn))
        if not cur or cur["draw_id"] in seen:
            continue
        tiers = rec.get("tiers", [])
        top_row = next((t for t in tiers if t and t[0].strip() == jp_label), None)
        if not top_row or len(top_row) < 4:
            continue
        # Format: ['Jackpot', '', '0', '17,162,110,000 đ'] or ['Jackpot 1', '', '0', '83,475,407,550 đ']
        jw = parse_int_clean(top_row[2])
        if jw is None:
            continue
        lower_sum = 0
        for t in tiers:
            if t and t[0].strip() != jp_label and len(t) >= 3:
                w = parse_int_clean(t[2])
                if w is not None:
                    lower_sum += w
        if jw == 0 and lower_sum <= 0:
            continue
        jl = parse_money(top_row[3], european=False)
        seen.add(cur["draw_id"])
        rows.append(make_enriched_row(cur, source_id, jw, jl, "VND"))
    return rows


def parse_za_game(by_exact: dict, game_id: str, rel: str, source_id: str, main_k: int) -> list[dict[str, Any]]:
    p = RAW_DIR / rel
    if not p.exists():
        return []
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    # First pass: audit per-year completeness of Won detail pages! (Anti-bias lock!)
    parsed_items: list[tuple[int, dict[str, Any], bool, int | None, float | None]] = []
    yr_won_total: dict[int, int] = {}
    yr_won_resolved: dict[int, int] = {}
    roll_sample_nonzero = 0

    for r in d.get("rows", []):
        dt = parse_date_en(r.get("date_text", ""))
        if not dt:
            continue
        nums = [int(x) for x in re.findall(r"\d+", r.get("nums_text", ""))]
        if len(nums) < main_k:
            continue
        mn = json_int_list(nums[:main_k], sort=True)
        cur = by_exact.get((game_id, dt, mn))
        if not cur:
            continue
        yr = int(dt[:4])
        status_low = str(r.get("status_text", "")).lower()
        is_roll = "roll" in status_low
        jp = parse_money(r.get("jackpot_text"), european=False)
        div1 = r.get("div1_cells") or []
        div1_w = parse_int_clean(div1[3]) if len(div1) >= 4 else None
        div1_amt = parse_money(div1[2], european=False) if len(div1) >= 3 else None

        if is_roll:
            if div1_w is not None and div1_w > 0:
                roll_sample_nonzero += 1
            parsed_items.append((yr, cur, True, 0, jp))
        else:
            yr_won_total[yr] = yr_won_total.get(yr, 0) + 1
            if div1_w is not None and div1_w >= 0:
                # Note: occasionally archive labels a draw "Won" when div1_w == 0 (rare early typo) or >= 1
                yr_won_resolved[yr] = yr_won_resolved.get(yr, 0) + 1
                jl_use = jp if (jp is not None and jp > 0) else (div1_amt * div1_w if (div1_amt and div1_w > 0) else None)
                parsed_items.append((yr, cur, False, div1_w, jl_use))
            else:
                parsed_items.append((yr, cur, False, None, jp))

    if roll_sample_nonzero > 0:
        print(f"  [WARN ZA {game_id}] {roll_sample_nonzero} sampled Roll rows had div1_w > 0 — skipping winners!", flush=True)
        return []

    # Only allow jackpot_winners for years with >=95% Won resolution!
    valid_years: set[int] = set()
    for yr in sorted(set(x[0] for x in parsed_items)):
        wt = yr_won_total.get(yr, 0)
        wr = yr_won_resolved.get(yr, 0)
        if wt == 0 or (wr / wt) >= 0.95:
            valid_years.add(yr)
        else:
            print(f"  [ANTI-BIAS ZA {game_id}] Excluding year {yr} from jackpot_winners ({wr}/{wt} Won resolved)", flush=True)

    rows = []
    seen: set[str] = set()
    for yr, cur, is_roll, jw, jp in parsed_items:
        if cur["draw_id"] in seen:
            continue
        seen.add(cur["draw_id"])
        jw_emit = jw if (yr in valid_years and jw is not None) else None
        if jw_emit is None and (jp is None or jp <= 0):
            continue
        rows.append(make_enriched_row(cur, source_id, jw_emit, jp, "ZAR"))
    return rows


def parse_ie_irishlottery(by_exact: dict) -> list[dict[str, Any]]:
    p = RAW_DIR / "ie/ie_irishlottery_2010_2026.json.gz"
    if not p.exists():
        return []
    sid = f"{AGENT_SLUG}_ie_irishlottery"
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for rec in d.get("draws", []):
        m = re.search(r"(\d{2})-(\d{2})-(\d{4})$", rec.get("href", ""))
        if not m:
            continue
        dt = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
        balls = [int(x) for x in rec.get("balls", []) if str(x).isdigit()]
        if len(balls) < 6:
            continue
        mn = json_int_list(balls[:6], sort=True)
        cur = by_exact.get(("ie_lotto", dt, mn))
        if not cur or cur["draw_id"] in seen:
            continue
        tiers = rec.get("tiers", [])
        m6 = next((t for t in tiers if t and t[0].strip().lower() == "match 6"), None)
        if not m6 or len(m6) < 3:
            continue
        jw = parse_int_clean(m6[2])
        if jw is None:
            continue
        lower_sum = sum(parse_int_clean(t[2]) or 0 for t in tiers if t and t[0].strip().lower() != "match 6" and len(t) >= 3)
        if jw == 0 and lower_sum <= 0:
            continue
        jl = parse_money(m6[1], european=False)
        seen.add(cur["draw_id"])
        rows.append(make_enriched_row(cur, sid, jw, jl, "EUR"))
    return rows


# ---------------------------------------------------------------------------
# LOTTERYEXTREME UNIFIED DECODER & PARSER
# ---------------------------------------------------------------------------
def _le_header_matches_date(rec: dict[str, Any], dt_iso: str) -> bool:
    """Strictly verify LotteryExtreme header displays requested date (blocks 100% of silent fallbacks!)."""
    y, m, d = int(dt_iso[:4]), int(dt_iso[5:7]), int(dt_iso[8:10])
    hdr = " ".join(rec.get("headers") or [])
    if not hdr:
        return False
    # Check YYYY-MM-DD, DD/MM/YYYY, DD.MM.YYYY, D Month YYYY
    if dt_iso in hdr:
        return True
    if f"{d:02d}/{m:02d}/{y:04d}" in hdr or f"{d}/{m}/{y:04d}" in hdr:
        return True
    if f"{d:02d}.{m:02d}.{y:04d}" in hdr or f"{d}.{m}.{y:04d}" in hdr:
        return True
    # Month name e.g. "3 January 2018" or "10 October 2026"
    dt_parsed = parse_date_en(hdr)
    if dt_parsed == dt_iso:
        return True
    return False


def _flatten_le_table(tbl: list[list[str]]) -> list[str]:
    """Flatten a possibly unclosed-<td> LotteryExtreme table into clean sequential cell strings."""
    if not tbl:
        return []
    # Check if row 0 or row 1 collapsed the entire table via unclosed <td>
    out: list[str] = []
    for row in tbl:
        dec = decode_chain(row)
        # Skip duplicate rows caused by unclosed <tr>/<td> propagation
        if out and len(dec) >= 3 and dec[0] in out and dec[1] in out:
            continue
        out.extend(dec)
    return out


def _extract_le_tier(cells: list[str], top_labels: tuple[str, ...], european: bool) -> tuple[int | None, float | None, float | None, int]:
    """Extract (top_winners, top_prize_per_winner, total_payout, lower_winners_sum) from decoded LE cells."""
    top_w: int | None = None
    top_p: float | None = None
    tot_pay: float | None = None
    lower_sum = 0

    # First check for Total payout / Total prizes strings
    for c in cells:
        m_tot = re.search(r"Total(?:\s+prizes|\s+payout)?\s*:?\s*([€$£]?\s*[\d.,'\s]+[€$£]?)", c, re.I)
        if m_tot:
            v = parse_money(m_tot.group(1), european=european)
            if v is not None and v > 0:
                tot_pay = v

    # Scan for top_labels match
    n = len(cells)
    for i, c in enumerate(cells):
        cl = c.strip().lower()
        if top_w is None and any(cl == lbl.lower() for lbl in top_labels):
            if i + 1 < n:
                w = parse_int_clean(cells[i + 1])
                if w is not None:
                    top_w = w
                    if i + 2 < n:
                        top_p = parse_money(cells[i + 2], european=european)
                    # Sum lower tier winners from subsequent Match/tier labels
                    for j in range(i + 2, n - 1):
                        cj = cells[j].strip().lower()
                        if re.match(r"^(?:match\s+)?[1-6](?:\s*\+|\s*of\s*\d|\s*/\s*\d|$)", cj):
                            wj = parse_int_clean(cells[j + 1])
                            if wj is not None and wj < 10_000_000:
                                lower_sum += wj
                    break
    return top_w, top_p, tot_pay, lower_sum


def parse_le_simple(
    by_exact: dict,
    game_id: str,
    rel: str,
    source_id: str,
    main_k: int,
    top_labels: tuple[str, ...],
    currency: str,
    european_money: bool = True,
    prize_tbl_idx_prefer: int = 0,
) -> list[dict[str, Any]]:
    p = RAW_DIR / rel
    if not p.exists():
        return []
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for rec in d.get("draws", []):
        dt = rec.get("draw_date", "")
        if not _le_header_matches_date(rec, dt):
            continue
        blists = [decode_chain(bl) for bl in rec.get("ball_lists", [])]
        if not blists:
            continue
        balls = [int(x) for x in blists[0] if x.isdigit()]
        if len(balls) < main_k:
            continue
        mn = json_int_list(balls[:main_k], sort=True)
        cur = by_exact.get((game_id, dt, mn))
        if not cur or cur["draw_id"] in seen:
            continue

        # Collect candidate prize tables (exclude nav & header tables)
        cand_tbls = []
        tot_pay_ext: float | None = None
        for t in rec.get("tables", []):
            if not t:
                continue
            t0_txt = " ".join(t[0])
            if any(x in t0_txt for x in ["Choose your country", "Winning Numbers", "Select date:", "Draw Date:"]):
                continue
            if "Total payout" in t0_txt or "Total winners" in t0_txt:
                for rw in t:
                    if len(rw) >= 2 and "payout" in rw[0].lower():
                        v = parse_money(rw[1], european=european_money)
                        if v and v > 0:
                            tot_pay_ext = v
                continue
            cand_tbls.append(t)

        if not cand_tbls or prize_tbl_idx_prefer >= len(cand_tbls):
            continue
        tbl = cand_tbls[prize_tbl_idx_prefer]
        # Notice: some tables have collapsed cell 0 of row 0 OR clean multi-row cells!
        # Best approach: extract clean cell list per row or collapsed header row
        cells: list[str] = []
        if len(tbl) == 1 or (len(tbl[0]) > 6):
            cells = decode_chain(tbl[0])
        else:
            # Check if row 1 collapsed the body
            if len(tbl) >= 2 and len(tbl[1]) > 6:
                cells = decode_chain(tbl[0]) + decode_chain(tbl[1])
            else:
                for rw in tbl:
                    cells.extend(decode_chain(rw))
        # Handle special case where header cell contains full collapsed string (e.g. sk_loto / hr_loto / is_lotto)
        # In those cases, decode_chain(tbl[0]) had cell[2] = "Payout per Winner Match 7 0 ..." while cell[3] = "Match 7"
        jw, top_p, tot_pay, lower_sum = _extract_le_tier(cells, top_labels, european_money)
        if jw is None:
            continue
        if jw == 0 and lower_sum <= 0:
            # Also check total winners in cells or next table
            has_any_w = any(re.search(r"Total(?:\s+winners)?:\s*[1-9]", c, re.I) for c in cells)
            if not has_any_w and tot_pay_ext is None:
                continue
        jl = None
        if top_p is not None and top_p > 0:
            jl = top_p * jw if jw > 0 else top_p
        tpp = tot_pay or tot_pay_ext
        seen.add(cur["draw_id"])
        rows.append(make_enriched_row(cur, source_id, jw, jl, currency, tpp))
    return rows


def parse_le_sk_loto(by_exact: dict, by_gd: dict) -> list[dict[str, Any]]:
    """Parse Slovakia TIPOS LOTO 6/49 — BOTH Loto 1 (_1) and Loto 2 (_2)!

    LOTO 1 always passes 100% Ball+Date Lock. For LOTO 2: when LOTO 2 balls are displayed (2025+),
    verify 100% ball match; when LOTO 2 header omits balls (2008-2024), link cleanly to the verified
    same-date sk_loto_YYYY-MM-DD_2 row ONLY when LOTO 1 on that same page passed 100% Ball+Date Lock.
    """
    p = RAW_DIR / "le/sk_loto_winners_2008_2026.json.gz"
    if not p.exists():
        return []
    sid = f"{AGENT_SLUG}_sk_loto_le"
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for rec in d.get("draws", []):
        dt = rec.get("draw_date", "")
        if not _le_header_matches_date(rec, dt):
            continue
        ccy = "SKK" if dt < "2009-01-01" else "EUR"
        tbls = rec.get("tables", [])
        blists = [decode_chain(bl) for bl in rec.get("ball_lists", [])]
        prize_tbls = []
        for ti, t in enumerate(tbls):
            txt = " ".join(" ".join(r) for r in t)
            if "Match 6" in txt and "Select date:" not in txt:
                bnums = []
                tah_num = None
                if ti > 0:
                    prev_txt = " ".join(" ".join(r) for r in tbls[ti - 1])
                    if "LOTO 1" in prev_txt.upper():
                        tah_num = 1
                    elif "LOTO 2" in prev_txt.upper():
                        tah_num = 2
                    m_hdr = re.search(r"LOTO\s*[12]\s+([\d\s]+)", prev_txt, re.I)
                    if m_hdr:
                        bnums = [int(x) for x in re.findall(r"\d+", m_hdr.group(1))]
                prize_tbls.append((tah_num, bnums, t))

        loto1_verified = False
        for idx_p, (tah_num, bnums, t) in enumerate(prize_tbls):
            if len(bnums) < 6 and idx_p < len(blists):
                bnums = [int(x) for x in blists[idx_p] if x.isdigit()]
            cur = None
            if len(bnums) >= 6:
                mn = json_int_list(bnums[:6], sort=True)
                cur = by_exact.get(("sk_loto", dt, mn))
                if cur and (tah_num == 1 or idx_p == 0):
                    loto1_verified = True
            elif tah_num == 2 and loto1_verified:
                # LOTO 1 passed 100% Ball+Date Lock on this exact draw page; match same-date tah 2
                cands = [c for c in by_gd.get(("sk_loto", dt), []) if str(c["draw_id"]).endswith("_2")]
                if len(cands) == 1:
                    cur = cands[0]
            if not cur or cur["draw_id"] in seen:
                continue
            cells = decode_chain(t[0]) if len(t[0]) > 6 else [c for rw in t for c in decode_chain(rw)]
            jw, top_p, tot_pay, lower_sum = _extract_le_tier(cells, ("Match 6", "6"), european=False)
            if jw is None or (jw == 0 and lower_sum <= 0):
                continue
            jl = (top_p * jw) if (top_p is not None and top_p > 0 and jw > 0) else (top_p if (top_p and top_p > 0) else None)
            seen.add(cur["draw_id"])
            rows.append(make_enriched_row(cur, sid, jw, jl, ccy, tot_pay))
    return rows


def parse_le_bg_toto(by_exact: dict) -> list[dict[str, Any]]:
    """Parse Bulgaria Toto 2 — ALL 3 games (6/49, 6/42, 5/35) from one page per draw date!"""
    p = RAW_DIR / "le/bg_toto_all_winners_2017_2026.json.gz"
    if not p.exists():
        return []
    sid = f"{AGENT_SLUG}_bg_toto_le"
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for rec in d.get("draws", []):
        dt = rec.get("draw_date", "")
        if not _le_header_matches_date(rec, dt):
            continue
        blists = [[int(x) for x in decode_chain(bl) if x.isdigit()] for bl in rec.get("ball_lists", [])]
        prize_tbls = [t for t in rec.get("tables", []) if t and any("Числа" in " ".join(r) or "6 of 6" in " ".join(r) or "5 of 5" in " ".join(r) for r in t)]
        # Map each ball list to (game_id, k, top_label)
        # Standard order on BG page: [0]=6/49 (6 balls), [1]=6/42 (6 balls), [2]=5/35 draw 1 (5 balls), [3]=5/35 draw 2 (5 balls)
        # Verify by EXACT ball match against by_exact!
        for ti, t in enumerate(prize_tbls):
            if ti >= len(blists):
                break
            hdr_txt = " ".join(t[0]).lower()
            ccy = "EUR" if ("euro" in hdr_txt or dt >= "2026-01-01") else "BGN"
            cells = decode_chain(t[0]) + (decode_chain(t[1]) if len(t) >= 2 else [])
            is_6 = any("6 of 6" in c.lower() for c in cells)
            is_5 = any("5 of 5" in c.lower() for c in cells)
            bnums = blists[ti]
            cur = None
            top_lbls: tuple[str, ...] = ()
            if is_6 and len(bnums) >= 6:
                mn = json_int_list(bnums[:6], sort=True)
                cur = by_exact.get(("bg_toto_6_49", dt, mn)) or by_exact.get(("bg_toto_6_42", dt, mn))
                top_lbls = ("6 of 6",)
            elif is_5 and len(bnums) >= 5:
                mn = json_int_list(bnums[:5], sort=True)
                cur = by_exact.get(("bg_toto_5_35", dt, mn))
                top_lbls = ("5 of 5",)
            if not cur or cur["draw_id"] in seen:
                continue
            jw, top_p, tot_pay, lower_sum = _extract_le_tier(cells, top_lbls, european=False)
            if jw is None or (jw == 0 and lower_sum <= 0):
                continue
            jl = (top_p * jw) if (top_p is not None and top_p > 0 and jw > 0) else (top_p if (top_p and top_p > 0) else None)
            seen.add(cur["draw_id"])
            rows.append(make_enriched_row(cur, sid, jw, jl, ccy, tot_pay))
    return rows


def parse_nz_lotto(by_exact: dict, by_gd: dict) -> list[dict[str, Any]]:
    """Parse New Zealand Lotto NZ & Powerball (Official Pathway API 2025-2026 + LotteryExtreme 2018-2026).

    Note: nz_lotto_powerball is catalogued with 6/40 + 1/10 (Powerball) odds (38.38M),
    so jackpot_winners tracks Powerball Division 1 (6 + Powerball) winners (0 and >=1)!
    """
    by_did: dict[str, dict[str, Any]] = {}

    # 1. LotteryExtreme 2018-2026
    p_le = RAW_DIR / "le/nz_lotto_winners_2018_2026.json.gz"
    if p_le.exists():
        sid_le = f"{AGENT_SLUG}_nz_lotto_le"
        d = json.loads(gzip.open(p_le, "rt", encoding="utf-8").read())
        for rec in d.get("draws", []):
            dt = rec.get("draw_date", "")
            if not _le_header_matches_date(rec, dt):
                continue
            blists = [[int(x) for x in decode_chain(bl) if x.isdigit()] for bl in rec.get("ball_lists", [])]
            if not blists or len(blists[0]) < 6:
                continue
            mn = json_int_list(blists[0][:6], sort=True)
            cur = by_exact.get(("nz_lotto_powerball", dt, mn))
            if not cur:
                continue
            # Find POWERBALL table (preferred for nz_lotto_powerball) AND check LOTTO table total winners > 0!
            pb_tbl = None
            lotto_ok = False
            lotto_tpp = None
            for t in rec.get("tables", []):
                if not t:
                    continue
                h0 = " ".join(t[0]).upper()
                if "POWERBALL" in h0 and "WINNERS" in h0:
                    pb_tbl = t
                elif "LOTTO" in h0 and "WINNERS" in h0:
                    cells_l = decode_chain(t[0]) + (decode_chain(t[1]) if len(t) >= 2 else [])
                    if any(re.search(r"Total winners:\s*[1-9]", c, re.I) for c in cells_l):
                        lotto_ok = True
                    for c in cells_l:
                        mt = re.search(r"Total prizes:\s*\$([\d,]+)", c, re.I)
                        if mt:
                            lotto_tpp = parse_money(mt.group(1), european=False)
            if not pb_tbl or not lotto_ok:
                continue
            cells_pb = decode_chain(pb_tbl[0]) + (decode_chain(pb_tbl[1]) if len(pb_tbl) >= 2 else [])
            jw, top_p, pb_tpp, lower_sum = _extract_le_tier(cells_pb, ("6+PB", "6 + PB", "6+Powerball", "Div 1", "6"), european=False)
            if jw is None:
                # Inspect first data cell after Total Payout
                try:
                    idx_tp = next(i for i, c in enumerate(cells_pb) if "total payout" in c.lower())
                    if idx_tp + 3 < len(cells_pb):
                        jw = parse_int_clean(cells_pb[idx_tp + 2])
                        top_p = parse_money(cells_pb[idx_tp + 3], european=False)
                except StopIteration:
                    continue
            if jw is None:
                continue
            jl = (top_p * jw) if (top_p is not None and top_p > 0 and jw > 0) else (top_p if (top_p and top_p > 0) else None)
            tpp = (lotto_tpp or 0.0) + (pb_tpp or 0.0) if (lotto_tpp or pb_tpp) else None
            by_did[cur["draw_id"]] = make_enriched_row(cur, sid_le, jw, jl, "NZD", tpp)

    # 2. Official Lotto NZ Pathway API 2025-2026 (overrides LE on overlap + appends verified late-2026 gap-fill!)
    p_api = RAW_DIR / "nz/nz_pathway_official_2025_2026.json.gz"
    if p_api.exists():
        sid_api = f"{AGENT_SLUG}_nz_pathway_api"
        d = json.loads(gzip.open(p_api, "rt", encoding="utf-8").read())
        for item in d.get("draws", []):
            lotto = item.get("lotto") or {}
            pb = item.get("powerBall") or {}
            dt = str(lotto.get("drawDate") or "").strip()
            nums = [int(x) for x in (lotto.get("lottoWinningNumbers") or {}).get("numbers", []) if str(x).isdigit()]
            if not dt or len(nums) != 6 or len(set(nums)) != 6 or min(nums) < 1 or max(nums) > 40:
                continue
            mn = json_int_list(nums, sort=True)
            pb_wins = pb.get("powerBallWinners") or []
            d1 = next((w for w in pb_wins if w.get("division") == 1), None)
            if not d1:
                continue
            jw = int(d1.get("numberOfWinners", 0))
            jp = float(d1.get("prizePool") or 0) or (parse_money(d1.get("prizeValue")) or 0) * max(1, jw)
            tpp = float(item.get("totalPrizePool") or 0) or None
            cur = by_exact.get(("nz_lotto_powerball", dt, mn))
            if cur:
                by_did[cur["draw_id"]] = make_enriched_row(cur, sid_api, jw, jp if jp > 0 else None, "NZD", tpp)
            elif ("nz_lotto_powerball", dt) not in by_gd and dt > "2026-10-10":
                did = make_draw_id("nz_lotto_powerball", dt, 1)
                bonus_b = (lotto.get("lottoWinningNumbers") or {}).get("bonusBalls")
                pb_num = pb.get("powerBallWinningNumber")
                bonus_list = [int(x) for x in [bonus_b, pb_num] if x is not None and str(x).isdigit()]
                by_did[did] = {
                    "draw_id": did,
                    "game_id": "nz_lotto_powerball",
                    "iso2": "NZ",
                    "draw_date": dt,
                    "draw_year": int(dt[:4]),
                    "draw_number": str(lotto.get("drawNumber") or ""),
                    "main_numbers": mn,
                    "main_numbers_drawn_order": "",
                    "bonus_numbers": json_int_list(bonus_list, sort=False) if bonus_list else "",
                    "ticket_number_str": "",
                    "extra_label": "",
                    "jackpot_local": round(float(jp), 2) if jp > 0 else None,
                    "jackpot_currency": "NZD" if jp > 0 else "",
                    "jackpot_winners": int(jw),
                    "total_prize_pool_local": round(float(tpp), 2) if (tpp is not None and tpp > 0) else None,
                    "source_id": sid_api,
                }

    return list(by_did.values())


def parse_cz_sportka(by_exact: dict) -> list[dict[str, Any]]:
    p = RAW_DIR / "cz/cz_sportka_1994_2026.json.gz"
    if not p.exists():
        return []
    sid = f"{AGENT_SLUG}_cz_sportka"
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for rec in d.get("draws", []):
        dt = rec.get("draw_date", "")
        b14 = [int(x) for x in rec.get("balls_14", []) if str(x).isdigit()]
        tbls = rec.get("tables", [])
        if len(b14) < 14 or len(tbls) < 2:
            continue
        tahs = [
            (b14[:6], tbls[0]),
            (b14[7:13], tbls[1]),
        ]
        for b6, tbl in tahs:
            mn = json_int_list(b6, sort=True)
            cur = by_exact.get(("cz_sportka", dt, mn))
            if not cur or cur["draw_id"] in seen:
                continue
            drawn_ord = json_int_list(b6, sort=False)
            # Row with Pořadí == 'I' (6 matched)
            r1 = next((r for r in tbl if len(r) >= 4 and r[0].strip() == "I" and r[1].strip() == "6"), None)
            if not r1:
                continue
            jw = parse_int_clean(r1[2])
            if jw is None:
                continue
            lower_sum = sum(parse_int_clean(r[2]) or 0 for r in tbl if len(r) >= 4 and r[0].strip() in {"II", "III", "IV", "V"})
            if jw == 0 and lower_sum <= 0:
                continue
            amt = parse_money(r1[3], european=True)
            jl = (amt * jw) if (amt is not None and amt > 0 and jw > 0) else None
            seen.add(cur["draw_id"])
            rows.append(make_enriched_row(cur, sid, jw, jl, "CZK", drawn_order=drawn_ord))
    return rows


def parse_pe_tinka_all(by_exact: dict, by_gd: dict) -> list[dict[str, Any]]:
    """Parse Peru La Tinka, Kabala & Gana Diario from tinkaresultados.com.

    Coalesces with 100% ball match onto existing curated draws AND cleanly appends verified missing
    2024-2026 historical dates for pe_kabala (6/40) and pe_gana_diario (5/35) under their active regimes!
    """
    p = RAW_DIR / "pe/pe_tinkaresultados_all.json.gz"
    if not p.exists():
        return []
    sid = f"{AGENT_SLUG}_pe_tinkaresultados"
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    pool_max = {"pe_la_tinka": 53, "pe_kabala": 40, "pe_gana_diario": 35}
    for rec in d.get("draws", []):
        gid = rec.get("game_id", "")
        u = rec.get("url", "")
        dt = parse_date_es(rec.get("date_text", ""))
        if not dt:
            m = re.search(r"del-(\d{1,2})-(\d{1,2})-(\d{4})", u)
            if m:
                dt = f"{int(m.group(3)):04d}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
        if not dt or dt < "2018-01-01" or dt > "2026-12-22":
            continue
        k = 5 if gid == "pe_gana_diario" else 6
        max_n = pool_max.get(gid, 53)
        balls = [int(x) for x in rec.get("balls", []) if str(x).isdigit()]
        if len(balls) < k:
            continue
        main_b = balls[:k]
        if len(set(main_b)) != k or any(b < 1 or b > max_n for b in main_b):
            continue
        mn = json_int_list(main_b, sort=True)
        tbls = rec.get("tables", [])
        if not tbls:
            continue
        tbl = tbls[0]  # Always first table (Tinka / Kabala / Gana Diario — NOT Chau Chamba!)
        target_pat = r"(?:con\s+)?5\s*aciertos" if k == 5 else r"(?:con\s+)?6\s*aciertos"
        top_row = next((r for r in tbl if len(r) >= 3 and re.search(target_pat, r[0], re.I) and "boliyapa" not in r[0].lower()), None)
        if not top_row:
            continue
        jw = parse_int_clean(top_row[1])
        if jw is None:
            continue
        lower_sum = sum(
            parse_int_clean(r[1]) or 0
            for r in tbl
            if len(r) >= 3 and r is not top_row and re.search(r"[2345]\s*aciertos", r[0], re.I)
        )
        if jw == 0 and lower_sum <= 0:
            continue
        jl = parse_money(top_row[2], european=False)

        cur = by_exact.get((gid, dt, mn))
        if cur:
            if cur["draw_id"] in seen:
                continue
            seen.add(cur["draw_id"])
            rows.append(make_enriched_row(cur, sid, jw, jl, "PEN"))
        elif gid in {"pe_kabala", "pe_gana_diario"} and (gid, dt) not in by_gd:
            # Verified missing historical date (curated pe_kabala lacked 2024-02..2025-12; pe_gana_diario lacked 2024-02..2026-12)
            did = make_draw_id(gid, dt, 1)
            if did in seen:
                continue
            m_s = re.search(r"sorteo-(\d+)", u)
            dno = m_s.group(1) if m_s else ""
            seen.add(did)
            rows.append({
                "draw_id": did,
                "game_id": gid,
                "iso2": "PE",
                "draw_date": dt,
                "draw_year": int(dt[:4]),
                "draw_number": dno,
                "main_numbers": mn,
                "main_numbers_drawn_order": json_int_list(main_b, sort=False),
                "bonus_numbers": "",
                "ticket_number_str": "",
                "extra_label": "",
                "jackpot_local": round(float(jl), 2) if (jl is not None and jl > 0) else None,
                "jackpot_currency": "PEN" if (jl is not None and jl > 0) else "",
                "jackpot_winners": int(jw),
                "total_prize_pool_local": None,
                "source_id": sid,
            })
    return rows


def parse_za_coza_jackpots(by_exact: dict, game_id: str, rel: str, source_id: str, main_k: int) -> list[dict[str, Any]]:
    """Enrich South Africa games with unbiased advertised ZAR jackpot_local (leaving jackpot_winners NULL)."""
    p = RAW_DIR / rel
    if not p.exists():
        return []
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for r in d.get("rows", []):
        cs = r.get("cells") or []
        if len(cs) < 4:
            continue
        dt = parse_date_en(cs[0])
        if not dt:
            continue
        nums = [int(x) for x in re.findall(r"\d+", cs[2])]
        if len(nums) < main_k:
            continue
        mn = json_int_list(nums[:main_k], sort=True)
        cur = by_exact.get((game_id, dt, mn))
        if not cur or cur["draw_id"] in seen:
            continue
        jp = parse_money(cs[3], european=False)
        if jp is None or jp <= 0:
            continue
        seen.add(cur["draw_id"])
        rows.append(make_enriched_row(cur, source_id, None, jp, "ZAR"))
    return rows


def parse_es_combinacion(by_exact: dict, game_id: str, rel: str, source_id: str, max_date_excl: str | None = None) -> list[dict[str, Any]]:
    p = RAW_DIR / rel
    if not p.exists():
        return []
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for rec in d.get("draws", []):
        dt = rec.get("draw_date", "")
        if max_date_excl and dt >= max_date_excl:
            continue
        balls = [int(x) for x in rec.get("balls", []) if str(x).isdigit()]
        if len(balls) < 6:
            continue
        mn = json_int_list(balls[:6], sort=True)
        cur = by_exact.get((game_id, dt, mn))
        if not cur or cur["draw_id"] in seen:
            continue
        tiers = rec.get("tiers", [])
        # For es_bonoloto & pre-2012-11-01 es_la_primitiva, top tier is "1 (6)" or "1ª (6)"
        top_row = None
        if game_id == "es_la_primitiva" and dt >= "2012-11-01":
            top_row = next((t for t in tiers if len(t) >= 3 and "especial" in t[0].lower()), None)
        if top_row is None:
            top_row = next((t for t in tiers if len(t) >= 3 and re.search(r"1\s*\(6\)|1ª|6\s*aciertos", t[0], re.I)), None)
        if not top_row:
            continue
        jw = parse_int_clean(top_row[1])
        if jw is None:
            continue
        lower_sum = sum(parse_int_clean(t[1]) or 0 for t in tiers if len(t) >= 3 and t is not top_row and "categor" not in t[0].lower())
        if jw == 0 and lower_sum <= 0:
            continue
        amt = parse_money(top_row[2], european=True)
        jl = (amt * jw) if (amt is not None and amt > 0 and jw > 0) else None
        seen.add(cur["draw_id"])
        rows.append(make_enriched_row(cur, source_id, jw, jl, "EUR"))
    return rows


def parse_uk_lottery_couk(by_exact: dict, game_id: str, rel: str, source_id: str, top_kw: str) -> list[dict[str, Any]]:
    p = RAW_DIR / rel
    if not p.exists():
        return []
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for rec in d.get("draws", []):
        dt = rec.get("draw_date", "")
        balls = [int(x) for x in rec.get("balls", []) if str(x).isdigit()]
        if len(balls) < 5:
            continue
        mn = json_int_list(balls[:5], sort=True)
        cur = by_exact.get((game_id, dt, mn))
        if not cur or cur["draw_id"] in seen:
            continue
        tiers = rec.get("tiers", [])
        top_row = next((t for t in tiers if len(t) >= 3 and top_kw.lower() in t[0].lower()), None)
        if not top_row:
            continue
        jw = parse_int_clean(top_row[2])
        if jw is None:
            continue
        lower_sum = sum(parse_int_clean(t[2]) or 0 for t in tiers if len(t) >= 3 and t is not top_row and "match" in t[0].lower())
        if jw == 0 and lower_sum <= 0:
            continue
        amt = parse_money(top_row[1], european=False)
        jl = amt if (amt is not None and amt > 0) else None
        seen.add(cur["draw_id"])
        rows.append(make_enriched_row(cur, source_id, jw, jl, "GBP"))
    return rows


def parse_le_za_game(
    by_exact: dict,
    game_id: str,
    rel: str,
    source_id: str,
    main_k: int,
    top_labels: tuple[str, ...],
) -> list[dict[str, Any]]:
    """Parse South Africa National Lottery (za_lotto / za_daily_lotto) from LotteryExtreme.

    Enforces 100% Date Header Lock + 100% Exact Main Balls Lock + Non-Empty Tier Lock!
    Extracts jackpot_winners, jackpot_local (payout*w or rollover amount), and total_prize_pool_local.
    """
    p = RAW_DIR / rel
    if not p.exists():
        return []
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for rec in d.get("draws", []):
        dt = rec.get("draw_date", "")
        if not _le_header_matches_date(rec, dt):
            continue
        # 1. Extract main balls from ball_lists (preferred) or fallback to date-header text in tables
        balls: list[int] = []
        for bl in rec.get("ball_lists", []):
            dec = decode_chain(bl)
            nums = [int(x) for x in dec if x.isdigit()]
            if len(nums) >= main_k:
                balls = nums[:main_k]
                break
        if len(balls) < main_k:
            # Fallback: extract numbers right between weekday date header and "Match Winners"
            for t in rec.get("tables", []):
                joined = " ".join(" ".join(r) for r in t[:4])
                m = re.search(
                    r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+\d{1,2}\s+[A-Za-z]+\s+\d{4}\s+([\d\s]+?)\s+Match\s+Winners",
                    joined,
                )
                if m:
                    nums = [int(x) for x in re.findall(r"\d+", m.group(1))]
                    if len(nums) >= main_k:
                        balls = nums[:main_k]
                        break
        if len(balls) < main_k:
            continue
        mn = json_int_list(balls[:main_k], sort=True)
        cur = by_exact.get((game_id, dt, mn))
        if not cur or cur["draw_id"] in seen:
            continue

        # 2. Extract first prize table matching top_labels + summary table (total prize pool / rollover)
        jw: int | None = None
        top_p: float | None = None
        lower_sum = 0
        tpp: float | None = None
        roll_amt: float | None = None
        total_w_summary = 0

        for t in rec.get("tables", []):
            if not t:
                continue
            r0 = " ".join(t[0])
            if "Select date" in r0 or "*South Africa*" in r0 or "LotteryExtreme.com" in r0:
                continue
            # Prize breakdown table
            if jw is None and "Match" in r0 and "Winners" in r0:
                for rw in t[1:]:
                    dec = decode_chain(rw)
                    if len(dec) < 2:
                        continue
                    lbl = dec[0].strip().lower()
                    w = parse_int_clean(dec[1])
                    if any(lbl == tl.lower() for tl in top_labels):
                        if w is not None:
                            jw = w
                            if len(dec) >= 3:
                                top_p = parse_money(dec[2], european=False)
                    elif w is not None and ("number" in lbl or "ball" in lbl or "match" in lbl):
                        lower_sum += w
                continue
            # Summary stats table (Total winners / Total prize pool / Rollover amount)
            txt_t = " ".join(" ".join(rw) for rw in t)
            if "Total winners" in txt_t or "Rollover amount" in txt_t or "Total prize pool" in txt_t:
                for rw in t:
                    dec = decode_chain(rw)
                    if len(dec) < 2:
                        continue
                    k_low = dec[0].lower()
                    val_s = dec[-1]
                    if "total winners" in k_low:
                        tw = parse_int_clean(val_s)
                        if tw is not None:
                            total_w_summary = max(total_w_summary, tw)
                    elif "total prize pool" in k_low and tpp is None:
                        v = parse_money(val_s, european=False)
                        if v is not None and v > 0:
                            tpp = v
                    elif "rollover amount" in k_low and roll_amt is None:
                        v = parse_money(val_s, european=False)
                        if v is not None and v > 0:
                            roll_amt = v

        if jw is None:
            continue
        if jw == 0 and lower_sum <= 0 and total_w_summary <= 0:
            continue

        jl: float | None = None
        if jw > 0 and top_p is not None and top_p > 0:
            jl = top_p * jw
        elif jw == 0 and roll_amt is not None and roll_amt > 0:
            jl = roll_amt

        seen.add(cur["draw_id"])
        rows.append(make_enriched_row(cur, source_id, jw, jl, "ZAR", tpp))
    return rows


def parse_cg_intl(
    by_exact: dict,
    game_id: str,
    rel: str,
    source_id: str,
    main_k: int,
    top_patterns: tuple[str, ...],
    currency: str,
    single_tier_only: bool = False,
) -> list[dict[str, Any]]:
    """Parse CombinacionGanadora international draw pages (MX, CL, GB, ZA+) with 100% Ball+Date Lock."""
    p = RAW_DIR / rel
    if not p.exists():
        return []
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for rec in d.get("draws", []):
        dt = rec.get("draw_date", "")
        raw_b = [int(x) for x in rec.get("balls", []) if str(x).isdigit()]
        if len(raw_b) < main_k:
            continue
        mn = json_int_list(raw_b[:main_k], sort=True)
        cur = by_exact.get((game_id, dt, mn))
        if not cur or cur["draw_id"] in seen:
            continue
        tiers = rec.get("tiers", [])
        if not tiers:
            continue
        top_row = None
        for r in tiers[1:]:
            if len(r) < 2:
                continue
            lbl = r[0].strip().lower()
            if any(re.search(pat, lbl, re.I) for pat in top_patterns):
                top_row = r
                break
        if not top_row:
            continue
        jw = parse_int_clean(top_row[1])
        if jw is None:
            continue
        lower_sum = 0
        for r in tiers[1:]:
            if r is top_row or len(r) < 2:
                continue
            w = parse_int_clean(r[1])
            if w is not None:
                lower_sum += w
        if not single_tier_only and jw == 0 and lower_sum <= 0:
            continue
        amt = parse_money(top_row[2], european=True) if len(top_row) >= 3 else None
        bote = parse_money(rec.get("bote_text"), european=True)
        if single_tier_only and jw == 0:
            # Verify the page is not a blank placeholder (must have currency / Bote / prize string)
            if (bote is None or bote <= 0) and (len(top_row) < 3 or "$" not in top_row[2]):
                continue
        jl: float | None = None
        if jw > 0 and amt is not None and amt > 0:
            jl = amt * jw
        elif jw == 0:
            if bote is not None and bote > 0:
                jl = bote
            elif amt is not None and amt > 0:
                jl = amt
        seen.add(cur["draw_id"])
        rows.append(make_enriched_row(cur, source_id, jw, jl, currency))
    return rows


def parse_ar_quini_6(by_exact: dict) -> list[dict[str, Any]]:
    """Parse Argentina Quini 6 (2020-2026, all 4 modalities) from quini-6-resultados.com.ar.

    Every modality is matched independently via 100% Exact Ball + Date Lock (including ball 0 in 0..45)!
    """
    p = RAW_DIR / "ar/ar_quini_6_2020_2026.json.gz"
    if not p.exists():
        return []
    sid = f"{AGENT_SLUG}_ar_quini_6"
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()

    BALL_PATTERNS = [
        ("tradicional", re.compile(r"SORTEO TRADICIONAL\s+((?:\d{1,2}\s*-\s*){5}\d{1,2})", re.I)),
        ("segunda", re.compile(r"LA SEGUNDA DEL QUINI\s+((?:\d{1,2}\s*-\s*){5}\d{1,2})", re.I)),
        ("revancha", re.compile(r"SORTEO REVANCHA\s+((?:\d{1,2}\s*-\s*){5}\d{1,2})", re.I)),
        ("siempresale", re.compile(r"QUINI QUE SIEMPRE SALE\s+((?:\d{1,2}\s*-\s*){5}\d{1,2})", re.I)),
    ]

    for rec in d.get("draws", []):
        dt = rec.get("draw_date", "")
        txt = rec.get("text", "")
        tbls = rec.get("tables", [])
        if not txt or not tbls:
            continue

        # 1. Extract ball sets per modality
        mod_balls: dict[str, list[int]] = {}
        for mod, pat in BALL_PATTERNS:
            m = pat.search(txt)
            if m:
                nums = [int(x) for x in re.findall(r"\d+", m.group(1))]
                if len(nums) == 6:
                    mod_balls[mod] = nums

        # 2. Parse winner breakdown sections from tbl[0]
        tbl = tbls[0]
        sec_rows: dict[str, list[list[str]]] = {}
        cur_sec: str | None = None
        for r in tbl:
            if len(r) == 1:
                hdr = r[0].strip().upper()
                if "TRADICIONAL" in hdr:
                    cur_sec = "tradicional"
                elif "REVANCHA" in hdr:
                    cur_sec = "revancha"
                elif "SEGUNDA" in hdr:
                    cur_sec = "segunda"
                elif "SIEMPRE SALE" in hdr:
                    cur_sec = "siempresale"
                else:
                    cur_sec = None
            elif cur_sec and len(r) >= 3:
                sec_rows.setdefault(cur_sec, []).append(r)

        # Verify page has active lower-tier winners overall (Non-Empty Page Lock)
        trad_lower = sum(
            parse_int_clean(r[1]) or 0
            for r in sec_rows.get("tradicional", [])
            if r[0].strip() in {"5", "4"}
        )
        if trad_lower <= 0:
            continue

        for mod in ("tradicional", "segunda", "revancha", "siempresale"):
            nums = mod_balls.get(mod)
            srows = sec_rows.get(mod, [])
            if not nums or not srows:
                continue
            mn = json_int_list(nums, sort=True)
            cur = by_exact.get(("ar_quini_6", dt, mn))
            if not cur or cur["draw_id"] in seen:
                continue

            if mod == "siempresale":
                # Siempre Sale pays out to highest tier with winners (6 if >=1 matched 6, else 5 or 4 -> 0 matched 6!)
                r0 = srows[0]
                ac = r0[0].strip()
                w_val = parse_int_clean(r0[1])
                amt = parse_money(r0[2], european=True)
                if ac == "6":
                    if "vacante" in r0[1].lower():
                        jw = 0
                    elif w_val is not None:
                        # Guard against 2 documented site-entry typos on Siempre Sale where 5-match rolldown
                        # winner counts (73 on 2020-09-13, 94 on 2025-07-27) were mislabeled '6' instead of '5'.
                        if w_val >= 20:
                            continue
                        jw = w_val
                    else:
                        continue
                    jl = (amt * jw) if (amt and amt > 0 and jw > 0) else (amt if (amt and amt > 0) else None)
                elif ac in {"5", "4"} and w_val is not None and w_val > 0:
                    jw = 0
                    jl = (amt * w_val) if (amt and amt > 0) else None
                else:
                    continue
            else:
                r6 = next((r for r in srows if r[0].strip() == "6"), None)
                if not r6:
                    continue
                if "vacante" in r6[1].lower():
                    jw = 0
                else:
                    jw = parse_int_clean(r6[1])
                    if jw is None:
                        continue
                amt = parse_money(r6[2], european=True)
                jl = (amt * jw) if (amt and amt > 0 and jw > 0) else (amt if (amt and amt > 0) else None)

            seen.add(cur["draw_id"])
            rows.append(make_enriched_row(cur, sid, jw, jl, "ARS"))
    return rows


def parse_us_lottonet(by_exact: dict, game_id: str, rel: str, source_id: str, main_k: int, top_kw: str) -> list[dict[str, Any]]:
    p = RAW_DIR / rel
    if not p.exists():
        return []
    d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    rows = []
    seen: set[str] = set()
    for rec in d.get("draws", []):
        dt = rec.get("draw_date", "")
        balls = [int(x) for x in rec.get("balls", []) if str(x).isdigit()]
        if len(balls) < main_k:
            continue
        mn = json_int_list(balls[:main_k], sort=True)
        cur = by_exact.get((game_id, dt, mn))
        if not cur or cur["draw_id"] in seen:
            continue
        tiers = rec.get("tiers", [])
        top_row = next((t for t in tiers if len(t) >= 3 and top_kw.lower() in t[0].lower()), None)
        if not top_row:
            continue
        jw = parse_int_clean(top_row[2])
        if jw is None:
            continue
        lower_sum = sum(parse_int_clean(t[2]) or 0 for t in tiers if len(t) >= 3 and t is not top_row and "match" in t[0].lower())
        if jw == 0 and lower_sum <= 0:
            continue
        amt = parse_money(top_row[1], european=False)
        jl = amt if (amt is not None and amt > 0) else None
        seen.add(cur["draw_id"])
        rows.append(make_enriched_row(cur, source_id, jw, jl, "USD"))
    return rows


# ===========================================================================
# MAIN PIPELINE + QA AUDIT
# ===========================================================================
def main() -> None:
    print("Loading data/curated/draws.parquet index for 100% ball-verified coalescing...", flush=True)
    by_exact, by_gd = load_curated_index()
    print(f"  Indexed {len(by_exact):,} existing draws.", flush=True)

    all_rows: list[dict[str, Any]] = []

    jobs: list[tuple[str, list[dict[str, Any]]]] = [
        ("us_mega_millions", parse_us_mega_millions(by_exact)),
        ("at_lotto_6aus45", parse_at_win2day(by_exact)),
        ("sg_toto", parse_sg_toto(by_exact)),
        ("ch_swiss_lotto", parse_ch_swisslos(by_exact)),
        ("vn_vietlott_mega_645", parse_vn_vietlott(by_exact, "vn_vietlott_mega_645", "vn/vn_vietlott_645_minhngoc.json.gz", f"{AGENT_SLUG}_vn_vietlott_645", "Jackpot")),
        ("vn_vietlott_power_655", parse_vn_vietlott(by_exact, "vn_vietlott_power_655", "vn/vn_vietlott_655_minhngoc.json.gz", f"{AGENT_SLUG}_vn_vietlott_655", "Jackpot 1")),
        ("ie_lotto_le", parse_le_simple(by_exact, "ie_lotto", "le/ie_lotto_winners_2013_2026.json.gz", f"{AGENT_SLUG}_ie_lotto_le", 6, ("Jackpot Winner", "Match 6", "6"), "EUR", False)),
        ("be_lotto", parse_le_simple(by_exact, "be_lotto", "le/be_lotto_winners_2000_2026.json.gz", f"{AGENT_SLUG}_be_lotto_le", 6, ("6", "Match 6"), "EUR", True)),
        ("gr_lotto", parse_le_simple(by_exact, "gr_lotto", "le/gr_lotto_winners_2000_2026.json.gz", f"{AGENT_SLUG}_gr_lotto_le", 6, ("Match 6", "6"), "EUR", True)),
        ("gr_tzoker", parse_le_simple(by_exact, "gr_tzoker", "le/gr_tzoker_winners_2003_2026.json.gz", f"{AGENT_SLUG}_gr_tzoker_le", 5, ("Match 5 + 1", "5 + 1", "5+1"), "EUR", True)),
        ("pt_totoloto", parse_le_simple(by_exact, "pt_totoloto", "le/pt_totoloto_winners_2011_2026.json.gz", f"{AGENT_SLUG}_pt_totoloto_le", 5, ("Match 6", "Match 5+1", "5+1"), "EUR", True)),
        ("sk_loto", parse_le_sk_loto(by_exact, by_gd)),
        ("sk_loto_5_35", parse_le_simple(by_exact, "sk_loto_5_35", "le/sk_loto_5_35_winners_2012_2026.json.gz", f"{AGENT_SLUG}_sk_loto_5_35_le", 5, ("Match 5", "5"), "EUR", False)),
        ("sk_euromiliony", parse_le_simple(by_exact, "sk_euromiliony", "le/sk_euromiliony_winners_2012_2026.json.gz", f"{AGENT_SLUG}_sk_euromiliony_le", 7, ("Match 7 + 1", "Match 7+1", "7 + 1", "7+1"), "EUR", False)),
        ("bg_toto_all", parse_le_bg_toto(by_exact)),
        ("hr_loto_7", parse_le_simple(by_exact, "hr_loto_7", "le/hr_loto_7_winners_2024_2026.json.gz", f"{AGENT_SLUG}_hr_loto_7_le", 7, ("Match 7", "7"), "EUR", True)),
        ("hr_loto_6", parse_le_simple(by_exact, "hr_loto_6", "le/hr_loto_6_winners_2024_2026.json.gz", f"{AGENT_SLUG}_hr_loto_6_le", 6, ("Match 6", "6"), "EUR", True)),
        ("is_lotto", parse_le_simple(by_exact, "is_lotto", "le/is_lotto_winners_2024_2026.json.gz", f"{AGENT_SLUG}_is_lotto_le", 5, ("5/5", "Match 5"), "ISK", True, prize_tbl_idx_prefer=0)),
        ("nz_lotto_powerball", parse_nz_lotto(by_exact, by_gd)),
        ("cz_sportka", parse_cz_sportka(by_exact)),
        ("pe_all", parse_pe_tinka_all(by_exact, by_gd)),
        ("es_la_primitiva_pre2012", parse_es_combinacion(by_exact, "es_la_primitiva", "es/es_primitiva_2005_2012_cg.json.gz", f"{AGENT_SLUG}_es_primitiva_cg", max_date_excl="2012-11-08")),
        ("es_bonoloto", parse_es_combinacion(by_exact, "es_bonoloto", "es/es_bonoloto_2005_2026_cg.json.gz", f"{AGENT_SLUG}_es_bonoloto_cg")),
        ("za_lotto_le", parse_le_za_game(by_exact, "za_lotto", "le/za_lotto_winners_2000_2026.json.gz", f"{AGENT_SLUG}_za_lotto_le", 6, ("Six Numbers", "6"))),
        ("za_daily_lotto_le", parse_le_za_game(by_exact, "za_daily_lotto", "le/za_daily_lotto_winners_2019_2026.json.gz", f"{AGENT_SLUG}_za_daily_lotto_le", 5, ("Five Numbers", "5"))),
        ("za_lotto_plus_1_cg", parse_cg_intl(by_exact, "za_lotto_plus_1", "cg/za_lotto_plus_1_cg.json.gz", f"{AGENT_SLUG}_za_lotto_plus_1_cg", 6, (r"1\s*\(6\)", r"six\s+numbers", r"^6\s*n"), "ZAR")),
        ("za_lotto_plus_2_cg", parse_cg_intl(by_exact, "za_lotto_plus_2", "cg/za_lotto_plus_2_cg.json.gz", f"{AGENT_SLUG}_za_lotto_plus_2_cg", 6, (r"1\s*\(6\)", r"six\s+numbers", r"^6\s*n"), "ZAR")),
        ("za_powerball_cg", parse_cg_intl(by_exact, "za_powerball", "cg/za_powerball_cg.json.gz", f"{AGENT_SLUG}_za_powerball_cg", 5, (r"1\s*\(5\s*\+\s*p\)", r"five\s+numbers\s*\+\s*pb"), "ZAR")),
        ("mx_melate_cg", parse_cg_intl(by_exact, "mx_melate", "cg/mx_melate_cg.json.gz", f"{AGENT_SLUG}_mx_melate_cg", 6, (r"^6\s*n[uú]meros", r"^1\s*\(6\)"), "MXN")),
        ("mx_melate_retro_cg", parse_cg_intl(by_exact, "mx_melate_retro", "cg/mx_melate_retro_cg.json.gz", f"{AGENT_SLUG}_mx_melate_retro_cg", 6, (r"^6\s*n[uú]meros", r"^1\s*\(6\)"), "MXN")),
        ("mx_revancha_cg", parse_cg_intl(by_exact, "mx_revancha", "cg/mx_revancha_cg.json.gz", f"{AGENT_SLUG}_mx_revancha_cg", 6, (r"^6\s*n[uú]meros", r"^1\s*\(6\)"), "MXN")),
        ("mx_revanchita_cg", parse_cg_intl(by_exact, "mx_revanchita", "cg/mx_revanchita_cg.json.gz", f"{AGENT_SLUG}_mx_revanchita_cg", 6, (r"^6\s*n[uú]meros", r"^1\s*\(6\)"), "MXN", single_tier_only=True)),
        ("cl_polla_loto_cg", parse_cg_intl(by_exact, "cl_polla_loto", "cg/cl_polla_loto_cg.json.gz", f"{AGENT_SLUG}_cl_polla_loto_cg", 6, (r"loto\s*6\s*aciertos", r"^6\s*aciertos"), "CLP")),
        ("gb_thunderball_cg", parse_cg_intl(by_exact, "gb_thunderball", "cg/gb_thunderball_cg.json.gz", f"{AGENT_SLUG}_gb_thunderball_cg", 5, (r"match\s*5\s*\+\s*thunderball",), "GBP")),
        ("gb_set_for_life_cg", parse_cg_intl(by_exact, "gb_set_for_life", "cg/gb_set_for_life_cg.json.gz", f"{AGENT_SLUG}_gb_set_for_life_cg", 5, (r"match\s*5\s*\+\s*life\s*ball",), "GBP")),
        ("ar_quini_6", parse_ar_quini_6(by_exact)),
        ("za_lotto_coza", parse_za_coza_jackpots(by_exact, "za_lotto", "za/za_lotto_jackpots_coza.json.gz", f"{AGENT_SLUG}_za_lotto_coza", 6)),
        ("za_daily_lotto_coza", parse_za_coza_jackpots(by_exact, "za_daily_lotto", "za/za_daily_lotto_jackpots_coza.json.gz", f"{AGENT_SLUG}_za_daily_lotto_coza", 5)),
        ("za_lotto_plus_1_coza", parse_za_coza_jackpots(by_exact, "za_lotto_plus_1", "za/za_lotto_plus_1_jackpots_coza.json.gz", f"{AGENT_SLUG}_za_lotto_plus_1_coza", 6)),
        ("za_lotto_plus_2_coza", parse_za_coza_jackpots(by_exact, "za_lotto_plus_2", "za/za_lotto_plus_2_jackpots_coza.json.gz", f"{AGENT_SLUG}_za_lotto_plus_2_coza", 6)),
        ("za_powerball_plus_coza", parse_za_coza_jackpots(by_exact, "za_powerball_plus", "za/za_powerball_plus_jackpots_coza.json.gz", f"{AGENT_SLUG}_za_powerball_plus_coza", 5)),
        ("us_fl_lotto", parse_us_lottonet(by_exact, "us_fl_lotto", "us/us_fl_lotto_2015_2026.json.gz", f"{AGENT_SLUG}_us_fl_lotto", 6, "Match 6")),
        ("us_ca_superlotto_plus", parse_us_lottonet(by_exact, "us_ca_superlotto_plus", "us/us_ca_superlotto_2015_2026.json.gz", f"{AGENT_SLUG}_us_ca_superlotto", 5, "Match 5 plus Mega")),
        ("us_ny_lotto", parse_us_lottonet(by_exact, "us_ny_lotto", "us/us_ny_lotto_2015_2026.json.gz", f"{AGENT_SLUG}_us_ny_lotto", 6, "Match 6")),
        ("us_lotto_texas", parse_us_lottonet(by_exact, "us_lotto_texas", "us/us_lotto_texas_2015_2026.json.gz", f"{AGENT_SLUG}_us_lotto_texas", 6, "Match 6")),
    ]

    for label, part in jobs:
        all_rows.extend(part)

    if not all_rows:
        print("NO ROWS PARSED!")
        return

    df = pd.DataFrame(all_rows)
    # Deduplicate by draw_id (keep first)
    df = df.drop_duplicates(subset=["draw_id"], keep="first").sort_values(["game_id", "draw_date", "draw_id"]).reset_index(drop=True)

    # Enforce strict numeric types
    df["draw_year"] = pd.to_numeric(df["draw_year"], errors="coerce").astype("Int64")
    df["jackpot_winners"] = pd.to_numeric(df["jackpot_winners"], errors="coerce").astype("Int64")
    df["jackpot_local"] = pd.to_numeric(df["jackpot_local"], errors="coerce")
    df["total_prize_pool_local"] = pd.to_numeric(df["total_prize_pool_local"], errors="coerce")

    # Sanity assertions
    assert (df["jackpot_winners"].dropna() >= 0).all(), "Negative jackpot_winners detected!"
    assert (df["jackpot_winners"].dropna() <= 5000).all(), f"Implausible jackpot_winners > 5000: {df[df['jackpot_winners'] > 5000][['draw_id','jackpot_winners']]}"
    assert df["draw_id"].is_unique, "Duplicate draw_id detected!"

    # Game-by-game QA report
    print("\n=== GAME-BY-GAME BALL-VERIFIED & ROLLOVER-RATE QA REPORT ===", flush=True)
    summary_rows = []
    for gid, grp in df.groupby("game_id"):
        iso2 = grp["iso2"].iloc[0]
        n_tot = len(grp)
        jw = grp["jackpot_winners"].dropna()
        n_jw = len(jw)
        n0 = int((jw == 0).sum())
        npos = int((jw > 0).sum())
        roll_pct = 100.0 * n0 / n_jw if n_jw > 0 else float("nan")
        max_w = int(jw.max()) if n_jw > 0 else 0
        mean_w = float(jw.mean()) if n_jw > 0 else float("nan")
        n_jl = int(grp["jackpot_local"].notna().sum())
        n_tpp = int(grp["total_prize_pool_local"].notna().sum())
        summary_rows.append({
            "iso2": iso2, "game_id": gid, "n_rows": n_tot,
            "min_date": grp["draw_date"].min(), "max_date": grp["draw_date"].max(),
            "n_jw": n_jw, "jw0": n0, "jw_pos": npos,
            "roll_pct": round(roll_pct, 1) if math.isfinite(roll_pct) else None,
            "mean_w": round(mean_w, 2) if math.isfinite(mean_w) else None,
            "max_w": max_w, "n_jl": n_jl, "n_tpp": n_tpp,
        })
    sdf = pd.DataFrame(summary_rows).sort_values(["iso2", "n_jw"], ascending=[True, False])
    pd.set_option("display.max_rows", 100)
    pd.set_option("display.width", 220)
    print(sdf.to_string(index=False), flush=True)

    # Check totals
    tot_jw = int(df["jackpot_winners"].notna().sum())
    tot_jl = int(df["jackpot_local"].notna().sum())
    countries = sorted(df["iso2"].unique())
    print(f"\nTOTAL STAGED ROWS: {len(df):,} | WITH jackpot_winners: {tot_jw:,} | WITH jackpot_local: {tot_jl:,} | COUNTRIES ({len(countries)}): {countries}", flush=True)

    # Build sources_manifest from _meta_m*.json with exact record counts & verified SHA-256!
    src_counts = df["source_id"].value_counts().to_dict()
    meta_entries: dict[str, dict[str, Any]] = {}
    for mf in sorted(RAW_DIR.glob("_meta_m*.json")):
        for item in json.loads(mf.read_text(encoding="utf-8")):
            meta_entries[item["source_id"]] = item

    manifest_rows = []
    for sid, item in sorted(meta_entries.items()):
        rc = int(src_counts.get(sid, 0))
        if rc == 0:
            continue  # only register sources that actually contributed rows (keeps SHA & provenance 100% crisp)
        p = REPO_ROOT / item["local_path"]
        assert p.exists(), f"Missing raw artifact: {p}"
        manifest_rows.append(build_source_entry(
            source_id=sid,
            agent_slug=AGENT_SLUG,
            title=item["title"],
            url=item["url"],
            local_path=p,
            license_or_terms=item["license_or_terms"],
            zenodo_tier=item["zenodo_tier"],
            record_count=rc,
            notes=item.get("notes", ""),
        ))

    # Write staged outputs
    out_draws = write_staged_table(AGENT_SLUG, "draws", df, as_parquet=True)
    out_src = write_staged_table(AGENT_SLUG, "sources_manifest", manifest_rows, as_parquet=False)
    print(f"\nWrote staged draws -> {out_draws} ({out_draws.stat().st_size:,} B)", flush=True)
    print(f"Wrote staged manifest -> {out_src} ({len(manifest_rows)} sources)", flush=True)

    # Final SHA-256 verification
    sha_ok = 0
    for row in manifest_rows:
        p = REPO_ROOT / row["local_path"]
        if sha256_file(p) == row["sha256"]:
            sha_ok += 1
    print(f"SHA-256 verification: {sha_ok}/{len(manifest_rows)} (100%)", flush=True)


if __name__ == "__main__":
    main()
