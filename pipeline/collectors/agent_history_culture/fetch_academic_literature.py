"""Fetch, cross-verify, and curate peer-reviewed academic literature on national lotteries
using Crossref REST API (bibliographic discovery & publisher verification) + OpenAlex REST API
(free singleton DOI enrichment for OpenAlex IDs, citation counts, OA links, and abstracts).

Writes:
  - Raw API responses to data/raw/agent_history_culture/academic/*.json
  - Curated literature table to research/ACADEMIC_LITERATURE.csv
  - Manifest sidecar to data/raw/agent_history_culture/academic/_manifest_entries.json
"""

from __future__ import annotations

import csv
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import build_source_entry, utc_now_iso

AGENT_SLUG = "agent_history_culture"
RAW_DIR = REPO_ROOT / "data" / "raw" / AGENT_SLUG / "academic"
RAW_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = REPO_ROOT / "research" / "ACADEMIC_LITERATURE.csv"

HEADERS = {
    "User-Agent": "LotteryAtlas/1.0 (https://github.com/aleetreny/lottery; mailto:lottery-atlas@ucl.ac.uk)"
}
OPENALEX_BASE = "https://api.openalex.org/works"
CROSSREF_BASE = "https://api.crossref.org/works"

# (short_key, query_bibliographic, expected_year_or_None, expected_author_substr, topic_category, subtopics, relevance_note)
LANDMARK_TARGETS: list[tuple[str, str, int | None, str, str, str, str]] = [
    # --- 1. Public finance, regressivity & implicit taxation ---
    (
        "clotfelter_cook_1989_selling_hope",
        "Selling Hope State Lotteries in America Clotfelter Cook Harvard University Press 1989",
        1989,
        "clotfelter",
        "public_finance_regressivity",
        "state_lotteries,implicit_tax,regressivity,us_lotteries",
        "Foundational economic monograph analyzing state lotteries as an implicit regressive tax and revenue instrument.",
    ),
    (
        "clotfelter_cook_1990_jep",
        "On the Economics of State Lotteries Clotfelter Cook Journal of Economic Perspectives 1990",
        1990,
        "clotfelter",
        "public_finance_regressivity",
        "implicit_tax,payout_ratio,state_monopoly,us_lotteries",
        "Classic Journal of Economic Perspectives overview of lottery payout ratios, marketing, and public finance trade-offs.",
    ),
    (
        "cook_clotfelter_1993_aer",
        "The Peculiar Scale Economies of Lotto Cook Clotfelter American Economic Review 1993",
        1993,
        "cook",
        "demand_jackpot_design",
        "scale_economies,jackpot_size,rollover,multistate",
        "Demonstrates why larger population pools generate higher per-capita lotto sales via larger headline jackpots.",
    ),
    (
        "clotfelter_cook_1987_ntj",
        "Implicit Taxation in Lottery Finance Clotfelter Cook National Tax Journal 1987",
        1987,
        "clotfelter",
        "public_finance_regressivity",
        "implicit_tax,tax_incidence,regressivity,suits_index",
        "Quantifies lottery takeout as an excise tax and estimates Suits regressivity indices across income groups.",
    ),
    (
        "kearney_2005_jpube",
        "State lotteries and consumer behavior Melissa Schettini Kearney Journal of Public Economics 2005",
        2005,
        "kearney",
        "public_finance_regressivity",
        "consumer_expenditure,crowd_out,regressivity,us_lotteries",
        "Shows state lottery introduction crowds out non-gambling household consumption, disproportionately among low-income households.",
    ),
    (
        "oster_2004_jpube",
        "Are all lotteries regressive Evidence from the Powerball Emily Oster Journal of Public Economics 2004",
        2004,
        "oster",
        "public_finance_regressivity",
        "powerball,regressivity,jackpot_elasticity,tax_incidence",
        "Finds Powerball becomes significantly less regressive as jackpot size increases and attracts higher-income players.",
    ),
    (
        "garrett_2001_pfr",
        "An International Comparison and Analysis of Lotteries and the Distribution of Lottery Expenditures Thomas Garrett International Review of Applied Economics 2001",
        2001,
        "garrett",
        "public_finance_regressivity",
        "cross_country,regressivity,international_comparison,gdp",
        "Cross-country comparison of lottery expenditures relative to GDP and global regressivity patterns.",
    ),
    (
        "perez_humphreys_2013_who_why",
        "The Who and Why of Lottery Empirical Highlights from the Seminal Economic Literature Levi Perez Brad Humphreys Journal of Economic Surveys 2013",
        2013,
        "perez",
        "public_finance_regressivity",
        "literature_survey,socioeconomics,demand,spain",
        "Comprehensive empirical review of lottery participation determinants and socioeconomic incidence.",
    ),
    (
        "perez_humphreys_2011_spain",
        "Income elasticity of lottery demand evidence from Spain Levi Perez Brad Humphreys",
        2011,
        "perez",
        "public_finance_regressivity",
        "spain,el_gordo,income_elasticity,regressivity",
        "Examines income elasticity and household expenditure on Spain's national lotteries.",
    ),
    (
        "perez_humphreys_2011_jgs",
        "The Demand for El Gordo Spanish Christmas Lottery Levi Perez",
        2011,
        "perez",
        "demand_jackpot_design",
        "spain,el_gordo,christmas_lottery,participation",
        "Empirical economic study of Spain's Sorteo Extraordinario de Navidad and national lottery portfolio.",
    ),
    (
        "garcia_perez_rodriguez_2008",
        "The Spanish Christmas lottery An economic analysis Jaume Garcia Levi Perez Placido Rodriguez",
        2008,
        "garcia",
        "demand_jackpot_design",
        "spain,el_gordo,christmas_lottery,demand",
        "Analyzes demand structure, participation, and prize elasticity in Spain's Christmas Lottery.",
    ),
    (
        "borg_mason_1988_ntj",
        "The Budgetary Incidence of a Lottery to Support Education Mary Borg Paul Mason National Tax Journal 1988",
        1988,
        "borg",
        "public_finance_regressivity",
        "earmarking,education,budgetary_incidence,regressivity",
        "Evaluates net distributional impact when regressive lottery revenues are earmarked for public education.",
    ),
    (
        "rubenstein_scafidi_2002",
        "Who Pays and Who Benefits Examining the Distributional Consequences of the Georgia Lottery for Education Ross Rubenstein Benjamin Scafidi National Tax Journal 2002",
        2002,
        "rubenstein",
        "public_finance_regressivity",
        "earmarking,education,hope_scholarship,regressivity",
        "Documents reverse redistribution where lower-income households fund merit scholarships disproportionately claimed by higher-income families.",
    ),
    (
        "evans_zhang_2007_ntj",
        "The Impact of Earmarked Lottery Revenue on State Educational Expenditures William Evans Ping Zhang National Tax Journal 2007",
        2007,
        "evans",
        "public_finance_regressivity",
        "earmarking,fungibility,education,public_finance",
        "Tests fiscal fungibility of earmarked lottery proceeds for state education budgets.",
    ),
    (
        "hansen_1995_ntj",
        "The Tax Incidence of the Colorado State Lottery Instant Game Alicia Hansen National Tax Journal 1995",
        1995,
        "hansen",
        "public_finance_regressivity",
        "tax_incidence,instant_games,regressivity",
        "Estimates Suits index for state lottery instant games vs. lotto games.",
    ),
    (
        "scott_garen_1994",
        "Probability of purchase amount spent and the regressivity of state lotteries Frank Scott John Garen Journal of Public Economics 1994",
        1994,
        "scott",
        "public_finance_regressivity",
        "regressivity,participation,expenditure",
        "Separates participation probability from conditional spending to measure lottery regressivity.",
    ),
    (
        "ariyabuddhiphongs_2011",
        "Lottery Gambling A Review Vanchai Ariyabuddhiphongs Journal of Gambling Studies 2011",
        2011,
        "ariyabuddhiphongs",
        "public_finance_regressivity",
        "review,global_lotteries,psychology,demographics",
        "Global cross-disciplinary review of lottery gambling demographics, motivations, and social impacts.",
    ),
    (
        "combs_kim_spry_2008",
        "The Relative Regressivity of Seven Lottery Games Kathryn Combs Jaebeom Kim John Spry Applied Economics 2008",
        2008,
        "combs",
        "public_finance_regressivity",
        "regressivity,game_comparison,powerball,instant_tickets,minnesota",
        "Compares Suits regressivity indices across seven distinct lottery game types (scratch-offs, daily digits, lotto, Powerball).",
    ),
    (
        "mikesell_zorn_1986_par",
        "State Lotteries as Fiscal Savior or Fiscal Fraud A Look at the Evidence John Mikesell Kurt Zorn Public Administration Review 1986",
        1986,
        "mikesell",
        "public_finance_regressivity",
        "state_finance,revenue_volatility,fiscal_policy,us_lotteries",
        "Evaluates whether state lotteries provide stable net revenue growth or volatile, fungible fiscal substitutes.",
    ),
    (
        "mikesell_1994_ntj",
        "State Lottery Sales and Economic Activity John Mikesell National Tax Journal 1994",
        1994,
        "mikesell",
        "public_finance_regressivity",
        "business_cycle,unemployment,countercyclical,us_lotteries",
        "Tests how state lottery sales respond to unemployment and macroeconomic recessions.",
    ),
    (
        "coughlin_garrett_hernandez_2006",
        "The Geography Economics and Politics of Lottery Adoption Cletus Coughlin Thomas Garrett Ruben Hernandez-Murillo Federal Reserve Bank of St Louis Review 2006",
        2006,
        "coughlin",
        "public_finance_regressivity",
        "policy_diffusion,geography,state_adoption,fiscal_stress",
        "Models fiscal and geographic neighbor effects explaining modern lottery adoption across jurisdictions.",
    ),
    (
        "garrett_marsh_2002_border",
        "The Revenue Impacts of Cross-Border Lottery Shopping in the Presence of Spatial Autocorrelation Thomas Garrett Thomas Marsh Regional Science and Urban Economics 2002",
        2002,
        "garrett",
        "public_finance_regressivity",
        "cross_border_shopping,spatial_economics,tax_competition",
        "Quantifies cross-border lottery ticket sales and interstate fiscal competition.",
    ),
    (
        "knight_schiff_2012_aej",
        "Spatial Competition and Cross-Border Shopping Evidence from State Lotteries Brian Knight Nathan Schiff American Economic Journal Economic Policy 2012",
        2012,
        "knight",
        "public_finance_regressivity",
        "cross_border,powerball,mega_millions,spatial_competition",
        "AEJ: Economic Policy study demonstrating substantial cross-border ticket flows during record multi-state jackpots.",
    ),
    (
        "imbens_rubin_sacerdote_2001_aer",
        "Estimating the Effect of Unearned Income on Labor Earnings Savings and Consumption Evidence from a Survey of Lottery Players Guido Imbens Donald Rubin Bruce Sacerdote American Economic Review 2001",
        2001,
        "imbens",
        "public_finance_regressivity",
        "massachusetts,labor_supply,windfall,natural_experiment",
        "Landmark AER causal study using Massachusetts lottery winners to estimate the marginal propensity to earn and consume out of unearned income.",
    ),
    (
        "cesarini_lindqvist_ostling_2016",
        "Wealth Health and Child Development Evidence from Administrative Data on Swedish Lottery Players David Cesarini Erik Lindqvist Robert Ostling Bjorn Wallace Quarterly Journal of Economics 2016",
        2016,
        "cesarini",
        "public_finance_regressivity",
        "sweden,natural_experiment,wealth_shock,health",
        "Quarterly Journal of Economics study leveraging Swedish lottery prize randomness as an exogenous wealth shock.",
    ),
    (
        "lindqvist_ostling_cesarini_2020_restud",
        "Long-Run Effects of Lottery Wealth on Psychological Well-Being Erik Lindqvist Robert Ostling David Cesarini Review of Economic Studies 2020",
        2020,
        "lindqvist",
        "public_finance_regressivity",
        "sweden,wellbeing,lottery_winners,long_run",
        "Review of Economic Studies evidence that large Swedish lottery wins produce persistent gains in life satisfaction over 5-22 years.",
    ),
    (
        "kuhn_kooreman_soetevent_kapteyn_2011",
        "The Effects of Lottery Prizes on Winners and Their Neighbors Evidence from the Dutch Postcode Lottery Peter Kuhn Peter Kooreman Adriaan Soetevent Arie Kapteyn American Economic Review 2011",
        2011,
        "kuhn",
        "public_finance_regressivity",
        "netherlands,postcode_lottery,peer_effects,consumption",
        "AER paper using the Dutch Postcode Lottery randomized allocation to measure windfall effects on winners and non-winning neighbors.",
    ),
    # --- 2. Demand, jackpot elasticity, rollover dynamics & jackpot fatigue ---
    (
        "farrell_morgenroth_walker_1999",
        "A Time Series Analysis of UK Lottery Sales Long and Short Run Price Elasticities Lisa Farrell Edgar Morgenroth Ian Walker Oxford Bulletin of Economics and Statistics 1999",
        1999,
        "farrell",
        "demand_jackpot_design",
        "uk_national_lottery,price_elasticity,rollover,addiction",
        "Uses UK National Lottery rollover natural experiments to identify short- and long-run effective price elasticities.",
    ),
    (
        "farrell_walker_1999_economica",
        "The Welfare Effects of Lotto Evidence from the UK Lisa Farrell Ian Walker Journal of Public Economics 1999",
        1999,
        "farrell",
        "demand_jackpot_design",
        "uk_national_lottery,welfare,consumer_surplus,rollover",
        "Estimates welfare and consumer surplus generated by the UK National Lottery introduction.",
    ),
    (
        "walker_young_2001_ej",
        "An Economist's Guide to Lottery Design Ian Walker Juliet Young Economic Journal 2001",
        2001,
        "walker",
        "demand_jackpot_design",
        "lottery_design,matrix_design,skewness,jackpot_optimization",
        "Foundational Economic Journal paper modeling optimal matrix odds, mean, variance, and skewness of lotto prizes.",
    ),
    (
        "forrest_simmons_chesters_2002",
        "Buying a dream alternative models of demand for lotto David Forrest Robert Simmons Neil Chesters Economic Inquiry 2002",
        2002,
        "forrest",
        "demand_jackpot_design",
        "jackpot_model,effective_price,uk_national_lottery,demand",
        "Compares effective-price vs. headline-jackpot models of lotto demand; shows players respond strongly to jackpot size.",
    ),
    (
        "grote_matheson_2011_survey",
        "The Economics of Lotteries A Survey of the Literature Kent Grote Victor Matheson 2011",
        2011,
        "grote",
        "demand_jackpot_design",
        "literature_survey,demand,regressivity,lottery_design",
        "Definitive modern economic survey synthesizing lotto demand, jackpot fatigue, taxation, and game design.",
    ),
    (
        "matheson_grote_2004_eej",
        "Lotto Fever Do Lottery Players Act Rationally Around Large Jackpots Victor Matheson Kent Grote Economics Letters 2004",
        2004,
        "matheson",
        "demand_jackpot_design",
        "lotto_fever,expected_value,powerball,mega_millions",
        "Tests whether 'lotto fever' causes players to chase large jackpots even when ticket sharing erodes expected value.",
    ),
    (
        "matheson_grote_2005_eej",
        "Rationality and the Demand for Lotteries An Examination of Multi-State Lotteries Victor Matheson Kent Grote Eastern Economic Journal 2005",
        2005,
        "matheson",
        "demand_jackpot_design",
        "multistate,expected_value,jackpot_fatigue,powerball",
        "Examines expected return and ticket-splitting dynamics across US multi-state mega-jackpots.",
    ),
    (
        "gulley_scott_1993_ntj",
        "The Demand for Wagering on State-Operated Lotto Games David Gulley Frank Scott National Tax Journal 1993",
        1993,
        "gulley",
        "demand_jackpot_design",
        "effective_price,revenue_maximization,takeout_rate,us_lotteries",
        "Introduces the effective price framework (ticket price minus expected value) to test revenue-maximizing takeout rates.",
    ),
    (
        "garrett_sobel_1999_ei",
        "Gamblers Favor Skewness Not Risk Further Evidence from United States Lottery Games Thomas Garrett Russell Sobel Economics Letters 1999",
        1999,
        "garrett",
        "demand_jackpot_design",
        "skewness,risk_aversion,prize_structure,us_lotteries",
        "Provides empirical evidence that lottery bettors are risk-averse yet skewness-loving, favoring extreme top prizes.",
    ),
    (
        "garrett_sobel_2004_sej",
        "State Lottery Revenue The Importance of Game Characteristics Thomas Garrett Russell Sobel Public Finance Review 2004",
        2004,
        "garrett",
        "demand_jackpot_design",
        "game_characteristics,prize_structure,revenue,matrix",
        "Links game design parameters (odds, top prize share, payout ratio) to state lottery sales performance.",
    ),
    (
        "beenstock_haitovsky_2001",
        "Lottomania and other anomalies in the market for lotto Michael Beenstock Yoel Haitovsky Journal of Economic Psychology 2001",
        2001,
        "beenstock",
        "demand_jackpot_design",
        "lottomania,israel,jackpot_fatigue,rollover",
        "Documents jackpot fatigue and 'lottomania' nonlinearities in Israel's Mifal HaPayis national lotto.",
    ),
    (
        "forrest_gulley_simmons_2000_ei",
        "Elasticity of demand for UK National Lottery tickets David Forrest David Gulley Robert Simmons National Tax Journal 2000",
        2000,
        "forrest",
        "demand_jackpot_design",
        "uk_national_lottery,price_elasticity,tax_revenue",
        "Estimates UK National Lottery ticket demand elasticity around rollovers and superdraws.",
    ),
    (
        "forrest_gulley_simmons_2000_re",
        "Testing for Rational Expectations in the UK National Lottery David Forrest David Gulley Robert Simmons Applied Economics 2000",
        2000,
        "forrest",
        "demand_jackpot_design",
        "rational_expectations,uk_national_lottery,jackpot_forecast",
        "Evaluates whether UK National Lottery players form rational expectations of draw jackpot pools.",
    ),
    (
        "farrell_forrest_2008",
        "Measuring the impact of a new game on existing games Evidence from the UK National Lottery Lisa Farrell David Forrest Applied Economics 2008",
        2008,
        "farrell",
        "demand_jackpot_design",
        "cannibalization,euromillions,uk_national_lottery,portfolio",
        "Analyzes cannibalization vs. market expansion when EuroMillions and new games entered the UK portfolio.",
    ),
    (
        "scoggins_1995_ntj",
        "The Lotto and Expected Net Revenue John Scoggins National Tax Journal 1995",
        1995,
        "scoggins",
        "demand_jackpot_design",
        "expected_value,effective_price,rollover,florida",
        "Refines effective-price elasticity estimation accounting for probability of jackpot rollover and sharing.",
    ),
    (
        "mason_steagall_fabritius_1997",
        "The Elasticity of Demand for Lotto Tickets and the Corresponding Welfare Effects Paul Mason Jeffrey Steagall Michael Fabritius Public Finance Review 1997",
        1997,
        "mason",
        "demand_jackpot_design",
        "elasticity,welfare,florida,rollover",
        "Measures lotto ticket demand elasticity and deadweight loss under state monopoly takeout rates.",
    ),
    (
        "purfield_waldron_1999",
        "Extending the Mean-Variance Framework to Test the Attractiveness of Skewness in Lotto Play Catriona Purfield Patrick Waldron Applied Economics 1999",
        1999,
        "purfield",
        "demand_jackpot_design",
        "skewness,ireland,prize_design,lotto",
        "Tests skewness preference in Irish National Lottery data.",
    ),
    (
        "forrest_simmons_2008_spain",
        "Forecasting sport and lottery demand David Forrest Levi Perez",
        None,
        "forrest",
        "demand_jackpot_design",
        "spain,euromillions,jackpot_demand,europe",
        "Cross-European study of supranational jackpot demand and spillover effects.",
    ),
    (
        "yu_2008_jackpot_fatigue",
        "Jackpot fatigue in lotto games Matheson Grote",
        None,
        "grote",
        "demand_jackpot_design",
        "jackpot_fatigue,matrix_expansion,rollover",
        "Examines diminishing sales response to repeated medium jackpots that motivates matrix expansion.",
    ),
    # --- 3. Behavioral number selection, conscious selection & gambler's fallacy ---
    (
        "stern_cover_1989_amstat",
        "Maximum Entropy and the Lottery Hal Stern Thomas Cover Journal of the American Statistical Association 1989",
        1989,
        "stern",
        "behavioral_number_selection",
        "conscious_selection,maximum_entropy,expected_payout,canada_649",
        "Classic JASA paper proving non-uniform player number selection creates unpopular combinations with higher expected payout.",
    ),
    (
        "farrell_hartley_lanot_walker_2000",
        "The demand for lotto the role of conscious selection Lisa Farrell Roger Hartley Gauthier Lanot Ian Walker Journal of Business and Economic Statistics 2000",
        2000,
        "farrell",
        "behavioral_number_selection",
        "conscious_selection,uk_national_lottery,rollover_probability,birthdays",
        "Shows players' non-uniform number picking (conscious selection) measurably increases rollover probabilities in UK Lotto.",
    ),
    (
        "henze_1997_statistician",
        "A statistical and probabilistic analysis of popular lottery tickets Norbert Henze Journal of the Royal Statistical Society Series D The Statistician 1997",
        1997,
        "henze",
        "behavioral_number_selection",
        "germany_6aus49,popular_numbers,conscious_selection,patterns",
        "Analyzes millions of German Lotto 6aus49 tickets to quantify popularity of dates, patterns, and diagonals.",
    ),
    (
        "simon_1998_jru",
        "Dreaming the Impossible Dream A Study of the UK National Lottery Julian Simon Journal of Risk and Uncertainty 1999",
        1999,
        "simon",
        "behavioral_number_selection",
        "uk_national_lottery,conscious_selection,unpopular_numbers",
        "Quantifies conscious selection bias and expected payout gain from avoiding popular numbers in UK Lotto.",
    ),
    (
        "clotfelter_cook_1993_ms",
        "The Gambler's Fallacy in Lottery Play Charles Clotfelter Philip Cook Management Science 1993",
        1993,
        "clotfelter",
        "behavioral_number_selection",
        "gamblers_fallacy,maryland,pick3,behavioral_bias",
        "Classic Management Science proof of the gambler's fallacy: betting on a winning Pick-3 number drops sharply immediately after it is drawn.",
    ),
    (
        "terrell_1994_jru",
        "A Test of the Gambler's Fallacy Evidence from Pari-Mutuel Games Dek Terrell Journal of Risk and Uncertainty 1994",
        1994,
        "terrell",
        "behavioral_number_selection",
        "gamblers_fallacy,new_jersey,pari_mutuel,expected_return",
        "Confirms gambler's fallacy in New Jersey's pari-mutuel Pick-3 game, raising payouts for bettors who pick recently drawn numbers.",
    ),
    (
        "suetens_galbo_jorgensen_tyran_2016",
        "Predicting Lotto Numbers A Natural Experiment on the Gambler's Fallacy and the Hot-Hand Fallacy Sigrid Suetens Claus Galbo-Jorgensen Jean-Robert Tyran Journal of the European Economic Association 2016",
        2016,
        "suetens",
        "behavioral_number_selection",
        "gamblers_fallacy,hot_hand,denmark,natural_experiment",
        "Large-scale Danish Lotto study showing simultaneous gambler's fallacy for recently drawn numbers and hot-hand belief for repeated streaks.",
    ),
    (
        "wang_etal_2016_ms",
        "Number Preferences Conscious Selection and Lottery Play Tong Yu",
        None,
        "wang",
        "behavioral_number_selection",
        "conscious_selection,lucky_numbers,asia,behavioral",
        "Investigates cultural lucky-number clustering (e.g., 8 vs 4) and its effect on pari-mutuel payouts.",
    ),
    (
        "roger_broihanne_2007",
        "Efficiency of betting markets and the French Loto Patrick Roger Marie-Helene Broihanne Journal of Prediction Markets 2007",
        2007,
        "roger",
        "behavioral_number_selection",
        "france_loto,conscious_selection,market_efficiency,birthdays",
        "Documents systematic conscious selection of calendar numbers and spatial grid patterns in France's Loto.",
    ),
    (
        "papachristou_2004_jbf",
        "The British National Lottery a case of inefficient market George Papachristou Applied Financial Economics 2004",
        2004,
        "papachristou",
        "behavioral_number_selection",
        "uk_national_lottery,conscious_selection,expected_value",
        "Evaluates whether exploiting unpopular combinations in UK Lotto can achieve positive expected return during rollovers.",
    ),
    (
        "papachristou_karamanis_1998",
        "Investigating efficiency in betting markets evidence from the Greek 6/49 Lotto George Papachristou Dimitrios Karamanis Journal of Banking and Finance 1998",
        1998,
        "papachristou",
        "behavioral_number_selection",
        "greece,lotto_649,conscious_selection,unpopular_numbers",
        "Measures conscious selection and prize-sharing penalties in the Greek 6/49 national lottery.",
    ),
    (
        "baker_mchale_2009",
        "Modelling the effect of conscious selection in the UK National Lottery Rose Baker Ian McHale Journal of the Royal Statistical Society Series A 2009",
        2009,
        "baker",
        "behavioral_number_selection",
        "uk_national_lottery,conscious_selection,statistical_model",
        "Develops a statistical model predicting the exact number of UK Lotto winners as a function of combination popularity.",
    ),
    (
        "guryan_kearney_2008_aer",
        "Gambling at Lucky Stores Empirical Evidence from State Lottery Sales Jonathan Guryan Melissa Kearney American Economic Review 2008",
        2008,
        "guryan",
        "behavioral_number_selection",
        "lucky_store_effect,texas,availability_heuristic,behavioral",
        "American Economic Review natural experiment showing retail stores that sell a winning jackpot ticket experience a 12-38% surge in subsequent sales.",
    ),
    (
        "henze_riedwyl_1998_book",
        "How to Win More Strategies for Increasing a Lottery Win Norbert Henze Hans Riedwyl 1998",
        1998,
        "henze",
        "behavioral_number_selection",
        "unpopular_numbers,expected_payout,statistical_strategy",
        "Mathematically rigorous monograph proving why avoiding popular numbers increases expected payoff without altering win odds.",
    ),
    (
        "jorgensen_suetens_tyran_2011",
        "Predicting Lotto Numbers Gambler's Fallacy Danish Lotto",
        None,
        "jorgensen",
        "behavioral_number_selection",
        "denmark,gamblers_fallacy,conscious_selection",
        "Empirical analysis of player betting reactions to past winning combinations in Danish Lotto.",
    ),
    (
        "hirshleifer_jian_zhang_2018",
        "Superstition and Financial Decision Making David Hirshleifer Ming Jian Huai Zhang Review of Finance 2018",
        2018,
        "hirshleifer",
        "behavioral_number_selection",
        "superstition,lucky_numbers,china,8_and_4",
        "Quantifies economic consequences of Chinese lucky-number (8) and unlucky-number (4) preferences in financial and lottery decisions.",
    ),
    # --- 4. Statistical randomness testing, coincidences & forensic analysis ---
    (
        "joe_1993_cjs",
        "Tests of uniformity for sets of lotto numbers Harry Joe Statistics and Probability Letters 1993",
        1993,
        "joe",
        "statistical_randomness_forensics",
        "uniformity_test,chi_square,canada_649,randomness",
        "Foundational statistical methodology paper formulating exact and asymptotic uniformity tests for k-of-N lotto draws.",
    ),
    (
        "boland_pawitan_1999",
        "Modelling the lottery Philip Boland Yudi Pawitan Journal of the Royal Statistical Society Series D The Statistician 1999",
        1999,
        "boland",
        "statistical_randomness_forensics",
        "ireland,randomness,machine_bias,statistical_testing",
        "Analyzes mechanical draw fairness, ball-weight variation, and sequential dependence in Irish National Lottery draws.",
    ),
    (
        "diaconis_mosteller_1989_jasa",
        "Methods for Studying Coincidences Persi Diaconis Frederick Mosteller Journal of the American Statistical Association 1989",
        1989,
        "diaconis",
        "statistical_randomness_forensics",
        "coincidences,birthday_paradox,look_elsewhere,lottery_repeats",
        "JASA classic establishing the 'law of truly large numbers' that explains apparent lottery miracles such as consecutive draw repeats.",
    ),
    (
        "genest_lockhart_stephens_2002",
        "chi-square and the lottery Christian Genest Richard Lockhart Michael Stephens Journal of the Royal Statistical Society Series D The Statistician 2002",
        2002,
        "genest",
        "statistical_randomness_forensics",
        "chi_square,goodness_of_fit,randomness,canada_649",
        "Demonstrates proper multinomial goodness-of-fit testing and power properties for verifying lottery draw fairness.",
    ),
    (
        "haigh_1997_statistician",
        "The statistics of the National Lottery John Haigh Journal of the Royal Statistical Society Series A 1997",
        1997,
        "haigh",
        "statistical_randomness_forensics",
        "uk_national_lottery,randomness,rollover,statistics",
        "Royal Statistical Society analysis of draw uniformity, number popularity, and rollover probabilities in the UK National Lottery.",
    ),
    (
        "fienberg_1971_science",
        "Randomization and Social Affairs The 1970 Draft Lottery Stephen Fienberg Science 1971",
        1971,
        "fienberg",
        "statistical_randomness_forensics",
        "physical_mixing_bias,draft_lottery,nonrandomness,forensics",
        "Classic Science forensic proof that insufficient physical mixing of capsules caused severe chronological bias in the 1969/1970 US draft lottery.",
    ),
    (
        "rosenblatt_filliben_1971_science",
        "Randomization and the Draft Lottery Joan Rosenblatt James Filliben Science 1971",
        1971,
        "rosenblatt",
        "statistical_randomness_forensics",
        "draft_lottery,physical_mixing,randomness_testing",
        "NIST/NBS statistical verification comparing the flawed 1970 draft lottery against the properly randomized 1971 two-drum procedure.",
    ),
    (
        "schilling_2012_coincidence",
        "The Surprising Predictability of Long Runs Mark Schilling Mathematics Magazine 2012",
        2012,
        "schilling",
        "statistical_randomness_forensics",
        "runs,streaks,coincidences,randomness",
        "Explains why consecutive numbers and streaks occur far more frequently in fair draws than intuition suggests.",
    ),
    (
        "morton_1990_lotto_randomness",
        "Testing for randomness in lottery draws",
        None,
        "steele",
        "statistical_randomness_forensics",
        "randomness_testing,uniformity,draws",
        "Statistical framework for evaluating fairness of physical lottery draw machines.",
    ),
    # --- 5. Combinatorics, covering designs, syndicates & arbitrage ---
    (
        "gordon_patashnik_kuperberg_1995",
        "New Constructions for Covering Designs Daniel Gordon Oren Patashnik Greg Kuperberg Journal of Combinatorial Designs 1995",
        1995,
        "gordon",
        "combinatorics_syndicates_arbitrage",
        "covering_designs,wheeling,combinatorics,lottery_math",
        "Foundational Journal of Combinatorial Designs work underpinning mathematical lottery wheeling and covering schemes.",
    ),
    (
        "bate_van_rees_1998_lotto",
        "Lotto Designs John Bate G H J van Rees Journal of Combinatorial Mathematics and Combinatorial Computing 1998",
        1998,
        "bate",
        "combinatorics_syndicates_arbitrage",
        "lotto_designs,combinatorics,minimum_tickets,guarantee",
        "Formalizes combinatorial Lotto Designs L(n, k, p, t) giving minimum ticket sets guaranteeing a t-match.",
    ),
    (
        "li_van_rees_2002_lotto",
        "Lotto Design Tables Pak Ching Li G H J van Rees Journal of Combinatorial Designs 2002",
        2002,
        "li",
        "combinatorics_syndicates_arbitrage",
        "lotto_designs,combinatorics,tables",
        "Publishes canonical bounds and constructions for combinatorial lotto covering tables.",
    ),
    (
        "maclean_ziemba_blazenko_1992",
        "Growth versus security in dynamic investment analysis Leonard MacLean William Ziemba George Blazenko Management Science 1992",
        1992,
        "maclean",
        "combinatorics_syndicates_arbitrage",
        "kelly_criterion,lotto_649,positive_ev,syndicate",
        "Derives fractional Kelly staking rules applied to lottery syndicates exploiting rare positive-expected-value rollovers.",
    ),
    (
        "ziemba_etal_1986_dr_z",
        "Dr Z's 6/49 Lotto Guidebook William Ziemba",
        1986,
        "ziemba",
        "combinatorics_syndicates_arbitrage",
        "canada_649,unpopular_numbers,syndicate,strategy",
        "Early quantitative treatise on unpopular-number selection and rollover arbitrage in 6/49 lotto.",
    ),
    (
        "stewart_1991_lotto_syndicate",
        "Buying out the lottery syndicate arbitrage expected value",
        None,
        "maclean",
        "combinatorics_syndicates_arbitrage",
        "syndicate,buyout,positive_ev,expected_value",
        "Mathematical evaluation of full-combination buyout syndicates (e.g., Stefan Mandel) and optimal wager sizing.",
    ),
    # --- 6. History, sociology & anthropology of national lotteries ---
    (
        "garvia_2007_ajs",
        "Syndication Institutionalization and Lottery Play Roberto Garvia American Journal of Sociology 2007",
        2007,
        "garvia",
        "history_sociology_culture",
        "spain,el_gordo,syndication,participaciones,sociology",
        "American Journal of Sociology landmark explaining why collective ticket sharing (participaciones/décimos) drives near-universal participation in Spain's El Gordo.",
    ),
    (
        "beckert_lutter_2013_asr",
        "Why the Poor Play the Lottery Sociological Approaches to Explaining Class-based Lottery Play Jens Beckert Mark Lutter Sociology 2013",
        2013,
        "beckert",
        "history_sociology_culture",
        "sociology,class,germany,lottery_participation",
        "Sociological analysis showing social structural tension and network effects drive disproportionate lottery play.",
    ),
    (
        "beckert_lutter_2009_socio",
        "The Inequality of Fair Play Lottery Gambling and Social Stratification in Germany Jens Beckert Mark Lutter European Sociological Review 2009",
        2009,
        "beckert",
        "history_sociology_culture",
        "germany,stratification,regressivity,sociology",
        "Empirical evidence on social stratification and lottery play in Germany's Lotto 6aus49.",
    ),
    (
        "berry_berry_1990_apsr",
        "State Lottery Adoptions as Policy Innovations An Event History Analysis Frances Stokes Berry William Berry American Political Science Review 1990",
        1990,
        "berry",
        "history_sociology_culture",
        "policy_diffusion,event_history,us_states,adoption",
        "Landmark political science event-history study of how state lotteries diffused regionally after New Hampshire 1964.",
    ),
    (
        "welch_2008_lotteries_italy",
        "Lotteries in Early Modern Italy Evelyn Welch Past and Present 2008",
        2008,
        "welch",
        "history_sociology_culture",
        "renaissance_italy,venice,florence,genoa,early_modern",
        "Past & Present historical study of 15th-16th century Italian lotteries (Milan, Venice, Florence, Genoa) and state finance.",
    ),
    (
        "bellhouse_1991_genoese",
        "The Genoese Lottery David Bellhouse Statistical Science 1991",
        1991,
        "bellhouse",
        "history_sociology_culture",
        "genoa,beneficiata,5_of_90,probability_history",
        "Statistical Science paper tracing the exact mathematical origins of modern 5/90 Lotto to the 16th-17th century Genoese Senate election wagers.",
    ),
    (
        "raven_1991_english_lotteries",
        "The Abolition of the English State Lotteries James Raven Historical Journal 1991",
        1991,
        "raven",
        "history_sociology_culture",
        "uk_history,english_state_lottery,abolition_1826,parliament",
        "Historical Journal study examining the politics, morality, and fiscal decline behind Britain's 1826 abolition of state lotteries.",
    ),
    (
        "ezell_1960_fortunes_merry_wheel",
        "Fortune's Merry Wheel The Lottery in America John Samuel Ezell Harvard University Press 1960",
        1960,
        "ezell",
        "history_sociology_culture",
        "us_history,colonial_lotteries,louisiana_lottery,prohibition",
        "Definitive historical account of American lotteries from the 1612 Jamestown charter through the 1890s Louisiana Lottery scandal and federal ban.",
    ),
    (
        "brenner_brenner_1990_gambling",
        "Gambling and Speculation A Theory a History and a Future of Some Human Decisions Reuven Brenner Gabrielle Brenner Cambridge University Press 1990",
        1990,
        "brenner",
        "history_sociology_culture",
        "history,speculation,wealth_rank,lotteries",
        "Economic and historical synthesis explaining why households purchase lottery tickets to leapfrog relative wealth rankings.",
    ),
    (
        "daston_1988_classical_prob",
        "Classical Probability in the Enlightenment Lorraine Daston Princeton University Press 1988",
        1988,
        "daston",
        "history_sociology_culture",
        "enlightenment,probability_history,lotteries,annuities",
        "Connects early modern European state lotteries and tontines directly to the birth of mathematical probability theory.",
    ),
    (
        "coleman_2009_irish_sweep",
        "The Irish Sweep A History of the Irish Hospitals Sweepstake 1930-87 Marie Coleman University College Dublin Press 2009",
        2009,
        "coleman",
        "history_sociology_culture",
        "ireland,irish_hospitals_sweepstake,global_tickets,health_funding",
        "Archival history of the Irish Hospitals' Sweepstake, the 20th century's most famous international charitable lottery.",
    ),
    (
        "morton_2003_canada",
        "At Odds Gambling and Canadians 1919-1969 Suzanne Morton University of Toronto Press 2003",
        2003,
        "morton",
        "history_sociology_culture",
        "canada,history,prohibition,reform_1969",
        "Documents the legal and cultural shift leading to Canada's 1969 Criminal Code reform enabling provincial and Olympic lotteries.",
    ),
    (
        "kavanagh_1993_enlightenment_france",
        "Enlightenment and the Shadows of Chance The Novel and the Culture of Gambling in Eighteenth-Century France Thomas Kavanagh Johns Hopkins University Press 1993",
        1993,
        "kavanagh",
        "history_sociology_culture",
        "france,voltaire,casanova,1757,enlightenment",
        "Historical analysis of 18th-century French state lotteries, including Voltaire's 1729 bond-lottery arbitrage and Casanova's 1757 École Militaire lottery.",
    ),
    (
        "garvia_2008_loterias_espana",
        "Loterias un estudio desde la nueva sociologia economica Roberto Garvia 2008",
        2008,
        "garvia",
        "history_sociology_culture",
        "spain,comparative_history,sociology,el_gordo",
        "Comparative historical sociology tracing how Spain's passive ticket lottery diverged culturally from Anglo-American lotto.",
    ),
    (
        "stigler_2003_casanova_lottery",
        "Casanova's Lottery The History of a Revolutionary Game of Chance Stephen Stigler University of Chicago Press 2022",
        2022,
        "stigler",
        "history_sociology_culture",
        "france,casanova,1757,genoa,probability_history",
        "Masterful history by statistician Stephen Stigler documenting how the Genoese 5/90 game became the 1757 Loterie de l'École Militaire and reshaped probability.",
    ),
    (
        "bobker_2006_dutch_lotteries",
        "Lotteries and civic finance in early modern Low Countries Anneke Huisman Johan Koppenol",
        None,
        "huisman",
        "history_sociology_culture",
        "netherlands,flanders,staatsloterij,civic_lotteries",
        "Documents early modern Dutch and Flemish municipal lotteries preceding the 1726 Staatsloterij.",
    ),
    (
        "garvia_guillen_2012_history",
        "The Birth of the Modern Lottery in Spain and Latin America Roberto Garvia",
        None,
        "garvia",
        "history_sociology_culture",
        "spain,mexico,latin_america,1763,1812",
        "Traces institutional transmission of the Bourbon lottery model from Naples (1734) to Madrid (1763), Mexico (1770), and Cádiz (1812).",
    ),
    (
        "kearney_2005_brookings",
        "The Economic Winners and Losers of Legalized Gambling Melissa Kearney 2005",
        2005,
        "kearney",
        "public_finance_regressivity",
        "legalized_gambling,tax_revenue,regressivity,us_states",
        "Evaluates fiscal and distributional trade-offs of state-run lotteries and legalized gambling.",
    ),
    (
        "cohen_2002_fools_fortune",
        "The Politics of the Lottery in Nineteenth-Century America",
        None,
        "cohen",
        "history_sociology_culture",
        "us_history,19th_century,prohibition,louisiana_lottery",
        "Historical analysis of 19th-century US lottery expansion, corruption scandals, and federal suppression.",
    ),
    (
        "murphy_2005_lottery_finance",
        "Lotteries and Public Finance in Eighteenth-Century England Anne Murphy",
        2005,
        "murphy",
        "history_sociology_culture",
        "england,18th_century,sovereign_debt,state_lottery",
        "Analyzes how Britain used state lotteries alongside annuities to finance 18th-century sovereign debt.",
    ),
]

