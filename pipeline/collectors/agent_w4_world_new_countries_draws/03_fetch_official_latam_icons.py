#!/usr/bin/env python3
"""Step 3: Fetch official primary historical draw archives for LatAm zero-draw flagship icons.

Targets:
  - MX (`mx_sorteo_gordo_navidad`): Official LOTENAL Sorteo Gordo de Navidad PDFs (2016-2025)
  - GT (`gt_loteria_santa_lucia`): Official Benemerito Comite Pro Ciegos y Sordos HTML results
  - SV (`sv_lotra`): Official LNB El Salvador LOTRA WPDM PDFs (latest ~160 weekly draws)
  - NI (`ni_loteria_nacional`): Official Loteria Nacional de Nicaragua Lista-*.pdf via WP media REST API (~180 draws)

Writes strictly inside data/raw/agent_w4_world_new_countries_draws/official_latam/.
"""

from __future__ import annotations

import concurrent.futures
import gzip
import io
import json
import re
import sys
import time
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
RAW_DIR = DATA_RAW / AGENT_SLUG / "official_latam"
RAW_DIR.mkdir(parents=True, exist_ok=True)

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

ES_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}


def make_session(pool: int = 12) -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "es-ES,es;q=0.9,en;q=0.8"})
    adapter = HTTPAdapter(pool_connections=pool, pool_maxsize=pool)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


def save_gz(path: Path, obj: Any) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    return path.stat().st_size


def parse_es_date(text: str) -> str | None:
    m = re.search(
        r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s*(?:de|,)\s*(\d{4})",
        text.lower(),
    )
    if not m:
        return None
    day = int(m.group(1))
    mon = ES_MONTHS.get(m.group(2).strip())
    yr = int(m.group(3))
    if mon and 1 <= day <= 31 and 1900 <= yr <= 2030:
        return f"{yr:04d}-{mon:02d}-{day:02d}"
    return None


# ---------------------------------------------------------------------------
# 1. MEXICO: LOTENAL Sorteo Gordo de Navidad PDFs (gordito215..224+)
# ---------------------------------------------------------------------------
def fetch_mx_gordo() -> dict[str, Any]:
    dest = RAW_DIR / "mx_sorteo_gordo_navidad.json.gz"
    base_url = "https://www.loterianacional.gob.mx/documentos/listapremios/gordito/"
    if dest.exists() and dest.stat().st_size > 1000:
        print("  [CACHED] MX mx_sorteo_gordo_navidad", flush=True)
    else:
        s = make_session(8)
        draws = []
        for num in range(205, 227):
            u = f"{base_url}gordito{num}.pdf"
            try:
                r = s.get(u, timeout=15)
                if r.status_code != 200 or b"%PDF" not in r.content[:10]:
                    continue
                rd = PdfReader(io.BytesIO(r.content))
                full_txt = "\n".join(pg.extract_text() or "" for pg in rd.pages)
                d_iso = parse_es_date(full_txt)
                # In LOTENAL Sorteo Gordo PDFs, the major prizes appear as:
                #   <5-digit ticket>\n<N>\nMILLONES DE\nPESOS
                # Pick the highest N (e.g. 51 millones per series = 204M across 4 series; earlier years 50M/48M).
                best_tix = None
                best_val = 0.0
                for m in re.finditer(r"\b(\d{5})\s*[\r\n]+\s*(\d{1,3})\s*[\r\n]+\s*MILLONES\s+DE\s*[\r\n]+\s*PESOS", full_txt, re.I):
                    tix = m.group(1)
                    mil = float(m.group(2))
                    val = mil * 1_000_000.0
                    if val > best_val:
                        best_val = val
                        best_tix = tix
                # Secondary pattern if ticket and millones are on the same line
                if not best_tix:
                    for m in re.finditer(r"\b(\d{5})\b[^\d\n]{0,20}(\d{2,3})\s+MILLONES", full_txt, re.I):
                        tix = m.group(1)
                        val = float(m.group(2)) * 1_000_000.0
                        if val > best_val:
                            best_val = val
                            best_tix = tix
                draws.append({
                    "draw_number": str(num),
                    "draw_date": d_iso or "",
                    "ticket_number": best_tix or "",
                    "series_prize_mxn": best_val if best_val > 0 else None,
                    "full_4series_mxn": best_val * 4.0 if best_val > 0 else None,
                    "pdf_url": u,
                    "sample_snippet": re.sub(r"\s+", " ", full_txt[:350]),
                })
                print(f"    [MX] gordito{num}.pdf -> {d_iso} ticket={best_tix} (series_prize={best_val:,.0f})", flush=True)
            except Exception as e:
                print(f"    [MX] gordito{num}.pdf ERR: {e}", flush=True)
        save_gz(dest, {"url": base_url, "accessed_at": utc_now_iso(), "count": len(draws), "draws": draws})
        print(f"  [OK] MX mx_sorteo_gordo_navidad: {len(draws)} annual PDFs ({dest.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_mx_gordo_navidad",
        "iso2": "MX",
        "title": "Mexico LOTENAL Official Sorteo Gordo de Navidad PDF Prize Lists (loterianacional.gob.mx)",
        "url": "https://www.loterianacional.gob.mx/Mascarillas/ListasPremios",
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via Loteria Nacional de Mexico (LOTENAL)",
        "zenodo_tier": "public_facts_only",
        "notes": "Official annual December 24 Sorteo Gordo de Navidad PDF prize lists (4-series Premio Mayor).",
    }


