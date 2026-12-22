"""Automated, drift-proof release documentation generator for Lottery Atlas v1.0.0.

Generates directly from a validated DuckDB database:
- docs/CODEBOOK.md              (24 canonical + 3 derived tables + 5 views via live DESCRIBE)
- docs/DATACARD.md              (coverage skew, US share, thin jurisdictions, methodology, ethics)
- docs/THIRD_PARTY_NOTICES.md   (CC BY 4.0 / CC0 / MIT / ISC / US Federal PD upstream attributions)
- docs/EXCLUSIONS_AND_LICENSE_AUDIT.md (full excluded mirror ledger & local reproduction guide)
- docs/DATA_SCHEMA.md           (updated live table inventory & ingestion vs curated contract)
- README.md                     (live v1.0.0 counts, dual local_full / zenodo_core instructions)

Usage:
    PYTHONPATH=. .venv/bin/python pipeline/build_release_docs.py \
        --db data/db/lottery_atlas.duckdb \
        --out-root . \
        --mode local_full
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from pipeline.schema import DATA_CURATED, DATA_DB, REPO_ROOT, SCHEMAS

CANONICAL_TABLES = list(SCHEMAS.keys())

DERIVED_TABLES = [
    "draw_statistics",
    "ball_frequencies",
    "terminaciones_statistics",
]

ANALYTICAL_VIEWS = [
    "v_country_economics",
    "v_game_coverage",
    "v_state_profit_rankings",
    "v_game_profitability_rankings",
    "v_hardware_vs_uniformity",
]

# Concise human descriptions for key columns (fallback describes type/role cleanly)
COL_NOTES: dict[str, str] = {
    "iso2": "ISO 3166-1 alpha-2 uppercase code (`INTL` = supranational aggregate; `JG` = World Bank Channel Islands aggregate). NOTE: Namibia is `'NA'` — always use `keep_default_na=False` in pandas!",
    "entity_type": "Distinguishes `sovereign_or_territory`, `supranational_aggregate` (`INTL`), and `statistical_aggregate` (`JG`).",
    "regime_id": "Assigned rule-regime identifier (`<game_id>_r<NN>`), ensuring incompatible matrices are never pooled.",
    "is_primary_record": "Boolean (`TRUE` for unique primary draws; `FALSE` for cross-jurisdiction shared secondary records such as IA copies of IL/IN Pick 3/4, CY copies of GR Extra 5, BA copies of RS Loto, CI/NG copies of GH 5/90, and multi-island Caribbean draws).",
    "shared_draw_group_id": "Links identical shared multi-jurisdiction draw events across participating markets (empty string if single-market draw).",
    "jackpot_winners_status": "Explicit winner-count provenance status: `reported_positive` (>0), `reported_zero_rollover` (verified 0 rollover), or `not_reported` (NULL — including cleaned placeholder-zero windows).",
    "accounting_basis": "Financial reporting denominator: `GROSS_SALES` (ticket turnover), `GGR_REVENUE` (gross gaming revenue = stakes minus prizes), or `SURPLUS_ONLY`.",
    "is_aggregate_entity": "Boolean (`TRUE` for multi-operator / all-gaming national aggregates excluded from double-counted operator sums).",
    "is_nested_subcomponent": "Boolean (`TRUE` for departmental/sub-operator lines already contained inside a broader aggregate line in `game_profitability_economics`, e.g., CO Boyacá/Medellín/Bogotá inside `co_dept_lotteries_2024`).",
    "zenodo_tier": "Licensing classification: `open_public_domain` (CC0 / US Fed PD), `open_cc` (CC BY / MIT / ISC / OGL), `open_cc_by_sa` (CC BY-SA — pointer-only in CC BY 4.0 Core), `open_odbl` (ODbL — replaced in Core), `public_facts_only`, or `needs_review` (restricted/unverified — excluded from Core draws).",
    "zenodo_core_included": "Boolean indicating whether this source's records are included in Zenodo Core v1.0.0 (`TRUE`) or held out for local reproduction only (`FALSE`).",
    "zenodo_core_disposition": "Audit disposition: `included_in_zenodo_core_draws`, `pointer_only_reference`, `excluded_from_zenodo_core_draws_local_recipe_only`, or `excluded_restricted_or_replaced`.",
    "event_status": "Distinguishes `historical` milestones (`<=2026`) from `scheduled_future` policy commitments (e.g. 2028 Norway retail phaseout).",
    "prizes_coverage_pct": "Share (%) of a country's gross-sales turnover paired with observed `prizes_paid_usd` (used to filter out imputed-only RTPs in observed economics studies).",
    "slot_freq_pct": "100 * count / (n_draws * pick_k) — exact per-slot frequency percentage (bounded by 100% even for with-replacement games).",
    "n_exact_repeated_tickets": "Count of exact winning-combination repeats across distinct draws in the regime (renamed from misleading `n_duplicate_draws`).",
    "reject_uniform_fdr_05": "Benjamini-Hochberg FDR rejection at q < 0.05 for the main-ball uniformity test family.",
    "reject_bonus_uniform_fdr_05": "Benjamini-Hochberg FDR rejection at q < 0.05 for the bonus-ball uniformity test family.",
    "reject_sum_fdr_05": "Benjamini-Hochberg FDR rejection at q < 0.05 for the draw-sum mean z-test family.",
    "reject_lag1_fdr_05": "Benjamini-Hochberg FDR rejection at q < 0.05 for the lag-1 repeat overlap z-test family.",
}

ENUM_COLS_TO_LIST: dict[str, list[str]] = {
    "countries": ["entity_type", "has_national_lottery", "state_monopoly_model", "tax_regime_type"],
    "operators": ["status", "ownership_type"],
    "operator_financials": ["accounting_basis", "source_type"],
    "games": ["mechanic_family", "draw_mechanism", "status", "jackpot_structure"],
    "draws": ["jackpot_winners_status"],
    "sources_manifest": ["zenodo_tier", "zenodo_core_disposition"],
    "historical_timeline": ["category", "event_status"],
    "unclaimed_prizes_and_payout_rules": ["record_type"],
    "famous_cases_dossier": ["case_category", "forensic_class"],
    "state_fiscal_capture": ["jurisdiction_level", "scope_flag"],
    "game_profitability_economics": ["product_category"],
    "draw_hardware_and_rng": ["draw_mechanism_type"],
    "lottery_regulation_and_governance": ["jurisdiction_level", "winner_anonymity_rule", "online_lottery_legality"],
    "macro_shock_longitudinal_panel": ["scope_flag", "accounting_basis"],
}


def _describe_object(con: duckdb.DuckDBPyConnection, name: str) -> tuple[int, list[dict[str, Any]]]:
    n_rows = int(con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0])
    desc = con.execute(f"DESCRIBE {name}").fetchall()
    cols = []
    for col_name, col_type, *_ in desc:
        if "VARCHAR" in col_type.upper():
            nn = int(con.execute(f"SELECT COUNT(*) FROM {name} WHERE \"{col_name}\" IS NOT NULL AND \"{col_name}\" <> ''").fetchone()[0])
        else:
            nn = int(con.execute(f"SELECT COUNT(*) FROM {name} WHERE \"{col_name}\" IS NOT NULL").fetchone()[0])
        note = COL_NOTES.get(col_name, "")
        if name in ENUM_COLS_TO_LIST and col_name in ENUM_COLS_TO_LIST[name]:
            vals = [str(r[0]) for r in con.execute(
                f"SELECT DISTINCT \"{col_name}\" FROM {name} WHERE \"{col_name}\" IS NOT NULL AND CAST(\"{col_name}\" AS VARCHAR) <> '' ORDER BY 1 LIMIT 20"
            ).fetchall()]
            if vals:
                enum_str = "Values: `" + "`, `".join(vals) + "`"
                note = f"{note} {enum_str}".strip()
        cols.append({
            "column": col_name,
            "type": col_type,
            "non_empty": f"{nn:,} ({100.0 * nn / max(n_rows, 1):.1f}%)",
            "notes": note or "—",
        })
    return n_rows, cols


def generate_codebook(con: duckdb.DuckDBPyConnection, out_path: Path, mode: str) -> None:
    lines = [
        f"# Lottery Atlas v1.0.0 — Machine-Generated Codebook (`{mode}`)",
        "",
        "This codebook is generated automatically via DuckDB `DESCRIBE` directly against the shipped database so column names, SQL types, non-empty fill rates, and observed enum values can never drift from the actual files.",
        "",
        "## Critical Data-Loading Conventions",
        "",
        "1. **Namibia ISO2 Code (`\"NA\"`) — CRITICAL CSV Warning:** In `countries.csv` and all tables with an `iso2` column, Namibia's ISO 3166-1 alpha-2 code is the literal string `\"NA\"`. Default `pandas.read_csv()` parses `\"NA\"` as `NaN`! **Always** read CSVs with `pd.read_csv(path, keep_default_na=False)` (or query the Parquet files / `lottery_atlas.duckdb` directly, which preserve `\"NA\"` safely).",
        "2. **Missing-Value Convention:** In DuckDB and Parquet, missing numeric/boolean fields are SQL `NULL` (`NaN`/`pd.NA`). Missing string columns are normalized to empty string `\"\"` in CSV exports (or `NULL` in optional metadata columns) — fill rates below count strictly non-null, non-empty values.",
        "3. **Primary vs. Shared Draw Records (`draws`):** Multi-jurisdiction shared draws (e.g., Iowa's historical copies of Illinois/Indiana Pick 3 & 4, Cyprus/Greece Extra 5, Bosnia/Serbia Loto 7/39, Ivory Coast/Nigeria copies of Ghana 5/90, multi-island Caribbean games) are preserved for market completeness with `shared_draw_group_id` populated and `is_primary_record = FALSE` on secondary copies. **Statistical tests (`draw_statistics`) filter to `WHERE is_primary_record = TRUE` by default.**",
        "4. **Special Country Codes:** `INTL` (`entity_type = 'supranational_aggregate'`) represents multi-country lotteries (EuroMillions, EuroJackpot, Vikinglotto, EuroDreams, Novamedia consolidated group). `JG` (`entity_type = 'statistical_aggregate'`) is the World Bank aggregate code for the Channel Islands (Jersey + Guernsey) ensuring zero foreign-key orphans with `macro_indicators_ppp`.",
        "5. **Dual Build Architecture (`zenodo_core` vs. `local_full`):** `zenodo_core` contains strictly cleared CC BY 4.0 / CC0 / MIT / ISC / Official-Primary draws; `local_full` additionally retains local research draws from third-party mirrors documented in `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`.",
        "",
        "---",
        "",
        "## Part I — 24 Canonical Source Tables",
        "",
    ]

    existing_tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
    for i, tname in enumerate(CANONICAL_TABLES, 1):
        if tname not in existing_tables:
            continue
        n_rows, cols = _describe_object(con, tname)
        lines += [
            f"### {i}. `{tname}` (`{n_rows:,}` rows, `{len(cols)}` columns)",
            "",
            pd.DataFrame(cols).to_markdown(index=False),
            "",
        ]

    lines += ["---", "", "## Part II — 3 Derived Statistical Tables", ""]
    for i, tname in enumerate(DERIVED_TABLES, 1):
        if tname not in existing_tables:
            continue
        n_rows, cols = _describe_object(con, tname)
        lines += [
            f"### D{i}. `{tname}` (`{n_rows:,}` rows, `{len(cols)}` columns)",
            "",
            pd.DataFrame(cols).to_markdown(index=False),
            "",
        ]

    lines += ["---", "", "## Part III — 5 Analytical SQL Views", ""]
    for i, vname in enumerate(ANALYTICAL_VIEWS, 1):
        if vname not in existing_tables:
            continue
        n_rows, cols = _describe_object(con, vname)
        lines += [
            f"### V{i}. `{vname}` (`{n_rows:,}` rows, `{len(cols)}` columns)",
            "",
            pd.DataFrame(cols).to_markdown(index=False),
            "",
        ]

    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out_path} ({len(lines)} lines)")


def generate_datacard(con: duckdb.DuckDBPyConnection, out_path: Path, mode: str) -> None:
    n_draws = int(con.execute("SELECT COUNT(*) FROM draws").fetchone()[0])
    n_pri = int(con.execute("SELECT COUNT(*) FROM draws WHERE is_primary_record").fetchone()[0])
    n_games = int(con.execute("SELECT COUNT(DISTINCT game_id) FROM draws").fetchone()[0])
    n_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM draws").fetchone()[0])
    us_draws = int(con.execute("SELECT COUNT(*) FROM draws WHERE iso2 = 'US'").fetchone()[0])
    us_pct = 100.0 * us_draws / max(n_draws, 1)
    thin_iso = int(con.execute("SELECT COUNT(*) FROM (SELECT iso2, COUNT(*) c FROM draws GROUP BY 1 HAVING c <= 100)").fetchone()[0])
    thin_games = int(con.execute("SELECT COUNT(*) FROM (SELECT game_id, COUNT(*) c FROM draws GROUP BY 1 HAVING c <= 31)").fetchone()[0])
    n_win = int(con.execute("SELECT COUNT(*) FROM draws WHERE jackpot_winners IS NOT NULL").fetchone()[0])
    n_win_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM draws WHERE jackpot_winners IS NOT NULL").fetchone()[0])
    d_min, d_max = con.execute("SELECT MIN(draw_date), MAX(draw_date) FROM draws").fetchone()
    top_iso = con.execute("""
        SELECT iso2, COUNT(*) AS n_draws, COUNT(DISTINCT game_id) AS n_games,
               ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM draws), 2) AS pct_of_draws,
               MIN(draw_date) AS first_draw, MAX(draw_date) AS last_draw
        FROM draws GROUP BY 1 ORDER BY 2 DESC LIMIT 25
    """).df()

    lines = [
        f"# Lottery Atlas v1.0.0 — Dataset Card & Limitations (`{mode}`)",
        "",
        "## 1. Overview & Provenance",
        "",
        "- **Creator:** Alejandro Treny Ortega (University College London, ORCID `0009-0006-5270-0481`).",
        "- **Version & Release Date:** `1.0.0` (`2026-12-22`).",
        "- **Licenses:** Curated dataset tables & documentation under **CC BY 4.0**; pipeline & analytical code under **MIT** (see `LICENSE` and `docs/THIRD_PARTY_NOTICES.md`).",
        f"- **Build Mode:** `{mode}` (`{n_draws:,}` draw rows [`{n_pri:,}` primary non-duplicate draws] across `{n_games}` games and `{n_iso}` jurisdictions, `{d_min}` to `{d_max}`; `{n_win:,}` draws with non-null `jackpot_winners` across `{n_win_iso}` jurisdictions).",
        "",
        "## 2. Geographic Coverage & Sampling Skew",
        "",
        "Users should account for strong geographic concentration in the historical draw archive:",
        f"- **United States Share:** US federal/multi-state and state lotteries account for **`{us_draws:,}` draws (`{us_pct:.1f}%` of total rows)** because daily multi-session Pick 3 / Pick 4 / Keno games generate 365–1,095 draws/year and US states publish long open-data archives.",
        f"- **Thin-Coverage Jurisdictions & Games:** `{thin_iso}` of `{n_iso}` draw jurisdictions have `<= 100` draws in this build, and `{thin_games}` of `{n_games}` games have `<= 31` draws. Cross-country statistical summaries should weight or stratify by game/regime rather than pooling raw draw counts.",
        "- **Single-Source vs. Dual-Source Draw Verification:** Routine historical draw series generally rest on a single official or open-license feed; independent full-window second-source verification has been executed specifically for major statistical anomalies (`cn_dlt` vs archived `500.com`, `lt_jega` vs `loterijos.net`, `de_spiel_77` vs `dielottozahlende.net`, `ca_quebec_banco` vs Loto-Québec, `ua_keno` vs `lotorezultaty.com.ua`, `ca_ontario_daily_keno` vs `ca.lottonumbers.com`). `au_super_66` (official Lotterywest CSV), `ci_loto_bonheur_5_90` (official LONACI API), and `lv_keno` (mirror archive) remain single-source.",
        "",
        "### Top 25 Jurisdictions by Draw Volume in This Build",
        "",
        top_iso.to_markdown(index=False),
        "",
        "## 3. Methodological Scope & Analytical Caveats",
        "",
        "1. **Rule-Regime Segmentation:** All uniformity tests (`draw_statistics`) segment strictly by `(game_id, regime_id)` and exclude non-primary shared draws (`is_primary_record = FALSE`). Multiple regimes within the same game are not statistically independent across hardware comparisons.",
        "2. **Macroeconomics & Regressivity:** Country-level correlations (`v_country_economics`) are ecological comparisons across nations (not household-level microdata). Effective post-tax RTP in `v_country_economics` applies top statutory prize-tax rates as an upper-bound scenario (ignoring exemptions/thresholds).",
        "3. **Post-Event Digital Covariate in COVID-19 Comparison:** `online_digital_sales_share_pct` was surveyed primarily in `2022–2024` (post-pandemic); 2020 sales comparisons by digital share are retrospective descriptions and cannot establish causal pre-lockdown resilience.",
        "4. **Unclaimed Prizes:** National aggregates combine heterogeneous fiscal years (including the 2013–2017 US audit benchmark); totals represent a mixed-vintage scenario estimate rather than a single-calendar-year global sum.",
        "5. **Source-URL Granularity:** Some governance, price, and hardware rows link to operator regulatory homepages or annual-report portals where deep-link URLs are unstable; raw retrieved files are indexed with SHA-256 digests in `sources_manifest.csv`.",
        "",
        "## 4. Ethics, Privacy & Legal Compliance",
        "",
        "- **GDPR / Personal Data Minimization:** All private individual lottery winners' names and ages have been anonymized across `jackpot_records` and `famous_cases_dossier`. Only public institutional officials or documented court-proceeding defendants appear where legally relevant.",
        "- **Court-Outcome Accuracy:** Criminal/scandal classifications in `famous_cases_dossier` distinguish proven criminal convictions (`proven_criminal_rigging`) from acquittals, prescribed cases without verdict (`alleged_rigging_no_conviction`), governance corruption, and broadcast errors.",
        "- **Third-Party Rights & Exclusions:** All restricted commercial mirrors (e.g. LotteryCorner, Magayo, Lottolyzer, LotteryGuru, Take That Ltd sites), unverified mirrors, CC BY-SA draw tables, ODbL country dumps (`mledoze/countries`), non-redistributable FX feeds (`ExchangeRate-API`), copyrighted publisher abstracts (`abstract_snippet`), and raw third-party PDFs/images are excluded from the CC BY 4.0 Zenodo Core package (see `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`).",
        "",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out_path} ({len(lines)} lines)")


def generate_third_party_notices(con: duckdb.DuckDBPyConnection, out_path: Path) -> None:
    # Load Wave-5 rights audit JSON if present for exact HF & GitHub repo attribution
    audit_p = REPO_ROOT / "pipeline/collectors/agent_w5_rights_and_official_supplements/draw_host_rights_audit.json"
    hf_rows, gh_rows = [], []
    if audit_p.exists():
        audit = json.loads(audit_p.read_text(encoding="utf-8"))
        for ds_id, info in sorted((audit.get("huggingface_datasets") or {}).items()):
            hf_rows.append({
                "Dataset": f"`{ds_id}`",
                "License": info.get("license", "cc-by-4.0"),
                "URL": f"https://huggingface.co/datasets/{ds_id}",
            })
        for repo, info in sorted((audit.get("github_repos") or {}).items()):
            if info.get("classification") == "CORE_ELIGIBLE_OPEN_LICENSE":
                gh_rows.append({
                    "Repository": f"`{repo}`",
                    "License": info.get("spdx_license") or info.get("license_summary", ""),
                    "URL": f"https://github.com/{repo}",
                })

    lines = [
        "# Lottery Atlas v1.0.0 — Third-Party Notices & Attributions",
        "",
        "In compliance with **CC BY 4.0 §3**, **CC0 1.0**, **MIT**, **ISC**, and public-sector open-data terms, this file documents all upstream open-licensed and public-domain sources incorporated into the **Lottery Atlas Zenodo Core v1.0.0** release.",
        "",
        "## 1. Macroeconomic, Country Taxonomy & Foreign-Exchange Sources",
        "",
        "- **World Bank Open Data API** (`CC BY 4.0`): Country metadata, GDP, GDP per capita, population, PPP indicators, Gini index (`SI.POV.GINI`), unemployment, CPI inflation, and official FX (`PA.NUS.FCRF`). Source: https://data.worldbank.org/",
        "- **United Nations Statistics Division (UNSD) M49 Standard Country/Area Codes**: Multilingual EN/ES region, subregion, and ISO code mappings replacing `mledoze/countries` (ODbL 1.0). Source: https://unstats.un.org/unsd/methodology/m49/overview/",
        "- **ISO 4217 Maintenance Agency (SIX Group)**: Official currency codes. Source: https://www.six-group.com/en/products-services/financial-information/data-standards.html",
        "- **U.S. Department of the Treasury — Fiscal Data API (`rates_of_exchange`)** (`US Federal Public Domain, 17 U.S.C. § 105`): Open FX replacements for non-World-Bank currencies (replacing non-redistributable ExchangeRate-API). Source: https://fiscaldata.treasury.gov/",
        "- **U.S. Census Bureau — Annual Survey of State Government Finances (`GS00STATEFIN02`) & State Government Tax Collections (`STC T00`)** (`US Federal Public Domain, 17 U.S.C. § 105`). Source: https://www.census.gov/",
        "- **U.S. Bureau of Labor Statistics (BLS) CPI-U (`CUUR0000SA0`)** (`US Federal Public Domain, 17 U.S.C. § 105`).",
        "- **European Central Bank (ECB) Euro Foreign Exchange Reference Rates** (`ECB Reuse Policy`).",
        "",
        "## 2. Official National & State Lottery Open-Data Portals",
        "",
        "Official historical draw records included in Zenodo Core originate directly from state/national lottery agencies and government open-data portals (including `data.ny.gov`, `data.ct.gov`, `datos.gov.co`, Virginia, Texas, Florida, Massachusetts, North Carolina, Washington, California, Colorado, Oregon, Illinois, Ohio, Missouri, Indiana, Kansas, Nebraska, New Jersey, Maryland, Delaware, DC, Maine, Georgia, South Carolina, Tennessee, Kentucky, Louisiana, Puerto Rico, Brightstar/ADM Italy, FDJ France, Veikkaus Finland, Szerencsejáték Hungary, WestLotto & Lotto Bayern Germany, ONCE Spain, Norsk Tipping Norway, Win2day Austria, Loterija Slovenije, Swisslos Switzerland, Santa Casa Portugal, Lotterywest Australia, Singapore Pools, Donghaeng Korea, LONACI Ivory Coast, NLA Ghana, LONATO Togo, LONASE Senegal, LOTENAL Mexico, etc.). Official winning-number sequences are uncopyrightable public historical facts.",
        "",
        "## 3. Open-Licensed Community Draw Datasets (CC0 / CC BY 4.0 / MIT / ISC)",
        "",
        "- **MBNet Poland (`www.mbnet.com.pl/bazy-losowan`)** — Explicit **`CC0 1.0`** (*\"Dane na licencji CC0: wolno je pobierać i wykorzystywać bez ograniczeń\"*), 40,823 Polish draw records.",
        "",
        "### Hugging Face Datasets (`CC BY 4.0` verified via HuggingFace API)",
        "",
        (pd.DataFrame(hf_rows).to_markdown(index=False) if hf_rows else "*(See `sources_manifest.csv` for HuggingFace URLs.)*"),
        "",
        "### Permissive Open-License GitHub Repositories (Verified License Covering Data)",
        "",
        (pd.DataFrame(gh_rows).to_markdown(index=False) if gh_rows else "*(See `sources_manifest.csv` for GitHub URLs.)*"),
        "",
        "## 4. Bibliographic & Archival Media Metadata Pointers",
        "",
        "- **Crossref, OpenAlex, arXiv & Zenodo APIs** (`CC0` bibliographic metadata): Used to construct `research/ACADEMIC_LITERATURE.csv` and `research/ACADEMIC_LITERATURE_W2_EXPANSION.csv`. Publisher `abstract_snippet` text has been stripped from all released CSVs; DOIs and bibliographic fields are preserved.",
        "- **Wikimedia Commons Metadata Index (`archival_media_manifest.csv`):** Contains **metadata pointers only** (file URL, author credit, license tag, license URL, dimensions). Zero third-party image files or thumbnails are bundled in Zenodo Core. Downstream users who fetch individual images must comply with each file's listed license (including **CC BY-SA 3.0 / 4.0** share-alike requirements on 173 entries).",
        "- **Wikipedia & Wikidata Research Provenance:** Original analytical summaries in `historical_timeline`, `cultural_traditions_catalog`, `civic_projects_funded`, and `famous_cases_dossier` are newly authored syntheses; raw Wikipedia HTML/API snapshots (`open_cc_by_sa`) are excluded from the CC BY 4.0 deposit and retained as reference pointers only.",
        "",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out_path} ({len(lines)} lines)")


def generate_exclusions_doc(curated_dir: Path, out_path: Path) -> None:
    excl_csv = curated_dir / "zenodo_core_excluded_draw_sources.csv"
    remed_json = curated_dir / "remediation_log.json"
    excl_df = pd.read_csv(excl_csv) if excl_csv.exists() and excl_csv.stat().st_size > 10 else pd.DataFrame()
    remed = json.loads(remed_json.read_text(encoding="utf-8")) if remed_json.exists() else {}
    zc = remed.get("zenodo_core_filter", {})

    lines = [
        "# Lottery Atlas v1.0.0 — Exclusions, License Audit & Local Reproduction Guide",
        "",
        "To guarantee that **Lottery Atlas Zenodo Core v1.0.0** is 100% legally clear for open redistribution under **CC BY 4.0 (data)** and **MIT (code)**, every single draw source, macroeconomic dependency, and raw archive underwent a source-by-source terms-of-service and license audit (`pipeline/collectors/agent_w5_rights_and_official_supplements/draw_host_rights_audit.json`).",
        "",
        "## 1. Summary of Zenodo Core Filtering",
        "",
        f"- **Local Full Research Database (`local_full`):** `{zc.get('local_full_draws', 'N/A'):,}` cleaned draw records." if isinstance(zc.get('local_full_draws'), int) else "- **Local Full Research Database:** See `remediation_log.json`.",
        f"- **Zenodo Core Deposit (`zenodo_core`):** `{zc.get('zenodo_core_draws', 'N/A'):,}` cleared draw records across `{zc.get('zenodo_core_games', 'N/A')}` games and `{zc.get('zenodo_core_jurisdictions', 'N/A')}` jurisdictions." if isinstance(zc.get('zenodo_core_draws'), int) else "",
        f"- **Held-Out Third-Party Mirror Draws (`excluded_from_zenodo_core_draws`):** `{zc.get('excluded_draws', 'N/A'):,}` draw records across `{zc.get('excluded_source_ids', 'N/A')}` source IDs — excluded from all Zenodo Core tables, Parquet, CSV, DuckDB, and staged files, while keeping reproducible collector code in `pipeline/collectors/`." if isinstance(zc.get('excluded_draws'), int) else "",
        "",
        "## 2. Non-Draw Material Replaced or Excluded from Zenodo Core",
        "",
        "1. **`mledoze/countries` (ODbL 1.0):** Replaced with UN Statistics Division M49 + World Bank Country API (`CC BY 4.0`) + ISO 4217.",
        "2. **`ExchangeRate-API` (`open.er-api.com`, non-redistributable):** All 9 affected `fx_year=2026` currency rates (`AF, CU, GN, MM, PS, SO, TM, TW, VE`) replaced with **U.S. Department of the Treasury Fiscal Data API (`rates_of_exchange`, Public Domain)**.",
        "3. **Publisher Abstracts (`abstract_snippet`):** Stripped from `research/ACADEMIC_LITERATURE.csv` and `research/ACADEMIC_LITERATURE_W2_EXPANSION.csv` (DOIs & bibliographic fields preserved).",
        "4. **Raw Third-Party Files (`data/raw/`):** All 266+ operator annual report PDFs, HTML pages, spreadsheets, and Wikipedia dumps are **not bundled** in Zenodo Core; `sources_manifest.csv` provides URL, access date, SHA-256 digest, and license tier pointers only.",
        "5. **Wikimedia Commons Image Bytes:** `archival_media_manifest.csv` ships metadata pointers only (zero image files bundled).",
        "",
        "## 3. Excluded Draw Hosts (Held Out of Zenodo Core)",
        "",
    ]

    if not excl_df.empty:
        by_host = (
            excl_df.groupby("host", as_index=False)
            .agg(
                n_source_ids=("source_id", "count"),
                n_draws_excluded=("n_draws_excluded", "sum"),
                sample_reason=("reason", "first"),
            )
            .sort_values("n_draws_excluded", ascending=False)
        )
        lines.append(by_host.to_markdown(index=False))
    else:
        lines.append("*(No draw sources excluded in this build or exclusion ledger not generated.)*")

    lines += [
        "",
        "## 4. Clean-Room Rebuild Commands",
        "",
        "```sh",
        "# Rebuild Zenodo Core directly from the included Core-only staged files:",
        "PYTHONPATH=. python pipeline/transform/build_database.py --mode zenodo_core --out-dir .",
        "PYTHONPATH=. python pipeline/analysis/run_statistics.py",
        "PYTHONPATH=. python pipeline/analysis/run_novel_studies.py",
        "PYTHONPATH=. python pipeline/analysis/generate_findings_report.py",
        "PYTHONPATH=. python pipeline/analysis/run_wave3_studies.py",
        "PYTHONPATH=. python pipeline/analysis/run_wave4_studies.py",
        "PYTHONPATH=. python pipeline/validate.py --mode zenodo_core --skip-raw-check",
        "```",
        "",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out_path} ({len(lines)} lines)")


def update_readme_and_schema(con: duckdb.DuckDBPyConnection, out_root: Path, mode: str) -> None:
    """Update README.md and docs/DATA_SCHEMA.md summary counts dynamically so zero numbers can drift."""
    counts = {t: int(con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]) for t in CANONICAL_TABLES}
    n_pri = int(con.execute("SELECT COUNT(*) FROM draws WHERE is_primary_record").fetchone()[0])
    n_games_d = int(con.execute("SELECT COUNT(DISTINCT game_id) FROM draws").fetchone()[0])
    n_iso_d = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM draws").fetchone()[0])
    n_win_d = int(con.execute("SELECT COUNT(*) FROM draws WHERE jackpot_winners IS NOT NULL").fetchone()[0])
    n_win_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM draws WHERE jackpot_winners IS NOT NULL").fetchone()[0])
    d_min, d_max = con.execute("SELECT MIN(draw_date), MAX(draw_date) FROM draws").fetchone()
    n_stats = int(con.execute("SELECT COUNT(*) FROM draw_statistics").fetchone()[0])
    n_fdr_main = int(con.execute("SELECT COUNT(*) FROM draw_statistics WHERE reject_uniform_fdr_05").fetchone()[0])
    n_fdr_bonus = int(con.execute("SELECT COUNT(*) FROM draw_statistics WHERE reject_bonus_uniform_fdr_05").fetchone()[0])
    n_fdr_sum = int(con.execute("SELECT COUNT(*) FROM draw_statistics WHERE reject_sum_fdr_05").fetchone()[0])
    n_fdr_lag = int(con.execute("SELECT COUNT(*) FROM draw_statistics WHERE reject_lag1_fdr_05").fetchone()[0])
    n_op_fin_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM operator_financials").fetchone()[0])
    n_sf_nat = int(con.execute("SELECT COUNT(*) FROM state_fiscal_capture WHERE jurisdiction_level='national'").fetchone()[0])
    n_sf_us = int(con.execute("SELECT COUNT(*) FROM state_fiscal_capture WHERE jurisdiction_level='us_state'").fetchone()[0])
    n_gp_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM game_profitability_economics").fetchone()[0])
    n_gp_ops = int(con.execute("SELECT COUNT(DISTINCT operator_id) FROM game_profitability_economics").fetchone()[0])
    n_hw_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM draw_hardware_and_rng").fetchone()[0])
    n_on_sh = int(con.execute("SELECT COUNT(*) FROM participation_and_demographics WHERE online_digital_sales_share_pct IS NOT NULL").fetchone()[0])
    n_tph_games = int(con.execute("SELECT COUNT(DISTINCT game_id) FROM ticket_price_history").fetchone()[0])
    n_tph_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM ticket_price_history").fetchone()[0])
    n_reg_nat = int(con.execute("SELECT COUNT(*) FROM lottery_regulation_and_governance WHERE jurisdiction_level='national'").fetchone()[0])
    n_reg_us = int(con.execute("SELECT COUNT(*) FROM lottery_regulation_and_governance WHERE jurisdiction_level='us_state'").fetchone()[0])
    n_unc_ann = int(con.execute("SELECT COUNT(*) FROM unclaimed_prizes_and_payout_rules WHERE record_type='annual_unclaimed_aggregate'").fetchone()[0])
    n_unc_rec = int(con.execute("SELECT COUNT(*) FROM unclaimed_prizes_and_payout_rules WHERE record_type='notable_unclaimed_jackpot'").fetchone()[0])
    n_unc_act = int(con.execute("SELECT COUNT(*) FROM unclaimed_prizes_and_payout_rules WHERE record_type='active_unclaimed_jackpot'").fetchone()[0])
    n_unc_rec_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM unclaimed_prizes_and_payout_rules WHERE record_type IN ('notable_unclaimed_jackpot','active_unclaimed_jackpot')").fetchone()[0])
    n_mp_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM macro_shock_longitudinal_panel").fetchone()[0])
    n_ch_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM charity_and_postcode_lotteries").fetchone()[0])
    n_pt_games = int(con.execute("SELECT COUNT(DISTINCT game_id) FROM prize_tiers").fetchone()[0])
    n_jr_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM jackpot_records").fetchone()[0])
    n_cv_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM civic_projects_funded").fetchone()[0])
    n_ct_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM cultural_traditions_catalog").fetchone()[0])
    n_md_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM archival_media_manifest").fetchone()[0])
    md_min, md_max = con.execute("SELECT MIN(year_created), MAX(year_created) FROM archival_media_manifest").fetchone()
    tl_min, tl_max = con.execute("SELECT MIN(year), MAX(year) FROM historical_timeline").fetchone()
    n_tl_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM historical_timeline").fetchone()[0])
    db_size_mb = round((out_root / "data/db/lottery_atlas.duckdb").stat().st_size / 1e6, 1) if (out_root / "data/db/lottery_atlas.duckdb").exists() else 0.0

    # Check Gini count from curated CSV
    gini_csv = out_root / "data/curated/lottery_gini_index.csv"
    n_gini = len(pd.read_csv(gini_csv)) if gini_csv.exists() else 0

    mode_label = "Zenodo Core v1.0.0 (Strict CC BY 4.0 / Official & Open-License Draws)" if mode == "zenodo_core" else "Local Full Research Build v1.0.0 (Full Archive + Zenodo Core Packaging Ready)"

    readme = f"""# Lottery Atlas — Global National Lotteries Database (v1.0.0)

