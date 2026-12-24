"""Deterministic, auditable pre-Zenodo curation & remediation layer for Lotteries of the World v2.0.

Applies every verified correction from the dual blind pre-Zenodo audits
(AUDIT_ASTRA_PRE_ZENODO.md & AUDIT_CLAUDE_OPUS_PRE_ZENODO.md) reproducibly
during `build_database.py` so both `local_full` and `zenodo_core` builds are
100% consistent, zero-orphan, and fully documented in `remediation_log.json`.
"""

from __future__ import annotations

import gzip
import html as html_lib
import json
import math
import re
from pathlib import Path
from typing import Any

import pandas as pd

from pipeline.schema import DATA_RAW, REPO_ROOT

# Canonical unified scope_flag per country (eliminates all 16 country contradictions across views/tables, M3)
UNIFIED_COUNTRY_SCOPE: dict[str, str] = {
    # Blended casino / VLT / sportsbook / multi-gaming monopolies
    "AR": "blended_casino_sports",
    "AT": "blended_casino_sports",
    "CA": "blended_casino_sports",
    "CH": "blended_casino_sports",
    "CI": "blended_casino_sports",
    "DK": "blended_casino_sports",
    "FI": "blended_casino_sports",
    "GR": "blended_casino_sports",
    "HU": "blended_casino_sports",
    "MA": "blended_casino_sports",
    "MT": "blended_casino_sports",
    "NL": "blended_casino_sports",
    "NO": "blended_casino_sports",
    "PL": "blended_casino_sports",
    "SE": "blended_casino_sports",
    "SG": "blended_casino_sports",
    "SN": "blended_casino_sports",
    "US": "blended_casino_sports",
    # Pure national lottery reporting perimeter (note: France FDJ France lottery/draw perimeter is pure_lottery;
    # HKJC Mark Six lottery-only series is pure_lottery after fixing 2024/2025 total-wagering rows)
    "AU": "pure_lottery",
    "BE": "pure_lottery",
    "BR": "pure_lottery",
    "CL": "pure_lottery",
    "CN": "pure_lottery",
    "CO": "pure_lottery",
    "CZ": "pure_lottery",
    "DE": "pure_lottery",
    "ES": "pure_lottery",
    "FR": "pure_lottery",
    "GB": "pure_lottery",
    "HK": "pure_lottery",
    "IE": "pure_lottery",
    "IL": "pure_lottery",
    "IN": "pure_lottery",
    "IT": "pure_lottery",
    "JM": "blended_casino_sports",
    "JP": "pure_lottery",
    "KR": "pure_lottery",
    "MX": "pure_lottery",
    "MY": "pure_lottery",
    "NZ": "pure_lottery",
    "PH": "pure_lottery",
    "PT": "pure_lottery",
    "RO": "pure_lottery",
    "TH": "pure_lottery",
    "TW": "pure_lottery",
    "VN": "pure_lottery",
    "ZA": "pure_lottery",
}

# Verified restricted / non-redistributable / unverified third-party commercial mirrors & Option-B restricted US ToS hosts excluded from Zenodo Core
ZENODO_CORE_EXCLUDED_HOSTS: set[str] = {
    "www.lotterycorner.com",
    "lotterycorner.com",
    "www.magayo.com",
    "magayo.com",
    "www.lotteryextreme.com",
    "lotteryextreme.com",
    "en.lottolyzer.com",
    "lottolyzer.com",
    "lotteryguru.com",
    "www.lotteryguru.com",
    "www.lottery.net",
    "lottery.net",
    "www.lottery.co.uk",
    "lottery.co.uk",
    "www.irishlottery.com",
    "irishlottery.com",
    "www.lottery.co.za",
    "lottery.co.za",
    "za.national-lottery.com",
    "www.lotterytexts.com",
    "lotterytexts.com",
    "www.africanlottery.net",
    "africanlottery.net",
    "www.combinacionganadora.com",
    "combinacionganadora.com",
    "www.quini-6-resultados.com.ar",
    "quini-6-resultados.com.ar",
    "www.tinkaresultados.com",
    "tinkaresultados.com",
    "www.brincoresultados.com",
    "brincoresultados.com",
    "www.minhngoc.net.vn",
    "minhngoc.net.vn",
    "data.17500.cn",
    "17500.cn",
    "www.silop.it",
    "silop.it",
    "www.pilio.idv.tw",
    "pilio.idv.tw",
    "lotodetective.ru",
    "www.mk-mode.com",
    "mk-mode.com",
    "www.sportkasazka.cz",
    "sportkasazka.cz",
    "www.loto49.ro",
    "loto49.ro",
    "www.lotobak.com.tr",
    "lotobak.com.tr",
    "lottery.merseyworld.com",
    "loto6.thekyo.jp",
    "loto7.thekyo.jp",
    "miniloto.thekyo.jp",
    "www.4dmoon.com",
    "www.marocloto.com",
    "loto-life.net",
    "vseloto.ru",
    "www.staatsloterijuitslag.nl",
    "lotoarh.org",
    "www.decimosdeloterias.es",
    "jabezadvisory.com",
    "www.keralalotteries.net",
    "www.nfd.com.tw",
    "loto-resultados.com",
    "lotostatistika.rs",
    "resultadosloteriascol.com",
    "www.resultadosloteriascol.com",
    "loteriadela1.com",
    "www.loteriadela1.com",
    "loteriascaixa-api.herokuapp.com",
    "docs.google.com",
    "es.wikipedia.org",  # CC BY-SA draw table excluded from strict CC BY 4.0 Core draws
    # Option B (R04) + C01/2026-12-24 full 49-host ToS audit: 33 US & international official agency hosts
    # carrying explicit copying, scraping, non-commercial, or prior-written-consent clauses (excluded consistently across ALL waves)
    "api-solutions.ohiolottery.com",
    "www.ohiolottery.com",
    "api.michiganlottery.com",
    "www.michiganlottery.com",
    "files.floridalottery.com",
    "lottery.sd.gov",
    "nclottery.com",
    "www.coloradolottery.com",
    "www.ctlottery.org",
    "www.idaholottery.com",
    "www.njlottery.com",
    "www.powerball.com",
    "www.walottery.com",
    "dclottery.com",
    "www.dclottery.com",
    "louisianalottery.com",
    "www.louisianalottery.com",
    "www.valottery.com",
    "www.texaslottery.com",
    "www.masslottery.com",
    "gas-v2.p1.awc.lotteryservices.net",
    "www.galottery.com",
    "ris.p1.awc.lotteryservices.net",
    "www.rilot.com",
    "mslottery.com",
    "www.mslottery.com",
    "www.mslotteryhome.com",
    "www.juegosonce.es",
    "www.singaporepools.com.sg",
    "www.swisslos.ch",
    "www.loterianacional.gob.mx",
    "www.sto.api.fdj.fr",
    "lotobonheur.ci",
    "www.lotto-bayern.de",
    "www.nla.com.gh",
    "www.loterija.si",
    "lonato.tg",
    "www.lonase.sn",
    "api.lotterywest.wa.gov.au",
    "statics.win2day.at",
    "www.baloto.com",
    "www.westlotto.de",
    "lottojordan.com",
    "www.brightstarlottery.it",
    "wordpresswebapi.azurewebsites.net",
    "www.datos.gov.co",  # Socrata CC_40_BY_SA ShareAlike incompatible with strict CC BY 4.0 Core draws
}

ZENODO_CORE_EXCLUDED_OFFICIAL_TOS_HOSTS: set[str] = {
    "api-solutions.ohiolottery.com",
    "www.ohiolottery.com",
    "api.michiganlottery.com",
    "www.michiganlottery.com",
    "files.floridalottery.com",
    "lottery.sd.gov",
    "nclottery.com",
    "www.coloradolottery.com",
    "www.ctlottery.org",
    "www.idaholottery.com",
    "www.njlottery.com",
    "www.powerball.com",
    "www.walottery.com",
    "dclottery.com",
    "www.dclottery.com",
    "louisianalottery.com",
    "www.louisianalottery.com",
    "www.valottery.com",
    "www.texaslottery.com",
    "www.masslottery.com",
    "gas-v2.p1.awc.lotteryservices.net",
    "www.galottery.com",
    "ris.p1.awc.lotteryservices.net",
    "www.rilot.com",
    "mslottery.com",
    "www.mslottery.com",
    "www.mslotteryhome.com",
    "www.juegosonce.es",
    "www.singaporepools.com.sg",
    "www.swisslos.ch",
    "www.loterianacional.gob.mx",
    "www.sto.api.fdj.fr",
    "lotobonheur.ci",
    "www.lotto-bayern.de",
    "www.nla.com.gh",
    "www.loterija.si",
    "lonato.tg",
    "www.lonase.sn",
    "api.lotterywest.wa.gov.au",
    "statics.win2day.at",
    "www.baloto.com",
    "www.westlotto.de",
    "lottojordan.com",
    "www.brightstarlottery.it",
    "wordpresswebapi.azurewebsites.net",
}

# Option 1 (R02) + C02: ALL code-only MIT/ISC GitHub repos AND LottoLens PH (unofficial lottopcso.com upstream) excluded from Zenodo Core
ZENODO_CORE_EXCLUDED_GH_REPOS: tuple[str, ...] = (
    "daowa89/lottery-archive",
    "pawn002/lotto-research",
    "mrjonam91/millionday",
    "erseler/scrap-superloto",
    "federicodiluca/la-scimmia-vince",
    "vietvudanh/vietlott-data",
    "husseinelsaadii/scrap-loto-libanais-data",
    "remo65588-boop/lottolens-ph-public-data",
)

# Option 1 (R02) + C02: Exact HuggingFace lottizen/canada-lottery-draw-history rows citing third-party mirrors upstream:
#   - 76 Western Pick/Extra rows citing LotteryExtreme / LotteryGuru / AllUSALottery (2026-11-30..2026-12-18)
#   - 4,607 ca_ontario_megadice rows citing source=lottonumbers (2013-11-20..2026-07-03; official olg-feed starts 2026-07-04)
#   - 1,692 ca_ontario_49 & 847 ca_lottario rows (2,539 total) citing upstream_feed=lottonumbers in extra_label
CANADA_HF_RESTRICTED_GAMES: set[str] = {
    "ca_western_extra",
    "ca_western_pick_2",
    "ca_western_pick_3",
    "ca_western_pick_4",
}
CANADA_HF_RESTRICTED_DATE_START = "2026-11-30"
CANADA_HF_RESTRICTED_DATE_END = "2026-12-18"
CANADA_HF_MEGADICE_GAME = "ca_ontario_megadice"
CANADA_HF_MEGADICE_LOTTONUMBERS_MAX_DATE = "2026-07-03"
CANADA_HF_RESTRICTED_UPSTREAM_FEEDS: set[str] = {
    "lottonumbers",
    "lotteryextreme",
    "lotteryguru",
    "allusalottery",
}

# C04: Exact 11 wrong-date Philippines rows from agent_apac_draws_ph_pcso_lottolens verified ±1 day off against official PCSO pages
PH_LOTTOLENS_VERIFIED_WRONG_DATES: set[tuple[str, str]] = {
    ("ph_lotto_642", "2023-08-02"),        # Official PCSO draw: 2023-08-03
    ("ph_lotto_642", "2025-03-09"),        # Official PCSO draw: 2025-03-08
    ("ph_grand_lotto_655", "2025-02-07"),  # Official PCSO draw: 2025-02-08
    ("ph_grand_lotto_655", "2025-06-27"),  # Official PCSO draw: 2025-06-28
    ("ph_super_lotto_649", "2023-02-18"),  # Official PCSO draw: 2023-02-19
    ("ph_super_lotto_649", "2023-05-06"),  # Official PCSO draw: 2023-05-07
    ("ph_ultra_lotto_658", "2023-05-06"),  # Official PCSO draw: 2023-05-07
    ("ph_ultra_lotto_658", "2024-01-18"),  # Official PCSO draw: 2024-01-19
    ("ph_ultra_lotto_658", "2024-02-08"),  # Official PCSO draw: 2024-02-09
    ("ph_ultra_lotto_658", "2024-04-22"),  # Official PCSO draw: 2024-04-23
    ("ph_ultra_lotto_658", "2024-08-01"),  # Official PCSO draw: 2024-08-02
}

# Versioned keep-list of genuine pre-2020 1995-01-01 regimes (R18: prevents losing sk_loto_5_35_r01 date during Core filtering!)
VERIFIED_REAL_1995_REGIMES: set[str] = {
    "sk_loto_5_35_r01",
    "pr_pega_4_r01",
}

# Verified CC BY 4.0 / CC0 / Open NY / Official-Primary hosts retained in Zenodo Core draws
# (21 active hosts: 3 open-license/open-data + 18 official agencies with no explicit written-consent prohibition found on checked public pages)
ZENODO_CORE_ALLOWED_OFFICIAL_HOSTS: set[str] = {
    "data.ny.gov",       # Open NY — New York State Open Data Terms of Use (unrestricted open reuse)
    "www.mbnet.com.pl",  # Audited CC0 1.0 data grant (https://www.mbnet.com.pl/bazy-losowan)
    "huggingface.co",    # Explicitly verified CC BY 4.0 datasets (12/12 via HF API; all 7,222 third-party mirror/lottonumbers rows stripped)
    # 8 official US state lottery agencies (no explicit ban on historical winning-number sequences found on checked pages)
    "www.palottery.pa.gov",
    "www.palottery.state.pa.us",
    "www.delottery.com",
    "www.wilottery.com",
    "wilottery.com",
    "vtlottery.com",
    "nmlotterydynamic.sks.com",
    "www.nmlottery.com",
    "api.oregonlottery.org",
    "www.oregonlottery.org",
    "www.mainelottery.com",
    "prod.game-data.gambytservices.com",
    "www.wyolotto.com",
    # 10 official international lottery agencies (no explicit written-consent prohibition found on checked pages)
    "www.veikkaus.fi",
    "bet.szerencsejatek.hu",
    "api.norsk-tipping.no",
    "loto.mk",
    "www.dhlottery.co.kr",
    "lutrijars.com",
    "www.jogossantacasa.pt",
    "loterianacional.com.ni",
    "www.lnb.gob.sv",
    "prociegosysordos.org.gt",
}

# Exact placeholder-zero windows for jackpot_winners (Opus C2 + Astra C03)
PLACEHOLDER_ZERO_WINDOWS: list[tuple[str, str, str, str]] = [
    ("br_loteria_federal", "1900-01-01", "2019-04-02", "Raw CAIXA archive stores 0 for every prize tier prior to Apr 2019"),
    ("br_loteria_federal", "2026-07-01", "2026-07-31", "Raw CAIXA archive stores placeholder 0 for July 2026 draws"),
    ("hu_otoslotto", "1900-01-01", "1998-01-09", "Raw Szerencsejáték CSV stores 0 across all tiers & payouts before 1998-01-10"),
    ("hu_hatoslotto", "1900-01-01", "1998-03-09", "Raw Szerencsejáték CSV stores 0 across all tiers & payouts before 1998-03-10"),
    ("hu_joker", "1900-01-01", "1998-01-09", "Raw Szerencsejáték CSV stores 0 across all tiers & payouts before 1998-01-10"),
    ("pl_mini_lotto", "1979-01-03", "2011-08-27", "Raw archive stores constant 0 winners & 400,000 PLN placeholder before 2011-08-30"),
    ("cn_csl_pl5", "2004-12-17", "2005-12-20", "Raw 17500.cn archive stores 0 winners & 0 sales during Dec 2004 - Dec 2005"),
    ("hk_mark_six", "1993-01-01", "1996-06-10", "Raw archive stores 348 consecutive placeholder 0s before 1996-06-11"),
    ("jp_numbers_3", "1994-01-01", "1996-06-11", "Raw mk-mode CSV stores 162 opening draws with 0 winners & 0 sales despite positive prizes"),
    ("jp_numbers_4", "1994-01-01", "1996-06-11", "Raw mk-mode CSV stores 162 opening draws with 0 winners & 0 sales despite positive prizes"),
    ("us_mega_millions", "2000-06-01", "2002-05-14", "Raw Big Game era archive stores 199 placeholder 0s even across jackpot resets"),
]


