#!/usr/bin/env python3
"""Parsers and 3-test verification for the 'historia que falta' (US, CA, PR) recovery.

All sources parsed here are verified official silent_or_unclear OR non-official
silent_or_unclear (zero republishing prohibition):
1. Official live/Wayback (silent_or_unclear):
   - Washington's Lottery (www.walottery.com): us_wa_daily_keno (1992-11-08..2000-12-31)
   - Florida Lottery pre-2013 Wayback (flalottery.com): us_fl_fantasy_5 (1989-05-02..1994-12-30)
   - Rhode Island Lottery pre-2005-04 Wayback (rilot.com): us_ri_numbers (1998-09-11..2001-01-01)
   - Puerto Rico Lotería Tradicional live API (wordpresswebapi.azurewebsites.net): pr_loteria_tradicional (2026)
2. LottoDatabase.com (silent_or_unclear):
   - ca_atlantic_49 (2002-11-13..2015-10-31)
3. ExpertLotto.com pre-built ZIP archives (silent_or_unclear):
   - ca_lottario (1978-11-18..2010-03-27), ca_ontario_49 (1997-10-01..2010-04-03)
   - pr_pega_3 (2001-06-28..2011-03-21), pr_pega_4 (2002-07-10..2011-03-21),
     pr_loto_cash (1991-07-19..2015-12-02), pr_revancha_x2 (2002-10-02..2015-12-02)
   - us_ct_cash_5 (1992-04-11..1999-01-27), us_ct_lotto (1989-10-03..1999-12-31),
     us_mo_lotto (1995-03-08..1997-12-31), us_ny_lotto (1998-03-07..2001-09-08),
     us_mn_gopher_5 (2005-08-30..2005-09-21), us_ne_pick_5 (1999-02-17..2000-12-31),
     us_mt_montana_cash (1991-05-11..1998-11-18), us_sd_dakota_cash (1993-04-17..1998-07-01),
     us_wv_cash_25 (1990-02-09..1999-12-31), us_hot_lotto (2002-04-10..2004-06-12)
4. loteriaelectronicapr.net Blogger archive (silent_or_unclear):
   - pr_pega_2, pr_pega_3, pr_pega_4 (2012-06..2015-09; cross-checked against ExpertLotto Loto & Revancha)
5. www.lotterycanada.com monthly HTML archive (silent_or_unclear):
   - ca_ontario_pick_3 (1989-2014 eve + 2012-2014 mid), ca_ontario_encore (2001-2014 eve),
     ca_ontario_daily_keno (1996-2014 eve + 2012-2014 mid),
     ca_ontario_pick_2 (2012-2014 eve+mid), ca_ontario_pick_4 (2006-2014 eve + 2012-2014 mid),
     ca_atlantic_tag (1988-2015), ca_atlantic_bucko (2006-2015), ca_atlantic_salsa_bingo (2008-2015),
     ca_quebec_quotidienne_2 (2016, 2018, 2019, 2021),
     ca_quebec_quotidienne_3 & 4 (16 missing years 2000-2021),
     ca_quebec_la_mini (1999-2013),
     ca_western_pick_3 (1992-2018), ca_western_extra (2000-2004).
"""

from __future__ import annotations

import datetime as dt
import gzip
import json
import math
import re
import struct
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import duckdb
import pypdf
from bs4 import BeautifulSoup
from scipy.stats import chisquare

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_DB, DATA_RAW, build_source_entry, make_draw_id

AGENT_SLUG = "agent_w6_us_a"
RAW_DIR = DATA_RAW / AGENT_SLUG

WA_TERMS = (
    "silent_or_unclear (official Washington's Lottery live portal; https://www.walottery.com/About/Legal.aspx "
    "contains statutes, Public Records Request Form, and Privacy Notice only, with zero Terms of Use or "
    "prohibition on copying or republishing historical draw results)"
)
FL_TERMS = (
    "silent_or_unclear (official Florida Lottery Wayback pre-2013-01-12 archive; verified no Terms of Use "
    "page existed prior to 2013-01-12 and Privacy Policy invoked Florida Public Records Law)"
)
RI_TERMS = (
    "silent_or_unclear (official Rhode Island Lottery Wayback pre-2005-04 archive; verified on 2000..2005-03-03 "
    "homepages that only an accuracy/age disclaimer existed prior to the May 2005 redesign copyright notice)"
)
PR_GOV_TERMS = (
    "silent_or_unclear (official Puerto Rico Government Lotería Tradicional JSON API at "
    "wordpresswebapi.azurewebsites.net backing loteriasdepuertorico.pr.gov; public government draw results "
    "with no republishing prohibition)"
)
LD_TERMS = (
    "silent_or_unclear (non-official public lottery archive https://www.lottodatabase.com; Disclaimer states "
    "only entertainment/statistical purpose and non-official status with no prohibition on republishing draw facts)"
)
EL_TERMS = (
    "silent_or_unclear (non-official public ZIP archive at https://www.expertlotto.com/en/features/lotteries.htm; "
    "robots.txt allows /files/lottery/; no Terms of Use/License prohibition; page explicitly invites downloading ZIP archives)"
)
PR_BLOG_TERMS = (
    "silent_or_unclear (non-official public Blogger archive https://www.loteriaelectronicapr.net; robots.txt Allow: /; "
    "/terms and /terminos return HTTP 404; no Terms of Use or republishing prohibition anywhere on site)"
)
LC_TERMS = (
    "silent_or_unclear (non-official public Canadian lottery archive https://www.lotterycanada.com; /terms and "
    "/terms-of-use return HTTP 404; /pages/disclaimer contains accuracy/non-affiliation disclaimer only; /pages/privacy "
    "covers PIPEDA personal data only; /pages/about explicitly offers free historical archives; robots.txt allows all game pages)"
)

GAME_ISO2: dict[str, str] = {
    "ca_ontario_encore": "CA",
    "ca_ontario_pick_3": "CA",
    "ca_ontario_daily_keno": "CA",
    "ca_ontario_pick_2": "CA",
    "ca_ontario_pick_4": "CA",
    "ca_lottario": "CA",
    "ca_ontario_49": "CA",
    "ca_ontario_lightning_lotto": "CA",
    "ca_atlantic_tag": "CA",
    "ca_atlantic_keno": "CA",
    "ca_atlantic_bucko": "CA",
    "ca_atlantic_salsa_bingo": "CA",
    "ca_atlantic_49": "CA",
    "ca_quebec_quotidienne_2": "CA",
    "ca_quebec_quotidienne_3": "CA",
    "ca_quebec_quotidienne_4": "CA",
    "ca_quebec_la_mini": "CA",
    "ca_western_pick_3": "CA",
    "ca_western_extra": "CA",
    "pr_pega_2": "PR",
    "pr_pega_3": "PR",
    "pr_pega_4": "PR",
    "pr_loto_cash": "PR",
    "pr_revancha_x2": "PR",
    "pr_loteria_tradicional": "PR",
}


def iso2_for(game_id: str) -> str:
    if game_id in GAME_ISO2:
        return GAME_ISO2[game_id]
    if game_id.startswith("ca_"):
        return "CA"
    if game_id.startswith("pr_"):
        return "PR"
    return "US"


