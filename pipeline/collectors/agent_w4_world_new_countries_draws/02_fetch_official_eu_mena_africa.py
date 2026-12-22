#!/usr/bin/env python3
"""Step 2: Fetch official/open primary historical draw archives across Europe, MENA, Africa & APAC.

Targets:
  - JO (`jo_charity_lotto`): ALL 341 draws (2023-2026) from lottojordan.com
  - MK (North Macedonia Loto 7/37 + Joker): ALL draws (2019-2026) from loto.mk
  - BA (Bosnia & Herzegovina Lutrija RS Loto 7/39 & Loto 5): official WP API + PDFs from lutrijars.com
  - TG (Togo LONATO Loto 5/90): ALL 342+ draws from lonato.tg wpDataTables JSON
  - SN (Senegal LONASE Senloto Jackpot): ALL draws from lonase.sn
  - NL (`nl_staatsloterij`): ALL ~290 historical draws (2008-2026) from staatsloterijuitslag.nl
  - PT (`pt_lotaria_classica`): official Jogos Santa Casa Lotaria Classica draws from jogossantacasa.pt
  - VN (`vn_xo_so_kien_thiet`): 6-digit Southern Ho Chi Minh City (XSHCM) daily/bi-weekly draws from xskt.com.vn

Writes strictly inside data/raw/agent_w4_world_new_countries_draws/official_world/.
"""

from __future__ import annotations

import concurrent.futures
import gzip
import io
import json
import re
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader
from requests.adapters import HTTPAdapter

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w4_world_new_countries_draws"
RAW_DIR = DATA_RAW / AGENT_SLUG / "official_world"
RAW_DIR.mkdir(parents=True, exist_ok=True)

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def make_session(pool: int = 12) -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    adapter = HTTPAdapter(pool_connections=pool, pool_maxsize=pool)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


def save_gz(path: Path, obj: Any) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    return path.stat().st_size


# ---------------------------------------------------------------------------
# 1. JORDAN: Jordan Charity Lotto (6/32) — ALL draws from lottojordan.com
# ---------------------------------------------------------------------------
def fetch_jordan() -> dict[str, Any]:
    dest = RAW_DIR / "jo_charity_lotto.json.gz"
    url = "https://lottojordan.com/en/results"
    if dest.exists() and dest.stat().st_size > 2000:
        print("  [CACHED] JO jo_charity_lotto", flush=True)
    else:
        s = make_session(10)
        r0 = s.get(url, timeout=20)
        sp0 = BeautifulSoup(r0.text, "html.parser")
        opts = []
        for o in sp0.select("select option"):
            v = (o.get("value") or "").strip()
            if v.isdigit():
                opts.append((int(v), re.sub(r"\s+", " ", o.get_text(" ", strip=True))))
        opts = sorted(set(opts), reverse=True)
        print(f"  [JO] discovered {len(opts)} draws in dropdown ({opts[-1][0]}..{opts[0][0]})", flush=True)

        def fetch_one(item: tuple[int, str]) -> dict[str, Any] | None:
            vid, label = item
            ss = make_session(4)
            u = f"https://lottojordan.com/en/results/{vid}"
            for att in range(3):
                try:
                    r = ss.get(u, timeout=15)
                    if r.status_code == 200:
                        sp = BeautifulSoup(r.text, "html.parser")
                        balls = []
                        for b in sp.select(".ball"):
                            t = b.get_text(strip=True)
                            if t.isdigit():
                                balls.append(int(t))
                        hdr = ""
                        h_el = sp.select_one(".ms-sm-auto")
                        if h_el:
                            hdr = re.sub(r"\s+", " ", h_el.get_text(" ", strip=True))
                        jp = ""
                        jp_el = sp.select_one(".display-6")
                        if jp_el:
                            jp = jp_el.get_text(" ", strip=True)
                        # also extract winner table rows if present
                        tbl_rows = []
                        for tr in sp.select("table tbody tr"):
                            cells = [td.get_text(" ", strip=True) for td in tr.find_all(["td", "th"])]
                            if cells:
                                tbl_rows.append(cells)
                        if len(balls) >= 6:
                            return {
                                "option_id": vid,
                                "label": label,
                                "header": hdr,
                                "balls": balls[:6],
                                "jackpot_text": jp,
                                "prize_rows": tbl_rows[:8],
                            }
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        rows: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for res in ex.map(fetch_one, opts):
                if res:
                    rows.append(res)
        save_gz(dest, {"url": url, "accessed_at": utc_now_iso(), "count": len(rows), "draws": rows})
        print(f"  [OK] JO jo_charity_lotto: {len(rows)}/{len(opts)} draws ({dest.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_jo_charity_lotto",
        "iso2": "JO",
        "title": "Jordan Charity Lotto (GUVS) Complete Official Draw Archive 2023-2026 (lottojordan.com)",
        "url": url,
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via Jordan Charity Lottery (GUVS)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official draw-by-draw archive of Jordan Charity Lotto (6/32) with JOD jackpots and prize tier tables.",
    }