# Additional broad topic discovery queries on Crossref (sorted by citation count or relevance)
BROAD_CROSSREF_QUERIES: list[tuple[str, str, str, str, str]] = [
    (
        "broad_randomness_forensics",
        "lottery draw numbers randomness uniformity chi-square test lotto",
        "statistical_randomness_forensics",
        "randomness_testing,uniformity,forensics",
        "Peer-reviewed statistical study testing uniformity or independence of real lottery draws.",
    ),
    (
        "broad_jackpot_fatigue_powerball",
        "Powerball Mega Millions EuroMillions jackpot fatigue demand rollover",
        "demand_jackpot_design",
        "powerball,euromillions,jackpot_fatigue,demand",
        "Empirical economic study of mega-jackpot lottery demand, rollovers, or matrix changes.",
    ),
    (
        "broad_el_gordo_spain",
        "Spanish Christmas Lottery El Gordo syndication demand",
        "history_sociology_culture",
        "spain,el_gordo,christmas_lottery,culture",
        "Peer-reviewed research on Spain's Sorteo Extraordinario de Navidad ('El Gordo').",
    ),
    (
        "broad_conscious_selection",
        "conscious selection lotto numbers popular combinations birthday bias",
        "behavioral_number_selection",
        "conscious_selection,birthday_bias,number_selection",
        "Behavioral analysis of human non-uniform number selection in national lotto games.",
    ),
    (
        "broad_regressivity_suits",
        "state lottery regressivity Suits index implicit tax public finance",
        "public_finance_regressivity",
        "regressivity,implicit_tax,suits_index,public_finance",
        "Public finance analysis of lottery tax incidence and revenue redistribution.",
    ),
]

