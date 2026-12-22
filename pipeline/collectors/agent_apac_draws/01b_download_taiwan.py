"""Step 1b: Download Taiwan Lottery historical draw archives from pilio.idv.tw.

Covers:
  - Taiwan Big Lotto 6/49 (大樂透, since Jan 2004)
  - Taiwan Super Lotto 6/38 + 1/8 (威力彩, since Jan 2008)
  - Taiwan Daily Cash 539 (今彩539, since Jan 2007)

Saves raw extracted page tables as JSONL inside data/raw/agent_apac_draws/tw/
and updates data/raw/agent_apac_draws/download_log_tw.json with SHA-256 checksums.
"""

from __future__ import annotations

import concurrent.futures
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
from pipeline.schema import sha256_file, utc_now_iso

RAW_TW = REPO_ROOT / "data" / "raw" / "agent_apac_draws" / "tw"
RAW_TW.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
}

GAMES = [
    {
        "source_id": "agent_apac_draws_tw_lotto649_pilio",
        "slug": "tw_lotto649",
        "title": "Taiwan Lottery Big Lotto 6/49 Historical Draws 2004-2026 (pilio.idv.tw)",
        "base_url": "https://www.pilio.idv.tw/ltobig/list.asp",
        "filename": "pilio_tw_lotto649_raw.jsonl",
        "has_bonus": True,
    },
    {
        "source_id": "agent_apac_draws_tw_superlotto_pilio",
        "slug": "tw_super_lotto",
        "title": "Taiwan Lottery Super Lotto 6/38+1/8 Historical Draws 2008-2026 (pilio.idv.tw)",
        "base_url": "https://www.pilio.idv.tw/lto/list.asp",
        "filename": "pilio_tw_superlotto_raw.jsonl",
        "has_bonus": True,
    },
    {
        "source_id": "agent_apac_draws_tw_dailycash539_pilio",
        "slug": "tw_daily_cash_539",
        "title": "Taiwan Lottery Daily Cash 539 Historical Draws 2007-2026 (pilio.idv.tw)",
        "base_url": "https://www.pilio.idv.tw/lto539/list.asp",
        "filename": "pilio_tw_dailycash539_raw.jsonl",
        "has_bonus": False,
    },
]

DATE_RE = re.compile(r"(\d{2})/(\d{2})\s+(\d{2})\(")


def fetch_page(session: requests.Session, base_url: str, page: int, has_bonus: bool) -> list[dict[str, Any]]:
    url = f"{base_url}?indexpage={page}&orderby=new"
    for attempt in range(4):
        try:
            r = session.get(url, headers=HEADERS, timeout=20)
            if r.status_code == 200 and len(r.content) > 1000:
                r.encoding = "utf-8"
                soup = BeautifulSoup(r.text, "html.parser")
                rows_out = []
                for tr in soup.find_all("tr"):
                    tds = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
                    if len(tds) < 2:
                        continue
                    m = DATE_RE.search(tds[0])
                    if not m:
                        continue
                    mm, dd, yy = int(m.group(1)), int(m.group(2)), int(m.group(3))
                    yyyy = 2000 + yy if yy < 90 else 1900 + yy
                    draw_date = f"{yyyy:04d}-{mm:02d}-{dd:02d}"
                    nums = [int(x) for x in re.findall(r"\d+", tds[1])]
                    bonus = []
                    if has_bonus and len(tds) >= 3:
                        bonus = [int(x) for x in re.findall(r"\d+", tds[2])]
                    rows_out.append(
                        {
                            "page": page,
                            "raw_date": tds[0],
                            "draw_date": draw_date,
                            "main_numbers": nums,
                            "bonus_numbers": bonus,
                        }
                    )
                return rows_out
        except Exception:
            pass
        time.sleep(0.8 * (attempt + 1))
    return []


def download_game(cfg: dict[str, Any]) -> dict[str, Any]:
    session = requests.Session()
    r0 = session.get(cfg["base_url"], headers=HEADERS, timeout=20)
    r0.encoding = "utf-8"
    pages = [int(p) for p in re.findall(r"indexpage=(\d+)", r0.text)]
    max_page = max(pages) if pages else 1
    print(f"[{cfg['slug']}] discovered {max_page} pages from {cfg['base_url']}")

    all_rows: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {
            ex.submit(fetch_page, session, cfg["base_url"], p, cfg["has_bonus"]): p
            for p in range(1, max_page + 1)
        }
        done = 0
        for fut in concurrent.futures.as_completed(futs):
            rows = fut.result()
            all_rows.extend(rows)
            done += 1
            if done % 50 == 0 or done == max_page:
                print(f"  [{cfg['slug']}] {done}/{max_page} pages -> {len(all_rows)} rows")

    # Sort chronologically and deduplicate by (draw_date, main_numbers, bonus_numbers)
    seen = set()
    deduped = []
    for row in sorted(all_rows, key=lambda x: (x["draw_date"], x["page"])):
        key = (row["draw_date"], tuple(row["main_numbers"]), tuple(row["bonus_numbers"]))
        if key not in seen:
            seen.add(key)
            deduped.append(row)

    out_path = RAW_TW / cfg["filename"]
    with out_path.open("w", encoding="utf-8") as f:
        for row in deduped:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    return {
        "source_id": cfg["source_id"],
        "title": cfg["title"],
        "url": cfg["base_url"],
        "local_path": str(out_path.relative_to(REPO_ROOT)),
        "file_bytes": out_path.stat().st_size,
        "sha256": sha256_file(out_path),
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Official Public Draw Results (Facts) via pilio.idv.tw mirror",
        "zenodo_tier": "public_facts_only",
        "record_count": len(deduped),
        "notes": f"Paginated HTML scrape of {max_page} pages; span {deduped[0]['draw_date'] if deduped else ''}..{deduped[-1]['draw_date'] if deduped else ''}.",
    }


def main() -> None:
    manifest = []
    for cfg in GAMES:
        info = download_game(cfg)
        manifest.append(info)
        print(
            f"[OK] {info['source_id']} rows={info['record_count']} bytes={info['file_bytes']:,} ({info['notes']})"
        )
    log_path = RAW_TW.parent / "download_log_tw.json"
    log_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
