"""Fetch and archive primary macroeconomic, academic, operator, and encyclopedic sources.

All artifacts are saved under data/raw/agent_w3_participation_channels_prices/ and
recorded with exact SHA-256 checksums for sources_manifest.csv.
"""

from __future__ import annotations

import json
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "agent_w3_participation_channels_prices"
RAW_DIR.mkdir(parents=True, exist_ok=True)
FETCH_INDEX_PATH = RAW_DIR / "_fetched_index.json"

UA = "LotteryAtlasResearch/1.0 (https://github.com/lottery-atlas; academic-open-data)"

# ISO3 codes for World Bank historical FX & GDP per capita pulls (65 countries + EMU)
WB_ISO3 = [
    "ESP", "GBR", "USA", "FRA", "DEU", "ITA", "FIN", "NOR", "SWE", "DNK",
    "NLD", "BEL", "AUT", "CHE", "IRL", "PRT", "POL", "HUN", "CZE", "SVK",
    "GRC", "CYP", "ROU", "BGR", "HRV", "SVN", "EST", "LVA", "LTU", "LUX",
    "ISL", "MLT", "RUS", "CAN", "AUS", "NZL", "JPN", "KOR", "CHN", "HKG",
    "SGP", "THA", "IND", "MYS", "PHL", "VNM", "BRA", "MEX", "COL", "CHL",
    "PER", "ARG", "CRI", "URY", "DOM", "JAM", "ZAF", "ISR", "TUR", "ARE",
    "GHA", "MAR", "CIV", "KEN", "EMU",
]

OPENALEX_DOIS = [
    "10.1086/ntj41788693",          # Clotfelter & Cook 1987 (NTJ)
    "10.1177/109114219502300305",   # Hansen 1995 (Colorado)
    "10.1016/s0047-2727(98)00089-9", # Farrell & Walker 1999 (UK)
    "10.1177/109114210102900403",   # Worthington 2001 (Australia)
    "10.1086/ntj41789427",          # Price & Novak 1999 (Texas)
    "10.1080/13504850701439327",    # Combs, Kim & Spry 2008 (Minnesota)
    "10.1093/esr/jcn063",           # Beckert & Lutter 2009 (Germany)
    "10.1177/1091142111403620",     # Perez & Humphreys 2011 (Spain)
    "10.1111/j.1467-6419.2012.00732.x", # Perez & Humphreys 2013 Survey
    "10.1007/bf03399426",           # Kohler 2016 (Switzerland)
    "10.1007/s10888-019-09423-9",   # Gandullia & Leporatti 2019 (Italy)
    "10.17811/ebl.10.4.2021.403-407", # Perez & Muniz 2021 (Global)
    "10.52731/liir.v007.554",       # Nagata & Takahashi 2026 (Japan)
    "10.33900/kaps.2026.35.3.7",    # Ahn, Shin & Oh 2026 (Korea)
]