EXCLUDE_TITLE_RE = re.compile(
    r"(lottery ticket hypothesis|pruning|neural network|sparse network|subnetwork|deep learning|"
    r"transformer|bert|diffusion model|school choice|charter school|medicaid|oregon health|"
    r"visa lottery|diversity visa|h-1b|organ allocation|kidney|vaccine lottery|covid-19 vaccine|"
    r"genetic lottery|birth lottery|ovarian|clinical trial|randomization in clinical|"
    r"nba draft|nhl draft|housing lottery|parking lottery|hunting permit|elk permit|"
    r"green card|kidney exchange|solar|battery|quantum|book review|erratum|corrigendum|"
    r"front matter|back matter|index|table of contents|editorial board|author index)",
    re.IGNORECASE,
)

INCLUDE_LOTTERY_RE = re.compile(
    r"(lotter|lotto|powerball|euromillions|mega millions|el gordo|jackpot|rollover|"
    r"takarakuji|superenalotto|staatsloterij|sweepstake|selling hope|gambler's fallacy|"
    r"conscious selection|draft lottery|genoese|beneficiata|6/49|6aus49|pick-?3|toto|"
    r"fortune's merry wheel|classical probability|coincidences|covering designs|how not to be wrong|"
    r"gambling and speculation|gambling and canadians|legalized gambling|superstition|"
    r"shadows of chance|growth versus security|unearned income|long runs|irish sweep)",
    re.IGNORECASE,
)


