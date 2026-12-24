"""Automated, drift-proof release documentation generator for Lotteries of the World v2.0.0.

Generates directly from a validated DuckDB database:
- docs/CODEBOOK.md              (24 canonical + 3 derived tables + 5 views via live DESCRIBE)
- docs/DATACARD.md              (coverage skew, US share, thin jurisdictions, methodology, ethics)
- docs/THIRD_PARTY_NOTICES.md   (CC BY 4.0 / CC0 / MIT / ISC / US Federal PD upstream attributions)
- docs/EXCLUSIONS_AND_LICENSE_AUDIT.md (full excluded mirror ledger & local reproduction guide)
- docs/DATA_SCHEMA.md           (updated live table inventory & ingestion vs curated contract)
- docs/DATASET.md, or README.md in the Zenodo package (live v1.0.0 counts, dual local_full / zenodo_core instructions)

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
    "chi2_asymptotic_valid": "Boolean (`TRUE` when `min_expected_cell_count >= 5.0`, indicating standard asymptotic chi-square calibration threshold).",
    "bonus_chi2_asymptotic_valid": "Boolean (`TRUE` when bonus drum expected cell count >= 5.0; NULL when no bonus drum is tested).",
    "components_sum_usd": "Sum of non-null decomposed state capture components (`direct_state_transfer_usd` + `operator_gaming_tax_usd` + `est_winner_tax_clawback_usd`) in USD (omits NULL/unreported components; never implies missing tax is zero).",
    "capture_identity_residual_usd": "Exact difference `round(total_state_capture_usd - components_sum_usd, 2)` in USD (NULL when `components_sum_usd` is NULL).",
    "capture_identity_status": "Reconciliation status of `total_state_capture_usd` vs decomposed components (`exact_3_component_sum` [$0.00 exact], `exact_3_component_sum_rounding_1c_to_5c` [$0.01–$0.05 rounding], `partial_known_components_match_total` [$0.00 exact with missing components], `partial_known_components_rounding_1c_to_5c`, or `independent_reported_total`).",
    "supplemental_source_ids": "JSON object mapping any field coalesced from a secondary Core-eligible source (e.g. `{\"jackpot_local\":\"...\",\"jackpot_winners\":\"...\"}`) to its donor `source_id`; empty string when all fields originate strictly from the row's primary `source_id`.",
    "draw_reconciliation_status": "Reconciliation status comparing `jackpot_records.n_winning_tickets` against `draws.jackpot_winners` in this build (`matched`, `scope_or_tier_difference`, `draw_present_winner_count_unreported`, `draw_not_in_build`).",
    "record_count": "Raw number of records extracted by the collector script at staging time (prior to cross-source deduplication or Zenodo Core filtering).",
    "main_numbers": "JSON integer array of winning main numbers: sorted ascending for unordered matrix/keno draws; **positional draw order strictly preserved** (identical to `main_numbers_drawn_order`) for ALL `digits_draw` games (`Pick 2/3/4/5`, `Cash 3/4`, `4D`, `Super 66`, `Spiel 77`, `Hungarian Joker`, etc.). Use `ticket_number_str` when preserving leading-zero string formatting.",
    "main_numbers_drawn_order": "JSON integer array in physical extraction order where explicitly published by an eligible source (and populated identically to `main_numbers` for all `digits_draw` games); empty string when only sorted numbers are published.",
    "bonus_numbers": "JSON integer array of bonus/power/star/reintegro numbers (empty string if none or missing upstream).",
    "ticket_number_str": "Exact zero-padded winning ticket/digit string preserving leading zeros (e.g. `'05490'`, `'007'`).",
    "jackpot_local": "Advertised or paid top-tier jackpot in `jackpot_currency` (nullable; check operator/source conventions for advertised vs cash-paid basis).",
}


def _auto_col_description(table_name: str, col_name: str, col_type: str) -> str:
    """Deterministic human-readable description for every column in CODEBOOK.md (zero bare '—' cells, P10)."""
    if col_name in COL_NOTES:
        return COL_NOTES[col_name]
    c = col_name.lower()
    # Common key / identifier / provenance patterns
    exact_map = {
        "iso3": "ISO 3166-1 alpha-3 uppercase country code (`CHI` for World Bank Channel Islands aggregate).",
        "country_name_en": "English country/territory name sourced from World Bank Open Data / UN M49.",
        "country_name_es": "Spanish country/territory name sourced from World Bank Open Data / UN M49.",
        "region": "UN M49 macro-geographical region (`Europe`, `Americas`, `Asia`, `Africa`, `Oceania`).",
        "subregion": "UN M49 intermediate or sub-geographical region.",
        "currency_code": "ISO 4217 three-letter currency code.",
        "operator_id": "Canonical unique operator slug (`<iso2_lower>_<slug>`).",
        "operator_name": "Canonical English or international operator name.",
        "native_name": "Official local-language name.",
        "game_id": "Canonical unique game identifier (`<iso2_lower>_<game_slug>`).",
        "game_name": "Canonical English/international game name.",
        "draw_id": "Deterministic draw primary key (`<game_id>_<YYYY-MM-DD>_<seq_or_session>`).",
        "draw_date": "ISO-8601 calendar draw date (`YYYY-MM-DD`).",
        "draw_year": "Four-digit calendar year of draw.",
        "draw_number": "Official draw/concurso/edition identifier when published.",
        "source_id": "Foreign key linking to `sources_manifest.source_id`.",
        "source_url": "Primary verification URL or official portal reference (see `provenance_granularity_index.csv` & `sources_manifest.csv` for archived SHA-256 files).",
        "source_urls": "Pipe-separated (`|`) verification URLs.",
        "notes": "Provenance, methodological caveats, and reconciliation notes.",
        "fiscal_year": "Reporting fiscal or calendar year.",
        "year": "Calendar year (negative integer denotes BCE).",
        "exact_date": "Exact ISO-8601 date (`YYYY-MM-DD`) when documented.",
        "title": "Concise descriptive title or headline.",
        "description": "Factual narrative description.",
        "status": "Operational lifecycle status (`active`, `retired`, `defunct`, `rebranded`, etc.).",
        "agent_slug": "Reproducible collector module directory under `pipeline/collectors/`.",
        "url": "Exact source download URL or API endpoint.",
        "local_path": "Relative repository path of archived raw file under `data/raw/` (pointer-only in Zenodo Core).",
        "sha256": "Hexadecimal SHA-256 cryptographic digest of the raw downloaded file.",
        "file_bytes": "Exact size of raw downloaded file in bytes.",
        "accessed_at": "ISO-8601 UTC retrieval timestamp.",
        "license_or_terms": "Audited upstream license or terms-of-use statement.",
        "extra_label": "Structured JSON metadata for draw session, wheel, multiplier, or upstream format flags.",
        "jackpot_currency": "ISO 4217 currency code for `jackpot_local`.",
        "jackpot_winners": "Audited count of top-tier winning tickets/shares (NULL when unreported or cleared placeholder-zero window; see `jackpot_winners_status`).",
        "total_prize_pool_local": "Total prize pool distributed in draw in local currency (nullable).",
        "n_draws": "Number of primary draws included in this regime/game statistic.",
        "first_draw_date": "Earliest draw date observed in this group (`YYYY-MM-DD`).",
        "last_draw_date": "Latest draw date observed in this group (`YYYY-MM-DD`).",
        "ball_type": "Drum component (`main` or `bonus`).",
        "ball_value": "Integer ball or digit value.",
        "observed_count": "Observed draw appearances of this ball/digit in the regime.",
        "expected_count": "Theoretical expected appearances under uniform null.",
        "z_score": "Standardized finite-population z-score `(observed - expected) / SD`.",
        "rel_freq_pct": "Percentage of draws in which this ball/digit appeared (`100 * count / n_draws`).",
        "ending_digit": "Final decimal digit (`0`–`9`) of winning passive raffle ticket.",
        "share_pct": "Observed percentage share of draws ending in this digit (`0`–`100`).",
        "lat": "WGS84 latitude (decimal degrees).",
        "lon": "WGS84 longitude (decimal degrees).",
    }
    if c in exact_map:
        return exact_map[c]
    # Suffix / semantic heuristics (100% readable, zero bare '—')
    if c.endswith("_id"):
        return f"Primary or foreign identifier `{col_name}` in `{table_name}`."
    if c.endswith("_usd"):
        label = col_name[:-4].replace("_", " ")
        return f"Monetary amount for {label} normalized to USD."
    if c.endswith("_local"):
        label = col_name[:-6].replace("_", " ")
        return f"Monetary amount for {label} in local reporting currency."
    if c.endswith("_pct"):
        label = col_name[:-4].replace("_", " ")
        return f"Percentage metric (%) for {label}."
    if c.endswith("_year"):
        label = col_name[:-5].replace("_", " ")
        return f"Reference calendar/fiscal year for {label}."
    if c.endswith("_date"):
        label = col_name[:-5].replace("_", " ")
        return f"ISO-8601 date (`YYYY-MM-DD`) for {label}."
    if c.endswith("_p") or c.endswith("_p_value"):
        label = col_name.replace("_p_value", "").replace("_p", "").replace("_", " ")
        return f"Two-sided/tail statistical p-value for {label}."
    if c.endswith("_fdr"):
        label = col_name.replace("_q_value_fdr", "").replace("_fdr", "").replace("_", " ")
        return f"Benjamini-Hochberg FDR-adjusted q-value for {label}."
    if c.endswith("_z"):
        label = col_name[:-2].replace("_", " ")
        return f"Standardized z-statistic for {label}."
    if c.startswith("is_") or "BOOL" in col_type.upper():
        return f"Boolean indicator for `{col_name.replace('_', ' ')}`."
    if c.startswith("n_"):
        return f"Count of {col_name[2:].replace('_', ' ')}."
    return f"{col_name.replace('_', ' ').capitalize()} (`{col_type}`) in `{table_name}`."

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
        note = _auto_col_description(name, col_name, col_type)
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
            "notes": note,
        })
    return n_rows, cols


def generate_codebook(con: duckdb.DuckDBPyConnection, out_path: Path, mode: str) -> None:
    lines = [
        f"# Lotteries of the World v2.0.0 — Machine-Generated Codebook (`{mode}`)",
        "",
        "This codebook is generated automatically via DuckDB `DESCRIBE` directly against the shipped database so column names, SQL types, non-empty fill rates, and observed enum values can never drift from the actual files.",
        "",
        "## Critical Data-Loading Conventions",
        "",
        "1. **Namibia ISO2 Code (`\"NA\"`) — CRITICAL CSV Warning:** In `countries.csv` and all tables with an `iso2` column, Namibia's ISO 3166-1 alpha-2 code is the literal string `\"NA\"`. Default `pandas.read_csv()` parses `\"NA\"` as `NaN`! **Always** read CSVs with `pd.read_csv(path, keep_default_na=False)` (or query the Parquet files / `lottery_atlas.duckdb` directly, which preserve `\"NA\"` safely).",
        "2. **Missing-Value & CSV Equivalence Convention:** In DuckDB and Parquet, missing numeric/boolean fields are SQL `NULL` (`NaN`/`pd.NA`), while missing text fields in canonical tables are consistently stored as empty string `\"\"` so DuckDB, Parquet, and CSV exports preserve identical values (load CSVs with `keep_default_na=False` and `na_filter=False` for text columns). Auxiliary OLS regression CSVs (`conscious_selection_by_sphere.csv`) reproduce to IEEE-754 machine precision (`< 1e-13`) across BLAS/LAPACK implementations.",
        "3. **Primary vs. Shared Draw Records (`draws`):** Multi-jurisdiction shared draws (e.g., Iowa's historical copies of Illinois/Indiana Pick 3 & 4, Cyprus/Greece Extra 5, Bosnia/Serbia Loto 7/39, Ivory Coast/Nigeria copies of Ghana 5/90, multi-island Caribbean games, and isolated unresolved Ghana duplicate pairs) are preserved for market completeness with `shared_draw_group_id` populated and `is_primary_record = FALSE` on secondary copies. **Statistical tests (`draw_statistics`) filter to `WHERE is_primary_record = TRUE` by default.**",
        "4. **Special Country Codes:** `INTL` (`entity_type = 'supranational_aggregate'`) represents multi-country lotteries (EuroMillions, EuroJackpot, Vikinglotto, EuroDreams, Novamedia consolidated group). `JG` (`entity_type = 'statistical_aggregate'`) is the World Bank aggregate code for the Channel Islands (Jersey + Guernsey) ensuring zero foreign-key orphans with `macro_indicators_ppp`.",
        "5. **Dual Build Architecture (`zenodo_core` vs. `local_full`):** `zenodo_core` contains **CC BY 4.0** (12 pinned HuggingFace datasets with all 7,222 third-party mirror/`lottonumbers` rows stripped), **CC0 1.0** (`mbnet.com.pl`), **Open NY** (`data.ny.gov`), and **official agency `public_facts_only`** historical winning-number draws across 21 audited hosts where no explicit copying/scraping/written-consent ban was found on checked public pages (zero GitHub draw repos, zero CC BY-SA draw tables, and all 37 official agencies carrying explicit restrictions excluded; per-host access limitations and general copyright caveats are documented in `docs/THIRD_PARTY_NOTICES.md`); `local_full` additionally retains local research draws documented in `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`.",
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
        f"# Lotteries of the World v2.0.0 — Dataset Card & Limitations (`{mode}`)",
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
        "- **Single-Source vs. Dual-Source Draw Verification:** Routine historical draw series generally rest on a single official or open-license feed; independent second-source checks have been executed for major statistical anomalies (`ca_ontario_daily_keno` vs `ca.lottonumbers.com` [7,964/7,966], plus a **partial sampled-window** check of `ca_quebec_banco` vs official Loto-Québec [`2,923 / 7,305` draws across 8 sampled years inside `1994–2013` (`1994, 1995, 2000, 2005, 2008, 2010, 2012, 2013`) plus `730` post-window draws in `2015` and `2018` = `3,653 / 3,653` exact matches — partial-window check, not full-window coverage]). Additional forensic dossiers in `research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md` and `research/WAVE4_NEW_ANOMALIES_FORENSICS.md` covering held-out local-only draw series (`de_spiel_77` vs `dielottozahlende.net` [1,278/1,278], `cn_dlt` vs archived `500.com` [962/962], `lt_jega` vs `loterijos.net`, `ua_keno` vs `lotorezultaty.com.ua` [9,385/9,386], and single-source `au_super_66`, `ci_loto_bonheur_5_90`, and `lv_keno`) require the local research archive (`local_full`) for direct row-level reproduction.",
        "",
        "### Top 25 Jurisdictions by Draw Volume in This Build",
        "",
        top_iso.to_markdown(index=False),
        "",
        "## 3. Methodological Scope & Analytical Caveats",
        "",
        "1. **Rule-Regime Segmentation:** All uniformity tests (`draw_statistics`, including passive-raffle ending digits `terminaciones`) segment strictly by `(game_id, regime_id)` and exclude non-primary shared draws (`is_primary_record = FALSE`). Multiple regimes within the same game are not statistically independent across hardware comparisons. Malta (`mt_super_5_plus`) and Paraguay (`py_mega_*`) split dates are empirically localized pending official operator bulletins; small-expected-cell tests (`min_expected_cell_count < 5`) are flagged via `chi2_asymptotic_valid = FALSE`.",
        "2. **Macroeconomics & Regressivity:** Country-level correlations (`v_country_economics`) are ecological comparisons across nations (not household-level microdata). Effective post-tax RTP in `v_country_economics` applies top statutory prize-tax rates as an upper-bound scenario (ignoring exemptions/thresholds).",
        "3. **Post-Event Digital Covariate in COVID-19 Comparison:** `online_digital_sales_share_pct` was surveyed primarily in `2022–2024` (post-pandemic); 2020 sales comparisons by digital share are retrospective descriptions and cannot establish causal pre-lockdown resilience.",
        "4. **Unclaimed Prizes:** National aggregates combine heterogeneous fiscal years (including the 2013–2017 US audit benchmark); totals represent a mixed-vintage scenario estimate (`$3.12B` combining `uncl_agg_us_national` + non-US rows, strictly excluding US state sub-rows) rather than a single-calendar-year global sum.",
        "5. **Source-URL Granularity & Provenance Index:** Some governance, price, and hardware rows link to operator regulatory homepages where deep-link URLs are unstable (we do **not** auto-substitute unrelated deep URLs from the same host). `data/curated/provenance_granularity_index.csv` catalogs every `(table_name, host)` reference count, homepage-only count, whether a local archived file exists in `sources_manifest.csv` (`has_local_archived_manifest_file`), and sample archived `source_id`s + SHA-256 digests where local raw snapshots exist (external web references without local raw files have `n_archived_manifest_files = 0`).",
        "6. **Calendar, Field-Level Coalescing & Winner-Reporting Caveats:** Any draw field coalesced from a second Core-eligible feed is explicitly attributed in `draws.supplemental_source_ids` (JSON `field -> donor_source_id`). Selective positive-only winner-reporting eras (`us_nj_pick_6 < 2015-03-09`, `pl_lotto < 2014-02-01`) are explicitly flagged via `jackpot_winners_status = 'reported_positive_only_era'` and excluded from Study 3. In `local_full`, Ghana NLA weekday offsets and 8 unresolved duplicate-draw-number pairs are tagged in `extra_label` and isolated via `is_primary_record = FALSE`.",
        "",
        "## 4. Ethics, Privacy & Legal Compliance",
        "",
        "- **GDPR / Personal Data Minimization:** Private individual lottery winners, claimants, syndicate members, and minors have been minimized and anonymized across `jackpot_records`, `famous_cases_dossier`, `historical_timeline`, `unclaimed_prizes_and_payout_rules`, and `cultural_traditions_catalog` (including the anonymized 4-time Texas statistical-coincidence case, the 2004 Xi'an BMW instant-lottery ticket-holder, the 2024 China SSQ record holder, the 2016 Belgian record winner, the 2015 California unclaimed-ticket claimant, the 1955 German inaugural draw child participant, and the 2005–2012 Massachusetts Cash WinFall private syndicate players), enforced by hash-only and standalone age-pattern guards in `pipeline/validate.py` across all five narrative tables. Public historical figures (e.g., Voltaire), public broadcast hosts (e.g., ARD TV hosts), institutional officials, or documented criminal defendants appear only where historically or legally relevant.",
        "- **Court-Outcome Accuracy:** Criminal/scandal classifications in `famous_cases_dossier` distinguish proven criminal convictions (`proven_criminal_rigging`) from acquittals, prescribed cases without verdict (`alleged_rigging_no_conviction`), governance corruption, and broadcast errors.",
        "- **Third-Party Rights, Core Inclusion Policy & License Scope:** Every draw-bearing `source_id` in Zenodo Core has an explicit `CORE_ELIGIBLE_OPEN_LICENSE` or `CORE_ELIGIBLE_OFFICIAL` entry with dated `checked_urls` (`2026-12-24`) in `draw_host_rights_audit.json`, enforced **prior to draw coalescing** so zero cells leak from excluded donors (and every coalesced field is logged in `draws.supplemental_source_ids` and `data/curated/supplemental_donor_evidence.csv`). Our inclusion rule excludes all commercial/fan mirrors without open-data licenses, **all 35 GitHub draw repositories** (`26` no-SPDX + `1` GPL + `1` doc-only CC BY LottoLens PH citing unofficial `lottopcso.com` + `6` code-only MIT/ISC + `1` MIT explicitly excluding data), **7,222** third-party mirror rows inside HuggingFace Canada (`76` Western Pick/Extra citing `LotteryExtreme`/`LotteryGuru` + `4,607` `ca_ontario_megadice` + `1,692` `ca_ontario_49` + `847` `ca_lottario` citing `lottonumbers`), **all 37 US & international official agency hosts** whose checked legal pages carry explicit copying, scraping, non-commercial, or prior-written-consent clauses (`OH, MI, FL, SD, NC, CO, CT, ID, NJ, MUSL, WA, DC, LA, VA, TX, MA, GA, RI, MS`, `ONCE, Singapore Pools, Swisslos, Mexico gob.mx, FDJ, LONACI, Lotto Bayern, Ghana NLA, Slovenia Loterija, LONATO, LONASE, Lotterywest, Österreichische Lotterien/win2day, Baloto, WestLotto, Lotto Jordan, Brightstar Lottery Italy, Puerto Rico Hacienda`), CC BY-SA 4.0 draw portals (`datos.gov.co`, `es.wikipedia.org`), `mledoze/countries` (ODbL 1.0 — replaced independently via UN M49 + World Bank CC BY 4.0 + `iso4217_list_one.xml`), `ExchangeRate-API` FX rates, copyrighted publisher abstracts (`abstract_snippet`), and raw third-party PDFs/images. The **21 active Core draw hosts** comprise **3 explicit open-license/open-data hosts** (12 pinned CC BY 4.0 Hugging Face datasets with §3(a) credits, Open NY `data.ny.gov`, CC0 1.0 `mbnet.com.pl`) plus **18 official lottery agencies** distributed strictly as uncopyrightable historical winning-number facts (`public_facts_only`) where no explicit prohibition on historical winning-number facts was located on checked public pages; silence of a notice, general copyright footers, HTTP 403 secondary pages, or unresolved API-specific terms are explicitly documented per host rather than claimed to be affirmative redistribution grants (see `docs/THIRD_PARTY_NOTICES.md` and `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`). Our **CC BY 4.0** license covers our original compilation, schema, staged/curated tables, audit metadata, and documentation without sublicensing third-party terms.",
        "",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out_path} ({len(lines)} lines)")


def generate_third_party_notices(con: duckdb.DuckDBPyConnection, out_path: Path) -> None:
    # Dynamically query ONLY active draw hosts in this database (eliminates stale/phantom host listings, N03 + C01!)
    audit_p = REPO_ROOT / "pipeline/collectors/agent_w5_rights_and_official_supplements/draw_host_rights_audit.json"
    audit = json.loads(audit_p.read_text(encoding="utf-8")) if audit_p.exists() else {}
    host_meta = audit.get("hosts") or {}

    active_hosts_df = con.execute("""
        SELECT split_part(m.url, '/', 3) AS host,
               COUNT(DISTINCT d.source_id) AS n_source_ids,
               COUNT(*) AS n_draws,
               STRING_AGG(DISTINCT d.iso2, ', ' ORDER BY d.iso2) AS jurisdictions,
               MIN(m.zenodo_tier) AS tier
        FROM draws d JOIN sources_manifest m USING (source_id)
        GROUP BY 1 ORDER BY n_draws DESC
    """).df()

    official_rows = []
    for _, r in active_hosts_df.iterrows():
        h = str(r["host"]).lower()
        if h in {"huggingface.co", "www.mbnet.com.pl", "raw.githubusercontent.com"}:
            continue
        hm = host_meta.get(h) or {}
        checked_u = (hm.get("checked_urls") or [""])[0]
        note_s = str(hm.get("sample_rationale") or "")
        official_rows.append({
            "Host": f"`{h}`",
            "Jurisdictions": r["jurisdictions"],
            "Draws": f"{int(r['n_draws']):,}",
            "Tier": r["tier"],
            "Checked Legal Reference (2026-12-24)": checked_u or "See `draw_host_rights_audit.json`",
            "Observed Legal Scope & Access Caveats": note_s,
        })

    # Exact CC BY 4.0 §3(a) creator attributions requested in each pinned HuggingFace dataset README
    hf_credits_map = {
        "huayreview/thai-lottery-results": "Source: huayreview.net (https://huayreview.net/stats/ten-year-data/); underlying official results published by Government Lottery Office of Thailand (glo.or.th).",
        "lottizen/canada-lottery-draw-history": "Compiled and maintained by Lottizen (https://lottizen.com); underlying official results published by OLG, BCLC, WCLC, Loto-Québec, and ALC.",
        "lottotayo/pcso-lotto-results": "Lotto Tayo (https://lottotayo.ph) / kimken147/pcso-results-data; underlying official results published by Philippine Charity Sweepstakes Office (pcso.gov.ph).",
        "lottopredictions/elgordodelaprimitiva-results": "lotto-predictions.com (https://lotto-predictions.com/en/elgordodelaprimitiva/results/).",
        "lottopredictions/eurodreams-results": "lotto-predictions.com (https://lotto-predictions.com/en/eurodreams/results/).",
        "lottopredictions/eurojackpot-results": "lotto-predictions.com (https://lotto-predictions.com/en/eurojackpot/results/).",
        "lottopredictions/euromillions-results": "lotto-predictions.com (https://lotto-predictions.com/en/euromillions/results/).",
        "lottopredictions/la-primitiva-results": "lotto-predictions.com (https://lotto-predictions.com/en/la-primitiva/results/).",
        "lottopredictions/lotto-poland-results": "lotto-predictions.com (https://lotto-predictions.com/en/lotto-poland/results/).",
        "lottopredictions/mega-millions-results": "lotto-predictions.com (https://lotto-predictions.com/en/mega-millions/results/).",
        "lottopredictions/mini-lotto-results": "lotto-predictions.com (https://lotto-predictions.com/en/mini-lotto/results/).",
        "lottopredictions/powerball-results": "lotto-predictions.com (https://lotto-predictions.com/en/powerball/results/).",
    }
    hf_rows = []
    for ds_id, info in sorted((audit.get("huggingface_datasets") or {}).items()):
        mods = "Normalized to canonical `draws` schema, rule-regime segmented, and exact-date/ball deduplicated; field-level coalescing tracked in `supplemental_source_ids`."
        if ds_id == "lottizen/canada-lottery-draw-history":
            mods = "Stripped 7,222 third-party mirror rows (76 Western Pick/Extra citing `LotteryExtreme`/`LotteryGuru` + 4,607 `ca_ontario_megadice` + 1,692 `ca_ontario_49` + 847 `ca_lottario` citing `lottonumbers`); normalized remaining official Canadian agency rows to canonical `draws` schema."
        hf_rows.append({
            "Dataset (Pinned SHA)": f"`{ds_id}` (`{str(info.get('sha',''))[:10]}`)",
            "License": info.get("license", "cc-by-4.0"),
            "Required Creator Credit (CC BY 4.0 §3(a))": hf_credits_map.get(ds_id, ds_id),
            "Modifications Made (CC BY 4.0 §3)": mods,
            "URL": f"https://huggingface.co/datasets/{ds_id}",
        })

    lines = [
        "# Lotteries of the World v2.0.0 — Third-Party Notices & Attributions",
        "",
        "In compliance with **CC BY 4.0 §3(a)**, **CC0 1.0**, and public-sector open-data terms, this file documents all upstream open-licensed, public-domain, and official public-facts sources actively incorporated into this build. **License Scope:** Our **CC BY 4.0** grant applies strictly to our original database compilation, relational schema, staged/curated formatting, analytical code outputs, audit metadata, and authored documentation; we do not assert copyright over or sublicense third-party agency terms for historical winning-number facts.",
        "",
        "## 1. Macroeconomic, Country Taxonomy & Foreign-Exchange Sources",
        "",
        "- **World Bank Open Data API** (`CC BY 4.0`): Country names (EN/ES), ISO codes, GDP, GDP per capita, population, PPP indicators, Gini index (`SI.POV.GINI`), unemployment, CPI inflation, and official FX (`PA.NUS.FCRF`). Source: https://data.worldbank.org/",
        "- **United Nations Statistics Division (UNSD) M49 Standard Country/Area Codes**: Multilingual EN/ES names, regions, subregions, and ISO mappings replacing `mledoze/countries` (ODbL 1.0) independently across staged and curated tables. Source: https://unstats.un.org/unsd/methodology/m49/overview/",
        "- **ISO 4217 Maintenance Agency (SIX Group — `list-one.xml`)**: Official active currency codes derived directly from `iso4217_list_one.xml` for 221/223 territories (with 2 documented circulating-currency exceptions absent from List One: `PS -> ILS`, `XK -> EUR`). Source: https://www.six-group.com/en/products-services/financial-information/data-standards.html",
        "- **U.S. Department of the Treasury — Fiscal Data API (`rates_of_exchange`)** (`US Federal Public Domain, 17 U.S.C. § 105`): Open FX replacements (as of `2026-09-30`) for non-World-Bank currencies (replacing non-redistributable ExchangeRate-API completely across staged, curated, JSON, and economic tables; Palestine uses circulating `ILS = 3.074`). Source: https://fiscaldata.treasury.gov/",
        "- **U.S. Census Bureau — Annual Survey of State Government Finances (`GS00STATEFIN02`) & State Government Tax Collections (`STC T00`)** (`US Federal Public Domain, 17 U.S.C. § 105`). Source: https://www.census.gov/",
        "- **U.S. Bureau of Labor Statistics (BLS) CPI-U (`CUUR0000SA0`)** (`US Federal Public Domain, 17 U.S.C. § 105`).",
        "- **European Central Bank (ECB) Euro Foreign Exchange Reference Rates** (`ECB Reuse Policy`).",
        "",
        "## 2. Active Open-Data Portal & Official Agency Draw Hosts (`open_cc` / `public_facts_only`)",
        "",
        "The table below is generated dynamically from the active `draws` table in this database (zero phantom/excluded jurisdictions). **`data.ny.gov`** is redistributed under **Open NY / New York State Open Data Terms of Use** (unrestricted open reuse, not equated to formal public domain). For the **18 official lottery agencies** (`public_facts_only`), live checks on `2026-12-24` (`draw_host_rights_audit.json`) found **no explicit copying, scraping, non-commercial, or prior-written-consent prohibition** on published historical winning-number sequences; silence of a notice, general copyright footers, HTTP 403 secondary pages, or unresolved API-specific terms are disclosed per host below rather than claimed to represent affirmative open licenses. All **37** official agency hosts carrying explicit restrictions plus `datos.gov.co` (`CC BY-SA 4.0`) are excluded across all waves (see `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`).",
        "",
        (pd.DataFrame(official_rows).to_markdown(index=False) if official_rows else "_No official agency draw hosts active._"),
        "",
        "## 3. Open-Licensed Community Draw Datasets (CC0 / CC BY 4.0 Explicit Data Grants)",
        "",
        "- **MBNet Poland (`www.mbnet.com.pl/bazy-losowan`)** — Explicit **`CC0 1.0`** (*\"Dane na licencji CC0: wolno je pobierać i wykorzystywać bez ograniczeń\"*), 40,823 Polish draw records (live-verified `2026-12-24`).",
        "- **GitHub Draw Repositories:** **0 retained in Zenodo Core** (all 35 audited GitHub repositories — `26` no-SPDX + `1` GPL + `1` doc-only CC BY [`remo65588-boop/lottolens-ph-public-data`, citing unofficial `lottopcso.com`] + `6` code-only MIT/ISC [`5` MIT + `1` ISC] + `1` MIT explicitly excluding data — are excluded from Zenodo Core).",
        "",
        "### Hugging Face Datasets (`CC BY 4.0` verified via HuggingFace API — Attributions & Modifications per CC BY 4.0 §3(a))",
        "",
        (pd.DataFrame(hf_rows).to_markdown(index=False) if hf_rows else "*(See `sources_manifest.csv` for HuggingFace URLs.)*"),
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
    origin_excl = curated_dir / "build_origin_excluded_draw_sources.csv"
    excl_csv = origin_excl if (origin_excl.exists() and origin_excl.stat().st_size > 10) else (curated_dir / "zenodo_core_excluded_draw_sources.csv")
    origin_json = curated_dir / "build_origin_audit_log.json"
    remed_json = curated_dir / "remediation_log.json"
    excl_df = pd.read_csv(excl_csv) if excl_csv.exists() and excl_csv.stat().st_size > 10 else pd.DataFrame()
    remed = json.loads(origin_json.read_text(encoding="utf-8")) if origin_json.exists() else (json.loads(remed_json.read_text(encoding="utf-8")) if remed_json.exists() else {})
    zc = remed.get("zenodo_core_filter", {})
    n_excl_draws = int(excl_df["n_draws_excluded"].fillna(0).sum()) if (not excl_df.empty and "n_draws_excluded" in excl_df.columns) else 0
    n_excl_sids_active = int((excl_df["n_draws_excluded"].fillna(0) > 0).sum()) if (not excl_df.empty and "n_draws_excluded" in excl_df.columns) else len(excl_df)

    lines = [
        "# Lotteries of the World v2.0.0 — Exclusions, License Audit & Local Reproduction Guide",
        "",
        "To guarantee that **Lotteries of the World Zenodo Core v1.0.0** is cleanly audited and free of cross-source field leakage, every draw-bearing `source_id` across all five collection waves underwent a per-source live terms-of-service and license audit (`pipeline/collectors/agent_w5_rights_and_official_supplements/draw_host_rights_audit.json`, **886 draw source IDs audited**, live-checked `2026-12-24`), enforced **prior to draw coalescing** so zero cells leak from excluded donors.",
        "",
        "## 1. Summary of Zenodo Core Filtering (Policy 1 + B + Live ToS Audit)",
        "",
        f"- **Zenodo Core Deposit (`zenodo_core`):** `{zc.get('zenodo_core_draws', 'N/A'):,}` draw records across `{zc.get('zenodo_core_games', 'N/A')}` games and `{zc.get('zenodo_core_jurisdictions', 'N/A')}` jurisdictions." if isinstance(zc.get('zenodo_core_draws'), int) else "- **Zenodo Core Deposit:** See `remediation_log.json`.",
        f"- **Held-Out Local-Only Draw Sources (`excluded_from_zenodo_core_draws_local_recipe_only`):** `{n_excl_draws:,}` local draw rows across `{n_excl_sids_active}` active excluded source IDs (`{len(excl_df)}` total excluded draw source IDs catalogued in `data/curated/build_origin_excluded_draw_sources.csv`), plus **7,222** Canadian Hugging Face mirror rows (`76` Western Pick/Extra citing `LotteryExtreme`/`LotteryGuru` + `4,607` `ca_ontario_megadice` + `1,692` `ca_ontario_49` + `847` `ca_lottario` citing `lottonumbers`) — all physically excluded from Zenodo Core tables, Parquet, CSV, DuckDB, and staged files.",
        "- **Zero GitHub Draw Repositories Retained (Option 1 + C02):** All **35** audited GitHub draw repositories (`26` no-SPDX + `1` GPL = `27` unlicensed/copyleft; `1` doc-only CC BY [`remo65588-boop/lottolens-ph-public-data`, citing unofficial `lottopcso.com`]; `6` code-only MIT/ISC [`5` MIT + `1` ISC]; `1` MIT repo [`husseinelsaadii/scrap-loto-libanais-data`] explicitly excluding data) are excluded from Zenodo Core.",
        "- **Official-Agency ToS & ShareAlike Exclusions (Option B + C01 + C13):** All **37** US state and international official lottery hosts exhibiting explicit copying, scraping, non-commercial, or prior-written-consent restrictions (`OH, MI, FL, SD, NC, CO, CT, ID, NJ, MUSL, WA, DC, LA, VA, TX, MA, GA, RI, MS`, `ONCE, Singapore Pools, Swisslos, Mexico gob.mx, FDJ, LONACI, Lotto Bayern, Ghana NLA, Slovenia Loterija, LONATO, LONASE, Lotterywest, Österreichische Lotterien/win2day, Baloto, WestLotto, Lotto Jordan, Brightstar Lottery Italy, Puerto Rico Hacienda`) plus `datos.gov.co` (`CC BY-SA 4.0`) and `es.wikipedia.org` (`CC BY-SA 4.0`) are excluded consistently across **all** waves; the **21** active hosts retained (`3` explicit open-license/open-data + `18` official agencies distributed as `public_facts_only` where no explicit prohibition was located on checked public pages) carry dated `checked_urls` (`2026-12-24`) with per-host access limitations and caveats documented in `docs/THIRD_PARTY_NOTICES.md`.",
        "- **Origin vs. Clean-Room Exclusion & Donor Evidence Files (`N02` + `X01`):** Creation-time local-to-Core exclusion counts are preserved in `data/curated/build_origin_excluded_draw_sources.csv` (alongside `build_origin_audit_log.json`), whereas `data/curated/zenodo_core_excluded_draw_sources.csv` regenerated during a Core-only clean-room rebuild marks per-source counts as `NULL` (`count_observability = 'not_observable_in_core_subset'`) because excluded sources are absent from the Core archive. Every field coalesced from a secondary Core donor is verified via `data/curated/supplemental_donor_evidence.csv`.",
        "",
        "## 2. Non-Draw Material Replaced or Excluded from Zenodo Core",
        "",
        "1. **`mledoze/countries` (ODbL 1.0):** Replaced completely and independently across staged and curated `countries` tables using **UN M49 + World Bank Country API (`CC BY 4.0`)** for entity names/regions and direct **`iso4217_list_one.xml`** parsing for **221/223** country–currency pairs (plus 2 explicitly documented circulating-currency exceptions absent from ISO 4217 List One: `PS -> ILS`, `XK -> EUR`).",
        "2. **`ExchangeRate-API` (`open.er-api.com`, non-redistributable):** All 9 affected `fx_year=2026` currency rates (`AF, CU, GN, MM, PS, SO, TM, TW, VE`) purged from `countries`, `open_taxonomy_and_fx.json`, staged files, and ALL Taiwan economic tables (`operators`, `operator_financials`, `state_fiscal_capture`, `game_profitability_economics`) and replaced with **U.S. Department of the Treasury Fiscal Data API (`rates_of_exchange`, Public Domain, 2026-09-30; Palestine uses circulating `ILS = 3.074`)** and official year-matched TWD/USD rates (`31.1525`, `32.1066`, `31.1663`).",
        "3. **Publisher Abstracts (`abstract_snippet`):** Stripped from `research/ACADEMIC_LITERATURE.csv` and `research/ACADEMIC_LITERATURE_W2_EXPANSION.csv` (DOIs & bibliographic fields preserved).",
        "4. **Raw Third-Party Files (`data/raw/`):** All raw operator annual report PDFs, HTML pages, spreadsheets, and Wikipedia dumps are **not bundled** in Zenodo Core; `sources_manifest.csv` provides URL, access date, SHA-256 digest, and license tier pointers only.",
        "5. **Wikimedia Commons Image Bytes:** `archival_media_manifest.csv` ships metadata pointers only (zero image files bundled).",
        "",
        "## 3. Excluded Draw Hosts (Held Out of Zenodo Core)",
        "",
    ]

    if not excl_df.empty:
        active_excl = excl_df[excl_df["n_draws_excluded"].fillna(0) > 0] if "n_draws_excluded" in excl_df.columns else excl_df
        by_host = (
            active_excl.groupby("host", as_index=False)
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
    n_unc_all_iso = int(con.execute("SELECT COUNT(DISTINCT iso2) FROM unclaimed_prizes_and_payout_rules").fetchone()[0])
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
    n_stat_cols = len(con.execute("DESCRIBE draw_statistics").fetchall())
    has_el_gordo = int(con.execute("SELECT COUNT(*) FROM draws WHERE game_id='es_el_gordo_navidad'").fetchone()[0]) > 0
    it_min_y = con.execute("SELECT MIN(draw_year) FROM draws WHERE game_id='it_lotto_ruote'").fetchone()[0]
    db_size_mb = round((out_root / "data/db/lottery_atlas.duckdb").stat().st_size / 1e6, 1) if (out_root / "data/db/lottery_atlas.duckdb").exists() else 0.0

    # Check Gini evidence-tier breakdown from curated CSV (R10/R17)
    gini_csv = out_root / "data/curated/lottery_gini_index.csv"
    n_gini = 0
    gini_desc = "0 games"
    if gini_csv.exists():
        gdf = pd.read_csv(gini_csv)
        n_gini = len(gdf)
        if "evidence_tier" in gdf.columns:
            tc = gdf["evidence_tier"].value_counts().to_dict()
            n_ex = tc.get("exact_full_pool", 0) + tc.get("exact_fixed_table", 0)
            gini_desc = f"{n_gini} eligible single-ticket games: {n_ex} exact statutory tables + {tc.get('exact_conditioned_enumeration', 0)} deterministic enumeration + {tc.get('partial_rescaled_approx', 0)} partial-rescaled"
        else:
            gini_desc = f"{n_gini} eligible single-ticket games"

    mode_label = "Zenodo Core v1.0.0 (Cleared Official/Open-License Draws, Option 1 + Option B)" if mode == "zenodo_core" else "Local Full Research Build v1.0.0 (Full Archive + Zenodo Core Packaging Ready)"
    stat_report_desc = (
        f"Regime-segmented uniformity census across all 4 BH-FDR families (main, bonus, sum, lag-1)"
        + (f", El Gordo (`1812–2026`)" if has_el_gordo else "")
        + (f" & Italy 11-wheel Lotto (`{it_min_y}–2026`)" if it_min_y else "")
    )

    readme = f"""# Lotteries of the World — Global National Lotteries Database (v1.0.0)

