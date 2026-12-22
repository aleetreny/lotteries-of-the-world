#!/usr/bin/env python3
"""Inspect and extract verified multi-decade annual series from archived primary files."""

from __future__ import annotations

import csv
import io
import json
import re
import zipfile
from pathlib import Path

import openpyxl
import pandas as pd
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


def parse_us_census() -> dict[int, float]:
    """Parse US Census Annual Survey of State Government Finances Lottery Ticket Sales (1992-2024)."""
    import xlrd

    out: dict[int, float] = {}
    # 1992-1994 fixed-width txt (thousands of USD)
    for yr, fn in [(1992, "us_census_92stlott.txt"), (1993, "us_census_93stlott.txt"), (1994, "us_census_94stlott.txt")]:
        txt = (RAW / fn).read_text(errors="ignore")
        for line in txt.splitlines():
            if re.search(r"UNITED STATES|TOTAL|ALL STATES|US TOTAL", line, re.I):
                nums = re.findall(r"\d[\d,]+", line)
                if nums:
                    val = float(nums[0].replace(",", "")) * 1000.0
                    if val > 1e10:
                        out[yr] = val
                        break
    # 1995-1998 xls (thousands of USD)
    for yr, fn in [(1995, "us_census_95lottery.xls"), (1996, "us_census_96lottery.xls"), (1997, "us_census_97lottery.xls"), (1998, "us_census_98lottery.xls")]:
        wb = xlrd.open_workbook(str(RAW / fn))
        sh = wb.sheet_by_index(0)
        for r in range(sh.nrows):
            row = [sh.cell_value(r, c) for c in range(sh.ncols)]
            s0 = str(row[0]).strip().upper()
            if any(k in s0 for k in ["UNITED STATES", "TOTAL", "U.S."]):
                nums = [float(x) for x in row[1:] if isinstance(x, (int, float)) and x > 1e7]
                if nums:
                    out[yr] = nums[0] * 1000.0
                    break
    # 1999-2002 csv (thousands of USD)
    for yr, fn in [(1999, "us_census_99lottery.csv"), (2000, "us_census_00lottery.csv"), (2001, "us_census_01lottery.csv"), (2002, "us_census_02lottery.csv")]:
        txt = (RAW / fn).read_text(errors="ignore")
        for row in csv.reader(io.StringIO(txt)):
            if not row:
                continue
            s0 = row[0].strip().upper()
            if "UNITED STATES" in s0 or s0 == "US" or "TOTAL" in s0:
                for cell in row[1:]:
                    c = cell.replace(",", "").strip()
                    if re.fullmatch(r"\d+(\.\d+)?", c) and float(c) > 1e7:
                        out[yr] = float(c) * 1000.0
                        break
                if yr in out:
                    break
    # 2003 html
    soup = BeautifulSoup((RAW / "us_census_03lottery.html").read_text(errors="ignore"), "lxml")
    for tr in soup.find_all("tr"):
        cells = [td.get_text(" ", strip=True) for td in tr.find_all(["td", "th"])]
        if cells and ("UNITED STATES" in cells[0].upper() or "TOTAL" in cells[0].upper()):
            for c in cells[1:]:
                cc = c.replace(",", "").strip()
                if re.fullmatch(r"\d+", cc) and float(cc) > 1e7:
                    out[2003] = float(cc) * 1000.0
                    break
            if 2003 in out:
                break
    # 2004, 2006 pdf
    for yr, fn in [(2004, "us_census_04lottery.pdf"), (2006, "us_census_06lottery.pdf")]:
        for pg in pdf_text(RAW / fn):
            for line in pg.splitlines():
                if "UNITED STATES" in line.upper():
                    nums = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]+", line) if float(x.replace(",", "")) > 1e7]
                    if nums:
                        out[yr] = nums[0] * 1000.0
                        break
    # 2005, 2007-2011 txt
    for yr, fn in [
        (2005, "us_census_05lottery.txt"),
        (2007, "us_census_07lottery.txt"),
        (2008, "us_census_08lottery.txt"),
        (2009, "us_census_09lottery.txt"),
        (2010, "us_census_10lottery.txt"),
        (2011, "us_census_11lottery.txt"),
    ]:
        txt = (RAW / fn).read_text(errors="ignore")
        for line in txt.splitlines():
            if "UNITED STATES" in line.upper():
                nums = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]+", line) if float(x.replace(",", "")) > 1e7]
                if nums:
                    out[yr] = nums[0] * 1000.0
                    break
    # 2012-2024 zip (GS00STATEFIN02)
    with zipfile.ZipFile(RAW / "us_census_GS00STATEFIN02_2012_2024.zip") as zf:
        data_names = [n for n in zf.namelist() if "Data" in n and n.endswith(".csv")]
        for name in data_names:
            df = pd.read_csv(zf.open(name), low_memory=False)
            # Filter US total row and ticket sales
            us_rows = df[df["NAME"].astype(str).str.upper() == "UNITED STATES"]
            if len(us_rows) == 0:
                print("US zip cols:", df.columns.tolist(), df.head(3).to_dict())
            else:
                for _, r in us_rows.iterrows():
                    y = int(r["YEAR"])
                    # Look at ticket sales column or AMOUNT
                    amt_col = [c for c in df.columns if "AMOUNT" in c.upper()]
                    type_col = [c for c in df.columns if "AGG_DESC" in c.upper() or "LABEL" in c.upper() or "FIN_TYPE" in c.upper()]
                    if amt_col and type_col:
                        desc = " ".join(str(r[c]) for c in type_col)
                        if "TICKET" in desc.upper() or "SF0001" in desc.upper():
                            v = str(r[amt_col[0]]).replace(",", "")
                            if re.fullmatch(r"\d+(\.\d+)?", v):
                                out[y] = float(v) * 1000.0
    return dict(sorted(out.items()))