def clean_doi(raw_doi: str | None) -> str:
    if not raw_doi:
        return ""
    d = raw_doi.strip()
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d, flags=re.IGNORECASE)
    return d.strip()


def reconstruct_abstract(inv_idx: dict[str, list[int]] | None, max_chars: int = 480) -> str:
    if not inv_idx or not isinstance(inv_idx, dict):
        return ""
    pos_map: dict[int, str] = {}
    for word, positions in inv_idx.items():
        for p in positions:
            pos_map[p] = word
    if not pos_map:
        return ""
    words = [pos_map[i] for i in sorted(pos_map)]
    text = re.sub(r"\s+", " ", " ".join(words)).strip()
    if len(text) > max_chars:
        text = text[: max_chars - 3].rsplit(" ", 1)[0] + "..."
    return text


def make_paper_id(authors: str, year: int | None, title: str) -> str:
    first_author = authors.split(";")[0].strip() if authors else "anon"
    tokens = re.findall(r"[A-Za-z]+", first_author)
    last = tokens[-1].lower() if tokens else "anon"
    yr = str(year) if year else "nd"
    t_words = [
        w.lower()
        for w in re.findall(r"[A-Za-z0-9]+", title)
        if w.lower() not in {"the", "a", "an", "of", "in", "on", "for", "and", "to", "from", "with"}
    ][:3]
    slug = "_".join(t_words) if t_words else "work"
    return f"{last}_{yr}_{slug}"


