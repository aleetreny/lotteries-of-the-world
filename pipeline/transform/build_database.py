"""Unify all Wave 1–4 staged agent tables (24 canonical tables) into DuckDB & curated files."""

from __future__ import annotations

import math
import re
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
    "ae_the_uae_lottery": "ae_uae_lottery",
    "at_lotterien": "at_austrian_lotteries",
    "au_the_lottery_corp": "au_the_lottery_corporation",
    "ba_lutrija_bih": "ba_lottery_of_bosnia_herzegovina",
    "bg_sports_totalizator": "bg_bulgarian_sports_totalizator",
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
    "tr_milli_piyango_sisal": "tr_sisal_sans_interaktif_hizmetler_ve_san",
    "tt_national_lotteries_control_board_nlcb": "tt_nlcb",
    "ua_ukrainian_national_lottery": "ua_unl",
    "uy_banca_de_cubierta_colectiva_de_quiniel": "uy_dnlq_labanca",
    "vn_vietnam_lottery_company_vietlott": "vn_vietlott",
    "za_ithuba_national_lottery": "za_ithuba",
}

GAME_ID_ALIASES: dict[str, str] = {
    "ro_loto_649": "ro_loto_6_49",
}

AGGREGATE_OPERATORS = {
    "us_state_lotteries_aggregate",
    "cn_mof_lotteries_aggregate",
    "eu_european_lotteries_aggregate",
    "eu_allwyn_group",
    "it_adm_public_gaming",
    "co_coljuegos",
    "vn_xo_so_kien_thiet",
}

BLENDED_CASINO_SPORTS_ISO2 = {"PL", "NL", "NO", "HU", "AR", "SG"}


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


def _load_staged(table_name: str) -> list[tuple[str, pd.DataFrame]]:
    found: list[tuple[str, pd.DataFrame]] = []
    if not DATA_STAGED.exists():
        return found
    for agent_dir in sorted(DATA_STAGED.iterdir()):
        if not agent_dir.is_dir():
            continue
        pq = agent_dir / f"{table_name}.parquet"
        cs = agent_dir / f"{table_name}.csv"
        df = None
        if pq.exists():
            df = pd.read_parquet(pq)
        elif cs.exists():
            df = pd.read_csv(cs, dtype=str, keep_default_na=False)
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
    """Coalesce records across agents respecting priority_agents (lower index = higher priority).

    If an agent is in authoritative_agents (and processed first), its explicit blank values on
    authoritative_clear_cols are locked so lower-priority stale Wave-1 values cannot backfill over them.
    """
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
                        # Authoritative audit already decided this field (including intentional blanking!)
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
    if mech in {"keno_style", "hybrid", "digits_draw"}:
        return pd.NA
    ts = row.get("ticket_space_size")
    k = row.get("current_main_pick_k") if "current_main_pick_k" in row else row.get("main_pick_k")
    n = row.get("current_main_pool_n") if "current_main_pool_n" in row else row.get("main_pool_n")
    m = row.get("current_bonus_pick_m") if "current_bonus_pick_m" in row else row.get("bonus_pick_m")
    b = row.get("current_bonus_pool_b") if "current_bonus_pool_b" in row else row.get("bonus_pool_b")
    same_pool = row.get("bonus_from_same_pool")

    if pd.notna(ts) and int(ts) > 0 and (pd.isna(k) or int(k) == 0):
        return int(ts)
    if pd.notna(k) and pd.notna(n) and 0 < int(k) <= 15 and int(n) >= int(k):
        odds = math.comb(int(n), int(k))
        if pd.notna(m) and pd.notna(b) and int(m) > 0 and int(b) >= int(m):
            if same_pool is not True:
                odds *= math.comb(int(b), int(m))
        if odds <= 9_000_000_000_000_000_000:
            return int(odds)
    return pd.NA


def build_countries() -> pd.DataFrame:
    dfs = _load_staged("countries")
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


