"""Download official EL sector reports (PDFs 2019-2024), EL regular members, and WLA member/compendium pages."""

from __future__ import annotations

import sys
from pathlib import Path
import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "agent_global_registry"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "LotteryAtlasResearchBot/1.0 (https://zenodo.org; open-science-dataset)",
}

TARGETS = [
    # European Lotteries official reports (2019-2024)
    ("el_report_2024.pdf", "https://www.european-lotteries.org/sites/default/files/2026-03/EL%20Report%202024%20-%20Aggregated%20version_Final.pdf"),
    ("el_report_2023.pdf", "https://www.european-lotteries.org/system/files/2025-02/24155%20EL%20Report%202023%20-%20aggregated-v2F_FINAL.pdf"),
    ("el_report_2022.pdf", "https://www.european-lotteries.org/system/files/2024-01/_Report%20on%20the%20Lottery%20Sector%20in%20Europe%202022_1.pdf"),
    ("el_report_2021.pdf", "https://www.european-lotteries.org/system/files/2023-01/_Report%20on%20the%20Lottery%20Sector%20in%20Europe%202021_1.pdf"),
    ("el_report_2020.pdf", "https://www.european-lotteries.org/system/files/2022-01/EL%20Report%20on%20the%20Lottery%20Sector%20in%20Europe%202020.pdf"),
    ("el_report_2019.pdf", "https://www.european-lotteries.org/system/files/2021-02/Report%20on%20the%20Lottery%20Sector%20in%20Europe%202019_PUBLIC%20Version.pdf"),
    ("el_regular_members.html", "https://www.european-lotteries.org/members/regular-members"),
    # WLA official member & compendium pages
    ("wla_lottery_members.html", "https://world-lotteries.org/stakeholders/membership/lottery-members"),
    ("wla_data_compendium.html", "https://world-lotteries.org/news-publications/data-compendium"),
    ("wla_compendium_charts.html", "https://world-lotteries.org/news-publications/data-compendium/charts-and-tables"),
    ("wla_compendium_reports.html", "https://world-lotteries.org/news-publications/data-compendium/compendium-reports"),
    ("wla_regular_member_entries.html", "https://world-lotteries.org/news-publications/data-compendium/regular-member-entries"),
]


def main() -> None:
    for fname, url in TARGETS:
        out = RAW_DIR / fname
        try:
            r = requests.get(url, headers=HEADERS, timeout=60, allow_redirects=True)
            r.raise_for_status()
            out.write_bytes(r.content)
            print(f"[OK] {fname}: {len(r.content):,} bytes (type={r.headers.get('content-type','')}) from {r.url}")
        except Exception as exc:
            print(f"[ERR] {fname} ({url}): {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