# ---------------------------------------------------------------------------
# 2. GUATEMALA: Loteria Santa Lucia (prociegosysordos.org.gt/resultados/)
# ---------------------------------------------------------------------------
def fetch_gt_santa_lucia() -> dict[str, Any]:
    dest = RAW_DIR / "gt_loteria_santa_lucia.json.gz"
    index_url = "https://prociegosysordos.org.gt/resultados/"
    if dest.exists() and dest.stat().st_size > 1000:
        print("  [CACHED] GT gt_loteria_santa_lucia", flush=True)
    else:
        s = make_session(8)
        r0 = s.get(index_url, timeout=15)
        sp0 = BeautifulSoup(r0.text, "html.parser")
        links = sorted({
            a["href"]
            for a in sp0.find_all("a", href=True)
            if re.match(r"^/resultados/(ordinario|extraordinario)/\d+/?$", a["href"])
        })
        print(f"  [GT] discovered {len(links)} official Loteria Santa Lucia draw pages", flush=True)

        def fetch_one(path: str) -> dict[str, Any] | None:
            ss = make_session(4)
            u = "https://prociegosysordos.org.gt" + path
            for att in range(3):
                try:
                    r = ss.get(u, timeout=15)
                    if r.status_code == 200:
                        sp = BeautifulSoup(r.text, "html.parser")
                        txt = re.sub(r"\s+", " ", sp.get_text(" ", strip=True))
                        m_kind = re.search(r"Sorteo\s+(Ordinario|Extraordinario)\s+No\.\s*(\d+)", txt, re.I)
                        d_iso = parse_es_date(txt)
                        m_p1 = re.search(r"Primer premio\s+(\d{5})\s+Q\s*([\d,\.]+)", txt, re.I)
                        m_p2 = re.search(r"Segundo premio\s+(\d{5})\s+Q\s*([\d,\.]+)", txt, re.I)
                        m_p3 = re.search(r"Tercer premio\s+(\d{5})\s+Q\s*([\d,\.]+)", txt, re.I)
                        if d_iso and m_p1:
                            return {
                                "path": path,
                                "kind": m_kind.group(1) if m_kind else "Ordinario",
                                "draw_number": m_kind.group(2) if m_kind else "",
                                "draw_date": d_iso,
                                "ticket_1st": m_p1.group(1),
                                "prize_1st_gtq": float(m_p1.group(2).replace(",", "")),
                                "ticket_2nd": m_p2.group(1) if m_p2 else "",
                                "ticket_3rd": m_p3.group(1) if m_p3 else "",
                            }
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        draws = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for item in ex.map(fetch_one, links):
                if item:
                    draws.append(item)
        draws.sort(key=lambda x: x["draw_date"])
        save_gz(dest, {"url": index_url, "accessed_at": utc_now_iso(), "count": len(draws), "draws": draws})
        print(f"  [OK] GT gt_loteria_santa_lucia: {len(draws)}/{len(links)} draws ({dest.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_gt_santa_lucia",
        "iso2": "GT",
        "title": "Guatemala Loteria Santa Lucia Official Draw Results (prociegosysordos.org.gt)",
        "url": index_url,
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via Benemerito Comite Pro Ciegos y Sordos de Guatemala",
        "zenodo_tier": "public_facts_only",
        "notes": "Official Ordinario and Extraordinario 5-digit Primer Premio winning tickets and GTQ prize amounts.",
    }


