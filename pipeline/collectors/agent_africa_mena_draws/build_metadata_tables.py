"""Build verified relational metadata tables for Agent 6 (agent_africa_mena_draws).

Emits staged CSVs into data/staged/agent_africa_mena_draws/:
- countries.csv (comprehensive Africa, MENA, Eastern Europe, Eurasia & Global Prohibition audit)
- operators.csv
- operator_financials.csv
- games.csv
- game_rule_regimes.csv
- historical_timeline.csv
- sources_manifest.csv
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import (
    DATA_RAW,
    DATA_STAGED,
    build_source_entry,
    write_staged_table,
)

AGENT_SLUG = "agent_africa_mena_draws"
RAW_DIR = DATA_RAW / AGENT_SLUG
STAGED_DIR = DATA_STAGED / AGENT_SLUG


def build_countries() -> list[dict[str, Any]]:
    """Verified Africa, MENA, Eastern Europe, Central Asia & Global Prohibition audit.

    Only populates verified legal, institutional, tax, and cultural columns.
    Macro columns (gdp_usd, population, fx_local_per_usd, etc.) are intentionally
    left None to avoid colliding with dedicated World Bank macro collectors.
    """
    rows: list[dict[str, Any]] = []

    def add(
        iso2: str,
        iso3: str,
        en: str,
        es: str,
        region: str,
        subregion: str,
        curr: str,
        has_lotto: str,
        legal: str,
        first_yr: int | None,
        mod_yr: int | None,
        monopoly: str,
        tax_type: str,
        tax_top: float | None,
        tax_thresh: float | None,
        tax_notes: str,
        culture: str,
        event: str,
        grade: str,
        urls: str,
    ) -> None:
        rows.append(
            {
                "iso2": iso2,
                "iso3": iso3,
                "country_name_en": en,
                "country_name_es": es,
                "region": region,
                "subregion": subregion,
                "currency_code": curr,
                "has_national_lottery": has_lotto,
                "legal_status_summary": legal,
                "first_recorded_lottery_year": first_yr,
                "modern_national_lottery_year": mod_yr,
                "state_monopoly_model": monopoly,
                "tax_regime_type": tax_type,
                "tax_rate_top_pct": tax_top,
                "tax_exempt_threshold_local": tax_thresh,
                "tax_notes": tax_notes,
                "gdp_usd": None,
                "gdp_per_capita_usd": None,
                "population": None,
                "macro_year": None,
                "fx_local_per_usd": None,
                "fx_year": None,
                "cultural_tradition_summary": culture,
                "notable_annual_event": event,
                "confidence_grade": grade,
                "source_urls": urls,
            }
        )

    # =========================================================================
    # PART 1: AFRICA (ALL 54 SOVEREIGN STATES)
    # =========================================================================
    add("ZA", "ZAF", "South Africa", "Sudáfrica", "Africa", "Southern Africa", "ZAR", "yes",
        "National Lottery legalized under Lotteries Act 57 of 1997; regulated by National Lotteries Commission (NLC). Operated by Uthingo (2000–2007), Gidani (2007–2015), Ithuba (2015–2026), and Sizekhaya Holdings (from June 1, 2026).",
        2000, 2000, "single_concession", "tax_free", 0.0, None,
        "Lottery winnings are tax-free windfalls under SARS rules (exempt from income tax and CGT); gifts over R100,000/yr trigger 20% donations tax.",
        "Major national pastime funding the National Lottery Distribution Trust Fund (NLDTF) for charities (47%), sport (28%), and arts/heritage. Famous for the Dec 1, 2020 PowerBall 5-6-7-8-9+10 draw with 20 winners.",
        "PowerBall & Lotto Rollover Superdraws", "A",
        "https://www.nlcsa.org.za|https://www.nationallottery.co.za|https://www.africanlottery.net/download/sa_lotto.csv")

    add("GH", "GHA", "Ghana", "Ghana", "Africa", "Western Africa", "GHS", "yes",
        "State lottery monopoly established under the 1958 Lotteries Act and modernized under the National Lotto Act 722 (2006), operated by the National Lottery Authority (NLA) alongside licensed private lotto operators and KGL digital 5/90 partnership.",
        1958, 1958, "state_agency", "tax_free", 0.0, None,
        "A 10% withholding tax on betting/lottery winnings introduced in 2023 was subsequently abolished by the government, restoring tax-free payouts to players.",
        "Pioneer of the iconic West African 5/90 draw format (Monday Special, Lucky Tuesday, Midweek, Fortune Thursday, Friday Bonanza, National Weekly Lotto) with vibrant street-kiosk forecasting culture.",
        "National Weekly Lotto (Saturday 5/90)", "A",
        "https://www.nla.com.gh|https://www.nla.com.gh/api/public/winning/past")

    add("NG", "NGA", "Nigeria", "Nigeria", "Africa", "Western Africa", "NGN", "yes",
        "Federally regulated under the National Lottery Act (2005) by the National Lottery Regulatory Commission (NLRC) alongside state gaming boards (e.g., Lagos State Lotteries and Gaming Authority); multi-operator licensed market dominated by Premier Lotto ('Baba Ijebu') and Green Lotto.",
        2001, 2005, "multi_operator_licensed", "unknown", None, None,
        "Operators pay statutory contributions to the National Lottery Trust Fund and state taxes; player-level withholding varies across state/federal frameworks.",
        "Massive West African 5/90 street lottery ecosystem led by 'Baba Ijebu' (Premier Lotto), running multiple themed daily draws (People, Diamond, Metro, Bingo, etc.) across urban markets.",
        "Baba Ijebu 5/90 Daily Draws", "B",
        "https://nlrc-gov.ng|https://premierlottong.com")

    add("CI", "CIV", "Côte d'Ivoire", "Costa de Marfil", "Africa", "Western Africa", "XOF", "yes",
        "State monopoly established March 20, 1970 (Law 70-208), operated by LONACI (Loterie Nationale de Côte d'Ivoire), an ALA & WLA member.",
        1970, 1970, "state_owned_corp", "unknown", None, None,
        "Proceeds taxed at operator level and channeled via Fondation LONACI to social infrastructure (schools, clinics).",
        "One of Africa's largest lottery markets by turnover (over XOF 561B / ~$930M in 2024), centered on Loto Bonheur 5/90 draws and pari-mutuel racing.",
        "Loto Bonheur 5/90", "A",
        "https://www.lonaci.ci|https://www.africanlotteries.com")

    add("SN", "SEN", "Senegal", "Senegal", "Africa", "Western Africa", "XOF", "yes",
        "State monopoly created July 29, 1966, operated by LONASE (Loterie Nationale Sénégalaise), an ALA & WLA member.",
        1966, 1966, "state_owned_corp", "unknown", None, None,
        "Operator remits state levies and social contributions; mobile-money wagering (Wave/Orange Money) expanded rapidly since 2022.",
        "Long-standing West African state lottery tradition blending PMU horse racing, 5/90 lotto, and digital sports pools.",
        "LONASE Loto 5/90 & PMU", "A",
        "https://www.lonase.sn|https://www.africanlotteries.com")

    add("MA", "MAR", "Morocco", "Marruecos", "Africa", "Northern Africa", "MAD", "yes",
        "State-regulated dual monopoly: Loterie Nationale (SGLN, established under Law 23-71 of 1971, first draw 1972, operated under concession by Sisal Maroc) for draw/instant lotteries, and MDJS (est. 1962) for sports betting.",
        1972, 1972, "single_concession", "mixed", 30.0, None,
        "Foreign-source online gambling winnings face a 30% withholding tax (scheduled to step down to 20% by 2031); domestic state lottery operations follow separate local fiscal treatment.",
        "North Africa's most established draw lottery market; Loto 6/49 and Keno fund social/charitable causes while MDJS transfers 100% of net profits (MAD 791M in 2024) to the National Fund for Sports Development (FNDS).",
        "Loto 6/49", "A",
        "https://www.loterie.ma|https://www.mdjs.ma")

    add("MU", "MUS", "Mauritius", "Mauricio", "Africa", "Eastern Africa", "MUR", "yes",
        "National Lottery licensed under the Gambling Regulatory Authority (GRA) Act 2007 and operated exclusively by publicly listed Lottotech Ltd since November 7, 2009.",
        2009, 2009, "single_concession", "threshold_withholding", 10.0, 100000.0,
        "10% withholding tax on lottery payouts exceeding MUR 100,000 under the Income Tax Act (MRA); prizes up to MUR 100,000 are exempt.",
        "Exceptionally transparent publicly traded lottery operator (SEM-listed) channeling ~MUR 681M–715M/yr into the Government Consolidated Fund plus unclaimed prizes to the National Solidarity Fund.",
        "Loto 6/40 & Loto Plus", "A",
        "https://www.lottotech.mu|https://www.mra.mu")

    add("ET", "ETH", "Ethiopia", "Etiopía", "Africa", "Eastern Africa", "ETB", "yes",
        "Autonomous state agency established September 8, 1961 (Proclamation 183/1961; updated 2007/2009), operated by the National Lottery Administration (NLA) under the Ministry of Finance.",
        1961, 1961, "state_agency", "threshold_withholding", 15.0, 1000.0,
        "Ethiopia's Income Tax Proclamation levies a 15% withholding tax on games of chance/lottery winnings above statutory small-prize thresholds.",
        "One of Africa's oldest continuous state lotteries, famed for traditional paper ticket draws (Medebegna, Tombola) and seasonal holiday lotteries.",
        "Ethiopian New Year (Enkutatash) Special Lottery", "B",
        "https://en.wikipedia.org/wiki/National_Lottery_Administration_(Ethiopia)")

    add("KE", "KEN", "Kenya", "Kenia", "Africa", "Eastern Africa", "KES", "yes",
        "Legalized and restructured under the National Lottery Act (No. 20 of 2023), establishing the National Lottery Board (NLB) to procure an official National Lottery operator; historically served by Kenya Charity Sweepstake (est. 1966) and licensed commercial lottos.",
        1966, 2023, "single_concession", "flat_withholding", 20.0, None,
        "Kenya applies a 20% withholding tax on betting/gaming/lottery winnings under Finance Act provisions.",
        "Mobile-first East African gaming market integrating M-Pesa micro-stakes with charitable sweepstakes and the 2023 statutory National Lottery.",
        "Kenya Charity Sweepstake & National Lottery", "B",
        "https://www.sigma.world|https://www.capitalfm.africa")

    add("BJ", "BEN", "Benin", "Benín", "Africa", "Western Africa", "XOF", "yes",
        "State monopoly established March 23, 1967, operated by Loterie Nationale du Bénin (LNB), an ALA & WLA member; partially listed on BRVM in 2024.",
        1967, 1967, "state_owned_corp", "unknown", None, None,
        "Operator remits taxes and social infrastructure contributions directly to the state.",
        "Flagship Francophone West African 5/90 lottery ('Loto 5/90') and PMU network; LNB motto 'Les lots aux gagnants, les bénéfices à la Nation'.",
        "Loto 5/90 Bénin", "B",
        "https://www.lnb.bj|https://www.africanlotteries.com")

    add("BF", "BFA", "Burkina Faso", "Burkina Faso", "Africa", "Western Africa", "XOF", "yes",
        "State monopoly established May 10, 1967 (originally LONAVO), operated by Loterie Nationale Burkinabè (LONAB), an ALA & WLA member.",
        1967, 1967, "state_owned_corp", "unknown", None, None,
        "Proceeds fund national socio-economic projects under the Ministry of Finance.",
        "Major cultural and sports sponsor ('Les lots aux heureux gagnants, les bénéfices au Faso') offering PMU'B, instants, and lotto.",
        "Tranche Commune Entente (regional WAEMU draw)", "B",
        "https://www.lonab.bf|https://www.africanlotteries.com")

    add("TG", "TGO", "Togo", "Togo", "Africa", "Western Africa", "XOF", "yes",
        "State monopoly established July 4, 1966, operated by Loterie Nationale Togolaise (LONATO), an ALA & WLA member.",
        1966, 1966, "state_owned_corp", "unknown", None, None,
        "Operator contributes net revenues to national development programs and participates in the Conseil de l'Entente regional draw.",
        "Pioneer of 5/90 lotto in Francophone Togo (Loto Benz, Loto Diamant, Loto Kadoo) alongside WAEMU's Tranche Commune Entente.",
        "Loto Benz 5/90 & Tranche Commune Entente", "B",
        "https://www.lonato.tg|https://www.africanlotteries.com")

    add("NE", "NER", "Niger", "Níger", "Africa", "Western Africa", "XOF", "yes",
        "State-owned operator Loterie Nationale du Niger (LONANI, restructured 2015; successor to historic state lottery), ALA member.",
        1966, 2015, "state_owned_corp", "unknown", None, None,
        "State-controlled proceeds directed to treasury and public welfare.",
        "Participates in the Conseil de l'Entente regional lottery (Tranche Commune Entente) alongside Benin, Burkina Faso, Côte d'Ivoire, and Togo.",
        "Tranche Commune Entente", "B",
        "https://www.africanlotteries.com")

    add("ML", "MLI", "Mali", "Malí", "Africa", "Western Africa", "XOF", "yes",
        "State-majority mixed enterprise PMU-Mali created August 1994 (operations began Sept 1, 1994), an ALA member operating pari-mutuel pools and lottery games.",
        1994, 1994, "state_owned_corp", "unknown", None, None,
        "Operator remits fiscal levies and social welfare funding to the Malian state.",
        "Widely played across urban Mali via PMU horse-race betting kiosks and state-authorized lottery draws.",
        "PMU-Mali & Loto", "B",
        "https://www.africanlotteries.com")

    add("CM", "CMR", "Cameroon", "Camerún", "Africa", "Middle Africa", "XAF", "yes",
        "Regulated under national gaming legislation overseen by the Ministry of Territorial Administration; PMUC (est. 1994) and licensed lottery/betting operators run nationwide draws.",
        1994, 1994, "multi_operator_licensed", "unknown", None, None,
        "Gaming taxes collected at operator level under Finance Law provisions.",
        "Strong pari-mutuel and draw-game kiosk culture across Douala and Yaoundé led by PMUC and licensed lotteries.",
        "PMUC Quinté+ & Loto", "B",
        "https://www.altenar.com")

    add("TN", "TUN", "Tunisia", "Túnez", "Africa", "Northern Africa", "TND", "yes",
        "General private gambling is prohibited, but state-supervised sports pools and promotional lotteries operate under Promosport (Ministry of Youth and Sports / Ministry of Finance oversight).",
        1984, 1984, "state_agency", "unknown", None, None,
        "Proceeds from Promosport finance national sports infrastructure and youth programs.",
        "Promosport football pools serve as Tunisia's primary legal state-backed chance game for domestic citizens.",
        "Promosport Weekly Pools", "B",
        "https://www.altenar.com")

    add("DZ", "DZA", "Algeria", "Argelia", "Africa", "Northern Africa", "DZD", "yes",
        "Private commercial gambling is strictly prohibited, while limited state-monopoly sports pools (Pari Sportif Algérien — PSA) and state horse-racing pools (SCHPM) operate under Ministry of Youth and Sports oversight.",
        1967, 1967, "state_agency", "unknown", None, None,
        "State monopoly pools fund youth and sports programs.",
        "Tightly restricted Maghreb model where only state sports pools and pari-mutuel racing are permitted.",
        "Pari Sportif Algérien", "B",
        "https://www.casinoregulators.africa")

    add("UG", "UGA", "Uganda", "Uganda", "Africa", "Eastern Africa", "UGX", "yes",
        "Regulated by the National Lotteries and Gaming Regulatory Board (NLGRB). Ithuba Uganda launched the official Uganda National Lottery on June 1, 2024 (Lotto, PowerBall, Daily Lotto) under a 10-year license before exiting July 1, 2026, with NLGRB managing transition.",
        2024, 2024, "single_concession", "flat_withholding", 15.0, None,
        "Uganda levies a 15% withholding tax on gaming/lottery winnings.",
        "Introduced South African-style Lotto, PowerBall, and Daily Lotto mechanics to East Africa in 2024.",
        "Uganda National Lottery PowerBall & Lotto", "A",
        "https://www.world-lotteries.org|https://focusgn.com")

    add("TZ", "TZA", "Tanzania", "Tanzania", "Africa", "Eastern Africa", "TZS", "yes",
        "Regulated by the Gaming Board of Tanzania (GBT); 8-year National Lottery license awarded in 2024 to Ithuba Tanzania (in partnership with SF Group), relaunching national draw operations in 2025–2026.",
        1974, 2024, "single_concession", "flat_withholding", 15.0, None,
        "Gaming Act levies withholding tax on gaming/lottery winnings (10%–15% depending on game category).",
        "Modernizing national draw lottery infrastructure backed by TZS 50 billion investment commitment.",
        "Tanzania National Lottery", "A",
        "https://ithubatanzania.co.tz|https://focusgn.com")

    add("RW", "RWA", "Rwanda", "Ruanda", "Africa", "Eastern Africa", "RWF", "yes",
        "Regulated under Law No. 58/2011; Inzozi Lotto (Carousel Ltd / RTN) operated Rwanda's national lottery from 2021 to support sports development before license revocation and regulatory restructuring.",
        2021, 2021, "single_concession", "flat_withholding", 15.0, None,
        "Rwanda applies a 15% withholding tax on gambling/lottery winnings.",
        "Proceeds from Inzozi Lotto were dedicated to national sports development and youth athletics.",
        "Inzozi Lotto", "B",
        "https://www.newtimes.co.rw")

    add("ZM", "ZMB", "Zambia", "Zambia", "Africa", "Eastern Africa", "ZMW", "yes",
        "Legal and regulated under the Lotteries Act and Betting Control Act; Zambia State Lotteries historically operated state draws alongside modern licensed lottery operators.",
        1972, 1972, "multi_operator_licensed", "unknown", None, None,
        "Gaming operators are taxed under Zambia Revenue Authority gaming provisions.",
        "Long history of state-sanctioned Pick-a-Lot draws dating to the 1970s.",
        "Pick-a-Lot", "B",
        "https://www.altenar.com")

    add("ZW", "ZWE", "Zimbabwe", "Zimbabue", "Africa", "Eastern Africa", "ZWG", "yes",
        "Legal and regulated under the Lotteries and Gaming Act overseen by the Lotteries and Gaming Board; Zimbabwe State Lotteries trace back to 1935.",
        1935, 1935, "state_agency", "unknown", None, None,
        "Proceeds historically earmarked for charitable and social welfare funds.",
        "One of Southern Africa's earliest colonial-era state lotteries (1935 Southern Rhodesia State Lottery).",
        "Zimbabwe State Lottery", "B",
        "https://www.altenar.com")

    add("NA", "NAM", "Namibia", "Namibia", "Africa", "Southern Africa", "NAD", "yes",
        "Regulated under the Lotteries Act (2017) and Gaming and Entertainment Control Act overseen by the Lotteries Board of Namibia / Namibian Gaming Board.",
        2017, 2017, "single_concession", "unknown", None, None,
        "Statutory lottery revenues allocated to the State Lottery Trust Fund for social causes.",
        "Developing modern national lottery framework modeled on Southern African regulatory standards.",
        "Namibia State Lottery", "B",
        "https://www.gamebridge.io")

    add("BW", "BWA", "Botswana", "Botswana", "Africa", "Southern Africa", "BWP", "yes",
        "Authorized under the Gambling Act (2012) overseen by the Gambling Authority of Botswana; national lottery licensing process (initially naming Ithuba Botswana preferred bidder in 2021) underwent cancellation and re-tendering to fund sports and arts.",
        2012, None, "single_concession", "unknown", None, None,
        "Gambling Act mandates proceeds to the National Lottery Distribution Trust Fund.",
        "Active regulatory drive to establish Botswana's first national lottery for sports and cultural funding.",
        "Botswana National Lottery (in procurement)", "B",
        "https://focusgn.com|https://sigma.world")

    add("MZ", "MOZ", "Mozambique", "Mozambique", "Africa", "Eastern Africa", "MZN", "yes",
        "Legal and regulated by Inspecção-Geral de Jogos (IGJ); national lottery draws (Totoloto / Mega Jackpot) operate under state concession (SOJOGO).",
        1997, 1997, "single_concession", "unknown", None, None,
        "Regulated concession fees and gaming taxes remitted to IGJ and state treasury.",
        "Lusophone Totoloto tradition adapted from Portugal's Santa Casa format.",
        "Totoloto & Mega Jackpot", "B",
        "https://www.casinoregulators.africa|https://www.lotteryextreme.com/mozambique/mega-jackpot/results")

    add("AO", "AGO", "Angola", "Angola", "Africa", "Middle Africa", "AOA", "yes",
        "Regulated by Instituto de Supervisão de Jogos (ISJ) under Law No. 17/24; Lotaria Nacional operates authorized national draw and instant lottery games.",
        1994, 2024, "single_concession", "unknown", None, None,
        "Supervised by ISJ under modernized 2024 gaming tax law.",
        "Rapidly modernizing Lusophone national lottery with retail and mobile distribution.",
        "Lotaria Nacional de Angola", "B",
        "https://www.casinoregulators.africa|https://www.octa88.africa")

    add("MW", "MWI", "Malawi", "Malaui", "Africa", "Eastern Africa", "MWK", "yes",
        "Legal and regulated by the Malawi Gaming and Lotteries Authority (MAGLA) under the Gaming and Lotteries Act.",
        1996, 2022, "multi_operator_licensed", "unknown", None, None,
        "MAGLA collects licensing fees and gaming levies.",
        "Regulated national lottery and betting framework consolidated under MAGLA.",
        "Malawi National Lottery", "B",
        "https://www.gamebridge.io")

    add("GN", "GIN", "Guinea", "Guinea", "Africa", "Western Africa", "GNF", "yes",
        "State-owned Loterie Nationale de Guinée (LONAGUI), founded 2000, ALA member operating nationwide lottery and betting games.",
        2000, 2000, "state_owned_corp", "unknown", None, None,
        "State enterprise contributing revenues to national development.",
        "Francophone West African lottery operator under ALA standards.",
        "LONAGUI Loto", "B",
        "https://www.bookiessite.com|https://www.africanlotteries.com")

    add("CG", "COG", "Republic of the Congo", "República del Congo", "Africa", "Middle Africa", "XAF", "yes",
        "State-controlled La Congolaise de Gestion et de Loterie (COGELO), operating since October 12, 1991, ALA member.",
        1991, 1991, "state_owned_corp", "unknown", None, None,
        "State lottery revenues remitted to treasury and social funds.",
        "Central African ALA member running PMU and lottery draws across Brazzaville and Pointe-Noire.",
        "COGELO Loto & PMU", "B",
        "https://gouv.cg|https://www.africanlotteries.com")

    add("CD", "COD", "Democratic Republic of the Congo", "República Democrática del Congo", "Africa", "Middle Africa", "CDF", "yes",
        "Société Nationale de Loterie (SONAL) established by ordinance on July 4, 1984 as state lottery operator, ALA member.",
        1984, 1984, "state_owned_corp", "unknown", None, None,
        "State-supervised public enterprise.",
        "Historic Central African state lottery operating alongside licensed commercial operators in Kinshasa.",
        "SONAL Loto", "B",
        "https://igamingbusiness.com|https://www.africanlotteries.com")

    add("MG", "MDG", "Madagascar", "Madagascar", "Africa", "Eastern Africa", "MGA", "yes",
        "Legal and regulated; national lottery operations and licensed draw/betting operators operate under Ministry of Finance oversight.",
        1995, 1995, "single_concession", "unknown", None, None,
        "Gaming taxes collected by the state.",
        "Combines French-influenced draw games, pari-mutuel pools, and mobile betting.",
        "Loterie Malagasy", "C",
        "https://www.bet261.mg")

    add("CV", "CPV", "Cabo Verde", "Cabo Verde", "Africa", "Western Africa", "CVE", "yes",
        "National lottery games (Totoloto and Joker) operated by the Department of Games of the Red Cross of Cabo Verde (Cruz Vermelha de Cabo Verde) under state authorization.",
        1989, 1989, "other", "unknown", None, None,
        "Proceeds fund humanitarian and social missions of the Red Cross of Cabo Verde.",
        "Distinctive humanitarian-run national Totoloto and Joker broadcast nationally on RTC.",
        "Totoloto Cabo Verde", "B",
        "https://jogoscruzvermelha.cv")

    add("SC", "SYC", "Seychelles", "Seychelles", "Africa", "Eastern Africa", "SCR", "yes",
        "Legal and regulated by the Seychelles Licensing Authority (SLA); commercial national draw lotteries (e.g., Maz Millions) operate under license.",
        2010, 2010, "multi_operator_licensed", "unknown", None, None,
        "Licensed operators pay regulatory and fiscal fees to SLA.",
        "Island-nation lottery and gaming market serving both residents and tourism.",
        "Maz Millions", "B",
        "https://sla.gov.sc")

    add("SL", "SLE", "Sierra Leone", "Sierra Leona", "Africa", "Western Africa", "SLE", "yes",
        "State-backed Sierra Leone State Lottery Company (SLSL) operates alongside licensed West African 5/90 lotto operators.",
        1962, 1962, "state_owned_corp", "unknown", None, None,
        "Operator revenues contribute to public finances.",
        "Part of the West African 5/90 lotto belt closely linked to Ghana and Liberia's daily draw culture.",
        "Sierra Leone 5/90 Lotto", "B",
        "https://sigma.world")

    add("LR", "LBR", "Liberia", "Liberia", "Africa", "Western Africa", "LRD", "yes",
        "Regulated by the National Lottery Authority (NLA) of Liberia, overseeing 5/90 draw lotteries and gaming licenses.",
        1993, 2014, "state_agency", "unknown", None, None,
        "Revenues support national development and welfare programs.",
        "West African 5/90 draw lottery ecosystem overseen by Liberia NLA.",
        "Liberia NLA 5/90 Lotto", "B",
        "https://nla.gov.lr")

    add("GM", "GMB", "Gambia", "Gambia", "Africa", "Western Africa", "GMD", "yes",
        "State-authorized lottery operations exist under government licensing (e.g., historic Gambia National Lottery / Lotto-Bi).",
        1996, 1996, "single_concession", "unknown", None, None,
        "Licensed lottery contributions remitted to state treasury.",
        "Small West African market with periodic state-licensed draw lotteries.",
        "Gambia National Lottery", "C",
        "https://www.casinocity.com")

    add("GA", "GAB", "Gabon", "Gabón", "Africa", "Middle Africa", "XAF", "yes",
        "State-sanctioned pari-mutuel and lottery operations (PMUG, ALA member) operate under Ministry of Economy oversight.",
        1995, 1995, "single_concession", "unknown", None, None,
        "Proceeds taxed at operator level.",
        "Francophone Central African PMU and draw-game operator.",
        "PMUG", "B",
        "https://www.africanlotteries.com")

    add("TD", "TCD", "Chad", "Chad", "Africa", "Middle Africa", "XAF", "yes",
        "State-sanctioned instant lotteries and pari-mutuel games legally authorized under historical decrees and state concessions.",
        1990, 1990, "single_concession", "unknown", None, None,
        "Operator-level fiscal contributions.",
        "Limited Francophone state-concession lottery and PMU presence.",
        "Loterie du Tchad", "C",
        "https://www.bookiessite.com")

    add("CF", "CAF", "Central African Republic", "República Centroafricana", "Africa", "Middle Africa", "XAF", "yes",
        "Legal under domestic law with traditional state lottery oversight (LONACA), though limited modern regulatory infrastructure.",
        1986, 1986, "state_owned_corp", "unknown", None, None,
        "Limited public fiscal disclosure.",
        "Historic Francophone state lottery institution (LONACA).",
        "LONACA", "C",
        "https://igamingtoday.com")

    add("GQ", "GNQ", "Equatorial Guinea", "Guinea Ecuatorial", "Africa", "Middle Africa", "XAF", "none_known",
        "Land-based casinos are legal under strict state oversight; government has explored a formal national lottery framework while cracking down on unlicensed betting shops.",
        None, None, "other", "unknown", None, None,
        "No active verified national draw lottery archive.",
        "Gaming concentrated in licensed casinos rather than an established national draw lottery.",
        "", "C",
        "https://igamingafrika.com")

    add("SZ", "SWZ", "Eswatini", "Esuatini", "Africa", "Southern Africa", "SZL", "none_known",
        "Casinos and gaming are legal under the Gaming Control Act; no continuously operating independent national draw lottery archive confirmed (proximity to South Africa).",
        None, None, "other", "unknown", None, None,
        "Gaming regulated under local licensing board.",
        "Many residents follow neighboring South African National Lottery draws.",
        "", "C",
        "https://www.legalpilot.com")

    add("LS", "LSO", "Lesotho", "Lesoto", "Africa", "Southern Africa", "LSL", "none_known",
        "Gambling and lotteries are governed by the Casino Order and Lotteries legislation, though no independent active national draw lottery operator is confirmed.",
        None, None, "other", "unknown", None, None,
        "Local lottery legal provisions exist without a major active standalone national draw.",
        "Closely linked economically to South Africa's lottery market.",
        "", "C",
        "https://www.osall.org.za")

    add("SS", "SSD", "South Sudan", "Sudán del Sur", "Africa", "Eastern Africa", "SSP", "none_known",
        "Historically restricted under the Penal Code, now transitioning toward fiscal regulation and licensing under the Financial Act overseen by the South Sudan Revenue Authority.",
        None, None, "other", "unknown", None, None,
        "Emerging fiscal licensing framework; no established national lottery archive yet.",
        "Nascent regulated betting and lottery framework.",
        "", "C",
        "https://igamingafrika.com")

    add("BI", "BDI", "Burundi", "Burundi", "Africa", "Eastern Africa", "BIF", "yes",
        "Loterie Nationale du Burundi (LONA) historically established as state lottery body; limited commercial betting and lottery activity regulated by the state.",
        1986, 1986, "state_owned_corp", "unknown", None, None,
        "Limited public disclosure.",
        "Historic East-Central African state lottery institution (LONA).",
        "LONA", "C",
        "https://www.africanlotteries.com")

    add("GW", "GNB", "Guinea-Bissau", "Guinea-Bisáu", "Africa", "Western Africa", "XOF", "none_known",
        "Limited licensed gaming permitted under Lusophone administrative laws; no verified active national draw lottery archive.",
        None, None, "unknown", "unknown", None, None,
        "Limited public regulatory records.",
        "Small West African market with informal cross-border lottery participation.",
        "", "C",
        "https://www.casinoregulators.africa")

    add("ST", "STP", "São Tomé and Príncipe", "Santo Tomé y Príncipe", "Africa", "Middle Africa", "STN", "none_known",
        "Gaming legislation permits licensed casinos and betting, with no verified independent national draw lottery archive.",
        None, None, "unknown", "unknown", None, None,
        "Limited public records.",
        "Small Lusophone island state without a major standalone national draw lottery.",
        "", "C",
        "https://www.casinoregulators.africa")

    add("KM", "COM", "Comoros", "Comoras", "Africa", "Eastern Africa", "KMF", "prohibited",
        "Domestic gambling and national lotteries are prohibited under Islamic law principles, though autonomous island authorities (Anjouan/Mwali) controversially issue offshore B2C online gaming licenses exclusively targeting foreign jurisdictions.",
        None, None, "prohibited", "not_applicable", None, None,
        "No domestic national lottery; offshore Anjouan licensing is non-domestic and periodically disputed federally.",
        "Dual legal reality: domestic Islamic prohibition alongside offshore remote-gaming registry in Anjouan.",
        "", "B",
        "https://www.legalpilot.com")

    add("DJ", "DJI", "Djibouti", "Yibuti", "Africa", "Eastern Africa", "DJF", "none_known",
        "No domestic national lottery; Muslim citizens face religious/legal restrictions against gambling, though hotel casinos are permitted for foreign tourists and expatriates.",
        None, None, "other", "not_applicable", None, None,
        "No national lottery.",
        "Tourism-only hotel casino exception; no domestic national lottery.",
        "", "B",
        "https://www.legalpilot.com")

    # AFRICA PROHIBITED STATES (STRICT VERIFICATION)
    add("EG", "EGY", "Egypt", "Egipto", "Africa", "Northern Africa", "EGP", "prohibited",
        "General gambling and commercial lotteries for citizens are prohibited (Civil Code Arts. 739–740 void gambling contracts); land-based hotel casinos are strictly limited to foreign passport holders (Law No. 8 of 2022). State banks offer prize-linked savings certificates.",
        None, None, "prohibited", "not_applicable", None, None,
        "No general public national lottery; foreign-only hotel casinos exist.",
        "Prize-linked savings certificates from National Bank of Egypt historically served as a Sharia-adjacent alternative.",
        "", "A",
        "https://cms.law|https://softswiss.com")

    add("LY", "LBY", "Libya", "Libia", "Africa", "Northern Africa", "LYD", "prohibited",
        "Strictly prohibited under Libyan law and Islamic Sharia principles; all lotteries, casinos, and betting are illegal.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (prohibited).",
        "Complete legal and religious prohibition on games of chance.",
        "", "A",
        "https://thatonemap.com")

    add("SD", "SDN", "Sudan", "Sudán", "Africa", "Northern Africa", "SDG", "prohibited",
        "Strictly prohibited under national criminal law and Islamic Sharia provisions; no legal national lottery or commercial gambling.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (prohibited).",
        "Complete statutory and religious prohibition on lotteries and gambling.",
        "", "A",
        "https://thatonemap.com")

    add("SO", "SOM", "Somalia", "Somalia", "Africa", "Eastern Africa", "SOS", "prohibited",
        "Strictly prohibited under Sharia and national law; no national lottery or licensed gambling exists.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (prohibited).",
        "Complete prohibition on gambling and lotteries.",
        "", "A",
        "https://thatonemap.com")

    add("MR", "MRT", "Mauritania", "Mauritania", "Africa", "Western Africa", "MRU", "prohibited",
        "Strictly prohibited under Mauritania's Islamic Republic constitution and Sharia-based penal law; all lotteries and betting are illegal.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (prohibited).",
        "Complete religious and legal prohibition on games of chance.",
        "", "A",
        "https://thatonemap.com")

    add("ER", "ERI", "Eritrea", "Eritrea", "Africa", "Eastern Africa", "ERN", "prohibited",
        "All forms of gambling, casinos, sports betting, and national lotteries are illegal with no licensing framework.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (prohibited).",
        "No legal lottery or gambling institutions.",
        "", "B",
        "https://www.legalpilot.com")

    # =========================================================================
    # PART 2: MIDDLE EAST & WEST ASIA (MENA)
    # =========================================================================
    add("IL", "ISR", "Israel", "Israel", "Asia", "Western Asia", "ILS", "yes",
        "State-sanctioned monopoly operated by Mifal HaPayis (public-benefit company founded August 1951 in Tel Aviv) for draw/instant lotteries, alongside Toto Winner for sports betting.",
        1951, 1951, "state_owned_corp", "threshold_withholding", 35.0, 33840.0,
        "35% statutory withholding tax on lottery winnings above the annually indexed tax-exempt threshold (~ILS 33,840, with partial tapering up to 2x threshold), plus high-income surtax (up to 40% total marginal rate on mega-jackpots).",
        "One of the highest per-capita lottery markets in the world (ILS 10.69B turnover in 2025); Mifal HaPayis funds public schools, hospitals, arts centers, and thousands of scholarships. Lotto evolved through 9 exact matrix regimes since 1968.",
        "Lotto Double-Lotto & Annual Special Draws", "A",
        "https://www.pais.co.il|https://www.guidestar.org.il|https://www.y-tax.co.il")

    add("TR", "TUR", "Turkey", "Turquía", "Asia", "Western Asia", "TRY", "yes",
        "National lottery established July 5, 1939 (Law 3670) under Milli Piyango İdaresi; transferred to Turkey Wealth Fund (TVF) and operated under a 10-year concession by Sisal Şans (Demirören–Sisal/Flutter JV) since August 1, 2020.",
        1939, 1939, "single_concession", "threshold_withholding", 20.0, None,
        "20% Inheritance and Transfer Tax (Veraset ve İntikal Vergisi) withheld at source on prize amounts exceeding the annually revalued statutory exemption limit.",
        "Iconic secular republic lottery tradition culminating in the New Year's Eve Yılbaşı Özel Çekilişi passive ticket draw (TRY 800M top prize in Dec 2025), alongside Çılgın Sayısal Loto (expanded to 6/90 in Aug 2020), Süper Loto (6/60), Şans Topu, and On Numara.",
        "Milli Piyango Yılbaşı Özel Çekilişi (Dec 31)", "A",
        "https://www.millipiyangoonline.com|https://www.lotobak.com.tr/veri/")

    add("LB", "LBN", "Lebanon", "Líbano", "Asia", "Western Asia", "LBP", "yes",
        "National lottery framework established under Legislative Decree No. 142 (1959); exclusive concession operated since 2001 (first draw September 12, 2002) by La Libanaise des Jeux (LLDJ) under Ministry of Finance supervision.",
        1959, 2002, "single_concession", "threshold_withholding", 20.0, None,
        "20% tax withheld on lottery prizes exceeding 10 times the basic grid stake under Lebanese fiscal law.",
        "Loto Libanais (6/42 + 1 bonus ball) has run over 2,477 continuous twice-weekly draws since 2002 despite severe economic and political crises, becoming an enduring fixture of Lebanese public life.",
        "Loto Libanais (Monday & Thursday 6/42)", "A",
        "https://www.lldj.com|https://github.com/husseinelsaadii/scrap-loto-libanais-data")

    add("AE", "ARE", "United Arab Emirates", "Emiratos Árabes Unidos", "Asia", "Western Asia", "AED", "yes",
        "Historically prohibited under UAE federal penal law (with commercial retail raffles like Dubai Duty Free Millennium Millionaire and Mahzooz operating in promotional niches). In 2023–2024 the federal General Commercial Gaming Regulatory Authority (GCGRA) licensed The Game LLC to launch The UAE Lottery — the first federally licensed national lottery in the UAE (first Lucky Day draw December 14, 2024).",
        1999, 2024, "single_concession", "tax_free", 0.0, None,
        "0% local personal income or withholding tax on lottery winnings in the UAE (foreign tax residents remain subject to home-country rules).",
        "Landmark regulatory shift in the Gulf: The UAE Lottery's Lucky Day (6/31 Days + 1/12 Month) debuted with an AED 100M grand prize (later restructured to twice-weekly AED 30M draws + guaranteed Lucky Chance raffles), succeeding commercial draws like Mahzooz.",
        "The UAE Lottery Lucky Day", "A",
        "https://www.theuaelottery.ae|https://focusgn.com")

    add("JO", "JOR", "Jordan", "Jordania", "Asia", "Western Asia", "JOD", "yes",
        "While general gambling is criminalized under Jordan's Penal Code, the Jordan Charity Lottery (Jordan Lotto) is explicitly authorized by civil regulation (Regulation No. 161/2019 & No. 47/2023) and supervised by the General Union of Voluntary Societies (GUVS) to fund NGOs and social welfare.",
        1972, 2019, "other", "unknown", None, None,
        "Proceeds are earmarked by statute for registered charitable and humanitarian societies under GUVS.",
        "Rare Arab-world state-authorized charitable lottery operating under statutory humanitarian exemption despite periodic religious debate.",
        "Jordan Charity Lottery", "A",
        "https://www.guvs.org.jo|https://lottojordan.com")

    add("SY", "SYR", "Syria", "Siria", "Asia", "Western Asia", "SYP", "yes",
        "General commercial gambling is prohibited, but the state-run Syrian National Lottery / Damascus International Fair Lottery (established 1954) historically held weekly and exhibition passive ticket draws under state oversight.",
        1954, 1954, "state_agency", "unknown", None, None,
        "State-administered lottery proceeds directed to public exhibition and welfare budgets.",
        "Historic Damascus International Fair passive ticket lottery has been a cultural staple since 1954.",
        "Damascus International Fair Special Draw", "B",
        "https://en.wikipedia.org/wiki/Damascus_International_Fair")

    add("IQ", "IRQ", "Iraq", "Irak", "Asia", "Western Asia", "IQD", "historical_only",
        "Unauthorized gambling and private commercial lotteries are broadly prohibited under Iraqi law; state-sanctioned municipal/charity lotteries operated historically under specific government decrees, with no active open national draw lottery today.",
        1950, None, "prohibited", "not_applicable", None, None,
        "No active open commercial national lottery.",
        "Historic 20th-century state charity lotteries have largely been superseded by strict anti-gambling enforcement.",
        "", "B",
        "https://thatonemap.com")

    add("PS", "PSE", "Palestine", "Palestina", "Asia", "Western Asia", "ILS", "prohibited",
        "Public gambling and commercial lotteries are prohibited under West Bank Penal Code and Electronic Crimes legislation; no Palestinian national lottery licensing framework exists.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (prohibited).",
        "No legal domestic lottery institution.",
        "", "B",
        "https://gamblingmaps.org")

    # GULF & MENA STRICT PROHIBITIONS
    add("SA", "SAU", "Saudi Arabia", "Arabia Saudita", "Asia", "Western Asia", "SAR", "prohibited",
        "Strictly prohibited under Islamic Sharia law (maysir); all lotteries, casinos, and wagering are illegal with severe criminal penalties.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (strictly prohibited).",
        "Absolute Sharia prohibition on all games of chance.",
        "", "A",
        "https://thatonemap.com|https://corefy.com")

    add("IR", "IRN", "Iran", "Irán", "Asia", "Southern Asia", "IRR", "prohibited",
        "Strictly prohibited under the Islamic Penal Code of Iran (Arts. 705–711) since the 1979 Islamic Revolution; pre-1979 state lotteries (e.g., Acane / National Lottery bonds) were abolished.",
        1960, None, "prohibited", "not_applicable", None, None,
        "Not applicable (strictly prohibited since 1979).",
        "Pre-1979 lottery coupons were abolished after the Islamic Revolution; bank-run promotional deposit draws occasionally substitute.",
        "", "A",
        "https://thatonemap.com")

    add("KW", "KWT", "Kuwait", "Kuwait", "Asia", "Western Asia", "KWD", "prohibited",
        "Strictly prohibited under Kuwaiti Penal Code (Arts. 205–206) and Sharia principles; no national lottery or legal gambling exists.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (strictly prohibited).",
        "Complete legal ban on lotteries and gambling (bank prize savings accounts exist as commercial deposit incentives).",
        "", "A",
        "https://thatonemap.com")

    add("QA", "QAT", "Qatar", "Catar", "Asia", "Western Asia", "QAR", "prohibited",
        "Strictly prohibited under Qatar Penal Code (Arts. 274–277); all lotteries and wagering are illegal.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (strictly prohibited).",
        "Total statutory prohibition on gambling and lotteries.",
        "", "A",
        "https://thatonemap.com")

    add("OM", "OMN", "Oman", "Omán", "Asia", "Western Asia", "OMR", "prohibited",
        "Traditional state lotteries and gambling are prohibited under Omani Penal Code (Arts. 289–290). Note: commercial environmental-certificate promotional raffles (e.g., O! Millionaire Green Draw) operate using product-purchase sweepstakes mechanics rather than a licensed national lottery.",
        None, None, "prohibited", "not_applicable", None, None,
        "No licensed national lottery; gambling prohibited under Penal Code.",
        "Strict anti-gambling law; promotional tree-planting raffles (O! Millionaire) highlight GCC product-linked sweepstakes workarounds.",
        "", "A",
        "https://thatonemap.com")

    add("BH", "BHR", "Bahrain", "Baréin", "Asia", "Western Asia", "BHD", "prohibited",
        "Strictly prohibited under Bahraini Penal Code (Art. 308); all casinos, sports betting, and lotteries are illegal.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (strictly prohibited).",
        "Complete prohibition on gambling and lotteries.",
        "", "A",
        "https://thatonemap.com")

    add("YE", "YEM", "Yemen", "Yemen", "Asia", "Western Asia", "YER", "prohibited",
        "Strictly prohibited under Yemeni Sharia-based criminal law; all lotteries and gambling are illegal.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (strictly prohibited).",
        "Complete religious and statutory prohibition.",
        "", "A",
        "https://thatonemap.com")

    # =========================================================================
    # PART 3: EASTERN EUROPE, BALKANS, MEDITERRANEAN, CAUCASUS & CENTRAL ASIA
    # =========================================================================
    add("RO", "ROU", "Romania", "Rumania", "Europe", "Eastern Europe", "RON", "yes",
        "State monopoly established September 15, 1906 by royal charter of King Carol I, operated by Compania Națională Loteria Română S.A. (EL & WLA member), regulated by ONJN.",
        1906, 1906, "state_owned_corp", "progressive_income", 40.0, 0.0,
        "Progressive withholding tax at source on gambling/lottery winnings: 10% up to RON 10,000; 20% on RON 10,001–66,750; 40% above RON 66,750.",
        "Loto 6/49 (launched August 8, 1993), Loto 5/40 (1995), and Joker (5/45+1/20) are deeply embedded twice-weekly (Thursday/Sunday) national rituals; launched online portal bilete.loto.ro in 2024.",
        "Loto 6/49 & New Year's/Easter Special Draws", "A",
        "https://www.loto.ro|https://www.loto49.ro|https://wall-street.ro")

    add("BG", "BGR", "Bulgaria", "Bulgaria", "Europe", "Eastern Europe", "BGN", "yes",
        "State monopoly established May 12, 1957, operated by Bulgarian Sports Totalizator (Български спортен тотализатор — BST, EL & WLA member) under the Ministry of Youth and Sports; private lottery licenses were abolished in 2020.",
        1957, 1957, "state_agency", "tax_free", 0.0, None,
        "0% personal income tax on player lottery winnings; operators are taxed at source via gaming taxes (25% GGR framework).",
        "World-famous for the September 6 & 10, 2009 Toto 2 6/42 statistical coincidence where the exact six numbers (4, 15, 23, 24, 35, 42) repeated in two consecutive draws (18 winners on the repeat, verified random by Ministry investigation).",
        "Toto 2 6/49 & 6/42", "A",
        "https://www.toto.bg|https://focusgn.com|https://igamingtoday.com")

    add("RS", "SRB", "Serbia", "Serbia", "Europe", "Southern Europe", "RSD", "yes",
        "State monopoly on classic draw lotteries held by Državna Lutrija Srbije (DLS, established 2004 inheriting the 1951 Yugoslav Lottery tradition), an EL & WLA member.",
        1951, 2004, "state_owned_corp", "threshold_withholding", 20.0, 143872.0,
        "20% personal income tax on classic State Lottery winnings exceeding the annually adjusted exempt threshold (~RSD 143,872 / ~€1,200); private betting/casino winnings are tax-free.",
        "Loto 7/39 is an iconic Balkan draw; gained global notoriety on July 28, 2015 when live TV graphics displayed ball 21 before it was drawn after ball 27, triggering director resignation and police investigation.",
        "Loto 7/39", "A",
        "https://www.lutrija.rs|https://www.theguardian.com|https://www.gamebridge.io")

    add("HR", "HRV", "Croatia", "Croacia", "Europe", "Southern Europe", "EUR", "yes",
        "State monopoly on lottery games operated by Hrvatska Lutrija d.o.o. (founded 1973; heritage from 1951 Yugoslav Lottery), EL & WLA member and Eurojackpot participant.",
        1951, 1973, "state_owned_corp", "progressive_income", 30.0, 100.0,
        "Progressive withholding tax on lottery winnings: 10% up to €1,500; 15% on €1,500–€4,000; 20% on €4,000–€70,000; 30% above €70,000.",
        "Flagship games Loto 7 (shifted from 7/39 to 7/35+1 on October 13, 2018) and Loto 6 (6/45+1) fund Croatian sports, culture, and humanitarian NGOs.",
        "Loto 7 & Loto 6/45", "A",
        "https://www.lutrija.hr|https://www.gamebridge.io")

    add("UA", "UKR", "Ukraine", "Ucrania", "Europe", "Eastern Europe", "UAH", "yes",
        "Licensed national lottery operators overseen by the Ministry of Finance / KRAIL: Ukrainian National Lottery (UNL, est. 1997 — Super Loto 6/52, Loto Maxima 5/45, Keno) and MSL (est. 1970/1998 — Loto-Zabava).",
        1970, 1997, "multi_operator_licensed", "flat_withholding", 23.0, None,
        "18% personal income tax plus military levy (raised from 1.5% to 5% in late 2024 = 23% combined withholding) on lottery winnings.",
        "UNL Super Loto (6/52 since 2001) and Loto Maxima (5/45) maintained uninterrupted national draws even throughout the 2022–2026 war.",
        "Super Loto 6/52 & Loto-Zabava", "A",
        "https://unl.ua|https://msl.ua")

    add("RU", "RUS", "Russia", "Rusia", "Europe", "Eastern Europe", "RUB", "yes",
        "Since July 1, 2014 (Federal Law No. 416-FZ), all lotteries in Russia must be state-organized (Ministry of Finance & Ministry of Sport); distributed primarily by Stoloto (S8 Capital) and Natsionalnaya Lotereya.",
        1970, 2014, "single_concession", "progressive_income", 22.0, 4000.0,
        "Progressive personal income tax (13%–22% for residents above RUB 4,000/yr exemption; 30% for non-residents).",
        "Inherits the iconic Soviet Sportloto (first 6/49 draw October 20, 1970) and Russian Lotto (90-ball bingo televised every Sunday and on the massive 'Novogodniy Milliard' New Year's Day draw).",
        "Russian Lotto Novogodniy Milliard (Jan 1)", "A",
        "https://www.stoloto.ru|https://www.forbes.ru")

    add("BY", "BLR", "Belarus", "Bielorrusia", "Europe", "Eastern Europe", "BYN", "yes",
        "Strict state-regulated lottery framework operated by Republican Unitary Enterprise Belorusskiye Loterei and CJSC Sport-Pari (launched October 2008, operating Sportloto 6/49 and 5/36 under Presidential Decree oversight).",
        1999, 2008, "state_owned_corp", "flat_withholding", 4.0, None,
        "4% flat withholding tax on gambling/lottery payouts under Belarusian Tax Code.",
        "Sportloto 6/49, 5/36, and Keno fund Belarusian youth sports and Olympic preparation.",
        "Sportloto 6/49 & Superloto", "B",
        "https://www.sportpari.by")

    add("MD", "MDA", "Moldova", "Moldavia", "Europe", "Eastern Europe", "MDL", "yes",
        "State monopoly established under Law 291/2016 operated by Loteria Națională a Moldovei (founded 2011) via public-private partnership (NGM Company).",
        2011, 2016, "single_concession", "flat_withholding", 12.0, None,
        "12% withholding tax on lottery and sports-betting winnings.",
        "Modernized scratch-ticket, draw, and sports-betting monopoly funding public sports.",
        "Loteria Națională", "B",
        "https://www.7777.md")

    add("MT", "MLT", "Malta", "Malta", "Europe", "Southern Europe", "EUR", "yes",
        "Public Lotto Ordinance enacted in 1922; regulated by the Malta Gaming Authority (MGA). Operated by Maltco (2004–2022) and by National Lottery plc (IZI Group) under a 10-year exclusive concession since July 5, 2022.",
        1922, 1922, "single_concession", "tax_free", 0.0, None,
        "0% personal tax on lottery winnings for players in Malta.",
        "Centuries-old Italian/Maltese Lotto heritage (5/90 traditional Lotto since 1922) plus iconic weekly Super 5 (5/45, launched January 1990); IZI Group hit €569M turnover in FY2024.",
        "Super 5 & Malta Lotto (5/90)", "A",
        "https://www.lottery.mt|https://izigroup.com")

    add("CY", "CYP", "Cyprus", "Chipre", "Asia", "Western Asia", "EUR", "yes",
        "State Lottery alongside exclusive numeric/sports lottery concession operated by OPAP Cyprus Ltd (renewed for 15 years in 2024; €104.1M revenue in FY2024), regulated by National Betting Authority / Ministry of Finance.",
        1969, 2003, "single_concession", "threshold_withholding", 20.0, 100.0,
        "20% tax on lottery winnings exceeding €100 per winning ticket (OPAP/State Lottery framework).",
        "Closely integrated with Greece's OPAP draw games (Tzoker/Joker, Lotto, Kino, Proto) plus Cyprus Government Lottery.",
        "Tzoker & Cyprus State Lottery", "A",
        "https://www.opap.gr|https://www.opapcyprus.org.cy")

    add("AL", "ALB", "Albania", "Albania", "Europe", "Southern Europe", "ALL", "yes",
        "Sweeping ban on retail betting shops enacted in 2019, while the National Lottery (Lotaria Kombëtare) retained a statutory concession framework and online betting reopened under strict 2024–2026 licensing quotas.",
        1991, 2012, "single_concession", "flat_withholding", 15.0, None,
        "15% withholding tax on lottery and gambling winnings.",
        "Lotaria Kombëtare operates numeric draw games under strict state oversight.",
        "Lotaria Kombëtare", "B",
        "https://sbceurasia.com")

    add("BA", "BIH", "Bosnia and Herzegovina", "Bosnia y Herzegovina", "Europe", "Southern Europe", "BAM", "yes",
        "Entity-level state monopolies: Lutrija Bosne i Hercegovine (Lutrija BiH, roots in 1951 Yugoslav Lottery, independent since 1973) in the Federation of BiH and Lutrija Republike Srpske in Republika Srpska.",
        1951, 1973, "subnational_monopolies", "threshold_withholding", 10.0, 100.0,
        "10% withholding tax on lottery winnings exceeding BAM 100 in the Federation of BiH.",
        "Dual-entity state lotteries running Loto 6/39, TV Bingo, and regional pools.",
        "TV Bingo & Loto 6/39", "B",
        "https://www.lutrijabih.ba")

    add("ME", "MNE", "Montenegro", "Montenegro", "Europe", "Southern Europe", "EUR", "historical_only",
        "Under Montenegro's Games of Chance Law, lottery games are reserved strictly to the state or a state-owned enterprise; historic Lutrija Crne Gore halted operations amid regulatory/ownership shifts.",
        1960, None, "state_owned_corp", "threshold_withholding", 15.0, 300.0,
        "Personal income tax framework on gaming winnings above exempt thresholds.",
        "Historic Yugoslav-era lottery heritage; draw lottery sector currently awaiting state-operator revival.",
        "Lutrija Crne Gore (historic)", "B",
        "https://igaming-times.com")

    add("MK", "MKD", "North Macedonia", "Macedonia del Norte", "Europe", "Southern Europe", "MKD", "yes",
        "State-owned Državna Lotarija na Makedonija (originally founded December 28, 1972 as Lotarija na Makedonija; modernized as state enterprise in December 2008), EL member.",
        1972, 2008, "state_owned_corp", "flat_withholding", 15.0, None,
        "15% personal income tax withheld on games of chance/lottery winnings.",
        "Runs Loto 7 (7/37) and Joker across North Macedonia.",
        "Loto 7", "B",
        "https://www.loto.mk|https://seenews.com")

    add("XK", "XKX", "Kosovo", "Kosovo", "Europe", "Southern Europe", "EUR", "yes",
        "Following the 2019 blanket ban on private casinos and betting shops, the state-owned Lottery of Kosovo (Lotaria e Kosovës) is the sole public entity legally authorized to operate numeric lottery games.",
        1974, 2019, "state_owned_corp", "flat_withholding", 10.0, None,
        "10% withholding tax on lottery prizes.",
        "Strict state-only lottery enclave following Kosovo's 2019 prohibition of commercial betting.",
        "Lotaria e Kosovës", "B",
        "https://igamingtoday.com")

    add("GE", "GEO", "Georgia", "Georgia", "Asia", "Western Asia", "GEL", "yes",
        "Exclusive 10-year national lottery concession operated since 2017 by Georgian National Lottery (GNL LLC / lotto.ge) under Ministry of Finance supervision.",
        1995, 2017, "single_concession", "tax_free", 0.0, None,
        "Lottery winnings from the licensed Georgian National Lottery enjoy statutory tax exemptions.",
        "Runs Lotto 6/42, 5/35 Okros Burti, and instant scratch cards across Georgia.",
        "Lotto 6/42", "B",
        "https://lotto.ge|https://cbsgroup.ge")

    add("AM", "ARM", "Armenia", "Armenia", "Asia", "Western Asia", "AMD", "yes",
        "Legal and regulated under Ministry of Finance licensing; commercial lottery and gaming operators operate under strict state duties and compliance rules.",
        1993, 2003, "multi_operator_licensed", "unknown", None, None,
        "Heavy operator-level state duties and turnover/GGR taxes.",
        "Active regulated lottery and digital gaming market in the South Caucasus.",
        "Armenian State & Licensed Lotteries", "B",
        "https://www.gamebridge.io")

    add("AZ", "AZE", "Azerbaijan", "Azerbaiyán", "Asia", "Western Asia", "AZN", "yes",
        "State monopoly established by presidential decree on November 23, 2001, operated by Azerlotereya OJSC (managed under Demiroren/Sisal-linked partnership since 2021).",
        2001, 2001, "state_owned_corp", "threshold_withholding", 10.0, 500.0,
        "10% withholding tax on lottery winnings exceeding AZN 500.",
        "Sole authorized lottery operator in Azerbaijan running 6/40, 5/36, Super Keno, and Topaz sports betting.",
        "Azerlotereya 6/40 & 5/36", "A",
        "https://www.azerlotereya.com|https://igamingtoday.com")

    add("KZ", "KAZ", "Kazakhstan", "Kazajistán", "Asia", "Central Asia", "KZT", "yes",
        "Single national lottery monopoly granted for 15 years to JSC Satty Zhuldyz (2017) under the Law on Lotteries and Lottery Activity.",
        2017, 2017, "single_concession", "flat_withholding", 10.0, None,
        "10% individual income tax withheld at source on lottery winnings for residents (20% non-residents).",
        "Central Asia's largest modern draw lottery operator (TeleBingo, Loto 6/49, 5/36, Keno), contributing statutory share to sports development.",
        "TeleBingo & Loto 6/49", "A",
        "https://sz.kz|https://sbceurasia.com")

    add("UZ", "UZB", "Uzbekistan", "Uzbekistán", "Asia", "Central Asia", "UZS", "yes",
        "Commercial casinos were banned from 2007 while state-regulated lotteries remained legal; historically led by state-owned Xalq Banki (Omad Lotto, Sharqona Lotto), which subsequently liquidated its lottery arm as Uzbekistan modernized online gaming and lottery licensing under Presidential Decree (effective 2025).",
        1995, 2025, "multi_operator_licensed", "tax_free", 0.0, None,
        "Licensed state-regulated lottery winnings have historically been exempt from personal income tax under Uzbek Tax Code.",
        "Transitioning from Xalq Banki's Soviet-heritage state lottery monopoly to regulated digital lottery licensing in 2025.",
        "Omad Lotto (historic Xalq Banki)", "B",
        "https://xb.uz|https://lotereyalar.uz")

    add("KG", "KGZ", "Kyrgyzstan", "Kirguistán", "Asia", "Central Asia", "KGS", "yes",
        "Centralized state-controlled lottery framework managed via state enterprise Kyrgyzloto; unauthorized private lotteries and digital giveaways are strictly penalized.",
        1994, 2022, "state_owned_corp", "unknown", None, None,
        "State enterprise revenues channeled to treasury and social funds.",
        "Tightly centralized Central Asian state lottery model.",
        "Kyrgyzloto", "B",
        "https://timesca.com")

    add("TJ", "TJK", "Tajikistan", "Tayikistán", "Asia", "Central Asia", "TJS", "yes",
        "Casinos are criminalized under Art. 240 of the Criminal Code, while state-licensed lotteries are permitted under Ministry of Finance supervision (Law on Licensing).",
        1995, 2009, "state_agency", "unknown", None, None,
        "Supervised directly by the Ministry of Finance.",
        "Strictly state-controlled lottery exception within a broader anti-casino legal regime.",
        "Tajikistan State Lottery", "B",
        "https://timesca.com")

    add("TM", "TKM", "Turkmenistan", "Turkmenistán", "Asia", "Central Asia", "TMT", "prohibited",
        "Private lotteries, commercial casinos, and online gambling are strictly prohibited; no active open public national draw lottery operates.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (prohibited/restricted).",
        "Virtually total ban on commercial gambling and private lotteries.",
        "", "B",
        "https://thatonemap.com")

    # =========================================================================
    # PART 4: GLOBAL PROHIBITION & PRIZE-BOND BENCHMARK AUDIT (NON-AFRICA/MENA)
    # =========================================================================
    add("AF", "AFG", "Afghanistan", "Afganistán", "Asia", "Southern Asia", "AFN", "prohibited",
        "Strictly prohibited under Islamic Sharia law enforced by the Taliban administration; all lotteries and gambling are criminalized.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (strictly prohibited).",
        "Complete legal and religious prohibition.",
        "", "A",
        "https://thatonemap.com")

    add("BN", "BRN", "Brunei", "Brunéi", "Asia", "South-eastern Asia", "BND", "prohibited",
        "Strictly prohibited under the Common Gaming Houses Act and Syariah Penal Code Order; no national lottery or commercial gambling exists.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (strictly prohibited).",
        "Absolute prohibition under both civil and Syariah law.",
        "", "A",
        "https://thatonemap.com")

    add("MV", "MDV", "Maldives", "Maldivas", "Asia", "Southern Asia", "MVR", "prohibited",
        "Strictly prohibited under the Constitution (Islam as state religion) and Penal Code; all lotteries, casinos, and online gambling are criminalized.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (strictly prohibited).",
        "Total constitutional and statutory ban on all forms of gambling.",
        "", "A",
        "https://www.legalpilot.com")

    add("ID", "IDN", "Indonesia", "Indonesia", "Asia", "South-eastern Asia", "IDR", "prohibited",
        "Strictly prohibited under Law No. 7 of 1974 and Criminal Code Art. 303. Indonesia historically ran the state-sanctioned SDSB (Sumbangan Dana Sosial Berhadiah) lottery from 1988 until mass Islamic and student protests forced its permanent abolition in November 1993.",
        1968, None, "prohibited", "not_applicable", None, None,
        "Not applicable (prohibited since November 1993 abolition of SDSB).",
        "Classic global case study of lottery abolition: after Porkas (1985) and SDSB (1988–1993) triggered nationwide demonstrations, Indonesia permanently banned state lotteries.",
        "SDSB (abolished Nov 1993)", "A",
        "https://indonesiaexpat.id")

    add("CU", "CUB", "Cuba", "Cuba", "Americas", "Caribbean", "CUP", "prohibited",
        "The historic Cuban National Lottery (Lotería Nacional, est. 1812/1909) and all casinos were abolished in 1959 following the Cuban Revolution under Fidel Castro; lotteries remain legally prohibited, though underground numbers racket 'la bolita' persists widely.",
        1812, None, "prohibited", "not_applicable", None, None,
        "Not applicable (prohibited since 1959).",
        "Pre-1959 Lotería Nacional was deeply woven into Cuban life; its 1959 abolition spawned decades of clandestine 'la bolita' games anchored to Florida Pick 3 draws.",
        "Lotería Nacional de Cuba (abolished 1959)", "A",
        "https://themobmuseum.org|https://www.latimes.com")

    add("KP", "PRK", "North Korea", "Corea del Norte", "Asia", "Eastern Asia", "KPW", "prohibited",
        "Commercial gambling and private lotteries are strictly banned for citizens under North Korean criminal law, though isolated state-run lottery booths/mobile draws and foreigner-only border casinos have occasionally operated under direct state control.",
        None, None, "prohibited", "not_applicable", None, None,
        "Not applicable (citizens banned from commercial gambling; opaque occasional state raffles).",
        "Rigid state prohibition with sporadic state-managed raffles/lotteries in Pyongyang.",
        "", "B",
        "https://www.nknews.org|https://www.dailynk.com")

    add("PK", "PAK", "Pakistan", "Pakistán", "Asia", "Southern Asia", "PKR", "yes",
        "Conventional commercial lotteries and gambling are prohibited under the Prevention of Gambling Act 1977; however, the federal government legally operates non-interest-bearing National Savings Prize Bonds (managed by State Bank of Pakistan / CDNS) with quarterly cash prize draws.",
        1960, 1960, "state_agency", "flat_withholding", 30.0, None,
        "Under the Income Tax Ordinance, Prize Bond winnings face 15% withholding tax for Active Taxpayers (filers) and 30% for non-filers.",
        "Major South Asian prize-linked savings model: citizens retain principal while participating in quarterly government Prize Bond draws (Rs. 100 to Rs. 40,000 Premium Bonds).",
        "National Savings Quarterly Prize Bond Draws", "A",
        "https://savings.gov.pk")

    add("BD", "BGD", "Bangladesh", "Bangladés", "Asia", "Southern Asia", "BDT", "yes",
        "Private gambling and unauthorized lotteries are prohibited under the Public Gambling Act 1867 and Penal Code; however, Penal Code Section 294A explicitly exempts state-authorized lotteries — principally the Bangladesh Bank 100-Taka Prize Bond (launched 1974, quarterly draws) and government-approved charity lotteries.",
        1974, 1974, "state_agency", "flat_withholding", 20.0, None,
        "20% withholding tax deducted at source on Bangladesh Bank Prize Bond winnings; unclaimed prizes revert to treasury after 2 years.",
        "Bangladesh Bank quarterly Prize Bond draws (since 1974) combine household savings with state-backed lottery prizes.",
        "Bangladesh Bank Quarterly Prize Bond Draw", "A",
        "https://www.bb.org.bd|https://en.banglapedia.org|https://www.dhakatribune.com")

    return rows


def build_operators() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def add(**kw: Any) -> None:
        rows.append(kw)

    # SOUTH AFRICA
    add(
        operator_id="za_ithuba_national_lottery", iso2="ZA", participating_iso2="ZA",
        operator_name="South African National Lottery (Ithuba / Sizekhaya)", native_name="South African National Lottery",
        founded_year=2000, status="concession_transferred", ownership_type="private_concession",
        regulator_name="National Lotteries Commission (NLC)", associations="WLA,ALA",
        website_url="https://www.nationallottery.co.za",
        beneficiary_causes="charity,sports,culture,heritage",
        beneficiary_notes="Proceeds flow to National Lottery Distribution Trust Fund (NLDTF): ~47% charities, ~28% sport & recreation, ~23–25% arts/culture/heritage. Concession transferred from Ithuba Holdings (2015–2026) to Sizekhaya Holdings on June 1, 2026.",
        latest_fiscal_year=2024, annual_sales_local=7280000000.0, annual_sales_currency="ZAR",
        annual_sales_usd=397000000.0, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=99800000.0, overall_payout_ratio_pct=None, good_causes_ratio_pct=25.14,
        source_urls="https://www.nlcsa.org.za|https://igamingbusiness.com|https://focusgn.com",
        notes="FY2024 sales ~R7.28B and NLDTF transfer ~R1.83B (FX ~18.33 ZAR/USD); NLC share rose to R1.96B in FY2025."
    )
    # ISRAEL
    add(
        operator_id="il_mifal_hapayis", iso2="IL", participating_iso2="IL",
        operator_name="Mifal HaPayis (Israel National Lottery)", native_name="מפעל הפיס",
        founded_year=1951, status="active", ownership_type="state_owned_enterprise",
        regulator_name="Ministry of Finance (Israel)", associations="WLA,EL",
        website_url="https://www.pais.co.il",
        beneficiary_causes="education,health,culture,sports,social_welfare,infrastructure",
        beneficiary_notes="Public-benefit company (Khals); after ~55–60% prize payout and operating costs, 100% of surplus funds schools, kindergartens, community centers, hospitals, arts, and academic scholarships.",
        latest_fiscal_year=2025, annual_sales_local=10694000000.0, annual_sales_currency="ILS",
        annual_sales_usd=2970000000.0, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=58.0, good_causes_ratio_pct=None,
        source_urls="https://www.pais.co.il|https://www.guidestar.org.il",
        notes="Guidestar Israel official turnover: ILS 9.895B (2022), 8.914B (2023), 10.537B (2024), 10.694B (2025). One of the highest per-capita lotteries globally."
    )
    # TURKEY
    add(
        operator_id="tr_milli_piyango_sisal", iso2="TR", participating_iso2="TR",
        operator_name="Milli Piyango / Sisal Şans", native_name="Milli Piyango (Sisal Şans İnteraktif Hizmetler)",
        founded_year=1939, status="active", ownership_type="private_concession",
        regulator_name="Milli Piyango İdaresi (MPİ) / Turkey Wealth Fund (TVF)", associations="WLA,EL",
        website_url="https://www.millipiyangoonline.com",
        beneficiary_causes="general_treasury,sports,social_welfare,culture",
        beneficiary_notes="10-year concession awarded by Turkey Wealth Fund to Sisal Şans (Demirören–Sisal/Flutter JV) starting Aug 1, 2020 with TRY 9.32B initial first-year guaranteed revenue commitment.",
        latest_fiscal_year=2020, annual_sales_local=9320000000.0, annual_sales_currency="TRY",
        annual_sales_usd=1330000000.0, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://www.millipiyangoonline.com|https://www.aa.com.tr",
        notes="Private JV does not publish consolidated annual sales publicly; TRY 9.32B reflects contractual 2020 first-year minimum turnover guarantee."
    )
    # LEBANON
    add(
        operator_id="lb_lldj", iso2="LB", participating_iso2="LB",
        operator_name="La Libanaise des Jeux (LLDJ)", native_name="اللبنانية للألعاب (LLDJ)",
        founded_year=2001, status="active", ownership_type="private_concession",
        regulator_name="Ministry of Finance — Directorate of National Lottery (Lebanon)", associations="WLA",
        website_url="https://www.lldj.com",
        beneficiary_causes="general_treasury,social_welfare",
        beneficiary_notes="Exclusive concessionaire operating Loto Libanais, Zeed, Yawmiyeh, and scratch tickets on behalf of the Lebanese Ministry of Finance.",
        latest_fiscal_year=None, annual_sales_local=None, annual_sales_currency="LBP",
        annual_sales_usd=None, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://www.lldj.com",
        notes="Continuous draws since September 12, 2002 (2,477 draws by Dec 2026)."
    )
    # UAE
    add(
        operator_id="ae_the_uae_lottery", iso2="AE", participating_iso2="AE",
        operator_name="The UAE Lottery (The Game LLC)", native_name="يانصيب الإمارات",
        founded_year=2024, status="active", ownership_type="private_concession",
        regulator_name="General Commercial Gaming Regulatory Authority (GCGRA)", associations="",
        website_url="https://www.theuaelottery.ae",
        beneficiary_causes="general_treasury",
        beneficiary_notes="First federally licensed commercial lottery operator in the United Arab Emirates, licensed by GCGRA in 2024 (first Lucky Day draw Dec 14, 2024).",
        latest_fiscal_year=None, annual_sales_local=None, annual_sales_currency="AED",
        annual_sales_usd=None, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://www.theuaelottery.ae|https://focusgn.com",
        notes="Landmark GCC federal licensing milestone; operates Lucky Day (6/31+1/12) and scratch cards."
    )
    # GHANA
    add(
        operator_id="gh_nla", iso2="GH", participating_iso2="GH",
        operator_name="National Lottery Authority (Ghana)", native_name="National Lottery Authority (NLA)",
        founded_year=1958, status="active", ownership_type="state_agency",
        regulator_name="National Lottery Authority / Ministry of Finance (Ghana)", associations="WLA,ALA",
        website_url="https://www.nla.com.gh",
        beneficiary_causes="general_treasury,social_welfare,charity",
        beneficiary_notes="Remits revenue to the Consolidated Fund and NLA Good Causes Foundation; KGL Technology digital 5/90 partnership remitted GHS 157M in 2024 (~GHS 3B digital gross turnover, >GHS 2B prizes).",
        latest_fiscal_year=2024, annual_sales_local=3000000000.0, annual_sales_currency="GHS",
        annual_sales_usd=200000000.0, annual_prizes_paid_local=2000000000.0, annual_prizes_paid_usd=133300000.0,
        annual_good_causes_usd=10500000.0, overall_payout_ratio_pct=66.7, good_causes_ratio_pct=5.2,
        source_urls="https://www.nla.com.gh|https://citinewsroom.com",
        notes="FY2024 figures reflect reported KGL digital 5/90 channel gross turnover (~GHS 3B), payouts (>GHS 2B), and NLA remittance (GHS 157M)."
    )
    # NIGERIA
    add(
        operator_id="ng_premier_lotto", iso2="NG", participating_iso2="NG",
        operator_name="Premier Lotto Limited ('Baba Ijebu')", native_name="Premier Lotto Limited (Baba Ijebu)",
        founded_year=2001, status="active", ownership_type="other",
        regulator_name="National Lottery Regulatory Commission (NLRC) / Lagos State Lotteries and Gaming Authority", associations="",
        website_url="https://premierlottong.com",
        beneficiary_causes="general_treasury,social_welfare",
        beneficiary_notes="Licensed private national lotto operator remitting statutory levies to the National Lottery Trust Fund and state regulators.",
        latest_fiscal_year=None, annual_sales_local=None, annual_sales_currency="NGN",
        annual_sales_usd=None, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://premierlottong.com",
        notes="Dominant West African 5/90 brand in Nigeria founded by Chief Kessington Adebutu."
    )
    # MOROCCO
    add(
        operator_id="ma_loterie_nationale", iso2="MA", participating_iso2="MA",
        operator_name="Loterie Nationale (Morocco / SGLN)", native_name="Société de Gestion de la Loterie Nationale (SGLN)",
        founded_year=1972, status="active", ownership_type="private_concession",
        regulator_name="Ministry of Economy and Finance (Morocco)", associations="WLA,ALA",
        website_url="https://www.loterie.ma",
        beneficiary_causes="charity,social_welfare,culture",
        beneficiary_notes="Concession operated by Sisal Maroc; proceeds support Moroccan charitable and social solidarity initiatives.",
        latest_fiscal_year=None, annual_sales_local=None, annual_sales_currency="MAD",
        annual_sales_usd=None, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://www.loterie.ma",
        notes="Operates Loto 6/49, Keno, Quatro, and scratch games."
    )
    add(
        operator_id="ma_mdjs", iso2="MA", participating_iso2="MA",
        operator_name="La Marocaine des Jeux et des Sports (MDJS)", native_name="La Marocaine des Jeux et des Sports",
        founded_year=1962, status="active", ownership_type="state_owned_enterprise",
        regulator_name="Ministry of Economy and Finance / Ministry of Sports (Morocco)", associations="WLA,ALA",
        website_url="https://www.mdjs.ma",
        beneficiary_causes="sports",
        beneficiary_notes="Transfers 100% of net profits to the National Fund for Sports Development (FNDS): MAD 677M (2022), MAD 711M (2023), MAD 791M (2024).",
        latest_fiscal_year=2024, annual_sales_local=None, annual_sales_currency="MAD",
        annual_sales_usd=None, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=79100000.0, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://www.mdjs.ma|https://le1.ma",
        notes="FY2024 good causes contribution = MAD 791M (~$79.1M USD at ~10.0 MAD/USD)."
    )
    # COTE D'IVOIRE
    add(
        operator_id="ci_lonaci", iso2="CI", participating_iso2="CI",
        operator_name="Loterie Nationale de Côte d'Ivoire (LONACI)", native_name="LONACI",
        founded_year=1970, status="active", ownership_type="state_owned_enterprise",
        regulator_name="Ministry of Economy and Finance (Côte d'Ivoire)", associations="WLA,ALA",
        website_url="https://www.lonaci.ci",
        beneficiary_causes="education,health,social_welfare,sports,infrastructure",
        beneficiary_notes="Funds schools, health clinics, and community projects via Fondation LONACI plus state dividends.",
        latest_fiscal_year=2024, annual_sales_local=561240000000.0, annual_sales_currency="XOF",
        annual_sales_usd=930000000.0, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://www.lonaci.ci|https://igamingtoday.com|https://gamblingtalk.net",
        notes="Record turnover XOF 518.36B (2023) and XOF 561.24B (~$930M USD, 2024)."
    )
    # SENEGAL
    add(
        operator_id="sn_lonase", iso2="SN", participating_iso2="SN",
        operator_name="Loterie Nationale Sénégalaise (LONASE)", native_name="LONASE",
        founded_year=1966, status="active", ownership_type="state_owned_enterprise",
        regulator_name="Ministry of Finance and Budget (Senegal)", associations="WLA,ALA",
        website_url="https://www.lonase.sn",
        beneficiary_causes="general_treasury,sports,social_welfare,education",
        beneficiary_notes="State enterprise funding public treasury, sports, and social solidarity programs.",
        latest_fiscal_year=2022, annual_sales_local=266000000000.0, annual_sales_currency="XOF",
        annual_sales_usd=426000000.0, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://www.lonase.sn|https://www.gamebridge.io",
        notes="Reported XOF 266B turnover in 2022 (~$426M USD at ~624 XOF/USD)."
    )
    # MAURITIUS
    add(
        operator_id="mu_lottotech", iso2="MU", participating_iso2="MU",
        operator_name="Lottotech Ltd (Mauritius National Lottery)", native_name="Lottotech Ltd",
        founded_year=2008, status="active", ownership_type="private_concession",
        regulator_name="Gambling Regulatory Authority (GRA) of Mauritius", associations="WLA,ALA",
        website_url="https://www.lottotech.mu",
        beneficiary_causes="general_treasury,education,health,sports,culture,social_welfare",
        beneficiary_notes="Publicly listed on Stock Exchange of Mauritius; remits statutory share to Government Consolidated Fund (MUR 681.1M in 2024) plus unclaimed prizes (~MUR 60M+) to National Solidarity Fund.",
        latest_fiscal_year=2024, annual_sales_local=2870000000.0, annual_sales_currency="MUR",
        annual_sales_usd=61700000.0, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=14650000.0, overall_payout_ratio_pct=None, good_causes_ratio_pct=23.73,
        source_urls="https://www.lottotech.mu|https://www.stockexchangeofmauritius.com",
        notes="Gross ticket turnover MUR 2,916M (2022), 2,997M (2023), 2,870M (2024); Consolidated Fund contributions MUR 696.8M (2022), 714.8M (2023), 681.1M (2024)."
    )
    # OTHER AFRICAN OPERATORS (ALA & CONTINENTAL)
    african_ops = [
        ("et_nla", "ET", "National Lottery Administration of Ethiopia", "ብሔራዊ ሎተሪ አስተዳደር", 1961, "active", "state_agency", "Ministry of Finance (Ethiopia)", "ALA", "https://www.nla.gov.et", "general_treasury,social_welfare,sports"),
        ("bj_lnb", "BJ", "Loterie Nationale du Bénin (LNB)", "LNB", 1967, "active", "state_owned_enterprise", "Ministry of Economy and Finance (Benin)", "WLA,ALA", "https://www.lnb.bj", "general_treasury,social_welfare,infrastructure"),
        ("bf_lonab", "BF", "Loterie Nationale Burkinabè (LONAB)", "LONAB", 1967, "active", "state_owned_enterprise", "Ministry of Economy and Finance (Burkina Faso)", "WLA,ALA", "https://www.lonab.bf", "general_treasury,sports,culture,social_welfare"),
        ("tg_lonato", "TG", "Loterie Nationale Togolaise (LONATO)", "LONATO", 1966, "active", "state_owned_enterprise", "Ministry of Economy and Finance (Togo)", "WLA,ALA", "https://www.lonato.tg", "general_treasury,social_welfare,sports"),
        ("ne_lonani", "NE", "Loterie Nationale du Niger (LONANI)", "LONANI", 2015, "active", "state_owned_enterprise", "Ministry of Finance (Niger)", "ALA", "https://www.africanlotteries.com", "general_treasury,social_welfare"),
        ("ml_pmu_mali", "ML", "PMU-Mali", "Pari Mutuel Urbain du Mali", 1994, "active", "state_owned_enterprise", "Ministry of Economy and Finance (Mali)", "ALA", "https://www.africanlotteries.com", "general_treasury,social_welfare,sports"),
        ("gn_lonagui", "GN", "Loterie Nationale de Guinée (LONAGUI)", "LONAGUI", 2000, "active", "state_owned_enterprise", "Ministry of Economy and Finance (Guinea)", "ALA", "https://www.africanlotteries.com", "general_treasury,social_welfare"),
        ("cg_cogelo", "CG", "La Congolaise de Gestion et de Loterie (COGELO)", "COGELO", 1991, "active", "state_owned_enterprise", "Ministry of Finance (Republic of the Congo)", "ALA", "https://www.africanlotteries.com", "general_treasury,social_welfare"),
        ("cd_sonal", "CD", "Société Nationale de Loterie (SONAL)", "SONAL", 1984, "active", "state_owned_enterprise", "Ministry of Finance (DR Congo)", "ALA", "https://www.africanlotteries.com", "general_treasury,social_welfare"),
        ("cm_pmuc", "CM", "Pari Mutuel Urbain Camerounais (PMUC)", "PMUC", 1994, "active", "private_concession", "Ministry of Territorial Administration (Cameroon)", "ALA", "https://www.pmuc.cm", "general_treasury,sports"),
        ("tn_promosport", "TN", "Promosport Tunisia", "الشركة التونسية للنهوض بالرياضة", 1984, "active", "state_agency", "Ministry of Youth and Sports (Tunisia)", "ALA", "https://www.promosport.tn", "sports"),
        ("dz_psa", "DZ", "Pari Sportif Algérien (PSA)", "الرهان الرياضي الجزائري", 1967, "active", "state_agency", "Ministry of Youth and Sports (Algeria)", "ALA", "", "sports"),
        ("ke_nlb", "KE", "Kenya National Lottery Board / Charity Sweepstake", "National Lottery Board (Kenya)", 1966, "active", "state_agency", "National Lottery Board / BCLB (Kenya)", "ALA", "", "charity,sports,social_welfare"),
        ("ug_national_lottery", "UG", "Uganda National Lottery (Ithuba Uganda / NLGRB)", "Uganda National Lottery", 2024, "concession_transferred", "private_concession", "National Lotteries and Gaming Regulatory Board (Uganda)", "WLA,ALA", "", "general_treasury,sports,social_welfare"),
        ("tz_national_lottery", "TZ", "Tanzania National Lottery (Ithuba Tanzania)", "Bahati Nasibu ya Taifa", 2024, "active", "private_concession", "Gaming Board of Tanzania", "ALA", "https://ithubatanzania.co.tz", "general_treasury,sports,social_welfare"),
        ("rw_inzozi_lotto", "RW", "Inzozi Lotto (Rwanda)", "Inzozi Lotto", 2021, "defunct", "private_concession", "Rwanda Development Board (RDB)", "", "", "sports"),
        ("zm_state_lotteries", "ZM", "Zambia State Lotteries Board", "Zambia State Lotteries", 1972, "active", "state_agency", "Ministry of Finance (Zambia)", "ALA", "", "general_treasury,social_welfare"),
        ("zw_state_lotteries", "ZW", "Zimbabwe State Lotteries", "Zimbabwe State Lotteries", 1935, "active", "state_agency", "Lotteries and Gaming Board (Zimbabwe)", "ALA", "", "charity,social_welfare"),
        ("mz_sojogo", "MZ", "SOJOGO (Totoloto Mozambique)", "Sociedade de Jogos de Moçambique", 1997, "active", "private_concession", "Inspecção-Geral de Jogos (IGJ)", "ALA", "", "general_treasury,social_welfare"),
        ("ao_lotaria_nacional", "AO", "Lotaria Nacional de Angola", "Lotaria Nacional", 1994, "active", "private_concession", "Instituto de Supervisão de Jogos (ISJ)", "", "", "general_treasury,social_welfare"),
        ("cv_cruz_vermelha", "CV", "Cruz Vermelha de Cabo Verde — Jogos", "Departamento de Jogos da Cruz Vermelha", 1989, "active", "charity_trust", "Inspeção-Geral de Jogos (Cabo Verde)", "", "https://jogoscruzvermelha.cv", "charity,health,social_welfare"),
        ("sl_state_lottery", "SL", "Sierra Leone State Lottery Company", "SLSL", 1962, "active", "state_owned_enterprise", "Ministry of Finance (Sierra Leone)", "ALA", "", "general_treasury"),
        ("lr_nla", "LR", "National Lottery Authority of Liberia", "NLA Liberia", 2014, "active", "state_agency", "National Lottery Authority (Liberia)", "ALA", "https://nla.gov.lr", "general_treasury,social_welfare"),
        ("ga_pmug", "GA", "PMUG (Gabon)", "Pari Mutuel Urbain Gabonais", 1995, "active", "private_concession", "Ministry of Economy (Gabon)", "ALA", "", "general_treasury,sports"),
        ("jo_guvs_charity_lottery", "JO", "Jordan Charity Lottery (GUVS)", "اليانصيب الخيري الأردني", 1972, "active", "charity_trust", "General Union of Voluntary Societies (Jordan)", "", "https://lottojordan.com", "charity,social_welfare"),
        ("pk_national_savings", "PK", "National Savings Pakistan (Prize Bonds)", "قومی بچت پاکستان", 1960, "active", "state_agency", "Ministry of Finance / State Bank of Pakistan", "", "https://savings.gov.pk", "general_treasury"),
        ("bd_bb_prizebond", "BD", "Bangladesh Bank Prize Bond", "বাংলাদেশ ব্যাংক প্রাইজবন্ড", 1974, "active", "state_agency", "Department of National Savings / Bangladesh Bank", "", "https://www.bb.org.bd", "general_treasury"),
    ]
    for oid, iso2, name, native, yr, st, own, reg, assoc, web, causes in african_ops:
        add(
            operator_id=oid, iso2=iso2, participating_iso2=iso2, operator_name=name, native_name=native,
            founded_year=yr, status=st, ownership_type=own, regulator_name=reg, associations=assoc,
            website_url=web, beneficiary_causes=causes,
            beneficiary_notes=f"Authorized national lottery / savings-draw operator in {iso2}.",
            latest_fiscal_year=None, annual_sales_local=None, annual_sales_currency=None,
            annual_sales_usd=None, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
            annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
            source_urls=web or "https://www.africanlotteries.com", notes=""
        )

    # EASTERN EUROPE, MEDITERRANEAN & EURASIA
    add(
        operator_id="ro_loteria_romana", iso2="RO", participating_iso2="RO",
        operator_name="Loteria Română", native_name="Compania Națională Loteria Română S.A.",
        founded_year=1906, status="active", ownership_type="state_owned_enterprise",
        regulator_name="Oficiul Național pentru Jocuri de Noroc (ONJN)", associations="WLA,EL",
        website_url="https://www.loto.ro",
        beneficiary_causes="general_treasury,sports,culture,heritage",
        beneficiary_notes="100% state-owned monopoly channeling profits and gaming taxes to public budget, sports, and national cultural funds.",
        latest_fiscal_year=2024, annual_sales_local=1443000000.0, annual_sales_currency="RON",
        annual_sales_usd=314000000.0, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://www.loto.ro|https://wall-street.ro|https://bursa.ro",
        notes="FY2024 budgeted/projected total revenue RON 1.443B (~$314M USD at ~4.60 RON/USD); launched online bilete.loto.ro in 2024."
    )
    add(
        operator_id="bg_sports_totalizator", iso2="BG", participating_iso2="BG",
        operator_name="Bulgarian Sports Totalizator (BST)", native_name="Български спортен тотализатор",
        founded_year=1957, status="active", ownership_type="state_agency",
        regulator_name="National Revenue Agency / Ministry of Youth and Sports (Bulgaria)", associations="WLA,EL",
        website_url="https://www.toto.bg",
        beneficiary_causes="sports,culture",
        beneficiary_notes="State enterprise funding Bulgarian sports federations, youth athletics, and cultural institutions.",
        latest_fiscal_year=2024, annual_sales_local=182640000.0, annual_sales_currency="BGN",
        annual_sales_usd=101000000.0, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://www.toto.bg|https://igamingtoday.com|https://focusgn.com",
        notes="Actual total revenue BGN 170.03M (2023) and BGN 182.64M (2024, ~€93.2M / ~$101M USD)."
    )
    add(
        operator_id="hr_hrvatska_lutrija", iso2="HR", participating_iso2="HR",
        operator_name="Hrvatska Lutrija", native_name="Hrvatska Lutrija d.o.o.",
        founded_year=1973, status="active", ownership_type="state_owned_enterprise",
        regulator_name="Ministry of Finance (Croatia)", associations="WLA,EL",
        website_url="https://www.lutrija.hr",
        beneficiary_causes="sports,culture,social_welfare,charity",
        beneficiary_notes="State monopoly on lottery games; proceeds distributed by government decree to sports, culture, civil society, and disability NGOs.",
        latest_fiscal_year=None, annual_sales_local=None, annual_sales_currency="EUR",
        annual_sales_usd=None, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://www.lutrija.hr",
        notes="Operates Loto 7, Loto 6, Eurojackpot, Sve ili Ništa, and instants."
    )
    add(
        operator_id="rs_drzavna_lutrija", iso2="RS", participating_iso2="RS",
        operator_name="State Lottery of Serbia", native_name="Državna Lutrija Srbije d.o.o.",
        founded_year=2004, status="active", ownership_type="state_owned_enterprise",
        regulator_name="Games of Chance Administration (Ministry of Finance, Serbia)", associations="WLA,EL",
        website_url="https://www.lutrija.rs",
        beneficiary_causes="social_welfare,sports,culture,charity",
        beneficiary_notes="State monopoly for classic games of chance (Loto 7/39, Bingo, instants) funding Red Cross, disability organizations, sports, and local governments.",
        latest_fiscal_year=None, annual_sales_local=None, annual_sales_currency="RSD",
        annual_sales_usd=None, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://www.lutrija.rs",
        notes="Inherits 1951 Yugoslav Lottery heritage."
    )
    add(
        operator_id="ua_unl", iso2="UA", participating_iso2="UA",
        operator_name="Ukrainian National Lottery (UNL)", native_name="Українська Національна Лотерея (УНЛ)",
        founded_year=1997, status="active", ownership_type="private_concession",
        regulator_name="Ministry of Finance / KRAIL (Ukraine)", associations="WLA,EL",
        website_url="https://unl.ua",
        beneficiary_causes="general_treasury,sports,social_welfare",
        beneficiary_notes="Licensed national numeric lottery operator (Super Loto 6/52, Loto Maxima 5/45, Keno, Loto Triyka) operating continuously since 1997.",
        latest_fiscal_year=None, annual_sales_local=None, annual_sales_currency="UAH",
        annual_sales_usd=None, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://unl.ua",
        notes="Maintained regular Super Loto and Loto Maxima draws throughout 2022–2026."
    )
    add(
        operator_id="ua_msl", iso2="UA", participating_iso2="UA",
        operator_name="MSL (M.S.L. Ukraine)", native_name="М.С.Л. (Молодьспортлото)",
        founded_year=1970, status="active", ownership_type="private_concession",
        regulator_name="Ministry of Finance / KRAIL (Ukraine)", associations="WLA,EL",
        website_url="https://msl.ua",
        beneficiary_causes="sports,general_treasury",
        beneficiary_notes="Successor to Soviet Sportloto in Ukraine; operates Loto-Zabava and Megalot.",
        latest_fiscal_year=None, annual_sales_local=None, annual_sales_currency="UAH",
        annual_sales_usd=None, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://msl.ua",
        notes=""
    )
    add(
        operator_id="ru_stoloto", iso2="RU", participating_iso2="RU",
        operator_name="Stoloto (All-Russian State Lotteries)", native_name="Столото",
        founded_year=2012, status="active", ownership_type="private_concession",
        regulator_name="Ministry of Finance & Ministry of Sport (Russian Federation)", associations="",
        website_url="https://www.stoloto.ru",
        beneficiary_causes="sports,general_treasury",
        beneficiary_notes="Primary distributor of Russian state lotteries (Russian Lotto, Sportloto 4/20, 5/36, 6/45, 7/49) funding federal sports programs.",
        latest_fiscal_year=None, annual_sales_local=None, annual_sales_currency="RUB",
        annual_sales_usd=None, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://www.stoloto.ru",
        notes="Post-2022 financial disclosures are restricted under Russian corporate disclosure exemptions."
    )
    add(
        operator_id="mt_national_lottery_izi", iso2="MT", participating_iso2="MT",
        operator_name="National Lottery plc (IZI Group Malta)", native_name="National Lottery Malta",
        founded_year=1922, status="active", ownership_type="private_concession",
        regulator_name="Malta Gaming Authority (MGA)", associations="WLA,EL",
        website_url="https://www.lottery.mt",
        beneficiary_causes="general_treasury,sports,culture,heritage",
        beneficiary_notes="10-year exclusive National Lottery concession held by National Lottery plc (IZI Group) since July 2022; funds Malta's Good Causes Fund.",
        latest_fiscal_year=2024, annual_sales_local=569000000.0, annual_sales_currency="EUR",
        annual_sales_usd=615000000.0, annual_prizes_paid_local=482500000.0, annual_prizes_paid_usd=521500000.0,
        annual_good_causes_usd=None, overall_payout_ratio_pct=84.8, good_causes_ratio_pct=None,
        source_urls="https://izigroup.com|https://maltatoday.com.mt",
        notes="IZI Group FY2024 (ended June 30, 2024): €569M total turnover, €86.5M GGR (includes Dragonara Casino alongside National Lottery plc, which is majority share)."
    )
    add(
        operator_id="cy_opap_cyprus", iso2="CY", participating_iso2="CY",
        operator_name="OPAP Cyprus Ltd", native_name="ΟΠΑΠ Κύπρου",
        founded_year=2003, status="active", ownership_type="private_concession",
        regulator_name="Ministry of Finance / National Betting Authority (Cyprus)", associations="EL",
        website_url="https://www.opap.gr",
        beneficiary_causes="sports,culture,health,education,charity",
        beneficiary_notes="Secured 15-year exclusive Cyprus lottery concession renewal in 2024; major sponsor of Cypriot sports and public welfare.",
        latest_fiscal_year=2024, annual_sales_local=104097568.0, annual_sales_currency="EUR",
        annual_sales_usd=112600000.0, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
        annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
        source_urls="https://www.opap.gr",
        notes="OPAP Cyprus Ltd FY2024 revenue €104,097,568, net profit €6,003,393."
    )

    eurasia_ops = [
        ("kz_satty_zhuldyz", "KZ", "Satty Zhuldyz", "Сәтті Жұлдыз", 2017, "active", "private_concession", "Ministry of Tourism and Sports (Kazakhstan)", "WLA,EL", "https://sz.kz", "sports,general_treasury"),
        ("az_azerlotereya", "AZ", "Azerlotereya OJSC", "Azərlotereya ASC", 2001, "active", "state_owned_enterprise", "Ministry of Economy (Azerbaijan)", "WLA,EL", "https://www.azerlotereya.com", "general_treasury,sports"),
        ("by_sport_pari", "BY", "Sport-Pari Belarus", "ЗАО Спорт-пари", 2008, "active", "private_concession", "Ministry of Sports and Tourism (Belarus)", "EL", "https://www.sportpari.by", "sports"),
        ("ge_gnl", "GE", "Georgian National Lottery", "საქართველოს ეროვნული ლატარია", 2017, "active", "private_concession", "Ministry of Finance (Georgia)", "EL", "https://lotto.ge", "general_treasury,social_welfare"),
        ("md_loteria_nationala", "MD", "Loteria Națională a Moldovei", "Loteria Națională a Moldovei", 2011, "active", "public_private_partnership", "Public Property Agency (Moldova)", "EL", "https://www.7777.md", "sports,general_treasury"),
        ("ba_lutrija_bih", "BA", "Lutrija Bosne i Hercegovine", "Lutrija BiH", 1951, "active", "state_owned_enterprise", "Federal Ministry of Finance (FBiH)", "EL", "https://www.lutrijabih.ba", "social_welfare,sports,culture"),
        ("mk_drzavna_lotarija", "MK", "State Lottery of North Macedonia", "Државна лотарија", 1972, "active", "state_owned_enterprise", "Ministry of Finance (North Macedonia)", "EL", "https://www.loto.mk", "general_treasury,sports,culture"),
        ("xk_lotaria_kosoves", "XK", "Lottery of Kosovo", "Lotaria e Kosovës", 1974, "active", "state_owned_enterprise", "Ministry of Finance (Kosovo)", "", "", "general_treasury,social_welfare"),
        ("al_lotaria_kombetare", "AL", "Lotaria Kombëtare (Albania)", "Lotaria Kombëtare", 2012, "active", "private_concession", "Gambling Supervision Authority (Albania)", "", "", "general_treasury"),
        ("kg_kyrgyzloto", "KG", "Kyrgyzloto", "Кыргызлото", 2022, "active", "state_owned_enterprise", "State Service for Financial Market Supervision (Kyrgyzstan)", "", "", "general_treasury"),
        ("uz_xalq_banki", "UZ", "Xalq Banki Lotteries (Historical)", "Xalq Banki Lotereyalari", 1995, "defunct", "state_owned_enterprise", "Ministry of Economy and Finance (Uzbekistan)", "", "https://xb.uz", "general_treasury"),
    ]
    for oid, iso2, name, native, yr, st, own, reg, assoc, web, causes in eurasia_ops:
        add(
            operator_id=oid, iso2=iso2, participating_iso2=iso2, operator_name=name, native_name=native,
            founded_year=yr, status=st, ownership_type=own, regulator_name=reg, associations=assoc,
            website_url=web, beneficiary_causes=causes,
            beneficiary_notes=f"Official national lottery operator in {iso2}.",
            latest_fiscal_year=None, annual_sales_local=None, annual_sales_currency=None,
            annual_sales_usd=None, annual_prizes_paid_local=None, annual_prizes_paid_usd=None,
            annual_good_causes_usd=None, overall_payout_ratio_pct=None, good_causes_ratio_pct=None,
            source_urls=web or "https://www.european-lotteries.org", notes=""
        )

    return rows


def build_operator_financials() -> list[dict[str, Any]]:
    """Strictly verified multi-year financial observations from primary/regulator/exchange reports."""
    return [
        # South Africa (NLC / Ithuba)
        {"operator_id": "za_ithuba_national_lottery", "iso2": "ZA", "fiscal_year": 2023, "currency_code": "ZAR",
         "gross_sales_local": None, "prizes_paid_local": None, "good_causes_local": 1660000000.0,
         "gross_sales_usd": None, "prizes_paid_usd": None, "good_causes_usd": 90000000.0, "payout_ratio_pct": None,
         "source_type": "regulator_report", "source_url": "https://www.groundup.org.za",
         "notes": "NLC tracked NLDTF share of ticket sales (~R1.66B; FX ~18.45 ZAR/USD)."},
        {"operator_id": "za_ithuba_national_lottery", "iso2": "ZA", "fiscal_year": 2024, "currency_code": "ZAR",
         "gross_sales_local": 7280000000.0, "prizes_paid_local": None, "good_causes_local": 1830000000.0,
         "gross_sales_usd": 397000000.0, "prizes_paid_usd": None, "good_causes_usd": 99800000.0, "payout_ratio_pct": None,
         "source_type": "regulator_report", "source_url": "https://igamingbusiness.com",
         "notes": "Ithuba FY2024 gross ticket sales R7.28B and NLDTF good causes contribution R1.83B (FX ~18.33 ZAR/USD)."},
        {"operator_id": "za_ithuba_national_lottery", "iso2": "ZA", "fiscal_year": 2025, "currency_code": "ZAR",
         "gross_sales_local": None, "prizes_paid_local": None, "good_causes_local": 1960000000.0,
         "gross_sales_usd": None, "prizes_paid_usd": None, "good_causes_usd": 107000000.0, "payout_ratio_pct": None,
         "source_type": "regulator_report", "source_url": "https://www.groundup.org.za",
         "notes": "NLC tracked share of ticket sales / NLDTF inflows rose to R1.96B in FY2025."},

        # Israel (Mifal HaPayis — Guidestar Israel filings)
        {"operator_id": "il_mifal_hapayis", "iso2": "IL", "fiscal_year": 2022, "currency_code": "ILS",
         "gross_sales_local": 9895000000.0, "prizes_paid_local": None, "good_causes_local": None,
         "gross_sales_usd": 2945000000.0, "prizes_paid_usd": None, "good_causes_usd": None, "payout_ratio_pct": None,
         "source_type": "regulator_report", "source_url": "https://www.guidestar.org.il",
         "notes": "Official Guidestar Israel annual revenue filing (ILS 9.895B; FX ~3.36 ILS/USD)."},
        {"operator_id": "il_mifal_hapayis", "iso2": "IL", "fiscal_year": 2023, "currency_code": "ILS",
         "gross_sales_local": 8914000000.0, "prizes_paid_local": None, "good_causes_local": None,
         "gross_sales_usd": 2415000000.0, "prizes_paid_usd": None, "good_causes_usd": None, "payout_ratio_pct": None,
         "source_type": "regulator_report", "source_url": "https://www.guidestar.org.il",
         "notes": "Official Guidestar Israel annual revenue filing (ILS 8.914B; dip reflects Oct 2023 war disruption; FX ~3.69 ILS/USD)."},
        {"operator_id": "il_mifal_hapayis", "iso2": "IL", "fiscal_year": 2024, "currency_code": "ILS",
         "gross_sales_local": 10537000000.0, "prizes_paid_local": None, "good_causes_local": None,
         "gross_sales_usd": 2848000000.0, "prizes_paid_usd": None, "good_causes_usd": None, "payout_ratio_pct": None,
         "source_type": "regulator_report", "source_url": "https://www.guidestar.org.il",
         "notes": "Official Guidestar Israel annual revenue filing (ILS 10.537B; FX ~3.70 ILS/USD)."},
        {"operator_id": "il_mifal_hapayis", "iso2": "IL", "fiscal_year": 2025, "currency_code": "ILS",
         "gross_sales_local": 10694000000.0, "prizes_paid_local": None, "good_causes_local": None,
         "gross_sales_usd": 2970000000.0, "prizes_paid_usd": None, "good_causes_usd": None, "payout_ratio_pct": None,
         "source_type": "regulator_report", "source_url": "https://www.guidestar.org.il",
         "notes": "Official Guidestar Israel annual revenue filing (ILS 10.694B; FX ~3.60 ILS/USD)."},

        # Mauritius (Lottotech — SEM listed Annual Reports)
        {"operator_id": "mu_lottotech", "iso2": "MU", "fiscal_year": 2022, "currency_code": "MUR",
         "gross_sales_local": 2916000000.0, "prizes_paid_local": None, "good_causes_local": 696800000.0,
         "gross_sales_usd": 66270000.0, "prizes_paid_usd": None, "good_causes_usd": 15836000.0, "payout_ratio_pct": None,
         "source_type": "annual_report", "source_url": "https://www.lottotech.mu",
         "notes": "Gross ticket turnover MUR 2,916M (net operating revenue MUR 1,478.9M); Consolidated Fund MUR 696.8M + National Solidarity Fund MUR 39.1M."},
        {"operator_id": "mu_lottotech", "iso2": "MU", "fiscal_year": 2023, "currency_code": "MUR",
         "gross_sales_local": 2997000000.0, "prizes_paid_local": None, "good_causes_local": 714800000.0,
         "gross_sales_usd": 66600000.0, "prizes_paid_usd": None, "good_causes_usd": 15884000.0, "payout_ratio_pct": None,
         "source_type": "annual_report", "source_url": "https://www.lottotech.mu",
         "notes": "Gross ticket turnover MUR 2,997M (net operating revenue MUR 1,519.8M); Consolidated Fund MUR 714.8M + National Solidarity Fund MUR 67.8M."},
        {"operator_id": "mu_lottotech", "iso2": "MU", "fiscal_year": 2024, "currency_code": "MUR",
         "gross_sales_local": 2870000000.0, "prizes_paid_local": None, "good_causes_local": 681100000.0,
         "gross_sales_usd": 61700000.0, "prizes_paid_usd": None, "good_causes_usd": 14650000.0, "payout_ratio_pct": None,
         "source_type": "annual_report", "source_url": "https://www.lottotech.mu",
         "notes": "Gross ticket turnover MUR 2,870M; Consolidated Fund MUR 681.1M + National Solidarity Fund MUR 60.0M+."},

        # Morocco MDJS (FNDS sports fund contributions)
        {"operator_id": "ma_mdjs", "iso2": "MA", "fiscal_year": 2022, "currency_code": "MAD",
         "gross_sales_local": None, "prizes_paid_local": None, "good_causes_local": 677000000.0,
         "gross_sales_usd": None, "prizes_paid_usd": None, "good_causes_usd": 66700000.0, "payout_ratio_pct": None,
         "source_type": "annual_report", "source_url": "https://le1.ma",
         "notes": "Compulsory net profit contribution transferred to FNDS (National Fund for Sports Development)."},
        {"operator_id": "ma_mdjs", "iso2": "MA", "fiscal_year": 2023, "currency_code": "MAD",
         "gross_sales_local": None, "prizes_paid_local": None, "good_causes_local": 711000000.0,
         "gross_sales_usd": None, "prizes_paid_usd": None, "good_causes_usd": 70200000.0, "payout_ratio_pct": None,
         "source_type": "annual_report", "source_url": "https://le1.ma",
         "notes": "Compulsory net profit contribution transferred to FNDS."},
        {"operator_id": "ma_mdjs", "iso2": "MA", "fiscal_year": 2024, "currency_code": "MAD",
         "gross_sales_local": None, "prizes_paid_local": None, "good_causes_local": 791000000.0,
         "gross_sales_usd": None, "prizes_paid_usd": None, "good_causes_usd": 79100000.0, "payout_ratio_pct": None,
         "source_type": "annual_report", "source_url": "https://le1.ma",
         "notes": "Compulsory net profit contribution transferred to FNDS (FX ~10.0 MAD/USD)."},

        # Côte d'Ivoire LONACI
        {"operator_id": "ci_lonaci", "iso2": "CI", "fiscal_year": 2023, "currency_code": "XOF",
         "gross_sales_local": 518360000000.0, "prizes_paid_local": None, "good_causes_local": None,
         "gross_sales_usd": 854000000.0, "prizes_paid_usd": None, "good_causes_usd": None, "payout_ratio_pct": None,
         "source_type": "annual_report", "source_url": "https://gamblingtalk.net",
         "notes": "Annual turnover XOF 518.36B (+21.84% YoY); net income XOF 4.26B+."},
        {"operator_id": "ci_lonaci", "iso2": "CI", "fiscal_year": 2024, "currency_code": "XOF",
         "gross_sales_local": 561240000000.0, "prizes_paid_local": None, "good_causes_local": None,
         "gross_sales_usd": 930000000.0, "prizes_paid_usd": None, "good_causes_usd": None, "payout_ratio_pct": None,
         "source_type": "annual_report", "source_url": "https://igamingtoday.com",
         "notes": "Annual turnover XOF 561.24B (~$930M USD, +8.29% YoY)."},

        # Senegal LONASE
        {"operator_id": "sn_lonase", "iso2": "SN", "fiscal_year": 2022, "currency_code": "XOF",
         "gross_sales_local": 266000000000.0, "prizes_paid_local": None, "good_causes_local": None,
         "gross_sales_usd": 426000000.0, "prizes_paid_usd": None, "good_causes_usd": None, "payout_ratio_pct": None,
         "source_type": "other", "source_url": "https://www.gamebridge.io",
         "notes": "Reported record annual turnover XOF 266B following Lonase Bet digital rollout."},

        # Ghana NLA (KGL digital 5/90 channel)
        {"operator_id": "gh_nla", "iso2": "GH", "fiscal_year": 2022, "currency_code": "GHS",
         "gross_sales_local": None, "prizes_paid_local": None, "good_causes_local": 50000000.0,
         "gross_sales_usd": None, "prizes_paid_usd": None, "good_causes_usd": 6000000.0, "payout_ratio_pct": None,
         "source_type": "other", "source_url": "https://citinewsroom.com",
         "notes": "KGL Technology digital 5/90 partnership remittances to NLA (GHS 50M)."},
        {"operator_id": "gh_nla", "iso2": "GH", "fiscal_year": 2023, "currency_code": "GHS",
         "gross_sales_local": None, "prizes_paid_local": None, "good_causes_local": 96000000.0,
         "gross_sales_usd": None, "prizes_paid_usd": None, "good_causes_usd": 8400000.0, "payout_ratio_pct": None,
         "source_type": "other", "source_url": "https://citinewsroom.com",
         "notes": "KGL Technology digital 5/90 partnership remittances to NLA (GHS 96M)."},
        {"operator_id": "gh_nla", "iso2": "GH", "fiscal_year": 2024, "currency_code": "GHS",
         "gross_sales_local": 3000000000.0, "prizes_paid_local": 2000000000.0, "good_causes_local": 157000000.0,
         "gross_sales_usd": 200000000.0, "prizes_paid_usd": 133300000.0, "good_causes_usd": 10500000.0, "payout_ratio_pct": 66.7,
         "source_type": "other", "source_url": "https://citinewsroom.com",
         "notes": "KGL digital 5/90 channel reported ~GHS 3B gross turnover, >GHS 2B prizes paid, GHS 157M remitted to NLA (excludes retail kiosk sales)."},

        # Turkey Sisal Sans (2020 tender minimum guarantee)
        {"operator_id": "tr_milli_piyango_sisal", "iso2": "TR", "fiscal_year": 2020, "currency_code": "TRY",
         "gross_sales_local": 9320000000.0, "prizes_paid_local": None, "good_causes_local": None,
         "gross_sales_usd": 1330000000.0, "prizes_paid_usd": None, "good_causes_usd": None, "payout_ratio_pct": None,
         "source_type": "ministry_finance", "source_url": "https://www.aa.com.tr",
         "notes": "Turkey Wealth Fund concession contract minimum first-year guaranteed revenue commitment (TRY 9.32B)."},

        # Romania Loteria Romana
        {"operator_id": "ro_loteria_romana", "iso2": "RO", "fiscal_year": 2024, "currency_code": "RON",
         "gross_sales_local": 1443000000.0, "prizes_paid_local": None, "good_causes_local": None,
         "gross_sales_usd": 314000000.0, "prizes_paid_usd": None, "good_causes_usd": None, "payout_ratio_pct": None,
         "source_type": "ministry_finance", "source_url": "https://wall-street.ro",
         "notes": "FY2024 approved revenue projection RON 1.443B (preliminary gross profit RON 237.75M+)."},

        # Bulgaria Sports Totalizator
        {"operator_id": "bg_sports_totalizator", "iso2": "BG", "fiscal_year": 2023, "currency_code": "BGN",
         "gross_sales_local": 170030000.0, "prizes_paid_local": None, "good_causes_local": None,
         "gross_sales_usd": 94000000.0, "prizes_paid_usd": None, "good_causes_usd": None, "payout_ratio_pct": None,
         "source_type": "regulator_report", "source_url": "https://igamingtoday.com",
         "notes": "Actual total revenue BGN 170.03M (~€86.8M)."},
        {"operator_id": "bg_sports_totalizator", "iso2": "BG", "fiscal_year": 2024, "currency_code": "BGN",
         "gross_sales_local": 182640000.0, "prizes_paid_local": None, "good_causes_local": None,
         "gross_sales_usd": 101000000.0, "prizes_paid_usd": None, "good_causes_usd": None, "payout_ratio_pct": None,
         "source_type": "regulator_report", "source_url": "https://focusgn.com",
         "notes": "Actual total revenue BGN 182.64M (~€93.2M)."},

        # Malta IZI Group / National Lottery plc
        {"operator_id": "mt_national_lottery_izi", "iso2": "MT", "fiscal_year": 2023, "currency_code": "EUR",
         "gross_sales_local": 461000000.0, "prizes_paid_local": 391500000.0, "good_causes_local": None,
         "gross_sales_usd": 498000000.0, "prizes_paid_usd": 423000000.0, "good_causes_usd": None, "payout_ratio_pct": 84.9,
         "source_type": "annual_report", "source_url": "https://izigroup.com",
         "notes": "IZI Group FY2023 (ended June 30, 2023): €461M turnover, €69.5M GGR (National Lottery plc majority share plus land-based casino)."},
        {"operator_id": "mt_national_lottery_izi", "iso2": "MT", "fiscal_year": 2024, "currency_code": "EUR",
         "gross_sales_local": 569000000.0, "prizes_paid_local": 482500000.0, "good_causes_local": None,
         "gross_sales_usd": 615000000.0, "prizes_paid_usd": 521500000.0, "good_causes_usd": None, "payout_ratio_pct": 84.8,
         "source_type": "annual_report", "source_url": "https://izigroup.com",
         "notes": "IZI Group FY2024 (ended June 30, 2024): €569M turnover (+23% YoY), €86.5M GGR (+25% YoY)."},

        # Cyprus OPAP Cyprus
        {"operator_id": "cy_opap_cyprus", "iso2": "CY", "fiscal_year": 2024, "currency_code": "EUR",
         "gross_sales_local": 104097568.0, "prizes_paid_local": None, "good_causes_local": None,
         "gross_sales_usd": 112600000.0, "prizes_paid_usd": None, "good_causes_usd": None, "payout_ratio_pct": None,
         "source_type": "annual_report", "source_url": "https://www.opap.gr",
         "notes": "OPAP Cyprus Ltd audited FY2024 revenue €104,097,568; net profit €6,003,393."},
    ]


def build_games_and_regimes() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    games: list[dict[str, Any]] = []
    regimes: list[dict[str, Any]] = []

    def add_game(**kw: Any) -> None:
        games.append(kw)

    def add_regime(
        rid: str, gid: str, eff_from: str, eff_to: str | None,
        k: int | None, n: int | None, mmin: int | None, mmax: int | None,
        bk: int, bn: int, bsame: bool, bmin: int | None, bmax: int | None,
        tspace: int | None, odds: int | None, price: float | None, curr: str,
        notes: str, url: str,
    ) -> None:
        regimes.append({
            "regime_id": rid, "game_id": gid, "effective_from": eff_from, "effective_to": eff_to,
            "main_pick_k": k, "main_pool_n": n, "main_min_val": mmin, "main_max_val": mmax,
            "bonus_pick_m": bk, "bonus_pool_b": bn, "bonus_from_same_pool": bsame,
            "bonus_min_val": bmin, "bonus_max_val": bmax, "ticket_space_size": tspace,
            "jackpot_odds_denominator": odds, "ticket_price_local": price, "currency_code": curr,
            "change_notes": notes, "source_url": url,
        })

    # === 1. SOUTH AFRICA (6 games in draws.parquet) ===
    add_game(
        game_id="za_lotto", operator_id="za_ithuba_national_lottery", iso2="ZA",
        game_name="South Africa Lotto", native_name="LOTTO", is_national_flagship=True,
        mechanic_family="matrix_plus_bonus", draw_mechanism="mixed_historical",
        launch_year=2000, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=6, current_main_pool_n=58, current_bonus_pick_m=1, current_bonus_pool_b=58,
        bonus_from_same_pool=True, ticket_space_size=None, jackpot_odds_denominator=math.comb(58, 6),
        ticket_price_local=5.0, ticket_price_currency="ZAR", ticket_price_usd=0.28, nominal_rtp_pct=48.0,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=110000000.0, record_jackpot_currency="ZAR",
        record_jackpot_usd=7800000.0, record_jackpot_date="2018-01-27", annual_prize_pool_usd=None,
        tradition_and_context="South Africa's flagship national draw since March 11, 2000. Evolved through three distinct matrices: 6/49 (2000–2017), 6/52 (2017–2025), and 6/58 (from Sept 21, 2025).",
        source_urls="https://www.nationallottery.co.za|https://www.africanlottery.net/download/sa_lotto.csv"
    )
    add_regime("za_lotto_r01", "za_lotto", "2000-03-11", "2017-07-29", 6, 49, 1, 49, 1, 49, True, 1, 49, None, math.comb(49, 6), 3.5, "ZAR", "Original 6/49 + 1 same-pool bonus ball regime.", "https://www.africanlottery.net/download/sa_lotto.csv")
    add_regime("za_lotto_r02", "za_lotto", "2017-08-02", "2025-09-20", 6, 52, 1, 52, 1, 52, True, 1, 52, None, math.comb(52, 6), 5.0, "ZAR", "Matrix expanded from 49 to 52 balls effective July 30, 2017 (first draw Aug 2, 2017).", "https://www.africanlottery.net/download/sa_lotto.csv")
    add_regime("za_lotto_r03", "za_lotto", "2025-09-24", None, 6, 58, 1, 58, 1, 58, True, 1, 58, None, math.comb(58, 6), 5.0, "ZAR", "Matrix expanded from 52 to 58 balls effective September 21, 2025 (first draw Sept 24, 2025, Draw #2579).", "https://www.africanlottery.net/download/sa_lotto.csv")

    add_game(
        game_id="za_lotto_plus_1", operator_id="za_ithuba_national_lottery", iso2="ZA",
        game_name="South Africa Lotto Plus 1", native_name="LOTTO PLUS 1", is_national_flagship=False,
        mechanic_family="matrix_plus_bonus", draw_mechanism="mixed_historical",
        launch_year=2003, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=6, current_main_pool_n=58, current_bonus_pick_m=1, current_bonus_pool_b=58,
        bonus_from_same_pool=True, ticket_space_size=None, jackpot_odds_denominator=math.comb(58, 6),
        ticket_price_local=2.5, ticket_price_currency="ZAR", ticket_price_usd=0.14, nominal_rtp_pct=48.0,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency=None,
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Supplementary add-on draw launched Nov 26, 2003 following exact same 6/49 -> 6/52 -> 6/58 matrix regimes as SA Lotto.",
        source_urls="https://www.africanlottery.net/download/sa_lotto_plus_1.csv"
    )
    add_regime("za_lotto_plus_1_r01", "za_lotto_plus_1", "2003-11-26", "2017-07-29", 6, 49, 1, 49, 1, 49, True, 1, 49, None, math.comb(49, 6), 2.5, "ZAR", "Original 6/49+1 regime.", "https://www.africanlottery.net/download/sa_lotto_plus_1.csv")
    add_regime("za_lotto_plus_1_r02", "za_lotto_plus_1", "2017-08-02", "2025-09-20", 6, 52, 1, 52, 1, 52, True, 1, 52, None, math.comb(52, 6), 2.5, "ZAR", "Expanded to 6/52+1.", "https://www.africanlottery.net/download/sa_lotto_plus_1.csv")
    add_regime("za_lotto_plus_1_r03", "za_lotto_plus_1", "2025-09-24", None, 6, 58, 1, 58, 1, 58, True, 1, 58, None, math.comb(58, 6), 2.5, "ZAR", "Expanded to 6/58+1 effective Sept 21, 2025.", "https://www.africanlottery.net/download/sa_lotto_plus_1.csv")

    add_game(
        game_id="za_lotto_plus_2", operator_id="za_ithuba_national_lottery", iso2="ZA",
        game_name="South Africa Lotto Plus 2", native_name="LOTTO PLUS 2", is_national_flagship=False,
        mechanic_family="matrix_plus_bonus", draw_mechanism="mixed_historical",
        launch_year=2017, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=6, current_main_pool_n=58, current_bonus_pick_m=1, current_bonus_pool_b=58,
        bonus_from_same_pool=True, ticket_space_size=None, jackpot_odds_denominator=math.comb(58, 6),
        ticket_price_local=2.5, ticket_price_currency="ZAR", ticket_price_usd=0.14, nominal_rtp_pct=48.0,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency=None,
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Second add-on Lotto draw introduced Aug 2, 2017 alongside the 6/52 transition, later expanded to 6/58 in Sept 2025.",
        source_urls="https://www.africanlottery.net/download/sa_lotto_plus_2.csv"
    )
    add_regime("za_lotto_plus_2_r01", "za_lotto_plus_2", "2017-08-02", "2025-09-20", 6, 52, 1, 52, 1, 52, True, 1, 52, None, math.comb(52, 6), 2.5, "ZAR", "Initial 6/52+1 regime.", "https://www.africanlottery.net/download/sa_lotto_plus_2.csv")
    add_regime("za_lotto_plus_2_r02", "za_lotto_plus_2", "2025-09-24", None, 6, 58, 1, 58, 1, 58, True, 1, 58, None, math.comb(58, 6), 2.5, "ZAR", "Expanded to 6/58+1 effective Sept 21, 2025.", "https://www.africanlottery.net/download/sa_lotto_plus_2.csv")

    add_game(
        game_id="za_powerball", operator_id="za_ithuba_national_lottery", iso2="ZA",
        game_name="South Africa PowerBall", native_name="PowerBall", is_national_flagship=True,
        mechanic_family="matrix_plus_bonus", draw_mechanism="mixed_historical",
        launch_year=2009, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=5, current_main_pool_n=50, current_bonus_pick_m=1, current_bonus_pool_b=20,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(50, 5) * 20,
        ticket_price_local=5.0, ticket_price_currency="ZAR", ticket_price_usd=0.28, nominal_rtp_pct=48.0,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=232000000.0, record_jackpot_currency="ZAR",
        record_jackpot_usd=16500000.0, record_jackpot_date="2019-02-19", annual_prize_pool_usd=None,
        tradition_and_context="Launched Oct 23, 2009; Africa's highest-jackpot draw game (R232M single-ticket win Feb 2019). Globally famous for the Dec 1, 2020 consecutive draw 5-6-7-8-9 + PB 10 (drawn as 8,5,9,7,6+10 on RNG2) with 20 jackpot winners.",
        source_urls="https://www.nationallottery.co.za|https://www.africanlottery.net/download/sa_powerball.csv"
    )
    add_regime("za_powerball_r01", "za_powerball", "2009-10-23", "2018-06-15", 5, 45, 1, 45, 1, 20, False, 1, 20, None, math.comb(45, 5) * 20, 5.0, "ZAR", "Original 5/45 + 1/20 PowerBall matrix.", "https://www.africanlottery.net/download/sa_powerball.csv")
    add_regime("za_powerball_r02", "za_powerball", "2018-06-19", None, 5, 50, 1, 50, 1, 20, False, 1, 20, None, math.comb(50, 5) * 20, 5.0, "ZAR", "Expanded from 5/45 to 5/50 + 1/20 effective June 16, 2018 (first draw June 19, 2018; first >45 ball June 26, 2018).", "https://www.africanlottery.net/download/sa_powerball.csv")

    add_game(
        game_id="za_powerball_plus", operator_id="za_ithuba_national_lottery", iso2="ZA",
        game_name="South Africa PowerBall Plus", native_name="PowerBall PLUS", is_national_flagship=False,
        mechanic_family="matrix_plus_bonus", draw_mechanism="mixed_historical",
        launch_year=2015, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=5, current_main_pool_n=50, current_bonus_pick_m=1, current_bonus_pool_b=20,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(50, 5) * 20,
        ticket_price_local=2.5, ticket_price_currency="ZAR", ticket_price_usd=0.14, nominal_rtp_pct=48.0,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency=None,
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Add-on PowerBall draw launched Dec 1, 2015; transitioned from 5/45+1/20 to 5/50+1/20 in June 2018.",
        source_urls="https://www.africanlottery.net/download/sa_powerball_plus.csv"
    )
    add_regime("za_powerball_plus_r01", "za_powerball_plus", "2015-12-01", "2018-06-15", 5, 45, 1, 45, 1, 20, False, 1, 20, None, math.comb(45, 5) * 20, 2.5, "ZAR", "Initial 5/45+1/20 regime.", "https://www.africanlottery.net/download/sa_powerball_plus.csv")
    add_regime("za_powerball_plus_r02", "za_powerball_plus", "2018-06-19", None, 5, 50, 1, 50, 1, 20, False, 1, 20, None, math.comb(50, 5) * 20, 2.5, "ZAR", "Expanded to 5/50+1/20 effective June 16, 2018.", "https://www.africanlottery.net/download/sa_powerball_plus.csv")

    add_game(
        game_id="za_daily_lotto", operator_id="za_ithuba_national_lottery", iso2="ZA",
        game_name="South Africa Daily Lotto", native_name="DAILY LOTTO", is_national_flagship=True,
        mechanic_family="matrix_draw", draw_mechanism="digital_rng",
        launch_year=2019, end_year=None, status="active", draw_frequency="daily",
        current_main_pick_k=5, current_main_pool_n=36, current_bonus_pick_m=0, current_bonus_pool_b=0,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(36, 5),
        ticket_price_local=3.0, ticket_price_currency="ZAR", ticket_price_usd=0.17, nominal_rtp_pct=50.0,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency=None,
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Daily 5/36 must-be-won rolldown jackpot draw launched March 10, 2019 (RNG-drawn every night, R3 play); hugely popular everyday game in South Africa.",
        source_urls="https://www.africanlottery.net/download/sa_daily_lotto.csv"
    )
    add_regime("za_daily_lotto_r01", "za_daily_lotto", "2019-03-10", None, 5, 36, 1, 36, 0, 0, False, None, None, None, math.comb(36, 5), 3.0, "ZAR", "5/36 daily rolldown draw since launch.", "https://www.africanlottery.net/download/sa_daily_lotto.csv")

    # === 2. GHANA (9 NLA 5/90 games in draws.parquet) ===
    gh_specs = [
        ("gh_national_weekly", "Ghana National Weekly Lotto (5/90)", "National Weekly Lotto", True, "weekly", 1962),
        ("gh_monday_special", "Ghana Monday Special (5/90)", "Monday Special", True, "weekly", 2006),
        ("gh_lucky_tuesday", "Ghana Lucky Tuesday (5/90)", "Lucky Tuesday", True, "weekly", 2006),
        ("gh_midweek", "Ghana Midweek Lotto (5/90)", "Midweek", True, "weekly", 2006),
        ("gh_fortune_thursday", "Ghana Fortune Thursday (5/90)", "Fortune Thursday", True, "weekly", 2006),
        ("gh_friday_bonanza", "Ghana Friday Bonanza (5/90)", "Friday Bonanza", True, "weekly", 2006),
        ("gh_sunday_aseda", "Ghana Sunday Aseda (5/90)", "Sunday Aseda", False, "weekly", 2022),
        ("gh_noon_rush", "Ghana Noon Rush (5/90)", "Noon Rush", False, "daily", 2023),
        ("gh_vag_590", "Ghana VAG Lotto (5/90)", "VAG Lotto", False, "daily", 2021),
    ]
    for gid, gname, native, flag, freq, lyr in gh_specs:
        add_game(
            game_id=gid, operator_id="gh_nla", iso2="GH",
            game_name=gname, native_name=native, is_national_flagship=flag,
            mechanic_family="matrix_draw", draw_mechanism="mechanical_air_mix",
            launch_year=lyr, end_year=None, status="active", draw_frequency=freq,
            current_main_pick_k=5, current_main_pool_n=90, current_bonus_pick_m=0, current_bonus_pool_b=0,
            bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(90, 5),
            ticket_price_local=1.0, ticket_price_currency="GHS", ticket_price_usd=0.07, nominal_rtp_pct=None,
            jackpot_structure="fixed_prize_table", record_jackpot_local=None, record_jackpot_currency=None,
            record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
            tradition_and_context="Classic West African 5/90 draw operated by Ghana's National Lottery Authority (NLA); players wager on 1-Direct, 2-Sure (240x), 3-Direct (2,100x), 4-Direct (6,000x), or 5-Direct (44,000x) fixed odds.",
            source_urls="https://www.nla.com.gh|https://www.nla.com.gh/api/public/winning/past"
        )
        add_regime(f"{gid}_r01", gid, f"{lyr}-01-01", None, 5, 90, 1, 90, 0, 0, False, None, None, None, math.comb(90, 5), 1.0, "GHS", "Standard West African 5/90 matrix (5 winning balls from 1–90).", "https://www.nla.com.gh/api/public/winning/past")

    # === 3. ISRAEL (2 games in draws.parquet, with 9 regimes for il_lotto!) ===
    add_game(
        game_id="il_lotto", operator_id="il_mifal_hapayis", iso2="IL",
        game_name="Israel Lotto (Mifal HaPayis)", native_name="לוטו (מפעל הפיס)", is_national_flagship=True,
        mechanic_family="matrix_plus_bonus", draw_mechanism="mechanical_air_mix",
        launch_year=1968, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=6, current_main_pool_n=37, current_bonus_pick_m=1, current_bonus_pool_b=7,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(37, 6) * 7,
        ticket_price_local=6.0, ticket_price_currency="ILS", ticket_price_usd=1.65, nominal_rtp_pct=60.0,
        jackpot_structure="capped_rollover", record_jackpot_local=80000000.0, record_jackpot_currency="ILS",
        record_jackpot_usd=22000000.0, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Flagship Israeli national draw running continuously since September 3, 1968 across nine empirically documented matrix regimes (6/39 -> 6/40 -> 6/42 -> 6/45 -> 6/49+1 -> 6/45+1 -> 6/34+1/10 -> 6/37+1/8 -> 6/37+1/7 Strong Number).",
        source_urls="https://www.pais.co.il|https://www.lotteryextreme.com/israel/lotto-results"
    )
    add_regime("il_lotto_r01", "il_lotto", "1968-09-03", "1982-01-12", 6, 39, 1, 39, 0, 0, False, None, None, None, math.comb(39, 6), None, "ILS", "Original 6/39 matrix verified from 1968–1982 draws.", "https://www.pais.co.il")
    add_regime("il_lotto_r02", "il_lotto", "1982-01-19", "1986-06-10", 6, 40, 1, 40, 0, 0, False, None, None, None, math.comb(40, 6), None, "ILS", "Expanded to 6/40 matrix (first ball 40 drawn 1982-01-19).", "https://www.pais.co.il")
    add_regime("il_lotto_r03", "il_lotto", "1986-06-17", "1990-11-06", 6, 42, 1, 42, 0, 0, False, None, None, None, math.comb(42, 6), None, "ILS", "Expanded to 6/42 matrix (first ball >40 drawn 1986-06-17).", "https://www.pais.co.il")
    add_regime("il_lotto_r04", "il_lotto", "1990-11-13", "1993-09-14", 6, 45, 1, 45, 0, 0, False, None, None, None, math.comb(45, 6), None, "ILS", "Expanded to 6/45 matrix (first ball >42 drawn 1990-11-13).", "https://www.pais.co.il")
    add_regime("il_lotto_r05", "il_lotto", "1993-09-21", "2000-07-04", 6, 49, 1, 49, 1, 49, True, 1, 49, None, math.comb(49, 6), None, "ILS", "Expanded to 6/49 + 1 same-pool bonus ball (first >45 drawn 1993-09-21; last >45 drawn 2000-07-04).", "https://www.pais.co.il")
    add_regime("il_lotto_r06", "il_lotto", "2000-07-07", "2004-03-09", 6, 45, 1, 45, 1, 45, True, 1, 45, None, math.comb(45, 6), None, "ILS", "Reduced back to 6/45 + 1 same-pool bonus ball (2000-07 to 2004-03-09).", "https://www.pais.co.il")
    add_regime("il_lotto_r07", "il_lotto", "2004-03-12", "2009-02-24", 6, 34, 1, 34, 1, 10, False, 1, 10, None, math.comb(34, 6) * 10, None, "ILS", "Introduced separate Strong Number (1/10) with 6/34 main pool (Draw #1464 on 2004-03-12 to 2009-02-24).", "https://www.pais.co.il")
    add_regime("il_lotto_r08", "il_lotto", "2009-02-28", "2011-03-01", 6, 37, 1, 37, 1, 8, False, 1, 8, None, math.comb(37, 6) * 8, None, "ILS", "'New Lotto' launch: 6/37 + Strong Number 1/8 (Draw #2013 on 2009-02-28 through Draw #2233 on 2011-03-01).", "https://www.pais.co.il")
    add_regime("il_lotto_r09", "il_lotto", "2011-03-05", None, 6, 37, 1, 37, 1, 7, False, 1, 7, None, math.comb(37, 6) * 7, 6.0, "ILS", "Current matrix: 6/37 + Strong Number 1/7 (odds 1 in 16,273,488).", "https://www.pais.co.il")

    add_game(
        game_id="il_777", operator_id="il_mifal_hapayis", iso2="IL",
        game_name="Israel 777 (Mifal HaPayis)", native_name="777", is_national_flagship=False,
        mechanic_family="keno_style", draw_mechanism="mechanical_air_mix",
        launch_year=1999, end_year=None, status="active", draw_frequency="twice_daily",
        current_main_pick_k=17, current_main_pool_n=70, current_bonus_pick_m=0, current_bonus_pool_b=0,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=None,
        ticket_price_local=7.0, ticket_price_currency="ILS", ticket_price_usd=1.9, nominal_rtp_pct=60.0,
        jackpot_structure="fixed_prize_table", record_jackpot_local=70000.0, record_jackpot_currency="ILS",
        record_jackpot_usd=19000.0, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Twice-daily Keno-style Mifal HaPayis game where 17 balls are drawn from 70 and players select 7 numbers.",
        source_urls="https://www.pais.co.il"
    )
    add_regime("il_777_r01", "il_777", "1999-01-01", None, 17, 70, 1, 70, 0, 0, False, None, None, None, None, 7.0, "ILS", "17 balls drawn from 1–70; player picks 7.", "https://www.pais.co.il")

    # === 4. TURKEY (5 games in draws.parquet) ===
    add_game(
        game_id="tr_sayisal_loto", operator_id="tr_milli_piyango_sisal", iso2="TR",
        game_name="Turkey Çılgın Sayısal Loto (formerly Sayısal Loto)", native_name="Çılgın Sayısal Loto", is_national_flagship=True,
        mechanic_family="matrix_plus_bonus", draw_mechanism="mechanical_air_mix",
        launch_year=1996, end_year=None, status="active", draw_frequency="three_times_weekly",
        current_main_pick_k=6, current_main_pool_n=90, current_bonus_pick_m=1, current_bonus_pool_b=90,
        bonus_from_same_pool=True, ticket_space_size=None, jackpot_odds_denominator=math.comb(90, 6),
        ticket_price_local=20.0, ticket_price_currency="TRY", ticket_price_usd=0.55, nominal_rtp_pct=None,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency="TRY",
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Launched Nov 16, 1996 as classic 6/49 Sayısal Loto; controversially overhauled by Sisal Şans on Aug 3, 2020 into Italy SuperEnalotto-inspired 6/90 + Joker + optional SüperStar (1-in-622,614,630 jackpot odds!).",
        source_urls="https://www.millipiyangoonline.com|https://www.lotobak.com.tr/veri/cilgin-sayisal-loto/tum.csv"
    )
    add_regime("tr_sayisal_loto_r01", "tr_sayisal_loto", "1996-11-16", "2020-07-31", 6, 49, 1, 49, 0, 0, False, None, None, None, math.comb(49, 6), None, "TRY", "Classic Sayısal Loto 6/49 under state MPİ administration.", "https://github.com/mkozturk/sayisal-loto")
    add_regime("tr_sayisal_loto_r02", "tr_sayisal_loto", "2020-08-03", None, 6, 90, 1, 90, 1, 90, True, 1, 90, None, math.comb(90, 6), 20.0, "TRY", "Rebranded Çılgın Sayısal Loto under Sisal Şans: 6/90 + 1 same-pool Joker + separate 1/90 SüperStar add-on (since Sept 2021).", "https://www.lotobak.com.tr/veri/cilgin-sayisal-loto/tum.csv")

    add_game(
        game_id="tr_super_loto", operator_id="tr_milli_piyango_sisal", iso2="TR",
        game_name="Turkey Süper Loto", native_name="Süper Loto", is_national_flagship=True,
        mechanic_family="matrix_draw", draw_mechanism="mechanical_air_mix",
        launch_year=2007, end_year=None, status="active", draw_frequency="three_times_weekly",
        current_main_pick_k=6, current_main_pool_n=60, current_bonus_pick_m=0, current_bonus_pool_b=0,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(60, 6),
        ticket_price_local=20.0, ticket_price_currency="TRY", ticket_price_usd=0.55, nominal_rtp_pct=None,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=1291101375.48, record_jackpot_currency="TRY",
        record_jackpot_usd=36000000.0, record_jackpot_date="2026-12-20", annual_prize_pool_usd=None,
        tradition_and_context="Launched Oct 25, 2007 as 6/54; expanded to 6/60 three times weekly under Sisal Şans on Aug 2, 2020, generating billion-lira rollovers.",
        source_urls="https://www.lotobak.com.tr/veri/super-loto/tum.csv"
    )
    add_regime("tr_super_loto_r01", "tr_super_loto", "2007-10-25", "2020-07-30", 6, 54, 1, 54, 0, 0, False, None, None, None, math.comb(54, 6), None, "TRY", "Original 6/54 weekly Süper Loto.", "https://www.millipiyangoonline.com")
    add_regime("tr_super_loto_r02", "tr_super_loto", "2020-08-02", None, 6, 60, 1, 60, 0, 0, False, None, None, None, math.comb(60, 6), 20.0, "TRY", "Expanded to 6/60 thrice-weekly under Sisal Şans.", "https://www.lotobak.com.tr/veri/super-loto/tum.csv")

    add_game(
        game_id="tr_sans_topu", operator_id="tr_milli_piyango_sisal", iso2="TR",
        game_name="Turkey Şans Topu", native_name="Şans Topu", is_national_flagship=False,
        mechanic_family="matrix_plus_bonus", draw_mechanism="mechanical_air_mix",
        launch_year=2001, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=5, current_main_pool_n=34, current_bonus_pick_m=1, current_bonus_pool_b=14,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(34, 5) * 14,
        ticket_price_local=10.0, ticket_price_currency="TRY", ticket_price_usd=0.28, nominal_rtp_pct=None,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency="TRY",
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Popular dual-drum Turkish lottery launched June 14, 2001 (5/34 + 1/14) offering far more frequent jackpot wins than 6/90.",
        source_urls="https://www.lotobak.com.tr/veri/sans-topu/tum.csv"
    )
    add_regime("tr_sans_topu_r01", "tr_sans_topu", "2001-06-14", None, 5, 34, 1, 34, 1, 14, False, 1, 14, None, math.comb(34, 5) * 14, 10.0, "TRY", "5/34 + 1/14 dual-drum matrix.", "https://www.lotobak.com.tr/veri/sans-topu/tum.csv")

    add_game(
        game_id="tr_on_numara", operator_id="tr_milli_piyango_sisal", iso2="TR",
        game_name="Turkey On Numara", native_name="On Numara", is_national_flagship=False,
        mechanic_family="keno_style", draw_mechanism="mechanical_air_mix",
        launch_year=2002, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=22, current_main_pool_n=80, current_bonus_pick_m=0, current_bonus_pool_b=0,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=2546203,
        ticket_price_local=10.0, ticket_price_currency="TRY", ticket_price_usd=0.28, nominal_rtp_pct=None,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency="TRY",
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Keno-style Turkish national game launched Aug 6, 2002: 22 numbers drawn from 80, players select 10 and win matching 10, 9, 8, 7, 6, or 0 numbers.",
        source_urls="https://www.lotobak.com.tr/veri/on-numara/tum.csv"
    )
    add_regime("tr_on_numara_r01", "tr_on_numara", "2002-08-06", None, 22, 80, 1, 80, 0, 0, False, None, None, None, 2546203, 10.0, "TRY", "22 numbers drawn from 1–80; top prize matches 10 of 10 chosen (1 in C(80,10)/C(22,10) ≈ 2,546,203).", "https://www.lotobak.com.tr/veri/on-numara/tum.csv")

    add_game(
        game_id="tr_milli_piyango", operator_id="tr_milli_piyango_sisal", iso2="TR",
        game_name="Milli Piyango (incl. Yılbaşı Özel Çekilişi)", native_name="Milli Piyango", is_national_flagship=True,
        mechanic_family="passive_raffle_ticket", draw_mechanism="mechanical_air_mix",
        launch_year=1939, end_year=None, status="active", draw_frequency="bimonthly",
        current_main_pick_k=None, current_main_pool_n=None, current_bonus_pick_m=0, current_bonus_pool_b=0,
        bonus_from_same_pool=False, ticket_space_size=10000000, jackpot_odds_denominator=10000000,
        ticket_price_local=600.0, ticket_price_currency="TRY", ticket_price_usd=16.5, nominal_rtp_pct=None,
        jackpot_structure="fixed_prize_table", record_jackpot_local=800000000.0, record_jackpot_currency="TRY",
        record_jackpot_usd=22500000.0, record_jackpot_date="2025-12-31", annual_prize_pool_usd=None,
        tradition_and_context="Turkey's oldest and most iconic passive ticket lottery (est. 1939), sold in full, half (yarım), and quarter (çeyrek) shares; the Dec 31 Yılbaşı Özel Çekilişi is Turkey's cultural counterpart to Spain's El Gordo.",
        source_urls="https://www.lotobak.com.tr/veri/milli-piyango/tum.csv"
    )
    add_regime("tr_milli_piyango_r01", "tr_milli_piyango", "2020-08-09", None, None, None, None, None, 0, 0, False, None, None, 10000000, 10000000, None, "TRY", "6-digit regular draws (1,000,000 ticket space) and 7-digit Yılbaşı / Republic Day special draws (10,000,000 ticket space).", "https://www.lotobak.com.tr/veri/milli-piyango/tum.csv")

    # === 5. LEBANON ===
    add_game(
        game_id="lb_loto_libanais", operator_id="lb_lldj", iso2="LB",
        game_name="Loto Libanais", native_name="اللوتو اللبناني (Loto Libanais)", is_national_flagship=True,
        mechanic_family="matrix_plus_bonus", draw_mechanism="mechanical_air_mix",
        launch_year=2002, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=6, current_main_pool_n=42, current_bonus_pick_m=1, current_bonus_pool_b=42,
        bonus_from_same_pool=True, ticket_space_size=None, jackpot_odds_denominator=math.comb(42, 6),
        ticket_price_local=None, ticket_price_currency="LBP", ticket_price_usd=None, nominal_rtp_pct=None,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency="LBP",
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Lebanon's iconic twice-weekly 6/42 + 1 bonus ball draw operated by LLDJ continuously since Draw #1 on September 12, 2002.",
        source_urls="https://www.lldj.com|https://github.com/husseinelsaadii/scrap-loto-libanais-data"
    )
    add_regime("lb_loto_libanais_r01", "lb_loto_libanais", "2002-09-12", None, 6, 42, 1, 42, 1, 42, True, 1, 42, None, math.comb(42, 6), None, "LBP", "Unchanged 6/42 + 1 same-pool bonus ball matrix from Draw #1 (2002-09-12) to present.", "https://www.lldj.com")

    # === 6. UAE ===
    add_game(
        game_id="ae_lucky_day", operator_id="ae_the_uae_lottery", iso2="AE",
        game_name="The UAE Lottery — Lucky Day", native_name="يوم الحظ (Lucky Day)", is_national_flagship=True,
        mechanic_family="matrix_plus_bonus", draw_mechanism="mechanical_air_mix",
        launch_year=2024, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=6, current_main_pool_n=31, current_bonus_pick_m=1, current_bonus_pool_b=12,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(31, 6) * 12,
        ticket_price_local=50.0, ticket_price_currency="AED", ticket_price_usd=13.61, nominal_rtp_pct=None,
        jackpot_structure="fixed_prize_table", record_jackpot_local=100000000.0, record_jackpot_currency="AED",
        record_jackpot_usd=27230000.0, record_jackpot_date="2024-12-14", annual_prize_pool_usd=None,
        tradition_and_context="First federally licensed lottery draw in the UAE (GCGRA), launched Dec 14, 2024 with a calendar-themed 6/31 ('Days') + 1/12 ('Month') matrix (1-in-8,835,372 top-prize odds) and AED 100M inaugural grand prize.",
        source_urls="https://www.theuaelottery.ae|https://en.lottolyzer.com/history/united-arab-emirates/lucky-day/page/1/per-page/50/summary-view"
    )
    add_regime("ae_lucky_day_r01", "ae_lucky_day", "2024-12-14", None, 6, 31, 1, 31, 1, 12, False, 1, 12, None, math.comb(31, 6) * 12, 50.0, "AED", "Calendar matrix: 6 Days (1–31) + 1 Month (1–12); moved from biweekly/weekly to twice-weekly schedule.", "https://www.theuaelottery.ae")

    # === 7. ROMANIA (3 games in draws.parquet) ===
    add_game(
        game_id="ro_loto_6_49", operator_id="ro_loteria_romana", iso2="RO",
        game_name="Romania Loto 6/49", native_name="Loto 6/49", is_national_flagship=True,
        mechanic_family="matrix_draw", draw_mechanism="mechanical_air_mix",
        launch_year=1993, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=6, current_main_pool_n=49, current_bonus_pick_m=0, current_bonus_pool_b=0,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(49, 6),
        ticket_price_local=7.0, ticket_price_currency="RON", ticket_price_usd=1.52, nominal_rtp_pct=None,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=50096011.76, record_jackpot_currency="RON",
        record_jackpot_usd=10900000.0, record_jackpot_date="2023-06-25", annual_prize_pool_usd=None,
        tradition_and_context="Romania's flagship national draw launched August 8, 1993; held every Thursday and Sunday with an unchanged 6/49 matrix for over 33 years.",
        source_urls="https://www.loto.ro|https://www.loto49.ro"
    )
    add_regime("ro_loto_6_49_r01", "ro_loto_6_49", "1993-08-08", None, 6, 49, 1, 49, 0, 0, False, None, None, None, math.comb(49, 6), 7.0, "RON", "Unchanged 6/49 matrix since inaugural draw on August 8, 1993.", "https://www.loto49.ro")

    add_game(
        game_id="ro_loto_5_40", operator_id="ro_loteria_romana", iso2="RO",
        game_name="Romania Loto 5/40", native_name="Loto 5/40", is_national_flagship=False,
        mechanic_family="matrix_draw", draw_mechanism="mechanical_air_mix",
        launch_year=1995, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=6, current_main_pool_n=40, current_bonus_pick_m=0, current_bonus_pool_b=0,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(40, 5),
        ticket_price_local=4.0, ticket_price_currency="RON", ticket_price_usd=0.87, nominal_rtp_pct=None,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency="RON",
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Unique Romanian game launched Jan 12, 1995 where 6 balls are drawn from 40: Category 1 requires matching the first 5 balls drawn (1 in 658,008), while Category 2 allows matching any 5 of the 6 drawn balls.",
        source_urls="https://www.loto.ro|https://www.loto49.ro/arhiva-superloto.php"
    )
    add_regime("ro_loto_5_40_r01", "ro_loto_5_40", "1995-01-12", None, 6, 40, 1, 40, 0, 0, False, None, None, None, math.comb(40, 5), 4.0, "RON", "6 balls drawn from 1–40 in sequence; Cat 1 matches first 5 drawn.", "https://www.loto49.ro/arhiva-superloto.php")

    add_game(
        game_id="ro_joker", operator_id="ro_loteria_romana", iso2="RO",
        game_name="Romania Joker", native_name="Joker", is_national_flagship=True,
        mechanic_family="matrix_plus_bonus", draw_mechanism="mechanical_air_mix",
        launch_year=2000, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=5, current_main_pool_n=45, current_bonus_pick_m=1, current_bonus_pool_b=20,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(45, 5) * 20,
        ticket_price_local=6.0, ticket_price_currency="RON", ticket_price_usd=1.30, nominal_rtp_pct=None,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency="RON",
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="High-jackpot dual-drum Romanian draw (5/45 + 1/20 Joker) modeled on Powerball/Tzoker.",
        source_urls="https://www.loto.ro|https://www.loto49.ro/arhiva-joker.php"
    )
    add_regime("ro_joker_r01", "ro_joker", "2000-04-01", None, 5, 45, 1, 45, 1, 20, False, 1, 20, None, math.comb(45, 5) * 20, 6.0, "RON", "5/45 + 1/20 dual-drum matrix.", "https://www.loto49.ro/arhiva-joker.php")

    # === 8. BULGARIA (1 in draws.parquet + 6/42 flagship) ===
    add_game(
        game_id="bg_toto_6_49", operator_id="bg_sports_totalizator", iso2="BG",
        game_name="Bulgaria Toto 2 6/49", native_name="Тото 2 6 от 49", is_national_flagship=True,
        mechanic_family="matrix_draw", draw_mechanism="mechanical_air_mix",
        launch_year=1957, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=6, current_main_pool_n=49, current_bonus_pick_m=0, current_bonus_pool_b=0,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(49, 6),
        ticket_price_local=1.5, ticket_price_currency="BGN", ticket_price_usd=0.83, nominal_rtp_pct=50.0,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency="BGN",
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="One of Eastern Europe's oldest continuous 6/49 lotteries (running since Dec 1957 under Bulgarian Sports Totalizator).",
        source_urls="https://www.toto.bg|https://en.lottolyzer.com/history/bulgaria/toto-2-6_slash_49/page/1/per-page/50/summary-view"
    )
    add_regime("bg_toto_6_49_r01", "bg_toto_6_49", "1957-12-29", None, 6, 49, 1, 49, 0, 0, False, None, None, None, math.comb(49, 6), 1.5, "BGN", "Classic 6/49 matrix.", "https://www.toto.bg")

    add_game(
        game_id="bg_toto_6_42", operator_id="bg_sports_totalizator", iso2="BG",
        game_name="Bulgaria Toto 2 6/42", native_name="Тото 2 6 от 42", is_national_flagship=False,
        mechanic_family="matrix_draw", draw_mechanism="mechanical_air_mix",
        launch_year=1972, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=6, current_main_pool_n=42, current_bonus_pick_m=0, current_bonus_pool_b=0,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(42, 6),
        ticket_price_local=1.0, ticket_price_currency="BGN", ticket_price_usd=0.55, nominal_rtp_pct=50.0,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency="BGN",
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Globally famous for the September 6 and September 10, 2009 consecutive exact repeat of 4-15-23-24-35-42 (1-in-5,245,786 single-draw match, 18 jackpot winners on Sept 10; cleared of rigging by state inquiry).",
        source_urls="https://www.toto.bg|https://www.iflscience.com"
    )
    add_regime("bg_toto_6_42_r01", "bg_toto_6_42", "1972-01-01", None, 6, 42, 1, 42, 0, 0, False, None, None, None, math.comb(42, 6), 1.0, "BGN", "Classic 6/42 matrix.", "https://www.toto.bg")

    # === 9. UKRAINE (2 games in draws.parquet + MSL Loto-Zabava) ===
    add_game(
        game_id="ua_super_loto", operator_id="ua_unl", iso2="UA",
        game_name="Ukraine Super Loto (6/52)", native_name="Супер Лото", is_national_flagship=True,
        mechanic_family="matrix_draw", draw_mechanism="mechanical_air_mix",
        launch_year=2001, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=6, current_main_pool_n=52, current_bonus_pick_m=0, current_bonus_pool_b=0,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(52, 6),
        ticket_price_local=20.0, ticket_price_currency="UAH", ticket_price_usd=0.48, nominal_rtp_pct=50.0,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=33032000.0, record_jackpot_currency="UAH",
        record_jackpot_usd=1200000.0, record_jackpot_date="2021-03-06", annual_prize_pool_usd=None,
        tradition_and_context="Ukraine's flagship numeric lottery (UNL, 6/52) running uninterrupted Wednesday & Saturday draws since 2001.",
        source_urls="https://unl.ua|https://en.lottolyzer.com/history/ukraine/super-loto/page/1/per-page/50/summary-view"
    )
    add_regime("ua_super_loto_r01", "ua_super_loto", "2001-04-01", None, 6, 52, 1, 52, 0, 0, False, None, None, None, math.comb(52, 6), 20.0, "UAH", "6/52 matrix.", "https://unl.ua")

    add_game(
        game_id="ua_loto_maxima", operator_id="ua_unl", iso2="UA",
        game_name="Ukraine Loto Maxima (5/45)", native_name="Лото Максима", is_national_flagship=False,
        mechanic_family="matrix_draw", draw_mechanism="mechanical_air_mix",
        launch_year=2004, end_year=None, status="active", draw_frequency="daily",
        current_main_pick_k=5, current_main_pool_n=45, current_bonus_pick_m=0, current_bonus_pool_b=0,
        bonus_from_same_pool=False, ticket_space_size=None, jackpot_odds_denominator=math.comb(45, 5),
        ticket_price_local=20.0, ticket_price_currency="UAH", ticket_price_usd=0.48, nominal_rtp_pct=50.0,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency="UAH",
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="High-frequency 5/45 numeric lottery operated by UNL (expanded to daily draws).",
        source_urls="https://unl.ua|https://en.lottolyzer.com/history/ukraine/loto-maxima/page/1/per-page/50/summary-view"
    )
    add_regime("ua_loto_maxima_r01", "ua_loto_maxima", "2004-01-01", None, 5, 45, 1, 45, 0, 0, False, None, None, None, math.comb(45, 5), 20.0, "UAH", "5/45 matrix.", "https://unl.ua")

    # === 10. CROATIA (2 games in draws.parquet) ===
    add_game(
        game_id="hr_loto_7", operator_id="hr_hrvatska_lutrija", iso2="HR",
        game_name="Croatia Loto 7", native_name="Loto 7", is_national_flagship=True,
        mechanic_family="matrix_plus_bonus", draw_mechanism="mechanical_air_mix",
        launch_year=1985, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=7, current_main_pool_n=35, current_bonus_pick_m=1, current_bonus_pool_b=35,
        bonus_from_same_pool=True, ticket_space_size=None, jackpot_odds_denominator=math.comb(35, 7),
        ticket_price_local=1.0, ticket_price_currency="EUR", ticket_price_usd=1.08, nominal_rtp_pct=50.0,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency="EUR",
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Flagship Croatian draw transitioning cleanly from historic 7/39 (through Oct 10, 2018) to 7/35 + 1 same-pool bonus ball (from Oct 13, 2018).",
        source_urls="https://www.lutrija.hr|https://www.lotteryextreme.com/croatia/loto7-results"
    )
    add_regime("hr_loto_7_r01", "hr_loto_7", "1985-01-01", "2018-10-10", 7, 39, 1, 39, 0, 0, False, None, None, None, math.comb(39, 7), None, "HRK", "Historic Loto 7/39 regime (with Super 7 A/B letter) through Draw #81 on 2018-10-10.", "https://www.lotteryextreme.com/croatia/loto7-results")
    add_regime("hr_loto_7_r02", "hr_loto_7", "2018-10-13", None, 7, 35, 1, 35, 1, 35, True, 1, 35, None, math.comb(35, 7), 1.0, "EUR", "Modernized Loto 7/35 + 1 same-pool bonus ball starting Draw #82 on 2018-10-13 (adopted EUR in Jan 2023).", "https://www.lotteryextreme.com/croatia/loto7-results")

    add_game(
        game_id="hr_loto_6", operator_id="hr_hrvatska_lutrija", iso2="HR",
        game_name="Croatia Loto 6", native_name="Loto 6", is_national_flagship=False,
        mechanic_family="matrix_plus_bonus", draw_mechanism="mechanical_air_mix",
        launch_year=1988, end_year=None, status="active", draw_frequency="twice_weekly",
        current_main_pick_k=6, current_main_pool_n=45, current_bonus_pick_m=1, current_bonus_pool_b=45,
        bonus_from_same_pool=True, ticket_space_size=None, jackpot_odds_denominator=math.comb(45, 6),
        ticket_price_local=0.25, ticket_price_currency="EUR", ticket_price_usd=0.27, nominal_rtp_pct=50.0,
        jackpot_structure="pari_mutuel_rollover", record_jackpot_local=None, record_jackpot_currency="EUR",
        record_jackpot_usd=None, record_jackpot_date=None, annual_prize_pool_usd=None,
        tradition_and_context="Classic Croatian 6/45 + 1 bonus ball draw held Thursdays and Sundays.",
        source_urls="https://www.lutrija.hr|https://www.lotteryextreme.com/croatia/loto6od45-results"
    )
    add_regime("hr_loto_6_r01", "hr_loto_6", "1988-01-01", None, 6, 45, 1, 45, 1, 45, True, 1, 45, None, math.comb(45, 6), 0.25, "EUR", "6/45 + 1 same-pool bonus ball.", "https://www.lotteryextreme.com/croatia/loto6od45-results")

    # === 11. ADDITIONAL FLAGSHIP CATALOG GAMES (AFRICA / MENA / EURASIA) ===
    extra_flagships = [
        ("ma_loto_6_49", "ma_loterie_nationale", "MA", "Morocco Loto 6/49", "Loto", "matrix_plus_bonus", 1972, "three_times_weekly", 6, 49, 1, 49, True, math.comb(49, 6), 5.0, "MAD", "North Africa's longest-running draw lottery (6/49 + complementary ball) operated by Loterie Nationale / Sisal Maroc.", "https://www.loterie.ma"),
        ("mu_loto_6_40", "mu_lottotech", "MU", "Mauritius Loto 6/40", "Loto", "matrix_draw", 2009, "twice_weekly", 6, 40, 0, 0, False, math.comb(40, 6), 25.0, "MUR", "Flagship Mauritius National Lottery launched Nov 7, 2009 by publicly listed Lottotech Ltd.", "https://www.lottotech.mu"),
        ("ng_baba_ijebu_5_90", "ng_premier_lotto", "NG", "Nigeria Premier Lotto (Baba Ijebu 5/90)", "Baba Ijebu 5/90", "matrix_draw", 2001, "daily", 5, 90, 0, 0, False, math.comb(90, 5), 100.0, "NGN", "Iconic Nigerian multi-draw daily 5/90 fixed-odds lottery network across West Africa.", "https://premierlottong.com"),
        ("ci_loto_bonheur_5_90", "ci_lonaci", "CI", "Côte d'Ivoire Loto Bonheur (5/90)", "Loto Bonheur", "matrix_draw", 1994, "daily", 5, 90, 0, 0, False, math.comb(90, 5), 100.0, "XOF", "Flagship daily 5/90 lottery of LONACI in Côte d'Ivoire.", "https://www.lonaci.ci"),
        ("sn_lonase_loto_5_90", "sn_lonase", "SN", "Senegal Loto 5/90", "Loto 5/90 LONASE", "matrix_draw", 1987, "daily", 5, 90, 0, 0, False, math.comb(90, 5), 100.0, "XOF", "Flagship West African 5/90 draw operated by LONASE Senegal.", "https://www.lonase.sn"),
        ("et_medebegna_lotto", "et_nla", "ET", "Ethiopia National Lottery (Medebegna)", "መደበኛ ሎተሪ", "passive_raffle_ticket", 1961, "monthly", None, None, 0, 0, False, 1000000, None, "ETB", "Historic Ethiopian passive ticket lottery operating since 1961 under NLA.", "https://en.wikipedia.org/wiki/National_Lottery_Administration_(Ethiopia)"),
        ("rs_loto_7_39", "rs_drzavna_lutrija", "RS", "Serbia Loto 7/39", "Loto 7 od 39", "matrix_draw", 1985, "twice_weekly", 7, 39, 0, 0, False, math.comb(39, 7), 100.0, "RSD", "Flagship Serbian State Lottery draw; focal point of the July 28, 2015 live broadcast graphic blunder (ball 21 displayed ahead of draw).", "https://www.lutrija.rs"),
        ("mt_super_5", "mt_national_lottery_izi", "MT", "Malta Super 5", "Super 5", "matrix_draw", 1990, "weekly", 5, 45, 0, 0, False, math.comb(45, 5), 2.0, "EUR", "Iconic Maltese weekly 5/45 lottery launched January 1990 (previously 5/42), operated by National Lottery plc (IZI Group).", "https://www.lottery.mt"),
        ("ru_gosloto_6_45", "ru_stoloto", "RU", "Russia Sportloto 6/45 (Gosloto)", "Спортлото 6 из 45", "matrix_draw", 2008, "daily", 6, 45, 0, 0, False, math.comb(45, 6), 50.0, "RUB", "Flagship Russian state numeric lottery distributed by Stoloto.", "https://www.stoloto.ru"),
        ("ru_russian_lotto", "ru_stoloto", "RU", "Russian Lotto (90-Ball Bingo)", "Русское лото", "hybrid", 1994, "weekly", 86, 90, 0, 0, False, None, 150.0, "RUB", "Beloved Sunday televised 90-ball wooden-barrel lotto famous for its Jan 1 'Novogodniy Milliard' draw.", "https://www.stoloto.ru"),
        ("kz_loto_6_49", "kz_satty_zhuldyz", "KZ", "Kazakhstan Loto 6/49", "Loto 6/49", "matrix_plus_bonus", 2017, "three_times_weekly", 6, 49, 1, 49, True, math.comb(49, 6), 500.0, "KZT", "Flagship Central Asian 6/49 draw operated by Satty Zhuldyz.", "https://sz.kz"),
        ("az_loto_6_40", "az_azerlotereya", "AZ", "Azerbaijan 6/40", "6/40", "matrix_draw", 2002, "twice_weekly", 6, 40, 0, 0, False, math.comb(40, 6), 1.0, "AZN", "Flagship draw of Azerlotereya.", "https://www.azerlotereya.com"),
        ("jo_charity_lotto", "jo_guvs_charity_lottery", "JO", "Jordan Charity Lotto", "اللوتو الخيري الأردني", "matrix_draw", 2023, "twice_weekly", 6, 32, 0, 0, False, math.comb(32, 6), 1.0, "JOD", "State-authorized charitable 6/32 draw supporting Jordanian NGOs under GUVS.", "https://lottojordan.com"),
    ]
    for gid, oid, iso2, gname, native, fam, lyr, freq, k, n, bk, bn, bsame, odds, price, curr, ctx, url in extra_flagships:
        add_game(
            game_id=gid, operator_id=oid, iso2=iso2, game_name=gname, native_name=native,
            is_national_flagship=True, mechanic_family=fam, draw_mechanism="mechanical_air_mix",
            launch_year=lyr, end_year=None, status="active", draw_frequency=freq,
            current_main_pick_k=k, current_main_pool_n=n, current_bonus_pick_m=bk, current_bonus_pool_b=bn,
            bonus_from_same_pool=bsame, ticket_space_size=(1000000 if fam == "passive_raffle_ticket" else None),
            jackpot_odds_denominator=odds, ticket_price_local=price, ticket_price_currency=curr,
            ticket_price_usd=None, nominal_rtp_pct=None, jackpot_structure="pari_mutuel_rollover",
            record_jackpot_local=None, record_jackpot_currency=None, record_jackpot_usd=None,
            record_jackpot_date=None, annual_prize_pool_usd=None, tradition_and_context=ctx, source_urls=url,
        )
        add_regime(
            f"{gid}_r01", gid, f"{lyr}-01-01", None, k, n, (1 if k else None), n,
            bk, bn, bsame, (1 if bk else None), (bn if bk else None),
            (1000000 if fam == "passive_raffle_ticket" else None), odds, price, curr,
            f"Canonical {gname} matrix specification.", url,
        )

    return games, regimes


def build_historical_timeline() -> list[dict[str, Any]]:
    return [
        {"event_id": "1906_ro_loteria_romana_founded", "year": 1906, "exact_date": "1906-09-15", "iso2": "RO", "game_id": None, "operator_id": "ro_loteria_romana", "category": "origin_foundation",
         "title": "King Carol I establishes Loteria Română", "description": "Romania promulgates its State Lottery Law to finance rural healthcare and public assistance, creating one of Eastern Europe's oldest national lottery institutions.", "significance_score": 4,
         "source_url": "https://www.loto.ro", "source_citation": "Loteria Română institutional history"},
        {"event_id": "1922_mt_public_lotto_ordinance", "year": 1922, "exact_date": None, "iso2": "MT", "game_id": "mt_super_5", "operator_id": "mt_national_lottery_izi", "category": "royal_charter_law",
         "title": "Malta Public Lotto Ordinance enacted", "description": "Malta formalizes its state-monopoly Public Lotto (5/90), adapting centuries-old Italian Lotto traditions into a permanent Mediterranean national institution.", "significance_score": 3,
         "source_url": "https://www.lottery.mt", "source_citation": "Malta Public Lotto Ordinance 1922"},
        {"event_id": "1939_tr_milli_piyango_founded", "year": 1939, "exact_date": "1939-07-05", "iso2": "TR", "game_id": "tr_milli_piyango", "operator_id": "tr_milli_piyango_sisal", "category": "origin_foundation",
         "title": "Turkey establishes Milli Piyango İdaresi", "description": "Enacted under Law No. 3670 in the early Republic of Turkey; its annual December 31 Yılbaşı Özel Çekilişi passive ticket draw becomes an enduring national New Year tradition.", "significance_score": 4,
         "source_url": "https://www.millipiyangoonline.com", "source_citation": "Republic of Turkey Law No. 3670 (1939)"},
        {"event_id": "1951_il_mifal_hapayis_founded", "year": 1951, "exact_date": "1951-08-01", "iso2": "IL", "game_id": "il_lotto", "operator_id": "il_mifal_hapayis", "category": "origin_foundation",
         "title": "Mifal HaPayis founded in Tel Aviv to fund Ichilov Hospital", "description": "Israel establishes its national lottery as a public-benefit company initially to finance hospital construction in Tel Aviv; it grows into one of the highest per-capita lotteries worldwide (ILS 10.69B turnover by 2025).", "significance_score": 4,
         "source_url": "https://www.pais.co.il", "source_citation": "Mifal HaPayis / Guidestar Israel"},
        {"event_id": "1957_bg_sports_totalizator_founded", "year": 1957, "exact_date": "1957-05-12", "iso2": "BG", "game_id": "bg_toto_6_49", "operator_id": "bg_sports_totalizator", "category": "origin_foundation",
         "title": "Bulgarian Sports Totalizator launched", "description": "Bulgaria creates its state sports lottery to fund physical education and athletics, introducing Toto 2 6/49 in December 1957.", "significance_score": 3,
         "source_url": "https://www.toto.bg", "source_citation": "Bulgarian National Radio / BST"},
        {"event_id": "1958_gh_nla_west_african_5_90", "year": 1958, "exact_date": None, "iso2": "GH", "game_id": "gh_national_weekly", "operator_id": "gh_nla", "category": "origin_foundation",
         "title": "Ghana establishes Department of National Lotteries & pioneers West African 5/90", "description": "Under Kwame Nkrumah's 1958 Lotteries Act, newly independent Ghana launches a national lottery that popularizes the iconic West African 5/90 draw format across Ghana, Nigeria, Côte d'Ivoire, Togo, and Benin.", "significance_score": 5,
         "source_url": "https://www.nla.com.gh", "source_citation": "Ghana Lotteries Act 1958 / National Lotto Act 722"},
        {"event_id": "1959_cu_national_lottery_abolished", "year": 1959, "exact_date": None, "iso2": "CU", "game_id": None, "operator_id": None, "category": "prohibition_reform",
         "title": "Cuba abolishes its National Lottery after the 1959 Revolution", "description": "Fidel Castro's revolutionary government dismantles the Lotería Nacional and bans casinos as capitalist corruption; clandestine numbers game 'la bolita' fills the void for decades.", "significance_score": 4,
         "source_url": "https://themobmuseum.org", "source_citation": "The Mob Museum / Los Angeles Times"},
        {"event_id": "1961_et_nla_founded", "year": 1961, "exact_date": "1961-09-08", "iso2": "ET", "game_id": "et_medebegna_lotto", "operator_id": "et_nla", "category": "origin_foundation",
         "title": "Ethiopia establishes National Lottery Administration", "description": "Emperor Haile Selassie's government issues Proclamation No. 183/1961 creating one of Africa's oldest continuous state lottery agencies.", "significance_score": 3,
         "source_url": "https://en.wikipedia.org/wiki/National_Lottery_Administration_(Ethiopia)", "source_citation": "Ethiopia Proclamation No. 183/1961"},
        {"event_id": "1970_ru_sportloto_first_draw", "year": 1970, "exact_date": "1970-10-20", "iso2": "RU", "game_id": "ru_gosloto_6_45", "operator_id": "ru_stoloto", "category": "origin_foundation",
         "title": "First Soviet Sportloto 6/49 draw held in Moscow", "description": "Sportloto debuts across the USSR on October 20, 1970, becoming a mass cultural phenomenon and a primary funding engine for the 1980 Moscow Olympic Games.", "significance_score": 5,
         "source_url": "https://www.forbes.ru", "source_citation": "Forbes Russia / Sportloto archives"},
        {"event_id": "1981_intl_ala_founded", "year": 1981, "exact_date": "1981-12-01", "iso2": "INTL", "game_id": None, "operator_id": None, "category": "supranational_launch",
         "title": "African Lotteries Association (ALA) founded", "description": "State lottery operators across Francophone, Anglophone, and Lusophone Africa form the Association des Loteries d'Afrique (ALA) to coordinate standards, integrity, and regional draws like the WAEMU Tranche Commune Entente.", "significance_score": 4,
         "source_url": "https://www.africanlotteries.com", "source_citation": "WLA / African Lotteries Association"},
        {"event_id": "1993_id_sdsb_lottery_abolished", "year": 1993, "exact_date": "1993-11-25", "iso2": "ID", "game_id": None, "operator_id": None, "category": "prohibition_reform",
         "title": "Indonesia permanently abolishes SDSB state lottery after mass protests", "description": "Following nationwide demonstrations by Islamic organizations and university students opposing the Suharto-era Sumbangan Dana Sosial Berhadiah (SDSB), the Indonesian government abolishes state lotteries permanently.", "significance_score": 5,
         "source_url": "https://indonesiaexpat.id", "source_citation": "Indonesian Ministry of Social Affairs Decree (Nov 1993)"},
        {"event_id": "2000_za_national_lottery_launch", "year": 2000, "exact_date": "2000-03-11", "iso2": "ZA", "game_id": "za_lotto", "operator_id": "za_ithuba_national_lottery", "category": "origin_foundation",
         "title": "First South African National Lottery draw", "description": "Post-apartheid South Africa holds its inaugural 6/49 Lotto draw on March 11, 2000 under the Lotteries Act of 1997, establishing the NLDTF to distribute billions of rand to charities, sports, and arts.", "significance_score": 4,
         "source_url": "https://www.nlcsa.org.za", "source_citation": "National Lotteries Commission South Africa"},
        {"event_id": "2009_bg_consecutive_repeat_anomaly", "year": 2009, "exact_date": "2009-09-10", "iso2": "BG", "game_id": "bg_toto_6_42", "operator_id": "bg_sports_totalizator", "category": "scandal_anomaly",
         "title": "Bulgaria Toto 6/42 draws identical six numbers twice in a row", "description": "On September 6 and September 10, 2009, Bulgarian Toto 6/42 drew the exact same combination (4, 15, 23, 24, 35, 42), yielding 18 jackpot winners on the second draw. A Ministry of Sports inquiry found zero tampering; mathematicians cited it as a classic birthday-paradox global coincidence.", "significance_score": 5,
         "source_url": "https://www.iflscience.com", "source_citation": "Bulgarian Ministry of Physical Education and Sports inquiry (Sept 2009)"},
        {"event_id": "2015_rs_loto_graphic_scandal", "year": 2015, "exact_date": "2015-07-28", "iso2": "RS", "game_id": "rs_loto_7_39", "operator_id": "rs_drzavna_lutrija", "category": "scandal_anomaly",
         "title": "Serbian Loto 7/39 live TV graphic displays ball 21 before it is drawn", "description": "During a televised Državna Lutrija Srbije 7/39 draw, on-screen graphics flashed number 21 when physical ball 27 exited the drum — immediately before ball 21 was drawn next. The incident triggered a police investigation and the resignation of lottery director Aleksandar Vulović.", "significance_score": 5,
         "source_url": "https://www.theguardian.com", "source_citation": "The Guardian (July 30, 2015)"},
        {"event_id": "2020_tr_sayisal_loto_6_90_overhaul", "year": 2020, "exact_date": "2020-08-03", "iso2": "TR", "game_id": "tr_sayisal_loto", "operator_id": "tr_milli_piyango_sisal", "category": "mechanic_innovation",
         "title": "Sisal Şans expands Turkish Sayısal Loto from 6/49 to 6/90", "description": "Upon assuming Turkey's 10-year Milli Piyango concession, Sisal Şans replaces the 24-year-old 6/49 Sayısal Loto with Çılgın Sayısal Loto (6/90 + Joker), increasing jackpot odds 44-fold from 1-in-13.98M to 1-in-622.6M.", "significance_score": 4,
         "source_url": "https://www.lotobak.com.tr/veri/cilgin-sayisal-loto/tum.csv", "source_citation": "Milli Piyango Online / Lotobak Open Data"},
        {"event_id": "2020_za_powerball_5_6_7_8_9_10", "year": 2020, "exact_date": "2020-12-01", "iso2": "ZA", "game_id": "za_powerball", "operator_id": "za_ithuba_national_lottery", "category": "scandal_anomaly",
         "title": "South Africa PowerBall draws 5-6-7-8-9 + PowerBall 10 with 20 winners", "description": "Draw #1151 on December 1, 2020 produced consecutive numbers 5, 6, 7, 8, 9 (drawn in order 8, 5, 9, 7, 6 on RNG2) plus PowerBall 10. Twenty players who had selected the consecutive sequence split the jackpot (~R5.7M each), sparking a national investigation that confirmed draw integrity.", "significance_score": 5,
         "source_url": "https://www.africanlottery.net/download/sa_powerball.csv", "source_citation": "National Lotteries Commission / Ithuba Draw #1151 (2020-12-01)"},
        {"event_id": "2024_ae_uae_lottery_launch", "year": 2024, "exact_date": "2024-12-14", "iso2": "AE", "game_id": "ae_lucky_day", "operator_id": "ae_the_uae_lottery", "category": "royal_charter_law",
         "title": "First federally licensed UAE Lottery holds inaugural Lucky Day draw", "description": "Regulated by the newly created General Commercial Gaming Regulatory Authority (GCGRA), The UAE Lottery debuts Lucky Day (6/31 + 1/12) with an AED 100M grand prize, marking a historic shift in Gulf commercial gaming regulation.", "significance_score": 5,
         "source_url": "https://www.theuaelottery.ae", "source_citation": "GCGRA / The UAE Lottery (Dec 14, 2024)"},
        {"event_id": "2025_za_lotto_6_58_expansion", "year": 2025, "exact_date": "2025-09-21", "iso2": "ZA", "game_id": "za_lotto", "operator_id": "za_ithuba_national_lottery", "category": "mechanic_innovation",
         "title": "South Africa Lotto expands matrix from 6/52 to 6/58", "description": "Effective September 21, 2025 (first draw Sept 24, 2025, Draw #2579), SA Lotto, Lotto Plus 1, and Lotto Plus 2 increase from 52 to 58 balls, nearly doubling jackpot odds from 1-in-20.36M to 1-in-40.48M.", "significance_score": 3,
         "source_url": "https://www.africanlottery.net/download/sa_lotto.csv", "source_citation": "Ithuba / SA Lotto Draw #2579"},
        {"event_id": "2026_za_sizekhaya_handover", "year": 2026, "exact_date": "2026-06-01", "iso2": "ZA", "game_id": "za_lotto", "operator_id": "za_ithuba_national_lottery", "category": "modernization",
         "title": "Sizekhaya Holdings assumes South African National Lottery license", "description": "Following an 8-year license award in May 2025, Sizekhaya Holdings takes over South Africa's National Lottery operations from Ithuba Holdings on June 1, 2026.", "significance_score": 3,
         "source_url": "https://focusgn.com", "source_citation": "Focus Gaming News (2025–2026)"},
    ]


def build_sources_manifest() -> list[dict[str, Any]]:
    idx_path = RAW_DIR / "_raw_download_index.json"
    cnt_path = RAW_DIR / "_parsed_source_counts.json"
    raw_index = json.loads(idx_path.read_text(encoding="utf-8"))
    counts = json.loads(cnt_path.read_text(encoding="utf-8"))

    manifest: list[dict[str, Any]] = []
    for entry in raw_index:
        p = REPO_ROOT / entry["local_path"]
        sid = entry["source_id"]
        manifest.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=entry["title"],
                url=entry["url"],
                local_path=p,
                license_or_terms=entry["license_or_terms"],
                zenodo_tier=entry["zenodo_tier"],
                record_count=counts.get(sid, 0),
                notes=entry.get("notes", ""),
            )
        )
    return manifest


def main() -> None:
    countries = build_countries()
    operators = build_operators()
    financials = build_operator_financials()
    games, regimes = build_games_and_regimes()
    timeline = build_historical_timeline()
    manifest = build_sources_manifest()

    p_c = write_staged_table(AGENT_SLUG, "countries", countries)
    p_o = write_staged_table(AGENT_SLUG, "operators", operators)
    p_f = write_staged_table(AGENT_SLUG, "operator_financials", financials)
    p_g = write_staged_table(AGENT_SLUG, "games", games)
    p_r = write_staged_table(AGENT_SLUG, "game_rule_regimes", regimes)
    p_t = write_staged_table(AGENT_SLUG, "historical_timeline", timeline)
    p_m = write_staged_table(AGENT_SLUG, "sources_manifest", manifest)

    print("WROTE ALL STAGED METADATA TABLES:")
    for label, path, n in [
        ("countries", p_c, len(countries)),
        ("operators", p_o, len(operators)),
        ("operator_financials", p_f, len(financials)),
        ("games", p_g, len(games)),
        ("game_rule_regimes", p_r, len(regimes)),
        ("historical_timeline", p_t, len(timeline)),
        ("sources_manifest", p_m, len(manifest)),
    ]:
        print(f"  {label:22s}: {n:4d} rows -> {path}")


if __name__ == "__main__":
    main()
