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
    ("fdj_urd_2024.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEy-VnNc6JCK_QRBA_9_SdduHeIutj99EigbRO6Oy2VRirl3F7Nq3jlUehIDjhdz-sYgrYSzsbbAI7VpCeCBrb0FyOFfYQvHh2dFovQMAOVQkxwMRAxvs5LgG94__B_tNHimSRAtG6S-AFpe2V5tn96ipR0Q69a0NBxcL15uu6nSjm0huNbxcrSy8azdxBtsQ=="),
    ("ukgc_industry_stats_fy2526.xlsx", "https://assets.ctfassets.net/j16ev64qyf6l/2Iypz3C0LQ58lXLV0Xm1AZ/0ff2f2262311214f523e0da007f50405/Industry_Statistics_-_Annual_report_-_Financial_year_April_2025_to_March_2026_-_Official_Statistics.xlsx"),
    ("olg_ar_2024_25.pdf", "https://about.olg.ca/wp-content/uploads/2025/08/OLG-Annual-Report-2024-2025.pdf"),
    ("rnl_ie_ar_2025.pdf", "https://www.rnl.ie/assets/PDFs/annual-reports/ORNL-Annual-Report-2025-English.pdf"),
    ("nl_jaarrekening_2025.pdf", "https://cdn.prod.website-files.com/69ca808e2aafcd9789edb406/69eb479617ec4e96682a7dd4_Jaarrekening%202025%20Nederlandse%20Loterij.pdf"),
    ("danske_spil_ar_2025.pdf", "https://ds-static.dk/-/media/58cb2c3d21f1406c8ef48311c22c81c8.pdf"),
    ("loro_rf_2025_fr.pdf", "https://ra.loro.ch/documents/RF2025-FR.pdf"),
    ("opap_group_fs_2024.pdf", "https://investors.opap.gr/~/media/Files/O/Opap-IR/Q4%202024/Opap%20Group%20FS%20ENG%202024_final.pdf"),
    ("allwyn_intl_ar_2025.pdf", "https://investors.opap.gr/~/media/Files/O/Opap-IR/allwyn-international-ag-annual-report-2025-260409.pdf"),
    # Spain SELAE & ONCE
    ("es_selae_cuentas_portal.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHjOFt-oHejfzOGJLD4EeYUjhqyEsHBp8ulAoobjqp_SS73NoxFKfiX_g90YmkxekN7oczi_mQ4ZoM2CSlAIsyRAp6y_E6e6FlJvbXcgV8eN50ZddMziQjMmyf0hXmZJfJI0SUKPqLcZu4iYnVU4q4NJzelZjhsooWOFp0xEbRcQX2pNnUpjGc9-iMgPv1h4kbO167AEk4aCzXM53A="),
    ("es_selae_doc2.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFk3WM98B7j-WO1wOTlvwuFyD355F5iqVg1xcymwruZYHrakwFELSNdabZN3Yu7CJxAf2hCvkPOr2DEL6jqjYevulgC-GjWJDMKNbz1Nr-PqLcvgb_W657ZMfiusu6qeq7465kMrmZdClrKtfWiFrQeejUbUGhsaUNmTQ-2CrcOsusKBJSToT954mRSSfvFrRNDq87x1YgGgB5Yhd4="),
    ("es_selae_doc3.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHUXTL7gzqvppLAfZC3kDf1cO6-9m6AzHLTRr_SiFTeUSmeewBUbblnSqR8RzPenpObfX30avwdreYAOPfwaOXNtg3sXTei5dWDhvkUnqGFu5SKQa6svQYn1GVy8HkwKK-di0czWDwJ6PsauGuiqlNEY_TfJ-d7rDNmyQQIG84-FbZM_Cd6YDe4dRx2wdXrIZrgQHNTCm_43zOp7J-4QphQzB3hEcAfiUrjyQkAJ_hLV_gsc8Qq"),
    ("es_once_ivc_2024_portal.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEH5JrmshXCiPWzSzWcFOcZBMfC10ozSJ2iEMuXlT4H_QPCydJa4kBabg3yQLK0msE06Uc8Ssodj1b-z_Ox07Am9RdH-bUCdJMOF8BCoVDLTR7iU_gOT21Ja9Nk_AmuZUA08moAkEAh5JNkIFGMSLEexcypdRv4c-6pc2B6ijxOKwk-n0C47wyTkG0ku0Y796I5ou_bSu8_GzVaxWPhAzUyj8JoPCZX5KJn20sd-8dFlQ7hm6vN3qtM7kbCFti1gg__"),
    # Brazil Caixa
    ("br_caixa_df_2024.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGOW_Y2Z0A_DaU3p7Wo6MRNzRCH4MeII2ff5PaNtB3RBz0nBI7xdgPtJswXKIt9DHggeeBmAeFvdUmw2dkCk8bGlNEFD26itjQtIFWK-IwxTyuk5M--sv_FvNVtoPMqElJMApJJEGEj-UtK5UbmUY_gXYoxFtQ4M0Q_7GsT9hjrCqofAHzfZFHxuLM="),
    ("br_caixa_repasses.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGvYWHpwne5I6QG4QYKLgMvLqC0rdqigz3CW0-tR4NjaH9PJ_H0bbIYjUz8QlJxK1C5oqxS_XLPUWJKKx67eGgNogIvRRkRu6Ua7MfkYTP9whnqG-py6iWBBc7C_0AALkg3ubYh6u_HeYDe6JP6Iw1s"),
    # Portugal SCML
    ("pt_scml_jogos_2024.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHhzppt2sqsphCxyFCU0Azb4Ub-XJXEJIv9GDIEhXJ-EiDx3PhhUH3yBa540H8iDJ-q8QxfxGeRNL9ddz7vQ6KclwCI-Lup3k4Kw62VnrOG3nM4qA=="),
    # US States
    ("us_fl_acfr_2024.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHP-Md_yrKT_o3_trZPPFiOVD5c1yJlxSrmg2KoB7TsCtPFmt0t8HmZa38CM2oJE8gYfI1NZW1x5D22TV2oD-d0qdioTNeximTFz3Tt7aDPrstD6FeluKZ1PGZ-D40wA_40QJyy3pqrAish9cCEs0hIivYUB7STUFngMDMhTDc4FSKcPH9w9zMWwxPfqZQi4i_8ILOWfKjGke4N7ZB_UF5YpY2ps8Ka30V4lvC5gTM="),
    ("us_ca_financials.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHbqF5PNW17wmLJX_lrXzV-PQx3SGTKEnL9zAWyGFWGnfZJSNZIDOerSznOvjjAprD3W4s1_mJ2jNH80xWfzcV2UKcQ8r26lm5FCRyuZbblpVlbbCCfKHBHdKc="),
    ("us_oh_financials.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH5Crp8JpEGtvtd_nTd2Z7pvd_mYX1kIW0B800LyxNgbuRfAvymC5qLcXyXzXfvUkNh7pzyAO-067gdXyw6zVgfzEx36VrIyDUIyLp53L4mvBbR65Gs0O_OAXpyKiuWitG-1qB8OGdaxKIoGZlf8CldD2zjFt2RzO9Pdxjv97S6tGuWtLgI2NizTSmSM-6geUgtuFwyVmR1Zm4Cn_lY"),
    ("us_tx_financials.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHnCnFypKUl6G5eaIENnaHMtVoTN367sskyQNVbM6vJoyddLwOee6QGNHqvCU0vBSExc9x-ibLQOMD_HPkG9IQrWKarfaccnqvEYTAddnnXMqshXnLfQ_lX3qzgPd3v3oF26zB4mgd8VEOIF5xcEyvaL-c16o8aMoKjHbUohUNso-nZIYLIy4z6NF3zgKTFeMCE0Pab0xCB"),
    ("us_ma_ops_fy25.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHa12rQ3Z7Nl2ottgJZyR92QRtiuDZl9r29ooMo78PbFUiS_4saGZayd0ZuJtUVm-Y-EERKtysW_Chjc5jwxIC0h3grROcDVeUyruvKIgpEItxGwyUQ_GHmA7YO_54Na2qWEzRJyWXVnqDmu7cC6wvhmt5_C_iHp_hzIOCJE5jjdU1PRU3vot1Nq-9WKC9Vyd-hmwTLt7ycWOYNcHBtrW_Hbn7di6OjI_a_7mGcMFsa-2yGRC1avbMwmJ0i"),
    ("us_ga_fs_2025.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEZeJh-LuyJA4KzhFhz455crXKXYE7YrHeJsCp9V_z2FCY5NShuCit1SCakc3l7EOHEJn7fcjCOROpxLAo_WPRMRxXX-AoLWcP-kHiDLC3aVwDWe_jL1XJQMNuhREyc42rrLL7wSQdkVvc10OOCGJkn8pw_"),
    ("us_pa_reports.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEDjlVEHyX4jPnufIIm8KA4eiYQHWwQSFEdi8Zck566Dr-DVuM3oWeLlURykseEs0fs7YqJAM6KG5-dRslcd0OOXTpYpcCxMI3RsNs1OVQxroN66qebPCx2DUW6cu2_HxODqFNv_jJSu6kK6_GOsIn7ab5_KxEqYhqAj0iVo0lc3kdSGAGh"),
    ("us_ny_reports.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGUcWclQmxhw5-q4mdroxZhhXvpCtqodvVPdJzdc-Aqb7JEzB_HiCx69Uf8HhIvG66Vhda4M5xS_X8l8jfuxgr497hz2-rr-ddSOEFvAyhLMayz5Dl70q140Q2S"),
    # Belgium, HK, SG, NZ, AU-WA, CA-QC, DE, JP, KR, CN, ZA, IL, MX
    ("be_nationale_loterij_2024.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFgWoww7KR41EhbgpVqbbrK-gBlOCt62MYFccdU1Is01HOLlXeIU-B-kteT5R9nRHU6_PxdqqgIlUbBoOUtLX49zBajIyUQOlZpa38ECrJ6xinWPMILABjAVpXXfBL2EjeKRjlxBFceiZXjFSbD4trwQ0mgxBRKjcES_y8Ifhac1mEdvxMu"),
    ("hk_hkjc_ar_2425.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHbkkrlRrbTjkwBNOVbx9-ZsIs7qpbp_d407Rxtk1yBTPHjWqh_56i7adztrvV2MvUYOPowHqDr08P3VLSslJGvXJ0OcjQup4aXYhLni05ImQAlQJdTB3h3a3IYPo9nmVnB0eQlczXT65INl5c3tW1ytkP4tSFBPqXtJlw="),
    ("sg_pools_ar_2425.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFmG_NcYueyH8PuFLZ3h842_RgDRlqNhoycOf3AhrA8Z9knqTfPTVRMnNY1WsvJ1_Oy4dm7glUd-JUXoesPWBRGXbmXnLPnHpw3JnQM4pHNq8EC9eSScn6Y-lqTSIXM2BjenlVlp2nVmCqnyyd4IuMsXNeCfq6BJXa28bfpSyhG"),
    ("nz_lotto_ir_2425.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGGhedXpnjuzuC4oYwWLwKheFBqxcTuxZETo_VthSeCLw2Knlq64O1paVNgx6ce6hv7cR5g2ftSypjQj9rXvHAp_YiAI65KzOgdSbPs3713nAedjnwfNfoPwYgNqgy2ofVOreQIDVKt57t3Fs9fYISj3NlKmwOXu-ckbW5NEI5v6rGAV-JlBlyKLkY="),
    ("au_lotterywest_ar_2425.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHBVMteUI__lUlSS5P9HhfiLgFv3LdlDVLVd-ZLT3CZLe3ffslF6gS6eVnn_xRApHWuPxRn1AkDPFvVPiSazM-DWu06CPUC_AyhrqUaIf0eWfBPuYOBcZAt7oEVreG8pXmjbm83_ozNpQJDVuGhlU3koNvVXY89a88kduXrTZ9phcFYDrG9iwgowGcl-gV-AJ_T3c4f4uMhPuvLgguBfJyVtcxMMwGCOe6Pz6vq0kP8BQZ0NSSdzXmINOgTbxOUiU3SeCc-"),
    ("ca_loto_quebec_ar_2425.pdf", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGvKJVC3D_En3FFfH2P9bc3lQjqXOLewjCkhwopxGU4U6XnnEAOiQsBVc9mrCuTGdqcx2u0WyW48IiKf0s1GT6SDtYTLcRqz8lLI-34iHWjrQipd4u3mjiqYw0ZT1eyJa0D3EO7pNsH-8H-rV4tTs1GrNZnvpzy7_WlLwDf93sAIrg99jOZIYNyhHHrWFmAEmmr--kdkP3Sk_0prrgJCRemDl039-3VD2wphg=="),
    ("de_dltb_2024_press.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHfnqQbr89Jyuq3ApEUVPhk5Z3jNGVHSth2cIbG76GAVsQh75I-cvCJru1ZeEL_Uzw3c4bOR15QlaF6G6xPTUAyHQDgTpeUdux-DXQ0ZRTQq9A7SVOqfroo2_A1KFWeiGSnTa3ThTibaGcl89dl2IdJGQZrlsi-z0uJv8UIL4dNnA=="),
    ("jp_takarakuji_stats.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEnVQrgq3e1u0gIhzmFjuicY6vBbspmM3c1bJoR_sZhDQuGbhmh3u0g7ukWcVdDDup6CcOsjc-5k65_8lrA40CXIGwphQNmcgzNwpnVBHZyQdUdd0rifAeanHi2lw9E3uYZVvdZoqoYKilXjxbdVI4="),
    ("kr_mofe_2024.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHfhpWB_WeroyD7Xkopk2foR2K5jSDwMHqmhg8-_ZCRNm4o3UV9MxwgKmrmewLLhrnjZFSL41xYoyLGFhLjnhkMAKRijohWMeEWh-sVtG6jKCfwONkb1cwjD4ctOI-9u_nLfMMo-X1z4EJtpWP5UgyayB2IbKO9AoZ3smOjLmpgf8zxDFZTG02mF1JRJ-ZDwUqBl_HlfGlMqIB_eHG4nFnVC4EBWlrAq1Sx0cIaZDFCKYdeJ1Wh6knsgHZZV2KgPtTb8Hsn"),
    ("cn_mof_2024_xinhua.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGNZfU1TUaO4xCzJh0VVRnPx1wgE9_ZlI2VxzXMSE2y4Pw2eqx0f5zj1KEb1lxb3AfQRSeok9mxM5wC2Oi0fckD1bnHqoocZpzRHsoPftb4tfIswKsqSYBuUY6i6xbw-sepZaYWX6kh5A-LZYL1sUxkFD7LLwAzRE5qlk8Bv32H4Q=="),
    ("za_nlc_portal.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG5L29kGEIuxMdyNAbk6Ia02kCo-5igilEQobBICd_nBzvtAcuolDQ24-YvVaEISQIvO-U9GjeKZlvEo6CULlMJGj1HLMkra3NkBNkjCz6JYpZbrIRXLV6MtmkdJjPi"),
    ("mx_asf_lotenal.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHJOWWvczqrbduZ_Pfwk0v4dJurLVpQOOfMx_qcpLAqZ9neuyQ1dvaRlYWNsCCpbbjMzpH0HY-4CkTHVxdENwgo_NflEAnOVzgSs8pSHmQFjLYkrKCvUxldb84pLY3oktuQQ2CMcvvc8YSFYhvYZo8oPvzBz-Zasr4F4SuSFKS9PvJQUv-A"),
    ("il_pais_report.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFNZKf4az3y5s3jfrz-dXd6ojIjb0h3ElPFJPG8lRatFMSAdD9JI7yWggbI5KU5-OGbEqSeOL0nwWEoOaxx8r1I44u8H0EQ907UCHFssMrbpFffzJUsTf6eiRGUW_kXYNFs6y9K6lYAdgwUkGAxykZn"),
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
