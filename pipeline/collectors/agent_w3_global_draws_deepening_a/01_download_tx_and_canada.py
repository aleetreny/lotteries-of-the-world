"""Download official Texas Lottery CSVs & CC-BY-4.0 Canada lottizen archives.

Strictly writes raw files into data/raw/agent_w3_global_draws_deepening_a/{tx_official,canada_lottizen}/.
"""

from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w3_global_draws_deepening_a"
RAW_TX = DATA_RAW / AGENT_SLUG / "tx_official"
RAW_CA = DATA_RAW / AGENT_SLUG / "canada_lottizen"
RAW_TX.mkdir(parents=True, exist_ok=True)
RAW_CA.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
}

TX_SPECS: list[tuple[str, str, str, str]] = [
    ("w3a_tx_aon_morning", "tx_allornothing_morning.csv",
     "https://www.texaslottery.com/export/sites/lottery/Games/All_or_Nothing/Winning_Numbers/allornothingmorning.csv",
     "Texas Lottery Commission — Official All or Nothing Morning CSV (2012-2026)"),
    ("w3a_tx_aon_day", "tx_allornothing_day.csv",
     "https://www.texaslottery.com/export/sites/lottery/Games/All_or_Nothing/Winning_Numbers/allornothingday.csv",
     "Texas Lottery Commission — Official All or Nothing Day CSV (2012-2026)"),
    ("w3a_tx_aon_evening", "tx_allornothing_evening.csv",
     "https://www.texaslottery.com/export/sites/lottery/Games/All_or_Nothing/Winning_Numbers/allornothingevening.csv",
     "Texas Lottery Commission — Official All or Nothing Evening CSV (2012-2026)"),
    ("w3a_tx_aon_night", "tx_allornothing_night.csv",
     "https://www.texaslottery.com/export/sites/lottery/Games/All_or_Nothing/Winning_Numbers/allornothingnight.csv",
     "Texas Lottery Commission — Official All or Nothing Night CSV (2012-2026)"),
    ("w3a_tx_pick3_morning", "tx_pick3_morning.csv",
     "https://www.texaslottery.com/export/sites/lottery/Games/Pick_3/Winning_Numbers/pick3morning.csv",
     "Texas Lottery Commission — Official Pick 3 Morning CSV (2013-2026)"),
    ("w3a_tx_pick3_day", "tx_pick3_day.csv",
     "https://www.texaslottery.com/export/sites/lottery/Games/Pick_3/Winning_Numbers/pick3day.csv",
     "Texas Lottery Commission — Official Pick 3 Day CSV (2002-2026)"),
    ("w3a_tx_pick3_evening", "tx_pick3_evening.csv",
     "https://www.texaslottery.com/export/sites/lottery/Games/Pick_3/Winning_Numbers/pick3evening.csv",
     "Texas Lottery Commission — Official Pick 3 Evening CSV (2013-2026)"),
    ("w3a_tx_pick3_night", "tx_pick3_night.csv",
     "https://www.texaslottery.com/export/sites/lottery/Games/Pick_3/Winning_Numbers/pick3night.csv",
     "Texas Lottery Commission — Official Pick 3 Night CSV (1993-2026)"),
    ("w3a_tx_daily4_morning", "tx_daily4_morning.csv",
     "https://www.texaslottery.com/export/sites/lottery/Games/Daily_4/Winning_Numbers/daily4morning.csv",
     "Texas Lottery Commission — Official Daily 4 Morning CSV (2013-2026)"),
    ("w3a_tx_daily4_day", "tx_daily4_day.csv",
     "https://www.texaslottery.com/export/sites/lottery/Games/Daily_4/Winning_Numbers/daily4day.csv",
     "Texas Lottery Commission — Official Daily 4 Day CSV (2007-2026)"),
    ("w3a_tx_daily4_evening", "tx_daily4_evening.csv",
     "https://www.texaslottery.com/export/sites/lottery/Games/Daily_4/Winning_Numbers/daily4evening.csv",
     "Texas Lottery Commission — Official Daily 4 Evening CSV (2013-2026)"),
    ("w3a_tx_daily4_night", "tx_daily4_night.csv",
     "https://www.texaslottery.com/export/sites/lottery/Games/Daily_4/Winning_Numbers/daily4night.csv",
     "Texas Lottery Commission — Official Daily 4 Night CSV (2007-2026)"),
]

