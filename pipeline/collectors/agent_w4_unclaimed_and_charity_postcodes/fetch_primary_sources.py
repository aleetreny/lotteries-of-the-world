"""Download and archive primary official reports, audited financial statements, press releases,
and reference pages for Lottery Atlas Wave 4-6 (`agent_w4_unclaimed_and_charity_postcodes`).

Every downloaded file is stored in `data/raw/agent_w4_unclaimed_and_charity_postcodes/`
and indexed for 100% SHA-256 verification in `sources_manifest.csv`.
"""

from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w4_unclaimed_and_charity_postcodes"
RAW_DIR = DATA_RAW / AGENT_SLUG
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/pdf,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

SOURCES: list[dict[str, Any]] = [
    # --- OFFICIAL AUDITED FINANCIAL REPORTS & GOVERNMENT PUBLICATIONS (PDFs) ---
    {
        "source_id": "w46_uk_nldf_ar_2023_24",
        "filename": "uk_nldf_annual_report_2023_24.pdf",
        "title": "UK National Lottery Distribution Fund Annual Report and Accounts 2023-24 (DCMS / GOV.UK)",
        "url": "https://assets.publishing.service.gov.uk/media/66a367140808eaf43b50d7aa/Web_accessible_version_-_National_Lottery_Distribution_Fund_annual_report_and_accounts_2023-24.pdf",
        "license_or_terms": "Open Government Licence v3.0 (UK Crown Copyright)",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_nsandi_ar_2024_25",
        "filename": "nsandi_annual_report_2024_25.pdf",
        "title": "UK National Savings and Investments (NS&I) Annual Report and Accounts 2024-25 (Premium Bonds)",
        "url": "https://assets.publishing.service.gov.uk/media/68655a5d3b77477f9da072c6/NSI_Annual_Report_and_Accounts_2024_25_digital_final.pdf",
        "license_or_terms": "Open Government Licence v3.0 (UK Crown Copyright)",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_novamedia_ar_2024",
        "filename": "novamedia_postcode_lottery_group_ar_2024.pdf",
        "title": "Novamedia Holding B.V. (Postcode Lottery Group) Annual Report 2024",
        "url": "https://www.postcodelotterygroup.com/f/226002/x/3a6a8c63a3/annual-report-novamedia-holding-b-v-2024.pdf",
        "license_or_terms": "Corporate Annual Report (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_dpl_jahresbericht_2024",
        "filename": "deutsche_postcode_lotterie_jahresbericht_2024.pdf",
        "title": "Deutsche Postcode Lotterie Jahresbericht 2024",
        "url": "https://a.storyblok.com/f/276879/x/10aa03a6c6/deutsche-postcode-lotterie-jahresbericht-2024-17-07-2025.pdf",
        "license_or_terms": "Official Charity Lottery Annual Report (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_svenska_postkod_ar_2025",
        "filename": "svenska_postkodlotteriet_arsrapport_2025.pdf",
        "title": "Svenska Postkodlotteriet Årsrapport 2025 (with 2021-2025 audited summary)",
        "url": "https://a.storyblok.com/f/291039372695869/x/03a5d568df/postkodlotteriets_arsrapport_2025.pdf",
        "license_or_terms": "Official Charity Lottery Annual Report (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_florida_lottery_acfr_2024",
        "filename": "florida_lottery_acfr_fy2024.pdf",
        "title": "Florida Lottery Annual Comprehensive Financial Report FY 2023-24",
        "url": "https://floridalottery.com/content/dam/flalottery-web/files/annual-reports/2024-annual-comprehensive-financial-report.pdf",
        "license_or_terms": "U.S. State Government Public Record (Florida Statutes Ch. 119)",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_texas_lottery_afr_2024",
        "filename": "texas_lottery_afr_fy2024.pdf",
        "title": "Texas Lottery Commission Audited Annual Financial Report FY 2024",
        "url": "https://www.texaslottery.com/export/sites/lottery/Documents/financial/FY24_Audited_Financial_Report_FINAL.pdf",
        "license_or_terms": "U.S. State Government Public Record (Texas Public Information Act)",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_georgia_lottery_fr_2024",
        "filename": "georgia_lottery_financial_report_fy2024.pdf",
        "title": "Georgia Lottery Corporation Financial Report FY 2024",
        "url": "https://www.galottery.com/content/dam/portal/pdfs/georgia-benefits/georgia-lottery-corporation-2024-financial-report-.pdf",
        "license_or_terms": "U.S. State Public Authority Financial Report (public factual statistics)",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_calottery_acfr_2024",
        "filename": "california_lottery_acfr_fy2024.pdf",
        "title": "California State Lottery Annual Comprehensive Financial Report FY 2023-24",
        "url": "https://static.www.calottery.com/-/media/project/calottery/pws/pdfs/financial-reports-etc/acfr-fy-2023-24-audited-ada-5062025.pdf",
        "license_or_terms": "U.S. State Government Public Record (California Public Records Act)",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_michigan_lottery_acfr_2024",
        "filename": "michigan_lottery_acfr_fy2024.pdf",
        "title": "Michigan Bureau of State Lottery Annual Comprehensive Financial Report FY 2024",
        "url": "https://audgen.michigan.gov/wp-content/uploads/2025/03/2024-Michigan-Lottery-Annual-Comprehensive-Financial-Report-Final.pdf",
        "license_or_terms": "U.S. State Auditor General Public Record",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_ohio_lottery_acfr_2024",
        "filename": "ohio_lottery_acfr_fy2024.pdf",
        "title": "Ohio Lottery Commission Annual Comprehensive Financial Report FY 2024",
        "url": "https://www.ohiolottery.com/getattachment/975ae45f-059d-4154-903a-1e30e7ff4bfd/OLC_Annual_Report_2024_FINAL.pdf?lang=en-US",
        "license_or_terms": "U.S. State Government Public Record",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_ohio_lottery_acfr_2025",
        "filename": "ohio_lottery_acfr_fy2025.pdf",
        "title": "Ohio Lottery Commission Annual Comprehensive Financial Report FY 2025",
        "url": "https://www.ohiolottery.com/getattachment/cd439b4f-eebd-46ba-83db-834ca3684202/OLC_Annual_Report_2025_FINAL_1-0.pdf?lang=en-US",
        "license_or_terms": "U.S. State Government Public Record",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_nc_lottery_pafr_2024",
        "filename": "nc_education_lottery_pafr_fy2024.pdf",
        "title": "North Carolina Education Lottery Popular Annual Financial Report FY 2024",
        "url": "https://nclottery.com/Content/Docs/2024%20PAFR.pdf",
        "license_or_terms": "U.S. State Government Public Record",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_maryland_lottery_fin_2024",
        "filename": "maryland_lottery_commission_fin_dec2024.pdf",
        "title": "Maryland Lottery & Gaming Commission Financial Director Report (December 2024)",
        "url": "https://www.mdgaming.com/wp-content/uploads/2024/12/Financial-Director-December-2024-Commission-Report.pdf",
        "license_or_terms": "U.S. State Government Public Record",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_lottonz_ar_2024",
        "filename": "lotto_nz_annual_report_fy2024.pdf",
        "title": "Lotto New Zealand Integrated Annual Report FY 2023-24",
        "url": "https://assets.mylotto.co.nz/assets/uploads/cec46822-aae6-11ef-b9d5-005056817096.pdf",
        "license_or_terms": "New Zealand Crown Entity Annual Report (public factual statistics)",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_swisslos_ar_2024",
        "filename": "swisslos_geschaeftsbericht_2024.pdf",
        "title": "Swisslos Interkantonale Landeslotterie Geschäftsbericht 2024",
        "url": "https://www.swisslos.ch/media/swisslos/publikationen/pdf/gesch%C3%A4ftsbericht-2024.pdf",
        "license_or_terms": "Official Intercantonal Lottery Annual Report (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_nlc_za_ar_2024",
        "filename": "south_africa_nlc_annual_report_2023_24.pdf",
        "title": "National Lotteries Commission (South Africa) Annual Report 2023/24",
        "url": "https://www.nlcsa.org.za/wp-content/uploads/2025/04/NLC_AR-2024-final110225-Approved-by-Minister.pdf",
        "license_or_terms": "South African Statutory Regulator Annual Report (public record)",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_lotterywest_ar_2024",
        "filename": "lotterywest_annual_report_2023_24.pdf",
        "title": "Lotterywest (Western Australia) Annual Report 2023-24 (Parliament of WA Tabled Paper)",
        "url": "https://www.parliament.wa.gov.au/publications/tabledpapers.nsf/displaypaper/4113096ad2ffa380778ca96048258b960005cb5f/$file/tp+3096+(2024)+lotterywest+annual+report+2023-24.pdf",
        "license_or_terms": "Western Australia Parliament Tabled Paper (CC BY / Public Record)",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_mater_foundation_fs_2025",
        "filename": "mater_foundation_financial_statements_fy2025.pdf",
        "title": "Mater Foundation Limited Signed Financial Statements FY 2024-25 (ACNC)",
        "url": "https://acncpubfilesprodstorage.blob.core.windows.net/public/cdc7f13e-39af-e811-a961-000d3ad24182-89743a9b-3197-43d9-887d-b185964fd345-Financial%20Report-7479fd3e-66fd-f011-8406-002248111f49-Mater_Foundation_Limited_-_Financial_Statements_as_at_30_June_2025_(Signed).pdf",
        "license_or_terms": "Australian Charities and Not-for-profits Commission (ACNC) Public Filing",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_heart_foundation_nz_fs_2025",
        "filename": "heart_foundation_nz_fs_fy2025.pdf",
        "title": "National Heart Foundation of New Zealand Consolidated Financial Statements FY 2024-25",
        "url": "https://assets.heartfoundation.org.nz/documents/marketing/annual-review/heart-foundation-financial-statements-yr-ended-june-2025.pdf",
        "license_or_terms": "Registered Charity Financial Statements (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_pmcf_ar_2024",
        "filename": "princess_margaret_cf_ar_fy2024.pdf",
        "title": "The Princess Margaret Cancer Foundation FY 2024 Annual Report",
        "url": "https://thepmcf.ca/getmedia/2e4467d7-f5f5-4cc7-94f2-ed3bdec279a2/PMCF-Annual_Report_FY24_Websize_Jul12.pdf",
        "license_or_terms": "Canadian Registered Charity Annual Report (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_rsl_qld_2024",
        "filename": "rsl_queensland_2024_congress_report.pdf",
        "title": "RSL Queensland 2024 Annual / State Congress Financial Report (FY2023 Audited Financials)",
        "url": "https://rslqld.org/-/media/rslqld/documents/state-congress-important-documentation/state-congress-2024/2024---statecongressdoc_web.pdf",
        "license_or_terms": "Registered Charity Annual Report (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_aktion_mensch_jb_2024",
        "filename": "aktion_mensch_jahresbericht_2024.pdf",
        "title": "Aktion Mensch Jahresbericht 2024",
        "url": "https://www.aktion-mensch.de/craft-static/craft/assets/downloads_und_materialien/jahresbericht/Aktion-Mensch_Jahresbericht-2024_Leichte-Sprache.pdf",
        "license_or_terms": "Official Charity Lottery Annual Report (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_gluecksspirale_2024",
        "filename": "gluecksspirale_jahresbilanz_2024.pdf",
        "title": "GlücksSpirale Jahresbilanz 2024 (Official DLTB Annual Report)",
        "url": "https://www.gluecksspirale.de/api/download?documentId=w797zferjdxftwc3t1buph1w",
        "license_or_terms": "Official Lottery Press Release / Report (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_danske_spil_ar_2024",
        "filename": "danske_spil_annual_report_2024.pdf",
        "title": "Danske Spil A/S Annual Report 2024 (includes Det Danske Klasselotteri)",
        "url": "https://ds-static.dk/-/media/4e219d5401a1418287fd49f235d3c956.pdf",
        "license_or_terms": "State-Owned Lottery Annual Report (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_st_jude_dream_home_pdf",
        "filename": "st_jude_dream_home_factsheet.pdf",
        "title": "St. Jude Dream Home Giveaway Official Program Fact Sheet",
        "url": "https://www.comfortsite.com/Resources/Partners/66fe743d-aec1-417e-a941-f61ddc5cc6ac/documents/Dream%20Home%20Fact%20Sheet[3].pdf",
        "license_or_terms": "Charity Program Fact Sheet (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    # --- OFFICIAL WEB PAGES, PRESS RELEASES, & VERIFIED PUBLIC REPORTS ---
    {
        "source_id": "w46_paf_2024_news",
        "filename": "paf_annual_results_2024.html",
        "title": "Paf (Ålands Penningautomatförening) 2024 Financial Results & Charity Distribution",
        "url": "https://aboutpaf.com/news/a-strong-year",
        "license_or_terms": "Public Gaming Operator Official Release (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_nsandi_2024_25_pr",
        "filename": "nsandi_annual_report_2024_25_pr.html",
        "title": "NS&I Annual Report & Accounts 2024-25 Official Press Release (Premium Bonds)",
        "url": "https://www.nsandi.com/about-us/press-releases/2025/nsi-annual-report-2025-25-published",
        "license_or_terms": "UK Executive Agency Press Release (OGL / public facts)",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_once_2024_balance",
        "filename": "once_2024_results.html",
        "title": "Grupo Social ONCE 2024 Record Sales, Employment & Social Investment Official Report",
        "url": "https://gruposocialonce.com/ca/w/asisomos/el-grupo-social-once-alcanza-record-historico-en-empleo-ventas-e-inversion-social-c2-a0",
        "license_or_terms": "Official Public-Law Charity Organization Release (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_omaze_uk_about",
        "filename": "omaze_uk_about.html",
        "title": "Omaze UK Official Charity Fundraising Impact Page",
        "url": "https://omaze.co.uk/pages/about-omaze",
        "license_or_terms": "Official Corporate Impact Disclosure (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_health_lottery_uk",
        "filename": "health_lottery_uk_good_causes.html",
        "title": "The Health Lottery UK Official Good Causes Impact Page",
        "url": "https://www.healthlottery.co.uk/good-causes/",
        "license_or_terms": "Official Society Lottery Disclosure (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_grote_clubactie_2024",
        "filename": "grote_clubactie_2024.html",
        "title": "De Grote Clubactie 2024 Official Results (€20.92M Raised)",
        "url": "https://www.clubactie.nl/bedrag-van-ongekend-niveau-2024/",
        "license_or_terms": "Official Charity Lottery Results (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_vriendenloterij_2024",
        "filename": "vriendenloterij_2024_erfgoedstem.html",
        "title": "Erfgoedstem citing VriendenLoterij 2024 Goed Geld Gala (€152M Total Charity Allocation)",
        "url": "https://erfgoedstem.nl/recordbedrag-van-1068-miljoen-van-vriendenloterij-voor-cultuur-in-nederland/",
        "license_or_terms": "Public Journalism citing VriendenLoterij Official Figures",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_pantelotteriet_no",
        "filename": "pantelotteriet_rodekors_no.html",
        "title": "Norges Røde Kors — Pantelotteriet Official Impact Page",
        "url": "https://www.rodekors.no/stott-arbeidet/pantelotteriet/",
        "license_or_terms": "Official Charity Disclosure (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_postkode_no_2024",
        "filename": "postkodelotteriet_no_2024.html",
        "title": "Postkodelotteriet Norway 2024 Distribution to SOS-barnebyer & WWF",
        "url": "https://www.postkodelotteriet.no/lotteriet/nyheter/arkiv/2025-02-21-postkodelotteriets-viktigste-vinnere.html",
        "license_or_terms": "Official Charity Lottery Release (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_ppl_uk_charities",
        "filename": "peoples_postcode_lottery_uk_charities.html",
        "title": "People's Postcode Lottery Great Britain Charities Impact Page (£1.9B Cumulative)",
        "url": "https://www.postcodelottery.co.uk/charities",
        "license_or_terms": "Official Charity Lottery Disclosure (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_folkspel_2024",
        "filename": "folkspel_bingolotto_2024.html",
        "title": "Folkspel (Bingolotto) 2023/24 Official Press Release: 319 MSEK to Swedish Associations",
        "url": "https://via.tt.se/pressmeddelande/3685070/folkspel-summerar-319-miljoner-i-behallning-till-foreningslivet?publisherId=3235852&lang=sv",
        "license_or_terms": "Official Press Release (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_save_to_win",
        "filename": "commonwealth_save_to_win.html",
        "title": "Commonwealth — Save to Win Prize-Linked Savings Program Overview",
        "url": "https://buildcommonwealth.org/resource/save-to-win/",
        "license_or_terms": "Nonprofit Research Publication (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_fernsehlotterie_2024",
        "filename": "deutsche_fernsehlotterie_2024.html",
        "title": "Deutsche Fernsehlotterie 2024 Annual Balance Official Press Release",
        "url": "https://www.presseportal.de/pm/105325/6087582",
        "license_or_terms": "Official Press Release (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_bc_children_choices",
        "filename": "bc_childrens_hospital_choices_lottery.html",
        "title": "BCBusiness Interview with BC Children's Hospital Foundation CEO (~CAD $15M/yr Net Lotteries)",
        "url": "https://bcbusiness.ca/business/philanthropy/malcolm-berry-bc-childrens-hospital-foundation-philanthropy/",
        "license_or_terms": "Public Journalism Report (factual statistics only)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_heart_stroke_ca",
        "filename": "heart_stroke_lottery_canada_pr.html",
        "title": "Heart & Stroke Lottery Official Press Release (CAD $266M+ Cumulative Raised)",
        "url": "https://www.newswire.ca/news-releases/heart-amp-stroke-lottery-returns-with-life-changing-dream-prizes--805291383.html",
        "license_or_terms": "Official Press Release (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_china_mof_2023_notice",
        "filename": "china_mof_2023_unclaimed_xinhua.html",
        "title": "China Ministry of Finance Announcement 2024 No. 13: 2023 Unclaimed Prizes (CNY 1.778B)",
        "url": "http://www.news.cn/caipiao/20240828/1482ffde564841eeaaa1d922d3d7c217/c.html",
        "license_or_terms": "Official PRC Ministry of Finance Public Notice (republished via Xinhua)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_china_mof_2024_notice",
        "filename": "china_mof_2024_unclaimed_people.html",
        "title": "China Ministry of Finance Announcement 2025 No. 8: 2024 Unclaimed Prizes (CNY 1.564B)",
        "url": "http://link.people.com.cn/n1/2025/0902/c458859-40555064.html",
        "license_or_terms": "Official PRC Ministry of Finance Public Notice (republished via People's Daily)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_takarakuji_jiko",
        "filename": "japan_takarakuji_jiko_official.html",
        "title": "Takarakuji Official Site — Jikō Tōsenkin (Expired Unclaimed Lottery Prizes)",
        "url": "https://www.takarakuji-official.jp/news/recent/?newsId=261104",
        "license_or_terms": "Official Operator Publication (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_japan_jiko_fy2024",
        "filename": "japan_takarakuji_fy2024_102b.html",
        "title": "BizNews365 citing Takarakuji FY2024 Official Report: JPY 10.2B Expired Unclaimed Prizes",
        "url": "https://biznews365.jp/business-words/11106/",
        "license_or_terms": "Public Reference citing Takarakuji / MIC Official Statistics",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_brazil_caixa_fies",
        "filename": "brazil_caixa_fies_unclaimed_2025.html",
        "title": "BNLData / CAIXA Loterias Unclaimed Prizes to FIES (R$431.7M in 2024; R$474.7M in 2025)",
        "url": "https://bnldata.com.br/es/premios-nao-resgatados-de-loterias-somam-r-4-bi-em-10-anos-e-vao-para-fies/",
        "license_or_terms": "Public Trade Press citing Official CAIXA / FIES Audit Figures",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_spain_selae_theobjective",
        "filename": "spain_selae_unclaimed_theobjective.html",
        "title": "The Objective citing SELAE / Transparency Portal: Spain Unclaimed Prizes to Hacienda",
        "url": "https://theobjective.com/economia/2025-08-11/hacienda-premios-no-cobrados-loterias/",
        "license_or_terms": "Public Journalism citing Official SELAE Transparency Data",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_france_fdj_unclaimed",
        "filename": "france_fdj_unclaimed_2023.html",
        "title": "Le Monde du Tabac citing French Ministry of Finance: €201.8M FDJ Unclaimed Prizes (2023)",
        "url": "https://www.lemondedutabac.com/fdj-buralistes-letat-empoche-un-pactole-historique-sur-les-lots-non-reclames/",
        "license_or_terms": "Public Trade Press citing Official Loi PACTE Figures",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_italy_adm_unclaimed",
        "filename": "italy_adm_unclaimed_2022.html",
        "title": "Agimeg citing ADM Director: €145M Unclaimed Retail Gaming Prizes in Italy (2022)",
        "url": "https://www.agimeg.it/lollobrigida-giochi-adm-tg5-vincite-non-riscosse-casse-erario/",
        "license_or_terms": "Public Trade Press citing Official ADM Figures",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_ireland_pli_unclaimed",
        "filename": "ireland_pli_unclaimed_2023_2024.html",
        "title": "Business Plus citing Regulator of National Lottery Ireland: €19.6M (2023) & €15.1M (2024) Unclaimed",
        "url": "https://businessplus.ie/news/lotto-players-fail-to-claim-1m-a-month/",
        "license_or_terms": "Public Journalism citing Official Irish Regulator Figures",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_korea_moef_korea_kr",
        "filename": "korea_moef_unclaimed_gov.html",
        "title": "Republic of Korea Policy Briefing (korea.kr / MOEF Lottery Commission): Unclaimed Lottery Prizes",
        "url": "https://www.korea.kr/multi/visualNewsView.do?newsId=148969922",
        "license_or_terms": "Republic of Korea Government Public Policy Briefing (KOGL)",
        "zenodo_tier": "open_public_domain",
    },
    {
        "source_id": "w46_hkjc_standard",
        "filename": "hkjc_mark6_unclaimed_standard.html",
        "title": "The Standard (HK) citing HKJC Annual Summary: Mark Six Unclaimed Winnings to Snowball Pool",
        "url": "https://www.thestandard.com.hk/news/article/207978/Unclaimed-Mark-Six-winnings-raise-snowball-prize-pool-by-more-than-40pc-compared-to-last-year",
        "license_or_terms": "Public Journalism citing Official HKJC Summary",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_singapore_straitstimes",
        "filename": "singapore_pools_142m_unclaimed.html",
        "title": "The Straits Times citing Singapore Pools / Tote Board: S$142M Unclaimed Over 3 Years",
        "url": "https://www.straitstimes.com/singapore/142-million-in-unclaimed-prize-money-for-4-d-toto-and-soccer-bets-in-last-3-years",
        "license_or_terms": "Public Journalism citing Official Singapore Pools Data",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_netherlands_staatsloterij",
        "filename": "netherlands_staatsloterij_unclaimed.html",
        "title": "Nederlandse Loterij Official Notice: Millions in Unclaimed Staatsloterij Oudejaarstrekking Prizes",
        "url": "https://www.nederlandseloterij.nl/nieuws/2025/laatste-oproep-aan-prijswinnaars-miljoenen-aan-prijzengeld-oudejaarstrekking-2024-nog-niet-opgehaald",
        "license_or_terms": "Official State Operator Press Release (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_us_2b_aggregate",
        "filename": "us_unclaimed_2b_foxbusiness.html",
        "title": "Fox Business citing Nationwide State Lottery Audit: $2B+ Annual Unclaimed U.S. Lottery Prizes",
        "url": "https://www.foxbusiness.com/features/the-lotterys-hidden-secret-billions-in-unclaimed-prizes",
        "license_or_terms": "Public Journalism Report (factual statistics only)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_uk_stevenage_standard",
        "filename": "uk_stevenage_63_8m_standard.html",
        "title": "Evening Standard: £63.837M Stevenage EuroMillions Jackpot Unclaimed (2012-06-08 draw)",
        "url": "https://www.standard.co.uk/news/uk/it-s-probably-not-you-unclaimed-ps63-8m-euromillions-lottery-ticket-bought-in-hertfordshire-7875652.html",
        "license_or_terms": "Public Journalism Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_us_ny_68m_lp",
        "filename": "us_new_york_68m_2002_lotterypost.html",
        "title": "Lottery Post: $68M New York Mega Millions Christmas Eve 2002 Ticket Expires Unclaimed",
        "url": "https://www.lotterypost.com/news/78360",
        "license_or_terms": "Public Lottery News Archive (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_us_biggest_lotterynet",
        "filename": "us_biggest_unclaimed_lotterynet.html",
        "title": "Lottery.net Reference: Largest Unclaimed U.S. Lottery Jackpots ($68M/$46M/$31M NY, $77M GA, $138M OH)",
        "url": "https://www.lottery.net/articles/biggest-unclaimed-lottery-prizes",
        "license_or_terms": "Public Lottery Reference (factual event records)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_br_162m_ebc",
        "filename": "brazil_162m_mega_virada_agenciabrasil.html",
        "title": "Agência Brasil (EBC): Record R$162.6M Mega da Virada 2020 Unclaimed Prize Transferred to FIES",
        "url": "https://agenciabrasil.ebc.com.br/geral/noticia/2021-04/ganhador-da-mega-da-virada-nao-aparece-e-premio-vai-para-o-fies",
        "license_or_terms": "Brazilian Public Broadcaster EBC (CC BY 3.0 Brazil / Public News Agency)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_br_2021_g1",
        "filename": "brazil_586m_unclaimed_2021_g1.html",
        "title": "G1 / CAIXA Loterias: R$586.8M Unclaimed Brazilian Lottery Prizes in 2021 Transferred to FIES",
        "url": "https://g1.globo.com/economia/noticia/2022/02/09/vencedores-de-loterias-esqueceram-de-retirar-r-5868-milhoes-no-brasil-em-2021.ghtml",
        "license_or_terms": "Public Journalism citing CAIXA Official Figures",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_be_6m_brusselstimes",
        "filename": "belgium_6_17m_brusselstimes.html",
        "title": "The Brussels Times: €6.176M Belgian National Lottery Extra Lotto Ticket Expires Unclaimed (2016-03-26 draw)",
        "url": "https://www.brusselstimes.com/38680/the-6-million-euro-lottery-winner-has-still-not-come-forward",
        "license_or_terms": "Public Journalism Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_kr_487b_ytn",
        "filename": "korea_4_87b_draw861_ytn.html",
        "title": "YTN: South Korea Lotto 6/45 Draw #861 (2019-06-01) KRW 4.872B First Prize Record Unclaimed",
        "url": "https://www.ytn.co.kr/_ln/0103_201906020924270183",
        "license_or_terms": "Public Broadcaster Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_au_100m_7news",
        "filename": "australia_100m_bondi_powerball_7news.html",
        "title": "7NEWS Australia citing The Lott: A$100M Bondi Junction Powerball Draw 1517 (2025-06-12) Unregistered & Unclaimed",
        "url": "https://7news.com.au/news/powerballs-100-million-winner-still-a-mystery-one-week-after-eye-watering-win-c-19081510",
        "license_or_terms": "Public Journalism citing The Lott",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_cn_36m_sina",
        "filename": "china_36m_hebei_2020_sina.html",
        "title": "Sina / Hebei Sports Lottery Center: Record CNY 36M Super Lotto Draw 20008 Expires Unclaimed (2020-01-18 draw)",
        "url": "https://news.sina.cn/2020-09-07/detail-iivhvpwy5328981.d.html?vt=4",
        "license_or_terms": "Public News citing Hebei Sports Lottery Official Notice",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_cn_16m_chinanews",
        "filename": "china_16_19m_nanjing_2011_chinanews.html",
        "title": "China News Service: CNY 16.19M Nanjing Super Lotto Draw 11062 Unclaimed Prize (2011-05-30 draw)",
        "url": "https://www.chinanews.com/cj/2011/07-01/3151337.shtml",
        "license_or_terms": "Public News Archive citing Jiangsu Sports Lottery Center",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_uk_bexley_indep",
        "filename": "uk_bexley_10_6m_independent.html",
        "title": "The Independent: £10.63M Bexley UK Lotto Jackpot (2025-10-04 draw)",
        "url": "https://www.independent.co.uk/news/uk/home-news/lotto-winner-jackpot-national-lottery-bexley-b2941215.html",
        "license_or_terms": "Public Journalism Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_uk_doncaster_indep",
        "filename": "uk_doncaster_9_4m_independent.html",
        "title": "The Independent: £9.477M Doncaster UK Lotto Jackpot Expires Unclaimed (2005-07-06 draw)",
        "url": "https://www.independent.co.uk/news/uk/this-britain/lottery-winner-loses-out-on-163-9m-6112790.html",
        "license_or_terms": "Public Journalism Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_ca_encino_197m",
        "filename": "california_encino_197m_dismissed.html",
        "title": "Casino.org / LA Superior Court Ruling: $197.5M Encino Mega Millions Ticket Permanently Unclaimed",
        "url": "https://www.casino.org/news/mega-millions-winner-loses-197-5m-after-missing-ticket-drama/",
        "license_or_terms": "Public Journalism citing LA Superior Court Judgment",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_us_ga_77m_cnn",
        "filename": "us_georgia_77m_powerball_2011_cnn.html",
        "title": "CNN: $77M Georgia Powerball Ticket Expires Unclaimed (2011-06-29 draw)",
        "url": "https://www.cnn.com/2011/12/27/us/georgia-lottery-ticket",
        "license_or_terms": "Public Journalism Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_us_ca_63m_cbs",
        "filename": "us_california_63m_superlotto_2015_cbs.html",
        "title": "CBS News: $63M California SuperLotto Plus Ticket Expires Unclaimed (2015-08-08 draw)",
        "url": "https://www.cbsnews.com/news/california-lottery-63-million-mystery-man-sues-state-claims-he-won/",
        "license_or_terms": "Public Journalism Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_us_fl_44m_fox35",
        "filename": "us_florida_44m_lotto_2023.html",
        "title": "FOX 35 Orlando: $44M Florida Lotto Ticket Expires Unclaimed in Kissimmee (2023-06-14 draw)",
        "url": "https://www.fox35orlando.com/news/unclaimed-44-million-lottery-ticket-sold-in-central-florida-expires-heres-what-happens-to-the-money",
        "license_or_terms": "Public Journalism Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_us_fl_36m_lp",
        "filename": "us_florida_36m_megamillions_2023.html",
        "title": "Lottery Post: $36M Florida Mega Millions Ticket Expires Unclaimed in Jacksonville (2023-08-15 draw)",
        "url": "https://www.lotterypost.com/news/349203",
        "license_or_terms": "Public Lottery News Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_us_az_14m_2019",
        "filename": "us_arizona_14_6m_thepick_2019.html",
        "title": "Lottery.net: $14.6M Arizona The Pick Ticket Expires Unclaimed (2019-06-05 draw)",
        "url": "https://www.lottery.net/news/14-million-winning-lottery-ticket-expired-unclaimed",
        "license_or_terms": "Public Lottery News Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_us_mi_34m_1998",
        "filename": "us_michigan_34m_lotto_1998.html",
        "title": "WCRZ / Michigan Lottery Archive: $34M Michigan Lotto Ticket Expires Unclaimed (1998)",
        "url": "https://wcrz.com/ixp/84/p/largest-unclaimed-michigan-lottery-ticket/",
        "license_or_terms": "Public Journalism Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_us_in_51m_2002",
        "filename": "us_indiana_51_7m_2002.html",
        "title": "Las Vegas Sun / AP: $51.7M Indiana Powerball Jackpot Goes Unclaimed (2002-09-14 draw)",
        "url": "https://lasvegassun.com/news/2003/mar/14/powerball-jackpot-worth-51-million-goes-unclaimed/",
        "license_or_terms": "Public Journalism Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_us_fl_16m_2013",
        "filename": "us_florida_16m_powerball_2013.html",
        "title": "CBS News: $16M Florida Powerball Share Expires Unclaimed (2013-05-25 draw)",
        "url": "https://www.cbsnews.com/news/unclaimed-lotto-ticket-worth-16-million-about-to-expire/",
        "license_or_terms": "Public Journalism Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_taiwan_677m",
        "filename": "taiwan_677m_unclaimed_udn.html",
        "title": "UDN / Taiwan Lottery: Record NT$677M Super Lotto Jackpot Expires Unclaimed in Hsinchu (2026-02-12 draw)",
        "url": "https://udn.com/news/story/7266/9498254",
        "license_or_terms": "Public Journalism citing Taiwan Lottery Official Notice",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_france_orne_13m",
        "filename": "france_orne_13m_loto.html",
        "title": "Tirage-EuroMillions / FDJ: Record €13M Super Loto 50th Anniversary Jackpot Expires Unclaimed (Orne, 2026-04-24)",
        "url": "https://www.tirage-euromillions.net/loto/articles/13-millions-envoles-au-loto-le-plus-gros-jackpot-oublie-de-lhistoire-francaise/",
        "license_or_terms": "Public Lottery News citing FDJ Official Expiration Notice",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_germany_reutlingen_11m",
        "filename": "germany_reutlingen_11_3m.html",
        "title": "IamExpat / Lotto Baden-Württemberg: €11.3M Reutlingen Lotto 6aus49 Jackpot Expires Unclaimed",
        "url": "https://www.iamexpat.de/lifestyle/lifestyle-news/german-lottery-winner-leaves-113-million-euros-unclaimed",
        "license_or_terms": "Public Journalism citing Lotto BW Official Release",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_poland_unclaimed_27m",
        "filename": "poland_totalizator_27m_unclaimed.html",
        "title": "Money.pl citing Totalizator Sportowy: PLN 27M Unclaimed Prizes (2024-2025)",
        "url": "https://www.money.pl/finanse/wygrali-w-lotto-nie-odebrali-pieniedzy-ujawnili-ile-przepadlo-7294199916263904a.html",
        "license_or_terms": "Public Journalism citing Totalizator Sportowy Data",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_poland_chojnice_17m",
        "filename": "poland_chojnice_17m.html",
        "title": "TVN24: PLN 17.11M Chojnice Lotto Jackpot Expires Unclaimed (2012-11-06 draw)",
        "url": "https://tvn24.pl/trojmiasto/17-mln-zl-przepadlo-nikt-nie-zglosil-sie-po-pieniadze-ra324061-ls3432053",
        "license_or_terms": "Public Journalism Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_ireland_3_4m_coolock",
        "filename": "ireland_coolock_3_4m_examiner.html",
        "title": "Irish Examiner: €3.4M Coolock Irish Lotto Jackpot Expires Unclaimed (June 2001)",
        "url": "https://www.irishexaminer.com/news/arid-30551377.html",
        "license_or_terms": "Public Journalism Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_italy_5m_rome_2009",
        "filename": "italy_lotteria_italia_5m_rome_2009.html",
        "title": "Avvenire: €5M Lotteria Italia First Prize (Rome, 2009-01-06) Expires Unclaimed to Italian Treasury",
        "url": "https://www.avvenire.it/attualita/lotteria-italia-nessuno-ritira-il-primo-premio-e-5-milioni-tornano-nelle-casse-dello-stato_5187",
        "license_or_terms": "Public Journalism Report (factual event record)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_canada_70m_cbc",
        "filename": "canada_70m_scarborough_cbc.html",
        "title": "CBC Cost of Living: Unclaimed Lottery Tickets in Canada & Record CAD $70M Scarborough Lotto Max",
        "url": "https://www.cbc.ca/radio/costofliving/lottery-tickets-unclaimed-1.7126156",
        "license_or_terms": "Public Broadcaster Report citing OLG/BCLC Data",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_canada_15m_ctv",
        "filename": "canada_15m_vancouver_ctv.html",
        "title": "CTV News Vancouver: CAD $15M Unclaimed BCLC Lotto Max Ticket (2021-08-13 draw)",
        "url": "https://www.ctvnews.ca/vancouver/article/unclaimed-15m-lottery-ticket-sold-last-august-in-bc-set-to-expire/",
        "license_or_terms": "Public Broadcaster Report citing BCLC",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_canada_14_9m_cbc",
        "filename": "canada_14_9m_alberta_cbc.html",
        "title": "CBC News: Unclaimed CAD $14.9M Alberta Lotto 6/49 Jackpot (2006-06 draw, WCLC)",
        "url": "https://www.cbc.ca/news/deadline-looms-on-unclaimed-14-9m-lotto-jackpot-1.660341",
        "license_or_terms": "Public Broadcaster Report citing WCLC",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_china_dongguan_25m",
        "filename": "china_dongguan_25_65m_xinhua.html",
        "title": "Xinhua: Record CNY 25.65M Dongguan Double Color Ball Prize Expires Unclaimed (2015-11-10 draw)",
        "url": "http://www.xinhuanet.com/politics/2016-01/13/c_128621998.htm",
        "license_or_terms": "Public News Archive citing Guangdong Welfare Lottery Center",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_au_straitstimes_unclaimed",
        "filename": "australia_unclaimed_straitstimes.html",
        "title": "The Straits Times citing The Lott: Australia Unclaimed Lottery Prizes & State Expiry Rules",
        "url": "https://www.straitstimes.com/asia/australianz/4-million-lottery-winnings-still-unclaimed-in-australia-after-one-year",
        "license_or_terms": "Public Journalism citing The Lott",
        "zenodo_tier": "public_facts_only",
    },
    # --- WIKIPEDIA REFERENCE PAGES (CC BY-SA 4.0) ---
    {
        "source_id": "w46_wiki_irish_sweepstake",
        "filename": "wiki_irish_hospitals_sweepstake.html",
        "title": "Wikipedia Reference: Irish Hospitals' Sweepstake (1930-1986)",
        "url": "https://en.wikipedia.org/api/rest_v1/page/html/Irish_Hospitals%27_Sweepstake",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_premium_bonds",
        "filename": "wiki_premium_bonds.html",
        "title": "Wikipedia Reference: Premium Bond (NS&I UK Prize-Linked Savings, 1956)",
        "url": "https://en.wikipedia.org/api/rest_v1/page/html/Premium_Bond",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_prize_bond",
        "filename": "wiki_prize_bond_en.html",
        "title": "Wikipedia Reference: Prize Bond (Ireland & Global Prize-Linked Savings)",
        "url": "https://en.wikipedia.org/api/rest_v1/page/html/Prize_Bond",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_ppl_uk",
        "filename": "wiki_peoples_postcode_lottery_en.html",
        "title": "Wikipedia Reference: People's Postcode Lottery (UK, 2005)",
        "url": "https://en.wikipedia.org/api/rest_v1/page/html/People%27s_Postcode_Lottery",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_npl_nl",
        "filename": "wiki_nationale_postcode_loterij_nl.html",
        "title": "Wikipedia (NL) Reference: Nationale Postcode Loterij (1989)",
        "url": "https://nl.wikipedia.org/api/rest_v1/page/html/Nationale_Postcode_Loterij",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_vrienden_nl",
        "filename": "wiki_vriendenloterij_nl.html",
        "title": "Wikipedia (NL) Reference: VriendenLoterij (1989)",
        "url": "https://nl.wikipedia.org/api/rest_v1/page/html/VriendenLoterij",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_health_lottery",
        "filename": "wiki_health_lottery_en.html",
        "title": "Wikipedia Reference: The Health Lottery (UK, 2011)",
        "url": "https://en.wikipedia.org/api/rest_v1/page/html/The_Health_Lottery",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_omaze",
        "filename": "wiki_omaze_en.html",
        "title": "Wikipedia Reference: Omaze (US/UK Charity Sweepstakes)",
        "url": "https://en.wikipedia.org/api/rest_v1/page/html/Omaze",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_aktion_mensch",
        "filename": "wiki_aktion_mensch_de.html",
        "title": "Wikipedia (DE) Reference: Aktion Mensch (1964)",
        "url": "https://de.wikipedia.org/api/rest_v1/page/html/Aktion_Mensch",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_fernsehlotterie",
        "filename": "wiki_deutsche_fernsehlotterie_de.html",
        "title": "Wikipedia (DE) Reference: Deutsche Fernsehlotterie (1956)",
        "url": "https://de.wikipedia.org/api/rest_v1/page/html/Deutsche_Fernsehlotterie",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_gluecksspirale",
        "filename": "wiki_gluecksspirale_de.html",
        "title": "Wikipedia (DE) Reference: GlücksSpirale (1970)",
        "url": "https://de.wikipedia.org/api/rest_v1/page/html/Gl%C3%BCcksSpirale",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_gkl_de",
        "filename": "wiki_gkl_klassenlotterie_de.html",
        "title": "Wikipedia (DE) Reference: Gemeinsame Klassenlotterie der Länder (NKL / SKL)",
        "url": "https://de.wikipedia.org/api/rest_v1/page/html/Gemeinsame_Klassenlotterie_der_L%C3%A4nder",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_klasselotteri",
        "filename": "wiki_det_danske_klasselotteri_da.html",
        "title": "Wikipedia (DA) Reference: Det Danske Klasselotteri (1753)",
        "url": "https://da.wikipedia.org/api/rest_v1/page/html/Klasselotteriet",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_landbrugslotteriet",
        "filename": "wiki_landbrugslotteriet_da.html",
        "title": "Wikipedia (DA) Reference: Landbrugslotteriet (Denmark, 1907)",
        "url": "https://da.wikipedia.org/api/rest_v1/page/html/Landbrugslotteriet",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_varelotteriet",
        "filename": "wiki_varelotteriet_da.html",
        "title": "Wikipedia (DA) Reference: Varelotteriet (Denmark, 1887)",
        "url": "https://da.wikipedia.org/api/rest_v1/page/html/Varelotteriet",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_bingolotto",
        "filename": "wiki_bingolotto_sv.html",
        "title": "Wikipedia (SV) Reference: Bingolotto / Folkspel (Sweden, 1989)",
        "url": "https://sv.wikipedia.org/api/rest_v1/page/html/Bingolotto",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_kombispel",
        "filename": "wiki_kombispel_sv.html",
        "title": "Wikipedia (SV) Reference: Kombispel / Kombilotteriet (Sweden)",
        "url": "https://sv.wikipedia.org/api/rest_v1/page/html/Kombispel",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_miljonlotteriet",
        "filename": "wiki_miljonlotteriet_sv.html",
        "title": "Wikipedia (SV) Reference: Miljonlotteriet (IOGT-NTO Sweden, 1964)",
        "url": "https://sv.wikipedia.org/api/rest_v1/page/html/Miljonlotteriet",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_once",
        "filename": "wiki_once_es.html",
        "title": "Wikipedia (ES) Reference: ONCE (Organización Nacional de Ciegos Españoles, 1938)",
        "url": "https://es.wikipedia.org/api/rest_v1/page/html/Organizaci%C3%B3n_Nacional_de_Ciegos_Espa%C3%B1oles",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_de_bingo_umwelt",
        "filename": "de_bingo_umweltlotterie_official.html",
        "title": "BINGO! — Die Umweltlotterie Official Site (LOTTO Niedersachsen / Northern German DLTB)",
        "url": "https://www.bingo-umweltlotterie.de/",
        "license_or_terms": "Official Charity Lottery Publication (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_au_deaf_lottery",
        "filename": "au_deaf_lottery_official.html",
        "title": "The Deaf Lottery Australia Official About & Impact Page (Deaf Connect)",
        "url": "https://www.deaflottery.com.au/about",
        "license_or_terms": "Official Charity Lottery Publication (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_ca_sickkids_lottery",
        "filename": "ca_sickkids_lottery_official.html",
        "title": "SickKids Lottery Official Homepage (SickKids Foundation, Toronto)",
        "url": "https://www.sickkidslottery.ca/",
        "license_or_terms": "Official Hospital Charity Lottery Page (public factual statistics)",
        "zenodo_tier": "public_facts_only",
    },
    {
        "source_id": "w46_wiki_yourtown",
        "filename": "wiki_yourtown_au.html",
        "title": "Wikipedia Reference: yourtown / BoysTown (Australia Charity Prize Homes, 1961)",
        "url": "https://en.wikipedia.org/api/rest_v1/page/html/Yourtown",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
    {
        "source_id": "w46_wiki_endeavour",
        "filename": "wiki_endeavour_foundation_au.html",
        "title": "Wikipedia Reference: Endeavour Foundation (Australia Charity Prize Homes, 1951)",
        "url": "https://en.wikipedia.org/api/rest_v1/page/html/Endeavour_Foundation",
        "license_or_terms": "CC BY-SA 4.0 (Wikipedia)",
        "zenodo_tier": "open_cc",
    },
]


def fetch_one(item: dict[str, Any]) -> dict[str, Any]:
    out_path = RAW_DIR / item["filename"]
    if out_path.exists() and out_path.stat().st_size > 1500:
        return {
            **item,
            "status": "cached",
            "http_status": 200,
            "file_bytes": out_path.stat().st_size,
            "sha256": sha256_file(out_path),
            "accessed_at": utc_now_iso(),
        }
    try:
        hdrs = dict(HEADERS)
        if "wikipedia.org" in item["url"]:
            hdrs["User-Agent"] = "LotteryAtlasBot/1.0 (https://github.com/lottery-atlas; open-science-research)"
        r = requests.get(item["url"], headers=hdrs, timeout=40, allow_redirects=True)
        if r.status_code == 200 and len(r.content) > 1000:
            # Guard against captcha/block/consent redirects
            head_txt = r.content[:2000].decode("utf-8", "ignore").lower()
            if (
                "radware captcha" in head_txt
                or "just a moment..." in head_txt
                or "consent.youtube.com" in r.url.lower()
            ):
                return {
                    **item,
                    "status": "captcha_blocked",
                    "http_status": r.status_code,
                    "file_bytes": len(r.content),
                    "error": f"Bot/Captcha/Consent redirect ({r.url[:60]})",
                }
            out_path.write_bytes(r.content)
            return {
                **item,
                "status": "ok",
                "http_status": r.status_code,
                "final_url": r.url,
                "file_bytes": len(r.content),
                "sha256": sha256_file(out_path),
                "accessed_at": utc_now_iso(),
            }
        return {
            **item,
            "status": "http_err",
            "http_status": r.status_code,
            "file_bytes": len(r.content),
            "error": f"HTTP {r.status_code} ({len(r.content)} bytes)",
        }
    except Exception as exc:
        return {
            **item,
            "status": "exc",
            "http_status": 0,
            "file_bytes": 0,
            "error": str(exc),
        }


def main() -> None:
    t0 = time.time()
    # Rename earlier .json wiki file if present
    old_irish = RAW_DIR / "wiki_irish_hospitals_sweepstake.json"
    if old_irish.exists():
        old_irish.rename(RAW_DIR / "wiki_irish_hospitals_sweepstake.html")
    results = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(fetch_one, s): s for s in SOURCES}
        for fut in as_completed(futs):
            res = fut.result()
            results.append(res)
            tag = res["status"].upper()
            print(f"[{tag:8s}] {res['source_id']:32s} | {res.get('http_status',0):3d} | {res.get('file_bytes',0):>10,d} B")
    ok = [r for r in results if r["status"] in ("ok", "cached")]
    fail = [r for r in results if r["status"] not in ("ok", "cached")]
    print(f"\nDone in {time.time()-t0:.1f}s: {len(ok)}/{len(results)} archived ({len(fail)} failed)")
    if fail:
        print("\nFailed items:")
        for f in fail:
            print(f"  - {f['source_id']}: {f.get('error')} | {f['url']}")
    meta_path = RAW_DIR / "_fetch_inventory.json"
    meta_path.write_text(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
