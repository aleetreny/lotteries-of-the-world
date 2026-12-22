"""Pass 2 targeted Wikimedia Commons media harvester for Wave 4 Agent W4-9:
fills remaining zero-image countries (LatAm, Africa, East Asia, Balkans,
Baltics, Nordics, Caribbean, MENA) and key newly added civic monuments
(Tai Kwun, Museu do Ipiranga, Stonehenge Visitor Centre, Kumu, Berliner
Philharmonie, Pieterskerk Leiden, Colosseum, Irish Sweepstake, etc.).
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
AGENT_SLUG = "agent_w4_cultural_civic_media_deep_museum"
RAW_COMMONS = REPO_ROOT / "data" / "raw" / AGENT_SLUG / "commons"
RAW_COMMONS.mkdir(parents=True, exist_ok=True)

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
ENWIKI_API = "https://en.wikipedia.org/w/api.php"
ESWIKI_API = "https://es.wikipedia.org/w/api.php"
DEWIKI_API = "https://de.wikipedia.org/w/api.php"
FRWIKI_API = "https://fr.wikipedia.org/w/api.php"
KOWIKI_API = "https://ko.wikipedia.org/w/api.php"
PTWIKI_API = "https://pt.wikipedia.org/w/api.php"

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": (
            "LotteryAtlas/1.0 (https://zenodo.org; open-science cultural heritage "
            "dataset; mailto:research@lottery-atlas.org)"
        )
    }
)

ALLOWED_LICENSE_PREFIXES = (
    "Public domain",
    "CC0",
    "CC BY",
    "CC-BY",
    "No restrictions",
)
BAD_MIME = {"image/svg+xml", "application/pdf", "image/vnd.djvu", "audio/ogg", "video/webm", "application/ogg"}


def api_get(url: str, params: dict[str, Any]) -> dict[str, Any]:
    params = {**params, "format": "json"}
    for attempt in range(4):
        try:
            r = SESSION.get(url, params=params, timeout=25)
            if r.status_code in (429, 503):
                time.sleep(2.0 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        except Exception as exc:
            if attempt == 3:
                print(f"  WARN failed {url}: {exc}")
                return {}
            time.sleep(1.5 * (attempt + 1))
    return {}


def search_commons(query: str, limit: int = 10) -> list[str]:
    data = api_get(
        COMMONS_API,
        {"action": "query", "list": "search", "srsearch": query, "srnamespace": "6", "srlimit": str(limit)},
    )
    return [item["title"] for item in data.get("query", {}).get("search", [])]


def fetch_pageimages(api_url: str, titles: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for i in range(0, len(titles), 25):
        chunk = titles[i : i + 25]
        data = api_get(
            api_url,
            {"action": "query", "redirects": "1", "titles": "|".join(chunk), "prop": "pageimages", "piprop": "name"},
        )
        for p in data.get("query", {}).get("pages", {}).values():
            pi = p.get("pageimage")
            if pi:
                out[p.get("title", "")] = f"File:{pi.replace('_', ' ')}"
        time.sleep(0.15)
    return out


def main() -> None:
    curated = pd.read_csv(REPO_ROOT / "data" / "curated" / "archival_media_manifest.csv", keep_default_na=False)
    existing = {t.strip().replace("_", " ").lower() for t in curated["commons_file_title"]}
    pass1 = json.loads((RAW_COMMONS / "parsed_open_candidates_w4.json").read_text(encoding="utf-8"))
    for item in pass1:
        existing.add(item["commons_file_title"].strip().replace("_", " ").lower())

    discovered: dict[str, set[str]] = {}

    def add(title: str, tag: str) -> None:
        norm = title.strip().replace("_", " ")
        if not norm.startswith("File:"):
            norm = f"File:{norm}"
        if norm.lower() in existing:
            return
        if re.search(r"\.(svg|pdf|djvu|ogg|ogv|webm|mp3|wav|flac)$", norm, re.I):
            return
        discovered.setdefault(norm, set()).add(tag)

    # Focused Commons searches for missing countries & iconic subjects
    queries = [
        ("za_lotto", "South Africa lottery OR Lotto South Africa OR National Lottery South Africa"),
        ("kr_lotto", "로또 OR 복권방 OR Lotto Korea"),
        ("is_lotto", "Happdrætti OR Lottó Iceland"),
        ("hr_loto", "Hrvatska lutrija"),
        ("rs_loto", "Lutrija Srbija OR Loto Srbija"),
        ("sk_tipos", "TIPOS Slovakia OR Loto Slovakia ticket"),
        ("ee_kumu", "Kumu Art Museum Tallinn"),
        ("lu_loterie", "Loterie Nationale Luxembourg OR Grande-Duchesse Charlotte"),
        ("co_loteria", "Lotería Colombia OR Lotería de Bogotá OR Lotería de Medellín OR billete lotería"),
        ("cu_loteria", "Lotería Cuba OR billete lotería Cuba OR La Habana lotería"),
        ("pa_loteria", "Lotería Panamá OR vendedor lotería Panamá"),
        ("do_banca", "banca de lotería República Dominicana OR Lotería Dominicana"),
        ("pr_loteria", "Lotería Puerto Rico"),
        ("ve_loteria", "Lotería Venezuela OR Lotería del Táchira"),
        ("gt_loteria", "Lotería Guatemala"),
        ("bo_loteria", "Lotería Bolivia"),
        ("br_ipiranga", "Museu do Ipiranga"),
        ("ie_sweepstake", "Irish Hospitals Sweepstake OR Irish Sweepstake"),
        ("hk_taikwun", "Tai Kwun Central Police Station"),
        ("gb_stonehenge_vc", "Stonehenge Visitor Centre"),
        ("gb_space_centre", "National Space Centre Leicester"),
        ("gb_dynamic_earth", "Dynamic Earth Edinburgh"),
        ("de_philharmonie", "Berliner Philharmonie exterior"),
        ("nl_pieterskerk", "Pieterskerk Leiden"),
        ("it_colosseum", "Colosseum Rome exterior"),
        ("it_tabaccheria", "Tabaccheria Italia Lotto"),
        ("fr_loto_fdj", "Française des Jeux OR Loterie nationale France billet"),
        ("es_once_kiosk", "Quiosco ONCE OR Kiosco ONCE"),
        ("es_teatro_real", "Teatro Real Madrid fachada"),
        ("us_boston_lib", "Boston Public Library McKim Building"),
        ("us_uga", "University of Georgia Arch"),
        ("ng_lotto", "Lotto kiosk Nigeria OR Baba Ijebu"),
        ("sn_lonase", "LONASE Dakar OR Sénégal loterie"),
        ("ci_lonaci", "LONACI Abidjan"),
        ("ma_loterie", "Loterie Maroc OR MDJS"),
        ("lk_lottery", "Lottery booth Sri Lanka OR lottery ticket Sri Lanka"),
        ("pk_prizebond", "Prize Bond Pakistan"),
        ("jp_nishi_ginza", "Takarakuji OR 宝くじ"),
        ("au_perth_concert", "Perth Concert Hall Western Australia"),
        ("pe_beneficencia", "Puericultorio Pérez Araníbar OR Cementerio Presbítero Maestro"),
        ("co_hosp_sjd", "Hospital San Juan de Dios Bogotá"),
        ("br_santacasa_rj", "Santa Casa da Misericórdia Rio de Janeiro"),
        ("ua_olympiyskiy", "Olimpiyskiy National Sports Complex Kyiv"),
        ("tr_akm", "Atatürk Cultural Center Istanbul"),
        ("tn_rades", "Stade Hammadi Agrebi OR Stade de Radès"),
        ("bf_ouaga", "Stade du 4-Août Ouagadougou"),
        ("tz_mkapa", "Benjamin Mkapa Stadium"),
        ("ma_mohammed_v", "Stade Mohammed V Casablanca"),
        ("jm_nat_stadium", "Independence Park Kingston Jamaica"),
        ("pr_upr", "Torre de la Universidad de Puerto Rico"),
        ("uk_draw_balls", "National Lottery balls OR Lotto balls machine"),
    ]
    for tag, q in queries:
        for f in search_commons(q, limit=6):
            add(f, f"p2:{tag}")
        time.sleep(0.1)

    # Extra Wikipedia pageimages (multilingual)
    for api_url, prefix, titles in [
        (ENWIKI_API, "en2", [
            "Tai Kwun", "Museu do Ipiranga", "Kumu (museum)", "Stonehenge Visitor Centre",
            "National Space Centre", "Dynamic Earth, Edinburgh", "Berliner Philharmonie",
            "Pieterskerk, Leiden", "Colosseum", "Boston Public Library", "Stade du 4 Août",
            "Benjamin Mkapa Stadium", "Stade Hammadi Agrebi", "Complexe Sportif Mohammed V",
            "University of Puerto Rico, Río Piedras Campus", "Presbítero Maestro",
            "Hospital San Juan de Dios (Bogotá)", "Santa Casa da Misericórdia do Rio de Janeiro",
            "Olimpiyskiy National Sports Complex", "Atatürk Cultural Center",
            "National Stadium (Kingston)", "Irish Hospitals' Sweepstake", "Perth Concert Hall",
            "Villa Viardot", "Beaumont Hospital, Dublin", "Our Lady's Children's Hospital, Crumlin",
            "Union College", "University of Colombo", "University of Malaya Medical Centre",
        ]),
        (ESWIKI_API, "es2", [
            "Puericultorio Pérez Araníbar", "Lotería de Medellín", "Lotería Nacional de Beneficencia (Panamá)",
            "Lotería Nacional de Cuba", "Real Casa de la Moneda",
        ]),
        (PTWIKI_API, "pt2", ["Museu Paulista", "Santa Casa da Misericórdia do Rio de Janeiro"]),
        (KOWIKI_API, "ko2", ["로또 6/45", "동행복권"]),
        (DEWIKI_API, "de2", ["Berliner Philharmonie", "Deutsche Fernsehlotterie"]),
        (FRWIKI_API, "fr2", ["Loterie nationale (France)", "Loterie nationale (Luxembourg)"]),
    ]:
        for art, f in fetch_pageimages(api_url, titles).items():
            add(f, f"{prefix}:{art}")

    all_titles = sorted(discovered.keys())
    print(f"Pass 2 candidates to inspect via imageinfo: {len(all_titles)}")
    parsed: list[dict[str, Any]] = []
    for b_idx in range(0, len(all_titles), 30):
        chunk = all_titles[b_idx : b_idx + 30]
        batch_num = b_idx // 30 + 1
        data = api_get(
            COMMONS_API,
            {
                "action": "query",
                "titles": "|".join(chunk),
                "prop": "imageinfo",
                "iiprop": "url|size|mime|extmetadata",
                "iiurlwidth": "800",
            },
        )
        (RAW_COMMONS / f"imageinfo_pass2_batch_{batch_num:02d}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        for p in data.get("query", {}).get("pages", {}).values():
            if "missing" in p:
                continue
            title = p.get("title", "")
            if title.replace("_", " ").lower() in existing:
                continue
            iilist = p.get("imageinfo") or []
            if not iilist:
                continue
            ii = iilist[0]
            mime = ii.get("mime", "")
            width = int(ii.get("width") or 0)
            height = int(ii.get("height") or 0)
            if mime in BAD_MIME or not mime.startswith("image/") or width < 400 or height < 200:
                continue
            ext = ii.get("extmetadata") or {}
            lic_short = (ext.get("LicenseShortName", {}).get("value") or "").strip()
            lic_url = (ext.get("LicenseUrl", {}).get("value") or "").strip()
            if not lic_short.startswith(ALLOWED_LICENSE_PREFIXES):
                continue
            if any(bad in lic_short.upper() for bad in ("NC", "ND", "FAIR USE", "COPYRIGHTED")):
                continue
            author_raw = (ext.get("Artist", {}).get("value") or ext.get("Credit", {}).get("value") or "").strip()
            desc_raw = (ext.get("ImageDescription", {}).get("value") or "").strip()
            date_raw = (ext.get("DateTimeOriginal", {}).get("value") or ext.get("DateTime", {}).get("value") or "").strip()
            parsed.append(
                {
                    "commons_file_title": title,
                    "image_url": ii.get("url", ""),
                    "thumb_url": ii.get("thumburl") or ii.get("url", ""),
                    "mime": mime,
                    "width_px": width,
                    "height_px": height,
                    "license_short": lic_short,
                    "license_url": lic_url,
                    "author_raw": author_raw[:300],
                    "desc_raw": desc_raw[:400],
                    "date_raw": date_raw[:100],
                    "tags": sorted(discovered.get(title, set())),
                }
            )
        time.sleep(0.15)

    (RAW_COMMONS / "parsed_open_candidates_w4_pass2.json").write_text(
        json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Pass 2 DONE! Verified {len(parsed)} MORE open-license Commons images.")


if __name__ == "__main__":
    main()