def inspect_au():
    print("\n=== AU QGSO 40th vs 41st LOTTERIES 1 ===")
    for fn in ["au_qgso_40th_1998_2024_product_tables.xlsx", "au_qgso_41st_1999_2025_product_tables.xlsx"]:
        wb = openpyxl.load_workbook(RAW / fn, data_only=True)
        sh = wb["LOTTERIES 1"]
        print(f"--- {fn} ---")
        for r in range(1, min(40, sh.max_row + 1)):
            vals = [sh.cell(r, c).value for c in range(1, min(14, sh.max_column + 1))]
            if any(v is not None for v in vals):
                print(f"R{r:02d}: {vals}")


def inspect_hk():
    print("\n=== HK HKJC MARK SIX ===")
    for fn in ["hk_hkjc_ar_1314.pdf", "hk_hkjc_ar_1819.pdf", "hk_hkjc_ar_2021.pdf", "hk_hkjc_ar_2425.pdf"]:
        pages = pdf_text(RAW / fn)
        hits = []
        for idx, txt in enumerate(pages, 1):
            if "Mark Six" in txt and ("Turnover" in txt or "Summary" in txt or "Five-year" in txt or "Five-Year" in txt or "Financial Highlights" in txt):
                for line in txt.splitlines():
                    if any(k in line for k in ["Mark Six", "2009", "2010", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025", "Turnover", "HK$"]):
                        hits.append((idx, line.strip()))
        print(f"--- {fn} ({len(pages)} pages) ---")
        for p, ln in hits[:35]:
            print(f"  p.{p}: {ln}")


def inspect_se():
    print("\n=== SE SVENSKA SPEL ===")
    for fn in [
        "se_svenska_spel_bokslut_2010.pdf",
        "se_svenska_spel_bokslut_2012.pdf",
        "se_svenska_spel_bokslut_2014.pdf",
        "se_svenska_spel_bokslut_2016.pdf",
        "se_svenska_spel_ar_2019.pdf",
        "se_svenska_spel_ar_2024.pdf",
        "se_svenska_spel_bokslut_2025.pdf",
    ]:
        pages = pdf_text(RAW / fn, max_pages=15)
        print(f"--- {fn} ---")
        for idx, txt in enumerate(pages, 1):
            for line in txt.splitlines():
                if any(k in line for k in ["Nettospelintäkter", "Net gaming revenue", "Spelintäkter", "Bruttospel", "Omsättning", "2009", "2011", "2013", "2015", "2017", "2018", "2020", "2021", "2022", "2023", "2024", "2025"]):
                    if re.search(r"\d[\d\s,]{3,}", line):
                        print(f"  p.{idx}: {line.strip()[:120]}")


def inspect_no():
    print("\n=== NO LOTTSTIFT ===")
    for fn in ["no_lottstift_norske_pengespel_2015.pdf", "no_lottstift_norske_pengespel_2018.pdf", "no_lottstift_norske_pengespel_2024.pdf", "no_lottstift_norske_pengespel_2025.pdf"]:
        pages = pdf_text(RAW / fn, max_pages=25)
        print(f"--- {fn} ---")
        for idx, txt in enumerate(pages, 1):
            if "Norsk Tipping" in txt and ("omsetning" in txt.lower() or "Extra" in txt or "brutto" in txt.lower()):
                lines = [l.strip() for l in txt.splitlines() if l.strip()]
                for l in lines:
                    if any(k in l for k in ["Norsk Tipping", "Extra", "Brutto", "Netto", "2009", "2010", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025", "Total"]):
                        print(f"  p.{idx}: {l[:120]}")


def inspect_ie():
    print("\n=== IE RNL ===")
    for fn in ["ie_rnl_ar_2021.pdf", "ie_rnl_ar_2025.pdf"]:
        pages = pdf_text(RAW / fn, max_pages=25)
        print(f"--- {fn} ---")
        for idx, txt in enumerate(pages, 1):
            if any(k in txt for k in ["Sales", "sales", "Turnover", "2015", "2016", "2017", "2018", "2019"]):
                for l in txt.splitlines():
                    if re.search(r"201[4-9]|202[0-5]|Sales|sales|€\d", l) and re.search(r"\d", l):
                        print(f"  p.{idx}: {l.strip()[:120]}")


def inspect_ch():
    print("\n=== CH SWISSLOS & LORO ===")
    for fn in sorted(RAW.glob("ch_*.pdf")):
        pages = pdf_text(RAW / fn, max_pages=15)
        print(f"--- {fn.name} ---")
        for idx, txt in enumerate(pages, 1):
            for l in txt.splitlines():
                if any(k in l for k in ["Bruttospielertrag", "Gross gaming", "Umsatz", "Spieleinsätze", "Revenus bruts", "Mises", "Chiffre", "Bénéfice", "Total", "Produit brut"]):
                    if re.search(r"\d[\d'.,\s]{2,}", l):
                        print(f"  p.{idx}: {l.strip()[:120]}")


def inspect_es():
    print("\n=== ES CEJUEGO ===")
    for fn in ["es_cejuego_anuario_2022.pdf", "es_cejuego_anuario_2023.pdf", "es_cejuego_anuario_2024.pdf"]:
        pages = pdf_text(RAW / fn, max_pages=25)
        print(f"--- {fn} ---")
        for idx, txt in enumerate(pages, 1):
            if "SELAE" in txt and ("ONCE" in txt or "Jugadas" in txt or "Cantidades" in txt or "2018" in txt or "2019" in txt):
                for l in txt.splitlines():
                    if any(k in l for k in ["SELAE", "ONCE", "Loter", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024"]):
                        if re.search(r"\d", l):
                            print(f"  p.{idx}: {l.strip()[:120]}")


def inspect_sg():
    print("\n=== SG SINGAPORE POOLS ===")
    for fn in sorted(RAW.glob("sg_pools_ar_*.pdf")):
        if fn.stat().st_size < 100_000:
            print(f"  SKIP small/HTML: {fn.name} ({fn.stat().st_size} B)")
            continue
        pages = pdf_text(RAW / fn)
        print(f"--- {fn.name} ({len(pages)} pages) ---")
        for idx, txt in enumerate(pages, 1):
            if any(k in txt for k in ["Turnover", "turnover", "Revenue", "revenue", "Lottery", "Sports", "Sales", "Statement of Comprehensive"]):
                for l in txt.splitlines():
                    if any(k in l for k in ["Turnover", "turnover", "Revenue", "revenue", "betting", "Betting", "Lottery", "lottery", "million", "billion", "$"]):
                        if re.search(r"\d", l):
                            print(f"  p.{idx}: {l.strip()[:120]}")


def inspect_co():
    print("\n=== CO COLJUEGOS ===")
    data = json.loads((RAW / "co_coljuegos_ventas_loterias_2zg4_ahca.json").read_text())
    df = pd.DataFrame(data)
    print("Cols:", df.columns.tolist(), "Rows:", len(df))
    print(df.head(5))
    yr_col = [c for c in df.columns if "ano" in c.lower() or "a_o" in c.lower() or "year" in c.lower() or "fecha" in c.lower()]
    val_col = [c for c in df.columns if "venta" in c.lower() or "valor" in c.lower()]
    print("yr_col:", yr_col, "val_col:", val_col)
    if yr_col and val_col:
        df["val"] = pd.to_numeric(df[val_col[0]], errors="coerce")
        df["yr"] = df[yr_col[0]].astype(str).str[:4]
        g = df.groupby("yr").agg(n=("val", "count"), total=("val", "sum"), med=("val", "median"), mx=("val", "max"))
        print(g.to_string())


if __name__ == "__main__":
    print("=== US CENSUS ===")
    us = parse_us_census()
    print(f"US count={len(us)}: { {k: round(v/1e9, 3) for k, v in us.items()} }")
    inspect_au()
    inspect_co()
    inspect_ie()
    inspect_es()
    inspect_no()
    inspect_se()
    inspect_ch()
    inspect_hk()
    inspect_sg()
