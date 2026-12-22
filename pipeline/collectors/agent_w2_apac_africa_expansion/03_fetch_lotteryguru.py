"""Step 3: Fetch Africa, MENA, Eurasia, Russia, and Malaysia 4D historical draws from LotteryGuru."""

from __future__ import annotations

import json
import re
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
RAW_DIR = DATA_RAW / AGENT_SLUG / "lotteryguru"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

GAMES: list[dict[str, Any]] = [
    # Africa & MENA
    {"key": "mu_loto_6_40", "path": "mauritius-lottery-results/mu-loto/mu-loto-results-history", "title": "Mauritius Lottotech Loto 6/40 Historical Results (LotteryGuru)"},
    {"key": "ma_loto_6_49", "path": "morocco-lottery-results/ma-loto/ma-loto-results-history", "title": "Morocco Loterie Nationale Loto 6/49 Historical Results (LotteryGuru)"},
    {"key": "ci_loto_bonheur_5_90", "path": "ivory-coast-lottery-results/ci-loto-bonheur/ci-loto-bonheur-results-history", "title": "Cote d'Ivoire LONACI Loto Bonheur 5/90 Historical Results (LotteryGuru)"},
    {"key": "ke_lotto", "path": "kenya-lottery-results/ke-lotto-daily/ke-lotto-daily-results-history", "title": "Kenya Daily Lotto Historical Results (LotteryGuru)"},
    {"key": "ke_lotto_mega_jackpot", "path": "kenya-lottery-results/ke-lotto-mega-jackpot/ke-lotto-mega-jackpot-results-history", "title": "Kenya Lotto Mega Jackpot Historical Results (LotteryGuru)"},
    # Nigeria Baba Ijebu 5/90 flagship daily series (12 major Baba Ijebu 5/90 games)
    {"key": "ng_baba_bingo", "path": "nigeria-lottery-results/ng-bingo-lotto/ng-bingo-lotto-results-history", "title": "Nigeria Premier Lotto Baba Ijebu Bingo 5/90 Results (LotteryGuru)"},
    {"key": "ng_baba_peoples", "path": "nigeria-lottery-results/ng-peoples-lotto/ng-peoples-lotto-results-history", "title": "Nigeria Premier Lotto Baba Ijebu Peoples 5/90 Results (LotteryGuru)"},
    {"key": "ng_baba_diamond", "path": "nigeria-lottery-results/ng-diamond-lotto/ng-diamond-lotto-results-history", "title": "Nigeria Premier Lotto Baba Ijebu Diamond 5/90 Results (LotteryGuru)"},
    {"key": "ng_baba_gold", "path": "nigeria-lottery-results/ng-gold-lotto/ng-gold-lotto-results-history", "title": "Nigeria Premier Lotto Baba Ijebu Gold 5/90 Results (LotteryGuru)"},
    {"key": "ng_baba_club_master", "path": "nigeria-lottery-results/ng-club-master-lotto/ng-club-master-lotto-results-history", "title": "Nigeria Premier Lotto Baba Ijebu Club Master 5/90 Results (LotteryGuru)"},
    {"key": "ng_baba_fortune", "path": "nigeria-lottery-results/ng-fortune-lotto/ng-fortune-lotto-results-history", "title": "Nigeria Premier Lotto Baba Ijebu Fortune 5/90 Results (LotteryGuru)"},
    {"key": "ng_baba_national", "path": "nigeria-lottery-results/ng-national-lotto/ng-national-lotto-results-history", "title": "Nigeria Premier Lotto Baba Ijebu National 5/90 Results (LotteryGuru)"},
    {"key": "ng_baba_royal", "path": "nigeria-lottery-results/ng-royal-lotto/ng-royal-lotto-results-history", "title": "Nigeria Premier Lotto Baba Ijebu Royal 5/90 Results (LotteryGuru)"},
    {"key": "ng_baba_super", "path": "nigeria-lottery-results/ng-super-lotto/ng-super-lotto-results-history", "title": "Nigeria Premier Lotto Baba Ijebu Super 5/90 Results (LotteryGuru)"},
    {"key": "ng_baba_lucky", "path": "nigeria-lottery-results/ng-lucky-lotto/ng-lucky-lotto-results-history", "title": "Nigeria Premier Lotto Baba Ijebu Lucky 5/90 Results (LotteryGuru)"},
    {"key": "ng_baba_midweek", "path": "nigeria-lottery-results/ng-midweek-lotto/ng-midweek-lotto-results-history", "title": "Nigeria Premier Lotto Baba Ijebu Midweek 5/90 Results (LotteryGuru)"},
    {"key": "ng_baba_vag", "path": "nigeria-lottery-results/ng-vag-lotto/ng-vag-lotto-results-history", "title": "Nigeria Premier Lotto Baba Ijebu VAG 5/90 Results (LotteryGuru)"},
    # Mediterranean & Eurasia / CIS
    {"key": "mt_super_5", "path": "malta-lottery-results/mt-super-5/mt-super-5-results-history", "title": "Malta National Lottery Super 5 Historical Results (LotteryGuru)"},
    {"key": "mt_lotto", "path": "malta-lottery-results/mt-lotto/mt-lotto-results-history", "title": "Malta National Lottery Lotto 5/90 Historical Results (LotteryGuru)"},
    {"key": "cy_lotto", "path": "cyprus-lottery-results/cy-lotto/cy-lotto-results-history", "title": "Cyprus OPAP Lotto 6/49 Historical Results (LotteryGuru)"},
    {"key": "kz_loto_6_49", "path": "kazakhstan-lottery-results/kz-loto-6-49/kz-loto-6-49-results-history", "title": "Kazakhstan Satty Zhuldyz Loto 6/49 Historical Results (LotteryGuru)"},
    {"key": "az_meqa_5_36", "path": "azerbaijan-lottery-results/az-meqa-5-36/az-meqa-5-36-results-history", "title": "Azerbaijan Azerlotereya Meqa 5/36 Historical Results (LotteryGuru)"},
    # Russia Stoloto 4/20 & 7/49
    {"key": "ru_gosloto_4_20", "path": "russia-lottery-results/ru-sportloto-4-20/ru-sportloto-4-20-results-history", "title": "Russia Stoloto Sportloto 4/20 Historical Results (LotteryGuru)"},
    {"key": "ru_sportloto_7_49", "path": "russia-lottery-results/ru-sportloto-7-49/ru-sportloto-7-49-results-history", "title": "Russia Stoloto Sportloto 7/49 Historical Results (LotteryGuru)"},
    # Malaysia 4D (Sports Toto 4D, Da Ma Cai 1+3D, Magnum 4D Sep-Dec 2026 catchup)
    {"key": "my_sports_toto_4d", "path": "malaysia-lottery-results/my-sports-toto-4d/my-sports-toto-4d-results-history", "title": "Malaysia Sports Toto 4D Historical Results (LotteryGuru)"},
    {"key": "my_da_ma_cai_1plus3d", "path": "malaysia-lottery-results/my-damacai-4d/my-damacai-4d-results-history", "title": "Malaysia Da Ma Cai 1+3D Historical Results (LotteryGuru)"},
    {"key": "my_magnum_4d_catchup", "path": "malaysia-lottery-results/my-magnum-4d/my-magnum-4d-results-history", "title": "Malaysia Magnum 4D Late-2026 Catchup Results (LotteryGuru)", "max_pages_cap": 6},
]


