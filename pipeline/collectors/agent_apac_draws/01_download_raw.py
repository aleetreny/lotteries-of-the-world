"""Step 1: Download all verified raw APAC lottery datasets into data/raw/agent_apac_draws/.

Every raw file is stored unmodified (or as raw page-capture JSONL for paginated HTML)
and logged in download_manifest_raw.json with exact URL, HTTP status, bytes, and SHA-256.
"""

from __future__ import annotations

import concurrent.futures
import gzip
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
from pipeline.schema import sha256_file, utc_now_iso

RAW_DIR = REPO_ROOT / "data" / "raw" / "agent_apac_draws"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
}

DIRECT_DOWNLOADS: list[dict[str, Any]] = [
    # 1. South Korea - Donghaeng Lottery Lotto 6/45 (smok95/lotto mirror of official DHLottery API)
    {
        "source_id": "agent_apac_draws_kr_lotto645_smok95",
        "subdir": "kr",
        "filename": "smok95_lotto645_all.json",
        "title": "South Korea Donghaeng Lottery Lotto 6/45 Historical Draws (smok95/lotto)",
        "url": "https://raw.githubusercontent.com/smok95/lotto/main/results/all.json",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (smok95/lotto)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete Lotto 6/45 draws from Draw 1 (2002-12-07) mirrored from dhlottery.co.kr official API.",
    },
    # 2. China - 17500.cn complete historical archives (SSQ, DLT, CWL 3D, CSL PL3, CSL PL5)
    {
        "source_id": "agent_apac_draws_cn_ssq_17500",
        "subdir": "cn",
        "filename": "17500_ssq_asc.txt",
        "title": "China Welfare Lottery Double Color Ball (Shuangseqiu / SSQ) Complete Archive 2003-2026",
        "url": "https://data.17500.cn/ssq_asc.txt",
        "license_or_terms": "Official Public Draw Results (Facts) via 17500.cn archive",
        "zenodo_tier": "public_facts_only",
        "notes": "CWL SSQ (6/33+1/16) from draw 2003001 (2003-02-23) with drawn order, sales, prize pool, and tier winners.",
    },
    {
        "source_id": "agent_apac_draws_cn_dlt_17500",
        "subdir": "cn",
        "filename": "17500_dlt_asc.txt",
        "title": "China Sports Lottery Super Lotto (Daletou / DLT) Complete Archive 2007-2026",
        "url": "https://data.17500.cn/dlt_asc.txt",
        "license_or_terms": "Official Public Draw Results (Facts) via 17500.cn archive",
        "zenodo_tier": "public_facts_only",
        "notes": "CSL DLT (5/35+2/12) from draw 07001 (2007-05-30) with sales, jackpot pool, and tier winners.",
    },
    {
        "source_id": "agent_apac_draws_cn_3d_17500",
        "subdir": "cn",
        "filename": "17500_3d_asc.txt",
        "title": "China Welfare Lottery 3D Daily Digits Complete Archive 2002-2026",
        "url": "https://data.17500.cn/3d_asc.txt",
        "license_or_terms": "Official Public Draw Results (Facts) via 17500.cn archive",
        "zenodo_tier": "public_facts_only",
        "notes": "CWL 3D daily 3-digit lottery from 2002-01-01.",
    },
    {
        "source_id": "agent_apac_draws_cn_pl3_17500",
        "subdir": "cn",
        "filename": "17500_pl3_asc.txt",
        "title": "China Sports Lottery Arrange 3 (PaiLie 3) Complete Archive 2004-2026",
        "url": "https://data.17500.cn/pl3_asc.txt",
        "license_or_terms": "Official Public Draw Results (Facts) via 17500.cn archive",
        "zenodo_tier": "public_facts_only",
        "notes": "CSL PL3 daily 3-digit lottery from 2004-11-14.",
    },
    {
        "source_id": "agent_apac_draws_cn_pl5_17500",
        "subdir": "cn",
        "filename": "17500_pl5_asc.txt",
        "title": "China Sports Lottery Arrange 5 (PaiLie 5) Complete Archive 2004-2026",
        "url": "https://data.17500.cn/pl5_asc.txt",
        "license_or_terms": "Official Public Draw Results (Facts) via 17500.cn archive",
        "zenodo_tier": "public_facts_only",
        "notes": "CSL PL5 daily 5-digit lottery from 2004-11-14.",
    },
    # 3. Australia - Official Lotterywest CSV exports mirrored in gitburn88/lotto (GPL-3.0)
    {
        "source_id": "agent_apac_draws_au_oz_lotto",
        "subdir": "au",
        "filename": "oz-lotto.csv",
        "title": "Australia Oz Lotto Historical Draws 1994-2024 (Lotterywest CSV via gitburn88/lotto)",
        "url": "https://raw.githubusercontent.com/gitburn88/lotto/main/oz-lotto.csv",
        "license_or_terms": "GPL-3.0 repo / Official Public Draw Results (Lotterywest)",
        "zenodo_tier": "public_facts_only",
        "notes": "Draw #1 (1994-02-22) through #1609 (2024-12-17); covers 6/45 -> 7/45 -> 7/47 transitions with drawn order and divisions.",
    },
    {
        "source_id": "agent_apac_draws_au_powerball",
        "subdir": "au",
        "filename": "powerball.csv",
        "title": "Australia Powerball Historical Draws 1996-2024 (Lotterywest CSV via gitburn88/lotto)",
        "url": "https://raw.githubusercontent.com/gitburn88/lotto/main/powerball.csv",
        "license_or_terms": "GPL-3.0 repo / Official Public Draw Results (Lotterywest)",
        "zenodo_tier": "public_facts_only",
        "notes": "Draw #1 (1996-05-23) through #1491 (2024-12-12); covers 5/45+1/45 -> 6/40+1/20 -> 7/35+1/20 transitions.",
    },
    {
        "source_id": "agent_apac_draws_au_saturday_lotto",
        "subdir": "au",
        "filename": "saturday-lotto.csv",
        "title": "Australia Saturday Lotto / TattsLotto Historical Draws 1986-2024 (Lotterywest CSV via gitburn88/lotto)",
        "url": "https://raw.githubusercontent.com/gitburn88/lotto/main/saturday-lotto.csv",
        "license_or_terms": "GPL-3.0 repo / Official Public Draw Results (Lotterywest)",
        "zenodo_tier": "public_facts_only",
        "notes": "Draw #553 (1986-11-08) through #4529 (2024-12-14); 6/45 + 2 supplementary.",
    },
    {
        "source_id": "agent_apac_draws_au_set_for_life",
        "subdir": "au",
        "filename": "set-for-life.csv",
        "title": "Australia Set for Life Historical Draws 2015-2024 (Lotterywest CSV via gitburn88/lotto)",
        "url": "https://raw.githubusercontent.com/gitburn88/lotto/main/set-for-life.csv",
        "license_or_terms": "GPL-3.0 repo / Official Public Draw Results (Lotterywest)",
        "zenodo_tier": "public_facts_only",
        "notes": "Draw #1 (2015-08-07) through #3422 (2024-12-18); covers 8/37+2 -> 7/44+2 transition.",
    },
    # 4. New Zealand - Lotto NZ & Powerball NZ (1987-2026) via Callam7/LottoPipeline SQLite
    {
        "source_id": "agent_apac_draws_nz_lotto_db",
        "subdir": "nz",
        "filename": "callam7_lotto_nz.db",
        "title": "New Zealand Lotto & Powerball Complete Historical Draws 1987-2026 (Callam7/LottoPipeline)",
        "url": "https://raw.githubusercontent.com/Callam7/LottoPipeline/main/lotto.db",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (Callam7/LottoPipeline)",
        "zenodo_tier": "public_facts_only",
        "notes": "Draws #1 (1987-08-01) through #2629 (2026-10-10); includes drawn order, bonus ball, and Powerball across 1/8 -> 1/10 -> 1/14 regimes.",
    },
    # 5. Japan - Loto 6, Loto 7, Mini Loto (thekyo.jp Shift-JIS CSVs since inception)
    {
        "source_id": "agent_apac_draws_jp_loto6_thekyo",
        "subdir": "jp",
        "filename": "thekyo_loto6.csv",
        "title": "Japan Loto 6 Complete Historical Draws 2000-2026 (thekyo.jp CSV)",
        "url": "https://loto6.thekyo.jp/data/loto6.csv",
        "license_or_terms": "Official Public Draw Results (Facts) via thekyo.jp",
        "zenodo_tier": "public_facts_only",
        "notes": "Shift-JIS CSV from Draw #1 (2000-10-05) with 6/43 + 1 bonus, winner counts, payouts, and carryover.",
    },
    {
        "source_id": "agent_apac_draws_jp_loto7_thekyo",
        "subdir": "jp",
        "filename": "thekyo_loto7.csv",
        "title": "Japan Loto 7 Complete Historical Draws 2013-2026 (thekyo.jp CSV)",
        "url": "https://loto7.thekyo.jp/data/loto7.csv",
        "license_or_terms": "Official Public Draw Results (Facts) via thekyo.jp",
        "zenodo_tier": "public_facts_only",
        "notes": "Shift-JIS CSV from Draw #1 (2013-04-05) with 7/37 + 2 bonus, winner counts, payouts, and carryover.",
    },
    {
        "source_id": "agent_apac_draws_jp_miniloto_thekyo",
        "subdir": "jp",
        "filename": "thekyo_miniloto.csv",
        "title": "Japan Mini Loto Complete Historical Draws 1999-2026 (thekyo.jp CSV)",
        "url": "https://miniloto.thekyo.jp/data/miniloto.csv",
        "license_or_terms": "Official Public Draw Results (Facts) via thekyo.jp",
        "zenodo_tier": "public_facts_only",
        "notes": "Shift-JIS CSV from Draw #1 (1999-04-13) with 5/31 + 1 bonus, winner counts, and payouts.",
    },
    # 6. Hong Kong - Mark Six (HKJC) via icelam + kenchudigital (1993-2026)
    {
        "source_id": "agent_apac_draws_hk_marksix_icelam",
        "subdir": "hk",
        "filename": "icelam_marksix_all.json",
        "title": "Hong Kong Mark Six Historical Draws 1993-2026 (icelam/mark-six-data-visualization)",
        "url": "https://raw.githubusercontent.com/icelam/mark-six-data-visualization/master/data/all.json",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (icelam)",
        "zenodo_tier": "public_facts_only",
        "notes": "HKJC Mark Six results from 1993-01-05 to 2026-01 including 6/45 -> 6/47 -> 6/49 regimes and prize dividends.",
    },
    {
        "source_id": "agent_apac_draws_hk_marksix_kenchu",
        "subdir": "hk",
        "filename": "kenchu_marksix_data.json",
        "title": "Hong Kong Mark Six Historical Draws Supplement to mid-2026 (kenchudigital/ML-SixMark-Lab)",
        "url": "https://raw.githubusercontent.com/kenchudigital/ML-SixMark-Lab/main/data/data.json",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (kenchudigital)",
        "zenodo_tier": "public_facts_only",
        "notes": "Supplements Mark Six draws through June 2026.",
    },
    # 7. Singapore Pools - Toto & 4D (playingmeow/SingaporePools updated 2026-12-22)
    {
        "source_id": "agent_apac_draws_sg_toto",
        "subdir": "sg",
        "filename": "singapore_toto_prizes.csv",
        "title": "Singapore Pools TOTO Historical Draws (playingmeow/SingaporePools)",
        "url": "https://raw.githubusercontent.com/playingmeow/SingaporePools/main/toto_prizes.csv",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (playingmeow/SingaporePools)",
        "zenodo_tier": "public_facts_only",
        "notes": "Covers Singapore Pools TOTO across 6/45 -> 6/49 (Oct 2014) transition through Dec 2026.",
    },
    {
        "source_id": "agent_apac_draws_sg_4d",
        "subdir": "sg",
        "filename": "singapore_4d_prizes.csv",
        "title": "Singapore Pools 4D Historical Draws 1986-2026 (playingmeow/SingaporePools)",
        "url": "https://raw.githubusercontent.com/playingmeow/SingaporePools/main/4d_prizes.csv",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (playingmeow/SingaporePools)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete Singapore Pools 4D prize draws from May 1986 through Dec 2026.",
    },
    # 8. Philippines - PCSO (lottolens CC-BY-4.0 + kimken147 daily 2026 mirror)
    {
        "source_id": "agent_apac_draws_ph_pcso_lottolens",
        "subdir": "ph",
        "filename": "lottolens_verified_pcso_snapshot.csv",
        "title": "Philippines PCSO Verified Historical Draw Results (LottoLens PH Public Data, CC-BY-4.0)",
        "url": "https://raw.githubusercontent.com/remo65588-boop/lottolens-ph-public-data/main/data/verified-pcso-draw-results-snapshot.csv",
        "license_or_terms": "CC BY 4.0",
        "zenodo_tier": "open_cc",
        "notes": "Frictionless Tabular Data Package of verified PCSO draws (6/58, 6/55, 6/49, 6/45, 6/42, 6D, 4D, Swertres, EZ2).",
    },
    {
        "source_id": "agent_apac_draws_ph_pcso_658",
        "subdir": "ph",
        "filename": "kimken_pcso_6-58.json",
        "title": "Philippines PCSO Ultra Lotto 6/58 Draws through Dec 2026 (kimken147/pcso-results-data)",
        "url": "https://raw.githubusercontent.com/kimken147/pcso-results-data/main/data/results/6-58.json",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (kimken147)",
        "zenodo_tier": "public_facts_only",
        "notes": "PCSO Ultra Lotto 6/58 draws updated through Dec 2026.",
    },
    {
        "source_id": "agent_apac_draws_ph_pcso_655",
        "subdir": "ph",
        "filename": "kimken_pcso_6-55.json",
        "title": "Philippines PCSO Grand Lotto 6/55 Draws through Dec 2026 (kimken147/pcso-results-data)",
        "url": "https://raw.githubusercontent.com/kimken147/pcso-results-data/main/data/results/6-55.json",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (kimken147)",
        "zenodo_tier": "public_facts_only",
        "notes": "PCSO Grand Lotto 6/55 draws updated through Dec 2026.",
    },
    {
        "source_id": "agent_apac_draws_ph_pcso_649",
        "subdir": "ph",
        "filename": "kimken_pcso_6-49.json",
        "title": "Philippines PCSO Super Lotto 6/49 Draws through Dec 2026 (kimken147/pcso-results-data)",
        "url": "https://raw.githubusercontent.com/kimken147/pcso-results-data/main/data/results/6-49.json",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (kimken147)",
        "zenodo_tier": "public_facts_only",
        "notes": "PCSO Super Lotto 6/49 draws updated through Dec 2026.",
    },
    {
        "source_id": "agent_apac_draws_ph_pcso_645",
        "subdir": "ph",
        "filename": "kimken_pcso_6-45.json",
        "title": "Philippines PCSO Mega Lotto 6/45 Draws through Dec 2026 (kimken147/pcso-results-data)",
        "url": "https://raw.githubusercontent.com/kimken147/pcso-results-data/main/data/results/6-45.json",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (kimken147)",
        "zenodo_tier": "public_facts_only",
        "notes": "PCSO Mega Lotto 6/45 draws updated through Dec 2026.",
    },
    {
        "source_id": "agent_apac_draws_ph_pcso_642",
        "subdir": "ph",
        "filename": "kimken_pcso_6-42.json",
        "title": "Philippines PCSO Lotto 6/42 Draws through Dec 2026 (kimken147/pcso-results-data)",
        "url": "https://raw.githubusercontent.com/kimken147/pcso-results-data/main/data/results/6-42.json",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (kimken147)",
        "zenodo_tier": "public_facts_only",
        "notes": "PCSO Lotto 6/42 draws updated through Dec 2026.",
    },
    # 9. Vietnam - Vietlott (vietvudanh/vietlott-data, MIT, updated 2026-12-22)
    {
        "source_id": "agent_apac_draws_vn_vietlott_645",
        "subdir": "vn",
        "filename": "vietlott_power645.jsonl",
        "title": "Vietnam Vietlott Mega 6/45 Historical Draws 2016-2026 (vietvudanh/vietlott-data, MIT)",
        "url": "https://raw.githubusercontent.com/vietvudanh/vietlott-data/main/data/power645.jsonl",
        "license_or_terms": "MIT",
        "zenodo_tier": "open_cc",
        "notes": "Complete Vietlott Mega 6/45 archive from July 2016 through Dec 2026.",
    },
    {
        "source_id": "agent_apac_draws_vn_vietlott_655",
        "subdir": "vn",
        "filename": "vietlott_power655.jsonl",
        "title": "Vietnam Vietlott Power 6/55 Historical Draws 2017-2026 (vietvudanh/vietlott-data, MIT)",
        "url": "https://raw.githubusercontent.com/vietvudanh/vietlott-data/main/data/power655.jsonl",
        "license_or_terms": "MIT",
        "zenodo_tier": "open_cc",
        "notes": "Complete Vietlott Power 6/55 (6/55 + 1 bonus ball) archive from Aug 2017 through Dec 2026.",
    },
    {
        "source_id": "agent_apac_draws_vn_vietlott_535",
        "subdir": "vn",
        "filename": "vietlott_power535.jsonl",
        "title": "Vietnam Vietlott Lotto 5/35 Historical Draws (vietvudanh/vietlott-data, MIT)",
        "url": "https://raw.githubusercontent.com/vietvudanh/vietlott-data/main/data/power535.jsonl",
        "license_or_terms": "MIT",
        "zenodo_tier": "open_cc",
        "notes": "Vietlott 5/35 matrix draw archive.",
    },
    {
        "source_id": "agent_apac_draws_vn_vietlott_3d",
        "subdir": "vn",
        "filename": "vietlott_3d.jsonl",
        "title": "Vietnam Vietlott Max 3D Historical Draws (vietvudanh/vietlott-data, MIT)",
        "url": "https://raw.githubusercontent.com/vietvudanh/vietlott-data/main/data/3d.jsonl",
        "license_or_terms": "MIT",
        "zenodo_tier": "open_cc",
        "notes": "Vietlott Max 3D digits draw archive.",
    },
    # 10. Thailand - Government Lottery Office (GLO)
    {
        "source_id": "agent_apac_draws_th_glo_heart",
        "subdir": "th",
        "filename": "heart_thai_lotto.csv",
        "title": "Thailand Government Lottery Office (GLO) Historical Draws (heart/Data-Set-Thai-Lotto)",
        "url": "https://raw.githubusercontent.com/heart/Data-Set-Thai-Lotto/master/lotto.csv",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (heart/Data-Set-Thai-Lotto)",
        "zenodo_tier": "public_facts_only",
        "notes": "Bimonthly 6-digit Thai Government Lottery draws (1st & 16th of each month) including 1st prize and last-2/3-digit prizes.",
    },
    {
        "source_id": "agent_apac_draws_th_glo_hf",
        "subdir": "th",
        "filename": "hf_antdpu_thai_lotto.csv",
        "title": "Thailand Government Lottery Results Dataset (HuggingFace ANTDPU, MIT)",
        "url": "https://huggingface.co/datasets/ANTDPU/ThaiGovernmentLotteryResults/resolve/main/lotto.csv",
        "license_or_terms": "MIT",
        "zenodo_tier": "open_cc",
        "notes": "MIT-licensed Thai GLO cross-check & historical supplement.",
    },
    # 11. Malaysia - Magnum 4D (arun-ks/Malaysia-4DMagnumAnalysis, 10MB)
    {
        "source_id": "agent_apac_draws_my_magnum_4d",
        "subdir": "my",
        "filename": "magnum_4d_winning_history.csv",
        "title": "Malaysia Magnum 4D Complete Historical Draws (arun-ks/Malaysia-4DMagnumAnalysis)",
        "url": "https://raw.githubusercontent.com/arun-ks/Malaysia-4DMagnumAnalysis/main/winning_history_4D_Magnum.csv",
        "license_or_terms": "Official Public Draw Results (Facts) via GitHub mirror (arun-ks)",
        "zenodo_tier": "public_facts_only",
        "notes": "Multi-decade Malaysia Magnum 4D draw history through Sep 2026.",
    },
]


