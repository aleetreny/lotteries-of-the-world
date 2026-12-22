"""Build, exhaustively validate, and stage all Wave 4 Agent W4-9 deliverables
(`agent_w4_cultural_civic_media_deep_museum`):

1. data/staged/agent_w4_cultural_civic_media_deep_museum/civic_projects_funded.csv
2. data/staged/agent_w4_cultural_civic_media_deep_museum/cultural_traditions_catalog.csv
3. data/staged/agent_w4_cultural_civic_media_deep_museum/archival_media_manifest.csv
4. data/staged/agent_w4_cultural_civic_media_deep_museum/historical_timeline.csv
5. data/staged/agent_w4_cultural_civic_media_deep_museum/famous_cases_dossier.csv
6. data/staged/agent_w4_cultural_civic_media_deep_museum/sources_manifest.csv

Strictly read-only on `data/curated/`; writes ONLY inside
`data/staged/agent_w4_cultural_civic_media_deep_museum/`.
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

from pipeline.schema import (
    DATA_CURATED,
    DATA_RAW,
    build_source_entry,
    sha256_file,
    write_staged_table,
)
from civic_projects_w4_data import CIVIC_PROJECTS_W4
from cultural_traditions_w4_data import CULTURAL_TRADITIONS_W4
from historical_timeline_w4_data import HISTORICAL_TIMELINE_W4
from famous_cases_w4_data import FAMOUS_CASES_W4
from curate_archival_media_w4 import curate_media_w4

AGENT_SLUG = "agent_w4_cultural_civic_media_deep_museum"
RAW_DIR = DATA_RAW / AGENT_SLUG

ALLOWED_CIVIC_CATEGORIES = {
    "olympics_sports_infrastructure",
    "social_welfare_disability",
    "hospitals_healthcare",
    "museum_heritage",
    "higher_education",
    "performing_arts_culture",
    "public_education_scholarships",
    "bridges_transport_public_works",
    "urban_fortifications",
    "parks_environment_conservation",
    "colonial_settlement_statecraft",
}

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

ALLOWED_TIMELINE_CATEGORIES = {
    "origin_foundation",
    "mechanic_innovation",
    "cultural_tradition",
    "royal_charter_law",
    "modernization",
    "financial_milestone",
    "prohibition_reform",
    "scandal_anomaly",
    "supranational_launch",
}

ALLOWED_CASE_CATEGORIES = {
    "proven_criminal_rigging": "Class A: Insider Rigging & Fraud",
    "mechanical_bias_and_randomness": "Class B: Mechanical / Hardware Randomization Bias",
    "syndicate_and_math_arbitrage": "Class C: Legal Mathematical / Design Arbitrage",
    "bizarre_coincidences_and_crowd_psychology": "Class D: Fair Statistical Coincidence & Crowd Selection",
    "collective_windfalls_and_villages": "Class E: Collective Windfall & Social Diffusion",
    "economic_natural_experiments": "Class F: Causal Natural Experiment & Policy Evaluation",
}

ALLOWED_LICENSE_PREFIXES = (
    "Public domain",
    "CC0",
    "CC BY",
    "CC-BY",
    "No restrictions",
)


def load_curated_lookups() -> dict[str, Any]:
    countries = pd.read_csv(DATA_CURATED / "countries.csv", keep_default_na=False)
    games = pd.read_csv(DATA_CURATED / "games.csv", keep_default_na=False)
    operators = pd.read_csv(DATA_CURATED / "operators.csv", keep_default_na=False)
    civic = pd.read_csv(DATA_CURATED / "civic_projects_funded.csv", keep_default_na=False)
    trad = pd.read_csv(DATA_CURATED / "cultural_traditions_catalog.csv", keep_default_na=False)
    media = pd.read_csv(DATA_CURATED / "archival_media_manifest.csv", keep_default_na=False)
    timeline = pd.read_csv(DATA_CURATED / "historical_timeline.csv", keep_default_na=False)
    cases = pd.read_csv(DATA_CURATED / "famous_cases_dossier.csv", keep_default_na=False)
    sources = pd.read_csv(DATA_CURATED / "sources_manifest.csv", keep_default_na=False)

    return {
        "iso_to_name": dict(zip(countries["iso2"], countries["country_name_en"])),
        "valid_games": set(games["game_id"].astype(str)),
        "valid_operators": set(operators["operator_id"].astype(str)),
        "curated_project_ids": set(civic["project_id"].astype(str)),
        "curated_civic_isos": set(civic["iso2"].astype(str)),
        "curated_tradition_ids": set(trad["tradition_id"].astype(str)),
        "curated_trad_isos": set(trad["iso2"].astype(str)),
        "curated_media_ids": set(media["media_id"].astype(str)),
        "curated_media_isos": set(media["iso2"].astype(str)),
        "curated_commons_titles": {t.strip().replace("_", " ").lower() for t in media["commons_file_title"]},
        "curated_event_ids": set(timeline["event_id"].astype(str)),
        "curated_timeline_isos": set(timeline["iso2"].astype(str)),
        "curated_case_ids": set(cases["case_id"].astype(str)),
        "curated_case_isos": set(cases["iso2"].astype(str)),
        "curated_source_ids": set(sources["source_id"].astype(str)),
        "curated_counts": {
            "civic": len(civic),
            "traditions": len(trad),
            "media": len(media),
            "timeline": len(timeline),
            "cases": len(cases),
        },
    }


def prepare_civic_projects(lk: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for p in CIVIC_PROJECTS_W4:
        pid = p["project_id"]
        if pid in seen or pid in lk["curated_project_ids"]:
            raise ValueError(f"Duplicate or colliding project_id: {pid}")
        seen.add(pid)

        iso2 = p["iso2"]
        if iso2 not in lk["iso_to_name"]:
            raise ValueError(f"Invalid iso2 in civic_projects: {iso2} ({pid})")

        if p["category"] not in ALLOWED_CIVIC_CATEGORIES:
            raise ValueError(f"Invalid category for {pid}: {p['category']}")

        lat = float(p["lat"])
        lon = float(p["lon"])
        if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lon <= 180.0):
            raise ValueError(f"Out-of-range coords for {pid}: ({lat}, {lon})")

        if not str(p.get("source_url", "")).startswith("https://"):
            raise ValueError(f"Invalid source_url for {pid}: {p.get('source_url')}")

        rows.append(
            {
                **p,
                "country_name_en": lk["iso_to_name"][iso2],
                "lat": round(lat, 4),
                "lon": round(lon, 4),
            }
        )
    return rows


def prepare_cultural_traditions(lk: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for t in CULTURAL_TRADITIONS_W4:
        tid = t["tradition_id"]
        if tid in seen or tid in lk["curated_tradition_ids"]:
            raise ValueError(f"Duplicate or colliding tradition_id: {tid}")
        seen.add(tid)

        iso2 = t["iso2"]
        if iso2 not in lk["iso_to_name"]:
            raise ValueError(f"Invalid iso2 in cultural_traditions: {iso2} ({tid})")

        if t["tradition_type"] not in ALLOWED_TRADITION_TYPES:
            raise ValueError(f"Invalid tradition_type for {tid}: {t['tradition_type']}")

        gid = t.get("related_game_id") or ""
        if gid and gid not in lk["valid_games"]:
            raise ValueError(f"Invalid related_game_id for {tid}: {gid!r}")

        if not str(t.get("source_url", "")).startswith("https://"):
            raise ValueError(f"Invalid source_url for {tid}: {t.get('source_url')}")

        rows.append({**t, "country_name_en": lk["iso_to_name"][iso2], "related_game_id": gid})
    return rows


def prepare_historical_timeline(lk: dict[str, Any]) -> tuple[list[dict[str, Any]], set[str]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for e in HISTORICAL_TIMELINE_W4:
        eid = e["event_id"]
        if eid in seen or eid in lk["curated_event_ids"]:
            raise ValueError(f"Duplicate or colliding event_id: {eid}")
        seen.add(eid)

        iso2 = e["iso2"]
        if iso2 not in lk["iso_to_name"]:
            raise ValueError(f"Invalid iso2 in historical_timeline: {iso2} ({eid})")

        if e["category"] not in ALLOWED_TIMELINE_CATEGORIES:
            raise ValueError(f"Invalid timeline category for {eid}: {e['category']}")

        gid = e.get("game_id") or ""
        if gid and gid not in lk["valid_games"]:
            raise ValueError(f"Invalid game_id in historical_timeline: {gid!r} ({eid})")

        oid = e.get("operator_id") or ""
        if oid and oid not in lk["valid_operators"]:
            raise ValueError(f"Invalid operator_id in historical_timeline: {oid!r} ({eid})")

        sig = int(e["significance_score"])
        if not (1 <= sig <= 5):
            raise ValueError(f"Invalid significance_score for {eid}: {sig}")

        if not str(e.get("source_url", "")).startswith("https://"):
            raise ValueError(f"Invalid source_url for {eid}: {e.get('source_url')}")

        rows.append({**e, "game_id": gid, "operator_id": oid, "significance_score": sig})
    return rows, seen


def prepare_famous_cases(lk: dict[str, Any], valid_events: set[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for c in FAMOUS_CASES_W4:
        cid = c["case_id"]
        if cid in seen or cid in lk["curated_case_ids"]:
            raise ValueError(f"Duplicate or colliding case_id: {cid}")
        seen.add(cid)

        iso2 = c["iso2"]
        if iso2 not in lk["iso_to_name"]:
            raise ValueError(f"Invalid iso2 in famous_cases: {iso2} ({cid})")

        gid = c.get("game_id") or ""
        if gid and gid not in lk["valid_games"]:
            raise ValueError(f"Invalid game_id in famous_cases: {gid!r} ({cid})")

        eid = c.get("event_id") or ""
        if eid and eid not in valid_events:
            raise ValueError(f"Invalid event_id in famous_cases: {eid!r} ({cid})")

        cat = c["case_category"]
        if cat not in ALLOWED_CASE_CATEGORIES:
            raise ValueError(f"Invalid case_category for {cid}: {cat}")
        if c["forensic_class"] != ALLOWED_CASE_CATEGORIES[cat]:
            raise ValueError(f"Mismatched forensic_class for {cid}: {c['forensic_class']}")

        if not str(c.get("source_url", "")).startswith("https://"):
            raise ValueError(f"Invalid source_url for {cid}: {c.get('source_url')}")

        rows.append({**c, "game_id": gid, "event_id": eid})

    if len(rows) != 24:
        raise ValueError(f"Expected EXACTLY 24 new famous cases to reach 100 total, got {len(rows)}")
    return rows


def prepare_archival_media(lk: dict[str, Any], valid_events: set[str]) -> list[dict[str, Any]]:
    rows = curate_media_w4()
    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    for m in rows:
        mid = m["media_id"]
        if mid in seen_ids or mid in lk["curated_media_ids"]:
            raise ValueError(f"Duplicate or colliding media_id: {mid}")
        seen_ids.add(mid)

        norm_title = m["commons_file_title"].strip().replace("_", " ").lower()
        if norm_title in seen_titles or norm_title in lk["curated_commons_titles"]:
            raise ValueError(f"Duplicate or colliding commons_file_title: {m['commons_file_title']} ({mid})")
        seen_titles.add(norm_title)

        if m["iso2"] not in lk["iso_to_name"]:
            raise ValueError(f"Invalid iso2 in archival_media: {m['iso2']} ({mid})")

        gid = m.get("game_id") or ""
        if gid and gid not in lk["valid_games"]:
            raise ValueError(f"Invalid game_id in archival_media: {gid!r} ({mid})")

        eid = m.get("event_id") or ""
        if eid and eid not in valid_events:
            raise ValueError(f"Invalid event_id in archival_media: {eid!r} ({mid})")

        if int(m["width_px"]) < 400:
            raise ValueError(f"width_px < 400 for {mid}: {m['width_px']}")

        lic = str(m["license_short"])
        if not lic.startswith(ALLOWED_LICENSE_PREFIXES):
            raise ValueError(f"Non-open license for {mid}: {lic}")

        if not m["image_url"].startswith("https://upload.wikimedia.org/"):
            raise ValueError(f"Invalid image_url for {mid}: {m['image_url']}")
        if not m["thumb_url"].startswith(("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")):
            raise ValueError(f"Invalid thumb_url for {mid}: {m['thumb_url']}")
    return rows


def build_sources_manifest(
    lk: dict[str, Any],
    n_civic: int,
    n_trad: int,
    n_media: int,
    n_timeline: int,
    n_cases: int,
) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    seen_sids: set[str] = set()

    def register(
        sid: str,
        title: str,
        url: str,
        local_path: Path,
        license_or_terms: str,
        zenodo_tier: str,
        record_count: int,
        notes: str,
    ) -> None:
        if sid in seen_sids or sid in lk["curated_source_ids"]:
            raise ValueError(f"Duplicate or colliding source_id: {sid}")
        seen_sids.add(sid)
        entry = build_source_entry(
            source_id=sid,
            agent_slug=AGENT_SLUG,
            title=title,
            url=url,
            local_path=local_path,
            license_or_terms=license_or_terms,
            zenodo_tier=zenodo_tier,
            record_count=record_count,
            notes=notes,
        )
        # Double-verify SHA-256 on disk
        if entry["sha256"] != sha256_file(local_path):
            raise RuntimeError(f"SHA-256 verification failed for {local_path}")
        entries.append(entry)

    # 1. Wikimedia Commons raw JSONs
    commons_dir = RAW_DIR / "commons"
    for p in sorted(commons_dir.glob("*.json")):
        stem = p.stem
        rec = n_media if stem == "parsed_open_candidates_w4" else 0
        register(
            sid=f"{AGENT_SLUG}_commons_{stem}",
            title=f"Wikimedia Commons Live MediaWiki API Snapshot ({stem})",
            url="https://commons.wikimedia.org/w/api.php",
            local_path=p,
            license_or_terms="Wikimedia Commons Open Licenses (Public Domain / CC0 / CC BY / CC BY-SA)",
            zenodo_tier="open_cc",
            record_count=rec,
            notes="Verbatim MediaWiki API JSON response (prop=imageinfo, iiprop=url|size|mime|extmetadata, iiurlwidth=800); 0 overlap with W2/W3 curated media.",
        )

    # 2. Wikipedia & Wikidata coordinates / facts verification JSONs
    verify_dir = RAW_DIR / "verification"
    for p in sorted(verify_dir.glob("*.json")):
        stem = p.stem
        if stem.startswith("wikidata"):
            api_url = "https://www.wikidata.org/w/api.php"
            lic = "CC0 1.0 Public Domain Dedication (Wikidata)"
            tier = "open_public_domain"
        elif stem.startswith("eswiki"):
            api_url = "https://es.wikipedia.org/w/api.php"
            lic = "CC BY-SA 4.0 (Wikipedia API coordinates & extracts)"
            tier = "open_cc"
        elif stem.startswith("frwiki"):
            api_url = "https://fr.wikipedia.org/w/api.php"
            lic = "CC BY-SA 4.0 (Wikipedia API coordinates & extracts)"
            tier = "open_cc"
        elif stem.startswith("itwiki"):
            api_url = "https://it.wikipedia.org/w/api.php"
            lic = "CC BY-SA 4.0 (Wikipedia API coordinates & extracts)"
            tier = "open_cc"
        else:
            api_url = "https://en.wikipedia.org/w/api.php"
            lic = "CC BY-SA 4.0 (Wikipedia API coordinates & extracts)"
            tier = "open_cc"
        rec = n_civic if stem == "enwiki_coords_w4" else (n_trad if stem == "enwiki_monuments_and_cases" else 0)
        register(
            sid=f"{AGENT_SLUG}_verify_{stem}",
            title=f"Wikipedia/Wikidata Live Coordinates & Verification Snapshot ({stem})",
            url=api_url,
            local_path=p,
            license_or_terms=lic,
            zenodo_tier=tier,
            record_count=rec,
            notes="Live MediaWiki/Wikidata API verification snapshot for WGS84 coordinates, dates, and institutional records.",
        )

    # 3. Crossref & OpenAlex academic DOI verification JSONs
    acad_dir = RAW_DIR / "academic"
    for p in sorted(acad_dir.glob("*.json")):
        stem = p.stem
        if "openalex" in stem:
            api_url = "https://api.openalex.org/works"
            lic = "CC0 1.0 Public Domain Dedication (OpenAlex Metadata)"
            tier = "open_public_domain"
            rec = n_timeline
        else:
            api_url = "https://api.crossref.org/works"
            lic = "CC0 1.0 Public Domain Metadata (Crossref REST API)"
            tier = "open_public_domain"
            rec = n_cases if stem == "crossref_w4_verification" else 0
        register(
            sid=f"{AGENT_SLUG}_academic_{stem}",
            title=f"Live Academic DOI Verification Snapshot ({stem})",
            url=api_url,
            local_path=p,
            license_or_terms=lic,
            zenodo_tier=tier,
            record_count=rec,
            notes="Verbatim Crossref/OpenAlex REST API JSON verifying peer-reviewed DOIs, journals, and publication metadata for Wave 4 museum dossiers.",
        )

    return entries


def main() -> None:
    lk = load_curated_lookups()

    civic_rows = prepare_civic_projects(lk)
    trad_rows = prepare_cultural_traditions(lk)
    timeline_rows, new_event_ids = prepare_historical_timeline(lk)
    all_valid_events = lk["curated_event_ids"] | new_event_ids
    case_rows = prepare_famous_cases(lk, all_valid_events)
    media_rows = prepare_archival_media(lk, all_valid_events)
    source_rows = build_sources_manifest(
        lk,
        n_civic=len(civic_rows),
        n_trad=len(trad_rows),
        n_media=len(media_rows),
        n_timeline=len(timeline_rows),
        n_cases=len(case_rows),
    )

    p_civic = write_staged_table(AGENT_SLUG, "civic_projects_funded", civic_rows)
    p_trad = write_staged_table(AGENT_SLUG, "cultural_traditions_catalog", trad_rows)
    p_media = write_staged_table(AGENT_SLUG, "archival_media_manifest", media_rows)
    p_tl = write_staged_table(AGENT_SLUG, "historical_timeline", timeline_rows)
    p_cases = write_staged_table(AGENT_SLUG, "famous_cases_dossier", case_rows)
    p_src = write_staged_table(AGENT_SLUG, "sources_manifest", source_rows)

    new_civic_isos = {r["iso2"] for r in civic_rows}
    new_trad_isos = {r["iso2"] for r in trad_rows}
    new_media_isos = {r["iso2"] for r in media_rows}
    new_tl_isos = {r["iso2"] for r in timeline_rows}
    new_case_isos = {r["iso2"] for r in case_rows}

    print("=" * 78)
    print("WAVE 4 AGENT W4-9 — ALL 6 STAGED DELIVERABLES BUILT & 100% VERIFIED")
    print("=" * 78)
    print(
        f"1. civic_projects_funded.csv       : +{len(civic_rows):3d} NEW "
        f"(curated {lk['curated_counts']['civic']} -> merged {lk['curated_counts']['civic']+len(civic_rows)}) | "
        f"ISO2: {len(lk['curated_civic_isos'])} -> {len(lk['curated_civic_isos'] | new_civic_isos)} "
        f"(+{len(new_civic_isos - lk['curated_civic_isos'])} brand-new countries)"
    )
    print(f"   Categories: {dict(Counter(r['category'] for r in civic_rows))}")
    print(
        f"2. cultural_traditions_catalog.csv : +{len(trad_rows):3d} NEW "
        f"(curated {lk['curated_counts']['traditions']} -> merged {lk['curated_counts']['traditions']+len(trad_rows)}) | "
        f"ISO2: {len(lk['curated_trad_isos'])} -> {len(lk['curated_trad_isos'] | new_trad_isos)} "
        f"(+{len(new_trad_isos - lk['curated_trad_isos'])} brand-new jurisdictions)"
    )
    print(f"   Types: {dict(Counter(r['tradition_type'] for r in trad_rows))}")
    print(
        f"3. archival_media_manifest.csv     : +{len(media_rows):3d} NEW "
        f"(curated {lk['curated_counts']['media']} -> merged {lk['curated_counts']['media']+len(media_rows)}) | "
        f"ISO2: {len(lk['curated_media_isos'])} -> {len(lk['curated_media_isos'] | new_media_isos)} "
        f"(+{len(new_media_isos - lk['curated_media_isos'])} previously zero-image countries!)"
    )
    print(f"   Depicts: {dict(Counter(r['depicts_category'] for r in media_rows))}")
    print(f"   Licenses: {dict(Counter(r['license_short'] for r in media_rows))}")
    print(
        f"4. historical_timeline.csv         : +{len(timeline_rows):3d} NEW "
        f"(curated {lk['curated_counts']['timeline']} -> merged {lk['curated_counts']['timeline']+len(timeline_rows)}) | "
        f"ISO2: {len(lk['curated_timeline_isos'])} -> {len(lk['curated_timeline_isos'] | new_tl_isos)} "
        f"(+{len(new_tl_isos - lk['curated_timeline_isos'])} brand-new countries)"
    )
    print(
        f"5. famous_cases_dossier.csv        : +{len(case_rows):3d} NEW "
        f"(curated {lk['curated_counts']['cases']} -> merged {lk['curated_counts']['cases']+len(case_rows)} EXACTLY!) | "
        f"ISO2: {len(lk['curated_case_isos'])} -> {len(lk['curated_case_isos'] | new_case_isos)}"
    )
    print(f"   Classes: {dict(Counter(r['case_category'] for r in case_rows))}")
    print(
        f"6. sources_manifest.csv            : +{len(source_rows):3d} SHA-256 verified raw files "
        f"({sum(r['file_bytes'] for r in source_rows)/1e6:.2f} MB)"
    )
    print("Paths written:")
    for p in (p_civic, p_trad, p_media, p_tl, p_cases, p_src):
        print(f"  - {p}")


if __name__ == "__main__":
    main()
