"""Comprehensive integrity, provenance, and Zenodo-readiness validator for Lottery Atlas."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from pipeline.schema import DATA_CURATED, DATA_DB, REPO_ROOT, sha256_file


def main() -> None:
    db_path = DATA_DB / "lottery_atlas.duckdb"
    con = duckdb.connect(str(db_path), read_only=True)

    counts = {}
    for tbl in ["countries", "operators", "operator_financials", "games", "game_rule_regimes", "historical_timeline", "draws", "sources_manifest"]:
        counts[tbl] = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]

    n_draw_games = con.execute("SELECT COUNT(DISTINCT game_id) FROM draws").fetchone()[0]
    n_draw_countries = con.execute("SELECT COUNT(DISTINCT iso2) FROM draws").fetchone()[0]
    min_date, max_date = con.execute("SELECT MIN(draw_date), MAX(draw_date) FROM draws").fetchone()
    unassigned_regimes = con.execute("SELECT COUNT(*) FROM draws WHERE regime_id IS NULL OR regime_id = ''").fetchone()[0]
    orphan_draw_games = con.execute("SELECT COUNT(DISTINCT d.game_id) FROM draws d LEFT JOIN games g ON d.game_id = g.game_id WHERE g.game_id IS NULL").fetchone()[0]
    orphan_iso = con.execute("SELECT COUNT(DISTINCT g.iso2) FROM games g LEFT JOIN countries c ON g.iso2 = c.iso2 WHERE c.iso2 IS NULL").fetchone()[0]

    # Verify raw file SHA-256 integrity
    manifest = con.execute("SELECT * FROM sources_manifest").df()
    files_checked = 0
    sha_ok = 0
    sha_missing = 0
    total_raw_bytes = 0
    for _, row in manifest.iterrows():
        rel = str(row.get("local_path") or "").strip()
        if not rel:
            continue
        p = REPO_ROOT / rel
        files_checked += 1
        if p.exists():
            total_raw_bytes += p.stat().st_size
            actual = sha256_file(p)
            if actual == str(row.get("sha256") or "").strip():
                sha_ok += 1
        else:
            sha_missing += 1

    tier_breakdown = con.execute("""
        SELECT COALESCE(NULLIF(zenodo_tier, ''), 'unspecified') AS tier,
               COUNT(*) AS n_sources,
               COALESCE(SUM(record_count), 0) AS total_records
        FROM sources_manifest
        GROUP BY 1
        ORDER BY n_sources DESC
    """).df()

    top_games = con.execute("""
        SELECT game_id, iso2, game_name, mechanic_family, n_draws, first_draw_date, last_draw_date, n_regimes_covered
        FROM v_game_coverage
        WHERE n_draws > 0
        ORDER BY n_draws DESC
        LIMIT 40
    """).df()

    lines = [
        "# Lottery Atlas — Data Completeness, Integrity & Zenodo Readiness Audit",
        "",
        "## 1. Unified Relational Database Summary (`data/db/lottery_atlas.duckdb`)",
        "",
        "| Table | Rows |",
        "| --- | ---: |",
    ]
    for tbl, cnt in counts.items():
        lines.append(f"| `{tbl}` | {cnt:,} |")

    lines += [
        "",
        "## 2. Draw Archive Coverage & Integrity Checks",
        "",
        f"- **Distinct games with historical draw records:** {n_draw_games}",
        f"- **Distinct jurisdictions (ISO2 + INTL) with historical draw records:** {n_draw_countries}",
        f"- **Chronological draw span:** `{min_date}` to `{max_date}`",
        f"- **Orphan `draws.game_id` not in `games`:** {orphan_draw_games}",
        f"- **Orphan `games.iso2` not in `countries`:** {orphan_iso}",
        f"- **Draws without matched `regime_id`:** {unassigned_regimes:,}",
        f"- **Raw source files verified by SHA-256:** {sha_ok}/{files_checked} matching (missing on disk: {sha_missing}, total raw size: {total_raw_bytes / 1e6:.2f} MB)",
        "",
        "## 3. Zenodo Licensing & Provenance Breakdown",
        "",
        tier_breakdown.to_markdown(index=False) if not tier_breakdown.empty else "_No manifest entries._",
        "",
        "## 4. Top Historical Draw Archives Collected",
        "",
        top_games.to_markdown(index=False) if not top_games.empty else "_No draws ingested yet._",
        "",
    ]

    out_path = REPO_ROOT / "research" / "DATA_COMPLETENESS_AUDIT.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote audit report -> {out_path}")
    print(f"Summary: {counts['draws']:,} draws across {n_draw_games} games ({min_date}..{max_date}), {counts['countries']} countries, {counts['operators']} operators, {counts['games']} games, {counts['historical_timeline']} timeline events.")
    con.close()


if __name__ == "__main__":
    main()
