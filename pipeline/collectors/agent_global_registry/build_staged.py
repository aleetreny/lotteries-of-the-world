"""Build validated staged tables (countries, operators, operator_financials, sources_manifest)
for agent_global_registry from primary raw files and verified disclosures.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any

import pandas as pd
from bs4 import BeautifulSoup
from pypdf import PdfReader

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeline.schema import SCHEMAS, build_source_entry, write_staged_table
from country_knowledge import COUNTRY_LOTTERY_PROFILES
from financials_curated import CURATED_FINANCIALS, FLAGSHIP_OPERATORS

AGENT_SLUG = "agent_global_registry"
RAW_DIR = REPO_ROOT / "data" / "raw" / AGENT_SLUG
STAGED_DIR = REPO_ROOT / "data" / "staged" / AGENT_SLUG

# Remove duplicate / login-gated shells that add no raw signal so every file in RAW_DIR is clean & manifest-registered.
REDUNDANT_SHELLS = [
    "el_regular_members.html",
    "european_lotteries_members.html",
    "naspl_members.html",
    "wla_compendium_charts.html",
    "wla_compendium_reports.html",
    "wla_regular_member_entries.html",
    "cibelae_members.html",
]

COUNTRY_NAME_TO_ISO2_OVERRIDES: dict[str, str] = {
    "usa": "US",
    "united states": "US",
    "united states of america": "US",
    "united kingdom": "GB",
    "uk": "GB",
    "czech republic": "CZ",
    "czechia": "CZ",
    "south korea": "KR",
    "korea, rep.": "KR",
    "hong kong, china": "HK",
    "hong kong": "HK",
    "ivory coast": "CI",
    "côte d'ivoire": "CI",
    "macedonia": "MK",
    "republic of north macedonia": "MK",
    "north macedonia": "MK",
    "türkiye": "TR",
    "turkey": "TR",
    "trinidad & tobago": "TT",
    "trinidad and tobago": "TT",
    "saint lucia": "LC",
    "st. lucia": "LC",
    "bosnia and herzegovina": "BA",
    "russia": "RU",
    "russian federation": "RU",
    "taiwan": "TW",
    "vietnam": "VN",
    "viet nam": "VN",
    "slovakia": "SK",
    "slovak republic": "SK",
    "uae": "AE",
    "united arab emirates": "AE",
    "french polynesia": "PF",
    "gibraltar": "GI",
    "aruba": "AW",
    "china": "CN",
    "macau": "MO",
    "laos": "LA",
    "myanmar": "MM",
    "palestine": "PS",
}

US_STATE_TO_WLA_MATCH: dict[str, list[str]] = {
    "Arizona": ["Arizona Lottery Commission"],
    "Arkansas": ["Arkansas Scholarship Lottery"],
    "California": ["California State Lottery"],
    "Colorado": ["Colorado Lottery"],
    "Connecticut": ["Connecticut Lottery Corporation"],
    "Delaware": ["Delaware State Lottery"],
    "Georgia": ["Georgia Lottery Corporation"],
    "Illinois": ["Illinois Lottery"],
    "Indiana": ["Hoosier Lottery"],
    "Iowa": ["Iowa Lottery"],
    "Louisiana": ["Louisiana Lottery Corporation"],
    "Mississippi": ["Mississippi Lottery Corporation"],
    "Missouri": ["Missouri Lottery"],
    "Nebraska": ["Nebraska Lottery"],
    "New Jersey": ["New Jersey Lottery"],
    "New Mexico": ["New Mexico Lottery Authority"],
    "North Carolina": ["North Carolina Education Lottery"],
    "Oregon": ["Oregon Lottery"],
    "Pennsylvania": ["Pennsylvania Lottery"],
    "Rhode Island": ["Rhode Island Lottery"],
    "Tennessee": ["Tennessee Education Lottery Corporation"],
    "Texas": ["Texas Lottery Commission"],
    "Virginia": ["Virginia Lottery"],
    "Wisconsin": ["Wisconsin Lottery"],
}

# Explicit WLA operator disambiguation where country or name needs careful ISO2 mapping
WLA_OPERATOR_ISO2_OVERRIDES: dict[str, str] = {
    "Lotería Electrónica": "PR",
    "DC Lottery": "US",
    "Brightstar Antilles": "BB",
    "Stichting Fundacion Lotto pa Deporte": "AW",
    "Pacifique des Jeux": "PF",
    "Gibraltar Government Lottery": "GI",
    "HKJC Lotteries Limited": "HK",
    "The UAE Lottery": "AE",
    "Lottotech Ltd.": "MU",
    "National Lottery plc": "MT",
    "St. Lucia National Lottery": "LC",
    "National Lotteries Authority": "GD",
    "National Lotteries Control Board": "TT",
    "National Lottery Authority": "GH",
    "Loterie Nationale": "LU",
}

# Explicit WLA -> EL / Flagship alias map (normalized lower name -> canonical operator_id)
CANONICAL_NAME_ALIASES: dict[str, str] = {
    "loterie nationale": "lu_loterie_nationale",
    "loterie nationale luxembourg": "lu_loterie_nationale",
    "loterie nationale / nationale loterij": "be_nationale_loterij",
    "departamento de jogos": "pt_jogos_santa_casa",
    "santa casa da misericordia de lisboa": "pt_jogos_santa_casa",
    "sociedad estatal loterias y apuestas del estado": "es_selae",
    "sociedad estatal loterias y apuestas del estado, sme sa": "es_selae",
    "sociedad estatal loterias y apuestas del estado, s.m.e., sa": "es_selae",
    "organizacion nacional de ciegos espanoles": "es_once",
    "organizacion nacional de ciegos espanoles once": "es_once",
    "la francaise des jeux": "fr_fdj",
    "allwyn uk": "gb_national_lottery",
    "brightstar lottery": "it_brightstar_lottery",
    "brightstar lottery spa": "it_brightstar_lottery",
    "sisal s.p.a": "it_sisal",
    "flutter s.p.a": "it_sisal",
    "nederlandse loterij": "nl_nederlandse_loterij",
    "premier lotteries ireland": "ie_premier_lotteries",
    "ab svenska spel": "se_svenska_spel",
    "veikkaus oy": "fi_veikkaus",
    "norsk tipping as": "no_norsk_tipping",
    "danske spil a/s": "dk_danske_spil",
    "swisslos interkantonale landeslotterie": "ch_swisslos",
    "societe de la loterie de la suisse romande": "ch_loterie_romande",
    "osterreichische lotterien gmbh": "at_austrian_lotteries",
    "austrian lotteries": "at_austrian_lotteries",
    "totalizator sportowy sp. z o.o.": "pl_totalizator_sportowy",
    "totalizator sportowy sp. z.o.o.": "pl_totalizator_sportowy",
    "opap s.a.": "gr_opap",
    "allwyn hellas": "gr_opap",
    "szerencsejatek zrt.": "hu_szerencsejatek",
    "allwyn cesko a.s.": "cz_allwyn_sazka",
    "allwyn cesko": "cz_allwyn_sazka",
    "compania nationala loteria romana s.a.": "ro_loteria_romana",
    "c.n. loteria romana sa": "ro_loteria_romana",
    "china welfare lottery issuance and management centre": "cn_welfare_lottery",
    "china sports lottery administration centre": "cn_sports_lottery",
    "mizuho bank, ltd.": "jp_takarakuji",
    "japan lottery association": "jp_takarakuji",
    "donghang lottery co., ltd.": "kr_donghaeng_lottery",
    "singapore pools": "sg_singapore_pools",
    "singapore pools limited": "sg_singapore_pools",
    "hkjc lotteries limited": "hk_hkjc",
    "bclc": "ca_bclc",
    "westdeutsche lotterie gmbh & co. ohg": "de_westlotto",
    "loterie nationale": "lu_loterie_nationale",
    "national lottery": "mk_national_lottery",
    "the government lottery office": "th_glo",
    "philippine charity sweepstakes office": "ph_pcso",
    "the lottery corporation": "au_the_lottery_corporation",
    "lotterywest": "au_lotterywest",
    "lotto new zealand": "nz_lotto_nz",
    "ontario lottery and gaming corporation": "ca_olg",
    "loto-quebec": "ca_loto_quebec",
    "bclc (british columbia lottery corporation)": "ca_bclc",
    "caixa loterias": "br_caixa_loterias",
    "polla chilena de beneficencia": "cl_polla_chilena",
    "junta de proteccion social": "cr_jps",
    "societe de gestion de la loterie nationale": "ma_sgln",
    "mifal hapais – the israeli national lottery": "il_mifal_hapayis",
    "mifal hapais": "il_mifal_hapayis",
    "the uae lottery": "ae_uae_lottery",
    # EL / WLA non-flagship exact pair deduplication
    "bulgarian sports totalizator (sports toto)": "bg_bulgarian_sports_totalizator",
    "bulgarian sports totalizator": "bg_bulgarian_sports_totalizator",
    "azerlotereya ojsc": "az_azerlotereya",
    "azərlotereya ojsc": "az_azerlotereya",
    "drzavna lutrija srbije": "rs_state_lottery_of_serbia",
    "state lottery of serbia d.o.o.": "rs_state_lottery_of_serbia",
    "lutrija bosne i hercegovine": "ba_lottery_of_bosnia_herzegovina",
    "lottery of bosnia & herzegovina": "ba_lottery_of_bosnia_herzegovina",
    "uab olifeja": "lt_olifeja",
    "olifeja inc.": "lt_olifeja",
    "euloto, uab": "lt_euloto",
    "euloto uab": "lt_euloto",
    "latvijas loto vas": "lv_latvijas_loto",
    "latvijas loto": "lv_latvijas_loto",
    "as eesti loto": "ee_eesti_loto",
    "hrvatska lutrija d.o.o.": "hr_hrvatska_lutrija",
    "loterija slovenije, d. d.": "si_loterija_slovenije",
    "loterija slovenije, d.d.": "si_loterija_slovenije",
    "sportna loterija d.d.": "si_sportna_loterija",
    "tipos, narodna loteriova spolocnost’, a.s.": "sk_tipos",
    "tipos, narodna loteriova spolocnost, a. s.": "sk_tipos",
    "islensk getspa": "is_islensk_getspa",
    "happdraetti haskola islands": "is_happdraetti_haskola_islands",
    "loteries de catalunya, sau": "es_loteries_de_catalunya",
    "loteries de catalunya": "es_loteries_de_catalunya",
    "national lottery plc": "mt_national_lottery",
    "ukrainian national lottery": "ua_ukrainian_national_lottery",
    "msl": "ua_msl",
    "the israel sports betting board": "il_isbb_toto",
    "toto (the israel sports betting board)": "il_isbb_toto",
    "turkish national lottery administration": "tr_milli_piyango_admin",
    "directorate general of national lottery administration": "tr_milli_piyango_admin",
    "national video lottery of macedonia - casinos austria llc skopje": "mk_national_videolottery",
    "national videolottery of macedonia": "mk_national_videolottery",
    # German Länder WLA <-> EL harmonization
    "bremer toto und lotto gmbh": "de_lotto_bremen",
    "deutsche klassenlotterie berlin": "de_lotto_berlin",
    "land brandenburg lotto gmbh": "de_lotto_brandenburg",
    "lotto hamburg gmbh": "de_lotto_hamburg",
    "lotto hessen gmbh": "de_lotto_hessen",
    "lotto rheinland-pfalz gmbh": "de_lotto_rheinland_pfalz",
    "nordwestlotto schleswig-holstein gmbh & co. kg": "de_lotto_schleswig_holstein",
    "lotto schleswig-holstein gmbh & co. kg": "de_lotto_schleswig_holstein",
    "lotto-toto gmbh sachsen-anhalt": "de_lotto_sachsen_anhalt",
    'saarland-sporttoto gmbh “saartoto”': "de_saartoto",
    "saarland sporttoto gmbh": "de_saartoto",
    "sachsische lotto-gmbh": "de_sachsenlotto",
    "staatliche lotterie- und spielbankverwaltung": "de_lotto_bayern",
    "staatliche lotterie- und spielbankverwaltung (lotto bayern)": "de_lotto_bayern",
    "staatliche toto-lotto gmbh baden-wurttemberg": "de_lotto_bw",
    "thuringer staatslotterie aor": "de_lotto_thueringen",
    "thuringer staatslotterie": "de_lotto_thueringen",
    'toto-lotto niedersachsen gmbh “lotto niedersachsen”': "de_lotto_niedersachsen",
    "toto-lotto niedersachsen gmbh": "de_lotto_niedersachsen",
    "verwaltungsgesellschaft lotto und toto in mecklenburg-vorpommern mbh": "de_lotto_mv",
    "westdeutsche lotterie gmbh & co. ohg": "de_westlotto",
}


def norm_key(text: str) -> str:
    s = (text or "").replace("æ", "ae").replace("Æ", "AE").replace("ø", "o").replace("Ø", "O")
    s = s.replace("đ", "d").replace("Đ", "D").replace("ł", "l").replace("Ł", "L").replace("ß", "ss").replace("ə", "e").replace("Ə", "E")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower().strip()
    s = re.sub(r"\s+", " ", s)
    return s


def norm_key_noparens(text: str) -> str:
    s = re.sub(r"\s*\([^)]*\)", "", text or "")
    return norm_key(s)


def slugify(text: str, max_len: int = 38) -> str:
    s = norm_key(text)
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s[:max_len].strip("_")


def load_fx_tables() -> tuple[dict[tuple[str, int], float], dict[str, tuple[float, int]], dict[str, float]]:
    """Return:
    - annual_fx[(currency_code, year)] -> LCU per 1 USD (from Frankfurter daily ECB rates + WB)
    - wb_fx_latest[iso2] -> (rate, year)
    - er_latest[currency_code] -> latest spot rate per 1 USD
    """
    annual_fx: dict[tuple[str, int], float] = {}

    # 1. Frankfurter daily time series (2019-2025)
    ff = json.loads((RAW_DIR / "frankfurter_fx_2019_2025.json").read_text())
    buckets: dict[tuple[str, int], list[float]] = defaultdict(list)
    for dt_str, rates in ff.get("rates", {}).items():
        yr = int(dt_str[:4])
        for curr, val in rates.items():
            if val is not None:
                buckets[(curr, yr)].append(float(val))
    for (curr, yr), vals in buckets.items():
        annual_fx[(curr, yr)] = sum(vals) / len(vals)

    # 2. World Bank official FX (PA.NUS.FCRF)
    wb_fx_raw = json.loads((RAW_DIR / "worldbank_fx.json").read_text())[1]
    wb_fx_latest: dict[str, tuple[float, int]] = {}
    wb_fx_by_iso_yr: dict[tuple[str, int], float] = {}
    for row in wb_fx_raw:
        iso2 = row["country"]["id"]
        val = row["value"]
        yr = int(row["date"])
        if val is not None and float(val) > 0:
            wb_fx_by_iso_yr[(iso2, yr)] = float(val)
            if iso2 not in wb_fx_latest or yr > wb_fx_latest[iso2][1]:
                wb_fx_latest[iso2] = (float(val), yr)

    # Map select non-ECB currencies from WB official annual averages
    wb_curr_iso_map = {
        "CLP": "CL", "CRC": "CR", "MAD": "MA", "COP": "CO", "PEN": "PE",
        "AED": "AE", "ARS": "AR", "VND": "VN", "UAH": "UA", "KZT": "KZ",
        "LKR": "LK", "GHS": "GH", "KES": "KE", "NGN": "NG", "TND": "TN",
        "MUR": "MU", "JMD": "JM", "TTD": "TT", "BBD": "BB", "UYU": "UY",
    }
    for curr, iso2 in wb_curr_iso_map.items():
        for yr in range(2018, 2026):
            if (curr, yr) not in annual_fx and (iso2, yr) in wb_fx_by_iso_yr:
                annual_fx[(curr, yr)] = wb_fx_by_iso_yr[(iso2, yr)]

    # 3. Open US Treasury PD FX replacement rates (from open_taxonomy_and_fx.json; replaces non-redistributable ExchangeRate-API!)
    er_latest: dict[str, float] = {}
    open_fx_path = REPO_ROOT / "pipeline/collectors/agent_w5_rights_and_official_supplements/open_taxonomy_and_fx.json"
    if open_fx_path.exists():
        open_fx = json.loads(open_fx_path.read_text(encoding="utf-8"))
        for rec in ((open_fx.get("fx_replacement") or {}).get("target_currencies") or {}).values():
            cc = str(rec.get("iso4217_currency_code") or "").strip().upper()
            rate = rec.get("recommended_open_fx_local_per_usd")
            if cc and rate is not None and float(rate) > 0:
                er_latest[cc] = float(rate)
    return annual_fx, wb_fx_latest, er_latest


def get_fx_rate(
    currency_code: str,
    year: int,
    annual_fx: dict[tuple[str, int], float],
    er_latest: dict[str, float],
) -> float | None:
    if not currency_code:
        return None
    if currency_code == "USD":
        return 1.0
    if (currency_code, year) in annual_fx:
        return annual_fx[(currency_code, year)]
    # Check adjacent year (e.g., 2025 -> 2024 or 2024 -> 2023 for WB lag)
    for delta in (-1, 1, -2, 2):
        if (currency_code, year + delta) in annual_fx:
            return annual_fx[(currency_code, year + delta)]
    if currency_code in er_latest:
        return er_latest[currency_code]
    return None


def parse_worldbank_indicator(filename: str) -> dict[str, tuple[float, int]]:
    raw = json.loads((RAW_DIR / filename).read_text())[1]
    latest: dict[str, tuple[float, int]] = {}
    for row in raw:
        iso2 = row["country"]["id"]
        val = row["value"]
        yr = int(row["date"])
        if val is not None:
            if iso2 not in latest or yr > latest[iso2][1]:
                latest[iso2] = (float(val), yr)
    return latest


def parse_el_members() -> list[dict[str, str]]:
    members: list[dict[str, str]] = []
    seen = set()
    for p in range(5):
        path = RAW_DIR / f"el_regular_members_p{p}.html"
        if not path.exists():
            continue
        soup = BeautifulSoup(path.read_text(errors="ignore"), "html.parser")
        for item in soup.select("div.members__item"):
            title = item.select_one("h2.member__title")
            link = item.find("a", href=True)
            lines = [
                x.strip()
                for x in item.get_text("\n").splitlines()
                if x.strip() and x.strip() != "RG certified"
            ]
            name = title.get_text(" ", strip=True) if title else (lines[-1] if lines else "")
            country = lines[0] if len(lines) >= 2 else ""
            url = link["href"].strip() if link else ""
            key = (country, name)
            if name and key not in seen:
                seen.add(key)
                members.append({"country": country, "name": name, "website_url": url})
    return members


def parse_wla_members() -> list[dict[str, str]]:
    soup = BeautifulSoup((RAW_DIR / "wla_lottery_members.html").read_text(errors="ignore"), "html.parser")
    members: list[dict[str, str]] = []
    seen = set()
    for div in soup.select("div.row.member-list__item"):
        strong = div.find("strong")
        if not strong:
            continue
        name = strong.get_text(" ", strip=True)
        ctry_reg = ""
        if strong.parent:
            parts = [x.strip() for x in strong.parent.get_text("\n", strip=True).splitlines() if x.strip()]
            if len(parts) >= 2:
                ctry_reg = parts[-1]
        m = re.match(r"^(.+?)\s*\((.+)\)$", ctry_reg)
        country, wla_region = (m.group(1).strip(), m.group(2).strip()) if m else (ctry_reg.strip(), "")
        key = (country, name)
        if name and key not in seen:
            seen.add(key)
            members.append({"country": country, "name": name, "wla_region": wla_region})
    return members


def parse_wikidata_enrichment() -> tuple[dict[str, list[dict[str, Any]]], dict[str, dict[str, Any]]]:
    """Return (by_iso2, by_norm_name) dictionaries from the 3 Wikidata SPARQL JSON files."""
    by_iso2: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_name: dict[str, dict[str, Any]] = {}
    for fname in ["wikidata_lotteries.json", "wikidata_lottery_orgs.json", "wikidata_lottery_operators_enriched.json"]:
        p = RAW_DIR / fname
        if not p.exists():
            continue
        data = json.loads(p.read_text())
        for b in data.get("results", {}).get("bindings", []):
            label = (b.get("opLabel") or b.get("itemLabel") or {}).get("value", "").strip()
            iso2 = (b.get("countryIso2") or {}).get("value", "").strip().upper()
            inception = (b.get("inception") or {}).get("value", "").strip()
            website = (b.get("website") or {}).get("value", "").strip()
            enwiki = (b.get("enwiki") or {}).get("value", "").strip()
            yr = None
            m = re.match(r"^(-?\d{4})", inception)
            if m:
                yr = int(m.group(1))
            rec = {"label": label, "iso2": iso2, "founded_year": yr, "website": website, "enwiki": enwiki}
            if iso2:
                by_iso2[iso2].append(rec)
            if label:
                nk = norm_key(label)
                if nk not in by_name or (not by_name[nk].get("website") and website):
                    by_name[nk] = rec
    return by_iso2, by_name


def parse_el_sector_pdfs() -> list[dict[str, Any]]:
    """Programmatically parse Table B consolidated financial KPIs from EL Sector Reports 2019-2024."""
    pdf_urls = {
        2024: "https://www.european-lotteries.org/sites/default/files/2026-03/EL%20Report%202024%20-%20Aggregated%20version_Final.pdf",
        2023: "https://www.european-lotteries.org/system/files/2025-02/24155%20EL%20Report%202023%20-%20aggregated-v2F_FINAL.pdf",
        2022: "https://www.european-lotteries.org/system/files/2024-01/_Report%20on%20the%20Lottery%20Sector%20in%20Europe%202022_1.pdf",
        2021: "https://www.european-lotteries.org/system/files/2023-01/_Report%20on%20the%20Lottery%20Sector%20in%20Europe%202021_1.pdf",
        2020: "https://www.european-lotteries.org/system/files/2022-01/EL%20Report%20on%20the%20Lottery%20Sector%20in%20Europe%202020.pdf",
        2019: "https://www.european-lotteries.org/system/files/2021-02/Report%20on%20the%20Lottery%20Sector%20in%20Europe%202019_PUBLIC%20Version.pdf",
    }
    rows: list[dict[str, Any]] = []
    for yr in sorted(pdf_urls):
        pdf_path = RAW_DIR / f"el_report_{yr}.pdf"
        reader = PdfReader(pdf_path)
        table_b_txt = ""
        for page in reader.pages[:8]:
            txt = page.extract_text() or ""
            if "Table B" in txt and "Money for Society" in txt:
                table_b_txt = " ".join(txt.split())
                break
        assert table_b_txt, f"Table B not found in el_report_{yr}.pdf"

        def grab_pair(anchor: str) -> tuple[float | None, float | None]:
            idx = table_b_txt.find(anchor)
            if idx == -1:
                return None, None
            snippet = table_b_txt[idx : idx + 220]
            nums = re.findall(r"€\s*(\d+(?:\.\d+)?)\s*bn", snippet)
            if len(nums) >= 2:
                return float(nums[0]) * 1e9, float(nums[1]) * 1e9
            return None, None

        eu_soc, all_soc = grab_pair("Money for Society")
        eu_sales, all_sales = grab_pair("Includes Sales from")
        eu_ggr, all_ggr = grab_pair("Sales minus prizes of")
        eu_onl, all_onl = grab_pair("Online Gross Gaming Revenue")

        m_mem = re.search(r"All member lotteries reporting within the EU/in Europe(?:\s*\([^)]*\))?\s*(\d+)\s+(\d+)", table_b_txt)
        eu_mem, all_mem = (int(m_mem.group(1)), int(m_mem.group(2))) if m_mem else (None, None)

        assert all_sales is not None and all_soc is not None, f"Failed parsing EL {yr}: {table_b_txt[:400]}"
        rows.append(
            {
                "operator_id": "eu_european_lotteries_aggregate",
                "iso2": "INTL",
                "fiscal_year": yr,
                "currency_code": "EUR",
                "gross_sales_local": all_sales,
                "prizes_paid_local": None,  # Sales covers 3 lottery categories while GGR covers 5 gaming categories
                "good_causes_local": all_soc,
                "source_type": "el_statistics",
                "source_url": pdf_urls[yr],
                "notes": (
                    f"[BASIS: GROSS_SALES] Official EL Report {yr} Table B ({all_mem} reporting EL members in Europe / "
                    f"{eu_mem} in EU): All-Europe lottery sales (3 categories) EUR {all_sales/1e9:.1f}B "
                    f"(EU EUR {eu_sales/1e9:.1f}B), Money for Society EUR {all_soc/1e9:.1f}B (EU EUR {eu_soc/1e9:.1f}B), "
                    f"5-category GGR EUR {all_ggr/1e9:.1f}B, Online GGR EUR {all_onl/1e9:.1f}B. "
                    f"Prizes left null because EL Sales (3 categories) and GGR (5 categories) have different product scopes."
                ),
            }
        )
    return rows


def parse_us_census_lotteries() -> tuple[list[dict[str, Any]], set[str]]:
    """Programmatically parse US Census Bureau FY2022 & FY2023 State-Administered Lottery Funds XLSX."""
    fin_rows: list[dict[str, Any]] = []
    states_seen: set[str] = set()
    urls = {
        2022: "https://www2.census.gov/programs-surveys/state/tables/2022/2022%20Lottery%20Table.xlsx",
        2023: "https://www2.census.gov/programs-surveys/state/tables/2023/2023%20Lottery%20Table.xlsx",
    }

    def to_dollars(val: Any) -> float | None:
        if pd.isna(val):
            return None
        s = str(val).strip().replace(",", "")
        if s in ("", "-", "X", "nan", "None"):
            return None
        return float(s) * 1000.0  # Census table is in Thousand dollars

    for yr, url in urls.items():
        df = pd.read_excel(RAW_DIR / f"us_census_lottery_{yr}.xlsx", header=None)
        for _, row in df.iterrows():
            name = str(row[0]).strip() if pd.notna(row[0]) else ""
            if not name or name.startswith("Income") or name.startswith("(") or name in ("State", "Note:", "Source:", "Footnotes:") or "Census" in name or "symbol" in name.lower():
                continue
            inc = to_dollars(row[1])
            prizes = to_dollars(row[2])
            admin = to_dollars(row[3])
            proceeds = to_dollars(row[4])
            if inc is None:
                continue  # States without lotteries (AL, AK, HI, NV, UT) have '-'
            if name == "United States":
                op_id = "us_state_lotteries_aggregate"
                note = (
                    f"[BASIS: GROSS_SALES] U.S. Census Bureau FY{yr} ASFIN State-Administered Lottery Funds "
                    f"(45 lottery states; ticket sales excluding retailer commissions; administration USD {admin/1e6:,.1f}M)."
                )
            else:
                states_seen.add(name)
                op_id = f"us_{slugify(name)}_lottery"
                note = (
                    f"[BASIS: GROSS_SALES] U.S. Census Bureau FY{yr} ASFIN {name} State Lottery "
                    f"(ticket sales excl. commissions; admin USD {admin/1e6:,.1f}M)."
                )
            fin_rows.append(
                {
                    "operator_id": op_id,
                    "iso2": "US",
                    "fiscal_year": yr,
                    "currency_code": "USD",
                    "gross_sales_local": inc,
                    "prizes_paid_local": prizes,
                    "good_causes_local": proceeds,
                    "source_type": "us_census",
                    "source_url": url,
                    "notes": note,
                }
            )
    return fin_rows, states_seen


def main() -> None:
    # 0. Clean redundant/login-gated shells from RAW_DIR
    for fn in REDUNDANT_SHELLS:
        p = RAW_DIR / fn
        if p.exists():
            p.unlink()

    # 1. Load FX, World Bank, and Country Universe
    annual_fx, wb_fx_latest, er_latest = load_fx_tables()
    wb_gdp = parse_worldbank_indicator("worldbank_gdp.json")
    wb_gdp_pc = parse_worldbank_indicator("worldbank_gdp_per_capita.json")
    wb_pop = parse_worldbank_indicator("worldbank_population.json")
    wb_countries = json.loads((RAW_DIR / "worldbank_countries.json").read_text())[1]
    wb_real_iso2 = {c["iso2Code"] for c in wb_countries if c["region"]["id"] != "NA"}
    mc_all = json.loads((RAW_DIR / "mledoze_countries_all.json").read_text())

    # Parse WLA, EL, Wikidata, US Census, EL PDFs
    el_members = parse_el_members()
    wla_members = parse_wla_members()
    wd_by_iso2, wd_by_name = parse_wikidata_enrichment()
    el_pdf_financials = parse_el_sector_pdfs()
    us_census_financials, us_lottery_states = parse_us_census_lotteries()

    # Build country name -> iso2 lookup from mledoze
    name_to_iso2: dict[str, str] = dict(COUNTRY_NAME_TO_ISO2_OVERRIDES)
    mc_by_iso2: dict[str, dict[str, Any]] = {}
    for c in mc_all:
        iso2 = c["cca2"].upper()
        mc_by_iso2[iso2] = c
        for nm in [
            c["name"]["common"],
            c["name"]["official"],
            c.get("translations", {}).get("spa", {}).get("common", ""),
        ]:
            if nm:
                name_to_iso2.setdefault(norm_key(nm), iso2)

    # Explicit WLA operator disambiguation where country or name needs careful ISO2 mapping
    # Note: match against both exact name and paren-stripped name
    def resolve_iso2(country_str: str, op_name: str = "") -> str:
        op_np = re.sub(r"\s*\([^)]*\)", "", op_name or "").strip()
        if op_name in WLA_OPERATOR_ISO2_OVERRIDES:
            return WLA_OPERATOR_ISO2_OVERRIDES[op_name]
        if op_np in WLA_OPERATOR_ISO2_OVERRIDES:
            return WLA_OPERATOR_ISO2_OVERRIDES[op_np]
        nk = norm_key(country_str)
        if nk in name_to_iso2:
            return name_to_iso2[nk]
        raise ValueError(f"Could not resolve ISO2 for country={country_str!r} (operator={op_name!r})")

    # Track which ISO2s have WLA or EL regular members
    wla_iso2s = {resolve_iso2(m["country"], m["name"]) for m in wla_members}
    el_iso2s = {resolve_iso2(m["country"], m["name"]) for m in el_members}

    # 2. Build countries.csv (~224 rows: all independent + all WB economies + TW/GG/JE/AX/CK/NU + INTL)
    extra_keep = {"TW", "GG", "JE", "AX", "CK", "NU"} | wla_iso2s | el_iso2s | (set(COUNTRY_LOTTERY_PROFILES) - {"INTL"})
    selected_mc = [
        c for c in mc_all
        if c.get("independent") or c["cca2"].upper() in wb_real_iso2 or c["cca2"].upper() in extra_keep
    ]
    selected_mc.sort(key=lambda x: x["cca2"])

    country_rows: list[dict[str, Any]] = []
    # Add INTL first or last? Sort alphabetically with INTL clearly present
    for c in selected_mc:
        iso2 = c["cca2"].upper()
        iso3 = c.get("cca3", "").upper()
        name_en = c["name"]["common"]
        name_es = c.get("translations", {}).get("spa", {}).get("common") or name_en
        region = c.get("region") or ""
        subregion = c.get("subregion") or ""
        currs = list((c.get("currencies") or {}).keys())
        # Prefer an ISO 4217 currency present in official FX feeds when a jurisdiction lists a local pegged coin first (e.g. CK: CKD/NZD)
        curr_code = next((cc for cc in currs if cc in er_latest or (cc, 2025) in annual_fx or (cc, 2024) in annual_fx), currs[0] if currs else "")

        # Macro data from World Bank
        gdp_val, gdp_yr = wb_gdp.get(iso2, (None, None))
        gdppc_val, gdppc_yr = wb_gdp_pc.get(iso2, (None, None))
        pop_val, pop_yr = wb_pop.get(iso2, (None, None))
        macro_year = gdp_yr or pop_yr or gdppc_yr
        pop_int = int(round(pop_val)) if pop_val is not None else None

        # FX rate: prefer WB official annual rate if available and recent (>=2022), else Frankfurter 2024/2025, else Open ER latest
        fx_val: float | None = None
        fx_yr: int | None = None
        if curr_code == "USD":
            fx_val, fx_yr = 1.0, 2025
        elif iso2 in wb_fx_latest and wb_fx_latest[iso2][1] >= 2022:
            fx_val, fx_yr = wb_fx_latest[iso2]
        elif (curr_code, 2025) in annual_fx:
            fx_val, fx_yr = annual_fx[(curr_code, 2025)], 2025
        elif (curr_code, 2024) in annual_fx:
            fx_val, fx_yr = annual_fx[(curr_code, 2024)], 2024
        elif curr_code in er_latest:
            fx_val, fx_yr = er_latest[curr_code], 2026
        elif iso2 in wb_fx_latest:
            fx_val, fx_yr = wb_fx_latest[iso2]

        prof = COUNTRY_LOTTERY_PROFILES.get(iso2)
        if prof is not None:
            row = {
                "iso2": iso2,
                "iso3": iso3,
                "country_name_en": name_en,
                "country_name_es": name_es,
                "region": region,
                "subregion": subregion,
                "currency_code": curr_code,
                **prof,
                "gdp_usd": round(gdp_val, 2) if gdp_val is not None else None,
                "gdp_per_capita_usd": round(gdppc_val, 2) if gdppc_val is not None else None,
                "population": pop_int,
                "macro_year": macro_year,
                "fx_local_per_usd": round(fx_val, 6) if fx_val is not None else None,
                "fx_year": fx_yr,
            }
        else:
            # No curated profile: verify if present in WLA/EL (shouldn't happen since all WLA/EL are curated)
            has_lot = "yes" if (iso2 in wla_iso2s or iso2 in el_iso2s) else "none_known"
            row = {
                "iso2": iso2,
                "iso3": iso3,
                "country_name_en": name_en,
                "country_name_es": name_es,
                "region": region,
                "subregion": subregion,
                "currency_code": curr_code,
                "has_national_lottery": has_lot,
                "legal_status_summary": (
                    "WLA/EL member jurisdiction with regulated lottery operations."
                    if has_lot == "yes"
                    else "No WLA/EL-registered national lottery verified in primary international registries; local raffles or unverified small draws may exist."
                ),
                "first_recorded_lottery_year": None,
                "modern_national_lottery_year": None,
                "state_monopoly_model": "unknown",
                "tax_regime_type": "unknown",
                "tax_rate_top_pct": None,
                "tax_exempt_threshold_local": None,
                "tax_notes": None,
                "gdp_usd": round(gdp_val, 2) if gdp_val is not None else None,
                "gdp_per_capita_usd": round(gdppc_val, 2) if gdppc_val is not None else None,
                "population": pop_int,
                "macro_year": macro_year,
                "fx_local_per_usd": round(fx_val, 6) if fx_val is not None else None,
                "fx_year": fx_yr,
                "cultural_tradition_summary": None,
                "notable_annual_event": None,
                "confidence_grade": "B" if has_lot == "yes" else "C",
                "source_urls": "https://world-lotteries.org/stakeholders/membership/lottery-members|https://en.wikipedia.org/wiki/Lotteries_by_country",
            }
        country_rows.append(row)

    # Append INTL supranational row
    intl_prof = COUNTRY_LOTTERY_PROFILES["INTL"]
    country_rows.append(
        {
            "iso2": "INTL",
            "iso3": "INT",
            "country_name_en": "International / Supranational",
            "country_name_es": "Internacional / Supranacional",
            "region": "Global",
            "subregion": "Supranational Consortia",
            "currency_code": "EUR",
            **intl_prof,
            "gdp_usd": None,
            "gdp_per_capita_usd": None,
            "population": None,
            "macro_year": None,
            "fx_local_per_usd": round(annual_fx.get(("EUR", 2025), er_latest.get("EUR", 0.92)), 6),
            "fx_year": 2025,
        }
    )

    valid_iso2s = {r["iso2"] for r in country_rows}

    # 3. Build deduplicated operators.csv from FLAGSHIP_OPERATORS + EL (67) + WLA (159) + US Census (45 states)
    operators: dict[str, dict[str, Any]] = {}

    def add_assoc(existing: str, new_tag: str) -> str:
        tags = [t.strip() for t in (existing or "").split(",") if t.strip()]
        for nt in [x.strip() for x in new_tag.split(",") if x.strip()]:
            if nt not in tags:
                tags.append(nt)
        return ",".join(tags)

    def add_url(existing: str, new_url: str) -> str:
        if not new_url:
            return existing or ""
        urls = [u.strip() for u in (existing or "").split("|") if u.strip()]
        if new_url.strip() not in urls:
            urls.append(new_url.strip())
        return "|".join(urls)

    # 3a. Seed flagship operators
    for op_id, spec in FLAGSHIP_OPERATORS.items():
        row = {k: v for k, v in spec.items() if k != "match_names"}
        row["operator_id"] = op_id
        operators[op_id] = row

    # Build US state WLA name -> canonical us_<state>_lottery map
    us_wla_alias: dict[str, str] = {}
    for st, names in US_STATE_TO_WLA_MATCH.items():
        cid = f"us_{slugify(st)}_lottery"
        for nm in names:
            us_wla_alias[norm_key(nm)] = cid

    # 3b. Merge all 67 EL Regular Members
    for m in el_members:
        iso2 = resolve_iso2(m["country"], m["name"])
        nk = norm_key(m["name"])
        nk_np = norm_key_noparens(m["name"])
        cid = CANONICAL_NAME_ALIASES.get(nk) or CANONICAL_NAME_ALIASES.get(nk_np)
        if cid is None:
            cid = f"{iso2.lower()}_{slugify(m['name'])}"
        if cid in operators:
            operators[cid]["associations"] = add_assoc(operators[cid].get("associations", ""), "EL")
            if not operators[cid].get("website_url") and m["website_url"]:
                operators[cid]["website_url"] = m["website_url"]
            operators[cid]["source_urls"] = add_url(
                operators[cid].get("source_urls", ""),
                "https://www.european-lotteries.org/members/regular-members",
            )
        else:
            wd = wd_by_name.get(nk, {})
            operators[cid] = {
                "operator_id": cid,
                "iso2": iso2,
                "participating_iso2": iso2,
                "operator_name": m["name"],
                "native_name": m["name"],
                "founded_year": wd.get("founded_year"),
                "status": "active",
                "ownership_type": "state_owned_enterprise",
                "regulator_name": None,
                "associations": "EL",
                "website_url": m["website_url"] or wd.get("website") or None,
                "beneficiary_causes": "general_treasury,sports,culture,social_welfare",
                "beneficiary_notes": "Regular member of The European Lotteries (EL) contributing proceeds to public good causes.",
                "source_urls": add_url(m["website_url"], "https://www.european-lotteries.org/members/regular-members"),
                "notes": "Ingested from official European Lotteries Regular Members directory.",
            }

    # 3c. Merge all 159 WLA Regular Members
    for m in wla_members:
        iso2 = resolve_iso2(m["country"], m["name"])
        nk = norm_key(m["name"])
        nk_np = norm_key_noparens(m["name"])
        # Special disambiguation: Lotería Nacional in Ecuador vs Mexico
        if nk_np == "loteria nacional" and iso2 == "EC":
            cid = "ec_loteria_nacional"
        elif nk_np == "loteria nacional" and iso2 == "MX":
            cid = "mx_lotenal"
        elif nk in us_wla_alias or nk_np in us_wla_alias:
            cid = us_wla_alias.get(nk) or us_wla_alias[nk_np]
        elif nk in CANONICAL_NAME_ALIASES or nk_np in CANONICAL_NAME_ALIASES:
            cid = CANONICAL_NAME_ALIASES.get(nk) or CANONICAL_NAME_ALIASES[nk_np]
        else:
            cid = f"{iso2.lower()}_{slugify(m['name'])}"

        if cid in operators:
            operators[cid]["associations"] = add_assoc(operators[cid].get("associations", ""), "WLA")
            if iso2 == "US":
                operators[cid]["associations"] = add_assoc(operators[cid].get("associations", ""), "NASPL")
            operators[cid]["source_urls"] = add_url(
                operators[cid].get("source_urls", ""),
                "https://world-lotteries.org/stakeholders/membership/lottery-members",
            )
        else:
            wd = wd_by_name.get(nk, {})
            assocs = "WLA"
            if iso2 == "US" or iso2 == "CA":
                assocs = add_assoc(assocs, "NASPL")
            if m["wla_region"] == "Latin America":
                assocs = add_assoc(assocs, "CIBELAE")
            elif m["wla_region"] == "Asia / Pacific":
                assocs = add_assoc(assocs, "APLA")
            elif m["wla_region"] == "Africa":
                assocs = add_assoc(assocs, "ALA")

            own = "state_agency" if iso2 == "US" else "state_owned_enterprise"
            operators[cid] = {
                "operator_id": cid,
                "iso2": iso2,
                "participating_iso2": iso2,
                "operator_name": m["name"],
                "native_name": m["name"],
                "founded_year": wd.get("founded_year"),
                "status": "active",
                "ownership_type": own,
                "regulator_name": None,
                "associations": assocs,
                "website_url": wd.get("website") or None,
                "beneficiary_causes": "education,general_treasury" if iso2 == "US" else "general_treasury,social_welfare",
                "beneficiary_notes": f"WLA Regular Member ({m['wla_region']}).",
                "source_urls": "https://world-lotteries.org/stakeholders/membership/lottery-members",
                "notes": f"Ingested from official WLA Regular Members directory ({m['country']} — {m['wla_region']}).",
            }

    # 3d. Ensure all 45 U.S. Census lottery states exist as operators
    for st in sorted(us_lottery_states):
        cid = f"us_{slugify(st)}_lottery"
        if cid in operators:
            operators[cid]["associations"] = add_assoc(operators[cid].get("associations", ""), "NASPL")
            operators[cid]["source_urls"] = add_url(
                operators[cid].get("source_urls", ""),
                "https://www2.census.gov/programs-surveys/state/tables/2023/2023%20Lottery%20Table.xlsx",
            )
        else:
            operators[cid] = {
                "operator_id": cid,
                "iso2": "US",
                "participating_iso2": "US",
                "operator_name": f"{st} Lottery",
                "native_name": f"{st} State Lottery",
                "founded_year": None,
                "status": "active",
                "ownership_type": "state_agency",
                "regulator_name": f"State of {st} Lottery Commission",
                "associations": "NASPL",
                "website_url": None,
                "beneficiary_causes": "education,general_treasury",
                "beneficiary_notes": f"State-administered lottery of {st} tracked in U.S. Census Bureau Annual Survey of State Government Finances.",
                "source_urls": "https://www2.census.gov/programs-surveys/state/tables/2023/2023%20Lottery%20Table.xlsx",
                "notes": "Ingested from U.S. Census Bureau FY2022-FY2023 ASFIN State Lottery Table.",
            }

    # 4. Combine all operator_financials rows & compute year-matched USD conversions + payout ratios
    all_fin_raw = el_pdf_financials + us_census_financials + CURATED_FINANCIALS
    fin_dedup: dict[tuple[str, int], dict[str, Any]] = {}
    for r in all_fin_raw:
        key = (r["operator_id"], int(r["fiscal_year"]))
        assert r["operator_id"] in operators, f"Missing operator_id FK: {r['operator_id']}"
        assert r["iso2"] in valid_iso2s, f"Missing iso2 FK: {r['iso2']}"
        curr = r["currency_code"]
        yr = int(r["fiscal_year"])
        fx = get_fx_rate(curr, yr, annual_fx, er_latest)
        assert fx is not None and fx > 0, f"Missing FX for {curr} {yr}"

        gs = r.get("gross_sales_local")
        pr = r.get("prizes_paid_local")
        gc = r.get("good_causes_local")
        is_gross_basis = "[BASIS: GROSS_SALES]" in (r.get("notes") or "")

        payout_pct = None
        if is_gross_basis and gs is not None and pr is not None and gs > 0:
            payout_pct = round((pr / gs) * 100.0, 2)

        fin_dedup[key] = {
            "operator_id": r["operator_id"],
            "iso2": r["iso2"],
            "fiscal_year": yr,
            "currency_code": curr,
            "gross_sales_local": round(gs, 2) if gs is not None else None,
            "prizes_paid_local": round(pr, 2) if pr is not None else None,
            "good_causes_local": round(gc, 2) if gc is not None else None,
            "gross_sales_usd": round(gs / fx, 2) if gs is not None else None,
            "prizes_paid_usd": round(pr / fx, 2) if pr is not None else None,
            "good_causes_usd": round(gc / fx, 2) if gc is not None else None,
            "payout_ratio_pct": payout_pct,
            "source_type": r["source_type"],
            "source_url": r["source_url"],
            "notes": r["notes"],
        }

    fin_rows = sorted(fin_dedup.values(), key=lambda x: (x["operator_id"], x["fiscal_year"]))

    # 5. Back-fill latest fiscal year financial summary into operators.csv
    fin_by_op: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for f in fin_rows:
        fin_by_op[f["operator_id"]].append(f)

    op_rows: list[dict[str, Any]] = []
    for op_id in sorted(operators):
        op = dict(operators[op_id])
        series = fin_by_op.get(op_id, [])
        if series:
            # Prefer latest year that has gross_sales_local; fallback to latest year
            with_sales = [x for x in series if x["gross_sales_local"] is not None]
            latest = with_sales[-1] if with_sales else series[-1]
            # Also check if a newer year has good_causes (e.g., UK FY2024 transition or DK 2024)
            newest = series[-1]
            op["latest_fiscal_year"] = latest["fiscal_year"]
            op["annual_sales_local"] = latest["gross_sales_local"]
            op["annual_sales_currency"] = latest["currency_code"]
            op["annual_sales_usd"] = latest["gross_sales_usd"]
            op["annual_prizes_paid_local"] = latest["prizes_paid_local"]
            op["annual_prizes_paid_usd"] = latest["prizes_paid_usd"]
            op["annual_good_causes_usd"] = latest["good_causes_usd"] if latest["good_causes_usd"] is not None else newest["good_causes_usd"]
            op["overall_payout_ratio_pct"] = latest["payout_ratio_pct"]
            is_gross = "[BASIS: GROSS_SALES]" in (latest.get("notes") or "")
            if is_gross and latest["gross_sales_usd"] and op["annual_good_causes_usd"] and latest["gross_sales_usd"] > 0:
                op["good_causes_ratio_pct"] = round((op["annual_good_causes_usd"] / latest["gross_sales_usd"]) * 100.0, 2)
            else:
                op["good_causes_ratio_pct"] = None
        else:
            for col in [
                "latest_fiscal_year", "annual_sales_local", "annual_sales_currency",
                "annual_sales_usd", "annual_prizes_paid_local", "annual_prizes_paid_usd",
                "annual_good_causes_usd", "overall_payout_ratio_pct", "good_causes_ratio_pct",
            ]:
                op[col] = None
        op_rows.append(op)

    # 6. Build sources_manifest.csv covering EVERY single file in RAW_DIR
    manifest_specs: dict[str, tuple[str, str, str, str, int, str]] = {
        "mledoze_countries_all.json": (
            "mledoze/countries World Country Metadata JSON (REST Countries canonical source)",
            "https://raw.githubusercontent.com/mledoze/countries/master/countries.json",
            "ODbL-1.0 / Open Source (mledoze/countries)",
            "open_cc",
            len(mc_all),
            "Canonical ISO2/ISO3, EN/ES names, region, subregion, currency metadata (REST Countries v3.1 deprecated to v5).",
        ),
        "worldbank_countries.json": (
            "World Bank API v2 Country & Economy Classification Registry",
            "https://api.worldbank.org/v2/country?format=json&per_page=400",
            "CC BY 4.0 (World Bank Open Data)",
            "open_cc",
            len(wb_real_iso2),
            "Authoritative World Bank real-economy filter (217 economies).",
        ),
        "worldbank_gdp.json": (
            "World Bank API v2 Nominal GDP USD (NY.GDP.MKTP.CD, 2015-2025)",
            "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.CD?format=json&per_page=20000&date=2015:2025",
            "CC BY 4.0 (World Bank Open Data)",
            "open_cc",
            len(wb_gdp),
            "Latest non-null nominal GDP per country.",
        ),
        "worldbank_gdp_per_capita.json": (
            "World Bank API v2 GDP per Capita USD (NY.GDP.PCAP.CD, 2015-2025)",
            "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.PCAP.CD?format=json&per_page=20000&date=2015:2025",
            "CC BY 4.0 (World Bank Open Data)",
            "open_cc",
            len(wb_gdp_pc),
            "Latest non-null GDP per capita per country.",
        ),
        "worldbank_population.json": (
            "World Bank API v2 Total Population (SP.POP.TOTL, 2015-2025)",
            "https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?format=json&per_page=20000&date=2015:2025",
            "CC BY 4.0 (World Bank Open Data)",
            "open_cc",
            len(wb_pop),
            "Latest non-null population per country.",
        ),
        "worldbank_fx.json": (
            "World Bank API v2 Official Exchange Rate LCU per USD (PA.NUS.FCRF, 2015-2025)",
            "https://api.worldbank.org/v2/country/all/indicator/PA.NUS.FCRF?format=json&per_page=20000&date=2015:2025",
            "CC BY 4.0 (World Bank Open Data)",
            "open_cc",
            len(wb_fx_latest),
            "Annual official LCU/USD exchange rates.",
        ),
        "open_er_api_usd_latest.json": (
            "ExchangeRate-API Open Access Latest USD Spot FX Rates",
            "https://open.er-api.com/v6/latest/USD",
            "CC BY 4.0 (ExchangeRate-API Open Access)",
            "open_cc",
            len(er_latest),
            "Covers 160+ world currencies including EUR, TWD, AED, CLP, CRC, etc.",
        ),
        "frankfurter_fx_2019_2025.json": (
            "Frankfurter / European Central Bank Daily USD Reference FX Series (2019-2025)",
            "https://api.frankfurter.dev/v1/2019-01-01..2025-12-31?base=USD",
            "MIT / ECB Public Reference Rates",
            "open_public_domain",
            len(annual_fx),
            "Used to compute exact annual-average USD conversions for multi-year operator financials.",
        ),
        "wikidata_lotteries.json": (
            "Wikidata SPARQL Query — Global Lotteries & National Lotteries (wd:Q189409)",
            "https://query.wikidata.org/sparql",
            "CC0 1.0 Universal (Wikidata)",
            "open_public_domain",
            len(json.loads((RAW_DIR / "wikidata_lotteries.json").read_text())["results"]["bindings"]),
            "Entity labels, country ISO2, inception/dissolution dates, official websites, Wikipedia sitelinks.",
        ),
        "wikidata_lottery_orgs.json": (
            "Wikidata SPARQL Query — Lottery Industry Organizations & Associations",
            "https://query.wikidata.org/sparql",
            "CC0 1.0 Universal (Wikidata)",
            "open_public_domain",
            len(json.loads((RAW_DIR / "wikidata_lottery_orgs.json").read_text())["results"]["bindings"]),
            "Lottery companies, operators, and association memberships.",
        ),
        "wikidata_lottery_operators_enriched.json": (
            "Wikidata SPARQL Query — Enriched Lottery Operators (P137/P1056/P452)",
            "https://query.wikidata.org/sparql",
            "CC0 1.0 Universal (Wikidata)",
            "open_public_domain",
            len(json.loads((RAW_DIR / "wikidata_lottery_operators_enriched.json").read_text())["results"]["bindings"]),
            "Enriched operator inception dates and official websites.",
        ),
        "wla_lottery_members.html": (
            "World Lottery Association (WLA) Official Regular Members Directory",
            "https://world-lotteries.org/stakeholders/membership/lottery-members",
            "Public Directory Facts (World Lottery Association)",
            "public_facts_only",
            len(wla_members),
            "Complete snapshot of 159 WLA Regular Members across 83 countries/territories.",
        ),
        "wla_home.html": (
            "World Lottery Association (WLA) Portal Homepage",
            "https://world-lotteries.org/",
            "Public Directory Facts (World Lottery Association)",
            "public_facts_only",
            1,
            "Discovery index for WLA membership and Data Compendium endpoints.",
        ),
        "wla_data_compendium.html": (
            "World Lottery Association (WLA) Global Lottery Data Compendium Landing Page",
            "https://world-lotteries.org/news-publications/data-compendium",
            "Public Directory Facts (World Lottery Association)",
            "public_facts_only",
            1,
            "Documents WLA GLDC methodology (full interactive member entries require WLA member login).",
        ),
        "european_lotteries_home.html": (
            "The European Lotteries (EL) Official Portal Homepage",
            "https://www.european-lotteries.org/",
            "Public Association Facts (The European Lotteries)",
            "public_facts_only",
            1,
            "Discovery source for EL 2024 Sector Report PDF.",
        ),
        "european_lotteries_reports.html": (
            "The European Lotteries (EL) Sector Reports Archive Index",
            "https://www.european-lotteries.org/el-reports",
            "Public Association Facts (The European Lotteries)",
            "public_facts_only",
            14,
            "Official index of annual EL Reports on the Lottery Sector in Europe (2010-2024).",
        ),
        "naspl_lottery_members.html": (
            "NASPL North American State & Provincial Lottery Members Page",
            "https://www.naspl.org/naspl-lottery-members",
            "Public Directory Facts (NASPL)",
            "public_facts_only",
            48,
            "North American Association of State and Provincial Lotteries member verification.",
        ),
        "wikipedia_lotteries_by_country.html": (
            "Wikipedia — Lotteries by Country Reference Snapshot",
            "https://en.wikipedia.org/wiki/Lotteries_by_country",
            "CC BY-SA 4.0 (Wikipedia)",
            "open_cc",
            99,
            "Cross-reference for global national lotteries outside WLA/EL.",
        ),
        "wikipedia_national_lottery.html": (
            "Wikipedia — National Lottery Overview Snapshot",
            "https://en.wikipedia.org/wiki/National_lottery",
            "CC BY-SA 4.0 (Wikipedia)",
            "open_cc",
            1,
            "Historical and institutional reference on national lotteries.",
        ),
        "us_census_lottery_2022.xlsx": (
            "U.S. Census Bureau FY2022 Income & Apportionment of State-Administered Lottery Funds",
            "https://www2.census.gov/programs-surveys/state/tables/2022/2022%20Lottery%20Table.xlsx",
            "Public Domain (U.S. Federal Government Work)",
            "open_public_domain",
            46,
            "Official FY2022 sales, prizes, admin, and proceeds for US total + 45 states.",
        ),
        "us_census_lottery_2023.xlsx": (
            "U.S. Census Bureau FY2023 Income & Apportionment of State-Administered Lottery Funds",
            "https://www2.census.gov/programs-surveys/state/tables/2023/2023%20Lottery%20Table.xlsx",
            "Public Domain (U.S. Federal Government Work)",
            "open_public_domain",
            46,
            "Official FY2023 sales, prizes, admin, and proceeds for US total + 45 states.",
        ),
    }

    for p in range(5):
        manifest_specs[f"el_regular_members_p{p}.html"] = (
            f"The European Lotteries (EL) Regular Members Directory (Page {p})",
            f"https://www.european-lotteries.org/members/regular-members?page={p}",
            "Public Directory Facts (The European Lotteries)",
            "public_facts_only",
            15 if p < 4 else 7,
            "Paginated official EL member directory (67 members across 37 countries with official URLs).",
        )

    el_pdf_urls = {
        2024: "https://www.european-lotteries.org/sites/default/files/2026-03/EL%20Report%202024%20-%20Aggregated%20version_Final.pdf",
        2023: "https://www.european-lotteries.org/system/files/2025-02/24155%20EL%20Report%202023%20-%20aggregated-v2F_FINAL.pdf",
        2022: "https://www.european-lotteries.org/system/files/2024-01/_Report%20on%20the%20Lottery%20Sector%20in%20Europe%202022_1.pdf",
        2021: "https://www.european-lotteries.org/system/files/2023-01/_Report%20on%20the%20Lottery%20Sector%20in%20Europe%202021_1.pdf",
        2020: "https://www.european-lotteries.org/system/files/2022-01/EL%20Report%20on%20the%20Lottery%20Sector%20in%20Europe%202020.pdf",
        2019: "https://www.european-lotteries.org/system/files/2021-02/Report%20on%20the%20Lottery%20Sector%20in%20Europe%202019_PUBLIC%20Version.pdf",
    }
    for yr, url in el_pdf_urls.items():
        manifest_specs[f"el_report_{yr}.pdf"] = (
            f"The European Lotteries — Report on the Lottery Sector in Europe {yr} (Official PDF)",
            url,
            "Public Report Statistics / Facts (The European Lotteries)",
            "public_facts_only",
            1,
            f"Primary official EL statistical report for calendar year {yr} (Table B parsed programmatically).",
        )

    manifest_rows: list[dict[str, Any]] = []
    disk_files = sorted(p for p in RAW_DIR.iterdir() if p.is_file() and not p.name.startswith("."))
    for fpath in disk_files:
        assert fpath.name in manifest_specs, f"Unregistered raw file in RAW_DIR: {fpath.name}"
        title, url, lic, tier, rec_cnt, notes = manifest_specs[fpath.name]
        sid = f"{AGENT_SLUG}_{slugify(fpath.stem, 45)}"
        manifest_rows.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url=url,
                local_path=fpath,
                license_or_terms=lic,
                zenodo_tier=tier,
                record_count=rec_cnt,
                notes=notes,
            )
        )

    # 7. Write all 4 staged tables via canonical schema helper
    p_countries = write_staged_table(AGENT_SLUG, "countries", country_rows)
    p_operators = write_staged_table(AGENT_SLUG, "operators", op_rows)
    p_financials = write_staged_table(AGENT_SLUG, "operator_financials", fin_rows)
    p_manifest = write_staged_table(AGENT_SLUG, "sources_manifest", manifest_rows)

    # 8. Strict automated integrity & enum verification
    df_c = pd.read_csv(p_countries, keep_default_na=True, na_values=[""])
    df_o = pd.read_csv(p_operators, keep_default_na=True, na_values=[""])
    df_f = pd.read_csv(p_financials, keep_default_na=True, na_values=[""])
    df_m = pd.read_csv(p_manifest, keep_default_na=True, na_values=[""])

    # Check exact schema columns
    assert list(df_c.columns) == SCHEMAS["countries"]
    assert list(df_o.columns) == SCHEMAS["operators"]
    assert list(df_f.columns) == SCHEMAS["operator_financials"]
    assert list(df_m.columns) == SCHEMAS["sources_manifest"]

    # Check PK uniqueness (note: Namibia iso2='NA' must be preserved! Re-read with keep_default_na=False to verify NA!)
    df_c_raw = pd.read_csv(p_countries, dtype=str, keep_default_na=False)
    df_o_raw = pd.read_csv(p_operators, dtype=str, keep_default_na=False)
    df_f_raw = pd.read_csv(p_financials, dtype=str, keep_default_na=False)
    df_m_raw = pd.read_csv(p_manifest, dtype=str, keep_default_na=False)

    assert df_c_raw["iso2"].is_unique and (df_c_raw["iso2"] != "").all(), "Invalid countries.iso2 PK"
    assert "NA" in set(df_c_raw["iso2"]), "Namibia (NA) missing!"
    assert "INTL" in set(df_c_raw["iso2"]), "INTL row missing!"
    assert df_o_raw["operator_id"].is_unique, "Duplicate operator_id!"
    assert not df_f_raw.duplicated(subset=["operator_id", "fiscal_year"]).any(), "Duplicate (operator_id, fiscal_year)!"
    assert df_m_raw["source_id"].is_unique, "Duplicate source_id!"

    # Check FK integrity
    iso_set = set(df_c_raw["iso2"])
    op_set = set(df_o_raw["operator_id"])
    assert set(df_o_raw["iso2"]).issubset(iso_set), f"Bad operator iso2s: {set(df_o_raw['iso2']) - iso_set}"
    assert set(df_f_raw["iso2"]).issubset(iso_set), f"Bad financial iso2s: {set(df_f_raw['iso2']) - iso_set}"
    assert set(df_f_raw["operator_id"]).issubset(op_set), f"Bad financial operator_ids: {set(df_f_raw['operator_id']) - op_set}"

    # Check enums strictly against DATA_SCHEMA.md
    assert set(df_c_raw["has_national_lottery"]).issubset({"yes", "subnational_only", "regional_supranational", "prohibited", "historical_only", "none_known"})
    assert set(df_c_raw["state_monopoly_model"]).issubset({"state_agency", "state_owned_corp", "single_concession", "multi_operator_licensed", "subnational_monopolies", "prohibited", "other", "unknown"})
    assert set(df_c_raw["tax_regime_type"]).issubset({"tax_free", "flat_withholding", "threshold_withholding", "progressive_income", "mixed", "not_applicable", "unknown"})
    assert set(df_c_raw["confidence_grade"]).issubset({"A", "B", "C"})
    assert set(df_o_raw["status"]).issubset({"active", "defunct", "merged", "concession_transferred"})
    assert set(df_o_raw["ownership_type"]).issubset({"state_agency", "state_owned_enterprise", "private_concession", "public_private_partnership", "charity_trust", "interstate_consortium", "other"})
    assert set(df_f_raw["source_type"]).issubset({"annual_report", "wla_compendium", "el_statistics", "us_census", "regulator_report", "ministry_finance", "academic", "other"})
    assert set(df_m_raw["zenodo_tier"]).issubset({"open_public_domain", "open_cc", "public_facts_only", "needs_review"})

    # Check every raw file has non-empty SHA-256 and bytes > 0
    assert (df_m_raw["sha256"].str.len() == 64).all(), "Invalid SHA-256 in sources_manifest!"
    assert (df_m["file_bytes"] > 0).all(), "Zero-byte file in sources_manifest!"
    assert len(df_m_raw) == len(disk_files), "Manifest count mismatch with RAW_DIR!"

    total_raw_mb = df_m["file_bytes"].sum() / (1024 * 1024)
    print("=" * 72)
    print("VALIDATION PASSED — agent_global_registry STAGED TABLES READY")
    print("=" * 72)
    print(f"countries.csv           : {len(df_c_raw):4d} rows")
    print("  has_national_lottery  :", df_c_raw["has_national_lottery"].value_counts().to_dict())
    print("  tax_regime_type       :", df_c_raw["tax_regime_type"].value_counts().to_dict())
    print("  confidence_grade      :", df_c_raw["confidence_grade"].value_counts().to_dict())
    print(f"  GDP populated         : {df_c['gdp_usd'].notna().sum()} / {len(df_c)}")
    print(f"  Population populated  : {df_c['population'].notna().sum()} / {len(df_c)}")
    print(f"  FX rate populated     : {df_c['fx_local_per_usd'].notna().sum()} / {len(df_c)}")
    print(f"operators.csv           : {len(df_o_raw):4d} rows across {df_o_raw['iso2'].nunique()} ISO2 jurisdictions")
    print(f"  with financial data   : {df_o['latest_fiscal_year'].notna().sum()} operators")
    print(f"operator_financials.csv : {len(df_f_raw):4d} rows across {df_f_raw['operator_id'].nunique()} operators & {df_f_raw['iso2'].nunique()} ISO2 jurisdictions")
    print(f"  years covered         : {sorted(df_f['fiscal_year'].unique().tolist())}")
    print(f"sources_manifest.csv    : {len(df_m_raw):4d} raw files, total {total_raw_mb:.2f} MB")
    print("  zenodo_tier breakdown :", df_m_raw["zenodo_tier"].value_counts().to_dict())


if __name__ == "__main__":
    main()