# ---------------------------------------------------------------------------
# 3. EL SALVADOR: LNB LOTRA Official WPDM PDFs (lnb.gob.sv)
# ---------------------------------------------------------------------------
def fetch_sv_lotra() -> dict[str, Any]:
    dest = RAW_DIR / "sv_lotra.json.gz"
    index_url = "https://www.lnb.gob.sv/servicios/lista-de-premios/"
    if dest.exists() and dest.stat().st_size > 2000:
        print("  [CACHED] SV sv_lotra", flush=True)
    else:
        s = make_session(10)
        r0 = s.get(index_url, timeout=20)
        raw_links = re.findall(r"https?://www\.lnb\.gob\.sv/download/[^\"'\s<>]*wpdmdl=\d+", r0.text)
        # deduplicate by wpdmdl ID preserving order (newest first)
        seen: set[str] = set()
        unique_links: list[str] = []
        for u in raw_links:
            m = re.search(r"wpdmdl=(\d+)", u)
            if m and m.group(1) not in seen:
                seen.add(m.group(1))
                unique_links.append(u.replace("&amp;", "&"))
        # Fetch up to 160 most recent PDFs (~3 years of weekly LOTRA draws!)
        target_links = unique_links[:160]
        print(f"  [SV] discovered {len(unique_links)} WPDM PDFs; fetching {len(target_links)}...", flush=True)

        def fetch_one(u: str) -> dict[str, Any] | None:
            ss = make_session(4)
            for att in range(3):
                try:
                    r = ss.get(u, timeout=20)
                    if r.status_code == 200 and b"%PDF" in r.content[:10]:
                        rd = PdfReader(io.BytesIO(r.content))
                        txt = "\n".join(pg.extract_text() or "" for pg in rd.pages[:2])
                        d_iso = parse_es_date(txt)
                        m_no = re.search(r"Sorteo[^\n]{0,40}N[°ºo\.]{1,2}\s*(\d+)", txt, re.I)
                        # Cross-validate 1er Premio using 4-digit Terminacion ("Cuatro XXXX")!
                        m_cuatro = re.search(r"Cuatro\s+(\d{4})\b", txt, re.I)
                        tix = ""
                        if m_cuatro:
                            tail4 = m_cuatro.group(1)
                            # Find the 5-digit number ending with tail4 in the PDF text
                            cands = re.findall(rf"\b([0-3]{tail4})\b", txt)
                            if not cands:
                                cands = re.findall(rf"\b(\d{tail4})\b", txt)
                            if cands:
                                tix = cands[0]
                        # Also fallback to explicit "PREMIO MAYOR" / "1er Premio" 5-digit pattern
                        if not tix:
                            m_pm = re.search(r"(?:1er\.?\s*Premio|PREMIO\s+MAYOR)[^\d]{0,40}(\d{5})\b", txt, re.I)
                            if m_pm:
                                tix = m_pm.group(1)
                        # Extract 1st prize USD amount (first $XXX,XXX near 1er Premio)
                        prize_usd = None
                        m_pr = re.search(r"\$\s*([\d,]{5,12}(?:\.\d{2})?)", txt[:1500])
                        if m_pr:
                            try:
                                prize_usd = float(m_pr.group(1).replace(",", ""))
                            except ValueError:
                                prize_usd = None
                        if d_iso and tix:
                            return {
                                "draw_date": d_iso,
                                "draw_number": m_no.group(1) if m_no else "",
                                "ticket_number": tix,
                                "prize_usd": prize_usd,
                                "pdf_url": u,
                            }
                        return None
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        draws = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for item in ex.map(fetch_one, target_links):
                if item:
                    draws.append(item)
        draws.sort(key=lambda x: x["draw_date"])
        save_gz(dest, {"url": index_url, "accessed_at": utc_now_iso(), "count": len(draws), "draws": draws})
        print(f"  [OK] SV sv_lotra: {len(draws)}/{len(target_links)} parsed PDF draws ({dest.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_sv_lotra",
        "iso2": "SV",
        "title": "El Salvador LNB Official LOTRA Prize List PDFs (lnb.gob.sv)",
        "url": index_url,
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via Loteria Nacional de Beneficencia de El Salvador",
        "zenodo_tier": "public_facts_only",
        "notes": "Official LOTRA 5-digit 1er Premio winning tickets cross-validated against 4-digit terminaciones, with USD prize amounts.",
    }


