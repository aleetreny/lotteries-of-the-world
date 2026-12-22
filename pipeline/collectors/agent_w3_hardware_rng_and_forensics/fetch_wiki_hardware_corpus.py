#!/usr/bin/env python3
"""Fetch full Wikipedia extracts (1 title per API request, CC BY-SA 4.0) plus Szrek &
additional manufacturer pages into data/raw/agent_w3_hardware_rng_and_forensics/."""
from __future__ import annotations

import json
import re
import ssl
import time
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path("/Users/alejandrotreny/Proyectos/lottery")
RAW = REPO / "data/raw/agent_w3_hardware_rng_and_forensics"
RAW.mkdir(parents=True, exist_ok=True)
CTX = ssl.create_default_context()
UA = "LotteryAtlasResearch/1.0 (open scientific dataset; Python urllib)"


def fetch_bytes(url: str, timeout: int = 15) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read()


def main() -> None:
    # 1. Fetch Szrek pages & Lotterywest Super 66 / The Lott / Smartplay sitemap links
    for fn, url in [
        ("szrek_trusted_draw.html", "https://szrek.com/products/trusted-draw/"),
        ("szrek_about.html", "https://szrek.com/about-us/"),
        ("szrek_trusted_rng.html", "https://szrek.com/products/trusted-rng-platform/"),
    ]:
        try:
            b = fetch_bytes(url)
            (RAW / fn).write_bytes(b)
            print(f"[OK] {fn}: {len(b)} bytes")
        except Exception as e:
            print(f"[ERR] {fn}: {e}")
        time.sleep(0.15)

    # 2. Fetch 44 Wikipedia articles one-by-one via MediaWiki extracts API
    titles = [
        "Lottery_machine",
        "Powerball",
        "Mega_Millions",
        "EuroMillions",
        "Eurojackpot",
        "National_Lottery_(United_Kingdom)",
        "Premium_Bond",
        "Spanish_Christmas_Lottery",
        "Lotería_Primitiva_de_España",
        "Lotto_6/49",
        "Lotto_Max",
        "SuperEnalotto",
        "Lotto_(Italy)",
        "Lotto_6_aus_49",
        "Mark_Six",
        "TattsLotto",
        "Super_66",
        "Oz_Lotto",
        "Powerball_(Australia)",
        "Loto_(France)",
        "Irish_Lottery",
        "Illinois_Lottery",
        "Double_Color_Ball",
        "China_Sports_Lottery",
        "Lotto_6/45",
        "Mega-Sena",
        "Lotto_(Poland)",
        "South_African_National_Lottery",
        "Lotto_New_Zealand",
        "Singapore_Pools",
        "Takarakuji",
        "Vikinglotto",
        "Cash4Life",
        "Florida_Lottery",
        "New_York_Lottery",
        "Texas_Lottery",
        "California_State_Lottery",
        "Virginia_Lottery",
        "Pennsylvania_Lottery",
        "Michigan_Lottery",
        "Ohio_Lottery",
        "New_Jersey_Lottery",
        "Massachusetts_Lottery",
        "North_Carolina_Education_Lottery",
        "Washington's_Lottery",
        "1980_Pennsylvania_Lottery_scandal",
        "Hot_Lotto_fraud_scandal",
        "Thai_lottery",
        "Philippine_Charity_Sweepstakes_Office",
        "Veikkaus",
        "Svenska_Spel",
        "Norsk_Tipping",
        "Danske_Spil",
        "ONCE_(Spain)",
        "Staatsloterij",
        "Swisslos",
    ]
    bundle = {}
    for t in titles:
        q = urllib.parse.quote(t)
        url = f"https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&titles={q}&format=json&redirects=1"
        try:
            raw = fetch_bytes(url)
            obj = json.loads(raw.decode("utf-8"))
            for pid, pdata in obj.get("query", {}).get("pages", {}).items():
                if int(pid) > 0 and pdata.get("extract"):
                    title = pdata["title"]
                    bundle[title] = {
                        "query_title": t,
                        "pageid": pid,
                        "url": f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}",
                        "extract": pdata["extract"],
                    }
        except Exception as e:
            print(f"[WIKI ERR] {t}: {e}")
        time.sleep(0.08)

    out_path = RAW / "wikipedia_lottery_hardware_extracts.json"
    out_path.write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved {len(bundle)}/{len(titles)} Wikipedia articles to {out_path} ({out_path.stat().st_size:,} bytes)")

    # Print targeted hardware/machine/RNG lines across all fetched articles!
    pat = re.compile(
        r"(smartplay|ryo.?catteau|akanis|wintv|editec|szrek|venus|stresa|pâquerette|paquerette|"
        r"halogen|criterion|saturn|magnum|origin|ernie|guinevere|arthur|lancelot|merlin|excalibur|"
        r"random number generator|\bRNG\b|air.?mix|gravity.?pick|boxwood|rubber|foam|rfid|grams?\b|ball set|"
        r"blindfold|switched to|digital draw|computerized|computerised|quantum|thermal noise|form orange|windmill)",
        re.I,
    )
    for title in sorted(bundle.keys()):
        ext = bundle[title]["extract"]
        hits = [s.strip().replace("\n", " ") for s in re.split(r"(?<=[.!?])\s+", ext) if pat.search(s)]
        if hits:
            print(f"\n[{title}] ({len(hits)} hits)")
            for h in hits[:5]:
                print("  -", h[:260])


if __name__ == "__main__":
    main()
