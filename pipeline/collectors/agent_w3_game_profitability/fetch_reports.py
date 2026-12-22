"""Resolve & download official primary lottery annual reports/PDFs into data/raw/agent_w3_game_profitability/."""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import requests

REPO = Path(__file__).resolve().parents[3]
RAW_DIR = REPO / "data" / "raw" / "agent_w3_game_profitability"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/pdf,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# Candidate targets: (filename, url)
TARGETS = [
    # Already-verified official primary URLs from W2 (re-archived fresh for W3 isolation & SHA-256 verification)
    ("adm_libro_blu_2024_appendice.pdf", "https://www.adm.gov.it/portale/documents/20182/261920520/Libro+blu+2024+-+Appendice.pdf/24bcae50-505e-1fcf-75e2-d4b9d5e1f52c?t=1784560730785"),
    ("fdj_integrated_2024.pdf", "https://www.fdjunited.com/wp-content/uploads/2025/09/integrated-report-2024-accessible.pdf"),
    ("fdj_pr_2024.pdf", "https://www.fdjunited.com/wp-content/uploads/2025/04/20250306-FDJUNITEDpressrelease-2024resultsand2025outlook-3.pdf"),
    ("fdj_urd_2024.pdf", "https://www.fdjunited.com/wp-content/themes/yagami-adveris/assets/pdf/FDJ_URD_2024_EN.pdf"),
    ("ukgc_industry_stats_fy2526.xlsx", "https://assets.ctfassets.net/j16ev64qyf6l/2Iypz3C0LQ58lXLV0Xm1AZ/0ff2f2262311214f523e0da007f50405/Industry_Statistics_-_Annual_report_-_Financial_year_April_2025_to_March_2026_-_Official_Statistics.xlsx"),
    ("olg_ar_2024_25.pdf", "https://about.olg.ca/wp-content/uploads/2025/08/OLG-Annual-Report-2024-2025.pdf"),
    ("rnl_ie_ar_2025.pdf", "https://www.rnl.ie/assets/PDFs/annual-reports/ORNL-Annual-Report-2025-English.pdf"),
    ("nl_jaarrekening_2025.pdf", "https://cdn.prod.website-files.com/69ca808e2aafcd9789edb406/69eb479617ec4e96682a7dd4_Jaarrekening%202025%20Nederlandse%20Loterij.pdf"),
    ("danske_spil_ar_2025.pdf", "https://ds-static.dk/-/media/58cb2c3d21f1406c8ef48311c22c81c8.pdf"),
    ("loro_rf_2025_fr.pdf", "https://ra.loro.ch/documents/RF2025-FR.pdf"),
    ("opap_group_fs_2024.pdf", "https://investors.opap.gr/~/media/Files/O/Opap-IR/Q4%202024/Opap%20Group%20FS%20ENG%202024_final.pdf"),
    ("allwyn_intl_ar_2025.pdf", "https://investors.opap.gr/~/media/Files/O/Opap-IR/allwyn-international-ag-annual-report-2025-260409.pdf"),
    # Spain SELAE & ONCE
    ("es_selae_cuentas_portal.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("es_selae_doc2.bin", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("es_selae_doc3.bin", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("es_once_ivc_2024_portal.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    # Brazil Caixa
    ("br_caixa_df_2024.bin", "https://www.caixa.gov.br/Downloads/caixa-loterias-sa/Demonstracoes-Contabeis-2024.pdf"),
    ("br_caixa_repasses.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    # Portugal SCML
    ("pt_scml_jogos_2024.pdf", "https://scml.pt/wp-content/uploads/2026/04/relatorio-e-contas-jogos-santa-casa-2024.pdf"),
    # US States
    ("us_fl_acfr_2024.pdf", "https://floridalottery.com/content/dam/flalottery-web/files/annual-reports/2024-annual-comprehensive-financial-report.pdf"),
    ("us_ca_financials.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("us_oh_financials.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("us_tx_financials.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("us_ma_ops_fy25.pdf", "https://assets.ctfassets.net/45roy5e8ztfd/WXqLn9aPuM7UavItCynZZ/c81cddd487c7dd34299bc071bfb780ac/Statement_of_Operations_FY_2025.pdf"),
    ("us_ga_fs_2025.pdf", "https://www.galottery.com/content/dam/portal/pdfs/georgia-benefits/georgia-lottery-corporation-2025-financial-report-.pdf"),
    ("us_pa_reports.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("us_ny_reports.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    # Belgium, HK, SG, NZ, AU-WA, CA-QC, DE, JP, KR, CN, ZA, IL, MX
    ("be_nationale_loterij_2024.pdf", "https://www.loterie-nationale.be/content/dam/opp/corporate/about-us/our-document-and-publication/annual-reports/fr/rapport-annuel-loterie-nationale-2024-fr.pdf"),
    ("hk_hkjc_ar_2425.pdf", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("sg_pools_ar_2425.pdf", "https://www.singaporepools.com.sg/en/spn/SiteAssets/ar-pdf/AR-FY2024-2025.pdf"),
    ("nz_lotto_ir_2425.pdf", "https://assets.mylotto.co.nz/assets/uploads/3c5a7fea-dbe9-11f1-9391-565aa5d24535.pdf"),
    ("au_lotterywest_ar_2425.pdf", "https://www.parliament.wa.gov.au/publications/tabledpapers.nsf/displaypaper/4210517aec6192bdf75cf77f48258d090005f9d2/$file/tp+517+(2025).pdf"),
    ("ca_loto_quebec_ar_2425.pdf", "https://assets.contentstack.io/v3/assets/blt354b04cd0e98bedf/blt0ebd84fab0b46c36/69f3ad5d8085caf3cd5211c1/rapport-annuel-2024-2025-loto-quebec.pdf"),
    ("de_dltb_2024_press.html", "https://www.lottoindeutschland.de/presse/starkes-jahr-fuer-das-glueck-2024"),
    ("jp_takarakuji_stats.html", "https://www.takarakuji-official.jp/about/proceeds/top.html"),
    ("kr_mofe_2024.html", "https://mofe.go.kr/com/cmm/fms/FileDown.do?atchFileId=ATCH_000000000028935&fileSn=2"),
    ("cn_mof_2024_xinhua.html", "http://www.news.cn/caipiao/20250208/093eb620ff1c4452ad4019573ddd099f/c.html"),
    ("za_nlc_portal.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("mx_asf_lotenal.bin", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("il_pais_report.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
]

def fetch_one(fname: str, url: str) -> dict:
    out = RAW_DIR / fname
    try:
        r = requests.get(url, headers=HEADERS, timeout=45, allow_redirects=True)
        ct = r.headers.get("Content-Type", "")
        final_url = r.url
        if r.status_code == 200 and len(r.content) > 500:
            # Adjust extension if .bin
            if fname.endswith(".bin"):
                ext = ".pdf" if (r.content[:4] == b"%PDF" or "pdf" in ct.lower()) else ".html"
                out = RAW_DIR / (fname[:-4] + ext)
            out.write_bytes(r.content)
            is_pdf = r.content[:4] == b"%PDF"
            return {"file": out.name, "status": r.status_code, "bytes": len(r.content), "is_pdf": is_pdf, "ct": ct[:40], "final_url": final_url}
        return {"file": fname, "status": r.status_code, "bytes": len(r.content), "is_pdf": False, "ct": ct[:40], "final_url": final_url}
    except Exception as e:
        return {"file": fname, "status": -1, "error": str(e)[:120], "final_url": url}

def main():
    results = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(fetch_one, fn, u): fn for fn, u in TARGETS}
        for f in as_completed(futs):
            res = f.result()
            results.append(res)
            print(f"{res['file']:35s} | {res.get('status'):>3} | {res.get('bytes',0):>10} | pdf={str(res.get('is_pdf')):5s} | {res.get('final_url','')[:90]}")
    (RAW_DIR / "_fetch_log_batch1.json").write_text(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