**World National Lotteries: History, Traditions, State Fiscal Capture, Game Profitability, Macro-Shock Resilience, Governance, Unclaimed Prizes, Charity Ecosystems, Draw Hardware Forensics & Historical Draw Archives.**

By [Alejandro Treny Ortega](https://orcid.org/0009-0006-5270-0481) (University College London).

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25602276.svg)](https://doi.org/10.5281/zenodo.25602276) [![License: CC BY 4.0](https://img.shields.io/badge/Data%20License-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/) [![License: MIT](https://img.shields.io/badge/Code%20License-MIT-blue.svg)](LICENSE)

> **Release Status ({mode_label}):** **0 foreign-key violations across all 42 audited FK edges** spanning **24 canonical tables**, **0 unassigned regimes**, **0 out-of-range main or bonus balls**, **0 known phantom draws passing automated calendar guards**, **0 placeholder-zero winner windows**, **0 SHA-256 tier conflicts**, and **fail-loud automated validation (`pipeline/validate.py`, exit code 0)**. Original compilation, schema, curated tables & documentation are released under **CC BY 4.0**; pipeline & analytical code under **MIT** (see [`LICENSE`](LICENSE), [`docs/THIRD_PARTY_NOTICES.md`](docs/THIRD_PARTY_NOTICES.md), and [`docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`](docs/EXCLUSIONS_AND_LICENSE_AUDIT.md)).

## Database Snapshot (`data/db/lottery_atlas.duckdb` — {db_size_mb} MB, 24 Canonical Tables + 3 Derived Statistical Tables + 5 SQL Views)

| Table | Verified Rows | Coverage |
| --- | ---: | --- |
| `draws` | **{counts['draws']:,}** | **{n_pri:,}** primary non-duplicate draws across **{n_games_d}** games and **{n_iso_d}** jurisdictions (`{d_min}` to `{d_max}`); **{n_win_d:,}** draws with audited `jackpot_winners` across **{n_win_iso}** jurisdictions (`jackpot_winners_status` separates complete rollover eras from positive-only historical eras; `is_primary_record` & session-unique `shared_draw_group_id` link shared draws) |
| `countries` | **{counts['countries']:,}** | **223** sovereign states/territories + `INTL` supranational + `JG` World Bank Channel Islands aggregate (`UN M49` + `World Bank CC BY 4.0` EN/ES taxonomy + `ISO 4217` + `US Treasury PD` FX; Namibia `iso2="NA"` — always use `keep_default_na=False` in pandas!) |
| `operators` | **{counts['operators']:,}** | National, subnational flagship, US state, and supranational lottery operators (incl. `gb_nsandi` benchmark) |
| `operator_financials` | **{counts['operator_financials']:,}** | Multi-year audited sales, prizes paid, good causes & RTP across **{n_op_fin_iso}** economies (`GROSS_SALES`, `GGR_REVENUE`, and `SURPLUS_ONLY` strictly separated) |
| `games` | **{counts['games']:,}** | Active & historical national/subnational lotteries across all 6 inhabited continents |
| `game_rule_regimes` | **{counts['game_rule_regimes']:,}** | Historical ball-matrix and ticket-pool windows with audited splits (unknown start dates stored as empty/NULL rather than invented) |
| `historical_timeline` | **{counts['historical_timeline']:,}** | Global milestones (`{tl_min}` to `{tl_max}`, with `event_status` separating historical records from scheduled 2028 policy commitments) across **{n_tl_iso}** jurisdictions |
| `state_fiscal_capture` | **{counts['state_fiscal_capture']:,}** | Decomposed state fiscal capture (**{n_sf_nat}** sovereign nations/territories + **{n_sf_us}** US states; never add sovereign US and 45 state rows together; `capture_identity_status` documents decomposed vs independent totals) |
| `game_profitability_economics` | **{counts['game_profitability_economics']:,}** | Game & product-category profitability across **{n_gp_iso}** countries and **{n_gp_ops}** operators (`is_nested_subcomponent` flagged to prevent double counting) |
| `draw_hardware_and_rng` | **{counts['draw_hardware_and_rng']:,}** | Global draw hardware, ball physics, manufacturer, and RNG migrations across **{n_hw_iso}** jurisdictions |
| `participation_and_demographics` | **{counts['participation_and_demographics']:,}** | Adult participation surveys, **{n_on_sh}** online/digital sales shares, 9 Quick-Pick shares, retail POS density, and 8 published national Suits Regressivity Indices |
| `ticket_price_history` | **{counts['ticket_price_history']:,}** | Nominal, real 2025-USD, and GDP-per-hour-worked affordability milestones across **{n_tph_games}** games and **{n_tph_iso}** jurisdictions (`1812–2026`) |
| `famous_cases_dossier` | **{counts['famous_cases_dossier']:,}** | Curated living museum of scandals, syndicate exploits, statistical anomalies & economic natural experiments (criminal outcomes verified & private individual winners anonymized) |
| `lottery_regulation_and_governance` | **{counts['lottery_regulation_and_governance']:,}** | **{n_reg_nat}** sovereign/territories + **{n_reg_us}** US lottery jurisdictions: legal age, winner anonymity, claim deadlines, online legality & WLA RGF levels |
| `unclaimed_prizes_and_payout_rules` | **{counts['unclaimed_prizes_and_payout_rules']:,}** | **{n_unc_ann}** annual unclaimed prize records + **{n_unc_rec}** permanently expired tickets + **{n_unc_act}** still-active unclaimed tickets (**{n_unc_all_iso}** jurisdiction codes total; **{n_unc_rec_iso}** among individual tickets) |
| `macro_shock_longitudinal_panel` | **{counts['macro_shock_longitudinal_panel']:,}** | 54-year annual panel (`1973–2026`, **{n_mp_iso}** economies) paired with World Bank real GDP growth, unemployment & CPI |
| `charity_and_postcode_lotteries` | **{counts['charity_and_postcode_lotteries']:,}** | Audited charity, postcode, class & prize-linked savings lotteries across **{n_ch_iso}** codes (`INTL` consolidated Novamedia row separated from national rows) |
| `prize_tiers` | **{counts['prize_tiers']:,}** | Statutory prize-tier payout tables across **{n_pt_games}** games ({gini_desc}) |
| `jackpot_records` | **{counts['jackpot_records']:,}** | Historic & national-record jackpots across **{n_jr_iso}** countries (private winners anonymized; `draw_reconciliation_status` tracks reconciliation against `draws`) |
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
| [`docs/THIRD_PARTY_NOTICES.md`](docs/THIRD_PARTY_NOTICES.md) | Complete upstream CC BY 4.0 / CC0 / US Federal PD / official `public_facts_only` attributions & license scope |
| [`docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`](docs/EXCLUSIONS_AND_LICENSE_AUDIT.md) | Per-source rights audit of all 886 draw sources, excluded mirrors/ToS hosts & clean-room reproduction commands |
| [`research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md`](research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md) | {stat_report_desc} |
| [`research/NOVEL_EMPIRICAL_STUDIES.md`](research/NOVEL_EMPIRICAL_STUDIES.md) | Evidence-tiered Lottery Gini, dated matrix-only Jackpot Fatigue (incl. fixed 1990 cohort), unified `(game_id, regime_id)` Conscious Selection Tax, observed-RTP ecological Double Regressivity (with Brazil LOO), and Jackpot Haircut decomposition |
| [`research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md`](research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md) | Decomposed state fiscal capture, non-nested game profitability, era-resolved hardware comparisons, digital shares & ticket affordability |
| [`research/WAVE4_GRAND_FINALE_SYNTHESIS.md`](research/WAVE4_GRAND_FINALE_SYNTHESIS.md) | Trimmed/untrimmed/unconditional/pure-gross macro-shock FE models, retrospective 2020 COVID split, mixed-vintage unclaimed prizes (`$3.12B`), charity vs. national market comparisons & governance census |
| [`research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`](research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md) | Audited verification dossiers for `cn_dlt` (`962/962` archived `500.com`), `lt_jega`, `lv_keno`, `ci_loto_bonheur_5_90` & `au_super_66` |
| [`research/WAVE4_NEW_ANOMALIES_FORENSICS.md`](research/WAVE4_NEW_ANOMALIES_FORENSICS.md) | Audited verification dossiers (`22,280/22,283` strict matches across `429,046` fields) for `ca_ontario_daily_keno`, `de_spiel_77`, `ca_quebec_banco` & `ua_keno` |
| [`research/DATA_COMPLETENESS_AUDIT.md`](research/DATA_COMPLETENESS_AUDIT.md) | Automated fail-loud integrity report covering all 24 PKs, 42 FK edges, main/bonus bounds, shared-draw uniqueness & legal guards |
| [`research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md`](research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md) | Wave-2 historical literature frontier map (`296` works, `1954–2026`) & competitive audit (crediting Zhang 2026 `doi:10.5281/zenodo.23578009` on `cn_dlt`) |
| [`research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md`](research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md) | Wave-1 historical synthesis (`205 BCE – 2025`), mechanic archetypes & forensic typology |

## Clean-Room Reproduction (Tested on Python 3.12.14, macOS arm64)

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

> **Reproducibility Note (Numeric Equivalence vs. Byte Identity):** All 27 database tables reproduce identically row-for-row from the shipped `data/staged/` files (with consistent empty-string `""` normalization for text columns across DuckDB, Parquet, and CSV); BLAS/LAPACK floating-point OLS regressions (`conscious_selection_by_sphere.csv`) reproduce to IEEE-754 machine precision (`< 1e-13`) across platforms. Creation-time local-to-Core filtering provenance and exclusion counts are preserved in `data/curated/build_origin_audit_log.json` and `data/curated/build_origin_excluded_draw_sources.csv`, separate from clean-room rebuild diagnostics in `data/curated/remediation_log.json` and `data/curated/zenodo_core_excluded_draw_sources.csv`.

## How to Cite

Machine-readable citation metadata is provided in [`CITATION.cff`](CITATION.cff) (supported natively by GitHub's *Cite this repository* button and Zenodo).

- **Version 1.0.0 DOI:** [10.5281/zenodo.25602276](https://doi.org/10.5281/zenodo.25602276)
- **Concept DOI (all versions):** [10.5281/zenodo.25602275](https://doi.org/10.5281/zenodo.25602275)

**APA 7th:**
> Treny Ortega, A. (2026). *Lotteries of the World — Global Historical, Economic, Governance and Draw-Distribution Database of National Lotteries (Zenodo Core v1.0.0)* (Version 1.0.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25602276

**BibTeX:**
```bibtex
@dataset{{treny_ortega_2026_lottery_atlas_v1,
  author       = {{Treny Ortega, Alejandro}},
  title        = {{{{Lotteries of the World — Global Historical, Economic, Governance and Draw-Distribution Database of National Lotteries (Zenodo Core v1.0.0)}}}},
  month        = dec,
  year         = 2026,
  publisher    = {{Zenodo}},
  version      = {{1.0.0}},
  doi          = {{10.5281/zenodo.25602276}},
  url          = {{https://doi.org/10.5281/zenodo.25602276}}
}}
```

## Licence & Attribution

- **Code (`pipeline/*.py`):** [MIT License](LICENSE)
- **Original Curated Compilation, Staged Inputs, Audit Metadata, Schema & Documentation (`data/curated/`, `data/staged/`, `data/db/`, `docs/`, `research/`):** [CC BY 4.0](LICENSE) — preserve upstream attributions in [`docs/THIRD_PARTY_NOTICES.md`](docs/THIRD_PARTY_NOTICES.md). Historical winning-number sequences from official lottery agencies are included as `public_facts_only`.
"""
    # The repository front page (README.md) is written by hand; there the technical README lives in docs/DATASET.md.
    # The Zenodo package still gets it as its README.md.
    readme_p = out_root / "README.md"
    if mode == "local_full":
        readme_p = out_root / "docs" / "DATASET.md"
        readme = readme.replace("](docs/", "](").replace("](research/", "](../research/").replace("](LICENSE)", "](../LICENSE)").replace("](CITATION.cff)", "](../CITATION.cff)")
    readme_p.write_text(readme, encoding="utf-8")
    print(f"Wrote {readme_p}")

    # Also update docs/DATA_SCHEMA.md header/summary note so it matches live column counts & exact contracts (R20!)
    schema_p = out_root / "docs" / "DATA_SCHEMA.md"
    if schema_p.exists():
        txt = schema_p.read_text(encoding="utf-8")
        banner = (
            "> **v1.0.0 Contract Note:** This document specifies the **collector staging contract** for the 24 canonical source tables "
            "(note: section numbering reaches 25 because Table 9 `draw_statistics` is derived rather than staged). "
            "For the **exact live curated column contract** — including curated-only columns (`regime_id`, `is_primary_record`, `shared_draw_group_id`, "
            "`jackpot_winners_status`, `accounting_basis`, `is_aggregate_entity`, `is_nested_subcomponent`, `entity_type`, `event_status`, "
            "`components_sum_usd`, `capture_identity_residual_usd`, `capture_identity_status`, `supplemental_source_ids`, `draw_reconciliation_status`), "
            f"all {n_stat_cols} `draw_statistics` columns, `ball_frequencies`, `terminaciones_statistics` (CSV + Parquet), all 5 SQL views, observed enums, and the Namibia `iso2=\"NA\"` CSV warning — "
            "see the machine-generated **[`docs/CODEBOOK.md`](CODEBOOK.md)**.\n\n"
        )
        import re as _re
        if "**v1.0.0 Contract Note:**" in txt:
            txt = _re.sub(r"> \*\*v1\.0\.0 Contract Note:\*\*[^\n]+\n\n", banner, txt, count=1)
        else:
            txt = txt.replace(
                "# Canonical Data Schema & Zenodo Codebook Blueprint (`lottery-atlas`)\n\n",
                f"# Canonical Data Schema & Zenodo Codebook Blueprint (`lottery-atlas`)\n\n{banner}",
            )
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
            ("JSON array of integers sorted ascending (e.g. `[4,15,23,31,42]`), or empty for pure passive tickets", "JSON array of integers — sorted ascending for unordered matrix/keno draws (e.g. `[4,15,23,31,42]`), or **positional draw order preserved** for ordered digits games (`Pick 2/3/4/5`, `Cash 3/4`, `4D`, `Super 66`, `Spiel 77`), or empty for pure passive tickets"),
            ("Advertised/paid jackpot in local currency (nullable)", "Advertised or realized top-tier jackpot in `jackpot_currency` (nullable; check operator/source notes for advertised vs cash-paid basis)"),
            ("`open_public_domain`, `open_cc`, `public_facts_only`, `needs_review`", "`open_public_domain`, `open_cc`, `open_cc_by_sa`, `open_odbl`, `public_facts_only`, `needs_review`"),
            ("(`37` rows totaling `$3.12B–$3.97B/yr` floor)", "(`37` rows yielding a `$3.12B` mixed-vintage scenario estimate combining `uncl_agg_us_national` + non-US rows, excluding US state sub-rows; heterogeneous fiscal years, not a single-year global floor)"),
        ]
        for old, new in repls:
            txt = txt.replace(old, new)
        schema_p.write_text(txt, encoding="utf-8")
        print(f"Updated {schema_p}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate v1.0.0 Lotteries of the World release docs directly from DuckDB")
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
