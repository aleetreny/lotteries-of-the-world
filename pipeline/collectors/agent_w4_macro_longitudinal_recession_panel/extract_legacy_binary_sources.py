"""Extract legacy binary lottery files (.mdb and .xls) using access-parser and xlrd.

Run via:
    uv run --with xlrd --with access-parser python3 pipeline/collectors/agent_w4_macro_longitudinal_recession_panel/extract_legacy_binary_sources.py

Emits a single JSON document to stdout containing:
  - us_census_mdb: 1973-1991 US state-administered lottery Z51/Z52/Z54 (in exact USD)
  - us_census_xls: 1995-1998 US state-administered lottery sales/prizes/proceeds (in exact USD)
  - lv_iaui_izlozes: 2010-2025 Latvia IAUI numbers + instant lotteries gross sales (in exact EUR)
"""
from __future__ import annotations

import json
import re
import tempfile
import zipfile
from pathlib import Path

import xlrd
from access_parser import AccessParser

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "agent_w4_macro_longitudinal_recession_panel"


def extract_us_mdb() -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    zpath = RAW_DIR / "us_census_State_Govt_Fin.zip"
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(zpath) as zf:
            mdb_name = [n for n in zf.namelist() if n.lower().endswith(".mdb")][0]
            zf.extract(mdb_name, td)
            db = AccessParser(str(Path(td) / mdb_name))
            tbl = db.parse_table("4_Debt_and_Cash_&_Securities")
            sc_col = "State Code"
            yr_col = "Year4"
            z51_col = "Lottery-Ticket Sales (Z51)"
            z52_col = "Lottery-Prizes Awarded (Z52)"
            z54_col = "Lottery-Net Proceeds (Z54)"
            n = len(tbl[yr_col])
            for i in range(n):
                sc = str(tbl[sc_col][i]).strip()
                yr_raw = tbl[yr_col][i]
                z51 = tbl[z51_col][i]
                if sc not in ("0", "00") or yr_raw is None or z51 is None:
                    continue
                yr = int(round(float(yr_raw)))
                val_z51 = float(z51)
                if 1973 <= yr <= 1992 and val_z51 > 0:
                    z52 = tbl[z52_col][i]
                    z54 = tbl[z54_col][i]
                    out[str(yr)] = {
                        "sales_usd": round(val_z51 * 1000.0, 2),
                        "prizes_usd": round(float(z52) * 1000.0, 2) if z52 is not None else None,
                        "proceeds_usd": round(float(z54) * 1000.0, 2) if z54 is not None else None,
                    }
    return out


def extract_us_xls() -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    files = {
        1995: "us_census_95lottery.xls",
        1996: "us_census_96lottery.xls",
        1997: "us_census_97lottery.xls",
        1998: "us_census_98lottery.xls",
    }
    for yr, fn in files.items():
        wb = xlrd.open_workbook(str(RAW_DIR / fn))
        sh = wb.sheet_by_index(0)
        for r in range(sh.nrows):
            row = [sh.cell_value(r, c) for c in range(sh.ncols)]
            label = str(row[0]).strip().lower()
            if label in ("u.s. totals", "total", "us total", "united states"):
                nums = [float(x) for x in row[1:] if isinstance(x, (int, float))]
                if len(nums) >= 4:
                    out[str(yr)] = {
                        "sales_usd": round(nums[0] * 1000.0, 2),
                        "prizes_usd": round(nums[1] * 1000.0, 2),
                        "admin_usd": round(nums[2] * 1000.0, 2),
                        "proceeds_usd": round(nums[3] * 1000.0, 2),
                    }
                    break
    return out


def extract_lv_iaui() -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    wb = xlrd.open_workbook(str(RAW_DIR / "lv_iaui_izlozes_2010_2025.xls"))
    sh = wb.sheet_by_index(0)
    for r in range(1, sh.nrows):
        yr_str = str(sh.cell_value(r, 0)).strip()
        m = re.search(r"(20\d{2})", yr_str)
        if not m:
            continue
        yr = int(m.group(1))
        profit = float(sh.cell_value(r, 1))
        num_lot = float(sh.cell_value(r, 2))
        mom_lot = float(sh.cell_value(r, 3))
        out[str(yr)] = {
            "sales_eur": round(num_lot + mom_lot, 2),
            "numbers_eur": round(num_lot, 2),
            "instant_eur": round(mom_lot, 2),
            "profit_eur": round(profit, 2),
        }
    return out


def main() -> None:
    payload = {
        "us_census_mdb": extract_us_mdb(),
        "us_census_xls": extract_us_xls(),
        "lv_iaui_izlozes": extract_lv_iaui(),
    }
    print(json.dumps(payload, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
