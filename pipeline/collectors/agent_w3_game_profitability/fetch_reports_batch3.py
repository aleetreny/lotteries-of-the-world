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
    ("th_glo_ar_2023.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEoX8yNOawA897MUyogsLMLlqtwrReN2DpJHJ1JEVThObhrtI4E5KDaQ22W2XRqtfm9gDuxKcq7xLzQk4YWtmxVisn7hidMf-gWjb2wytVPyp4rxDBmy7W5WWSrBczj3Twku02y6Ye447YLSysO33XCnUb6IS4eeIPgAb0mh3g9sqwLDRxSaGeMx98="),
    ("mx_lotenal_cp_2024_1.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE0uO7AamGKVHUSqUj1Dfu3_z78FcLXSeiB9jWYRn_39GvWWdw-uWQvLjSVy8s6BW4pqk0y9TTfV0nlaauqejLm39PRs9Ormq4972Hf5kawjB5b9M_OEMlp4XZo5OCgYiDPzi_zhkWg2O8Waa4Ue_c3HJ3UWIjVG-RgkmOluDvL0DS2vDRO_8_3579sSNj8NNp6La_qqcQ="),
    ("mx_lotenal_cp_2024_2.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHAaC4JqCmnZr8ofLqIPwDRPahhdjTHIhFADz8GQ_Aw-TB6JetKU2BTvGePdkYp5Gwx3-b1RZs8SCE0NTR1gFYnuGxbIo7WGp5nVPkkw3hQPL4N4zTgiE6BdDfWRRilnO9ynkw_rUYVbDt_Y1L8DgGIb74dNCNwNd0jRkk0jRfPAwGwd9Uz_drRZblzrzpSxRTEjwsdVoMkHw=="),
    ("il_pais_2024.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGPvcLMaeEPjPXaxNfeM-xfHiRGW_8j9-Ya990_XtZxTr8XLYqLSmVH-KWDAzVckWnNj4irvwtV5KHQ0k03noqJNFYScgeSUdWISYZp5YbjuA9hdF3KZxuc8E4PBHe-3_9mkHLVMz3-TC_FrNGAoPQ="),
    ("us_ny_aid_ed_2025.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEKipBUhTKmUMNPuBv0mkIeXSgZAOI4ZibR8LiZca1FCEwGkZQeRmzXRN7GZluzCGxQesH8iqpqsGghs_NKUbCS49HdUXs2JW9af7f-CbnBedGD4r7UClCdw4W-oAIZinGvb-vtzFZG5F8="),
    ("us_ny_gaming_ar.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGXvbKQ_vAYbwEirPlWR2uuoQvP7MrY-1mfTT9QqYsBZMOk3UW4REQmWA9SKtT6AsAh4ethcYSLhhcep_OGMQzeCPgfxKgs2ex_OfgpLzBOlqXFYW5m38x-Y0g="),
    ("us_ny_ctf_report.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHzwdZF8sGfMA0IKxYLh_RuMMlTPe28ePkjGindHjIzBRctUr5sJLnL4rSGzbkDJlEaNJ5sH87_wGCd2usVCln2IYZW0scSPLfM_abN_e9IiJiZUW0LBV2SyKnsTyXPAvCBJvlBCCWgF_D1gupZ0kbk7D0VB4tNepNqpHljzaw2ah9YlcAH5Jp-OMlsK1qLPfW0fdXO5xb8Y23fn77mG9HtKkJBZUz8WYHXQDxHReW2dWPUthUq490SkT2f8tg3CHaU"),
    ("es_selae_ejecutivos_2024.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE1JH_aWFPsYEkRqwXxDkqv6Uw4l2QaJTRKCcYfEyLXcO_KhOA_ovEsoI7QL0wEG0R-j3CX0Zl8fwerRx8IiGW02iQM1f_rpV-_q81RTURH55OfbGiOxuu_f899-Xxfw4wh6hRQYw5EIq_d2BKz1p4hYS4ab4xpCWnwDNBcoLfbc52dn7_mKdyNl2Zizr15LYp94PCUGHArTUOPL2G-bkeIBANgSd5G_lMiRbc="),
    ("es_dgoj_memoria_portal.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGvOlthU7ig1iFypLUQANavfAmOjmC-3aXRvYy0sEU5MkzomyynSyyMeifJrzIjJBsnj5DXG2qm6wqmAecqFH4Q5hvUdMjBvs_VK8V_NBdrrNmoWxKZ33nSDiX7JCMt"),
    ("au_tlc_ar_2024.bin", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFdNllVsQUb3Ofb-MdWsdy_9NopSAhCe96Z6WRDiaZVDxQ7j8O86VHxrE3qeENE3ahidNs_ui8tB3WJWIBWAjOU_BNsjV58s6qQP6IHLUPsx7ZKXYuojloSJ_i3XiZ859BKGPOD9xCCTTfMc-JzfFQWiEP1g8zexy5rmArwbultptVXJOcd9luU0pC74hl067qG2GQLHRUrE54ljXk5pC1AdpHnyA0v2o_gazbRtv4Kst5vWTC7qNZtX4GYbL2hNBQsuwn8FM_SaSI2"),
    ("uk_national_lottery_wiki.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEpUULWAsly0HG8vA31TjXMkwvf_8xV_L6gruR79g5Gqy1DzEoH1FKAUGmn_d9ftlRX2-e83tzm4xqFnfsArJN1ypnf9sYSk1FODuOxNTbYHHjzrKcvoSEtzCCGbVGZYGDTAo-sRLUJLFazxFf9w5to-rkHqw=="),
    ("kr_lotto_2024_sales.html", "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF0hauJTcjmRb7rFaXnylNoN0tdnSdU5Dn1v1RCOXCZK-S9iivunwHog7YYh4hvkzLcdXzUyTgtF6qgwqnl997_EkdIKZ2gHMRPCNua_G2js4L-bdCGeyDrrjSMA_38joEorLkk-PW1Zs7yiefl-N7r-Ml-Ew=="),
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
