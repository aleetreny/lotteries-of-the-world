"""Unify all staged agent tables (24 canonical tables) into DuckDB & curated files.

Supports two reproducible build modes:
  - `--mode local_full` (default): builds full local research DB in `data/db/lottery_atlas.duckdb`
    and `data/curated/`, applying all pre-Zenodo audit remediations (`pipeline/transform/remediation.py`).
  - `--mode zenodo_core --out-dir <path>`: builds the strictly cleared CC BY 4.0 Zenodo Core release
    (official operators, government open-data portals, and verified permissive open licenses only).

Guardrails (M19): refuses to run if `data/staged/` is missing or contains no staged data, so running
on a fresh clone never wipes curated CSVs.
"""

from __future__ import annotations

import argparse
import gzip
import itertools
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from pipeline.schema import (
    DATA_CURATED,
    DATA_DB,
    DATA_STAGED,
    REPO_ROOT,
    SCHEMAS,
    sha256_file,
)
from pipeline.transform.remediation import (
    CANADA_HF_MEGADICE_GAME,
    CANADA_HF_MEGADICE_LOTTONUMBERS_MAX_DATE,
    CANADA_HF_RESTRICTED_DATE_END,
    CANADA_HF_RESTRICTED_DATE_START,
    CANADA_HF_RESTRICTED_GAMES,
    CANADA_HF_RESTRICTED_UPSTREAM_FEEDS,
    UNIFIED_COUNTRY_SCOPE,
    classify_sources_for_zenodo_core,
    filter_for_zenodo_core,
    remediate_countries,
    remediate_draws,
    remediate_games_and_regimes,
    remediate_operators_and_financials,
    remediate_other_tables,
    remediate_prize_tiers_and_records,
    remediate_sources_manifest,
    remediate_timeline,
)

CONFIDENCE_RANK = {"A": 3, "B": 2, "C": 1}

US_STATE_CODE_TO_CANONICAL = {
    "ar": "us_arkansas_lottery",
    "az": "us_arizona_lottery",
    "ca": "us_california_lottery",
    "co": "us_colorado_lottery",
    "ct": "us_connecticut_lottery",
    "dc": "us_dc_lottery",
    "de": "us_delaware_lottery",
    "fl": "us_florida_lottery",
    "ga": "us_georgia_lottery",
    "ia": "us_iowa_lottery",
    "id": "us_idaho_lottery",
    "il": "us_illinois_lottery",
    "in": "us_indiana_lottery",
    "ks": "us_kansas_lottery",
    "ky": "us_kentucky_lottery",
    "la": "us_louisiana_lottery",
    "ma": "us_massachusetts_lottery",
    "md": "us_maryland_lottery",
    "me": "us_maine_lottery",
    "mi": "us_michigan_lottery",
    "mn": "us_minnesota_lottery",
    "mo": "us_missouri_lottery",
    "ms": "us_mississippi_lottery",
    "mt": "us_montana_lottery",
    "nc": "us_north_carolina_lottery",
    "nd": "us_north_dakota_lottery",
    "ne": "us_nebraska_lottery",
    "nh": "us_new_hampshire_lottery",
    "nj": "us_new_jersey_lottery",
    "nm": "us_new_mexico_lottery",
    "ny": "us_new_york_lottery",
    "oh": "us_ohio_lottery",
    "ok": "us_oklahoma_lottery",
    "or": "us_oregon_lottery",
    "pa": "us_pennsylvania_lottery",
    "ri": "us_rhode_island_lottery",
    "sc": "us_south_carolina_lottery",
    "sd": "us_south_dakota_lottery",
    "tn": "us_tennessee_lottery",
    "tx": "us_texas_lottery",
    "va": "us_virginia_lottery",
    "vt": "us_vermont_lottery",
    "wa": "us_washington_lottery",
    "wi": "us_wisconsin_lottery",
    "wv": "us_west_virginia_lottery",
    "wy": "us_wyoming_lottery",
}

OPERATOR_ID_ALIASES: dict[str, str] = {
    **{f"us_{code}_lottery": canon for code, canon in US_STATE_CODE_TO_CANONICAL.items()},
    "us_musl": "us_musl_powerball",
    "us_mega_millions": "us_mega_millions_consortium",
    "ae_the_uae_lottery": "ae_uae_lottery",
    "at_lotterien": "at_austrian_lotteries",
    "au_the_lott": "au_the_lottery_corporation",
    "au_the_lottery_corp": "au_the_lottery_corporation",
    "ba_lutrija_bih": "ba_lottery_of_bosnia_herzegovina",
    "be_national_lottery": "be_nationale_loterij",
    "bg_sports_totalizator": "bg_bulgarian_sports_totalizator",
    "br_caixa": "br_caixa_loterias",
    "ca_alc": "ca_atlantic_lottery_corporation",
    "ca_wclc": "ca_western_canada_lottery_corporation",
    "ci_loterie_nationale_de_cote_d_ivoire_lon": "ci_lonaci",
    "cl_loteria_concepcion": "cl_loteria_de_concepcion",
    "cn_cwl": "cn_welfare_lottery",
    "cn_csl": "cn_sports_lottery",
    "cz_sazka": "cz_allwyn_sazka",
    "do_loteria_electronica_internacional_domi": "do_leidsa",
    "ec_loteria_nacional_jbg": "ec_loteria_nacional",
    "et_nla": "et_els",
    "gh_national_lottery_authority_ghana": "gh_nla",
    "ie_national_lottery": "ie_premier_lotteries",
    "in_kerala_lottery": "in_kerala_state_lottery",
    "it_adm_lotto": "it_brightstar_lottery",
    "jm_supreme_ventures": "jm_supreme_ventures_limited_svl",
    "jp_takarakuji_mizuho": "jp_takarakuji",
    "lb_la_libanaise_des_jeux_sal_lldj": "lb_lldj",
    "ma_la_marocaine_des_jeux_et_des_sports_md": "ma_mdjs",
    "ma_loterie_nationale": "ma_sgln",
    "mk_drzavna_lotarija": "mk_national_lottery",
    "mt_national_lottery_izi": "mt_national_lottery",
    "mu_lottotech_ltd": "mu_lottotech",
    "my_magnum_corporation_sdn_bhd_mcsb": "my_magnum_4d",
    "my_stm_lottery_sdn_bhd": "my_sports_toto",
    "my_pan_malaysian_pools_sdn_bhd": "my_da_ma_cai",
    "pe_la_tinka_s_a": "pe_la_tinka",
    "pl_totalizator": "pl_totalizator_sportowy",
    "pr_loterias_hacienda": "pr_loteria_electronica",
    "rs_drzavna_lutrija": "rs_state_lottery_of_serbia",
    "sn_loterie_nationale_senegalaise_lo_na_se": "sn_lonase",
    "sv_loteria_nacional_de_beneficencia_de_el": "sv_lnb",
    "tg_loterie_nationale_togolaise_lonato": "tg_lonato",
    "tn_societe_promosport": "tn_promosport",
    "tr_milli_piyango": "tr_milli_piyango_admin",
    "tr_milli_piyango_sisal": "tr_sisal_sans_interaktif_hizmetler_ve_san",
    "tt_national_lotteries_control_board_nlcb": "tt_nlcb",
    "ua_ukrainian_national_lottery": "ua_unl",
    "uy_banca_de_cubierta_colectiva_de_quiniel": "uy_dnlq_labanca",
    "vn_vietnam_lottery_company_vietlott": "vn_vietlott",
    "za_ithuba_national_lottery": "za_ithuba",
    "za_national_lottery": "za_ithuba",
}

GAME_ID_ALIASES: dict[str, str] = {
    "ro_loto_649": "ro_loto_6_49",
    "it_lotto": "it_lotto_ruote",
    "vn_mega_6_45": "vn_vietlott_mega_645",
    "at_lotto_6_45": "at_lotto_6aus45",
    "cn_super_lotto": "cn_dlt",
    "ph_grand_lotto_6_55": "ph_grand_lotto_655",
    "nz_lotto": "nz_lotto_powerball",
    "cn_double_color_ball": "cn_ssq",
}

# True double-counting umbrella aggregates (vn_xo_so_kien_thiet removed per M2 so Vietnam's primary lottery is counted!)
AGGREGATE_OPERATORS = {
    "us_state_lotteries_aggregate",
    "cn_mof_lotteries_aggregate",
    "eu_european_lotteries_aggregate",
    "eu_allwyn_group",
    "it_adm_public_gaming",
    "co_coljuegos",
}

# Unified blended casino/sports/VLT economies synchronized with UNIFIED_COUNTRY_SCOPE (M3)
BLENDED_CASINO_SPORTS_ISO2 = {k for k, v in UNIFIED_COUNTRY_SCOPE.items() if v == "blended_casino_sports"}


def _canon_op(val: Any) -> str:
    s = str(val).strip()
    return OPERATOR_ID_ALIASES.get(s, s)


def _canon_game(val: Any) -> str:
    s = str(val).strip()
    return GAME_ID_ALIASES.get(s, s)


def _is_empty(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, float) and math.isnan(val):
        return True
    s = str(val).strip()
    return s == "" or s.lower() in {"nan", "none", "null", "nat"}


