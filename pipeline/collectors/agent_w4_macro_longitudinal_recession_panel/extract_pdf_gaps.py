#!/usr/bin/env python3
"""Quiet, targeted extraction of IT, GR, HK, CH, ZA, SG, CZ, FI, PT, NL, NZ PDFs already on disk."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import pypdf
from bs4 import BeautifulSoup

logging.getLogger("pypdf").setLevel(logging.ERROR)

RAW = Path("data/raw/agent_w4_macro_longitudinal_recession_panel")
W2_RAW = Path("data/raw/agent_w2_global_financials_ppp")


def pages(p: Path) -> list[str]:
    r = pypdf.PdfReader(str(p))
    return [(pg.extract_text() or "") for pg in r.pages]


def extract_ch():
    print("=== CH SWISSLOS & LORO ===")
    for fn in sorted(RAW.glob("ch_*.pdf")):
        pgs = pages(fn)
        print(f"--- {fn.name} ({len(pgs)}p) ---")
        for i, t in enumerate(pgs, 1):
            for l in t.splitlines():
                if any(k in l for k in ["Bruttospielertrag", "Revenu brut", "Produit brut", "Umsatz", "Spieleins", "Mises", "Total des ventes", "Reingewinn", "Bénéfice net"]):
                    if re.search(r"\d[\d'’.,\s]{3,}", l):
                        print(f"  p.{i}: {l.strip()[:120]}")


def extract_hk():
    print("\n=== HK HKJC MARK SIX ===")
    for fn in ["hk_hkjc_ar_1314.pdf", "hk_hkjc_ar_1819.pdf", "hk_hkjc_ar_2021.pdf", "hk_hkjc_ar_2425.pdf"]:
        pgs = pages(RAW / fn)
        print(f"--- {fn} ({len(pgs)}p) ---")
        for i, t in enumerate(pgs, 1):
            if ("Mark Six" in t or "MARK SIX" in t) and ("Five" in t or "Summary" in t or "Turnover" in t or "Lotteries" in t or "HK$M" in t or "HK$ million" in t):
                lines = [l.strip() for l in t.splitlines() if l.strip()]
                rel = [l for l in lines if any(k in l for k in ["Mark Six", "MARK SIX", "Lottery", "2009", "2010", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025", "Turnover", "HK$"])]
                if len(rel) >= 3 and any("Mark Six" in l or "MARK SIX" in l for l in rel):
                    if any(re.search(r"\d,\d\d\d", l) for l in rel):
                        print(f"  [p.{i}]")
                        for l in rel[:14]:
                            print(f"    {l[:130]}")


def extract_gr():
    print("\n=== GR OPAP FINANCIAL STATEMENTS ===")
    for fn in ["gr_opap_ar_2013.pdf", "gr_opap_ar_2015.pdf", "gr_opap_ar_2019.pdf", "gr_opap_ar_2022.pdf", "gr_opap_fs_2024.pdf"]:
        pgs = pages(RAW / fn)
        print(f"--- {fn} ({len(pgs)}p) ---")
        hits = 0
        for i, t in enumerate(pgs, 1):
            if ("Amounts wagered" in t or "Gross gaming revenue" in t or "Revenues (GGR)" in t or "Income Statement" in t or "Statement of Comprehensive Income" in t or "Consolidated Statement of" in t) and ("2012" in t or "2014" in t or "2018" in t or "2021" in t or "2023" in t):
                lines = [l.strip() for l in t.splitlines() if l.strip()]
                rel = [l for l in lines if any(k in l for k in ["Amounts wagered", "GGR", "Gross gaming", "Revenue", "Revenues", "Lotteries", "Lottery", "Numerical", "Instant", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024"]) and re.search(r"\d", l)]
                if len(rel) >= 4:
                    print(f"  [p.{i}]")
                    for l in rel[:16]:
                        print(f"    {l[:130]}")
                    hits += 1
                    if hits >= 4:
                        break


def extract_za():
    print("\n=== ZA NLC TICKET SALES & 34% SHARE ===")
    for fn in sorted(RAW.glob("za_nlc_ar_*.pdf")):
        pgs = pages(fn)
        print(f"--- {fn.name} ({len(pgs)}p) ---")
        hits = 0
        for i, t in enumerate(pgs, 1):
            low = t.lower()
            if ("share of ticket sales" in low or "lottery ticket sales" in low or "total sales" in low or "gross ticket sales" in low or "statement of financial performance" in low) and re.search(r"\d[\d\s,]{5,}", t):
                lines = [l.strip() for l in t.splitlines() if l.strip()]
                rel = [l for l in lines if any(k in l.lower() for k in ["ticket sales", "share of", "total sales", "operator", "revenue", "200", "201", "202", "r'000", "r000", "billion", "million"]) and re.search(r"\d", l)]
                if len(rel) >= 2:
                    print(f"  [p.{i}]")
                    for l in rel[:12]:
                        print(f"    {l[:130]}")
                    hits += 1
                    if hits >= 4:
                        break


def extract_it_all():
    print("\n=== IT ADM LIBRO BLU (ALL) ===")
    files = list(sorted(RAW.glob("it_adm_libro_blu_*.pdf")))
    if (W2_RAW / "adm_libro_blu_2023_appendice.pdf").exists():
        files.append(W2_RAW / "adm_libro_blu_2023_appendice.pdf")
    for fn in files:
        pgs = pages(fn)
        print(f"--- {fn.name} ({len(pgs)}p) ---")
        # First check if text layer exists
        total_chars = sum(len(x) for x in pgs[:20])
        if total_chars < 500:
            print(f"  [LOW TEXT in first 20p: {total_chars} chars]")
        hits = 0
        for i, t in enumerate(pgs, 1):
            low = t.lower()
            if ("giochi numerici" in low or "superenalotto" in low or "enalotto" in low) and "lotterie" in low and "lotto" in low and ("raccolta" in low or "giocato" in low or "volumi" in low):
                lines = [l.strip() for l in t.splitlines() if l.strip()]
                rel = [l for l in lines if any(k in l.lower() for k in ["lotto", "lotterie", "numerici", "totalizzatore", "enalotto", "raccolta", "totale", "tabella", "2004", "2005", "2006", "2007", "2008", "2009", "2010", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024"]) and re.search(r"\d", l)]
                if len(rel) >= 4:
                    print(f"  [p.{i}]")
                    for l in rel[:16]:
                        print(f"    {l[:130]}")
                    hits += 1
                    if hits >= 5:
                        break


def extract_sg():
    print("\n=== SG SINGAPORE POOLS FULL TEXT SCAN ===")
    for fn in sorted(RAW.glob("sg_pools_ar_*.pdf")):
        if fn.stat().st_size < 100_000:
            continue
        pgs = pages(fn)
        print(f"--- {fn.name} ({len(pgs)}p) ---")
        for i, t in enumerate(pgs, 1):
            for l in t.splitlines():
                if re.search(r"billion|turnover|sales|revenue|wager|betting|Tote Board", l, re.I) and re.search(r"\$\s*\d|\d+\.\d", l):
                    print(f"  p.{i}: {l.strip()[:120]}")


def extract_cz_complete():
    print("\n=== CZ MFCR 2000-2016 COMPLETE ===")
    for fn in sorted(RAW.glob("cz_mfcr_*.html")):
        soup = BeautifulSoup(fn.read_text(errors="ignore"), "lxml")
        for t in soup.find_all("table"):
            txt = t.get_text(" ", strip=True)
            if "Číselné loterie" in txt or "Okamžité loterie" in txt or ("Loterie" in txt and ("2015" in txt or "2016" in txt)):
                print(f"--- {fn.name} ---")
                for tr in t.find_all("tr"):
                    cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
                    s = " | ".join(cells)
                    if any(k in s for k in ["písm. a", "písm. b", "písm. c", "písm. d", "Číselné", "Okamžité", "Peněžité", "Tomboly", "2012", "2013", "2014", "2015", "2016", "Rok"]):
                        print("  " + s[:130])


if __name__ == "__main__":
    extract_ch()
    extract_hk()
    extract_sg()
    extract_cz_complete()
    extract_gr()
    extract_za()
    extract_it_all()