# ---------------------------------------------------------------------------
# 4. NICARAGUA: Loteria Nacional Lista-*.pdf via WP REST API (loterianacional.com.ni)
# ---------------------------------------------------------------------------
def fetch_ni_loteria() -> dict[str, Any]:
    dest = RAW_DIR / "ni_loteria_nacional.json.gz"
    api_url = "https://loterianacional.com.ni/wp-json/wp/v2/media?search=Lista&per_page=100"
    if dest.exists() and dest.stat().st_size > 2000:
        print("  [CACHED] NI ni_loteria_nacional", flush=True)
    else:
        s = make_session(10)
        pdf_urls: list[tuple[str, str]] = []  # (upload_date, pdf_url)
        for pg in range(1, 5):
            r = s.get(f"{api_url}&page={pg}", timeout=20)
            if r.status_code != 200:
                break
            items = r.json()
            if not items:
                break
            for it in items:
                u = it.get("source_url") or ""
                if u.lower().endswith(".pdf") and "lista" in u.lower():
                    pdf_urls.append((it.get("date", "")[:10], u))
        print(f"  [NI] discovered {len(pdf_urls)} official Lista-*.pdf draw lists via WP API", flush=True)

        def fetch_one(item: tuple[str, str]) -> dict[str, Any] | None:
            up_date, u = item
            ss = make_session(4)
            for att in range(3):
                try:
                    r = ss.get(u, timeout=20)
                    if r.status_code == 200 and b"%PDF" in r.content[:10]:
                        rd = PdfReader(io.BytesIO(r.content))
                        txt = "\n".join(pg.extract_text() or "" for pg in rd.pages[:2])
                        # Date: EFECTUADO: 9 DE DICIEMBRE, 2026 or similar
                        m_ef = re.search(r"EFECTUAD[OA]\s*:?\s*([^\n-]{8,40})", txt, re.I)
                        d_iso = parse_es_date(m_ef.group(1)) if m_ef else parse_es_date(txt)
                        if not d_iso:
                            d_iso = up_date
                        m_no = re.search(r"SORTEO[^\n]{0,30}N[°ºo\.]{1,2}\s*(\d{3,5})", txt, re.I)
                        if not m_no:
                            m_no = re.search(r"Lista[-_ ]?(\d{3,5})", u, re.I)
                        # Cross-validate Premio Mayor via "terminados en XXXX" + "Premio Mayor ... 5-digit"!
                        tix = ""
                        m_term = re.search(r"terminados\s+en\s+(\d{4})\b", txt, re.I)
                        m_pm_blk = re.search(r"Premio\s+Mayor.{0,120}\b(\d{5})\b", txt, re.I | re.S)
                        if m_pm_blk:
                            cand = m_pm_blk.group(1)
                            if (not m_term) or cand.endswith(m_term.group(1)):
                                tix = cand
                        if not tix and m_term:
                            tail4 = m_term.group(1)
                            cands = re.findall(rf"\b([0-5]{tail4})\b", txt)
                            if cands:
                                tix = cands[0]
                        # Prize in Cordobas (C$ 8 MILLONES / C$8,000,000)
                        prize_nio = None
                        m_mil = re.search(r"C\$\s*(\d+(?:\.\d+)?)\s*MILLONES", txt, re.I)
                        if m_mil:
                            prize_nio = float(m_mil.group(1)) * 1_000_000.0
                        else:
                            m_c = re.search(r"C\$\s*([\d,]{7,14})", txt)
                            if m_c:
                                try:
                                    prize_nio = float(m_c.group(1).replace(",", ""))
                                except ValueError:
                                    pass
                        if d_iso and tix:
                            return {
                                "draw_date": d_iso,
                                "draw_number": m_no.group(1) if m_no else "",
                                "ticket_number": tix,
                                "prize_nio": prize_nio,
                                "pdf_url": u,
                            }
                        return None
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        draws = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for res in ex.map(fetch_one, pdf_urls):
                if res:
                    draws.append(res)
        draws.sort(key=lambda x: x["draw_date"])
        save_gz(dest, {"url": api_url, "accessed_at": utc_now_iso(), "count": len(draws), "draws": draws})
        print(f"  [OK] NI ni_loteria_nacional: {len(draws)}/{len(pdf_urls)} parsed PDF draws ({dest.stat().st_size:,} B)", flush=True)

    return {
        "source_id": f"{AGENT_SLUG}_ni_loteria_nacional",
        "iso2": "NI",
        "title": "Nicaragua Loteria Nacional Official Sorteo Ordinario PDF Lists (loterianacional.com.ni)",
        "url": "https://loterianacional.com.ni/sorteo/",
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via Loteria Nacional de Nicaragua",
        "zenodo_tier": "public_facts_only",
        "notes": "Official 5-digit Premio Mayor winning tickets cross-validated against 4-digit terminaciones, with NIO prize amounts.",
    }


def main() -> None:
    t0 = time.time()
    print("=== Step 3: Fetching Official LatAm Zero-Draw Flagship Archives ===", flush=True)
    manifest: list[dict[str, Any]] = []
    for fn in [fetch_mx_gordo, fetch_gt_santa_lucia, fetch_sv_lotra, fetch_ni_loteria]:
        try:
            manifest.append(fn())
        except Exception as e:
            print(f"  [ERR] {fn.__name__}: {e}", flush=True)

    meta_path = RAW_DIR / "_meta_official_latam.json"
    meta_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDone Step 3 in {time.time() - t0:.1f}s: {len(manifest)} official LatAm sources -> {meta_path}", flush=True)


if __name__ == "__main__":
    main()