def download_one(item: dict[str, Any]) -> dict[str, Any]:
    out_dir = RAW_DIR / item["subdir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / item["filename"]

    for attempt in range(3):
        try:
            r = requests.get(item["url"], headers=HEADERS, timeout=45)
            if r.status_code == 200 and len(r.content) > 100:
                out_path.write_bytes(r.content)
                return {
                    **item,
                    "status": "ok",
                    "http_status": r.status_code,
                    "local_path": str(out_path.relative_to(REPO_ROOT)),
                    "file_bytes": out_path.stat().st_size,
                    "sha256": sha256_file(out_path),
                    "accessed_at": utc_now_iso(),
                }
            else:
                last_err = f"HTTP {r.status_code} ({len(r.content)} bytes)"
        except Exception as exc:
            last_err = str(exc)
        time.sleep(1.5 * (attempt + 1))

    return {
        **item,
        "status": "error",
        "error": last_err,
        "accessed_at": utc_now_iso(),
    }


def main() -> None:
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(download_one, item) for item in DIRECT_DOWNLOADS]
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            results.append(res)
            if res["status"] == "ok":
                print(
                    f"[OK ] {res['source_id']:38s} {res['file_bytes']:10,d} B  {res['local_path']}"
                )
            else:
                print(f"[ERR] {res['source_id']:38s} {res.get('error')}")

    results.sort(key=lambda x: x["source_id"])
    log_path = RAW_DIR / "download_log.json"
    log_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    ok_bytes = sum(r.get("file_bytes", 0) for r in results if r["status"] == "ok")
    ok_cnt = sum(1 for r in results if r["status"] == "ok")
    print(f"\nDownloaded {ok_cnt}/{len(results)} files ({ok_bytes / (1024*1024):.2f} MB) -> {log_path}")


if __name__ == "__main__":
    main()