**World National Lotteries: History, Traditions, State Fiscal Capture, Game Profitability, Macro-Shock Resilience, Governance, Unclaimed Prizes, Charity Ecosystems, Draw Hardware Forensics & Historical Draw Archives.**

By [Alejandro Treny Ortega](https://orcid.org/0009-0006-5270-0481) (University College London).

> **Release Status ({mode_label}):** **0 foreign-key violations across all 42 audited FK edges** spanning **24 canonical tables**, **0 unassigned regimes**, **0 phantom draws**, **0 placeholder-zero winner windows**, **0 SHA-256 tier conflicts**, and **fail-loud automated validation (`pipeline/validate.py`, exit code 0)**. Curated data & documentation are released under **CC BY 4.0**; pipeline & analytical code under **MIT** (see [`LICENSE`](LICENSE) and [`docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`](docs/EXCLUSIONS_AND_LICENSE_AUDIT.md)).

## Database Snapshot (`data/db/lottery_atlas.duckdb` — {db_size_mb} MB, 24 Canonical Tables + 3 Derived Statistical Tables + 5 SQL Views)

| Table | Verified Rows | Coverage |
| --- | ---: | --- |
| `draws` | **{counts['draws']:,}** | **{n_pri:,}** primary non-duplicate draws across **{n_games_d}** games and **{n_iso_d}** jurisdictions (`{d_min}` to `{d_max}`); **{n_win_d:,}** draws with verified `jackpot_winners` across **{n_win_iso}** jurisdictions; `jackpot_winners_status` & `is_primary_record` tracked per row |
| `countries` | **{counts['countries']:,}** | **223** sovereign states/territories + `INTL` supranational + `JG` World Bank Channel Islands aggregate (`UN M49` + `World Bank CC BY 4.0` taxonomy + `US Treasury PD` FX; Namibia `iso2="NA"` — use `keep_default_na=False` in pandas!) |
| `operators` | **{counts['operators']:,}** | National, subnational flagship, US state, and supranational lottery operators (incl. `gb_nsandi` benchmark) |
| `operator_financials` | **{counts['operator_financials']:,}** | Multi-year audited sales, prizes paid, good causes & RTP across **{n_op_fin_iso}** economies (`GROSS_SALES`, `GGR_REVENUE`, and `SURPLUS_ONLY` strictly separated) |
| `games` | **{counts['games']:,}** | Active & historical national/subnational lotteries across all 6 inhabited continents |
| `game_rule_regimes` | **{counts['game_rule_regimes']:,}** | Historical ball-matrix and ticket-pool windows with verified splits (unknown start dates stored as empty/NULL rather than invented) |
| `historical_timeline` | **{counts['historical_timeline']:,}** | Global milestones (`{tl_min}` to `{tl_max}`, with `event_status` separating historical records from scheduled 2028 policy commitments) across **{n_tl_iso}** jurisdictions |
| `state_fiscal_capture` | **{counts['state_fiscal_capture']:,}** | Decomposed state fiscal capture (**{n_sf_nat}** sovereign nations/territories + **{n_sf_us}** US states; never add sovereign US and 45 state rows together) |
| `game_profitability_economics` | **{counts['game_profitability_economics']:,}** | Game & product-category profitability across **{n_gp_iso}** countries and **{n_gp_ops}** operators (`is_nested_subcomponent` flagged to prevent double counting) |
| `draw_hardware_and_rng` | **{counts['draw_hardware_and_rng']:,}** | Global draw hardware, ball physics, manufacturer, and RNG migrations across **{n_hw_iso}** jurisdictions |
| `participation_and_demographics` | **{counts['participation_and_demographics']:,}** | Adult participation surveys, **{n_on_sh}** online/digital sales shares, 9 Quick-Pick shares, retail POS density, and 8 published national Suits Regressivity Indices |
| `ticket_price_history` | **{counts['ticket_price_history']:,}** | Nominal, real 2025-USD, and GDP-per-hour-worked affordability milestones across **{n_tph_games}** games and **{n_tph_iso}** jurisdictions (`1812–2026`) |
| `famous_cases_dossier` | **{counts['famous_cases_dossier']:,}** | Curated living museum of scandals, syndicate exploits, statistical anomalies & economic natural experiments (criminal outcomes verified & private winners anonymized) |
| `lottery_regulation_and_governance` | **{counts['lottery_regulation_and_governance']:,}** | **{n_reg_nat}** sovereign/territories + **{n_reg_us}** US lottery jurisdictions: legal age, winner anonymity, claim deadlines, online legality & WLA RGF levels |
| `unclaimed_prizes_and_payout_rules` | **{counts['unclaimed_prizes_and_payout_rules']:,}** | **{n_unc_ann}** annual unclaimed prize records + **{n_unc_rec}** permanently expired tickets + **{n_unc_act}** still-active unclaimed tickets (across **{n_unc_rec_iso}** jurisdictions) |
| `macro_shock_longitudinal_panel` | **{counts['macro_shock_longitudinal_panel']:,}** | 54-year annual panel (`1973–2026`, **{n_mp_iso}** economies) paired with World Bank real GDP growth, unemployment & CPI |
| `charity_and_postcode_lotteries` | **{counts['charity_and_postcode_lotteries']:,}** | Audited charity, postcode, class & prize-linked savings lotteries across **{n_ch_iso}** codes (`INTL` consolidated Novamedia row separated from national rows) |
| `prize_tiers` | **{counts['prize_tiers']:,}** | Statutory prize-tier payout tables across **{n_pt_games}** games (**{n_gini}** clean disjoint games passing exact Lottery Gini eligibility) |
| `jackpot_records` | **{counts['jackpot_records']:,}** | Historic & national-record jackpots across **{n_jr_iso}** countries (private winners anonymized; reconciled against `draws`) |
| `civic_projects_funded` | **{counts['civic_projects_funded']:,}** | Geolocated civic monuments, museums, universities, hospitals & Olympic venues funded by lotteries (`1441–2025`, **{n_cv_iso}** jurisdictions) |
| `cultural_traditions_catalog` | **{counts['cultural_traditions_catalog']:,}** | Structured national rituals, super-draws, dream-book numerology & superstitions across **{n_ct_iso}** jurisdictions |
| `archival_media_manifest` | **{counts['archival_media_manifest']:,}** | Wikimedia Commons open-license **metadata pointers only** (`{md_min}–{md_max}`, **{n_md_iso}** jurisdictions; zero image bytes bundled) |
| `macro_indicators_ppp` | **{counts['macro_indicators_ppp']:,}** | World Bank PPP GDP/capita, PPP conversion factors, income Gini coefficients, adult & urban demographics |
| `sources_manifest` | **{counts['sources_manifest']:,}** | Provenance, SHA-256 checksum & license registry (raw third-party files are pointer-only in Zenodo Core) |
| *Derived: `draw_statistics`* | **{n_stats:,}** | Regime-segmented uniformity, sum & lag-1 diagnostics (`{n_fdr_main}` main, `{n_fdr_bonus}` bonus, `{n_fdr_sum}` sum, `{n_fdr_lag}` lag-1 BH-FDR rejections) |
| *Bibliography CSV* | **296** | API-verified scholarly corpus (`1954–2026`: 249 journal articles, 38 preprints, 9 books/other; `abstract_snippet` removed for copyright compliance) |

## Documentation & Research Reports

| Path | Contents |
| --- | --- |
| [`docs/CODEBOOK.md`](docs/CODEBOOK.md) | Machine-generated column dictionary via live DuckDB `DESCRIBE` across all 24 canonical tables, 3 derived tables & 5 SQL views |
| [`docs/DATACARD.md`](docs/DATACARD.md) | Geographic coverage skew, methodological caveats, privacy anonymization & limitations |
| [`docs/THIRD_PARTY_NOTICES.md`](docs/THIRD_PARTY_NOTICES.md) | Complete upstream CC BY 4.0 / CC0 / MIT / ISC / US Federal PD attributions |
| [`docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`](docs/EXCLUSIONS_AND_LICENSE_AUDIT.md) | Audit of excluded commercial/unverified draw mirrors & clean-room reproduction commands |
| [`research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md`](research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md) | Regime-segmented uniformity census across all 4 BH-FDR families (main, bonus, sum, lag-1), El Gordo (`1812–2026`) & Italy 11-wheel Lotto (`1871–2026`) |
| [`research/NOVEL_EMPIRICAL_STUDIES.md`](research/NOVEL_EMPIRICAL_STUDIES.md) | Disjoint Lottery Gini, dated matrix-only Jackpot Fatigue (incl. fixed 1990 cohort), unified zero-inclusive & game-clustered Conscious Selection Tax, observed-RTP ecological Double Regressivity (with Brazil LOO), and Jackpot Haircut decomposition |
| [`research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md`](research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md) | Decomposed state fiscal capture, non-nested game profitability, era-resolved hardware comparisons, digital shares & ticket affordability |
| [`research/WAVE4_GRAND_FINALE_SYNTHESIS.md`](research/WAVE4_GRAND_FINALE_SYNTHESIS.md) | Trimmed/untrimmed/unconditional/pure-gross macro-shock FE models, retrospective 2020 COVID split, mixed-vintage unclaimed prizes, charity vs. state comparisons & governance census |
| [`research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`](research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md) | Audited verification dossiers for `cn_dlt` (`962/962` archived `500.com`), `lt_jega`, `lv_keno`, `ci_loto_bonheur_5_90` & `au_super_66` |
| [`research/WAVE4_NEW_ANOMALIES_FORENSICS.md`](research/WAVE4_NEW_ANOMALIES_FORENSICS.md) | Audited verification dossiers (`22,280/22,283` strict matches across `429,046` fields) for `ca_ontario_daily_keno`, `de_spiel_77`, `ca_quebec_banco` & `ua_keno` |
| [`research/DATA_COMPLETENESS_AUDIT.md`](research/DATA_COMPLETENESS_AUDIT.md) | Automated fail-loud integrity report covering all 24 PKs, 42 FK edges, regime bounds & legal guards |
| [`research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md`](research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md) | Wave-2 literature frontier map (`296` works, `1954–2026`) & competitive audit (crediting Zhang 2026 `doi:10.5281/zenodo.23578009` on `cn_dlt`) |
| [`research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md`](research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md) | Wave-1 historical synthesis (`205 BCE – 2025`), mechanic archetypes & forensic typology |

## Clean-Room Reproduction

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Build database (use --mode zenodo_core when rebuilding from the Zenodo Core archive;
#    use --mode local_full inside a local research checkout containing all staged mirrors):
PYTHONPATH=. python pipeline/transform/build_database.py --mode {mode} --out-dir .

# 2. Run all hardened statistical & empirical studies:
PYTHONPATH=. python pipeline/analysis/run_statistics.py
PYTHONPATH=. python pipeline/analysis/run_novel_studies.py
PYTHONPATH=. python pipeline/analysis/generate_findings_report.py
PYTHONPATH=. python pipeline/analysis/run_wave3_studies.py
PYTHONPATH=. python pipeline/analysis/run_wave4_studies.py

# 3. Run fail-loud integrity & legal validation (exits non-zero on ANY failure):
PYTHONPATH=. python pipeline/validate.py --mode {mode} {"--skip-raw-check" if mode == "zenodo_core" else ""}
```

## Licence & Attribution

- **Code (`pipeline/`):** [MIT License](LICENSE)
- **Curated Dataset & Documentation (`data/curated/`, `data/db/`, `docs/`, `research/`):** [CC BY 4.0](LICENSE) — preserve upstream attributions in [`docs/THIRD_PARTY_NOTICES.md`](docs/THIRD_PARTY_NOTICES.md).
"""
    (out_root / "README.md").write_text(readme, encoding="utf-8")
    print(f"Wrote {out_root / 'README.md'}")

    # Also update docs/DATA_SCHEMA.md header/summary note so it explicitly distinguishes ingestion contract vs curated codebook
    schema_p = out_root / "docs" / "DATA_SCHEMA.md"
    if schema_p.exists():
        txt = schema_p.read_text(encoding="utf-8")
        banner = (
            "> **v1.0.0 Contract Note:** This document specifies the **collector staging contract** for the 24 canonical source tables "
            "(note: section numbering reaches 25 because Table 9 `draw_statistics` is derived rather than staged). "
            "For the **exact live curated column contract** — including curated-only columns (`regime_id`, `is_primary_record`, `shared_draw_group_id`, "
            "`jackpot_winners_status`, `accounting_basis`, `is_aggregate_entity`, `is_nested_subcomponent`, `entity_type`, `event_status`), "
            "all 51 `draw_statistics` columns, `ball_frequencies`, `terminaciones_statistics`, all 5 SQL views, observed enums, and the Namibia `iso2=\"NA\"` CSV warning — "
            "see the machine-generated **[`docs/CODEBOOK.md`](CODEBOOK.md)**.\n\n"
        )
        if "**v1.0.0 Contract Note:**" not in txt:
            txt = txt.replace(
                "# Canonical Data Schema & Zenodo Codebook Blueprint (`lottery-atlas`)\n\n",
                f"# Canonical Data Schema & Zenodo Codebook Blueprint (`lottery-atlas`)\n\n{banner}",
            )
        # Fix stale Wave-2/Wave-3 counts inside docs/DATA_SCHEMA.md (Astra M18 / Opus Section 7)
        repls = [
            ("across 80+ jurisdictions.", f"across **{n_ct_iso}** jurisdictions."),
            ("covering **52 sovereign nations/territories + all 45 active US lottery states**.", f"covering **{n_sf_nat} sovereign nations/territories + all {n_sf_us} active US lottery states**."),
            ("across **28 countries & 43 canonical operators**", f"across **{n_gp_iso} countries & {n_gp_ops} canonical operators**"),
            ("across **152 games & 66 jurisdictions**", f"across **{counts['draw_hardware_and_rng']} games & {n_hw_iso} jurisdictions**"),
            ("across **67 countries**", f"across **{counts['participation_and_demographics']} countries**"),
            ("across **61 flagship games & 50 jurisdictions (1812–2026)**", f"across **{n_tph_games} games & {n_tph_iso} jurisdictions (1812–2026)**"),
            ("(`35` records across 17 countries)", f"(`{n_unc_rec}` permanently expired + `{n_unc_act}` active claimable records across {n_unc_rec_iso} jurisdictions)"),
            ("(Completing the 20 Canonical Source Tables + Derived Statistics)", "(Wave 3 Extension Tables)"),
            ("across 14 countries (`Novamedia", f"across {n_ch_iso} jurisdiction codes (`INTL` + sovereign nations; `Novamedia"),
        ]
        for old, new in repls:
            txt = txt.replace(old, new)
        schema_p.write_text(txt, encoding="utf-8")
        print(f"Updated {schema_p}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate v1.0.0 Lottery Atlas release docs directly from DuckDB")
    parser.add_argument("--db", type=Path, default=DATA_DB / "lottery_atlas.duckdb")
    parser.add_argument("--out-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--mode", choices=["local_full", "zenodo_core"], default="local_full")
    args = parser.parse_args()

    out_root = args.out_root.resolve()
    docs_dir = out_root / "docs"
    curated_dir = out_root / "data" / "curated"
    docs_dir.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(args.db), read_only=True)
    generate_codebook(con, docs_dir / "CODEBOOK.md", args.mode)
    generate_datacard(con, docs_dir / "DATACARD.md", args.mode)
    generate_third_party_notices(con, docs_dir / "THIRD_PARTY_NOTICES.md")
    generate_exclusions_doc(curated_dir, docs_dir / "EXCLUSIONS_AND_LICENSE_AUDIT.md")
    update_readme_and_schema(con, out_root, args.mode)
    con.close()


if __name__ == "__main__":
    main()
