"""Canonical schema, provenance helpers, and validation utilities for Lottery Atlas."""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = REPO_ROOT / "data" / "raw"
DATA_STAGED = REPO_ROOT / "data" / "staged"
DATA_CURATED = REPO_ROOT / "data" / "curated"
DATA_DB = REPO_ROOT / "data" / "db"

SCHEMAS: dict[str, list[str]] = {
    "countries": [
        "iso2",
        "iso3",
        "country_name_en",
        "country_name_es",
        "region",
        "subregion",
        "currency_code",
        "has_national_lottery",
        "legal_status_summary",
        "first_recorded_lottery_year",
        "modern_national_lottery_year",
        "state_monopoly_model",
        "tax_regime_type",
        "tax_rate_top_pct",
        "tax_exempt_threshold_local",
        "tax_notes",
        "gdp_usd",
        "gdp_per_capita_usd",
        "population",
        "macro_year",
        "fx_local_per_usd",
        "fx_year",
        "cultural_tradition_summary",
        "notable_annual_event",
        "confidence_grade",
        "source_urls",
    ],
    "operators": [
        "operator_id",
        "iso2",
        "participating_iso2",
        "operator_name",
        "native_name",
        "founded_year",
        "status",
        "ownership_type",
        "regulator_name",
        "associations",
        "website_url",
        "beneficiary_causes",
        "beneficiary_notes",
        "latest_fiscal_year",
        "annual_sales_local",
        "annual_sales_currency",
        "annual_sales_usd",
        "annual_prizes_paid_local",
        "annual_prizes_paid_usd",
        "annual_good_causes_usd",
        "overall_payout_ratio_pct",
        "good_causes_ratio_pct",
        "source_urls",
        "notes",
    ],
    "operator_financials": [
        "operator_id",
        "iso2",
        "fiscal_year",
        "currency_code",
        "gross_sales_local",
        "prizes_paid_local",
        "good_causes_local",
        "gross_sales_usd",
        "prizes_paid_usd",
        "good_causes_usd",
        "payout_ratio_pct",
        "source_type",
        "source_url",
        "notes",
    ],
    "games": [
        "game_id",
        "operator_id",
        "iso2",
        "game_name",
        "native_name",
        "is_national_flagship",
        "mechanic_family",
        "draw_mechanism",
        "launch_year",
        "end_year",
        "status",
        "draw_frequency",
        "current_main_pick_k",
        "current_main_pool_n",
        "current_bonus_pick_m",
        "current_bonus_pool_b",
        "bonus_from_same_pool",
        "ticket_space_size",
        "jackpot_odds_denominator",
        "ticket_price_local",
        "ticket_price_currency",
        "ticket_price_usd",
        "nominal_rtp_pct",
        "jackpot_structure",
        "record_jackpot_local",
        "record_jackpot_currency",
        "record_jackpot_usd",
        "record_jackpot_date",
        "annual_prize_pool_usd",
        "tradition_and_context",
        "source_urls",
    ],
    "game_rule_regimes": [
        "regime_id",
        "game_id",
        "effective_from",
        "effective_to",
        "main_pick_k",
        "main_pool_n",
        "main_min_val",
        "main_max_val",
        "bonus_pick_m",
        "bonus_pool_b",
        "bonus_from_same_pool",
        "bonus_min_val",
        "bonus_max_val",
        "ticket_space_size",
        "jackpot_odds_denominator",
        "ticket_price_local",
        "currency_code",
        "change_notes",
        "source_url",
    ],
    "historical_timeline": [
        "event_id",
        "year",
        "exact_date",
        "iso2",
        "game_id",
        "operator_id",
        "category",
        "title",
        "description",
        "significance_score",
        "source_url",
        "source_citation",
    ],
    "draws": [
        "draw_id",
        "game_id",
        "iso2",
        "draw_date",
        "draw_year",
        "draw_number",
        "main_numbers",
        "main_numbers_drawn_order",
        "bonus_numbers",
        "ticket_number_str",
        "extra_label",
        "jackpot_local",
        "jackpot_currency",
        "jackpot_winners",
        "total_prize_pool_local",
        "source_id",
    ],
    "sources_manifest": [
        "source_id",
        "agent_slug",
        "title",
        "url",
        "local_path",
        "sha256",
        "file_bytes",
        "accessed_at",
        "license_or_terms",
        "zenodo_tier",
        "record_count",
        "notes",
    ],
    "prize_tiers": [
        "tier_id",
        "game_id",
        "iso2",
        "tier_rank",
        "tier_name",
        "match_rule",
        "odds_denominator",
        "payout_type",
        "fixed_prize_local",
        "fixed_prize_usd",
        "pool_share_pct",
        "currency_code",
        "ticket_price_local",
        "notes",
        "source_url",
    ],
    "jackpot_records": [
        "record_id",
        "game_id",
        "iso2",
        "draw_date",
        "advertised_jackpot_local",
        "currency_code",
        "advertised_jackpot_usd",
        "cash_value_usd",
        "n_winning_tickets",
        "payout_option",
        "tax_rate_applied_pct",
        "estimated_net_takehome_usd",
        "winner_location",
        "notes",
        "source_url",
    ],
    "civic_projects_funded": [
        "project_id",
        "iso2",
        "country_name_en",
        "project_name",
        "category",
        "year_or_span",
        "funding_lottery_or_operator",
        "funding_amount_local",
        "currency_code",
        "funding_amount_usd",
        "lat",
        "lon",
        "description",
        "source_url",
    ],
    "cultural_traditions_catalog": [
        "tradition_id",
        "iso2",
        "country_name_en",
        "tradition_name",
        "tradition_type",
        "calendar_timing",
        "related_game_id",
        "numerology_or_ritual_details",
        "participation_notes",
        "source_url",
    ],
    "archival_media_manifest": [
        "media_id",
        "iso2",
        "game_id",
        "event_id",
        "commons_file_title",
        "image_url",
        "thumb_url",
        "depicts_category",
        "year_created",
        "author_credit",
        "license_short",
        "license_url",
        "width_px",
        "height_px",
        "description",
    ],
    "macro_indicators_ppp": [
        "iso2",
        "iso3",
        "gdp_ppp_usd",
        "gdp_per_capita_ppp_usd",
        "ppp_conversion_factor",
        "gini_index",
        "gini_year",
        "adult_pop_15plus_pct",
        "urban_pop_pct",
        "macro_ppp_year",
        "source_url",
    ],
    "state_fiscal_capture": [
        "fiscal_id",
        "iso2",
        "jurisdiction_name",
        "jurisdiction_level",
        "fiscal_year",
        "currency_code",
        "gross_sales_usd",
        "prizes_paid_usd",
        "retailer_commissions_usd",
        "operating_admin_costs_usd",
        "direct_state_transfer_usd",
        "operator_gaming_tax_usd",
        "est_winner_tax_clawback_usd",
        "total_state_capture_usd",
        "total_state_capture_pct_sales",
        "total_gov_tax_revenue_usd",
        "lottery_pct_gov_tax_revenue",
        "primary_beneficiary_earmark",
        "earmark_breakdown_notes",
        "scope_flag",
        "source_url",
    ],
    "game_profitability_economics": [
        "prof_id",
        "game_id",
        "operator_id",
        "iso2",
        "product_category",
        "game_or_category_name",
        "fiscal_year",
        "currency_code",
        "annual_sales_local",
        "annual_sales_usd",
        "share_of_operator_sales_pct",
        "prizes_paid_usd",
        "rtp_pct",
        "gross_gaming_margin_pct",
        "est_operating_and_retail_pct",
        "net_state_profit_margin_pct",
        "net_state_profit_usd",
        "effective_post_tax_state_take_pct",
        "notes",
        "source_url",
    ],
    "draw_hardware_and_rng": [
        "hardware_id",
        "game_id",
        "iso2",
        "draw_mechanism_type",
        "machine_manufacturer",
        "machine_model",
        "ball_material",
        "ball_weight_grams",
        "n_ball_sets_rotated",
        "rng_migration_year",
        "independent_audit_body",
        "live_broadcast_status",
        "known_hardware_changes",
        "source_url",
    ],
    "participation_and_demographics": [
        "part_id",
        "iso2",
        "country_name_en",
        "survey_year",
        "adult_participation_annual_pct",
        "weekly_regular_players_pct",
        "online_digital_sales_share_pct",
        "quick_pick_share_pct",
        "manual_pick_share_pct",
        "retail_pos_count",
        "retail_pos_per_100k_adults",
        "suits_regressivity_index",
        "suits_source_citation",
        "demographic_profile_notes",
        "source_url",
    ],
    "ticket_price_history": [
        "price_id",
        "game_id",
        "iso2",
        "effective_year",
        "effective_date",
        "ticket_price_local",
        "currency_code",
        "ticket_price_usd_nominal",
        "ticket_price_usd_2025_real",
        "est_wage_minutes_to_buy",
        "jackpot_odds_at_date",
        "notes",
        "source_url",
    ],
    "famous_cases_dossier": [
        "case_id",
        "iso2",
        "game_id",
        "event_id",
        "year",
        "exact_date",
        "case_category",
        "forensic_class",
        "title",
        "headline_stat",
        "financial_impact_usd",
        "narrative_summary",
        "statistical_or_economic_lesson",
        "academic_doi_or_ref",
        "source_url",
    ],
    "lottery_regulation_and_governance": [
        "reg_id",
        "iso2",
        "jurisdiction_name",
        "jurisdiction_level",
        "min_legal_age",
        "winner_anonymity_rule",
        "anonymity_notes",
        "claim_deadline_days",
        "unclaimed_prize_destination",
        "online_lottery_legality",
        "mandatory_player_id_or_limits",
        "advertising_restriction_level",
        "wla_rg_certification_level",
        "regulator_name",
        "key_statute_or_law",
        "source_url",
    ],
    "unclaimed_prizes_and_payout_rules": [
        "unclaimed_id",
        "record_type",
        "iso2",
        "jurisdiction_name",
        "game_id",
        "operator_id",
        "year_or_draw_date",
        "amount_local",
        "currency_code",
        "amount_usd",
        "pct_of_annual_prizes",
        "claim_deadline_days",
        "expired_funds_destination",
        "payout_options_summary",
        "notes",
        "source_url",
    ],
    "macro_shock_longitudinal_panel": [
        "panel_id",
        "iso2",
        "country_name_en",
        "fiscal_year",
        "currency_code",
        "lottery_sales_local",
        "lottery_sales_usd",
        "lottery_sales_real_2025_usd",
        "yoy_nominal_local_growth_pct",
        "scope_flag",
        "accounting_basis",
        "real_gdp_growth_pct",
        "unemployment_rate_pct",
        "cpi_inflation_pct",
        "gdp_nominal_usd",
        "population",
        "sales_pct_gdp",
        "sales_per_capita_usd",
        "source_url",
        "notes",
    ],
    "charity_and_postcode_lotteries": [
        "charity_lot_id",
        "iso2",
        "country_name_en",
        "lottery_name",
        "operator_group",
        "lottery_model",
        "founded_year",
        "status",
        "fiscal_year",
        "currency_code",
        "annual_sales_local",
        "annual_sales_usd",
        "rtp_pct",
        "charity_share_pct",
        "annual_charity_raised_usd",
        "cumulative_charity_raised_usd",
        "primary_beneficiaries",
        "cultural_and_economic_notes",
        "source_url",
    ],
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def make_draw_id(game_id: str, draw_date: str, seq: int | str = 1) -> str:
    return f"{game_id}_{draw_date}_{seq}"


def json_int_list(vals: Iterable[int] | None, sort: bool = True) -> str:
    if vals is None:
        return ""
    cleaned = [int(v) for v in vals if v is not None and str(v).strip() != ""]
    if not cleaned:
        return ""
    if sort:
        cleaned = sorted(cleaned)
    return json.dumps(cleaned, separators=(",", ":"))


def write_staged_table(
    agent_slug: str,
    table_name: str,
    rows: list[dict[str, Any]] | pd.DataFrame,
    as_parquet: bool = False,
) -> Path:
    """Validate columns against SCHEMAS and write to data/staged/<agent_slug>/."""
    if table_name not in SCHEMAS:
        raise ValueError(f"Unknown table_name={table_name!r}; expected one of {list(SCHEMAS)}")
    cols = SCHEMAS[table_name]
    out_dir = DATA_STAGED / agent_slug
    out_dir.mkdir(parents=True, exist_ok=True)

    df = rows.copy() if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    for col in cols:
        if col not in df.columns:
            df[col] = None
    df = df[cols]

    if as_parquet:
        out_path = out_dir / f"{table_name}.parquet"
        df.to_parquet(out_path, index=False)
    else:
        out_path = out_dir / f"{table_name}.csv"
        df.to_csv(out_path, index=False, quoting=csv.QUOTE_MINIMAL)
    return out_path


def build_source_entry(
    source_id: str,
    agent_slug: str,
    title: str,
    url: str,
    local_path: Path | None,
    license_or_terms: str,
    zenodo_tier: str,
    record_count: int = 0,
    notes: str = "",
) -> dict[str, Any]:
    sha = ""
    size = 0
    rel = ""
    if local_path is not None and local_path.exists():
        sha = sha256_file(local_path)
        size = local_path.stat().st_size
        try:
            rel = str(local_path.resolve().relative_to(REPO_ROOT.resolve()))
        except ValueError:
            rel = str(local_path)
    return {
        "source_id": source_id,
        "agent_slug": agent_slug,
        "title": title,
        "url": url,
        "local_path": rel,
        "sha256": sha,
        "file_bytes": size,
        "accessed_at": utc_now_iso(),
        "license_or_terms": license_or_terms,
        "zenodo_tier": zenodo_tier,
        "record_count": int(record_count),
        "notes": notes,
    }
