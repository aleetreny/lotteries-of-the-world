"""Helper shim so 02_parse_and_stage.py can cleanly import 02_metadata.py."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any


def get_games_and_regimes() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    mod_path = Path(__file__).resolve().parent / "02_metadata.py"
    spec = importlib.util.spec_from_file_location("europe_metadata", mod_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build_games(), mod.build_regimes()
