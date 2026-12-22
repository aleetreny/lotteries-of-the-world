"""Batch 3 micro-fetcher: ZA NLC, TH GLO, MX LOTENAL Cuenta Publica, IL Mifal HaPayis, US NY Lottery, ES SELAE/ONCE."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import requests

REPO = Path(__file__).resolve().parents[3]
RAW_DIR = REPO / "data" / "raw" / "agent_w3_game_profitability"

# Fix tw_nta_2024.html -> tw_nta_2024.pdf and remove duplicate jp_soumu_data2.pdf
if (RAW_DIR / "tw_nta_2024.html").exists():
    (RAW_DIR / "tw_nta_2024.html").rename(RAW_DIR / "tw_nta_2024.pdf")
if (RAW_DIR / "jp_soumu_data2.pdf").exists():
    (RAW_DIR / "jp_soumu_data2.pdf").unlink()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/pdf,text/html,application/xhtml+xml,*/*;q=0.8",
}

TARGETS_B3 = [
    ("za_nlc_ar_2024.pdf", "https://www.nlcsa.org.za/wp-content/uploads/2025/04/NLC_AR-2024-final110225-Approved-by-Minister.pdf"),
    ("th_glo_ar_2023.bin", "https://www.glo.or.th/files/about/annual-report/annual-report/Annual-Report-2566.pdf"),
    ("mx_lotenal_cp_2024_1.bin", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("mx_lotenal_cp_2024_2.bin", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("il_pais_2024.bin", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("us_ny_aid_ed_2025.bin", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("us_ny_gaming_ar.bin", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("us_ny_ctf_report.bin", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("es_selae_ejecutivos_2024.html", "https://ejecutivos.es/noticias/record-historico-de-ingresos-y-beneficios-para-loterias-y-apuestas-del-estado-en-2024/"),
    ("es_dgoj_memoria_portal.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("au_tlc_ar_2024.bin", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("uk_national_lottery_wiki.html", "https://example.invalid/archived-report-url-see-sources-manifest"),
    ("kr_lotto_2024_sales.html", "https://www.biztribune.co.kr/news/articleView.html?idxno=328992"),
]

def fetch_one(fname: str, url: str) -> dict:
    out = RAW_DIR / fname
    try:
        r = requests.get(url, headers=HEADERS, timeout=60, allow_redirects=True)
        final_url = r.url
        if r.status_code == 200 and len(r.content) > 500:
            is_pdf = r.content[:4] == b"%PDF"
            if fname.endswith(".bin"):
                out = RAW_DIR / (fname[:-4] + (".pdf" if is_pdf else ".html"))
            out.write_bytes(r.content)
            return {"file": out.name, "status": r.status_code, "bytes": len(r.content), "is_pdf": is_pdf, "final_url": final_url}
        return {"file": fname, "status": r.status_code, "bytes": len(r.content), "is_pdf": False, "final_url": final_url}
    except Exception as e:
        return {"file": fname, "status": -1, "error": str(e)[:120], "final_url": url}

def main():
    results = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(fetch_one, fn, u): fn for fn, u in TARGETS_B3}
        for f in as_completed(futs):
            res = f.result()
            results.append(res)
            print(f"{res['file']:35s} | {res.get('status'):>3} | {res.get('bytes',0):>10} | pdf={str(res.get('is_pdf')):5s} | {res.get('final_url','')[:90]}")
    (RAW_DIR / "_fetch_log_batch3.json").write_text(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
