"""Harvest verified open-license archival & documentary media from Wikimedia Commons API.

Strategy:
1. Traverse Wikimedia Commons lottery categories (`Category:Lotteries in art`,
   `Category:Lotteries by country` + all country subcategories & key depth-2 subcats,
   `Category:Lottery tickets`, `Category:Lottery containers`, etc.).
2. Query English/Spanish/French Wikipedia `pageimages` + `images` on canonical
   lottery history & lottery-funded civic monument articles to discover exact Commons titles.
3. Run targeted Wikimedia Commons searches (with polite rate-limiting).
4. Fetch full `imageinfo` (`url|size|mime|extmetadata`, `iiurlwidth=800`) for all
   discovered candidates and save raw API JSON payloads under
   `data/raw/agent_w2_cultural_heritage_monuments/commons/`.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_COMMONS = REPO_ROOT / "data" / "raw" / "agent_w2_cultural_heritage_monuments" / "commons"
RAW_COMMONS.mkdir(parents=True, exist_ok=True)

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
ENWIKI_API = "https://en.wikipedia.org/w/api.php"
ESWIKI_API = "https://es.wikipedia.org/w/api.php"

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
    params = {**params, "format": "json"}
    for attempt in range(4):
        try:
            r = SESSION.get(url, params=params, timeout=25)
            if r.status_code == 429:
                wait = 2.0 * (attempt + 1)
                time.sleep(wait)
                continue
            r.raise_for_status()
            return r.json()
        except Exception as exc:
            if attempt == 3:
                print(f"  FAILED {url} {params.get('cmtitle') or params.get('srsearch') or params.get('titles')}: {exc}")
                return {}
            time.sleep(1.5 * (attempt + 1))
    return {}


def list_category_members(cat_title: str, cmtype: str = "file|subcat", limit: int = 50) -> list[dict[str, Any]]:
    data = api_get(
        COMMONS_API,
        {
            "action": "query",
            "list": "categorymembers",
            "cmtitle": cat_title,
            "cmtype": cmtype,
            "cmlimit": str(limit),
        },
    )
    return data.get("query", {}).get("categorymembers", [])


def main() -> None:
    discovered: dict[str, set[str]] = {}
    discovery_log: dict[str, Any] = {
        "categories": {},
        "country_subcats": {},
        "wiki_articles": {},
        "commons_searches": {},
    }

    # 1. Core top-level Commons categories
    core_cats = [
        ("Category:Lotteries in art", 50),
        ("Category:Lottery tickets", 50),
        ("Category:Lottery containers", 40),
        ("Category:Lottery advertising", 30),
        ("Category:Kerala State Lotteries", 25),
        ("Category:Golden Casket", 25),
        ("Category:South African National Lottery", 20),
        ("Category:Postcode Lottery Group", 15),
        ("Category:Lottery Museum", 20),
        ("Category:Lotto", 30),
    ]
    for cat, lim in core_cats:
        members = list_category_members(cat, cmtype="file|subcat", limit=lim)
        files = [m["title"] for m in members if m["ns"] == 6]
        subcats = [m["title"] for m in members if m["ns"] == 14]
        discovery_log["categories"][cat] = {"files": files, "subcats": subcats}
        for f in files:
            discovered.setdefault(f, set()).add(f"cat:{cat}")
        print(f"[core] {cat}: {len(files)} files, {len(subcats)} subcats")
        # Also pull up to 12 files from key subcats of Lottery tickets / Loterías
        if cat in ("Category:Lottery tickets", "Category:Lottery containers"):
            for sc in subcats[:12]:
                sm = list_category_members(sc, cmtype="file", limit=15)
                sfiles = [m["title"] for m in sm if m["ns"] == 6]
                for f in sfiles:
                    discovered.setdefault(f, set()).add(f"cat:{sc}")
                time.sleep(0.15)
        time.sleep(0.2)

    # 2. All country subcategories under Category:Lotteries by country
    country_members = list_category_members("Category:Lotteries by country", cmtype="subcat", limit=100)
    country_cats = [m["title"] for m in country_members if m["ns"] == 14]
    print(f"Found {len(country_cats)} country subcategories under Category:Lotteries by country")
    for ccat in country_cats:
        members = list_category_members(ccat, cmtype="file|subcat", limit=30)
        files = [m["title"] for m in members if m["ns"] == 6]
        subcats = [m["title"] for m in members if m["ns"] == 14]
        sub_files_all: list[str] = []
        # Traverse up to 5 subcategories per country (e.g. Lotería de Navidad, Staatsloterij, Takarakuji, Mifal HaPayis)
        for sc in subcats[:6]:
            if "logo" in sc.lower():
                continue
            sm = list_category_members(sc, cmtype="file", limit=15)
            sfiles = [m["title"] for m in sm if m["ns"] == 6]
            sub_files_all.extend(sfiles)
            for f in sfiles:
                discovered.setdefault(f, set()).add(f"cat:{sc}")
            time.sleep(0.12)
        for f in files[:20]:
            discovered.setdefault(f, set()).add(f"cat:{ccat}")
        discovery_log["country_subcats"][ccat] = {
            "files": files[:20],
            "subcats": subcats,
            "subcat_files": sub_files_all,
        }
        print(f"  [country] {ccat}: {len(files)} files + {len(sub_files_all)} subcat files")
        time.sleep(0.15)

    # 3. Canonical Wikipedia articles (pageimages + lead/notable images) for monuments & historical lotteries
    en_articles = [
        "Lottery",
        "Spanish Christmas Lottery",
        "La Primitiva",
        "Staatsloterij",
        "Irish Hospitals' Sweepstake",
        "British Museum",
        "Westminster Bridge",
        "Sydney Opera House",
        "École Militaire",
        "Tate Modern",
        "Eden Project",
        "Angel of the North",
        "London Stadium",
        "Millennium Dome",
        "Olympic Stadium (Montreal)",
        "Museum of New Zealand Te Papa Tongarewa",
        "Ocean Park Hong Kong",
        "National Stadium, Singapore",
        "Trevi Fountain",
        "National Stadium, Warsaw",
        "Jamestown, Virginia",
        "Harvard Hall",
        "Nassau Hall",
        "Connecticut Hall",
        "Belfry of Bruges",
        "Sluis",
        "Mifal HaPayis",
        "Lotería Nacional para la Asistencia Pública",
        "Edificio El Moro",
        "Thai lottery",
        "Takarakuji",
        "Tomikuji",
        "Milli Piyango",
        "La Smorfia",
        "Lotto (Italy)",
        "Mega-Sena",
        "Jogo do Bicho",
        "Louisiana State Lottery Company",
        "Virginia Company",
        "National Lottery (United Kingdom)",
        "Loterie Nationale",
        "Santa Casa da Misericórdia de Lisboa",
        "ONCE",
        "Lotto 6aus49",
        "Powerball",
        "Mega Millions",
        "Hospital San Juan de Dios (San José)",
        "Junta de Beneficencia de Guayaquil",
        "Queensland Golden Casket",
        "Tattersalls",
        "Singapore Pools",
        "Hong Kong Jockey Club",
        "Kerala State Lotteries",
    ]
    # Fetch pageimages (main representative Commons file) in batches of 25
    for i in range(0, len(en_articles), 25):
        batch = en_articles[i : i + 25]
        data = api_get(
            ENWIKI_API,
            {
                "action": "query",
                "titles": "|".join(batch),
                "prop": "pageimages|images",
                "piprop": "name",
                "imlimit": "15",
                "redirects": "1",
            },
        )
        for pid, pdata in data.get("query", {}).get("pages", {}).items():
            ptitle = pdata.get("title", "")
            pi = pdata.get("pageimage")
            imgs = []
            if pi:
                ftitle = f"File:{pi.replace('_', ' ')}"
                discovered.setdefault(ftitle, set()).add(f"enwiki_lead:{ptitle}")
                imgs.append(ftitle)
            # For purely lottery articles (not massive monuments), also grab non-icon images
            if any(
                k in ptitle.lower()
                for k in (
                    "lottery",
                    "lotto",
                    "loter",
                    "sweepstake",
                    "takarakuji",
                    "tomikuji",
                    "piyango",
                    "smorfia",
                    "hapayis",
                    "moro",
                    "casket",
                    "once",
                    "bicho",
                    "primitiva",
                    "staatsloterij",
                )
            ):
                for im in pdata.get("images", []):
                    t = im.get("title", "")
                    if not t.lower().endswith((".svg", ".ogg", ".ogv", ".webm", ".pdf")):
                        discovered.setdefault(t, set()).add(f"enwiki_img:{ptitle}")
                        imgs.append(t)
            discovery_log["wiki_articles"][ptitle] = imgs
        time.sleep(0.25)

    # Spanish Wikipedia lead/images for Hispanic lottery traditions
    es_articles = [
        "Sorteo Extraordinario de Navidad",
        "Niños de San Ildefonso",
        "Doña Manolita",
        "La Bruja de Oro",
        "Lotería Nacional de México",
        "ONCE",
        "Quiniela (Argentina)",
        "Junta de Protección Social",
    ]
    data_es = api_get(
        ESWIKI_API,
        {
            "action": "query",
            "titles": "|".join(es_articles),
            "prop": "pageimages|images",
            "piprop": "name",
            "imlimit": "15",
            "redirects": "1",
        },
    )
    for pid, pdata in data_es.get("query", {}).get("pages", {}).items():
        ptitle = pdata.get("title", "")
        pi = pdata.get("pageimage")
        imgs = []
        if pi:
            ftitle = f"File:{pi.replace('_', ' ')}"
            discovered.setdefault(ftitle, set()).add(f"eswiki_lead:{ptitle}")
            imgs.append(ftitle)
        for im in pdata.get("images", []):
            t = im.get("title", "")
            # Normalize Spanish Archivo: -> File:
            if t.startswith("Archivo:"):
                t = "File:" + t[len("Archivo:") :]
            if not t.lower().endswith((".svg", ".ogg", ".ogv", ".webm", ".pdf")):
                discovered.setdefault(t, set()).add(f"eswiki_img:{ptitle}")
                imgs.append(t)
        discovery_log["wiki_articles"][f"es:{ptitle}"] = imgs

    # 4. Targeted Wikimedia Commons searches for landmark historical prints & street scenes
    targeted_searches = [
        ("coopers_hall_lottery", "Coopers Hall lottery"),
        ("washington_lottery_ticket", "Washington lottery ticket"),
        ("dona_manolita", "Doña Manolita"),
        ("ninos_san_ildefonso", "San Ildefonso loteria"),
        ("bombo_loteria", "bombo loteria navidad"),
        ("nimet_abla", "Nimet Abla"),
        ("nishi_ginza_takarakuji", "Nishi-Ginza Takarakuji"),
        ("tomikuji", "Tomikuji"),
        ("smorfia_napoletana", "Smorfia"),
        ("lottery_drawing_18th", "State Lottery drawing London"),
        ("lottery_ticket_1753", "British Museum lottery"),
        ("loterie_royale", "Loterie Royale"),
        ("staatsloterij_1726", "Staatsloterij"),
        ("thai_lottery_vendor", "Thai lottery seller"),
        ("mega_sena_loterica", "Casa Lotérica"),
        ("once_cupon", "ONCE cupón"),
        ("mifal_hapayis_kiosk", "Mifal HaPayis"),
        ("irish_sweepstake", "Irish Sweepstake"),
        ("lottery_machine_draw", "lottery machine"),
        ("china_welfare_lottery", "Welfare Lottery China"),
        ("korea_lotto_shop", "Lotto Korea"),
        ("singapore_pools", "Singapore Pools"),
    ]
    for slug, q in targeted_searches:
        data = api_get(
            COMMONS_API,
            {
                "action": "query",
                "list": "search",
                "srsearch": q,
                "srnamespace": "6",
                "srlimit": "12",
            },
        )
        hits = [x["title"] for x in data.get("query", {}).get("search", [])]
        discovery_log["commons_searches"][slug] = {"query": q, "hits": hits}
        for h in hits:
            discovered.setdefault(h, set()).add(f"search:{slug}")
        print(f"[search:{slug}] -> {len(hits)} hits")
        time.sleep(0.35)

    (RAW_COMMONS / "commons_discovery_log.json").write_text(
        json.dumps(discovery_log, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Filter out obvious non-image / icon / audio / video files before querying imageinfo
    good_exts = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp")
    skip_words = (
        "commons-logo",
        "wiki",
        "symbol_",
        "ambox",
        "question_book",
        "flag_of_",
        "coat_of_arms",
        "red_pog",
        "padlock",
        "edit-clear",
        "crystal_clear",
        "nuvola_",
        "gnome-",
        "gtk-",
        "pictogram",
        "oojs_ui",
        "disambig",
    )
    candidate_titles = []
    for t in sorted(discovered.keys()):
        tl = t.lower()
        if not tl.endswith(good_exts):
            continue
        if any(sw in tl for sw in skip_words):
            continue
        candidate_titles.append(t)

    print(f"Total filtered raster candidate files: {len(candidate_titles)}")

    # Query imageinfo in batches of 40
    all_records: dict[str, Any] = {}
    batch_size = 40
    for i in range(0, len(candidate_titles), batch_size):
        batch = candidate_titles[i : i + batch_size]
        bnum = (i // batch_size) + 1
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
        (RAW_COMMONS / f"commons_imageinfo_batch_{bnum:02d}.json").write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        pages = data.get("query", {}).get("pages", {})
        for pid, pdata in pages.items():
            if int(pid) < 0:
                continue  # missing on Commons (e.g. local fair-use on enwiki!)
            title = pdata.get("title", "")
            ii = (pdata.get("imageinfo") or [{}])[0]
            if not ii or not ii.get("url"):
                continue
            ext = ii.get("extmetadata") or {}
            all_records[title] = {
                "pageid": pdata.get("pageid"),
                "title": title,
                "discovered_via": sorted(discovered.get(title, set())),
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
        print(f"Batch {bnum:02d} ({len(batch)} titles) -> cumulative valid Commons files: {len(all_records)}")
        time.sleep(0.25)

    out_parsed = RAW_COMMONS / "commons_candidates_parsed.json"
    out_parsed.write_text(json.dumps(all_records, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"DONE! Saved {len(all_records)} verified Commons files to {out_parsed}")


if __name__ == "__main__":
    main()
