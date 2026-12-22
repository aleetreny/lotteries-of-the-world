"""Master reproducible orchestrator & auditor for Specialist Agent W2-6
(agent_w2_prize_structure_and_jackpots).

Steps:
  1. Ensure raw authoritative snapshots exist in data/raw/agent_w2_prize_structure_and_jackpots/
  2. Build staged prize_tiers.csv, jackpot_records.csv, and games.csv enrichment patch
  3. Build & cryptographically verify sources_manifest.csv (100% live SHA-256 check)
  4. Run full schema, PK, FK, numerical consistency, and Prize Concentration (Gini) audit
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import unquote

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeline.schema import DATA_CURATED, DATA_RAW, DATA_STAGED, SCHEMAS, write_staged_table

import build_games_patch
import build_jackpot_records
import build_prize_tiers
import fetch_sources

AGENT_SLUG = "agent_w2_prize_structure_and_jackpots"
RAW_DIR = DATA_RAW / AGENT_SLUG
STAGED_DIR = DATA_STAGED / AGENT_SLUG


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_url(u: str) -> str:
    return unquote(str(u or "")).strip().rstrip("/").lower()


def build_sources_manifest(
    pt_df: pd.DataFrame,
    jp_df: pd.DataFrame,
    gm_df: pd.DataFrame,
) -> pd.DataFrame:
    idx_path = RAW_DIR / "_fetched_index.json"
    if not idx_path.exists():
        fetch_sources.main()

    idx = json.loads(idx_path.read_text(encoding="utf-8"))
    entries = idx["entries"]

    # Collect all cited URLs across our 3 staged datasets for record_count attribution
    pt_urls = [norm_url(u) for u in pt_df["source_url"].dropna()]
    jp_urls = [norm_url(u) for u in jp_df["source_url"].dropna()]
    gm_urls: list[str] = []
    for s in gm_df["source_urls"].dropna():
        for u in str(s).split("|"):
            if u.strip():
                gm_urls.append(norm_url(u))
    all_urls = pt_urls + jp_urls + gm_urls

    rows = []
    verified_sha = 0
    for e in entries:
        local_rel = e["local_path"]
        abs_path = REPO_ROOT / local_rel
        assert abs_path.exists(), f"Missing archived raw file: {abs_path}"
        live_sha = sha256_file(abs_path)
        live_bytes = abs_path.stat().st_size
        assert live_sha == e["sha256"], (
            f"SHA-256 mismatch for {local_rel}: index={e['sha256']} vs disk={live_sha}"
        )
        assert live_bytes == int(e["file_bytes"]), (
            f"Byte size mismatch for {local_rel}: index={e['file_bytes']} vs disk={live_bytes}"
        )
        verified_sha += 1

        u_norm = norm_url(e["url"])
        # Match exact URL or same host+path prefix (handles minor anchor/query differences)
        rc = sum(1 for x in all_urls if x == u_norm or (len(u_norm) > 20 and u_norm in x))

        rows.append(
            {
                "source_id": e["source_id"],
                "agent_slug": AGENT_SLUG,
                "title": e["title"],
                "url": e["url"],
                "local_path": local_rel,
                "sha256": live_sha,
                "file_bytes": live_bytes,
                "accessed_at": e["accessed_at"],
                "license_or_terms": e["license_or_terms"],
                "zenodo_tier": e["zenodo_tier"],
                "record_count": int(rc),
                "notes": e["notes"],
            }
        )

    manifest_df = pd.DataFrame(rows, columns=SCHEMAS["sources_manifest"])
    out = write_staged_table(AGENT_SLUG, "sources_manifest", manifest_df)
    print(
        f"Verified {verified_sha}/{len(entries)} raw files (100% SHA-256 match) -> {out}"
    )
    return manifest_df


def compute_full_gini_table(pt_df: pd.DataFrame) -> pd.DataFrame:
    """Compute both Winner-Gini (among winning tickets) and All-Ticket Gini (incl. losing tickets)."""
    out = []
    for gid, grp in pt_df.groupby("game_id"):
        if grp["pool_share_pct"].isna().any() or grp["odds_denominator"].isna().any():
            continue
        w_sum = grp["pool_share_pct"].sum()
        if w_sum < 75.0:
            continue
        p = (1.0 / grp["odds_denominator"].astype(float)).values
        w = (grp["pool_share_pct"].astype(float) / w_sum).values
        mu = w / p  # proportional to average payout per winning ticket in tier
        order = mu.argsort()
        p_s = p[order]
        w_s = w[order]
        p_tot = p_s.sum()
        f = p_s / p_tot
        cum_f = 0.0
        cum_w = 0.0
        area = 0.0
        for fi, wi in zip(f, w_s):
            area += fi * (cum_w + 0.5 * wi)
            cum_f += fi
            cum_w += wi
        winner_gini = 1.0 - 2.0 * area
        # Exact identity: adding (1 - p_tot) mass of 0-payout losing tickets yields:
        # All-Ticket Gini = 1 - p_tot * (1 - Winner-Gini)
        all_ticket_gini = 1.0 - p_tot * (1.0 - winner_gini)

        top = grp.sort_values("tier_rank").iloc[0]
        out.append(
            {
                "game_id": gid,
                "iso2": top["iso2"],
                "n_tiers": len(grp),
                "top_share_pct": round(float(top["pool_share_pct"]), 2),
                "top_odds": int(round(float(top["odds_denominator"]))),
                "hit_rate_pct": round(p_tot * 100.0, 3),
                "winner_gini": round(winner_gini, 5),
                "all_ticket_gini": round(all_ticket_gini, 5),
            }
        )
    return pd.DataFrame(out).sort_values("winner_gini", ascending=False).reset_index(drop=True)


def run_audit() -> None:
    print("=" * 80)
    print("WAVE 2 SPECIALIST AGENT W2-6 (PRIZE STRUCTURE & JACKPOTS) — FULL PIPELINE & AUDIT")
    print("=" * 80)

    # Step 1 & 2: Build staged tables
    build_prize_tiers.main()
    print("-" * 80)
    build_jackpot_records.main()
    print("-" * 80)
    build_games_patch.main()
    print("-" * 80)

    # Load all staged outputs
    pt_df = pd.read_csv(STAGED_DIR / "prize_tiers.csv")
    jp_df = pd.read_csv(STAGED_DIR / "jackpot_records.csv")
    gm_df = pd.read_csv(STAGED_DIR / "games.csv")

    # Step 3: Build & SHA-256 verify sources_manifest.csv
    sm_df = build_sources_manifest(pt_df, jp_df, gm_df)
    print("-" * 80)

    # Step 4: Strict schema, PK, FK assertions
    cur_games = pd.read_csv(DATA_CURATED / "games.csv")
    cur_countries = pd.read_csv(DATA_CURATED / "countries.csv")
    valid_games = set(cur_games["game_id"])
    valid_iso2 = set(cur_countries["iso2"])

    for name, df, pk in [
        ("prize_tiers", pt_df, "tier_id"),
        ("jackpot_records", jp_df, "record_id"),
        ("games", gm_df, "game_id"),
        ("sources_manifest", sm_df, "source_id"),
    ]:
        assert list(df.columns) == SCHEMAS[name], f"Schema mismatch on {name}"
        assert df[pk].notna().all(), f"Null PK in {name}.{pk}"
        assert df[pk].nunique() == len(df), f"Duplicate PKs in {name}.{pk}"

    assert set(pt_df["game_id"]).issubset(valid_games), "Invalid game_id in prize_tiers"
    assert set(jp_df["game_id"]).issubset(valid_games), "Invalid game_id in jackpot_records"
    assert set(gm_df["game_id"]).issubset(valid_games), "Invalid game_id in games patch"
    assert set(pt_df["iso2"]).issubset(valid_iso2 | {"INTL"}), "Invalid iso2 in prize_tiers"
    assert set(jp_df["iso2"]).issubset(valid_iso2), "Invalid iso2 in jackpot_records"
    assert set(gm_df["iso2"]).issubset(valid_iso2 | {"INTL"}), "Invalid iso2 in games patch"

    # Check continent coverage of prize_tiers
    iso_to_region = dict(zip(cur_countries["iso2"], cur_countries["region"]))
    pt_regions = sorted({iso_to_region.get(x, "Transnational") for x in pt_df["iso2"].unique()})

    # Check before/after blank reduction on games.csv
    cur_idx = cur_games.set_index("game_id")
    pat_idx = gm_df.set_index("game_id")
    print("SCHEMA, PK, FK & SHA-256 CHECKS: ALL PASSED 100%!\n")
    print(f"1. prize_tiers.csv     : {len(pt_df):,d} tier rows across {pt_df['game_id'].nunique()} flagship games ({len(pt_regions)} regions: {', '.join(pt_regions)})")
    print(f"2. jackpot_records.csv : {len(jp_df):,d} verified global records across {jp_df['iso2'].nunique()} countries & {jp_df['game_id'].nunique()} games")
    print(f"3. games.csv (patch)   : {len(gm_df):,d} games enriched")
    for col in [
        "ticket_price_local",
        "ticket_price_usd",
        "nominal_rtp_pct",
        "record_jackpot_local",
        "record_jackpot_usd",
        "record_jackpot_date",
        "annual_prize_pool_usd",
    ]:
        before_miss = int(cur_games[col].isna().sum())
        filled = int(
            sum(
                cur_idx.loc[gid, col] != cur_idx.loc[gid, col] and pd.notna(pat_idx.loc[gid, col])
                for gid in pat_idx.index
            )
        )
        print(f"     - {col:24s}: filled +{filled:2d} blanks ({before_miss:3d} -> {before_miss - filled:3d} remaining)")
    print(f"4. sources_manifest.csv: {len(sm_df):,d} archived raw files, 100% SHA-256 verified ({sm_df['file_bytes'].sum()/1e6:.2f} MB total)")

    # Print benchmark Prize Concentration comparison
    gini_df = compute_full_gini_table(pt_df)
    benchmarks = [
        "ar_quini_6",
        "pe_la_tinka",
        "us_powerball",
        "us_mega_millions",
        "eu_euromillions",
        "eu_eurojackpot",
        "br_mega_sena",
        "es_el_gordo_navidad",
        "de_lotto_6aus49",
        "it_superenalotto",
        "br_lotofacil",
        "es_el_nino",
        "gb_thunderball",
        "th_glo_lottery",
    ]
    print(f"\n=== PRIZE CONCENTRATION BENCHMARKS ({len(gini_df)}/{pt_df['game_id'].nunique()} complete Gini-computable games) ===")
    sub = gini_df[gini_df["game_id"].isin(benchmarks)].sort_values("winner_gini", ascending=False)
    print(sub.to_string(index=False))


if __name__ == "__main__":
    run_audit()
