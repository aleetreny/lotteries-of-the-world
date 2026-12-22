"""Supplementary targeted Wikimedia Commons harvest for iconic lottery landmarks & rituals."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_COMMONS = REPO_ROOT / "data" / "raw" / "agent_w2_cultural_heritage_monuments" / "commons"

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": (
            "LotteryAtlas/1.0 (https://zenodo.org; open-science cultural heritage "
            "dataset; mailto:research@lottery-atlas.org)"
        )
    }
)


def api_get(url: str, params: dict[str, Any]) -> dict[str, Any]:
    r = SESSION.get(url, params={**params, "format": "json"}, timeout=25)
    r.raise_for_status()
    return r.json()


def main() -> None:
    extra_titles: dict[str, set[str]] = {}

    # 1. Exact Commons categories for key traditions/icons
    extra_cats = [
        "Category:Sorteo Extraordinario de Navidad",
        "Category:Doña Manolita",
        "Category:La Bruixa d'Or",
        "Category:Edificio El Moro",
        "Category:Mifal HaPayis",
        "Category:Lotto 6 aus 49",
        "Category:GlücksSpirale",
        "Category:Nishi-Ginza Chance Center",
        "Category:Tomikuji",
        "Category:Powerball",
        "Category:Mega Millions",
        "Category:EuroMillions",
        "Category:Eurojackpot",
        "Category:Lotto (Italy)",
        "Category:SuperEnalotto",
        "Category:Smorfia",
        "Category:Milli Piyango",
        "Category:Loteria Nacional (Mexico)",
        "Category:Lotería Nacional de México",
        "Category:ONCE (Spain)",
        "Category:Staatsloterij",
        "Category:Deutscher Lotto- und Totoblock",
        "Category:Lottery in South Korea",
        "Category:Lotteries in South Korea",
        "Category:Lottery in Singapore",
        "Category:Singapore Pools",
        "Category:Lottery in Malaysia",
        "Category:Lottery in Greece",
        "Category:OPAP",
        "Category:Lottery in Spain",
        "Category:Lottery machines",
    ]
    for cat in extra_cats:
        data = api_get(
            COMMONS_API,
            {
                "action": "query",
                "list": "categorymembers",
                "cmtitle": cat,
                "cmtype": "file",
                "cmlimit": "20",
            },
        )
        members = data.get("query", {}).get("categorymembers", [])
        if members:
            print(f"[cat] {cat}: {len(members)} files")
        for m in members:
            extra_titles.setdefault(m["title"], set()).add(f"cat:{cat}")
        time.sleep(0.12)

    # 2. Lead images from additional Wikipedia landmark & lottery articles
    wiki_batches = {
        "en": [
            "Romanian Athenaeum",
            "Frans Hals Museum",
            "Falkirk Wheel",
            "Wales Millennium Centre",
            "Royal Opera House",
            "Faneuil Hall",
            "Olympiapark, Munich",
            "O2 Arena (Prague)",
            "Hong Kong University of Science and Technology",
            "Esplanade – Theatres on the Bay",
            "Beijing National Stadium",
            "Tel Aviv Sourasky Medical Center",
            "Hospital Maciel",
            "University of Concepción",
            "Panthéon",
            "Saint-Sulpice, Paris",
            "Royal Melbourne Hospital",
            "Royal Brisbane and Women's Hospital",
            "National Lottery Heritage Fund",
            "Tomb of Ferdowsi",
            "Dartmouth Hall",
            "Mountain Road Lottery",
        ],
        "es": [
            "Edificio El Moro",
            "Real Hospicio de San Fernando",
            "Hospital San Juan de Dios (San José)",
            "Hospital Luis Vernaza",
            "Colegio de San Ildefonso (Madrid)",
            "Lotería Nacional de España",
            "Sorteo Extraordinario de Navidad",
        ],
        "ja": [
            "富籤",
            "宝くじ",
            "西銀座チャンスセンター",
        ],
        "de": [
            "Lotto 6 aus 49",
            "GlücksSpirale",
        ],
        "it": [
            "Smorfia",
            "Gioco del lotto",
        ],
        "tr": [
            "Milli Piyango",
            "Nimet Abla",
        ],
        "he": [
            "מפעל הפיס",
        ],
        "ko": [
            "로또 6/45",
        ],
    }
    for lang, titles in wiki_batches.items():
        api = f"https://{lang}.wikipedia.org/w/api.php"
        data = api_get(
            api,
            {
                "action": "query",
                "titles": "|".join(titles),
                "prop": "pageimages|images",
                "piprop": "name",
                "imlimit": "12",
                "redirects": "1",
            },
        )
        for pid, pdata in data.get("query", {}).get("pages", {}).items():
            if int(pid) < 0:
                continue
            pt = pdata.get("title", "")
            pi = pdata.get("pageimage")
            if pi:
                extra_titles.setdefault(f"File:{pi.replace('_', ' ')}", set()).add(f"{lang}wiki_lead:{pt}")
            if lang in ("ja", "it", "tr", "he", "ko", "de", "es") or "lottery" in pt.lower():
                for im in pdata.get("images", []):
                    t = im.get("title", "")
                    if ":" in t:
                        t = "File:" + t.split(":", 1)[1]
                    if t.lower().endswith((".jpg", ".jpeg", ".png", ".tif", ".tiff")):
                        extra_titles.setdefault(t, set()).add(f"{lang}wiki_img:{pt}")
        time.sleep(0.15)

    # Filter out obvious icons
    good_exts = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp")
    skip_words = ("commons-logo", "wiki", "symbol_", "ambox", "flag_of_", "coat_of_arms", "edit-clear", "oojs_ui", "question_book")
    clean_titles = [
        t for t in sorted(extra_titles.keys())
        if t.lower().endswith(good_exts) and not any(sw in t.lower() for sw in skip_words)
    ]
    print(f"Fetching imageinfo for {len(clean_titles)} extra candidates...")

    extra_records: dict[str, Any] = {}
    for i in range(0, len(clean_titles), 40):
        batch = clean_titles[i : i + 40]
        bnum = (i // 40) + 1
        data = api_get(
            COMMONS_API,
            {
                "action": "query",
                "titles": "|".join(batch),
                "prop": "imageinfo",
                "iiprop": "url|size|mime|extmetadata|timestamp|user",
                "iiurlwidth": "800",
            },
        )
        (RAW_COMMONS / f"commons_extra_batch_{bnum:02d}.json").write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        for pid, pdata in data.get("query", {}).get("pages", {}).items():
            if int(pid) < 0:
                continue
            title = pdata.get("title", "")
            ii = (pdata.get("imageinfo") or [{}])[0]
            if not ii or not ii.get("url"):
                continue
            ext = ii.get("extmetadata") or {}
            extra_records[title] = {
                "pageid": pdata.get("pageid"),
                "title": title,
                "discovered_via": sorted(extra_titles.get(title, set())),
                "url": ii.get("url", ""),
                "thumburl": ii.get("thumburl", ""),
                "width": ii.get("width"),
                "height": ii.get("height"),
                "mime": ii.get("mime", ""),
                "license_short": (ext.get("LicenseShortName") or {}).get("value", ""),
                "license_url": (ext.get("LicenseUrl") or {}).get("value", ""),
                "usage_terms": (ext.get("UsageTerms") or {}).get("value", ""),
                "artist": (ext.get("Artist") or {}).get("value", ""),
                "date_original": (ext.get("DateTimeOriginal") or {}).get("value", ""),
                "description": (ext.get("ImageDescription") or {}).get("value", ""),
                "nonfree": (ext.get("NonFree") or {}).get("value", ""),
            }
        time.sleep(0.2)

    out_path = RAW_COMMONS / "commons_extra_parsed.json"
    out_path.write_text(json.dumps(extra_records, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"DONE extra harvest: {len(extra_records)} valid Commons files saved to {out_path}")
    for k, v in sorted(extra_records.items()):
        if not v.get("nonfree") and (v.get("width") or 0) >= 400:
            print(f"  {v['license_short']:16s} | {v['width']}x{v['height']} | {k[:80]} | {v['discovered_via'][0]}")


if __name__ == "__main__":
    main()