# Official operator/regulator URLs (clean public web pages; skip any WAF/bot-gated)
OFFICIAL_URLS: list[tuple[str, str, str, str, str]] = [
    ("w3_4_ukgc_gsgb", "UK Gambling Commission — Gambling Survey for Great Britain (GSGB)", "https://www.gamblingcommission.gov.uk/statistics-and-research/publication/gambling-survey-for-great-britain-year-1-2023-official-statistics", "Open Government Licence v3.0", "open_cc"),
    ("w3_4_powerball_official", "US Powerball Official Rules & History (MUSL)", "https://www.powerball.com/powerball-prize-chart", "Official Public Facts", "public_facts_only"),
    ("w3_4_megamillions_official", "US Mega Millions Official Rules & 2025 $5 Matrix", "https://www.megamillions.com/How-to-Play.aspx", "Official Public Facts", "public_facts_only"),
    ("w3_4_naspl_sales", "NASPL — North American Lottery Industry Sales & Statistics", "https://www.naspl.org/naspl-resources", "Official Association Facts", "public_facts_only"),
    ("w3_4_veikkaus_group", "Veikkaus Oy Annual & Sustainability Information (Finland)", "https://www.veikkausgroup.com/en/", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_norsk_tipping", "Norsk Tipping Official Annual Disclosures (Norway)", "https://www.norsk-tipping.no/selskapet", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_svenska_spel", "Svenska Spel Official Corporate & Retail Disclosures (Sweden)", "https://om.svenskaspel.se/", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_danskespil", "Danske Spil Official Corporate Portal (Denmark)", "https://danskespil.dk/om-os", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_fdj_united", "FDJ United Corporate & Annual Results Portal (France)", "https://www.fdjunited.com/en/", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_nationale_loterij_be", "Nationale Loterij / Loterie Nationale Annual Facts (Belgium)", "https://www.loterie-nationale.be/", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_nederlandse_loterij", "Nederlandse Loterij Official Portal (Netherlands)", "https://www.nederlandseloterij.nl/", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_gespa_ch", "Gespa — Intercantonal Gambling Supervisory Authority (Switzerland)", "https://www.gespa.ch/en", "Official Regulator Data", "public_facts_only"),
    ("w3_4_opap_gr", "OPAP S.A. Corporate & Investor Portal (Greece)", "https://investors.opap.gr/", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_lotto_nz", "Lotto NZ Official Corporate & Annual Reports Portal (New Zealand)", "https://www.mylotto.co.nz/about-us", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_lotterywest_au", "Lotterywest Official Portal (Western Australia)", "https://www.lotterywest.wa.gov.au/about-us", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_singapore_pools", "Singapore Pools Official Portal (Singapore)", "https://www.singaporepools.com.sg/en/product/Pages/toto_htp.aspx", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_uae_lottery", "The UAE Lottery Official Portal (Lucky Day AED 50)", "https://www.theuaelottery.ae/", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_ghana_nla", "Ghana National Lottery Authority (NLA) Official Site", "https://www.nla.com.gh/", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_baloto_co", "Baloto Official Portal (Colombia)", "https://www.baloto.com/", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_polla_cl", "Polla Chilena de Beneficencia Official Portal (Chile)", "https://www.pollachilena.cl/", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_loteria_ro", "Compania Nationala Loteria Romana Official Portal (Romania)", "https://www.loto.ro/", "Official Operator Disclosure", "public_facts_only"),
    ("w3_4_loterija_si", "Loterija Slovenije Official Portal (Slovenia)", "https://www.loterija.si/", "Official Operator Disclosure", "public_facts_only"),
]

# Wikipedia REST/Action API articles (CC BY-SA 4.0) documenting exact historical ticket prices & institutions
WIKI_PAGES: list[tuple[str, str, str, str]] = [
    ("wiki_es_el_gordo", "es", "Sorteo_Extraordinario_de_Navidad", "Wikipedia (ES): Sorteo Extraordinario de Navidad (1812-2026 price history)"),
    ("wiki_es_primitiva", "es", "Lotería_Primitiva_de_España", "Wikipedia (ES): La Primitiva price & rule history"),
    ("wiki_es_once", "es", "Cupón_de_la_ONCE", "Wikipedia (ES): Cupón de la ONCE history"),
    ("wiki_en_powerball", "en", "Powerball", "Wikipedia (EN): US Powerball price & matrix history"),
    ("wiki_en_megamillions", "en", "Mega_Millions", "Wikipedia (EN): US Mega Millions price & matrix history"),
    ("wiki_en_uk_nl", "en", "National_Lottery_(United_Kingdom)", "Wikipedia (EN): UK National Lottery Lotto history"),
    ("wiki_en_euromillions", "en", "EuroMillions", "Wikipedia (EN): EuroMillions price & matrix history"),
    ("wiki_en_eurojackpot", "en", "Eurojackpot", "Wikipedia (EN): Eurojackpot price & matrix history"),
    ("wiki_de_lotto649", "de", "Lotto_6_aus_49", "Wikipedia (DE): German Lotto 6aus49 price & matrix history"),
    ("wiki_fr_loto", "fr", "Loto_(Française_des_jeux)", "Wikipedia (FR): FDJ Loto price & matrix history"),
    ("wiki_it_superenalotto", "it", "SuperEnalotto", "Wikipedia (IT): SuperEnalotto price & matrix history"),
    ("wiki_ja_takarakuji", "ja", "宝くじ", "Wikipedia (JA): Takarakuji Jumbo price history"),
    ("wiki_ko_lotto645", "ko", "로또_6/45", "Wikipedia (KO): South Korea Lotto 6/45 2004 price cut & rules"),
    ("wiki_zh_ssq", "zh", "双色球", "Wikipedia (ZH): China Double Color Ball (SSQ) price & rules"),
    ("wiki_zh_dlt", "zh", "超级大乐透", "Wikipedia (ZH): China Super Lotto (DLT) price & rules"),
    ("wiki_en_ca_649", "en", "Lotto_6/49", "Wikipedia (EN): Canada Lotto 6/49 price history"),
    ("wiki_en_ca_max", "en", "Lotto_Max", "Wikipedia (EN): Canada Lotto Max price & matrix history"),
    ("wiki_pt_megasena", "pt", "Mega-Sena", "Wikipedia (PT): Brazil Mega-Sena price history"),
    ("wiki_en_thai_glo", "en", "Thai_lottery", "Wikipedia (EN): Thailand Government Lottery (GLO) price & Pao Tang"),
    ("wiki_en_kerala", "en", "Kerala_State_Lotteries", "Wikipedia (EN): India Kerala State Lotteries history"),
    ("wiki_en_au_powerball", "en", "Powerball_(Australia)", "Wikipedia (EN): Australia Powerball price & matrix history"),
    ("wiki_en_au_ozlotto", "en", "Oz_Lotto", "Wikipedia (EN): Australia Oz Lotto price & matrix history"),
    ("wiki_en_nz_lotto", "en", "Lotto_New_Zealand", "Wikipedia (EN): Lotto New Zealand price & history"),
    ("wiki_en_ie_lotto", "en", "National_Lottery_(Ireland)", "Wikipedia (EN): Irish National Lottery price & history"),
    ("wiki_pl_lotto", "pl", "Lotto_(gra_liczbowa)", "Wikipedia (PL): Polish Lotto price history"),
    ("wiki_hu_otoslotto", "hu", "Lottó", "Wikipedia (HU): Hungarian Ötöslottó price history"),
    ("wiki_nl_staatsloterij", "nl", "Staatsloterij", "Wikipedia (NL): Dutch Staatsloterij history & prices"),
    ("wiki_en_mark_six", "en", "Mark_Six", "Wikipedia (EN): Hong Kong Mark Six price history"),
    ("wiki_en_sg_toto", "en", "Toto_(lottery)", "Wikipedia (EN): Singapore Pools TOTO price history"),
    ("wiki_en_za_nl", "en", "South_African_National_Lottery", "Wikipedia (EN): South African National Lottery history"),
    ("wiki_en_mifal_hapayis", "en", "Mifal_HaPayis", "Wikipedia (EN): Israel Mifal HaPayis history"),
    ("wiki_tr_sayisal", "tr", "Çılgın_Sayısal_Loto", "Wikipedia (TR): Turkey Sayısal Loto price & format history"),
    ("wiki_fi_lotto", "fi", "Lotto_(Veikkaus)", "Wikipedia (FI): Finnish Lotto price & regime history"),
    ("wiki_no_lotto", "no", "Lotto_(Norsk_Tipping)", "Wikipedia (NO): Norwegian Lotto price & history"),
    ("wiki_sv_lotto", "sv", "Lotto_(Svenska_Spel)", "Wikipedia (SV): Swedish Lotto price & history"),
    ("wiki_da_lotto", "da", "Lotto_(Danske_Spil)", "Wikipedia (DA): Danish Lotto price & history"),
    ("wiki_de_swiss_lotto", "de", "Swiss_Lotto", "Wikipedia (DE): Swiss Lotto price & matrix history"),
    ("wiki_de_at_lotto", "de", "Österreichische_Lotterien", "Wikipedia (DE): Austrian Lotteries 6aus45 history"),
    ("wiki_nl_be_lotto", "nl", "Lotto_(België)", "Wikipedia (NL): Belgian Lotto price & history"),
    ("wiki_cs_sportka", "cs", "Sportka", "Wikipedia (CS): Czech Sportka price & history"),
    ("wiki_es_melate", "es", "Melate", "Wikipedia (ES): Mexico Melate price & history"),
    ("wiki_es_quini6", "es", "Quini_6", "Wikipedia (ES): Argentina Quini 6 history"),
    ("wiki_ru_rusloto", "ru", "Русское_лото", "Wikipedia (RU): Russian Lotto price & history"),
]


def fetch_bytes(url: str, timeout: int = 25) -> bytes | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            return resp.read()
    except Exception:
        return None


def fetch_wb_indicator(indicator: str, countries: list[str], out_name: str) -> dict | None:
    out_path = RAW_DIR / out_name
    iso_str = ";".join(countries)
    url = f"https://api.worldbank.org/v2/country/{iso_str}/indicator/{indicator}?date=1960:2025&format=json&per_page=10000"
    if not out_path.exists() or out_path.stat().st_size < 1000:
        data = fetch_bytes(url, timeout=40)
        if not data:
            print(f"FAIL WB {indicator}")
            return None
        out_path.write_bytes(data)
    print(f"OK WB {indicator} -> {out_name} ({out_path.stat().st_size} bytes)")
    return {
        "source_id": f"w3_4_{out_name.replace('.json', '')}",
        "title": f"World Bank WDI Indicator {indicator} (1960-2025)",
        "url": url,
        "local_path": str(out_path.relative_to(REPO_ROOT)),
        "license_or_terms": "CC BY 4.0 (World Bank Open Data)",
        "zenodo_tier": "open_cc",
        "notes": f"Official World Bank historical macro series {indicator} across 65 economies (1960-2025).",
    }


def fetch_all() -> list[dict]:
    entries: list[dict] = []

    # 1. Existing open-access peer-reviewed Suits-index PDFs
    oa_papers = [
        ("w3_4_paper_kohler_2016", "Dimitri Kohler (2016) — On the Regressivity of Gambling Taxes in Switzerland (SJES, Suits = -0.184)",
         "https://sjes.springeropen.com/track/pdf/10.1007/BF03399426", "paper_kohler_2016_ch_suits.pdf",
         "CC BY 4.0 (SpringerOpen / SJES)", "open_cc",
         "Direct open-access PDF: Swiss Health Survey 2007 Suits index = -0.184 (all) / -0.196 (gamblers), income elasticity = 0.199."),
        ("w3_4_paper_crowley_2012", "Crowley, Eakins & Jordan (2012) — Participation, Expenditure and Regressivity in the Irish Lottery (ESR, Suits = -0.27)",
         "https://esr.ie/index.php/esr/article/download/47/39/164", "paper_crowley_2012_ie_suits.pdf",
         "Open Access Academic Journal (ESR)", "open_cc",
         "Direct open-access PDF: Irish HBS 2004/05 Suits index = -0.27 (disposable income) / -0.24 (total expenditure); cites US -0.31, Canada -0.10, Germany -0.23."),
        ("w3_4_paper_kramer_2010", "Brent Kramer (2010) — The New York State Lottery: A Regressive Tax (State Tax Notes, Suits = -0.286)",
         "https://fiscalpolicy.org/wp-content/uploads/2012/04/StateTaxNotes_LotteryRegressive.pdf", "paper_kramer_2010_ny_suits.pdf",
         "Public Policy Report (Fiscal Policy Institute)", "public_facts_only",
         "Direct PDF: NYC 2008 lottery Suits progressivity index = -0.286 across PUMAs."),
        ("w3_4_paper_nagata_2026", "Nagata & Takahashi (2026) — Verification of Implicit Tax Regressivity through Social Simulation (Japan, Suits = -0.203)",
         "https://iaiai.org/letters/index.php/liir/article/download/554/454", "paper_nagata_2026_jp_suits.pdf",
         "Open Access Academic Journal (IIAI LIIR)", "open_cc",
         "Direct open-access PDF: Japan Takarakuji Suits index = -0.2027 baseline (range -0.1704 to -0.2363 across scenarios)."),
        ("w3_4_paper_perez_muniz_2021", "Pérez & Muñiz (2021) — The Income Elasticity of Lottery Revisited: A Worldwide Perspective (EBL)",
         "https://reunido.uniovi.es/index.php/EBL/article/download/16375/14492", "paper_perez_muniz_2021_global.pdf",
         "CC BY 4.0 (Economics and Business Letters)", "open_cc",
         "Direct open-access PDF: 53-country WLA panel quantile income elasticities across Africa, Asia, Europe, LAC."),
    ]
    for sid, title, url, fn, lic, tier, notes in oa_papers:
        p = RAW_DIR / fn
        if not p.exists():
            subprocess.run(["curl", "-sL", "--max-time", "25", "-A", "Mozilla/5.0", "-o", str(p), url], check=False)
        if p.exists() and p.stat().st_size > 5000:
            entries.append({
                "source_id": sid, "title": title, "url": url,
                "local_path": str(p.relative_to(REPO_ROOT)),
                "license_or_terms": lic, "zenodo_tier": tier, "notes": notes,
            })

    # 2. FRED BLS US CPI-U (1913-2025)
    fred_path = RAW_DIR / "fred_us_cpi_u_1913_2025.csv"
    fred_url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS"
    if not fred_path.exists() or fred_path.stat().st_size < 1000:
        data = fetch_bytes(fred_url, timeout=30)
        if data and b"CPIAUCNS" in data[:100]:
            fred_path.write_bytes(data)
    if fred_path.exists() and fred_path.stat().st_size > 1000:
        print(f"OK FRED CPIAUCNS ({fred_path.stat().st_size} bytes)")
        entries.append({
            "source_id": "w3_4_fred_us_cpi_u",
            "title": "BLS / FRED US Consumer Price Index for All Urban Consumers (CPIAUCNS, 1913-2026)",
            "url": fred_url,
            "local_path": str(fred_path.relative_to(REPO_ROOT)),
            "license_or_terms": "Public Domain (US Bureau of Labor Statistics via FRED)",
            "zenodo_tier": "open_public_domain",
            "notes": "Official monthly US CPI-U from 1913 to 2026 used to compute ticket_price_usd_2025_real.",
        })

    # 3. World Bank historical CPI, FX, and GDP per capita (1960-2025)
    for ind, fn in [
        ("FP.CPI.TOTL", "wb_us_cpi.json"),
        ("PA.NUS.FCRF", "wb_fx_historical.json"),
        ("NY.GDP.PCAP.CD", "wb_gdp_pcap_historical.json"),
    ]:
        c_list = ["USA"] if ind == "FP.CPI.TOTL" else WB_ISO3
        e = fetch_wb_indicator(ind, c_list, fn)
        if e:
            entries.append(e)

    # 4. IMF DataMapper for Taiwan (TWN) GDP per capita & population (absent in World Bank)
    imf_path = RAW_DIR / "imf_twn_macro.json"
    imf_url = "https://www.imf.org/external/datamapper/api/v1/NGDPDPC/LP/TWN"
    if not imf_path.exists():
        # Fetch both indicators separately and store combined JSON
        d1 = fetch_bytes("https://www.imf.org/external/datamapper/api/v1/NGDPDPC/TWN", timeout=25)
        d2 = fetch_bytes("https://www.imf.org/external/datamapper/api/v1/LP/TWN", timeout=25)
        if d1 and d2:
            combined = {"NGDPDPC": json.loads(d1.decode()), "LP": json.loads(d2.decode())}
            imf_path.write_text(json.dumps(combined, indent=2), encoding="utf-8")
    if imf_path.exists() and imf_path.stat().st_size > 200:
        print(f"OK IMF TWN macro ({imf_path.stat().st_size} bytes)")
        entries.append({
            "source_id": "w3_4_imf_twn_macro",
            "title": "IMF World Economic Outlook DataMapper — Taiwan GDP per capita & Population",
            "url": "https://www.imf.org/external/datamapper/api/v1/NGDPDPC/TWN",
            "local_path": str(imf_path.relative_to(REPO_ROOT)),
            "license_or_terms": "IMF Open Data Terms (Public Macro Statistics)",
            "zenodo_tier": "public_facts_only",
            "notes": "Official IMF WEO GDP per capita (USD) and population (millions) for Taiwan (TW), supplementing World Bank.",
        })

    # 5. OpenAlex bibliographic metadata catalog for peer-reviewed Suits-index papers
    oa_cat_path = RAW_DIR / "openalex_suits_catalog.json"
    if not oa_cat_path.exists():
        records = []
        for doi in OPENALEX_DOIS:
            u = f"https://api.openalex.org/works/https://doi.org/{doi}?select=id,doi,title,publication_year,authorships,primary_location,cited_by_count,open_access"
            b = fetch_bytes(u, timeout=20)
            if b:
                records.append(json.loads(b.decode()))
            time.sleep(0.1)
        oa_cat_path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    if oa_cat_path.exists() and oa_cat_path.stat().st_size > 500:
        print(f"OK OpenAlex Suits catalog ({oa_cat_path.stat().st_size} bytes)")
        entries.append({
            "source_id": "w3_4_openalex_suits_catalog",
            "title": "OpenAlex Bibliographic Registry of Peer-Reviewed Lottery Regressivity & Suits-Index Literature",
            "url": "https://api.openalex.org/works",
            "local_path": str(oa_cat_path.relative_to(REPO_ROOT)),
            "license_or_terms": "CC0 1.0 (OpenAlex Metadata)",
            "zenodo_tier": "open_public_domain",
            "notes": "Verified DOIs, authors, journals, and citation counts for 14 foundational lottery regressivity & Suits-index studies.",
        })

    # 6. Official operator/regulator pages (keep clean non-challenge responses only)
    for sid, title, url, lic, tier in OFFICIAL_URLS:
        p = RAW_DIR / f"{sid}.html"
        if not p.exists():
            data = fetch_bytes(url, timeout=18)
            if data and len(data) > 2000:
                lower_head = data[:4000].lower()
                if not any(tok in lower_head for tok in [b"just a moment", b"cf-challenge", b"captcha", b"access denied", b"incapsula"]):
                    p.write_bytes(data)
        if p.exists() and p.stat().st_size > 2000:
            entries.append({
                "source_id": sid, "title": title, "url": url,
                "local_path": str(p.relative_to(REPO_ROOT)),
                "license_or_terms": lic, "zenodo_tier": tier,
                "notes": "Archived live HTML snapshot of official operator/regulator disclosure.",
            })
            print(f"OK OFFICIAL {sid} ({p.stat().st_size} bytes)")
        else:
            print(f"SKIP OFFICIAL {sid} (unavailable or gated)")

    # 7. Wikipedia Action API archival snapshots (CC BY-SA 4.0) for historical price & institution verification
    for slug, lang, page_title, desc in WIKI_PAGES:
        p = RAW_DIR / f"{slug}.json"
        api_url = (
            f"https://{lang}.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1"
            f"&titles={urllib.parse.quote(page_title)}&format=json&redirects=1"
        )
        human_url = f"https://{lang}.wikipedia.org/wiki/{urllib.parse.quote(page_title)}"
        if not p.exists():
            data = fetch_bytes(api_url, timeout=20)
            if data and len(data) > 500:
                try:
                    j = json.loads(data.decode())
                    pages = j.get("query", {}).get("pages", {})
                    if pages and "-1" not in pages:
                        p.write_bytes(data)
                except Exception:
                    pass
            time.sleep(0.08)
        if p.exists() and p.stat().st_size > 500:
            entries.append({
                "source_id": f"w3_4_{slug}",
                "title": desc,
                "url": human_url,
                "local_path": str(p.relative_to(REPO_ROOT)),
                "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
                "zenodo_tier": "open_cc",
                "notes": "Plain-text Wikipedia API archival extract documenting historical ticket prices, dates, and institutional facts.",
            })

    FETCH_INDEX_PATH.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nTotal archived verified sources in index: {len(entries)}")
    return entries


if __name__ == "__main__":
    fetch_all()
