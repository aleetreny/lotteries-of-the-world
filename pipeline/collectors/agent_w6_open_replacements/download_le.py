"""Meses de LotteryExtreme (sin condiciones de uso) para lo que no traen los archivos de descarga libre."""
import gzip, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
OUT = Path(__file__).resolve().parents[3] / "data/raw/agent_w6_open_replacements/lotteryextreme"
SPECS = {"us_nj_pick_6": ("newjersey/pick6-numbers", "1980-05"), "us_nj_cash_5": ("newjersey/jerseycash5-numbers", "2023-03"), "us_va_cash_5": ("virginia/cash5-results", "2013-06"),
         "us_mi_fantasy_5": ("michigan/fantasy5/numbers", "2023-03"), "us_mi_lotto_47": ("michigan/lotto47/numbers", "2023-03"), "au_weekday_windfall": ("australia/weekday-windfall/results", "2006-05"),
         "au_set_for_life": ("australia/setforlife-results", "2024-12"), "au_powerball": ("australia/powerball-results", "2024-12"), "au_oz_lotto": ("australia/ozlotto-results", "2024-12"),
         "au_saturday_lotto": ("australia/saturdaylotto-results", "2024-12")}
# Sustituyen a combinacionganadora.com, minhngoc.net.vn y nfd.com.tw. Se emparejan por fecha y números con lo que ya había.
MORE = {"es_bonoloto": ("bonoloto/results", "2009-01"), "es_la_primitiva": ("la-primitiva/results", "2009-01"), "gb_thunderball": ("uk/thunderball-results_history", "2019-01"),
        "gb_set_for_life": ("uk/setforlife-results", "2019-03"), "za_powerball": ("south-africa/powerball/results-history", "2022-12"), "hk_mark_six": ("marksix/results", "2026-06"),
        # ExpertLotto quita de sus archivos los sorteos con bolas que ya no existen: lo que falta en estos tres se completa aquí
        "us_tx_cash_five@old": ("texas/cash_five-results", "1995-10"), "us_lotto_texas@old": ("texas/lotto_texas-results", "2003-05"), "us_nj_cash_5@old": ("newjersey/jerseycash5-numbers", "2008-09")}
END = {"es_la_primitiva": "2012-12", "us_tx_cash_five@old": "2018-09", "us_lotto_texas@old": "2006-04", "us_nj_cash_5@old": "2023-02"}
VIET = "https://raw.githubusercontent.com/vietvudanh/vietlott-data/main/data/"      # licencia MIT
def get(j):
    g, path, ym = j
    for i in range(5):
        time.sleep(.3)
        try:
            r = requests.post("https://www.lotteryextreme.com/" + path, data={"tryb": "rokmsc", "_year": ym[:4], "_month": str(int(ym[5:]))} if g[:2] == "es" else {"mode": "month", "year_month": ym}, timeout=25, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36"})
            if r.status_code == 200: return g, ym, re.sub(r"(?s)^.*?</head>", "", r.text)
        except requests.RequestException: pass
        time.sleep(3 * (i + 1))
    print("falla", g, ym); return g, ym, ""
if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(g, p, f"{y}-{m:02d}") for g, (p, a) in {**SPECS, **MORE}.items() if not (OUT / f"{g}.json.gz").exists() for y in range(1980, 2027) for m in range(1, 13) if a <= f"{y}-{m:02d}" <= END.get(g, "2026-12")]
    print(len(jobs)); got = {}
    with ThreadPoolExecutor(4) as ex:
        for g, ym, h in ex.map(get, jobs): got.setdefault(g, {})[ym] = h
    for g, d in got.items():
        with gzip.open(OUT / f"{g}.json.gz", "wt", encoding="utf-8") as f: json.dump(d, f)
    for f in ("power645", "power655"):
        (OUT.parent / f"{f}.jsonl").write_bytes(requests.get(VIET + f + ".jsonl", timeout=60).content)
    print({g: len(d) for g, d in got.items()})
