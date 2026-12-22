#!/usr/bin/env python3
"""Inspect Part 2 of archived raw files: IT, GR, ZA, CZ, FR, JP, FI, PT, NL, NZ, TW, and wiki tables."""

from __future__ import annotations

import re
from pathlib import Path

import pypdf
from bs4 import BeautifulSoup

RAW = Path("data/raw/agent_w4_macro_longitudinal_recession_panel")


def pdf_text(path: Path, max_pages: int | None = None) -> list[str]:
    reader = pypdf.PdfReader(str(path))
    n = len(reader.pages) if max_pages is None else min(len(reader.pages), max_pages)
    out = []
    for i in range(n):
        try:
            out.append(reader.pages[i].extract_text() or "")
        except Exception as exc:
            out.append(f"[ERR p.{i+1}: {exc}]")
    return out


def inspect_it():
    print("\n=== IT ADM LIBRO BLU ===")
    for fn in sorted(RAW.glob("it_adm_libro_blu_*.pdf")):
        pages = pdf_text(fn)
        print(f"--- {fn.name} ({len(pages)} pages) ---")
        hits = 0
        for idx, txt in enumerate(pages, 1):
            low = txt.lower()
            if ("raccolta" in low and ("lotto" in low or "lotterie" in low) and ("superenalotto" in low or "totalizzatore" in low or "giochi numerici" in low or "totale" in low)):
                lines = [l.strip() for l in txt.splitlines() if l.strip()]
                relevant = [
                    l for l in lines
                    if any(k in l.lower() for k in ["lotto", "lotterie", "numeric", "totalizzatore", "raccolta", "totale", "2004", "2005", "2006", "2007", "2008", "2009", "2010", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "milioni", "miliardi"])
                ]
                if len(relevant) >= 4:
                    print(f"  [p.{idx}]")
                    for l in relevant[:20]:
                        print(f"    {l[:130]}")
                    hits += 1
                    if hits >= 4:
                        break