def _merge_pipes(a: Any, b: Any) -> str:
    parts: list[str] = []
    seen: set[str] = set()
    for val in (a, b):
        if _is_empty(val):
            continue
        for p in re.split(r"[|;\n]+", str(val)):
            p = p.strip()
            if p and p not in seen:
                seen.add(p)
                parts.append(p)
    return "|".join(parts)


def _merge_commas(a: Any, b: Any) -> str:
    parts: list[str] = []
    seen: set[str] = set()
    for val in (a, b):
        if _is_empty(val):
            continue
        for p in str(val).split(","):
            p = p.strip()
            if p and p not in seen:
                seen.add(p)
                parts.append(p)
    return ",".join(parts)


def _load_staged(table_name: str, staged_root: Path = DATA_STAGED) -> list[tuple[str, pd.DataFrame]]:
    found: list[tuple[str, pd.DataFrame]] = []
    if not staged_root.exists():
        return found
    for agent_dir in sorted(staged_root.iterdir()):
        if not agent_dir.is_dir():
            continue
        # Los colectores agent_w6_* entran ya elegidos y depurados por agent_w6_official_recovery/build_staged.py
        if agent_dir.name.startswith("agent_w6_") and agent_dir.name != "agent_w6_official_recovery":
            continue
        pq = agent_dir / f"{table_name}.parquet"
        cs = agent_dir / f"{table_name}.csv"
        cgz = agent_dir / f"{table_name}.csv.gz"
        df = None
        if pq.exists():
            df = pd.read_parquet(pq)
        elif cs.exists():
            df = pd.read_csv(cs, dtype=str, keep_default_na=False)
        elif cgz.exists():
            df = pd.read_csv(cgz, dtype=str, keep_default_na=False)
        if df is not None and len(df) > 0:
            for col in SCHEMAS[table_name]:
                if col not in df.columns:
                    df[col] = ""
            df = df[SCHEMAS[table_name]].copy()
            found.append((agent_dir.name, df))
    return found


def _coalesce_records(
    dfs: list[tuple[str, pd.DataFrame]],
    pk_cols: list[str],
    priority_agents: list[str] | None = None,
    pipe_union_cols: set[str] | None = None,
    comma_union_cols: set[str] | None = None,
    authoritative_agents: set[str] | None = None,
    authoritative_clear_cols: set[str] | None = None,
) -> pd.DataFrame:
    if not dfs:
        return pd.DataFrame()
    pipe_union_cols = pipe_union_cols or set()
    comma_union_cols = comma_union_cols or set()
    authoritative_agents = authoritative_agents or set()
    authoritative_clear_cols = authoritative_clear_cols or set()
    priority_map = {name: i for i, name in enumerate(priority_agents or [])}
    ordered = sorted(dfs, key=lambda x: (priority_map.get(x[0], 999), x[0]))

    merged: dict[tuple[str, ...], dict[str, Any]] = {}
    locked_keys: set[tuple[str, ...]] = set()
    all_cols = list(ordered[0][1].columns)

    for agent_name, df in ordered:
        is_auth = agent_name in authoritative_agents
        for row in df.to_dict(orient="records"):
            key_parts = []
            valid_key = True
            for pk in pk_cols:
                v = row.get(pk)
                if _is_empty(v):
                    valid_key = False
                    break
                key_parts.append(str(v).strip())
            if not valid_key:
                continue
            key = tuple(key_parts)
            if key not in merged:
                merged[key] = {c: ("" if _is_empty(row.get(c)) else row.get(c)) for c in all_cols}
                for i, pk in enumerate(pk_cols):
                    merged[key][pk] = key_parts[i]
                if is_auth:
                    locked_keys.add(key)
            else:
                existing = merged[key]
                is_locked = key in locked_keys
                for c in all_cols:
                    new_v = row.get(c)
                    old_v = existing.get(c)
                    if c in pipe_union_cols:
                        existing[c] = _merge_pipes(old_v, new_v)
                    elif c in comma_union_cols:
                        existing[c] = _merge_commas(old_v, new_v)
                    elif c == "confidence_grade":
                        if CONFIDENCE_RANK.get(str(new_v).strip().upper(), 0) > CONFIDENCE_RANK.get(
                            str(old_v).strip().upper(), 0
                        ):
                            existing[c] = str(new_v).strip().upper()
                    elif is_locked and c in authoritative_clear_cols:
                        continue
                    elif _is_empty(old_v) and not _is_empty(new_v):
                        existing[c] = new_v
                    elif (
                        not is_locked
                        and c in {"cultural_tradition_summary", "legal_status_summary", "tradition_and_context", "tax_notes", "beneficiary_notes"}
                        and not _is_empty(new_v)
                        and len(str(new_v)) > len(str(old_v)) + 25
                    ):
                        existing[c] = new_v
                    elif not is_locked and c == "has_national_lottery" and str(old_v) == "none_known" and str(new_v) not in {"", "none_known"}:
                        existing[c] = new_v

    return pd.DataFrame(list(merged.values()), columns=all_cols)


def _to_numeric_cols(df: pd.DataFrame, float_cols: list[str], int_cols: list[str]) -> pd.DataFrame:
    for c in float_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in int_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
    return df


def _to_bool_cols(df: pd.DataFrame, bool_cols: list[str]) -> pd.DataFrame:
    true_vals = {"true", "1", "yes", "t", "y"}
    false_vals = {"false", "0", "no", "f", "n"}
    for c in bool_cols:
        if c in df.columns:
            def _parse_bool(v: Any) -> Any:
                if isinstance(v, bool):
                    return v
                if _is_empty(v):
                    return pd.NA
                s = str(v).strip().lower()
                if s in true_vals:
                    return True
                if s in false_vals:
                    return False
                return pd.NA
            df[c] = df[c].map(_parse_bool).astype("boolean")
    return df


def _compute_exact_odds(row: pd.Series) -> Any:
    existing = row.get("jackpot_odds_denominator")
    if pd.notna(existing) and existing > 0:
        return int(existing)
    mech = str(row.get("mechanic_family") or "").strip()
    if mech in {"keno_style", "hybrid", "digits_draw", "prize_linked_savings_benchmark"}:
        return pd.NA
    ts = row.get("ticket_space_size")
    k = row.get("current_main_pick_k") if "current_main_pick_k" in row else row.get("main_pick_k")
    n = row.get("current_main_pool_n") if "current_main_pool_n" in row else row.get("main_pool_n")
    m = row.get("current_bonus_pick_m") if "current_bonus_pick_m" in row else row.get("bonus_pick_m")
    b = row.get("current_bonus_pool_b") if "current_bonus_pool_b" in row else row.get("bonus_pool_b")
    same_pool = row.get("bonus_from_same_pool")

    if pd.notna(ts) and int(ts) > 0 and (pd.isna(k) or int(k) == 0):
        return int(ts)
    if mech == "passive_raffle_ticket":   # el billete lleva un número entero: las cifras se repiten y cuentan en orden
        return int(ts) if pd.notna(ts) and int(ts) > 0 else int(n) ** int(k) if pd.notna(k) and pd.notna(n) and 0 < int(k) <= 9 else pd.NA
    if pd.notna(k) and pd.notna(n) and 0 < int(k) <= 15 and int(n) >= int(k):
        odds = math.comb(int(n), int(k))
        if pd.notna(m) and pd.notna(b) and int(m) > 0 and int(b) >= int(m):
            if same_pool is not True:
                odds *= math.comb(int(b), int(m))
        if odds <= 9_000_000_000_000_000_000:
            return int(odds)
    return pd.NA


def _infer_accounting_basis(notes: Any) -> str:
    s = str(notes or "").upper()
    if "[BASIS: GROSS_SALES]" in s:
        return "GROSS_SALES"
    if "[BASIS: GGR_REVENUE]" in s or re.search(r"\bGGR\b", s) or "NET GAMING REVENUE" in s or "GROSS GAMING REVENUE" in s:
        return "GGR_REVENUE"
    if "[BASIS: SURPLUS_ONLY]" in s or "SURPLUS ONLY" in s:
        return "SURPLUS_ONLY"
    return "GROSS_SALES"


def _normalize_date_series(s: pd.Series) -> pd.Series:
    parsed = pd.to_datetime(s, errors="coerce", format="mixed")
    return parsed.dt.strftime("%Y-%m-%d")


def _assign_regimes(draws_df: pd.DataFrame, regimes_df: pd.DataFrame) -> pd.Series:
    regime_col = pd.Series([""] * len(draws_df), index=draws_df.index, dtype="object")
    if draws_df.empty or regimes_df.empty:
        return regime_col

    reg_by_game = {gid: grp.sort_values("effective_from") for gid, grp in regimes_df.groupby("game_id")}
    for gid, idx in draws_df.groupby("game_id").groups.items():
        if gid not in reg_by_game:
            continue
        regs = reg_by_game[gid]
        dates = draws_df.loc[idx, "draw_date"].astype(str)
        assigned = pd.Series([""] * len(idx), index=idx, dtype="object")
        for _, r in regs.iterrows():
            start = str(r["effective_from"]).strip() if pd.notna(r["effective_from"]) and str(r["effective_from"]).strip() else "0001-01-01"
            end = str(r["effective_to"]).strip() if pd.notna(r["effective_to"]) and str(r["effective_to"]).strip() else "9999-12-31"
            mask = (dates >= start) & (dates <= end) & (assigned == "")
            assigned.loc[mask] = str(r["regime_id"])
        regime_col.loc[idx] = assigned
    return regime_col


