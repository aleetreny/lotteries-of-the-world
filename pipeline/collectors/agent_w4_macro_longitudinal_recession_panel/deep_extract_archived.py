#!/usr/bin/env python3
"""Deep extraction of every country already archived in RAW."""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

import openpyxl
import pandas as pd
import pypdf
from bs4 import BeautifulSoup

RAW = Path("data/raw/agent_w4_macro_longitudinal_recession_panel")


def pdf_pages(path: Path) -> list[str]:
    r = pypdf.PdfReader(str(path))
    return [(p.extract_text() or "") for p in r.pages]


def check_us_zip():
    print("=== US 2012-2024 ZIP ===")
    with zipfile.ZipFile(RAW / "us_census_GS00STATEFIN02_2012_2024.zip") as zf:
        print("Files:", zf.namelist())
        for n in zf.namelist():
            if n.endswith(".csv") and "Data" in n:
                df = pd.read_csv(zf.open(n), low_memory=False)
                print("Cols:", df.columns.tolist())
                print("Row 0:", df.iloc[0].to_dict())
                print("Row 1:", df.iloc[1].to_dict())
                us = df[df["NAME"].astype(str).str.upper() == "UNITED STATES"]
                print("US rows:", len(us))
                for _, r in us.iterrows():
                    print(" ", r.get("YEAR"), r.get("NAME"), {k: r[k] for k in df.columns if "LOT" in k.upper() or "TICKET" in k.upper() or "SF" in k.upper() or "AMOUNT" in k.upper() or "AGG" in k.upper()})


def check_au_full():
    print("\n=== AU QGSO 40th & 41st FULL LOTTERIES 1 & 2 ===")
    for fn in ["au_qgso_40th_1998_2024_product_tables.xlsx", "au_qgso_41st_1999_2025_product_tables.xlsx"]:
        wb = openpyxl.load_workbook(RAW / fn, data_only=True)
        print(f"--- {fn} sheets: {wb.sheetnames[:15]} ---")
        for sname in ["LOTTERIES 1", "LOTTERIES 2"]:
            if sname not in wb.sheetnames:
                continue
            sh = wb[sname]
            print(f"  Sheet {sname} (rows={sh.max_row}, cols={sh.max_column}):")
            hdr = [sh.cell(5, c).value for c in range(1, sh.max_column + 1)]
            print("    R5:", hdr)
            for r in range(7, min(35, sh.max_row + 1)):
                yr = sh.cell(r, 1).value
                if not yr:
                    continue
                vals = [sh.cell(r, c).value for c in range(1, sh.max_column + 1)]
                print(f"    {yr}: {vals[1:]}")


