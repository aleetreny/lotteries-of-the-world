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
    ("us_ca_acfr_2024.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFdJmfTnVqV02Hip3n0W0UAHTXpvHwYBGp_qoGqJDqPRyGX3KAAwUwwpP8nyqlmuqOeJfB6XQve5tkmhhQGz3yJSDPBs6mEQJDO0_Pboq9GRVkT7JUP94bXtqkk_B7InU5607fW7xxwGDIcu4aKQI1fFHDGcAZC2AYldRXZbs56DhA_D2sqvWdPisMKIBKX0EKqHp0YFXKDD7xrnuztJ99QHaR39fIzgvPEu51XrqAKYHNhJFPtGJxI"),
    ("us_ca_acfr_2025.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFm5eqoKk3AQ_YN9as-6IRJmmy9asxGTRqPvMdLSKk3QHSBFTkPW8PD1b6jUIk_HiGvdRwJ2h0JNx1XugmxQJLw4g7VT1KdOm517b9lK_uKtKoT7oWKgkdPf-M-iFmC41JptXjgN8aX19pr_OUV3vb4FlsNWIjXb_sTBDriyp9HS-EEAIZ1ywzCKDv8mrDkxnO54iPZQwXyfx-jjyWYVXXfNGXHHR-aBF80D2La5F3CHVMrVZKR4k__eov2SSNK08bvjIp2ZGErhfNYMpbAKwXCFygBc8hWtylnnKf7qbTMnVpTbJY5xQfa54Mhpm77UboNRnuGbLMikJOPIM3EEOqQcg=="),
    ("us_pa_ar_2024.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEKq5qrlV1Kl4IxygGisucjj0UtmsfzTjBrC3LLTZtc-LpKKmY9Ft6JLTpiF_KuHq1f4C6F7V8q703ZUdtI90S7Bs1Xt2VmQV6zn0D7MZ-1fSEGAjboDE7ZWjXpf8fpSmlZ5Zg9g5HmUQFKED3N2du_Vw1CwljL9wjCIKxBgqT2"),
    ("sg_pools_ar_2425.pdf", "https://www.singaporepools.com.sg/en/spn/SiteAssets/ar-pdf/AR-FY2024-2025.pdf"),
    ("hk_hkjc_ar_2425_en.pdf", "https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-2425.pdf?rev=ac6bc26f529d40ceb5bd427de1e0591a&sc_lang=en"),
    ("au_lotterywest_ar_2425.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEOCev1qiYztW0YEcBfAB3wbzqvCdN4NMAnXg_L5hpjzVooeKZJzD57_WjU7m5OYHXpXn_KhclqNfVrGIYOJD-GzobEQQp6dtJc7TShINMR3a87wnagL0XnxEbVbT8ut2TuO7QHIqbYv-Q5zyh8YmLs0bl8YLHTPywZI-TcCI_d6aaH_jkAQs-PqseX1w-IgGZ7kxNSRhc5N8R_H3lEOagA8ZIrqchJn1jGAatmynvt3qswu_tcMx9NpTuRmyoVOsM1GtQ="),
    ("fi_veikkaus_ar_2024.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH0pj_zSDnsdPAplCBTPw3xd45a909QHX7DprxAO_PaMA3_Txel9X4OwX2_HvDS8RTpVxf7Jv6epODOn6P3zWSXsbP-VsLxd5UWOEaEbHB7W__WuXEiZY081FVRX3twCbOc7gskM68vac_Wao3KA4a8IJfz_96eRSC2x8zmCd8kbcwoircvPzWd0qY_ik90lRwyotJl4LrrJEsiVDcHscU="),
    ("se_svenska_spel_ar_2024.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH1nm36GWQA4u8qnCIP6ychmIr-v-AAqgGNFvGjKV3FDVIS-0oOuKXOPoZf8M9lrJsvO1B4lO6MNkD5yJuT3J5Po06-aMsmAK7qCbIuvPXp91Sk3maNoq81oLi7qayhNoWnpHtQQBIksNeecRpwvPPgIYY63ibrhLmnFsU="),
    ("no_norsk_tipping_2024.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFpYT6_poBggNMetlYCCR5lu3whcznfW5BZLFPdoS9S-HRe7R46MA9nxOFo3ogTHPlSC02G-q9P5N68tHVzfgkCc4Z92KiwVM0Lm05bctUFJysacmm4-UfPaaT4VnTdcPWxQJV8B9VdDA=="),
    ("ch_swisslos_ar_2024.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHsMhcGbwDSgw-PFUheW846BoMhjoaG-hJ9ege_f5QaKb7YlYSZpQOcXMA5qLzOj2Lw6tPTYSfal-lLjFtWddKQNTr7HvMzeC_p84q61rVOLxhawAzwFcaCZKmQDjzeHb6Hb8q1dtwX_gblH7vp1acvBOlfED6ze9fsZ93wo455xewSw_n4xNglO_klv-k="),
    ("ph_pcso_2024.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFJ4KdGR-9Q5_ZB-lEx_aGwLJcuslibC365TEjE9g3lTzLE0LspRWOIGCbn1vs0SK8WC5emtNisDW9hJolq0KdpEw6qku6YFN9ShTB-0gM5eP399oSYRZooh4DZ74Z-PPkNwPk0GYiDvModo_vqVvF-f5i2k8Ezvcp6FMXNDTIWYCROSKa2F0MYIPU9YlCQPCjictEE"),
    ("ph_pcso_lotto_2024.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHFs01jD8vd9DwXyLMic5fqsi5kgjA7EPqKd-n66ZyZ8e7fPHg3Nt_ddOImg5AfCWhE2mBmG5aQWvogM2MOjqIXcGxP_vXHyi_uhldDSw2qfPMU7BmsoLFEeDHIscgAzOMPfpcCblE9zvFTJUr2Y3BapGKyVVqAoXIzn9Jj7oMGYXuSXzM_puKHphAWQB1VIpmLivNpIOgGeXcHXS4wvXOpQA=="),
    ("tw_nta_2024.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH6bcFHkEL4ZBv0zNy2QQdiyGzZn8tmsmJiHPTpXB0-Lat5pJwsG1mlS-PwkCXvNDbvW-VO1eMdu-WuXcZs_xNgqRMlcqXzxamj5CRxpto4I19pKuSk9XXvU4J-aFbgbBn7Qg44CjoGDAzdF9tTfQupalMFklt7HqtX1w=="),
    ("es_once_ivc_2024_exec.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFeA_Ro44awZp7L_hBjEPWuc-kwJzS38lFoLFdA_P-1SerTl2qSS1x6Cg6PXacPGw1gltDl4oFmp8XfIf7w1NinYlBbDSZlXlFy-xoJjJ-AvF2CgJrmbcbbonibanSW7BlZNLEBW2bS_14="),
    ("es_once_portal.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHHp7cbLuH-2T3pSMh94lYOvGiGKclN48Wwxdo4V7czAGXsEPDgvUS6_7irsCIiiooHj8EzeTQk8PusRBd7gwqSc1ODW0Sc8-UMxUtTscMObu85JGNFOjsFsRiIcp9kGWDaQkx7J_B904chrEnIGDvPOdpGlESfTCxU3aiznuawmtQVSr4z6SOPGLciPYpQ0cI8DGSCs6a7-MEo9fA_h5UPkTWnUQnD6emBjUYqNIta7rmKOR4Jg43FCiSwNc1A0A=="),
    ("es_selae_infoplay_2024.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEc9Rsh7a-fEUgr0QSSvsVYuIRXbeMw6wVHNgN4DoVcTa0be09BynGwPMT9y5ba8YYe58k_o7jW3ztuFgBOR5gWo9ZXrxaSa-mqP3Ugz6f2JkuoEEqG2PTmkE0NPW-YhXJDaGSWGqICM1e_2mN-Lr3SpUnrg76fTOa56o1bJUWMViy2owsKr0NB4sog6v-pwUY_eR-IAYk1DwfhSU432K3lEfDPbA85d6TbNwOdtICRM0S6-9F9jCHcVQAWWY5-EvJxSDeC9fdduogx"),
    ("es_selae_efe_navidad_2024.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQElsWnd2gNhHGPEbXh1jX2UI3qeEEz5dmfGjVba8PJcDxrDbaMVPvtKmWHkitiQKmBVlGS6y3Z9ORZkN6BhfwFYULhy7uN16wZABWGoSTCZJZLj0ZZs8VB-LUa6swd3nhl9letD5EIiinl8IN6GNKCM7r9qEW1q9DPeUC5GKJSKUipHiIVJTN6-Emc="),
    ("es_once_azarplus_2024.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEGi73-yHcRujrP9uZVRxZw3FKYh6_7mYBj-QAf-g6tY9iJrCxhgfMmE2kdjH6Ike1x7OQ-YUA2jRniTqm6cFCwA52qEKVxiiN5EsweK8T_yCBtISPfSKWjy1kc96GK9E2iIkvJWnMadSgxKb_qKR24Bh6dCVYFiqXNyU0Jn_ESNFGql9rOLi1g6L2v_8mhnnvtz5GHT_jvIAW2jpxgz-JuaJte_wqdk_tUEqp--LWe7xTyWUQq5Q_fd0FnpA=="),
    ("jp_soumu_system.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGP0drktlLy6azCBEM8JsNwk2hefe47WMG8tCrjDFaGaYhWAa7O56YhWw4SmmgHPWkpIy_COAc0FKhQNirNcGgrh_Em6PBSwxNpXeQ0Hx8NJgI1Mq-bpnkaq7gywGFPLocwDhKc-5Dtsg=="),
    ("jp_soumu_data2.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGcllqsPKmeek8Gcf4fA96sSeHEOuFJFESJzXKjwhD-_miHk2QMe5L3oF0bLFZ6kTpQsG6AKl0VmFsURW9t_k_EhIaIPYrOBV6M8OCG9FiIOcXTI47Slloq4mQadoUpun1TDmHC-2qY"),
    ("br_caixa_sorte_numeros.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGQ_J4Mf3rszA1r7pQHQz4Y14LW_nEiWWWqfs5nevsm0snbU-qSGkfe2Osl84JLtgZBsmHiDDbyNK6CJWnh28lVaE4XGkOULymeR-oQ_HUeathXKq4JXhuzEwZBahe3iLOU1rRE7yasptneGtTqlUxLjG9QxLRoqach3Rk_YcxJKE1wQg=="),
    ("us_tx_afr_2024.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFO_E9um7jcCcZP4O0Y6zZr9x1OIBU5tN-HFC_A6pAyOSneKR-payiJ2gw0NS1i_6lHWbcEOLJ_-4nRKuJMVch5Q9OG1QKY5DufafsuvYnh3bV2zHab2Ji359tvw2WgBUQyyKLOh9T2O_dNPRF6iSxBhEsbi0bHBdkenC5ThiHyq9EbZSwKq7uJPMrp-edAYNB8-W9VGfvVkw=="),
    ("us_tx_sales_2024.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGPffkC1m2fQZJEFmTmVs_MV3fXNAC_LPncS2QFXnqg7rst6ys1M_nZQLqIsXIEPAwrqF1BwPQoKvzCMkeP5vHcjTwK_e5E5-ssz0o-kWSW143LuFiig889gL9KJlA7eNqr5nsp_5q-17Z-DTj_YqxCORu1w-gVgpgPBlWorMj3fntJ0vnMTjmy1MTTBAGcZKTc6XmMSlS0D7N4_8pushPz7Xmk"),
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