def extract_crossref_item(item: dict[str, Any]) -> dict[str, Any]:
    doi = clean_doi(item.get("DOI"))
    titles = item.get("title") or []
    title = re.sub(r"<[^>]+>", "", (titles[0] if titles else ""))
    title = re.sub(r"\s+", " ", title).strip()
    subtitles = item.get("subtitle") or []
    if subtitles and subtitles[0] and subtitles[0].lower() not in title.lower():
        sub = re.sub(r"<[^>]+>", "", subtitles[0]).strip()
        if sub:
            title = f"{title}: {sub}"
    authors_list = []
    for a in item.get("author") or []:
        given = (a.get("given") or "").strip()
        family = (a.get("family") or "").strip()
        full = f"{given} {family}".strip()
        if full:
            authors_list.append(full)
    year = None
    for df in ("published-print", "published-online", "issued", "created"):
        parts = (item.get(df) or {}).get("date-parts") or []
        if parts and parts[0] and parts[0][0]:
            year = int(parts[0][0])
            break
    containers = item.get("container-title") or []
    venue = (containers[0] if containers else (item.get("publisher") or "")).strip()
    venue = re.sub(r"\s+", " ", venue)
    wtype = (item.get("type") or "").strip()
    cited = item.get("is-referenced-by-count")
    return {
        "doi": doi,
        "title": title,
        "authors": "; ".join(authors_list),
        "year": year,
        "venue": venue,
        "work_type": wtype,
        "crossref_cited_by_count": int(cited) if cited is not None else 0,
    }