def check_co():
    print("\n=== CO COLJUEGOS CLEANED ===")
    data = json.loads((RAW / "co_coljuegos_ventas_loterias_2zg4_ahca.json").read_text())
    df = pd.DataFrame(data)
    df["val"] = pd.to_numeric(df["ventas"].astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")
    df["yr"] = pd.to_numeric(df["a_o"], errors="coerce")
    for yr, g in df.groupby("yr"):
        big = g[g["val"] > 5e11]
        print(f"  {int(yr)}: n={len(g):3d} sum={g['val'].sum()/1e9:10.3f}B COP med={g['val'].median()/1e9:6.3f}B max={g['val'].max()/1e9:9.3f}B outliers(>500B)={len(big)}")
        if len(big) > 0:
            for _, r in big.iterrows():
                print(f"      OUTLIER: mes={r['mes']} {r['loteria']} val={r['val']:,.0f}")


def check_ch():
    print("\n=== CH SWISSLOS & LORO ===")
    for fn in sorted(RAW.glob("ch_*.pdf")):
        pages = pdf_pages(fn)
        print(f"--- {fn.name} ({len(pages)}p) ---")
        hits = 0
        for idx, txt in enumerate(pages, 1):
            for l in txt.splitlines():
                if any(k in l for k in ["Bruttospielertrag", "Gross gaming", "Umsatz", "Spieleinsätze", "Revenus bruts", "Revenu brut", "Produit brut", "Chiffre d", "Mises", "Total des ventes", "Bénéfice net", "Reingewinn", "Spielertrag"]):
                    if re.search(r"\d[\d'.,\s]{2,}", l):
                        print(f"  p.{idx}: {l.strip()[:130]}")
                        hits += 1
                        if hits >= 20:
                            break
            if hits >= 20:
                break


def check_hk():
    print("\n=== HK HKJC MARK SIX ===")
    for fn in ["hk_hkjc_ar_1314.pdf", "hk_hkjc_ar_1819.pdf", "hk_hkjc_ar_2021.pdf", "hk_hkjc_ar_2425.pdf"]:
        pages = pdf_pages(RAW / fn)
        print(f"--- {fn} ({len(pages)}p) ---")
        for idx, txt in enumerate(pages, 1):
            if "Mark Six" in txt and ("Summary" in txt or "Turnover" in txt or "Five-Year" in txt or "Five-year" in txt or "Lottery" in txt):
                lines = [l.strip() for l in txt.splitlines() if l.strip()]
                for i, l in enumerate(lines):
                    if "Mark Six" in l and (re.search(r"\d,\d\d\d", l) or (i + 1 < len(lines) and re.search(r"\d,\d\d\d", lines[i + 1]))):
                        ctx = " | ".join(lines[max(0, i - 3):min(len(lines), i + 5)])
                        print(f"  p.{idx}: {ctx[:220]}")


def check_sg():
    print("\n=== SG SINGAPORE POOLS ===")
    for fn in sorted(RAW.glob("sg_pools_ar_*.pdf")):
        if fn.stat().st_size < 100_000:
            continue
        pages = pdf_pages(fn)
        print(f"--- {fn.name} ({len(pages)}p) ---")
        hits = 0
        for idx, txt in enumerate(pages, 1):
            if any(k in txt for k in ["Turnover", "Statement of Comprehensive", "Revenue", "Total sales", "Betting", "Lottery"]):
                for l in txt.splitlines():
                    if any(k in l for k in ["Turnover", "Revenue", "Sales", "Lottery", "Betting", "billion", "S$"]) and re.search(r"\d", l):
                        print(f"  p.{idx}: {l.strip()[:120]}")
                        hits += 1
                        if hits >= 20:
                            break
            if hits >= 20:
                break


def check_jp_full():
    print("\n=== JP SOUMU p.6 FULL ===")
    pages = pdf_pages(RAW / "jp_soumu_system_000781378.pdf")
    print(pages[5])
    # Also check wiki_ja_takarakuji.html for 1945-2024 table
    soup = BeautifulSoup((RAW / "wiki_ja_takarakuji.html").read_text(errors="ignore"), "lxml")
    for t in soup.find_all("table"):
        txt = t.get_text(" ", strip=True)
        if "5,828" in txt or "11,047" in txt or "8,160" in txt or "年度" in txt and "売上" in txt:
            print("--- wiki_ja table ---")
            for tr in t.find_all("tr")[:60]:
                print("  " + " | ".join(c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"]))[:120])


def check_se_5yr():
    print("\n=== SE SVENSKA SPEL 5-YR TABLES ===")
    for fn in ["se_svenska_spel_ar_2019.pdf", "se_svenska_spel_ar_2024.pdf"]:
        pages = pdf_pages(RAW / fn)
        print(f"--- {fn} ({len(pages)}p) ---")
        for idx, txt in enumerate(pages, 1):
            if ("Femårsöversikt" in txt or "Flerårsöversikt" in txt or ("2015" in txt and "2019" in txt and "Nettospelintäkter" in txt) or ("2020" in txt and "2024" in txt and "Nettospelintäkter" in txt)):
                print(f"  [p.{idx}]")
                for l in txt.splitlines():
                    if l.strip():
                        print(f"    {l.strip()[:130]}")


def check_no_pages():
    print("\n=== NO LOTTSTIFT TABLE PAGES ===")
    for fn, pg in [("no_lottstift_norske_pengespel_2024.pdf", 15), ("no_lottstift_norske_pengespel_2025.pdf", 16)]:
        pages = pdf_pages(RAW / fn)
        print(f"--- {fn} p.{pg} ---")
        print(pages[pg - 1])


def check_wiki_tables():
    print("\n=== ARCHIVED WIKI TABLES ===")
    for fn in sorted(RAW.glob("wiki_*.html")):
        soup = BeautifulSoup(fn.read_text(errors="ignore"), "lxml")
        tables = soup.find_all("table")
        print(f"--- {fn.name} ({len(tables)} tables) ---")
        for ti, t in enumerate(tables):
            txt = t.get_text(" ", strip=True)
            if any(k in txt for k in ["2008", "2009", "2010", "2015", "2020"]) and len(t.find_all("tr")) >= 5:
                print(f"  Table #{ti} (rows={len(t.find_all('tr'))}):")
                for tr in t.find_all("tr")[:35]:
                    cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
                    if cells:
                        print("    " + " | ".join(cells)[:130])


if __name__ == "__main__":
    check_us_zip()
    check_au_full()
    check_co()
    check_jp_full()
    check_no_pages()
    check_se_5yr()
    check_ch()
    check_hk()
    check_sg()
    check_wiki_tables()