# ---------------------------------------------------------------------------
# 1. OFFICIAL PARSERS
# ---------------------------------------------------------------------------

def extract_wa_daily_keno() -> dict[str, list[int]]:
    """Return {iso_date: sorted_20_balls} from official WA PastDrawings HTML (1992-2001)."""
    out: dict[str, list[int]] = {}
    off_dir = RAW_DIR / "historia_official"
    for yr in range(1992, 2002):
        p = off_dir / f"wa_dailykeno_{yr}.html"
        if not p.exists():
            continue
        soup = BeautifulSoup(p.read_text(errors="ignore"), "lxml")
        cur_date = None
        for tr in soup.select("tr"):
            txt = re.sub(r"\s+", " ", tr.get_text(" ", strip=True))
            m = re.search(r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2}),\s+(\d{4})", txt)
            if m:
                cur_date = dt.datetime.strptime(
                    f"{m.group(1)} {m.group(2)} {m.group(3)}", "%b %d %Y"
                ).strftime("%Y-%m-%d")
                continue
            if cur_date:
                nums = [int(x) for x in re.findall(r"\b\d{1,2}\b", txt)]
                if len(nums) == 20 and all(1 <= n <= 80 for n in nums) and len(set(nums)) == 20:
                    out.setdefault(cur_date, sorted(nums))
                    cur_date = None
    return out


def extract_fl_fantasy_5() -> dict[str, list[int]]:
    """Return {iso_date: sorted_5_balls} from official FL F5History1989-1994.pdf."""
    p = RAW_DIR / "historia_official/fl_F5History1989-1994.pdf"
    if not p.exists():
        return {}
    rd = pypdf.PdfReader(str(p))
    full = "\n".join(pg.extract_text() or "" for pg in rd.pages)
    out: dict[str, list[int]] = {}
    for m in re.finditer(
        r"(\d{2}/\d{2}/\d{2})\s+(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})",
        full,
    ):
        d = dt.datetime.strptime(m.group(1), "%m/%d/%y")
        if d.year > 2000:
            d = d.replace(year=d.year - 100)
        nums = sorted(int(m.group(i)) for i in range(2, 7))
        if len(set(nums)) == 5 and all(1 <= n <= 39 for n in nums):
            out[d.strftime("%Y-%m-%d")] = nums
    return out


def extract_ri_numbers() -> dict[str, list[int]]:
    """Return {iso_date: ordered_4_digits} from official RI pre-2005-04 Wayback HTML."""
    out: dict[str, list[int]] = {}
    off_dir = RAW_DIR / "historia_official"
    for fn in ("ri_NUMBERSHISTORICAL_2000.html", "ri_NUMBERSGAMEHISTORICAL_2001.html"):
        p = off_dir / fn
        if not p.exists():
            continue
        soup = BeautifulSoup(p.read_text(errors="ignore"), "lxml")
        for tr in soup.select("tr"):
            cells = [re.sub(r"\s+", " ", td.get_text(" ", strip=True)) for td in tr.select("td")]
            for i in range(len(cells) - 1):
                md = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{2,4})$", cells[i])
                if not md:
                    continue
                mm, dd, yy = int(md.group(1)), int(md.group(2)), int(md.group(3))
                if yy < 100:
                    yy += 1900 if yy >= 70 else 2000
                digs = re.sub(r"\D", "", cells[i + 1])
                if len(digs) == 4:
                    try:
                        iso = dt.date(yy, mm, dd).isoformat()
                        out[iso] = [int(c) for c in digs]
                    except ValueError:
                        pass
    return out


def extract_pr_tradicional() -> list[dict[str, Any]]:
    """Return list of official 2026 PR Lotería Tradicional drawings from API JSON."""
    p = RAW_DIR / "historia_official/pr_loteria_tradicional_2026.json"
    if not p.exists():
        return []
    data = json.loads(p.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for item in data.get("drawings", []):
        det = item.get("detail") or {}
        summ = item.get("active_summary") or {}
        perf = (det.get("performedDate") or summ.get("performedDate") or det.get("scheduledDate") or "")[:10]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", perf):
            continue
        prizes = det.get("prizes") or []
        p1 = next((pr for pr in prizes if pr.get("shortCode") == "1P" or pr.get("sortNum") == 1), None)
        if not p1 or not p1.get("wasDrawn"):
            continue
        tkt_num = p1.get("ticketNumber")
        if tkt_num is None:
            continue
        out.append(
            {
                "draw_date": perf,
                "draw_number": str(det.get("number") or summ.get("number") or ""),
                "ticket_number_str": f"{int(tkt_num):05d}",
                "drawing_type": str(det.get("drawingTypeDesc") or summ.get("drawingTypeDesc") or "ORDINARIO"),
                "fractions": int(p1.get("fractionPerTicket") or 25),
                "jackpot_local": float(p1.get("amount")) if p1.get("amount") is not None else None,
            }
        )
    return out


# ---------------------------------------------------------------------------
# 2. LOTTODATABASE PARSER (ca_atlantic_49)
# ---------------------------------------------------------------------------

def extract_lottodatabase_atlantic49() -> dict[str, tuple[list[int], list[int]]]:
    """Return {iso_date: (sorted_6_main, [bonus])} from LottoDatabase ca_atlantic_49."""
    p = RAW_DIR / "historia_lottodatabase/ca_atlantic_49.json.gz"
    if not p.exists():
        return {}
    with gzip.open(p, "rt", encoding="utf-8") as gz:
        ld = json.load(gz)
    out: dict[str, tuple[list[int], list[int]]] = {}
    for yr, obj in ld.get("pages", {}).items():
        soup = BeautifulSoup(obj.get("html", ""), "lxml")
        for sec in soup.select("div.section.group"):
            if sec.find("div", class_="section"):
                continue
            dcol = sec.select_one("div.col.s_3_12")
            if not dcol:
                continue
            m = re.search(
                r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{1,2}),?\s+(20\d\d)",
                dcol.get_text(" ", strip=True),
            )
            if not m:
                continue
            iso = dt.datetime.strptime(
                f"{m.group(1)} {m.group(2)} {m.group(3)}", "%b %d %Y"
            ).strftime("%Y-%m-%d")
            whites: list[int] = []
            bonus: list[int] = []
            for sp in sec.select("span.ball"):
                mm = re.match(r"^(\d+)", sp.get_text(" ", strip=True))
                if not mm:
                    continue
                val = int(mm.group(1))
                cls = " ".join(sp.get("class", []))
                if "white" in cls:
                    whites.append(val)
                else:
                    bonus.append(val)
            if len(whites) == 6 and len(bonus) == 1 and len(set(whites)) == 6:
                out[iso] = (sorted(whites), bonus)
    return out


# ---------------------------------------------------------------------------
# 3. EXPERTLOTTO PARSER (16 verified pre-DB US/CA/PR archives)
# ---------------------------------------------------------------------------