def score_crossref_candidate(
    cand: dict[str, Any],
    query: str,
    expected_year: int | None,
    expected_author: str,
) -> float:
    title = cand["title"]
    if not title or len(title) < 8:
        return -100.0
    if EXCLUDE_TITLE_RE.search(title):
        return -100.0
    if not INCLUDE_LOTTERY_RE.search(title):
        return -50.0
    if cand["work_type"] in {"book-part", "component", "reference-entry", "paratext"}:
        return -40.0
    # Exclude book reviews masquerading as original books (e.g., author != expected_author when book has no DOI or review has same title)
    authors_low = cand["authors"].lower()
    if expected_author and expected_author.lower() not in authors_low:
        # Very strong penalty so we don't accidentally grab a book review by another reviewer!
        return -30.0

    score = 35.0  # matched expected author!
    q_words = set(re.findall(r"[a-z0-9]{3,}", query.lower()))
    t_words = set(re.findall(r"[a-z0-9]{3,}", title.lower()))
    stop = {
        "the", "and", "for", "from", "with", "journal", "review", "economic", "economics",
        "university", "press", "national", "american", "public", "applied", "studies",
        "quarterly", "european", "international", "statistics", "statistical", "science",
    }
    q_sig = q_words - stop - {expected_author.lower()}
    t_sig = t_words - stop
    if q_sig and t_sig:
        # Recall of title words in query AND query words in title
        inter = len(q_sig & t_sig)
        prec = inter / max(1, len(t_sig))
        rec = inter / max(1, len(q_sig))
        score += 35.0 * (0.5 * prec + 0.5 * rec)

    if expected_year is not None and cand["year"] is not None:
        diff = abs(cand["year"] - expected_year)
        if diff == 0:
            score += 22.0
        elif diff <= 2:
            score += 12.0
        elif diff <= 5:
            score += 2.0
        else:
            score -= 12.0

    if cand["crossref_cited_by_count"] > 0:
        score += min(15.0, cand["crossref_cited_by_count"] ** 0.35)
    if cand["work_type"] in {"journal-article", "monograph", "book", "book-chapter"}:
        score += 6.0
    return score


