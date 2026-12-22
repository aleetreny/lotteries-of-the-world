"""Step 2: Fetch multi-decade Philippines PCSO & Malaysia Sports Toto 6/xx archives from Lottolyzer."""

from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w2_apac_africa_expansion"
RAW_DIR = DATA_RAW / AGENT_SLUG / "lottolyzer"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

SERIES: list[dict[str, Any]] = [
    # Philippines PCSO 6-ball flagships (2008/2010/2015 - 2026)
    {
        "source_id": f"{AGENT_SLUG}_ll_ph_642",
        "game_id": "ph_lotto_642",
        "slug": "philippines/lotto-6_slash_42",
        "title": "Philippines PCSO Lotto 6/42 Complete Archive 2008-2026 (Lottolyzer)",
        "pages_hint": 55,
    },
    {
        "source_id": f"{AGENT_SLUG}_ll_ph_645",
        "game_id": "ph_mega_lotto_645",
        "slug": "philippines/mega-lotto-6_slash_45",
        "title": "Philippines PCSO Mega Lotto 6/45 Complete Archive 2008-2026 (Lottolyzer)",
        "pages_hint": 58,
    },
    {
        "source_id": f"{AGENT_SLUG}_ll_ph_649",
        "game_id": "ph_super_lotto_649",
        "slug": "philippines/super-lotto-6_slash_49",
        "title": "Philippines PCSO Super Lotto 6/49 Complete Archive 2008-2026 (Lottolyzer)",
        "pages_hint": 56,
    },
    {
        "source_id": f"{AGENT_SLUG}_ll_ph_655",
        "game_id": "ph_grand_lotto_655",
        "slug": "philippines/grand-lotto-6_slash_55",
        "title": "Philippines PCSO Grand Lotto 6/55 Complete Archive 2010-2026 (Lottolyzer)",
        "pages_hint": 51,
    },
    {
        "source_id": f"{AGENT_SLUG}_ll_ph_658",
        "game_id": "ph_ultra_lotto_658",
        "slug": "philippines/ultra-lotto-6_slash_58",
        "title": "Philippines PCSO Ultra Lotto 6/58 Complete Archive 2015-2026 (Lottolyzer)",
        "pages_hint": 34,
    },
    # Malaysia Sports Toto 6/xx flagships (2009/2010/2017 - 2026)
    {
        "source_id": f"{AGENT_SLUG}_ll_my_supreme_658",
        "game_id": "my_sports_toto_658",
        "slug": "malaysia/supreme-toto",
        "title": "Malaysia Sports Toto Supreme Toto 6/58 Complete Archive 2010-2026 (Lottolyzer)",
        "pages_hint": 57,
    },
    {
        "source_id": f"{AGENT_SLUG}_ll_my_power_655",
        "game_id": "my_sports_toto_655",
        "slug": "malaysia/power-toto",
        "title": "Malaysia Sports Toto Power Toto 6/55 Complete Archive 2009-2026 (Lottolyzer)",
        "pages_hint": 58,
    },
    {
        "source_id": f"{AGENT_SLUG}_ll_my_star_650",
        "game_id": "my_sports_toto_650",
        "slug": "malaysia/star-toto",
        "title": "Malaysia Sports Toto Star Toto 6/50 Complete Archive 2017-2026 (Lottolyzer)",
        "pages_hint": 30,
    },
]


def fetch_series(item: dict[str, Any], workers: int = 6) -> dict[str, Any]:
    slug = item["slug"]
    dest = RAW_DIR / f"{item['game_id']}.json"
    if dest.exists() and dest.stat().st_size > 1000:
        data = json.loads(dest.read_text(encoding="utf-8"))
        print(f"  [SKIP] {item['game_id']:22s} ({data.get('row_count', 0):,} rows)")
        return {
            **item,
            "status": "ok",
            "url": data["base_url"],
            "local_path": str(dest.relative_to(REPO_ROOT)),
            "file_bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "accessed_at": data.get("accessed_at", utc_now_iso()),
            "license_or_terms": "Official Public Draw Results (Facts) via Lottolyzer",
            "zenodo_tier": "public_facts_only",
            "notes": f"{data.get('row_count', 0)} raw rows across {data.get('total_pages', 0)} pages.",
        }

    def fetch_page(p: int) -> tuple[int, list[list[str]], str]:
        url = f"https://en.lottolyzer.com/history/{slug}/page/{p}/per-page/50/summary-view"
        for attempt in range(1, 4):
            try:
                r = requests.get(url, headers=HEADERS, timeout=20)
                if r.status_code != 200:
                    time.sleep(1.0 * attempt)
                    continue
                soup = BeautifulSoup(r.text, "html.parser")
                title = soup.title.get_text(strip=True) if soup.title else ""
                rows = []
                for tr in soup.select("table#summary-table tbody tr"):
                    cells = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
                    if cells and cells[0] != "No records found":
                        rows.append(cells)
                return p, rows, title
            except Exception:
                time.sleep(1.5 * attempt)
        return p, [], ""

    # Confirm exact last page via quick binary search around hint
    lo, hi = 1, item["pages_hint"]
    _, r_hi, _ = fetch_page(hi)
    while r_hi:
        lo = hi
        hi = int(hi * 1.4) + 3
        _, r_hi, _ = fetch_page(hi)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        _, r_mid, _ = fetch_page(mid)
        if r_mid:
            lo = mid
        else:
            hi = mid - 1
    total_pages = lo
    print(f"  [LL {item['game_id']:20s}] {total_pages} pages; downloading...")

    pages_data: dict[int, list[list[str]]] = {}
    title_seen = ""
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(fetch_page, p): p for p in range(1, total_pages + 1)}
        for fut in as_completed(futs):
            p, rows, title = fut.result()
            if title and not title_seen:
                title_seen = title
            pages_data[p] = rows

    ordered_rows: list[list[str]] = []
    for p in range(1, total_pages + 1):
        ordered_rows.extend(pages_data.get(p, []))

    base_url = f"https://en.lottolyzer.com/history/{slug}/page/1/per-page/50/summary-view"
    payload = {
        "game_id": item["game_id"],
        "slug": slug,
        "base_url": base_url,
        "title": title_seen,
        "total_pages": total_pages,
        "accessed_at": utc_now_iso(),
        "row_count": len(ordered_rows),
        "rows": ordered_rows,
    }
    dest.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"  [OK] {item['game_id']:22s} {len(ordered_rows):,} rows ({dest.stat().st_size:,} B)")
    return {
        **item,
        "status": "ok",
        "url": base_url,
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": payload["accessed_at"],
        "license_or_terms": "Official Public Draw Results (Facts) via Lottolyzer",
        "zenodo_tier": "public_facts_only",
        "notes": f"{len(ordered_rows)} raw rows across {total_pages} pages.",
    }


def main() -> None:
    manifest = []
    for item in SERIES:
        manifest.append(fetch_series(item, workers=6))
    log_path = DATA_RAW / AGENT_SLUG / "lottolyzer_manifest.json"
    log_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    tot_b = sum(m["file_bytes"] for m in manifest)
    print(f"\nLottolyzer done: {len(manifest)} series ({tot_b / (1024*1024):.2f} MB) -> {log_path}")


if __name__ == "__main__":
    main()