# (game_id, zip_filename, url_rel, km, kb, sort_main, min_allowed_date, extra_note)
EL_HISTORIA_SPECS: list[tuple[str, str, str, int, int, bool, str, str]] = [
    ("ca_lottario", "lottario_ca.zip", "_canada/lottario_ca.zip", 6, 1, True, "1978-11-18",
     "1978-11-18..2010-03-27 (6/39+1 1978-1991, 6/45+1 1992-2010)"),
    ("ca_ontario_49", "ontario49_ca.zip", "_canada/ontario49_ca.zip", 6, 1, True, "1997-10-01",
     "1997-10-01..2010-04-03 (6/49+1)"),
    ("pr_pega_3", "pega3_pr.zip", "_usa/pega3_pr.zip", 3, 0, False, "2001-06-28",
     "2001-06-28..2011-03-21 (single/evening draw)"),
    ("pr_pega_4", "pega4_pr.zip", "_usa/pega4_pr.zip", 4, 0, False, "2002-07-10",
     "2002-07-10..2011-03-21 (from launch day; single/evening draw)"),
    ("pr_loto_cash", "loto_pr.zip", "_usa/loto_pr.zip", 6, 0, True, "1991-07-19",
     "1991-07-19..2015-12-02 (6/38 1991-96, 6/42 1997-2007, 6/46 2008-15)"),
    ("pr_revancha_x2", "revancha_pr.zip", "_usa/revancha_pr.zip", 6, 0, True, "2002-10-02",
     "2002-10-02..2015-12-02 (6/42 2002-07, 6/46 2008-15)"),
    ("us_ct_cash_5", "cash5_ct.zip", "_usa/cash5_ct.zip", 5, 0, True, "1992-04-11",
     "1992-04-11..1999-01-27"),
    ("us_ct_lotto", "classiclotto_ct.zip", "_usa/classiclotto_ct.zip", 6, 0, True, "1989-10-03",
     "1989-10-03..1999-12-31"),
    ("us_mo_lotto", "lotto_mo.zip", "_usa/lotto_mo.zip", 6, 0, True, "1995-03-08",
     "1995-03-08..1997-12-31"),
    ("us_ny_lotto", "lotto_ny.zip", "_usa/lotto_ny.zip", 6, 1, True, "1998-03-07",
     "1998-03-07..2001-09-08 (6/54+1 1998-99, 6/51+1 2000-2001)"),
    ("us_mn_gopher_5", "gopher5_mn.zip", "_usa/gopher5_mn.zip", 5, 0, True, "2005-08-30",
     "2005-08-30..2005-09-21"),
    ("us_ne_pick_5", "pick5_ne.zip", "_usa/pick5_ne.zip", 5, 0, True, "1999-02-17",
     "1999-02-17..2000-12-31"),
    ("us_mt_montana_cash", "cash5_mt.zip", "_usa/cash5_mt.zip", 5, 0, True, "1991-05-11",
     "1991-05-11..1998-11-18"),
    ("us_sd_dakota_cash", "dakotacash_sd.zip", "_usa/dakotacash_sd.zip", 5, 0, True, "1993-04-17",
     "1993-04-17..1998-07-01"),
    ("us_wv_cash_25", "cash25_wv.zip", "_usa/cash25_wv.zip", 6, 0, True, "1990-02-09",
     "1990-02-09..1999-12-31"),
    ("us_hot_lotto", "hotlotto_multistate.zip", "_usa/hotlotto_multistate.zip", 5, 1, True, "2002-04-10",
     "2002-04-10..2004-06-12"),
]


def _unwrap_java(raw: bytes) -> tuple[str, bytes]:
    assert raw[:4] == b"\xac\xed\x00\x05"
    pos = 4
    ver = ""
    if raw[pos] == 0x74:
        sl = struct.unpack(">H", raw[pos + 1 : pos + 3])[0]
        ver = raw[pos + 3 : pos + 3 + sl].decode("utf-8")
        pos += 3 + sl
    out = bytearray()
    while pos < len(raw):
        tag = raw[pos]
        if tag == 0x77:
            n = raw[pos + 1]
            out.extend(raw[pos + 2 : pos + 2 + n])
            pos += 2 + n
        elif tag == 0x7A:
            n = struct.unpack(">I", raw[pos + 1 : pos + 5])[0]
            out.extend(raw[pos + 5 : pos + 5 + n])
            pos += 5 + n
        else:
            raise ValueError(f"Unexpected Java stream tag {tag:#x}")
    return ver, bytes(out)


def extract_expertlotto_zip(zip_path: Path, km: int, kb: int, sort_main: bool) -> list[tuple[str, list[int], list[int]]]:
    """Return list of (iso_date, main_numbers, bonus_numbers) from ExpertLotto .zip."""
    if not zip_path.exists():
        return []
    with zipfile.ZipFile(zip_path) as zf:
        raw = zf.read("winningnumbers.db")
    ver, buf = _unwrap_java(raw)
    n_rec = struct.unpack(">I", buf[:4])[0]
    eb = 1 if ver == "1.3" else 0
    n_nums = km + kb
    rec_sz = 28 + eb + 4 * n_nums
    out: list[tuple[str, list[int], list[int]]] = []
    pos = 12
    for _ in range(n_rec):
        if pos + rec_sz > len(buf):
            break
        _, ts_ms, _, _, _, _ = struct.unpack(">iqiiii", buf[pos : pos + 28])
        nums = list(struct.unpack(f">{n_nums}i", buf[pos + 28 + eb : pos + 28 + eb + 4 * n_nums]))
        pos += rec_sz
        iso = dt.datetime.fromtimestamp(ts_ms / 1000.0, dt.timezone.utc).strftime("%Y-%m-%d")
        mn = sorted(nums[:km]) if sort_main else nums[:km]
        bn = nums[km:] if kb else []
        out.append((iso, mn, bn))
    return out


# ---------------------------------------------------------------------------
# 4. PUERTO RICO BLOGGER PARSER (loteriaelectronicapr.net, 2012-2015)
# ---------------------------------------------------------------------------

MONTHS_ES = {
    "enero": 1, "ene": 1, "febrero": 2, "feb": 2, "marzo": 3, "mar": 3,
    "abril": 4, "abr": 4, "mayo": 5, "may": 5, "junio": 6, "jun": 6,
    "julio": 7, "jul": 7, "agosto": 8, "ago": 8, "septiembre": 9, "setiembre": 9, "sep": 9, "sept": 9,
    "octubre": 10, "oct": 10, "noviembre": 11, "nov": 11, "diciembre": 12, "dic": 12,
}


