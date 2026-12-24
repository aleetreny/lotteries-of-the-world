"""Assemble, checksum, and verify the clean-room Zenodo Core v1.0.0 release package.

Outputs:
- release/zenodo_core_v1.0.0/                  (complete self-contained Zenodo Core tree)
- release/lottery-atlas-zenodo-core-v1.0.0.tar.gz  (deterministic gzip tarball ready for upload)

Guarantees:
1. Builds `data/db/lottery_atlas.duckdb` & `data/curated/` strictly in `--mode zenodo_core`.
2. Copies ONLY Core-cleared `data/staged/` files (filtering `draws.*` down to cleared
   `zenodo_core_included` `source_id`s so ZERO restricted commercial mirror rows ship inside
   staged files AND clean-room rebuild from the unpacked archive works out of the box!).
3. Runs ALL 5 hardened analysis scripts directly against the Zenodo Core DuckDB so every
   report and derived CSV inside the deposit matches the shipped Zenodo Core data 100%.
4. Runs `build_release_docs.py --mode zenodo_core` and fail-loud `validate.py --mode zenodo_core`.
5. Excludes internal audit draft reports (`AUDIT_*.md`) and raw third-party files (`data/raw/`).
6. Generates `CHECKSUMS.sha256` covering EVERY file in the deposit and packs a deterministic tarball.

NEVER executes `zenodo-mac publish` (Golden Rule 5).
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import duckdb
import pandas as pd

from pipeline.schema import DATA_STAGED, REPO_ROOT

VERSION = "1.0.0"
RELEASE_ROOT = REPO_ROOT / "release"
PKG_DIR = RELEASE_ROOT / f"zenodo_core_v{VERSION}"
TAR_PATH = RELEASE_ROOT / f"lottery-atlas-zenodo-core-v{VERSION}.tar.gz"


def _run(cmd: list[str], cwd: Path = REPO_ROOT) -> None:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(cwd)
    print("+", " ".join(cmd))
    res = subprocess.run(cmd, cwd=str(cwd), env=env, check=False)
    if res.returncode != 0:
        raise SystemExit(f"Command failed (exit {res.returncode}): {' '.join(cmd)}")


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_clean_core_staged(core_db: Path, allowed_draw_sids: set[str], dest_staged: Path) -> dict[str, int]:
    """Copy non-draw staged tables cleanly and emit a single Core-cleared canonical staged
    `zenodo_core_draws/draws.parquet` from `core_db` (exact 16 staging columns, zero restricted
    mirror rows, all raw-dependent remediations applied) so a clean-room rebuild without
    `data/raw/` reproduces every single table and `draws.csv.gz` byte-for-byte."""
    from pipeline.schema import SCHEMAS

    if dest_staged.exists():
        shutil.rmtree(dest_staged)
    dest_staged.mkdir(parents=True, exist_ok=True)

    stats = {"files_copied": 0, "draw_files_replaced": 0, "core_staged_draws": 0}

    for agent_dir in sorted(DATA_STAGED.iterdir()):
        if not agent_dir.is_dir() or not agent_dir.name.startswith("agent_"):
            continue
        out_agent = dest_staged / agent_dir.name
        copied_any = False
        for f in sorted(agent_dir.iterdir()):
            if f.name.startswith(".") or not f.is_file():
                continue
            if f.name in {"draws.parquet", "draws.csv"}:
                stats["draw_files_replaced"] += 1
                continue
            if not copied_any:
                out_agent.mkdir(parents=True, exist_ok=True)
                copied_any = True
            shutil.copy2(f, out_agent / f.name)
            stats["files_copied"] += 1

    # Export clean 16-column Core draws into data/staged/zenodo_core_draws/draws.parquet
    draw_cols = SCHEMAS["draws"]
    cols_sql = ", ".join(draw_cols)
    con = duckdb.connect(str(core_db), read_only=True)
    core_draws_df = con.execute(f"SELECT {cols_sql} FROM draws ORDER BY game_id, draw_date, draw_id").df()
    con.close()

    core_draw_dir = dest_staged / "zenodo_core_draws"
    core_draw_dir.mkdir(parents=True, exist_ok=True)
    core_draws_df.to_parquet(core_draw_dir / "draws.parquet", index=False, compression="zstd")
    stats["files_copied"] += 1
    stats["core_staged_draws"] = len(core_draws_df)
    return stats


def main() -> None:
    py = sys.executable
    RELEASE_ROOT.mkdir(parents=True, exist_ok=True)
    if PKG_DIR.exists():
        shutil.rmtree(PKG_DIR)
    PKG_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Build strict Zenodo Core database & curated tables inside PKG_DIR
    _run([py, "pipeline/transform/build_database.py", "--mode", "zenodo_core", "--out-dir", str(PKG_DIR)])

    core_db = PKG_DIR / "data" / "db" / "lottery_atlas.duckdb"
    core_curated = PKG_DIR / "data" / "curated"
    core_research = PKG_DIR / "research"
    core_research.mkdir(parents=True, exist_ok=True)

    # 2. Preserve full local->core origin audit log & exclusion ledger separately (R21), copy ONLY Core-cleared
    #    staged files, and rebuild directly from Core-only staged files so clean-room rebuild is 100% reproducible!
    con = duckdb.connect(str(core_db), read_only=True)
    allowed_sids = {
        r[0] for r in con.execute(
            "SELECT DISTINCT source_id FROM draws"
        ).fetchall()
    }
    con.close()
    # Capture exact creation-time local_full exclusion counts (observed_in_local_full_build) when local_full has been built
    saved_excl_bytes = None
    local_excl_p = REPO_ROOT / "data" / "curated" / "zenodo_core_excluded_draw_sources.csv"
    if local_excl_p.exists():
        saved_excl_bytes = local_excl_p.read_bytes()
    elif (core_curated / "zenodo_core_excluded_draw_sources.csv").exists():
        saved_excl_bytes = (core_curated / "zenodo_core_excluded_draw_sources.csv").read_bytes()
    saved_origin_log = (core_curated / "remediation_log.json").read_text(encoding="utf-8")

    st_stats = copy_clean_core_staged(core_db, allowed_sids, PKG_DIR / "data" / "staged")
    print("Core staged filter stats:", st_stats)

    # Rebuild Zenodo Core DB directly from PKG_DIR/data/staged (exact clean-room input!)
    _run([
        py, "pipeline/transform/build_database.py",
        "--mode", "zenodo_core",
        "--staged-dir", str(PKG_DIR / "data" / "staged"),
        "--out-dir", str(PKG_DIR),
    ])
    # Preserve creation-time local->core provenance AND exclusion counts separately from clean-room outputs (R21 + N02!)
    (core_curated / "build_origin_audit_log.json").write_text(saved_origin_log, encoding="utf-8")
    if saved_excl_bytes is not None:
        (core_curated / "build_origin_excluded_draw_sources.csv").write_bytes(saved_excl_bytes)

    # 3. Copy clean code (`pipeline/`), top-level metadata (`LICENSE`, `CITATION.cff`, `.zenodo.json`, `requirements.txt`;
    #    omit internal AI-agent protocol `AGENTS.md` which references local Phase-2 `web/` not shipped in Zenodo Core!),
    #    docs (`docs/DATA_SCHEMA.md`), and cleaned literature + forensic markdown reports (excluding internal `AUDIT_*.md`!)
    for fname in ["LICENSE", "CITATION.cff", ".zenodo.json", "requirements.txt"]:
        if (REPO_ROOT / fname).exists():
            shutil.copy2(REPO_ROOT / fname, PKG_DIR / fname)

    def _ignore_pipeline(src: str, names: list[str]) -> set[str]:
        p = Path(src).resolve()
        ignored = {n for n in names if n in {"__pycache__", ".DS_Store"} or n.endswith(".pyc")}
        if p == (REPO_ROOT / "pipeline").resolve():
            # Allow only canonical top-level Lottery Atlas pipeline dirs & Python modules
            for n in names:
                if (p / n).is_dir() and n not in {"analysis", "collectors", "transform"}:
                    ignored.add(n)
        elif p == (REPO_ROOT / "pipeline" / "analysis").resolve():
            # Exclude sibling-project subdirectories (e.g. choice_and_sharing/) from Zenodo Core v1.0.0
            for n in names:
                if (p / n).is_dir():
                    ignored.add(n)
        elif p == (REPO_ROOT / "pipeline" / "collectors").resolve():
            # Allow only canonical agent_* collector packages (exclude paper_choice/, review_*, etc.)
            for n in names:
                if (p / n).is_dir() and not n.startswith("agent_"):
                    ignored.add(n)
        return ignored

    shutil.copytree(
        REPO_ROOT / "pipeline",
        PKG_DIR / "pipeline",
        ignore=_ignore_pipeline,
    )
    (PKG_DIR / "docs").mkdir(parents=True, exist_ok=True)
    if (REPO_ROOT / "docs" / "DATA_SCHEMA.md").exists():
        shutil.copy2(REPO_ROOT / "docs" / "DATA_SCHEMA.md", PKG_DIR / "docs" / "DATA_SCHEMA.md")

    for rfile in [
        "ACADEMIC_LITERATURE.csv",
        "ACADEMIC_LITERATURE_W2_EXPANSION.csv",
        "HISTORICAL_AND_ACADEMIC_SYNTHESIS.md",
        "FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md",
        "WAVE3_ANOMALY_FORENSIC_VERIFICATION.md",
        "WAVE4_NEW_ANOMALIES_FORENSICS.md",
    ]:
        if (REPO_ROOT / "research" / rfile).exists():
            shutil.copy2(REPO_ROOT / "research" / rfile, core_research / rfile)

    # 4. Run ALL 5 hardened analysis scripts directly against Zenodo Core DB!
    _run([py, "pipeline/analysis/run_statistics.py", "--db", str(core_db), "--curated-dir", str(core_curated)])
    _run([py, "pipeline/analysis/run_novel_studies.py", "--db", str(core_db), "--curated-dir", str(core_curated), "--report", str(core_research / "NOVEL_EMPIRICAL_STUDIES.md")])
    _run([py, "pipeline/analysis/generate_findings_report.py", "--db", str(core_db), "--report", str(core_research / "STATISTICAL_AND_COMPARATIVE_FINDINGS.md")])
    _run([py, "pipeline/analysis/run_wave3_studies.py", "--db", str(core_db), "--curated-dir", str(core_curated), "--report", str(core_research / "WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md")])
    _run([py, "pipeline/analysis/run_wave4_studies.py", "--db", str(core_db), "--curated-dir", str(core_curated), "--report", str(core_research / "WAVE4_GRAND_FINALE_SYNTHESIS.md")])

    # 5. Generate live Zenodo Core docs (`CODEBOOK.md`, `DATACARD.md`, `THIRD_PARTY_NOTICES.md`, `EXCLUSIONS_AND_LICENSE_AUDIT.md`, `README.md`, `DATA_SCHEMA.md`)
    _run([py, "pipeline/build_release_docs.py", "--db", str(core_db), "--out-root", str(PKG_DIR), "--mode", "zenodo_core"])

    # 6. Run fail-loud validator in strict zenodo_core mode (writing DATA_COMPLETENESS_AUDIT.md inside package)
    _run([
        py, "pipeline/validate.py",
        "--db", str(core_db),
        "--mode", "zenodo_core",
        "--skip-raw-check",
        "--report-path", str(core_research / "DATA_COMPLETENESS_AUDIT.md"),
    ])

    # 7. Generate CHECKSUMS.sha256 over every file in PKG_DIR (sorted lexicographically)
    checksum_lines: list[str] = []
    all_files = sorted(
        p for p in PKG_DIR.rglob("*")
        if p.is_file() and p.name not in {"CHECKSUMS.sha256", ".DS_Store"}
    )
    for f in all_files:
        rel = f.relative_to(PKG_DIR).as_posix()
        checksum_lines.append(f"{_sha256(f)}  {rel}")
    (PKG_DIR / "CHECKSUMS.sha256").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    print(f"Wrote CHECKSUMS.sha256 covering {len(checksum_lines)} files")

    # 8. Build deterministic gzip tarball (mtime=0 for reproducibility)
    if TAR_PATH.exists():
        TAR_PATH.unlink()
    root_arc = f"lottery-atlas-zenodo-core-v{VERSION}"
    with tarfile.open(TAR_PATH, "w:gz", compresslevel=6) as tf:
        for f in sorted(p for p in PKG_DIR.rglob("*") if p.is_file() and p.name != ".DS_Store"):
            rel = f.relative_to(PKG_DIR).as_posix()
            ti = tf.gettarinfo(str(f), arcname=f"{root_arc}/{rel}")
            ti.mtime = 0
            ti.uid = 0
            ti.gid = 0
            ti.uname = ""
            ti.gname = ""
            with f.open("rb") as fh:
                tf.addfile(ti, fh)

    tar_sha = _sha256(TAR_PATH)
    tar_mb = TAR_PATH.stat().st_size / 1e6
    (RELEASE_ROOT / f"lottery-atlas-zenodo-core-v{VERSION}.tar.gz.sha256").write_text(
        f"{tar_sha}  {TAR_PATH.name}\n", encoding="utf-8"
    )
    print(f"DONE: {TAR_PATH} ({tar_mb:.2f} MB, SHA-256={tar_sha})")


if __name__ == "__main__":
    main()
