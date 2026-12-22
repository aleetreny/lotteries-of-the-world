"""Build, validate, and stage all deliverables for Wave 2 Agent W2-8
(`agent_w2_cultural_heritage_monuments`):

1. data/staged/agent_w2_cultural_heritage_monuments/civic_projects_funded.csv
2. data/staged/agent_w2_cultural_heritage_monuments/cultural_traditions_catalog.csv
3. data/staged/agent_w2_cultural_heritage_monuments/archival_media_manifest.csv
4. data/staged/agent_w2_cultural_heritage_monuments/sources_manifest.csv

Strictly respects schema definitions in `pipeline/schema.py` and validates
referential integrity against `data/curated/` (read-only).
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeline.schema import DATA_CURATED, DATA_RAW, build_source_entry, write_staged_table
from civic_projects_data import CIVIC_PROJECTS
from cultural_traditions_data import CULTURAL_TRADITIONS
from curate_archival_media import curate_media

AGENT_SLUG = "agent_w2_cultural_heritage_monuments"
RAW_DIR = DATA_RAW / AGENT_SLUG

ALLOWED_TRADITION_TYPES = {
    "annual_super_draw",
    "dream_numerology",
    "collective_syndication",
    "draw_ceremony_ritual",
    "lucky_store_pilgrimage",
    "number_taboo_superstition",
    "street_vendor_culture",
    "broadcast_culture",
}


def load_curated_lookups() -> tuple[dict[str, str], set[str], set[str]]:
    countries_df = pd.read_csv(DATA_CURATED / "countries.csv")
    iso_to_name = dict(zip(countries_df["iso2"], countries_df["country_name_en"]))

    games_df = pd.read_csv(DATA_CURATED / "games.csv")
    valid_games = set(games_df["game_id"].dropna().astype(str))

    timeline_df = pd.read_csv(DATA_CURATED / "historical_timeline.csv")
    valid_events = set(timeline_df["event_id"].dropna().astype(str))

    return iso_to_name, valid_games, valid_events


def prepare_civic_projects(iso_to_name: dict[str, str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for p in CIVIC_PROJECTS:
        pid = p["project_id"]
        if pid in seen_ids:
            raise ValueError(f"Duplicate project_id: {pid}")
        seen_ids.add(pid)

        iso2 = p["iso2"]
        if iso2 not in iso_to_name:
            raise ValueError(f"Invalid iso2 in civic_projects: {iso2} ({pid})")

        lat = p.get("lat")
        lon = p.get("lon")
        if lat is None or lon is None or not (-90.0 <= float(lat) <= 90.0) or not (-180.0 <= float(lon) <= 180.0):
            raise ValueError(f"Invalid coordinates for {pid}: ({lat}, {lon})")

        if not str(p.get("source_url", "")).startswith("https://"):
            raise ValueError(f"Invalid source_url for {pid}: {p.get('source_url')}")

        rows.append(
            {
                **p,
                "country_name_en": iso_to_name[iso2],
                "lat": round(float(lat), 4),
                "lon": round(float(lon), 4),
            }
        )
    return rows


def prepare_cultural_traditions(
    iso_to_name: dict[str, str], valid_games: set[str]
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for t in CULTURAL_TRADITIONS:
        tid = t["tradition_id"]
        if tid in seen_ids:
            raise ValueError(f"Duplicate tradition_id: {tid}")
        seen_ids.add(tid)

        iso2 = t["iso2"]
        if iso2 not in iso_to_name:
            raise ValueError(f"Invalid iso2 in cultural_traditions: {iso2} ({tid})")

        ttype = t["tradition_type"]
        if ttype not in ALLOWED_TRADITION_TYPES:
            raise ValueError(f"Invalid tradition_type for {tid}: {ttype}")

        gid = t.get("related_game_id", "") or ""
        if gid and gid not in valid_games:
            raise ValueError(f"Invalid related_game_id for {tid}: {gid!r}")

        if not str(t.get("source_url", "")).startswith("https://"):
            raise ValueError(f"Invalid source_url for {tid}: {t.get('source_url')}")

        rows.append(
            {
                **t,
                "country_name_en": iso_to_name[iso2],
                "related_game_id": gid,
            }
        )
    return rows


def validate_archival_media(
    media_rows: list[dict[str, Any]],
    iso_to_name: dict[str, str],
    valid_games: set[str],
    valid_events: set[str],
) -> list[dict[str, Any]]:
    seen_ids: set[str] = set()
    for m in media_rows:
        mid = m["media_id"]
        if mid in seen_ids:
            raise ValueError(f"Duplicate media_id: {mid}")
        seen_ids.add(mid)

        if m["iso2"] not in iso_to_name:
            raise ValueError(f"Invalid iso2 in archival_media: {m['iso2']} ({mid})")

        gid = m.get("game_id", "") or ""
        if gid and gid not in valid_games:
            raise ValueError(f"Invalid game_id in archival_media: {gid!r} ({mid})")

        eid = m.get("event_id", "") or ""
        if eid and eid not in valid_events:
            raise ValueError(f"Invalid event_id in archival_media: {eid!r} ({mid})")

        if not m["image_url"].startswith("https://upload.wikimedia.org/"):
            raise ValueError(f"Invalid image_url for {mid}: {m['image_url']}")
        if not m["thumb_url"].startswith(("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")):
            raise ValueError(f"Invalid thumb_url for {mid}: {m['thumb_url']}")
    return media_rows


def build_sources_manifest(
    n_civic: int, n_traditions: int, n_media: int
) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []

    # Register all raw Wikimedia Commons API files
    commons_dir = RAW_DIR / "commons"
    for p in sorted(commons_dir.glob("*.json")):
        stem = p.stem
        sid = f"{AGENT_SLUG}_commons_{stem}"
        if "parsed" in stem:
            title = f"Wikimedia Commons MediaWiki API Parsed ImageInfo Pool ({stem})"
            rec_cnt = n_media if "candidates" in stem else 0
            notes = "Aggregated live imageinfo & extmetadata from Wikimedia Commons MediaWiki API; strictly filtered to open licenses (Public Domain, CC0, CC BY, CC BY-SA)."
        elif "discovery" in stem:
            title = "Wikimedia Commons Category & Article Discovery Log"
            rec_cnt = 0
            notes = "Live Wikimedia Commons categorymembers, Wikipedia pageimages, and search discovery log."
        else:
            title = f"Wikimedia Commons MediaWiki API Raw ImageInfo Response ({stem})"
            rec_cnt = 0
            notes = "Verbatim MediaWiki API JSON response (prop=imageinfo, iiprop=url|size|mime|extmetadata, iiurlwidth=800)."
        entries.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=title,
                url="https://commons.wikimedia.org/w/api.php",
                local_path=p,
                license_or_terms="Wikimedia Commons Open Licenses (Public Domain / CC0 / CC BY / CC BY-SA)",
                zenodo_tier="open_cc",
                record_count=rec_cnt,
                notes=notes,
            )
        )

    # Register all raw Wikipedia verification & coordinate snapshots
    verify_dir = RAW_DIR / "verification"
    for p in sorted(verify_dir.glob("*.json")):
        stem = p.stem
        sid = f"{AGENT_SLUG}_wiki_{stem}"
        lang_prefix = "en"
        for lp in ("es", "fr", "de", "it", "pt", "nl", "pl", "ja"):
            if f"_{lp}_" in stem or stem.startswith(f"{lp}wiki"):
                lang_prefix = lp
                break
        api_url = f"https://{lang_prefix}.wikipedia.org/w/api.php"
        rec_cnt = 0
        if stem == "wiki_verification_summary":
            rec_cnt = n_civic
        elif stem == "wiki_verification_pass2":
            rec_cnt = n_traditions
        entries.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=f"Wikipedia MediaWiki API Coordinates & Fact Verification Snapshot ({stem})",
                url=api_url,
                local_path=p,
                license_or_terms="CC BY-SA 4.0 (Wikipedia text & Wikidata/Wikipedia coordinates)",
                zenodo_tier="open_cc",
                record_count=rec_cnt,
                notes="Live Wikipedia API snapshot (prop=coordinates|info|extracts) verifying landmark lat/lon coordinates, dates, and funding facts.",
            )
        )

    return entries


def main() -> None:
    iso_to_name, valid_games, valid_events = load_curated_lookups()

    civic_rows = prepare_civic_projects(iso_to_name)
    tradition_rows = prepare_cultural_traditions(iso_to_name, valid_games)
    media_rows = validate_archival_media(curate_media(), iso_to_name, valid_games, valid_events)
    source_rows = build_sources_manifest(len(civic_rows), len(tradition_rows), len(media_rows))

    p_civic = write_staged_table(AGENT_SLUG, "civic_projects_funded", civic_rows)
    p_trad = write_staged_table(AGENT_SLUG, "cultural_traditions_catalog", tradition_rows)
    p_media = write_staged_table(AGENT_SLUG, "archival_media_manifest", media_rows)
    p_src = write_staged_table(AGENT_SLUG, "sources_manifest", source_rows)

    print("=" * 72)
    print("WAVE 2 AGENT W2-8 STAGED OUTPUTS BUILT & VALIDATED")
    print("=" * 72)
    print(f"1. {p_civic}")
    print(f"   Rows: {len(civic_rows)} | Countries: {len({r['iso2'] for r in civic_rows})}")
    print(f"   Categories: {dict(Counter(r['category'] for r in civic_rows))}")
    print(f"   With verified numeric funding: {sum(1 for r in civic_rows if r['funding_amount_local'] is not None)}")
    print()
    print(f"2. {p_trad}")
    print(f"   Rows: {len(tradition_rows)} | Countries: {len({r['iso2'] for r in tradition_rows})}")
    print(f"   Types: {dict(Counter(r['tradition_type'] for r in tradition_rows))}")
    print(f"   Linked to canonical game_id: {sum(1 for r in tradition_rows if r['related_game_id'])}")
    print()
    print(f"3. {p_media}")
    print(f"   Rows: {len(media_rows)} | Countries: {len({r['iso2'] for r in media_rows})}")
    print(f"   Categories: {dict(Counter(r['depicts_category'] for r in media_rows))}")
    print(f"   Licenses: {dict(Counter(r['license_short'] for r in media_rows))}")
    print(f"   Linked to game_id: {sum(1 for r in media_rows if r['game_id'])} | Linked to event_id: {sum(1 for r in media_rows if r['event_id'])}")
    print()
    print(f"4. {p_src}")
    print(f"   Raw archived API snapshots registered with SHA-256: {len(source_rows)}")
    print("=" * 72)


if __name__ == "__main__":
    main()