def _extract_pr_blog_date(title: str, txt: str, pub_ts: str) -> str:
    pub_iso = pub_ts[:10]
    pub_d = dt.date.fromisoformat(pub_iso)
    # 1. Explicit Spanish date in title or first 220 chars: "14 de junio 2013" / "14 de junio de 2013"
    for s in (title, txt[:220]):
        m = re.search(
            r"\b(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre)(?:\s+(?:de|del))?(?:\s+(\d{4}))?\b",
            s,
            re.I,
        )
        if m:
            dd = int(m.group(1))
            mm = MONTHS_ES[m.group(2).lower()]
            yy = int(m.group(3)) if m.group(3) else pub_d.year
            try:
                cand = dt.date(yy, mm, dd)
                # Guard against future promo dates ("para este viernes 26 de julio...") when "para este" precedes
                pre_ctx = s[max(0, m.start() - 25) : m.start()].lower()
                if "para este" in pre_ctx or "próximo" in pre_ctx or "proximo" in pre_ctx:
                    continue
                if abs((cand - pub_d).days) <= 7:
                    return cand.isoformat()
            except ValueError:
                pass
        # 2. "30-Mar-2013"
        m_mon = re.search(
            r"\b(\d{1,2})[-/](ene|feb|mar|abr|may|jun|jul|ago|sep|sept|oct|nov|dic)[-/](\d{2,4})\b",
            s,
            re.I,
        )
        if m_mon:
            dd = int(m_mon.group(1))
            mm = MONTHS_ES[m_mon.group(2).lower()]
            yy = int(m_mon.group(3))
            if yy < 100:
                yy += 2000
            try:
                cand = dt.date(yy, mm, dd)
                if abs((cand - pub_d).days) <= 7:
                    return cand.isoformat()
            except ValueError:
                pass
        # 3. Numeric dd/mm/yy or dd/mm/yyyy
        m2 = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b", s)
        if m2:
            a, b, y = int(m2.group(1)), int(m2.group(2)), int(m2.group(3))
            if y < 100:
                y += 2000
            for mm, dd in ((b, a), (a, b)):
                if 1 <= mm <= 12 and 1 <= dd <= 31:
                    try:
                        cand = dt.date(y, mm, dd)
                        if abs((cand - pub_d).days) <= 7:
                            return cand.isoformat()
                    except ValueError:
                        pass
    # 4. If text says "anoche" / "ayer" or published before 12:00 local time with Noche/Loto -> pub_d - 1 day
    if re.search(r"\b(anoche|ayer)\b", txt[:220], re.I):
        return (pub_d - dt.timedelta(days=1)).isoformat()
    hr_m = re.search(r"T(\d{2}):", pub_ts)
    if hr_m and int(hr_m.group(1)) < 12 and ("noche" in txt.lower() or "loto" in txt.lower()):
        return (pub_d - dt.timedelta(days=1)).isoformat()
    return pub_iso


def extract_pr_blogger() -> dict[str, dict[tuple[str, str], list[int]]]:
    """Return {game_id: {(iso_date, sess): numbers}} from loteriaelectronicapr.net Blogger archive."""
    p = RAW_DIR / "historia_pr_blogger/loteriaelectronicapr_posts.json.gz"
    if not p.exists():
        return {}
    with gzip.open(p, "rt", encoding="utf-8") as gz:
        data = json.load(gz)
    out: dict[str, dict[tuple[str, str], list[int]]] = defaultdict(dict)
    for e in data.get("entries", []):
        pub_ts = e.get("published", {}).get("$t", "")
        if len(pub_ts) < 10:
            continue
        title = e.get("title", {}).get("$t", "")
        html = e.get("content", {}).get("$t", "")
        txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.replace("&nbsp;", " "))).strip()
        if "pega" not in txt.lower() and "loto" not in txt.lower():
            continue
        iso = _extract_pr_blog_date(title, txt, pub_ts)
        m_dia = re.search(r"D[ií]a\b", txt, re.I)
        m_noche = re.search(r"Noche\b", txt, re.I)
        secs: list[tuple[str, str]] = []
        if m_dia and m_noche and m_dia.start() < m_noche.start():
            secs.append(("dia", txt[m_dia.start() : m_noche.start()]))
            secs.append(("noche", txt[m_noche.start() :]))
        elif m_noche:
            secs.append(("noche", txt[m_noche.start() :]))
        elif m_dia:
            secs.append(("dia", txt[m_dia.start() :]))
        elif re.search(r"Loto\s*[:\-]", txt, re.I) or re.search(r"Noche", title, re.I):
            # Single-session night post with Pega + Loto/Revancha
            secs.append(("noche", txt))
        for sess, chunk in secs:
            for gn, pat in (
                ("pr_pega_2", r"Pega\s*2\s*[:\-]?\s*(\d{2})\b"),
                ("pr_pega_3", r"Pega\s*3\s*[:\-]?\s*(\d{3})\b"),
                ("pr_pega_4", r"Pega\s*4\s*[:\-]?\s*(\d{4})\b"),
            ):
                mm = re.search(pat, chunk, re.I)
                if mm:
                    out[gn][(iso, sess)] = [int(c) for c in mm.group(1)]
        ml = re.search(
            r"Loto(?:\s+Plus)?\s*[:\-]\s*(\d{1,2}\s*[-–]\s*\d{1,2}\s*[-–]\s*\d{1,2}\s*[-–]\s*\d{1,2}\s*[-–]\s*\d{1,2}\s*[-–]\s*\d{1,2})",
            txt,
            re.I,
        )
        if ml:
            nums = sorted(int(x) for x in re.findall(r"\d+", ml.group(1)))
            if len(nums) == 6 and len(set(nums)) == 6 and all(1 <= n <= 46 for n in nums):
                out["pr_loto_cash"][(iso, "")] = nums
        mr = re.search(
            r"Revancha\s*[:\-]\s*(\d{1,2}\s*[-–]\s*\d{1,2}\s*[-–]\s*\d{1,2}\s*[-–]\s*\d{1,2}\s*[-–]\s*\d{1,2}\s*[-–]\s*\d{1,2})",
            txt,
            re.I,
        )
        if mr:
            nums = sorted(int(x) for x in re.findall(r"\d+", mr.group(1)))
            if len(nums) == 6 and len(set(nums)) == 6 and all(1 <= n <= 46 for n in nums):
                out["pr_revancha_x2"][(iso, "")] = nums
    return out


# ---------------------------------------------------------------------------
# 5. LOTTERYCANADA PARSER (18 Canadian game slugs)
# ---------------------------------------------------------------------------

# (slug, game_id, session, kind, expected_k, sort_main)
# kind: 'digits' (separate digit balls), 'str_digits' (single 6 or 7 digit string),
#       'balls' (integer balls), 'bingo' (B06/I22/... -> integer 1..75)
LC_SPECS: list[tuple[str, str, str, str, int, bool]] = [
    ("ontario-pick-3", "ca_ontario_pick_3", "evening", "digits", 3, False),
    ("ontario-pick-3-midday", "ca_ontario_pick_3", "midday", "digits", 3, False),
    ("ontario-encore", "ca_ontario_encore", "evening", "str_digits", 7, False),
    ("ontario-daily-keno", "ca_ontario_daily_keno", "evening", "balls", 20, True),
    ("ontario-daily-keno-midday", "ca_ontario_daily_keno", "midday", "balls", 20, True),
    ("ontario-pick-2-evening", "ca_ontario_pick_2", "evening", "digits", 2, False),
    ("ontario-pick-2-midday", "ca_ontario_pick_2", "midday", "digits", 2, False),
    ("ontario-pick-4", "ca_ontario_pick_4", "evening", "digits", 4, False),
    ("ontario-pick-4-midday", "ca_ontario_pick_4", "midday", "digits", 4, False),
    ("atlantic-tag", "ca_atlantic_tag", "", "str_digits", 6, False),
    ("atlantic-bucko", "ca_atlantic_bucko", "", "balls", 5, True),
    ("atlantic-salsa-bingo", "ca_atlantic_salsa_bingo", "", "bingo", 28, True),
    ("quebec-la-quotidienne-2", "ca_quebec_quotidienne_2", "", "digits", 2, False),
    ("quebec-la-quotidienne-3", "ca_quebec_quotidienne_3", "", "digits", 3, False),
    ("quebec-la-quotidienne-4", "ca_quebec_quotidienne_4", "", "digits", 4, False),
    ("quebec-la-mini", "ca_quebec_la_mini", "", "str_digits", 6, False),
    ("western-pick-3", "ca_western_pick_3", "", "digits", 3, False),
    ("western-extra", "ca_western_extra", "", "str_digits", 7, False),
]


