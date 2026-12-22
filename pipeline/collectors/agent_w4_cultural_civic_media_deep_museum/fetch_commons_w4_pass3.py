"""Pass 3 high-precision Wikimedia Commons harvester for Wave 4 Agent W4-9:
uses Wikimedia Commons categorymembers & Wikipedia pageimages/search for
exact zero-image countries (ZA, KR, CO, CU, PA, DO, PR, IS, HR, RS, EE, LU,
NG, MA, SN, CI, LK, PK, TN, BF, TZ, JM) and flagship civic monuments.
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

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
ENWIKI_API = "https://en.wikipedia.org/w/api.php"
SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": (
            "LotteryAtlas/1.0 (https://zenodo.org; open-science cultural heritage "
            "dataset; mailto:research@lottery-atlas.org)"
        )
    }
)
ALLOWED_LICENSE_PREFIXES = ("Public domain", "CC0", "CC BY", "CC-BY", "No restrictions")
BAD_MIME = {"image/svg+xml", "application/pdf", "image/vnd.djvu", "audio/ogg", "video/webm", "application/ogg"}


def api_get(url: str, params: dict[str, Any]) -> dict[str, Any]:
    params = {**params, "format": "json"}
    for attempt in range(3):
        try:
            r = SESSION.get(url, params=params, timeout=20)
            if r.status_code in (429, 503):
                time.sleep(2.0 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        except Exception:
            time.sleep(1.5)
    return {}


def main() -> None:
    curated = pd.read_csv(REPO_ROOT / "data" / "curated" / "archival_media_manifest.csv", keep_default_na=False)
    existing = {t.strip().replace("_", " ").lower() for t in curated["commons_file_title"]}
    for fn in ("parsed_open_candidates_w4.json", "parsed_open_candidates_w4_pass2.json"):
        p = RAW_COMMONS / fn
        if p.exists():
            for item in json.loads(p.read_text(encoding="utf-8")):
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

    # 1. Exact Wikimedia Commons categories for monuments & countries
    cats = [
        ("Category:Museu Paulista", "br_ipiranga"),
        ("Category:Kumu", "ee_kumu"),
        ("Category:Tai Kwun", "hk_taikwun"),
        ("Category:Stonehenge Visitor Centre", "gb_stonehenge_vc"),
        ("Category:National Space Centre", "gb_space_centre"),
        ("Category:Berliner Philharmonie", "de_philharmonie"),
        ("Category:Pieterskerk, Leiden", "nl_pieterskerk"),
        ("Category:Boston Public Library McKim Building", "us_boston_lib"),
        ("Category:University of Georgia", "us_uga"),
        ("Category:Teatro Real, Madrid", "es_teatro_real"),
        ("Category:Quioscos de la ONCE", "es_once_kiosk"),
        ("Category:Tabaccherie in Italy", "it_tabaccheria"),
        ("Category:Stade Olympique de Radès", "tn_rades"),
        ("Category:Stade du 4-Août", "bf_ouaga"),
        ("Category:Benjamin Mkapa National Stadium", "tz_mkapa"),
        ("Category:Stade Mohammed V", "ma_mohammed_v"),
        ("Category:University of Puerto Rico, Río Piedras Campus", "pr_upr"),
        ("Category:Hospital San Juan de Dios (Bogotá)", "co_hosp_sjd"),
        ("Category:Olimpiyskiy National Sports Complex", "ua_olympiyskiy"),
        ("Category:Independence Park (Jamaica)", "jm_stadium"),
        ("Category:Perth Concert Hall (Western Australia)", "au_perth"),
        ("Category:University of Colombo", "lk_colombo"),
        ("Category:Villa Viardot", "fr_viardot"),
        ("Category:Children's Health Ireland at Crumlin", "ie_crumlin"),
        ("Category:Lotto (South Africa)", "za_lotto"),
        ("Category:Lotteries in South Korea", "kr_lotto"),
        ("Category:Lotteries in Japan", "jp_lotto"),
        ("Category:Lotteries in Canada", "ca_lotto"),
        ("Category:Lotteries in Ireland", "ie_lotto"),
        ("Category:Lotteries in Spain", "es_lotto"),
        ("Category:Lotteries in Italy", "it_lotto"),
        ("Category:Lotteries in France", "fr_lotto"),
        ("Category:Lotteries in Switzerland", "ch_lotto"),
        ("Category:Lotteries in Sweden", "se_lotto"),
        ("Category:Lotteries in Denmark", "dk_lotto"),
        ("Category:Lotteries in Poland", "pl_lotto"),
        ("Category:Lotteries in Belgium", "be_lotto"),
        ("Category:Lotteries in Austria", "at_lotto"),
        ("Category:Lotteries in the Czech Republic", "cz_lotto"),
        ("Category:Lotteries in Greece", "gr_lotto"),
        ("Category:Lotteries in Portugal", "pt_lotto"),
        ("Category:Lotteries in Romania", "ro_lotto"),
        ("Category:Lotteries in Russia", "ru_lotto"),
        ("Category:Lotteries in Colombia", "co_lotto"),
        ("Category:Lotteries in Cuba", "cu_lotto"),
        ("Category:Lotteries in Panama", "pa_lotto"),
        ("Category:Lotteries in Mexico", "mx_lotto"),
        ("Category:Lotteries in Brazil", "br_lotto"),
        ("Category:Lotteries in Argentina", "ar_lotto"),
        ("Category:Lotteries in Iceland", "is_lotto"),
        ("Category:Lotteries in Hong Kong", "hk_lotto"),
        ("Category:Lotteries in Singapore", "sg_lotto"),
        ("Category:Lotteries in Taiwan", "tw_lotto"),
        ("Category:Lotteries in Thailand", "th_lotto"),
        ("Category:Lotteries in Vietnam", "vn_lotto"),
        ("Category:Lotteries in the Philippines", "ph_lotto"),
        ("Category:Lotteries in India", "in_lotto"),
        ("Category:Lotteries in Malaysia", "my_lotto"),
        ("Category:Lotteries in Israel", "il_lotto"),
        ("Category:Lotteries in Turkey", "tr_lotto"),
        ("Category:Lotteries in Australia", "au_lotto"),
        ("Category:Lotteries in New Zealand", "nz_lotto"),
        ("Category:University of Iceland", "is_uni"),
        ("Category:Grand-Ducal Palace, Luxembourg", "lu_palace"),
        ("Category:Croatia", "skip_never"),
    ]
    for cat, tag in cats:
        if tag == "skip_never":
            continue
        data = api_get(
            COMMONS_API,
            {"action": "query", "list": "categorymembers", "cmtitle": cat, "cmtype": "file", "cmlimit": "10"},
        )
        for m in data.get("query", {}).get("categorymembers", []):
            add(m["title"], f"p3:{tag}")
        time.sleep(0.08)

    # 2. Extra direct searches for specific missing countries (South Africa, Korea, Croatia, Serbia, Cuba, Panama, Colombia, Iceland, Luxembourg, Pakistan, Sri Lanka, Nigeria, Senegal, Morocco)
    extra_searches = [
        ("za_m", "South African National Lottery"),
        ("kr_m", "Lotto 6/45 Korea OR 복권"),
        ("hr_m", "Hrvatska Lutrija"),
        ("rs_m", "Državna lutrija Srbije"),
        ("cu_m", "Loteria Nacional Cuba"),
        ("co_m", "Loteria de Bogota OR Loteria de Medellin"),
        ("pa_m", "Loteria Nacional Panama"),
        ("do_m", "Loteria Nacional Dominicana"),
        ("pk_m", "State Bank of Pakistan"),
        ("lk_m", "National Lotteries Board Sri Lanka"),
        ("lu_m", "Loterie Nationale Luxembourg"),
        ("gi_m", "Main Street Gibraltar"),
        ("is_m", "University of Iceland main building"),
        ("za_s", "FNB Stadium Johannesburg"),
        ("ke_s", "Moi International Sports Centre Kasarani"),
        ("sn_s", "Stade Léopold Sédar Senghor"),
        ("ci_s", "Stade Félix Houphouët-Boigny"),
    ]
    for tag, q in extra_searches:
        data = api_get(
            COMMONS_API,
            {"action": "query", "list": "search", "srsearch": q, "srnamespace": "6", "srlimit": "5"},
        )
        for item in data.get("query", {}).get("search", []):
            add(item["title"], f"p3s:{tag}")
        time.sleep(0.08)

    all_titles = sorted(discovered.keys())
    print(f"Pass 3 candidates to inspect via imageinfo: {len(all_titles)}")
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
        (RAW_COMMONS / f"imageinfo_pass3_batch_{batch_num:02d}.json").write_text(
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
        time.sleep(0.12)

    (RAW_COMMONS / "parsed_open_candidates_w4_pass3.json").write_text(
        json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Pass 3 DONE! Verified {len(parsed)} MORE open-license Commons images.")


if __name__ == "__main__":
    main()
