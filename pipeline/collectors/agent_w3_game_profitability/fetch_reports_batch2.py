"""Batch 2 downloader: extract exact PDF URLs from portals + download all remaining primary official reports."""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from bs4 import BeautifulSoup
import requests

REPO = Path(__file__).resolve().parents[3]
RAW_DIR = REPO / "data" / "raw" / "agent_w3_game_profitability"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/pdf,text/html,application/xhtml+xml,*/*;q=0.8",
}

# 1. Discover hidden PDF links inside us_tx_financials.html, us_ny_reports.html, za_nlc_portal.html
def discover_portal_links():
    found = []
    # Texas
    tx_html = (RAW_DIR / "us_tx_financials.html").read_text(errors="ignore")
    for m in re.findall(r'href="([^"]*(?:AFR|Annual|2024|2025)[^"]*\.pdf)"', tx_html, re.I):
        if any(k in m.lower() for k in ["afr", "annual", "financial_report", "2024", "2025"]):
            u = m if m.startswith("http") else "https://www.texaslottery.com" + m
            found.append(("TX", u))
    # New York
    ny_html = (RAW_DIR / "us_ny_reports.html").read_text(errors="ignore")
    for m in re.findall(r'https?://[^\s"\'<>\\]+\.pdf', ny_html, re.I):
        if any(k in m.lower() for k in ["2024", "2025", "financial", "annual", "audit", "aid"]):
            found.append(("NY", m.replace("\\u002F", "/")))
    # South Africa NLC
    za_html = (RAW_DIR / "za_nlc_portal.html").read_text(errors="ignore")
    for m in re.findall(r'href="([^"]*\.pdf)"', za_html, re.I):
        if any(k in m.lower() for k in ["annual", "2024", "2025", "report"]):
            found.append(("ZA", m))
    print("=== DISCOVERED PORTAL LINKS ===")
    seen = set()
    for tag, u in found:
        if u not in seen:
            seen.add(u)
            print(f"  [{tag}] {u}")
    return found

TARGETS_B2 = [
    ("pt_scml_jogos_2024.pdf", "https://scml.pt/wp-content/uploads/2026/04/relatorio-e-contas-jogos-santa-casa-2024.pdf"),
    ("be_nationale_loterij_2024.pdf", "https://www.loterie-nationale.be/content/dam/opp/corporate/about-us/our-document-and-publication/annual-reports/fr/rapport-annuel-loterie-nationale-2024-fr.pdf"),
    ("be_nationale_loterij_2025.pdf", "https://www.loterie-nationale.be/content/dam/opp/corporate/about-us/our-document-and-publication/annual-reports/fr/rapport-annuel-loterie-nationale-2025-fr.pdf"),
    ("us_ga_fs_2024.pdf", "https://www.galottery.com/content/dam/portal/pdfs/georgia-benefits/georgia-lottery-corporation-2024-financial-report-.pdf"),
    ("us_ga_fs_2025.pdf", "https://www.galottery.com/content/dam/portal/pdfs/georgia-benefits/georgia-lottery-corporation-2025-financial-report-.pdf"),
    ("us_oh_acfr_2024.pdf", "https://www.ohiolottery.com/getattachment/975ae45f-059d-4154-903a-1e30e7ff4bfd/OLC_Annual_Report_2024_FINAL.pdf?lang=en-US"),
    ("us_oh_acfr_2025.pdf", "https://www.ohiolottery.com/getattachment/cd439b4f-eebd-46ba-83db-834ca3684202/OLC_Annual_Report_2025_FINAL_1-0.pdf?lang=en-US"),
    ("us_ca_acfr_2024.pdf", "https://static.www.calottery.com/-/media/project/calottery/pws/pdfs/financial-reports-etc/acfr-fy-2023-24-audited-ada-5062025.pdf"),
    ("us_ca_acfr_2025.pdf", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("us_pa_ar_2024.pdf", "https://www.palottery.pa.gov/media/u14m5nqc/pal_annual-report_fy23-24.pdf"),
    ("sg_pools_ar_2425.pdf", "https://www.singaporepools.com.sg/en/spn/SiteAssets/ar-pdf/AR-FY2024-2025.pdf"),
    ("hk_hkjc_ar_2425_en.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-2425.pdf?rev=ac6bc26f529d40ceb5bd427de1e0591a&sc_lang=en"),
    ("au_lotterywest_ar_2425.pdf", "https://www.parliament.wa.gov.au/publications/tabledpapers.nsf/displaypaper/4210517aec6192bdf75cf77f48258d090005f9d2/$file/tp+517+(2025).pdf"),
    ("fi_veikkaus_ar_2024.pdf", "https://www.veikkausgroup.com/sites/default/files/2025-05/Annual_and_sustainability_report_2024_FINAL.pdf"),
    ("se_svenska_spel_ar_2024.pdf", "https://om.svenskaspel.se/wp-content/uploads/2025/08/svs-ahr-2024.pdf"),
    ("no_norsk_tipping_2024.html", "https://2024.norsk-tipping.no/et-ekstraordiaert-ar"),
    ("ch_swisslos_ar_2024.pdf", "https://static.swisslos.ch/media/swisslos/publikationen/pdf/gesch%C3%A4ftsbericht-2024.pdf"),
    ("ph_pcso_2024.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("ph_pcso_lotto_2024.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("tw_nta_2024.html", "https://www.nta.gov.tw/Eng/download/5030ecd6047b4215b79ce7500b3bc74e"),
    ("es_once_ivc_2024_exec.bin", "https://secure.webpublication.es/407178/2483981.pdf"),
    ("es_once_portal.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("es_selae_infoplay_2024.html", "https://www.infoplay.info/es/2025-06-16/selae-cierra-2024-con-crecimiento-en-todas-sus-areas-de-negocio-y-refuerzo-del-canal-digital/32113/noticia/"),
    ("es_selae_efe_navidad_2024.html", "https://efe.com/espana/2024-12-22/ventas-sorteo-extraordinario-loteria-navidad-2024/"),
    ("es_once_azarplus_2024.html", "https://www.azarplus.com/la-once-dispara-sus-ventas-un-8-en-2024-y-asegura-que-sus-rascan-se-encuentran-en-un-nivel-de-riesgo-bajo-3/"),
    ("jp_soumu_system.pdf", "https://www.soumu.go.jp/main_content/000781378.pdf"),
    ("jp_soumu_data2.pdf", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("br_caixa_sorte_numeros.bin", "https://www.caixa.gov.br/Downloads/caixa-loterias/a-sorte-em-numeros-2024.pdf"),
    ("us_tx_afr_2024.bin", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("us_tx_sales_2024.bin", "https://www.texaslottery.com/export/sites/lottery/Documents/financial/FY24_Audited_Financial_Report_FINAL.pdf"),
]

def fetch_one(fname: str, url: str) -> dict:
    out = RAW_DIR / fname
    try:
        r = requests.get(url, headers=HEADERS, timeout=60, allow_redirects=True)
        ct = r.headers.get("Content-Type", "")
        final_url = r.url
        if r.status_code == 200 and len(r.content) > 500:
            is_pdf = r.content[:4] == b"%PDF"
            if fname.endswith(".bin"):
                ext = ".pdf" if is_pdf else ".html"
                out = RAW_DIR / (fname[:-4] + ext)
            elif fname.endswith(".pdf") and not is_pdf:
                out = RAW_DIR / (fname[:-4] + ".html")
            out.write_bytes(r.content)
            return {"file": out.name, "status": r.status_code, "bytes": len(r.content), "is_pdf": is_pdf, "final_url": final_url}
        return {"file": fname, "status": r.status_code, "bytes": len(r.content), "is_pdf": False, "final_url": final_url}
    except Exception as e:
        return {"file": fname, "status": -1, "error": str(e)[:120], "final_url": url}

def main():
    discover_portal_links()
    print("\n=== FETCHING BATCH 2 ===")
    results = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(fetch_one, fn, u): fn for fn, u in TARGETS_B2}
        for f in as_completed(futs):
            res = f.result()
            results.append(res)
            print(f"{res['file']:35s} | {res.get('status'):>3} | {res.get('bytes',0):>10} | pdf={str(res.get('is_pdf')):5s} | {res.get('final_url','')[:95]}")
    (RAW_DIR / "_fetch_log_batch2.json").write_text(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