def build_countries(staged_root: Path) -> pd.DataFrame:
    dfs = _load_staged("countries", staged_root)
    for _, df in dfs:
        df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
    df = _coalesce_records(
        dfs,
        pk_cols=["iso2"],
        priority_agents=[
            "agent_w4_regulation_anonymity_and_last_gaps",
            "agent_w2_tax_legal_world_audit",
            "agent_global_registry",
            "agent_africa_mena_draws",
            "agent_history_culture",
        ],
        pipe_union_cols={"source_urls"},
        authoritative_agents={
            "agent_w4_regulation_anonymity_and_last_gaps",
            "agent_w2_tax_legal_world_audit",
        },
        authoritative_clear_cols={
            "has_national_lottery",
            "state_monopoly_model",
            "tax_regime_type",
            "tax_rate_top_pct",
            "tax_exempt_threshold_local",
            "currency_code",
        },
    )
    if df.empty:
        return pd.DataFrame(columns=SCHEMAS["countries"])
    df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
    df["iso3"] = df["iso3"].astype(str).str.strip().str.upper()
    df = _to_numeric_cols(
        df,
        float_cols=["tax_rate_top_pct", "tax_exempt_threshold_local", "gdp_usd", "gdp_per_capita_usd", "fx_local_per_usd"],
        int_cols=["first_recorded_lottery_year", "modern_national_lottery_year", "population", "macro_year", "fx_year"],
    )
    return df.sort_values("iso2").reset_index(drop=True)


def build_operators(staged_root: Path) -> pd.DataFrame:
    dfs = _load_staged("operators", staged_root)
    for _, df in dfs:
        df["operator_id"] = df["operator_id"].map(_canon_op)
        df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
    df = _coalesce_records(
        dfs,
        pk_cols=["operator_id"],
        priority_agents=[
            "agent_w2_global_financials_ppp",
            "agent_global_registry",
            "agent_north_america",
            "agent_apac_draws",
            "agent_latam_draws",
            "agent_africa_mena_draws",
            "agent_europe_draws",
            "agent_w4_world_new_countries_draws",
        ],
        pipe_union_cols={"source_urls"},
        comma_union_cols={"associations", "beneficiary_causes", "participating_iso2"},
    )
    if df.empty:
        return pd.DataFrame(columns=SCHEMAS["operators"])
    df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
    df = _to_numeric_cols(
        df,
        float_cols=[
            "annual_sales_local", "annual_sales_usd", "annual_prizes_paid_local",
            "annual_prizes_paid_usd", "annual_good_causes_usd",
            "overall_payout_ratio_pct", "good_causes_ratio_pct",
        ],
        int_cols=["founded_year", "latest_fiscal_year"],
    )
    df["is_aggregate_entity"] = df["operator_id"].isin(AGGREGATE_OPERATORS)
    return df.sort_values(["iso2", "operator_id"]).reset_index(drop=True)


def build_operator_financials(countries_df: pd.DataFrame, staged_root: Path) -> pd.DataFrame:
    dfs = _load_staged("operator_financials", staged_root)
    for _, df in dfs:
        df["operator_id"] = df["operator_id"].map(_canon_op)
        df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
    df = _coalesce_records(
        dfs,
        pk_cols=["operator_id", "fiscal_year"],
        priority_agents=[
            "agent_w2_global_financials_ppp",
            "agent_global_registry",
            "agent_north_america",
            "agent_apac_draws",
            "agent_latam_draws",
            "agent_africa_mena_draws",
            "agent_europe_draws",
            "agent_w4_macro_longitudinal_recession_panel",
        ],
        authoritative_agents={"agent_w2_global_financials_ppp"},
        authoritative_clear_cols={
            "gross_sales_local", "prizes_paid_local", "good_causes_local",
            "gross_sales_usd", "prizes_paid_usd", "good_causes_usd",
            "payout_ratio_pct", "notes",
        },
    )
    if df.empty:
        return pd.DataFrame(columns=SCHEMAS["operator_financials"] + ["accounting_basis", "is_aggregate_entity"])
    df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
    df = _to_numeric_cols(
        df,
        float_cols=[
            "gross_sales_local", "prizes_paid_local", "good_causes_local",
            "gross_sales_usd", "prizes_paid_usd", "good_causes_usd", "payout_ratio_pct",
        ],
        int_cols=["fiscal_year"],
    )
    if not countries_df.empty and "fx_local_per_usd" in countries_df.columns:
        fx_by_ccy = (
            countries_df.dropna(subset=["currency_code", "fx_local_per_usd"])
            .query("fx_local_per_usd > 0")
            .groupby("currency_code")["fx_local_per_usd"]
            .median()
            .to_dict()
        )
        fx_by_ccy["USD"] = 1.0
        fx_mapped = pd.to_numeric(df["currency_code"].map(fx_by_ccy), errors="coerce")
        for local_col, usd_col in [
            ("gross_sales_local", "gross_sales_usd"),
            ("prizes_paid_local", "prizes_paid_usd"),
            ("good_causes_local", "good_causes_usd"),
        ]:
            mask = df[usd_col].isna() & df[local_col].notna() & fx_mapped.notna() & (fx_mapped > 0)
            df.loc[mask, usd_col] = df.loc[mask, local_col] / fx_mapped.loc[mask]

    df["accounting_basis"] = df["notes"].map(_infer_accounting_basis)
    df["is_aggregate_entity"] = df["operator_id"].isin(AGGREGATE_OPERATORS)

    mask_rtp = (
        df["payout_ratio_pct"].isna()
        & (df["accounting_basis"] == "GROSS_SALES")
        & df["prizes_paid_usd"].notna()
        & df["gross_sales_usd"].notna()
        & (df["gross_sales_usd"] > 0)
        & (df["prizes_paid_usd"] <= df["gross_sales_usd"])
    )
    df.loc[mask_rtp, "payout_ratio_pct"] = (df.loc[mask_rtp, "prizes_paid_usd"] / df.loc[mask_rtp, "gross_sales_usd"]) * 100.0
    return df.sort_values(["iso2", "operator_id", "fiscal_year"]).reset_index(drop=True)


def build_games(staged_root: Path) -> pd.DataFrame:
    dfs = _load_staged("games", staged_root)
    for _, df in dfs:
        df["game_id"] = df["game_id"].map(_canon_game)
        df["operator_id"] = df["operator_id"].map(_canon_op)
        df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
    df = _coalesce_records(
        dfs,
        pk_cols=["game_id"],
        priority_agents=[
            "agent_w6_official_recovery",
            "agent_w7_retired_games",
            "agent_w5_us_official_west_midwest",
            "agent_w5_us_official_east_south",
            "agent_africa_mena_draws",
            "agent_europe_draws",
            "agent_north_america",
            "agent_latam_draws",
            "agent_apac_draws",
            "agent_w2_europe_draws_expansion",
            "agent_w2_americas_draws_expansion",
            "agent_w2_apac_africa_expansion",
            "agent_w2_prize_structure_and_jackpots",
            "agent_w3_global_draws_deepening_a",
            "agent_w3_global_draws_deepening_b",
            "agent_w4_all_50_us_states_complete",
            "agent_w4_world_new_countries_draws",
        ],
        pipe_union_cols={"source_urls"},
    )
    if df.empty:
        return pd.DataFrame(columns=SCHEMAS["games"])
    df = df[df["game_id"] != "ba_loto_5"].copy()
    df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
    df = _to_numeric_cols(
        df,
        float_cols=[
            "ticket_price_local", "ticket_price_usd", "nominal_rtp_pct",
            "record_jackpot_local", "record_jackpot_usd", "annual_prize_pool_usd",
        ],
        int_cols=[
            "launch_year", "end_year", "current_main_pick_k", "current_main_pool_n",
            "current_bonus_pick_m", "current_bonus_pool_b", "ticket_space_size",
            "jackpot_odds_denominator",
        ],
    )
    df = _to_bool_cols(df, ["is_national_flagship", "bonus_from_same_pool"])
    df["jackpot_odds_denominator"] = df.apply(_compute_exact_odds, axis=1).astype("Int64")
    return df.sort_values(["iso2", "game_id"]).reset_index(drop=True)