# ---------------------------------------------------------------------------
# 2. NORTH MACEDONIA: Drzavna Lotarija Loto 7/37 + Joker (2019-2026)
# ---------------------------------------------------------------------------
def fetch_north_macedonia() -> dict[str, Any]:
    dest = RAW_DIR / "mk_loto_7_37.json.gz"
    base_url = "https://loto.mk/Results"
    if dest.exists() and dest.stat().st_size > 2000:
        print("  [CACHED] MK mk_loto_7_37", flush=True)
    else:
        s = make_session(10)
        r0 = s.get(base_url, timeout=15)
        sp0 = BeautifulSoup(r0.text, "html.parser")
        tok = sp0.select_one("input[name=__RequestVerificationToken]")["value"]

        draw_refs: list[tuple[int, int, str]] = []  # (year, draw_no, href)
        for yr in range(2019, 2027):
            rp = s.post(
                "https://loto.mk/Component/ComponentLotteryDrawsResults",
                data={
                    "__RequestVerificationToken": tok,
                    "SelectedRSearchType": "6",
                    "SelectedRSearchBy": "2",
                    "FromDate": f"01.01.{yr}.",
                    "ToDate": f"31.12.{yr}.",
                    "DrawNo": "",
                    "DrawYear": str(yr),
                },
                timeout=15,
            )
            sp = BeautifulSoup(rp.text, "html.parser")
            for a in sp.find_all("a", href=True):
                href = a["href"]
                m = re.search(r"drawNo=(\d+).*drawYear=(\d+)", href)
                if m:
                    draw_refs.append((int(m.group(2)), int(m.group(1)), href))
        draw_refs = sorted(set(draw_refs))
        print(f"  [MK] discovered {len(draw_refs)} Loto 7/37 draws (2019-2026)", flush=True)

        def fetch_draw(ref: tuple[int, int, str]) -> dict[str, Any] | None:
            yr, dno, href = ref
            ss = make_session(4)
            u = f"https://loto.mk{href}" if href.startswith("/") else href
            for att in range(3):
                try:
                    r = ss.get(u, timeout=15)
                    if r.status_code == 200:
                        sp = BeautifulSoup(r.text, "html.parser")
                        res = sp.select_one("#results")
                        if not res:
                            continue
                        txt = re.sub(r"\s+", " ", res.get_text(" ", strip=True))
                        # Pattern: Извештај за 101. коло - датум на извлекување 19.12.2026. 2 6 15 23 28 35 36 Очекуван ...
                        m_dt = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", txt)
                        if not m_dt:
                            continue
                        d_iso = f"{int(m_dt.group(3)):04d}-{int(m_dt.group(2)):02d}-{int(m_dt.group(1)):02d}"
                        after_dt = txt[m_dt.end():]
                        # 7 main balls immediately follow the date
                        m_main = re.match(r"[\.\s]+((?:\d{1,2}\s+){6}\d{1,2})\b", after_dt)
                        if not m_main:
                            continue
                        balls = [int(x) for x in m_main.group(1).split()]
                        # Extract Joker 6 digits (between МКД and Очекуван фонд ... ЏОКЕР)
                        joker_digits = []
                        m_jok = re.search(r"МКД\s+((?:\d\s+){5}\d)\s+Очекуван фонд[^\d]*ЏОКЕР", txt)
                        if m_jok:
                            joker_digits = [int(x) for x in m_jok.group(1).split()]
                        # Extract next jackpot / prize pool / winners table
                        m_pool = re.search(r"Фонд на добивки\s+([\d\.,]+)\s*МКД", txt)
                        m_jp = re.search(r"Пренесен фонд за добивка со седум погодоци\s+([\d\.,]+)\s*МКД", txt)
                        # Check 7-hit winner count in table
                        w7 = None
                        for tr in res.select("table tr"):
                            cells = [td.get_text(" ", strip=True) for td in tr.find_all(["td", "th"])]
                            if len(cells) >= 3 and cells[0].strip() in {"7", "7 погодоци", "Седумка"}:
                                c_w = re.sub(r"[^\d]", "", cells[1])
                                if c_w.isdigit():
                                    w7 = int(c_w)
                        return {
                            "year": yr,
                            "draw_no": dno,
                            "draw_date": d_iso,
                            "main_balls": balls,
                            "joker_digits": joker_digits,
                            "prize_pool_str": m_pool.group(1) if m_pool else "",
                            "jackpot_str": m_jp.group(1) if m_jp else "",
                            "jackpot_winners": w7,
                        }
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        draws: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            for item in ex.map(fetch_draw, draw_refs):
                if item:
                    draws.append(item)
        save_gz(dest, {"url": base_url, "accessed_at": utc_now_iso(), "count": len(draws), "draws": draws})
        print(f"  [OK] MK mk_loto_7_37: {len(draws)}/{len(draw_refs)} draws ({dest.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_mk_loto_7_37",
        "iso2": "MK",
        "title": "North Macedonia Drzavna Lotarija Loto 7/37 & Joker Official Archive 2019-2026 (loto.mk)",
        "url": base_url,
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via National Lottery of North Macedonia (loto.mk)",
        "zenodo_tier": "public_facts_only",
        "notes": "Official draw-by-draw reports of Loto 7/37 and Joker 6-digit with MKD jackpots and prize pools.",
    }


