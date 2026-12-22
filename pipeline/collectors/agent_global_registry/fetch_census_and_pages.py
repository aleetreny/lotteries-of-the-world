"""Download US Census State Lottery XLSX tables (2018-2023), all EL member pages (0-4), and NASPL members."""

from __future__ import annotations

import sys
from pathlib import Path
import requests
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "agent_global_registry"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "LotteryAtlasResearchBot/1.0 (https://zenodo.org; open-science-dataset)"}


def dl(url: str, fname: str) -> Path | None:
    out = RAW_DIR / fname
    try:
        r = requests.get(url, headers=HEADERS, timeout=40)
        r.raise_for_status()
        out.write_bytes(r.content)
        print(f"[OK] {fname}: {len(r.content):,} bytes")
        return out
    except Exception as exc:
        print(f"[ERR] {fname}: {exc}", file=sys.stderr)
        return None


def main() -> None:
    # 1. EL regular members all pages 0..4
    for p in range(5):
        dl(f"https://www.european-lotteries.org/members/regular-members?page={p}", f"el_regular_members_p{p}.html")

    # 2. NASPL lottery members page
    dl("https://www.naspl.org/naspl-lottery-members", "naspl_lottery_members.html")

    # 3. US Census State Lottery Tables across years (public domain!)
    for yr in range(2017, 2025):
        idx_url = f"https://www2.census.gov/programs-surveys/state/tables/{yr}/"
        try:
            r = requests.get(idx_url, headers=HEADERS, timeout=20)
            if r.status_code != 200:
                print(f"[SKIP] Census {yr}: HTTP {r.status_code}")
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            for a in soup.find_all("a", href=True):
                href = a["href"]
                if "lottery" in href.lower() and (href.lower().endswith(".xlsx") or href.lower().endswith(".xls")):
                    ext = ".xlsx" if href.lower().endswith(".xlsx") else ".xls"
                    dl(idx_url + href, f"us_census_lottery_{yr}{ext}")
        except Exception as exc:
            print(f"[ERR] Census {yr}: {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