def build_game_rule_regimes(games_df: pd.DataFrame | None, staged_root: Path) -> pd.DataFrame:
    dfs = _load_staged("game_rule_regimes", staged_root)
    for _, df in dfs:
        df["game_id"] = df["game_id"].map(_canon_game)
        df["regime_id"] = df["regime_id"].astype(str).str.replace("ro_loto_649_", "ro_loto_6_49_", regex=False)
    df = _coalesce_records(
        dfs,
        pk_cols=["regime_id"],
        priority_agents=[
            "agent_w6_official_recovery",
            "agent_w7_retired_games",
            "agent_w5_us_official_west_midwest",
            "agent_w5_us_official_east_south",
            "agent_africa_mena_draws",
            "agent_europe_draws",
            "agent_north_america",
            "agent_latam_draws",
            "agent_apac_draws",
            "agent_w2_europe_draws_expansion",
            "agent_w2_americas_draws_expansion",
            "agent_w2_apac_africa_expansion",
            "agent_w3_global_draws_deepening_a",
            "agent_w3_global_draws_deepening_b",
            "agent_w4_all_50_us_states_complete",
            "agent_w4_world_new_countries_draws",
        ],
    )
    if df.empty:
        return pd.DataFrame(columns=SCHEMAS["game_rule_regimes"])
    df = df[df["game_id"] != "ba_loto_5"].copy()
    df = _to_numeric_cols(
        df,
        float_cols=["ticket_price_local"],
        int_cols=[
            "main_pick_k", "main_pool_n", "main_min_val", "main_max_val",
            "bonus_pick_m", "bonus_pool_b", "bonus_min_val", "bonus_max_val",
            "ticket_space_size", "jackpot_odds_denominator",
        ],
    )
    df = _to_bool_cols(df, ["bonus_from_same_pool"])
    if games_df is not None and not games_df.empty:
        mech_map = games_df.set_index("game_id")["mechanic_family"].to_dict()
        df["_mech_tmp"] = df["game_id"].map(mech_map)
        df["jackpot_odds_denominator"] = df.apply(
            lambda r: _compute_exact_odds(pd.Series({**r.to_dict(), "mechanic_family": r["_mech_tmp"]})), axis=1
        ).astype("Int64")
        df = df.drop(columns=["_mech_tmp"])
    else:
        df["jackpot_odds_denominator"] = df.apply(_compute_exact_odds, axis=1).astype("Int64")
    return df.sort_values(["game_id", "effective_from", "regime_id"]).reset_index(drop=True)


def build_historical_timeline(staged_root: Path) -> pd.DataFrame:
    dfs = _load_staged("historical_timeline", staged_root)
    for _, df in dfs:
        df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
        df["operator_id"] = df["operator_id"].map(lambda x: "" if _is_empty(x) else _canon_op(x))
        df["game_id"] = df["game_id"].map(lambda x: "" if _is_empty(x) else _canon_game(x))
    df = _coalesce_records(
        dfs,
        pk_cols=["event_id"],
        priority_agents=["agent_history_culture", "agent_apac_draws", "agent_africa_mena_draws"],
    )
    if df.empty:
        return pd.DataFrame(columns=SCHEMAS["historical_timeline"])
    df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
    df = _to_numeric_cols(df, float_cols=[], int_cols=["year", "significance_score"])
    return df.sort_values(["year", "exact_date", "event_id"]).reset_index(drop=True)


def build_draws(
    staged_root: Path,
    sources_df: pd.DataFrame,
    mode: str = "local_full",
    allowed_draw_sids: set[str] | None = None,
) -> tuple[pd.DataFrame, int]:
    dfs = _load_staged("draws", staged_root)
    if not dfs:
        return pd.DataFrame(columns=SCHEMAS["draws"]), 0

    # Build source preference score so official/open Core-eligible records ALWAYS beat excluded mirrors/unlicensed repos!
    rights_audit_p = REPO_ROOT / "pipeline/collectors/agent_w5_rights_and_official_supplements/draw_host_rights_audit.json"
    audited_cls: dict[str, str] = {}
    if rights_audit_p.exists():
        _ra = json.loads(rights_audit_p.read_text(encoding="utf-8"))
        for _e in (_ra.get("source_ids") or []):
            if isinstance(_e, dict) and _e.get("source_id"):
                audited_cls[str(_e["source_id"])] = str(_e.get("audited_classification") or "")

    src_priority: dict[str, int] = {}
    for _, r in sources_df.iterrows():
        sid = str(r["source_id"])
        url = str(r.get("url") or "").lower()
        tier = str(r.get("zenodo_tier") or "")
        cls = audited_cls.get(sid, "")
        if sid == "agent_w2_europe_draws_expansion_veikkaus_eurojackpot_api":
            src_priority[sid] = 45
        elif str(r.get("agent_slug") or "") == "agent_w6_official_recovery":
            src_priority[sid] = 60
        elif str(r.get("agent_slug") or "").startswith("agent_w5_") and cls != "EXCLUDE_RESTRICTED_OR_UNVERIFIED":
            src_priority[sid] = 40
        elif cls == "CORE_ELIGIBLE_OFFICIAL":
            src_priority[sid] = 35
        elif cls == "CORE_ELIGIBLE_OPEN_LICENSE":
            src_priority[sid] = 25
        elif cls == "EXCLUDE_RESTRICTED_OR_UNVERIFIED" or "lotterycorner.com" in url or "magayo.com" in url or tier == "needs_review":
            src_priority[sid] = -30
        elif tier in {"open_public_domain", "open_cc"}:
            src_priority[sid] = 20
        else:
            src_priority[sid] = 10

    parts = []
    ca_hf_dropped = 0
    for agent_name, df in dfs:
        df = df.copy()
        df["game_id"] = df["game_id"].map(_canon_game)
        df["draw_date"] = _normalize_date_series(df["draw_date"])
        df = df.dropna(subset=["draw_date", "game_id"])
        df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
        df["draw_year"] = pd.to_numeric(df["draw_date"].str.slice(0, 4), errors="coerce").astype("Int64")
        if "supplemental_source_ids" not in df.columns:
            df["supplemental_source_ids"] = ""
        for col in ["draw_id", "draw_number", "main_numbers", "main_numbers_drawn_order", "bonus_numbers", "ticket_number_str", "extra_label", "jackpot_currency", "source_id", "supplemental_source_ids"]:
            df[col] = df[col].fillna("").astype(str).str.strip()
            df.loc[df[col].str.lower().isin({"nan", "none", "null"}), col] = ""

        # R01 + R02 + C02 CRITICAL GUARD: In zenodo_core mode, physically drop ALL non-Core source_ids,
        # the 76 Canadian HF LotteryExtreme/LotteryGuru rows, the 4,607 MegaDice lottonumbers rows,
        # AND the 2,539 ca_ontario_49/ca_lottario upstream_feed=lottonumbers rows BEFORE any coalescing!
        if mode == "zenodo_core":
            if allowed_draw_sids is not None:
                df = df[df["source_id"].isin(allowed_draw_sids)]
            if not df.empty:
                def _is_bad_uf(el: Any) -> bool:
                    s = str(el or "").strip()
                    if not s or "upstream_feed" not in s:
                        return False
                    try:
                        obj = json.loads(s)
                        if isinstance(obj, dict):
                            uf = str(obj.get("upstream_feed") or "").strip().lower()
                            return any(bad in uf for bad in CANADA_HF_RESTRICTED_UPSTREAM_FEEDS)
                    except Exception:
                        pass
                    return False

                m_ca_bad = (
                    (
                        df["game_id"].isin(CANADA_HF_RESTRICTED_GAMES)
                        & (df["draw_date"] >= CANADA_HF_RESTRICTED_DATE_START)
                        & (df["draw_date"] <= CANADA_HF_RESTRICTED_DATE_END)
                    )
                    | (
                        (df["game_id"] == CANADA_HF_MEGADICE_GAME)
                        & (df["draw_date"] <= CANADA_HF_MEGADICE_LOTTONUMBERS_MAX_DATE)
                    )
                    | df["extra_label"].map(_is_bad_uf)
                )
                if m_ca_bad.any():
                    ca_hf_dropped += int(m_ca_bad.sum())
                    df = df[~m_ca_bad]
            if df.empty:
                continue

        df = _to_numeric_cols(
            df,
            float_cols=["jackpot_local", "total_prize_pool_local"],
            int_cols=["jackpot_winners"],
        )
        has_outcome = (df["main_numbers"] != "") | (df["ticket_number_str"] != "") | (df["bonus_numbers"] != "")
        df = df[has_outcome]
        if df.empty:
            continue
        # Los de agent_w6_official_recovery ya vienen comparados con la fila que sustituyen: siempre ganan
        agent_boost = 25 if agent_name.startswith("agent_w5_us_official_") else 200 if agent_name == "agent_w6_official_recovery" else 0
        df["_richness"] = (
            df["source_id"].map(lambda s: src_priority.get(s, 0)).astype(int)
            + agent_boost
            + df["jackpot_winners"].notna().astype(int) * 4
            + df["jackpot_local"].notna().astype(int) * 2
            + df["total_prize_pool_local"].notna().astype(int)
            + (df["main_numbers_drawn_order"] != "").astype(int)
            + (df["extra_label"] != "").astype(int)
        )
        parts.append(df)

    if not parts:
        return pd.DataFrame(columns=SCHEMAS["draws"]), ca_hf_dropped

    all_draws = pd.concat(parts, ignore_index=True)

    # Remove verified mirror copy-paste duplicate lv_keno_2014-06-15_2 & upstream-mixed ba_loto_5
    all_draws = all_draws[(all_draws["draw_id"] != "lv_keno_2014-06-15_2") & (all_draws["game_id"] != "ba_loto_5")].copy()

    # Filas que el archivo oficial desmiente (las lista agent_w6_official_recovery/build_staged.py)
    wrong_csv = staged_root / "agent_w6_official_recovery" / "remove_draws.csv"
    if wrong_csv.exists():
        all_draws = all_draws[~all_draws["draw_id"].isin(set(pd.read_csv(wrong_csv)["draw_id"]))].copy()

    # Coalesce duplicate draw_ids (preferring official primary source, requiring exact game/date/outcome/currency match,
    # and explicitly logging every field-level donor source_id in supplemental_source_ids — R01 + M07!)
    dup_mask = all_draws.duplicated(subset=["draw_id"], keep=False)
    if dup_mask.any():
        non_dups = all_draws[~dup_mask].drop(columns=["_richness"])
        dups = all_draws[dup_mask].sort_values(["draw_id", "_richness", "source_id"], ascending=[True, False, True])
        coalesced_rows = []
        # dups ya está ordenado por draw_id: los grupos son consecutivos (con diccionarios tarda segundos en vez de media hora)
        for _did, _g in itertools.groupby(dups.to_dict("records"), key=lambda x: x["draw_id"]):
            grp = list(_g)
            base = dict(grp[0])
            donor_map: dict[str, str] = {}
            if base.get("supplemental_source_ids"):
                try:
                    donor_map = json.loads(str(base["supplemental_source_ids"]))
                except Exception:
                    donor_map = {}
            for idx_row in range(1, len(grp)):
                nxt = grp[idx_row]
                # Require exact game, date & outcome match before backfilling metadata from secondary row (R01 + M07!)
                if nxt["game_id"] != base["game_id"] or nxt["draw_date"] != base["draw_date"]:
                    continue
                if base.get("main_numbers") and nxt["main_numbers"] and nxt["main_numbers"] != base["main_numbers"]:
                    continue
                if base.get("bonus_numbers") and nxt["bonus_numbers"] and nxt["bonus_numbers"] != base["bonus_numbers"]:
                    continue
                donor_sid = str(nxt["source_id"] or "").strip()
                base_curr = str(base.get("jackpot_currency") or "").strip().upper()
                nxt_curr = str(nxt.get("jackpot_currency") or "").strip().upper()
                curr_compatible = (not base_curr) or (not nxt_curr) or (base_curr == nxt_curr)
                for col in ["draw_number", "main_numbers_drawn_order", "bonus_numbers", "ticket_number_str", "extra_label"]:
                    if (not base.get(col)) and nxt[col]:
                        base[col] = nxt[col]
                        if donor_sid and donor_sid != base.get("source_id"):
                            donor_map[col] = donor_sid
                if curr_compatible and (not base.get("jackpot_currency")) and nxt["jackpot_currency"]:
                    base["jackpot_currency"] = nxt["jackpot_currency"]
                    if donor_sid and donor_sid != base.get("source_id"):
                        donor_map["jackpot_currency"] = donor_sid
                for col in ["jackpot_local", "total_prize_pool_local"]:
                    if curr_compatible and pd.isna(base.get(col)) and pd.notna(nxt[col]):
                        base[col] = nxt[col]
                        if donor_sid and donor_sid != base.get("source_id"):
                            donor_map[col] = donor_sid
                if pd.isna(base.get("jackpot_winners")) and pd.notna(nxt["jackpot_winners"]):
                    base["jackpot_winners"] = nxt["jackpot_winners"]
                    if donor_sid and donor_sid != base.get("source_id"):
                        donor_map["jackpot_winners"] = donor_sid
            base["supplemental_source_ids"] = json.dumps(donor_map, sort_keys=True, separators=(",", ":")) if donor_map else ""
            base.pop("_richness", None)
            coalesced_rows.append(base)
        all_draws = pd.concat([non_dups, pd.DataFrame(coalesced_rows)], ignore_index=True)
    else:
        all_draws = all_draws.drop(columns=["_richness"])

    # Secondary exact-outcome deduplication (keeping official / richest row first!)
    all_draws["_rich2"] = (
        all_draws["source_id"].map(lambda s: src_priority.get(s, 0)).astype(int)
        + all_draws["jackpot_winners"].notna().astype(int) * 4
        + all_draws["jackpot_local"].notna().astype(int) * 2
    )
    all_draws = all_draws.sort_values(["game_id", "draw_date", "_rich2", "draw_id"], ascending=[True, True, False, True])
    all_draws = all_draws.drop_duplicates(
        subset=["game_id", "draw_date", "draw_number", "main_numbers", "bonus_numbers", "ticket_number_str", "extra_label"],
        keep="first",
    ).drop(columns=["_rich2"])

    return all_draws.sort_values(["game_id", "draw_date", "draw_id"]).reset_index(drop=True), ca_hf_dropped


