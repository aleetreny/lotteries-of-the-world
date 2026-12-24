"""Archivos de descarga libre para los juegos cuya lotería prohíbe por escrito copiar su web:
EBAYA (3-digit-lottery.com, 4-digit-lottery.com, lottery-winners-numbers.com: «The files are free to use») y ExpertLotto.com (sin condiciones de uso)."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
OUT = Path(__file__).resolve().parents[3] / "data/raw/agent_w6_open_replacements"
E3 = "connecticut-play-3 dc-3 idaho-pick-3 michigan-daily-3 mississippi-cash-3 new-jersey-pick-3 ohio-pick-3 texas-pick-3 virginia-pick-3".split()
E4 = "connecticut-play-4 dc-4 idaho-pick-4 michigan-daily-4 mississippi-cash-4 new-jersey-pick-4 ohio-pick-4 texas-daily-4 virginia-pick-4".split()
LW = """connecticut-cash-5 connecticut-lotto dc-5 idaho-cash lotto-texas michigan-daily-5 mississippi-cash-pop mississippi-match-5 new-jersey-cash-5 ohio-classic-lotto ohio-pick-5
    ohio-rolling-cash-5 south-dakota-cash texas-all-or-nothing texas-cash-five texas-two-step virginia-bank-a-million virginia-cash-5 virginia-pick-5""".split()
EL = """allornothing_tx cash5_ct cash5_nj cash5_tx cash5_va classic47_mi classiclotto_ct classiclotto_oh daily3_mi daily4_mi daily4_tx dakotacash_sd dc3_dc dc4_dc dc5_dc fantasy5_mi lotto_tx pick3_id pick3_nj pick3_oh
    pick3_tx pick3_va pick4_nj pick4_oh pick4_va pick6_nj play3_ct play4_ct rollingcash5_oh twostep_tx megamillions_multistate""".split()
EL = [f"_usa/{x}" for x in EL] + ["_europe/giocodellotto_it", "_other/baloto_co"] + [f"_australia_and_new_zealand/{x}_au" for x in "lotto ozlotto powerball setforlife setforlife_8_2_37 tattslotto thepools thursdaypowerball".split()]
JOBS = [(f"https://3-digit-lottery.com/download/{x}-results.xlsx", f"ebaya/{x}.xlsx") for x in E3] + [(f"https://4-digit-lottery.com/download/{x}-results.xlsx", f"ebaya/{x}.xlsx") for x in E4] \
     + [(f"https://lottery-winners-numbers.com/download/{x}-results.xlsx", f"ebaya/{x}.xlsx") for x in LW] + [(f"https://www.expertlotto.com/files/lottery/{x}.zip", f"expertlotto/{x.split('/')[1]}.zip") for x in EL]
def get(j):
    u, f = j; p = OUT / f
    if p.exists(): return
    p.parent.mkdir(parents=True, exist_ok=True)
    r = requests.get(u, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
    if r.ok and r.content[:2] == b"PK": p.write_bytes(r.content)
    else: print("falla", u, r.status_code)
if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex: list(ex.map(get, JOBS))
    print(len(list(OUT.rglob("*.xlsx"))), len(list(OUT.rglob("*.zip"))))
