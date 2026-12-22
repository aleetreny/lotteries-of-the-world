"""Master runner & self-auditor for agent_w5_rights_and_official_supplements.

Runs Tasks 1–4 in sequence, writes the unified manifest to
data/staged/agent_w5_rights_and_official_supplements/sources_manifest.csv,
and verifies:
  - 100% 1:1 parity between data/raw/agent_w5_rights_and_official_supplements/ and sources_manifest.csv (0 orphans)
  - 100% SHA-256 and byte-size match
  - 0 empty files, 0 HTTP 404 / error / Cloudflare challenge pages
  - 0 absolute home-directory path literals in any file produced by this agent
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, DATA_STAGED, sha256_file, write_staged_table

AGENT_SLUG = "agent_w5_rights_and_official_supplements"
THIS_DIR = Path(__file__).resolve().parent
RAW_DIR = DATA_RAW / AGENT_SLUG
STAGED_DIR = DATA_STAGED / AGENT_SLUG


def _load_and_run(script_name: str) -> list[dict[str, Any]]:
    path = THIS_DIR / script_name
    spec = importlib.util.spec_from_file_location(script_name.replace(".py", ""), path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Failed to load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.run()


def self_audit(manifest_rows: list[dict[str, Any]]) -> None:
    # 1. Exact 1:1 parity between files on disk in RAW_DIR and manifest_rows
    raw_files = sorted(p for p in RAW_DIR.rglob("*") if p.is_file())
    manifest_paths = sorted(REPO_ROOT / r["local_path"] for r in manifest_rows)
    if raw_files != manifest_paths:
        extra_disk = set(raw_files) - set(manifest_paths)
        extra_manifest = set(manifest_paths) - set(raw_files)
        raise AssertionError(
            f"Raw/manifest mismatch! Orphans on disk={extra_disk}, missing on disk={extra_manifest}"
        )

    # 2. Verify SHA-256, non-empty size, no 404/WAF error pages
    for r in manifest_rows:
        p = REPO_ROOT / r["local_path"]
        size = p.stat().st_size
        assert size > 0 and size == r["file_bytes"], f"Size mismatch for {p}"
        assert sha256_file(p) == r["sha256"], f"SHA-256 mismatch for {p}"
        if p.suffix.lower() in {".html", ".htm"}:
            head = p.read_bytes()[:4000].decode("utf-8", errors="ignore").lower()
            assert "just a moment..." not in head, f"Cloudflare challenge page in {p}"
            assert "page not found" not in head, f"404 error page in {p}"

    # 3. Verify zero absolute home-directory literals in our collector scripts, JSONs, and staged CSV
    forbidden_prefix = "/" + "Users" + "/"
    for directory in (THIS_DIR, STAGED_DIR):
        for f in directory.rglob("*"):
            if f.is_file() and f.suffix.lower() in {".py", ".json", ".csv", ".md"}:
                text = f.read_text("utf-8", errors="ignore")
                if forbidden_prefix in text:
                    raise AssertionError(f"Absolute home-dir literal found in {f.relative_to(REPO_ROOT)}")

    print(
        f"[SELF-AUDIT PASS] {len(manifest_rows)} raw files registered, 0 orphans, "
        "100% SHA-256 verified, 0 404/WAF pages, 0 absolute home-dir literals."
    )


def main() -> None:
    all_rows: list[dict[str, Any]] = []
    for script in [
        "01_fetch_open_taxonomy_and_fx.py",
        "02_verify_cn_dlt_500com.py",
        "03_audit_draw_host_rights.py",
        "04_archive_forensic_evidence.py",
    ]:
        print(f"=== Running {script} ===")
        rows = _load_and_run(script)
        print(f"  -> registered {len(rows)} manifest entries")
        all_rows.extend(rows)

    out_csv = write_staged_table(AGENT_SLUG, "sources_manifest", all_rows)
    print(f"Wrote {len(all_rows)} rows to {out_csv.relative_to(REPO_ROOT)}")
    self_audit(all_rows)


if __name__ == "__main__":
    main()