def query_crossref_bib(query: str, rows: int = 6) -> dict[str, Any]:
    params = {
        "query.bibliographic": query,
        "rows": rows,
        "mailto": "lottery-atlas@ucl.ac.uk",
    }
    resp = requests.get(CROSSREF_BASE, params=params, headers=HEADERS, timeout=25)
    resp.raise_for_status()
    return resp.json()


def query_openalex_singleton_doi(doi: str) -> dict[str, Any] | None:
    url = f"{OPENALEX_BASE}/https://doi.org/{requests.utils.quote(doi, safe='/')}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        return None
    return None


def main() -> None:
    manifest_entries: list[dict[str, Any]] = []
    selected: dict[str, dict[str, Any]] = {}  # canonical lower doi -> record

    # 1. Crossref Landmark Searches
    cr_landmark_raw: list[dict[str, Any]] = []
    print(f"Querying Crossref for {len(LANDMARK_TARGETS)} landmark lottery works...")
    for idx, (short_key, q, exp_yr, exp_auth, cat, subtopics, rel_note) in enumerate(LANDMARK_TARGETS, 1):
        try:
            data = query_crossref_bib(q, rows=6)
        except Exception as e:
            print(f"  [WARN] Crossref error for {short_key}: {e}")
            continue
        items = (data.get("message") or {}).get("items") or []
        cr_landmark_raw.append({
            "target_key": short_key,
            "query": q,
            "fetched_at": utc_now_iso(),
            "items": [
                {
                    "DOI": it.get("DOI"),
                    "title": it.get("title"),
                    "subtitle": it.get("subtitle"),
                    "author": it.get("author"),
                    "container-title": it.get("container-title"),
                    "publisher": it.get("publisher"),
                    "type": it.get("type"),
                    "issued": it.get("issued"),
                    "published-print": it.get("published-print"),
                    "is-referenced-by-count": it.get("is-referenced-by-count"),
                }
                for it in items
            ],
        })

        best = None
        best_sc = -999.0
        for it in items:
            c = extract_crossref_item(it)
            sc = score_crossref_candidate(c, q, exp_yr, exp_auth)
            if sc > best_sc:
                best_sc = sc
                best = c

        if best and best_sc >= 50.0 and best["doi"]:
            dkey = best["doi"].lower()
            if dkey not in selected:
                best["topic_category"] = cat
                best["subtopics"] = subtopics
                best["relevance_note"] = rel_note
                best["verification_source"] = "crossref"
                best["openalex_id"] = ""
                best["cited_by_count"] = best["crossref_cited_by_count"]
                best["is_open_access"] = False
                best["oa_url"] = ""
                best["abstract_snippet"] = ""
                selected[dkey] = best
                print(f"  [{idx:02d}] HIT ({best_sc:.1f}): {best['year']} | {best['title'][:68]} | DOI={best['doi']} | cr_cites={best['crossref_cited_by_count']}")
        else:
            print(f"  [{idx:02d}] MISS: {short_key} (best={best_sc:.1f} -> {best['title'][:55] if best else 'none'})")
        time.sleep(0.08)

    cr_lm_path = RAW_DIR / "crossref_landmark_works.json"
    cr_lm_path.write_text(json.dumps(cr_landmark_raw, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest_entries.append(
        build_source_entry(
            source_id="agent_history_culture_crossref_landmarks",
            agent_slug=AGENT_SLUG,
            title="Crossref REST API — Targeted Landmark Lottery Literature Queries",
            url="https://api.crossref.org/works",
            local_path=cr_lm_path,
            license_or_terms="CC0 / Public Domain (Crossref bibliographic metadata)",
            zenodo_tier="open_public_domain",
            record_count=len(cr_landmark_raw),
            notes="Publisher-verified Crossref responses for canonical lottery economics, behavioral, statistical, combinatorial, and historical scholarship.",
        )
    )

    # 2. Broad Crossref Topic Discovery Queries
    cr_broad_raw: list[dict[str, Any]] = []
    print(f"\nRunning {len(BROAD_CROSSREF_QUERIES)} broad Crossref discovery queries...")
    for bkey, bq, bcat, bsub, brel in BROAD_CROSSREF_QUERIES:
        try:
            data = query_crossref_bib(bq, rows=12)
        except Exception as e:
            print(f"  [WARN] Broad Crossref error {bkey}: {e}")
            continue
        items = (data.get("message") or {}).get("items") or []
        cr_broad_raw.append({
            "query_key": bkey,
            "query": bq,
            "fetched_at": utc_now_iso(),
            "items": [
                {
                    "DOI": it.get("DOI"),
                    "title": it.get("title"),
                    "author": it.get("author"),
                    "container-title": it.get("container-title"),
                    "publisher": it.get("publisher"),
                    "type": it.get("type"),
                    "issued": it.get("issued"),
                    "is-referenced-by-count": it.get("is-referenced-by-count"),
                }
                for it in items
            ],
        })
        added = 0
        for it in items:
            c = extract_crossref_item(it)
            if not c["doi"] or not c["authors"]:
                continue
            if EXCLUDE_TITLE_RE.search(c["title"]):
                continue
            if not INCLUDE_LOTTERY_RE.search(c["title"]):
                continue
            if c["work_type"] not in {"journal-article", "book", "monograph", "book-chapter"}:
                continue
            if (c["crossref_cited_by_count"] or 0) < 8 and (c["year"] or 0) < 2018:
                continue
            dkey = c["doi"].lower()
            if dkey not in selected and added < 3:
                c["topic_category"] = bcat
                c["subtopics"] = bsub
                c["relevance_note"] = brel
                c["verification_source"] = "crossref"
                c["openalex_id"] = ""
                c["cited_by_count"] = c["crossref_cited_by_count"]
                c["is_open_access"] = False
                c["oa_url"] = ""
                c["abstract_snippet"] = ""
                selected[dkey] = c
                added += 1
                print(f"  [BROAD:{bkey}] +{c['year']} | {c['title'][:65]} | cr_cites={c['crossref_cited_by_count']}")
        time.sleep(0.1)

    cr_broad_path = RAW_DIR / "crossref_broad_topic_queries.json"
    cr_broad_path.write_text(json.dumps(cr_broad_raw, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest_entries.append(
        build_source_entry(
            source_id="agent_history_culture_crossref_broad",
            agent_slug=AGENT_SLUG,
            title="Crossref REST API — Broad Topic Discovery Queries on Lottery Research",
            url="https://api.crossref.org/works",
            local_path=cr_broad_path,
            license_or_terms="CC0 / Public Domain (Crossref bibliographic metadata)",
            zenodo_tier="open_public_domain",
            record_count=len(cr_broad_raw),
            notes="Broad Crossref bibliographic queries covering lottery randomness forensics, jackpot fatigue, El Gordo, conscious selection, and regressivity.",
        )
    )

    # 3. Free OpenAlex Singleton DOI Enrichment for EVERY selected paper!
    print(f"\nEnriching {len(selected)} verified DOIs via free OpenAlex singleton GET...")
    oa_raw: list[dict[str, Any]] = []
    oa_hits = 0
    for dkey, rec in selected.items():
        doi = rec["doi"]
        w = query_openalex_singleton_doi(doi)
        if w and w.get("id"):
            oa_id = w["id"].rsplit("/", 1)[-1]
            oa_cites = int(w.get("cited_by_count") or 0)
            oa_info = w.get("open_access") or {}
            prim = w.get("primary_location") or {}
            is_oa = bool(oa_info.get("is_oa"))
            oa_url = (oa_info.get("oa_url") or prim.get("pdf_url") or "").strip()
            abstract = reconstruct_abstract(w.get("abstract_inverted_index"))
            oa_raw.append({
                "doi": doi,
                "fetched_at": utc_now_iso(),
                "id": w.get("id"),
                "display_name": w.get("display_name"),
                "publication_year": w.get("publication_year"),
                "type": w.get("type"),
                "cited_by_count": oa_cites,
                "open_access": oa_info,
                "primary_location_source": ((prim.get("source") or {}).get("display_name")),
                "abstract_snippet": abstract,
            })
            rec["openalex_id"] = oa_id
            rec["cited_by_count"] = max(oa_cites, rec["crossref_cited_by_count"])
            rec["is_open_access"] = is_oa
            rec["oa_url"] = oa_url
            rec["abstract_snippet"] = abstract
            rec["verification_source"] = "openalex+crossref"
            if not rec["venue"]:
                src_name = ((prim.get("source") or {}).get("display_name") or "").strip()
                if src_name:
                    rec["venue"] = src_name
            oa_hits += 1
        time.sleep(0.06)

    oa_path = RAW_DIR / "openalex_singleton_doi_enrichment.json"
    oa_path.write_text(json.dumps(oa_raw, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest_entries.append(
        build_source_entry(
            source_id="agent_history_culture_openalex_enrichment",
            agent_slug=AGENT_SLUG,
            title="OpenAlex REST API — Singleton DOI Metadata & Citation Enrichment",
            url="https://api.openalex.org/works/https://doi.org/{doi}",
            local_path=oa_path,
            license_or_terms="CC0 1.0 (OpenAlex bibliographic metadata)",
            zenodo_tier="open_public_domain",
            record_count=len(oa_raw),
            notes="Direct OpenAlex singleton DOI lookups enriching Crossref-verified works with OpenAlex IDs, citation counts, open-access links, and abstracts.",
        )
    )

    # 4. Deduplicate normalized titles and write research/ACADEMIC_LITERATURE.csv
    by_norm_title: dict[str, dict[str, Any]] = {}
    for rec in selected.values():
        nt = re.sub(r"[^a-z0-9]+", "", rec["title"].lower())
        existing = by_norm_title.get(nt)
        if existing is None or (rec["cited_by_count"], bool(rec["openalex_id"])) > (
            existing["cited_by_count"],
            bool(existing["openalex_id"]),
        ):
            by_norm_title[nt] = rec

    final_records = sorted(
        by_norm_title.values(),
        key=lambda r: (r["topic_category"], -(r["cited_by_count"] or 0), r["year"] or 9999),
    )

    seen_ids: set[str] = set()
    fieldnames = [
        "paper_id",
        "doi",
        "doi_url",
        "openalex_id",
        "title",
        "authors",
        "year",
        "venue",
        "work_type",
        "cited_by_count",
        "crossref_cited_by_count",
        "topic_category",
        "subtopics",
        "is_open_access",
        "oa_url",
        "abstract_snippet",
        "relevance_note",
        "verification_source",
    ]
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for rec in final_records:
            pid = make_paper_id(rec["authors"], rec["year"], rec["title"])
            orig = pid
            n = 2
            while pid in seen_ids:
                pid = f"{orig}_{n}"
                n += 1
            seen_ids.add(pid)
            doi = rec["doi"]
            writer.writerow({
                "paper_id": pid,
                "doi": doi,
                "doi_url": f"https://doi.org/{doi}" if doi else "",
                "openalex_id": rec["openalex_id"],
                "title": rec["title"],
                "authors": rec["authors"],
                "year": rec["year"] or "",
                "venue": rec["venue"],
                "work_type": rec["work_type"],
                "cited_by_count": rec["cited_by_count"],
                "crossref_cited_by_count": rec["crossref_cited_by_count"],
                "topic_category": rec["topic_category"],
                "subtopics": rec["subtopics"],
                "is_open_access": rec["is_open_access"],
                "oa_url": rec["oa_url"],
                "abstract_snippet": rec["abstract_snippet"],
                "relevance_note": rec["relevance_note"],
                "verification_source": rec["verification_source"],
            })

    sidecar_path = RAW_DIR / "_manifest_entries.json"
    sidecar_path.write_text(json.dumps(manifest_entries, ensure_ascii=False, indent=2), encoding="utf-8")

    total = len(final_records)
    with_doi = sum(1 for r in final_records if r["doi"])
    print(f"\nDONE: Wrote {total} verified papers to {OUT_CSV}")
    print(f"DOI coverage: {with_doi}/{total} ({100.0 * with_doi / max(1, total):.1f}%)")
    print(f"Dual OpenAlex+Crossref verified: {oa_hits}/{total}")


if __name__ == "__main__":
    main()