# All numeric ball/digit Canadian games in lottizen/canada-lottery-draw-history NOT yet imported in Wave 1/2
# (Excludes card-based poker_lotto and duplicate grande_vie which is Quebec's name for daily_grand)
CA_LOTTIZEN_FILES: list[tuple[str, str, str]] = [
    ("w3a_ca_banco", "banco_draws.csv", "Loto-Québec Banco (20/70 Keno, 1989-2026)"),
    ("w3a_ca_bc_extra", "bc_extra_draws.csv", "BCLC BC Extra (4/99, 1992-2026)"),
    ("w3a_ca_bucko", "bucko_draws.csv", "Atlantic Lottery Bucko (5/41, 2015-2026)"),
    ("w3a_ca_on_daily_keno_eve", "daily_keno_draws.csv", "OLG Ontario Daily Keno Evening (20/70, 2014-2026)"),
    ("w3a_ca_on_daily_keno_mid", "daily_keno_midday_draws.csv", "OLG Ontario Daily Keno Midday (20/70, 2014-2026)"),
    ("w3a_ca_on_encore_eve", "encore_draws.csv", "OLG Ontario Encore Evening (7-digit, 2014-2026)"),
    ("w3a_ca_on_encore_mid", "encore_midday_draws.csv", "OLG Ontario Encore Midday (7-digit, 2014-2026)"),
    ("w3a_ca_on_hit_or_miss", "hit_or_miss_draws.csv", "OLG Ontario Hit or Miss (12/24, 2019-2026)"),
    ("w3a_ca_alc_keno", "keno_atlantic_draws.csv", "Atlantic Lottery Keno Atlantic (20/70, 2015-2026)"),
    ("w3a_ca_qc_la_mini", "la_mini_draws.csv", "Loto-Québec La Mini (6-digit, 2013-2026)"),
    ("w3a_ca_on_lightning_lotto", "lightning_lotto_draws.csv", "OLG Ontario Lightning Lotto (5/49+1, 2025-2026)"),
    ("w3a_ca_alc_lotto_4", "lotto_4_draws.csv", "Atlantic Lottery Lotto 4 (4-digit, 2018-2026)"),
    ("w3a_ca_on_megadice", "megadice_draws.csv", "OLG Ontario Mega Dice Lotto (6/39+1, 2013-2026)"),
    ("w3a_ca_on_pick2_eve", "pick_2_draws.csv", "OLG Ontario Pick 2 Evening (2-digit, 2014-2026)"),
    ("w3a_ca_on_pick2_mid", "pick_2_midday_draws.csv", "OLG Ontario Pick 2 Midday (2-digit, 2014-2026)"),
    ("w3a_ca_on_pick3_eve", "pick_3_draws.csv", "OLG Ontario Pick 3 Evening (3-digit, 2014-2026)"),
    ("w3a_ca_on_pick3_mid", "pick_3_midday_draws.csv", "OLG Ontario Pick 3 Midday (3-digit, 2014-2026)"),
    ("w3a_ca_on_pick4_eve", "pick_4_draws.csv", "OLG Ontario Pick 4 Evening (4-digit, 2014-2026)"),
    ("w3a_ca_on_pick4_mid", "pick_4_midday_draws.csv", "OLG Ontario Pick 4 Midday (4-digit, 2014-2026)"),
    ("w3a_ca_on_powerbucks", "powerbucks_draws.csv", "OLG Ontario Powerbucks (6/36, 2025-2026)"),
    ("w3a_ca_qc_extra", "quebec_extra_draws.csv", "Loto-Québec Extra (6/7-digit, 1990-2026)"),
    ("w3a_ca_qc_max", "quebec_max_draws.csv", "Loto-Québec Québec Max (7/49-7/52+1, 2012-2026)"),
    ("w3a_ca_qc_quot2", "quotidienne_2_draws.csv", "Loto-Québec La Quotidienne 2 (2-digit, 2017-2026)"),
    ("w3a_ca_qc_quot3", "quotidienne_3_draws.csv", "Loto-Québec La Quotidienne 3 (3-digit, 1983-2026)"),
    ("w3a_ca_qc_quot4", "quotidienne_4_draws.csv", "Loto-Québec La Quotidienne 4 (4-digit, 1983-2026)"),
    ("w3a_ca_alc_salsa_bingo", "salsa_bingo_draws.csv", "Atlantic Lottery Salsa Bingo (28/75, 2015-2026)"),
    ("w3a_ca_alc_tag", "tag_draws.csv", "Atlantic Lottery Tag (6-digit, 2015-2026)"),
    ("w3a_ca_qc_tout_ou_rien", "tout_ou_rien_draws.csv", "Loto-Québec Tout ou Rien (12/24, 2014-2026)"),
    ("w3a_ca_qc_triplex", "triplex_draws.csv", "Loto-Québec Triplex (5/41, 2007-2026)"),
    ("w3a_ca_wclc_extra", "western_extra_draws.csv", "WCLC Western Extra (7-digit, 2004-2026)"),
    ("w3a_ca_wclc_lightning_lotto", "western_lightning_lotto_draws.csv", "WCLC Western Lightning Lotto (5/49+1, 2024-2026)"),
    ("w3a_ca_wclc_max", "western_max_draws.csv", "WCLC Western Max (7/49-7/52+1, 2013-2026)"),
    ("w3a_ca_wclc_pick2", "western_pick_2_draws.csv", "WCLC Western Pick 2 (2-digit, 2018-2026)"),
    ("w3a_ca_wclc_pick3", "western_pick_3_draws.csv", "WCLC Western Pick 3 (3-digit, 2018-2026)"),
    ("w3a_ca_wclc_pick4", "western_pick_4_draws.csv", "WCLC Western Pick 4 (4-digit, 2018-2026)"),
]


