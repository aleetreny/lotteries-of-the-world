"""Download iconic multi-decade US state draw archives from lotterycorner.com (+ existing lottery.net CA 1986-2017).

Covers landmark multi-decade US state lotteries:
- California SuperLotto Plus (1986-2026, 41 years! Preserves 1986-2017 lottery.net + adds 2026 lotterycorner tail)
- California Fantasy 5 (1992-2026, 35 years!)
- Pennsylvania Pick 3 / Daily Number Evening (1977-2026, 50 years incl. April 24, 1980 6-6-6 Triple Six Fix!)
- Pennsylvania Cash 5 (1992-2026, 35 years!) & Match 6 Lotto
- New Jersey Pick-6 (1980-2026, 47 years!) & Jersey Cash 5 (1992-2026, 35 years!)
- Illinois Lotto (1983-2026, 44 years!)
- Colorado Lotto+ (1989-2026, 38 years!)
- Georgia Fantasy 5 (1994-2026, 33 years!)
- Michigan Fantasy 5 (2004-2026, 23 years!) & Classic Lotto 47 (2005-2026, 22 years!)
- Ohio Classic Lotto (2007-2026, 20 years!) & Rolling Cash 5 (2004-2026, 23 years!)
"""

from __future__ import annotations

import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w2_americas_draws_expansion"
RAW_DIR = DATA_RAW / AGENT_SLUG / "us_archives"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,*/*",
}


def make_session() -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    return s


def fetch_html(session: requests.Session, url: str, timeout: int = 30) -> str:
    for attempt in range(1, 4):
        try:
            r = session.get(url, timeout=timeout)
            if r.status_code == 404:
                return ""
            r.raise_for_status()
            return r.text
        except Exception:
            if attempt == 3:
                return ""
            time.sleep(1.5 * attempt)
    return ""


def parse_lotterycorner_year(html: str) -> list[dict[str, Any]]:
    """Parse lotterycorner.com yearly archive list (<li class="lgh-row">).

    Splits on <li class="lgh-row" rather than matching non-greedy </li> so nested
    <li class="lcp-ball ..."> elements are NEVER truncated!
    """
    rows: list[dict[str, Any]] = []
    if not html or 'class="lgh-row"' not in html:
        return rows
    parts = re.split(r'<li class="lgh-row"[^>]*>', html)[1:]
    for raw_block in parts:
        # Stop at the end of the balls container (</ul></div></div></li>) or next section
        end_idx = raw_block.find("</ul></div></div>")
        block = raw_block[: end_idx + 17] if end_idx != -1 else raw_block[:3000]
        tm = re.search(r'<time[^>]*dateTime="(\d{4}-\d{2}-\d{2})"', block, re.I)
        if not tm:
            continue
        iso_date = tm.group(1)
        main_balls: list[int] = []
        bonus_balls: list[int] = []
        extra_info: dict[str, Any] = {}
        for btype, val in re.findall(
            r'<li[^>]*data-ball="([^"]*)"[^>]*>\s*(?:<span[^>]*>)?\s*([^<]+?)\s*(?:</span>)?\s*</li>',
            block,
            re.S | re.I,
        ):
            v = val.strip()
            b_l = btype.lower()
            if not re.fullmatch(r"\d+", v):
                extra_info[b_l] = v
                continue
            n = int(v)
            if b_l == "standard":
                main_balls.append(n)
            elif any(k in b_l for k in ("multi", "xtra", "play", "doubler")):
                extra_info[b_l] = n
            else:
                bonus_balls.append(n)
        if not main_balls:
            continue
        rec: dict[str, Any] = {
            "draw_date": iso_date,
            "main": main_balls,
            "bonus": bonus_balls,
        }
        if extra_info:
            rec["extra"] = extra_info
        rows.append(rec)
    return rows


def collect_lc(
    sid: str,
    fname: str,
    title: str,
    slug: str,
    years: list[int],
    registry: list[dict[str, Any]],
) -> None:
    url_template = f"https://www.lotterycorner.com/{slug}/{{year}}"
    out = RAW_DIR / fname
    # Only skip if file exists and has real draws (>1000 bytes)
    if out.exists() and out.stat().st_size > 1000:
        dedup = json.loads(out.read_text(encoding="utf-8")).get("draws", [])
    else:
        all_rows: list[dict[str, Any]] = []

        def fetch_yr(yr: int) -> list[dict[str, Any]]:
            s = make_session()
            html = fetch_html(s, url_template.format(year=yr), timeout=30)
            return parse_lotterycorner_year(html)

        with ThreadPoolExecutor(max_workers=6) as ex:
            futs = {ex.submit(fetch_yr, y): y for y in years}
            for fut in as_completed(futs):
                try:
                    all_rows.extend(fut.result())
                except Exception as exc:
                    print(f"    [WARN] {sid} {futs[fut]}: {exc}", flush=True)

        seen = set()
        dedup = []
        for r in sorted(all_rows, key=lambda x: x["draw_date"]):
            k = (r["draw_date"], tuple(r["main"]), tuple(r.get("bonus", [])))
            if k not in seen:
                seen.add(k)
                dedup.append(r)
        if not dedup:
            print(f"  [SKIP-EMPTY] {fname} ({slug})", flush=True)
            if out.exists():
                out.unlink()
            return
        out.write_text(
            json.dumps({"source_id": sid, "url_template": url_template, "draws": dedup}, ensure_ascii=False),
            encoding="utf-8",
        )

    first_d = dedup[0]["draw_date"] if dedup else None
    last_d = dedup[-1]["draw_date"] if dedup else None
    print(f"  [OK] {fname:36s} | {len(dedup):6d} draws ({first_d}..{last_d}) | {out.stat().st_size:,} B", flush=True)
    registry.append({
        "source_id": sid,
        "title": title,
        "url": url_template.format(year=years[-1]),
        "local_path": str(out.relative_to(REPO_ROOT)),
        "sha256": sha256_file(out),
        "file_bytes": out.stat().st_size,
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Public Draw Results (Facts; compiled via LotteryCorner historical archive)",
        "zenodo_tier": "public_facts_only",
        "notes": f"Multi-decade US state yearly archive ({first_d} to {last_d}, {len(dedup)} draws).",
    })


def main() -> None:
    # Remove any 0-draw stub files from earlier lottery.net rate-limit run
    for stub in list(RAW_DIR.glob("*.json")):
        if stub.name.startswith("_"):
            continue
        if stub.stat().st_size < 500:
            stub.unlink()

    registry: list[dict[str, Any]] = []

    # Preserve already-downloaded California SuperLotto 1986-2017 from lottery.net
    ca_ln = RAW_DIR / "ca_superlotto_1986_2026_ln.json"
    if ca_ln.exists() and ca_ln.stat().st_size > 10000:
        d_ca = json.loads(ca_ln.read_text(encoding="utf-8")).get("draws", [])
        print(f"  [KEEP] {ca_ln.name:34s} | {len(d_ca):6d} draws ({d_ca[0]['draw_date']}..{d_ca[-1]['draw_date']}) | {ca_ln.stat().st_size:,} B", flush=True)
        registry.append({
            "source_id": "w2_ca_superlotto_ln",
            "title": "California Lottery — SuperLotto / SuperLotto Plus Historical Archive (1986-2017, pre-SuperLotto Plus + overlap)",
            "url": "https://www.lottery.net/california/superlotto-plus/numbers/1986",
            "local_path": str(ca_ln.relative_to(REPO_ROOT)),
            "sha256": sha256_file(ca_ln),
            "file_bytes": ca_ln.stat().st_size,
            "accessed_at": utc_now_iso(),
            "license_or_terms": "Public Draw Results (Facts; compiled via Lottery.net historical archive)",
            "zenodo_tier": "public_facts_only",
            "notes": f"Covers 1986-10-18 to 2017-12-30 ({len(d_ca)} draws), including all early 6/49, 6/53, and 6/51 regimes.",
        })

    print("\n=== LOTTERYCORNER MULTI-DECADE US STATE ARCHIVES ===", flush=True)
    specs = [
        ("w2_pa_pick3_lc", "pa_pick3_evening_1977_2026.json",
         "Pennsylvania Lottery — Pick 3 (The Daily Number) Evening Complete Archive (1977-2026, incl. 1980 Triple Six Fix)",
         "pa/pick-3-evening", list(range(1977, 2027))),
        ("w2_ca_fantasy5_lc", "ca_fantasy5_1992_2026.json",
         "California Lottery — Fantasy 5 Complete Historical Archive (1992-2026)",
         "ca/fantasy-5", list(range(1992, 2027))),
        ("w2_ca_superlotto_2026_lc", "ca_superlotto_2026_lc.json",
         "California Lottery — SuperLotto Plus 2026 Tail Extension",
         "ca/superlotto-plus", [2026]),
        ("w2_nj_pick6_lc", "nj_pick6_1980_2026.json",
         "New Jersey Lottery — Pick-6 Complete Historical Archive (1980-2026)",
         "nj/pick-6", list(range(1980, 2027))),
        ("w2_nj_cash5_lc", "nj_cash5_1992_2026.json",
         "New Jersey Lottery — Jersey Cash 5 Complete Historical Archive (1992-2026)",
         "nj/jersey-cash-5", list(range(1992, 2027))),
        ("w2_il_lotto_lc", "il_lotto_1983_2026.json",
         "Illinois Lottery — Illinois Lotto Complete Historical Archive (1983-2026)",
         "il/lotto", list(range(1983, 2027))),
        ("w2_co_lotto_lc", "co_lotto_1989_2026.json",
         "Colorado Lottery — Colorado Lotto+ Complete Historical Archive (1989-2026)",
         "co/lotto", list(range(1989, 2027))),
        ("w2_ga_fantasy5_lc", "ga_fantasy5_1994_2026.json",
         "Georgia Lottery — Fantasy 5 Complete Historical Archive (1994-2026)",
         "ga/fantasy-5", list(range(1994, 2027))),
        ("w2_pa_cash5_lc", "pa_cash5_1992_2026.json",
         "Pennsylvania Lottery — Cash 5 Complete Historical Archive (1992-2026)",
         "pa/cash-5", list(range(1992, 2027))),
        ("w2_pa_match6_lc", "pa_match6_2004_2026.json",
         "Pennsylvania Lottery — Match 6 Lotto Historical Archive (2004-2026)",
         "pa/match-6", list(range(2004, 2027))),
        ("w2_mi_fantasy5_lc", "mi_fantasy5_2004_2026.json",
         "Michigan Lottery — Fantasy 5 Complete Historical Archive (2004-2026)",
         "mi/fantasy-5", list(range(2004, 2027))),
        ("w2_mi_lotto47_lc", "mi_lotto47_2005_2026.json",
         "Michigan Lottery — Classic Lotto 47 Historical Archive (2005-2026)",
         "mi/classic-lotto-47", list(range(2005, 2027))),
        ("w2_oh_classic_lc", "oh_classic_lotto_2007_2026.json",
         "Ohio Lottery — Classic Lotto Complete Historical Archive (2007-2026)",
         "oh/classic-lotto", list(range(2007, 2027))),
        ("w2_oh_rolling5_lc", "oh_rolling_cash5_2004_2026.json",
         "Ohio Lottery — Rolling Cash 5 Complete Historical Archive (2004-2026)",
         "oh/rolling-cash-5", list(range(2004, 2027))),
    ]
    for sid, fname, title, slug, yrs in specs:
        collect_lc(sid, fname, title, slug, yrs, registry)

    reg_path = RAW_DIR / "_registry_us_archives.json"
    reg_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    tot_mb = sum(x["file_bytes"] for x in registry) / (1024 * 1024)
    print(f"\nUS STATE ARCHIVES COMPLETE: {len(registry)} files, {tot_mb:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