def parse_lg_page(html: str) -> tuple[list[dict[str, Any]], int]:
    soup = BeautifulSoup(html, "html.parser")
    max_p = 1
    for a in soup.select("a.pagination-link"):
        t = a.get_text(strip=True)
        if t.isdigit():
            max_p = max(max_p, int(t))

    entries: list[dict[str, Any]] = []
    for line in soup.select(".lg-line"):
        dt_el = line.select_one(".lg-date.has-text-right")
        if not dt_el:
            continue
        date_str = dt_el.get_text(" ", strip=True)
        day_el = line.select_one(".lg-day")
        day_str = day_el.get_text(" ", strip=True) if day_el else ""

        # Extract all number groups (uls) in this date block
        groups = []
        for ul in line.select("ul"):
            lis = ul.select("li")
            if not lis:
                continue
            balls = []
            for li in lis:
                val = li.get_text(strip=True)
                cls = li.get("class") or []
                balls.append({"val": val, "rev": ("lg-reversed" in cls)})
            groups.append(balls)

        if not groups:
            continue
        # Optional jackpot text
        jp_el = line.select_one(".lg-jackpot, .lg-prize")
        jp_txt = jp_el.get_text(" ", strip=True) if jp_el else ""
        entries.append({"date_str": date_str, "day": day_str, "groups": groups, "extra_text": jp_txt})
    return entries, max_p