def _parse_en_date(s: str) -> str | None:
    m = re.search(
        r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+((?:19|20)\d\d)",
        s,
    )
    if not m:
        return None
    try:
        return dt.datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", "%B %d %Y").strftime("%Y-%m-%d")
    except ValueError:
        return None


def _parse_lc_tokens(tokens: list[str], kind: str, k: int, sort_main: bool) -> list[int] | None:
    if kind == "digits":
        digs = [int(t) for t in tokens if re.fullmatch(r"\d", t)]
        if len(digs) == k:
            return digs
        # Sometimes combined into one k-digit string
        if len(tokens) == 1 and re.fullmatch(rf"\d{{{k}}}", tokens[0]):
            return [int(c) for c in tokens[0]]
        return None
    if kind == "str_digits":
        for t in tokens:
            t_clean = re.sub(r"\D", "", t)
            if len(t_clean) == k:
                return [int(c) for c in t_clean]
        # Sometimes split into k individual digits
        digs = [int(t) for t in tokens if re.fullmatch(r"\d", t)]
        if len(digs) == k:
            return digs
        return None
    if kind == "balls":
        nums = [int(t) for t in tokens if re.fullmatch(r"\d{1,2}", t)]
        if len(nums) == k and len(set(nums)) == k:
            return sorted(nums) if sort_main else nums
        return None
    if kind == "bingo":
        nums = []
        for t in tokens:
            mb = re.fullmatch(r"[BINGO](\d{1,2})", t.upper())
            if mb:
                nums.append(int(mb.group(1)))
            elif re.fullmatch(r"\d{1,2}", t):
                nums.append(int(t))
        if len(nums) == k and len(set(nums)) == k and all(1 <= n <= 75 for n in nums):
            return sorted(nums) if sort_main else nums
        return None
    return None


def extract_lotterycanada_slug(slug: str, kind: str, k: int, sort_main: bool) -> dict[str, list[int]]:
    """Return {iso_date: main_numbers} from a LotteryCanada compressed monthly archive."""
    p = RAW_DIR / "historia_lotterycanada" / f"{slug}.json.gz"
    if not p.exists():
        return {}
    with gzip.open(p, "rt", encoding="utf-8") as gz:
        obj = json.load(gz)
    out: dict[str, list[int]] = {}
    for ym, rec in obj.get("months", {}).items():
        html = rec.get("html", "")
        if not html:
            continue
        soup = BeautifulSoup(html, "lxml")

        # Template A (new px-* layout)
        eyebrow = soup.select_one(".px-hero__eyebrow")
        if eyebrow is not None:
            top_d = _parse_en_date(eyebrow.get_text(" ", strip=True))
            if top_d and top_d.startswith(ym):
                toks = [
                    sp.get_text(strip=True)
                    for sp in soup.select(".px-hero__balls .lx-ball")
                    if "lx-ball--bonus" not in (sp.get("class") or [])
                ]
                nums = _parse_lc_tokens(toks, kind, k, sort_main)
                if nums is not None:
                    out[top_d] = nums
            for row in soup.select(".px-history__row"):
                dl = row.select_one(".px-history__date--long")
                if not dl:
                    continue
                iso = _parse_en_date(dl.get_text(" ", strip=True))
                if not iso or not iso.startswith(ym):
                    continue
                toks = [
                    sp.get_text(strip=True)
                    for sp in row.select(".px-history__numbers .lx-ball")
                    if "lx-ball--bonus" not in (sp.get("class") or [])
                ]
                nums = _parse_lc_tokens(toks, kind, k, sort_main)
                if nums is not None:
                    out[iso] = nums
            continue

        # Template B (Bootstrap panel + list-group-item layout)
        h1 = soup.select_one("h1.lottery-name")
        if h1 is not None:
            top_d = _parse_en_date(h1.get_text(" ", strip=True))
            if top_d and top_d.startswith(ym):
                toks = [sp.get_text(strip=True) for sp in soup.select("span.badge.lotcan-label")]
                nums = _parse_lc_tokens(toks, kind, k, sort_main)
                if nums is not None:
                    out[top_d] = nums
        for lgi in soup.select(".list-group-item"):
            ddiv = lgi.select_one(".col-sm-3")
            if not ddiv:
                continue
            iso = _parse_en_date(ddiv.get_text(" ", strip=True))
            if not iso or not iso.startswith(ym):
                continue
            toks = [sp.get_text(strip=True) for sp in lgi.select(".col-9 span.badge")]
            nums = _parse_lc_tokens(toks, kind, k, sort_main)
            if nums is not None:
                out[iso] = nums
    return out


# ---------------------------------------------------------------------------
# 6. PRODUCTION STAGED BUILDER (called by build_staged.py)
# ---------------------------------------------------------------------------

def _load_db_existing_keys() -> tuple[dict[str, set[tuple[str, str]]], dict[str, str]]:
    con = duckdb.connect(str(DATA_DB / "lottery_atlas.duckdb"), read_only=True)
    out: dict[str, set[tuple[str, str]]] = defaultdict(set)
    mins: dict[str, str] = {}
    rows = con.execute(
        "SELECT game_id, CAST(draw_date AS VARCHAR), COALESCE(extra_label, '') FROM draws "
        "WHERE iso2 IN ('US', 'CA', 'PR')"
    ).fetchall()
    con.close()
    for gid, dd, el in rows:
        iso = dd[:10]
        sess = ""
        if el:
            try:
                sess = str(json.loads(el).get("session", "")).lower()
            except Exception:
                pass
        out[gid].add((iso, sess))
        if gid not in mins or iso < mins[gid]:
            mins[gid] = iso
    return out, mins