def fetch_bytes(url: str, timeout: int = 45) -> bytes:
    s = requests.Session()
    s.headers.update(HEADERS)
    for attempt in range(1, 4):
        try:
            r = s.get(url, timeout=timeout)
            r.raise_for_status()
            return r.content
        except Exception:
            if attempt == 3:
                raise
            time.sleep(1.5 * attempt)
    raise RuntimeError("unreachable")


def download_one(item: tuple[str, Path, str, str, str, str, str]) -> dict[str, Any]:
    sid, out, url, title, lic, tier, notes = item
    if not (out.exists() and out.stat().st_size > 200):
        data = fetch_bytes(url)
        head = data[:200].decode("utf-8", errors="ignore").lower()
        if "<html" in head or "<!doctype html" in head:
            raise ValueError(f"{sid}: received HTML instead of CSV")
        out.write_bytes(data)
    sz = out.stat().st_size
    n_lines = max(0, len(out.read_text(encoding="utf-8", errors="ignore").splitlines()) - 1)
    print(f"  [OK] {out.name:38s} | {n_lines:6d} lines | {sz:10,d} B", flush=True)
    return {
        "source_id": sid,
        "title": title,
        "url": url,
        "local_path": str(out.relative_to(REPO_ROOT)),
        "sha256": sha256_file(out),
        "file_bytes": sz,
        "accessed_at": utc_now_iso(),
        "license_or_terms": lic,
        "zenodo_tier": tier,
        "notes": notes,
    }


def main() -> None:
    jobs: list[tuple[str, Path, str, str, str, str, str]] = []
    for sid, fname, url, title in TX_SPECS:
        jobs.append((
            sid,
            RAW_TX / fname,
            url,
            title,
            "Official Public Draw Results (Texas Lottery Commission CSV)",
            "public_facts_only",
            "Official Texas Lottery CSV export preserving exact ball drawn order.",
        ))
    for sid, fname, desc in CA_LOTTIZEN_FILES:
        url = f"https://huggingface.co/datasets/lottizen/canada-lottery-draw-history/resolve/main/{fname}"
        jobs.append((
            sid,
            RAW_CA / fname,
            url,
            f"Canada Lottery Draw History (lottizen, CC-BY-4.0) — {desc}",
            "CC BY 4.0",
            "open_cc",
            f"Official-sourced provincial/regional Canadian archive from lottizen/canada-lottery-draw-history ({fname}).",
        ))

    registry: list[dict[str, Any]] = []
    print(f"Downloading {len(TX_SPECS)} Texas official CSVs + {len(CA_LOTTIZEN_FILES)} Canada CC-BY-4.0 CSVs...", flush=True)
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(download_one, j) for j in jobs]
        for fut in as_completed(futs):
            registry.append(fut.result())

    registry.sort(key=lambda x: x["source_id"])
    reg_path = DATA_RAW / AGENT_SLUG / "_registry_tx_canada.json"
    reg_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    tot_mb = sum(x["file_bytes"] for x in registry) / (1024 * 1024)
    print(f"\nTX + CANADA DOWNLOAD COMPLETE: {len(registry)} files, {tot_mb:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
