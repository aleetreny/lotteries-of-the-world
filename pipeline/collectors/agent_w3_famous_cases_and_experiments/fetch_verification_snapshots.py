"""Fetch live verification snapshots (Wikipedia, Crossref, OpenAlex, Wikimedia Commons)
for Agent W3-5 (`agent_w3_famous_cases_and_experiments`).

All raw API responses are stored inside `data/raw/agent_w3_famous_cases_and_experiments/`
for 100% SHA-256 provenance tracking in `sources_manifest.csv`.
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
RAW_DIR.mkdir(parents=True, exist_ok=True)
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
                print(f"  [WARN] FAILED {url} {params}: {exc}")
                return {}
            time.sleep(1.5 * (attempt + 1))
    return {}


def fetch_wikipedia_batches() -> None:
    """Fetch canonical Wikipedia extracts & revision metadata for famous cases."""
    batches: dict[str, tuple[str, list[str]]] = {
        "en_wiki_cases_1": (
            "https://en.wikipedia.org/w/api.php",
            [
                "Voltaire",
                "Charles Marie de La Condamine",
                "Giacomo Casanova",
                "Ranieri de' Calzabigi",
                "Stefan Mandel",
                "National Lottery (Ireland)",
                "Cash WinFall",
                "Jerry & Marge Go Large",
                "Lotto Texas",
                "Texas Lottery",
                "TattsLotto",
                "1980 Pennsylvania Lottery scandal",
                "Hot Lotto fraud scandal",
                "Ontario Lottery and Gaming Corporation",
                "Louisiana State Lottery Company",
                "Lotto (United Kingdom)",
                "National Lottery (South Africa)",
                "Draft lottery (1969)",
                "ERNIE",
                "Premium Bonds",
                "Grand Lotto 6/55",
                "PowerBall (South Africa)",
                "Bulgarian Sports Totalizator",
                "Mifal HaPayis",
                "Powerball",
                "New York Lottery",
                "Lotto (Italy)",
                "SuperEnalotto",
                "Spanish Christmas Lottery",
                "EuroMillions",
                "Uniform Invoice lottery",
                "Postcode Lottery",
                "Mega Millions",
                "Milli Piyango",
                "Takarakuji",
                "Mark Six",
                "Government Lottery Office",
                "China Welfare Lottery",
                "China Sports Lottery",
                "Loterie Nationale (Belgium)",
                "Irish Hospitals' Sweepstake",
                "Sydney Opera House",
                "Florida Lottery",
                "Georgia Lottery",
                "Lotterywest",
            ],
        ),
        "es_wiki_cases": (
            "https://es.wikipedia.org/w/api.php",
            [
                "Sorteo Extraordinario de Navidad",
                "Sodeto",
                "La Bruixa d'Or",
                "Doña Manolita",
                "Grañén",
                "Lotería Nacional de la República Dominicana",
                "El Gordo de la Primitiva",
                "La Primitiva",
                "ONCE",
                "Lotería de Concepción",
                "Lotería Nacional (México)",
            ],
        ),
        "it_fr_wiki_cases": (
            "https://it.wikipedia.org/w/api.php",
            [
                "Gioco del lotto",
                "SuperEnalotto",
                "Ritardatario",
            ],
        ),
    }

    for name, (endpoint, titles) in batches.items():
        all_pages: dict[str, Any] = {}
        # Query in chunks of 15 titles to stay cleanly under extract limits
        for i in range(0, len(titles), 15):
            chunk = titles[i : i + 15]
            data = api_get(
                endpoint,
                {
                    "action": "query",
                    "format": "json",
                    "titles": "|".join(chunk),
                    "prop": "extracts|info|revisions",
                    "exintro": "1",
                    "explaintext": "1",
                    "inprop": "url",
                    "rvprop": "ids|timestamp",
                    "redirects": "1",
                },
            )
            pages = data.get("query", {}).get("pages", {})
            for pid, p in pages.items():
                if int(pid) > 0:
                    all_pages[p["title"]] = p
            time.sleep(0.25)
        out = RAW_DIR / f"{name}.json"
        out.write_text(json.dumps(all_pages, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[wiki] {name}: saved {len(all_pages)} verified articles -> {out.name}")


def fetch_crossref_supplemental_dois() -> None:
    """Verify supplemental landmark DOIs (natural experiments, forensics, COVID shift) via Crossref API."""
    dois = [
        # Brazil Nota Fiscal Paulista (VAT receipt lottery)
        "10.1257/aer.20160658",  # Naritomi 2019 AER: Consumers as Tax Auditors
        # Sweden labor supply (Cesarini et al. 2017 AER)
        "10.1257/aer.20151589",
        # Florida lottery bankruptcy (Hankins, Hoekstra & Skiba 2011 REStat)
        "10.1162/REST_a_00114",
        # US parental wealth & college attendance (Bulman et al. 2021 AER)
        "10.1257/aer.20171272",
        # Norway MPC heterogeneity (Fagereng, Holm & Natvik 2021 AER: Insights)
        "10.1257/aeri.20190261",
        # 1832 Georgia Cherokee Land Lottery intergenerational wealth (Bleakley & Ferrie 2016 QJE)
        "10.1093/qje/qjw028",
        # UK Lottery mental health (Gardner & Oswald 2007 JHE)
        "10.1016/j.jhealeco.2006.08.004",
        # UK Lottery health behaviors (Apouey & Clark 2015 Health Economics)
        "10.1002/hec.3035",
        # Taiwan Uniform Invoice Lottery (Wan 2010 China Economic Review)
        "10.1016/j.chieco.2009.10.002",
        # COVID-19 gambling / lottery shift (Brodeur et al. 2021 / Hodgins & Stevens / Chagas / etc.)
        "10.1007/s10899-021-10028-z",  # Brodeur et al. 2021 J Gambling Studies COVID-19
        # UK 1995 133 winners / Haigh 1997 JRSS-A (already in corpus, verify too)
        "10.1111/1467-985x.00056",
        # Cash WinFall / Mohan, Srivastava & ... or Abrams / mathematics of Cash WinFall
        "10.1080/00029890.2012.11988844",  # Let's check if valid or find via search
        # Italy Lotto ritardatari / Papachristou / etc.
        "10.1016/j.jebo.2014.10.011",
    ]

    verified: dict[str, Any] = {}
    for doi in dois:
        url = f"https://api.crossref.org/works/{doi}"
        data = api_get(url)
        msg = data.get("message")
        if msg:
            verified[doi] = {
                "doi": msg.get("DOI"),
                "title": (msg.get("title") or [""])[0],
                "container_title": (msg.get("container-title") or [""])[0],
                "authors": [
                    f"{a.get('given', '')} {a.get('family', '')}".strip()
                    for a in msg.get("author", [])
                ],
                "published_year": (
                    (msg.get("published-print") or msg.get("published-online") or msg.get("issued") or {})
                    .get("date-parts", [[None]])[0][0]
                ),
                "is_referenced_by_count": msg.get("is-referenced-by-count"),
                "url": msg.get("URL"),
            }
            print(f"  [OK DOI] {doi} -> {verified[doi]['published_year']} | {verified[doi]['title'][:70]}")
        else:
            print(f"  [MISS DOI] {doi}")
        time.sleep(0.2)

    # Also query OpenAlex for COVID-19 national lottery sales / digital shift & Cash WinFall / Eddie Tipton / Texas buyout
    oa_queries = {
        "covid_lottery": "COVID-19 national lottery sales online shift",
        "cash_winfall": "Cash WinFall lottery rolldown",
        "vat_receipt_lottery": "receipt lottery VAT compliance Taiwan Slovakia Portugal",
        "sweden_lottery_labor": "Cesarini Lindqvist lottery labor supply",
        "norway_lottery_mpc": "Fagereng Holm Natvik lottery",
    }
    oa_results: dict[str, Any] = {}
    for qk, qstr in oa_queries.items():
        data = api_get(
            "https://api.openalex.org/works",
            {"search": qstr, "per-page": 5, "select": "id,doi,title,publication_year,cited_by_count,authorships,primary_location"},
        )
        oa_results[qk] = data.get("results", [])
        print(f"  [OpenAlex] {qk}: {len(oa_results[qk])} hits")
        time.sleep(0.2)

    out_cr = RAW_DIR / "crossref_supplemental_dois.json"
    out_cr.write_text(json.dumps(verified, ensure_ascii=False, indent=2), encoding="utf-8")
    out_oa = RAW_DIR / "openalex_supplemental_queries.json"
    out_oa.write_text(json.dumps(oa_results, ensure_ascii=False, indent=2), encoding="utf-8")


def fetch_commons_expansion() -> None:
    """Discover and fetch imageinfo for NEW non-duplicate open-license Wikimedia Commons media."""
    existing_df = pd.read_csv(REPO_ROOT / "data" / "curated" / "archival_media_manifest.csv")
    existing_titles = set(existing_df["commons_file_title"].dropna().astype(str))
    print(f"[commons] Loaded {len(existing_titles)} existing Wave-2 Commons titles to strictly exclude.")

    COMMONS_API = "https://commons.wikimedia.org/w/api.php"
    discovered: dict[str, set[str]] = {}

    # 1. Targeted Commons searches specifically for draw machines, famous lottery shops,
    #    LatAm/African/Asian lottery booths & tickets, and historic civic monuments NOT in Wave 2
    searches = [
        # Draw machines (ERNIE, Bombo, Venus, Smartplay, Lotto drum/wheel)
        ("ERNIE Premium Bonds machine", 15),
        ("Bombo Lotería de Navidad", 20),
        ("Lotería Nacional sorteo bombo", 20),
        ("lottery machine balls", 25),
        ("lotto machine drum balls", 25),
        ("Ziehungsgerät Lotto", 20),
        ("Tirage loto machine boules", 20),
        ("Lotto draw machine", 20),
        # Famous shops & pilgrimages (Nimet Abla, Doña Manolita, Valdés, Nishi-Ginza, Seoul, Singapore, Italy)
        ("Nimet Abla Milli Piyango", 15),
        ("Milli Piyango bilet", 15),
        ("Lotería Valdés Barcelona", 10),
        ("Administración de lotería España", 20),
        ("Takarakuji booth Japan", 20),
        ("宝くじ", 20),
        ("Singapore Pools outlet", 15),
        ("Taiwan Lottery 台灣彩券", 20),
        ("統一發票 Uniform Invoice Taiwan", 15),
        ("로또 Lotto Korea", 20),
        ("PCSO Lotto outlet Philippines", 20),
        ("Magnum 4D Malaysia", 15),
        ("Sports Toto Malaysia", 15),
        ("Mark Six Hong Kong Jockey Club", 15),
        ("China Sports Lottery", 20),
        ("China Welfare Lottery", 20),
        ("Tabaccheria Lotto Italia", 20),
        ("Ricevitoria Lotto SuperEnalotto", 15),
        ("FDJ Loto France", 20),
        ("Lotto Annahmestelle Deutschland", 20),
        ("Staatsloterij Nederland", 15),
        ("Powerball Mega Millions sign billboard", 20),
        # Latin America booths & tickets
        ("Lotería Nacional México billete kiosco", 20),
        ("Agencia de Lotería Argentina Quiniela", 20),
        ("Lotería Colombia Baloto vendedor", 20),
        ("Lotería Chile Polla", 15),
        ("Lotería Panamá Costa Rica billetes", 20),
        ("Lotería Cuba billete", 15),
        ("Mega-Sena billete volante Brasil", 15),
        ("Casa Lotérica Brasil", 15),
        ("La Tinka Perú lotería", 15),
        # Africa booths & tickets
        ("National Lottery South Africa", 20),
        ("Loterie Nationale Maroc", 15),
        ("LONACI Loto Bonheur", 15),
        ("National Lottery Ghana Nigeria", 15),
        ("Lottery Kenya Ethiopia Mauritius", 15),
        ("Loterie Afrique", 15),
        # Historic lottery-funded civic monuments & iconic draw venues NOT yet in Wave 2
        ("Teatro Real Madrid", 10),
        ("Campanil Universidad de Concepción", 10),
        ("University of Iceland main building Reykjavik", 10),
        ("Olympiapark München Olympiastadion", 10),
        ("O2 Arena Prague", 10),
        ("Palazzo Ducale Genova", 10),
        ("Ridderzaal Den Haag", 10),
        ("St Paul's Cathedral London west facade", 10),
        ("Eglise Saint-Sulpice Paris", 10),
        ("Hopital de la Salpetriere Paris", 10),
        ("Oratorio de San Felipe Neri Cadiz", 10),
        ("Hospital Rosales San Salvador", 10),
        ("Millennium Stadium Cardiff", 10),
        ("Low Memorial Library Columbia University", 10),
        ("Ryuan-ji Minoo temple", 10),
        ("Ichilov Hospital Tel Aviv Sourasky", 10),
        ("Royal Brisbane and Women's Hospital", 10),
        ("Irish National Lottery Dublin", 15),
        ("Sodeto Huesca", 10),
        ("Sort Pallars Sobira", 10),
    ]

    for query, lim in searches:
        data = api_get(
            COMMONS_API,
            {
                "action": "query",
                "format": "json",
                "list": "search",
                "srsearch": query,
                "srnamespace": "6",
                "srlimit": str(lim),
            },
        )
        hits = data.get("query", {}).get("search", [])
        new_cnt = 0
        for h in hits:
            t = h["title"]
            if t not in existing_titles:
                discovered.setdefault(t, set()).add(f"search:{query}")
                new_cnt += 1
        time.sleep(0.15)
    print(f"[commons] Search phase discovered {len(discovered)} NEW unique file titles.")

    # 2. Specific Commons categories focused on machines, tickets, shops
    cats = [
        "Category:Lottery machines",
        "Category:Lotería de Navidad",
        "Category:Milli Piyango",
        "Category:Takarakuji",
        "Category:Lotto in Germany",
        "Category:Lotto in Poland",
        "Category:Lotteries in Spain",
        "Category:Lotteries in Italy",
        "Category:Lotteries in France",
        "Category:Lotteries in Mexico",
        "Category:Lotteries in Brazil",
        "Category:Lotteries in Japan",
        "Category:Lotteries in China",
        "Category:Lotteries in Taiwan",
        "Category:Lotteries in Thailand",
        "Category:Lotteries in South Korea",
        "Category:Lotteries in the Philippines",
        "Category:Lotteries in South Africa",
        "Category:Lotteries in the United States",
        "Category:Lotteries in the United Kingdom",
        "Category:Lotteries in Colombia",
        "Category:Lotteries in Argentina",
        "Category:Lotteries in Cuba",
        "Category:Uniform Invoice (Taiwan)",
        "Category:Premium Bonds",
        "Category:Vietnamese lottery tickets",
        "Category:Lotteries in Belgium",
        "Category:Lotteries in Russia",
        "Category:Lotteries in Turkey",
        "Category:Lotteries in Singapore",
        "Category:Lotteries in Malaysia",
    ]
    for cat in cats:
        data = api_get(
            COMMONS_API,
            {
                "action": "query",
                "format": "json",
                "list": "categorymembers",
                "cmtitle": cat,
                "cmtype": "file",
                "cmlimit": "30",
            },
        )
        for m in data.get("query", {}).get("categorymembers", []):
            t = m["title"]
            if m.get("ns") == 6 and t not in existing_titles:
                discovered.setdefault(t, set()).add(f"cat:{cat}")
        time.sleep(0.15)

    print(f"[commons] Total NEW unique candidate titles after categories: {len(discovered)}")

    # 3. Filter obviously non-image extensions before fetching imageinfo
    valid_exts = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp", ".svg")
    candidate_titles = sorted(
        t for t in discovered.keys() if t.lower().endswith(valid_exts)
    )
    print(f"[commons] Fetching imageinfo for {len(candidate_titles)} image candidates...")

    imageinfo_records: dict[str, Any] = {}
    for i in range(0, len(candidate_titles), 40):
        chunk = candidate_titles[i : i + 40]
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
        pages = data.get("query", {}).get("pages", {})
        for pid, p in pages.items():
            title = p.get("title", "")
            ii = (p.get("imageinfo") or [None])[0]
            if not ii or not title or title in existing_titles:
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
            if w < 450 or h < 300:
                continue
            imageinfo_records[title] = {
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
        time.sleep(0.2)

    out_comm = COMMONS_DIR / "commons_w3_expansion_imageinfo.json"
    out_comm.write_text(json.dumps(imageinfo_records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[commons] Saved {len(imageinfo_records)} verified open-license NEW candidates -> {out_comm}")


if __name__ == "__main__":
    print("=== STEP 1: Wikipedia Verification Snapshots ===")
    fetch_wikipedia_batches()
    print("\n=== STEP 2: Crossref & OpenAlex Supplemental DOI Verification ===")
    fetch_crossref_supplemental_dois()
    print("\n=== STEP 3: Wikimedia Commons Open-License Media Expansion ===")
    fetch_commons_expansion()
    print("\nALL RAW VERIFICATION SNAPSHOTS COMPLETE.")