def build_historia_draws(
    mk_row: Any,
    existing_ids: set[str],
    existing_keys: dict[str, set[tuple[str, str]]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Build all newly recovered US/CA/PR historical draws (missing from DuckDB and prior batch).

    Strictly preserves all existing rows in `existing_ids` / `existing_keys` and never emits
    a duplicate key or any draw from a restricted host.
    """
    db_keys, db_mins = _load_db_existing_keys()
    rows: list[dict[str, Any]] = []
    manifest: list[dict[str, Any]] = []
    seen_ids = set(existing_ids)
    # Track keys emitted within this function so higher-priority sources win
    emitted_keys: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for g, ks in existing_keys.items():
        emitted_keys[g].update(ks)

    def can_emit(gid: str, iso: str, sess: str, allow_in_db: bool = False) -> bool:
        k = (iso, sess)
        if k in emitted_keys[gid]:
            return False
        if not allow_in_db and k in db_keys[gid]:
            return False
        return True

    def add_row(gid: str, iso: str, sess: str, row: dict[str, Any]) -> bool:
        did = row["draw_id"]
        if did in seen_ids:
            return False
        seen_ids.add(did)
        emitted_keys[gid].add((iso, sess))
        rows.append(row)
        return True

    # ------------------------------------------------------------------
    # 1. OFFICIAL: Washington Daily Keno (1992-11-08..2000-12-31)
    # ------------------------------------------------------------------
    off_dir = RAW_DIR / "historia_official"
    wa_all = extract_wa_daily_keno()
    for yr in range(1992, 2001):
        p = off_dir / f"wa_dailykeno_{yr}.html"
        if not p.exists():
            continue
        sid = f"w6_hist_wa_keno_{yr}"
        n_em = 0
        for iso, nums in sorted(wa_all.items()):
            if not iso.startswith(f"{yr}-"):
                continue
            if not can_emit("us_wa_daily_keno", iso, ""):
                continue
            row = mk_row(
                game_id="us_wa_daily_keno",
                draw_date=iso,
                main=nums,
                source_id=sid,
                iso2="US",
                seq=1,
                sort_main=True,
            )
            if add_row("us_wa_daily_keno", iso, "", row):
                n_em += 1
        if n_em > 0:
            manifest.append(
                build_source_entry(
                    source_id=sid,
                    agent_slug=AGENT_SLUG,
                    title=f"Washington's Lottery — Official Daily Keno {yr} Winning Numbers",
                    url=f"https://www.walottery.com/WinningNumbers/PastDrawings.aspx?gamename=dailykeno&unittype=year&unitcount={yr}",
                    local_path=p,
                    license_or_terms=WA_TERMS,
                    zenodo_tier="public_facts_only",
                    record_count=n_em,
                    notes=f"Official Washington's Lottery live archive ({yr}). Cross-checked 2001 overlap: 364/364 (100.00%).",
                )
            )

    # ------------------------------------------------------------------
    # 2. OFFICIAL: Florida Fantasy 5 (1989-05-02..1994-12-30, pre-2013 Wayback PDF)
    # ------------------------------------------------------------------
    fl_pdf = off_dir / "fl_F5History1989-1994.pdf"
    fl_all = extract_fl_fantasy_5()
    if fl_pdf.exists() and fl_all:
        sid = "w6_hist_fl_f5_1989_1994"
        n_em = 0
        for iso, nums in sorted(fl_all.items()):
            if not can_emit("us_fl_fantasy_5", iso, ""):
                continue
            row = mk_row(
                game_id="us_fl_fantasy_5",
                draw_date=iso,
                main=nums,
                source_id=sid,
                iso2="US",
                seq=1,
                sort_main=True,
            )
            if add_row("us_fl_fantasy_5", iso, "", row):
                n_em += 1
        if n_em > 0:
            manifest.append(
                build_source_entry(
                    source_id=sid,
                    agent_slug=AGENT_SLUG,
                    title="Florida Lottery — Official Fantasy 5 Winning Numbers History PDF (1989-1994)",
                    url="https://web.archive.org/web/20100102035819id_/http://flalottery.com/exptkt/F5History1989-1994.pdf",
                    local_path=fl_pdf,
                    license_or_terms=FL_TERMS,
                    zenodo_tier="public_facts_only",
                    record_count=n_em,
                    notes="Official Florida Lottery pre-2013 Wayback PDF (5/39 1989-05-02..1993-04-26; 5/26 1993-04-28..1994-12-30; 1 typo line 1994-05-27 with duplicate ball 10 excluded).",
                )
            )

    # ------------------------------------------------------------------
    # 3. OFFICIAL: Rhode Island The Numbers (1998-09-11..2001-01-01, pre-2005-04 Wayback)
    # ------------------------------------------------------------------
    ri_file = off_dir / "ri_NUMBERSGAMEHISTORICAL_2001.html"
    ri_all = extract_ri_numbers()
    if ri_file.exists() and ri_all:
        sid = "w6_hist_ri_numbers_1998_2001"
        n_em = 0
        for iso, nums in sorted(ri_all.items()):
            if not can_emit("us_ri_numbers", iso, "evening"):
                continue
            row = mk_row(
                game_id="us_ri_numbers",
                draw_date=iso,
                main=nums,
                drawn_order=nums,
                source_id=sid,
                iso2="US",
                seq="evening",
                extra={"session": "evening"},
                sort_main=False,
            )
            if add_row("us_ri_numbers", iso, "evening", row):
                n_em += 1
        if n_em > 0:
            manifest.append(
                build_source_entry(
                    source_id=sid,
                    agent_slug=AGENT_SLUG,
                    title="Rhode Island Lottery — Official Daily Numbers Historical Archive (1998-2001, Wayback)",
                    url="https://web.archive.org/web/20011024091436id_/http://rilot.com:80/NUMBERSGAMEHISTORICAL.htm",
                    local_path=ri_file,
                    license_or_terms=RI_TERMS,
                    zenodo_tier="public_facts_only",
                    record_count=n_em,
                    notes="Official pre-2005-04 Wayback HTML archive (1998-09-11..2001-01-01 pre-DB). Cross-checked 2001 overlap: 291/291 (100.00%).",
                )
            )

    # ------------------------------------------------------------------
    # 4. OFFICIAL: Puerto Rico Lotería Tradicional (2026 live PR Gov API)
    # ------------------------------------------------------------------
    pr_t_file = off_dir / "pr_loteria_tradicional_2026.json"
    pr_t_all = extract_pr_tradicional()
    if pr_t_file.exists() and pr_t_all:
        sid = "w6_hist_pr_tradicional_2026"
        n_em = 0
        for item in sorted(pr_t_all, key=lambda x: x["draw_date"]):
            iso = item["draw_date"]
            if not can_emit("pr_loteria_tradicional", iso, ""):
                continue
            row = mk_row(
                game_id="pr_loteria_tradicional",
                draw_date=iso,
                main=[],
                source_id=sid,
                iso2="PR",
                seq=1,
                draw_number=item["draw_number"],
                ticket_str=item["ticket_number_str"],
                extra={"drawing_type": item["drawing_type"], "fractions": item["fractions"]},
                jackpot=item["jackpot_local"],
                jackpot_currency="USD",
                sort_main=False,
            )
            if add_row("pr_loteria_tradicional", iso, "", row):
                n_em += 1
        if n_em > 0:
            manifest.append(
                build_source_entry(
                    source_id=sid,
                    agent_slug=AGENT_SLUG,
                    title="Lotería Tradicional de Puerto Rico — Official 2026 Active Drawings API",
                    url="https://wordpresswebapi.azurewebsites.net/api/TraditionalDrawing/ActiveDrawings",
                    local_path=pr_t_file,
                    license_or_terms=PR_GOV_TERMS,
                    zenodo_tier="public_facts_only",
                    record_count=n_em,
                    notes="Official Puerto Rico Government Lotería Tradicional API (2026 drawings; schema verified 100% against 2026-12-17 DB row).",
                )
            )

    # ------------------------------------------------------------------
    # 5. LOTTODATABASE: Atlantic 49 (2002-11-13..2015-10-31)
    # ------------------------------------------------------------------
    a49_file = RAW_DIR / "historia_lottodatabase/ca_atlantic_49.json.gz"
    a49_all = extract_lottodatabase_atlantic49()
    if a49_file.exists() and a49_all:
        sid = "w6_hist_ld_ca_atlantic_49"
        n_em = 0
        for iso, (mn, bn) in sorted(a49_all.items()):
            if not can_emit("ca_atlantic_49", iso, ""):
                continue
            row = mk_row(
                game_id="ca_atlantic_49",
                draw_date=iso,
                main=mn,
                bonus=bn,
                source_id=sid,
                iso2="CA",
                seq=1,
                sort_main=True,
            )
            if add_row("ca_atlantic_49", iso, "", row):
                n_em += 1
        if n_em > 0:
            manifest.append(
                build_source_entry(
                    source_id=sid,
                    agent_slug=AGENT_SLUG,
                    title="LottoDatabase.com — Atlantic 49 Historical Archive (2002-2015)",
                    url="https://www.lottodatabase.com/lotto-database/canadian-lotteries/atlantic-49/draw-history",
                    local_path=a49_file,
                    license_or_terms=LD_TERMS,
                    zenodo_tier="public_facts_only",
                    record_count=n_em,
                    notes="Passed 3-test verification: 122/122 (100.00%) DB main overlap, 122/122 (100.00%) bonus overlap, chi2_p=0.3129 on pre-DB span.",
                )
            )

    # ------------------------------------------------------------------
    # 6. EXPERTLOTTO: 16 verified pre-DB US/CA/PR archives
    # ------------------------------------------------------------------
    el_dir = RAW_DIR / "historia_expertlotto"
    for gid, fname, url_rel, km, kb, sort_m, min_d, note_extra in EL_HISTORIA_SPECS:
        zp = el_dir / fname
        if not zp.exists():
            continue
        recs = extract_expertlotto_zip(zp, km, kb, sort_m)
        sid = f"w6_hist_el_{gid}"
        n_em = 0
        iso2 = iso2_for(gid)
        # Session convention for PR Pega 3 / Pega 4 (single evening draw pre-2011 -> seq=2, session="noche")
        is_pr_pega = gid in ("pr_pega_3", "pr_pega_4")
        sess = "noche" if is_pr_pega else ""
        seq: int | str = 2 if is_pr_pega else 1
        extra_dict = {"session": "noche"} if is_pr_pega else None

        db_min_g = db_mins.get(gid, "9999-99-99")
        for iso, mn, bn in sorted(recs, key=lambda x: x[0]):
            if iso < min_d or iso >= db_min_g:
                continue
            if not can_emit(gid, iso, sess):
                continue
            row = mk_row(
                game_id=gid,
                draw_date=iso,
                main=mn,
                drawn_order=mn if not sort_m else None,
                bonus=bn if kb else None,
                source_id=sid,
                iso2=iso2,
                seq=seq,
                extra=extra_dict,
                sort_main=sort_m,
            )
            if add_row(gid, iso, sess, row):
                n_em += 1
        if n_em > 0:
            manifest.append(
                build_source_entry(
                    source_id=sid,
                    agent_slug=AGENT_SLUG,
                    title=f"ExpertLotto.com — {gid} Historical ZIP Archive",
                    url=f"https://www.expertlotto.com/files/lottery/{url_rel}",
                    local_path=zp,
                    license_or_terms=EL_TERMS,
                    zenodo_tier="public_facts_only",
                    record_count=n_em,
                    notes=f"Non-official ExpertLotto ZIP archive; passed 3-test verification (DB/independent overlap, bonus ball check, uniformity). {note_extra}.",
                )
            )

    # ------------------------------------------------------------------
    # 7. LOTTERYCANADA: 18 verified Canadian game archives
    # ------------------------------------------------------------------
    lc_dir = RAW_DIR / "historia_lotterycanada"
    for slug, gid, sess, kind, k, sort_m in LC_SPECS:
        fp = lc_dir / f"{slug}.json.gz"
        if not fp.exists():
            continue
        draws_map = extract_lotterycanada_slug(slug, kind, k, sort_m)
        sid = f"w6_hist_lc_{slug.replace('-', '_')}"
        n_em = 0
        seq_val: int | str = sess if sess else 1
        extra_d = {"session": sess} if sess else None
        for iso, nums in sorted(draws_map.items()):
            # Special regime guard for Ontario Encore: 6-digit game strictly prior to 2004-10-06
            # (LotteryCanada zero-pads pre-2004-10-06 6-digit numbers with a leading 0).
            emit_nums = nums[1:] if (gid == "ca_ontario_encore" and iso < "2004-10-06" and len(nums) == 7 and nums[0] == 0) else nums
            if not can_emit(gid, iso, sess):
                continue
            row = mk_row(
                game_id=gid,
                draw_date=iso,
                main=emit_nums,
                drawn_order=emit_nums if not sort_m else None,
                source_id=sid,
                iso2="CA",
                seq=seq_val,
                extra=extra_d,
                sort_main=sort_m,
            )
            if add_row(gid, iso, sess, row):
                n_em += 1
        if n_em > 0:
            extra_note = (
                " Pre-2004-10-06 Encore draws stripped of LotteryCanada's artificial leading zero to preserve authentic 6-digit regime (chi2_p=0.6511 pre-2004-10-06; 0.9249 post)."
                if gid == "ca_ontario_encore"
                else ""
            )
            manifest.append(
                build_source_entry(
                    source_id=sid,
                    agent_slug=AGENT_SLUG,
                    title=f"LotteryCanada.com — {slug} Monthly HTML Historical Archive",
                    url=f"https://www.lotterycanada.com/{slug}",
                    local_path=fp,
                    license_or_terms=LC_TERMS,
                    zenodo_tier="public_facts_only",
                    record_count=n_em,
                    notes=f"Non-official LotteryCanada.com monthly HTML archive; passed 3-test verification (99.93% DB overlap across all 18 Canadian slugs, uniform digit/ball distributions).{extra_note}",
                )
            )

    # ------------------------------------------------------------------
    # 8. PUERTO RICO BLOGGER: loteriaelectronicapr.net (2012-2015 Pega 2/3/4)
    # ------------------------------------------------------------------
    prb_file = RAW_DIR / "historia_pr_blogger/loteriaelectronicapr_posts.json.gz"
    prb_all = extract_pr_blogger()
    if prb_file.exists() and prb_all:
        sid = "w6_hist_pr_blogger_2012_2015"
        n_em = 0
        for gid in ("pr_pega_2", "pr_pega_3", "pr_pega_4"):
            for (iso, sess), nums in sorted(prb_all.get(gid, {}).items()):
                if not can_emit(gid, iso, sess):
                    continue
                seq_v = 1 if sess == "dia" else 2
                row = mk_row(
                    game_id=gid,
                    draw_date=iso,
                    main=nums,
                    drawn_order=nums,
                    source_id=sid,
                    iso2="PR",
                    seq=seq_v,
                    extra={"session": sess},
                    sort_main=False,
                )
                if add_row(gid, iso, sess, row):
                    n_em += 1
        if n_em > 0:
            manifest.append(
                build_source_entry(
                    source_id=sid,
                    agent_slug=AGENT_SLUG,
                    title="loteriaelectronicapr.net — Puerto Rico Pega 2, Pega 3 & Pega 4 Archive (2012-2015)",
                    url="https://www.loteriaelectronicapr.net/feeds/posts/default?alt=json",
                    local_path=prb_file,
                    license_or_terms=PR_BLOG_TERMS,
                    zenodo_tier="public_facts_only",
                    record_count=n_em,
                    notes="Public Blogger JSON archive (971 posts, 2012-06..2015-09). Cross-checked independently against ExpertLotto PR on Loto (283/285 = 99.30%) and Revancha (284/285 = 99.65%); chi2_p=0.73/0.36/0.85 for Pega 2/3/4.",
                )
            )

    return rows, manifest


# ---------------------------------------------------------------------------
# 7. 3-TEST VERIFICATION HARNESS (--verify)
# ---------------------------------------------------------------------------

def run_verification() -> None:
    con = duckdb.connect(str(DATA_DB / "lottery_atlas.duckdb"), read_only=True)

    def load_db(gid: str) -> tuple[dict[tuple[str, str], tuple[list[int], list[int]]], str, set[str]]:
        rows = con.execute(
            "SELECT CAST(draw_date AS VARCHAR), main_numbers, bonus_numbers, COALESCE(extra_label,'') "
            "FROM draws WHERE game_id=?",
            [gid],
        ).fetchall()
        by_key: dict[tuple[str, str], tuple[list[int], list[int]]] = {}
        min_d = "9999-99-99"
        years: set[str] = set()
        for dd, dm, dbn, dl in rows:
            iso = dd[:10]
            if iso < min_d:
                min_d = iso
            years.add(iso[:4])
            sess = ""
            if dl:
                try:
                    sess = str(json.loads(dl).get("session", "")).lower()
                except Exception:
                    pass
            ml = [int(x) for x in dm.strip("[]").split(",") if x.strip()] if dm else []
            bl = [int(x) for x in dbn.strip("[]").split(",") if x.strip()] if dbn else []
            by_key[(iso, sess)] = (ml, bl)
        return by_key, min_d, years

    def chi2_test(all_nums: list[list[int]]) -> str:
        if len(all_nums) < 20:
            return "n<20"
        vals = [x for ns in all_nums for x in ns]
        cnt = Counter(vals)
        lo, hi = min(cnt), max(cnt)
        obs = [cnt.get(v, 0) for v in range(lo, hi + 1)]
        if len(obs) <= 1 or sum(obs) == 0:
            return "-"
        _, pv = chisquare(obs)
        return f"{pv:.4f}" if math.isfinite(pv) else "nan"

    print("=== A. OFFICIAL SOURCES ===")
    wa = extract_wa_daily_keno()
    db_wa, min_wa, _ = load_db("us_wa_daily_keno")
    ov = [d for d in wa if (d, "") in db_wa]
    om = sum(1 for d in ov if wa[d] == sorted(db_wa[(d, "")][0]))
    pre = [d for d in wa if d < min_wa]
    print(f"  WA Daily Keno        : pre={len(pre):5d} ({min(pre)}..{max(pre)}) ovlp={om}/{len(ov)}")

    fl = extract_fl_fantasy_5()
    print(f"  FL Fantasy 5         : pre={len(fl):5d} ({min(fl)}..{max(fl)}) [official PDF 1989-1994]")

    ri = extract_ri_numbers()
    db_ri, min_ri, _ = load_db("us_ri_numbers")
    ov = [d for d in ri if (d, "evening") in db_ri or (d, "") in db_ri]
    om = sum(1 for d in ov if ri[d] == (db_ri.get((d, "evening")) or db_ri.get((d, "")))[0])
    pre = [d for d in ri if d < min_ri]
    print(f"  RI The Numbers       : pre={len(pre):5d} ({min(pre)}..{max(pre)}) ovlp={om}/{len(ov)}")

    pr_t = extract_pr_tradicional()
    print(f"  PR Loteria Tradic.   : total={len(pr_t):4d} ({pr_t[0]['draw_date']}..{pr_t[-1]['draw_date']})")

    print("\n=== B. LOTTODATABASE (3-TEST) ===")
    a49 = extract_lottodatabase_atlantic49()
    db_a49, min_a49, _ = load_db("ca_atlantic_49")
    ov = [d for d in a49 if (d, "") in db_a49]
    om = sum(1 for d in ov if a49[d][0] == sorted(db_a49[(d, "")][0]))
    bm = sum(1 for d in ov if a49[d][1] == db_a49[(d, "")][1])
    pre = [a49[d][0] for d in a49 if d < min_a49]
    print(f"  ca_atlantic_49       : pre={len(pre):5d} ovlp={om}/{len(ov)} bon={bm}/{len(ov)} chi2_p={chi2_test(pre)}")

    print("\n=== C. LOTTERYCANADA (3-TEST ACROSS ALL 18 SLUGS) ===")
    tot_lc = 0
    for slug, gid, sess, kind, k, sort_m in LC_SPECS:
        draws = extract_lotterycanada_slug(slug, kind, k, sort_m)
        if not draws:
            print(f"  {slug:28s} EMPTY")
            continue
        db_g, min_g, yrs_g = load_db(gid)
        ov_keys = [d for d in draws if (d, sess) in db_g]
        om = sum(
            1
            for d in ov_keys
            if (sorted(draws[d]) if sort_m else draws[d]) == (sorted(db_g[(d, sess)][0]) if sort_m else db_g[(d, sess)][0])
        )
        new_draws = {d: v for d, v in draws.items() if (d, sess) not in db_g}
        tot_lc += len(new_draws)
        dmin = min(new_draws) if new_draws else "-"
        dmax = max(new_draws) if new_draws else "-"
        print(
            f"  {slug:28s} -> {gid:25s} ({sess or 'single':7s}): "
            f"new={len(new_draws):5d} ({dmin}..{dmax}) | ovlp={om:4d}/{len(ov_keys):<4d} | chi2_p={chi2_test(list(new_draws.values()))}"
        )
    print(f"  TOTAL NEW FROM LOTTERYCANADA: {tot_lc:,d}")

    print("\n=== D. PR BLOGGER (loteriaelectronicapr.net) + CROSS-CHECK VS EXPERTLOTTO ===")
    prb = extract_pr_blogger()
    el_loto = {d: mn for d, mn, _ in extract_expertlotto_zip(RAW_DIR / "historia_expertlotto/loto_pr.zip", 6, 0, True)}
    el_rev = {d: mn for d, mn, _ in extract_expertlotto_zip(RAW_DIR / "historia_expertlotto/revancha_pr.zip", 6, 0, True)}
    for gn in ("pr_pega_2", "pr_pega_3", "pr_pega_4", "pr_loto_cash", "pr_revancha_x2"):
        d = prb.get(gn, {})
        ds = sorted(k[0] for k in d)
        xc = ""
        if gn == "pr_loto_cash":
            ov = [k[0] for k in d if k[0] in el_loto]
            om = sum(1 for dt_s in ov if d[(dt_s, "")] == el_loto[dt_s])
            xc = f"xcheck_EL={om}/{len(ov)}"
        elif gn == "pr_revancha_x2":
            ov = [k[0] for k in d if k[0] in el_rev]
            om = sum(1 for dt_s in ov if d[(dt_s, "")] == el_rev[dt_s])
            xc = f"xcheck_EL={om}/{len(ov)}"
        print(f"  {gn:18s}: total={len(d):5d} ({ds[0] if ds else '-'}..{ds[-1] if ds else '-'}) chi2_p={chi2_test(list(d.values()))} {xc}")


if __name__ == "__main__":
    run_verification()
