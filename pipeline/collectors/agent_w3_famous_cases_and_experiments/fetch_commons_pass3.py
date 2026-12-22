"""Pass 3: Hyper-targeted Wikimedia Commons query for Spanish El Gordo bombo,
Nimet Abla Istanbul, African & Latin American lottery tickets/booths, and
University of Iceland / Olympiapark Munich / Cadiz Oratorio monuments.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
COMMONS_DIR = REPO_ROOT / "data" / "raw" / "agent_w3_famous_cases_and_experiments" / "commons"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": (
            "LotteryAtlas/1.0 (https://zenodo.org; open-science archival research; "
            "mailto:research@lottery-atlas.org)"
        )
    }
)


def api_get(params: dict[str, Any]) -> dict[str, Any]:
    for attempt in range(3):
        try:
            r = SESSION.get(COMMONS_API, params={**params, "format": "json"}, timeout=20)
            r.raise_for_status()
            return r.json()
        except Exception:
            time.sleep(1.5)
    return {}


def main() -> None:
    existing_df = pd.read_csv(REPO_ROOT / "data" / "curated" / "archival_media_manifest.csv")
    p1 = json.loads((COMMONS_DIR / "commons_w3_expansion_imageinfo.json").read_text(encoding="utf-8"))
    p2 = json.loads((COMMONS_DIR / "commons_w3_pass2_imageinfo.json").read_text(encoding="utf-8"))
    already = set(existing_df["commons_file_title"].dropna().astype(str)) | set(p1.keys()) | set(p2.keys())

    queries = [
        "Nimet Abla",
        "Bombo loteria navidad",
        "Sorteo Navidad Madrid",
        "University of Iceland",
        "Olympiapark Munich",
        "Oratorio San Felipe Neri Cadiz",
        "Loteria Nacional Cuba",
        "Loteria Nacional Mexico",
        "Billete loteria",
        "Quiniela",
        "Baloto",
        "Loto Maroc",
        "Loterie Nationale Senegal",
        "Lotto South Africa",
        "Lotto balls",
        "Bingo cage",
        "Toto Korea",
        "Lotto 645 Korea",
        "Singapore Pools",
        "Irish National Lottery",
        "Tabaccheria",
        "Lotto Annahmestelle",
        "Sodeto",
    ]
    found: dict[str, str] = {}
    for q in queries:
        data = api_get(
            {
                "action": "query",
                "list": "search",
                "srsearch": q,
                "srnamespace": "6",
                "srlimit": "15",
            }
        )
        for h in data.get("query", {}).get("search", []):
            t = h["title"]
            if t not in already and t.lower().endswith((".jpg", ".jpeg", ".png", ".tif")):
                found[t] = q
        time.sleep(0.1)

    # Also check specific direct categories
    for cat in [
        "Category:Lotteries in Mexico",
        "Category:Lotteries in Cuba",
        "Category:Lotteries in Turkey",
        "Category:Lotteries in South Korea",
        "Category:Lotteries in Colombia",
        "Category:Lotteries in Argentina",
        "Category:Lotteries in Panama",
        "Category:Lotteries in Peru",
        "Category:Lotteries in Morocco",
        "Category:Lotteries in Ghana",
        "Category:Lotteries in Nigeria",
        "Category:Lotteries in Kenya",
        "Category:Lotteries in Egypt",
        "Category:Lotteries in South Africa",
        "Category:Lottery drawing machines",
        "Category:Sorteo Extraordinario de Navidad",
    ]:
        data = api_get(
            {
                "action": "query",
                "list": "categorymembers",
                "cmtitle": cat,
                "cmtype": "file",
                "cmlimit": "20",
            }
        )
        for m in data.get("query", {}).get("categorymembers", []):
            t = m.get("title", "")
            if m.get("ns") == 6 and t not in already and t.lower().endswith((".jpg", ".jpeg", ".png", ".tif")):
                found[t] = cat
        time.sleep(0.1)

    titles = sorted(found.keys())
    print(f"[pass3] Checking {len(titles)} candidates...")
    records: dict[str, Any] = {}
    for i in range(0, len(titles), 20):
        chunk = titles[i : i + 20]
        data = api_get(
            {
                "action": "query",
                "titles": "|".join(chunk),
                "prop": "imageinfo",
                "iiprop": "url|size|mime|extmetadata",
                "iiurlwidth": "960",
            }
        )
        for pid, p in (data.get("query", {}).get("pages", {}) or {}).items():
            title = p.get("title", "")
            ii = (p.get("imageinfo") or [None])[0]
            if not ii or not title or title in already:
                continue
            ext = ii.get("extmetadata") or {}
            lic = (ext.get("LicenseShortName") or {}).get("value", "")
            if not any(
                lic.startswith(pfx)
                for pfx in ("Public domain", "CC0", "CC BY", "CC-BY", "No restrictions")
            ):
                continue
            w = ii.get("width") or 0
            h = ii.get("height") or 0
            if w < 500 or h < 350:
                continue
            records[title] = {
                "title": title,
                "url": ii.get("url", ""),
                "thumburl": ii.get("thumburl", ""),
                "width": w,
                "height": h,
                "mime": ii.get("mime", ""),
                "license_short": lic,
                "license_url": (ext.get("LicenseUrl") or {}).get("value", ""),
                "artist": (ext.get("Artist") or {}).get("value", ""),
                "datetime_original": (ext.get("DateTimeOriginal") or {}).get("value", ""),
                "object_name": (ext.get("ObjectName") or {}).get("value", ""),
                "description": (ext.get("ImageDescription") or {}).get("value", ""),
                "discovered_via": [found[title]],
            }
        time.sleep(0.15)

    out = COMMONS_DIR / "commons_w3_pass3_imageinfo.json"
    out.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[pass3] Saved {len(records)} additional verified NEW open-license candidates -> {out}")
    for t, r in sorted(records.items()):
        print(f"  {t} | {r['width']}x{r['height']} | {r['license_short']} | via={r['discovered_via'][0]}")


if __name__ == "__main__":
    main()
