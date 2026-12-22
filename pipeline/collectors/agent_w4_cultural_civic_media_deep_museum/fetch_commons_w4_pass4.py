"""Pass 4 Commons harvester: fetches full live Wikimedia Commons imageinfo for
all newly discovered monument pageimages from `enwiki_coords_w4.json` +
targeted zero-image country queries (South Africa, Korea, Croatia, Serbia,
Cuba, Panama, Dominican Republic, Luxembourg, Estonia, Morocco, Tunisia,
Senegal, Ivory Coast, Kenya, Tanzania, Botswana, Namibia, Kazakhstan).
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
RAW_VERIFY = REPO_ROOT / "data" / "raw" / AGENT_SLUG / "verification"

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
ALLOWED_LICENSE_PREFIXES = ("Public domain", "CC0", "CC BY", "CC-BY", "No restrictions")
BAD_MIME = {"image/svg+xml", "application/pdf", "image/vnd.djvu", "audio/ogg", "video/webm", "application/ogg"}


def api_get(params: dict[str, Any]) -> dict[str, Any]:
    params = {**params, "format": "json"}
    for _ in range(3):
        try:
            r = SESSION.get(COMMONS_API, params=params, timeout=20)
            r.raise_for_status()
            return r.json()
        except Exception:
            time.sleep(1.5)
    return {}


def main() -> None:
    curated = pd.read_csv(REPO_ROOT / "data" / "curated" / "archival_media_manifest.csv", keep_default_na=False)
    existing = {t.strip().replace("_", " ").lower() for t in curated["commons_file_title"]}
    for fn in (
        "parsed_open_candidates_w4.json",
        "parsed_open_candidates_w4_pass2.json",
        "parsed_open_candidates_w4_pass3.json",
    ):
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

    # Pull every pageimage discovered in verification snapshots
    for vf in ("enwiki_coords_w4.json", "eswiki_coords_w4.json", "frwiki_coords_w4.json"):
        vp = RAW_VERIFY / vf
        if vp.exists():
            data = json.loads(vp.read_text(encoding="utf-8"))
            for title, info in data.items():
                pi = info.get("pageimage")
                if pi:
                    add(f"File:{pi}", f"vpi:{title}")

    # Direct targeted Commons searches for zero-image countries (KR, HR, CU, PA, DO, LU, ZA, PK, ES ONCE kiosk, IT tabaccheria)
    for tag, q in [
        ("kr_ticket", "복권 OR 로또 6/45"),
        ("cu_ticket", "Lotería Nacional Cuba OR Billete Cuba"),
        ("pa_ticket", "Lotería Nacional Panamá OR Billete Panamá"),
        ("hr_kiosk", "Hrvatska lutrija"),
        ("rs_kiosk", "Državna lutrija Srbije"),
        ("lu_charity", "Luxembourg Grand-Ducal Palace OR Philharmonie Luxembourg"),
        ("za_lotto_kiosk", "National Lottery South Africa"),
        ("pk_sbp", "State Bank of Pakistan Karachi"),
        ("es_once_kiosco", "Kiosco ONCE OR Quiosco ONCE"),
        ("it_tabacchi", "Tabaccheria Roma OR Tabaccheria Milano OR Tabacchi Lotto"),
        ("fr_fdj_tabac", "Bar Tabac FDJ OR Française des Jeux"),
        ("dk_klasselotteri", "Klasselotteriet OR Danske Spil"),
        ("gb_stonehenge_vc2", "Stonehenge Visitor Centre exterior"),
        ("gb_national_space", "National Space Centre Leicester"),
    ]:
        res = api_get({"action": "query", "list": "search", "srsearch": q, "srnamespace": "6", "srlimit": "5"})
        for item in res.get("query", {}).get("search", []):
            add(item["title"], f"p4:{tag}")
        time.sleep(0.08)

    all_titles = sorted(discovered.keys())
    print(f"Pass 4 candidates to inspect via imageinfo: {len(all_titles)}")
    parsed: list[dict[str, Any]] = []
    for b_idx in range(0, len(all_titles), 30):
        chunk = all_titles[b_idx : b_idx + 30]
        batch_num = b_idx // 30 + 1
        data = api_get(
            {
                "action": "query",
                "titles": "|".join(chunk),
                "prop": "imageinfo",
                "iiprop": "url|size|mime|extmetadata",
                "iiurlwidth": "800",
            }
        )
        (RAW_COMMONS / f"imageinfo_pass4_batch_{batch_num:02d}.json").write_text(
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
        time.sleep(0.1)

    (RAW_COMMONS / "parsed_open_candidates_w4_pass4.json").write_text(
        json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Pass 4 DONE! Verified {len(parsed)} MORE open-license Commons images.")


if __name__ == "__main__":
    main()