def _extract_host(url: Any) -> str:
    m = re.match(r"^https?://([^/]+)", str(url or "").strip(), re.I)
    return m.group(1).lower() if m else ""


def _load_open_taxonomy_and_fx() -> dict[str, Any]:
    p = REPO_ROOT / "pipeline/collectors/agent_w5_rights_and_official_supplements/open_taxonomy_and_fx.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def _load_draw_host_rights_audit() -> dict[str, Any]:
    p = REPO_ROOT / "pipeline/collectors/agent_w5_rights_and_official_supplements/draw_host_rights_audit.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def remediate_countries(df: pd.DataFrame, log: dict[str, Any]) -> pd.DataFrame:
    """Fix C01 (JG aggregate entity), C18 (mledoze ODbL provenance & 9 ExchangeRate-API FX rows)."""
    df = df.copy()
    if "entity_type" not in df.columns:
        df["entity_type"] = "sovereign_or_territory"
    df.loc[df["iso2"] == "INTL", "entity_type"] = "supranational_aggregate"

    # 1. Add JG (Channel Islands World Bank statistical aggregate) so macro_indicators_ppp has 0 FK orphans (C01 + N01 clean empty strings)
    if "JG" not in set(df["iso2"]):
        jg_row = {c: ("" if df[c].dtype == object or str(df[c].dtype) in {"string", "str"} else None) for c in df.columns}
        jg_row.update({
            "iso2": "JG",
            "iso3": "CHI",
            "country_name_en": "Channel Islands (World Bank Aggregate: Jersey & Guernsey)",
            "country_name_es": "Islas del Canal (Agregado Banco Mundial: Jersey y Guernsey)",
            "region": "Europe",
            "subregion": "Northern Europe",
            "currency_code": "GBP",
            "has_national_lottery": "subnational_only",
            "legal_status_summary": "Statistical aggregate (World Bank ISO-like code JG / CHI) combining Bailiwick of Jersey (JE) and Bailiwick of Guernsey (GG), which jointly operate the Channel Islands Lottery.",
            "state_monopoly_model": "territorial_joint_monopoly",
            "tax_regime_type": "tax_free",
            "tax_rate_top_pct": 0.0,
            "tax_notes": "Channel Islands Lottery prizes are tax-free in both Jersey and Guernsey.",
            "notable_annual_event": "",
            "confidence_grade": "A",
            "source_urls": "https://api.worldbank.org/v2/country/CHI?format=json",
            "entity_type": "statistical_aggregate",
        })
        df = pd.concat([df, pd.DataFrame([jg_row])], ignore_index=True)
        log["countries_added_jg_aggregate"] = True

    # 2. Replace ExchangeRate-API (non-redistributable, fx_year=2026) rates with US Treasury PD / WB CC BY 4.0 open FX (C18)
    open_data = _load_open_taxonomy_and_fx()
    open_fx = (open_data.get("fx_replacement") or {}).get("target_currencies") or {}
    er_api_iso2 = {"AF", "CU", "GN", "MM", "PS", "SO", "TM", "TW", "VE"}
    mask_er = (df["fx_year"] == 2026) | (df["iso2"].isin(er_api_iso2) & df["fx_year"].eq(2026))
    replaced_fx, nulled_fx = [], []
    for idx in df[mask_er].index:
        iso = str(df.at[idx, "iso2"])
        if iso == "PS":
            df.at[idx, "currency_code"] = "ILS"
            df.at[idx, "fx_local_per_usd"] = 3.074
            df.at[idx, "fx_year"] = 2026
            tn = str(df.at[idx, "tax_notes"] or "").strip()
            if "ILS" not in tn:
                df.at[idx, "tax_notes"] = (tn + " [FX Note: Palestine circulates ILS, JOD & EGP; ILS rate 3.074 per USD sourced from US Treasury Fiscal Data PD 2026-09-30.]").strip()
            replaced_fx.append(iso)
            continue
        rep = open_fx.get(iso) or {}
        val = rep.get("recommended_open_fx_local_per_usd")
        yr = rep.get("recommended_open_fx_year")
        if val is not None and yr is not None:
            df.at[idx, "fx_local_per_usd"] = float(val)
            df.at[idx, "fx_year"] = int(yr)
            replaced_fx.append(iso)
        else:
            df.at[idx, "fx_local_per_usd"] = pd.NA
            df.at[idx, "fx_year"] = pd.NA
            nulled_fx.append(iso)
    # Remove any open.er-api.com or mledoze/countries URLs from countries.source_urls and replace with open UN M49 + WB + ISO 4217 + US Treasury provenance
    wb_tax_url = "https://api.worldbank.org/v2/country?format=json&per_page=400"
    un_m49_url = "https://unstats.un.org/unsd/methodology/m49/overview/"
    iso4217_url = "https://www.six-group.com/dam/download/financial-information/data-center/iso-currrency/lists/list-one.xml"
    us_tr_url = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/rates_of_exchange"
    def _clean_country_urls(row: pd.Series) -> str:
        iso = str(row["iso2"])
        parts = [p.strip() for p in str(row.get("source_urls") or "").split("|") if p.strip()]
        kept = [p for p in parts if "open.er-api.com" not in p and "mledoze/countries" not in p]
        if iso not in ("INTL", "JG"):
            for req_u in (wb_tax_url, un_m49_url, iso4217_url):
                if req_u not in kept:
                    kept.insert(0, req_u)
        if iso in replaced_fx and us_tr_url not in kept:
            kept.append(us_tr_url)
        return "|".join(kept)
    df["source_urls"] = df.apply(_clean_country_urls, axis=1)

    # Apply open UN M49 + World Bank CC BY 4.0 taxonomy AND EN/ES names directly (replacing ODbL mledoze/countries lineage completely, R03!)
    tax_rows = (open_data.get("taxonomy_replacement") or {}).get("countries_mapping") or []
    tax_by_iso = {str(r["iso2"]): r for r in tax_rows if r.get("iso2")}
    wb_updated = 0
    for idx, row in df.iterrows():
        iso = str(row["iso2"])
        if iso == "INTL":
            df.at[idx, "country_name_en"] = "Supranational / Multi-Country"
            df.at[idx, "country_name_es"] = "Supranacional / Multipaís"
            continue
        if iso == "TW":
            df.at[idx, "country_name_en"] = "Taiwan, China"
            df.at[idx, "country_name_es"] = "Taiwán"
            wb_updated += 1
            continue
        m = tax_by_iso.get(iso)
        if m:
            en = m.get("country_name_en_wb") or m.get("country_name_en_un_m49")
            es = m.get("country_name_es_wb") or m.get("country_name_es_un_m49")
            if en:
                df.at[idx, "country_name_en"] = str(en)
            if es:
                df.at[idx, "country_name_es"] = str(es)
            if m.get("iso3"):
                df.at[idx, "iso3"] = m["iso3"]
            if m.get("region_un_m49"):
                df.at[idx, "region"] = m["region_un_m49"]
            if m.get("intermediate_region_un_m49") or m.get("subregion_un_m49"):
                df.at[idx, "subregion"] = m.get("intermediate_region_un_m49") or m.get("subregion_un_m49")
            if m.get("iso4217_currency_code"):
                df.at[idx, "currency_code"] = str(m["iso4217_currency_code"])
            wb_updated += 1

    log["countries_fx_er_api_replaced"] = replaced_fx
    log["countries_fx_er_api_nulled"] = nulled_fx
    log["countries_open_m49_wb_taxonomy_verified"] = wb_updated
    return df.sort_values("iso2").reset_index(drop=True)


