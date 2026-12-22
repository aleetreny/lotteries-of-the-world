"""Empirical regime profiler for all 141 downloaded Wave-4 US state draw JSONs.

Inspects per-year min/max ball bounds, pick counts (main & bonus), uniqueness,
bonus-vs-main overlap, and Kansas Pick 3 midday/evening divergence date so every
game_rule_regime has exact empirical effective_from / effective_to boundaries.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

RAW_DIR = Path("data/raw/agent_w4_all_50_us_states_complete/us_lc")

NON_DIGITS_FILES = [
    "ar_natural_state_jackpot.json",
    "ar_lotto.json",
    "id_idaho_cash.json",
    "id_weekly_grand.json",
    "id_5_star_draw.json",
    "ks_super_cash.json",
    "me_cash_pop_early_bird.json",
    "ms_match5.json",
    "ms_cash_pop_midday.json",
    "mt_montana_cash.json",
    "mt_big_sky_bonus.json",
    "ne_pick5.json",
    "nh_tristate_megabucks.json",
    "nm_roadrunner_cash.json",
    "nd_2by2.json",
    "ok_cash5.json",
    "ri_wild_money.json",
    "sd_dakota_cash.json",
    "tn_tennessee_cash.json",
    "tn_daily_tennessee_jackpot.json",
    "vt_tristate_gimme5.json",
    "wv_cash25.json",
    "wy_cowboy_draw.json",
    "us_lotto_america.json",
    "us_hot_lotto.json",
    "mi_keno.json",
    "wa_daily_keno.json",
    "wa_cash_pop.json",
    "in_quick_draw_evening.json",
    "in_quick_draw_midday.json",
    "fl_cash_pop_morning.json",
    "nc_cash_pop_morning_buzz.json",
]


def profile_file(p: Path) -> None:
    draws = json.loads(p.read_text(encoding="utf-8"))["draws"]
    if not draws:
        print(f"=== {p.name}: EMPTY ===")
        return
    by_year = defaultdict(list)
    for d in draws:
        by_year[d["draw_date"][:4]].append(d)

    m_lens = Counter(len(d["main"]) for d in draws)
    b_lens = Counter(len(d.get("bonus", [])) for d in draws)
    m_min = min(min(d["main"]) for d in draws)
    m_max = max(max(d["main"]) for d in draws)
    all_b = [x for d in draws for x in d.get("bonus", [])]
    b_span = f"{min(all_b)}..{max(all_b)}" if all_b else "none"
    same_overlap = sum(
        1 for d in draws if d.get("bonus") and any(x in d["main"] for x in d["bonus"])
    )
    dup_main = sum(1 for d in draws if len(set(d["main"])) != len(d["main"]))
    print(
        f"\n=== {p.name} | n={len(draws)} ({draws[0]['draw_date']}..{draws[-1]['draw_date']}) "
        f"| m_len={dict(m_lens)} [{m_min}..{m_max}] dup={dup_main} "
        f"| b_len={dict(b_lens)} [{b_span}] overlap_main={same_overlap} ==="
    )
    # Print per-year summary whenever bounds or lengths vary across years
    year_sigs = []
    for yr in sorted(by_year):
        ds = by_year[yr]
        ml = Counter(len(d["main"]) for d in ds)
        bl = Counter(len(d.get("bonus", [])) for d in ds)
        mmin = min(min(d["main"]) for d in ds)
        mmax = max(max(d["main"]) for d in ds)
        bs = [x for d in ds for x in d.get("bonus", [])]
        bmin, bmax = (min(bs), max(bs)) if bs else (None, None)
        year_sigs.append((yr, len(ds), dict(ml), mmin, mmax, dict(bl), bmin, bmax))
    # Print every year if there is any variation in mmax, mlen, bmax, or blen
    mmaxes = {x[4] for x in year_sigs}
    mlens = {tuple(sorted(x[2].items())) for x in year_sigs}
    bmaxes = {x[7] for x in year_sigs}
    if len(mmaxes) > 1 or len(mlens) > 1 or len(bmaxes) > 1:
        for yr, n, ml, mmin, mmax, bl, bmin, bmax in year_sigs:
            print(f"  {yr}: n={n:4d} m_len={ml} [{mmin:2d}..{mmax:2d}] b_len={bl} [{bmin}..{bmax}]")


def check_all_digits() -> None:
    print("\n=== ALL OTHER (DIGITS/CASHPOP) QUICK AUDIT ===")
    non_set = set(NON_DIGITS_FILES)
    for p in sorted(RAW_DIR.glob("*.json")):
        if p.name in non_set:
            continue
        draws = json.loads(p.read_text(encoding="utf-8"))["draws"]
        ml = Counter(len(d["main"]) for d in draws)
        bl = Counter(len(d.get("bonus", [])) for d in draws)
        mmin = min(min(d["main"]) for d in draws)
        mmax = max(max(d["main"]) for d in draws)
        flag = "  <-- CHECK!" if (len(ml) > 1 or mmax > 15 or mmin < 0 or bl.get(1, 0) > 0) else ""
        print(
            f"  {p.name:32s} | n={len(draws):6d} | {draws[0]['draw_date']}..{draws[-1]['draw_date']} "
            f"| m_len={dict(ml)} [{mmin}..{mmax}] b_len={dict(bl)}{flag}"
        )


def check_ks_pick3() -> None:
    p_mid = RAW_DIR / "ks_pick3_midday.json"
    p_eve = RAW_DIR / "ks_pick3_evening.json"
    if not (p_mid.exists() and p_eve.exists()):
        return
    d_mid = {d["draw_date"]: d["main"] for d in json.loads(p_mid.read_text())["draws"]}
    d_eve = {d["draw_date"]: d["main"] for d in json.loads(p_eve.read_text())["draws"]}
    both = sorted(set(d_mid) & set(d_eve))
    print("\n=== KS PICK 3 MIDDAY vs EVENING COMPARISON BY YEAR ===")
    by_yr = defaultdict(lambda: [0, 0])
    first_diff = None
    last_same_streak = None
    for dt in both:
        same = d_mid[dt] == d_eve[dt]
        by_yr[dt[:4]][0 if same else 1] += 1
        if not same and first_diff is None:
            first_diff = dt
    for yr in sorted(by_yr):
        print(f"  {yr}: identical={by_yr[yr][0]:4d}, different={by_yr[yr][1]:4d}")
    print(f"  First different date: {first_diff}")


def main() -> None:
    for fn in NON_DIGITS_FILES:
        p = RAW_DIR / fn
        if p.exists():
            profile_file(p)
        else:
            print(f"[MISSING] {fn}")
    check_all_digits()
    check_ks_pick3()


if __name__ == "__main__":
    main()