def inspect_gr():
    print("\n=== GR OPAP ===")
    for fn in sorted(RAW.glob("gr_opap_*.pdf")):
        pages = pdf_text(fn, max_pages=45)
        print(f"--- {fn.name} ({len(pages)} pages scanned) ---")
        hits = 0
        for idx, txt in enumerate(pages, 1):
            if ("GGR" in txt or "Gross gaming revenue" in txt or "gross gaming revenue" in txt or "Revenues (GGR)" in txt or "Total revenues" in txt or "Revenues" in txt) and ("Lotteries" in txt or "KINO" in txt or "TZOKER" in txt or "Numerical" in txt or "Income Statement" in txt or "Statement of Comprehensive" in txt):
                lines = [l.strip() for l in txt.splitlines() if l.strip()]
                rel = [l for l in lines if any(k in l for k in ["GGR", "Gross gaming", "gross gaming", "Revenues", "Revenue", "Lotteries", "Numerical", "Instant", "2009", "2010", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024"]) and re.search(r"\d", l)]
                if len(rel) >= 3:
                    print(f"  [p.{idx}]")
                    for l in rel[:18]:
                        print(f"    {l[:130]}")
                    hits += 1
                    if hits >= 3:
                        break


def inspect_za():
    print("\n=== ZA NLC ANNUAL REPORTS ===")
    for fn in sorted(RAW.glob("za_nlc_ar_*.pdf")):
        pages = pdf_text(fn)
        print(f"--- {fn.name} ({len(pages)} pages) ---")
        hits = 0
        for idx, txt in enumerate(pages, 1):
            if any(k in txt.lower() for k in ["ticket sales", "total sales", "gross sales", "lottery sales"]):
                lines = [l.strip() for l in txt.splitlines() if l.strip()]
                rel = [l for l in lines if any(k in l.lower() for k in ["ticket sales", "total sales", "gross sales", "lottery sales", "national lottery", "billion", "million", "r'", "200", "201", "202"]) and re.search(r"\d", l)]
                if rel:
                    print(f"  [p.{idx}]")
                    for l in rel[:10]:
                        print(f"    {l[:130]}")
                    hits += 1
                    if hits >= 3:
                        break


def inspect_cz():
    print("\n=== CZ MFCR HTML ===")
    for fn in sorted(RAW.glob("cz_mfcr_*.html")):
        soup = BeautifulSoup(fn.read_text(errors="ignore"), "lxml")
        tables = soup.find_all("table")
        found = []
        for t in tables:
            txt = t.get_text(" ", strip=True)
            if "Loterie" in txt or "číselné" in txt.lower() or "vloženo" in txt.lower():
                for tr in t.find_all("tr"):
                    cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
                    row_s = " | ".join(cells)
                    if any(k in row_s.lower() for k in ["loterie", "číseln", "okamžit", "vloženo", "celkem", "200", "201"]):
                        found.append(row_s[:140])
        if found:
            print(f"--- {fn.name} ({len(found)} rows) ---")
            for r in found[:12]:
                print(f"  {r}")


def inspect_fr():
    print("\n=== FR SENAT TRUCY 2006 + FDJ PRs ===")
    soup = BeautifulSoup((RAW / "fr_senat_trucy_2006_r06_058.html").read_text(errors="ignore"), "lxml")
    for t in soup.find_all("table"):
        txt = t.get_text(" ", strip=True)
        if ("FDJ" in txt or "Française des Jeux" in txt) and ("1999" in txt or "2000" in txt or "2004" in txt or "2005" in txt):
            print("--- Senat table ---")
            for tr in t.find_all("tr")[:25]:
                cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
                print("  " + " | ".join(cells)[:140])
    for fn in sorted(RAW.glob("fr_fdj_*.pdf")):
        pages = pdf_text(fn, max_pages=10)
        print(f"--- {fn.name} ---")
        for idx, txt in enumerate(pages, 1):
            for l in txt.splitlines():
                if any(k in l.lower() for k in ["mises", "stakes", "lottery", "loterie", "revenue", "chiffre d'affaires"]) and re.search(r"\d", l):
                    print(f"  p.{idx}: {l.strip()[:120]}")


def inspect_jp_and_others():
    print("\n=== JP SOUMU PDFs ===")
    for fn in sorted(RAW.glob("jp_soumu_*.pdf")):
        pages = pdf_text(fn, max_pages=12)
        print(f"--- {fn.name} ({len(pages)} pages) ---")
        for idx, txt in enumerate(pages, 1):
            if "売上" in txt or "発売" in txt or "億円" in txt:
                for l in txt.splitlines():
                    if any(k in l for k in ["昭和", "平成", "令和", "年度", "億円", "5,828", "8,160", "10,", "11,"]) and re.search(r"\d", l):
                        print(f"  p.{idx}: {l.strip()[:120]}")

    print("\n=== FI / PT / NL / NZ / EU ALLWYN ===")
    for fn in ["fi_veikkaus_ar_2024.pdf", "pt_scml_jogos_2024.pdf", "nl_nederlandse_loterij_2025.pdf", "nz_lotto_ir_2425.pdf", "eu_allwyn_ar_2025.pdf"]:
        p = RAW / fn
        if not p.exists():
            continue
        pages = pdf_text(p, max_pages=25)
        print(f"--- {fn} ({len(pages)} scanned) ---")
        cnt = 0
        for idx, txt in enumerate(pages, 1):
            for l in txt.splitlines():
                if any(k in l.lower() for k in ["gross gaming revenue", "turnover", "vendas brutas", "omzet", "inleg", "total sales", "amount wagered", "2020", "2021", "2022", "2023", "2024", "2025"]) and re.search(r"\d[\d.,\s]{2,}", l):
                    if any(k in l.lower() for k in ["sales", "vendas", "omzet", "inleg", "ggr", "revenue", "turnover", "wagered", "stakes", "liikevaihto", "pelikate"]):
                        print(f"  p.{idx}: {l.strip()[:120]}")
                        cnt += 1
                        if cnt >= 25:
                            break
            if cnt >= 25:
                break

    print("\n=== TW CBC FX HTML ===")
    tw_txt = (RAW / "tw_cbc_fx_page.html").read_text(errors="ignore")
    soup = BeautifulSoup(tw_txt, "lxml")
    print("TW CBC title:", soup.title.get_text(strip=True) if soup.title else "none", "tables:", len(soup.find_all("table")))
    for tr in soup.find_all("tr")[:35]:
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
        if cells:
            print("  " + " | ".join(cells)[:120])


if __name__ == "__main__":
    inspect_it()
    inspect_gr()
    inspect_za()
    inspect_cz()
    inspect_fr()
    inspect_jp_and_others()
