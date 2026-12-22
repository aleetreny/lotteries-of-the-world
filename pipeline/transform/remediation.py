"""Deterministic, auditable pre-Zenodo curation & remediation layer for Lottery Atlas v1.0.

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
    "JM": "pure_lottery",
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

# Verified restricted / non-redistributable / unverified third-party commercial mirrors excluded from Zenodo Core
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
    "es.wikipedia.org",  # CC BY-SA draw table excluded from strict CC BY 4.0 Core draws unless explicitly separated
}

# Verified CC BY 4.0 / MIT / ISC / Official-Primary hosts allowed in strict Zenodo Core draws
ZENODO_CORE_ALLOWED_OFFICIAL_HOSTS: set[str] = {
    "data.ny.gov",
    "data.ct.gov",
    "www.valottery.com",
    "files.floridalottery.com",
    "www.texaslottery.com",
    "www.masslottery.com",
    "nclottery.com",
    "www.walottery.com",
    "www.calottery.com",
    "www.coloradolottery.com",
    "www.oregonlottery.org",
    "api.oregonlottery.org",
    "www.arizonalottery.com",
    "www.illinoislottery.com",
    "www.michiganlottery.com",
    "api.michiganlottery.com",
    "www.ohiolottery.com",
    "api-solutions.ohiolottery.com",
    "www.mnlottery.com",
    "www.wilottery.com",
    "wilottery.com",
    "www.molottery.com",
    "www.hoosierlottery.com",
    "www.ialottery.com",
    "www.kslottery.com",
    "www.nelottery.com",
    "lottery.sd.gov",
    "www.lottery.ok.gov",
    "www.idaholottery.com",
    "www.montanalottery.com",
    "www.nmlottery.com",
    "nmlotterydynamic.sks.com",
    "www.wyolotto.com",
    "prod.game-data.gambytservices.com",
    "www.ctlottery.org",
    "www.palottery.pa.gov",
    "www.palottery.state.pa.us",
    "www.njlottery.com",
    "www.mdlottery.com",
    "www.delottery.com",
    "www.dclottery.com",
    "www.rilot.com",
    "www.nhlottery.com",
    "www.mainelottery.com",
    "vtlottery.com",
    "www.galottery.com",
    "www.sceducationlottery.com",
    "www.tnlottery.com",
    "www.kylottery.com",
    "www.louisianalottery.com",
    "louisianalottery.com",
    "www.myarkansaslottery.com",
    "www.mslotteryhome.com",
    "www.mslottery.com",
    "mslottery.com",
    "dclottery.com",
    "gas-v2.p1.awc.lotteryservices.net",  # Official Georgia Lottery v2 API
    "ris.p1.awc.lotteryservices.net",  # Official Rhode Island Lottery v2 API
    "www.wvlottery.com",
    "www.powerball.com",
    "www.lottoamerica.com",
    "wordpresswebapi.azurewebsites.net",  # Official PR Dept. of Treasury
    "www.loterianacional.gob.mx",
    "www.datos.gov.co",
    "www.baloto.com",
    "www.brightstarlottery.it",
    "www.veikkaus.fi",
    "www.sto.api.fdj.fr",
    "bet.szerencsejatek.hu",
    "www.lotto-bayern.de",
    "www.westlotto.de",
    "www.juegosonce.es",
    "api.norsk-tipping.no",
    "statics.win2day.at",
    "www.loterija.si",
    "www.swisslos.ch",
    "loto.mk",
    "www.jogossantacasa.pt",
    "lutrijars.com",
    "api.lotterywest.wa.gov.au",
    "www.singaporepools.com.sg",
    "www.dhlottery.co.kr",
    "lotobonheur.ci",
    "www.nla.com.gh",
    "lonato.tg",
    "www.lonase.sn",
    "lottojordan.com",
    "loterianacional.com.ni",
    "www.lnb.gob.sv",
    "prociegosysordos.org.gt",
    "www.mbnet.com.pl",  # Audited CC0 1.0 data grant (https://www.mbnet.com.pl/bazy-losowan)
    "huggingface.co",  # Explicitly verified CC BY 4.0 datasets (12/12 via HF API)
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

    # 1. Add JG (Channel Islands World Bank statistical aggregate) so macro_indicators_ppp has 0 FK orphans (C01)
    if "JG" not in set(df["iso2"]):
        jg_row = {c: None for c in df.columns}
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
    # Remove any open.er-api.com or mledoze/countries URLs from countries.source_urls and replace with open UN M49 + WB + US Treasury provenance
    wb_tax_url = "https://api.worldbank.org/v2/country?format=json&per_page=400"
    un_m49_url = "https://unstats.un.org/unsd/methodology/m49/overview/"
    us_tr_url = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/rates_of_exchange"
    def _clean_country_urls(row: pd.Series) -> str:
        iso = str(row["iso2"])
        parts = [p.strip() for p in str(row.get("source_urls") or "").split("|") if p.strip()]
        kept = [p for p in parts if "open.er-api.com" not in p and "mledoze/countries" not in p]
        if wb_tax_url not in kept and iso != "INTL":
            kept.insert(0, wb_tax_url)
        if un_m49_url not in kept and iso not in ("INTL", "JG", "TW", "XK"):
            kept.insert(1, un_m49_url)
        if iso in replaced_fx and us_tr_url not in kept:
            kept.append(us_tr_url)
        return "|".join(kept)
    df["source_urls"] = df.apply(_clean_country_urls, axis=1)

    # Apply open UN M49 + World Bank CC BY 4.0 taxonomy fields directly (replacing ODbL mledoze/countries, C18)
    tax_rows = (open_data.get("taxonomy_replacement") or {}).get("countries_mapping") or []
    tax_by_iso = {str(r["iso2"]): r for r in tax_rows if r.get("iso2")}
    wb_updated = 0
    for idx, row in df.iterrows():
        iso = str(row["iso2"])
        m = tax_by_iso.get(iso)
        if m:
            if m.get("iso3"):
                df.at[idx, "iso3"] = m["iso3"]
            if m.get("region_un_m49"):
                df.at[idx, "region"] = m["region_un_m49"]
            if m.get("intermediate_region_un_m49") or m.get("subregion_un_m49"):
                df.at[idx, "subregion"] = m.get("intermediate_region_un_m49") or m.get("subregion_un_m49")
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

    # 1. Add gb_nsandi operator for gb_premium_bonds benchmark (eliminates validator FK exemption, C01)
    if "gb_nsandi" not in set(ops["operator_id"]):
        ns_row = {c: None for c in ops.columns}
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
            "website_url": "https://www.nsandi.com/products/premium-bonds",
            "beneficiary_causes": "uk_government_debt_financing",
            "source_urls": "https://www.nsandi.com/products/premium-bonds",
            "notes": "HM Treasury executive agency operating UK Premium Bonds (1956-) and ERNIE 1-5 hardware/quantum RNG benchmark.",
            "is_aggregate_entity": False,
        })
        ops = pd.concat([ops, pd.DataFrame([ns_row])], ignore_index=True)

    # 2. vn_xo_so_kien_thiet IS Vietnam's primary lottery operator (>90% of market); do NOT drop as aggregate (M2)
    ops.loc[ops["operator_id"] == "vn_xo_so_kien_thiet", "is_aggregate_entity"] = False
    fin.loc[fin["operator_id"] == "vn_xo_so_kien_thiet", "is_aggregate_entity"] = False

    # 3. Fix HKJC 2024 & 2025: stored total wagering (football+racing+Mark Six = HK$305B/320B) alongside Mark Six ONLY prizes!
    # Restrict hk_hkjc rows consistently to Mark Six Lottery turnover (HK$8.5B in FY24, HK$8.6B in FY25, matching 2018-2023 & 2026) (m12)
    hk_fixes = {
        2024: (8_500_000_000.0, 7.80, "HKJC FY2023/24 Mark Six Lottery turnover HK$8.5B (out of HK$304.9B total HKJC wagering incl. Football HK$160.3B & Racing HK$136.1B); Mark Six prizes & charity matched on pure-lottery basis."),
        2025: (8_600_000_000.0, 7.80, "HKJC FY2024/25 Mark Six Lottery turnover HK$8.6B (out of HK$320.3B total HKJC wagering incl. Football HK$172.8B & Racing HK$138.85B); Mark Six prizes & charity matched on pure-lottery basis."),
    }
    for fy, (sales_hkd, fx_hk, note_txt) in hk_fixes.items():
        m = (fin["operator_id"] == "hk_hkjc") & (fin["fiscal_year"] == fy)
        if m.any():
            sales_usd = round(sales_hkd / fx_hk, 2)
            fin.loc[m, "gross_sales_local"] = sales_hkd
            fin.loc[m, "gross_sales_usd"] = sales_usd
            p_usd = fin.loc[m, "prizes_paid_usd"].iloc[0]
            if pd.notna(p_usd) and sales_usd > 0:
                fin.loc[m, "payout_ratio_pct"] = round(100.0 * float(p_usd) / sales_usd, 2)
            fin.loc[m, "notes"] = f"[BASIS: GROSS_SALES] {note_txt}"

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

    # 1. Add gb_premium_bonds benchmark to games so draw_hardware_and_rng has 0 FK orphans (C01)
    if "gb_premium_bonds" not in set(games["game_id"]):
        pb_row = {c: None for c in games.columns}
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
        "ie_lotto": {"current_main_pool_n": 45, "jackpot_odds_denominator": 8_145_060},
        "us_az_the_pick": {"current_main_pool_n": 40, "jackpot_odds_denominator": 3_838_380},
        "jm_svl_lotto": {"current_main_pool_n": 38, "jackpot_odds_denominator": 2_760_681},
        "uz_super_lotto": {"current_bonus_pool_b": 20, "bonus_from_same_pool": False},
        "ca_western_extra": {"ticket_space_size": 6_000_000, "jackpot_odds_denominator": 6_000_000},
        "ca_atlantic_tag": {"ticket_space_size": 600_000, "jackpot_odds_denominator": 600_000},
        "pe_gana_diario": {"launch_year": 2004},
        "pe_kabala": {"launch_year": 1997},
        "il_777": {"status": "inactive_or_archive_ended"},
        "no_extra": {"jackpot_odds_denominator": pd.NA},  # Bingo-board 18-of-75 geometry; C(75,18) is NOT the Extra win event (M07)
    }
    for gid, upd in game_updates.items():
        m = games["game_id"] == gid
        if m.any():
            for col, val in upd.items():
                games.loc[m, col] = val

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
        "us_tristate_pick_3_r01": {"effective_from": "1980-11-10"},
        "us_tristate_pick_4_r01": {"effective_from": "1985-09-03"},
        "us_ms_cash_3_r01": {"effective_from": "2020-09-01"},
        "us_fl_cash_pop_r01": {"effective_from": "2022-01-03"},
        # Exact verified PCSO launch dates (replacing rounded 1995-01-01 placeholders)
        "ph_lotto_642_r01": {"effective_from": "1995-03-08"},
        "ph_mega_lotto_645_r01": {"effective_from": "1995-09-18"},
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

    # 5. Remove invented '1995-01-01' start dates where first observed draw is >= 2020-01-01 (Opus C5, 91 regimes!)
    cleared_1995 = 0
    for idx, r in reg.iterrows():
        if str(r.get("effective_from") or "").strip() == "1995-01-01":
            gid = str(r["game_id"])
            min_d, _ = draws_df_dates.get(gid, ("", ""))
            if not min_d or min_d >= "2020-01-01":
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


def remediate_draws(df: pd.DataFrame, log: dict[str, Any]) -> pd.DataFrame:
    """Fix C1/C02/C17 (6,089 phantom draws), C2/C03/C14 (13,039 wrong jackpot_winners + status col),
    C07 (ar_loto_plus_r02 regex truncation), M02 (ch_swiss_lotto overlap), M14 (Lightning Lotto tag),
    M15/M23 (cross-source 1-day dupes + shared_draw_group_id / is_primary_record), m6 (sorted drawn_order)."""
    df = df.copy()
    initial_n = len(df)

    # 1. Remove 6,089 phantom draws (C1 / C02 / C17):
    #    - 204 post-closure za_daily_lotto_plus (>= 2026-06-01)
    #    - 5,885 phantom pre-2017-02-12 us_ga_cash_4 _night rows (Georgia launched 3rd daily draw on 2017-02-12)
    mask_za_dlp_phantom = (df["game_id"] == "za_daily_lotto_plus") & (df["draw_date"] >= "2026-06-01")
    mask_ga_night_phantom = (
        (df["game_id"] == "us_ga_cash_4")
        & (df["draw_id"].str.endswith("_night"))
        & (df["draw_date"] < "2017-02-12")
    )
    mask_fl_cp_prelaunch = (df["game_id"] == "us_fl_cash_pop") & (df["draw_date"] < "2022-01-03")
    n_za_phantom = int(mask_za_dlp_phantom.sum())
    n_ga_phantom = int(mask_ga_night_phantom.sum())
    n_fl_cp_phantom = int(mask_fl_cp_prelaunch.sum())
    df = df[~(mask_za_dlp_phantom | mask_ga_night_phantom | mask_fl_cp_prelaunch)].copy()

    # 2. Remove verified cross-source 1-day UTC/local duplicates (M23):
    #    - za_lotto_plus_2 draw 2641 duplicated on 2026-04-30 (true date 2026-04-29)
    #    - 11 Philippines cross-source 1-day duplicates (same game + identical main_numbers on adjacent days from different sources)
    df = df.sort_values(["game_id", "draw_date", "draw_id"]).reset_index(drop=True)
    m_za_dup = (df["game_id"] == "za_lotto_plus_2") & (df["draw_date"] == "2026-04-30") & (df["draw_number"].astype(str) == "2641")
    n_za_dup = int(m_za_dup.sum())
    df = df[~m_za_dup].copy()

    # Philippines 1-day cross-source deduplication (keep official/PCSO/earlier canonical record)
    ph_games = {"ph_ultra_lotto_658", "ph_grand_lotto_655", "ph_super_lotto_649", "ph_lotto_642"}
    ph_drop_idx = []
    ph_sub = df[df["game_id"].isin(ph_games)].sort_values(["game_id", "main_numbers", "draw_date"])
    prev_key = None
    prev_dt = None
    prev_src = None
    for idx, r in ph_sub.iterrows():
        key = (r["game_id"], r["main_numbers"])
        dt_val = pd.Timestamp(r["draw_date"])
        if key == prev_key and prev_dt is not None and 1 <= (dt_val - prev_dt).days <= 2 and r["source_id"] != prev_src:
            ph_drop_idx.append(idx)
            continue
        prev_key, prev_dt, prev_src = key, dt_val, r["source_id"]
    if ph_drop_idx:
        df = df.drop(index=ph_drop_idx).copy()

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
                if w is not None:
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
                df.at[idx, "jackpot_winners"] = w if w is not None else pd.NA
                if jp is not None:
                    df.at[idx, "jackpot_local"] = jp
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

    # 7. Add explicit jackpot_winners_status column (C2)
    def _w_status(val: Any) -> str:
        if pd.isna(val):
            return "not_reported"
        return "reported_positive" if int(val) > 0 else "reported_zero_rollover"
    df["jackpot_winners_status"] = df["jackpot_winners"].map(_w_status)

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

    # 10. Clear false main_numbers_drawn_order where source only provided sorted lists (m6)
    sorted_only_games = {"lb_loto_libanais", "jp_bingo_5", "co_colorloto", "ng_baba_ijebu_5_90"}
    m_sort_ord = df["game_id"].isin(sorted_only_games) & (df["main_numbers_drawn_order"] == df["main_numbers"])
    n_ord_cleared = int(m_sort_ord.sum())
    df.loc[m_sort_ord, "main_numbers_drawn_order"] = ""

    # 11. Tag ca_western_lightning_lotto sorted-6-balls era (>= 2025-09-30) cleanly (M14)
    m_ll = (df["game_id"] == "ca_western_lightning_lotto") & (df["draw_date"] >= "2025-09-30")
    for idx in df[m_ll].index:
        cur = str(df.at[idx, "extra_label"] or "").strip()
        try:
            obj = json.loads(cur) if cur else {}
        except Exception:
            obj = {}
        obj["upstream_format"] = "sorted_6_balls_bonus_unknown"
        df.at[idx, "extra_label"] = json.dumps(obj, separators=(",", ":"))

    # 12. Tag shared multi-jurisdiction draws with shared_draw_group_id & is_primary_record (M15 / M23 / M06)
    df["shared_draw_group_id"] = ""
    df["is_primary_record"] = True

    shared_rules: list[tuple[str, str, str, str, str]] = [
        # (secondary_game, primary_game, group_prefix, start_date, end_date)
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
        ("kn_lucky_pick", "vi_lucky_pick", "shared_carib_luckypick", "1900-01-01", "9999-12-31"),
    ]
    n_shared_marked = 0
    for sec_g, pri_g, grp_pfx, d0, d1 in shared_rules:
        m_pri = (df["game_id"] == pri_g) & (df["draw_date"] >= d0) & (df["draw_date"] <= d1)
        m_sec = (df["game_id"] == sec_g) & (df["draw_date"] >= d0) & (df["draw_date"] <= d1)
        if not (m_pri.any() and m_sec.any()):
            continue
        pri_keys = set(zip(df.loc[m_pri, "draw_date"], df.loc[m_pri, "main_numbers"], df.loc[m_pri, "ticket_number_str"]))
        # Match only when m_sec is True (avoid evaluating list comprehension across 3M rows!)
        sec_df = df.loc[m_sec, ["draw_date", "main_numbers", "ticket_number_str"]]
        sec_idx = [
            i for i, d, mn, tk in sec_df.itertuples(index=True)
            if (d, mn, tk) in pri_keys
        ]
        if sec_idx:
            df.loc[sec_idx, "shared_draw_group_id"] = grp_pfx + "_" + df.loc[sec_idx, "draw_date"].astype(str)
            df.loc[sec_idx, "is_primary_record"] = False
            n_shared_marked += len(sec_idx)
            # Also tag matching primary rows with shared_draw_group_id (keeping is_primary_record=True)
            sec_keys = set(zip(df.loc[sec_idx, "draw_date"], df.loc[sec_idx, "main_numbers"], df.loc[sec_idx, "ticket_number_str"]))
            pri_df = df.loc[m_pri, ["draw_date", "main_numbers", "ticket_number_str"]]
            pri_idx = [i for i, d, mn, tk in pri_df.itertuples(index=True) if (d, mn, tk) in sec_keys]
            if pri_idx:
                df.loc[pri_idx, "shared_draw_group_id"] = grp_pfx + "_" + df.loc[pri_idx, "draw_date"].astype(str)

    # Also tag Ivory Coast / Nigeria draws that carry Ghana NLA 5/90 weekday results (M12/M15/M23)
    gh_mask = df["iso2"] == "GH"
    if gh_mask.any():
        gh_keys = set(zip(df.loc[gh_mask, "draw_date"], df.loc[gh_mask, "main_numbers"]))
        for ext_iso in ("CI", "NG"):
            em = (df["iso2"] == ext_iso) & (df["main_numbers"] != "")
            if not em.any():
                continue
            esub = df.loc[em, ["draw_date", "main_numbers"]]
            hit_idx = [i for i, d, mn in esub.itertuples(index=True) if (d, mn) in gh_keys]
            if hit_idx:
                df.loc[hit_idx, "shared_draw_group_id"] = "shared_gh_west_africa_" + df.loc[hit_idx, "draw_date"].astype(str)
                df.loc[hit_idx, "is_primary_record"] = False
                n_shared_marked += len(hit_idx)

    log["remediated_draws"] = {
        "initial_rows": initial_n,
        "final_rows": len(df),
        "za_daily_lotto_plus_phantom_deleted": n_za_phantom,
        "us_ga_cash_4_night_phantom_deleted": n_ga_phantom,
        "za_lotto_plus_2_dup_deleted": n_za_dup,
        "ph_cross_source_dups_deleted": len(ph_drop_idx),
        "eu_eurojackpot_veikkaus_winners_reloaded": ej_updated,
        "br_dupla_sena_s2_winners_reloaded": ds_updated,
        "tr_sayisal_yok_zeros_nulled": tr_nulled,
        "placeholder_zero_windows_nulled": ph_zeros_nulled,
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

        # 1b. Explicitly audited CC0 host (www.mbnet.com.pl — verified live on /bazy-losowan)
        if host in {"www.mbnet.com.pl", "mbnet.com.pl"}:
            df.at[idx, "license_or_terms"] = "CC0 1.0 Public Domain Dedication (verified on https://www.mbnet.com.pl/bazy-losowan)"
            df.at[idx, "zenodo_tier"] = "open_public_domain"
            n_reclass += 1
            continue

        # 1c. Explicitly audited excluded commercial/scraped/unlicensed hosts caught by Wave-5 rights audit
        if host in {"resultadosloteriascol.com", "www.resultadosloteriascol.com", "loteriadela1.com", "www.loteriadela1.com", "loteriascaixa-api.herokuapp.com"}:
            df.at[idx, "license_or_terms"] = f"{lic} [Audited Wave-5: terms prohibit scraping/reproduction or missing LICENSE file; excluded from Zenodo Core]"
            df.at[idx, "zenodo_tier"] = "needs_review"
            n_reclass += 1
            continue
        if "husseinelsaadii/scrap-loto-libanais-data" in url.lower():
            df.at[idx, "license_or_terms"] = "MIT code-only (LICENSE explicitly excludes Loto Libanais draw data files; excluded from Zenodo Core)"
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

        # 4. Third-party commercial/fan draw mirrors without explicit open license -> tag clearly
        if host in ZENODO_CORE_EXCLUDED_HOSTS and tier not in {"needs_review", "open_cc_by_sa"}:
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

    # 4. Harmonize scope_flag across macro_shock_longitudinal_panel & state_fiscal_capture where appropriate (M3)
    mp = macro_panel_df.copy()
    sf = state_fiscal_df.copy()
    # Keep explicit ggr_only_basis in state_fiscal_capture, and harmonize pure_lottery vs blended_casino_sports
    # Note: for macro_shock_longitudinal_panel, preserve HK Mark Six as pure_lottery and mark US/CA/PL/NL/NO/HU/AT/CH/DK/FI/SE/GR/SG/AR consistently
    for idx, r in mp.iterrows():
        iso = str(r["iso2"])
        if iso in UNIFIED_COUNTRY_SCOPE and str(r.get("scope_flag") or "") != "ggr_only_basis":
            # Only align country-level scope when not explicitly a single pure-lottery sub-series (like HK Mark Six or FR FDJ lottery)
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
    }
    return med, unc, gp, mp, sf


def filter_for_zenodo_core(
    draws_df: pd.DataFrame, sources_df: pd.DataFrame, log: dict[str, Any]
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Apply strict Zenodo Core v1.0.0 legal allowlist to `draws` (CC BY 4.0 data + official primary/open-license sources only).

    Returns (core_draws, core_sources_manifest_annotated, exclusion_ledger_df).
    """
    rights_audit = _load_draw_host_rights_audit()
    audited_sids: dict[str, str] = {}
    audited_reasons: dict[str, str] = {}
    for entry in (rights_audit.get("source_ids") or []):
        if isinstance(entry, dict) and entry.get("source_id"):
            audited_sids[str(entry["source_id"])] = str(entry.get("audited_classification") or "")
            audited_reasons[str(entry["source_id"])] = str(entry.get("audited_rationale") or "")

    src = sources_df.copy()
    src["zenodo_core_included"] = True
    src["zenodo_core_disposition"] = "metadata_pointer_only"

    allowed_draw_sids: set[str] = set()
    excluded_rows: list[dict[str, Any]] = []

    draw_sid_counts = draws_df["source_id"].value_counts().to_dict()
    for idx, r in src.iterrows():
        sid = str(r["source_id"])
        url = str(r.get("url") or "").strip()
        host = _extract_host(url)
        tier = str(r.get("zenodo_tier") or "")
        lic = str(r.get("license_or_terms") or "")
        lic_up = lic.upper()
        n_draws_sid = int(draw_sid_counts.get(sid, 0))

        # Non-draw reference sources (annual reports, WB API, Wikipedia, etc.) are pointer-only in manifest
        if n_draws_sid == 0:
            if tier in {"needs_review", "open_odbl"}:
                src.at[idx, "zenodo_core_included"] = False
                src.at[idx, "zenodo_core_disposition"] = "excluded_restricted_or_replaced"
            else:
                src.at[idx, "zenodo_core_included"] = True
                src.at[idx, "zenodo_core_disposition"] = "pointer_only_reference"
            continue

        # Draw-bearing sources: strict allowlist!
        verdict = audited_sids.get(sid)
        is_allowed = False
        reason = ""
        if verdict in {"CORE_ELIGIBLE_OFFICIAL", "CORE_ELIGIBLE_OPEN_LICENSE"}:
            is_allowed = True
            reason = f"{verdict}: {audited_reasons.get(sid, '')}".strip(": ")
        elif verdict == "EXCLUDE_RESTRICTED_OR_UNVERIFIED":
            is_allowed = False
            reason = f"Audited excluded: {audited_reasons.get(sid, 'restricted/unverified mirror')}"
        elif host in ZENODO_CORE_EXCLUDED_HOSTS or tier in {"needs_review", "open_cc_by_sa", "open_odbl"}:
            is_allowed = False
            reason = f"Excluded host/tier ({host}, {tier})"
        elif host in ZENODO_CORE_ALLOWED_OFFICIAL_HOSTS:
            is_allowed = True
            reason = f"Official operator / open portal ({host})"
        elif host == "raw.githubusercontent.com":
            # Only allow GitHub repos with explicit verified permissive license (CC BY 4.0, MIT, ISC, BSD, CC0) — NEVER GPL-3.0 or unspecified!
            if any(k in lic_up for k in ("CC BY 4.0", "CC-BY-4.0", "CC0", "MIT LICENSE", "MIT", "ISC", "BSD")) and "GPL" not in lic_up:
                is_allowed = True
                reason = f"Verified permissive open GitHub repo ({lic[:40]})"
            else:
                is_allowed = False
                reason = f"GitHub repo lacks verified CC BY/MIT/ISC license ({lic[:50]})"
        elif tier in {"open_public_domain", "open_cc"} and "BY-SA" not in lic_up and "GPL" not in lic_up:
            is_allowed = True
            reason = f"Explicit open license ({tier})"
        else:
            is_allowed = False
            reason = f"Unverified third-party source ({host})"

        if is_allowed:
            allowed_draw_sids.add(sid)
            src.at[idx, "zenodo_core_included"] = True
            src.at[idx, "zenodo_core_disposition"] = "included_in_zenodo_core_draws"
        else:
            src.at[idx, "zenodo_core_included"] = False
            src.at[idx, "zenodo_core_disposition"] = "excluded_from_zenodo_core_draws_local_recipe_only"
            excluded_rows.append({
                "source_id": sid,
                "host": host,
                "n_draws_excluded": n_draws_sid,
                "zenodo_tier": tier,
                "license_or_terms": lic,
                "reason": reason,
                "url": url,
            })

    core_draws = draws_df[draws_df["source_id"].isin(allowed_draw_sids)].copy().reset_index(drop=True)
    excl_df = pd.DataFrame(excluded_rows).sort_values("n_draws_excluded", ascending=False).reset_index(drop=True) if excluded_rows else pd.DataFrame()
    log["zenodo_core_filter"] = {
        "local_full_draws": len(draws_df),
        "zenodo_core_draws": len(core_draws),
        "excluded_draws": len(draws_df) - len(core_draws),
        "zenodo_core_games": int(core_draws["game_id"].nunique()) if not core_draws.empty else 0,
        "zenodo_core_jurisdictions": int(core_draws["iso2"].nunique()) if not core_draws.empty else 0,
        "excluded_source_ids": len(excluded_rows),
    }
    return core_draws, src, excl_df
