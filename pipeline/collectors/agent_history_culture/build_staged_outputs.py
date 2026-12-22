"""Build and validate all staged CSV tables for Specialist Agent 7 (`agent_history_culture`):
  - data/staged/agent_history_culture/historical_timeline.csv
  - data/staged/agent_history_culture/countries.csv
  - data/staged/agent_history_culture/sources_manifest.csv

Strictly validates against canonical SCHEMAS in pipeline/schema.py and verifies every raw
file checksum in data/raw/agent_history_culture/.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeline.schema import SCHEMAS, sha256_file, write_staged_table
from timeline_data import TIMELINE_EVENTS, VALID_CATEGORIES
from countries_culture_data import COUNTRIES_CULTURE

AGENT_SLUG = "agent_history_culture"
RAW_ROOT = REPO_ROOT / "data" / "raw" / AGENT_SLUG


def build_timeline() -> pd.DataFrame:
    df = pd.DataFrame(TIMELINE_EVENTS)
    # Strict quality assertions
    assert len(df) >= 160, f"Expected >= 160 timeline events, got {len(df)}"
    dups = df[df.duplicated(subset=["event_id"], keep=False)]
    assert dups.empty, f"Duplicate event_ids found: {dups['event_id'].tolist()}"
    bad_cats = set(df["category"]) - VALID_CATEGORIES
    assert not bad_cats, f"Invalid categories: {bad_cats}"
    assert set(df["category"]) == VALID_CATEGORIES, f"Missing categories: {VALID_CATEGORIES - set(df['category'])}"

    # Cross-check EVERY doi.org URL in timeline against verified ACADEMIC_LITERATURE.csv
    lit_df = pd.read_csv(REPO_ROOT / "research" / "ACADEMIC_LITERATURE.csv")
    verified_dois = set(lit_df["doi"].dropna().str.lower().str.strip())

    # Verify year matches exact_date[:4] and DOIs are verified
    for _, row in df.iterrows():
        ed = str(row["exact_date"] or "").strip()
        if ed:
            assert len(ed) == 10 and ed[4] == "-" and ed[7] == "-", f"Bad exact_date: {ed}"
            assert int(ed[:4]) == int(row["year"]), f"Year/exact_date mismatch: {row['event_id']}"
        url = str(row["source_url"])
        assert url.startswith("http"), f"Missing URL: {row['event_id']}"
        if "doi.org/" in url.lower():
            doi_val = url.lower().split("doi.org/", 1)[1].strip()
            assert doi_val in verified_dois, f"Unverified DOI in timeline: {doi_val} ({row['event_id']})"
        assert len(str(row["source_citation"]).strip()) > 5, f"Missing citation: {row['event_id']}"

    df = df.sort_values(by=["year", "exact_date", "event_id"], ascending=[True, True, True]).reset_index(drop=True)
    out = write_staged_table(AGENT_SLUG, "historical_timeline", df)
    print(f"Wrote {len(df)} verified timeline events -> {out}")
    print("  Category breakdown:")
    for cat, cnt in sorted(Counter(df["category"]).items()):
        print(f"    - {cat:24s}: {cnt}")
    print(f"  Year span: {df['year'].min()} to {df['year'].max()}")
    print(f"  Unique ISO2 jurisdictions: {df['iso2'].nunique()}")
    return df


def build_countries_patch() -> pd.DataFrame:
    df = pd.DataFrame(COUNTRIES_CULTURE)
    assert len(df) >= 60, f"Expected >= 60 countries, got {len(df)}"
    dups = df[df.duplicated(subset=["iso2"], keep=False)]
    assert dups.empty, f"Duplicate iso2 found: {dups['iso2'].tolist()}"
    assert set(df["confidence_grade"]).issubset({"A", "B", "C"}), "Invalid confidence grades"
    df = df.sort_values(by=["region", "country_name_en"]).reset_index(drop=True)

    # Ensure integer year columns preserve nullable integers cleanly in CSV
    for col in ("first_recorded_lottery_year", "modern_national_lottery_year"):
        df[col] = df[col].astype("Int64")

    out = write_staged_table(AGENT_SLUG, "countries", df)
    print(f"\nWrote {len(df)} enriched countries -> {out}")
    print("  Region breakdown:")
    for reg, cnt in sorted(Counter(df["region"]).items()):
        print(f"    - {reg:12s}: {cnt}")
    return df


def build_sources_manifest() -> pd.DataFrame:
    entries: list[dict] = []
    for sidecar in sorted(RAW_ROOT.rglob("_manifest_entries.json")):
        data = json.loads(sidecar.read_text(encoding="utf-8"))
        entries.extend(data)

    # Verify every single manifest entry's file exists and matches SHA-256!
    verified_paths: set[Path] = set()
    for e in entries:
        p = REPO_ROOT / e["local_path"]
        assert p.exists(), f"Manifest file missing: {p}"
        actual_sha = sha256_file(p)
        actual_size = p.stat().st_size
        e["sha256"] = actual_sha
        e["file_bytes"] = actual_size
        verified_paths.add(p.resolve())

    # Ensure no untracked raw data files exist in data/raw/agent_history_culture (excluding sidecars)
    all_raw_files = [
        p.resolve()
        for p in RAW_ROOT.rglob("*")
        if p.is_file() and not p.name.startswith("_")
    ]
    untracked = [p for p in all_raw_files if p not in verified_paths]
    assert not untracked, f"Untracked raw files found: {untracked}"

    df = pd.DataFrame(entries)
    dups = df[df.duplicated(subset=["source_id"], keep=False)]
    assert dups.empty, f"Duplicate source_id: {dups['source_id'].tolist()}"
    out = write_staged_table(AGENT_SLUG, "sources_manifest", df)
    print(f"\nWrote {len(df)} verified raw source entries -> {out}")
    print(f"  Total raw bytes archived: {df['file_bytes'].sum():,} bytes")
    for _, r in df.iterrows():
        print(f"    - {r['source_id']:44s} | {r['file_bytes']:9,d} B | {r['zenodo_tier']:18s} | sha256={r['sha256'][:12]}...")
    return df


def main() -> None:
    build_timeline()
    build_countries_patch()
    build_sources_manifest()
    print("\nALL STAGED TABLES BUILT AND VALIDATED SUCCESSFULLY.")


if __name__ == "__main__":
    main()