def build_sources_manifest(staged_root: Path) -> pd.DataFrame:
    dfs = _load_staged("sources_manifest", staged_root)
    df = _coalesce_records(dfs, pk_cols=["source_id"])
    if df.empty:
        return pd.DataFrame(columns=SCHEMAS["sources_manifest"])
    df = _to_numeric_cols(df, float_cols=[], int_cols=["file_bytes", "record_count"])
    for i, row in df.iterrows():
        rel = str(row.get("local_path", "")).strip()
        if rel:
            p = REPO_ROOT / rel
            if p.exists() and (_is_empty(row.get("sha256")) or pd.isna(row.get("file_bytes"))):
                df.at[i, "sha256"] = sha256_file(p)
                df.at[i, "file_bytes"] = p.stat().st_size
    return df.sort_values(["agent_slug", "source_id"]).reset_index(drop=True)


def build_simple_table(
    table_name: str,
    pk_cols: list[str],
    staged_root: Path,
    float_cols: list[str] | None = None,
    int_cols: list[str] | None = None,
    sort_cols: list[str] | None = None,
    priority_agents: list[str] | None = None,
) -> pd.DataFrame:
    dfs = _load_staged(table_name, staged_root)
    for _, df in dfs:
        if "iso2" in df.columns:
            df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
        if "game_id" in df.columns:
            df["game_id"] = df["game_id"].map(lambda x: "" if _is_empty(x) else _canon_game(x))
        if "operator_id" in df.columns:
            df["operator_id"] = df["operator_id"].map(lambda x: "" if _is_empty(x) else _canon_op(x))
    df = _coalesce_records(dfs, pk_cols=pk_cols, priority_agents=priority_agents)
    if df.empty:
        return pd.DataFrame(columns=SCHEMAS[table_name])
    df = _to_numeric_cols(df, float_cols=float_cols or [], int_cols=int_cols or [])
    if sort_cols:
        df = df.sort_values(sort_cols, na_position="last").reset_index(drop=True)
    return df


def _write_deterministic_csv_gz(df: pd.DataFrame, out_path: Path) -> None:
    """Write deterministic gzipped CSV with mtime=0 for byte-reproducible builds (m11)."""
    with out_path.open("wb") as raw_f:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw_f, mtime=0) as gz_f:
            csv_bytes = df.to_csv(index=False).encode("utf-8")
            gz_f.write(csv_bytes)


