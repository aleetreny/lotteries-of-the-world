"""Reúne los textos en inglés que muestra la web en web/tools/i18n/src.json, para translate.py."""
import json, re, sys
from pathlib import Path
import duckdb
sys.path.insert(0, str(Path(__file__).parent))
from texts import FIELDS, tidy, key
ROOT = Path(__file__).resolve().parents[2]; con = duckdb.connect(str(ROOT / "data/db/lottery_atlas.duckdb"), read_only=True); out = {}; seen = {}
for t, fs in FIELDS.items():
    n = c = 0; seen[t] = {}
    for f in fs:
        for (v,) in con.execute(f"select distinct {f} from {t} where {f} is not null").fetchall():
            v = tidy(v)
            if re.search(r"[A-Za-z]{3}", v): out[key(v)] = v; seen[t][key(v)] = 1; n += 1; c += len(v)
    print(t, n, c)
ORDER = ["countries", "games", "historical_timeline", "famous_cases_dossier", "cultural_traditions_catalog", "archival_media_manifest", "civic_projects_funded", "prize_tiers", "charity_and_postcode_lotteries", "participation_and_demographics", "unclaimed_prizes_and_payout_rules", "game_rule_regimes", "lottery_regulation_and_governance", "draw_hardware_and_rng", "state_fiscal_capture", "game_profitability_economics"]
(ROOT / "web/tools/i18n/order.json").write_text(json.dumps([k for t in ORDER for k in seen[t]]))
(ROOT / "web/tools/i18n/src.json").write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True)); print(len(out), sum(map(len, out.values())))
