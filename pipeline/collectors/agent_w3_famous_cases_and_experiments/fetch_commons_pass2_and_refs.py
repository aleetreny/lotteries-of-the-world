"""Pass 2: Targeted Wikipedia page-image discovery + Wikimedia Commons subcat traversal
for draw machines, famous lottery shops, LatAm/Africa/Asia booths & tickets, and
historic monuments — plus OpenAlex/Crossref DOI verification for remaining natural experiments.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "agent_w3_famous_cases_and_experiments"
COMMONS_DIR = RAW_DIR / "commons"
COMMONS_DIR.mkdir(parents=True, exist_ok=True)

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": (
            "LotteryAtlas/1.0 (https://zenodo.org; open-science archival research; "
            "mailto:research@lottery-atlas.org)"
        )
    }
)


def api_get(url: str, params: dict[str, Any] | None = None, timeout: int = 25) -> dict[str, Any]:
    for attempt in range(4):
        try:
            r = SESSION.get(url, params=params, timeout=timeout)
            if r.status_code in (429, 503):
                time.sleep(2.0 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        except Exception as exc:
            if attempt == 3:
                print(f"  [WARN] FAILED {url}: {exc}")
                return {}
            time.sleep(1.5 * (attempt + 1))
    return {}


def fetch_extra_dois_and_wiki() -> None:
    """Verify additional OpenAlex/Crossref DOIs and multilingual Wikipedia case articles."""
    oa_queries = {
        "bleakley_ferrie_georgia": "Shocking Behavior Random Wealth Antebellum Georgia Bleakley Ferrie",
        "fagereng_mpc_norway": "MPC Heterogeneity Household Balance Sheets Fagereng Holm Natvik",
        "wan_taiwan_invoice": "The incentive to declare taxes and tax revenue the lottery receipt experiment in China Wan",
        "naritomi_brazil": "Consumers as Tax Auditors Naritomi",
        "covid_uk_lottery": "COVID-19 lottery gambling participation UK Europe",
        "mandel_lottery_syndicate": "Stefan Mandel lottery syndicate Virginia",
        "tipton_hot_lotto": "Hot Lotto Eddie Tipton random number generator",
        "pennsylvania_triple_six": "Pennsylvania Lottery 1980 triple six Nick Perry",
        "italy_ritardatario_53": "ritardatari Italian Lotto overdue numbers",
        "philippines_433_winners": "Grand Lotto 433 winners Philippines",
        "slovakia_receipt_lottery": "receipt lottery Slovakia VAT compliance",
        "hankins_florida_bankruptcy": "Ticket to Easy Street Financial Consequences Winning Lottery Hankins",
        "golosov_lottery_wealth": "How Americans Respond to Idiosyncratic and Exogenous Changes in Household Wealth Golosov",
        "bulman_college_lottery": "Parental Resources and College Attendance Evidence from Lottery Wins Bulman",
    }
    oa_out: dict[str, Any] = {}
    for k, q in oa_queries.items():
        data = api_get(
            "https://api.openalex.org/works",
            {
                "search": q,
                "per-page": 4,
                "select": "id,doi,title,publication_year,cited_by_count,authorships,primary_location",
            },
        )
        oa_out[k] = data.get("results", [])
        top = oa_out[k][0] if oa_out[k] else {}
        print(f"  [OA] {k}: {top.get('doi')} ({top.get('publication_year')}) | {str(top.get('title'))[:65]}")
        time.sleep(0.2)

    (RAW_DIR / "openalex_pass2_dois.json").write_text(
        json.dumps(oa_out, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Extra Wikipedia articles (DE, FR, TR, EN) for specific cases
    wiki_extras = [
        ("en", "https://en.wikipedia.org/w/api.php", [
            "Lottery machine", "ERNIE", "Draft lottery (1969)", "Stefan Mandel",
            "Cash WinFall", "Hot Lotto fraud scandal", "1980 Pennsylvania Lottery scandal",
            "Edward Putman", "Grand Lotto 6/55", "National Lottery (South Africa)",
            "Bulgarian Sports Totalizator", "Louisiana State Lottery Company",
            "Uniform Invoice lottery", "Nota Fiscal Paulista", "Irish Hospitals' Sweepstake",
            "Lotto 6aus49", "French Loto", "La Française des Jeux", "Singapore Pools",
            "Hong Kong Jockey Club", "Philippine Charity Sweepstakes Office",
            "National Lottery (Belgium)", "SuperEnalotto", "Lotto (Italy)",
            "Nationale Postcode Loterij", "Svenska Spel", "Veikkaus", "Norsk Tipping",
        ]),
        ("tr", "https://tr.wikipedia.org/w/api.php", ["Milli Piyango", "Nimet Abla"]),
        ("de", "https://de.wikipedia.org/w/api.php", ["Lotto 6 aus 49", "Ziehungsgerät", "Deutscher Lotto- und Totoblock"]),
        ("fr", "https://fr.wikipedia.org/w/api.php", ["Loterie nationale (France)", "Loto (Française des jeux)", "Loterie nationale (Belgique)", "Loterie nationale de Côte d'Ivoire"]),
        ("es", "https://es.wikipedia.org/w/api.php", ["Lotería de Navidad", "Administración de lotería", "Bombo (sorteo)", "Sodeto", "Lotería Nacional de Beneficencia (Panamá)", "Lotería de Medellín", "Quini 6", "La Tinka"]),
        ("pt", "https://pt.wikipedia.org/w/api.php", ["Mega-Sena", "Loteria Federal", "Nota Fiscal Paulista", "Jogos Santa Casa"]),
    ]

    existing_df = pd.read_csv(REPO_ROOT / "data" / "curated" / "archival_media_manifest.csv")
    existing_titles = set(existing_df["commons_file_title"].dropna().astype(str))
    p1 = json.loads((COMMONS_DIR / "commons_w3_expansion_imageinfo.json").read_text(encoding="utf-8"))
    already = existing_titles | set(p1.keys())

    discovered: dict[str, set[str]] = {}
    wiki_extracts: dict[str, Any] = {}

    # 1. Pull images embedded on Wikipedia pages (these are almost always real photos on Commons!)
    for lang, api_url, titles in wiki_extras:
        for i in range(0, len(titles), 10):
            chunk = titles[i : i + 10]
            data = api_get(
                api_url,
                {
                    "action": "query",
                    "format": "json",
                    "titles": "|".join(chunk),
                    "prop": "images|pageimages|extracts|info",
                    "imlimit": "50",
                    "exintro": "1",
                    "explaintext": "1",
                    "inprop": "url",
                    "redirects": "1",
                },
            )
            for pid, p in (data.get("query", {}).get("pages", {}) or {}).items():
                if int(pid) <= 0:
                    continue
                ptitle = p.get("title", "")
                wiki_extracts[f"{lang}:{ptitle}"] = {
                    "title": ptitle,
                    "fullurl": p.get("fullurl", ""),
                    "extract": p.get("extract", ""),
                }
                for im in p.get("images", []) or []:
                    imtitle = im.get("title", "")
                    # Normalize localized File: namespace to File:
                    if ":" in imtitle:
                        _, fname = imtitle.split(":", 1)
                        norm = f"File:{fname}"
                        if norm not in already:
                            discovered.setdefault(norm, set()).add(f"{lang}wiki:{ptitle}")
            time.sleep(0.2)

    # Also pull iconic monument Wikipedia pageimages
    monument_pages = [
        ("en", "https://en.wikipedia.org/w/api.php", [
            "University of Iceland", "Olympiapark, Munich", "O2 Arena (Prague)",
            "Church of Saint-Sulpice, Paris", "St Paul's Cathedral", "Principality Stadium",
            "Low Memorial Library", "Tel Aviv Sourasky Medical Center",
            "Royal Brisbane and Women's Hospital", "Hospital Rosales",
            "Oratorio de San Felipe Neri (Cádiz)", "Sodeto",
            "Pitié-Salpêtrière Hospital", "Doge's Palace, Genoa", "Ridderzaal",
            "National Lottery (Ireland)", "British Museum", "Westminster Bridge",
            "Trevi Fountain", "Romanian Athenaeum", "Harvard Hall", "Connecticut Hall",
        ]),
    ]
    for lang, api_url, titles in monument_pages:
        for i in range(0, len(titles), 10):
            chunk = titles[i : i + 10]
            data = api_get(
                api_url,
                {
                    "action": "query",
                    "format": "json",
                    "titles": "|".join(chunk),
                    "prop": "pageimages|images",
                    "piprop": "original|name",
                    "imlimit": "20",
                    "redirects": "1",
                },
            )
            for pid, p in (data.get("query", {}).get("pages", {}) or {}).items():
                if int(pid) <= 0:
                    continue
                ptitle = p.get("title", "")
                pi = p.get("pageimage")
                if pi:
                    norm = f"File:{pi.replace('_', ' ')}"
                    if norm not in already:
                        discovered.setdefault(norm, set()).add(f"monument:{ptitle}")
                for im in (p.get("images") or [])[:8]:
                    imtitle = im.get("title", "")
                    if ":" in imtitle:
                        _, fname = imtitle.split(":", 1)
                        norm = f"File:{fname}"
                        if norm not in already:
                            discovered.setdefault(norm, set()).add(f"monument_im:{ptitle}")
            time.sleep(0.2)

    # 2. Broad, clean 1–2 word Wikimedia Commons searches for draw machines, shops, LatAm, Africa, Asia
    COMMONS_API = "https://commons.wikimedia.org/w/api.php"
    clean_searches = [
        ("lottery machine", 30),
        ("lotto machine", 30),
        ("ERNIE lottery", 15),
        ("ERNIE Premium Bonds", 15),
        ("Bombo loteria", 25),
        ("Loteria de Navidad", 30),
        ("Nimet Abla", 15),
        ("Milli Piyango", 25),
        ("Singapore Pools", 25),
        ("Lotto kiosk", 25),
        ("Lottery shop", 25),
        ("Lottery vendor", 25),
        ("Lottery booth", 25),
        ("Lottery ticket", 30),
        ("Loterie Nationale", 30),
        ("Francaise des Jeux", 25),
        ("Lotto Annahmestelle", 25),
        ("Lotería Nacional México", 25),
        ("Quiniela Argentina", 20),
        ("Lotería Colombia", 20),
        ("Lotería Cuba", 20),
        ("Lotería Chile", 20),
        ("Lotería Panamá", 20),
        ("Mega-Sena", 20),
        ("Lotérica", 20),
        ("Lotto South Africa", 20),
        ("National Lottery Africa", 20),
        ("Loterie Maroc", 15),
        ("Loterie Ghana", 15),
        ("Loterie Senegal", 15),
        ("PCSO Lotto", 20),
        ("Magnum 4D", 20),
        ("Mark Six", 20),
        ("Powerball", 25),
        ("Mega Millions", 20),
        ("EuroMillions", 20),
        ("SuperEnalotto", 20),
        ("Tabaccheria Lotto", 20),
        ("Lotto 6aus49", 25),
        ("Lotto Poland", 20),
        ("Staatsloterij", 20),
        ("Toto Lottery", 20),
        ("Takarakuji", 25),
        ("Lotto Korea", 20),
        ("China Lottery", 25),
        ("Xổ số", 25),
        ("Keno", 15),
        ("Bingo drum", 15),
    ]
    for q, lim in clean_searches:
        data = api_get(
            COMMONS_API,
            {
                "action": "query",
                "format": "json",
                "list": "search",
                "srsearch": q,
                "srnamespace": "6",
                "srlimit": str(lim),
            },
        )
        for h in data.get("query", {}).get("search", []):
            t = h["title"]
            if t not in already:
                discovered.setdefault(t, set()).add(f"s:{q}")
        time.sleep(0.12)

    # Also traverse Category:Lotteries by country subcats for Africa/LatAm/Asia/Machines
    subcats_to_check = [
        "Category:Lottery machines",
        "Category:Lottery drawing machines",
        "Category:Lottery balls",
        "Category:Lottery kiosks",
        "Category:Lottery shops",
        "Category:Lottery vendors",
        "Category:Lotteries in Africa",
        "Category:Lotteries in South America",
        "Category:Lotteries in Asia",
        "Category:Lotteries in Latin America",
        "Category:Lotería Nacional de México",
        "Category:Lotería Nacional de España",
        "Category:Lottery tickets of Cuba",
        "Category:Lottery tickets of Mexico",
        "Category:Lottery tickets of Spain",
        "Category:Lottery tickets of China",
        "Category:Lottery tickets of Japan",
        "Category:Lottery tickets of Thailand",
        "Category:Lottery tickets of Vietnam",
        "Category:Lottery tickets of Turkey",
        "Category:Lottery tickets of Russia",
        "Category:Lottery tickets of the United States",
        "Category:Lottery tickets of the United Kingdom",
        "Category:Lottery tickets of Germany",
        "Category:Lottery tickets of France",
        "Category:Lottery tickets of Italy",
    ]
    for cat in subcats_to_check:
        data = api_get(
            COMMONS_API,
            {
                "action": "query",
                "format": "json",
                "list": "categorymembers",
                "cmtitle": cat,
                "cmtype": "file",
                "cmlimit": "25",
            },
        )
        for m in data.get("query", {}).get("categorymembers", []):
            t = m.get("title", "")
            if m.get("ns") == 6 and t not in already:
                discovered.setdefault(t, set()).add(f"c:{cat}")
        time.sleep(0.1)

    # Filter out generic icons/flags/maps/SVGs/non-images
    valid_exts = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp")
    bad_substrs = (
        "flag of ", "commons-logo", "wikidata", "edit-clear", "ambox", "crystal_clear",
        "question_book", "symbol_", "icon", "locator_map", "location_map", "blank_map",
        "increase2", "decrease2", "steady2", "padlock", "wikimedia", "speakerlink",
        "coat_of_arms", "emblem_of_", "seal_of_", "globe", "p_vip", "nuvola_",
        "red_pog", "blue_pog", "map_of_", "orthographic",
    )
    cand_titles = sorted(
        t for t in discovered.keys()
        if t.lower().endswith(valid_exts)
        and not any(b in t.lower() for b in bad_substrs)
    )
    print(f"[commons pass2] Checking imageinfo for {len(cand_titles)} filtered NEW image titles...")

    p2_records: dict[str, Any] = {}
    for i in range(0, len(cand_titles), 40):
        chunk = cand_titles[i : i + 40]
        data = api_get(
            COMMONS_API,
            {
                "action": "query",
                "format": "json",
                "titles": "|".join(chunk),
                "prop": "imageinfo",
                "iiprop": "url|size|mime|extmetadata",
                "iiurlwidth": "960",
            },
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
            p2_records[title] = {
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
                "discovered_via": sorted(discovered.get(title, set())),
            }
        time.sleep(0.18)

    (RAW_DIR / "multilingual_wiki_pass2.json").write_text(
        json.dumps(wiki_extracts, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    out_p2 = COMMONS_DIR / "commons_w3_pass2_imageinfo.json"
    out_p2.write_text(json.dumps(p2_records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[commons pass2] Saved {len(p2_records)} additional verified open-license NEW candidates -> {out_p2}")


if __name__ == "__main__":
    fetch_extra_dois_and_wiki()