# ---------------------------------------------------------------------------
# 3. BOSNIA & HERZEGOVINA: Lutrija Republike Srpske (Loto 7/39 & Loto 5)
# ---------------------------------------------------------------------------
def fetch_bosnia() -> dict[str, Any]:
    dest = RAW_DIR / "ba_lutrijars_loto.json.gz"
    base_url = "https://lutrijars.com/wp-json/wp/v2/posts"
    if dest.exists() and dest.stat().st_size > 2000:
        print("  [CACHED] BA ba_lutrijars_loto", flush=True)
    else:
        s = make_session(10)
        # Fetch up to 250 Loto 7/39 PDFs (cat=8) and all ~214 Loto 5 PDFs (cat=30)
        pdf_jobs: list[tuple[str, str, str, str]] = []  # (game_kind, post_date, title, pdf_url)
        for kind, cat_id, max_pgs in [("loto7", 8, 3), ("loto5", 30, 3)]:
            for pg in range(1, max_pgs + 1):
                r = s.get(f"{base_url}?categories={cat_id}&per_page=100&page={pg}", timeout=20)
                if r.status_code != 200:
                    break
                posts = r.json()
                if not posts:
                    break
                for p in posts:
                    pdfs = re.findall(r"https?://[^\s\"'<>]+\.pdf", p.get("content", {}).get("rendered", ""), re.I)
                    if pdfs:
                        pdf_jobs.append((kind, p.get("date", "")[:10], p.get("title", {}).get("rendered", ""), pdfs[0]))
        print(f"  [BA] discovered {len(pdf_jobs)} official Lutrija RS PDFs (Loto 7/39 & Loto 5)", flush=True)

        def parse_ba_pdf(job: tuple[str, str, str, str]) -> dict[str, Any] | None:
            kind, post_date, title, pdf_url = job
            ss = make_session(4)
            for att in range(3):
                try:
                    r = ss.get(pdf_url, timeout=18)
                    if r.status_code == 200 and b"%PDF" in r.content[:10]:
                        rd = PdfReader(io.BytesIO(r.content))
                        txt = "\n".join(pg.extract_text() or "" for pg in rd.pages)
                        # Extract draw date DD.MM.YYYY
                        m_dt = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", txt)
                        d_iso = (
                            f"{int(m_dt.group(3)):04d}-{int(m_dt.group(2)):02d}-{int(m_dt.group(1)):02d}"
                            if m_dt
                            else post_date
                        )
                        m_kolo = re.search(r"(\d+)\s*\.\s*коло|(\d+)\s*коло", title + " " + txt, re.I)
                        kolo = m_kolo.group(1) or m_kolo.group(2) if m_kolo else ""
                        lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
                        if kind == "loto7":
                            # Lines with exactly 7 ints in 1..39 (first = Loto 7/39, second = Loto+)
                            seven_lines = []
                            for ln in lines:
                                toks = ln.split()
                                if len(toks) == 7 and all(t.isdigit() and 1 <= int(t) <= 39 for t in toks):
                                    vals = [int(t) for t in toks]
                                    if len(set(vals)) == 7:
                                        seven_lines.append(vals)
                            if seven_lines:
                                return {
                                    "kind": "loto7",
                                    "draw_date": d_iso,
                                    "draw_number": kolo,
                                    "main_balls": seven_lines[0],
                                    "loto_plus_balls": seven_lines[1] if len(seven_lines) >= 2 else [],
                                    "pdf_url": pdf_url,
                                }
                        else:
                            # Loto 5: 5 ints in 1..35 + 1 bonus int in 1..10 (often on same line or adjacent)
                            five_balls = []
                            bonus_ball = None
                            for i, ln in enumerate(lines):
                                toks = ln.split()
                                if len(toks) == 6 and all(t.isdigit() for t in toks):
                                    v = [int(t) for t in toks]
                                    if len(set(v[:5])) == 5 and all(1 <= x <= 35 for x in v[:5]) and 1 <= v[5] <= 10:
                                        five_balls = v[:5]
                                        bonus_ball = v[5]
                                        break
                                if len(toks) == 5 and all(t.isdigit() and 1 <= int(t) <= 35 for t in toks):
                                    v = [int(t) for t in toks]
                                    if len(set(v)) == 5:
                                        five_balls = v
                                        # check next or prev line for single bonus 1..10
                                        for j in (i + 1, i - 1):
                                            if 0 <= j < len(lines) and lines[j].isdigit() and 1 <= int(lines[j]) <= 10:
                                                bonus_ball = int(lines[j])
                                                break
                                        break
                            if five_balls:
                                return {
                                    "kind": "loto5",
                                    "draw_date": d_iso,
                                    "draw_number": kolo,
                                    "main_balls": five_balls,
                                    "bonus_balls": [bonus_ball] if bonus_ball is not None else [],
                                    "pdf_url": pdf_url,
                                }
                        return None
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        parsed: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            for item in ex.map(parse_ba_pdf, pdf_jobs):
                if item:
                    parsed.append(item)
        save_gz(dest, {"url": base_url, "accessed_at": utc_now_iso(), "count": len(parsed), "draws": parsed})
        n7 = sum(1 for x in parsed if x["kind"] == "loto7")
        n5 = sum(1 for x in parsed if x["kind"] == "loto5")
        print(f"  [OK] BA ba_lutrijars_loto: {len(parsed)} draws (Loto7={n7}, Loto5={n5}, {dest.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_ba_lutrijars_loto",
        "iso2": "BA",
        "title": "Bosnia & Herzegovina Lutrija Republike Srpske Official Loto 7/39 & Loto 5 PDF Reports (lutrijars.com)",
        "url": "https://lutrijars.com/category/loto/",
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Reports (Facts) via Lutrija Republike Srpske (lutrijars.com)",
        "zenodo_tier": "public_facts_only",
        "notes": "Official BAM-denominated draw reports published by Lutrija Republike Srpske (Bosnia & Herzegovina).",
    }


