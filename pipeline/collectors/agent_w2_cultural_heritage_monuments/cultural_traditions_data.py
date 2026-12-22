"""Structured global catalog of lottery cultural traditions, rituals, dream-book numerology,
lucky-store pilgrimages, collective syndication, number taboos, street-vendor ecosystems,
and broadcast rituals across 55+ countries.

Strict taxonomy for `tradition_type`:
- annual_super_draw
- dream_numerology
- collective_syndication
- draw_ceremony_ritual
- lucky_store_pilgrimage
- number_taboo_superstition
- street_vendor_culture
- broadcast_culture

Every `related_game_id` references a canonical `game_id` in `data/curated/games.csv`
(or empty string if the tradition spans multiple games / informal folk numerology).
"""

from __future__ import annotations

from typing import Any

CULTURAL_TRADITIONS: list[dict[str, Any]] = [
    # =========================================================================
    # SPAIN (ES)
    # =========================================================================
    {
        "tradition_id": "es_ninos_de_san_ildefonso_chanting",
        "iso2": "ES",
        "tradition_name": "Niños de San Ildefonso Chanted Lottery Draw",
        "tradition_type": "draw_ceremony_ritual",
        "calendar_timing": "Every December 22 (El Gordo) & major Lotería Nacional draws since 1771",
        "related_game_id": "es_el_gordo_navidad",
        "numerology_or_ritual_details": (
            "Students of Madrid's historic Colegio de San Ildefonso (founded 1543 for orphans) draw "
            "engraved boxwood balls from two giant brass spheres (bombos)—100,000 numbers in the "
            "large sphere and 1,807 prize balls in the small sphere—singing each five-digit number "
            "and prize ('¡mil euros!', '¡cuatro millones de euros!') in a centuries-old melodic cadence."
        ),
        "participation_notes": (
            "Continuous ritual since 9 March 1771 (originally boys only; girls joined in 1984). "
            "Performed live on stage at Madrid's Teatro Real before costumed spectators."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Spanish_Christmas_Lottery",
    },
    {
        "tradition_id": "es_el_gordo_navidad_super_draw",
        "iso2": "ES",
        "tradition_name": "El Gordo de Navidad — World's Largest Single-Day Prize Pool",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual, December 22 (unbroken since 1812, including through the Spanish Civil War)",
        "related_game_id": "es_el_gordo_navidad",
        "numerology_or_ritual_details": (
            "Structured around 100,000 five-digit tickets (00000–99999) printed across ~193 identical "
            "series (billetes), each split into 10 tenths (décimos at €20), guaranteeing broad "
            "redistribution rather than a single winner-take-all jackpot (70% RTP; €2.7B+ total pool)."
        ),
        "participation_notes": (
            "An estimated 75%+ of Spanish adults participate each December; the 4-hour RTVE morning "
            "broadcast marks the unofficial start of Spain's Christmas holiday."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Spanish_Christmas_Lottery",
    },
    {
        "tradition_id": "es_participaciones_bar_office_syndication",
        "iso2": "ES",
        "tradition_name": "Décimos & Participaciones Social Sharing (Bars, Offices & Villages)",
        "tradition_type": "collective_syndication",
        "calendar_timing": "July–December leading up to December 22",
        "related_game_id": "es_el_gordo_navidad",
        "numerology_or_ritual_details": (
            "Neighborhood bars, offices, sports clubs, and brotherhoods buy blocks of a single "
            "five-digit number and resell €2–€5 sub-shares (participaciones), creating intense "
            "social FOMO ('la envidia del bar'): you buy your coworker's or local café's number "
            "lest everyone around you become rich without you."
        ),
        "participation_notes": (
            "When El Gordo lands on a heavily syndicated village or workplace number, entire towns "
            "celebrate simultaneously in the streets with cava (sparkling wine)."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Spanish_Christmas_Lottery",
    },
    {
        "tradition_id": "es_dona_manolita_bruixa_dor_pilgrimages",
        "iso2": "ES",
        "tradition_name": "Doña Manolita (Madrid) & La Bruixa d'Or (Sort) Lucky Shop Pilgrimages",
        "tradition_type": "lucky_store_pilgrimage",
        "calendar_timing": "October–December peak (multi-hour street queues)",
        "related_game_id": "es_el_gordo_navidad",
        "numerology_or_ritual_details": (
            "Players queue for hours outside Doña Manolita (Madrid, founded 1904) or travel to the "
            "Pyrenean town of Sort ('Luck' in Catalan) to buy from La Bruixa d'Or ('The Golden "
            "Witch')—a textbook statistical volume feedback loop: selling the highest share of "
            "national ticket volume naturally yields the most winning headlines, reinforcing the myth."
        ),
        "participation_notes": (
            "Pilgrims often rub décimos against the bronze witch statue outside La Bruixa d'Or or "
            "across a pregnant woman's belly or bald head for extra luck."
        ),
        "source_url": "https://es.wikipedia.org/wiki/La_Bruja_de_Oro",
    },
    {
        "tradition_id": "es_el_nino_epiphany_rebound_draw",
        "iso2": "ES",
        "tradition_name": "Sorteo Extraordinario de El Niño (Epiphany Second-Chance Draw)",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual, January 6 (Three Kings' Day / Epiphany)",
        "related_game_id": "es_el_nino",
        "numerology_or_ritual_details": (
            "Draws three reintegro last digits instead of one, raising the chance of recovering "
            "ticket cost to ~30% and making it Spain's beloved 'rebound' ritual where families "
            "reinvest small December 22 reintegro refunds."
        ),
        "participation_notes": (
            "Institutionalized nationally in 1941; Spain's second-largest annual lottery event "
            "distributing €770M+ in prizes every January 6."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Sorteo_Extraordinario_de_El_Ni%C3%B1o",
    },
    {
        "tradition_id": "es_once_blind_street_vendors",
        "iso2": "ES",
        "tradition_name": "ONCE Blind Street Vendors ('Vendedores del Cupón')",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Daily year-round (Cupón Diario, Cuponazo Friday, Sueldazo Weekend)",
        "related_game_id": "",
        "numerology_or_ritual_details": (
            "Since 1938, Spain's National Organization of the Blind (ONCE) has embedded ~20,000 "
            "visually impaired and disabled lottery sellers in iconic green/blue sidewalk kiosks "
            "and city plazas, turning daily cupón purchases into an everyday act of civic solidarity."
        ),
        "participation_notes": (
            "Recognizable nationwide by the vendor call '¡Iguales para hoy!' ('Numbers for today!'); "
            "many buyers maintain standing weekly subscriptions to a favorite five-digit number."
        ),
        "source_url": "https://en.wikipedia.org/wiki/ONCE",
    },
    {
        "tradition_id": "es_terminaciones_date_superstitions",
        "iso2": "ES",
        "tradition_name": "Spanish Terminaciones & Historic-Date Ticket Hunting",
        "tradition_type": "number_taboo_superstition",
        "calendar_timing": "Autumn–December every year",
        "related_game_id": "es_el_gordo_navidad",
        "numerology_or_ritual_details": (
            "Spaniards rapidly sell out five-digit El Gordo tickets ending in '13' (contrarian "
            "luck), '69', '5' (historically the most frequent El Gordo final digit), or exact "
            "DDMMY calendar dates of major news events, disasters, weddings, or celebrity passings."
        ),
        "participation_notes": (
            "Online SELAE ticket search engines routinely crash or sell out headline-date numbers "
            "within hours of major national events."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Spanish_Christmas_Lottery",
    },
    # =========================================================================
    # ITALY (IT)
    # =========================================================================
    {
        "tradition_id": "it_la_smorfia_napoletana",
        "iso2": "IT",
        "tradition_name": "La Smorfia Napoletana (1–90 Dream & Everyday-Event Numerology)",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Continuous since 18th–19th centuries (codified in 19th-century Naples)",
        "related_game_id": "it_lotto_ruote",
        "numerology_or_ritual_details": (
            "Named after Morpheus (god of dreams), La Smorfia maps every dream, person, emotion, "
            "and news event onto integers 1–90 for Italy's 5/90 Lotto: e.g., 1=L'Italia, "
            "13=Sant'Antonio, 17=La Disgrazia, 22=Il Pazzo, 47=Il Morto, 48=Il Morto che Parla, "
            "77=Le Gambe delle Donne, 90=La Paura (Fear)."
        ),
        "participation_notes": (
            "Deeply woven into Neapolitan and southern Italian folk culture; major public events "
            "(earthquakes, papal conclaves, football victories) immediately trigger Smorfia-coded "
            "ambo and terno wagers across Italy's tabaccherie."
        ),
        "source_url": "https://it.wikipedia.org/wiki/Smorfia",
    },
    {
        "tradition_id": "it_numeri_ritardatari_venice_53",
        "iso2": "IT",
        "tradition_name": "Numeri Ritardatari (Overdue-Number Gambler's Fallacy Frenzy)",
        "tradition_type": "number_taboo_superstition",
        "calendar_timing": "Year-round across Italy's 10 city wheels (ruote)",
        "related_game_id": "it_lotto_ruote",
        "numerology_or_ritual_details": (
            "Italian Lotto players intensely track 'ritardatari'—numbers absent for the longest run "
            "on a given city wheel (ruota). Most famously, number 53 on the Venice wheel went "
            "undrawn for 182 consecutive draws (2003–2005), attracting an estimated €3.5B+ in "
            "progressive bets before finally emerging on 9 February 2005."
        ),
        "participation_notes": (
            "Dedicated newspapers and tabaccheria boards display centenarian ritardatari tables "
            "daily, making Italy the world's premier real-world laboratory of the gambler's fallacy."
        ),
        "source_url": "https://it.wikipedia.org/wiki/Gioco_del_lotto",
    },
    {
        "tradition_id": "it_lotteria_italia_epiphany_gala",
        "iso2": "IT",
        "tradition_name": "Lotteria Italia Epiphany Prime-Time TV Gala",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Annual, January 6 (La Befana / Epiphany night)",
        "related_game_id": "it_lotto_ruote",
        "numerology_or_ritual_details": (
            "Since 1956 (continuing Italy's historic 1930s Lotteria di Merano/Tripoli), Lotteria "
            "Italia pairs €5 passive paper tickets sold at highway rest stops (Autogrill) and "
            "tabaccherie with a flagship RAI 1 prime-time Epiphany television show awarding a €5M "
            "top prize."
        ),
        "participation_notes": (
            "Generations of Italian families watched iconic variety shows (Canzonissima, Fantastico, "
            "Affari Tuoi Speciale) on January 6 clutching paper tickets bought during holiday travel."
        ),
        "source_url": "https://it.wikipedia.org/wiki/Lotteria_Italia",
    },
    {
        "tradition_id": "it_superenalotto_sistemi_bar_syndicates",
        "iso2": "IT",
        "tradition_name": "SuperEnalotto 'Sistemi' (Tabaccheria Bacheca Systems)",
        "tradition_type": "collective_syndication",
        "calendar_timing": "Four draws weekly; surges during €100M–€371M rollovers",
        "related_game_id": "it_superenalotto",
        "numerology_or_ritual_details": (
            "Because SuperEnalotto's 6/90 matrix has 1-in-622,614,630 jackpot odds, Italian "
            "tabaccherie sell fractional shares ('quote') of combinatorial wheeling systems "
            "('sistemi a caratura')—culminating in the €371.1M European-record jackpot won by a "
            "90-share Sisal nationwide Bacheca syndicate in February 2023."
        ),
        "participation_notes": (
            "During multi-year rollovers, cross-border buyers from Switzerland, France, Austria, "
            "and Slovenia flock to Italian border towns to join €5 sistema shares."
        ),
        "source_url": "https://en.wikipedia.org/wiki/SuperEnalotto",
    },
    # =========================================================================
    # JAPAN (JP)
    # =========================================================================
    {
        "tradition_id": "jp_nenmatsu_jumbo_takarakuji",
        "iso2": "JP",
        "tradition_name": "Nenmatsu Jumbo Takarakuji (Year-End Super Draw)",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Tickets sold Nov–Dec; drawn live on December 31 (Ōmisoka)",
        "related_game_id": "jp_nenmatsu_jumbo",
        "numerology_or_ritual_details": (
            "Japan's signature passive ticket lottery awards ¥700M first prize plus ¥150M each to "
            "adjacent sequential ticket numbers (zengo-shō), creating ¥1 billion combined top "
            "payouts for buyers of sequential 10-ticket packs ('renban') vs scattered packs ('bara')."
        ),
        "participation_notes": (
            "Deciding between 'renban' (consecutive numbers for the ¥1B adjacent bonus) and 'bara' "
            "(random numbers for prolonged suspense while checking digits) is an annual Japanese debate."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Takarakuji",
    },
    {
        "tradition_id": "jp_nishi_ginza_chance_center_window1",
        "iso2": "JP",
        "tradition_name": "Nishi-Ginza Chance Center 'Window #1' Pilgrimage (Tokyo)",
        "tradition_type": "lucky_store_pilgrimage",
        "calendar_timing": "Peak on auspicious Taian / Ichiryūmanbaibi days in Nov–Dec",
        "related_game_id": "jp_nenmatsu_jumbo",
        "numerology_or_ritual_details": (
            "Located in central Tokyo's Ginza district, Nishi-Ginza Chance Center has produced more "
            "¥100M+ Takarakuji winners than any booth in Japan; buyers wait up to 4–5 hours "
            "specifically for 'Window #1' (Ichiban Madoguchi) on lucky calendar days like Taian "
            "(Great Peace) and Ichiryūmanbaibi ('One Grain Ten Thousandfold')."
        ),
        "participation_notes": (
            "Because it is Japan's highest-volume retail counter, its record number of winners is "
            "a self-reinforcing statistical concentration phenomenon parallel to Madrid's Doña Manolita."
        ),
        "source_url": "https://ja.wikipedia.org/wiki/%E8%A5%BF%E9%8A%80%E5%BA%A7%E3%83%87%E3%83%91%E3%83%BC%E3%83%88",
    },
    {
        "tradition_id": "jp_tomikuji_edo_temple_slips",
        "iso2": "JP",
        "tradition_name": "Tomikuji Edo-Period Temple Wooden-Slip Lotteries & Lucky Shrines",
        "tradition_type": "draw_ceremony_ritual",
        "calendar_timing": "Historical Edo period (1630s–1842); modern shrine blessings year-round",
        "related_game_id": "jp_nenmatsu_jumbo",
        "numerology_or_ritual_details": (
            "Originating at Ryūan-ji in Minoo (Osaka) and popularized at Edo's 'Three Great "
            "Tomikuji' temples (Yanaka Kannō-ji, Meguro Ryūsen-ji, Yushima Tenmangū), monks pierced "
            "numbered wooden slips inside a sealed cedar box using a long awl (kiri) to fund temple "
            "repairs—a direct ancestor of modern Takarakuji."
        ),
        "participation_notes": (
            "Today Japanese players still wrap Takarakuji tickets in yellow envelopes and pray at "
            "Hōtō Jinja ('Treasure Winning Shrine') on Takashima Island, Saga Prefecture."
        ),
        "source_url": "https://ja.wikipedia.org/wiki/%E5%AF%8C%E7%B1%A4",
    },
    {
        "tradition_id": "jp_nengajo_otoshidama_postcard_lottery",
        "iso2": "JP",
        "tradition_name": "Otoshidama-tsuki Nengajō (New Year's Postcard National Lottery)",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Postcards delivered January 1; drawn mid-January since 1949",
        "related_game_id": "jp_nenmatsu_jumbo",
        "numerology_or_ritual_details": (
            "Every official Japanese New Year's greeting postcard (nengajō) issued by Japan Post "
            "carries a pre-printed six-digit lottery number at the bottom; families gather in "
            "mid-January to check received holiday cards against drawn numbers for cash, regional "
            "gourmet gifts, and commemorative stamp sheets."
        ),
        "participation_notes": (
            "Introduced in 1949 to restore postwar mail and holiday correspondence; over a billion "
            "nengajō lottery postcards are still printed each winter."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Japanese_New_Year",
    },
    # =========================================================================
    # THAILAND (TH)
    # =========================================================================
    {
        "tradition_id": "th_bimonthly_huay_1st_16th_rhythm",
        "iso2": "TH",
        "tradition_name": "Bi-Monthly 1st & 16th 'Huay' National Draw Rhythm",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "1st and 16th of every month at 14:30–16:00 ICT",
        "related_game_id": "th_glo_lottery",
        "numerology_or_ritual_details": (
            "Thailand's Government Lottery Office draws six-digit tickets (000000–999999) plus "
            "two- and three-digit front/back suffix prizes twice monthly, turning the 1st and 16th "
            "into 'National Hope Days' (Wan Haeng Khwam Wang) when radios and livestreams play in "
            "taxis, markets, and offices nationwide."
        ),
        "participation_notes": (
            "Over 100 million government lottery tickets are printed per bi-monthly draw cycle, "
            "with ~20M+ Thai adults participating regularly."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Thai_lottery",
    },
    {
        "tradition_id": "th_sacred_trees_shrines_license_plates",
        "iso2": "TH",
        "tradition_name": "Rubbing Sacred Takian Trees, Shrine Incense & PM License-Plate Divination",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Days preceding the 1st and 16th of every month",
        "related_game_id": "th_glo_lottery",
        "numerology_or_ritual_details": (
            "Thai lottery seekers ('kho huay') rub baby powder onto ancient Takian or banana tree "
            "trunks searching for glowing digits, read ash numerals on special incense sticks at "
            "Wat Chedi (Ai Khai) or Kham Chanod forest shrine, and aggressively buy tickets matching "
            "the license plate of the Prime Minister's convoy, revered monks' ages, or unusual "
            "two-headed animals."
        ),
        "participation_notes": (
            "Tickets bearing viral 'lucky digits' (lek det) frequently sell out days in advance and "
            "command premiums on street boards despite the official 80-baht face value."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Thai_lottery",
    },
    {
        "tradition_id": "th_wooden_case_street_vendors",
        "iso2": "TH",
        "tradition_name": "Thailand's Wooden-Briefcase Street Lottery Vendors",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Continuous across markets, temples, and city sidewalks",
        "related_game_id": "th_glo_lottery",
        "numerology_or_ritual_details": (
            "Hundreds of thousands of itinerant Thai vendors carry distinctive hinged wooden display "
            "cases (phaeng lotteri) clipped with rows of colorful six-digit paper tickets—allowing "
            "buyers to scan and hand-pick exact final two- or three-digit endings."
        ),
        "participation_notes": (
            "Many vendors travel from Isan (northeastern Thailand) or receive disability quotas from "
            "the GLO, making lottery vending a major informal-economy livelihood."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Thai_lottery",
    },
    # =========================================================================
    # BRAZIL (BR)
    # =========================================================================
    {
        "tradition_id": "br_mega_da_virada_nye",
        "iso2": "BR",
        "tradition_name": "Mega da Virada (Non-Rolling New Year's Eve Super Draw)",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual, December 31 evening (since 2009)",
        "related_game_id": "br_mega_sena",
        "numerology_or_ritual_details": (
            "Funded by accumulating 5% of every regular Mega-Sena draw all year, Mega da Virada "
            "cannot roll over: if nobody matches all 6/60 numbers, the entire prize pool (reaching "
            "R$635.48M in 2024) cascades down to 5-match winners, guaranteeing massive New Year's "
            "Eve payouts."
        ),
        "participation_notes": (
            "Nearly half of Brazilian adults place a Mega da Virada bet every December, with live "
            "national broadcasts kicking off Reveillon celebrations."
        ),
        "source_url": "https://pt.wikipedia.org/wiki/Mega_da_Virada",
    },
    {
        "tradition_id": "br_boloes_caixa_syndicates",
        "iso2": "BR",
        "tradition_name": "Bolões (Official & Workplace Group Lottery Pools)",
        "tradition_type": "collective_syndication",
        "calendar_timing": "Weekly; peaks exponentially in December for Mega da Virada",
        "related_game_id": "br_mega_sena",
        "numerology_or_ritual_details": (
            "In 2012 Caixa Econômica Federal formalized Brazil's traditional workplace pool into "
            "'Bolão Caixa'—issuing legally binding individual quota receipts ('cotas') so coworkers, "
            "families, and friends can jointly play multi-number combinatorial tickets (up to 20 "
            "numbers on a 6/60 card) with zero payout disputes."
        ),
        "participation_notes": (
            "Many of the largest Mega da Virada jackpots have been won by Bolão syndicates of "
            "20 to 60 colleagues across Brazilian offices and Casas Lotéricas."
        ),
        "source_url": "https://pt.wikipedia.org/wiki/Mega-Sena",
    },
    {
        "tradition_id": "br_jogo_do_bicho_animal_folklore",
        "iso2": "BR",
        "tradition_name": "Jogo do Bicho 25-Animal Numerology & Dream Folklore",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Origin 1892 (Rio de Janeiro Zoo); enduring cultural folklore nationwide",
        "related_game_id": "br_loteria_federal",
        "numerology_or_ritual_details": (
            "Invented in 1892 by Baron João Batista Viana Drummond to fund Rio de Janeiro's zoo, "
            "Jogo do Bicho maps 25 animals alphabetically onto consecutive 4-number groups from 01 "
            "to 00 (Group 1 Ostrich: 01–04; Group 6 Goat: 21–24; Group 15 Alligator: 57–60; Group "
            "25 Cow: 97–00). Though legally banned since 1941, its animal-dream lexicon deeply shapes "
            "Brazilian popular culture, carnival samba schools, and even official Loteria Federal "
            "number selection."
        ),
        "participation_notes": (
            "Informal drawings historically keyed off official Loteria Federal winning numbers on "
            "Wednesdays and Saturdays; animal associations remain universally recognized idioms in Brazil."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Jogo_do_bicho",
    },
    {
        "tradition_id": "br_casas_lotericas_community_hubs",
        "iso2": "BR",
        "tradition_name": "Casas Lotéricas (Neighborhood Financial & Lottery Hubs)",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Monday–Saturday across 13,000+ franchised outlets nationwide",
        "related_game_id": "br_mega_sena",
        "numerology_or_ritual_details": (
            "Brazil's 13,000+ Caixa-franchised Casas Lotéricas double as essential community banking "
            "correspondents—where millions of citizens pay utility bills, withdraw Bolsa Família "
            "social benefits, and routinely convert leftover change into a Mega-Sena or Lotofácil bet."
        ),
        "participation_notes": (
            "Present in virtually every Brazilian municipality, integrating lottery retail deeply "
            "into everyday neighborhood financial life."
        ),
        "source_url": "https://pt.wikipedia.org/wiki/Loterias_Caixa",
    },
    # =========================================================================
    # ARGENTINA & URUGUAY (AR, UY)
    # =========================================================================
    {
        "tradition_id": "ar_quiniela_tabla_de_los_suenos",
        "iso2": "AR",
        "tradition_name": "La Quiniela 'Tabla de los Sueños' (00–99 Argentine Dream Table)",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Multiple daily provincial & national Quiniela draws",
        "related_game_id": "ar_quini_6",
        "numerology_or_ritual_details": (
            "Adapted from Italian La Smorfia by 19th-century immigrants in the Río de la Plata, "
            "Argentina's standardized 00–99 Quiniela dream table assigns every two-digit ending a "
            "canonical folk meaning: 00=Los Huevos, 01=El Agua, 13=La Yeta (Bad Luck), 17=La "
            "Desgracia, 22=El Loco, 32=El Dinero, 48=El Muerto que Habla, 69=Los Vicios, 99=El Hermano."
        ),
        "participation_notes": (
            "Numbers like '22' (El Loco) and '48' (El Muerto que Habla) have entered everyday "
            "Argentine slang completely outside gambling."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Quiniela_(Argentina)",
    },
    {
        "tradition_id": "ar_gordo_de_navidad_tradition",
        "iso2": "AR",
        "tradition_name": "El Gordo de Navidad Argentino (Provincial Christmas Super Draws)",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual, late December (Buenos Aires, Córdoba, Santa Fe & national draws)",
        "related_game_id": "ar_el_gordo_navidad",
        "numerology_or_ritual_details": (
            "Modeled on Spain's Christmas passive lottery, provincial Argentine lotteries issue "
            "fractional fifths and tenths of five-digit tickets, traditionally gifted inside "
            "Christmas cards or shared among extended families at Nochebuena dinners."
        ),
        "participation_notes": (
            "Agencias de Quiniela decorate windows with festive 'El Gordo' posters every November–December."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_(Argentina)",
    },
    {
        "tradition_id": "uy_quiniela_suenos_gordo_fin_de_ano",
        "iso2": "UY",
        "tradition_name": "Uruguay El Gordo de Fin de Año & Río de la Plata Quiniela Dreams",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual December 30 draw + daily Quiniela & 5 de Oro",
        "related_game_id": "uy_loteria_uruguaya",
        "numerology_or_ritual_details": (
            "Uruguay shares the Río de la Plata 00–99 Quiniela dream numerology alongside its "
            "flagship El Gordo de Fin de Año passive ticket draw, sustaining a lineage stretching "
            "back to Montevideo's 1819 Hospital de Caridad lottery."
        ),
        "participation_notes": (
            "Banca de Quinielas kiosks across Montevideo and coastal towns anchor neighborhood "
            "group shares each December."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Loter%C3%ADa_de_Uruguay",
    },
    # =========================================================================
    # CARIBBEAN & LATIN AMERICA (JM, TT, HT, MX, CR, CO, PA, EC, DO, PE, CL, PR)
    # =========================================================================
    {
        "tradition_id": "jm_cash_pot_dream_marks_1_36",
        "iso2": "JM",
        "tradition_name": "Jamaica Cash Pot 1–36 'Mark' Dream Numerology",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Multiple daily Supreme Ventures Cash Pot draws",
        "related_game_id": "jm_svl_lotto",
        "numerology_or_ritual_details": (
            "Descended from 19th-century Chinese-Jamaican 'Drop Pan' (36-symbol lottery), Jamaica's "
            "Cash Pot pairs every number from 1 to 36 with an archetypal dream symbol ('Mark')—such "
            "as 1=Duppy/Ghost, 2=Small Fire, 3=Dead, 10=Small House, 14=Mouth/Money, 26=White Man—"
            "which players decode from morning dreams or street encounters ('rakes')."
        ),
        "participation_notes": (
            "Cash Pot is Jamaica's most culturally ubiquitous daily numbers game, with printed dream "
            "charts memorized across generations and referenced in dancehall lyrics."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Play_Whe",
    },
    {
        "tradition_id": "tt_play_whe_whe_whe_marks_1_36",
        "iso2": "TT",
        "tradition_name": "Trinidad & Tobago Play Whe (36-Mark Whe Whe Dream System)",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Four daily NLCB draws, Monday–Saturday (since 1994)",
        "related_game_id": "tt_nlcb_lotto_plus",
        "numerology_or_ritual_details": (
            "Formalized in 1994 by Trinidad's National Lotteries Control Board from the historic "
            "Chinese-Trinidadian 'Whe Whe' banker game, Play Whe maps 1–36 onto vivid local symbols "
            "(1=Centipede, 2=Old Lady, 3=Carriage, 4=Dead Man, 11=Corbeau, 14=Money, 21=Mouth, "
            "36=Donkey), inspiring daily 'mark busting' conversations in rum shops and workplaces."
        ),
        "participation_notes": (
            "Play Whe is Trinidad and Tobago's highest-turnover lottery product and a cornerstone "
            "of Trinidadian oral folklore."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Play_Whe",
    },
    {
        "tradition_id": "ht_borlette_tchala_dream_book",
        "iso2": "HT",
        "tradition_name": "Haiti Borlette & The 'Tchala' Dream Interpretation Book",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Daily (keyed to New York & Florida evening/midday Pick 3/Pick 4 draws)",
        "related_game_id": "",
        "numerology_or_ritual_details": (
            "Haiti's ubiquitous neighborhood 'bòlèt' (borlette) numbers booths use the 'Tchala'—"
            "a popular Haitian Creole/French dream dictionary mapping dreams, Vodou lwa spirits, "
            "and daily omens onto two-digit ('boul') and three-digit combinations—historically "
            "settling winners off official US New York or Florida state lottery draws for trust."
        ),
        "participation_notes": (
            "Colorful hand-painted borlette kiosks appear on virtually every street corner in "
            "Port-au-Prince and across the Haitian diaspora."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Borlette",
    },
    {
        "tradition_id": "mx_ninos_gritones_draw_ceremony",
        "iso2": "MX",
        "tradition_name": "Niños Gritones de la Lotería Nacional (Mexico's Chanting Draw Children)",
        "tradition_type": "draw_ceremony_ritual",
        "calendar_timing": "Tri-weekly traditional draws & Dec 24 Gordo de Navidad since 1771",
        "related_game_id": "mx_sorteo_gordo_navidad",
        "numerology_or_ritual_details": (
            "Parallel to Spain's Niños de San Ildefonso, Mexico's uniformed 'Niños Gritones' "
            "(boys and girls aged 8–14) have publicly chanted winning numbers and prizes from "
            "brass spherical drums at Edificio El Moro since the inaugural Real Lotería de la "
            "Nueva España draw in 1771—celebrating each jackpot with the cry '¡Premio Mayor!'."
        ),
        "participation_notes": (
            "To qualify, children must maintain strong school grades and clear vocal projection; "
            "alumni include prominent Mexican public figures and artists."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_(M%C3%A9xico)",
    },
    {
        "tradition_id": "mx_billeteros_cachitos_street_culture",
        "iso2": "MX",
        "tradition_name": "Mexican 'Billeteros' & 'Cachitos' Street-Selling Culture",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Daily across plazas, cantinas, markets, and street intersections",
        "related_game_id": "mx_sorteo_mayor",
        "numerology_or_ritual_details": (
            "Full Lotería Nacional sheets (20 fractional tickets or 'cachitos') are carried on wooden "
            "frames by licensed street vendors (billeteros) who circulate through restaurants, "
            "markets, and plazas offering buyers commemorative ticket art honoring Mexican cultural "
            "heroes, towns, and anniversaries."
        ),
        "participation_notes": (
            "Players commonly collect historic illustrated cachitos as folk art even after draws close."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_(M%C3%A9xico)",
    },
    {
        "tradition_id": "cr_gordo_navideno_jps_chances",
        "iso2": "CR",
        "tradition_name": "Costa Rica El Gordo Navideño & Street 'Pedacitos' Tradition",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual mid-December draw (JPS Costa Rica)",
        "related_game_id": "cr_loteria_nacional",
        "numerology_or_ritual_details": (
            "Costa Rica's Junta de Protección Social splits each whole ticket (entero) into 40 "
            "fractional pieces ('pedacitos'), allowing widespread gifting and workplace pooling "
            "using two-digit 'números bajos' (00–49) vs 'altos' (50–99) and dream-number 'agüizotes'."
        ),
        "participation_notes": (
            "A defining December cultural event in San José and across Costa Rica, where buying "
            "official JPS tickets is closely associated with supporting hospitals and senior homes."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Junta_de_Protecci%C3%B3n_Social",
    },
    {
        "tradition_id": "co_chance_dream_license_plate_culture",
        "iso2": "CO",
        "tradition_name": "Colombia Regional Lotteries & 'Chance' Four-Digit Folk Betting",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Daily regional draws (Bogotá, Medellín, Boyacá, Cruz Roja, Valle)",
        "related_game_id": "co_loterias_departamentales",
        "numerology_or_ritual_details": (
            "Colombians play regulated 4-digit 'chance' tied to nightly regional departmental lottery "
            "results, routinely selecting the grave number, birth/death dates, or license plate of "
            "beloved vallenato singers (such as Diomedes Díaz's tomb number 1108) and football icons."
        ),
        "participation_notes": (
            "Lottery agencies occasionally cap betting exposure ('números bloqueados') on celebrity "
            "dates or grave numbers to prevent systemic insolvency if they hit."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Coljuegos",
    },
    {
        "tradition_id": "pa_lnb_billeteros_tablas_suenos",
        "iso2": "PA",
        "tradition_name": "Panama LNB Wednesday/Sunday 'Billeteros' & 'Pirámide' Number Charts",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Every Wednesday (Miercolito) & Sunday at 15:00 EST",
        "related_game_id": "pa_loteria_nacional_billetes",
        "numerology_or_ritual_details": (
            "Panama's LNB draws four-digit winning numbers live in Plaza Víctor Julio Gutiérrez; "
            "buyers consult weekly newspaper 'Pirámides de la Suerte' (numerological pyramids "
            "derived from the calendar date) and buy 'chances' and 'billetes' from licensed street "
            "billeteros—often paired in informal 'casados' (bundled numbers)."
        ),
        "participation_notes": (
            "Wednesday and Sunday afternoons see families tuning into the rhythmic ball-by-ball "
            "draw broadcast across Panama."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_de_Beneficencia",
    },
    {
        "tradition_id": "do_bancas_de_loteria_pale_tripleta",
        "iso2": "DO",
        "tradition_name": "Dominican Republic 'Bancas de Lotería' & Quiniela/Palé Street Culture",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Multiple daily draws (Lotería Nacional, LEIDSA, Loteka, Loto Real)",
        "related_game_id": "do_leidsa_quiniela_pale",
        "numerology_or_ritual_details": (
            "Tens of thousands of colorful street-corner 'bancas de lotería' across the Dominican "
            "Republic take small wagers on single two-digit numbers (Quiniela), pairs (Palé), and "
            "triples (Tripleta), aided by folk dream charts ('sueños de la lotería') and daily "
            "radio number-forecast hosts."
        ),
        "participation_notes": (
            "One of the densest per-capita neighborhood lottery kiosk networks in the Western Hemisphere."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "ec_gordo_navideno_guayaquil",
        "iso2": "EC",
        "tradition_name": "Ecuador Gordo Navideño & Guayaquil Street 'Canillitas'",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual December draw (Junta de Beneficencia de Guayaquil)",
        "related_game_id": "ec_loteria_nacional",
        "numerology_or_ritual_details": (
            "Since 1894, Guayaquil's Lotería Nacional has anchored Ecuador's holiday calendar with "
            "fractional passive tickets sold by roving street vendors ('vendedores de lotería'), "
            "explicitly branded as supporting Hospital Luis Vernaza and children's hospitals."
        ),
        "participation_notes": (
            "Families commonly pool fractional tickets ('guachitos') during December holidays."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Hospital_Luis_Vernaza",
    },
    {
        "tradition_id": "pe_la_tinka_sunday_broadcast",
        "iso2": "PE",
        "tradition_name": "Peru 'La Tinka' Sunday Night Family Draw & Pozo Millonario",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Wednesdays & Sundays (since 1994)",
        "related_game_id": "pe_la_tinka",
        "numerology_or_ritual_details": (
            "Named after the Quechua word 'tinka' (a ceremonial blessing/offering for good fortune), "
            "La Tinka's Sunday evening TV draw ('¡Que reviente el Pozo Millonario!') became a "
            "staple Peruvian household ritual alongside municipal beneficencia raffles."
        ),
        "participation_notes": (
            "Rollover jackpots trigger long queues at neighborhood bodegas and Tinkero kiosks."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "pr_loteria_tradicional_billeteros",
        "iso2": "PR",
        "tradition_name": "Puerto Rico Lotería Tradicional 'Billeteros' & Extraordinary Draws",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Weekly Thursdays plus Mother's Day, Father's Day & Christmas Super Draws",
        "related_game_id": "pr_loteria_tradicional",
        "numerology_or_ritual_details": (
            "Unique within US jurisdiction for maintaining a Spanish-style passive fractional ticket "
            "lottery ('pedazos' and 'billetes') sold face-to-face by ~10,000 licensed street "
            "billeteros—many elderly or disabled—carrying clipboards of favored endings."
        ),
        "participation_notes": (
            "Re-established in 1934 during the Great Depression; buying specific 'abonado' standing "
            "numbers from the same family billetero spans generations."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Puerto_Rico_Lottery",
    },
    # =========================================================================
    # UNITED STATES & CANADA (US, CA)
    # =========================================================================
    {
        "tradition_id": "us_billion_dollar_office_pools",
        "iso2": "US",
        "tradition_name": "American Billion-Dollar Powerball & Mega Millions Office Pools",
        "tradition_type": "collective_syndication",
        "calendar_timing": "Surges whenever advertised jackpots surpass $500M–$2B",
        "related_game_id": "us_powerball",
        "numerology_or_ritual_details": (
            "Extreme matrix skewness (1-in-292.2M Powerball; 1-in-302.6M Mega Millions) creates "
            "billion-dollar media frenzies in which nurses, factory shifts, teachers, and corporate "
            "teams pool $2–$10 each to buy dozens of Quick Picks—using photocopied tickets and "
            "signed spreadsheets to prevent post-win lawsuits."
        ),
        "participation_notes": (
            "Economists note that office pools temporarily broaden participation among higher-income "
            "white-collar workers, softening the usual regressivity of everyday lottery spending."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Powerball",
    },
    {
        "tradition_id": "us_fortune_cookie_numbers_2005",
        "iso2": "US",
        "tradition_name": "Chinese-American Fortune Cookie Lottery Numbers (2005 Powerball Phenomenon)",
        "tradition_type": "number_taboo_superstition",
        "calendar_timing": "Continuous since 1990s; landmark event March 30, 2005",
        "related_game_id": "us_powerball",
        "numerology_or_ritual_details": (
            "American Chinese-restaurant fortune cookies routinely print six 'Lucky Numbers' on the "
            "reverse side. On 30 March 2005, 110 Powerball players across 29 US states simultaneously "
            "won second-tier prizes ($100k–$500k each, totaling $19.4M) after playing the exact same "
            "numbers (22-28-32-33-39) printed by Wonton Food Inc. in Long Island City."
        ),
        "participation_notes": (
            "MUSL initially launched a fraud investigation before discovering the shared fortune-cookie "
            "slip—now a classic textbook case of correlated human number selection."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Powerball",
    },
    {
        "tradition_id": "us_policy_numbers_game_dream_books",
        "iso2": "US",
        "tradition_name": "Historic US 'Policy' & Numbers Game Dream Books (Aunt Sally's / 3-6-9)",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Late 19th–mid-20th century urban America (Harlem, Chicago, Detroit)",
        "related_game_id": "us_ny_numbers",
        "numerology_or_ritual_details": (
            "Before states legalized daily 3-digit Pick-3 / NY Numbers games in the 1970s–80s, "
            "urban 'policy' and 'numbers' players relied on pocket dream books (Aunt Sally's Policy "
            "Players' Dream Book, Professor Konje's) converting dreams, streetcar numbers, and "
            "church hymns into 3-digit 'gigs' (e.g., 4-11-44, the famous 'washerwoman's gig')."
        ),
        "participation_notes": (
            "Modern state Pick-3 / Pick-4 daily games explicitly copied the format and payout odds "
            "of the historic informal urban numbers game."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Numbers_game",
    },
    {
        "tradition_id": "us_primm_nevada_border_pilgrimage",
        "iso2": "US",
        "tradition_name": "Primm Valley Lotto Store (California–Nevada State-Line Pilgrimage)",
        "tradition_type": "lucky_store_pilgrimage",
        "calendar_timing": "Whenever Powerball / Mega Millions jackpots exceed $500M+",
        "related_game_id": "us_mega_millions",
        "numerology_or_ritual_details": (
            "Because Nevada constitutionally bans state lotteries (protecting casino gaming), Las "
            "Vegas residents drive 45 minutes south on I-15 to the Primm Valley Lotto Store situated "
            "feet inside the California border—forming 2-to-4-hour queues across the Mojave Desert "
            "during billion-dollar rollovers."
        ),
        "participation_notes": (
            "One of the highest-grossing single lottery retail kiosks in California, illustrating "
            "sharp cross-border fiscal spillovers."
        ),
        "source_url": "https://en.wikipedia.org/wiki/California_State_Lottery",
    },
    {
        "tradition_id": "ca_loto_quebec_celebration_gala",
        "iso2": "CA",
        "tradition_name": "Loto-Québec 'Célébration' New Year's Gala & Tax-Free Group Play",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual January televised gala (since 1990) + Lotto Max weekly group play",
        "related_game_id": "ca_lotto_max",
        "numerology_or_ritual_details": (
            "Every winter, Québécois families gift Loto-Québec Célébration tickets culminating in a "
            "live January television gala awarding a C$1M–C$5M tax-free grand prize; nationwide, "
            "Canadian lottery corporations also pioneered formal 'Group Play' retail slips so "
            "workplaces receive separate tax-free winner checks."
        ),
        "participation_notes": (
            "Because Canadian lottery prizes are 100% income-tax-free, C$70M–C$80M Lotto Max "
            "Maxmillions nights trigger massive national office pooling."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Loto-Qu%C3%A9bec",
    },
    # =========================================================================
    # EAST & SOUTHEAST ASIA (CN, HK, TW, KR, SG, MY, VN, PH, IN)
    # =========================================================================
    {
        "tradition_id": "cn_east_asian_8_vs_4_tetraphobia",
        "iso2": "CN",
        "tradition_name": "Chinese Homophonic Numerology: Lucky '8' (Fā) vs. Tetraphobia ('4' = Death)",
        "tradition_type": "number_taboo_superstition",
        "calendar_timing": "Year-round across China, Hong Kong, Taiwan, Singapore & diaspora",
        "related_game_id": "cn_ssq",
        "numerology_or_ritual_details": (
            "In Mandarin and Cantonese, '8' (bā/baat) sounds like prosperity/wealth (fā/faat), '6' "
            "suggests smooth flow, and '9' signifies longevity, whereas '4' (sì) is homophonous "
            "with death (sǐ). Empirical studies of Double Color Ball, Mark Six, and 4D show heavy "
            "player over-betting on 8-rich tickets and under-betting on 4s—meaning 4-heavy draws "
            "statistically split pari-mutuel pools among far fewer winners!"
        ),
        "participation_notes": (
            "Classic behavioral-economics proof that superstitious number avoidance ironically raises "
            "expected pari-mutuel payout for contrarian players choosing 'unlucky' 4s."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Tetraphobia",
    },
    {
        "tradition_id": "cn_gen_z_gua_gua_le_scratchcard_boom",
        "iso2": "CN",
        "tradition_name": "Chinese Gen-Z 'Gua Gua Le' (刮刮乐) Instant Scratchcard Bouquets & Mall Pop-Ups",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Explosive trend 2023–2025, especially Lunar New Year & Valentine's Day",
        "related_game_id": "cn_ssq",
        "numerology_or_ritual_details": (
            "Reinventing state lotteries for young urbanites, China Welfare and Sports Lotteries "
            "placed sleek minimalist scratchcard pop-up booths inside shopping malls and subway hubs; "
            "young consumers gift 'scratchcard flower bouquets' at weddings and birthdays and film "
            "coin-scratching 'emotional value' videos on Douyin and Xiaohongshu."
        ),
        "participation_notes": (
            "Helped propel China's combined national lottery sales above RMB 623 billion (~$86B–$90B) "
            "in 2024–2025, even causing temporary nationwide scratchcard supply shortages."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lotteries_in_China",
    },
    {
        "tradition_id": "hk_mark_six_snowball_festival_draws",
        "iso2": "HK",
        "tradition_name": "Hong Kong Mark Six Festival Snowball Draws & Lucky HKJC Branches",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Lunar New Year, Easter, Dragon Boat, Mid-Autumn, Halloween & Christmas",
        "related_game_id": "hk_mark_six",
        "numerology_or_ritual_details": (
            "Hong Kong Jockey Club reserves a dedicated Snowball Pool to inject HK$38M–HK$100M+ "
            "guaranteed jackpots on major Chinese and Western festivals. Players famously queue "
            "outside 'Top 10 Lucky Betting Branches' (led by Stanley Street in Central, which "
            "publishes its exact historical count of first-prize winners on HKJC's own website!)."
        ),
        "participation_notes": (
            "HKJC openly tracks and publishes winning-branch tallies, feeding friendly district "
            "rivalry across Hong Kong Island and Kowloon."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Mark_Six",
    },
    {
        "tradition_id": "tw_uniform_invoice_receipt_lottery",
        "iso2": "TW",
        "tradition_name": "Taiwan Uniform Invoice Receipt Lottery (Tongyi Fapiao 統一發票)",
        "tradition_type": "draw_ceremony_ritual",
        "calendar_timing": "Bi-monthly on the 25th of every odd month (since 1951)",
        "related_game_id": "tw_lotto_649",
        "numerology_or_ritual_details": (
            "One of the world's most ingenious fiscal-cultural inventions: every retail receipt in "
            "Taiwan prints an 8-digit government lottery code! Every two months, citizens check "
            "stacks of coffee and convenience-store receipts (or scan cloud invoices) for prizes up "
            "to NT$10 million—turning the entire population into voluntary VAT tax auditors."
        ),
        "participation_notes": (
            "Charities place transparent donation boxes ('Donate Your Receipts') at store checkouts "
            "so shoppers can donate their chance to win directly to NGOs."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Uniform_Invoice_lottery",
    },
    {
        "tradition_id": "tw_disabled_vendor_welfare_shops",
        "iso2": "TW",
        "tradition_name": "Taiwan Public Welfare Lottery Disabled-Owned Shops & Temple Visits",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Daily; huge Lunar New Year scratchcard surge",
        "related_game_id": "tw_super_lotto",
        "numerology_or_ritual_details": (
            "By statute, Taiwan reserves lottery retailer licenses for disabled, Indigenous, and "
            "low-income single-parent operators; during Lunar New Year, families visit God of "
            "Wealth (Caishen) temples like Zhushan Zinan Temple before buying NT$2,000 jumbo "
            "scratchbooks together."
        ),
        "participation_notes": (
            "Combines festive Chinese New Year wealth rituals with direct livelihood support for "
            "tens of thousands of marginalized vendors."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "kr_myeongdang_lucky_shops_pilgrimage",
        "iso2": "KR",
        "tradition_name": "South Korea 'Myeongdang' (명당) Lucky Lottery Shop Pilgrimages",
        "tradition_type": "lucky_store_pilgrimage",
        "calendar_timing": "Every Friday–Saturday before the 20:35 KST draw",
        "related_game_id": "kr_lotto_645",
        "numerology_or_ritual_details": (
            "Using the traditional geomancy term 'myeongdang' (auspicious site), Korean Lotto 6/45 "
            "players form block-long queues outside legendary high-volume shops—most famously "
            "'Spaa' in Nowon-gu (Seoul) and 'Buil Casino' in Dong-gu (Busan)—each credited with "
            "dozens of 1st-prize winners."
        ),
        "participation_notes": (
            "Because Lotto 6/45 prohibits credit-card purchases and limits online play, physical "
            "Friday/Saturday visits to a neighborhood or myeongdang kiosk are a weekly ritual."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "kr_dwaeji_kkum_pig_ancestor_dreams",
        "iso2": "KR",
        "tradition_name": "Korean 'Dwaeji-kkum' (Pig, Fire & Ancestor Dream) Lottery Numerology",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Year-round immediately following auspicious dreams",
        "related_game_id": "kr_lotto_645",
        "numerology_or_ritual_details": (
            "In Korean folk belief, dreaming of pigs (dwaeji-kkum—wealth), roaring fires, human "
            "excrement, dragons, or smiling ancestors is an unmistakable cosmic cue to buy a Lotto "
            "6/45 ticket before telling anyone about the dream (which is believed to break the luck—or "
            "friends playfully offer to 'buy' the dream for ₩1,000!)."
        ),
        "participation_notes": (
            "Annual Donghaeng Lottery winner surveys consistently find 'having a good dream' among "
            "the top stated reasons 1st-prize winners bought their winning ticket."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "sg_toto_hongbao_draw_cny",
        "iso2": "SG",
        "tradition_name": "Singapore TOTO Hongbao Draw (Lunar New Year Super Draw)",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual, Friday following Lunar New Year (since 2000)",
        "related_game_id": "sg_toto",
        "numerology_or_ritual_details": (
            "Named after the auspicious red envelope (hongbao), Singapore Pools' annual Hongbao Draw "
            "offers a guaranteed S$12M+ jackpot, sparking snaking queues outside 'huat' (prosperous) "
            "Singapore Pools outlets such as Fu Lu Shou Complex (Bugis) and Hougang Street 61."
        ),
        "participation_notes": (
            "Many office teams buy System-7 to System-12 group entries together during Lunar New Year "
            "lo hei lunches."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Toto_(lottery)",
    },
    {
        "tradition_id": "my_sg_tua_pek_kong_4d_car_plates",
        "iso2": "MY",
        "tradition_name": "Malaysia & Singapore 'Tua Pek Kong' 4D Dream Books & Car-Plate Betting",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Wednesdays, Saturdays & Sundays (Magnum 4D, Sports Toto, Da Ma Cai, Singapore 4D)",
        "related_game_id": "my_magnum_4d",
        "numerology_or_ritual_details": (
            "Across Malaysia and Singapore, four-digit (4D) players consult illustrated 'Tua Pek "
            "Kong' (God of Prosperity) 4D dictionaries converting dreams, animals, and objects into "
            "0000–9999 codes—and famously rush to bet the 4-digit license plates of traffic "
            "accidents, funeral hearses, winning horses, or VIP motorcades!"
        ),
        "participation_notes": (
            "Because Magnum, Sports Toto, and Singapore Pools cap exposure per 4-digit number, "
            "viral accident or celebrity car-plate numbers rapidly go 'sold out' ('red/sold') before draw."
        ),
        "source_url": "https://en.wikipedia.org/wiki/4-Digits",
    },
    {
        "tradition_id": "in_kerala_thiruvonam_bumper_festival",
        "iso2": "IN",
        "tradition_name": "Kerala Thiruvonam Bumper (Onam Harvest Festival Mega-Draw)",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual September/October (Onam festival season)",
        "related_game_id": "in_kerala_state_lottery",
        "numerology_or_ritual_details": (
            "India's largest legal lottery event sells ~7–8 million paper tickets across Kerala "
            "(and to visiting workers from Tamil Nadu and Karnataka) for a ₹25 crore (~$3M) grand "
            "prize; auto-rickshaw drivers, sanitation workers, and shop crews routinely pool ₹500 "
            "tickets together."
        ),
        "participation_notes": (
            "Part of Kerala's six seasonal Bumper draws (Christmas-New Year, Summer, Vishu, Monsoon, "
            "Thiruvonam, Pooja), deeply woven into Kerala's festival calendar."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Kerala_State_Lotteries",
    },
    {
        "tradition_id": "vn_ve_so_roving_vendors_culture",
        "iso2": "VN",
        "tradition_name": "Vietnam 'Vé Số' Roving Street Vendors & Café-Side Ticket Culture",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Daily afternoon draws rotating by southern/central/northern provinces",
        "related_game_id": "vn_xo_so_kien_thiet",
        "numerology_or_ritual_details": (
            "Throughout Ho Chi Minh City and the Mekong Delta, hundreds of thousands of roving "
            "vendors—many elderly, visually impaired, or single mothers—walk sidewalk cafés and "
            "markets carrying fanned stacks of 10,000 VND six-digit provincial tickets, where buying "
            "a couple of tickets functions simultaneously as a small wager and informal charity."
        ),
        "participation_notes": (
            "Southern Vietnam accounts for ~90% of traditional Xổ Số Kiến Thiết turnover, with "
            "results announced daily at 16:15 ICT."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "ph_swertres_jueteng_number_folklore",
        "iso2": "PH",
        "tradition_name": "Philippines Swertres (3D) 'Hearing' Charts & Historic Jueteng Folklore",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Thrice daily PCSO 3D Lotto (14:00, 17:00, 21:00 PHT)",
        "related_game_id": "ph_3d_swertres",
        "numerology_or_ritual_details": (
            "Rooted in centuries-old Spanish-colonial and Chinese-Filipino 'jueteng' (1–37 pair "
            "lottery) folklore, Filipino bettors circulate daily 'hearing' tips, angle guides, and "
            "dream numbers for PCSO's 3D Swertres and Small Town Lottery, while televised evening "
            "PTV-4 Lotto draws remain a household staple."
        ),
        "participation_notes": (
            "During ₱500M–₱1B Ultra Lotto 6/58 rollovers (like the record ₱1.18B October 2018 draw), "
            "PCSO kiosks nationwide see massive queues."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Philippine_Charity_Sweepstakes_Office",
    },
    # =========================================================================
    # WESTERN, NORTHERN, CENTRAL & EASTERN EUROPE (NL, FR, GB, IE, PT, DE, AT, CH, FI, SE, NO, DK, PL, HU, CZ, GR, RU, TR)
    # =========================================================================
    {
        "tradition_id": "nl_oudejaarstrekking_staatsloterij",
        "iso2": "NL",
        "tradition_name": "Dutch Oudejaarstrekking (New Year's Eve Staatsloterij Draw)",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual, December 31 evening (world's oldest continuous state lottery since 1726)",
        "related_game_id": "nl_staatsloterij",
        "numerology_or_ritual_details": (
            "Paying out a €30 million tax-free top prize plus hundreds of Mini Cooper cars and "
            "smaller prizes, the Staatsloterij Oudejaarstrekking sells millions of full (€30) and "
            "half (€15) 'oudejaarsloten' each December, watched alongside oliebollen pastries and "
            "New Year's Eve cabaret (Oudejaarsconference)."
        ),
        "participation_notes": (
            "Players can select their own preferred final digit ('eindcijfer'), ensuring guaranteed "
            "small payouts on chosen endings."
        ),
        "source_url": "https://nl.wikipedia.org/wiki/Oudejaarstrekking",
    },
    {
        "tradition_id": "nl_postcode_loterij_street_regret",
        "iso2": "NL",
        "tradition_name": "Nationale Postcode Loterij 'Street Regret' Phenomenon",
        "tradition_type": "collective_syndication",
        "calendar_timing": "Monthly Straatprijs & January 1 PostcodeKanjer (since 1989)",
        "related_game_id": "nl_staatsloterij",
        "numerology_or_ritual_details": (
            "Because your Dutch postal code (e.g., 1012 AB) IS your lottery ticket, non-players "
            "always learn whether their neighbors won millions on live TV when the Postcode Loterij "
            "truck rolls down their street—a celebrated behavioral-economics phenomenon ('anticipated "
            "regret', documented by Zeelenberg & Pieters, 2004)."
        ),
        "participation_notes": (
            "Model exported successfully to Sweden (Postkodlotteriet), UK (People's Postcode "
            "Lottery), Germany, and Norway, raising billions of euros for charities."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Nationale_Postcode_Loterij",
    },
    {
        "tradition_id": "fr_vendredi_13_super_loto",
        "iso2": "FR",
        "tradition_name": "France 'Vendredi 13' Super Loto (Inverting Friday the 13th Superstition)",
        "tradition_type": "number_taboo_superstition",
        "calendar_timing": "Every Friday the 13th (1 to 3 times per year)",
        "related_game_id": "fr_super_loto",
        "numerology_or_ritual_details": (
            "FDJ brilliantly inverted Western triskaidekaphobia into France's signature superstitious "
            "bonanza: every Friday the 13th features a guaranteed €13 million Super Loto jackpot "
            "and 50 €20,000 raffle codes, routinely generating 2x–3x normal Loto sales as French "
            "players treat Friday the 13th as uniquely lucky."
        ),
        "participation_notes": (
            "Over 4–5 million French citizens play on each Vendredi 13, with number 13 dramatically "
            "over-selected on that date."
        ),
        "source_url": "https://fr.wikipedia.org/wiki/Loto_(Fran%C3%A7aise_des_jeux)",
    },
    {
        "tradition_id": "fr_bar_tabac_retail_culture",
        "iso2": "FR",
        "tradition_name": "French 'Bar-Tabac' FDJ Café-Tobacconist Ritual",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Daily across ~29,000 franchised FDJ points of sale",
        "related_game_id": "fr_loto",
        "numerology_or_ritual_details": (
            "In towns and villages across France, the red diamond-sign 'Bar-Tabac / FDJ' serves as "
            "both neighborhood espresso bar and lottery counter where regulars scratch Millionnaire "
            "or Mission Patrimoine tickets over morning coffee and join local Loto/EuroMillions pools."
        ),
        "participation_notes": (
            "FDJ's dense Bar-Tabac retail footprint anchors over 80% of French lottery turnover."
        ),
        "source_url": "https://fr.wikipedia.org/wiki/Fran%C3%A7aise_des_jeux",
    },
    {
        "tradition_id": "gb_saturday_night_tv_finger_of_fate",
        "iso2": "GB",
        "tradition_name": "UK National Lottery Saturday Night Broadcast & 'Finger of Fate' Iconography",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Launched November 19, 1994 (BBC Saturday prime-time ritual)",
        "related_game_id": "gb_lotto",
        "numerology_or_ritual_details": (
            "The inaugural 19 November 1994 BBC draw hosted by Noel Edmonds drew 22 million British "
            "viewers (~40% of the UK population) under the slogan 'It Could Be You' and the famous "
            "crossed-fingers logo and celestial 'Finger of Fate' TV commercials."
        ),
        "participation_notes": (
            "Although live BBC Saturday shows ended in 2016 in favor of online draws, 'doing the "
            "Lotto on Saturday' and crossed-fingers iconography remain British cultural touchstones."
        ),
        "source_url": "https://en.wikipedia.org/wiki/National_Lottery_(United_Kingdom)",
    },
    {
        "tradition_id": "gb_arthurian_draw_machines_naming",
        "iso2": "GB",
        "tradition_name": "Arthurian Naming of UK National Lottery Draw Machines (Guinevere, Arthur, Merlin)",
        "tradition_type": "draw_ceremony_ritual",
        "calendar_timing": "Continuous since 1994 across Lotto, EuroMillions & Thunderball draws",
        "related_game_id": "gb_lotto",
        "numerology_or_ritual_details": (
            "Initial operator Camelot named every mechanical gravity-pick draw machine after "
            "Arthurian legend—Arthur, Guinevere, Lancelot, Merlin, Excalibur, and Vyvyan—and "
            "announced both the machine name and ball-set number before every draw so superstitious "
            "viewers could track 'lucky' machines."
        ),
        "participation_notes": (
            "Machine-name and ball-set announcements became part of British pop culture and remain "
            "documented in official UK draw archives."
        ),
        "source_url": "https://en.wikipedia.org/wiki/National_Lottery_(United_Kingdom)",
    },
    {
        "tradition_id": "ie_christmas_millionaire_raffle_sweepstake",
        "iso2": "IE",
        "tradition_name": "Ireland Christmas Millionaire Raffle & Sweepstake Nurse-Draw Legacy",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual December 31 draw (capped ticket pool sellout); historical 1930–1987 Sweepstake",
        "related_game_id": "ie_lotto",
        "numerology_or_ritual_details": (
            "Echoing the legendary Irish Hospitals' Sweepstake (1930–1987)—where uniformed Dublin "
            "nurses famously pulled counterfoils from giant rotating drums before international "
            "press—Ireland's modern National Lottery caps its New Year's Eve Christmas Millionaire "
            "Raffle at 600,000 tickets, which routinely sell out days before December 31 as stocking gifts."
        ),
        "participation_notes": (
            "One of the few European raffles where hard-capped ticket scarcity fuels holiday gifting demand."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Irish_Hospitals%27_Sweepstake",
    },
    {
        "tradition_id": "pt_cauteleiro_lotaria_de_natal",
        "iso2": "PT",
        "tradition_name": "Portuguese 'Cauteleiro' Street Vendors & Lotaria Clássica do Natal",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Weekly Lotaria Clássica & December Christmas Super Draw since 1783",
        "related_game_id": "pt_lotaria_classica",
        "numerology_or_ritual_details": (
            "Portugal's iconic itinerant lottery seller—the 'cauteleiro'—has walked Lisbon and Porto "
            "streets since the 18th century hawking Santa Casa da Misericórdia fractional tickets "
            "('vigésimos' and 'décimos'), memorialized by a beloved bronze statue (Estátua do "
            "Cauteleiro) in Lisbon's Chiado district."
        ),
        "participation_notes": (
            "The Christmas Lotaria Clássica do Natal remains a deeply rooted family gifting ritual "
            "across Portugal."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Santa_Casa_da_Miseric%C3%B3rdia_de_Lisboa",
    },
    {
        "tradition_id": "de_lottofee_ohne_gewahr_saturday_ritual",
        "iso2": "DE",
        "tradition_name": "German 'Lottofee' Saturday Broadcast & 'Alle Angaben ohne Gewähr'",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Every Saturday since 1965 (ARD broadcast 1965–2013; live online since)",
        "related_game_id": "de_lotto_6aus49",
        "numerology_or_ritual_details": (
            "For nearly five decades, Saturday evening ARD television featured the 'Lottofee' "
            "(Lottery Fairy, iconic host Karin Tietze-Ludwig from 1967 to 1998) drawing Lotto 6aus49 "
            "from a transparent acrylic drum and closing with Germany's most famous disclaimer "
            "catchphrase: 'Wie immer ohne Gewähr!' ('As always, without guarantee!')."
        ),
        "participation_notes": (
            "The first Lotto 6aus49 draw on 9 October 1955 famously had a 12-year-old orphan girl "
            "(Elvira Hahn) draw the inaugural ball—number 13!"
        ),
        "source_url": "https://de.wikipedia.org/wiki/Lotto_6_aus_49",
    },
    {
        "tradition_id": "de_silvester_millionen_year_end",
        "iso2": "DE",
        "tradition_name": "German Silvester-Millionen & Regional New Year Sellout Draws",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual December 31 (Baden-Württemberg & regional German state lotteries)",
        "related_game_id": "de_lotto_6aus49",
        "numerology_or_ritual_details": (
            "Capped-ticket year-end passive raffles like Lotto Baden-Württemberg's Silvester-Millionen "
            "(1-in-250,000 odds for €1 million) reliably sell out all tickets weeks before New Year's "
            "Eve, serving as traditional German Silvester lucky charms alongside marzipan pigs."
        ),
        "participation_notes": (
            "Demonstrates how capped high-probability year-end raffles thrive alongside 1-in-140M "
            "matrix games like Lotto 6aus49 and Eurojackpot."
        ),
        "source_url": "https://de.wikipedia.org/wiki/Lotto_6_aus_49",
    },
    {
        "tradition_id": "se_bingolotto_uppesittarkvall_dec23",
        "iso2": "SE",
        "tradition_name": "Sweden 'Bingolotto Uppesittarkväll' (December 23 Christmas Eve-Eve TV Marathon)",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Annual, December 23 (since 1995; Bingolotto launched 1989)",
        "related_game_id": "se_lotto",
        "numerology_or_ritual_details": (
            "Every December 23 ('Uppesittarkväll'), roughly 2 to 3 million Swedes (~25–30% of the "
            "entire nation!) gather around TV4 for a 4.5-hour live Bingolotto broadcast—wrapping "
            "Christmas presents, tasting Christmas ham, and daubing paper Bingolotto cards sold by "
            "local youth sports clubs as their single biggest annual fundraiser."
        ),
        "participation_notes": (
            "One of Europe's highest-penetration shared holiday television lottery rituals, directly "
            "financing Swedish grassroots associations (Föreningslivet)."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Bingolotto",
    },
    {
        "tradition_id": "no_telefonen_fra_hamar_saturday",
        "iso2": "NO",
        "tradition_name": "Norway 'Telefonen fra Hamar' (The Iconic Saturday Millionaire Phone Call)",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Every Saturday evening after NRK Lotto draw (since 1986)",
        "related_game_id": "no_lotto",
        "numerology_or_ritual_details": (
            "Because Norway requires every player to register with a national digital ID card "
            "(Spillekort), Norsk Tipping in Hamar knows every jackpot winner's identity within "
            "minutes of the Saturday draw and immediately places 'Telefonen fra Hamar' (from the "
            "famous caller-ID number 625 60 000)—an iconic moment celebrated in Norwegian comedy and folklore."
        ),
        "participation_notes": (
            "Norwegians widely save Norsk Tipping's Hamar number in their phones hoping to see it "
            "ring on Saturday night."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Norsk_Tipping",
    },
    {
        "tradition_id": "fi_saturday_sauna_lotto_ritual",
        "iso2": "FI",
        "tradition_name": "Finland Saturday Evening Sauna & Veikkaus Lotto TV Ritual",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Every Saturday evening (continuous since January 1971)",
        "related_game_id": "fi_lotto",
        "numerology_or_ritual_details": (
            "Launched in January 1971, Finland's Saturday evening Lotto broadcast (long paired with "
            "Saturday family sauna and TV news) became a defining national habit—creating the Finnish "
            "proverb 'It's like winning the Lotto to be born in Finland' ('On lottovoitto syntyä Suomeen')."
        ),
        "participation_notes": (
            "Over 70% of Finnish adults have played Lotto, with strong cultural acceptance tied to "
            "Veikkaus's funding of Finnish culture, science, and sport."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Veikkaus",
    },
    {
        "tradition_id": "dk_klasselotteriet_hereditary_numbers",
        "iso2": "DK",
        "tradition_name": "Denmark Det Danske Klasselotteri Hereditary Ticket Numbers",
        "tradition_type": "number_taboo_superstition",
        "calendar_timing": "Continuous royal class lottery since 1753 (12 monthly draws / 2 six-month classes)",
        "related_game_id": "dk_lotto",
        "numerology_or_ritual_details": (
            "Chartered by King Frederick V in 1753, Denmark's Royal Class Lottery assigns players "
            "persistent personal ticket numbers renewed across six monthly classes; many Danish "
            "families inherit and keep paying on a grandparent's Klasselotteriet number for decades "
            "out of fear it might win the month they cancel."
        ),
        "participation_notes": (
            "Classic endowment-effect loyalty in Northern Europe's 18th-century class-lottery tradition."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "pl_kumulacja_studio_lotto_fever",
        "iso2": "PL",
        "tradition_name": "Poland 'Kumulacja' Rollover Fever & Studio Lotto Broadcast",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Tuesdays, Thursdays & Saturdays at 22:00 CET (since 1957 Toto-Lotek)",
        "related_game_id": "pl_lotto",
        "numerology_or_ritual_details": (
            "Dating back to Poland's first 6/49 Toto-Lotek draw in January 1957, evening Studio "
            "Lotto broadcasts and multi-week 'Kumulacja' jackpots (reaching PLN 60M+) remain iconic "
            "Polish rituals, with 'Kolektura Lotto' kiosks found on nearly every high street."
        ),
        "participation_notes": (
            "Famous catchphrase 'Żeby wygrać, trzeba grać' ('To win, you have to play') and iconic "
            "host Ryszard Rembiszewski ('Pan Lotto') anchored decades of Polish pop culture."
        ),
        "source_url": "https://pl.wikipedia.org/wiki/Totalizator_Sportowy",
    },
    {
        "tradition_id": "hu_otoslotto_5_90_continuity",
        "iso2": "HU",
        "tradition_name": "Hungary Ötöslottó 5/90 Weekly National Ritual (Since 1957)",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Every Saturday evening (unbroken since March 7, 1957)",
        "related_game_id": "hu_otoslotto",
        "numerology_or_ritual_details": (
            "Introduced in 1957 using the classic Habsburg/Italian 5/90 matrix (1-in-43.9M odds), "
            "Ötöslottó has never changed its core 5/90 rules in nearly seven decades—producing year-long "
            "rollovers (up to HUF 6.5B+) that dominate Hungarian weekend conversation."
        ),
        "participation_notes": (
            "Long-running Saturday TV draws and neighborhood 'Lottózó' shops anchor Hungarian lottery culture."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "cz_sportka_sunday_family_ritual",
        "iso2": "CZ",
        "tradition_name": "Czechia Sportka 6/49 Sunday Draw & Historic Sports-Name Grid",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Wednesdays, Fridays & Sundays (launched Easter 1957)",
        "related_game_id": "cz_sportka",
        "numerology_or_ritual_details": (
            "Launched by Sazka in April 1957 with each of the 49 numbers originally paired to a "
            "named Olympic sport (e.g., 1=Athletics, 14=Football, 23=Ice Hockey), Sportka became "
            "Czechoslovakia's and Czechia's quintessential Sunday evening family ticket-checking ritual."
        ),
        "participation_notes": (
            "Even decades after numeric slips replaced sport names, Sportka remains Czechia's "
            "most recognizable lottery brand."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Sazka",
    },
    {
        "tradition_id": "gr_opap_agencies_laiko_vendors",
        "iso2": "GR",
        "tradition_name": "Greek Franchised OPAP Agencies & Street 'Laiko' Lottery Vendors",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Daily OPAP agencies; weekly Tuesday Laiko & New Year Kratiko draws",
        "related_game_id": "gr_tzoker",
        "numerology_or_ritual_details": (
            "Neighborhood OPAP agencies function across Greece as male-dominated social cafés "
            "(kafeneia) for KINO, Tzoker, and sports discussion, complemented by itinerant street "
            "vendors ('lacheiopoles') displaying strips of Laiko & Ethniko paper tickets outside "
            "Athens' Monastiraki, tavernas, and ferry ports."
        ),
        "participation_notes": (
            "The New Year's Eve Kratiko Lacheio (State Lottery) is traditionally purchased as a "
            "good-luck token alongside vasilopita New Year cake."
        ),
        "source_url": "https://en.wikipedia.org/wiki/OPAP",
    },
    {
        "tradition_id": "ru_russkoe_loto_bochonki_sunday_tv",
        "iso2": "RU",
        "tradition_name": "Russia 'Russkoe Loto' Wooden Barrel-Pulling (Bochonki) & Sportloto Nostalgia",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Every Sunday morning TV draw (since 1994) + New Year Billion draw",
        "related_game_id": "ru_russian_lotto",
        "numerology_or_ritual_details": (
            "Reviving traditional Russian parlor lotto, hosts pull numbered wooden barrels (bochonki, "
            "1–90) from a cloth sack while calling classic folkloric nicknames (11='Barabannye "
            "palochki' drumsticks, 77='Toporiki' little axes, 90='Dedushka' grandfather) as families "
            "mark paper cards over Sunday breakfast—echoing Soviet-era Sportloto (1970) nostalgia."
        ),
        "participation_notes": (
            "The January 1 'Novogodniy Milliard' (New Year Billion) draw sells tens of millions of "
            "tickets across Russia every December."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Sportloto",
    },
    {
        "tradition_id": "tr_milli_piyango_yilbasi_nimet_abla",
        "iso2": "TR",
        "tradition_name": "Turkey Milli Piyango Yılbaşı Draw & Nimet Abla Lucky Kiosk (Istanbul)",
        "tradition_type": "lucky_store_pilgrimage",
        "calendar_timing": "Annual December 31 New Year's Eve Grand Draw (since 1939; Nimet Abla since 1928)",
        "related_game_id": "tr_milli_piyango",
        "numerology_or_ritual_details": (
            "Every December, hundreds of thousands of Turks queue in the rain outside the tiny "
            "historic 'Nimet Abla' booth near Istanbul's Spice Bazaar in Eminönü—founded in 1928 "
            "by Melek Nimet Özden—believed to be Turkey's luckiest seller of Milli Piyango full "
            "(tam), half (yarım), and quarter (çeyrek) New Year's tickets."
        ),
        "participation_notes": (
            "Quarter tickets (çeyrek bilet) account for the overwhelming majority of sales, allowing "
            "millions of families to watch the televised December 31 midnight draw."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Milli_Piyango",
    },
    {
        "tradition_id": "eu_euromillions_eurojackpot_crossborder",
        "iso2": "INTL",
        "tradition_name": "Pan-European EuroMillions & Eurojackpot Superdraw Fever",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Periodic €130M–€250M EuroMillions Superdraws & €120M Eurojackpot ceilings",
        "related_game_id": "eu_euromillions",
        "numerology_or_ritual_details": (
            "Spanning 9 nations in EuroMillions (launched 2004) and 19 nations in Eurojackpot "
            "(launched 2012), synchronized European ceiling draws (€250M / €120M) spark cross-border "
            "syndicates, tourist ticket buying in airports, and simultaneous multi-country media "
            "tracking of 'which country will take the jackpot'."
        ),
        "participation_notes": (
            "EuroMillions's My Million (FR), El Millón (ES), and UK Millionaire Maker side raffles "
            "preserve national guaranteed-winner culture inside a supranational jackpot pool."
        ),
        "source_url": "https://en.wikipedia.org/wiki/EuroMillions",
    },
    # =========================================================================
    # AFRICA, MIDDLE EAST & OCEANIA (IL, ZA, GH, NG, CI, MA, AU, NZ)
    # =========================================================================
    {
        "tradition_id": "il_mifal_hapayis_sidewalk_kiosks",
        "iso2": "IL",
        "tradition_name": "Israel Mifal HaPayis Octagonal Street Kiosks ('Duchan HaPayis')",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Daily across ~2,000+ kiosks nationwide (since 1951)",
        "related_game_id": "il_lotto",
        "numerology_or_ritual_details": (
            "Instantly recognizable by their bright geometric branding on Israeli town squares and "
            "boulevards, Mifal HaPayis sidewalk booths (duchanim) sell Lotto, Chance (playing-card "
            "suits 7–A lottery!), 777, and Hish-Gad scratchcards—often operated by retirees or "
            "veterans who become neighborhood fixtures."
        ),
        "participation_notes": (
            "Mifal HaPayis's civic branding—placing its green/blue logo on school wings, libraries, "
            "and community centers—visibly connects every kiosk purchase to local infrastructure."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Mifal_HaPais",
    },
    {
        "tradition_id": "za_fafi_mo_china_dream_numbers",
        "iso2": "ZA",
        "tradition_name": "South Africa 'Fafi' (Mo-China) 1–36 Township Dream Numerology",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Early 20th century–present (Gauteng & South African townships)",
        "related_game_id": "za_lotto",
        "numerology_or_ritual_details": (
            "Introduced to Witwatersrand mining communities by early 20th-century Chinese immigrants, "
            "Fafi ('Mo-China') maps 1–36 onto vivid dream symbols (1=King, 4=Dead Man, 11=Car, "
            "14=Old Woman, 27=Dog, 36=Long Penis/Big Money). Although informal, Fafi dream codes "
            "heavily influence how South African players choose numbers for official National Lottery "
            "Lotto and PowerBall tickets."
        ),
        "participation_notes": (
            "Documented by South African anthropologists as a durable bridge between dream "
            "interpretation, township oral culture, and modern state lotteries."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Fafi",
    },
    {
        "tradition_id": "gh_west_africa_5_90_banker_perm_papers",
        "iso2": "GH",
        "tradition_name": "Ghana & West Africa 5/90 'Banker / Two Sure / Perm' Forecast Papers",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Daily Monday–Sunday (Monday Special, Lucky Tuesday, Midweek, etc.)",
        "related_game_id": "gh_national_weekly",
        "numerology_or_ritual_details": (
            "Inherited from colonial-era Maltese/Italian 5/90 Lotto (introduced in Ghana in 1962), "
            "West African players wager on 'Two Sure' (2-ball pairs), 'Banker' (1 ball paired with "
            "all 89 others), and 'Perm' (combinatorial permutations) using weekly printed Lotto "
            "forecast papers ('Keys' and 'Plans') that analyze historical Machine vs. Winning 5-ball "
            "columns for recurring arithmetic 'keys'."
        ),
        "participation_notes": (
            "Lotto writers sitting under branded NLA umbrellas with hand-written chalkboards of past "
            "results are an iconic urban landscape across Accra, Kumasi, and Takoradi."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "ng_baba_ijebu_street_kiosks",
        "iso2": "NG",
        "tradition_name": "Nigeria 'Baba Ijebu' (Premier Lotto 5/90) Street Kiosk Ecosystem",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Multiple daily 5/90 draws across southern & central Nigeria",
        "related_game_id": "ng_baba_ijebu_5_90",
        "numerology_or_ritual_details": (
            "Founded by Sir Kesington Adebutu (affectionately nicknamed 'Baba Ijebu'), Premier "
            "Lotto's green/yellow roadside kiosks across Lagos and Ogun State turned 5/90 'Two Sure' "
            "and 'NAP 2' wagers into a household cultural institution—with dedicated street analysts "
            "('lotto professors') selling printed daily forecast sheets."
        ),
        "participation_notes": (
            "The name 'Baba Ijebu' became genericized across Nigeria as a synonym for 5/90 lotto."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "ci_loto_bonheur_abidjan_kiosks",
        "iso2": "CI",
        "tradition_name": "Côte d'Ivoire 'Loto Bonheur' 5/90 Kiosks & 'Ghanéen' Heritage",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Multiple daily 5/90 draws (LONACI, since 1994)",
        "related_game_id": "ci_loto_bonheur_5_90",
        "numerology_or_ritual_details": (
            "Modeled on neighboring Ghana's immensely popular 5/90 Lotto ('Loto Ghanéen'), LONACI's "
            "Loto Bonheur kiosks across Abidjan host lively crowds comparing printed 'journaux de "
            "loterie' (historical sequence charts) and playing 'Turbo' and 'Double Chance' 5/90 tickets."
        ),
        "participation_notes": (
            "Today seamlessly blends traditional neighborhood paper kiosks with USSD and mobile-money play."
        ),
        "source_url": "https://fr.wikipedia.org/wiki/Loterie_nationale_de_C%C3%B4te_d%27Ivoire",
    },
    {
        "tradition_id": "ma_loto_maroc_cafes_mobile",
        "iso2": "MA",
        "tradition_name": "Morocco Loto 6/49 Café-Adjacent Points of Sale & Television Draws",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Mondays, Wednesdays & Saturdays (Loterie Nationale / SGLN)",
        "related_game_id": "ma_loto_6_49",
        "numerology_or_ritual_details": (
            "Operated since 1972 by Morocco's Société de Gestion de la Loterie Nationale (SGLN), "
            "licensed kiosks near urban cafés in Casablanca, Rabat, and Marrakech host regular "
            "Loto 6/49 and Keno players alongside televised draw broadcasts."
        ),
        "participation_notes": (
            "Increasingly complemented by digital and mobile-wallet participation across North Africa."
        ),
        "source_url": "https://fr.wikipedia.org/wiki/Marocaine_des_jeux_et_des_sports",
    },
    {
        "tradition_id": "au_powerball_tattslotto_workplace_syndicates",
        "iso2": "AU",
        "tradition_name": "Australian Newsagent Syndicate Shares & A$200M Powerball Frenzy",
        "tradition_type": "collective_syndication",
        "calendar_timing": "Thursday Powerball & Saturday Lotto Megadraws (New Year's Eve A$30M)",
        "related_game_id": "au_powerball",
        "numerology_or_ritual_details": (
            "Australian newsagents routinely pre-construct formal 'Store Syndicates' (splitting "
            "large System 10–15 entries into 10 to 25 printed shares) alongside workplace pools "
            "during A$100M–A$200M Powerball rollovers (peaking at the record A$200M draw in February "
            "2024, when roughly half of Australian adults bought a ticket!)."
        ),
        "participation_notes": (
            "Australia also boasts the famous annual Saturday Lotto 'Megadraw' on the last weekend "
            "of December, an institutional New Year ritual since the 1980s."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Powerball_(Australian_lottery)",
    },
    {
        "tradition_id": "nz_powerball_must_be_won_nights",
        "iso2": "NZ",
        "tradition_name": "New Zealand Lotto Powerball 'Must Be Won' National Sellout Nights",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Whenever Powerball reaches its NZ$50M statutory ceiling",
        "related_game_id": "nz_lotto_powerball",
        "numerology_or_ritual_details": (
            "When New Zealand's Powerball jackpot reaches its NZ$50 million cap, the next draw is "
            "declared a 'Must Be Won' event: if no ticket wins Division 1, the entire NZ$50M cascades "
            "to Division 2—generating queues at dairies and supermarkets nationwide and occasionally "
            "crashing the MyLotto app."
        ),
        "participation_notes": (
            "Over 1.5–2 million tickets are routinely sold in a nation of 5.2 million people on "
            "Must Be Won Saturday nights."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lotto_New_Zealand",
    },
    # =========================================================================
    # ADDITIONAL VERIFIED GLOBAL TRADITIONS (AT, CH, BE, BG, RO, HR, MT, LV/LT/UA, CL, SV, GT, MU, AE)
    # =========================================================================
    {
        "tradition_id": "at_silvester_brieflos_neujahr",
        "iso2": "AT",
        "tradition_name": "Austria New Year's 'Brieflos' Envelope-Lottery Gifting Ritual",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual December 31 / January 1 (Silvester & Neujahr)",
        "related_game_id": "at_lotto_6aus45",
        "numerology_or_ritual_details": (
            "Sold in Austria's iconic 'Trafik' tobacconists since 1982, folded tear-open paper "
            "'Brieflose' are traditionally tucked alongside lucky marzipan pigs, chimney sweeps, "
            "and four-leaf clovers as New Year's Eve Silvester good-luck tokens."
        ),
        "participation_notes": (
            "Complemented by Austria's beloved Sunday evening ORF Lotto 6aus45 broadcast."
        ),
        "source_url": "https://de.wikipedia.org/wiki/%C3%96sterreichische_Lotterien",
    },
    {
        "tradition_id": "ch_swiss_lotto_multilingual_syndicates",
        "iso2": "CH",
        "tradition_name": "Swiss Multilingual Kiosk Ritual (Swisslos & Loterie Romande 'Kiosk' Culture)",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Wednesdays & Saturdays (Swiss Lotto since 1970)",
        "related_game_id": "ch_swiss_lotto",
        "numerology_or_ritual_details": (
            "Reflecting Switzerland's linguistic federalism, Swiss Lotto unites German/Italian "
            "cantons (Swisslos) and French-speaking cantons (Loterie Romande) into one national "
            "draw broadcast simultaneously on SRF, RTS, and RSI—while railway-station 'k kiosk' "
            "booths serve commuters playing Swiss Lotto and EuroMillions."
        ),
        "participation_notes": (
            "Loterie Romande's historic Tribolo scratchcard (launched 1978, Europe's first major "
            "instant scratchcard) remains a beloved Romandy holiday gift."
        ),
        "source_url": "https://de.wikipedia.org/wiki/Swisslos",
    },
    {
        "tradition_id": "be_subotto_new_year_extra_lotto",
        "iso2": "BE",
        "tradition_name": "Belgium Christmas & New Year 'Extra Lotto' & Press-Shop Tradition",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "December 24, December 31 & Friday the 13th Extra Lotto draws",
        "related_game_id": "be_lotto",
        "numerology_or_ritual_details": (
            "Belgium's Nationale Loterij / Loterie Nationale marks Christmas Eve, New Year's Eve, "
            "and Friday the 13th with 'Extra Lotto' guaranteed €3M–€5M draws and festive 'Subito' "
            "and 'Win for Life' scratchcard gift sleeves sold at neighborhood 'librairies / krantenwinkels'."
        ),
        "participation_notes": (
            "Shared bilingually across Flanders and Wallonia since Belgian Lotto's 1978 launch."
        ),
        "source_url": "https://fr.wikipedia.org/wiki/Loterie_nationale_(Belgique)",
    },
    {
        "tradition_id": "bg_sport_toto_sunday_1957",
        "iso2": "BG",
        "tradition_name": "Bulgaria 'Toto 2' 6/49 Sunday Draw & Famous 2009 Repeat-Draw Legend",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Thursdays & Sundays (since 1957)",
        "related_game_id": "bg_toto_6_49",
        "numerology_or_ritual_details": (
            "Bulgarian Sports Totalizator's 6/49 entered global probability folklore in September "
            "2009 when the exact same six numbers (4, 15, 23, 24, 35, 42) were drawn in two "
            "consecutive draws (September 6 and September 10)—nobody won the first draw, while 18 "
            "players who superstitiously replayed the previous draw's numbers split the second!"
        ),
        "participation_notes": (
            "Auditors verified mechanical fairness; the episode became a classic illustration of "
            "the birthday-paradox / global look-elsewhere effect across thousands of world lotteries."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Bulgarian_Sports_Totalizator",
    },
    {
        "tradition_id": "ro_loto_6_49_sunday_broadcast",
        "iso2": "RO",
        "tradition_name": "Romania 'Loto 6/49' Sunday Evening TV Draw & Holiday Super-Draws",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Thursdays & Sundays (Loteria Română founded 1906)",
        "related_game_id": "ro_loto_6_49",
        "numerology_or_ritual_details": (
            "Building on Romania's 1886 Athenaeum lottery heritage and 1906 Loteria Română founding, "
            "Sunday Loto 6/49 draws—and special Easter, Dragobete, and New Year 'Trageri Speciale' "
            "adding bonus funds to the jackpot—remain staple family traditions across Romania."
        ),
        "participation_notes": (
            "Loteria Română agencies display historic red-and-blue signage in towns nationwide."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Romanian_Athenaeum",
    },
    {
        "tradition_id": "hr_hrvatska_lutrija_loto_7",
        "iso2": "HR",
        "tradition_name": "Croatia Loto 7/35 Evening TV Ritual & Adriatic Tombola",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Wednesdays & Saturdays on HRT television",
        "related_game_id": "hr_loto_7",
        "numerology_or_ritual_details": (
            "Combining Central European matrix lotto with Dalmatian/Istrian seaside 'Tombola' "
            "festival draws (whose 1–90 calls echo Venetian Smorfia folklore along the Adriatic "
            "coast), Hrvatska Lutrija's evening TV draw remains a cross-generational Croatian habit."
        ),
        "participation_notes": (
            "Summer coastal town festivals (fešte) still host outdoor live Tombola games on squares."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "mt_maltese_super5_5_90_heritage",
        "iso2": "MT",
        "tradition_name": "Malta Saturday Lotto (5/90) Village Booths & 'Lottu' Folk Heritage",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Tuesdays & Saturdays (modernized 1922 from 17th-century Knights' Lotto)",
        "related_game_id": "mt_super_5",
        "numerology_or_ritual_details": (
            "Directly descended from the 17th-century Genoese-style 'Il-Lottu' played under the "
            "Knights of St John, Malta's village lotto booths ('ħanut tal-lottu') anchor local "
            "social life where fixed-odds 5/90 ambo/terno bets and dream numbers ('ħolm') have "
            "been played continuously for centuries—and exported Malta's 5/90 model to Ghana in 1962!"
        ),
        "participation_notes": (
            "Remarkable historical link: Maltese lottery officials directly advised Kwame Nkrumah's "
            "government in establishing Ghana's 5/90 National Weekly Lotto in 1962."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "cl_la_suerte_en_chile_rut_draw",
        "iso2": "CL",
        "tradition_name": "Chile 'La Suerte en Chile' (National ID / RUT Automatic Citizen Draw)",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual December draw (Polla Chilena de Beneficencia, since 2015)",
        "related_game_id": "cl_polla_loto",
        "numerology_or_ritual_details": (
            "One of the world's most original civic lottery traditions: every December, Polla "
            "Chilena draws random Chilean national ID numbers (RUT) from pneumatic drums—meaning "
            "every single resident with a valid RUT (from newborns to centenarians!) participates "
            "completely free of charge, with paired prizes also awarded to Chilean charities."
        ),
        "participation_notes": (
            "Generates huge nationwide media excitement each December as Chileans check whether "
            "their own RUT number was pulled live."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Polla_Chilena_de_Beneficencia",
    },
    {
        "tradition_id": "sv_lotra_gordo_navideno",
        "iso2": "SV",
        "tradition_name": "El Salvador Lotería Nacional (LOTRA) Christmas 'Gordo Navideño' & Street Sellers",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Weekly Wednesday draws & annual December Gordo Navideño (since 1870)",
        "related_game_id": "sv_lotra",
        "numerology_or_ritual_details": (
            "Operating since 1870 (Central America's oldest continuous state lottery), El Salvador's "
            "LNB sells fractional 'vigésimos' through neighborhood street vendors across San "
            "Salvador plazas, featuring themed cultural editions celebrating Salvadoran towns."
        ),
        "participation_notes": (
            "Vendors often act as informal community credit-and-standing-number agents for regular buyers."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_de_Beneficencia_(El_Salvador)",
    },
    {
        "tradition_id": "gt_loteria_santa_lucia_blind_vendors",
        "iso2": "GT",
        "tradition_name": "Guatemala Lotería Santa Lucía Civic Solidarity Vending",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Weekly Sunday draws & Extraordinary Holiday Draws (since 1956)",
        "related_game_id": "gt_loteria_santa_lucia",
        "numerology_or_ritual_details": (
            "Named after Saint Lucy (patron saint of the blind), Lotería Santa Lucía tickets are "
            "sold across Guatemalan markets and churches with buyers explicitly viewing their "
            "ticket purchase as direct philanthropic support for eye/ear clinics."
        ),
        "participation_notes": (
            "A close Latin American counterpart to Spain's ONCE social-enterprise lottery model."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Loter%C3%ADa_Santa_Luc%C3%ADa",
    },
    {
        "tradition_id": "mu_loto_saturday_island_ritual",
        "iso2": "MU",
        "tradition_name": "Mauritius Saturday Night Loto 6/40 & Corner-Shop Draw Ritual",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Wednesdays & Saturdays on MBC Television (since 2009)",
        "related_game_id": "mu_loto_6_40",
        "numerology_or_ritual_details": (
            "With a compact 6/40 matrix (1-in-3.84M odds) producing frequent local millionaires on "
            "an island of 1.26 million residents, Mauritius's televised Saturday Loto draw triggers "
            "island-wide queues at neighborhood 'tabagies' whenever jackpots top MUR 50M–100M."
        ),
        "participation_notes": (
            "Multilingual Creole/French/English coverage celebrates regional winning shops across "
            "Port Louis, Curepipe, and coastal villages."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "ae_uae_lottery_calendar_date_mechanic",
        "iso2": "AE",
        "tradition_name": "The UAE Lottery 'Days & Months' Calendar-Date Number Ritual",
        "tradition_type": "number_taboo_superstition",
        "calendar_timing": "Bi-weekly Saturday live draws (launched December 2024)",
        "related_game_id": "ae_lucky_day",
        "numerology_or_ritual_details": (
            "As the Gulf's first federally licensed national lottery (GCGRA-regulated), The UAE "
            "Lottery's flagship 'Lucky Day' intentionally embeds human birthday superstition into "
            "its very matrix: players pick 6 'Days' (1–31) plus 1 'Month' (1–12), naturally "
            "inviting expatriate and Emirati players to play family birthdates and anniversaries."
        ),
        "participation_notes": (
            "Reflects Dubai/Abu Dhabi's multicultural expatriate demographics and bridges the region's "
            "longstanding Duty-Free raffle culture into a regulated national draw."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "lb_loto_libanais_thursday_night",
        "iso2": "LB",
        "tradition_name": "Lebanon 'Loto Libanais' Twice-Weekly Broadcast & Diaspora Pooling",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Mondays & Thursdays on LBC Television (since 2002; state lottery since 1941)",
        "related_game_id": "lb_loto_libanais",
        "numerology_or_ritual_details": (
            "One of the Arab world's oldest continuous state lotteries (originating 1941 under "
            "French Mandate), Lebanon's televised Loto Libanais and Zeed draws remain a fixture "
            "of Beirut neighborhood kiosks and Lebanese diaspora family groups."
        ),
        "participation_notes": (
            "Proceeds contribute to the Lebanese Ministry of Finance and social public institutions."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "au_golden_casket_art_union_heritage",
        "iso2": "AU",
        "tradition_name": "Queensland 'Art Union' & Prize-Home Charity Lotteries",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Continuous since 1917 (Golden Casket & RSL / Surf Life Saving Prize Homes)",
        "related_game_id": "au_saturday_lotto",
        "numerology_or_ritual_details": (
            "Originating in Queensland's WWI charitable 'Art Unions' (a legal name borrowed from "
            "19th-century European art-raffle societies to bypass anti-lottery statutes), Australia "
            "retains a thriving parallel tradition of coastal 'Prize Home' lotteries funding Surf "
            "Life Saving, RSL veterans, and Mater Hospitals."
        ),
        "participation_notes": (
            "Millions of Australians tour Gold Coast and Sunshine Coast prize homes each holiday "
            "season while buying charity raffle tickets."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Golden_Casket",
    },
    {
        "tradition_id": "gb_premium_bonds_ernie_ritual",
        "iso2": "GB",
        "tradition_name": "UK Premium Bonds & 'ERNIE' (No-Loss Prize-Linked Savings Ritual)",
        "tradition_type": "draw_ceremony_ritual",
        "calendar_timing": "Monthly prize draw since June 1957 (NS&I)",
        "related_game_id": "gb_lotto",
        "numerology_or_ritual_details": (
            "Launched by Harold Macmillan in 1956 as Britain's beloved 'no-loss lottery,' Premium "
            "Bonds pay tax-free monthly prizes (two £1M jackpots + millions of smaller prizes) "
            "instead of interest—generated by ERNIE (Electronic Random Number Indicator Equipment), "
            "a quantum-noise RNG originally engineered by Bletchley Park Colossus veteran Tommy Flowers!"
        ),
        "participation_notes": (
            "Over 24 million Britons hold Premium Bonds—often gifted by grandparents to newborns—"
            "checking 'Agent Million' results on the first working day of every month."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Premium_Bond",
    },
    {
        "tradition_id": "intl_unlucky_13_vs_lucky_7_global_bias",
        "iso2": "INTL",
        "tradition_name": "Global Matrix Cognitive Biases: Birthdays (1–31), Lucky 7 & Diagonal Patterns",
        "tradition_type": "number_taboo_superstition",
        "calendar_timing": "Universal across all human-picked matrix lotteries worldwide",
        "related_game_id": "us_powerball",
        "numerology_or_ritual_details": (
            "Across dozens of countries (US, UK, Germany, Canada, Italy, Australia), empirical "
            "ticket-distribution analyses confirm severe human non-randomness: numbers 1–31 (calendar "
            "days) and 7 are massively over-bet, 13 is under-bet in Anglophone countries (yet "
            "over-bet in Spain/France/Italy!), and diagonal/vertical playslip columns create huge "
            "shared-jackpot dilution—making contrarian numbers >31 economically superior in pari-mutuel pools."
        ),
        "participation_notes": (
            "Documented by statisticians including Haigh (1997), Farrell et al. (2000), and Henze "
            "(1997) across UK National Lottery and German Lotto 6aus49."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "us_christmas_scratchoff_stocking_stuffers",
        "iso2": "US",
        "tradition_name": "North American Holiday Scratch-Off Stocking Stuffers & White-Elephant Pools",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual November–December holiday retail peak",
        "related_game_id": "us_ny_lotto",
        "numerology_or_ritual_details": (
            "Across US states and Canadian provinces, festive holiday-themed instant scratch tickets "
            "have become standard Christmas stocking stuffers and office gift-exchange staples—driving "
            "the highest monthly instant-ticket sales of the year alongside responsible-gaming "
            "'Gift Responsibly' (18+/21+ only) campaigns."
        ),
        "participation_notes": (
            "Adopted across all 45 US lottery states and Canadian provincial lotteries."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lotteries_in_the_United_States",
    },
    {
        "tradition_id": "sn_lonase_pmu_loto_kiosks",
        "iso2": "SN",
        "tradition_name": "Senegal LONASE Urban Kiosks & 5/90 Community Syndicates",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Daily across Dakar, Thiès, and Saint-Louis",
        "related_game_id": "sn_lonase_loto_5_90",
        "numerology_or_ritual_details": (
            "Operating since 1966 across Senegal, LONASE kiosks serve as vibrant neighborhood "
            "gathering spots where players compare historical 5/90 draw grids and pool small CFA "
            "franc stakes over attaya (mint tea)."
        ),
        "participation_notes": (
            "Combines Francophone African PMU/Loto retail culture with rapid mobile-money adoption."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "et_medebegna_tombula_addis_vendors",
        "iso2": "ET",
        "tradition_name": "Ethiopia 'Medebegna' & 'Edil' Street Vendors with Megaphones",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Monthly Medebegna draws & Meskel / Genna holiday draws (since 1961)",
        "related_game_id": "et_medebegna_lotto",
        "numerology_or_ritual_details": (
            "Across Addis Ababa and Ethiopian regional towns, roving youth vendors walk bus "
            "stations, cafés, and markets displaying boards of colorful National Lottery paper "
            "tickets and instant 'Tombola' scratchcards—calling out jackpot prizes during major "
            "Orthodox holidays like Meskel, Genna (Christmas), and Enkutatash (New Year)."
        ),
        "participation_notes": (
            "Provides accessible street-level employment for thousands of young Ethiopian ticket sellers."
        ),
        "source_url": "https://en.wikipedia.org/wiki/National_Lottery_Administration_(Ethiopia)",
    },
    {
        "tradition_id": "jo_charity_lottery_ramadan_eid_draws",
        "iso2": "JO",
        "tradition_name": "Jordanian Charity Lottery (Al-Yanasib Al-Khairi) Holiday Editions",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Tri-monthly regular & festive charity draws (since 1972)",
        "related_game_id": "jo_charity_lotto",
        "numerology_or_ritual_details": (
            "Positioned explicitly as charitable giving via the General Union of Voluntary Societies "
            "(GUVS), Jordanian Charity Lottery tickets are sold by licensed street kiosks and "
            "vendors in Amman and Zarqa, funding local orphanages and medical clinics."
        ),
        "participation_notes": (
            "Unique philanthropic framing in the Levant sustaining legal public participation for 50+ years."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "ni_hn_central_america_sorteo_navideno",
        "iso2": "HN",
        "tradition_name": "Honduras & Nicaragua PANI / Lotería Nacional Christmas Super-Draws & 'Chica'",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Weekly Lotería Menor ('La Chica') & annual December Lotería Mayor",
        "related_game_id": "hn_loteria_mayor",
        "numerology_or_ritual_details": (
            "Across Honduras (PANI) and Nicaragua, traditional two-digit weekly 'La Chica' draws "
            "rely on popular local dream charts ('la tabla de sueños'), culminating in December's "
            "Lotería Mayor Christmas passive ticket draw sold by licensed street vendors."
        ),
        "participation_notes": (
            "Proceeds directly support Honduras's Patronato Nacional de la Infancia (PANI) child welfare."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "py_bo_quiniela_sorteo_navideno",
        "iso2": "PY",
        "tradition_name": "Paraguay 'Quiniela' Street Corredores & River Plate Dream Folklore",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Daily Quiniela draws (Matutina, Vespertina, Nocturna)",
        "related_game_id": "py_quiniela_nacional",
        "numerology_or_ritual_details": (
            "Paraguay's street 'quinieleros' sit at small sidewalk tables in Asunción and Ciudad "
            "del Este taking daily 2- and 3-digit Quiniela wagers rooted in the same 00–99 Río de "
            "la Plata dream table shared with Argentina and Uruguay."
        ),
        "participation_notes": (
            "Generates vital social welfare funding via Paraguay's CONAJZAR regulatory system."
        ),
        "source_url": "https://es.wikipedia.org/wiki/Quiniela_(juego)",
    },
    {
        "tradition_id": "ua_loto_zabava_sunday_tv_club",
        "iso2": "UA",
        "tradition_name": "Ukraine 'Loto-Zabava' Sunday Morning Studio Broadcast Tradition",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Every Sunday morning (launched 1999 by MSL)",
        "related_game_id": "ua_super_loto",
        "numerology_or_ritual_details": (
            "Combining classic bingo-style 1–75 ball draws with live studio contestants and "
            "millionaire celebrations, Ukraine's Sunday morning Loto-Zabava broadcast produced "
            "hundreds of hryvnia millionaires and became a long-running weekend television staple."
        ),
        "participation_notes": (
            "Complemented by UNL's Super Loto 6/52 and Loto Maxima."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "kz_satty_zhuldyz_tv_gala",
        "iso2": "KZ",
        "tradition_name": "Kazakhstan 'Satty Zhuldyz' TeleBingo & Nauryz Holiday Super-Draws",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Weekly TeleBingo & Nauryz (March 21) / New Year festive draws",
        "related_game_id": "kz_loto_6_49",
        "numerology_or_ritual_details": (
            "Central Asia's largest regulated national lottery (Satty Zhuldyz) marks Nauryz "
            "(Spring New Year) and December holidays with special televised apartment, car, and "
            "tenge jackpot draws widely watched across Kazakhstan."
        ),
        "participation_notes": (
            "Channels statutory contributions to Kazakhstan's National Sports Fund and charity foundations."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "rs_drzavna_lutrija_loto_7_39_tuesday_friday",
        "iso2": "RS",
        "tradition_name": "Serbia Loto 7/39 Evening TV Ritual & Historic 'Balkan Lotto' Heritage",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Tuesdays & Fridays (continuous 7/39 lineage since Yugoslav era, 1959)",
        "related_game_id": "rs_loto_7_39",
        "numerology_or_ritual_details": (
            "Dating back to the Yugoslav State Lottery's classic 7/39 matrix (1-in-15.38M odds), "
            "Serbia's televised Loto 7/39 draw remains a twice-weekly household event—and gained "
            "global notoriety in July 2015 after an on-air graphics operator prematurely typed ball "
            "#21 before it exited the drum, triggering a national transparency overhaul."
        ),
        "participation_notes": (
            "Today features heavily audited mechanical air-mix draws watched across Serbia and "
            "neighboring former Yugoslav republics."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "ve_kino_tachira_animalitos_folklore",
        "iso2": "VE",
        "tradition_name": "Venezuela 'Kino Táchira' Sunday Bingo TV & 'Lotto Activo Animalitos'",
        "tradition_type": "dream_numerology",
        "calendar_timing": "Historic Sunday Kino Táchira (since 1991) & hourly Animalitos draws",
        "related_game_id": "ve_kino_tachira",
        "numerology_or_ritual_details": (
            "Alongside Lotería del Táchira's iconic Sunday televised Kino card game (whose proceeds "
            "funded medical clinics and social aid across Venezuela), Venezuela developed a massive "
            "38-animal roulette/lottery folklore ('Animalitos': 0=Delfín, 00=Ballena, 1=Carnero... "
            "36=Culebra) tied to dreams and street 'datos' (tips)."
        ),
        "participation_notes": (
            "Demonstrates the pan-Latin American persistence of animal-to-number folkloric betting."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "de_at_nl_eu_tri_border_lottery_tourism",
        "iso2": "DE",
        "tradition_name": "European Cross-Border Jackpot Tourism (Tax-Free vs. High-Cap Spillovers)",
        "tradition_type": "lucky_store_pilgrimage",
        "calendar_timing": "Whenever EuroMillions (€200M–€250M) or SuperEnalotto (€200M+) surges",
        "related_game_id": "eu_eurojackpot",
        "numerology_or_ritual_details": (
            "Whenever Italy's SuperEnalotto or EuroMillions climbs above €200 million, border-town "
            "kiosks in France, Austria, Switzerland, and Germany experience dramatic cross-border "
            "sales spikes—mirroring how European Union citizens arbitrage differing jackpot ceilings "
            "and tax-free prize rules."
        ),
        "participation_notes": (
            "Documented in European Lotteries market studies as a structural driver behind the 2012 "
            "creation of Eurojackpot by Northern & Central European operators."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Eurojackpot",
    },
    {
        "tradition_id": "sg_fu_lu_shou_lucky_outlets_pilgrimage",
        "iso2": "SG",
        "tradition_name": "Singapore 'Huat' Lucky Pools Outlets (Fu Lu Shou Complex & Hougang St 61)",
        "tradition_type": "lucky_store_pilgrimage",
        "calendar_timing": "Peaks ahead of TOTO Hongbao Draw & S$10M+ Cascade Draws",
        "related_game_id": "sg_toto",
        "numerology_or_ritual_details": (
            "Singapore Pools publicly publishes the addresses of outlets that sold Group 1 TOTO "
            "tickets; punters flock to top-ranked 'lucky' outlets—above all NTUC FairPrice Hougang "
            "Street 61 and Fu Lu Shou Complex next to Kwan Im Thong Hood Cho Temple in Bugis, "
            "blending temple incense prayers with immediate TOTO queuing."
        ),
        "participation_notes": (
            "Queues routinely wrap around shopping blocks for 1–2 hours before S$12M Hongbao draws."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Singapore_Pools",
    },
    {
        "tradition_id": "jp_hoto_jinja_treasure_shrine_pilgrimage",
        "iso2": "JP",
        "tradition_name": "Hōtō Jinja ('Treasure-Winning Shrine') Takarakuji Pilgrimage (Takashima Island)",
        "tradition_type": "lucky_store_pilgrimage",
        "calendar_timing": "Year-round; peaks in November–December ahead of Nenmatsu Jumbo",
        "related_game_id": "jp_nenmatsu_jumbo",
        "numerology_or_ritual_details": (
            "On tiny Takashima Island off Karatsu (Saga Prefecture), Hōtō Jinja—literally written "
            "with the kanji 'Treasure Wins' (宝当神社)—draws ~200,000 Takarakuji pilgrims annually "
            "who ferry across the bay to place yellow ticket pouches on the altar and display "
            "thank-you letters from past jackpot winners."
        ),
        "participation_notes": (
            "Even local island shopkeepers keep 'lucky praying cats' (maneki-neko) photographed "
            "with visitors holding freshly bought Jumbo packets."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Takarakuji",
    },
    {
        "tradition_id": "nl_koningsdag_orange_staatsloterij",
        "iso2": "NL",
        "tradition_name": "Netherlands Koningsdag (King's Day) Orange Staatsloterij Draw",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual, April 27 (King's Day; formerly April 30 Queen's Day)",
        "related_game_id": "nl_staatsloterij",
        "numerology_or_ritual_details": (
            "Alongside December's Oudejaarstrekking, the Dutch Staatsloterij celebrates the monarch's "
            "birthday with a special 'Koningsdagtrekking' offering a €250,000-per-year-for-20-years "
            "tax-free royal annuity alongside orange-themed national street markets (vrijmarkt)."
        ),
        "participation_notes": (
            "One of two signature Dutch national holiday lottery dates embedded in civic life."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Staatsloterij",
    },
    {
        "tradition_id": "fr_mission_patrimoine_heritage_days",
        "iso2": "FR",
        "tradition_name": "France 'Loto du Patrimoine' & European Heritage Days Civic Ritual",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Annual September (Journées Européennes du Patrimoine, since 2018)",
        "related_game_id": "fr_super_loto",
        "numerology_or_ritual_details": (
            "Each September, FDJ pairs a multi-draw Super Loto and oversized €15 collectible "
            "scratchcards illustrated with 18 flagship endangered regional monuments—turning ticket "
            "buying into a widely supported heritage-preservation campaign across rural France."
        ),
        "participation_notes": (
            "Distinctive for attracting non-regular lottery players motivated primarily by local "
            "architectural preservation."
        ),
        "source_url": "https://fr.wikipedia.org/wiki/Loto_du_patrimoine",
    },
    {
        "tradition_id": "de_tippgemeinschaften_workplace_syndicates",
        "iso2": "DE",
        "tradition_name": "German 'Tippgemeinschaften' (Office & Stammtisch Lotto Pools)",
        "tradition_type": "collective_syndication",
        "calendar_timing": "Weekly Wednesday/Saturday Lotto 6aus49 & Friday Eurojackpot",
        "related_game_id": "de_lotto_6aus49",
        "numerology_or_ritual_details": (
            "German workplaces, fire brigades, and pub 'Stammtisch' tables organize formal "
            "'Tippgemeinschaften' governed by written civil-code agreements (GbR), pooling weekly "
            "stakes on system tickets ('Vollsystem' / 'Teilsystem') whenever Lotto 6aus49 or "
            "Eurojackpot nears its €50M–€120M ceiling."
        ),
        "participation_notes": (
            "German courts have an entire body of jurisprudence clarifying co-ownership rights "
            "inside Tippgemeinschaft syndicates."
        ),
        "source_url": "https://de.wikipedia.org/wiki/Lotto_6_aus_49",
    },
    {
        "tradition_id": "cn_ssq_dlt_trend_chart_stations",
        "iso2": "CN",
        "tradition_name": "China Welfare & Sports Lottery Shop Wall-Sized 'Zoushitu' Trend Charts",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Daily across 350,000+ CWL & CSL retail stations nationwide",
        "related_game_id": "cn_ssq",
        "numerology_or_ritual_details": (
            "Walk into any neighborhood China Welfare Lottery (Double Color Ball, 6/33+1/16) or "
            "China Sports Lottery (Daletou, 5/35+2/12) shop and entire walls are papered with "
            "hand-updated historical 'zoushitu' (trend charts) mapping cold/hot balls, odd-even "
            "ratios, and sum diagonals debated over tea by regular players."
        ),
        "participation_notes": (
            "Visual wall-chart analysis is a signature social ritual of neighborhood CWL/CSL shops."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lotteries_in_China",
    },
    {
        "tradition_id": "lk_mahajana_sampatha_street_booths",
        "iso2": "LK",
        "tradition_name": "Sri Lanka Colorful Umbrella & Sidewalk Lottery Booths (NLB & DLB)",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Daily draws (Mahajana Sampatha, Govisetha, Ada Kotipathi since 1963)",
        "related_game_id": "",
        "numerology_or_ritual_details": (
            "Across Colombo, Kandy, and rural junctions, tens of thousands of bright-colored "
            "sidewalk lottery kiosks and umbrella stalls sell National Lotteries Board (NLB) and "
            "Development Lotteries Board (DLB) pre-printed letter+4-digit tickets—where buyers "
            "commonly choose tickets matching their astrological lucky Sinhala/English letter."
        ),
        "participation_notes": (
            "Provides direct retail livelihoods to ~40,000+ Sri Lankan small vendors while funding "
            "the President's Fund for medical and educational scholarships."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "mm_aung_bar_lay_monthly_megaphone_carts",
        "iso2": "MM",
        "tradition_name": "Myanmar 'Aung Bar Lay' State Lottery Monthly Megaphone Pushcarts",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Monthly draw on the 1st of every month (lineage since 1938 Burma State Lottery)",
        "related_game_id": "",
        "numerology_or_ritual_details": (
            "Myanmar's historic Aung Bar Lay state lottery is sold from decorated pushcarts, "
            "bicycles, and trishaws equipped with loudspeakers broadcasting auspicious Burmese "
            "blessings and jackpot announcements through Yangon and Mandalay streets, with players "
            "often buying 'mo-gyo' sequential multi-letter bundles."
        ),
        "participation_notes": (
            "One of Southeast Asia's oldest continuous colonial-to-modern passive state lotteries."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "za_powerball_saturday_broadcast_ritual",
        "iso2": "ZA",
        "tradition_name": "South Africa National Lottery & PowerBall Evening Broadcast Culture",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Tuesdays/Fridays (PowerBall) & Wednesdays/Saturdays (Lotto) on e.tv / SABC",
        "related_game_id": "za_powerball",
        "numerology_or_ritual_details": (
            "Since the post-apartheid launch of South Africa's National Lottery in March 2000 under "
            "the slogan 'Tata Ma Chance, Tata Ma Millions!' ('Take a chance, take millions!'), "
            "televised mechanical draws and R100M–R232M PowerBall rollovers have become a unifying "
            "multilingual pop-culture staple across South Africa."
        ),
        "participation_notes": (
            "'Tata Ma Chance' entered South African English and township vernacular nationwide."
        ),
        "source_url": "https://en.wikipedia.org/wiki/National_Lottery_(South_Africa)",
    },
    {
        "tradition_id": "bo_lonabol_holiday_charitable_draws",
        "iso2": "BO",
        "tradition_name": "Bolivia LONABOL Holiday Draws & Street 'Billeteros'",
        "tradition_type": "street_vendor_culture",
        "calendar_timing": "Bi-weekly & Christmas/Carnival special draws (founded 1928)",
        "related_game_id": "bo_lonabol_loteria",
        "numerology_or_ritual_details": (
            "Founded in 1928 under Bolivia's Ministry of Health, Lotería Nacional de Beneficencia "
            "y Salubridad (LONABOL) distributes themed passive tickets via street sellers in La Paz, "
            "Cochabamba, and Santa Cruz, dedicating net surpluses to public hospital aid and "
            "low-income medical assistance."
        ),
        "participation_notes": (
            "Holiday draws around Alasitas, Carnival, and Navidad attract family group purchases."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "ni_loteria_nacional_gordo_navideno",
        "iso2": "NI",
        "tradition_name": "Nicaragua Lotería Nacional 'El Gordo Navideño' & 'Concesionarios'",
        "tradition_type": "annual_super_draw",
        "calendar_timing": "Weekly Tuesday draws & annual December 23 Gordo Navideño (since 1882)",
        "related_game_id": "ni_loteria_nacional",
        "numerology_or_ritual_details": (
            "Founded in 1882 to fund Managua's public hospital and charities, Nicaragua's Lotería "
            "Nacional sells fractional 'vigésimos' through itinerant street 'concesionarios', "
            "culminating in a hugely anticipated December Gordo Navideño draw."
        ),
        "participation_notes": (
            "Proceeds legally fund the Ministry of the Family (MIFAN) and Nicaraguan youth sports."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "si_loto_7_39_adriatic_tombola",
        "iso2": "SI",
        "tradition_name": "Slovenia Loterija Slovenije Sunday Loto & Historic Piran Tombola",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Wednesdays & Sundays on RTV Slovenija (since 1962)",
        "related_game_id": "",
        "numerology_or_ritual_details": (
            "Blending Central European state-lottery continuity (with pre-war Slovenian lottery "
            "posters dating to 1904 and Piran's 1886 coastal Tombola) with Sunday evening RTV "
            "Slovenija Loto draws, Loterija Slovenije channels proceeds to disability and sports "
            "foundations (FIHO & FŠO)."
        ),
        "participation_notes": (
            "High public trust rooted in transparent statutory earmarking to Slovenian NGOs."
        ),
        "source_url": "https://en.wikipedia.org/wiki/Lottery",
    },
    {
        "tradition_id": "is_islensk_getspa_saturday_lotto",
        "iso2": "IS",
        "tradition_name": "Iceland 'Lottó 5/40' Saturday Evening Broadcast & Disability-Coalition Ownership",
        "tradition_type": "broadcast_culture",
        "calendar_timing": "Every Saturday evening on RÚV (since November 1986)",
        "related_game_id": "eu_vikinglotto",
        "numerology_or_ritual_details": (
            "Operated by Íslensk Getspá—jointly owned by Iceland's Sports Confederation (ÍSÍ), "
            "Disability Alliance (ÖBÍ), and Youth Association (UMFÍ)—Iceland's compact 5/40 "
            "Saturday draw and pan-Nordic Vikinglotto hold an extraordinary civic reputation where "
            "virtually every Icelandic town's youth sports hall benefits directly."
        ),
        "participation_notes": (
            "Iceland also runs the historic University of Iceland Lottery (Happdrætti Háskóla "
            "Íslands, founded 1933), which built most of the University of Iceland's Reykjavík campus!"
        ),
        "source_url": "https://en.wikipedia.org/wiki/University_of_Iceland",
    },
    {
        "tradition_id": "gb_workplace_syndicates_millennials_tabloid_lore",
        "iso2": "GB",
        "tradition_name": "British Workplace Lotto Syndicates & 'Cheque Presentation' Tabloid Ritual",
        "tradition_type": "collective_syndication",
        "calendar_timing": "Wednesdays/Saturdays (Lotto) & Tuesdays/Fridays (EuroMillions)",
        "related_game_id": "gb_lotto",
        "numerology_or_ritual_details": (
            "From Scottish bus drivers to NHS hospital wards, British workplace syndicates regularly "
            "collect £2/week in tea-room envelopes—feeding a uniquely British media genre where "
            "winners who waive anonymity spray champagne while holding giant oversized novelty "
            "cheques at country-house press conferences."
        ),
        "participation_notes": (
            "Camelot/Allwyn syndicate packs include standard legal syndicate agreements to protect "
            "workplace pools from disputes."
        ),
        "source_url": "https://en.wikipedia.org/wiki/National_Lottery_(United_Kingdom)",
    },
]
