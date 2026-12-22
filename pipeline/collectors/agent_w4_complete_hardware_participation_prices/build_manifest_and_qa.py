#!/usr/bin/env python3
"""Build 100% SHA-256 verified sources_manifest.csv and execute exhaustive Wave-4 QA audit
for agent_w4_complete_hardware_participation_prices.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb
import pandas as pd

REPO = Path("/Users/alejandrotreny/Proyectos/lottery")
sys.path.insert(0, str(REPO))
from pipeline.schema import (  # noqa: E402
    DATA_CURATED,
    DATA_RAW,
    DATA_STAGED,
    SCHEMAS,
    build_source_entry,
    sha256_file,
    write_staged_table,
)

AGENT_SLUG = "agent_w4_complete_hardware_participation_prices"
RAW_DIR = DATA_RAW / AGENT_SLUG
STAGED_DIR = DATA_STAGED / AGENT_SLUG


def build_manifest() -> pd.DataFrame:
    entries = [
        build_source_entry(
            source_id="w4_fred_cpiaucns_1913_2026",
            agent_slug=AGENT_SLUG,
            title="BLS / FRED Consumer Price Index for All Urban Consumers (CPIAUCNS, 1913-2026)",
            url="https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS",
            local_path=RAW_DIR / "fred_us_cpi_u_1913_2026.csv",
            license_or_terms="US Government Public Domain (BLS via FRED)",
            zenodo_tier="open_public_domain",
            record_count=len(pd.read_csv(RAW_DIR / "fred_us_cpi_u_1913_2026.csv")),
            notes="Used to compute 2025 real USD ticket prices in Wave-4 ticket_price_history.csv expansion.",
        ),
        build_source_entry(
            source_id="w4_wb_fx_historical",
            agent_slug=AGENT_SLUG,
            title="World Bank Official Exchange Rate (PA.NUS.FCRF, 1960-2025, 46 economies)",
            url="https://api.worldbank.org/v2/country/all/indicator/PA.NUS.FCRF?format=json&date=1960:2025",
            local_path=RAW_DIR / "wb_fx_historical_w4.json",
            license_or_terms="CC-BY-4.0 (World Bank Open Data)",
            zenodo_tier="open_cc",
            record_count=len(json.loads((RAW_DIR / "wb_fx_historical_w4.json").read_text())[1]),
            notes="Used for nominal USD conversion across 38 newly added flagship games in ticket_price_history.csv.",
        ),
        build_source_entry(
            source_id="w4_wb_gdp_pcap_historical",
            agent_slug=AGENT_SLUG,
            title="World Bank GDP per Capita Current USD (NY.GDP.PCAP.CD, 1960-2025, 46 economies)",
            url="https://api.worldbank.org/v2/country/all/indicator/NY.GDP.PCAP.CD?format=json&date=1960:2025",
            local_path=RAW_DIR / "wb_gdp_pcap_historical_w4.json",
            license_or_terms="CC-BY-4.0 (World Bank Open Data)",
            zenodo_tier="open_cc",
            record_count=len(json.loads((RAW_DIR / "wb_gdp_pcap_historical_w4.json").read_text())[1]),
            notes="Used to compute est_wage_minutes_to_buy across all 94 Wave-4 ticket price milestones.",
        ),
        build_source_entry(
            source_id="w4_ca_on_daily_keno_lottonumbers_verify",
            agent_slug=AGENT_SLUG,
            title="Independent Archive Cross-Check — Ontario Daily Keno (ca.lottonumbers.com, 2015-2025, 8,027 draws)",
            url="https://ca.lottonumbers.com/ontario/daily-keno/numbers/2021",
            local_path=RAW_DIR / "ca_ontario_daily_keno_lottonumbers_2015_2025.json",
            license_or_terms="Public factual lottery draw records (independent secondary verification)",
            zenodo_tier="public_facts_only",
            record_count=len(json.loads((RAW_DIR / "ca_ontario_daily_keno_lottonumbers_2015_2025.json").read_text())),
            notes="Verified 4,371/4,376 (99.89%) exact matches in 2020-2025 and independently replicated 2020Q2-2024Q4 anomaly (p=7.37e-52).",
        ),
        build_source_entry(
            source_id="w4_de_spiel77_dielottozahlende_verify",
            agent_slug=AGENT_SLUG,
            title="Independent Archive Cross-Check — Germany Spiel 77 (dielottozahlende.net, 2000-2013)",
            url="https://www.dielottozahlende.net/lotto-6-aus-49/spiel77",
            local_path=RAW_DIR / "de_spiel77_dielottozahlende_2000_2013.json",
            license_or_terms="Public factual lottery draw records (independent secondary verification)",
            zenodo_tier="public_facts_only",
            record_count=len(json.loads((RAW_DIR / "de_spiel77_dielottozahlende_2000_2013.json").read_text())),
            notes="Verified 1,278/1,278 (100.0%, 0 mismatches: 618/618 Wed + 660/660 Sat) against official WestLotto Spiel 77 archive.",
        ),
        build_source_entry(
            source_id="w4_ca_qc_banco_lotoquebec_official_verify",
            agent_slug=AGENT_SLUG,
            title="Official Loto-Québec Historical Archive Cross-Check — Banco (noProduit=204, 10 full years 1994-2018)",
            url="https://loteries.lotoquebec.com/en/lotteries/banco?annee=2010&widget=resultats-anterieurs&noProduit=204",
            local_path=RAW_DIR / "ca_quebec_banco_verified_years.json",
            license_or_terms="Public official Crown corporation draw records",
            zenodo_tier="public_facts_only",
            record_count=len(json.loads((RAW_DIR / "ca_quebec_banco_verified_years.json").read_text())["draws"]),
            notes="Verified 3,653/3,653 (100.0%, 73,060/73,060 balls, 0 mismatches) directly against official loteries.lotoquebec.com.",
        ),
        build_source_entry(
            source_id="w4_ua_keno_lotorezultaty_full_csv",
            agent_slug=AGENT_SLUG,
            title="Independent Ukrainian Archive Full CSV — UNL Keno (lotorezultaty.com.ua, 2001-2026, 9,386 draws w/ drawn order, machine А/Б & ball set 1-4)",
            url="https://lotorezultaty.com.ua/?unl_export=csv&unl_game=keno",
            local_path=RAW_DIR / "ua_keno_lotorezultaty.csv",
            license_or_terms="Public factual lottery draw records (independent Ukrainian UNL archive)",
            zenodo_tier="public_facts_only",
            record_count=9386,
            notes="Verified 9,385/9,386 (99.99%) exact matches vs LotteryExtreme and uncovered Pos 1 Rack-6 (51-60) +9.73σ incomplete-mixing signature (p=1.60e-24).",
        ),
        build_source_entry(
            source_id="w4_anomalies_stats_audit_json",
            agent_slug=AGENT_SLUG,
            title="Wave-4 Forensic Statistical Diagnostics Bundle (4 Wave-3 Anomalies)",
            url="local://data/raw/agent_w4_complete_hardware_participation_prices/wave4_anomalies_stats.json",
            local_path=RAW_DIR / "wave4_anomalies_stats.json",
            license_or_terms="CC-BY-4.0 (Lottery Atlas reproducible statistical output)",
            zenodo_tier="open_cc",
            record_count=4,
            notes="Reproducible exact Joe chi2, changepoint, block, tube, and independence outputs for ca_ontario_daily_keno, de_spiel_77, ca_quebec_banco, ua_keno.",
        ),
        build_source_entry(
            source_id="w4_secondary_verification_logs",
            agent_slug=AGENT_SLUG,
            title="Wave-4 Multi-Source Cross-Verification Summary Logs (Batches 1 & 2)",
            url="local://data/raw/agent_w4_complete_hardware_participation_prices/wave4_secondary_verification_batch2.json",
            local_path=RAW_DIR / "wave4_secondary_verification_batch2.json",
            license_or_terms="CC-BY-4.0 (Lottery Atlas reproducible verification output)",
            zenodo_tier="open_cc",
            record_count=4,
            notes="Aggregated verification match statistics and mechanistic extraction-order / tube dissections across all 4 Wave-4 forensic cases.",
        ),
        build_source_entry(
            source_id="w4_hardware_dispersion_crosscheck",
            agent_slug=AGENT_SLUG,
            title="Wave-4 Expanded 262-Game / 416-Regime Hardware-vs-Uniformity Dispersion Crosscheck",
            url="local://data/raw/agent_w4_complete_hardware_participation_prices/hardware_dispersion_crosscheck_w4.json",
            local_path=RAW_DIR / "hardware_dispersion_crosscheck_w4.json",
            license_or_terms="CC-BY-4.0 (Lottery Atlas reproducible statistical output)",
            zenodo_tier="open_cc",
            record_count=7,
            notes="Maps 416/560 regimes (254 games) and 13/13 global BH-FDR anomalies onto hardware/RNG draw mechanisms.",
        ),
    ]
    df = pd.DataFrame(entries)
    out = write_staged_table(AGENT_SLUG, "sources_manifest", df)
    print(f"Wrote {len(df)} SHA-256 verified manifest rows -> {out}")
    return df


def run_qa(manifest_df: pd.DataFrame) -> None:
    print("\n================ EXHAUSTIVE WAVE-4 QA AUDIT ================")
    con = duckdb.connect(str(REPO / "data/db/lottery_atlas.duckdb"), read_only=True)
    draw_countries = {r[0] for r in con.execute("SELECT DISTINCT iso2 FROM draws").fetchall() if r[0]}
    draw_countries_no_intl = draw_countries - {"INTL"}

    games = pd.read_csv(DATA_CURATED / "games.csv")
    countries = pd.read_csv(DATA_CURATED / "countries.csv")
    valid_gids = set(games["game_id"])
    valid_iso2 = set(countries["iso2"]) | {"INTL"}

    # 1. Hardware QA
    hw_cur = pd.read_csv(DATA_CURATED / "draw_hardware_and_rng.csv")
    hw_w4 = pd.read_csv(STAGED_DIR / "draw_hardware_and_rng.csv")
    assert list(hw_w4.columns) == SCHEMAS["draw_hardware_and_rng"]
    assert hw_w4["hardware_id"].is_unique and hw_w4["game_id"].is_unique
    assert not (set(hw_w4["game_id"]) & set(hw_cur["game_id"])), "HW game_id collision!"
    assert not (set(hw_w4["hardware_id"]) & set(hw_cur["hardware_id"])), "HW hardware_id collision!"
    assert set(hw_w4["game_id"]).issubset(valid_gids), "HW FK violation on game_id!"
    assert set(hw_w4["iso2"]).issubset(valid_iso2), "HW FK violation on iso2!"
    comb_hw_iso2 = set(hw_cur["iso2"]) | set(hw_w4["iso2"])
    miss_hw = draw_countries - comb_hw_iso2
    assert not miss_hw, f"Still missing draw countries in HW: {miss_hw}"
    print(f"[PASS] draw_hardware_and_rng: +{len(hw_w4)} NEW -> {len(hw_cur)+len(hw_w4)} total games, {len(comb_hw_iso2)}/{len(draw_countries)} draw jurisdictions (0 missing, 0 collisions, 100% FK)")

    # 2. Participation QA
    part_cur = pd.read_csv(DATA_CURATED / "participation_and_demographics.csv")
    part_w4 = pd.read_csv(STAGED_DIR / "participation_and_demographics.csv")
    assert list(part_w4.columns) == SCHEMAS["participation_and_demographics"]
    assert part_w4["part_id"].is_unique and part_w4["iso2"].is_unique
    assert set(part_w4["iso2"]).issubset(valid_iso2 - {"INTL"}), "Part FK violation on iso2!"
    # Check enriched existing rows lost ZERO non-null cells!
    cur_idx = part_cur.set_index("part_id")
    for _, r in part_w4.iterrows():
        pid = r["part_id"]
        if pid in cur_idx.index:
            for col in SCHEMAS["participation_and_demographics"]:
                if col == "part_id":
                    continue
                old_v = cur_idx.loc[pid, col]
                if pd.notna(old_v):
                    assert pd.notna(r[col]), f"REGRESSION: dropped non-null {col} on {pid}!"
    comb_part_iso2 = set(part_cur["iso2"]) | set(part_w4["iso2"])
    miss_part = draw_countries_no_intl - comb_part_iso2
    assert not miss_part, f"Still missing draw countries in participation: {miss_part}"
    comb_qp_iso2 = set(part_cur[part_cur["quick_pick_share_pct"].notna()]["iso2"]) | set(part_w4[part_w4["quick_pick_share_pct"].notna()]["iso2"])
    new_part_cnt = len(set(part_w4["part_id"]) - set(part_cur["part_id"]))
    enr_part_cnt = len(set(part_w4["part_id"]) & set(part_cur["part_id"]))
    print(f"[PASS] participation_and_demographics: +{new_part_cnt} NEW countries + {enr_part_cnt} QP enrichments -> {len(comb_part_iso2)}/{len(draw_countries_no_intl)} draw countries (0 missing, 0 cell regressions); Quick-Pick % countries: {len(comb_qp_iso2)} ({sorted(comb_qp_iso2)})")

    # 3. Ticket Price History QA
    tp_cur = pd.read_csv(DATA_CURATED / "ticket_price_history.csv")
    tp_w4 = pd.read_csv(STAGED_DIR / "ticket_price_history.csv")
    assert list(tp_w4.columns) == SCHEMAS["ticket_price_history"]
    assert tp_w4["price_id"].is_unique
    assert not (set(tp_w4["price_id"]) & set(tp_cur["price_id"])), "Price ID collision!"
    assert not (set(tp_w4["game_id"]) & set(tp_cur["game_id"])), "Price game_id collision!"
    assert set(tp_w4["game_id"]).issubset(valid_gids), "Price FK violation on game_id!"
    assert set(tp_w4["iso2"]).issubset(valid_iso2), "Price FK violation on iso2!"
    comb_tp_iso2 = set(tp_cur["iso2"]) | set(tp_w4["iso2"])
    comb_tp_games = set(tp_cur["game_id"]) | set(tp_w4["game_id"])
    miss_tp = draw_countries - comb_tp_iso2
    assert not miss_tp, f"Still missing draw countries in ticket_price_history: {miss_tp}"
    assert tp_w4["ticket_price_usd_nominal"].notna().all(), "Null nominal USD!"
    assert tp_w4["ticket_price_usd_2025_real"].notna().all(), "Null 2025 real USD!"
    assert tp_w4["est_wage_minutes_to_buy"].notna().all(), "Null wage minutes!"
    print(f"[PASS] ticket_price_history: +{len(tp_w4)} milestones (+{tp_w4['game_id'].nunique()} NEW games) -> {len(tp_cur)+len(tp_w4)} rows across {len(comb_tp_games)} games & {len(comb_tp_iso2)}/{len(draw_countries)} draw jurisdictions (0 missing, 0 collisions, 0 null USD/wage-min, 100% FK)")

    # 4. SHA-256 Sources Manifest QA
    assert list(manifest_df.columns) == SCHEMAS["sources_manifest"]
    assert manifest_df["source_id"].is_unique
    for _, r in manifest_df.iterrows():
        lp = REPO / str(r["local_path"])
        assert lp.exists(), f"Missing manifest file: {lp}"
        actual_sha = sha256_file(lp)
        assert actual_sha == r["sha256"], f"SHA-256 mismatch for {lp}"
        assert lp.stat().st_size == int(r["file_bytes"]) and int(r["file_bytes"]) > 0
    print(f"[PASS] sources_manifest: {len(manifest_df)}/{len(manifest_df)} files exist and match exact SHA-256 & byte length")

    # 5. Forensic Report existence check
    rep = REPO / "research/WAVE4_NEW_ANOMALIES_FORENSICS.md"
    assert rep.exists() and rep.stat().st_size > 10000
    print(f"[PASS] research/WAVE4_NEW_ANOMALIES_FORENSICS.md: {rep.stat().st_size:,} bytes")
    print("================ ALL WAVE-4 QA CHECKS PASSED 100% ================")


if __name__ == "__main__":
    m = build_manifest()
    run_qa(m)
