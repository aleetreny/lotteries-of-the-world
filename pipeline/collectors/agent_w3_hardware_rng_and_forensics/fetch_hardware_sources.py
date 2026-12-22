#!/usr/bin/env python3
"""Fetch and archive primary manufacturer, operator, and authoritative encyclopedia
documentation on lottery draw machines, ball physics, and RNG migrations."""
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
UA = "LotteryAtlasResearch/1.0 (https://github.com/lottery-atlas; open scientific dataset)"


def fetch_bytes(url: str, timeout: int = 15) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read()


def main() -> None:
    targets = [
        ("smartplay_home.html", "https://smartplay.com/"),
        ("smartplay_halogen.html", "https://smartplay.com/products/halogen/"),
        ("smartplay_criterion.html", "https://smartplay.com/products/criterion/"),
        ("smartplay_saturn.html", "https://smartplay.com/products/saturn/"),
        ("smartplay_origin.html", "https://smartplay.com/products/origin/"),
        ("smartplay_balls.html", "https://smartplay.com/products/lottery-balls/"),
        ("akanis_home.html", "https://www.akanis.tech/"),
        ("akanis_machines.html", "https://www.akanis.tech/en/lottery-drawing-machines/"),
        ("ryo_catteau_home.html", "https://www.ryo-catteau.com/en/"),
        ("szrek_home.html", "https://www.szrek.com/"),
        ("szrek_clients.html", "https://www.szrek.com/customers/"),
        ("idquantique_ernie5.html", "https://www.idquantique.com/ernie-5-the-quantum-powered-random-number-generator-for-premium-bonds/"),
        ("lotterywest_super66_faq.html", "https://www.lotterywest.wa.gov.au/games/super66"),
        ("uk_natlot_lotto_machines.html", "https://www.lottery.co.uk/lotto/draw-machines"),
        ("uk_natlot_euromillions_machines.html", "https://www.euro-millions.com/draw-machines"),
        ("uk_natlot_thunderball_machines.html", "https://www.lottery.co.uk/thunderball/draw-machines"),
        ("uk_natlot_setforlife.html", "https://www.lottery.co.uk/set-for-life"),
    ]
    results = []
    for fname, url in targets:
        try:
            data = fetch_bytes(url)
            (RAW / fname).write_bytes(data)
            txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", data.decode("utf-8", "ignore")))
            print(f"[OK] {fname:40s} ({len(data):7d}b) | {txt[:140]}")
            results.append({"file": fname, "url": url, "status": "ok", "bytes": len(data)})
        except Exception as e:
            print(f"[ERR] {fname:40s} | {e}")
            results.append({"file": fname, "url": url, "status": str(e), "bytes": 0})
        time.sleep(0.2)

    # Also fetch authoritative Wikipedia full extracts (CC BY-SA 4.0) for draw-hardware facts!
    wiki_titles = [
        "Lottery_machine",
        "Powerball",
        "Mega_Millions",
        "EuroMillions",
        "Eurojackpot",
        "National_Lottery_(United_Kingdom)",
        "Premium_Bond",
        "Spanish_Christmas_Lottery",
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
        "Washington%27s_Lottery",
        "1980_Pennsylvania_Lottery_scandal",
        "Hot_Lotto_fraud_scandal",
    ]
    wiki_bundle = {}
    for i in range(0, len(wiki_titles), 10):
        batch = "|".join(wiki_titles[i : i + 10])
        api_url = (
            "https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1"
            f"&titles={batch}&format=json&redirects=1"
        )
        try:
            raw_json = fetch_bytes(api_url)
            obj = json.loads(raw_json.decode("utf-8"))
            for pid, pdata in obj.get("query", {}).get("pages", {}).items():
                title = pdata.get("title", "")
                extract = pdata.get("extract", "")
                if extract:
                    wiki_bundle[title] = {
                        "pageid": pid,
                        "url": f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}",
                        "extract": extract,
                    }
            time.sleep(0.2)
        except Exception as e:
            print(f"[WIKI ERR] batch {i}: {e}")

    wiki_path = RAW / "wikipedia_lottery_hardware_extracts.json"
    wiki_path.write_text(json.dumps(wiki_bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved {len(wiki_bundle)} Wikipedia extracts to {wiki_path} ({wiki_path.stat().st_size} bytes)")

    # Print hardware-relevant snippets from key Wikipedia extracts!
    kw_re = re.compile(r"(machine|smartplay|ryo|catteau|akanis|wintv|editec|venus|stresa|halogen|criterion|saturn|guinevere|ernie|rng|random number|drum|ball|rubber|foam|wood|boxwood|gram|ounce|set|audit|blindfold)", re.I)
    for title in sorted(wiki_bundle.keys()):
        ext = wiki_bundle[title]["extract"]
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", ext) if kw_re.search(s)]
        if sents:
            print(f"\n--- WIKI: {title} ({len(sents)} hardware sentences) ---")
            for s in sents[:4]:
                print("  *", s[:240])


if __name__ == "__main__":
    main()