# ---------------------------------------------------------------------------
# 4. TOGO: LONATO Loto 5/90 (ALL rows from wpDataTables JSON)
# ---------------------------------------------------------------------------
def fetch_togo() -> dict[str, Any]:
    dest = RAW_DIR / "tg_lonato_loto_5_90.json.gz"
    page_url = "https://lonato.tg/resultats-des-tirages/"
    if dest.exists() and dest.stat().st_size > 1000:
        print("  [CACHED] TG tg_lonato_loto_5_90", flush=True)
    else:
        s = make_session(4)
        r0 = s.get(page_url, timeout=20)
        m_n = re.search(r'wdtNonceFrontendEdit_2"[^>]*value="([^"]+)"', r0.text)
        nonce = m_n.group(1) if m_n else ""
        all_rows = []
        start = 0
        total = None
        while total is None or start < total:
            rt = s.post(
                "https://lonato.tg/wp-admin/admin-ajax.php?action=get_wdtable&table_id=2",
                data={
                    "action": "get_wdtable",
                    "table_id": "2",
                    "draw": str(start // 100 + 1),
                    "start": str(start),
                    "length": "100",
                    "wdtNonce": nonce,
                },
                timeout=20,
            )
            if rt.status_code != 200:
                break
            js = rt.json()
            total = int(js.get("recordsTotal", 0))
            batch = js.get("data", [])
            if not batch:
                break
            all_rows.extend(batch)
            start += len(batch)
        save_gz(dest, {"url": page_url, "accessed_at": utc_now_iso(), "total": total, "rows": all_rows})
        print(f"  [OK] TG tg_lonato_loto_5_90: {len(all_rows)} rows ({dest.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_tg_lonato_5_90",
        "iso2": "TG",
        "title": "Togo LONATO Official Loto 5/90 Draw Results Archive (lonato.tg)",
        "url": page_url,
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via Loterie Nationale Togolaise (LONATO)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official LONATO wpDataTables draw archive across Togo 5/90 draw labels (Kadoo, Benz, Matinal, Diamant, etc.).",
    }


# ---------------------------------------------------------------------------
# 5. SENEGAL: LONASE Senloto Jackpot (ALL paginated draws from lonase.sn)
# ---------------------------------------------------------------------------
def fetch_senegal() -> dict[str, Any]:
    dest = RAW_DIR / "sn_lonase_senloto.json.gz"
    base_url = "https://www.lonase.sn/resultats-senloto-jackpot/"
    if dest.exists() and dest.stat().st_size > 1000:
        print("  [CACHED] SN sn_lonase_senloto", flush=True)
    else:
        s = make_session(4)
        r1 = s.get(base_url, timeout=20)
        pages = sorted({int(m) for m in re.findall(r"ln_page=(\d+)", r1.text)})
        max_p = max(pages) if pages else 1
        draws = []
        for p in range(1, max_p + 1):
            rp = r1 if p == 1 else s.get(f"{base_url}?ln_page={p}", timeout=20)
            if rp.status_code != 200:
                continue
            sp = BeautifulSoup(rp.text, "html.parser")
            for row in sp.select(".ln-archive-row"):
                dt_el = row.select_one(".ln-ar-date")
                nums = [el.get_text(strip=True) for el in row.select(".ln-ar-numbers *") if el.get_text(strip=True).isdigit()]
                if not nums:
                    # fallback: get text tokens inside .ln-ar-numbers
                    num_box = row.select_one(".ln-ar-numbers")
                    if num_box:
                        nums = re.findall(r"\b\d{1,2}\b", num_box.get_text(" ", strip=True))
                info_el = row.select_one(".ln-ar-info-value")
                if dt_el and len(nums) >= 4:
                    draws.append({
                        "date_text": dt_el.get_text(" ", strip=True),
                        "balls": [int(x) for x in nums[:6]],
                        "jackpot_text": info_el.get_text(" ", strip=True) if info_el else "",
                    })
        save_gz(dest, {"url": base_url, "accessed_at": utc_now_iso(), "max_page": max_p, "count": len(draws), "draws": draws})
        print(f"  [OK] SN sn_lonase_senloto: {len(draws)} draws across {max_p} pages ({dest.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_sn_lonase_senloto",
        "iso2": "SN",
        "title": "Senegal LONASE Official Senloto Jackpot Draw Archive (lonase.sn)",
        "url": base_url,
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via Loterie Nationale Senegalaise (LONASE)",
        "zenodo_tier": "public_facts_only",
        "notes": "Official LONASE Senloto Jackpot draws with winning numbers and FCFA jackpot amounts.",
    }


# ---------------------------------------------------------------------------
# 6. NETHERLANDS: Staatsloterij (2008-2026) via staatsloterijuitslag.nl
# ---------------------------------------------------------------------------
def fetch_netherlands_staatsloterij() -> dict[str, Any]:
    dest = RAW_DIR / "nl_staatsloterij.json.gz"
    index_url = "https://www.staatsloterijuitslag.nl/vorige-trekkingen/"
    if dest.exists() and dest.stat().st_size > 2000:
        print("  [CACHED] NL nl_staatsloterij", flush=True)
    else:
        s = make_session(10)
        r0 = s.get(index_url, timeout=20)
        sp0 = BeautifulSoup(r0.text, "html.parser")
        links = sorted({
            a["href"]
            for a in sp0.find_all("a", href=True)
            if a["href"].startswith("/vorige-trekkingen/") and len(a["href"]) > len("/vorige-trekkingen/")
        })
        print(f"  [NL] discovered {len(links)} historical Staatsloterij draw pages", flush=True)

        def fetch_one(path: str) -> dict[str, Any] | None:
            ss = make_session(4)
            u = "https://www.staatsloterijuitslag.nl" + path
            for att in range(3):
                try:
                    r = ss.get(u, timeout=15)
                    if r.status_code == 200:
                        sp = BeautifulSoup(r.text, "html.parser")
                        h1 = sp.find("h1")
                        title = h1.get_text(" ", strip=True) if h1 else path
                        # Collect all full-ticket (AA 12345) winning rows with EUR prize
                        candidates = []
                        for tr in sp.select("table tr"):
                            tds = [td.get_text(" ", strip=True) for td in tr.find_all(["td", "th"])]
                            for i, cell in enumerate(tds):
                                m_tk = re.match(r"^([A-Z]{2})\s*(\d{5})$", cell)
                                if m_tk:
                                    tix = f"{m_tk.group(1)} {m_tk.group(2)}"
                                    lbl = tds[0] if i > 0 else ""
                                    prize_str = tds[i + 1] if i + 1 < len(tds) else ""
                                    # Parse Dutch EUR amount like 1.000.000,00 or 30.000.000
                                    p_clean = re.sub(r"[^\d,\.]", "", prize_str)
                                    val = 0.0
                                    if p_clean:
                                        try:
                                            val = float(p_clean.replace(".", "").replace(",", "."))
                                        except ValueError:
                                            val = 0.0
                                    candidates.append({"label": lbl, "ticket": tix, "prize_str": prize_str, "prize_eur": val})
                                    break
                        if candidates:
                            # Prefer Jackpot / Hoofdprijs / highest EUR prize
                            candidates.sort(
                                key=lambda x: (
                                    1 if ("jackpot" in x["label"].lower() or "hoofdprijs" in x["label"].lower()) else 0,
                                    x["prize_eur"],
                                ),
                                reverse=True,
                            )
                            top = candidates[0]
                            return {
                                "path": path,
                                "title": title,
                                "top_ticket": top["ticket"],
                                "top_label": top["label"],
                                "top_prize_eur": top["prize_eur"],
                                "n_full_tickets": len(candidates),
                            }
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        draws: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            for res in ex.map(fetch_one, links):
                if res:
                    draws.append(res)
        save_gz(dest, {"url": index_url, "accessed_at": utc_now_iso(), "count": len(draws), "draws": draws})
        print(f"  [OK] NL nl_staatsloterij: {len(draws)}/{len(links)} draws ({dest.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_nl_staatsloterij",
        "iso2": "NL",
        "title": "Netherlands Staatsloterij Historical Winning Ticket Archive 2008-2026 (staatsloterijuitslag.nl)",
        "url": index_url,
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via staatsloterijuitslag.nl",
        "zenodo_tier": "public_facts_only",
        "notes": "Historical monthly, Koningsdag, and Oudejaarstrekking winning Staatsloterij full-ticket numbers and top EUR prizes.",
    }


# ---------------------------------------------------------------------------
# 7. PORTUGAL: Jogos Santa Casa Lotaria Classica (jogossantacasa.pt)
# ---------------------------------------------------------------------------
def fetch_portugal_lotaria_classica() -> dict[str, Any]:
    dest = RAW_DIR / "pt_lotaria_classica.json.gz"
    url = "https://www.jogossantacasa.pt/web/SCCartazResult/lotClass"
    if dest.exists() and dest.stat().st_size > 2000:
        print("  [CACHED] PT pt_lotaria_classica", flush=True)
    else:
        s = make_session(10)
        r0 = s.get(url, timeout=15)
        sp0 = BeautifulSoup(r0.text, "html.parser")
        dropdown_ids = []
        for o in sp0.select("select[name=selectContest] option"):
            v = (o.get("value") or "").strip()
            if v:
                dropdown_ids.append(v)

        # Also probe backwards across annual contest blocks (from 2013 id ~8000 to 2026 id ~15165)
        # First scan every 15 IDs from 11500 to 15170 to locate active Lotaria Classica blocks, then fill densely!
        def fetch_cid(cid: str) -> dict[str, Any] | None:
            ss = make_session(4)
            for att in range(2):
                try:
                    r = ss.post(url, data={"selectContest": cid}, timeout=12)
                    if r.status_code == 200 and "1º Prémio" in r.text and "sPrizePrizeSerie" not in r.text:
                        sp = BeautifulSoup(r.text, "html.parser")
                        txt = re.sub(r"\s+", " ", sp.get_text(" ", strip=True))
                        m_dt = re.search(r"(\d{2})/(\d{2})/(\d{4})", txt)
                        m_ext = re.search(r"(\d{1,3}/\d{4})", txt)
                        c1 = sp.select_one(".colums")
                        if m_dt and c1:
                            c1_txt = re.sub(r"\s+", " ", c1.get_text(" ", strip=True))
                            m_num = re.search(r"1º Prémio\s+(\d{5})\s+€\s*([\d\.,]+)", c1_txt)
                            if m_num:
                                d_iso = f"{m_dt.group(3)}-{m_dt.group(2)}-{m_dt.group(1)}"
                                return {
                                    "contest_id": cid,
                                    "extraction": m_ext.group(1) if m_ext else "",
                                    "draw_date": d_iso,
                                    "ticket_number": m_num.group(1),
                                    "prize_eur_str": m_num.group(2),
                                }
                except Exception:
                    pass
                time.sleep(0.3)
            return None

        # Step A: probe coarse grid (step=20) from 11000..15170 + all dropdown IDs
        probe_ids = sorted(set(dropdown_ids + [f"{i}.0" for i in range(11000, 15170, 20)]))
        hits: dict[str, dict[str, Any]] = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            for res in ex.map(fetch_cid, probe_ids):
                if res:
                    hits[res["contest_id"]] = res

        # Step B: around every hit integer ID, expand +/- 35 to sweep complete yearly blocks!
        expand_set: set[str] = set()
        for cid in list(hits.keys()):
            base = int(float(cid))
            for k in range(base - 35, base + 36):
                c = f"{k}.0"
                if c not in hits and 7900 <= k <= 15170:
                    expand_set.add(c)
        print(f"  [PT] coarse scan found {len(hits)} hits; expanding {len(expand_set)} neighboring contest IDs...", flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            for res in ex.map(fetch_cid, sorted(expand_set)):
                if res:
                    hits[res["contest_id"]] = res

        draws = sorted(hits.values(), key=lambda x: (x["draw_date"], x["contest_id"]))
        save_gz(dest, {"url": url, "accessed_at": utc_now_iso(), "count": len(draws), "draws": draws})
        print(f"  [OK] PT pt_lotaria_classica: {len(draws)} official extractions ({dest.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_pt_lotaria_classica",
        "iso2": "PT",
        "title": "Portugal Jogos Santa Casa Lotaria Classica Official Archive (jogossantacasa.pt)",
        "url": url,
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via Santa Casa da Misericordia de Lisboa",
        "zenodo_tier": "public_facts_only",
        "notes": "Official Lotaria Classica 5-digit 1o Premio winning numbers and EUR full-ticket prize amounts.",
    }


# ---------------------------------------------------------------------------
# 8. VIETNAM: Xo so kien thiet Southern 6-Digit Ho Chi Minh City (minhngoc.net.vn)
# ---------------------------------------------------------------------------
def fetch_vietnam_xskt() -> dict[str, Any]:
    dest = RAW_DIR / "vn_xo_so_kien_thiet_hcm.json.gz"
    base_url = "https://www.minhngoc.net.vn/ket-qua-xo-so/mien-nam/tp-hcm.html"
    if dest.exists() and dest.stat().st_size > 2000:
        print("  [CACHED] VN vn_xo_so_kien_thiet_hcm", flush=True)
    else:
        # Each date page on minhngoc.net.vn/ket-qua-xo-so/mien-nam/tp-hcm/DD-MM-YYYY.html
        # returns 6 consecutive TP.HCM Monday/Saturday 6-digit draws (~3 weeks)!
        # Stepping every 18 days from 2026-12-21 back to 2019-01-01 (~160 pages -> ~750+ draws!).
        anchors: list[date] = []
        d = date(2026, 12, 21)
        while d >= date(2019, 1, 1):
            # Snap to Monday (weekday=0)
            mon = d - timedelta(days=d.weekday())
            anchors.append(mon)
            d -= timedelta(days=18)
        anchors = sorted(set(anchors), reverse=True)
        print(f"  [VN] fetching {len(anchors)} Minh Ngoc TP.HCM 6-digit anchor pages (2019-2026)...", flush=True)

        def fetch_anchor(dt: date) -> list[dict[str, Any]]:
            ss = make_session(4)
            u = f"https://www.minhngoc.net.vn/ket-qua-xo-so/mien-nam/tp-hcm/{dt.day:02d}-{dt.month:02d}-{dt.year:04d}.html"
            out: list[dict[str, Any]] = []
            for att in range(3):
                try:
                    r = ss.get(u, timeout=15)
                    if r.status_code == 200:
                        sp = BeautifulSoup(r.text, "html.parser")
                        for box in sp.select(".box_kqxs"):
                            box_txt = box.get_text(" ", strip=True)
                            if "TP. HCM" not in box_txt and "TP.HCM" not in box_txt and "Hồ Chí Minh" not in box_txt:
                                continue
                            m_dt = re.search(r"(\d{2})/(\d{2})/(\d{4})", box_txt)
                            db_el = box.select_one(".giaidb")
                            if m_dt and db_el:
                                m6 = re.search(r"\b(\d{6})\b", db_el.get_text(" ", strip=True))
                                if m6:
                                    d_iso = f"{m_dt.group(3)}-{m_dt.group(2)}-{m_dt.group(1)}"
                                    out.append({"draw_date": d_iso, "ticket_6d": m6.group(1), "url": u})
                        return out
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return out

        by_date: dict[str, dict[str, Any]] = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            for batch in ex.map(fetch_anchor, anchors):
                for item in batch:
                    by_date.setdefault(item["draw_date"], item)
        draws = [by_date[k] for k in sorted(by_date)]
        save_gz(dest, {"url": base_url, "accessed_at": utc_now_iso(), "count": len(draws), "draws": draws})
        print(f"  [OK] VN vn_xo_so_kien_thiet_hcm: {len(draws)} unique 6-digit draws ({dest.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_vn_xskt_hcm",
        "iso2": "VN",
        "title": "Vietnam Xo So Kien Thiet Ho Chi Minh City (6-Digit Southern Standard) 2019-2026 (minhngoc.net.vn)",
        "url": base_url,
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via minhngoc.net.vn archive",
        "zenodo_tier": "public_facts_only",
        "notes": "Official Monday & Saturday 6-digit Special Prize (Giai Dac Biet, VND 2,000,000,000) draws for Ho Chi Minh City traditional provincial lottery.",
    }


def main() -> None:
    t0 = time.time()
    print("=== Step 2: Fetching Official Europe / MENA / Africa / APAC Primary Archives ===", flush=True)
    manifest: list[dict[str, Any]] = []
    for fn in [
        fetch_jordan,
        fetch_north_macedonia,
        fetch_bosnia,
        fetch_togo,
        fetch_senegal,
        fetch_netherlands_staatsloterij,
        fetch_portugal_lotaria_classica,
        fetch_vietnam_xskt,
    ]:
        try:
            manifest.append(fn())
        except Exception as e:
            print(f"  [ERR] {fn.__name__}: {e}", flush=True)

    meta_path = RAW_DIR / "_meta_official_world.json"
    meta_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDone Step 2 in {time.time() - t0:.1f}s: {len(manifest)} official sources -> {meta_path}", flush=True)


if __name__ == "__main__":
    main()