def build_operators() -> pd.DataFrame:
    dfs = _load_staged("operators")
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
            "annual_sales_local",
            "annual_sales_usd",
            "annual_prizes_paid_local",
            "annual_prizes_paid_usd",
            "annual_good_causes_usd",
            "overall_payout_ratio_pct",
            "good_causes_ratio_pct",
        ],
        int_cols=["founded_year", "latest_fiscal_year"],
    )
    df["is_aggregate_entity"] = df["operator_id"].isin(AGGREGATE_OPERATORS)
    return df.sort_values(["iso2", "operator_id"]).reset_index(drop=True)


def _infer_accounting_basis(notes: Any) -> str:
    s = str(notes or "").upper()
    if "[BASIS: GROSS_SALES]" in s:
        return "GROSS_SALES"
    if "[BASIS: GGR_REVENUE]" in s or re.search(r"\bGGR\b", s) or "NET GAMING REVENUE" in s:
        return "GGR_REVENUE"
    if "[BASIS: SURPLUS_ONLY]" in s or "SURPLUS ONLY" in s:
        return "SURPLUS_ONLY"
    return "GROSS_SALES"


def build_operator_financials(countries_df: pd.DataFrame) -> pd.DataFrame:
    dfs = _load_staged("operator_financials")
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
            "gross_sales_local",
            "prizes_paid_local",
            "good_causes_local",
            "gross_sales_usd",
            "prizes_paid_usd",
            "good_causes_usd",
            "payout_ratio_pct",
            "notes",
        },
    )
    if df.empty:
        return pd.DataFrame(columns=SCHEMAS["operator_financials"] + ["accounting_basis", "is_aggregate_entity"])
    df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
    df = _to_numeric_cols(
        df,
        float_cols=[
            "gross_sales_local",
            "prizes_paid_local",
            "good_causes_local",
            "gross_sales_usd",
            "prizes_paid_usd",
            "good_causes_usd",
            "payout_ratio_pct",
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


def build_games() -> pd.DataFrame:
    dfs = _load_staged("games")
    for _, df in dfs:
        df["game_id"] = df["game_id"].map(_canon_game)
        df["operator_id"] = df["operator_id"].map(_canon_op)
        df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
    df = _coalesce_records(
        dfs,
        pk_cols=["game_id"],
        priority_agents=[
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
    # Exclude upstream-mixed LotteryGuru ba_loto_5 (Bosnia cleanly covered by ba_loto_6_39 & ba_loto_7_39)
    df = df[df["game_id"] != "ba_loto_5"].copy()
    df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
    df = _to_numeric_cols(
        df,
        float_cols=[
            "ticket_price_local",
            "ticket_price_usd",
            "nominal_rtp_pct",
            "record_jackpot_local",
            "record_jackpot_usd",
            "annual_prize_pool_usd",
        ],
        int_cols=[
            "launch_year",
            "end_year",
            "current_main_pick_k",
            "current_main_pool_n",
            "current_bonus_pick_m",
            "current_bonus_pool_b",
            "ticket_space_size",
            "jackpot_odds_denominator",
        ],
    )
    df = _to_bool_cols(df, ["is_national_flagship", "bonus_from_same_pool"])
    df["jackpot_odds_denominator"] = df.apply(_compute_exact_odds, axis=1).astype("Int64")
    return df.sort_values(["iso2", "game_id"]).reset_index(drop=True)


def build_game_rule_regimes(games_df: pd.DataFrame | None = None) -> pd.DataFrame:
    dfs = _load_staged("game_rule_regimes")
    for _, df in dfs:
        df["game_id"] = df["game_id"].map(_canon_game)
        df["regime_id"] = df["regime_id"].astype(str).str.replace("ro_loto_649_", "ro_loto_6_49_", regex=False)
    df = _coalesce_records(
        dfs,
        pk_cols=["regime_id"],
        priority_agents=[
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
            "main_pick_k",
            "main_pool_n",
            "main_min_val",
            "main_max_val",
            "bonus_pick_m",
            "bonus_pool_b",
            "bonus_min_val",
            "bonus_max_val",
            "ticket_space_size",
            "jackpot_odds_denominator",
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


def build_historical_timeline() -> pd.DataFrame:
    dfs = _load_staged("historical_timeline")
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
    df["_desc_len"] = df["description"].fillna("").astype(str).str.len()
    df = df.sort_values(["year", "exact_date", "_desc_len"], ascending=[True, True, False])
    has_exact = (df["exact_date"].fillna("").str.strip() != "") & (df["game_id"].fillna("").str.strip() != "")
    exact_part = df[has_exact].drop_duplicates(subset=["exact_date", "iso2", "game_id", "category"], keep="first")
    other_part = df[~has_exact]
    df = pd.concat([exact_part, other_part], ignore_index=True).drop(columns=["_desc_len"])
    return df.sort_values(["year", "exact_date", "event_id"]).reset_index(drop=True)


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


def build_draws(regimes_df: pd.DataFrame) -> pd.DataFrame:
    dfs = _load_staged("draws")
    if not dfs:
        cols = SCHEMAS["draws"] + ["regime_id"]
        return pd.DataFrame(columns=cols)

    parts = []
    for agent_name, df in dfs:
        df = df.copy()
        df["game_id"] = df["game_id"].map(_canon_game)
        df["draw_date"] = _normalize_date_series(df["draw_date"])
        df = df.dropna(subset=["draw_date", "game_id"])
        df["iso2"] = df["iso2"].astype(str).str.strip().str.upper()
        df["draw_year"] = pd.to_numeric(df["draw_date"].str.slice(0, 4), errors="coerce").astype("Int64")
        for col in ["draw_id", "draw_number", "main_numbers", "main_numbers_drawn_order", "bonus_numbers", "ticket_number_str", "extra_label", "jackpot_currency", "source_id"]:
            df[col] = df[col].fillna("").astype(str).str.strip()
            df.loc[df[col].str.lower().isin({"nan", "none", "null"}), col] = ""
        df = _to_numeric_cols(
            df,
            float_cols=["jackpot_local", "total_prize_pool_local"],
            int_cols=["jackpot_winners"],
        )
        has_outcome = (df["main_numbers"] != "") | (df["ticket_number_str"] != "") | (df["bonus_numbers"] != "")
        df = df[has_outcome]
        # Prefer richer rows (e.g. Wave-2/3 jackpot_winners / jackpot_local / prize_pool enrichments) when deduplicating by draw_id
        df["_richness"] = (
            df["jackpot_winners"].notna().astype(int) * 4
            + df["jackpot_local"].notna().astype(int) * 2
            + df["total_prize_pool_local"].notna().astype(int)
            + (df["main_numbers_drawn_order"] != "").astype(int)
            + (df["extra_label"] != "").astype(int)
        )
        parts.append(df)

    all_draws = pd.concat(parts, ignore_index=True)

    # Remove verified upstream mirror copy-paste duplicate caught by Wave-3 forensic audit against official latloto.lv
    # (lv_keno_2014-06-15_2 duplicated Day session D balls into Evening session V; lv_keno_2014-06-15_4 is the true V draw)
    # and upstream-mixed LotteryGuru ba_loto_5 (1..10 & 1..35 mixed; Bosnia cleanly covered by ba_loto_6_39 & ba_loto_7_39)
    all_draws = all_draws[(all_draws["draw_id"] != "lv_keno_2014-06-15_2") & (all_draws["game_id"] != "ba_loto_5")].copy()

    # Coalesce duplicate draw_ids so Wave-2 jackpot/winner enrichment merges cleanly into Wave-1 base rows!
    dup_mask = all_draws.duplicated(subset=["draw_id"], keep=False)
    if dup_mask.any():
        non_dups = all_draws[~dup_mask].drop(columns=["_richness"])
        dups = all_draws[dup_mask].sort_values(["draw_id", "_richness"], ascending=[True, False])
        coalesced_rows = []
        for did, grp in dups.groupby("draw_id", sort=False):
            base = grp.iloc[0].to_dict()
            for idx_row in range(1, len(grp)):
                nxt = grp.iloc[idx_row]
                for col in ["draw_number", "main_numbers_drawn_order", "bonus_numbers", "ticket_number_str", "extra_label", "jackpot_currency"]:
                    if (not base.get(col)) and nxt[col]:
                        base[col] = nxt[col]
                for col in ["jackpot_local", "jackpot_winners", "total_prize_pool_local"]:
                    if pd.isna(base.get(col)) and pd.notna(nxt[col]):
                        base[col] = nxt[col]
            base.pop("_richness", None)
            coalesced_rows.append(base)
        all_draws = pd.concat([non_dups, pd.DataFrame(coalesced_rows)], ignore_index=True)
    else:
        all_draws = all_draws.drop(columns=["_richness"])

    # Secondary exact-outcome deduplication (keep richest first)
    all_draws["_rich2"] = all_draws["jackpot_winners"].notna().astype(int) * 2 + all_draws["jackpot_local"].notna().astype(int)
    all_draws = all_draws.sort_values(["game_id", "draw_date", "_rich2", "draw_id"], ascending=[True, True, False, True])
    all_draws = all_draws.drop_duplicates(
        subset=["game_id", "draw_date", "draw_number", "main_numbers", "bonus_numbers", "ticket_number_str", "extra_label"],
        keep="first",
    ).drop(columns=["_rich2"])

    all_draws = all_draws.sort_values(["game_id", "draw_date", "draw_id"]).reset_index(drop=True)
    all_draws["regime_id"] = _assign_regimes(all_draws, regimes_df)
    return all_draws


def build_sources_manifest() -> pd.DataFrame:
    dfs = _load_staged("sources_manifest")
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
    float_cols: list[str] | None = None,
    int_cols: list[str] | None = None,
    sort_cols: list[str] | None = None,
    priority_agents: list[str] | None = None,
) -> pd.DataFrame:
    dfs = _load_staged(table_name)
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


def main() -> None:
    DATA_CURATED.mkdir(parents=True, exist_ok=True)
    DATA_DB.mkdir(parents=True, exist_ok=True)

    print("Building unified Wave 1–4 tables (24 canonical tables) from data/staged/* ...")
    countries = build_countries()
    operators = build_operators()
    operator_financials = build_operator_financials(countries)
    games = build_games()
    regimes = build_game_rule_regimes(games)
    timeline = build_historical_timeline()
    draws = build_draws(regimes)
    sources = build_sources_manifest()

    # Wave-2 rich extension tables
    prize_tiers = build_simple_table(
        "prize_tiers",
        pk_cols=["tier_id"],
        float_cols=["odds_denominator", "fixed_prize_local", "fixed_prize_usd", "pool_share_pct", "ticket_price_local"],
        int_cols=["tier_rank"],
        sort_cols=["game_id", "tier_rank"],
    )
    jackpot_records = build_simple_table(
        "jackpot_records",
        pk_cols=["record_id"],
        float_cols=["advertised_jackpot_local", "advertised_jackpot_usd", "cash_value_usd", "tax_rate_applied_pct", "estimated_net_takehome_usd"],
        int_cols=["n_winning_tickets"],
        sort_cols=["advertised_jackpot_usd"],
    )
    if not jackpot_records.empty:
        jackpot_records = jackpot_records.sort_values("advertised_jackpot_usd", ascending=False, na_position="last").reset_index(drop=True)

    civic_projects = build_simple_table(
        "civic_projects_funded",
        pk_cols=["project_id"],
        float_cols=["funding_amount_local", "funding_amount_usd", "lat", "lon"],
        sort_cols=["iso2", "project_id"],
    )
    cultural_traditions = build_simple_table(
        "cultural_traditions_catalog",
        pk_cols=["tradition_id"],
        sort_cols=["iso2", "tradition_id"],
    )
    archival_media = build_simple_table(
        "archival_media_manifest",
        pk_cols=["media_id"],
        int_cols=["width_px", "height_px"],
        sort_cols=["iso2", "media_id"],
    )
    macro_ppp = build_simple_table(
        "macro_indicators_ppp",
        pk_cols=["iso2"],
        float_cols=["gdp_ppp_usd", "gdp_per_capita_ppp_usd", "ppp_conversion_factor", "gini_index", "adult_pop_15plus_pct", "urban_pop_pct"],
        int_cols=["gini_year", "macro_ppp_year"],
        sort_cols=["iso2"],
    )

    # Wave-3 flagship enrichment tables (6 new tables)
    state_fiscal_capture = build_simple_table(
        "state_fiscal_capture",
        pk_cols=["fiscal_id"],
        float_cols=[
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
        ],
        int_cols=["fiscal_year"],
        sort_cols=["jurisdiction_level", "total_state_capture_usd"],
    )
    if not state_fiscal_capture.empty:
        state_fiscal_capture = state_fiscal_capture.sort_values(
            ["jurisdiction_level", "total_state_capture_usd"], ascending=[True, False], na_position="last"
        ).reset_index(drop=True)

    game_profitability = build_simple_table(
        "game_profitability_economics",
        pk_cols=["prof_id"],
        float_cols=[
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
        ],
        int_cols=["fiscal_year"],
        sort_cols=["iso2", "net_state_profit_usd"],
    )
    if not game_profitability.empty:
        game_profitability = game_profitability.sort_values(
            ["iso2", "net_state_profit_usd"], ascending=[True, False], na_position="last"
        ).reset_index(drop=True)

    draw_hardware = build_simple_table(
        "draw_hardware_and_rng",
        pk_cols=["hardware_id"],
        float_cols=["ball_weight_grams"],
        int_cols=["n_ball_sets_rotated", "rng_migration_year"],
        sort_cols=["iso2", "game_id"],
    )

    participation_demo = build_simple_table(
        "participation_and_demographics",
        pk_cols=["part_id"],
        float_cols=[
            "adult_participation_annual_pct",
            "weekly_regular_players_pct",
            "online_digital_sales_share_pct",
            "quick_pick_share_pct",
            "manual_pick_share_pct",
            "retail_pos_per_100k_adults",
            "suits_regressivity_index",
        ],
        int_cols=["survey_year", "retail_pos_count"],
        sort_cols=["iso2"],
        priority_agents=[
            "agent_w4_complete_hardware_participation_prices",
            "agent_w3_participation_channels_prices",
        ],
    )

    ticket_price_history = build_simple_table(
        "ticket_price_history",
        pk_cols=["price_id"],
        float_cols=[
            "ticket_price_local",
            "ticket_price_usd_nominal",
            "ticket_price_usd_2025_real",
            "est_wage_minutes_to_buy",
        ],
        int_cols=["effective_year", "jackpot_odds_at_date"],
        sort_cols=["iso2", "game_id", "effective_year", "effective_date"],
    )

    famous_cases = build_simple_table(
        "famous_cases_dossier",
        pk_cols=["case_id"],
        float_cols=["financial_impact_usd"],
        int_cols=["year"],
        sort_cols=["year", "case_id"],
    )

    # Wave-4 Grand Finale tables (4 brand-new canonical tables -> 24 total!)
    lottery_regulation = build_simple_table(
        "lottery_regulation_and_governance",
        pk_cols=["reg_id"],
        int_cols=["min_legal_age", "claim_deadline_days", "wla_rg_certification_level"],
        sort_cols=["jurisdiction_level", "iso2", "jurisdiction_name"],
    )

    unclaimed_prizes = build_simple_table(
        "unclaimed_prizes_and_payout_rules",
        pk_cols=["unclaimed_id"],
        float_cols=["amount_local", "amount_usd", "pct_of_annual_prizes"],
        int_cols=["claim_deadline_days"],
        sort_cols=["record_type", "amount_usd"],
    )
    if not unclaimed_prizes.empty:
        unclaimed_prizes = unclaimed_prizes.sort_values(
            ["record_type", "amount_usd"], ascending=[True, False], na_position="last"
        ).reset_index(drop=True)

    macro_shock_panel = build_simple_table(
        "macro_shock_longitudinal_panel",
        pk_cols=["panel_id"],
        float_cols=[
            "lottery_sales_local",
            "lottery_sales_usd",
            "lottery_sales_real_2025_usd",
            "yoy_nominal_local_growth_pct",
            "real_gdp_growth_pct",
            "unemployment_rate_pct",
            "cpi_inflation_pct",
            "gdp_nominal_usd",
            "sales_pct_gdp",
            "sales_per_capita_usd",
        ],
        int_cols=["fiscal_year", "population"],
        sort_cols=["iso2", "fiscal_year"],
    )

    charity_postcodes = build_simple_table(
        "charity_and_postcode_lotteries",
        pk_cols=["charity_lot_id"],
        float_cols=[
            "annual_sales_local",
            "annual_sales_usd",
            "rtp_pct",
            "charity_share_pct",
            "annual_charity_raised_usd",
            "cumulative_charity_raised_usd",
        ],
        int_cols=["founded_year", "fiscal_year"],
        sort_cols=["cumulative_charity_raised_usd"],
    )
    if not charity_postcodes.empty:
        charity_postcodes = charity_postcodes.sort_values(
            ["cumulative_charity_raised_usd", "annual_charity_raised_usd"], ascending=[False, False], na_position="last"
        ).reset_index(drop=True)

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

    for name, df in tables.items():
        pq_path = DATA_CURATED / f"{name}.parquet"
        df.to_parquet(pq_path, index=False, compression="zstd")
        if name != "draws":
            csv_path = DATA_CURATED / f"{name}.csv"
            df.to_csv(csv_path, index=False)
        else:
            df.to_csv(DATA_CURATED / "draws.csv.gz", index=False, compression="gzip")
        print(f"  {name:28s}: {len(df):>10,d} rows -> {pq_path.name}")

    db_path = DATA_DB / "lottery_atlas.duckdb"
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))

    for name in tables:
        pq_path = (DATA_CURATED / f"{name}.parquet").as_posix()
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

    # Double-count-free country economics view with parallel GROSS_SALES, GGR_REVENUE, PPP & Gini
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
                CASE WHEN SUM(CASE WHEN prizes_paid_usd IS NOT NULL THEN gross_sales_usd END) > 0
                     THEN 100.0 * SUM(prizes_paid_usd) / SUM(CASE WHEN prizes_paid_usd IS NOT NULL THEN gross_sales_usd END)
                     ELSE AVG(payout_ratio_pct) END AS weighted_rtp_pct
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
            COALESCE(gr.n_gross_ops, 0) + COALESCE(gg.n_ggr_ops, 0) AS n_operators_reporting,
            COALESCE(gr.gross_sales_usd, gg.ggr_revenue_usd) AS total_sales_usd,
            gr.gross_sales_usd,
            gg.ggr_revenue_usd,
            gr.total_prizes_usd,
            gr.prizes_coverage_pct,
            COALESCE(gr.gross_good_causes_usd, 0) + COALESCE(gg.ggr_good_causes_usd, 0) AS total_good_causes_usd_raw,
            CASE WHEN gr.gross_good_causes_usd IS NOT NULL OR gg.ggr_good_causes_usd IS NOT NULL
                 THEN COALESCE(gr.gross_good_causes_usd, 0) + COALESCE(gg.ggr_good_causes_usd, 0) END AS total_good_causes_usd,
            gr.weighted_rtp_pct,
            (c.iso2 IN ({blended_sql})) AS includes_blended_casino_sports,
            CASE WHEN c.population > 0 AND COALESCE(gr.gross_sales_usd, gg.ggr_revenue_usd) IS NOT NULL
                 THEN COALESCE(gr.gross_sales_usd, gg.ggr_revenue_usd) / c.population END AS sales_per_capita_usd,
            CASE WHEN c.population > 0 AND gr.gross_sales_usd IS NOT NULL AND c.gdp_per_capita_usd > 0 AND m.gdp_per_capita_ppp_usd > 0
                 THEN (gr.gross_sales_usd / c.population) * (m.gdp_per_capita_ppp_usd / c.gdp_per_capita_usd) END AS sales_per_capita_ppp,
            CASE WHEN c.population > 0 AND gr.total_prizes_usd IS NOT NULL
                 THEN gr.total_prizes_usd / c.population END AS prizes_per_capita_usd,
            CASE WHEN c.gdp_usd > 0 AND COALESCE(gr.gross_sales_usd, gg.ggr_revenue_usd) IS NOT NULL
                 THEN 100.0 * COALESCE(gr.gross_sales_usd, gg.ggr_revenue_usd) / c.gdp_usd END AS sales_pct_gdp,
            CASE WHEN gr.weighted_rtp_pct IS NOT NULL AND c.tax_rate_top_pct IS NOT NULL
                 THEN gr.weighted_rtp_pct * (1.0 - LEAST(c.tax_rate_top_pct, 100.0) / 100.0) END AS post_tax_effective_rtp_top_pct
        FROM countries c
        LEFT JOIN macro_indicators_ppp m ON c.iso2 = m.iso2
        LEFT JOIN gross_country gr ON c.iso2 = gr.iso2
        LEFT JOIN ggr_country gg ON c.iso2 = gg.iso2
        ORDER BY gr.gross_sales_usd DESC NULLS LAST, gg.ggr_revenue_usd DESC NULLS LAST, c.iso2
    """)

    con.execute("""
        CREATE OR REPLACE VIEW v_state_profit_rankings AS
        SELECT
            s.fiscal_id,
            s.iso2,
            s.jurisdiction_name,
            s.jurisdiction_level,
            c.region,
            s.fiscal_year,
            s.scope_flag,
            s.gross_sales_usd,
            s.prizes_paid_usd,
            s.direct_state_transfer_usd,
            s.operator_gaming_tax_usd,
            s.est_winner_tax_clawback_usd,
            s.total_state_capture_usd,
            s.total_state_capture_pct_sales,
            s.total_gov_tax_revenue_usd,
            s.lottery_pct_gov_tax_revenue,
            s.primary_beneficiary_earmark,
            c.tax_regime_type,
            c.tax_rate_top_pct,
            m.gdp_per_capita_ppp_usd,
            m.gini_index
        FROM state_fiscal_capture s
        LEFT JOIN countries c ON s.iso2 = c.iso2
        LEFT JOIN macro_indicators_ppp m ON s.iso2 = m.iso2
        ORDER BY s.jurisdiction_level, s.total_state_capture_usd DESC NULLS LAST
    """)

    con.execute("""
        CREATE OR REPLACE VIEW v_game_profitability_rankings AS
        SELECT
            gp.prof_id,
            gp.iso2,
            c.country_name_en,
            c.region,
            gp.operator_id,
            o.operator_name,
            gp.game_id,
            gp.product_category,
            gp.game_or_category_name,
            gp.fiscal_year,
            gp.annual_sales_usd,
            gp.share_of_operator_sales_pct,
            gp.prizes_paid_usd,
            gp.rtp_pct,
            gp.gross_gaming_margin_pct,
            gp.est_operating_and_retail_pct,
            gp.net_state_profit_margin_pct,
            gp.net_state_profit_usd,
            gp.effective_post_tax_state_take_pct,
            g.mechanic_family,
            g.jackpot_odds_denominator
        FROM game_profitability_economics gp
        LEFT JOIN countries c ON gp.iso2 = c.iso2
        LEFT JOIN operators o ON gp.operator_id = o.operator_id
        LEFT JOIN games g ON gp.game_id = g.game_id
        ORDER BY gp.net_state_profit_usd DESC NULLS LAST, gp.net_state_profit_margin_pct DESC NULLS LAST
    """)

    econ_df = con.execute("SELECT * FROM v_country_economics").df()
    econ_df.to_csv(DATA_CURATED / "country_economics_comparison.csv", index=False)
    game_cov = con.execute("SELECT * FROM v_game_coverage").df()
    game_cov.to_csv(DATA_CURATED / "game_coverage_summary.csv", index=False)
    con.execute("SELECT * FROM v_state_profit_rankings").df().to_csv(DATA_CURATED / "state_profit_rankings.csv", index=False)
    con.execute("SELECT * FROM v_game_profitability_rankings").df().to_csv(DATA_CURATED / "game_profitability_rankings.csv", index=False)

    con.close()
    print(f"DuckDB built successfully at {db_path} ({db_path.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
