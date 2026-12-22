#!/usr/bin/env python3
"""
Reproducible Wave-2 Frontier Literature Sweep, Structural-Hole Audit, Forward Snowball,
and 7-Question Adversarial Novelty Kill-Test runner for Lottery Atlas.

Wraps `/Users/alejandrotreny/.gemini/config/skills/frontier-gap-hunter/scripts/frontier_sweep.py`
and saves verbatim raw JSON outputs under `data/raw/agent_w2_frontier_novelty/`.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "agent_w2_frontier_novelty"
RAW_DIR.mkdir(parents=True, exist_ok=True)

FRONTIER_SCRIPT = Path(
    "/Users/alejandrotreny/.gemini/config/skills/frontier-gap-hunter/scripts/frontier_sweep.py"
)

spec = importlib.util.spec_from_file_location("frontier_sweep", FRONTIER_SCRIPT)
fs = importlib.util.module_from_spec(spec)
assert spec is not None and spec.loader is not None
spec.loader.exec_module(fs)


SWEEPS: list[dict[str, str]] = [
    # (a) Economics / Public Finance / Regressivity / Implicit Taxation / Cross-Country Markets
    {
        "slug": "sweep_01_econ_regressivity",
        "domain": "public_finance_regressivity",
        "query": "state lottery regressivity",
    },
    {
        "slug": "sweep_02_econ_taxation",
        "domain": "public_finance_regressivity",
        "query": "lottery taxation",
    },
    {
        "slug": "sweep_03_econ_cross_country",
        "domain": "public_finance_regressivity",
        "query": "lottery expenditure GDP",
    },
    {
        "slug": "sweep_04_econ_windfalls",
        "domain": "public_finance_regressivity",
        "query": "lottery winners consumption",
    },
    # (b) Statistics / Randomness Forensics / Mechanical Ball Bias / Prize Skewness
    {
        "slug": "sweep_05_stats_randomness",
        "domain": "statistical_randomness_forensics",
        "query": "lotto randomness",
    },
    {
        "slug": "sweep_06_stats_uniformity",
        "domain": "statistical_randomness_forensics",
        "query": "lotto uniformity",
    },
    {
        "slug": "sweep_07_stats_china_lottery",
        "domain": "statistical_randomness_forensics",
        "query": "China sports lottery",
    },
    {
        "slug": "sweep_08_stats_prize_skewness",
        "domain": "demand_jackpot_design",
        "query": "lottery prize skewness",
    },
    # (c) History / Institutional Diffusion / Colonial Path-Dependence / Sociology / Cultural Traditions
    {
        "slug": "sweep_09_history_diffusion",
        "domain": "history_sociology_culture",
        "query": "state lottery history",
    },
    {
        "slug": "sweep_10_culture_elgordo",
        "domain": "history_sociology_culture",
        "query": "Spanish Christmas lottery",
    },
    {
        "slug": "sweep_11_culture_sociology",
        "domain": "history_sociology_culture",
        "query": "lottery sociology culture",
    },
    # (d) Behavioral Science / Conscious Number Selection / Winner Sharing / Jackpot Fatigue & Matrix
    {
        "slug": "sweep_12_behav_conscious_selection",
        "domain": "behavioral_number_selection",
        "query": "lotto conscious selection",
    },
    {
        "slug": "sweep_13_behav_jackpot_rollover",
        "domain": "demand_jackpot_design",
        "query": "lotto jackpot rollover",
    },
    {
        "slug": "sweep_14_behav_superstition",
        "domain": "behavioral_number_selection",
        "query": "lottery lucky numbers",
    },
]

HOLES_QUERIES: list[dict[str, object]] = [
    {"slug": "holes_01_national_lottery_broad", "query": "national lottery", "min_year": 2018},
    {"slug": "holes_02_lotto_jackpot", "query": "lotto jackpot", "min_year": 2015},
    {"slug": "holes_03_state_lottery", "query": "state lottery", "min_year": 2018},
]

SNOWBALL_SEEDS: list[dict[str, object]] = [
    {"slug": "snowball_01_garrett2001_intl", "doi": "10.1080/02692170151137096", "from_year": 2018, "filter_query": ""},
    {"slug": "snowball_02_joe1993_uniformity", "doi": "10.1016/0167-7152(93)90141-5", "from_year": 2015, "filter_query": ""},
    {"slug": "snowball_03_walker2001_design", "doi": "10.1111/1468-0297.00668", "from_year": 2020, "filter_query": ""},
    {"slug": "snowball_04_farrell2000_conscious", "doi": "10.1080/07350015.2000.10524865", "from_year": 2019, "filter_query": ""},
    {"slug": "snowball_05_garvia2007_syndication", "doi": "10.1086/521847", "from_year": 2019, "filter_query": ""},
    {"slug": "snowball_06_genest2002_chi2", "doi": "10.1111/1467-9884.00315", "from_year": 2015, "filter_query": ""},
    {"slug": "snowball_07_suetens2016_fallacy", "doi": "10.1111/jeea.12147", "from_year": 2021, "filter_query": ""},
]

KILL_TESTS: list[dict[str, object]] = [
    {
        "slug": "killtest_Q1_global_randomness_cndlt",
        "question_id": "Q1",
        "title": "Global Multi-Country Regime-Segmented Mechanical Randomness Census + cn_dlt 2007-2013 14-sigma Rack-5 Changepoint",
        "queries": [
            "lotto randomness test",
            "lottery ball bias",
            "lotto uniformity test",
            "Super Lotto China",
            "Daletou lottery",
            "Double Color Ball randomness",
        ],
    },
    {
        "slug": "killtest_Q2_global_lottery_gini",
        "question_id": "Q2",
        "title": "The Global Lottery Gini: Prize-Pool Concentration vs Social Participation, GDP/Income Gini & Institutional Origin",
        "queries": [
            "lottery prize inequality",
            "lottery prize distribution skewness",
            "lottery prize Gini",
            "lotto prize structure",
            "lottery payout structure design",
        ],
    },
    {
        "slug": "killtest_Q3_jackpot_fatigue_arms_race",
        "question_id": "Q3",
        "title": "The Global Jackpot Fatigue Arms Race (1955-2026): Cross-National Combinatoric Odds Escalation Panel",
        "queries": [
            "jackpot fatigue",
            "Powerball odds change",
            "lotto matrix design",
            "Mega Millions redesign",
            "EuroMillions jackpot odds",
        ],
    },
    {
        "slug": "killtest_Q4_cross_cultural_conscious_selection_tax",
        "question_id": "Q4",
        "title": "Cross-Cultural Conscious Selection Tax Measured Directly From Actual Jackpot Winner Counts",
        "queries": [
            "conscious selection lotto",
            "unpopular lottery numbers",
            "lottery jackpot sharing",
            "lottery birthday numbers",
            "lottery superstition numbers",
        ],
    },
    {
        "slug": "killtest_Q5_effective_post_tax_ppp_burden",
        "question_id": "Q5",
        "title": "Effective Post-Tax Implicit Tax Rates & PPP-Adjusted Burden Across 150+ Nations",
        "queries": [
            "international lottery comparison",
            "lottery implicit tax",
            "lottery winnings tax",
            "cross-country lottery",
            "global lottery market",
        ],
    },
    {
        "slug": "killtest_Q6_historical_diffusion_mechanics",
        "question_id": "Q6",
        "title": "Historical Diffusion & Institutional Path-Dependence of Lottery Mechanics (1441-2026)",
        "queries": [
            "Genoese lottery",
            "lottery adoption diffusion",
            "colonial lottery history",
            "history state lottery",
            "lotto West Africa",
        ],
    },
    {
        "slug": "killtest_Q7_hot_cold_folklore_backtest",
        "question_id": "Q7",
        "title": "Does Winning-Number Hot/Cold Folklore Have Any Real Predictive Signal? (Out-of-Sample Global Backtest)",
        "queries": [
            "predicting lottery numbers",
            "lotto machine learning",
            "hot numbers lottery",
            "lottery gambler fallacy",
            "lottery expected value bias",
        ],
    },
]


def run_sweeps() -> None:
    print("=== PHASE 1A: Running 14 Four-Lens Sweeps via frontier_sweep.py CLI ===", flush=True)
    for item in SWEEPS:
        out_json = RAW_DIR / f"{item['slug']}.json"
        if out_json.exists() and out_json.stat().st_size > 500:
            print(f"[skip] {item['slug']} already exists", flush=True)
            continue
        cmd = [
            sys.executable,
            str(FRONTIER_SCRIPT),
            "sweep",
            "--query",
            item["query"],
            "--top",
            "25",
            "--recent-from",
            "2020",
            "--out",
            str(out_json),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0:
            print(f"[ERR] {item['slug']}: {res.stderr[:300]}", flush=True)
        else:
            data = json.loads(out_json.read_text(encoding="utf-8"))
            data["domain"] = item["domain"]
            data["slug"] = item["slug"]
            out_json.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            c = data.get("counts", {})
            print(
                f"[ok] {item['slug']}: OA_tot={c.get('openalex_total')}, "
                f"OA_2020+={c.get('openalex_since_2020')}, "
                f"arXiv={c.get('arxiv_fetched')}, CR={c.get('crossref_fetched')}",
                flush=True,
            )
        time.sleep(0.35)


def run_holes() -> None:
    print("\n=== PHASE 1B: Running 3 Structural-Hole Audits ===", flush=True)
    for item in HOLES_QUERIES:
        out_json = RAW_DIR / f"{item['slug']}.json"
        if out_json.exists() and out_json.stat().st_size > 500:
            print(f"[skip] {item['slug']} already exists", flush=True)
            continue
        q = str(item["query"])
        min_year = int(item["min_year"])
        tot, works = fs.query_openalex(
            q,
            per_page=100,
            sort="cited_by_count:desc",
            extra_filter=f"from_publication_date:{min_year}-01-01",
        )
        sf_counts: Counter[str] = Counter()
        pair_counts: Counter[tuple[str, str]] = Counter()
        venues: Counter[str] = Counter()
        for w in works:
            if w.get("venue"):
                venues[w["venue"]] += 1
            sfs = sorted(set(w.get("subfields") or []))
            for s in sfs:
                sf_counts[s] += 1
            for i in range(len(sfs)):
                for j in range(i + 1, len(sfs)):
                    pair_counts[(sfs[i], sfs[j])] += 1

        top_sfs = [sf for sf, c in sf_counts.most_common(12) if c >= 4]
        holes_list = []
        for i in range(len(top_sfs)):
            for j in range(i + 1, len(top_sfs)):
                a, b = sorted([top_sfs[i], top_sfs[j]])
                co = pair_counts[(a, b)]
                expected = (sf_counts[a] * sf_counts[b]) / max(1, len(works))
                if co <= 1 and expected >= 1.0:
                    holes_list.append(
                        {
                            "subfield_a": a,
                            "count_a": sf_counts[a],
                            "subfield_b": b,
                            "count_b": sf_counts[b],
                            "co_occurrence": co,
                            "expected_co_occurrence": round(expected, 2),
                            "gap_score": round(expected - co, 2),
                        }
                    )
        holes_list.sort(key=lambda x: x["gap_score"], reverse=True)
        payload = {
            "slug": item["slug"],
            "query": q,
            "min_year": min_year,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "openalex_total": tot,
            "sample_size": len(works),
            "dominant_subfields": sf_counts.most_common(15),
            "top_venues": venues.most_common(15),
            "structural_holes": holes_list[:15],
            "works": works,
        }
        out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(
            f"[ok] {item['slug']}: total={tot:,}, sampled={len(works)}, "
            f"holes_found={len(holes_list)}",
            flush=True,
        )
        time.sleep(0.35)


def run_snowballs() -> None:
    print("\n=== PHASE 1C: Running 7 Forward-Citation Snowballs ===", flush=True)
    api_key = fs.get_openalex_key()
    for item in SNOWBALL_SEEDS:
        out_json = RAW_DIR / f"{item['slug']}.json"
        if out_json.exists() and out_json.stat().st_size > 300:
            print(f"[skip] {item['slug']} already exists", flush=True)
            continue
        doi = str(item["doi"])
        from_year = int(item["from_year"])
        lookup_url = f"https://api.openalex.org/works/https://doi.org/{doi}?mailto={fs.MAILTO}"
        if api_key:
            lookup_url += f"&api_key={api_key}"
        seed_w = json.loads(fs.curl_get(lookup_url))
        wid = (seed_w.get("id") or "").split("/")[-1]
        filt = f"cites:{wid},from_publication_date:{from_year}-01-01"
        tot, citing_recent = fs.query_openalex(
            str(item.get("filter_query", "")),
            per_page=30,
            sort="publication_date:desc",
            extra_filter=filt,
        )
        payload = {
            "slug": item["slug"],
            "seed_doi": doi,
            "seed_openalex_id": wid,
            "seed_title": seed_w.get("display_name"),
            "seed_year": seed_w.get("publication_year"),
            "from_year": from_year,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_citing_since": tot,
            "citing_works": citing_recent,
        }
        out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(
            f"[ok] {item['slug']} ({wid}): {tot} citing since {from_year} (fetched {len(citing_recent)})",
            flush=True,
        )
        time.sleep(0.35)


def run_killtests() -> None:
    print("\n=== PHASE 2: Running 7 Adversarial Novelty Kill-Tests (36 cross-disciplinary probes) ===", flush=True)
    for kt in KILL_TESTS:
        out_json = RAW_DIR / f"{kt['slug']}.json"
        if out_json.exists() and out_json.stat().st_size > 500:
            print(f"[skip] {kt['slug']} already exists", flush=True)
            continue
        probes_out = []
        all_hits = []
        for idx, q in enumerate(kt["queries"], 1):
            tot, oa_rel = fs.query_openalex(q, per_page=12, sort="relevance_score:desc")
            _, oa_new = fs.query_openalex(
                q,
                per_page=10,
                sort="publication_date:desc",
                extra_filter=f"from_publication_date:{fs.CURRENT_YEAR - 3}-01-01",
            )
            try:
                ax = fs.query_arxiv(q, max_results=6, sort_by="relevance")
            except Exception as e:
                ax = []
                print(f"  [warn] arXiv fail on '{q}': {e}", flush=True)
            try:
                cr = fs.query_crossref(q, rows=6)
            except Exception as e:
                cr = []
                print(f"  [warn] Crossref fail on '{q}': {e}", flush=True)
            hits = fs.dedup_works(oa_rel + oa_new + ax + cr)
            probes_out.append(
                {
                    "probe_index": idx,
                    "query": q,
                    "openalex_total_matches": tot,
                    "unique_hits_count": len(hits),
                    "hits": hits,
                }
            )
            all_hits.extend(hits)
            time.sleep(0.25)
        dedup_all = fs.dedup_works(all_hits)
        payload = {
            "slug": kt["slug"],
            "question_id": kt["question_id"],
            "title": kt["title"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "probe_count": len(probes_out),
            "total_unique_competitors": len(dedup_all),
            "probes": probes_out,
            "deduplicated_hits": dedup_all,
        }
        out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(
            f"[ok] {kt['slug']}: {len(probes_out)} probes -> {len(dedup_all)} unique candidate papers",
            flush=True,
        )


if __name__ == "__main__":
    run_sweeps()
    run_holes()
    run_snowballs()
    run_killtests()
    print("\nALL FRONTIER SWEEPS, HOLES, SNOWBALLS & KILL-TESTS COMPLETE.", flush=True)