def fetch_game(item: dict[str, Any], workers: int = 5) -> dict[str, Any]:
    key = item["key"]
    base_url = f"https://lotteryguru.com/{item['path']}"
    dest = RAW_DIR / f"{key}.json"
    if dest.exists() and dest.stat().st_size > 500:
        data = json.loads(dest.read_text(encoding="utf-8"))
        print(f"  [SKIP] {key:24s} ({data.get('entry_count', 0):,} date blocks)")
        return {
            "source_id": f"{AGENT_SLUG}_lg_{key}",
            "key": key,
            "title": item["title"],
            "url": base_url,
            "status": "ok",
            "local_path": str(dest.relative_to(REPO_ROOT)),
            "file_bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "accessed_at": data.get("accessed_at", utc_now_iso()),
            "license_or_terms": "Official Public Draw Results (Facts) via LotteryGuru",
            "zenodo_tier": "public_facts_only",
            "notes": f"{data.get('entry_count', 0)} date blocks across {data.get('total_pages', 0)} pages.",
        }

    def get_page(p: int) -> tuple[int, list[dict[str, Any]], int]:
        url = base_url if p == 1 else f"{base_url}?page={p}"
        for attempt in range(1, 4):
            try:
                r = requests.get(url, headers=HEADERS, timeout=20)
                if r.status_code == 200 and "<title>Oh no!</title>" not in r.text:
                    entries, mp = parse_lg_page(r.text)
                    return p, entries, mp
                time.sleep(1.0 * attempt)
            except Exception:
                time.sleep(1.5 * attempt)
        return p, [], 1

    _, p1_entries, total_pages = get_page(1)
    cap = item.get("max_pages_cap")
    if cap is not None:
        total_pages = min(total_pages, int(cap))
    print(f"  [LG {key:22s}] {total_pages:2d} pages (p1={len(p1_entries)} blocks); fetching...")

    pages_map: dict[int, list[dict[str, Any]]] = {1: p1_entries}
    if total_pages > 1:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(get_page, p): p for p in range(2, total_pages + 1)}
            for fut in as_completed(futs):
                p, ents, _ = fut.result()
                pages_map[p] = ents

    all_entries: list[dict[str, Any]] = []
    for p in range(1, total_pages + 1):
        all_entries.extend(pages_map.get(p, []))

    payload = {
        "key": key,
        "url": base_url,
        "total_pages": total_pages,
        "accessed_at": utc_now_iso(),
        "entry_count": len(all_entries),
        "entries": all_entries,
    }
    dest.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"  [OK] {key:24s} {len(all_entries):,} date blocks ({dest.stat().st_size:,} B)")
    return {
        "source_id": f"{AGENT_SLUG}_lg_{key}",
        "key": key,
        "title": item["title"],
        "url": base_url,
        "status": "ok",
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": payload["accessed_at"],
        "license_or_terms": "Official Public Draw Results (Facts) via LotteryGuru",
        "zenodo_tier": "public_facts_only",
        "notes": f"{len(all_entries)} date blocks across {total_pages} pages.",
    }


def main() -> None:
    manifest = []
    for item in GAMES:
        manifest.append(fetch_game(item, workers=5))
    log_path = DATA_RAW / AGENT_SLUG / "lotteryguru_manifest.json"
    log_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    tot_b = sum(m["file_bytes"] for m in manifest)
    print(f"\nLotteryGuru done: {len(manifest)} games ({tot_b / (1024*1024):.2f} MB) -> {log_path}")


if __name__ == "__main__":
    main()
