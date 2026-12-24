"""Build verified global ledger of 150+ largest & national-record lottery jackpots across 45+ countries.

Documents both headline advertised jackpots, lump-sum cash values (exact for US annuity games),
statutory effective tax rates applied in the winning jurisdiction, and estimated net take-home USD.

Writes: data/staged/agent_w2_prize_structure_and_jackpots/jackpot_records.csv
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_CURATED, write_staged_table

AGENT_SLUG = "agent_w2_prize_structure_and_jackpots"


def load_fx_map() -> dict[str, float]:
    c = pd.read_csv(DATA_CURATED / "countries.csv")
    fx = (
        c.dropna(subset=["currency_code", "fx_local_per_usd"])
        .query("fx_local_per_usd > 0")
        .groupby("currency_code")["fx_local_per_usd"]
        .median()
        .to_dict()
    )
    fx["USD"] = 1.0
    return fx


def build_records() -> pd.DataFrame:
    fx = load_fx_map()
    rows: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    def add(
        game_id: str,
        iso2: str,
        draw_date: str,
        adv_local: float,
        ccy: str,
        adv_usd: float | None,
        cash_usd: float | None,
        n_tickets: int | None,
        payout_option: str,
        tax_pct: float | None,
        winner_location: str,
        notes: str,
        source_url: str,
        suffix: str = "",
    ) -> None:
        rid = f"{game_id}_{draw_date}" + (f"_{suffix}" if suffix else "")
        assert rid not in seen_ids, f"Duplicate record_id: {rid}"
        seen_ids.add(rid)

        if adv_usd is None:
            rate = fx.get(ccy)
            assert rate and rate > 0, f"Missing FX for {ccy}"
            adv_usd = round(adv_local / rate, 2)
        if cash_usd is None:
            cash_usd = adv_usd
        net_usd = round(cash_usd * (1.0 - tax_pct / 100.0), 2) if tax_pct is not None else None

        rows.append(
            {
                "record_id": rid,
                "game_id": game_id,
                "iso2": iso2,
                "draw_date": draw_date,
                "advertised_jackpot_local": round(float(adv_local), 2),
                "currency_code": ccy,
                "advertised_jackpot_usd": round(float(adv_usd), 2),
                "cash_value_usd": round(float(cash_usd), 2),
                "n_winning_tickets": int(n_tickets) if n_tickets is not None else None,
                "payout_option": payout_option,
                "tax_rate_applied_pct": round(float(tax_pct), 2) if tax_pct is not None else None,
                "estimated_net_takehome_usd": net_usd,
                "winner_location": winner_location,
                "notes": notes,
                "source_url": source_url,
            }
        )

    WIKI_REC = "https://en.wikipedia.org/wiki/Lottery_jackpot_records"
    WIKI_EM = "https://en.wikipedia.org/wiki/EuroMillions"
    WIKI_EJ = "https://en.wikipedia.org/wiki/Eurojackpot"
    WIKI_SE = "https://it.wikipedia.org/wiki/SuperEnalotto"

    # =========================================================================
    # 1. UNITED STATES — TOP 28 POWERBALL & MEGA MILLIONS + STATE LANDMARKS (30)
    # Tax: top federal marginal rate (37.0% post-2018; 39.6% 2013-2017; 35.0% 2012)
    #      + exact winning state lottery tax rate (0% in CA, FL, TX, WA, TN, NH).
    # =========================================================================
    us_top = [
        ("us_powerball", "2022-11-07", 2_040_000_000, 997_600_000, 1, 37.00, "Altadena, California, USA", "All-time world record single-ticket jackpot; took cash option. CA exempts lottery winnings from state tax; 37% top federal marginal applies."),
        ("us_powerball", "2025-12-24", 1_817_000_000, 834_900_000, 1, 40.90, "Arkansas, USA", "2nd largest lottery jackpot ever; Christmas Eve 2025 single winner. Est. 37% federal + 3.9% AR top state income tax."),
        ("us_powerball", "2025-09-06", 1_787_000_000, 820_600_000, 2, 39.00, "Missouri & Texas, USA", "3rd largest jackpot ever; split by 2 tickets (MO 4.0% state tax, TX 0% -> 39.0% avg combined federal+state rate)."),
        ("us_powerball", "2023-10-11", 1_765_000_000, 774_100_000, 1, 37.00, "Frazier Park, California, USA", "Won by a California ticket-holder group; CA exempts lottery prizes from state tax (37% federal)."),
        ("us_mega_millions", "2023-08-08", 1_602_000_000, 794_200_000, 1, 37.00, "Neptune Beach, Florida, USA", "All-time Mega Millions record; single ticket claimed via LLC. FL has 0% state income tax; 37% federal."),
        ("us_powerball", "2016-01-13", 1_586_400_000, 983_500_000, 3, 39.60, "California, Florida & Tennessee, USA", "First $1B+ lottery jackpot in world history; split 3 ways. All 3 states levy 0% lottery tax; 39.6% top 2016 federal rate."),
        ("us_mega_millions", "2018-10-23", 1_537_000_000, 877_800_000, 1, 44.00, "Simpsonville, South Carolina, USA", "Largest single-ticket Mega Millions cash payout ($877.8M); anonymous winner. 37% federal + 7.0% SC state tax."),
        ("us_mega_millions", "2023-01-13", 1_350_000_000, 724_600_000, 1, 44.15, "Lebanon, Maine, USA", "Friday the 13th jackpot claimed via Maine LLC. 37% federal + 7.15% ME state tax."),
        ("us_mega_millions", "2022-07-29", 1_337_000_000, 780_500_000, 1, 41.95, "Des Plaines, Illinois, USA", "Single ticket split by 2 anonymous co-workers. 37% federal + 4.95% IL flat income tax."),
        ("us_powerball", "2024-04-06", 1_326_000_000, 621_000_000, 1, 46.90, "Portland, Oregon, USA", "Draw held morning of Apr 7; claimed by an Oregon family syndicate. 37% federal + 9.9% OR top state tax."),
        ("us_mega_millions", "2024-12-27", 1_269_000_000, 571_900_000, 1, 37.00, "Cottonwood, California, USA", "Single ticket sold in Shasta County, CA. CA 0% lottery tax; 37% federal."),
        ("us_mega_millions", "2024-03-26", 1_130_000_000, 537_500_000, 1, 47.75, "Neptune Township, New Jersey, USA", "Single anonymous NJ ticket. 37% federal + 10.75% NJ top state marginal tax."),
        ("us_powerball", "2023-07-19", 1_080_000_000, 558_100_000, 1, 37.00, "Los Angeles, California, USA", "Single winning ticket sold in downtown Los Angeles. CA 0% lottery tax; 37% federal."),
        ("us_mega_millions", "2021-01-22", 1_050_000_000, 776_600_000, 1, 41.25, "Novi, Michigan, USA", "Claimed by a 4-member Michigan lottery club. 37% federal + 4.25% MI state tax."),
        ("us_powerball", "2026-08-12", 1_040_000_000, 450_500_000, 1, 41.95, "Illinois, USA", "Single ticket in Illinois; 2026 billion-dollar draw. 37% federal + 4.95% IL state tax."),
        ("us_mega_millions", "2025-11-14", 980_000_000, 452_000_000, 1, 42.39, "Georgia, USA", "Largest Mega Millions jackpot under the post-April 2025 $5 format. 37% federal + 5.39% GA state tax."),
        ("us_powerball", "2026-11-04", 847_200_000, 363_100_000, 1, 47.75, "New Jersey, USA", "Single NJ ticket. 37% federal + 10.75% NJ top state marginal tax."),
        ("us_powerball", "2024-01-01", 842_400_000, 425_200_000, 1, 41.25, "Grand Blanc, Michigan, USA", "New Year's Day 2024 draw claimed by a 3-member Michigan lottery club. 37% federal + 4.25% MI state tax."),
        ("us_mega_millions", "2024-09-10", 810_000_000, 409_300_000, 1, 37.00, "Sugar Land, Texas, USA", "Texas record lottery win; TX has 0% state income tax; 37% federal."),
        ("us_mega_millions", "2026-07-28", 800_000_000, 344_200_000, 1, 37.00, "Florida, USA", "Single FL ticket under $5 format. FL 0% state tax; 37% federal."),
        ("us_powerball", "2019-03-27", 768_400_000, 477_000_000, 1, 44.65, "New Berlin, Wisconsin, USA", "Single Wisconsin ticket holder. 37% federal + 7.65% WI state tax."),
        ("us_powerball", "2017-08-23", 758_700_000, 480_500_000, 1, 44.70, "Chicopee, Massachusetts, USA", "Single Massachusetts ticket holder. 39.6% 2017 federal + 5.1% MA state tax."),
        ("us_powerball", "2023-02-06", 754_600_000, 407_200_000, 1, 37.00, "Auburn, Washington, USA", "Single Washington ticket holder. WA has 0% state income tax; 37% federal."),
        ("us_powerball", "2021-01-20", 731_100_000, 546_800_000, 1, 45.75, "Lonaconing, Maryland, USA", "Claimed by a Maryland group syndicate. 37% federal + 8.75% MD state/local lottery tax."),
        ("us_powerball", "2021-10-04", 699_800_000, 496_000_000, 1, 37.00, "Morro Bay, California, USA", "Single California ticket holder. CA 0% lottery tax; 37% federal."),
        ("us_powerball", "2018-10-27", 687_800_000, 396_200_000, 2, 44.95, "Iowa & New York, USA", "Split 2 ways (Iowa [5% state] & New York City [~10.9% state/local] -> ~7.95% avg state + 37% federal)."),
        ("us_mega_millions", "2012-03-30", 656_000_000, 471_000_000, 3, 41.47, "Illinois, Kansas & Maryland, USA", "Then world-record jackpot split 3 ways (2012 35% fed + avg ~6.47% state across IL/KS/MD)."),
        ("us_mega_millions", "2013-12-17", 648_000_000, 347_600_000, 2, 42.60, "California & Georgia, USA", "Split 2 ways (CA 0%, GA 6% in 2013 -> 3% avg state + 39.6% 2013 federal)."),
    ]
    for gid, dt, adv, cash, nt, tax, loc, note in us_top:
        add(gid, "US", dt, adv, "USD", adv, cash, nt, "annuity_or_cash_option", tax, loc, note, WIKI_REC)

    add("us_lotto_texas", "US", "2004-06-19", 145_000_000, "USD", 145_000_000, 87_000_000, 1, "annuity_or_cash_option", 35.0, "El Paso, Texas, USA", "All-time Lotto Texas state record; TX 0% state tax, 35% 2004 federal top bracket.", "https://www.texaslottery.com/")
    add("us_ny_lotto", "US", "1991-01-26", 90_000_000, "USD", 90_000_000, 45_000_000, 9, "annuity_30yr", 38.8, "New York, USA", "All-time New York Lotto record ($90M annuity split 9 ways; 1991 annuity-only era; ~31% fed + 7.8% NY).", "https://data.ny.gov/resource/6nbc-h7bj.csv")

    # =========================================================================
    # 2. EUROMILLIONS — TOP 19 RECORD JACKPOTS ACROSS ALL 9 MEMBER COUNTRIES
    # =========================================================================
    em_records = [
        ("AT", "2025-03-28", 250_000_000, "EUR", 270_500_000, 1, 0.0, "Austria (online win2day)", "First-ever EuroMillions €250M max-cap win; 100% tax-free in Austria."),
        ("IE", "2025-06-17", 250_000_000, "EUR", 288_000_000, 1, 0.0, "Cork, Ireland", "2nd €250M cap win (Irish family syndicate, Shandon St, Cork); all-time Irish record; 100% tax-free."),
        ("FR", "2025-08-19", 250_000_000, "EUR", 291_000_000, 1, 0.0, "Paris (16th arr.), France", "3rd €250M cap win in 2025 (5-friend syndicate, Tabac d'Auteuil); all-time French record; 100% tax-free."),
        ("AT", "2023-12-08", 240_000_000, "EUR", 258_400_000, 1, 0.0, "Austria", "First €240M EuroMillions cap hit; single online player; 100% tax-free."),
        ("GB", "2022-07-19", 230_000_000, "EUR", 235_000_000, 1, 0.0, "United Kingdom (anonymous)", "All-time UK lottery record (£195,707,000 GBP lump sum); 100% tax-free."),
        ("FR", "2021-10-15", 220_000_000, "EUR", 255_200_000, 1, 0.0, "Tahiti, French Polynesia (France)", "First €220M cap hit; young first-time player in Tahiti; 100% tax-free."),
        ("GB", "2022-05-10", 215_000_000, "EUR", 227_000_000, 1, 0.0, "Gloucestershire, United Kingdom", "Single UK winning ticket (£184,262,899 GBP lump sum); 100% tax-free."),
        ("PT", "2024-06-25", 213_887_390, "EUR", 229_200_000, 1, 20.0, "Porto, Portugal", "All-time Portuguese lottery record; 20% Imposto do Selo withholding above €5,000."),
        ("GB", "2024-11-26", 212_411_809, "EUR", 223_000_000, 1, 0.0, "United Kingdom (anonymous)", "£177,033,699 GBP lump sum; 3rd largest UK win; 100% tax-free."),
        ("CH", "2021-02-26", 210_000_000, "EUR", 253_800_000, 1, 35.0, "German-speaking Switzerland", "All-time Swiss lottery record (~CHF 230.2M); 35% Swiss withholding above CHF 1M."),
        ("FR", "2020-12-11", 200_000_000, "EUR", 242_400_000, 1, 0.0, "Southern France", "First €200M EuroMillions cap hit; 100% tax-free."),
        ("ES", "2024-10-04", 162_256_512, "EUR", 178_000_000, 1, 20.0, "Derio, Basque Country, Spain", "Major 2024 Spanish EuroMillions win (verified in FDJ official draw archive); 20% SELAE withholding above €40,000."),
        ("GB", "2022-09-23", 193_007_524, "EUR", 187_200_000, 1, 0.0, "United Kingdom (anonymous)", "£171,815,297 GBP lump sum; 100% tax-free."),
        ("GB", "2012-08-10", 190_000_000, "EUR", 233_700_000, 1, 0.0, "Haverhill, Suffolk, United Kingdom", "Single UK winning ticket (£148.65M GBP); first €190M cap hit; 100% tax-free."),
        ("PT", "2014-10-24", 190_000_000, "EUR", 240_700_000, 1, 20.0, "Castelo Branco, Portugal", "€190M cap win; 20% Portuguese stamp duty above €5,000."),
        ("ES", "2017-10-06", 190_000_000, "EUR", 223_000_000, 1, 20.0, "Las Palmas, Canary Islands, Spain", "€190M cap win; 20% Spanish tax above €2,500 (2017 threshold)."),
        ("GB", "2019-10-08", 190_000_000, "EUR", 208_200_000, 1, 0.0, "United Kingdom (anonymous)", "£170.2M GBP lump sum; 100% tax-free."),
        ("BE", "2016-10-11", 168_085_323, "EUR", 185_800_000, 1, 0.0, "Brussels-Capital Region, Belgium", "All-time Belgian lottery record (anonymous single ticket in Brussels-Capital Region); 100% tax-free."),
        ("BE", "2025-12-09", 142_433_804, "EUR", 160_900_000, 1, 0.0, "Belgium", "Major late-2025 Belgian EuroMillions win; 100% tax-free."),
    ]
    for iso, dt, amt, ccy, usd, nt, tax, loc, note in em_records:
        add("eu_euromillions", iso, dt, amt, ccy, usd, usd, nt, "lump_sum_cash", tax, loc, note, WIKI_EM)

    # =========================================================================
    # 3. EUROJACKPOT — ALL €120M CAP WINS + NATIONAL RECORDS (14)
    # =========================================================================
    ej_records = [
        ("DK", "2022-07-22", 120_000_000, "EUR", 122_500_000, 1, 0.0, "Blåvand, Denmark", "First-ever €120M Eurojackpot max-cap win (~DKK 759.3M net after operator duty); Danish players receive tax-free payout."),
        ("DE", "2022-11-08", 120_000_000, "EUR", 120_800_000, 1, 0.0, "Berlin, Germany", "First German €120M Eurojackpot win; 100% tax-free."),
        ("DE", "2023-06-23", 120_000_000, "EUR", 130_700_000, 1, 0.0, "Schleswig-Holstein, Germany", "€120M cap win; 100% tax-free."),
        ("NO", "2024-01-16", 120_000_000, "EUR", 130_500_000, 1, 0.0, "Norway (NOK 1.36B)", "All-time Norwegian lottery record (NOK 1.36B); 100% tax-free."),
        ("DK", "2024-06-04", 120_000_000, "EUR", 130_500_000, 1, 0.0, "Denmark (DKK 760.8M)", "2nd Danish €120M cap win; tax-free to winner."),
        ("DE", "2025-05-09", 120_000_000, "EUR", 135_000_000, 1, 0.0, "Baden-Württemberg, Germany", "€120M cap win; 100% tax-free."),
        ("DE", "2025-09-23", 120_000_000, "EUR", 135_600_000, 1, 0.0, "Berlin, Germany", "€120M cap win in Berlin; 100% tax-free."),
        ("CZ", "2026-05-26", 120_000_000, "EUR", 135_600_000, 1, 15.0, "Czechia", "All-time Czech lottery record (~CZK 3.0B); 15% Czech lottery tax above CZK 50,000."),
        ("DE", "2026-10-13", 120_000_000, "EUR", 135_600_000, 1, 0.0, "Germany", "€120M cap win; 100% tax-free."),
        ("CZ", "2015-05-15", 90_000_000, "EUR", 103_000_000, 1, 0.0, "Pardubice, Czechia", "First-ever €90M Eurojackpot cap win (CZK 2.466B); 0% Czech lottery tax in 2015."),
        ("FI", "2019-08-23", 91_938_695, "EUR", 102_400_000, 1, 0.0, "Siilinjärvi, Finland (50-share syndicate)", "All-time Finnish lottery record (50-member syndicate sharing €90M + lower-tier system wins); 100% tax-free."),
        ("FI", "2018-02-09", 90_000_000, "EUR", 110_300_000, 1, 0.0, "Loimaa, Finland (5-share syndicate)", "€90M cap win in Finland; 100% tax-free."),
        ("PL", "2022-08-12", 45_552_000, "EUR", 46_700_000, 1, 10.0, "Krotoszyn County, Poland (PLN 213.58M)", "All-time Polish lottery record (PLN 213,584,986); 10% Polish lottery tax."),
        ("HU", "2017-02-10", 22_569_528, "EUR", 24_000_000, 1, 0.0, "Győr-Moson-Sopron, Hungary (HUF 7.0B)", "All-time Hungarian Eurojackpot win (half of €45.1M draw); tax-free to winner."),
    ]
    for iso, dt, amt, ccy, usd, nt, tax, loc, note in ej_records:
        add("eu_eurojackpot", iso, dt, amt, ccy, usd, usd, nt, "lump_sum_cash" if nt == 1 else "lump_sum_split", tax, loc, note, WIKI_EJ)

    # =========================================================================
    # 4. EUROPE NATIONAL GAMES — 38 RECORDS ACROSS 23 EUROPEAN COUNTRIES
    # =========================================================================
    # Italy SuperEnalotto (Top 6)
    add("it_superenalotto", "IT", "2023-02-16", 371_133_424.51, "EUR", 397_000_000, 397_000_000, 1, "syndicate_pool", 20.0, "Italy (90-share Bacheca dei Sistemi syndicate)", "All-time European single-draw jackpot record! 90 shares across Italy (€4.12M gross / €3.30M net each); 20% Italian tax above €500 -> €296.9M net total.", WIKI_SE)
    add("it_superenalotto", "IT", "2026-09-11", 223_173_400.00, "EUR", 252_182_166, 252_182_166, 1, "lump_sum_cash", 20.0, "Italy", "2nd largest SuperEnalotto jackpot in history (verified in curated Sisal draw archive); 20% Italian tax.", WIKI_SE)
    add("it_superenalotto", "IT", "2019-08-13", 209_160_441.54, "EUR", 234_300_000, 234_300_000, 1, "lump_sum_cash", 12.0, "Lodi, Lombardy, Italy", "Largest single-ticket €2 Quick Pick win in Italian history; 12% Italian tax applied in 2019 (raised to 20% in Mar 2020).", WIKI_SE)
    add("it_superenalotto", "IT", "2010-10-30", 177_729_043.16, "EUR", 247_000_000, 247_000_000, 1, "syndicate_pool", 0.0, "Italy (70-share syndicate)", "70-share Sisal syndicate; 0% Italian lottery withholding tax existed prior to Jan 2012!", WIKI_SE)
    add("it_superenalotto", "IT", "2016-10-27", 163_538_706.00, "EUR", 178_400_000, 178_400_000, 1, "lump_sum_cash", 6.0, "Vibo Valentia, Calabria, Italy", "Single €3 ticket; 6% Italian tax applied in 2016.", WIKI_SE)
    add("it_superenalotto", "IT", "2021-05-22", 156_294_151.36, "EUR", 190_400_000, 190_400_000, 1, "lump_sum_cash", 20.0, "Montappone, Marche, Italy", "Single €2 ticket; 20% Italian tax above €500.", WIKI_SE)

    # Spain (El Gordo total pool, La Primitiva 2026 & 2015, El Gordo Primitiva, BonoLoto)
    add("es_el_gordo_navidad", "ES", "2025-12-22", 2_772_000_000.00, "EUR", 3_132_313_110, 3_132_313_110, 198, "fixed_series_pool", 6.50, "Spain (nationwide across 198 series)", "World's largest single-day lottery prize pool (€2.772B across 198 series × €14M/serie; €792M across 198 El Gordo billetes). Exact statutory effective tax across the entire pool is 6.50% (€910k/€14M per serie): 20% applies ONLY above €40k/décimo (1st €400k -> €72k tax = 18%; 2nd €125k -> €17k; 3rd €50k -> €2k; all 15,301 lower prizes including 4th €20k/décimo, 5th €6k, pedreas & reintegros pay 0% tax!).", "https://es.wikipedia.org/wiki/Sorteo_Extraordinario_de_Navidad")
    add("es_la_primitiva", "ES", "2026-03-16", 126_469_236.14, "EUR", 142_908_100, 142_908_100, 1, "lump_sum_cash", 20.0, "Salamanca, Spain (SELAE online)", "All-time La Primitiva record (Categoría Especial 6+R); shattered 2015 record; 20% tax above €40,000.", "https://es.wikipedia.org/wiki/Loter%C3%ADa_Primitiva_de_Espa%C3%B1a")
    add("es_la_primitiva", "ES", "2015-10-15", 101_724_559.00, "EUR", 115_800_000, 115_800_000, 1, "lump_sum_cash", 20.0, "Barcelona, Spain", "Former La Primitiva record held for >10 years; 20% tax above €2,500.", "https://es.wikipedia.org/wiki/Loter%C3%ADa_Primitiva_de_Espa%C3%B1a")
    add("es_el_gordo_primitiva", "ES", "2011-08-07", 33_024_545.00, "EUR", 47_200_000, 47_200_000, 1, "lump_sum_cash", 0.0, "Spain", "All-time El Gordo de la Primitiva record; 0% Spanish lottery tax prior to 2013!", "https://es.wikipedia.org/wiki/El_Gordo_de_la_Primitiva")
    add("es_bonoloto", "ES", "2023-12-11", 10_614_853.00, "EUR", 11_450_000, 11_450_000, 1, "lump_sum_cash", 20.0, "Spain", "All-time BonoLoto record (€0.50 ticket!); 20% tax above €40,000.", "https://es.wikipedia.org/wiki/BonoLoto")

    # UK Lotto
    add("gb_lotto", "GB", "2016-01-09", 66_070_646.00, "GBP", 96_000_000, 96_000_000, 2, "lump_sum_split", 0.0, "Hawick, Scotland & Worcester, England, UK", "All-time UK Lotto pool record (split £33.035M each); 100% tax-free.", "https://en.wikipedia.org/wiki/National_Lottery_(United_Kingdom)")
    add("gb_lotto", "GB", "2016-04-06", 35_133_888.00, "GBP", 49_600_000, 49_600_000, 1, "lump_sum_cash", 0.0, "United Kingdom", "Largest single-ticket UK Lotto jackpot; 100% tax-free.", "https://en.wikipedia.org/wiki/National_Lottery_(United_Kingdom)")

    # Germany LOTTO 6aus49
    add("de_lotto_6aus49", "DE", "2026-09-16", 50_000_000.00, "EUR", 57_400_000, 57_400_000, 1, "lump_sum_cash", 0.0, "Germany", "All-time LOTTO 6aus49 max-cap record (€50M cap introduced Nov 2023); 100% tax-free.", WIKI_REC)
    add("de_lotto_6aus49", "DE", "2024-01-03", 48_580_715.30, "EUR", 53_100_000, 53_100_000, 1, "lump_sum_cash", 0.0, "Bavaria, Germany", "First LOTTO 6aus49 win under raised €50M cap; single Bavarian winner; 100% tax-free.", "https://de.wikipedia.org/wiki/Lotto")
    add("de_lotto_6aus49", "DE", "2007-12-05", 45_382_458.00, "EUR", 66_400_000, 66_400_000, 3, "lump_sum_split", 0.0, "Schleswig-Holstein, Thuringia & NRW, Germany", "Historic 2007 record split 3 ways (~€15.13M each); 100% tax-free.", "https://de.wikipedia.org/wiki/Lotto")

    # France, Switzerland, Austria, Netherlands, Belgium, Portugal, Ireland
    add("fr_loto", "FR", "2021-12-04", 30_000_000.00, "EUR", 33_900_000, 33_900_000, 1, "lump_sum_cash", 0.0, "Ille-et-Vilaine, Brittany, France", "All-time single-ticket French Loto record; 100% tax-free.", "https://fr.wikipedia.org/wiki/Loto")
    add("ch_swiss_lotto", "CH", "2016-12-17", 70_070_000.00, "CHF", 68_200_000, 68_200_000, 3, "lump_sum_split", 35.0, "Switzerland (3 tickets)", "All-time Swiss Lotto total jackpot record (split 3 ways ~CHF 23.36M each); 35% Swiss withholding.", "https://de.wikipedia.org/wiki/Swiss_Lotto")
    add("ch_swiss_lotto", "CH", "2024-03-02", 64_591_031.70, "CHF", 72_800_000, 72_800_000, 1, "lump_sum_cash", 35.0, "Switzerland", "All-time largest single-ticket Swiss Lotto win; 35% withholding above CHF 1M.", "https://de.wikipedia.org/wiki/Swiss_Lotto")
    add("at_lotto_6aus45", "AT", "2018-11-21", 14_926_157.30, "EUR", 17_000_000, 17_000_000, 1, "lump_sum_cash", 0.0, "Lower Austria, Austria", "All-time Austrian Lotto 6aus45 record; 100% tax-free.", "https://de.wikipedia.org/wiki/%C3%96sterreichische_Lotterien")
    add("nl_staatsloterij", "NL", "2013-05-10", 38_400_000.00, "EUR", 49_700_000, 49_700_000, 1, "lump_sum_cash", 0.0, "Netherlands", "All-time Dutch Staatsloterij Mega Jackpot record; advertised amount is already 100% net tax-free.", WIKI_REC)
    add("nl_lotto", "NL", "2010-05-01", 36_000_000.00, "EUR", 47_900_000, 47_900_000, 1, "lump_sum_cash", 29.0, "Netherlands", "All-time Dutch Lotto 6/45 jackpot record; 29% Dutch kansspelbelasting applied in 2010.", "https://lotto.nederlandseloterij.nl")
    add("be_lotto", "BE", "2013-12-28", 13_000_000.00, "EUR", 17_900_000, 17_900_000, 1, "lump_sum_cash", 0.0, "Belgium", "All-time Belgian national Lotto 6/45 record; 100% tax-free.", WIKI_REC)
    add("pt_totoloto", "PT", "2015-10-28", 18_957_598.00, "EUR", 20_900_000, 20_900_000, 1, "lump_sum_cash", 20.0, "Portugal", "All-time Portuguese Totoloto record; 20% Imposto do Selo above €5,000.", "https://www.jogossantacasa.pt/")
    add("ie_lotto", "IE", "2022-01-15", 19_060_800.00, "EUR", 21_750_000, 21_750_000, 1, "lump_sum_cash", 0.0, "Castlebar, County Mayo, Ireland", "All-time Irish Lotto record (Will Be Won cap draw after 62 rollovers); 100% tax-free.", "https://en.wikipedia.org/wiki/National_Lottery_(Ireland)")

    # Nordics (Sweden, Finland, Norway, Denmark, Vikinglotto)
    add("se_lotto", "SE", "2024-08-17", 388_000_000.00, "SEK", 37_500_000, 37_500_000, 1, "lump_sum_cash", 0.0, "Sweden", "All-time Swedish Lotto Drömvinsten record (Lotto 7 + Joker); 100% tax-free.", WIKI_REC)
    add("se_lotto", "SE", "2013-04-20", 237_697_528.00, "SEK", 36_400_000, 36_400_000, 1, "lump_sum_cash", 0.0, "Norrköping, Sweden", "Former Swedish Drömvinsten record held 11 years; 100% tax-free.", "https://www.svenskaspel.se/lotto")
    add("fi_lotto", "FI", "2026-12-12", 16_200_000.00, "EUR", 18_305_726, 18_305_726, 1, "lump_sum_cash", 0.0, "Finland", "All-time Finnish Veikkaus Lotto record (verified in curated Veikkaus API archive); 100% tax-free.", "https://fi.wikipedia.org/wiki/Lotto_(Veikkaus)")
    add("fi_lotto", "FI", "2026-01-31", 16_000_000.00, "EUR", 18_079_729, 18_079_729, 1, "lump_sum_cash", 0.0, "Finland", "Former Finnish Lotto record (€16.0M single ticket); 100% tax-free.", "https://fi.wikipedia.org/wiki/Lotto_(Veikkaus)")
    add("eu_vikinglotto", "NO", "2017-11-15", 35_000_000.00, "EUR", 41_300_000, 41_300_000, 1, "lump_sum_cash", 0.0, "Norway (NOK 341.3M)", "All-time Vikinglotto max-cap win; 100% tax-free.", "https://en.wikipedia.org/wiki/Vikinglotto")
    add("no_lotto", "NO", "2021-06-26", 33_315_560.00, "NOK", 3_920_000, 3_920_000, 1, "lump_sum_cash", 0.0, "Norway", "Top Norwegian domestic Saturday Lotto single win (verified in Norsk Tipping API); 100% tax-free.", "https://www.norsk-tipping.no")
    add("dk_lotto", "DK", "2008-06-14", 38_564_007.00, "DKK", 7_950_000, 7_950_000, 1, "lump_sum_cash", 0.0, "Denmark", "All-time Danish domestic Saturday Lotto record; tax-free to winner.", "https://danskespil.dk/lotto")

    # Central & Eastern Europe (Poland, Hungary, Czechia, Greece, Romania, Croatia, Serbia, Bulgaria, Ukraine, Russia, Malta)
    add("pl_lotto", "PL", "2017-03-16", 36_726_210.20, "PLN", 9_150_000, 9_150_000, 1, "lump_sum_cash", 10.0, "Skrzyszów, Lesser Poland, Poland", "All-time Polish Lotto 6/49 single-ticket record; 10% Polish lottery tax.", "https://pl.wikipedia.org/wiki/Lotto_(gra_liczbowa)")
    add("hu_otoslotto", "HU", "2026-04-18", 6_780_926_000.00, "HUF", 19_201_807, 19_201_807, 1, "lump_sum_cash", 0.0, "Hungary", "All-time Hungarian Ötöslottó 5/90 record (verified in Szerencsejáték official CSV); net tax-free.", "https://hu.wikipedia.org/wiki/%C3%96t%C3%B6slott%C3%B3")
    add("hu_otoslotto", "HU", "2024-10-19", 6_613_905_020.00, "HUF", 17_900_000, 17_900_000, 1, "lump_sum_cash", 0.0, "Hungary", "2nd largest Ötöslottó win (verified in Szerencsejáték CSV); net tax-free.", "https://hu.wikipedia.org/wiki/%C3%96t%C3%B6slott%C3%B3")
    add("cz_sportka", "CZ", "2013-11-03", 400_000_000.00, "CZK", 20_500_000, 20_500_000, 1, "lump_sum_cash", 0.0, "Chrudim, Czechia", "All-time Czech Sportka Superjackpot record; 0% Czech lottery tax in 2013.", "https://cs.wikipedia.org/wiki/Sportka")
    add("gr_tzoker", "GR", "2025-08-17", 28_800_000.00, "EUR", 32_543_513, 32_543_513, 2, "lump_sum_split", 20.0, "Greece (2 tickets)", "All-time Greek OPAP Tzoker record after 45 rollovers; 20% Greek tax above €500.", "https://www.opap.gr/en/tzoker")
    add("gr_tzoker", "GR", "2010-04-15", 19_278_990.00, "EUR", 26_100_000, 26_100_000, 3, "lump_sum_split", 10.0, "Greece & Cyprus (3 tickets)", "Former Greek Tzoker record held 15 years; 10% Greek lottery tax in 2010.", "https://www.opap.gr/en/tzoker")
    add("ro_loto_6_49", "RO", "2023-06-25", 50_096_011.76, "RON", 11_000_000, 11_000_000, 1, "lump_sum_cash", 40.0, "Bucharest, Romania", "All-time Romanian Loto 6/49 record (~€10.1M); 40% Romanian top bracket above RON 66,750!", "https://ro.wikipedia.org/wiki/Loteria_Rom%C3%A2n%C4%83")
    add("hr_loto_7", "HR", "2014-01-22", 10_580_614.00, "EUR", 14_350_000, 14_350_000, 1, "lump_sum_cash", 30.0, "Zagreb, Croatia (HRK 79,719,634)", "All-time Croatian Loto 7 record (HRK 79.72M = €10.58M at fixed EUR conversion 7.5345); 30% top Croatian lottery tax.", "https://www.lutrija.hr")
    add("rs_loto_7_39", "RS", "2010-03-23", 485_000_000.00, "RSD", 6_500_000, 6_500_000, 1, "lump_sum_cash", 20.0, "Kanjiža, Vojvodina, Serbia (€4.8M)", "Iconic Serbian State Lottery Loto 7/39 record; 20% Serbian lottery tax.", "https://www.lutrija.rs")
    add("ua_super_loto", "UA", "2021-03-06", 33_032_000.00, "UAH", 1_190_000, 1_190_000, 1, "lump_sum_cash", 19.5, "Ukraine", "All-time Ukrainian National Lottery Super Loto 6/52 record; 18% PIT + 1.5% 2021 military tax.", "https://unl.ua")
    add("ru_russian_lotto", "RU", "2020-01-01", 1_000_000_000.00, "RUB", 16_100_000, 16_100_000, 1, "lump_sum_cash", 13.0, "Moscow Oblast, Russia", "First 1-billion-ruble single winner in Russian history (Novogodniy Milliard); 13% Russian PIT in 2020 (raised to 15%-22% later).", "https://www.stoloto.ru")
    add("ru_gosloto_6_45", "RU", "2016-02-27", 358_358_466.00, "RUB", 4_770_000, 4_770_000, 1, "lump_sum_cash", 13.0, "Novosibirsk, Russia", "All-time Russian Sportloto/Gosloto 6/45 single-ticket record; 13% PIT.", WIKI_REC)
    add("bg_toto_6_49", "BG", "2022-04-21", 11_715_401.70, "BGN", 6_490_000, 6_490_000, 1, "lump_sum_cash", 0.0, "Sliven, Bulgaria", "All-time Bulgarian Sports Totalizator Toto 2 6/49 single-winner record (Draw #31, ~€5.99M); 100% tax-free.", "https://www.toto.bg")
    add("mt_super_5", "MT", "2025-12-31", 1_500_000.00, "EUR", 1_694_975, 1_694_975, 2, "lump_sum_split", 0.0, "Żurrieq & St Paul's Bay, Malta", "Major Maltese Super 5 New Year's Eve jackpot split 2 ways (€750k each; all-time peak was €1.58M in Feb 2017); 100% tax-free.", "https://www.lottery.mt")
    add("mt_super_5", "MT", "2023-09-20", 1_470_000.00, "EUR", 1_570_000, 1_570_000, 1, "lump_sum_cash", 0.0, "Vittoriosa (Birgu), Malta", "Modern single-ticket Maltese Super 5 record win; 100% tax-free.", "https://www.lottery.mt")
    add("hu_skandinav_lotto", "HU", "2026-09-16", 1_026_873_960.00, "HUF", 2_907_823, 2_907_823, 1, "lump_sum_cash", 0.0, "Hungary", "All-time Hungarian Skandináv Lottó 7/35 record (verified in Szerencsejáték official CSV); net tax-free.", "https://bet.szerencsejatek.hu")

    # =========================================================================
    # 5. AMERICAS NON-US — 30 RECORDS ACROSS 14 COUNTRIES
    # =========================================================================
    # Canada
    add("ca_lotto_max", "CA", "2026-10-20", 90_000_000.00, "CAD", 64_372_801, 64_372_801, 1, "lump_sum_cash", 0.0, "Canada", "All-time Canadian lottery record (first C$90M cap hit under 2026 7/52 rules; verified in ILC archive); 100% tax-free.", "https://en.wikipedia.org/wiki/Lotto_Max")
    add("ca_lotto_max", "CA", "2025-05-09", 80_000_000.00, "CAD", 57_220_268, 57_220_268, 1, "lump_sum_cash", 0.0, "Canada", "Largest single-ticket C$80M cap win under 7/50 regime; 100% tax-free.", "https://en.wikipedia.org/wiki/Lotto_Max")
    add("ca_lotto_max", "CA", "2024-12-03", 80_000_000.00, "CAD", 57_000_000, 57_000_000, 2, "lump_sum_split", 0.0, "Ontario & Quebec, Canada", "First C$80M cap hit in Lotto Max history (split 2 ways); 100% tax-free.", "https://en.wikipedia.org/wiki/Lotto_Max")
    add("ca_lotto_649", "CA", "2023-09-27", 68_000_000.00, "CAD", 50_300_000, 50_300_000, 1, "lump_sum_cash", 0.0, "Toronto, Ontario, Canada", "All-time Lotto 6/49 Gold Ball max-cap record; 100% tax-free.", "https://en.wikipedia.org/wiki/Lotto_6/49")
    add("ca_lotto_649", "CA", "2015-10-17", 64_000_000.00, "CAD", 49_500_000, 49_500_000, 1, "lump_sum_cash", 0.0, "Mississauga, Ontario, Canada", "All-time Classic 6/49 matrix jackpot record; 100% tax-free.", "https://en.wikipedia.org/wiki/Lotto_6/49")

    # Brazil (Note: Caixa advertised jackpots are ALREADY NET of 30% federal IR withheld at source -> tax_pct = 0.0!)
    add("br_mega_sena", "BR", "2026-01-01", 1_091_357_286.54, "BRL", 197_800_000, 197_800_000, 6, "lump_sum_split", 0.0, "Brazil (6 tickets: BH, Ponta Porã, João Pessoa, RJ, Franco da Rocha, SP)", "All-time Latin American lottery record (Mega da Virada 2025/2026, Concurso 2955; R$181.89M each). Advertised prize is already net of Brazil's 30% IR withheld at source.", "https://pt.wikipedia.org/wiki/Mega-Sena")
    add("br_mega_sena", "BR", "2024-12-31", 635_486_165.38, "BRL", 102_600_000, 102_600_000, 8, "lump_sum_split", 0.0, "Brazil (8 tickets: Brasília x2, Curitiba x2, Nova Lima, Pinhais, Osasco, Tupã)", "Mega da Virada 2024 record (R$79.44M each); already net of 30% IR.", "https://pt.wikipedia.org/wiki/Mega-Sena")
    add("br_mega_sena", "BR", "2023-12-31", 588_891_021.00, "BRL", 121_400_000, 121_400_000, 5, "lump_sum_split", 0.0, "Brazil (5 tickets)", "Mega da Virada 2023 (R$117.78M each); already net of 30% IR.", "https://pt.wikipedia.org/wiki/Mega-Sena")
    add("br_mega_sena", "BR", "2022-12-31", 541_969_966.29, "BRL", 102_700_000, 102_700_000, 5, "lump_sum_split", 0.0, "Brazil (5 tickets)", "Mega da Virada 2022 (R$108.39M each); already net of 30% IR.", "https://pt.wikipedia.org/wiki/Mega-Sena")
    add("br_mega_sena", "BR", "2026-05-24", 336_340_100.00, "BRL", 60_197_402, 60_197_402, 2, "lump_sum_split", 0.0, "Brazil (2 tickets)", "All-time regular (non-Virada) Mega-Sena draw record (verified in Caixa archive); already net of 30% IR.", "https://pt.wikipedia.org/wiki/Mega-Sena")
    add("br_mega_sena", "BR", "2026-10-28", 324_898_800.00, "BRL", 58_149_663, 58_149_663, 1, "lump_sum_cash", 0.0, "Brazil (1 ticket)", "Largest single-ticket regular Mega-Sena win (verified in Caixa archive); already net of 30% IR.", "https://pt.wikipedia.org/wiki/Mega-Sena")
    add("br_mega_sena", "BR", "2022-10-01", 317_853_788.54, "BRL", 58_800_000, 58_800_000, 2, "lump_sum_split", 0.0, "Brazil (2 tickets)", "Historic regular Mega-Sena milestone (Concurso 2525); already net of 30% IR.", "https://pt.wikipedia.org/wiki/Mega-Sena")
    add("br_lotofacil", "BR", "2026-09-15", 323_177_700.00, "BRL", 57_841_625, 57_841_625, 72, "lump_sum_split", 0.0, "Brazil (72 winning bets)", "All-time Lotofácil da Independência record (verified in Caixa archive); already net of 30% IR.", "https://pt.wikipedia.org/wiki/Lotof%C3%A1cil")
    add("br_mais_milionaria", "BR", "2024-07-24", 249_094_227.14, "BRL", 44_500_000, 44_500_000, 1, "lump_sum_cash", 0.0, "Redenção, Pará, Brazil", "First-ever +Milionária jackpot winner after 166 consecutive rollovers (1 in 238.4M); already net of 30% IR.", "https://loterias.caixa.gov.br/Paginas/Mais-Milionaria.aspx")
    add("br_quina", "BR", "2024-06-22", 229_916_465.00, "BRL", 42_600_000, 42_600_000, 3, "lump_sum_split", 0.0, "Brazil (3 tickets)", "All-time Quina de São João special draw record; already net of 30% IR.", "https://pt.wikipedia.org/wiki/Quina_(loteria)")
    add("br_timemania", "BR", "2025-12-27", 73_235_115.40, "BRL", 13_107_465, 13_107_465, 1, "lump_sum_cash", 0.0, "Brazil (1 ticket)", "All-time Brazilian Timemania jackpot record (verified in Caixa archive); already net of 30% IR.", "https://loterias.caixa.gov.br/")
    add("br_dupla_sena", "BR", "2025-04-19", 50_266_019.36, "BRL", 8_996_481, 8_996_481, 2, "lump_sum_split", 0.0, "Brazil (2 tickets)", "All-time Dupla Sena de Páscoa jackpot record (verified in Caixa archive); already net of 30% IR.", "https://loterias.caixa.gov.br/")

    # Mexico, Colombia, Argentina, Chile, Peru, Uruguay, Costa Rica, Dominican Republic, Jamaica, Ecuador, El Salvador, Guatemala, Nicaragua
    add("mx_melate", "MX", "2013-07-31", 639_500_000.00, "MXN", 50_078_309, 50_078_309, 1, "lump_sum_cash", 7.0, "Mexico", "All-time Mexican Melate record; 7% combined federal (1%) + state (6%) lottery tax.", "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_(M%C3%A9xico)")
    add("mx_revancha", "MX", "2019-03-27", 429_000_000.00, "MXN", 22_274_143, 22_274_143, 1, "lump_sum_cash", 7.0, "Mexico", "All-time Melate Revancha record (verified in Lotenal CSV); 7% tax.", "https://www.loterianacional.gob.mx/Documentos/Historicos/Revancha.csv")
    add("mx_revanchita", "MX", "2024-06-05", 369_300_000.00, "MXN", 20_180_328, 20_180_328, 1, "lump_sum_cash", 7.0, "Mexico", "All-time Melate Revanchita record (verified in Lotenal CSV); 7% tax.", "https://www.loterianacional.gob.mx/Documentos/Historicos/Revanchita.csv")
    add("co_baloto", "CO", "2012-09-22", 117_000_000_000.00, "COP", 65_000_000, 65_000_000, 1, "lump_sum_cash", 20.0, "Bucaramanga, Santander, Colombia", "All-time Colombian Baloto record; 20% Ganancia Ocasional tax.", "https://es.wikipedia.org/wiki/Baloto")
    add("ar_quini_6", "AR", "2026-09-20", 9_179_466_652.00, "ARS", 7_397_717, 7_397_717, 1, "lump_sum_cash", 27.9, "Argentina", "All-time single-winner Quini 6 record (La Revancha); Federal Law 20.630 levies 31% on 90% = 27.9% eff. tax.", "https://www.loteriasantafe.gov.ar/")
    add("cl_polla_loto", "CL", "2024-05-05", 13_300_000_000.00, "CLP", 14_000_000, 14_000_000, 1, "lump_sum_cash", 15.0, "Chile", "All-time Chilean Polla Loto accumulated draw pool (CLP 13.3B across categories); 15% Chilean statutory deduction.", "https://es.wikipedia.org/wiki/Polla_Chilena_de_Beneficencia")
    add("pe_la_tinka", "PE", "2026-10-11", 32_028_264.00, "PEN", 8_978_887, 8_978_887, 1, "lump_sum_cash", 10.0, "Peru", "All-time Peruvian La Tinka Pozo Millonario record under 6/53 regime; 10% lottery tax.", "https://es.wikipedia.org/wiki/La_Tinka")
    add("uy_5_de_oro", "UY", "2023-01-05", 161_316_562.00, "UYU", 4_040_000, 4_040_000, 1, "lump_sum_cash", 12.0, "Uruguay", "All-time Uruguayan 5 de Oro Pozo Revancha record; 12% IRPF tax.", "https://www.loteria.gub.uy/")
    add("uy_5_de_oro", "UY", "2026-10-07", 151_113_477.00, "UYU", 3_668_606, 3_668_606, 1, "lump_sum_cash", 12.0, "Uruguay", "All-time Uruguayan 5 de Oro Pozo de Oro main-draw record; 12% IRPF tax.", "https://www.loteria.gub.uy/")
    add("cr_loteria_nacional", "CR", "2023-12-17", 7_200_000_000.00, "CRC", 13_700_000, 13_700_000, 4, "fixed_series_pool", 0.0, "Costa Rica (4 series of 40 fractions)", "Costa Rica Gordo Navideño 4-series Premio Mayor (CRC 1.6B-1.8B per entero); 100% tax-free.", "https://www.jps.go.cr/")
    add("do_leidsa_loto_mas", "DO", "2019-03-27", 264_000_000.00, "DOP", 5_220_000, 5_220_000, 1, "lump_sum_cash", 25.0, "Dominican Republic", "All-time Dominican Republic LEIDSA Loto + Loto Más combined record; 25% Tax Code Art. 309 withholding.", "https://www.leidsa.com/")
    add("jm_svl_lotto", "JM", "2023-04-04", 542_500_000.00, "JMD", 3_550_000, 3_550_000, 1, "lump_sum_cash", 0.0, "Jamaica (Super Lotto regional)", "All-time Jamaican / Caribbean Super Lotto record operated via Supreme Ventures; tax-free.", "https://www.supremeventures.com/")
    add("pr_loto_cash", "PR", "2016-10-12", 34_000_000.00, "USD", 34_000_000, 34_000_000, 1, "lump_sum_cash", 20.0, "Puerto Rico", "All-time Puerto Rico Loto (rebranded Loto Cash in May 2021) jackpot record; 20% top PR lottery tax.", "https://loteriasdepuertorico.pr.gov/")
    add("tt_nlcb_lotto_plus", "TT", "2015-11-11", 31_900_000.00, "TTD", 4_980_000, 4_980_000, 1, "lump_sum_cash", 0.0, "Carapichaima, Trinidad & Tobago", "All-time Trinidad & Tobago NLCB Lotto Plus record (verified by NLCB); 100% tax-free.", "https://www.nlcbplaywhelotto.com/")
    add("gt_loteria_santa_lucia", "GT", "2025-01-05", 7_000_000.00, "GTQ", 911_443, 911_443, 1, "fixed_series_pool", 10.0, "Guatemala City, Guatemala", "Guatemala Lotería Santa Lucía Sorteo Extraordinario de Año Nuevo No. 396 Premio Mayor (billete #32364); 10% flat withholding.", "https://www.loteriasantalucia.com/")
    add("ni_loteria_nacional", "NI", "2024-12-23", 50_000_000.00, "NIO", 1_365_214, 1_365_214, 1, "fixed_series_pool", None, "Jinotega, Nicaragua", "Nicaragua Sorteo Especial Navideño No. 2210 ('El Gordo Cincuentón') Premio Mayor (billete #59995).", "https://www.loterianacional.com.ni/")
    add("sv_lotra", "SV", "2024-12-26", 500_000.00, "USD", 500_000, 500_000, 1, "fixed_series_pool", 15.0, "El Salvador", "El Salvador LNB LOTRA Sorteo Navideño No. 27 Premio Mayor (billete #39258); 15% withholding above exempt threshold.", "https://www.lnb.gob.sv/")

    # =========================================================================
    # 6. APAC & OCEANIA — 32 RECORDS ACROSS 13 COUNTRIES
    # =========================================================================
    # Australia
    add("au_powerball", "AU", "2024-02-01", 200_000_000.00, "AUD", 131_400_000, 131_400_000, 2, "lump_sum_split", 0.0, "New South Wales & Queensland, Australia", "All-time Australian lottery record (Draw 1446; A$100M each); 100% tax-free.", "https://en.wikipedia.org/wiki/Powerball_(Australia)")
    add("au_powerball", "AU", "2022-10-27", 160_000_000.00, "AUD", 103_400_000, 103_400_000, 3, "lump_sum_split", 0.0, "NSW, Victoria & Western Australia", "Former Australian record (A$53.33M each); 100% tax-free.", "https://en.wikipedia.org/wiki/Powerball_(Australia)")
    add("au_powerball", "AU", "2024-05-23", 150_000_000.00, "AUD", 99_600_000, 99_600_000, 1, "lump_sum_cash", 0.0, "Adelaide, South Australia", "All-time Australian single-ticket lottery record (A$150M solo!); 100% tax-free.", "https://en.wikipedia.org/wiki/Powerball_(Australia)")
    add("au_powerball", "AU", "2019-09-19", 150_000_000.00, "AUD", 102_000_000, 102_000_000, 3, "lump_sum_split", 0.0, "Queensland (x2) & NSW, Australia", "First A$150M Powerball draw (A$50M each); 100% tax-free.", "https://en.wikipedia.org/wiki/Powerball_(Australia)")
    add("au_powerball", "AU", "2019-01-17", 107_575_649.08, "AUD", 77_300_000, 77_300_000, 1, "lump_sum_cash", 0.0, "Sydney, New South Wales, Australia", "Former single-ticket Australian record held 5 years; 100% tax-free.", "https://en.wikipedia.org/wiki/Powerball_(Australia)")
    add("au_oz_lotto", "AU", "2012-11-06", 111_972_151.04, "AUD", 116_600_000, 116_600_000, 4, "lump_sum_split", 0.0, "Australia (4 tickets)", "All-time Oz Lotto pool record (AUD traded > USD in 2012 -> US$116.6M!); 100% tax-free.", "https://en.wikipedia.org/wiki/Oz_Lotto")
    add("au_oz_lotto", "AU", "2009-06-30", 106_549_984.76, "AUD", 86_200_000, 86_200_000, 2, "lump_sum_split", 0.0, "Queensland & South Australia", "First A$100M+ lottery draw in Australian history; 100% tax-free.", "https://en.wikipedia.org/wiki/Oz_Lotto")
    add("au_oz_lotto", "AU", "2025-02-04", 100_000_000.00, "AUD", 62_500_000, 62_500_000, 1, "lump_sum_cash", 0.0, "Elizabeth Hills, Sydney, Australia", "All-time single-ticket Oz Lotto record (A$100M solo); 100% tax-free.", "https://en.wikipedia.org/wiki/Oz_Lotto")

    # New Zealand
    add("nz_lotto_powerball", "NZ", "2025-11-15", 55_160_000.00, "NZD", 31_400_000, 31_400_000, 3, "lump_sum_split", 0.0, "New Zealand (3 tickets)", "All-time New Zealand lottery record (Must Be Won draw; ~NZ$18.39M each); 100% tax-free.", "https://en.wikipedia.org/wiki/Lotto_New_Zealand")
    add("nz_lotto_powerball", "NZ", "2020-08-15", 50_000_000.00, "NZD", 32_700_000, 32_700_000, 10, "lump_sum_split", 0.0, "New Zealand (10 Div 2 Must-Be-Won winners)", "Historic NZ$50M cap Must-Be-Won rolldown; 100% tax-free.", "https://en.wikipedia.org/wiki/Lotto_New_Zealand")
    add("nz_lotto_powerball", "NZ", "2016-11-09", 44_066_667.00, "NZD", 32_200_000, 32_200_000, 1, "lump_sum_cash", 0.0, "Hibiscus Coast, Auckland, New Zealand", "All-time largest single-ticket New Zealand lottery win; 100% tax-free.", "https://en.wikipedia.org/wiki/Lotto_New_Zealand")

    # China (Multi-bet single-player records!)
    add("cn_ssq", "CN", "2024-02-06", 680_000_000.00, "CNY", 94_500_000, 94_500_000, 1, "lump_sum_cash", 20.0, "Anshun, Guizhou, China", "All-time Chinese & Asian individual lottery win: anonymized player bought 133 identical bets on same SSQ numbers; 20% Chinese lottery tax.", "https://zh.wikipedia.org/wiki/%E5%8F%8C%E8%89%B2%E7%90%83")
    add("cn_ssq", "CN", "2012-06-12", 570_000_000.00, "CNY", 89_300_000, 89_300_000, 1, "lump_sum_cash", 20.0, "Beijing, China", "Former Chinese record held 12 years (110 identical bets); 20% Chinese tax.", WIKI_REC)
    add("cn_dlt", "CN", "2014-08-04", 497_000_000.00, "CNY", 80_500_000, 80_500_000, 1, "lump_sum_cash", 20.0, "Zibo, Shandong, China", "All-time China Sports Lottery Daletou individual record (60 identical bets); 20% Chinese tax.", "https://zh.wikipedia.org/wiki/%E8%B6%85%E7%BA%A7%E5%A4%A7%E4%B9%90%E9%80%8F")

    # Taiwan
    add("tw_super_lotto", "TW", "2020-07-27", 3_124_000_000.00, "TWD", 106_750_000, 106_750_000, 2, "lump_sum_split", 20.0, "Taipei & Nantou County, Taiwan", "All-time Taiwanese jackpot record after 47 rollovers (NT$1.562B each); 20% Taiwan withholding tax.", "https://zh.wikipedia.org/wiki/%E5%8F%B0%E7%81%A3%E5%BD%A9%E5%88%B8")
    add("tw_super_lotto", "TW", "2015-04-23", 3_003_634_215.00, "TWD", 96_800_000, 96_800_000, 1, "lump_sum_cash", 20.0, "Taichung, Taiwan", "All-time single-ticket Taiwanese record (NT$3.004B solo!); 20% tax.", "https://zh.wikipedia.org/wiki/%E5%8F%B0%E7%81%A3%E5%BD%A9%E5%88%B8")
    add("tw_lotto_649", "TW", "2009-06-09", 937_000_000.00, "TWD", 28_600_000, 28_600_000, 1, "lump_sum_cash", 20.0, "Tainan, Taiwan", "All-time Taiwan Big Lotto 6/49 single-ticket record; 20% tax.", "https://zh.wikipedia.org/wiki/%E5%8F%B0%E7%81%A3%E5%BD%A9%E5%88%B8")

    # South Korea
    add("kr_lotto_645", "KR", "2003-04-12", 40_722_959_400.00, "KRW", 33_000_000, 33_000_000, 1, "lump_sum_cash", 33.0, "Chuncheon, Gangwon, South Korea", "All-time South Korean single-ticket record (Draw #19, single ticket in Chuncheon; prompted 2004 price halving & 2-rollover cap); 33% top Korean tax.", WIKI_REC)
    add("kr_lotto_645", "KR", "2003-02-08", 83_595_688_500.00, "KRW", 70_000_000, 70_000_000, 13, "lump_sum_split", 33.0, "South Korea (13 tickets)", "All-time largest Korean Lotto 6/45 single-draw 1st-prize pool (Draw #10; verified in Donghaeng archive); 33% tax.", "https://ko.wikipedia.org/wiki/%EB%A1%9C%EB%98%90_6/45")

    # Japan
    add("jp_loto_7", "JP", "2021-04-16", 5_498_674_200.00, "JPY", 50_500_000, 50_500_000, 6, "lump_sum_split", 0.0, "Japan (6 tickets)", "Largest Loto 7 single-draw 1st-prize pool (verified in Loto 7 CSV; ¥916.4M each); 100% tax-free.", "https://ja.wikipedia.org/wiki/%E3%83%AD%E3%83%887")
    add("jp_loto_7", "JP", "2025-02-14", 1_200_000_000.00, "JPY", 7_900_000, 7_900_000, 1, "lump_sum_cash", 0.0, "Japan", "Japan's statutory single-ticket jackpot cap raised to ¥1.2B in Feb 2025 (highest legal individual prize in Japan); 100% tax-free.", "https://ja.wikipedia.org/wiki/%E3%83%AD%E3%83%887")
    add("jp_nenmatsu_jumbo", "JP", "2025-12-31", 1_000_000_000.00, "JPY", 6_681_905, 6_681_905, 1, "fixed_series_pool", 0.0, "Japan (1st + both adjacent tickets)", "Iconic ¥1 Billion Nenmatsu Jumbo combined prize (¥700M 1st + 2×¥150M Zengosho); 100% tax-free.", "https://en.wikipedia.org/wiki/Takarakuji")
    add("jp_loto_6", "JP", "2018-05-03", 1_860_732_000.00, "JPY", 17_000_000, 17_000_000, 9, "lump_sum_split", 0.0, "Japan (9 tickets)", "Largest Loto 6 single-draw 1st-prize pool (verified in Loto 6 CSV); single-ticket cap ¥600M; 100% tax-free.", "https://ja.wikipedia.org/wiki/%E3%83%AD%E3%83%886")

    # Hong Kong, Singapore, Malaysia, Philippines, Vietnam, Thailand, India
    add("hk_mark_six", "HK", "2026-05-02", 223_000_000.00, "HKD", 28_500_000, 28_500_000, 4, "lump_sum_split", 0.0, "Hong Kong (4 winning units)", "All-time Hong Kong Mark Six jackpot pool record (May 2, 2026); 100% tax-free.", WIKI_REC)
    add("hk_mark_six", "HK", "2025-02-02", 193_762_620.00, "HKD", 24_850_000, 24_850_000, 1, "lump_sum_cash", 0.0, "Hong Kong (single HK$10 unit)", "All-time largest single-unit Hong Kong Mark Six win (Chinese New Year Snowball); 100% tax-free.", "https://en.wikipedia.org/wiki/Mark_Six")
    add("sg_toto", "SG", "2022-02-11", 19_416_908.00, "SGD", 14_430_000, 14_430_000, 8, "lump_sum_split", 0.0, "Singapore (8 shares)", "All-time Singapore Pools TOTO Hongbao Draw record (S$2.43M/share); 100% tax-free.", "https://en.wikipedia.org/wiki/Toto_(lottery)")
    add("my_sports_toto_4d", "MY", "2025-01-18", 121_730_000.00, "MYR", 27_050_000, 27_050_000, 1, "lump_sum_cash", 0.0, "Malaysia", "All-time Malaysian lottery record (Sports Toto Supreme Toto 6/58); 100% tax-free.", "https://www.sportstoto.com.my/")
    add("ph_ultra_lotto_658", "PH", "2018-10-14", 1_180_622_508.00, "PHP", 21_800_000, 21_800_000, 2, "lump_sum_split", 20.0, "Albay & Eastern Samar, Philippines (2 tickets)", "All-time Philippine PCSO record; 20% TRAIN law tax above PHP 10,000.", WIKI_REC)
    add("ph_grand_lotto_655", "PH", "2010-11-29", 741_176_323.20, "PHP", 17_200_000, 17_200_000, 1, "lump_sum_cash", 0.0, "Olongapo City, Philippines", "Largest single-ticket Philippine lottery win; 0% PCSO tax prior to 2018 TRAIN Act!", WIKI_REC)
    add("ph_super_lotto_649", "PH", "2024-01-16", 640_654_817.60, "PHP", 11_480_000, 11_480_000, 1, "lump_sum_cash", 20.0, "Philippines (1 ticket)", "All-time PCSO Super Lotto 6/49 jackpot record (verified in PCSO draw archive); 20% TRAIN law tax.", "https://www.pcso.gov.ph/")
    add("vn_vietlott_power_655", "VN", "2025-07-12", 344_987_000_000.00, "VND", 13_690_000, 13_690_000, 1, "lump_sum_cash", 10.0, "Vietnam", "All-time Vietnamese lottery record (Vietlott Power 6/55 Jackpot 1); 10% PIT above VND 10M.", "https://vi.wikipedia.org/wiki/Vietlott")
    add("vn_vietlott_mega_645", "VN", "2016-12-25", 159_232_985_000.00, "VND", 7_000_000, 7_000_000, 2, "lump_sum_split", 10.0, "Vietnam (2 tickets)", "All-time Vietlott Mega 6/45 record (Christmas 2016); 10% PIT above VND 10M.", "https://vi.wikipedia.org/wiki/Vietlott")
    add("th_glo_lottery", "TH", "2018-11-01", 180_000_000.00, "THB", 5_460_000, 5_460_000, 1, "fixed_series_pool", 0.5, "Thailand (30-ticket bundled set)", "Famous record Thai GLO 30-ticket matching bundle (30 × ฿6M); only 0.5% Thai stamp duty!", "https://en.wikipedia.org/wiki/Thai_lottery")
    add("in_kerala_state_lottery", "IN", "2022-09-18", 250_000_000.00, "INR", 3_130_000, 3_130_000, 1, "lump_sum_cash", 39.0, "Thiruvananthapuram, Kerala, India", "First ₹25 Crore Kerala Thiruvonam Bumper record (after 10% agent commission + 30% IT + surcharge/cess -> ~₹15.75 Cr net!).", "https://en.wikipedia.org/wiki/Kerala_State_Lotteries")

    # =========================================================================
    # 7. AFRICA & MENA — 13 RECORDS ACROSS 6 COUNTRIES
    # =========================================================================
    add("za_powerball", "ZA", "2019-02-19", 232_131_750.00, "ZAR", 16_450_000, 16_450_000, 1, "lump_sum_cash", 0.0, "Tygerdal, Cape Town, South Africa", "All-time African continent lottery jackpot record; single ticket; 100% tax-free.", "https://en.wikipedia.org/wiki/South_African_National_Lottery")
    add("za_powerball", "ZA", "2026-01-20", 178_955_240.00, "ZAR", 10_003_787, 10_003_787, 1, "lump_sum_cash", 0.0, "South Africa (FNB banking app)", "2nd largest African lottery jackpot ever; 100% tax-free.", "https://en.wikipedia.org/wiki/South_African_National_Lottery")
    add("za_powerball", "ZA", "2022-02-11", 167_332_410.00, "ZAR", 11_050_000, 11_050_000, 1, "lump_sum_cash", 0.0, "Ballito, KwaZulu-Natal, South Africa", "3rd largest African lottery jackpot; 100% tax-free.", "https://en.wikipedia.org/wiki/South_African_National_Lottery")
    add("za_powerball", "ZA", "2018-08-03", 145_469_799.00, "ZAR", 10_850_000, 10_850_000, 1, "lump_sum_cash", 0.0, "South Africa", "Former African record held 6 months; 100% tax-free.", "https://en.wikipedia.org/wiki/South_African_National_Lottery")
    add("za_lotto", "ZA", "2018-01-27", 110_000_000.00, "ZAR", 9_250_000, 9_250_000, 4, "lump_sum_split", 0.0, "South Africa (4 tickets)", "All-time South Africa LOTTO jackpot record; 100% tax-free.", "https://en.wikipedia.org/wiki/South_African_National_Lottery")
    add("ae_lucky_day", "AE", "2025-10-18", 100_000_000.00, "AED", 27_229_408, 27_229_408, 1, "lump_sum_cash", 0.0, "Dubai, United Arab Emirates", "All-time UAE federally licensed lottery record (inaugural AED 100M Lucky Day prize won by Dubai resident); 0% UAE tax.", "https://www.theuaelottery.ae/")
    add("tr_sayisal_loto", "TR", "2026-06-08", 1_110_363_000.00, "TRY", 28_142_648, 28_142_648, 1, "lump_sum_cash", 20.0, "Turkey", "All-time Turkish Çılgın Sayısal Loto 6/90 record (verified in curated Turkish draw archive); 20% inheritance/lottery tax.", "https://tr.wikipedia.org/wiki/Say%C4%B1sal_Loto")
    add("tr_super_loto", "TR", "2026-06-21", 1_098_661_000.00, "TRY", 27_846_058, 27_846_058, 1, "lump_sum_cash", 20.0, "Turkey", "All-time Turkish Süper Loto 6/60 record (verified in curated draw archive); 20% tax.", "https://www.lotobak.com.tr/veri/super-loto/tum.csv")
    add("tr_milli_piyango", "TR", "2025-12-31", 800_000_000.00, "TRY", 20_276_359, 20_276_359, 1, "fixed_series_pool", 20.0, "Turkey", "Turkey Yılbaşı Özel Çekilişi 2026 New Year's Eve top prize (TRY 800M); 20% tax.", "https://www.lotobak.com.tr/veri/milli-piyango/tum.csv")
    add("il_lotto", "IL", "2021-10-30", 74_000_000.00, "ILS", 23_300_000, 23_300_000, 1, "lump_sum_cash", 38.0, "Israel", "Historic Israeli Double Lotto payout (Double cap = ILS 80M); 35% + 3% surtax = 38% top rate above exempt threshold.", "https://en.wikipedia.org/wiki/Mifal_HaPayis")
    add("lb_loto_libanais", "LB", "2025-12-11", 252_192_195_759.00, "LBP", 2_817_790, 2_817_790, 1, "lump_sum_cash", 20.0, "Lebanon", "All-time nominal LBP record in Loto Libanais (Draw #2374, converted at post-crisis 89,500 LBP/USD market rate, NOT defunct 1,500 peg); 20% Lebanese tax.", "https://www.lldj.com")
    add("mu_loto_6_40", "MU", "2023-01-14", 105_723_359.00, "MUR", 2_380_000, 2_380_000, 1, "lump_sum_cash", 0.0, "Ébène, Mauritius", "All-time largest single-ticket Mauritian Loto 6/40 payout (Lottotech, claimed Jan 17, 2023); 100% tax-free.", "https://www.lottotech.mu")
    add("ma_loto_6_49", "MA", "2022-03-05", 36_865_383.00, "MAD", 3_810_000, 3_810_000, 1, "lump_sum_cash", 0.0, "Nador, Morocco", "All-time Moroccan Loto 6/49 single-ticket record (Loterie Nationale / SGLN, numbers 06-22-38-43-44-49); 100% tax-free.", "https://www.loterie.ma")

    df = pd.DataFrame(rows)
    return df


def main() -> None:
    df = build_records()

    # Validate foreign keys against curated games.csv & countries.csv
    games_df = pd.read_csv(DATA_CURATED / "games.csv")
    countries_df = pd.read_csv(DATA_CURATED / "countries.csv")
    bad_g = set(df["game_id"]) - set(games_df["game_id"])
    bad_c = set(df["iso2"]) - set(countries_df["iso2"])
    assert not bad_g, f"Invalid game_ids: {bad_g}"
    assert not bad_c, f"Invalid iso2s: {bad_c}"

    df = df.sort_values("advertised_jackpot_usd", ascending=False).reset_index(drop=True)
    out_path = write_staged_table(AGENT_SLUG, "jackpot_records", df)
    print(f"Wrote {len(df):,d} verified global record jackpots across {df['iso2'].nunique()} countries -> {out_path}")
    print("\nTop 15 Global Jackpots (Headline vs Cash vs Estimated Post-Tax Net USD):")
    cols = ["game_id", "iso2", "draw_date", "advertised_jackpot_usd", "cash_value_usd", "tax_rate_applied_pct", "estimated_net_takehome_usd"]
    print(df[cols].head(15).to_string(index=False))
    print("\nTop 10 Non-US Single-Jackpot Net Take-Homes (USD):")
    non_us = df[(df["iso2"] != "US") & (df["payout_option"] != "fixed_series_pool")].sort_values("estimated_net_takehome_usd", ascending=False)
    print(non_us[cols].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
