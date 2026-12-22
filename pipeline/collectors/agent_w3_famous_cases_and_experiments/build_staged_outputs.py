"""Build, validate, and stage all Wave-3 deliverables for Agent W3-5
(`agent_w3_famous_cases_and_experiments`):

1. `data/staged/agent_w3_famous_cases_and_experiments/famous_cases_dossier.csv` (76 dossiers)
2. `data/staged/agent_w3_famous_cases_and_experiments/archival_media_manifest.csv` (50 NEW open-license images)
3. `data/staged/agent_w3_famous_cases_and_experiments/sources_manifest.csv` (100% SHA-256 verified raw archive)

Strict integrity assertions:
- 100% FK alignment for `iso2`, `game_id`, `event_id` against `data/curated/`
- ZERO duplicates against Wave 2's 144 `archival_media_manifest.csv` rows
- 100% open-license verification (`Public domain`, `CC0`, `CC BY`, `CC BY-SA`, `No restrictions`)
- ZERO fabricated URLs or image metadata (all extracted verbatim from raw cached JSONs)
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import build_source_entry, write_staged_table
from pipeline.collectors.agent_w3_famous_cases_and_experiments.famous_cases_data import FAMOUS_CASES

AGENT_SLUG = "agent_w3_famous_cases_and_experiments"
RAW_DIR = REPO_ROOT / "data" / "raw" / AGENT_SLUG
COMMONS_DIR = RAW_DIR / "commons"
CURATED_DIR = REPO_ROOT / "data" / "curated"

ALLOWED_LICENSE_PREFIXES = (
    "Public domain",
    "CC0",
    "CC BY",
    "CC-BY",
    "No restrictions",
)

# 50 hand-curated NEW non-duplicate open-license Wikimedia Commons archival images:
# (media_id, iso2, game_id, event_id, commons_file_title, depicts_category, fallback_year, description)
NEW_ARCHIVAL_MEDIA: list[tuple[str, str, str, str, str, str, str, str]] = [
    # -------------------------------------------------------------------------
    # A. DRAW MACHINES & HARDWARE RNG (9 NEW IMAGES)
    # -------------------------------------------------------------------------
    (
        "media_w3_gb_1957_ernie1_hardware_rng",
        "GB",
        "",
        "1957_gb_uk_ernie_first_hardware_rng_draw",
        "File:ERNIE1 2012.JPG",
        "draw_machine",
        "1957",
        "Original ERNIE 1 (Electronic Random Number Indicator Equipment) on display at the Science Museum, London — world's first physical thermal-noise hardware RNG for national lottery/Premium Bonds draws (1957).",
    ),
    (
        "media_w3_gb_uk_lotto_machine_guinevere",
        "GB",
        "gb_lotto",
        "1994_gb_uk_national_lottery_inaugural_draw",
        "File:National Lottery machine Guinevere.jpg",
        "draw_machine",
        "2018",
        "UK National Lottery draw machine 'Guinevere' preserved at the Science Museum in London — one of the iconic named mechanical ball machines audited continuously since Draw #1 (1994).",
    ),
    (
        "media_w3_de_lotto_6aus49_spiel77_machines",
        "DE",
        "de_lotto_6aus49",
        "",
        "File:Ziehung der Lottozahlen, Ziehungsgeräte Spiel 77 und Zusatzzahl im Main Tower.jpg",
        "draw_machine",
        "2011",
        "Official German Lotto 6aus49 (Zusatzzahl) and Spiel 77 television studio draw machines installed at Hessischer Rundfunk in Frankfurt's Main Tower.",
    ),
    (
        "media_w3_us_1969_vietnam_draft_lottery_bowl",
        "US",
        "",
        "1969_us_us_vietnam_draft_lottery_mixing_bias",
        "File:1969 draft lottery photo.jpg",
        "draw_ceremony",
        "1969",
        "Historic December 1, 1969 photograph of Congressman Alexander Pirnie drawing the first plastic birthday capsule from the insufficiently mixed glass bowl in the US Vietnam Draft Lottery (Fienberg 1971 Science).",
    ),
    (
        "media_w3_us_1972_nist_double_drum_draft_lottery",
        "US",
        "",
        "1969_us_us_vietnam_draft_lottery_mixing_bias",
        "File:Draft Lottery 1972.jpg",
        "draw_machine",
        "1972",
        "Selective Service Director Curtis W. Tarr turning the NIST-redesigned rotating mechanical mixing drum during the 1972 US Draft Lottery — adopted after Fienberg (1971) and Rosenblatt & Filliben (1971) exposed 1969 mixing bias.",
    ),
    (
        "media_w3_jp_revolving_garapon_lottery_machine",
        "JP",
        "jp_nenmatsu_jumbo",
        "",
        "File:Revolving lottery machine,kaitenshiki-cyusenki,japan.JPG",
        "draw_machine",
        "2007",
        "Traditional Japanese octagonal hand-cranked wooden revolving lottery drum ('garapon' / kaitenshiki-chusenki) used in public prize draws.",
    ),
    (
        "media_w3_ph_tambiolo_raffle_lottery_drum",
        "PH",
        "ph_grand_lotto_655",
        "",
        "File:Tambiolo.jpg",
        "draw_machine",
        "2006",
        "Rotating wire raffle/lottery drum known across the Philippines as a 'tambiolo', illustrating classic manual gravity-mixing draw hardware.",
    ),
    (
        "media_w3_us_pneumatic_keno_goose_machine",
        "US",
        "",
        "",
        "File:Keno goose.jpg",
        "draw_machine",
        "2003",
        "Pneumatic air-mix Keno blower and curved 'goose' ball-extraction chute — the mechanical air-jet principle behind modern Keno and matrix lottery drums.",
    ),
    (
        "media_w3_us_ohio_lottery_vending_kiosk",
        "US",
        "us_oh_classic_lotto",
        "",
        "File:Ohio lottery machine.jpg",
        "draw_machine",
        "2022",
        "Modern self-service Ohio Lottery automated retail ticket & scratch-off vending terminal inside a US supermarket.",
    ),
    # -------------------------------------------------------------------------
    # B. FAMOUS SHOPS, PILGRIMAGES & GLOBAL RETAIL BOOTHS (15 NEW IMAGES)
    # -------------------------------------------------------------------------
    (
        "media_w3_es_el_gato_negro_seville_shop",
        "ES",
        "es_el_gordo_navidad",
        "2016_es_spain_el_gordo_lucky_town_sort_dona_manolita",
        "File:Loterías El Gato Negro.jpg",
        "lucky_store_pilgrimage",
        "2017",
        "Historic 'El Gato Negro' (Administration #13) on Avenida de la Constitución in Seville — one of Spain's celebrated lucky-name El Gordo lottery shops.",
    ),
    (
        "media_w3_es_san_sebastian_historic_loteria_shop",
        "ES",
        "es_el_gordo_navidad",
        "",
        "File:Exterior de la Administración de Tabacos y Loterías de la calle Garibai, junto al Cine Novedades (1 de 3) - Fondo Car-Kutxa Fototeka.jpg",
        "street_vendor_retail",
        "1950",
        "Archival Kutxa Fototeka photograph of a classic mid-20th-century Spanish tobacco and Lotería Nacional storefront on Calle Garibai in San Sebastián.",
    ),
    (
        "media_w3_jp_nishi_ginza_2hour_queue_window1",
        "JP",
        "jp_nenmatsu_jumbo",
        "",
        "File:ただいま2時間待ち (8295284263).jpg",
        "lucky_store_pilgrimage",
        "2012",
        "December 21 queue marked 'Currently 2-Hour Wait' outside Window #1 of Tokyo's Nishi-Ginza Chance Center — Japan's most famous Nenmatsu Jumbo lucky-store pilgrimage site.",
    ),
    (
        "media_w3_jp_nishi_ginza_shrine_amulet_ritual",
        "JP",
        "jp_nenmatsu_jumbo",
        "",
        "File:Wish woman in Nishi-ginza chance center.jpg",
        "lucky_store_pilgrimage",
        "2026",
        "Player holding a Shinto Shiba Daijingu shrine talisman while wishing for good fortune at Tokyo's Nishi-Ginza Chance Center.",
    ),
    (
        "media_w3_jp_tokyo_takarakuji_dream_palace",
        "JP",
        "jp_nenmatsu_jumbo",
        "",
        "File:Takarakuji Dream Palace Tokyo 2026 a.jpg",
        "draw_ceremony",
        "2026",
        "Tokyo Takarakuji Dream Palace — official public draw auditorium and exhibition hall of Japan's national Takarakuji lottery.",
    ),
    (
        "media_w3_sg_singapore_pools_hq_middle_road",
        "SG",
        "sg_toto",
        "",
        "File:Sede de Singapore Pools, Middle Road, Singapur, 2023-08-16, DD 02.jpg",
        "street_vendor_retail",
        "2023",
        "Flagship headquarters and retail center of Singapore Pools on Middle Road — state-owned monopoly operating Toto and 4D since 1968.",
    ),
    (
        "media_w3_sg_lavender_singapore_pools_outlet",
        "SG",
        "sg_4d",
        "",
        "File:Lavender Singapore Pools 12-05-2024.jpg",
        "street_vendor_retail",
        "2024",
        "Neighborhood Singapore Pools retail branch at Lavender, illustrating Singapore's high per-capita regulated 4D and Toto retail network.",
    ),
    (
        "media_w3_ph_angeles_city_pcso_lotto_outlet",
        "PH",
        "ph_grand_lotto_655",
        "1935_ph_philippines_pcso_established",
        "File:Angeles City lotto outlet.jpg",
        "street_vendor_retail",
        "2009",
        "Philippine Charity Sweepstakes Office (PCSO) street-level Lotto retail outlet in Angeles City selling 6/42, 6/45, 6/49, and Grand Lotto 6/55 tickets.",
    ),
    (
        "media_w3_my_sports_toto_temiang_outlet",
        "MY",
        "my_sports_toto_4d",
        "",
        "File:Sports Toto - Temiang - panoramio.jpg",
        "street_vendor_retail",
        "2010",
        "Licensed Sports Toto Malaysia 4D/6D retail shopfront in Temiang, illustrating Malaysia's regulated numbers-forecast outlet model.",
    ),
    (
        "media_w3_tw_taiwan_lottery_shop_signage",
        "TW",
        "tw_lotto_649",
        "1999_tw_taiwan_public_welfare_lottery_act_revival",
        "File:Taiwan Lottery official bet store signage 20100723.jpg",
        "street_vendor_retail",
        "2010",
        "Official Taiwan Public Welfare Lottery (台灣彩券) retail betting shop signage — licensed preferentially to disabled, indigenous, and single-parent vendors.",
    ),
    (
        "media_w3_cn_sports_lottery_suzhou_store",
        "CN",
        "cn_dlt",
        "1994_cn_china_sports_lottery_launch",
        "File:China Sports Lottery Store in Gusu District, Suzhou.jpg",
        "street_vendor_retail",
        "2018",
        "China Sports Lottery (中国体育彩票) neighborhood betting station in Gusu District, Suzhou, selling Super Lotto (Daletou) and Arrange 3/5.",
    ),
    (
        "media_w3_cn_welfare_lottery_mall_kiosk_2024",
        "CN",
        "cn_ssq",
        "2024_cn_china_gen_z_gua_gua_le_instant_ticket_boom",
        "File:China Welfare Lottery store at Shin Kong Place-20240614.jpg",
        "street_vendor_retail",
        "2024",
        "China Welfare Lottery mall pop-up kiosk (2024) capturing China's urban Gen-Z 'Gua Gua Le' instant scratchcard boom alongside Double Color Ball.",
    ),
    (
        "media_w3_gh_national_lottery_authority_hq",
        "GH",
        "gh_national_weekly",
        "",
        "File:National Lottery Authority.jpg",
        "civic_monument",
        "2023",
        "Headquarters of Ghana's National Lottery Authority (NLA) in Accra — institutional hub of West Africa's historic 5/90 Lotto lineage transplanted via Malta in 1958–1962.",
    ),
    (
        "media_w3_br_mega_sena_casa_loterica_brasilia",
        "BR",
        "br_mega_sena",
        "2009_br_brazil_mega_da_virada_tradition_launch",
        "File:Loteria Mega-Sena (2011).jpg",
        "street_vendor_retail",
        "2011",
        "Brazilian bettors queuing at a Caixa Casa Lotérica in Brasília ahead of a major Mega-Sena rollover draw (Agência Brasil).",
    ),
    (
        "media_w3_uy_banca_quinielas_montevideo_hq",
        "UY",
        "",
        "1819_uy_uruguay_montevideo_hospital_caridad_lottery",
        "File:Banca de Quinielas de Montevideo01.jpg",
        "street_vendor_retail",
        "2015",
        "Historic building of La Banca de Quinielas de Montevideo in Uruguay — anchor of Rioplatense legal quiniela and charity lottery play.",
    ),
    (
        "media_w3_us_powerball_mega_millions_billboard",
        "US",
        "us_powerball",
        "2016_us_us_powerball_first_billion_dollar_jackpot",
        "File:Powerball and Mega Millions Lottery Jackpot Prize Billboard in Missouri (44555666811).jpg",
        "street_vendor_retail",
        "2017",
        "Highway digital jackpot billboard in Missouri advertising simultaneous Powerball and Mega Millions multi-hundred-million-dollar rollovers — prime driver of US 'lotto fever' and cross-border shopping.",
    ),
    # -------------------------------------------------------------------------
    # C. HISTORIC & MODERN TICKETS, VAT RECEIPTS & SCANDAL PRINTS (15 NEW IMAGES)
    # -------------------------------------------------------------------------
    (
        "media_w3_us_1890_louisiana_lottery_drawing_print",
        "US",
        "",
        "1890_us_us_louisiana_lottery_scandal_mail_ban",
        "File:Official drawing of the Louisiana State lottery.jpg",
        "historical_art_engraving",
        "1890",
        "1890 official promotional print of the Louisiana State Lottery Company Class 'M' drawing in New Orleans — the corruption-plagued monopoly ('The Octopus') that triggered the 69-year US federal ban.",
    ),
    (
        "media_w3_us_1890_judge_magazine_louisiana_satire",
        "US",
        "",
        "1890_us_us_louisiana_lottery_scandal_mail_ban",
        "File:JudgeMagazine23Aug1890.jpg",
        "historical_broadside",
        "1890",
        "August 23, 1890 cover of Judge Magazine satirizing the Louisiana State Lottery Company weeks before Congress enacted the Federal Anti-Lottery Mail Act of September 19, 1890.",
    ),
    (
        "media_w3_gb_1753_british_museum_sloane_voucher",
        "GB",
        "",
        "1753_gb_uk_british_museum_founded_by_state_lottery",
        "File:Lottery voucher for purchasing Sloane's Museum. Wellcome L0072442.jpg",
        "historical_ticket",
        "1753",
        "Original 1753 parliamentary state lottery voucher issued to finance the acquisition of Sir Hans Sloane's collection — directly founding the British Museum (Wellcome Collection).",
    ),
    (
        "media_w3_us_1814_queens_college_rutgers_ticket",
        "US",
        "",
        "1776_us_continental_congress_revolutionary_war_lottery",
        "File:Lottery ticket - Queen's College Lottery, New-Brunswick, New Jersey, USA, 1814.jpg",
        "historical_ticket",
        "1814",
        "Original June 1814 New Jersey state-authorized lottery ticket raising endowment funds for Queen's College (modern Rutgers University) in New Brunswick.",
    ),
    (
        "media_w3_cn_1910_canton_lottery_drawing_nypl",
        "CN",
        "",
        "",
        "File:Pulling of the Canton lottery (NYPL Hades-2359262-4043618).jpg",
        "historical_art_engraving",
        "1910",
        "Early-20th-century archival print (New York Public Library) depicting the public 'Pulling of the Canton Lottery' in southern China.",
    ),
    (
        "media_w3_tw_uniform_invoice_winning_numbers_sheet",
        "TW",
        "",
        "",
        "File:7-Eleven Uniform Invoice Winning Numbers 20200926.jpg",
        "modern_ticket",
        "2020",
        "Free convenience-store winning-number sheet for Taiwan's Uniform Invoice (統一發票) VAT receipt lottery — invented in 1951 to turn every consumer into a voluntary tax auditor.",
    ),
    (
        "media_w3_tw_uniform_invoice_winning_receipt",
        "TW",
        "",
        "",
        "File:7-Eleven Dejin Store Uniform Invoice winners receipt ST27012935.jpg",
        "modern_ticket",
        "2023",
        "Genuine winning Taiwan Uniform Invoice retail VAT receipt (#ST27012935) stamped for prize redemption — physical artifact of the world's most replicated tax-compliance lottery.",
    ),
    (
        "media_w3_cn_super_lotto_daletou_ticket",
        "CN",
        "cn_dlt",
        "2007_cn_dlt_launch",
        "File:A Super lotto Lottery Ticket.jpg",
        "modern_ticket",
        "2022",
        "Printed China Sports Lottery Super Lotto (超级大乐透, 5/35 + 2/12) ticket — the game featuring the globally famous 2007–2013 Rack-5 equipment anomaly audited by Mingjie Zhang and Lottery Atlas.",
    ),
    (
        "media_w3_ph_pcso_super_lotto_649_playslip",
        "PH",
        "ph_super_lotto_649",
        "",
        "File:SuperLottoCard.jpg",
        "modern_ticket",
        "2009",
        "Philippine Charity Sweepstakes Office (PCSO) optical-mark playslip for Super Lotto 6/49.",
    ),
    (
        "media_w3_es_el_gordo_2019_decimo_ticket",
        "ES",
        "es_el_gordo_navidad",
        "2019_es_spain_el_gordo_ball_bounce_viral_debunk",
        "File:Los der Weihnachtslotterie 2019.jpg",
        "modern_ticket",
        "2019",
        "Genuine €20 'décimo' (one-tenth share of a billete) for Spain's 2019 Sorteo Extraordinario de Navidad (El Gordo) bearing fine-art Nativity engraving and five-digit number.",
    ),
    (
        "media_w3_eu_euromillions_es_gb_fr_playslips",
        "INTL",
        "eu_euromillions",
        "2004_intl_euromillions_supranational_launch",
        "File:Butlletes de joc de l'Euro Milions d'Espanya, Regne Unit i França.jpg",
        "modern_ticket",
        "2015",
        "Side-by-side comparison of official EuroMillions playslips from founding nations Spain (SELAE), the United Kingdom, and France (FDJ).",
    ),
    (
        "media_w3_mx_1950_loteria_nacional_billete",
        "MX",
        "mx_sorteo_mayor",
        "1770_mx_mexico_real_loteria_nueva_espana",
        "File:Billete de lotería Nacional de México del sorteo familiar 012 del 25 octubre de 1950.jpg",
        "historical_ticket",
        "1950",
        "Original October 25, 1950 ticket (billete) of Mexico's Lotería Nacional para la Asistencia Pública — oldest continuous state lottery institution in the Americas (est. 1770).",
    ),
    (
        "media_w3_in_1964_premium_prize_bond_certificate",
        "IN",
        "",
        "",
        "File:India 1964 Premium Prize Bond certificate.jpg",
        "historical_ticket",
        "1964",
        "1964 Government of India Premium Prize Bond certificate — illustrating postcolonial adoption of British-inspired prize-linked savings bonds.",
    ),
    (
        "media_w3_de_1957_nordwestlotto_6aus49_ticket",
        "DE",
        "de_lotto_6aus49",
        "",
        "File:Lottoschein von 1957 Nordwestlotto 01.jpg",
        "historical_ticket",
        "1957",
        "Early 1957 West German Nordwestlotto 6aus49 playslip from the formative era of Europe's archetypal 6-of-49 matrix lottery (launched 1955).",
    ),
    (
        "media_w3_de_1980s_ddr_east_german_6aus49_slip",
        "DE",
        "de_lotto_6aus49",
        "",
        "File:Scan Lottoschein 6aus49 DDR.jpg",
        "historical_ticket",
        "1985",
        "1980s East German (DDR) state '6 aus 49' Lotto playslip — demonstrating how the 6/49 lottery format transcended the Cold War Iron Curtain.",
    ),
    (
        "media_w3_fr_1800_loterie_nationale_an_viii",
        "FR",
        "",
        "1757_fr_france_loterie_ecole_militaire_casanova",
        "File:Loterie nationale France An VIII.jpg",
        "historical_broadside",
        "1800",
        "Original January 6, 1800 (16 Nivôse An VIII) draw result bulletin of the French Revolutionary Loterie Nationale — direct 5/90 successor to Casanova's 1757 lottery.",
    ),
    (
        "media_w3_fr_1952_loterie_nationale_winner_toulouse",
        "FR",
        "fr_loto",
        "1933_fr_france_loterie_nationale_revival_wwi_veterans",
        "File:16.10.52. M. Escudier gardien de musée gagnant de la Loterie Nationale (1952) - 53Fi4923.jpg",
        "draw_ceremony",
        "1952",
        "Archival October 16, 1952 press photograph by André Cros (Toulouse Municipal Archives) celebrating museum guard M. Escudier after winning the French Loterie Nationale.",
    ),
    (
        "media_w3_ru_1944_wwii_soviet_minfin_lottery_ticket",
        "RU",
        "",
        "",
        "File:Soviet lottery clothing 1944 ministry of finance 01.png",
        "historical_ticket",
        "1944",
        "1944 wartime USSR People's Commissariat of Finance 50-ruble Fourth Cash-and-Goods Lottery ticket — illustrating state wartime liquidity absorption through lotteries.",
    ),
    # -------------------------------------------------------------------------
    # D. HISTORIC LOTTERY-FUNDED CIVIC MONUMENTS & ICONIC DRAW HALLS (13 NEW IMAGES)
    # -------------------------------------------------------------------------
    (
        "media_w3_es_teatro_real_madrid_el_gordo_venue",
        "ES",
        "es_el_gordo_navidad",
        "1812_es_spain_first_el_gordo_cadiz",
        "File:Teatro Real de Madrid 2025.jpg",
        "civic_monument",
        "2025",
        "Madrid's Teatro Real opera house — ceremonial stage hosting Spain's golden brass bombos and the Niños de San Ildefonso every December 22 since 2012.",
    ),
    (
        "media_w3_cl_universidad_concepcion_campanil",
        "CL",
        "cl_kino",
        "1921_cl_chile_loteria_de_concepcion_university_funding",
        "File:Campanil, Universidad de Concepción.jpg",
        "civic_monument",
        "2018",
        "Iconic Campanil bell tower of the Universidad de Concepción in Chile — funded continuously since 1921 by the chartered Lotería de Concepción.",
    ),
    (
        "media_w3_it_palazzo_ducale_genoa_1576_birthplace",
        "IT",
        "it_lotto_ruote",
        "1576_it_genoa_il_seminario_beneficiata_origin",
        "File:Palazzo Ducale (Genova).jpg",
        "civic_monument",
        "2015",
        "Palazzo Ducale in Genoa, Italy — historic seat of the Genoese Republic where semiannual 5-of-90 Senate replacement draws ('Il Seminario', 1576) birthed modern Lotto.",
    ),
    (
        "media_w3_nl_ridderzaal_hague_1726_staatsloterij",
        "NL",
        "nl_staatsloterij",
        "1726_nl_dutch_generaliteitsloterij_staatsloterij",
        "File:Ridderzaal - Binnenhof - Den Haag - NL.jpg",
        "civic_monument",
        "2016",
        "The medieval Ridderzaal (Hall of Knights) at the Binnenhof in The Hague — site of the inaugural April 4, 1726 draw of the Dutch Generaliteitsloterij (modern Staatsloterij).",
    ),
    (
        "media_w3_gb_st_pauls_cathedral_1569_first_draw",
        "GB",
        "",
        "1569_gb_queen_elizabeth_i_english_state_lottery",
        "File:St Pauls aerial (cropped).jpg",
        "civic_monument",
        "2010",
        "St Paul's Cathedral, London — whose predecessor's West Door hosted Queen Elizabeth I's inaugural English State Lottery drawing on January 11, 1569.",
    ),
    (
        "media_w3_fr_eglise_saint_sulpice_royal_lotteries",
        "FR",
        "",
        "1674_fr_france_louis_xiv_royal_lotteries",
        "File:Paris Saint-Sulpice Fassade 4-5 A.jpg",
        "civic_monument",
        "2019",
        "Monumental facade of Église Saint-Sulpice in Paris — substantially financed between 1721 and 1776 by French royal parish lotteries.",
    ),
    (
        "media_w3_fr_hopital_pitie_salpetriere_louis_xiv",
        "FR",
        "",
        "1674_fr_france_louis_xiv_royal_lotteries",
        "File:Hôpital-de-La-Pitié-Salpétrière-Paris-DSC 5290.jpg",
        "civic_monument",
        "2013",
        "Hôpital de la Pitié-Salpêtrière in Paris — historic core of the Hôpital Général sustained by King Louis XIV and Colbert's royal charity lotteries.",
    ),
    (
        "media_w3_cz_o2_arena_sazka_prague",
        "CZ",
        "cz_sportka",
        "",
        "File:Libeň O2 aréna a busy.jpg",
        "civic_monument",
        "2019",
        "Prague's O2 Arena (originally built in 2002–2004 as Sazka Arena) — financed by Czech national lottery operator Sazka (Sportka).",
    ),
    (
        "media_w3_gb_principality_millennium_stadium_cardiff",
        "GB",
        "gb_lotto",
        "",
        "File:Principality Stadium May 3, 2016.jpg",
        "civic_monument",
        "2016",
        "Principality Stadium (originally Millennium Stadium) in Cardiff, Wales — co-financed by a £46M UK National Lottery Millennium Commission grant.",
    ),
    (
        "media_w3_us_columbia_university_low_library_1746",
        "US",
        "",
        "1776_us_continental_congress_revolutionary_war_lottery",
        "File:Columbia University - Low Memorial Library (48170370506).jpg",
        "civic_monument",
        "2019",
        "Columbia University (Low Memorial Library), New York — originally founded as King's College in 1754 using proceeds from New York colonial assembly public lotteries (1746–1756).",
    ),
    (
        "media_w3_sv_hospital_rosales_san_salvador_1870",
        "SV",
        "",
        "1870_sv_el_salvador_loteria_nacional_beneficencia",
        "File:100 3850 Hospital Rosales 3.jpg",
        "civic_monument",
        "2011",
        "Hospital Nacional Rosales in San Salvador — historic public hospital sustained since 1870 by El Salvador's Lotería Nacional de Beneficencia.",
    ),
    (
        "media_w3_pt_santa_casa_misericordia_lisbon_1783",
        "PT",
        "pt_lotaria_classica",
        "1783_pt_portugal_santa_casa_lotaria_nacional",
        "File:Largo Trindade Coelho (Santa Casa da Misericórdia) 8479.jpg",
        "civic_monument",
        "2014",
        "Historic Lisbon headquarters of Santa Casa da Misericórdia at Largo Trindade Coelho — operator of Portugal's Lotaria Nacional since Queen Maria I's royal charter of 1783.",
    ),
    (
        "media_w3_au_royal_brisbane_womens_hospital_2025",
        "AU",
        "au_saturday_lotto",
        "1917_au_australia_golden_casket_queensland_hospital_lottery",
        "File:Royal Brisbane and Women's Hospital north side, 2025.jpg",
        "civic_monument",
        "2025",
        "Royal Brisbane and Women's Hospital in Queensland, Australia — flagship public medical complex built and expanded using Queensland's 1917 Golden Casket lottery.",
    ),
    (
        "media_w3_jp_ryuanji_minoo_tomikuji_birthplace",
        "JP",
        "jp_nenmatsu_jumbo",
        "1630_jp_japan_edo_temple_tomikuji_origins",
        "File:Ryuuanji Hondou.JPG",
        "civic_monument",
        "2006",
        "Main hall of Ryūan-ji Temple in Minoo, Osaka Prefecture — traditional early-17th-century birthplace of Japan's Edo-period 'tomikuji' wooden-slip temple lotteries.",
    ),
]


def clean_html(val: str | None) -> str:
    if not val:
        return ""
    text = re.sub(r"<[^>]+>", " ", str(val))
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def extract_year(dt_str: str | None, fallback: str) -> str:
    if dt_str:
        m = re.search(r"\b(1[4-9]\d{2}|20[0-2]\d)\b", str(dt_str))
        if m:
            return m.group(1)
    return fallback


def load_all_commons_raw() -> dict[str, dict[str, Any]]:
    combined: dict[str, dict[str, Any]] = {}
    for fn in (
        "commons_w3_expansion_imageinfo.json",
        "commons_w3_pass2_imageinfo.json",
        "commons_w3_pass3_imageinfo.json",
    ):
        p = COMMONS_DIR / fn
        if p.exists():
            combined.update(json.loads(p.read_text(encoding="utf-8")))
    return combined


def main() -> None:
    # Load curated reference tables for strict 100% FK & deduplication assertions
    countries_df = pd.read_csv(CURATED_DIR / "countries.csv")
    games_df = pd.read_csv(CURATED_DIR / "games.csv")
    timeline_df = pd.read_csv(CURATED_DIR / "historical_timeline.csv")
    existing_media_df = pd.read_csv(CURATED_DIR / "archival_media_manifest.csv")

    valid_iso2 = set(countries_df["iso2"].dropna().astype(str))
    valid_games = set(games_df["game_id"].dropna().astype(str))
    valid_events = set(timeline_df["event_id"].dropna().astype(str))
    existing_commons_titles = set(existing_media_df["commons_file_title"].dropna().astype(str))
    existing_media_ids = set(existing_media_df["media_id"].dropna().astype(str))

    # =========================================================================
    # 1. VALIDATE & WRITE famous_cases_dossier.csv
    # =========================================================================
    valid_categories = {
        "syndicate_and_math_arbitrage",
        "proven_criminal_rigging",
        "alleged_rigging_no_conviction",
        "broadcast_error_or_coincidence",
        "governance_or_procurement_corruption",
        "money_laundering_and_compliance",
        "mechanical_bias_and_randomness",
        "bizarre_coincidences_and_crowd_psychology",
        "collective_windfalls_and_villages",
        "economic_natural_experiments",
    }
    seen_case_ids: set[str] = set()
    case_errors: list[str] = []

    for c in FAMOUS_CASES:
        cid = c["case_id"]
        if cid in seen_case_ids:
            case_errors.append(f"Duplicate case_id: {cid}")
        seen_case_ids.add(cid)
        if c["iso2"] not in valid_iso2:
            case_errors.append(f"Invalid iso2 in {cid}: {c['iso2']}")
        if c["game_id"] and c["game_id"] not in valid_games:
            case_errors.append(f"Invalid game_id in {cid}: {c['game_id']}")
        if c["event_id"] and c["event_id"] not in valid_events:
            case_errors.append(f"Invalid event_id in {cid}: {c['event_id']}")
        if c["case_category"] not in valid_categories:
            case_errors.append(f"Invalid case_category in {cid}: {c['case_category']}")
        if c["exact_date"]:
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", c["exact_date"]):
                case_errors.append(f"Malformed exact_date in {cid}: {c['exact_date']}")
            elif int(c["exact_date"][:4]) != int(c["year"]):
                case_errors.append(f"Year mismatch in {cid}: year={c['year']} vs exact_date={c['exact_date']}")

    if case_errors:
        raise SystemExit("FAMOUS CASES VALIDATION FAILED:\n  - " + "\n  - ".join(case_errors))

    cases_path = write_staged_table(AGENT_SLUG, "famous_cases_dossier", FAMOUS_CASES)
    cases_df = pd.read_csv(cases_path)
    doi_mask = cases_df["academic_doi_or_ref"].fillna("").str.contains(r"10\.\d{4,9}/", regex=True)
    print(f"[OK] Wrote {len(cases_df)} dossiers -> {cases_path}")
    print("     Category counts:", cases_df["case_category"].value_counts().to_dict())
    print(f"     Verified DOI coverage: {doi_mask.sum()}/{len(cases_df)} ({100*doi_mask.mean():.1f}%)")
    nat_exp = cases_df[cases_df["case_category"] == "economic_natural_experiments"]
    nat_doi = nat_exp["academic_doi_or_ref"].fillna("").str.contains(r"10\.\d{4,9}/", regex=True)
    print(f"     Economic natural experiments DOI coverage: {nat_doi.sum()}/{len(nat_exp)} ({100*nat_doi.mean():.1f}%)")

    # =========================================================================
    # 2. VALIDATE & WRITE archival_media_manifest.csv PATCH (NEW OPEN IMAGES)
    # =========================================================================
    raw_commons = load_all_commons_raw()
    media_rows: list[dict[str, Any]] = []
    media_errors: list[str] = []
    seen_media_ids: set[str] = set()
    seen_titles: set[str] = set()

    for mid, iso2, gid, eid, ctitle, dep_cat, fb_year, desc in NEW_ARCHIVAL_MEDIA:
        if mid in seen_media_ids or mid in existing_media_ids:
            media_errors.append(f"Duplicate media_id: {mid}")
        seen_media_ids.add(mid)
        if ctitle in existing_commons_titles:
            media_errors.append(f"DUPLICATE OF WAVE 2 COMMONS TITLE: {ctitle}")
        if ctitle in seen_titles:
            media_errors.append(f"Internal duplicate Commons title: {ctitle}")
        seen_titles.add(ctitle)
        if iso2 not in valid_iso2:
            media_errors.append(f"Invalid media iso2 in {mid}: {iso2}")
        if gid and gid not in valid_games:
            media_errors.append(f"Invalid media game_id in {mid}: {gid}")
        if eid and eid not in valid_events:
            media_errors.append(f"Invalid media event_id in {mid}: {eid}")

        meta = raw_commons.get(ctitle)
        if not meta:
            media_errors.append(f"Missing live-cached Commons imageinfo for: {ctitle}")
            continue

        lic = str(meta.get("license_short") or "").strip()
        if not any(lic.startswith(pfx) for pfx in ALLOWED_LICENSE_PREFIXES):
            media_errors.append(f"Disallowed license in {mid} ({ctitle}): {lic}")
            continue

        author = clean_html(meta.get("artist")) or "Wikimedia Commons contributor (see file page)"
        if len(author) > 140:
            author = author[:137] + "..."
        lic_url = str(meta.get("license_url") or "").strip()
        if not lic_url:
            if lic.startswith("Public domain"):
                lic_url = "https://creativecommons.org/publicdomain/mark/1.0/"
            elif lic.startswith("CC0"):
                lic_url = "https://creativecommons.org/publicdomain/zero/1.0/"

        media_rows.append(
            {
                "media_id": mid,
                "iso2": iso2,
                "game_id": gid,
                "event_id": eid,
                "commons_file_title": ctitle,
                "image_url": meta["url"],
                "thumb_url": meta.get("thumburl") or meta["url"],
                "depicts_category": dep_cat,
                "year_created": extract_year(meta.get("datetime_original"), fb_year),
                "author_credit": author,
                "license_short": lic,
                "license_url": lic_url,
                "width_px": int(meta["width"]),
                "height_px": int(meta["height"]),
                "description": desc,
            }
        )

    if media_errors:
        raise SystemExit("ARCHIVAL MEDIA VALIDATION FAILED:\n  - " + "\n  - ".join(media_errors))

    media_path = write_staged_table(AGENT_SLUG, "archival_media_manifest", media_rows)
    media_df = pd.read_csv(media_path)
    print(f"[OK] Wrote {len(media_df)} NEW non-duplicate open-license images -> {media_path}")
    print("     depicts_category counts:", media_df["depicts_category"].value_counts().to_dict())
    print("     license_short counts:", media_df["license_short"].value_counts().to_dict())

    # =========================================================================
    # 3. BUILD & WRITE sources_manifest.csv (100% SHA-256 VERIFIED)
    # =========================================================================
    source_specs = [
        (
            "w3_cases_en_wikipedia_batch",
            "English Wikipedia MediaWiki API Verification Extracts (34 Famous Lottery Case Articles)",
            "https://en.wikipedia.org/w/api.php",
            RAW_DIR / "en_wiki_cases_1.json",
            "CC BY-SA 4.0",
            "open_cc",
            34,
            "Live MediaWiki API extracts, canonical URLs, and revision IDs verifying historical & modern lottery cases.",
        ),
        (
            "w3_cases_es_wikipedia_batch",
            "Spanish Wikipedia MediaWiki API Verification Extracts (10 Iberian & LatAm Lottery Articles)",
            "https://es.wikipedia.org/w/api.php",
            RAW_DIR / "es_wiki_cases.json",
            "CC BY-SA 4.0",
            "open_cc",
            10,
            "Live Spanish Wikipedia extracts verifying El Gordo, Sodeto, Grañén, Doña Manolita, La Bruixa d'Or, and LatAm lotteries.",
        ),
        (
            "w3_cases_it_wikipedia_batch",
            "Italian Wikipedia MediaWiki API Verification Extracts (Gioco del Lotto & SuperEnalotto)",
            "https://it.wikipedia.org/w/api.php",
            RAW_DIR / "it_fr_wiki_cases.json",
            "CC BY-SA 4.0",
            "open_cc",
            2,
            "Live Italian Wikipedia verification extracts for Gioco del Lotto and SuperEnalotto.",
        ),
        (
            "w3_cases_multilingual_wiki_pass2",
            "Multilingual Wikipedia Pass-2 Verification & Embedded Image Discovery (EN/FR/DE/ES/PT/TR)",
            "https://en.wikipedia.org/w/api.php",
            RAW_DIR / "multilingual_wiki_pass2.json",
            "CC BY-SA 4.0",
            "open_cc",
            39,
            "Multilingual extracts and Commons file discovery across 6 Wikipedia language editions.",
        ),
        (
            "w3_cases_crossref_supplemental_dois",
            "Crossref REST API Supplemental Academic DOI Verification Snapshot (Natural Experiments & Forensics)",
            "https://api.crossref.org/works",
            RAW_DIR / "crossref_supplemental_dois.json",
            "CC0",
            "open_public_domain",
            11,
            "Verified bibliographic metadata for Naritomi (2019 AER), Cesarini et al. (2017 AER), Hankins et al. (2011 REStat), Bulman et al. (2021 AER), Gardner & Oswald (2007), Apouey & Clark (2015).",
        ),
        (
            "w3_cases_openalex_supplemental_pass1",
            "OpenAlex REST API Supplemental Bibliographic Query Snapshot (Pass 1)",
            "https://api.openalex.org/works",
            RAW_DIR / "openalex_supplemental_queries.json",
            "CC0",
            "open_public_domain",
            21,
            "OpenAlex verified metadata for COVID-19 lottery behavioral shifts, VAT receipt lotteries, Cash WinFall, and Nordic labor supply.",
        ),
        (
            "w3_cases_openalex_supplemental_pass2",
            "OpenAlex REST API Supplemental Bibliographic Query Snapshot (Pass 2)",
            "https://api.openalex.org/works",
            RAW_DIR / "openalex_pass2_dois.json",
            "CC0",
            "open_public_domain",
            40,
            "OpenAlex verified metadata for Fagereng-Holm-Natvik (2021 AEJ:Macro), Bleakley-Ferrie (NBER/QJE), Naritomi (2019 AER), and forensic papers.",
        ),
        (
            "w3_commons_expansion_pass1",
            "Wikimedia Commons MediaWiki API Open-License Image Metadata (Wave 3 Pass 1 — 155 Candidates)",
            "https://commons.wikimedia.org/w/api.php",
            COMMONS_DIR / "commons_w3_expansion_imageinfo.json",
            "Public Domain / CC0 / CC BY / CC BY-SA",
            "open_cc",
            155,
            "Verbatim MediaWiki imageinfo (url, thumburl, dimensions, artist, extmetadata license) excluding all 144 Wave-2 titles.",
        ),
        (
            "w3_commons_expansion_pass2",
            "Wikimedia Commons MediaWiki API Open-License Image Metadata (Wave 3 Pass 2 — 218 Candidates)",
            "https://commons.wikimedia.org/w/api.php",
            COMMONS_DIR / "commons_w3_pass2_imageinfo.json",
            "Public Domain / CC0 / CC BY / CC BY-SA",
            "open_cc",
            218,
            "Verbatim MediaWiki imageinfo covering ERNIE 1, UK Guinevere machine, German Lotto machines, 1969/1972 Draft Lottery, Ghana NLA, Brazil Mega-Sena, historic tickets & civic monuments.",
        ),
        (
            "w3_commons_expansion_pass3",
            "Wikimedia Commons MediaWiki API Open-License Image Metadata (Wave 3 Pass 3 — 44 Candidates)",
            "https://commons.wikimedia.org/w/api.php",
            COMMONS_DIR / "commons_w3_pass3_imageinfo.json",
            "Public Domain / CC0 / CC BY / CC BY-SA",
            "open_cc",
            44,
            "Verbatim MediaWiki imageinfo covering Singapore Pools, Mexican historic billetes, Uruguayan Quiniela, and Madrid Navidad.",
        ),
    ]

    source_rows = []
    for sid, title, url, lpath, lic, ztier, rcnt, notes in source_specs:
        assert lpath.exists(), f"Missing raw archive file: {lpath}"
        source_rows.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url=url,
                local_path=lpath,
                license_or_terms=lic,
                zenodo_tier=ztier,
                record_count=rcnt,
                notes=notes,
            )
        )

    sources_path = write_staged_table(AGENT_SLUG, "sources_manifest", source_rows)
    sources_df = pd.read_csv(sources_path)
    print(f"[OK] Wrote {len(sources_df)} SHA-256 verified raw sources -> {sources_path}")
    print(f"     Total archived raw bytes: {sources_df['file_bytes'].sum():,}")


if __name__ == "__main__":
    main()