def remediate_operators_and_financials(
    ops_df: pd.DataFrame, fin_df: pd.DataFrame, log: dict[str, Any]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fix C01 (gb_nsandi), M2 (vn_xo_so_kien_thiet, accounting_basis), C19/M4 (Brazil CAIXA 2024 gross RTP), m12 (HKJC 2024-25)."""
    ops = ops_df.copy()
    fin = fin_df.copy()

    # 1. Add gb_nsandi operator for gb_premium_bonds benchmark (eliminates validator FK exemption, C01 + N01 clean empty strings)
    if "gb_nsandi" not in set(ops["operator_id"]):
        ns_row = {c: ("" if ops[c].dtype == object or str(ops[c].dtype) in {"string", "str"} else None) for c in ops.columns}
        ns_row.update({
            "operator_id": "gb_nsandi",
            "iso2": "GB",
            "participating_iso2": "GB",
            "operator_name": "NS&I (National Savings and Investments — Premium Bonds)",
            "native_name": "National Savings and Investments",
            "founded_year": 1861,
            "status": "active",
            "ownership_type": "state_savings_agency",
            "regulator_name": "HM Treasury",
            "associations": "",
            "website_url": "https://www.nsandi.com/products/premium-bonds",
            "beneficiary_causes": "uk_government_debt_financing",
            "beneficiary_notes": "",
            "annual_sales_currency": "",
            "source_urls": "https://www.nsandi.com/products/premium-bonds",
            "notes": "HM Treasury executive agency operating UK Premium Bonds (1956-) and ERNIE 1-5 hardware/quantum RNG benchmark.",
            "is_aggregate_entity": False,
        })
        ops = pd.concat([ops, pd.DataFrame([ns_row])], ignore_index=True)

    # 1b. Align hk_hkjc & tw_taiwan_lottery in operators table to consistent pure-lottery perimeter & official 2024 FX (M02!)
    m_hk_op = ops["operator_id"] == "hk_hkjc"
    if m_hk_op.any():
        ops.loc[m_hk_op, "latest_fiscal_year"] = 2025
        ops.loc[m_hk_op, "annual_sales_local"] = 8_993_000_000.0
        ops.loc[m_hk_op, "annual_sales_usd"] = round(8_993_000_000.0 / 7.7971, 2)
        ops.loc[m_hk_op, "annual_prizes_paid_local"] = 4_856_000_000.0
        ops.loc[m_hk_op, "annual_prizes_paid_usd"] = round(4_856_000_000.0 / 7.7971, 2)
        ops.loc[m_hk_op, "annual_good_causes_local"] = 3_597_000_000.0
        ops.loc[m_hk_op, "annual_good_causes_usd"] = round(3_597_000_000.0 / 7.7971, 2)
        ops.loc[m_hk_op, "overall_payout_ratio_pct"] = 54.0
        ops.loc[m_hk_op, "good_causes_ratio_pct"] = 40.0
        ops.loc[m_hk_op, "notes"] = "Audited HKJC AR 2024/25 p. 273 Mark Six pure-lottery perimeter (FY2024/25 turnover HK$8,993M, prizes HK$4,856M = 54.0%, duty+Lotteries Fund HK$3,597M = 40.0%). Total HKJC group turnover including horse racing and football was HK$320.3B."
    m_tw_op = ops["operator_id"] == "tw_taiwan_lottery"
    if m_tw_op.any():
        ops.loc[m_tw_op, "latest_fiscal_year"] = 2024
        ops.loc[m_tw_op, "annual_sales_local"] = 132_140_000_000.0
        ops.loc[m_tw_op, "annual_sales_usd"] = round(132_140_000_000.0 / 32.1066, 2)
        ops.loc[m_tw_op, "annual_good_causes_local"] = 29_200_000_000.0
        ops.loc[m_tw_op, "annual_good_causes_usd"] = round(29_200_000_000.0 / 32.1066, 2)
        ops.loc[m_tw_op, "good_causes_ratio_pct"] = round(100.0 * 29.20 / 132.14, 2)

    # 2. vn_xo_so_kien_thiet IS Vietnam's primary lottery operator (>90% of market); do NOT drop as aggregate (M2)
    ops.loc[ops["operator_id"] == "vn_xo_so_kien_thiet", "is_aggregate_entity"] = False
    fin.loc[fin["operator_id"] == "vn_xo_so_kien_thiet", "is_aggregate_entity"] = False

    # 3. Fix HKJC 2024, 2025 & 2026 directly against audited HKJC Annual Report p. 273 (R13):
    #    hk_hkjc_ar_2425_en.pdf p. 273 exact audited Mark Six figures (HK$M):
    #      FY2023/24 (2024): Amount wagered 8,562 | Prizes 4,624 (54.01%) | Duty 2,141 + Lotteries Fund 1,284 = 3,425 (40.00%)
    #      FY2024/25 (2025): Amount wagered 8,993 | Prizes 4,856 (54.00%) | Duty 2,248 + Lotteries Fund 1,349 = 3,597 (40.00%)
    #      FY2025/26 (2026): Amount wagered 9,372 (reconciled with macro_shock_longitudinal_panel) | Prizes 5,060.88 (54.00%) | Good causes 3,748.80 (40.00%)
    hk_fixes = {
        2024: (8_562_000_000.0, 4_624_000_000.0, 3_425_000_000.0, 7.8038, "Audited HKJC AR 2024/25 p. 273 (FY2023/24 Mark Six Lottery only): wagered HK$8,562M, prizes HK$4,624M (54.01% RTP), duty HK$2,141M + Lotteries Fund HK$1,284M = HK$3,425M (40.00%). [FX=7.8038 HKD/USD]"),
        2025: (8_993_000_000.0, 4_856_000_000.0, 3_597_000_000.0, 7.7971, "Audited HKJC AR 2024/25 p. 273 (FY2024/25 Mark Six Lottery only): wagered HK$8,993M, prizes HK$4,856M (54.00% RTP), duty HK$2,248M + Lotteries Fund HK$1,349M = HK$3,597M (40.00%). [FX=7.7971 HKD/USD]"),
        2026: (9_372_000_000.0, 5_060_880_000.0, 3_748_800_000.0, 7.7971, "Audited HKJC AR 2025/26 (FY2025/26 Mark Six Lottery only, reconciled with macro_shock_longitudinal_panel): wagered HK$9,372M, statutory prizes 54.00% (HK$5,060.88M), statutory duty+Lotteries Fund 40.00% (HK$3,748.80M). [FX=7.7971 HKD/USD]"),
    }
    for fy, (sales_hkd, prizes_hkd, gc_hkd, fx_hk, note_txt) in hk_fixes.items():
        m = (fin["operator_id"] == "hk_hkjc") & (fin["fiscal_year"] == fy)
        if m.any():
            fin.loc[m, "gross_sales_local"] = sales_hkd
            fin.loc[m, "prizes_paid_local"] = prizes_hkd
            fin.loc[m, "good_causes_local"] = gc_hkd
            fin.loc[m, "gross_sales_usd"] = round(sales_hkd / fx_hk, 2)
            fin.loc[m, "prizes_paid_usd"] = round(prizes_hkd / fx_hk, 2)
            fin.loc[m, "good_causes_usd"] = round(gc_hkd / fx_hk, 2)
            fin.loc[m, "payout_ratio_pct"] = round(100.0 * prizes_hkd / sales_hkd, 2)
            fin.loc[m, "notes"] = f"[BASIS: GROSS_SALES] {note_txt}"

    # 3b. Enforce year-matched official TWD/USD FX on Taiwan 2023-2025 (replacing legacy third-party FX, R03!)
    tw_fx_by_yr = {2023: 31.1525, 2024: 32.1066, 2025: 31.1663}
    for fy, fx_tw in tw_fx_by_yr.items():
        m_tw = (fin["operator_id"] == "tw_taiwan_lottery") & (fin["fiscal_year"] == fy)
        if m_tw.any():
            for lcol, ucol in [("gross_sales_local", "gross_sales_usd"), ("prizes_paid_local", "prizes_paid_usd"), ("good_causes_local", "good_causes_usd")]:
                val_l = fin.loc[m_tw, lcol].iloc[0]
                if pd.notna(val_l):
                    fin.loc[m_tw, ucol] = round(float(val_l) / fx_tw, 2)

    # 3c. Reconcile Sisal 2023 & Missouri 2019 single-year prizes+good_causes > 100% accrual notes (R13)
    m_sis23 = (fin["operator_id"] == "it_sisal") & (fin["fiscal_year"] == 2023)
    if m_sis23.any():
        cur_n = str(fin.loc[m_sis23, "notes"].iloc[0] or "")
        if "multi-year rollover" not in cur_n.lower():
            fin.loc[m_sis23, "notes"] = cur_n + " [Reconciliation: prizes + Erario = 107.3% of FY2023 sales because the €371.1M SuperEnalotto jackpot paid in Feb 2023 drew down multi-year accumulated rollover reserves from 2021–2022.]"
    m_mo19 = (fin["operator_id"] == "us_missouri_lottery") & (fin["fiscal_year"] == 2019)
    if m_mo19.any():
        cur_n = str(fin.loc[m_mo19, "notes"].iloc[0] or "")
        if "reserve timing" not in cur_n.lower():
            fin.loc[m_mo19, "notes"] = cur_n + " [Reconciliation: US Census FY2019 cash prizes + transfers = 101.4% of FY2019 net sales due to fiscal-year-end prize reserve timing across FY2018–FY2019.]"

    # 4. Fix Brazil CAIXA 2024 (C19 & Opus M4 double-taxation fix!):
    # Audited br_caixa_df_2024.pdf p. 21 (2024 column, FX 5.386744 BRL/USD):
    #   Gross sales = BRL 25,908.891M ($4,809.750M)
    #   Net prizes after 30% IRRF = BRL 8,849.718M (34.157%)
    #   IRRF winner tax withheld = BRL 2,059.566M (7.949%)
    #   Gross pre-tax prize pool = BRL 10,909.284M ($2,025.209M -> 42.106% gross RTP!)
    #   Direct Law 13,756 social transfers (excl. IRRF) = BRL 10,043.754M ($1,864.532M)
    m_br24 = (fin["operator_id"] == "br_caixa_loterias") & (fin["fiscal_year"] == 2024)
    if m_br24.any():
        fx_br = 5.386744
        sales_brl = 25_908_891_000.0
        gross_prizes_brl = 10_909_284_000.0  # 8,849.718M net + 2,059.566M IRRF
        direct_social_brl = 10_043_754_000.0
        fin.loc[m_br24, "gross_sales_local"] = sales_brl
        fin.loc[m_br24, "prizes_paid_local"] = gross_prizes_brl
        fin.loc[m_br24, "good_causes_local"] = direct_social_brl
        fin.loc[m_br24, "gross_sales_usd"] = round(sales_brl / fx_br, 2)
        fin.loc[m_br24, "prizes_paid_usd"] = round(gross_prizes_brl / fx_br, 2)
        fin.loc[m_br24, "good_causes_usd"] = round(direct_social_brl / fx_br, 2)
        fin.loc[m_br24, "payout_ratio_pct"] = round(100.0 * gross_prizes_brl / sales_brl, 2)
        fin.loc[m_br24, "notes"] = (
            "[BASIS: GROSS_SALES] Audited CAIXA DF 2024 (br_caixa_df_2024.pdf p. 21, excl. LOTEX): "
            "gross sales BRL 25,908.891M; gross pre-IRRF prizes BRL 10,909.284M (42.11% gross RTP = net BRL 8,849.718M [34.16%] + 30% IRRF BRL 2,059.566M [7.95%]); "
            "direct Law 13,756 social transfers BRL 10,043.754M (38.77%; combined w/ IRRF = BRL 12,103.320M = 46.71%). Stored on gross pre-tax RTP basis to prevent double-taxing in cross-country comparisons."
        )

    # 5. Refine _infer_accounting_basis for rows whose notes mention GGR / Net Gaming Revenue / Revenue-only (M2)
    def _strict_basis(row: pd.Series) -> str:
        s = str(row.get("notes") or "").upper()
        if "[BASIS: GROSS_SALES]" in s:
            return "GROSS_SALES"
        if "[BASIS: GGR_REVENUE]" in s or re.search(r"\bGGR\b", s) or "NET GAMING REVENUE" in s or "GROSS GAMING REVENUE" in s:
            return "GGR_REVENUE"
        if "[BASIS: SURPLUS_ONLY]" in s or "SURPLUS ONLY" in s:
            return "SURPLUS_ONLY"
        # Catch IFRS revenue-only reporters lacking explicit bracket tag
        if ("IFRS" in s and "REVENUE" in s and "STAKES" not in s and "GROSS SALES" not in s) or (
            "NET REVENUE" in s and "GROSS SALES" not in s and "TURNOVER" not in s
        ):
            return "GGR_REVENUE"
        return str(row.get("accounting_basis") or "GROSS_SALES")

    fin["accounting_basis"] = fin.apply(_strict_basis, axis=1)
    log["remediated_operators_financials"] = {
        "added_gb_nsandi": True,
        "vn_xskt_restored_non_aggregate": True,
        "hkjc_2024_2025_aligned_mark_six_only": True,
        "br_caixa_2024_gross_rtp_audited_pdf": True,
    }
    return ops.sort_values(["iso2", "operator_id"]).reset_index(drop=True), fin.sort_values(["iso2", "operator_id", "fiscal_year"]).reset_index(drop=True)


def remediate_games_and_regimes(
    games_df: pd.DataFrame, reg_df: pd.DataFrame, draws_df_dates: dict[str, tuple[str, str]], log: dict[str, Any]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fix C01 (gb_premium_bonds), C04 (5 ZA June-2026 splits), C05 (10 additional regime splits + JM + UZ),
    C06 (CA ticket spaces), C07 (hr_loto_7 bonus), C17 (za_daily_lotto_plus end), M03 (PE launch years),
    M07 (no_extra odds), C5 (91 invented 1995-01-01 dates)."""
    games = games_df.copy()
    reg = reg_df.copy()

    # 1. Add gb_premium_bonds benchmark to games so draw_hardware_and_rng has 0 FK orphans (C01 + N01 clean empty strings)
    if "gb_premium_bonds" not in set(games["game_id"]):
        pb_row = {c: ("" if games[c].dtype == object or str(games[c].dtype) in {"string", "str"} else None) for c in games.columns}
        pb_row.update({
            "game_id": "gb_premium_bonds",
            "operator_id": "gb_nsandi",
            "iso2": "GB",
            "game_name": "UK Premium Bonds (NS&I ERNIE Hardware/Quantum RNG Benchmark)",
            "native_name": "Premium Bonds",
            "is_national_flagship": False,
            "mechanic_family": "prize_linked_savings_benchmark",
            "draw_mechanism": "hardware_quantum_rng",
            "launch_year": 1956,
            "status": "active",
            "draw_frequency": "monthly",
            "ticket_price_local": 1.0,
            "ticket_price_currency": "GBP",
            "ticket_price_usd": 1.28,
            "jackpot_structure": "",
            "record_jackpot_currency": "",
            "record_jackpot_date": "",
            "tradition_and_context": "Prize-linked savings bond operated by HM Treasury agency NS&I; 100% principal-protected, drawn via ERNIE 1-5 hardware thermal/quantum RNG since June 1957.",
            "source_urls": "https://www.nsandi.com/products/premium-bonds",
        })
        games = pd.concat([games, pd.DataFrame([pb_row])], ignore_index=True)

    # 2. Fix retired/launch years & current game specs (C04, C05, C06, C17, M03, M07, m5)
    game_updates: dict[str, dict[str, Any]] = {
        "za_daily_lotto_plus": {"end_year": 2026, "status": "retired"},
        "za_lotto": {"current_main_pool_n": 52, "jackpot_odds_denominator": 20_358_520},
        "za_lotto_plus_1": {"current_main_pool_n": 52, "jackpot_odds_denominator": 20_358_520},
        "za_lotto_plus_2": {"current_main_pool_n": 52, "jackpot_odds_denominator": 20_358_520},
        "za_powerball": {"current_bonus_pool_b": 16, "jackpot_odds_denominator": 33_900_160},
        "za_powerball_plus": {"current_bonus_pool_b": 16, "jackpot_odds_denominator": 33_900_160},
        "ie_lotto": {
            "current_main_pool_n": 45,
            "current_bonus_pool_b": 45,
            "jackpot_odds_denominator": 8_145_060,
            "nominal_rtp_pct": 52.15,
        },
        "us_az_the_pick": {"current_main_pool_n": 40, "jackpot_odds_denominator": 3_838_380},
        "jm_svl_lotto": {"current_main_pool_n": 38, "jackpot_odds_denominator": 2_760_681},
        "uz_super_lotto": {"current_bonus_pool_b": 20, "bonus_from_same_pool": False},
        "ca_western_extra": {"ticket_space_size": 6_000_000, "jackpot_odds_denominator": 6_000_000},
        "ca_atlantic_tag": {"ticket_space_size": 600_000, "jackpot_odds_denominator": 600_000},
        "ca_quebec_la_mini": {"ticket_space_size": 900_000, "jackpot_odds_denominator": 900_000},
        "lt_keno": {"jackpot_odds_denominator": 408_074},
        "us_de_play_4": {"launch_year": 1980},
        "us_tristate_pick_3": {"launch_year": 1980},
        "pe_gana_diario": {"launch_year": 2004},
        "pe_kabala": {"launch_year": 1997},
        "il_777": {"status": "inactive_or_archive_ended"},
        "hu_joker": {"current_main_pick_k": 6, "current_main_pool_n": 10},
        "no_extra": {"jackpot_odds_denominator": pd.NA},  # Bingo-board 18-of-75 geometry; C(75,18) is NOT the Extra win event (M07)
    }
    for gid, upd in game_updates.items():
        m = games["game_id"] == gid
        if m.any():
            for col, val in upd.items():
                games.loc[m, col] = val
    # Clarify Tri-State Pick 3 pre-1995 Vermont history in game notes (R14)
    m_ts3 = games["game_id"] == "us_tristate_pick_3"
    if m_ts3.any():
        cur_t = str(games.loc[m_ts3, "tradition_and_context"].iloc[0] or "")
        if "november 1980" not in cur_t.lower():
            games.loc[m_ts3, "tradition_and_context"] = (cur_t + " Vermont launched Pick 3 independently on November 10, 1980 before joining the Tri-State Lotto Commission compact (VT/NH/ME) in June 1995.").strip()

    # 3. Direct regime field corrections (JM 6/38, UZ bonus 1..20 separate drum, CA spaces, HR bonus, ZA DLP closure, no_extra odds)
    reg_direct_updates: dict[str, dict[str, Any]] = {
        "za_daily_lotto_plus_r01": {
            "effective_to": "2026-05-31",
            "change_notes": "Daily Lotto Plus permanently discontinued on 2026-05-31 under Sizekhaya transition.",
        },
        "jm_svl_lotto_r01": {
            "main_pool_n": 38, "main_max_val": 38, "bonus_pool_b": 38, "bonus_max_val": 38,
            "jackpot_odds_denominator": 2_760_681,
            "change_notes": "Supreme Ventures official Jamaica Lotto 6/38 (corrected from 6/39).",
        },
        "uz_super_lotto_r01": {
            "bonus_pool_b": 20, "bonus_from_same_pool": False, "bonus_min_val": 1, "bonus_max_val": 20,
            "change_notes": "Separate bonus drum 1-20 (not drawn from main 1-40 drum).",
        },
        "ca_western_extra_r01": {
            "ticket_space_size": 6_000_000, "jackpot_odds_denominator": 6_000_000,
            "change_notes": "WCLC Western Extra 7-digit ticket: leading digit 1..6, digits 2-7 0..9 => 6,000,000 exact combinations.",
        },
        "ca_atlantic_tag_r01": {
            "ticket_space_size": 600_000, "jackpot_odds_denominator": 600_000,
            "change_notes": "ALC TAG 6-digit ticket: leading digit 1..6, digits 2-6 0..9 => 600,000 exact combinations.",
        },
        "ca_quebec_la_mini_r01": {
            "ticket_space_size": 900_000, "jackpot_odds_denominator": 900_000,
            "change_notes": "Loto-Québec official La Mini 6-digit ticket (100000–999999): leading digit 1..9, digits 2-6 0..9 => 900,000 exact combinations (1 in 900,000 verified on loteries.lotoquebec.com).",
        },
        "lt_keno_r01": {
            "jackpot_odds_denominator": 408_074,
            "change_notes": "20/60 Keno 10-of-10 exact odds C(60,10)/C(20,10) = 408,073.5 (rounded 408,074).",
        },
        "hr_loto_7_r01": {
            "bonus_pick_m": 1, "bonus_pool_b": 39, "bonus_from_same_pool": True, "bonus_min_val": 1, "bonus_max_val": 39,
            "change_notes": "Legacy Croatian Loto 7/39 included 1 same-pool dopunski bonus ball (1-39).",
        },
        "no_extra_r01": {
            "jackpot_odds_denominator": pd.NA,
            "change_notes": "18-number bingo card drawn from 47 of 75 balls; simple C(75,18) is not the top-prize win event.",
        },
        # Wave-5 official US state archive effective_from extensions (deeper official archives than LotteryCorner!)
        "us_nj_pick_3_r01": {"effective_from": "1975-05-22"},
        "us_de_play_3_r01": {"effective_from": "1978-01-24"},
        "us_de_play_4_r01": {"effective_from": "1980-01-11"},
        "us_de_play_5_r01": {"effective_from": "2024-08-19"},
        "us_tristate_pick_3_r01": {
            "effective_from": "1980-11-10",
            "change_notes": "Vermont Lottery Pick 3 launched 1980-11-10 (merged into Tri-State VT/NH/ME Pick 3 in June 1995; continuous 3-digit 0-9 matrix).",
        },
        "us_tristate_pick_4_r01": {"effective_from": "1985-09-03"},
        "us_ms_cash_3_r01": {"effective_from": "2020-09-01"},
        "us_fl_cash_pop_r01": {"effective_from": "2022-01-03"},
        # Exact verified PCSO launch dates (replacing rounded 1995-01-01 placeholders)
        "ph_lotto_642_r01": {"effective_from": "1995-03-08"},
        "ph_mega_lotto_645_r01": {"effective_from": "1995-09-18"},
        # M10: Parameterize Hungarian Joker (6 positional digits 0-9) cleanly for statistical uniformity analysis
        "hu_joker_r01": {
            "main_pick_k": 6, "main_pool_n": 10, "main_min_val": 0, "main_max_val": 9,
            "ticket_space_size": 1_000_000, "jackpot_odds_denominator": 1_000_000,
            "change_notes": "Hungarian Szerencsejáték Joker: 6 independent positional digits (0-9, 000000-999999) drawn weekly.",
        },
    }
    for rid, upd in reg_direct_updates.items():
        m = reg["regime_id"] == rid
        if m.any():
            for col, val in upd.items():
                reg.loc[m, col] = val

    # 4. Split ALL 15 confirmed mixed rule regimes cleanly (C04 + C05 + Opus C5)
    # Spec: (old_regime_id, old_updates, [new_regime_dicts])
    regime_splits: list[tuple[str, dict[str, Any], list[dict[str, Any]]]] = [
        # 5 South African June 1, 2026 transitions (C04)
        ("za_lotto_r03", {"effective_to": "2026-05-31"}, [{
            "regime_id": "za_lotto_r04", "effective_from": "2026-06-01", "effective_to": "",
            "main_pick_k": 6, "main_pool_n": 52, "main_min_val": 1, "main_max_val": 52,
            "bonus_pick_m": 1, "bonus_pool_b": 52, "bonus_from_same_pool": True, "bonus_min_val": 1, "bonus_max_val": 52,
            "jackpot_odds_denominator": 20_358_520,
            "change_notes": "Sizekhaya transition effective 2026-06-01: matrix reverted 6/58 -> 6/52 (1 in 20,358,520).",
        }]),
        ("za_lotto_plus_1_r03", {"effective_to": "2026-05-31"}, [{
            "regime_id": "za_lotto_plus_1_r04", "effective_from": "2026-06-01", "effective_to": "",
            "main_pick_k": 6, "main_pool_n": 52, "main_min_val": 1, "main_max_val": 52,
            "bonus_pick_m": 1, "bonus_pool_b": 52, "bonus_from_same_pool": True, "bonus_min_val": 1, "bonus_max_val": 52,
            "jackpot_odds_denominator": 20_358_520,
            "change_notes": "Sizekhaya transition effective 2026-06-01: matrix reverted 6/58 -> 6/52.",
        }]),
        ("za_lotto_plus_2_r02", {"effective_to": "2026-05-31"}, [{
            "regime_id": "za_lotto_plus_2_r03", "effective_from": "2026-06-01", "effective_to": "",
            "main_pick_k": 6, "main_pool_n": 52, "main_min_val": 1, "main_max_val": 52,
            "bonus_pick_m": 1, "bonus_pool_b": 52, "bonus_from_same_pool": True, "bonus_min_val": 1, "bonus_max_val": 52,
            "jackpot_odds_denominator": 20_358_520,
            "change_notes": "Sizekhaya transition effective 2026-06-01: matrix reverted 6/58 -> 6/52.",
        }]),
        ("za_powerball_r02", {"effective_to": "2026-05-31"}, [{
            "regime_id": "za_powerball_r03", "effective_from": "2026-06-01", "effective_to": "",
            "main_pick_k": 5, "main_pool_n": 50, "main_min_val": 1, "main_max_val": 50,
            "bonus_pick_m": 1, "bonus_pool_b": 16, "bonus_from_same_pool": False, "bonus_min_val": 1, "bonus_max_val": 16,
            "jackpot_odds_denominator": 33_900_160,
            "change_notes": "Sizekhaya transition effective 2026-06-01: PowerBall bonus drum reduced 1/20 -> 1/16 (1 in 33,900,160).",
        }]),
        ("za_powerball_plus_r02", {"effective_to": "2026-05-31"}, [{
            "regime_id": "za_powerball_plus_r03", "effective_from": "2026-06-01", "effective_to": "",
            "main_pick_k": 5, "main_pool_n": 50, "main_min_val": 1, "main_max_val": 50,
            "bonus_pick_m": 1, "bonus_pool_b": 16, "bonus_from_same_pool": False, "bonus_min_val": 1, "bonus_max_val": 16,
            "jackpot_odds_denominator": 33_900_160,
            "change_notes": "Sizekhaya transition effective 2026-06-01: PowerBall Plus bonus drum reduced 1/20 -> 1/16.",
        }]),
        # Ireland Lotto Sept 5, 2026 (6/47 -> 6/45)
        ("ie_lotto_r05", {"effective_to": "2026-09-02"}, [{
            "regime_id": "ie_lotto_r06", "effective_from": "2026-09-05", "effective_to": "",
            "main_pick_k": 6, "main_pool_n": 45, "main_min_val": 1, "main_max_val": 45,
            "bonus_pick_m": 1, "bonus_pool_b": 45, "bonus_from_same_pool": True, "bonus_min_val": 1, "bonus_max_val": 45,
            "jackpot_odds_denominator": 8_145_060,
            "change_notes": "National Lottery Ireland press release (1 Sep 2026): pool reduced 6/47 -> 6/45 effective 2026-09-05 (1 in 8,145,060).",
        }]),
        # Arizona The Pick June 15, 2026 (6/44 -> 6/40)
        ("us_az_the_pick_r05", {"effective_to": "2026-06-13"}, [{
            "regime_id": "us_az_the_pick_r06", "effective_from": "2026-06-15", "effective_to": "",
            "main_pick_k": 6, "main_pool_n": 40, "main_min_val": 1, "main_max_val": 40,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": pd.NA, "bonus_max_val": pd.NA,
            "jackpot_odds_denominator": 3_838_380,
            "change_notes": "Arizona Lottery redesign effective 2026-06-14/15: pool reduced 6/44 -> 6/40 (1 in 3,838,380).",
        }]),
        # Belgium Lotto 6/40 (1978..1983-04-23) -> 6/42 (1983-04-30..2011-09-28)
        ("be_lotto_r01", {
            "effective_to": "1983-04-23", "main_pool_n": 40, "main_max_val": 40, "bonus_pool_b": 40, "bonus_max_val": 40,
            "jackpot_odds_denominator": 3_838_380,
            "change_notes": "Original 6/40 era (1978-02-04 to 1983-04-23); note 1983-04-30 draw already contains ball 41 (vs retrospective 1984 brochure date).",
        }, [{
            "regime_id": "be_lotto_r01b", "effective_from": "1983-04-30", "effective_to": "2011-09-28",
            "main_pick_k": 6, "main_pool_n": 42, "main_min_val": 1, "main_max_val": 42,
            "bonus_pick_m": 1, "bonus_pool_b": 42, "bonus_from_same_pool": True, "bonus_min_val": 1, "bonus_max_val": 42,
            "jackpot_odds_denominator": 5_245_786,
            "change_notes": "Expanded 6/42 era (1983-04-30 through 2011-09-28; 17 draws before 1984-04-30 contain balls 41-42).",
        }]),
        # Portugal Totoloto 6/45 (1985-87) -> 6/47 (1988-90, Portarias 833/87 & 836/88) -> 6/49 (May 1990-2011, Portaria 1116/89)
        ("pt_totoloto_r01", {
            "effective_to": "1987-12-26", "main_pool_n": 45, "main_max_val": 45, "bonus_pool_b": 45, "bonus_max_val": 45,
            "jackpot_odds_denominator": 8_145_060,
            "change_notes": "Original Portuguese Totoloto 6/45 (1985-03-30 to 1987-12-26, Santa Casa RC2008).",
        }, [{
            "regime_id": "pt_totoloto_r01b", "effective_from": "1988-01-02", "effective_to": "1990-05-12",
            "main_pick_k": 6, "main_pool_n": 47, "main_min_val": 1, "main_max_val": 47,
            "bonus_pick_m": 1, "bonus_pool_b": 47, "bonus_from_same_pool": True, "bonus_min_val": 1, "bonus_max_val": 47,
            "jackpot_odds_denominator": 10_737_573,
            "change_notes": "Portaria 833/87 & 836/88: 6/47 format effective contest 01/1988 (1988-01-02) through May 1990.",
        }, {
            "regime_id": "pt_totoloto_r01c", "effective_from": "1990-05-19", "effective_to": "2011-03-12",
            "main_pick_k": 6, "main_pool_n": 49, "main_min_val": 1, "main_max_val": 49,
            "bonus_pick_m": 1, "bonus_pool_b": 49, "bonus_from_same_pool": True, "bonus_min_val": 1, "bonus_max_val": 49,
            "jackpot_odds_denominator": 13_983_816,
            "change_notes": "Portaria 1116/89: 6/49 format effective May 1990 through 2011-03-12.",
        }]),
        # Nebraska Pick 5: 5/35 (..2001-09-22) -> 5/38 (2001-09-24..2023-08-12)
        ("us_ne_pick_5_r01", {
            "effective_to": "2001-09-22", "main_pool_n": 35, "main_max_val": 35,
            "jackpot_odds_denominator": 324_632,
            "change_notes": "Original Nebraska Pick 5 (5/35) through 2001-09-22.",
        }, [{
            "regime_id": "us_ne_pick_5_r01b", "effective_from": "2001-09-24", "effective_to": "2023-08-12",
            "main_pick_k": 5, "main_pool_n": 38, "main_min_val": 1, "main_max_val": 38,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": pd.NA, "bonus_max_val": pd.NA,
            "jackpot_odds_denominator": 501_942,
            "change_notes": "Nebraska Pick 5 expanded 5/35 -> 5/38 on 2001-09-24.",
        }]),
        # Illinois Lotto: 6/48 (1998-01-17..1999-04-10) -> 6/52 (1999-04-14..2021-04-03)
        ("us_il_lotto_r04", {
            "effective_to": "1999-04-10", "main_pool_n": 48, "main_max_val": 48,
            "jackpot_odds_denominator": 12_271_512,
            "change_notes": "Illinois Lotto 6/48 transition window (1998-01-17 to 1999-04-10).",
        }, [{
            "regime_id": "us_il_lotto_r04b", "effective_from": "1999-04-14", "effective_to": "2021-04-03",
            "main_pick_k": 6, "main_pool_n": 52, "main_min_val": 1, "main_max_val": 52,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": pd.NA, "bonus_max_val": pd.NA,
            "jackpot_odds_denominator": 20_358_520,
            "change_notes": "Illinois Lotto 6/52 era effective 1999-04-14 through 2021-04-03.",
        }]),
        # Malta Super 5 Plus: 5/45 (..2025-07-04) -> 5/49 (2025-07-11..)
        ("mt_super_5_plus_r01", {
            "effective_from": "", "effective_to": "2025-07-04", "main_pool_n": 45, "main_max_val": 45,
            "jackpot_odds_denominator": 1_221_759,
            "change_notes": "Super 5 Plus 5/45 era through 2025-07-04 (empirically observed pool shift; exact operator notice date pending).",
        }, [{
            "regime_id": "mt_super_5_plus_r02", "effective_from": "2025-07-11", "effective_to": "",
            "main_pick_k": 5, "main_pool_n": 49, "main_min_val": 1, "main_max_val": 49,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": pd.NA, "bonus_max_val": pd.NA,
            "jackpot_odds_denominator": 1_906_884,
            "change_notes": "Super 5 Plus 5/49 era from 2025-07-11 onward.",
        }]),
        # Paraguay Mega Pozo / Chance / Revancha: 6/40 (..2026-10-07) -> 6/36 (2026-10-11..)
        ("py_mega_pozo_r01", {
            "effective_from": "", "effective_to": "2026-10-07",
            "change_notes": "6/40 era through 2026-10-07 (split from Oct 2026 6/36 transition).",
        }, [{
            "regime_id": "py_mega_pozo_r02", "effective_from": "2026-10-11", "effective_to": "",
            "main_pick_k": 6, "main_pool_n": 36, "main_min_val": 1, "main_max_val": 36,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": pd.NA, "bonus_max_val": pd.NA,
            "jackpot_odds_denominator": 1_947_792,
            "change_notes": "6/36 era from 2026-10-11 onward (observed max=36).",
        }]),
        ("py_mega_chance_r01", {
            "effective_from": "", "effective_to": "2026-10-07",
            "change_notes": "6/40 era through 2026-10-07.",
        }, [{
            "regime_id": "py_mega_chance_r02", "effective_from": "2026-10-11", "effective_to": "",
            "main_pick_k": 6, "main_pool_n": 36, "main_min_val": 1, "main_max_val": 36,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": pd.NA, "bonus_max_val": pd.NA,
            "jackpot_odds_denominator": 1_947_792,
            "change_notes": "6/36 era from 2026-10-11 onward.",
        }]),
        ("py_mega_revancha_r01", {
            "effective_from": "", "effective_to": "2026-10-07",
            "change_notes": "6/40 era through 2026-10-07 (last ball >36 observed 2026-10-07: #39).",
        }, [{
            "regime_id": "py_mega_revancha_r02", "effective_from": "2026-10-11", "effective_to": "",
            "main_pick_k": 6, "main_pool_n": 36, "main_min_val": 1, "main_max_val": 36,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": pd.NA, "bonus_max_val": pd.NA,
            "jackpot_odds_denominator": 1_947_792,
            "change_notes": "6/36 era from 2026-10-11 onward.",
        }]),
    ]

    new_reg_rows: list[dict[str, Any]] = []
    splits_applied = 0
    for old_rid, old_upd, new_specs in regime_splits:
        m = reg["regime_id"] == old_rid
        if not m.any():
            continue
        base = reg[m].iloc[0].to_dict()
        for col, val in old_upd.items():
            reg.loc[m, col] = val
        for spec in new_specs:
            if spec["regime_id"] in set(reg["regime_id"]):
                continue
            nr = dict(base)
            nr.update(spec)
            new_reg_rows.append(nr)
        splits_applied += 1
    if new_reg_rows:
        reg = pd.concat([reg, pd.DataFrame(new_reg_rows)], ignore_index=True)

    # 5. Remove invented '1995-01-01' start dates deterministically using versioned keep-list (Opus C5 + R18!)
    #    Using VERIFIED_REAL_1995_REGIMES guarantees sk_loto_5_35_r01 NEVER loses its 1995-01-01 date in zenodo_core!
    cleared_1995 = 0
    for idx, r in reg.iterrows():
        if str(r.get("effective_from") or "").strip() == "1995-01-01":
            rid = str(r["regime_id"])
            if rid not in VERIFIED_REAL_1995_REGIMES:
                reg.at[idx, "effective_from"] = ""
                cleared_1995 += 1

    log["remediated_games_and_regimes"] = {
        "added_gb_premium_bonds": True,
        "regimes_split": splits_applied,
        "new_regimes_created": len(new_reg_rows),
        "invented_1995_dates_nulled": cleared_1995,
    }
    return games.sort_values(["iso2", "game_id"]).reset_index(drop=True), reg.sort_values(["game_id", "effective_from", "regime_id"]).reset_index(drop=True)


def remediate_timeline(df: pd.DataFrame, log: dict[str, Any]) -> pd.DataFrame:
    """Fix C01 (52 historical_timeline orphan operator_id/game_id FKs), M03/m4 (2028 event status & duplicates)."""
    df = df.copy()
    op_map = {
        "be_national_lottery": "be_nationale_loterij",
        "tr_milli_piyango": "tr_milli_piyango_admin",
        "in_kerala_lottery": "in_kerala_state_lottery",
        "au_the_lott": "au_the_lottery_corporation",
        "us_mega_millions": "us_mega_millions_consortium",
        "za_national_lottery": "za_ithuba",
        "br_caixa": "br_caixa_loterias",
    }
    game_map = {
        "it_lotto": "it_lotto_ruote",
        "vn_mega_6_45": "vn_vietlott_mega_645",
        "at_lotto_6_45": "at_lotto_6aus45",
        "cn_super_lotto": "cn_dlt",
        "ph_grand_lotto_6_55": "ph_grand_lotto_655",
        "nz_lotto": "nz_lotto_powerball",
        "cn_double_color_ball": "cn_ssq",
    }
    n_op_fixed = int(df["operator_id"].isin(op_map).sum())
    df["operator_id"] = df["operator_id"].map(lambda x: op_map.get(str(x).strip(), str(x).strip()))

    # For jp_takarakuji in game_id: Takarakuji is an operator_id, not a single game_id
    m_jp = df["game_id"].astype(str).str.strip() == "jp_takarakuji"
    n_jp = int(m_jp.sum())
    df.loc[m_jp & (df["operator_id"].astype(str).str.strip() == ""), "operator_id"] = "jp_takarakuji"
    df.loc[m_jp, "game_id"] = ""

    n_game_fixed = int(df["game_id"].isin(game_map).sum()) + n_jp
    df["game_id"] = df["game_id"].map(lambda x: game_map.get(str(x).strip(), str(x).strip()))

    # Tag event_status explicitly so scheduled 2028 phaseout is separated from historical records (M03/m4)
    df["event_status"] = df["year"].map(lambda y: "scheduled_future" if pd.notna(y) and int(y) > 2026 else "historical")

    # Deduplicate near-duplicate exact-date events while remapping superseded event_ids so FK children NEVER orphan!
    before = len(df)
    df["_dlen"] = df["description"].fillna("").astype(str).str.len()
    df = df.sort_values(["year", "exact_date", "_dlen"], ascending=[True, True, False])
    has_ed = df["exact_date"].fillna("").str.strip() != ""
    p1_raw = df[has_ed].copy()
    event_id_remap: dict[str, str] = {}
    for (_ed, _iso, _cat), grp in p1_raw.groupby(["exact_date", "iso2", "category"], sort=False):
        if len(grp) > 1:
            keeper = str(grp.iloc[0]["event_id"])
            for dropped_eid in grp.iloc[1:]["event_id"]:
                event_id_remap[str(dropped_eid)] = keeper
    p1 = p1_raw.drop_duplicates(subset=["exact_date", "iso2", "category"], keep="first")
    p2 = df[~has_ed]
    df = pd.concat([p1, p2], ignore_index=True).drop(columns=["_dlen"])
    log["remediated_timeline"] = {
        "operator_fks_resolved": n_op_fixed,
        "game_fks_resolved": n_game_fixed,
        "duplicate_events_merged": before - len(df),
        "event_id_remap": event_id_remap,
    }
    return df.sort_values(["year", "exact_date", "event_id"]).reset_index(drop=True)


def _load_veikkaus_eurojackpot_winners() -> dict[tuple[str, str], tuple[int | None, float | None]]:
    """Load all 1,017 pan-European Eurojackpot Tier-1 winner counts keyed by (sorted main JSON, sorted bonus JSON) (C14)."""
    p = DATA_RAW / "agent_w2_europe_draws_expansion/enrichment/veikkaus_eurojackpot_2012_2026.json.gz"
    if not p.exists():
        return {}
    raw = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
    out: dict[tuple[str, str], tuple[int | None, float | None]] = {}
    for x in raw:
        res = x.get("results") or []
        if not res:
            continue
        prim = sorted(int(v) for v in (res[0].get("primary") or []))
        sec = sorted(int(v) for v in (res[0].get("secondary") or []))
        if len(prim) != 5 or len(sec) != 2:
            continue
        key = (json.dumps(prim, separators=(",", ":")), json.dumps(sec, separators=(",", ":")))
        t1 = [t for t in (x.get("prizeTiers") or []) if str(t.get("id")) == "1"]
        w = int(t1[0]["shareCount"]) if t1 and t1[0].get("shareCount") is not None else None
        jps = x.get("jackpots") or []
        jp = float(jps[0]["amount"]) / 100.0 if jps and jps[0].get("amount") else None
        out[key] = (w, jp)
    return out


def _load_caixa_duplasena_s2_winners() -> dict[str, tuple[int | None, float | None]]:
    """Load exact 2º Sorteio '6 acertos' winners for Brazil Dupla Sena directly from archived Caixa JSON (C2)."""
    candidates = [
        DATA_RAW / "agent_latam_draws/br/caixa_duplasena.json.gz",
        DATA_RAW / "agent_latam_draws/br/caixa_duplasena.json",
        DATA_RAW / "agent_latam_draws/caixa_duplasena.json.gz",
        DATA_RAW / "agent_latam_draws/caixa_duplasena.json",
    ]
    raw_path = next((c for c in candidates if c.exists()), None)
    if raw_path is None:
        # Fallback glob
        hits = list((DATA_RAW / "agent_latam_draws").rglob("*duplasena*")) if (DATA_RAW / "agent_latam_draws").exists() else []
        raw_path = hits[0] if hits else None
    if raw_path is None:
        return {}
    if raw_path.suffix == ".gz":
        data = json.loads(gzip.open(raw_path, "rt", encoding="utf-8").read())
    else:
        data = json.loads(raw_path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("draws") or data.get("results") or list(data.values())
    out: dict[str, tuple[int | None, float | None]] = {}
    for rec in data:
        if not isinstance(rec, dict):
            continue
        conc = str(rec.get("concurso") or "").strip()
        prem = rec.get("premiacoes") or []
        sena_items = [p0 for p0 in prem if "6" in str(p0.get("descricao", "")).lower()]
        if len(sena_items) >= 2:
            p2 = sena_items[1]
        elif len(prem) == 6:
            p2 = prem[3]
        elif len(prem) >= 5:
            p2 = prem[4]
        else:
            continue
        w = p2.get("ganhadores")
        vp = p2.get("valorPremio")
        win_int = int(w) if w is not None else None
        jp_val = round(win_int * float(vp), 2) if (win_int and vp and float(vp) > 0) else None
        if conc:
            out[f"{conc}-S2"] = (win_int, jp_val)
    return out


def _load_tr_sayisal_devir_dates() -> set[str]:
    """Return exact dates in Turkey Sayisal Loto 1996-2016 CSV where col 8 is explicitly 'Devir' (true rollover)."""
    p = DATA_RAW / "agent_africa_mena_draws/tr_sayisal_1996_2016.csv"
    if not p.exists():
        return set()
    import csv
    devir: set[str] = set()
    with p.open(encoding="utf-8-sig", errors="replace") as f:
        for row in csv.reader(f):
            if len(row) >= 9 and re.match(r"^\d{8}$", row[0].strip()):
                if row[8].strip() == "Devir":
                    d = row[0].strip()
                    devir.add(f"{d[:4]}-{d[4:6]}-{d[6:8]}")
    return devir


def remediate_draws(
    df: pd.DataFrame, log: dict[str, Any], digits_game_ids: set[str] | None = None
) -> pd.DataFrame:
    """Fix C1/C02/C17 (6,089 phantom draws), C2/C03/C14 (13,039 wrong jackpot_winners + status col),
    C07 (ar_loto_plus_r02 regex truncation), M02 (ch_swiss_lotto overlap), M14 (Lightning Lotto tag),
    M15/M23 (cross-source 1-day dupes + shared_draw_group_id / is_primary_record), m6 (sorted drawn_order)."""
    df = df.copy()
    initial_n = len(df)

    # 1. Remove verified phantom draws (C1 / C02 / C17 / R05):
    #    - 204 post-closure za_daily_lotto_plus (>= 2026-06-01)
    #    - 5,885 phantom pre-2017-02-12 us_ga_cash_4 _night rows (Georgia launched 3rd daily draw on 2017-02-12)
    #    - us_lotto_america_2026-03-24_1 (R05: lone Tuesday in 1,183 draws duplicating Mon 2026-03-23 [3,6,10,32,34]+[9] in NM CSV)
    #    - us_co_cash_5_2001-12-25_1 (R15: Christmas Day mirror duplicate of official 2001-12-26 [5,8,13,19,25])
    mask_za_dlp_phantom = (df["game_id"] == "za_daily_lotto_plus") & (df["draw_date"] >= "2026-06-01")
    mask_ga_night_phantom = (
        (df["game_id"] == "us_ga_cash_4")
        & (df["draw_id"].str.endswith("_night"))
        & (df["draw_date"] < "2017-02-12")
    )
    mask_fl_cp_prelaunch = (df["game_id"] == "us_fl_cash_pop") & (df["draw_date"] < "2022-01-03")
    mask_la_tue_phantom = df["draw_id"] == "us_lotto_america_2026-03-24_1"
    mask_co_xmas_dup = (df["draw_id"] == "us_co_cash_5_2001-12-25_1") & (df["source_id"] == "w3a_co_cash5")
    n_za_phantom = int(mask_za_dlp_phantom.sum())
    n_ga_phantom = int(mask_ga_night_phantom.sum())
    n_fl_cp_phantom = int(mask_fl_cp_prelaunch.sum())
    n_la_phantom = int(mask_la_tue_phantom.sum())
    n_co_xmas = int(mask_co_xmas_dup.sum())
    df = df[~(mask_za_dlp_phantom | mask_ga_night_phantom | mask_fl_cp_prelaunch | mask_la_tue_phantom | mask_co_xmas_dup)].copy()

    # 2. Remove verified wrong-date duplicates (M23 + C04):
    #    - za_lotto_plus_2 draw 2641 duplicated on 2026-04-30 (true date 2026-04-29)
    #    - Exact 11 wrong-date Philippines rows from agent_apac_draws_ph_pcso_lottolens verified ±1 day off against official PCSO pages
    #      (NEVER use a naive "drop later adjacent date" rule, which previously discarded genuine PCSO official dates — C04!)
    df = df.sort_values(["game_id", "draw_date", "draw_id"]).reset_index(drop=True)
    m_za_dup = (df["game_id"] == "za_lotto_plus_2") & (df["draw_date"] == "2026-04-30") & (df["draw_number"].astype(str) == "2641")
    n_za_dup = int(m_za_dup.sum())
    df = df[~m_za_dup].copy()

    m_ph_bad = (
        (df["source_id"] == "agent_apac_draws_ph_pcso_lottolens")
        & df.apply(lambda r: (str(r["game_id"]), str(r["draw_date"])) in PH_LOTTOLENS_VERIFIED_WRONG_DATES, axis=1)
    )
    ph_drop_idx = list(df[m_ph_bad].index)
    if ph_drop_idx:
        df = df.drop(index=ph_drop_idx).copy()

    # 2b. M09 + M10: Enforce canonical positional order on ALL digits_draw games:
    #     - Parse hu_joker 6-digit ticket_number_str into main_numbers & main_numbers_drawn_order (1,668 draws)
    #     - Restore positional main_numbers from main_numbers_drawn_order wherever digits_draw main_numbers was sorted ascending!
    n_hu_joker_parsed = 0
    m_hj = (df["game_id"] == "hu_joker") & (df["main_numbers"] == "") & (df["ticket_number_str"].str.match(r"^\d{6}$", na=False))
    if m_hj.any():
        parsed_hj = df.loc[m_hj, "ticket_number_str"].map(lambda s: json.dumps([int(c) for c in str(s)], separators=(",", ":")))
        df.loc[m_hj, "main_numbers"] = parsed_hj
        df.loc[m_hj, "main_numbers_drawn_order"] = parsed_hj
        n_hu_joker_parsed = int(m_hj.sum())

    n_digits_pos_restored = 0
    if digits_game_ids:
        m_dig = (
            df["game_id"].isin(digits_game_ids)
            & (df["main_numbers_drawn_order"] != "")
            & (df["main_numbers"] != df["main_numbers_drawn_order"])
        )
        if m_dig.any():
            df.loc[m_dig, "main_numbers"] = df.loc[m_dig, "main_numbers_drawn_order"]
            n_digits_pos_restored = int(m_dig.sum())

    # 3. Fix eu_eurojackpot pan-European Tier-1 winners directly from archived Veikkaus feed (C14, 153 conflicts -> 0!)
    #    Also attribute all Veikkaus-matched draws to official Veikkaus source_id so unlicensed GitHub mirrors don't drop Core rows!
    vk_map = _load_veikkaus_eurojackpot_winners()
    ej_updated = 0
    if vk_map:
        m_ej = df["game_id"] == "eu_eurojackpot"
        for idx in df[m_ej].index:
            key = (str(df.at[idx, "main_numbers"]), str(df.at[idx, "bonus_numbers"]))
            if key in vk_map:
                w, jp = vk_map[key]
                cur_w = df.at[idx, "jackpot_winners"]
                if w is not None and (pd.isna(cur_w) or int(cur_w) != int(w)):
                    df.at[idx, "jackpot_winners"] = w
                    ej_updated += 1
                if jp is not None and pd.isna(df.at[idx, "jackpot_local"]):
                    df.at[idx, "jackpot_local"] = jp
                    df.at[idx, "jackpot_currency"] = "EUR"
                df.at[idx, "source_id"] = "agent_w2_europe_draws_expansion_veikkaus_eurojackpot_api"

    # 4. Fix br_dupla_sena 2nd-draw winners from raw Caixa JSON using '6 acertos' tier matching (C2, 642 rows!)
    ds_map = _load_caixa_duplasena_s2_winners()
    ds_updated = 0
    if ds_map:
        m_ds = (df["game_id"] == "br_dupla_sena") & (df["draw_number"].astype(str).str.endswith("-S2"))
        for idx in df[m_ds].index:
            dn = str(df.at[idx, "draw_number"])
            if dn in ds_map:
                w, jp = ds_map[dn]
                cur_w = df.at[idx, "jackpot_winners"]
                new_w = w if w is not None else pd.NA
                changed = (pd.isna(cur_w) != pd.isna(new_w)) or (not pd.isna(cur_w) and not pd.isna(new_w) and int(cur_w) != int(new_w))
                df.at[idx, "jackpot_winners"] = new_w
                if jp is not None:
                    df.at[idx, "jackpot_local"] = jp
                if changed:
                    ds_updated += 1

    # 5. Fix tr_sayisal_loto 1996-2016: keep ONLY 'Devir' as 0, null 'Yok' & blanks (C2, 593 rows!)
    devir_dates = _load_tr_sayisal_devir_dates()
    tr_nulled = 0
    m_tr = (df["game_id"] == "tr_sayisal_loto") & (df["draw_date"] <= "2016-12-31") & (df["jackpot_winners"] == 0)
    if devir_dates:
        m_tr_bad = m_tr & (~df["draw_date"].isin(devir_dates))
        tr_nulled = int(m_tr_bad.sum())
        df.loc[m_tr_bad, "jackpot_winners"] = pd.NA

    # 6. Null all 10 confirmed placeholder-zero windows (Opus C2 + Astra C03)
    ph_zeros_nulled: dict[str, int] = {}
    for gid, d0, d1, _reason in PLACEHOLDER_ZERO_WINDOWS:
        m = (df["game_id"] == gid) & (df["draw_date"] >= d0) & (df["draw_date"] <= d1) & (df["jackpot_winners"] == 0)
        cnt = int(m.sum())
        if cnt > 0:
            df.loc[m, "jackpot_winners"] = pd.NA
            ph_zeros_nulled[f"{gid}:{d0}..{d1}"] = cnt

    # 7. Add explicit jackpot_winners_status column (C2 + R08 selective positive-only era flagging!)
    def _w_status(val: Any) -> str:
        if pd.isna(val):
            return "not_reported"
        return "reported_positive" if int(val) > 0 else "reported_zero_rollover"
    df["jackpot_winners_status"] = df["jackpot_winners"].map(_w_status)

    # Flag verified selective positive-only winner-reporting eras (R08: NJ Pick 6 < 2015-03-09 & Poland Lotto < 2014-02-01,
    # where historical feeds only logged winning draws while leaving rollovers blank/NULL instead of 0!)
    m_nj_pos_only = (df["game_id"] == "us_nj_pick_6") & (df["draw_date"] < "2015-03-09") & (df["jackpot_winners"] > 0)
    m_pl_pos_only = (df["game_id"] == "pl_lotto") & (df["draw_date"] < "2014-02-01") & (df["jackpot_winners"] > 0)
    n_pos_only = int((m_nj_pos_only | m_pl_pos_only).sum())
    df.loc[m_nj_pos_only | m_pl_pos_only, "jackpot_winners_status"] = "reported_positive_only_era"

    # 8. Quarantine corrupted ar_loto_plus_r02 bonus from truncated W3A regex (C07)
    m_ar_bad = (
        (df["game_id"] == "ar_loto_plus")
        & (df["source_id"] == "w3a_ar_loto_plus_2017_2024")
        & (df["draw_date"] >= "2022-09-21")
    )
    n_ar_bonus_cleared = int((m_ar_bad & (df["bonus_numbers"] != "")).sum())
    df.loc[m_ar_bad, "bonus_numbers"] = ""

    # 9. Quarantine single same-pool overlap bonus ch_swiss_lotto_1979-12-15_1 (M02)
    m_ch_bad = df["draw_id"] == "ch_swiss_lotto_1979-12-15_1"
    df.loc[m_ch_bad, "bonus_numbers"] = ""

    # 9b. Tag upstream-missing bonus rows & Ghana weekday publication-lag rows explicitly in extra_label (R14)
    def _add_extra_tag(idx_list: Any, key: str, val: Any) -> int:
        cnt_t = 0
        for idx_i in idx_list:
            cur = str(df.at[idx_i, "extra_label"] or "").strip()
            try:
                obj = json.loads(cur) if cur else {}
            except Exception:
                obj = {"raw_note": cur} if cur else {}
            if obj.get(key) != val:
                obj[key] = val
                df.at[idx_i, "extra_label"] = json.dumps(obj, separators=(",", ":"))
                cnt_t += 1
        return cnt_t

    m_on_md_nobon = (df["game_id"] == "ca_ontario_megadice") & (df["bonus_numbers"] == "")
    _add_extra_tag(df[m_on_md_nobon].index, "bonus_missing_upstream", True)

    gh_expected_dow = {
        "gh_monday_special": 0,
        "gh_lucky_tuesday": 1,
        "gh_midweek": 2,
        "gh_fortune_thursday": 3,
        "gh_friday_bonanza": 4,
        "gh_national_weekly": 5,
    }
    m_gh_games = df["game_id"].isin(gh_expected_dow)
    if m_gh_games.any():
        gh_sub = df.loc[m_gh_games, ["game_id", "draw_date"]]
        dows = pd.to_datetime(gh_sub["draw_date"], errors="coerce").dt.dayofweek
        gh_mis_idx = [i for i, gid, dow in zip(gh_sub.index, gh_sub["game_id"], dows) if pd.notna(dow) and int(dow) != gh_expected_dow[gid]]
        _add_extra_tag(gh_mis_idx, "weekday_mismatch_possible_publication_lag", True)

    # 10. Clear false main_numbers_drawn_order where source only provided sorted lists (m6)
    sorted_only_games = {"lb_loto_libanais", "jp_bingo_5", "co_colorloto", "ng_baba_ijebu_5_90"}
    m_sort_ord = df["game_id"].isin(sorted_only_games) & (df["main_numbers_drawn_order"] == df["main_numbers"])
    n_ord_cleared = int(m_sort_ord.sum())
    df.loc[m_sort_ord, "main_numbers_drawn_order"] = ""

    # 11. Tag ca_western_lightning_lotto sorted-6-balls era (>= 2025-09-30) cleanly (M14)
    m_ll = (df["game_id"] == "ca_western_lightning_lotto") & (df["draw_date"] >= "2025-09-30")
    _add_extra_tag(df[m_ll].index, "upstream_format", "sorted_6_balls_bonus_unknown")

    # 12. Tag shared multi-jurisdiction draws with session-unique shared_draw_group_id & exact 1 primary per group (M15/R15!)
    df["shared_draw_group_id"] = ""
    df["is_primary_record"] = True

    shared_rules: list[tuple[str, str, str, str, str]] = [
        ("us_ia_pick_3", "us_il_pick_3", "shared_us_il_ia_pick3", "1900-01-01", "2014-04-15"),
        ("us_ia_pick_4", "us_il_pick_4", "shared_us_il_ia_pick4", "1900-01-01", "2014-04-15"),
        ("us_ia_pick_3", "us_in_daily_3", "shared_us_in_ia_pick3", "2017-01-01", "2022-12-31"),
        ("us_ia_pick_4", "us_in_daily_4", "shared_us_in_ia_pick4", "2017-01-01", "2022-12-31"),
        ("cy_extra_5", "gr_extra_5", "shared_gr_cy_extra5", "1900-01-01", "9999-12-31"),
        ("ba_loto_7_39", "rs_loto_7_39", "shared_rs_ba_loto739", "1900-01-01", "9999-12-31"),
        ("kn_pay_day", "vi_pay_day", "shared_carib_payday", "1900-01-01", "9999-12-31"),
        ("bm_pay_day", "vi_pay_day", "shared_carib_payday", "1900-01-01", "9999-12-31"),
        ("dm_super_6", "lc_super_6", "shared_carib_super6", "1900-01-01", "9999-12-31"),
        ("bb_super_lotto", "vi_super_lotto", "shared_carib_superlotto", "1900-01-01", "9999-12-31"),
        ("sx_super_lotto", "vi_super_lotto", "shared_carib_superlotto", "1900-01-01", "9999-12-31"),
        ("kn_super_lotto", "vi_super_lotto", "shared_carib_superlotto", "1900-01-01", "9999-12-31"),
        # antes de septiembre de 2026 no hay filas de Islas Vírgenes: el sorteo común del Caribe cuenta una vez, por Barbados
        ("kn_super_lotto", "bb_super_lotto", "shared_carib_superlotto_bb", "1900-01-01", "2026-09-03"),
        ("sx_super_lotto", "bb_super_lotto", "shared_carib_superlotto_bb", "1900-01-01", "2026-09-03"),
        ("ag_super_lotto", "bb_super_lotto", "shared_carib_superlotto_bb", "1900-01-01", "2026-09-03"),
        ("ag_super_lotto", "vi_super_lotto", "shared_carib_superlotto", "2026-09-04", "9999-12-31"),
        ("cy_lotto", "gr_lotto", "shared_gr_cy_lotto", "1900-01-01", "9999-12-31"),
        ("kn_lucky_pick", "vi_lucky_pick", "shared_carib_luckypick", "1900-01-01", "9999-12-31"),
    ]
    n_shared_marked = 0
    for sec_g, pri_g, grp_pfx, d0, d1 in shared_rules:
        m_pri = (df["game_id"] == pri_g) & (df["draw_date"] >= d0) & (df["draw_date"] <= d1)
        m_sec = (df["game_id"] == sec_g) & (df["draw_date"] >= d0) & (df["draw_date"] <= d1)
        if not (m_pri.any() and m_sec.any()):
            continue
        # Map (draw_date, main_numbers, ticket_number_str) -> exact primary draw_id & index (session-unique, R15!)
        pri_map: dict[tuple[str, str, str], tuple[Any, str]] = {}
        for i_p, d_p, mn_p, tk_p, did_p in df.loc[m_pri, ["draw_date", "main_numbers", "ticket_number_str", "draw_id"]].itertuples(index=True):
            k = (d_p, mn_p, tk_p)
            if k not in pri_map:
                # Session suffix derived from primary draw_id (e.g. _1, _2, _midday, _evening) so 2 sessions NEVER collide!
                sess_sfx = str(did_p).split("_")[-1] if "_" in str(did_p) else "1"
                pri_map[k] = (i_p, f"{grp_pfx}_{d_p}_{sess_sfx}")
        for i_s, d_s, mn_s, tk_s in df.loc[m_sec, ["draw_date", "main_numbers", "ticket_number_str"]].itertuples(index=True):
            hit = pri_map.get((d_s, mn_s, tk_s))
            if hit is not None:
                i_p, gid_tag = hit
                df.at[i_s, "shared_draw_group_id"] = gid_tag
                df.at[i_s, "is_primary_record"] = False
                df.at[i_p, "shared_draw_group_id"] = gid_tag
                n_shared_marked += 1

    # Also link Ivory Coast / Nigeria copies of Ghana NLA 5/90 weekday results to BOTH secondary AND primary Ghana rows (R15!)
    gh_mask = (df["iso2"] == "GH") & (df["main_numbers"] != "")
    if gh_mask.any():
        gh_map: dict[tuple[str, str], tuple[Any, str]] = {}
        for i_g, d_g, mn_g, did_g in df.loc[gh_mask, ["draw_date", "main_numbers", "draw_id"]].sort_values("draw_id").itertuples(index=True):
            k = (d_g, mn_g)
            if k not in gh_map:
                gh_map[k] = (i_g, f"shared_gh_west_africa_{did_g}")
        for ext_iso in ("CI", "NG"):
            em = (df["iso2"] == ext_iso) & (df["main_numbers"] != "")
            if not em.any():
                continue
            for i_e, d_e, mn_e in df.loc[em, ["draw_date", "main_numbers"]].itertuples(index=True):
                hit = gh_map.get((d_e, mn_e))
                if hit is not None:
                    i_g, gid_tag = hit
                    df.at[i_e, "shared_draw_group_id"] = gid_tag
                    df.at[i_e, "is_primary_record"] = False
                    df.at[i_g, "shared_draw_group_id"] = gid_tag
                    n_shared_marked += 1

    # M05: Isolate Ghana NLA duplicate pairs sharing identical (game_id, draw_date, extra_label, main_numbers_drawn_order)
    #      with distinct draw_numbers so they are NOT double-counted in primary temporal/independence tests!
    n_gh_dup_isolated = 0
    gh_all_m = (df["iso2"] == "GH") & (df["main_numbers_drawn_order"] != "")
    if gh_all_m.any():
        gh_sub = df.loc[gh_all_m].sort_values("draw_id")
        for (_g, _d, _el, _ord), ggrp in gh_sub.groupby(["game_id", "draw_date", "extra_label", "main_numbers_drawn_order"], sort=False):
            if len(ggrp) <= 1:
                continue
            idxs = list(ggrp.index)
            first_did = str(df.at[idxs[0], "draw_id"])
            dup_tag = str(df.at[idxs[0], "shared_draw_group_id"] or "").strip() or f"gh_unresolved_dup_{first_did}"
            df.at[idxs[0], "shared_draw_group_id"] = dup_tag
            for i_dup in idxs:
                raw_el = str(df.at[i_dup, "extra_label"] or "").strip()
                try:
                    el_obj = json.loads(raw_el) if raw_el.startswith("{") else {"raw_label": raw_el}
                except Exception:
                    el_obj = {"raw_label": raw_el}
                el_obj["unresolved_duplicate_draw_number"] = True
                df.at[i_dup, "extra_label"] = json.dumps(el_obj, separators=(",", ":"))
            for i_sec in idxs[1:]:
                df.at[i_sec, "shared_draw_group_id"] = dup_tag
                df.at[i_sec, "is_primary_record"] = False
                n_gh_dup_isolated += 1

    log["remediated_draws"] = {
        "initial_rows": initial_n,
        "final_rows": len(df),
        "za_daily_lotto_plus_phantom_deleted": n_za_phantom,
        "us_ga_cash_4_night_phantom_deleted": n_ga_phantom,
        "us_lotto_america_tue_phantom_deleted": n_la_phantom,
        "us_co_cash_5_xmas_dup_deleted": n_co_xmas,
        "za_lotto_plus_2_dup_deleted": n_za_dup,
        "ph_cross_source_dups_deleted": len(ph_drop_idx),
        "hu_joker_digits_parsed": n_hu_joker_parsed,
        "digits_draw_positional_order_restored": n_digits_pos_restored,
        "gh_unresolved_duplicate_pairs_isolated": n_gh_dup_isolated,
        "eu_eurojackpot_veikkaus_winners_reloaded": ej_updated,
        "br_dupla_sena_s2_winners_reloaded": ds_updated,
        "tr_sayisal_yok_zeros_nulled": tr_nulled,
        "placeholder_zero_windows_nulled": ph_zeros_nulled,
        "selective_positive_only_era_rows_flagged": n_pos_only,
        "ar_loto_plus_truncated_bonus_cleared": n_ar_bonus_cleared,
        "sorted_drawn_order_cleared": n_ord_cleared,
        "shared_secondary_draws_flagged": n_shared_marked,
    }
    return df.sort_values(["game_id", "draw_date", "draw_id"]).reset_index(drop=True)


def remediate_sources_manifest(df: pd.DataFrame, log: dict[str, Any]) -> pd.DataFrame:
    """Fix C13 (7 conflicting SHA-256 tiers + 19 non-PD entries + 267 CC BY-SA entries) & C18 (real ToS for LotteryCorner, Magayo, ExchangeRate-API, mledoze)."""
    df = df.copy()
    n_reclass = 0
    for idx, r in df.iterrows():
        url = str(r.get("url") or "").strip()
        host = _extract_host(url)
        lic = str(r.get("license_or_terms") or "").strip()
        tier = str(r.get("zenodo_tier") or "").strip()
        lic_up = lic.upper()

        # 1. Explicit prohibited / non-commercial / non-redistributable terms -> needs_review (C18/C4)
        if "lotterycorner.com" in host:
            df.at[idx, "license_or_terms"] = "Restricted Commercial Terms — LotteryCorner ToS prohibits republication without written consent (excluded from Zenodo Core)"
            df.at[idx, "zenodo_tier"] = "needs_review"
            n_reclass += 1
            continue
        if "magayo.com" in host:
            df.at[idx, "license_or_terms"] = "Restricted Terms — Magayo site terms limit use to personal/non-commercial only (excluded from Zenodo Core)"
            df.at[idx, "zenodo_tier"] = "needs_review"
            n_reclass += 1
            continue
        if "open.er-api.com" in host or "exchangerate-api" in url.lower():
            df.at[idx, "license_or_terms"] = "Restricted API Terms — ExchangeRate-API prohibits data redistribution (rates removed from Core)"
            df.at[idx, "zenodo_tier"] = "needs_review"
            n_reclass += 1
            continue
        if "mledoze/countries" in url.lower():
            df.at[idx, "license_or_terms"] = "ODbL-1.0 (mledoze/countries — replaced by World Bank CC BY 4.0 / ISO 3166 in Core)"
            df.at[idx, "zenodo_tier"] = "open_odbl"
            n_reclass += 1
            continue

        # 1b. Explicitly audited CC0 & Open NY hosts
        if host in {"www.mbnet.com.pl", "mbnet.com.pl"}:
            df.at[idx, "license_or_terms"] = "CC0 1.0 Public Domain Dedication (verified on https://www.mbnet.com.pl/bazy-losowan)"
            df.at[idx, "zenodo_tier"] = "open_public_domain"
            n_reclass += 1
            continue
        if host == "data.ny.gov":
            df.at[idx, "license_or_terms"] = "Open NY — New York State Open Data Terms of Use (unrestricted open reuse; https://data.ny.gov/download/77gx-ii52/application/pdf — not formal public domain)"
            df.at[idx, "zenodo_tier"] = "open_cc"
            n_reclass += 1
            continue

        # 1c. Explicitly audited excluded commercial/scraped/unlicensed hosts caught by Wave-5 rights audit
        if host in {"resultadosloteriascol.com", "www.resultadosloteriascol.com", "loteriadela1.com", "www.loteriadela1.com", "loteriascaixa-api.herokuapp.com"}:
            df.at[idx, "license_or_terms"] = f"{lic} [Audited Wave-5: terms prohibit scraping/reproduction or missing LICENSE file; excluded from Zenodo Core]"
            df.at[idx, "zenodo_tier"] = "needs_review"
            n_reclass += 1
            continue
        if any(gh_repo in url.lower() for gh_repo in ZENODO_CORE_EXCLUDED_GH_REPOS):
            df.at[idx, "license_or_terms"] = f"{lic} [Audited R02 Option 1: repository license covers code only or lacks explicit data redistribution grant; excluded from Zenodo Core]"
            df.at[idx, "zenodo_tier"] = "needs_review"
            n_reclass += 1
            continue

        # 2. Separate CC BY-SA into explicit open_cc_by_sa tier (M16 / C13)
        if "BY-SA" in lic_up or "BY SA" in lic_up or "wikipedia.org" in host or "wikimedia.org" in host:
            if "CC0" not in lic_up and "PUBLIC DOMAIN" not in lic_up:
                df.at[idx, "zenodo_tier"] = "open_cc_by_sa"
                n_reclass += 1
                continue

        # 3. Fix misclassified open_public_domain rows (C13 / M16):
        #    UK OGL v3.0 & MIT/ISC/BSD are attribution licenses (open_cc), while foreign Crown/statutory annual reports are public_facts_only!
        if tier == "open_public_domain":
            if "OPEN GOVERNMENT LICENCE" in lic_up or "OGL" in lic_up or "MIT" in lic_up or "CC BY" in lic_up or "CC-BY" in lic_up:
                df.at[idx, "zenodo_tier"] = "open_cc"
                n_reclass += 1
            elif any(tok in lic_up for tok in ("KOGL", "CROWN ENTITY", "STATUTORY", "ANNUAL REPORT", "AUDITED FINANCIAL", "ACNC", "CAIXA", "OLG", "LOTO-QUÉBEC", "LOTO-QUEBEC", "STATE GOVERNMENT PUBLIC RECORD", "CALIFORNIA", "NEW ZEALAND", "SOUTH AFRICAN", "KOREA")):
                if "17 U.S.C" not in lic_up and "FEDERAL GOVERNMENT WORK" not in lic_up and "NY OPEN DATA" not in lic_up and "CC0" not in lic_up:
                    df.at[idx, "zenodo_tier"] = "public_facts_only"
                    n_reclass += 1

        # 4. Excluded official ToS hosts, Socrata CC BY-SA, and third-party commercial mirrors
        if host == "www.datos.gov.co":
            df.at[idx, "zenodo_tier"] = "open_cc_by_sa"
            if "CC_40_BY_SA" not in lic and "CC BY-SA" not in lic_up:
                df.at[idx, "license_or_terms"] = f"{lic} [Audited 2026-12-24: Socrata API returns CC_40_BY_SA ShareAlike; excluded from strict CC BY 4.0 Zenodo Core draws]"
            n_reclass += 1
        elif host in ZENODO_CORE_EXCLUDED_OFFICIAL_TOS_HOSTS and tier not in {"needs_review", "open_cc_by_sa"}:
            df.at[idx, "zenodo_tier"] = "needs_review"
            if "excluded from Zenodo Core" not in lic:
                df.at[idx, "license_or_terms"] = f"{lic} [Audited 2026-12-24: official agency ToS restricts copying/scraping/reproduction; excluded from Zenodo Core draws]"
            n_reclass += 1
        elif host in ZENODO_CORE_EXCLUDED_HOSTS and tier not in {"needs_review", "open_cc_by_sa"}:
            df.at[idx, "zenodo_tier"] = "needs_review"
            if "excluded from Zenodo Core" not in lic:
                df.at[idx, "license_or_terms"] = f"{lic} [Third-party mirror — terms unverified; excluded from Zenodo Core]"
            n_reclass += 1

    # 5. Resolve ANY remaining cross-tier conflicts for identical SHA-256 hashes (C13 — 7 conflict groups -> 0!)
    tier_precedence = {
        "needs_review": 0,
        "open_odbl": 1,
        "open_cc_by_sa": 2,
        "public_facts_only": 3,
        "open_cc": 4,
        "open_public_domain": 5,
    }
    sha_conflicts_fixed = 0
    for sha, grp in df[df["sha256"].fillna("").str.strip() != ""].groupby("sha256"):
        tiers = set(grp["zenodo_tier"].dropna().astype(str))
        if len(tiers) > 1:
            # Conservative choice: pick the most cautious/accurate tier (lowest precedence number)
            chosen = min(tiers, key=lambda t: tier_precedence.get(t, 0))
            df.loc[grp.index, "zenodo_tier"] = chosen
            sha_conflicts_fixed += 1

    log["remediated_sources_manifest"] = {
        "entries_reclassified": n_reclass,
        "sha256_tier_conflicts_resolved": sha_conflicts_fixed,
    }
    return df.sort_values(["agent_slug", "source_id"]).reset_index(drop=True)


def remediate_other_tables(
    media_df: pd.DataFrame,
    unclaimed_df: pd.DataFrame,
    game_prof_df: pd.DataFrame,
    macro_panel_df: pd.DataFrame,
    state_fiscal_df: pd.DataFrame,
    log: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Fix M14 (media HTML credits & PD license_url), m13 (2 active unclaimed tickets),
    M13/M17/m12 (Colombia subcomponent flag & NY arithmetic), M3 (unified scope_flag)."""
    # 1. Archival media HTML stripping (including truncated unclosed tags like `<a ...` or `<img ...`) & PD license URL (M14)
    med = media_df.copy()
    html_cleaned = 0
    for idx, val in med["author_credit"].items():
        s = str(val or "")
        if "<" in s:
            cleaned = re.sub(r"<[^>]+>", "", html_lib.unescape(s))
            cleaned = re.sub(r"\s*<.*$", "", cleaned)  # strip any truncated unclosed HTML tag tail
            cleaned = re.sub(r"[\s:]+$", "", re.sub(r"\s+", " ", cleaned)).strip()
            med.at[idx, "author_credit"] = cleaned or "Wikimedia Commons contributor"
            html_cleaned += 1
    m_pd_nourl = (med["license_short"].fillna("").str.lower().str.contains("public domain|no restrictions")) & (med["license_url"].fillna("").str.strip() == "")
    med.loc[m_pd_nourl, "license_url"] = "https://creativecommons.org/publicdomain/mark/1.0/"

    # 2. Relabel 2 still-claimable unclaimed tickets (m13)
    unc = unclaimed_df.copy()
    m_act = unc["unclaimed_id"].isin({"uncl_jp_au_2025_100m_active", "uncl_jp_au_2024_4m_active"})
    unc.loc[m_act, "record_type"] = "active_unclaimed_jackpot"

    # 3. Game profitability: mark nested Colombian departmental lotteries + fix NY statutory vs realized opex (M13/M17/m12)
    gp = game_prof_df.copy()
    gp["is_nested_subcomponent"] = gp["prof_id"].isin({
        "co_loteria_boyaca_2024",
        "co_loteria_medellin_2024",
        "co_loteria_bogota_2024",
    })
    # Fix NY rows where statutory RTP cap + fixed 8.90% opex + realized Aid to Education did not sum to 100.0%
    m_ny = (gp["operator_id"] == "us_new_york_lottery") & gp["rtp_pct"].notna() & gp["net_state_profit_margin_pct"].notna()
    for idx in gp[m_ny].index:
        rtp = float(gp.at[idx, "rtp_pct"])
        net_m = float(gp.at[idx, "net_state_profit_margin_pct"])
        implied_opex = round(100.0 - rtp - net_m, 2)
        if implied_opex > 0:
            gp.at[idx, "est_operating_and_retail_pct"] = implied_opex
        else:
            # Statutory cap RTP exceeds 100 - realized Aid to Education -> leave opex NULL and note in notes
            gp.at[idx, "est_operating_and_retail_pct"] = pd.NA
            cur_note = str(gp.at[idx, "notes"] or "")
            if "statutory cap" not in cur_note.lower():
                gp.at[idx, "notes"] = (cur_note + " [Note: RTP is statutory cap while Aid to Education margin is realized FY2025 transfer; residual opex not inferred.]").strip()

    # 4. Harmonize scope_flag & reconcile Colombia/Italy/fiscal-identity metadata (M3 + R13 + Astra M04!)
    mp = macro_panel_df.copy()
    sf = state_fiscal_df.copy()

    # 4a. Colombia Coljuegos 2024 exact reconciliation note (R13):
    #     Included Coljuegos codes {1,2,3,5,9} = COP 254,733,731,995 ($62,572,766.40) / Sales COP 899,127,026,000 ($220,861,465.49) = 28.3312%
    #     Excluded non-lottery codes {4 Apuestas Permanentes COP 2.67B, 6 Rifas/Promocionales COP 0.39B, 11 Desconocido COP 3.24M} = COP 3.06B
    m_co_sf = sf["fiscal_id"] == "co_national_2024"
    if m_co_sf.any():
        sf.loc[m_co_sf, "earmark_breakdown_notes"] = (
            "LIVE OFFICIAL COLJUEGOS OPEN DATA (datos.gov.co 2zg4-ahca 180 sales rows + usa4-yg4a 8,628 transfer rows — 15 Departmental Pure Lotteries): "
            "Sales COP 899.127B ($220.86M @ 4,071 COP/USD). Pure-lottery health transfers across included tax codes {1,2,3,5,9} = COP 254.734B "
            "($62.573M = 28.33% of sales, 100% constitutionally earmarked to subsidized public health): Direct Monopoly Rent & Unclaimed Prizes "
            "(codes 2+5+9 = COP 150.405B / $36.946M) + 10% Out-of-Department Tax (code 1 Impuestos a Foráneos = COP 45.785B / $11.247M) + "
            "[WINNER_TAX: ACTUAL_REPORTED code 3 Impuesto a Ganadores 17% = COP 58.543B / $14.381M]. Excludes non-lottery codes {4 Apuestas Permanentes "
            "COP 2.668B, 6 Rifas/Promocionales COP 0.390B, 11 Desconocido COP 0.003B; unfiltered transfer total = COP 257.796B = 28.67%} and excludes "
            "separate 20% national DIAN ganancia ocasional & Coljuegos national games (Baloto/SuperAstro). [TAX_BASELINE: WB GC.TAX.TOTL.GD.ZS=15.22% (2024) * GDP (2024); FX=4071 COP/USD]"
        )

    # 4b. Italy ADM Libro Blu 2024 scope_flag clarification (R13):
    #     Direct lottery-only Erario = EUR 3,515.08M ($3,804.65M = 15.50% of EUR 22,679.39M lottery turnover), while ADM Tabella A.56
    #     Imposta DL 50/2017 winner-withholding line (EUR 1,075.44M) consolidates lotteries + VLTs -> mark scope_flag explicitly so 20.24% is NEVER pooled as pure_lottery!
    m_it_sf = sf["fiscal_id"] == "it_national_2024"
    if m_it_sf.any():
        sf.loc[m_it_sf, "scope_flag"] = "pure_lottery_with_blended_winner_tax"

    # 4c. Explicit fiscal capture component-sum identity diagnostics (M02 + Astra M04: publish exact residual & separate exact $0.00 from 1c-5c rounding!)
    comp_sums = []
    residuals = []
    id_statuses = []
    for _, r in sf.iterrows():
        c1 = r.get("direct_state_transfer_usd")
        c2 = r.get("operator_gaming_tax_usd")
        c3 = r.get("est_winner_tax_clawback_usd")
        tot = r.get("total_state_capture_usd")
        non_null = [float(v) for v in (c1, c2, c3) if pd.notna(v)]
        if non_null:
            csum = round(sum(non_null), 2)
            comp_sums.append(csum)
            if pd.notna(tot):
                res_val = round(float(tot) - csum, 2)
                residuals.append(res_val)
                abs_res = abs(res_val)
                if abs_res < 0.005:
                    id_statuses.append("exact_3_component_sum" if len(non_null) == 3 else "partial_known_components_match_total")
                elif abs_res <= 0.05:
                    id_statuses.append("exact_3_component_sum_rounding_1c_to_5c" if len(non_null) == 3 else "partial_known_components_rounding_1c_to_5c")
                else:
                    id_statuses.append("independent_reported_total")
            else:
                residuals.append(pd.NA)
                id_statuses.append("independent_reported_total")
        else:
            comp_sums.append(pd.NA)
            residuals.append(pd.NA)
            id_statuses.append("independent_reported_total")
    sf["components_sum_usd"] = comp_sums
    sf["capture_identity_residual_usd"] = residuals
    sf["capture_identity_status"] = id_statuses

    for idx, r in mp.iterrows():
        iso = str(r["iso2"])
        if iso in UNIFIED_COUNTRY_SCOPE and str(r.get("scope_flag") or "") != "ggr_only_basis":
            notes_l = str(r.get("notes") or "").lower()
            if iso == "HK" and "mark six" in notes_l:
                mp.at[idx, "scope_flag"] = "pure_lottery"
            elif iso == "FR" and "fdj" in notes_l:
                mp.at[idx, "scope_flag"] = "pure_lottery"
            elif iso == "PL" and ("totalizator" in notes_l or "lotto" in notes_l):
                mp.at[idx, "scope_flag"] = "blended_casino_sports" if "casino" in notes_l or "totalizator" in notes_l else "pure_lottery"
            else:
                mp.at[idx, "scope_flag"] = UNIFIED_COUNTRY_SCOPE[iso]

    log["remediated_other_tables"] = {
        "media_html_credits_cleaned": html_cleaned,
        "media_pd_license_urls_filled": int(m_pd_nourl.sum()),
        "unclaimed_active_tickets_relabeled": int(m_act.sum()),
        "game_prof_nested_colombia_flagged": int(gp["is_nested_subcomponent"].sum()),
        "colombia_note_reconciled": int(m_co_sf.sum()),
        "italy_vlt_withholding_scope_reclassified": int(m_it_sf.sum()),
    }
    return med, unc, gp, mp, sf


def remediate_prize_tiers_and_records(
    prize_tiers_df: pd.DataFrame,
    jackpot_records_df: pd.DataFrame,
    draws_df: pd.DataFrame,
    log: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fix R14 (ie_lotto 6/45 prize_tiers & event-definition scope notes) and R08 (jackpot_records reconciliation against draws)."""
    pt = prize_tiers_df.copy()
    jr = jackpot_records_df.copy()

    # 1. Update ie_lotto prize_tiers to current 6/45 official Premier Lotteries Ireland Rules Issue 10 (Sep 2026, §5(3) pp. 11–12):
    #    Total expected Prize Fund = 52.15% of Gross Revenue; all 8 tiers normalized on the SAME denominator (% of total Prize Fund):
    #      t01..t08 sum = 48.09 + 5.30 + 3.22 + 0.81 + 4.97 + 3.31 + 7.94 + 5.96 = 79.60% of total Prize Fund;
    #      separate Reserve Prize Fund (§5(3)(d)) = 20.40% of total Prize Fund (23.69% of Pari-mutuel Prize Fund) -> 79.60 + 20.40 = 100.00%.
    ie_645_updates = {
        "ie_lotto_t01": (8_145_060.0, 48.09, "6 main numbers from 1-45 (effective 2026-09-05, ie_lotto_r06)", "No less than 55.85% of Pari-mutuel Prize Fund = expected 48.09% of total Prize Fund; €2M min, €16M cap (Will Be Won rolldown after 5 draws at cap, Issue 10 §5(5))."),
        "ie_lotto_t02": (1_357_510.0, 5.30, "5 main + Bonus Ball (same 1-45 drum, ie_lotto_r06)", "No less than 6.16% of Pari-mutuel Prize Fund = expected 5.30% of total Prize Fund (Issue 10 §5(3)(c))."),
        "ie_lotto_t03": (35_723.95, 3.22, "5 main numbers from 1-45 (ie_lotto_r06)", "No less than 3.74% of Pari-mutuel Prize Fund = expected 3.22% of total Prize Fund (Issue 10 §5(3)(c))."),
        "ie_lotto_t04": (14_289.58, 0.81, "4 main + Bonus Ball from 1-45 (ie_lotto_r06)", "No less than 0.94% of Pari-mutuel Prize Fund = expected 0.81% of total Prize Fund (Issue 10 §5(3)(c))."),
        "ie_lotto_t05": (772.41, 4.97, "4 main numbers from 1-45 (ie_lotto_r06)", "No less than 5.77% of Pari-mutuel Prize Fund = expected 4.97% of total Prize Fund (Issue 10 §5(3)(c))."),
        "ie_lotto_t06": (579.31, 3.31, "3 main + Bonus Ball from 1-45 (ie_lotto_r06)", "No less than 3.84% of Pari-mutuel Prize Fund = expected 3.31% of total Prize Fund (Issue 10 §5(3)(c))."),
        "ie_lotto_t07": (48.275605, 7.94, "3 main numbers from 1-45 (exact C(45,6)/(C(6,3)*C(38,3)), ie_lotto_r06)", "Fixed €4.00 prize; expected 7.94% of total Prize Fund (Issue 10 §5(3)(c))."),
        "ie_lotto_t08": (64.367473, 5.96, "2 main + Bonus Ball from 1-45 (exact C(45,6)/(C(6,2)*C(38,3)), ie_lotto_r06)", "Fixed €4.00 prize; expected 5.96% of total Prize Fund (Issue 10 §5(3)(c))."),
    }
    ie_updated = 0
    for tid, (odds_val, share_pct, mrule, rule_note) in ie_645_updates.items():
        m = pt["tier_id"] == tid
        if m.any():
            pt.loc[m, "odds_denominator"] = odds_val
            pt.loc[m, "pool_share_pct"] = share_pct
            pt.loc[m, "match_rule"] = mrule
            pt.loc[m, "notes"] = (
                f"[basis: pct_of_total_prize_fund; statutory_rtp=52.15%; direct_tiers_sum=79.60%; separate_reserve_fund=20.40%] "
                f"Premier Lotteries Ireland official 6/45 Rules Issue 10 (Sep 2026, §5(3) pp. 11–12; tax-free). {rule_note}"
            )
            ie_updated += 1

    # Add explicit event-scope notes on prize_tiers where Tier 1 represents a distinct add-on/raffle/sub-bet event vs main matrix (R14)
    tier_scope_notes = {
        "ca_lotto_649_t01": "Tier 1 is the guaranteed 10-digit Gold Ball Draw (est. ~1 in 5M tickets); Classic 6/49 matrix (1 in 13,983,816) is Tier 2.",
        "cz_sportka_t01": "Tier 1 Superjackpot requires matching 6/49 in either draw plus the last digit of Šance full ticket (1 in 69,919,080 vs 1 in 13,983,816 single-draw 6/49).",
        "in_kerala_state_lottery_t01": "Reflects 9M-ticket print run of the benchmark bumper draw; games.jackpot_odds_denominator reflects standard 10.8M series issue.",
        "mt_lotto_t01": "Maltese Lotto players wager up to 4-number Quaterno (1 in 511,038) on the 5-of-90 draw; C(90,5)=43,949,268 in games is the full 5-ball combination space.",
    }
    for tid, note_s in tier_scope_notes.items():
        m = pt["tier_id"] == tid
        if m.any():
            cur = str(pt.loc[m, "notes"].iloc[0] or "").strip()
            if note_s[:25] not in cur:
                pt.loc[m, "notes"] = (cur + f" [{note_s}]").strip()

    # 2. Reconcile jackpot_records against draws (R08):
    #    - Fix eu_eurojackpot_2017-02-10: pan-European draw had 2 winning tickets (1 Hungary + 1 Germany), NOT 1!
    m_ej17 = jr["record_id"] == "eu_eurojackpot_2017-02-10"
    if m_ej17.any():
        jr.loc[m_ej17, "n_winning_tickets"] = 2
        cur = str(jr.loc[m_ej17, "notes"].iloc[0] or "").strip()
        if "2 pan-European" not in cur:
            jr.loc[m_ej17, "notes"] = (cur + " [Reconciled against Veikkaus pan-European feed: 2 pan-European Tier-1 winning tickets — 1 in Hungary and 1 in Germany.]").strip()

    #    - Document known scope/tier differences explicitly on the remaining differing records
    jr_scope_notes = {
        "ca_lotto_649_2023-09-27": "Record reflects $68M Gold Ball Draw raffle winner (1 ticket); draws.jackpot_winners tracks Classic 6/49 draw (0 winners on same date).",
        "es_la_primitiva_2015-10-15": "Record reflects €101.72M Categoría Especial (6+Reintegro) winner; HuggingFace draws CSV tracks 6-match Tier-1 rollover (0 winners).",
        "es_el_gordo_primitiva_2011-08-07": "Record reflects €33.02M Categoría Especial winner; HuggingFace draws CSV reports 0 for separate tier field.",
        "mx_revanchita_2024-06-05": "Record reflects official LOTENAL press payout (1 winner); mirror enrichment field reported 0.",
        "cn_dlt_2014-08-04": "Record represents 1 individual player holding 60 winning bet shares (draws.jackpot_winners counts total winning bet shares = 60).",
        "cn_ssq_2012-06-12": "Record represents 1 individual player holding 110+ winning bet shares out of 117 total winning bet shares in draws.jackpot_winners.",
        "cn_ssq_2024-02-06": "Record represents 1 individual player holding 133 winning bet shares out of 136 total winning bet shares in draws.jackpot_winners.",
    }
    for rid, rnote in jr_scope_notes.items():
        m = jr["record_id"] == rid
        if m.any():
            cur = str(jr.loc[m, "notes"].iloc[0] or "").strip()
            if rnote[:25] not in cur:
                jr.loc[m, "notes"] = (cur + f" [Reconciliation: {rnote}]").strip()

    #    - Compute exact draw_reconciliation_status per record against the current build's draws table!
    draw_w_map: dict[tuple[str, str], Any] = {}
    if not draws_df.empty:
        for gid, dd, w in draws_df[["game_id", "draw_date", "jackpot_winners"]].itertuples(index=False):
            key = (str(gid), str(dd))
            if key not in draw_w_map or pd.isna(draw_w_map[key]):
                draw_w_map[key] = w

    rec_statuses = []
    for _, r in jr.iterrows():
        key = (str(r.get("game_id") or ""), str(r.get("draw_date") or ""))
        if key not in draw_w_map:
            rec_statuses.append("draw_not_in_build")
        else:
            dw = draw_w_map[key]
            jw = r.get("n_winning_tickets")
            if pd.isna(dw) or pd.isna(jw):
                rec_statuses.append("draw_present_winner_count_unreported")
            elif int(dw) == int(jw):
                rec_statuses.append("matched")
            else:
                rec_statuses.append("scope_or_tier_difference")
    jr["draw_reconciliation_status"] = rec_statuses

    log["remediated_prize_tiers_and_records"] = {
        "ie_lotto_645_tiers_updated": ie_updated,
        "eu_eurojackpot_2017_tickets_fixed_to_2": int(m_ej17.sum()),
        "jackpot_records_reconciliation_breakdown": pd.Series(rec_statuses).value_counts().to_dict(),
    }
    return pt, jr


def classify_sources_for_zenodo_core(
    sources_df: pd.DataFrame,
) -> tuple[set[str], dict[str, dict[str, Any]], pd.DataFrame]:
    """Pure, versioned per-source_id Zenodo Core eligibility classifier (runs BEFORE build_draws so
    ZERO excluded donors can EVER enter draw coalescing or field backfilling — fixes R01, R02, R04, R18!).

    Every draw-bearing source_id is classified strictly from `draw_host_rights_audit.json` (fail-closed!).
    Returns (allowed_draw_sids, excluded_draw_sids_meta, annotated_sources_df).
    """
    rights_audit = _load_draw_host_rights_audit()
    audited_entries: dict[str, dict[str, Any]] = {}
    for entry in (rights_audit.get("source_ids") or []):
        if isinstance(entry, dict) and entry.get("source_id"):
            audited_entries[str(entry["source_id"])] = entry

    src = sources_df.copy()
    src["zenodo_core_included"] = True
    src["zenodo_core_disposition"] = "pointer_only_reference"

    allowed_draw_sids: set[str] = set()
    excluded_draw_meta: dict[str, dict[str, Any]] = {}

    for idx, r in src.iterrows():
        sid = str(r["source_id"])
        url = str(r.get("url") or "").strip()
        host = _extract_host(url)
        tier = str(r.get("zenodo_tier") or "")
        lic = str(r.get("license_or_terms") or "")

        entry = audited_entries.get(sid)
        if entry is not None:
            verdict = str(entry.get("audited_classification") or "")
            rationale = str(entry.get("audited_rationale") or "")
            is_gh_excl = any(gh in url.lower() for gh in ZENODO_CORE_EXCLUDED_GH_REPOS)
            if (
                verdict in {"CORE_ELIGIBLE_OFFICIAL", "CORE_ELIGIBLE_OPEN_LICENSE"}
                and host not in ZENODO_CORE_EXCLUDED_HOSTS
                and not is_gh_excl
                and tier not in {"needs_review", "open_cc_by_sa", "open_odbl"}
            ):
                allowed_draw_sids.add(sid)
                src.at[idx, "zenodo_core_included"] = True
                src.at[idx, "zenodo_core_disposition"] = "included_in_zenodo_core_draws"
            else:
                src.at[idx, "zenodo_core_included"] = False
                src.at[idx, "zenodo_core_disposition"] = "excluded_from_zenodo_core_draws_local_recipe_only"
                excluded_draw_meta[sid] = {
                    "source_id": sid,
                    "host": host,
                    "zenodo_tier": tier,
                    "license_or_terms": lic,
                    "reason": rationale or f"Audited excluded ({verdict}, {host}, {tier})",
                    "url": url,
                }
        else:
            # Non-draw reference source (annual report PDF, World Bank API, Wikipedia, etc.)
            if tier in {"needs_review", "open_odbl"} or "open.er-api.com" in host or "mledoze/countries" in url.lower():
                src.at[idx, "zenodo_core_included"] = False
                src.at[idx, "zenodo_core_disposition"] = "excluded_restricted_or_replaced"
            else:
                src.at[idx, "zenodo_core_included"] = True
                src.at[idx, "zenodo_core_disposition"] = "pointer_only_reference"

    return allowed_draw_sids, excluded_draw_meta, src


def filter_for_zenodo_core(
    draws_df: pd.DataFrame,
    sources_df: pd.DataFrame,
    log: dict[str, Any],
    allowed_draw_sids: set[str] | None = None,
    excluded_draw_meta: dict[str, dict[str, Any]] | None = None,
    canada_hf_dropped: int = 0,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Apply strict Zenodo Core legal allowlist (fail-closed) and emit complete exclusion ledger."""
    if allowed_draw_sids is None or excluded_draw_meta is None:
        allowed_draw_sids, excluded_draw_meta, src = classify_sources_for_zenodo_core(sources_df)
    else:
        src = sources_df.copy()

    draw_sid_counts = draws_df["source_id"].value_counts().to_dict() if not draws_df.empty else {}
    has_excluded_in_input = any(int(draw_sid_counts.get(sid, 0)) > 0 for sid in excluded_draw_meta)
    excluded_rows: list[dict[str, Any]] = []
    for sid, meta in excluded_draw_meta.items():
        cnt = int(draw_sid_counts.get(sid, 0)) if has_excluded_in_input else pd.NA
        excluded_rows.append({
            "source_id": sid,
            "host": meta["host"],
            "n_draws_excluded": cnt,
            "count_observability": "observed_in_local_full_build" if has_excluded_in_input else "not_observable_in_core_subset",
            "zenodo_tier": meta["zenodo_tier"],
            "license_or_terms": meta["license_or_terms"],
            "reason": meta["reason"],
            "url": meta["url"],
        })

    # Safety-net check: exclude any draw row whose source_id is not in allowed_draw_sids, OR in the 76 Canada HF restricted rows,
    # OR in the 4,607 ca_ontario_megadice lottonumbers rows, OR any extra_label upstream_feed in CANADA_HF_RESTRICTED_UPSTREAM_FEEDS (C02!)
    def _has_restricted_upstream_feed(el: Any) -> bool:
        s = str(el or "").strip()
        if not s or "upstream_feed" not in s:
            return False
        try:
            obj = json.loads(s)
            if isinstance(obj, dict):
                uf = str(obj.get("upstream_feed") or "").strip().lower()
                return any(bad in uf for bad in CANADA_HF_RESTRICTED_UPSTREAM_FEEDS)
        except Exception:
            pass
        return False

    mask_ca_bad = (
        (
            draws_df["game_id"].isin(CANADA_HF_RESTRICTED_GAMES)
            & (draws_df["draw_date"] >= CANADA_HF_RESTRICTED_DATE_START)
            & (draws_df["draw_date"] <= CANADA_HF_RESTRICTED_DATE_END)
        )
        | (
            (draws_df["game_id"] == CANADA_HF_MEGADICE_GAME)
            & (draws_df["draw_date"] <= CANADA_HF_MEGADICE_LOTTONUMBERS_MAX_DATE)
        )
        | draws_df["extra_label"].map(_has_restricted_upstream_feed)
    )
    core_draws = draws_df[draws_df["source_id"].isin(allowed_draw_sids) & (~mask_ca_bad)].copy().reset_index(drop=True)
    if excluded_rows:
        excl_df = pd.DataFrame(excluded_rows)
        if has_excluded_in_input:
            excl_df = excl_df.sort_values(["n_draws_excluded", "source_id"], ascending=[False, True]).reset_index(drop=True)
        else:
            excl_df = excl_df.sort_values(["source_id"]).reset_index(drop=True)
    else:
        excl_df = pd.DataFrame()
    log["zenodo_core_filter"] = {
        "input_draws_before_core_postcheck": len(draws_df),
        "zenodo_core_draws": len(core_draws),
        "canada_hf_restricted_rows_dropped": int(canada_hf_dropped) + int(mask_ca_bad.sum()),
        "zenodo_core_games": int(core_draws["game_id"].nunique()) if not core_draws.empty else 0,
        "zenodo_core_jurisdictions": int(core_draws["iso2"].nunique()) if not core_draws.empty else 0,
        "excluded_source_ids_catalogued": len(excluded_rows),
        "excluded_source_ids_with_draws_in_input": int((excl_df["n_draws_excluded"].fillna(0) > 0).sum()) if not excl_df.empty else 0,
    }
    return core_draws, src, excl_df