def build_all(mode: str = "local_full", out_dir: Path | None = None, staged_root: Path = DATA_STAGED) -> dict[str, Any]:
    # Guardrail (M19): Refuse to run if data/staged/ is missing or empty!
    if not staged_root.exists() or not any(staged_root.glob("*/countries.*")):
        print(
            f"ERROR: Staged data not found in {staged_root}. Refusing to overwrite curated files!\n"
            "  - In a fresh clone without data/staged/, download the Zenodo Core archive or run collectors first.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    if mode == "zenodo_core":
        if out_dir is None:
            out_dir = REPO_ROOT / "release" / "zenodo_core_v1.0.0"
        curated_dir = out_dir / "data" / "curated"
        db_dir = out_dir / "data" / "db"
    else:
        curated_dir = DATA_CURATED
        db_dir = DATA_DB

    curated_dir.mkdir(parents=True, exist_ok=True)
    db_dir.mkdir(parents=True, exist_ok=True)

    remediation_log: dict[str, Any] = {"mode": mode}
    print(f"Building Lotteries of the World ({mode}, 24 canonical tables) from {staged_root} ...")

    # 1. Build & remediate sources_manifest FIRST, then compute versioned Core eligibility BEFORE build_draws (R01/R18!)
    sources = build_sources_manifest(staged_root)
    sources = remediate_sources_manifest(sources, remediation_log)
    allowed_draw_sids, excluded_draw_meta, sources = classify_sources_for_zenodo_core(sources)

    # 2. Build & remediate countries, operators, operator_financials
    countries = build_countries(staged_root)
    countries = remediate_countries(countries, remediation_log)
    operators = build_operators(staged_root)
    operator_financials = build_operator_financials(countries, staged_root)
    operators, operator_financials = remediate_operators_and_financials(operators, operator_financials, remediation_log)

    # 3. Build games catalog first so digits_draw game_ids are available for canonical positional normalization (M09),
    #    then build & remediate draws (in zenodo_core mode, excluded donors are dropped BEFORE coalescing — zero R01 leak!),
    #    then remediate games & regimes and assign regimes!
    games = build_games(staged_root)
    digits_game_ids = set(games.loc[games["mechanic_family"] == "digits_draw", "game_id"].astype(str))
    draws, ca_hf_dropped = build_draws(staged_root, sources, mode=mode, allowed_draw_sids=allowed_draw_sids)
    draws = remediate_draws(draws, remediation_log, digits_game_ids=digits_game_ids)

    draws_date_span = (
        draws.groupby("game_id")["draw_date"].agg(["min", "max"]).apply(lambda r: (str(r["min"]), str(r["max"])), axis=1).to_dict()
        if not draws.empty
        else {}
    )
    regimes = build_game_rule_regimes(games, staged_root)
    games, regimes = remediate_games_and_regimes(games, regimes, draws_date_span, remediation_log)

    # Apply Zenodo Core post-check & emit exclusion ledger (in local_full, keep all local draws while logging full excluded counts)
    excl_df = pd.DataFrame()
    if mode == "zenodo_core":
        draws, sources, excl_df = filter_for_zenodo_core(
            draws, sources, remediation_log,
            allowed_draw_sids=allowed_draw_sids,
            excluded_draw_meta=excluded_draw_meta,
            canada_hf_dropped=ca_hf_dropped,
        )
    else:
        _, sources, excl_df = filter_for_zenodo_core(
            draws, sources, remediation_log,
            allowed_draw_sids=allowed_draw_sids,
            excluded_draw_meta=excluded_draw_meta,
            canada_hf_dropped=0,
        )

    # Assign regimes AFTER all splits & filtering
    draws["regime_id"] = _assign_regimes(draws, regimes)

    # 4. Build & remediate historical_timeline and remaining extension tables
    timeline = build_historical_timeline(staged_root)
    timeline = remediate_timeline(timeline, remediation_log)

    prize_tiers = build_simple_table(
        "prize_tiers", pk_cols=["tier_id"], staged_root=staged_root,
        float_cols=["odds_denominator", "fixed_prize_local", "fixed_prize_usd", "pool_share_pct", "ticket_price_local"],
        int_cols=["tier_rank"], sort_cols=["game_id", "tier_rank"],
    )
    jackpot_records = build_simple_table(
        "jackpot_records", pk_cols=["record_id"], staged_root=staged_root,
        float_cols=["advertised_jackpot_local", "advertised_jackpot_usd", "cash_value_usd", "tax_rate_applied_pct", "estimated_net_takehome_usd"],
        int_cols=["n_winning_tickets"], sort_cols=["advertised_jackpot_usd"],
    )
    if not jackpot_records.empty:
        jackpot_records = jackpot_records.sort_values("advertised_jackpot_usd", ascending=False, na_position="last").reset_index(drop=True)

    civic_projects = build_simple_table(
        "civic_projects_funded", pk_cols=["project_id"], staged_root=staged_root,
        float_cols=["funding_amount_local", "funding_amount_usd", "lat", "lon"],
        sort_cols=["iso2", "project_id"],
    )
    cultural_traditions = build_simple_table(
        "cultural_traditions_catalog", pk_cols=["tradition_id"], staged_root=staged_root,
        sort_cols=["iso2", "tradition_id"],
    )
    archival_media = build_simple_table(
        "archival_media_manifest", pk_cols=["media_id"], staged_root=staged_root,
        int_cols=["width_px", "height_px"], sort_cols=["iso2", "media_id"],
    )
    macro_ppp = build_simple_table(
        "macro_indicators_ppp", pk_cols=["iso2"], staged_root=staged_root,
        float_cols=["gdp_ppp_usd", "gdp_per_capita_ppp_usd", "ppp_conversion_factor", "gini_index", "adult_pop_15plus_pct", "urban_pop_pct"],
        int_cols=["gini_year", "macro_ppp_year"], sort_cols=["iso2"],
    )
    state_fiscal_capture = build_simple_table(
        "state_fiscal_capture", pk_cols=["fiscal_id"], staged_root=staged_root,
        float_cols=[
            "gross_sales_usd", "prizes_paid_usd", "retailer_commissions_usd", "operating_admin_costs_usd",
            "direct_state_transfer_usd", "operator_gaming_tax_usd", "est_winner_tax_clawback_usd",
            "total_state_capture_usd", "total_state_capture_pct_sales",
            "total_gov_tax_revenue_usd", "lottery_pct_gov_tax_revenue",
        ],
        int_cols=["fiscal_year"], sort_cols=["jurisdiction_level", "total_state_capture_usd"],
    )
    if not state_fiscal_capture.empty:
        state_fiscal_capture = state_fiscal_capture.sort_values(
            ["jurisdiction_level", "total_state_capture_usd"], ascending=[True, False], na_position="last"
        ).reset_index(drop=True)

    game_profitability = build_simple_table(
        "game_profitability_economics", pk_cols=["prof_id"], staged_root=staged_root,
        float_cols=[
            "annual_sales_local", "annual_sales_usd", "share_of_operator_sales_pct", "prizes_paid_usd",
            "rtp_pct", "gross_gaming_margin_pct", "est_operating_and_retail_pct",
            "net_state_profit_margin_pct", "net_state_profit_usd", "effective_post_tax_state_take_pct",
        ],
        int_cols=["fiscal_year"], sort_cols=["iso2", "net_state_profit_usd"],
    )
    if not game_profitability.empty:
        game_profitability = game_profitability.sort_values(
            ["iso2", "net_state_profit_usd"], ascending=[True, False], na_position="last"
        ).reset_index(drop=True)

    draw_hardware = build_simple_table(
        "draw_hardware_and_rng", pk_cols=["hardware_id"], staged_root=staged_root,
        float_cols=["ball_weight_grams"], int_cols=["n_ball_sets_rotated", "rng_migration_year"],
        sort_cols=["iso2", "game_id"],
    )
    participation_demo = build_simple_table(
        "participation_and_demographics", pk_cols=["part_id"], staged_root=staged_root,
        float_cols=[
            "adult_participation_annual_pct", "weekly_regular_players_pct", "online_digital_sales_share_pct",
            "quick_pick_share_pct", "manual_pick_share_pct", "retail_pos_per_100k_adults", "suits_regressivity_index",
        ],
        int_cols=["survey_year", "retail_pos_count"], sort_cols=["iso2"],
        priority_agents=["agent_w4_complete_hardware_participation_prices", "agent_w3_participation_channels_prices"],
    )
    ticket_price_history = build_simple_table(
        "ticket_price_history", pk_cols=["price_id"], staged_root=staged_root,
        float_cols=["ticket_price_local", "ticket_price_usd_nominal", "ticket_price_usd_2025_real", "est_wage_minutes_to_buy"],
        int_cols=["effective_year", "jackpot_odds_at_date"],
        sort_cols=["iso2", "game_id", "effective_year", "effective_date"],
    )
    famous_cases = build_simple_table(
        "famous_cases_dossier", pk_cols=["case_id"], staged_root=staged_root,
        float_cols=["financial_impact_usd"], int_cols=["year"], sort_cols=["year", "case_id"],
    )
    lottery_regulation = build_simple_table(
        "lottery_regulation_and_governance", pk_cols=["reg_id"], staged_root=staged_root,
        int_cols=["min_legal_age", "claim_deadline_days", "wla_rg_certification_level"],
        sort_cols=["jurisdiction_level", "iso2", "jurisdiction_name"],
    )
    unclaimed_prizes = build_simple_table(
        "unclaimed_prizes_and_payout_rules", pk_cols=["unclaimed_id"], staged_root=staged_root,
        float_cols=["amount_local", "amount_usd", "pct_of_annual_prizes"],
        int_cols=["claim_deadline_days"], sort_cols=["record_type", "amount_usd"],
    )
    if not unclaimed_prizes.empty:
        unclaimed_prizes = unclaimed_prizes.sort_values(
            ["record_type", "amount_usd"], ascending=[True, False], na_position="last"
        ).reset_index(drop=True)

    macro_shock_panel = build_simple_table(
        "macro_shock_longitudinal_panel", pk_cols=["panel_id"], staged_root=staged_root,
        float_cols=[
            "lottery_sales_local", "lottery_sales_usd", "lottery_sales_real_2025_usd",
            "yoy_nominal_local_growth_pct", "real_gdp_growth_pct", "unemployment_rate_pct",
            "cpi_inflation_pct", "gdp_nominal_usd", "sales_pct_gdp", "sales_per_capita_usd",
        ],
        int_cols=["fiscal_year", "population"], sort_cols=["iso2", "fiscal_year"],
    )
    charity_postcodes = build_simple_table(
        "charity_and_postcode_lotteries", pk_cols=["charity_lot_id"], staged_root=staged_root,
        float_cols=[
            "annual_sales_local", "annual_sales_usd", "rtp_pct", "charity_share_pct",
            "annual_charity_raised_usd", "cumulative_charity_raised_usd",
        ],
        int_cols=["founded_year", "fiscal_year"], sort_cols=["cumulative_charity_raised_usd"],
    )
    if not charity_postcodes.empty:
        charity_postcodes = charity_postcodes.sort_values(
            ["cumulative_charity_raised_usd", "annual_charity_raised_usd"], ascending=[False, False], na_position="last"
        ).reset_index(drop=True)

    archival_media, unclaimed_prizes, game_profitability, macro_shock_panel, state_fiscal_capture = remediate_other_tables(
        archival_media, unclaimed_prizes, game_profitability, macro_shock_panel, state_fiscal_capture, remediation_log
    )
    prize_tiers, jackpot_records = remediate_prize_tiers_and_records(
        prize_tiers, jackpot_records, draws, remediation_log
    )

    # Build provenance granularity index linking fact-table hosts to archived sources_manifest entries & SHA-256 (Opus M18 + M06:
    # NEVER auto-replace homepage URLs with an unrelated single deep URL on the same host!)
    _manifest_by_host: dict[str, list[tuple[str, str, str]]] = {}
    for _, sr in sources.iterrows():
        u = str(sr.get("url") or "").strip()
        m_h = re.match(r"^https?://([^/]+)", u, re.I)
        if m_h:
            h_low = m_h.group(1).lower()
            _manifest_by_host.setdefault(h_low, []).append((str(sr["source_id"]), u, str(sr.get("sha256") or "")))
    remediation_log["provenance_homepage_urls_upgraded"] = {}

    # Remap any deduplicated timeline event_ids in child tables so ALL 42 FK edges have 0 orphans!
    eid_remap = (remediation_log.get("remediated_timeline") or {}).get("event_id_remap") or {}
    if eid_remap:
        if not archival_media.empty and "event_id" in archival_media.columns:
            archival_media["event_id"] = archival_media["event_id"].map(lambda x: eid_remap.get(str(x).strip(), str(x).strip()))
        if not famous_cases.empty and "event_id" in famous_cases.columns:
            famous_cases["event_id"] = famous_cases["event_id"].map(lambda x: eid_remap.get(str(x).strip(), str(x).strip()))

    tables = {
        "countries": countries,
        "operators": operators,
        "operator_financials": operator_financials,
        "games": games,
        "game_rule_regimes": regimes,
        "historical_timeline": timeline,
        "draws": draws,
        "sources_manifest": sources,
        "prize_tiers": prize_tiers,
        "jackpot_records": jackpot_records,
        "civic_projects_funded": civic_projects,
        "cultural_traditions_catalog": cultural_traditions,
        "archival_media_manifest": archival_media,
        "macro_indicators_ppp": macro_ppp,
        "state_fiscal_capture": state_fiscal_capture,
        "game_profitability_economics": game_profitability,
        "draw_hardware_and_rng": draw_hardware,
        "participation_and_demographics": participation_demo,
        "ticket_price_history": ticket_price_history,
        "famous_cases_dossier": famous_cases,
        "lottery_regulation_and_governance": lottery_regulation,
        "unclaimed_prizes_and_payout_rules": unclaimed_prizes,
        "macro_shock_longitudinal_panel": macro_shock_panel,
        "charity_and_postcode_lotteries": charity_postcodes,
    }

    # Guardrail (M19): Never emit empty core tables
    for req_tbl in ("countries", "operators", "games", "game_rule_regimes", "draws", "sources_manifest"):
        if len(tables[req_tbl]) == 0:
            raise SystemExit(f"ERROR: Core table '{req_tbl}' has 0 rows — aborting build!")

    for name, df in tables.items():
        pq_path = curated_dir / f"{name}.parquet"
        df.to_parquet(pq_path, index=False, compression="zstd")
        if name != "draws":
            csv_path = curated_dir / f"{name}.csv"
            df.to_csv(csv_path, index=False)
        else:
            _write_deterministic_csv_gz(df, curated_dir / "draws.csv.gz")
        print(f"  {name:34s}: {len(df):>10,d} rows -> {pq_path.name}")

    db_path = db_dir / "lottery_atlas.duckdb"
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))
    con.execute("SET threads = 1")

    for name in tables:
        pq_path = (curated_dir / f"{name}.parquet").as_posix()
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_parquet('{pq_path}')")

    con.execute("""
        CREATE OR REPLACE VIEW v_game_coverage AS
        SELECT
            g.game_id,
            g.iso2,
            c.country_name_en,
            g.game_name,
            g.mechanic_family,
            g.draw_mechanism,
            g.launch_year,
            g.current_main_pick_k,
            g.current_main_pool_n,
            g.current_bonus_pick_m,
            g.current_bonus_pool_b,
            g.jackpot_odds_denominator,
            g.nominal_rtp_pct,
            COUNT(d.draw_id) AS n_draws,
            SUM(CASE WHEN d.is_primary_record THEN 1 ELSE 0 END) AS n_primary_draws,
            SUM(CASE WHEN d.jackpot_winners IS NOT NULL THEN 1 ELSE 0 END) AS n_draws_with_winners,
            MIN(d.draw_date) AS first_draw_date,
            MAX(d.draw_date) AS last_draw_date,
            COUNT(DISTINCT NULLIF(d.regime_id, '')) AS n_regimes_covered
        FROM games g
        LEFT JOIN countries c ON g.iso2 = c.iso2
        LEFT JOIN draws d ON g.game_id = d.game_id
        GROUP BY ALL
        ORDER BY n_draws DESC, g.iso2, g.game_id
    """)

    # Hardened single-basis country economics view (fixes M2 mixed good causes, M3 scope sync, C15 observed-only RTP, M4 Brazil double-tax!)
    blended_sql = ", ".join(f"'{x}'" for x in sorted(BLENDED_CASINO_SPORTS_ISO2))
    con.execute(f"""
        CREATE OR REPLACE VIEW v_country_economics AS
        WITH op_max AS (
            SELECT operator_id, MAX(fiscal_year) AS max_fy
            FROM operator_financials
            WHERE NOT is_aggregate_entity AND gross_sales_usd IS NOT NULL AND gross_sales_usd > 0
            GROUP BY operator_id
        ),
        latest_op_fin AS (
            SELECT
                f.operator_id,
                f.iso2,
                f.fiscal_year,
                f.accounting_basis,
                f.gross_sales_usd,
                f.prizes_paid_usd,
                f.good_causes_usd,
                f.payout_ratio_pct,
                ROW_NUMBER() OVER (
                    PARTITION BY f.operator_id
                    ORDER BY
                        CASE WHEN f.prizes_paid_usd IS NOT NULL AND (m.max_fy - f.fiscal_year) <= 1 THEN 1 ELSE 0 END DESC,
                        f.fiscal_year DESC
                ) AS rn
            FROM operator_financials f
            JOIN op_max m ON f.operator_id = m.operator_id
            WHERE NOT f.is_aggregate_entity
              AND f.gross_sales_usd IS NOT NULL
              AND f.gross_sales_usd > 0
        ),
        gross_country AS (
            SELECT
                iso2,
                MAX(fiscal_year) AS gross_fiscal_year,
                COUNT(DISTINCT operator_id) AS n_gross_ops,
                SUM(gross_sales_usd) AS gross_sales_usd,
                CASE WHEN SUM(CASE WHEN prizes_paid_usd IS NOT NULL THEN gross_sales_usd ELSE 0 END) >= 0.80 * SUM(gross_sales_usd)
                     THEN SUM(prizes_paid_usd) ELSE NULL END AS total_prizes_usd,
                SUM(good_causes_usd) AS gross_good_causes_usd,
                ROUND(100.0 * SUM(CASE WHEN prizes_paid_usd IS NOT NULL THEN gross_sales_usd ELSE 0 END) / SUM(gross_sales_usd), 1) AS prizes_coverage_pct,
                -- Strict observed-only weighted RTP (>=80% observed prize coverage; NEVER fall back silently to nominal assumed RTP, C15!)
                CASE WHEN SUM(CASE WHEN prizes_paid_usd IS NOT NULL THEN gross_sales_usd ELSE 0 END) >= 0.80 * SUM(gross_sales_usd)
                     THEN 100.0 * SUM(prizes_paid_usd) / SUM(CASE WHEN prizes_paid_usd IS NOT NULL THEN gross_sales_usd END)
                     ELSE NULL END AS weighted_rtp_pct,
                AVG(payout_ratio_pct) AS nominal_fallback_rtp_pct
            FROM latest_op_fin
            WHERE rn = 1 AND accounting_basis = 'GROSS_SALES'
            GROUP BY iso2
        ),
        ggr_country AS (
            SELECT
                iso2,
                MAX(fiscal_year) AS ggr_fiscal_year,
                COUNT(DISTINCT operator_id) AS n_ggr_ops,
                SUM(gross_sales_usd) AS ggr_revenue_usd,
                SUM(good_causes_usd) AS ggr_good_causes_usd
            FROM latest_op_fin
            WHERE rn = 1 AND accounting_basis = 'GGR_REVENUE'
            GROUP BY iso2
        )
        SELECT
            c.iso2,
            c.country_name_en,
            c.region,
            c.subregion,
            c.has_national_lottery,
            c.state_monopoly_model,
            c.tax_regime_type,
            c.tax_rate_top_pct,
            c.first_recorded_lottery_year,
            c.modern_national_lottery_year,
            c.population,
            c.gdp_usd,
            c.gdp_per_capita_usd,
            m.gdp_ppp_usd,
            m.gdp_per_capita_ppp_usd,
            m.ppp_conversion_factor,
            m.gini_index,
            m.adult_pop_15plus_pct,
            m.urban_pop_pct,
            CASE WHEN gr.gross_sales_usd IS NOT NULL THEN 'GROSS_SALES'
                 WHEN gg.ggr_revenue_usd IS NOT NULL THEN 'GGR_REVENUE'
                 ELSE NULL END AS accounting_basis,
            COALESCE(gr.gross_fiscal_year, gg.ggr_fiscal_year) AS fiscal_year,
            CASE WHEN gr.gross_sales_usd IS NOT NULL THEN gr.n_gross_ops ELSE COALESCE(gg.n_ggr_ops, 0) END AS n_operators_reporting,
            COALESCE(gr.gross_sales_usd, gg.ggr_revenue_usd) AS total_sales_usd,
            gr.gross_sales_usd,
            gg.ggr_revenue_usd,
            gr.total_prizes_usd,
            gr.prizes_coverage_pct,
            gr.gross_good_causes_usd,
            gg.ggr_good_causes_usd,
            -- Single-basis good causes matching accounting_basis (fixes M2 CA 137% / AU 217% mixing!)
            CASE WHEN gr.gross_sales_usd IS NOT NULL THEN gr.gross_good_causes_usd
                 ELSE gg.ggr_good_causes_usd END AS total_good_causes_usd,
            gr.weighted_rtp_pct,
            gr.nominal_fallback_rtp_pct,
            CASE WHEN gr.gross_sales_usd IS NULL AND gg.ggr_revenue_usd IS NULL THEN NULL
                 ELSE (c.iso2 IN ({blended_sql})) END AS includes_blended_casino_sports,
            CASE WHEN c.population > 0 AND COALESCE(gr.gross_sales_usd, gg.ggr_revenue_usd) IS NOT NULL
                 THEN COALESCE(gr.gross_sales_usd, gg.ggr_revenue_usd) / c.population END AS sales_per_capita_usd,
            CASE WHEN c.population > 0 AND gr.gross_sales_usd IS NOT NULL AND c.gdp_per_capita_usd > 0 AND m.gdp_per_capita_ppp_usd > 0
                 THEN (gr.gross_sales_usd / c.population) * (m.gdp_per_capita_ppp_usd / c.gdp_per_capita_usd) END AS sales_per_capita_ppp,
            CASE WHEN c.population > 0 AND gr.total_prizes_usd IS NOT NULL
                 THEN gr.total_prizes_usd / c.population END AS prizes_per_capita_usd,
            CASE WHEN c.gdp_usd > 0 AND COALESCE(gr.gross_sales_usd, gg.ggr_revenue_usd) IS NOT NULL
                 THEN 100.0 * COALESCE(gr.gross_sales_usd, gg.ggr_revenue_usd) / c.gdp_usd END AS sales_pct_gdp,
            -- Top-rate post-tax scenario RTP (Brazil already stored on gross pre-IRRF basis 42.11% so NO double taxation!)
            CASE WHEN gr.weighted_rtp_pct IS NOT NULL AND c.tax_rate_top_pct IS NOT NULL
                 THEN gr.weighted_rtp_pct * (1.0 - LEAST(c.tax_rate_top_pct, 100.0) / 100.0) END AS post_tax_effective_rtp_top_pct
        FROM countries c
        LEFT JOIN macro_indicators_ppp m ON c.iso2 = m.iso2
        LEFT JOIN gross_country gr ON c.iso2 = gr.iso2
        LEFT JOIN ggr_country gg ON c.iso2 = gg.iso2
        WHERE c.entity_type != 'statistical_aggregate'
        ORDER BY gr.gross_sales_usd DESC NULLS LAST, gg.ggr_revenue_usd DESC NULLS LAST, c.iso2
    """)

    con.execute("""
        CREATE OR REPLACE VIEW v_state_profit_rankings AS
        SELECT
            s.fiscal_id, s.iso2, s.jurisdiction_name, s.jurisdiction_level, c.region,
            s.fiscal_year, s.scope_flag, s.gross_sales_usd, s.prizes_paid_usd,
            s.direct_state_transfer_usd, s.operator_gaming_tax_usd, s.est_winner_tax_clawback_usd,
            s.total_state_capture_usd, s.total_state_capture_pct_sales,
            s.total_gov_tax_revenue_usd, s.lottery_pct_gov_tax_revenue,
            s.primary_beneficiary_earmark, c.tax_regime_type, c.tax_rate_top_pct,
            m.gdp_per_capita_ppp_usd, m.gini_index
        FROM state_fiscal_capture s
        LEFT JOIN countries c ON s.iso2 = c.iso2
        LEFT JOIN macro_indicators_ppp m ON s.iso2 = m.iso2
        ORDER BY s.jurisdiction_level, s.total_state_capture_usd DESC NULLS LAST
    """)

    con.execute("""
        CREATE OR REPLACE VIEW v_game_profitability_rankings AS
        SELECT
            gp.prof_id, gp.iso2, c.country_name_en, c.region,
            gp.operator_id, o.operator_name, gp.game_id, gp.product_category,
            gp.game_or_category_name, gp.fiscal_year, gp.annual_sales_usd,
            gp.share_of_operator_sales_pct, gp.prizes_paid_usd, gp.rtp_pct,
            gp.gross_gaming_margin_pct, gp.est_operating_and_retail_pct,
            gp.net_state_profit_margin_pct, gp.net_state_profit_usd,
            gp.effective_post_tax_state_take_pct, gp.is_nested_subcomponent,
            g.mechanic_family, g.jackpot_odds_denominator
        FROM game_profitability_economics gp
        LEFT JOIN countries c ON gp.iso2 = c.iso2
        LEFT JOIN operators o ON gp.operator_id = o.operator_id
        LEFT JOIN games g ON gp.game_id = g.game_id
        ORDER BY gp.net_state_profit_usd DESC NULLS LAST, gp.net_state_profit_margin_pct DESC NULLS LAST
    """)

    con.execute("SELECT * FROM v_country_economics").df().to_csv(curated_dir / "country_economics_comparison.csv", index=False)
    con.execute("SELECT * FROM v_game_coverage").df().to_csv(curated_dir / "game_coverage_summary.csv", index=False)
    con.execute("SELECT * FROM v_state_profit_rankings").df().to_csv(curated_dir / "state_profit_rankings.csv", index=False)
    con.execute("SELECT * FROM v_game_profitability_rankings").df().to_csv(curated_dir / "game_profitability_rankings.csv", index=False)

    # Save deterministic provenance granularity index linking fact-table hosts to archived sources_manifest entries (Opus M18)
    prov_rows: list[dict[str, Any]] = []
    for t_nm, t_df in tables.items():
        u_col = "source_url" if "source_url" in t_df.columns else ("source_urls" if "source_urls" in t_df.columns else None)
        if not u_col or t_df.empty:
            continue
        host_counts: dict[str, tuple[int, int]] = {}
        for val in t_df[u_col].fillna("").astype(str):
            for part in [p.strip() for p in val.split("|") if p.strip()]:
                m_h = re.match(r"^https?://([^/]+)", part, re.I)
                if not m_h:
                    continue
                h_l = m_h.group(1).lower()
                is_hp = 1 if re.match(r"^https?://[^/|]+/?$", part, re.I) else 0
                c_tot, c_hp = host_counts.get(h_l, (0, 0))
                host_counts[h_l] = (c_tot + 1, c_hp + is_hp)
        for h_l, (c_tot, c_hp) in sorted(host_counts.items()):
            entries_h = sorted({(x[0], x[2]) for x in _manifest_by_host.get(h_l, [])})
            sids = [x[0] for x in entries_h]
            shas = [x[1] for x in entries_h if x[1]]
            prov_rows.append({
                "table_name": t_nm,
                "host": h_l,
                "n_url_refs": c_tot,
                "n_homepage_only_refs": c_hp,
                "has_local_archived_manifest_file": len(sids) > 0,
                "n_archived_manifest_files": len(sids),
                "sample_manifest_source_ids": "|".join(sids[:8]),
                "sample_manifest_sha256": "|".join(shas[:8]),
            })
    if prov_rows:
        pd.DataFrame(prov_rows).to_csv(curated_dir / "provenance_granularity_index.csv", index=False)

    # Emit verifiable field-level donor evidence ledger (X01: reproducible byte-for-byte in clean-room rebuild!)
    sup_ev_rows: list[dict[str, Any]] = []
    if not draws.empty and "supplemental_source_ids" in draws.columns:
        sub_sup = draws[draws["supplemental_source_ids"].fillna("").astype(str).str.strip() != ""]
        for _, dr in sub_sup.iterrows():
            try:
                dmap = json.loads(str(dr["supplemental_source_ids"]))
            except Exception:
                continue
            if isinstance(dmap, dict):
                for col_k in sorted(dmap.keys()):
                    val_k = dr.get(col_k, "")
                    sup_ev_rows.append({
                        "draw_id": str(dr["draw_id"]),
                        "game_id": str(dr["game_id"]),
                        "draw_date": str(dr["draw_date"]),
                        "primary_source_id": str(dr["source_id"]),
                        "field_name": str(col_k),
                        "donor_source_id": str(dmap[col_k]),
                        "donated_value": "" if pd.isna(val_k) else str(val_k),
                        "jackpot_currency": str(dr.get("jackpot_currency") or ""),
                    })
    sup_ev_df = pd.DataFrame(
        sup_ev_rows,
        columns=["draw_id", "game_id", "draw_date", "primary_source_id", "field_name", "donor_source_id", "donated_value", "jackpot_currency"],
    )
    if not sup_ev_df.empty:
        sup_ev_df = sup_ev_df.sort_values(["draw_id", "field_name"]).reset_index(drop=True)
    sup_ev_df.to_csv(curated_dir / "supplemental_donor_evidence.csv", index=False)

    # Save audit remediation log & Zenodo exclusion ledger
    log_path = curated_dir / "remediation_log.json"
    log_path.write_text(json.dumps(remediation_log, indent=2), encoding="utf-8")
    if not excl_df.empty:
        excl_df.to_csv(curated_dir / "zenodo_core_excluded_draw_sources.csv", index=False)

    con.close()
    print(f"DuckDB built successfully at {db_path} ({db_path.stat().st_size / 1e6:.2f} MB)")
    return remediation_log


def main() -> None:
    parser = argparse.ArgumentParser(description="Build unified Lotteries of the World database and curated tables.")
    parser.add_argument("--mode", choices=["local_full", "zenodo_core"], default="local_full")
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--staged-dir", type=Path, default=DATA_STAGED)
    args = parser.parse_args()
    build_all(mode=args.mode, out_dir=args.out_dir, staged_root=args.staged_dir)


if __name__ == "__main__":
    main()
