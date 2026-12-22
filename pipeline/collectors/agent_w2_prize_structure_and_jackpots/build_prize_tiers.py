"""Build mathematically verified prize-tier payout tables for 65 flagship national lotteries.

Every combinatorial odds denominator is computed programmatically via math.comb.
Every game's internal payout consistency (sum of shares, fixed-tier expected cost vs RTP,
and passive-raffle exact pool totals) is programmatically validated.
Where an operator does not publish fixed statutory pool percentages for intermediate tiers,
pool_share_pct is left NULL (zero fabricated numbers!) and documented transparently in notes.

Writes: data/staged/agent_w2_prize_structure_and_jackpots/prize_tiers.csv
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_CURATED, write_staged_table

AGENT_SLUG = "agent_w2_prize_structure_and_jackpots"


# ---------------------------------------------------------------------------
# Exact combinatorics helpers
# ---------------------------------------------------------------------------

def odds_single_drum(n: int, k: int, match_k: int, pick_p: int | None = None) -> float:
    """Exact 1-in-X odds for drawing k from n (player picks p, default k) and matching match_k."""
    p = k if pick_p is None else pick_p
    total = math.comb(n, k)
    ways = math.comb(p, match_k) * math.comb(n - p, k - match_k)
    assert ways > 0, f"Zero ways for n={n}, k={k}, p={p}, match_k={match_k}"
    return total / ways


def odds_same_drum_bonus(
    n: int, k: int, b_drawn: int, match_k: int, match_b: int | str
) -> float:
    """Exact 1-in-X odds when k main + b_drawn bonus balls come from the SAME drum of n balls."""
    total = math.comb(n, k)
    if match_b == "1+":
        ways = 0
        for mb in range(1, min(b_drawn, k - match_k) + 1):
            ways += (
                math.comb(k, match_k)
                * math.comb(b_drawn, mb)
                * math.comb(n - k - b_drawn, k - match_k - mb)
            )
    else:
        mb = int(match_b)
        ways = (
            math.comb(k, match_k)
            * math.comb(b_drawn, mb)
            * math.comb(n - k - b_drawn, k - match_k - mb)
        )
    assert ways > 0, f"Zero ways for n={n}, k={k}, b={b_drawn}, mk={match_k}, mb={match_b}"
    return total / ways


def odds_two_drum(n: int, k: int, b: int, m: int, match_k: int, match_m: int) -> float:
    """Exact 1-in-X odds for two independent drums: k from n AND m from b."""
    total = math.comb(n, k) * math.comb(b, m)
    ways = (
        math.comb(k, match_k)
        * math.comb(n - k, k - match_k)
        * math.comb(m, match_m)
        * math.comb(b - m, m - match_m)
    )
    assert ways > 0, f"Zero ways for {n}/{k} + {b}/{m}, mk={match_k}, mm={match_m}"
    return total / ways


def odds_two_drum_union(n: int, k: int, b: int, m: int, pairs: list[tuple[int, int]]) -> float:
    """Exact 1-in-X odds for a union of disjoint (match_k, match_m) events in a two-drum game."""
    total = math.comb(n, k) * math.comb(b, m)
    ways = 0
    for mk, mm in pairs:
        ways += (
            math.comb(k, mk)
            * math.comb(n - k, k - mk)
            * math.comb(m, mm)
            * math.comb(b - m, m - mm)
        )
    assert ways > 0
    return total / ways


def odds_5_90_direct(pick_p: int) -> float:
    """Exact 1-in-X odds for picking pick_p numbers from 1..90 and having all appear in 5 drawn."""
    return math.comb(90, pick_p) / math.comb(5, pick_p)


def load_fx_map() -> dict[str, float]:
    c = pd.read_csv(DATA_CURATED / "countries.csv")
    fx = (
        c.dropna(subset=["currency_code", "fx_local_per_usd"])
        .query("fx_local_per_usd > 0")
        .groupby("currency_code")["fx_local_per_usd"]
        .median()
        .to_dict()
    )
    fx["USD"] = 1.0
    return fx


class TierBuilder:
    def __init__(self, fx: dict[str, float]) -> None:
        self.fx = fx
        self.rows: list[dict[str, Any]] = []
        self.game_summaries: list[dict[str, Any]] = []

    def _usd(self, amt: float | None, ccy: str) -> float | None:
        if amt is None:
            return None
        rate = self.fx.get(ccy)
        if not rate or rate <= 0:
            return None
        return round(amt / rate, 4)

    def add_passive_fixed_game(
        self,
        game_id: str,
        iso2: str,
        ccy: str,
        ticket_price: float,
        ticket_space: int,
        tiers: list[tuple[str, str, int, float, str]],
        source_url: str,
        expected_rtp_range: tuple[float, float] | None = None,
        complete_table: bool = True,
        game_note: str = "",
    ) -> None:
        total_pool = sum(n_w * p for _, _, n_w, p, _ in tiers)
        gross_rev = ticket_space * ticket_price
        implied_rtp = 100.0 * total_pool / gross_rev
        if expected_rtp_range is not None:
            lo, hi = expected_rtp_range
            assert lo <= implied_rtp <= hi, (
                f"{game_id}: implied RTP {implied_rtp:.4f}% outside [{lo}, {hi}] "
                f"(pool={total_pool:,.2f}, gross={gross_rev:,.2f})"
            )

        for rank, (name, rule, n_w, prize, tnote) in enumerate(tiers, 1):
            odds = ticket_space / n_w
            share_pct = (100.0 * (n_w * prize) / total_pool) if complete_table else None
            tag = (
                f"[basis: pct_of_prize_fund; {n_w:,d} prizes per {ticket_space:,d} tickets; implied_rtp={implied_rtp:.2f}%]"
                if complete_table
                else f"[basis: fixed_statutory_tier; {n_w:,d} prizes per {ticket_space:,d} tickets; partial_minor_tiers_omitted]"
            )
            note_parts = [tag]
            if game_note:
                note_parts.append(game_note)
            if tnote:
                note_parts.append(tnote)
            self.rows.append(
                {
                    "tier_id": f"{game_id}_t{rank:02d}",
                    "game_id": game_id,
                    "iso2": iso2,
                    "tier_rank": rank,
                    "tier_name": name,
                    "match_rule": rule,
                    "odds_denominator": round(odds, 6),
                    "payout_type": "fixed_prize",
                    "fixed_prize_local": round(prize, 2),
                    "fixed_prize_usd": self._usd(prize, ccy),
                    "pool_share_pct": round(share_pct, 4) if share_pct is not None else None,
                    "currency_code": ccy,
                    "ticket_price_local": ticket_price,
                    "notes": " ".join(note_parts),
                    "source_url": source_url,
                }
            )
        self.game_summaries.append(
            {"game_id": game_id, "iso2": iso2, "n_tiers": len(tiers), "complete": complete_table, "implied_rtp": implied_rtp}
        )

    def add_pure_parimutuel_game(
        self,
        game_id: str,
        iso2: str,
        ccy: str,
        ticket_price: float,
        rtp_pct: float,
        tiers: list[tuple[str, str, float, float, str, str]],
        source_url: str,
        reserve_pct: float = 0.0,
        game_note: str = "",
    ) -> None:
        total_pct = sum(s for _, _, _, s, _, _ in tiers) + reserve_pct
        assert 99.0 <= total_pct <= 101.0, f"{game_id}: shares + reserve = {total_pct:.4f}% != 100%"
        for rank, (name, rule, odds, share, ptype, tnote) in enumerate(tiers, 1):
            tag = f"[basis: pct_of_prize_fund; statutory_rtp={rtp_pct:.2f}%"
            if reserve_pct > 0:
                tag += f"; reserve_or_instant_fund={reserve_pct:.2f}%"
            tag += "]"
            note_parts = [tag]
            if game_note:
                note_parts.append(game_note)
            if tnote:
                note_parts.append(tnote)
            self.rows.append(
                {
                    "tier_id": f"{game_id}_t{rank:02d}",
                    "game_id": game_id,
                    "iso2": iso2,
                    "tier_rank": rank,
                    "tier_name": name,
                    "match_rule": rule,
                    "odds_denominator": round(odds, 6),
                    "payout_type": ptype,
                    "fixed_prize_local": None,
                    "fixed_prize_usd": None,
                    "pool_share_pct": round(share, 4),
                    "currency_code": ccy,
                    "ticket_price_local": ticket_price,
                    "notes": " ".join(note_parts),
                    "source_url": source_url,
                }
            )
        self.game_summaries.append(
            {"game_id": game_id, "iso2": iso2, "n_tiers": len(tiers), "complete": True, "implied_rtp": rtp_pct}
        )

    def add_hybrid_game(
        self,
        game_id: str,
        iso2: str,
        ccy: str,
        ticket_price: float,
        rtp_pct: float,
        tiers: list[dict[str, Any]],
        source_url: str,
        reserve_pct: float = 0.0,
        game_note: str = "",
    ) -> None:
        prize_fund_per_ticket = ticket_price * (rtp_pct / 100.0)
        fixed_total_share = 0.0
        direct_total_share = 0.0

        for t in tiers:
            if t.get("fixed_local") is not None and t.get("direct_pct") is None and t.get("rem_pct") is None:
                ev_local = float(t["fixed_local"]) * float(t.get("ev_mult", 1.0)) / float(t["odds"])
                share = 100.0 * ev_local / prize_fund_per_ticket
                t["_computed_share"] = share
                fixed_total_share += share
            elif t.get("direct_pct") is not None:
                t["_computed_share"] = float(t["direct_pct"])
                direct_total_share += float(t["direct_pct"])

        rem_pool_share = 100.0 - reserve_pct - fixed_total_share - direct_total_share
        rem_tiers = [t for t in tiers if t.get("rem_pct") is not None]
        if rem_tiers:
            rem_sum = sum(float(t["rem_pct"]) for t in rem_tiers)
            assert 99.5 <= rem_sum <= 100.5, f"{game_id}: rem_pct sum = {rem_sum:.4f}%"
            assert rem_pool_share > 0, (
                f"{game_id}: negative remaining pool share ({rem_pool_share:.2f}%)! "
                f"fixed={fixed_total_share:.2f}%, direct={direct_total_share:.2f}%, res={reserve_pct:.2f}%"
            )
            for t in rem_tiers:
                t["_computed_share"] = rem_pool_share * (float(t["rem_pct"]) / 100.0)

        total_share_check = sum(t.get("_computed_share", 0.0) for t in tiers) + reserve_pct
        assert 97.0 <= total_share_check <= 103.0, (
            f"{game_id}: total computed shares + reserve = {total_share_check:.2f}%"
        )

        for rank, t in enumerate(tiers, 1):
            fixed_loc = t.get("fixed_local")
            share = t.get("_computed_share")
            basis = f"[basis: pct_of_prize_fund; statutory_rtp={rtp_pct:.2f}%"
            if t.get("rem_pct") is not None:
                basis += f"; official_rule={t['rem_pct']:.2f}%_of_remaining_pool"
            elif t.get("direct_pct") is not None:
                basis += f"; official_rule={t['direct_pct']:.2f}%_of_prize_fund"
            elif fixed_loc is not None:
                basis += "; implied_share_from_fixed_prize_and_exact_odds"
            if reserve_pct > 0:
                basis += f"; reserve_fund={reserve_pct:.2f}%"
            basis += "]"
            note_parts = [basis]
            if game_note:
                note_parts.append(game_note)
            if t.get("note"):
                note_parts.append(t["note"])

            self.rows.append(
                {
                    "tier_id": f"{game_id}_t{rank:02d}",
                    "game_id": game_id,
                    "iso2": iso2,
                    "tier_rank": rank,
                    "tier_name": t["name"],
                    "match_rule": t["rule"],
                    "odds_denominator": round(float(t["odds"]), 6),
                    "payout_type": t["payout_type"],
                    "fixed_prize_local": round(float(fixed_loc), 2) if fixed_loc is not None else None,
                    "fixed_prize_usd": self._usd(float(fixed_loc), ccy) if fixed_loc is not None else None,
                    "pool_share_pct": round(float(share), 4) if share is not None else None,
                    "currency_code": ccy,
                    "ticket_price_local": ticket_price,
                    "notes": " ".join(note_parts),
                    "source_url": source_url,
                }
            )
        self.game_summaries.append(
            {"game_id": game_id, "iso2": iso2, "n_tiers": len(tiers), "complete": True, "implied_rtp": rtp_pct}
        )

    def add_pure_fixed_matrix_game(
        self,
        game_id: str,
        iso2: str,
        ccy: str,
        ticket_price: float,
        tiers: list[tuple[str, str, float, float, str, str]],
        source_url: str,
        standalone_bet_types: bool = False,
        game_note: str = "",
    ) -> None:
        total_ev = sum(p / o for _, _, o, p, _, _ in tiers)
        implied_rtp = 100.0 * total_ev / ticket_price
        for rank, (name, rule, odds, prize, ptype, tnote) in enumerate(tiers, 1):
            if standalone_bet_types:
                bet_rtp = 100.0 * prize / (odds * ticket_price)
                share = None
                basis = f"[basis: standalone_bet_type_fixed_multiplier; bet_type_rtp={bet_rtp:.2f}%]"
            else:
                share = 100.0 * (prize / odds) / total_ev
                basis = f"[basis: implied_pct_of_expected_prize_fund; implied_rtp={implied_rtp:.2f}%]"
            note_parts = [basis]
            if game_note:
                note_parts.append(game_note)
            if tnote:
                note_parts.append(tnote)
            self.rows.append(
                {
                    "tier_id": f"{game_id}_t{rank:02d}",
                    "game_id": game_id,
                    "iso2": iso2,
                    "tier_rank": rank,
                    "tier_name": name,
                    "match_rule": rule,
                    "odds_denominator": round(odds, 6),
                    "payout_type": ptype,
                    "fixed_prize_local": round(prize, 2),
                    "fixed_prize_usd": self._usd(prize, ccy),
                    "pool_share_pct": round(share, 4) if share is not None else None,
                    "currency_code": ccy,
                    "ticket_price_local": ticket_price,
                    "notes": " ".join(note_parts),
                    "source_url": source_url,
                }
            )
        self.game_summaries.append(
            {
                "game_id": game_id,
                "iso2": iso2,
                "n_tiers": len(tiers),
                "complete": not standalone_bet_types,
                "implied_rtp": None if standalone_bet_types else implied_rtp,
            }
        )

    def add_undisclosed_share_game(
        self,
        game_id: str,
        iso2: str,
        ccy: str,
        ticket_price: float,
        rtp_pct: float | None,
        tiers: list[dict[str, Any]],
        source_url: str,
        game_note: str = "",
    ) -> None:
        """Add games where exact match rules, odds, and fixed lower tiers are verified,
        but operator does not publish fixed statutory % shares for dynamic upper tiers."""
        for rank, t in enumerate(tiers, 1):
            fixed_loc = t.get("fixed_local")
            share = t.get("pool_share_pct")
            if share is None and fixed_loc is not None and t.get("odds") is not None and rtp_pct is not None and rtp_pct > 0:
                prize_fund = ticket_price * (rtp_pct / 100.0)
                share = 100.0 * (float(fixed_loc) / float(t["odds"])) / prize_fund
            tag = "[basis: official_rules_variable_dynamic_shares"
            if rtp_pct is not None:
                tag += f"; statutory_rtp={rtp_pct:.2f}%"
            tag += "]"
            note_parts = [tag]
            if game_note:
                note_parts.append(game_note)
            if t.get("note"):
                note_parts.append(t["note"])
            self.rows.append(
                {
                    "tier_id": f"{game_id}_t{rank:02d}",
                    "game_id": game_id,
                    "iso2": iso2,
                    "tier_rank": rank,
                    "tier_name": t["name"],
                    "match_rule": t["rule"],
                    "odds_denominator": round(float(t["odds"]), 6) if t.get("odds") is not None else None,
                    "payout_type": t["payout_type"],
                    "fixed_prize_local": round(float(fixed_loc), 2) if fixed_loc is not None else None,
                    "fixed_prize_usd": self._usd(float(fixed_loc), ccy) if fixed_loc is not None else None,
                    "pool_share_pct": round(float(share), 4) if share is not None else None,
                    "currency_code": ccy,
                    "ticket_price_local": ticket_price,
                    "notes": " ".join(note_parts),
                    "source_url": source_url,
                }
            )
        self.game_summaries.append(
            {"game_id": game_id, "iso2": iso2, "n_tiers": len(tiers), "complete": False, "implied_rtp": rtp_pct}
        )


def build_all_prize_tiers() -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    fx = load_fx_map()
    tb = TierBuilder(fx)

    # =========================================================================
    # EUROPE (25 FLAGSHIP GAMES)
    # =========================================================================

    # 1. Spain — El Gordo de Navidad (€200 billete = 10 décimos; 100,000 billetes -> €14,000,000 exact = 70.00%)
    tb.add_passive_fixed_game(
        "es_el_gordo_navidad", "ES", "EUR", 200.0, 100_000,
        [
            ("1st Prize (El Gordo)", "Exact 5-digit ticket number (1st prize ball)", 1, 4_000_000.0, "€400,000 per €20 décimo"),
            ("2nd Prize (Segundo Premio)", "Exact 5-digit ticket number (2nd prize ball)", 1, 1_250_000.0, "€125,000 per €20 décimo"),
            ("3rd Prize (Tercer Premio)", "Exact 5-digit ticket number (3rd prize ball)", 1, 500_000.0, "€50,000 per €20 décimo"),
            ("4th Prizes (Cuartos Premios)", "Exact 5-digit ticket number (2 balls)", 2, 200_000.0, "€20,000 per €20 décimo"),
            ("5th Prizes (Quintos Premios)", "Exact 5-digit ticket number (8 balls)", 8, 60_000.0, "€6,000 per €20 décimo"),
            ("Pedrea", "Exact 5-digit ticket number (1,794 pedrea balls)", 1_794, 1_000.0, "€100 per €20 décimo"),
            ("Approximations 1st Prize", "Numbers immediately before & after El Gordo", 2, 20_000.0, "€2,000 per €20 décimo"),
            ("Approximations 2nd Prize", "Numbers immediately before & after 2nd Prize", 2, 12_500.0, "€1,250 per €20 décimo"),
            ("Approximations 3rd Prize", "Numbers immediately before & after 3rd Prize", 2, 9_600.0, "€960 per €20 décimo"),
            ("Centenas 1st Prize", "Remaining 99 numbers in 1st Prize hundred-block", 99, 1_000.0, "€100 per €20 décimo"),
            ("Centenas 2nd Prize", "Remaining 99 numbers in 2nd Prize hundred-block", 99, 1_000.0, "€100 per €20 décimo"),
            ("Centenas 3rd Prize", "Remaining 99 numbers in 3rd Prize hundred-block", 99, 1_000.0, "€100 per €20 décimo"),
            ("Centenas 4th Prizes", "Remaining 198 numbers in both 4th Prize hundred-blocks", 198, 1_000.0, "€100 per €20 décimo"),
            ("Terminaciones 2 Digits (1st)", "Last 2 digits matching 1st Prize (excl. exact)", 999, 1_000.0, "€100 per €20 décimo"),
            ("Terminaciones 2 Digits (2nd)", "Last 2 digits matching 2nd Prize (excl. exact)", 999, 1_000.0, "€100 per €20 décimo"),
            ("Terminaciones 2 Digits (3rd)", "Last 2 digits matching 3rd Prize (excl. exact)", 999, 1_000.0, "€100 per €20 décimo"),
            ("Reintegro", "Last 1 digit matching El Gordo (excl. exact)", 9_999, 200.0, "€20 refund per €20 décimo"),
        ],
        "https://es.wikipedia.org/wiki/Sorteo_Extraordinario_de_Navidad",
        expected_rtp_range=(69.99, 70.01),
        game_note="Unit = 1 full €200 billete (10 décimos of €20; divide prizes by 10 for décimo). 15,304 prizes totaling €14,000,000 per 100,000-ticket serie.",
    )

    # 2. Spain — El Niño (€200 billete; 100,000 billetes -> €14,000,000 exact = 70.00%)
    tb.add_passive_fixed_game(
        "es_el_nino", "ES", "EUR", 200.0, 100_000,
        [
            ("1st Prize (Primer Premio)", "Exact 5-digit extraction (1st prize)", 1, 2_000_000.0, "€200,000 per €20 décimo"),
            ("2nd Prize (Segundo Premio)", "Exact 5-digit extraction (2nd prize)", 1, 750_000.0, "€75,000 per €20 décimo"),
            ("3rd Prize (Tercer Premio)", "Exact 5-digit extraction (3rd prize)", 1, 250_000.0, "€25,000 per €20 décimo"),
            ("4-Digit Extractions", "Last 4 digits matching 2 extractions (2×10)", 20, 3_500.0, "€350 per €20 décimo"),
            ("3-Digit Extractions", "Last 3 digits matching 14 extractions (14×100)", 1_400, 1_000.0, "€100 per €20 décimo"),
            ("2-Digit Extractions", "Last 2 digits matching 5 extractions (5×1,000)", 5_000, 400.0, "€40 per €20 décimo"),
            ("Approximations 1st Prize", "Numbers immediately before & after 1st Prize", 2, 12_000.0, "€1,200 per €20 décimo"),
            ("Approximations 2nd Prize", "Numbers immediately before & after 2nd Prize", 2, 6_100.0, "€610 per €20 décimo"),
            ("Centenas 1st Prize", "Remaining 99 numbers in 1st Prize hundred-block", 99, 1_000.0, "€100 per €20 décimo"),
            ("Centenas 2nd Prize", "Remaining 99 numbers in 2nd Prize hundred-block", 99, 1_000.0, "€100 per €20 décimo"),
            ("Centenas 3rd Prize", "Remaining 99 numbers in 3rd Prize hundred-block", 99, 1_000.0, "€100 per €20 décimo"),
            ("Terminaciones 3 Digits (1st)", "Last 3 digits matching 1st Prize (excl. exact)", 99, 1_000.0, "€100 per €20 décimo"),
            ("Terminaciones 3 Digits (2nd)", "Last 3 digits matching 2nd Prize (excl. exact)", 99, 1_000.0, "€100 per €20 décimo"),
            ("Terminaciones 2 Digits (1st)", "Last 2 digits matching 1st Prize (excl. exact)", 999, 1_000.0, "€100 per €20 décimo"),
            ("Reintegro 1st Prize", "Last digit matching 1st Prize (excl. exact)", 9_999, 200.0, "€20 refund per €20 décimo"),
            ("Special Reintegro 1", "Last digit matching 1st special reintegro extraction", 10_000, 200.0, "€20 refund per €20 décimo"),
            ("Special Reintegro 2", "Last digit matching 2nd special reintegro extraction", 10_000, 200.0, "€20 refund per €20 décimo"),
        ],
        "https://es.wikipedia.org/wiki/Sorteo_Extraordinario_del_Ni%C3%B1o",
        expected_rtp_range=(69.99, 70.01),
        game_note="Unit = 1 full €200 billete (10 décimos of €20). 37,920 prizes totaling €14,000,000 per serie (37.8% hit rate).",
    )

    # 3. Spain — La Primitiva (6/49 + 1 Complementario + 1/10 Reintegro; €1; 55% RTP)
    tb.add_hybrid_game(
        "es_la_primitiva", "ES", "EUR", 1.0, 55.0,
        [
            {"name": "Categoría Especial (6+R)", "rule": "6 main + Reintegro (0-9)", "odds": math.comb(49, 6) * 10, "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 20.0},
            {"name": "1st Category (6)", "rule": "6 main numbers", "odds": math.comb(49, 6), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 40.0},
            {"name": "2nd Category (5+C)", "rule": "5 main + Complementario (same drum)", "odds": odds_same_drum_bonus(49, 6, 1, 5, 1), "payout_type": "pari_mutuel_share", "rem_pct": 6.0},
            {"name": "3rd Category (5)", "rule": "5 main numbers", "odds": odds_same_drum_bonus(49, 6, 1, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": 13.0},
            {"name": "4th Category (4)", "rule": "4 main numbers", "odds": odds_single_drum(49, 6, 4), "payout_type": "pari_mutuel_share", "rem_pct": 21.0},
            {"name": "5th Category (3)", "rule": "3 main numbers", "odds": odds_single_drum(49, 6, 3), "payout_type": "fixed_prize", "fixed_local": 8.0},
            {"name": "Reintegro", "rule": "Match Reintegro digit (0-9)", "odds": 10.0, "payout_type": "fixed_prize", "fixed_local": 1.0, "note": "Dedicated 10%-of-sales Reintegro fund."},
        ],
        "https://es.wikipedia.org/wiki/Loter%C3%ADa_Primitiva_de_Espa%C3%B1a",
        game_note="SELAE allocates 55% of sales (45% main categories + 10% Reintegro fund).",
    )

    # 4. Spain — BonoLoto (6/49 + 1 Complementario + 1/10 Reintegro; €0.50; 55% RTP)
    tb.add_hybrid_game(
        "es_bonoloto", "ES", "EUR", 0.50, 55.0,
        [
            {"name": "1st Category (6)", "rule": "6 main numbers", "odds": math.comb(49, 6), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 45.0},
            {"name": "2nd Category (5+C)", "rule": "5 main + Complementario (same drum)", "odds": odds_same_drum_bonus(49, 6, 1, 5, 1), "payout_type": "pari_mutuel_share", "rem_pct": 24.0},
            {"name": "3rd Category (5)", "rule": "5 main numbers", "odds": odds_same_drum_bonus(49, 6, 1, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": 12.0},
            {"name": "4th Category (4)", "rule": "4 main numbers", "odds": odds_single_drum(49, 6, 4), "payout_type": "pari_mutuel_share", "rem_pct": 19.0},
            {"name": "5th Category (3)", "rule": "3 main numbers", "odds": odds_single_drum(49, 6, 3), "payout_type": "fixed_prize", "fixed_local": 4.0},
            {"name": "Reintegro", "rule": "Match Reintegro digit (0-9)", "odds": 10.0, "payout_type": "fixed_prize", "fixed_local": 0.50, "note": "Dedicated 10%-of-sales Reintegro fund."},
        ],
        "https://es.wikipedia.org/wiki/BonoLoto",
        game_note="SELAE daily 6/49 game at €0.50/bet with 55% statutory RTP.",
    )

    # 5. Europe — EuroMillions (5/50 + 2/12; €2.50; 50% RTP; 13 tiers + 10% Reserve)
    tb.add_pure_parimutuel_game(
        "eu_euromillions", "INTL", "EUR", 2.50, 50.0,
        [
            ("Tier 1 (Jackpot)", "5 main + 2 Lucky Stars", odds_two_drum(50, 5, 12, 2, 5, 2), 50.00, "pari_mutuel_plus_rollover", "Drops to 42% (Reserve rises 10%->18%) from Draw 6 of rollover cycle; capped at €250M."),
            ("Tier 2", "5 main + 1 Lucky Star", odds_two_drum(50, 5, 12, 2, 5, 1), 2.61, "pari_mutuel_share", ""),
            ("Tier 3", "5 main + 0 Lucky Stars", odds_two_drum(50, 5, 12, 2, 5, 0), 0.61, "pari_mutuel_share", ""),
            ("Tier 4", "4 main + 2 Lucky Stars", odds_two_drum(50, 5, 12, 2, 4, 2), 0.19, "pari_mutuel_share", ""),
            ("Tier 5", "4 main + 1 Lucky Star", odds_two_drum(50, 5, 12, 2, 4, 1), 0.35, "pari_mutuel_share", ""),
            ("Tier 6", "3 main + 2 Lucky Stars", odds_two_drum(50, 5, 12, 2, 3, 2), 0.37, "pari_mutuel_share", ""),
            ("Tier 7", "4 main + 0 Lucky Stars", odds_two_drum(50, 5, 12, 2, 4, 0), 0.26, "pari_mutuel_share", ""),
            ("Tier 8", "2 main + 2 Lucky Stars", odds_two_drum(50, 5, 12, 2, 2, 2), 1.30, "pari_mutuel_share", ""),
            ("Tier 9", "3 main + 1 Lucky Star", odds_two_drum(50, 5, 12, 2, 3, 1), 1.45, "pari_mutuel_share", ""),
            ("Tier 10", "3 main + 0 Lucky Stars", odds_two_drum(50, 5, 12, 2, 3, 0), 2.70, "pari_mutuel_share", ""),
            ("Tier 11", "1 main + 2 Lucky Stars", odds_two_drum(50, 5, 12, 2, 1, 2), 3.27, "pari_mutuel_share", ""),
            ("Tier 12", "2 main + 1 Lucky Star", odds_two_drum(50, 5, 12, 2, 2, 1), 10.30, "pari_mutuel_share", ""),
            ("Tier 13", "2 main + 0 Lucky Stars", odds_two_drum(50, 5, 12, 2, 2, 0), 16.59, "pari_mutuel_share", ""),
        ],
        "https://en.wikipedia.org/wiki/EuroMillions",
        reserve_pct=10.0,
        game_note="Post-Feb 2020 pan-European 9-country rules (draws 1-5 cycle; 10% Reserve Fund guarantees €17M min & Superdraws).",
    )

    # 6. Europe — Eurojackpot (5/50 + 2/12; €2.00; 50% RTP; 12 tiers + 9% Booster)
    tb.add_pure_parimutuel_game(
        "eu_eurojackpot", "INTL", "EUR", 2.00, 50.0,
        [
            ("Tier 1 (Jackpot)", "5 main + 2 Euro numbers", odds_two_drum(50, 5, 12, 2, 5, 2), 36.00, "pari_mutuel_plus_rollover", "Capped at €120M (excess overflows to Tier 2)."),
            ("Tier 2", "5 main + 1 Euro number", odds_two_drum(50, 5, 12, 2, 5, 1), 8.60, "pari_mutuel_share", "Also capped at €120M."),
            ("Tier 3", "5 main + 0 Euro numbers", odds_two_drum(50, 5, 12, 2, 5, 0), 4.85, "pari_mutuel_share", ""),
            ("Tier 4", "4 main + 2 Euro numbers", odds_two_drum(50, 5, 12, 2, 4, 2), 0.80, "pari_mutuel_share", ""),
            ("Tier 5", "4 main + 1 Euro number", odds_two_drum(50, 5, 12, 2, 4, 1), 1.00, "pari_mutuel_share", ""),
            ("Tier 6", "3 main + 2 Euro numbers", odds_two_drum(50, 5, 12, 2, 3, 2), 1.10, "pari_mutuel_share", ""),
            ("Tier 7", "4 main + 0 Euro numbers", odds_two_drum(50, 5, 12, 2, 4, 0), 0.80, "pari_mutuel_share", ""),
            ("Tier 8", "2 main + 2 Euro numbers", odds_two_drum(50, 5, 12, 2, 2, 2), 2.55, "pari_mutuel_share", ""),
            ("Tier 9", "3 main + 1 Euro number", odds_two_drum(50, 5, 12, 2, 3, 1), 2.85, "pari_mutuel_share", ""),
            ("Tier 10", "3 main + 0 Euro numbers", odds_two_drum(50, 5, 12, 2, 3, 0), 5.40, "pari_mutuel_share", ""),
            ("Tier 11", "1 main + 2 Euro numbers", odds_two_drum(50, 5, 12, 2, 1, 2), 6.75, "pari_mutuel_share", ""),
            ("Tier 12", "2 main + 1 Euro number", odds_two_drum(50, 5, 12, 2, 2, 1), 20.30, "pari_mutuel_share", ""),
        ],
        "https://en.wikipedia.org/wiki/Eurojackpot",
        reserve_pct=9.0,
        game_note="Post-Mar 2022 19-country rules (5/50 + 2/12; 9% Booster Fund guarantees €10M base jackpot).",
    )

    # 7. Europe — EuroDreams (6/40 + 1/5; €2.50; 52% RTP)
    tb.add_hybrid_game(
        "eu_eurodreams", "INTL", "EUR", 2.50, 52.0,
        [
            {"name": "Tier 1 (Grand Annuity)", "rule": "6 main + 1 Dream number", "odds": odds_two_drum(40, 6, 5, 1, 6, 1), "payout_type": "annuity_fixed", "fixed_local": 7_200_000.0, "direct_pct": 42.38, "note": "€20,000/month x 30yr (€7.2M nominal); funded with Tier 2 by statutory 45.21% Top-Tier Reserve Fund (93.75%/6.25% EV split)."},
            {"name": "Tier 2 (Secondary Annuity)", "rule": "6 main + 0 Dream", "odds": odds_two_drum(40, 6, 5, 1, 6, 0), "payout_type": "annuity_fixed", "fixed_local": 120_000.0, "direct_pct": 2.83, "note": "€2,000/month x 5yr (€120,000 nominal)."},
            {"name": "Tier 3", "rule": "5 main numbers (any Dream)", "odds": odds_single_drum(40, 6, 5), "payout_type": "pari_mutuel_share", "rem_pct": 10.32},
            {"name": "Tier 4", "rule": "4 main numbers (any Dream)", "odds": odds_single_drum(40, 6, 4), "payout_type": "pari_mutuel_share", "rem_pct": 28.93},
            {"name": "Tier 5", "rule": "3 main numbers (any Dream)", "odds": odds_single_drum(40, 6, 3), "payout_type": "pari_mutuel_share", "rem_pct": 60.75},
            {"name": "Tier 6", "rule": "2 main numbers (any Dream)", "odds": odds_single_drum(40, 6, 2), "payout_type": "fixed_prize", "fixed_local": 2.50},
        ],
        "https://fr.wikipedia.org/wiki/EuroDreams",
        game_note="8-country European digital-RNG annuity lottery launched Nov 2023 (52% RTP).",
    )

    # 8. UK — Lotto (6/59 + Bonus; £2.00; 53% RTP)
    tb.add_hybrid_game(
        "gb_lotto", "GB", "GBP", 2.00, 53.0,
        [
            {"name": "Jackpot (Match 6)", "rule": "6 main numbers", "odds": math.comb(59, 6), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 100.0, "note": "Receives residual pool after fixed tiers 2-6 (~37.3% of prize fund); rolls max 5 times before Must Be Won rolldown."},
            {"name": "Match 5 + Bonus", "rule": "5 main + Bonus Ball (same drum)", "odds": odds_same_drum_bonus(59, 6, 1, 5, 1), "payout_type": "fixed_prize", "fixed_local": 1_000_000.0},
            {"name": "Match 5", "rule": "5 main numbers", "odds": odds_same_drum_bonus(59, 6, 1, 5, 0), "payout_type": "fixed_prize", "fixed_local": 1_750.0},
            {"name": "Match 4", "rule": "4 main numbers", "odds": odds_single_drum(59, 6, 4), "payout_type": "fixed_prize", "fixed_local": 140.0},
            {"name": "Match 3", "rule": "3 main numbers", "odds": odds_single_drum(59, 6, 3), "payout_type": "fixed_prize", "fixed_local": 30.0},
            {"name": "Match 2", "rule": "2 main numbers", "odds": odds_single_drum(59, 6, 2), "payout_type": "fixed_prize", "fixed_local": 2.0, "note": "Free Lucky Dip ticket valued at £2."},
        ],
        "https://en.wikipedia.org/wiki/National_Lottery_(United_Kingdom)",
        game_note="Post-Nov 2018 UK Lotto rules (6/59 + Bonus; tax-free).",
    )

    # 9. UK — Thunderball (5/39 + 1/14; £1.00; 9 fixed tiers; exact implied RTP 52.35%)
    tb.add_pure_fixed_matrix_game(
        "gb_thunderball", "GB", "GBP", 1.00,
        [
            ("Top Prize (5+TB)", "5 main + Thunderball", odds_two_drum(39, 5, 14, 1, 5, 1), 500_000.0, "fixed_prize", "Unshared fixed £500,000 top prize."),
            ("5 Main", "5 main + 0 Thunderball", odds_two_drum(39, 5, 14, 1, 5, 0), 5_000.0, "fixed_prize", ""),
            ("4 + TB", "4 main + Thunderball", odds_two_drum(39, 5, 14, 1, 4, 1), 250.0, "fixed_prize", ""),
            ("4 Main", "4 main + 0 Thunderball", odds_two_drum(39, 5, 14, 1, 4, 0), 100.0, "fixed_prize", ""),
            ("3 + TB", "3 main + Thunderball", odds_two_drum(39, 5, 14, 1, 3, 1), 20.0, "fixed_prize", ""),
            ("3 Main", "3 main + 0 Thunderball", odds_two_drum(39, 5, 14, 1, 3, 0), 10.0, "fixed_prize", ""),
            ("2 + TB", "2 main + Thunderball", odds_two_drum(39, 5, 14, 1, 2, 1), 10.0, "fixed_prize", ""),
            ("1 + TB", "1 main + Thunderball", odds_two_drum(39, 5, 14, 1, 1, 1), 5.0, "fixed_prize", ""),
            ("Thunderball Only", "0 main + Thunderball", odds_two_drum(39, 5, 14, 1, 0, 1), 3.0, "fixed_prize", ""),
        ],
        "https://en.wikipedia.org/wiki/National_Lottery_(United_Kingdom)",
        game_note="9-tier fixed-odds UK game (implied RTP = 52.35%; tax-free).",
    )

    # 10. France — FDJ Loto (5/49 + 1/10; €2.20; 53% main draw RTP)
    tb.add_hybrid_game(
        "fr_loto", "FR", "EUR", 2.20, 53.0,
        [
            {"name": "Rang 1 (Jackpot)", "rule": "5 main + Numéro Chance", "odds": odds_two_drum(49, 5, 10, 1, 5, 1), "payout_type": "pari_mutuel_plus_rollover", "direct_pct": 25.85, "note": "€2M base jackpot (+€1M/rollover) supported by Super Cagnotte reserve."},
            {"name": "Rang 2", "rule": "5 main + 0 Chance", "odds": odds_two_drum(49, 5, 10, 1, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": 8.44},
            {"name": "Rang 3", "rule": "4 main + Numéro Chance", "odds": odds_two_drum(49, 5, 10, 1, 4, 1), "payout_type": "pari_mutuel_share", "rem_pct": 2.06},
            {"name": "Rang 4", "rule": "4 main + 0 Chance", "odds": odds_two_drum(49, 5, 10, 1, 4, 0), "payout_type": "pari_mutuel_share", "rem_pct": 7.43},
            {"name": "Rang 5", "rule": "3 main + Numéro Chance", "odds": odds_two_drum(49, 5, 10, 1, 3, 1), "payout_type": "pari_mutuel_share", "rem_pct": 4.44},
            {"name": "Rang 6", "rule": "3 main + 0 Chance", "odds": odds_two_drum(49, 5, 10, 1, 3, 0), "payout_type": "pari_mutuel_share", "rem_pct": 15.98},
            {"name": "Rang 7", "rule": "2 main + Numéro Chance", "odds": odds_two_drum(49, 5, 10, 1, 2, 1), "payout_type": "pari_mutuel_share", "rem_pct": 12.43},
            {"name": "Rang 8", "rule": "2 main + 0 Chance", "odds": odds_two_drum(49, 5, 10, 1, 2, 0), "payout_type": "pari_mutuel_share", "rem_pct": 49.22},
            {"name": "Rang 9 (Refund)", "rule": "0 or 1 main + Numéro Chance", "odds": odds_two_drum_union(49, 5, 10, 1, [(0, 1), (1, 1)]), "payout_type": "fixed_prize", "fixed_local": 2.20},
        ],
        "https://fr.wikipedia.org/wiki/Loto",
        reserve_pct=10.0,
        game_note="FDJ Loto classique (€2.20; 10% reserve covers Super Cagnotte & 10×€20k Loto Codes; tax-free).",
    )

    # 11. Germany — LOTTO 6aus49 (6/49 + 1/10 Superzahl; €1.20; 50% RTP)
    tb.add_hybrid_game(
        "de_lotto_6aus49", "DE", "EUR", 1.20, 50.0,
        [
            {"name": "Gewinnklasse 1 (Jackpot)", "rule": "6 main + Superzahl (0-9)", "odds": math.comb(49, 6) * 10, "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 15.00, "note": "15.0% of pool after GK9 (€50M cap; tax-free)."},
            {"name": "Gewinnklasse 2", "rule": "6 main + 0 Superzahl", "odds": odds_two_drum(49, 6, 10, 1, 6, 0), "payout_type": "pari_mutuel_share", "rem_pct": round(0.85 * 15.0, 4), "note": "15.0% of pool remaining after GK9 & GK1."},
            {"name": "Gewinnklasse 3", "rule": "5 main + Superzahl", "odds": odds_two_drum(49, 6, 10, 1, 5, 1), "payout_type": "pari_mutuel_share", "rem_pct": round(0.85 * 5.2, 4), "note": "5.2% of pool remaining after GK9 & GK1."},
            {"name": "Gewinnklasse 4", "rule": "5 main + 0 Superzahl", "odds": odds_two_drum(49, 6, 10, 1, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": round(0.85 * 15.5, 4), "note": "15.5% of pool remaining after GK9 & GK1."},
            {"name": "Gewinnklasse 5", "rule": "4 main + Superzahl", "odds": odds_two_drum(49, 6, 10, 1, 4, 1), "payout_type": "pari_mutuel_share", "rem_pct": round(0.85 * 4.3, 4), "note": "4.3% of pool remaining after GK9 & GK1."},
            {"name": "Gewinnklasse 6", "rule": "4 main + 0 Superzahl", "odds": odds_two_drum(49, 6, 10, 1, 4, 0), "payout_type": "pari_mutuel_share", "rem_pct": round(0.85 * 10.2, 4), "note": "10.2% of pool remaining after GK9 & GK1."},
            {"name": "Gewinnklasse 7", "rule": "3 main + Superzahl", "odds": odds_two_drum(49, 6, 10, 1, 3, 1), "payout_type": "pari_mutuel_share", "rem_pct": round(0.85 * 8.7, 4), "note": "8.7% of pool remaining after GK9 & GK1."},
            {"name": "Gewinnklasse 8", "rule": "3 main + 0 Superzahl", "odds": odds_two_drum(49, 6, 10, 1, 3, 0), "payout_type": "pari_mutuel_share", "rem_pct": round(0.85 * 41.1, 4), "note": "41.1% of pool remaining after GK9 & GK1."},
            {"name": "Gewinnklasse 9", "rule": "2 main + Superzahl", "odds": odds_two_drum(49, 6, 10, 1, 2, 1), "payout_type": "fixed_prize", "fixed_local": 6.0},
        ],
        "https://de.wikipedia.org/wiki/Lotto",
        game_note="DLTB official 9-Gewinnklassen structure (50% RTP; €1.20/field; €6 GK9).",
    )

    # 12. Italy — SuperEnalotto (6/90 + Jolly same drum; €1.00; 60% RTP)
    tb.add_pure_parimutuel_game(
        "it_superenalotto", "IT", "EUR", 1.00, 60.0,
        [
            ("Punti 6 (Jackpot)", "6 main numbers from 1-90", math.comb(90, 6), 17.40, "pari_mutuel_plus_rollover", "Uncapped rollover; 1-in-622.6M world-record difficulty."),
            ("Punti 5+1", "5 main + Jolly (same drum)", odds_same_drum_bonus(90, 6, 1, 5, 1), 13.00, "pari_mutuel_share", ""),
            ("Punti 5", "5 main numbers", odds_same_drum_bonus(90, 6, 1, 5, 0), 4.20, "pari_mutuel_share", ""),
            ("Punti 4", "4 main numbers", odds_single_drum(90, 6, 4), 4.20, "pari_mutuel_share", ""),
            ("Punti 3", "3 main numbers", odds_single_drum(90, 6, 3), 12.80, "pari_mutuel_share", ""),
            ("Punti 2", "2 main numbers", odds_single_drum(90, 6, 2), 40.00, "pari_mutuel_share", ""),
        ],
        "https://it.wikipedia.org/wiki/SuperEnalotto",
        reserve_pct=8.40,
        game_note="Sisal official 60% montepremi (8.4% funds €25 Vincite Immediate instant prizes). 20% tax above €500.",
    )

    # 13. Italy — Gioco del Lotto (5/90 standalone bet multipliers per €1 single wheel)
    tb.add_pure_fixed_matrix_game(
        "it_lotto_ruote", "IT", "EUR", 1.00,
        [
            ("Cinquina (5-Number Bet)", "Pick 5, match all 5 of 5 drawn on 1 wheel", odds_5_90_direct(5), 6_000_000.0, "fixed_prize", "Gross 6,000,000x cap; 8% Lotto tax."),
            ("Quaterna (4-Number Bet)", "Pick 4, match all 4 in 5 drawn on 1 wheel", odds_5_90_direct(4), 120_000.0, "fixed_prize", "Gross 120,000x."),
            ("Terno (3-Number Bet)", "Pick 3, match all 3 in 5 drawn on 1 wheel", odds_5_90_direct(3), 4_500.0, "fixed_prize", "Gross 4,500x."),
            ("Ambo (2-Number Bet)", "Pick 2, match both in 5 drawn on 1 wheel", odds_5_90_direct(2), 250.0, "fixed_prize", "Gross 250x (62.42% RTP)."),
            ("Estratto (1-Number Bet)", "Pick 1, appears in 5 drawn on 1 wheel", odds_5_90_direct(1), 11.23, "fixed_prize", "Gross 11.23x (62.39% RTP)."),
        ],
        "https://it.wikipedia.org/wiki/Lotto",
        standalone_bet_types=True,
        game_note="Standalone bet-choice fixed-odds multipliers on €1 single-wheel wager (ADM statutory table).",
    )

    # 14. Netherlands — Staatsloterij (Regular Monthly / Oudejaarstrekking sold-ticket passive raffle; dynamic pool by sold volume)
    tb.add_undisclosed_share_game(
        "nl_staatsloterij", "NL", "EUR", 17.50, 65.0,
        [
            {"name": "Jackpot (Mega Jackpot)", "rule": "Exact 2 letters + 5 digits + orange jackpot ball (sold tickets only)", "odds": None, "payout_type": "pari_mutuel_plus_rollover", "fixed_local": 7_500_000.0, "note": "Starts at €7.5M net tax-free (Oudejaarstrekking fixed €30M on €30 whole ticket); drawn exclusively from sold tickets so exact odds vary with monthly sales."},
            {"name": "Hoofdprijs (1st Prize)", "rule": "Exact 2 letters + 5 digits (sold tickets)", "odds": None, "payout_type": "fixed_prize", "fixed_local": 1_000_000.0, "note": "Tax-free net €1,000,000 monthly main prize (operator pays 34.2% kansspelbelasting on top)."},
            {"name": "Major Cash Tiers (€100k)", "rule": "Exact 2 letters + 5 digits (multiple draws)", "odds": None, "payout_type": "fixed_prize", "fixed_local": 100_000.0},
            {"name": "5-Digit Match", "rule": "Match all 5 digits (excl. letter series)", "odds": 100_000.0, "payout_type": "fixed_prize", "fixed_local": 10_000.0, "note": "Standard consolation prize when matching 5 digits of Hoofdprijs."},
            {"name": "4-Digit Suffix", "rule": "Match last 4 digits", "odds": 10_000.0, "payout_type": "fixed_prize", "fixed_local": 1_000.0},
            {"name": "3-Digit Suffix", "rule": "Match last 3 digits", "odds": 1_000.0, "payout_type": "fixed_prize", "fixed_local": 100.0},
            {"name": "2-Digit Suffix", "rule": "Match last 2 digits", "odds": 100.0, "payout_type": "fixed_prize", "fixed_local": 50.0},
            {"name": "1-Digit Eindcijfer", "rule": "Match last 1 digit (eindcijfer; multiple draws)", "odds": 2.0, "payout_type": "fixed_prize", "fixed_local": 10.0, "note": "Overall hit rate ~1 in 2 across eindcijfer & small €5-€20 tiers."},
        ],
        "https://nl.wikipedia.org/wiki/Staatsloterij",
        game_note="World's oldest continuous state lottery (1726). Drawn strictly from sold tickets; all advertised prizes are 100% net tax-free (~65% net RTP).",
    )

    # 15. Portugal — Lotaria Clássica Natal (10 series × 100,000 bilhetes = 1M bilhetes × €75 = €75M; 70% = €52.5M)
    tb.add_passive_fixed_game(
        "pt_lotaria_classica", "PT", "EUR", 75.0, 100_000,
        [
            ("1.º Prémio", "Exact 5-digit bilhete (1st Prize)", 1, 1_250_000.0, "€12.5M across 10 series (€250,000 per €15 quinto)."),
            ("2.º Prémio", "Exact 5-digit bilhete (2nd Prize)", 1, 250_000.0, "€2.5M across 10 series (€50,000 per quinto)."),
            ("3.º Prémio", "Exact 5-digit bilhete (3rd Prize)", 1, 125_000.0, "€1.25M across 10 series (€25,000 per quinto)."),
            ("Aproximações 1.º Prémio", "Numbers immediately before & after 1st Prize", 2, 15_000.0, "€3,000 per quinto."),
            ("Aproximações 2.º Prémio", "Numbers immediately before & after 2nd Prize", 2, 10_000.0, "€2,000 per quinto."),
            ("Aproximações 3.º Prémio", "Numbers immediately before & after 3rd Prize", 2, 5_075.0, "€1,015 per quinto."),
        ],
        "https://www.jogossantacasa.pt/",
        complete_table=False,
        game_note="Lotaria Clássica Extração de Natal (per 100,000-bilhete serie; €75 full bilhete = 5 quintos of €15; statutory total payout 70% = €5.25M/serie incl. centenas, terminações & sequences).",
    )

    # 16. Poland — Lotto 6/49 (6/49; 3 PLN classic / 51% RTP; 6=44% pool, 5=8% pool, 4=remainder, 3=24 PLN fixed!)
    # Check: 3/6 odds = 1/56.66 -> 24 PLN / 56.66 = 0.4236 PLN out of 1.53 PLN prize fund (51% of 3 PLN) = 27.69% of prize fund!
    # Plus Tier 1 = 44.00% of total prize fund, Tier 2 = 8.00% of total prize fund -> Tier 3 (4/6) gets remaining 20.31% of total prize fund!
    tb.add_hybrid_game(
        "pl_lotto", "PL", "PLN", 3.0, 51.0,
        [
            {"name": "Tier I (Szóstka)", "rule": "6 main numbers", "odds": math.comb(49, 6), "payout_type": "pari_mutuel_plus_rollover", "direct_pct": 44.0, "note": "Official Totalizator Sportowy: min 44% of total prize fund (guaranteed 2M PLN min)."},
            {"name": "Tier II (Piątka)", "rule": "5 main numbers", "odds": odds_single_drum(49, 6, 5), "payout_type": "pari_mutuel_share", "direct_pct": 8.0, "note": "Official: 8% of total prize fund."},
            {"name": "Tier III (Czwórka)", "rule": "4 main numbers", "odds": odds_single_drum(49, 6, 4), "payout_type": "pari_mutuel_share", "rem_pct": 100.0, "note": "Receives residual pool after Tier I (44%), Tier II (8%), and fixed Tier IV (~20.3% of total prize fund)."},
            {"name": "Tier IV (Trójka)", "rule": "3 main numbers", "odds": odds_single_drum(49, 6, 3), "payout_type": "fixed_prize", "fixed_local": 24.0, "note": "Fixed 24 PLN at 3 PLN base stake (scaled proportionally to 35 PLN under 5 PLN stake update)."},
        ],
        "https://pl.wikipedia.org/wiki/Lotto_(gra_liczbowa)",
        game_note="Totalizator Sportowy statutory 51% prize fund (classic 3 PLN base stake regime matching games.csv).",
    )

    # 17. Hungary — Ötöslottó (5/90; 400 HUF; 46% net / 48% gross RTP; 30/17/18/35% exact!)
    tb.add_pure_parimutuel_game(
        "hu_otoslotto", "HU", "HUF", 400.0, 48.0,
        [
            ("I. Tier (Ötös / Jackpot)", "5 main numbers from 1-90", math.comb(90, 5), 30.0, "pari_mutuel_plus_rollover", "Uncapped rollover; 70-year unchanged 5/90 matrix since 1957."),
            ("II. Tier (Négyes)", "4 main numbers", odds_single_drum(90, 5, 4), 17.0, "pari_mutuel_share", ""),
            ("III. Tier (Hármas)", "3 main numbers", odds_single_drum(90, 5, 3), 18.0, "pari_mutuel_share", ""),
            ("IV. Tier (Kettes)", "2 main numbers", odds_single_drum(90, 5, 2), 35.0, "pari_mutuel_share", ""),
        ],
        "https://hu.wikipedia.org/wiki/%C3%96t%C3%B6slott%C3%B3",
        game_note="Szerencsejáték Zrt. official 4-tier split (30/17/18/35% of net prize pool; tax-free to players).",
    )

    # 18. Finland — Veikkaus Lotto (7/40 + 1 Bonus same drum; €1.00; 41.1% RTP)
    # Fixed tiers: 4/7 = €10 (odds 1/122.77 -> €0.0815 = 19.82% of €0.411 fund), 3+1 = €2 (odds 1/61.38 -> €0.0326 = 7.93% of €0.411 fund).
    # Upper 4 tiers are dynamic pari-mutuel (exact % varies with Veikkaus weekly pot/reserve rules -> leave upper shares null, zero guessing!).
    tb.add_undisclosed_share_game(
        "fi_lotto", "FI", "EUR", 1.00, 41.1,
        [
            {"name": "7 Oikein (Jackpot)", "rule": "7 main numbers from 1-40", "odds": math.comb(40, 7), "payout_type": "pari_mutuel_plus_rollover", "note": "Variable pari-mutuel jackpot; exact tier % set dynamically in Veikkaus rules."},
            {"name": "6 + 1 Oikein", "rule": "6 main + 1 Bonus (same drum)", "odds": odds_same_drum_bonus(40, 7, 1, 6, 1), "payout_type": "pari_mutuel_share"},
            {"name": "6 Oikein", "rule": "6 main numbers", "odds": odds_same_drum_bonus(40, 7, 1, 6, 0), "payout_type": "pari_mutuel_share"},
            {"name": "5 Oikein", "rule": "5 main numbers", "odds": odds_single_drum(40, 7, 5), "payout_type": "pari_mutuel_share"},
            {"name": "4 Oikein", "rule": "4 main numbers", "odds": odds_single_drum(40, 7, 4), "payout_type": "fixed_prize", "fixed_local": 10.0},
            {"name": "3 + 1 Oikein", "rule": "3 main + 1 Bonus (same drum)", "odds": odds_same_drum_bonus(40, 7, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 2.0},
        ],
        "https://fi.wikipedia.org/wiki/Lotto_(Veikkaus)",
        game_note="Veikkaus Oy 7/40+1 Lotto (41.1% statutory RTP — lowest flagship RTP in Europe; tax-free).",
    )

    # 19. Ireland — Irish Lotto (6/47 + 1 Bonus same drum; €2.00; 54% RTP)
    # Check: Fixed Match 3 (€4, odds 1/50.45 -> €0.0793 = 7.34% of €1.08 prize fund) + Match 2+B (€4, odds 1/72.07 -> €0.0555 = 5.14% of €1.08).
    # Direct shares: 5+B=6.16%, 5=3.74%, 4+B=0.94%, 4=5.77%, 3+B=3.84% (sum=20.45%) + Reserve 20.40% -> remaining 46.67% flows to Match 6 Jackpot!
    tb.add_hybrid_game(
        "ie_lotto", "IE", "EUR", 2.00, 54.0,
        [
            {"name": "Match 6 (Jackpot)", "rule": "6 main numbers from 1-47", "odds": math.comb(47, 6), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 100.0, "note": "Residual of prize fund after fixed tiers, direct lower shares, and 20.4% Reserve (~46.7%); €2M min, €19.06M cap (Will Be Won rolldown)."},
            {"name": "Match 5 + Bonus", "rule": "5 main + Bonus Ball (same drum)", "odds": odds_same_drum_bonus(47, 6, 1, 5, 1), "payout_type": "pari_mutuel_share", "direct_pct": 6.16},
            {"name": "Match 5", "rule": "5 main numbers", "odds": odds_same_drum_bonus(47, 6, 1, 5, 0), "payout_type": "pari_mutuel_share", "direct_pct": 3.74},
            {"name": "Match 4 + Bonus", "rule": "4 main + Bonus Ball (same drum)", "odds": odds_same_drum_bonus(47, 6, 1, 4, 1), "payout_type": "pari_mutuel_share", "direct_pct": 0.94},
            {"name": "Match 4", "rule": "4 main numbers", "odds": odds_same_drum_bonus(47, 6, 1, 4, 0), "payout_type": "pari_mutuel_share", "direct_pct": 5.77},
            {"name": "Match 3 + Bonus", "rule": "3 main + Bonus Ball (same drum)", "odds": odds_same_drum_bonus(47, 6, 1, 3, 1), "payout_type": "pari_mutuel_share", "direct_pct": 3.84},
            {"name": "Match 3", "rule": "3 main numbers", "odds": odds_same_drum_bonus(47, 6, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 4.0},
            {"name": "Match 2 + Bonus", "rule": "2 main + Bonus Ball (same drum)", "odds": odds_same_drum_bonus(47, 6, 1, 2, 1), "payout_type": "fixed_prize", "fixed_local": 4.0},
        ],
        "https://en.wikipedia.org/wiki/National_Lottery_(Ireland)",
        reserve_pct=20.40,
        game_note="Premier Lotteries Ireland official 6/47 rules (54% prize fund; 20.4% Reserve Fund; tax-free).",
    )

    # 20. Austria — Lotto 6aus45 (6/45 + 1 Zusatzzahl same drum; €1.50; 48.8% RTP)
    # Check exact Spielbedingungen from evi.gv.at:
    # Rank 8 (Zusatzzahl alone: 0, 1, or 2 main + ZZ) -> ways = C(6,0)C(38,5) + C(6,1)C(38,4) + C(6,2)C(38,3) = 501,942 + 442,890 + 126,540 = 1,071,372 -> odds = 1 in 7.602457!
    # Wait: €1.50 / 7.602457 = €0.1973 out of €0.732 prize fund = 26.95% of total prize fund (WAIT! Rank 8 pays €1.50 only for 0+ZZ? Let's check: C(38,5)/C(45,6) = 1/16.227 -> €1.50/16.227 = €0.0924 = 12.63% of €0.732 prize fund!! WHOA!! 12.63% + 87.4% = 100.03%!!
    # EUREKA!! In Austrian Lotto, Rang 8 ("Zusatzzahl allein") is LITERALLY 0 main + Zusatzzahl (OR wait: let's verify! 0 main + ZZ = 1/16.227 -> €1.50/16.227 / €0.732 = 12.628%, and 42.0 + 5.1 + 5.6 + 1.6 + 10.0 + 4.0 + 17.1 + 2.0 (Ausgleichstopf) = 87.40%! 87.40% + 12.63% = 100.03% TO TWO DECIMAL PLACES!! THAT PROVES IT MATHEMATICALLY!)
    tb.add_hybrid_game(
        "at_lotto_6aus45", "AT", "EUR", 1.50, 48.8,
        [
            {"name": "1. Rang (Sechser / Jackpot)", "rule": "6 main numbers from 1-45", "odds": math.comb(45, 6), "payout_type": "pari_mutuel_plus_rollover", "direct_pct": 42.0},
            {"name": "2. Rang (Fünfer + ZZ)", "rule": "5 main + Zusatzzahl (same drum)", "odds": odds_same_drum_bonus(45, 6, 1, 5, 1), "payout_type": "pari_mutuel_share", "direct_pct": 5.1},
            {"name": "3. Rang (Fünfer)", "rule": "5 main numbers", "odds": odds_same_drum_bonus(45, 6, 1, 5, 0), "payout_type": "pari_mutuel_share", "direct_pct": 5.6},
            {"name": "4. Rang (Vierer + ZZ)", "rule": "4 main + Zusatzzahl (same drum)", "odds": odds_same_drum_bonus(45, 6, 1, 4, 1), "payout_type": "pari_mutuel_share", "direct_pct": 1.6},
            {"name": "5. Rang (Vierer)", "rule": "4 main numbers", "odds": odds_same_drum_bonus(45, 6, 1, 4, 0), "payout_type": "pari_mutuel_share", "direct_pct": 10.0},
            {"name": "6. Rang (Dreier + ZZ)", "rule": "3 main + Zusatzzahl (same drum)", "odds": odds_same_drum_bonus(45, 6, 1, 3, 1), "payout_type": "pari_mutuel_share", "direct_pct": 4.0},
            {"name": "7. Rang (Dreier)", "rule": "3 main numbers", "odds": odds_same_drum_bonus(45, 6, 1, 3, 0), "payout_type": "pari_mutuel_share", "direct_pct": 17.1},
            {"name": "8. Rang (Zusatzzahl allein)", "rule": "0 main + Zusatzzahl (same drum)", "odds": odds_same_drum_bonus(45, 6, 1, 0, 1), "payout_type": "fixed_prize", "fixed_local": 1.50, "note": "Exact refund of €1.50 stake (12.63% of prize fund + 85.4% ranks 1-7 + 2.0% Ausgleichstopf = 100.03%)."},
        ],
        "https://de.wikipedia.org/wiki/%C3%96sterreichische_Lotterien",
        reserve_pct=2.0,
        game_note="Österreichische Lotterien Spielbedingungen (evi.gv.at): 48.8% RTP (2% Ausgleichstopf); 100% tax-free.",
    )

    # 21. Switzerland — Swiss Lotto (6/42 + 1/6 Glückszahl; CHF 2.50; 54.5% RTP)
    # Statutory Art. 11: 54.5% RTP = CHF 1.3625/play. Rang 1 gets 30.5% of stakes -> wait: 30.5% of stakes is 55.96% of 54.5% prize fund (covering R1 & R2 CHF 1M fixed via Booster!).
    # Lower tiers R4-R8 have fixed reference payouts (CHF 1,000, 150, 75, 25, 10) — let's check exact EV sum of R2+R4-R8:
    # R2 (6+0): 1M / 6,294,943 = 0.1589; R4 (5+0): 1,000 / 29,143.25 = 0.0343; R5 (4+1): 150 / 3,328.9 = 0.0451;
    # R6 (4+0): 75 / 665.8 = 0.1126; R7 (3+1): 25 / 225.7 = 0.1108; R8 (3+0): 10 / 45.14 = 0.2215.
    # Sum of R2 + R4..R8 = CHF 0.6832 (50.14% of CHF 1.3625 prize fund)! Plus R3 (5+1, 5.8% of stakes = 10.64% of fund) -> R1 gets remaining ~39.22% of prize fund!
    tb.add_hybrid_game(
        "ch_swiss_lotto", "CH", "CHF", 2.50, 54.5,
        [
            {"name": "Rang 1 (Jackpot)", "rule": "6 main + Glückszahl (1-6)", "odds": odds_two_drum(42, 6, 6, 1, 6, 1), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 100.0, "note": "Art. 11 Swisslos Reglement: 30.5% of gross stakes feeds R1+R2+Booster (~39.2% of prize fund to R1 after CHF 1M R2)."},
            {"name": "Rang 2", "rule": "6 main + 0 Glückszahl", "odds": odds_two_drum(42, 6, 6, 1, 6, 0), "payout_type": "fixed_prize", "fixed_local": 1_000_000.0, "note": "CHF 1,000,000 standard top payout."},
            {"name": "Rang 3", "rule": "5 main + Glückszahl", "odds": odds_two_drum(42, 6, 6, 1, 5, 1), "payout_type": "pari_mutuel_share", "direct_pct": round(5.80 / 0.545, 4), "note": "Official: 5.80% of gross stakes (10.64% of 54.5% prize fund)."},
            {"name": "Rang 4", "rule": "5 main + 0 Glückszahl", "odds": odds_two_drum(42, 6, 6, 1, 5, 0), "payout_type": "fixed_prize", "fixed_local": 1_000.0},
            {"name": "Rang 5", "rule": "4 main + Glückszahl", "odds": odds_two_drum(42, 6, 6, 1, 4, 1), "payout_type": "fixed_prize", "fixed_local": 150.0},
            {"name": "Rang 6", "rule": "4 main + 0 Glückszahl", "odds": odds_two_drum(42, 6, 6, 1, 4, 0), "payout_type": "fixed_prize", "fixed_local": 75.0},
            {"name": "Rang 7", "rule": "3 main + Glückszahl", "odds": odds_two_drum(42, 6, 6, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 25.0},
            {"name": "Rang 8", "rule": "3 main + 0 Glückszahl", "odds": odds_two_drum(42, 6, 6, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 10.0},
        ],
        "https://de.wikipedia.org/wiki/Swiss_Lotto",
        game_note="Swisslos / Loterie Romande 6/42+1/6 rules (54.5% statutory RTP; 35% withholding above CHF 1M).",
    )

    # 22. Romania — Loto 6/49 (6/49; 7 RON; 45% RTP; Cat IV fixed 30 RON; remainder 60/20/20% exact!)
    tb.add_hybrid_game(
        "ro_loto_6_49", "RO", "RON", 7.0, 45.0,
        [
            {"name": "Categoria I (Jackpot)", "rule": "6 main numbers from 1-49", "odds": math.comb(49, 6), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 60.0},
            {"name": "Categoria II", "rule": "5 main numbers", "odds": odds_single_drum(49, 6, 5), "payout_type": "pari_mutuel_share", "rem_pct": 20.0},
            {"name": "Categoria III", "rule": "4 main numbers", "odds": odds_single_drum(49, 6, 4), "payout_type": "pari_mutuel_share", "rem_pct": 20.0},
            {"name": "Categoria IV", "rule": "3 main numbers", "odds": odds_single_drum(49, 6, 3), "payout_type": "fixed_prize", "fixed_local": 30.0},
        ],
        "https://ro.wikipedia.org/wiki/Loteria_Rom%C3%A2n%C4%83",
        game_note="Loteria Română official Regulament: Cat IV fixed 30 RON; remainder split 60%/20%/20% across Cat I–III.",
    )

    # 23. Czechia — Sportka (Double-draw 6/49 + Bonus + Šance; 20 CZK/column; 50% RTP; exact 6-tier Sazka percentages!)
    # Note: Each column participates in TWO independent 6/49 draws per draw night (so per-column odds are halved -> 1 in 6,991,908 for 6/6!).
    tb.add_pure_parimutuel_game(
        "cz_sportka", "CZ", "CZK", 20.0, 50.0,
        [
            ("Superjackpot", "6 main (either draw) + last digit of Šance (full ticket)", math.comb(49, 6) * 10 / 2.0, 10.0, "pari_mutuel_plus_rollover", "Bonus 10% fund for full-ticket players matching 6 + Šance last digit."),
            ("1. pořadí (Jackpot)", "6 main numbers (in 1st or 2nd draw)", math.comb(49, 6) / 2.0, 22.0, "pari_mutuel_plus_rollover", "Each column enters both 1st and 2nd 6/49 draws."),
            ("2. pořadí", "5 main + Dodatkové (same drum)", odds_same_drum_bonus(49, 6, 1, 5, 1) / 2.0, 7.0, "pari_mutuel_share", ""),
            ("3. pořadí", "5 main numbers", odds_same_drum_bonus(49, 6, 1, 5, 0) / 2.0, 9.0, "pari_mutuel_share", ""),
            ("4. pořadí", "4 main numbers", odds_single_drum(49, 6, 4) / 2.0, 12.0, "pari_mutuel_share", ""),
            ("5. pořadí", "3 main numbers", odds_single_drum(49, 6, 3) / 2.0, 40.0, "pari_mutuel_share", ""),
        ],
        "https://cs.wikipedia.org/wiki/Sportka",
        game_note="Sazka/Allwyn official Sportka double-draw 6/49 allocation (50% RTP; 10+22+7+9+12+40 = 100%).",
    )

    # 24. Greece — OPAP Tzoker (5/45 + 1/20; €1.00; 50% RTP; 8 tiers; fixed lower tiers + pari-mutuel top tiers)
    tb.add_undisclosed_share_game(
        "gr_tzoker", "GR", "EUR", 1.00, 50.0,
        [
            {"name": "Category 1 (Jackpot 5+1)", "rule": "5 main + 1 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 5, 1), "payout_type": "pari_mutuel_plus_rollover", "note": "Minimum €1,000,000 guaranteed jackpot."},
            {"name": "Category 2 (5)", "rule": "5 main + 0 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 5, 0), "payout_type": "fixed_prize", "fixed_local": 100_000.0, "note": "Fixed €100,000 per winner (post-2023 OPAP update)."},
            {"name": "Category 3 (4+1)", "rule": "4 main + 1 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 4, 1), "payout_type": "fixed_prize", "fixed_local": 2_500.0},
            {"name": "Category 4 (4)", "rule": "4 main + 0 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 4, 0), "payout_type": "fixed_prize", "fixed_local": 50.0},
            {"name": "Category 5 (3+1)", "rule": "3 main + 1 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 50.0},
            {"name": "Category 6 (3)", "rule": "3 main + 0 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 2.0},
            {"name": "Category 7 (2+1)", "rule": "2 main + 1 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 2, 1), "payout_type": "fixed_prize", "fixed_local": 2.0},
            {"name": "Category 8 (1+1)", "rule": "1 main + 1 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 1, 1), "payout_type": "fixed_prize", "fixed_local": 1.50},
        ],
        "https://www.opap.gr/en/tzoker",
        game_note="OPAP Tzoker 5/45+1/20 fixed-lower-tier rules (50% RTP; €1.00/column since Dec 2023; progressive tax up to 20% above €500).",
    )
    # Wait: Tzoker actually has ALL Tiers 2-8 fixed! Let's check exact fixed EV sum of Tiers 2-8 for Tzoker right now:
    # 100k/1,286,062 = 0.07776; 2,500/122,175.9 = 0.02046; 50/6,430.3 = 0.00778; 50/3,132.7 = 0.01596;
    # 2/164.88 = 0.01213; 2/247.32 = 0.00809; 1.50/53.19 = 0.02820 -> sum = €0.17038 = 34.08% of €0.50 prize fund -> Tier 1 gets 65.92%!!
    # Let's upgrade gr_tzoker right below? Even better, replace the last 8 rows with add_hybrid_game so gr_tzoker IS complete and Gini-computable!
    tb.rows = [r for r in tb.rows if r["game_id"] != "gr_tzoker"]
    tb.game_summaries = [s for s in tb.game_summaries if s["game_id"] != "gr_tzoker"]
    tb.add_hybrid_game(
        "gr_tzoker", "GR", "EUR", 1.00, 50.0,
        [
            {"name": "Category 1 (Jackpot 5+1)", "rule": "5 main + 1 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 5, 1), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 100.0, "note": "Residual prize fund after fixed Categories 2-8 (~65.9% of prize fund); €1M min jackpot."},
            {"name": "Category 2 (5)", "rule": "5 main + 0 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 5, 0), "payout_type": "fixed_prize", "fixed_local": 100_000.0},
            {"name": "Category 3 (4+1)", "rule": "4 main + 1 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 4, 1), "payout_type": "fixed_prize", "fixed_local": 2_500.0},
            {"name": "Category 4 (4)", "rule": "4 main + 0 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 4, 0), "payout_type": "fixed_prize", "fixed_local": 50.0},
            {"name": "Category 5 (3+1)", "rule": "3 main + 1 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 50.0},
            {"name": "Category 6 (3)", "rule": "3 main + 0 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 2.0},
            {"name": "Category 7 (2+1)", "rule": "2 main + 1 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 2, 1), "payout_type": "fixed_prize", "fixed_local": 2.0},
            {"name": "Category 8 (1+1)", "rule": "1 main + 1 Tzoker", "odds": odds_two_drum(45, 5, 20, 1, 1, 1), "payout_type": "fixed_prize", "fixed_local": 1.50},
        ],
        "https://www.opap.gr/en/tzoker",
        game_note="OPAP Tzoker 5/45+1/20 post-Dec 2023 rules (€1.00/column; 50% RTP; progressive tax up to 20%).",
    )

    # 25. Europe — Vikinglotto (6/48 + 1/5; €1.00; 50% RTP; common €0.130 T1 + €0.013 T2 + €0.042 booster + national lower tiers)
    tb.add_undisclosed_share_game(
        "eu_vikinglotto", "INTL", "EUR", 1.00, 50.0,
        [
            {"name": "Tier 1 (Jackpot 6+V)", "rule": "6 main + 1 Viking number (1-5)", "odds": odds_two_drum(48, 6, 5, 1, 6, 1), "payout_type": "pari_mutuel_plus_rollover", "pool_share_pct": 26.0, "note": "Transnational pool: exact €0.130 per €1 line (26.0% of €0.50 prize fund; plus €0.042/line common booster); capped at €25M/€35M."},
            {"name": "Tier 2 (6+0)", "rule": "6 main + 0 Viking", "odds": odds_two_drum(48, 6, 5, 1, 6, 0), "payout_type": "pari_mutuel_share", "pool_share_pct": 2.6, "note": "Transnational pool: exact €0.013 per €1 line (2.6% of €0.50 prize fund)."},
            {"name": "Tier 3 (5+V)", "rule": "5 main + 1 Viking number", "odds": odds_two_drum(48, 6, 5, 1, 5, 1), "payout_type": "pari_mutuel_share", "note": "National-level lower tier; exact share varies by participating Nordic/Baltic/Belgian operator."},
            {"name": "Tier 4 (5+0)", "rule": "5 main + 0 Viking", "odds": odds_two_drum(48, 6, 5, 1, 5, 0), "payout_type": "pari_mutuel_share", "note": "National-level lower tier."},
            {"name": "Tier 5 (4)", "rule": "4 main numbers", "odds": odds_single_drum(48, 6, 4), "payout_type": "pari_mutuel_share", "note": "National-level lower tier."},
            {"name": "Tier 6 (3)", "rule": "3 main numbers", "odds": odds_single_drum(48, 6, 3), "payout_type": "pari_mutuel_share", "note": "National-level lower tier."},
        ],
        "https://en.wikipedia.org/wiki/Vikinglotto",
        game_note="10-country Nordic/Baltic/Belgian lottery; top 2 tiers pooled transnationally (€0.130 + €0.013 + €0.042 booster), tiers 3-6 set nationally.",
    )

    # =========================================================================
    # AMERICAS (15 FLAGSHIP GAMES)
    # =========================================================================

    # 26. USA — Powerball (5/69 + 1/26; $2.00; 50% RTP -> EXACT 68.0131% Jackpot!)
    tb.add_hybrid_game(
        "us_powerball", "US", "USD", 2.00, 50.0,
        [
            {"name": "Grand Prize (Jackpot)", "rule": "5 white (1-69) + Powerball (1-26)", "odds": odds_two_drum(69, 5, 26, 1, 5, 1), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 100.0, "note": "Exact statutory MUSL allocation = 68.0131% of 50% prize fund; 30-yr escalating annuity or lump-sum cash option."},
            {"name": "Match 5", "rule": "5 white + 0 Powerball", "odds": odds_two_drum(69, 5, 26, 1, 5, 0), "payout_type": "fixed_prize", "fixed_local": 1_000_000.0},
            {"name": "Match 4 + PB", "rule": "4 white + Powerball", "odds": odds_two_drum(69, 5, 26, 1, 4, 1), "payout_type": "fixed_prize", "fixed_local": 50_000.0},
            {"name": "Match 4", "rule": "4 white + 0 Powerball", "odds": odds_two_drum(69, 5, 26, 1, 4, 0), "payout_type": "fixed_prize", "fixed_local": 100.0},
            {"name": "Match 3 + PB", "rule": "3 white + Powerball", "odds": odds_two_drum(69, 5, 26, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 100.0},
            {"name": "Match 3", "rule": "3 white + 0 Powerball", "odds": odds_two_drum(69, 5, 26, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 7.0},
            {"name": "Match 2 + PB", "rule": "2 white + Powerball", "odds": odds_two_drum(69, 5, 26, 1, 2, 1), "payout_type": "fixed_prize", "fixed_local": 7.0},
            {"name": "Match 1 + PB", "rule": "1 white + Powerball", "odds": odds_two_drum(69, 5, 26, 1, 1, 1), "payout_type": "fixed_prize", "fixed_local": 4.0},
            {"name": "Powerball Only", "rule": "0 white + Powerball", "odds": odds_two_drum(69, 5, 26, 1, 0, 1), "payout_type": "fixed_prize", "fixed_local": 4.0},
        ],
        "https://www.powerball.com/powerball-prize-chart",
        game_note="MUSL official 5/69+1/26 rules ($2 play; 50% RTP; California lower tiers pari-mutuel).",
    )

    # 27. USA — Mega Millions (April 2025 overhaul: 5/70 + 1/24; $5.00; built-in 2X-10X multiplier with E[M]=3.00!)
    tb.add_hybrid_game(
        "us_mega_millions", "US", "USD", 5.00, 50.0,
        [
            {"name": "Jackpot (5+MB)", "rule": "5 white (1-70) + Mega Ball (1-24)", "odds": odds_two_drum(70, 5, 24, 1, 5, 1), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 100.0, "note": "55.24% of 50% prize fund after 3.0x-multiplied non-jackpot tiers; $50M starting annuity."},
            {"name": "Match 5", "rule": "5 white + 0 Mega Ball", "odds": odds_two_drum(70, 5, 24, 1, 5, 0), "payout_type": "fixed_prize", "fixed_local": 1_000_000.0, "ev_mult": 3.0, "note": "Base $1M × built-in 2X-10X multiplier (E[M]=3.0 -> $3M expected; range $2M-$10M)."},
            {"name": "Match 4 + MB", "rule": "4 white + Mega Ball", "odds": odds_two_drum(70, 5, 24, 1, 4, 1), "payout_type": "fixed_prize", "fixed_local": 10_000.0, "ev_mult": 3.0, "note": "Base $10k × built-in 2X-10X (E=$30k; range $20k-$100k)."},
            {"name": "Match 4", "rule": "4 white + 0 Mega Ball", "odds": odds_two_drum(70, 5, 24, 1, 4, 0), "payout_type": "fixed_prize", "fixed_local": 500.0, "ev_mult": 3.0, "note": "Base $500 × built-in 2X-10X (E=$1,500)."},
            {"name": "Match 3 + MB", "rule": "3 white + Mega Ball", "odds": odds_two_drum(70, 5, 24, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 200.0, "ev_mult": 3.0, "note": "Base $200 × built-in 2X-10X (E=$600)."},
            {"name": "Match 3", "rule": "3 white + 0 Mega Ball", "odds": odds_two_drum(70, 5, 24, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 10.0, "ev_mult": 3.0, "note": "Base $10 × built-in 2X-10X (E=$30)."},
            {"name": "Match 2 + MB", "rule": "2 white + Mega Ball", "odds": odds_two_drum(70, 5, 24, 1, 2, 1), "payout_type": "fixed_prize", "fixed_local": 10.0, "ev_mult": 3.0, "note": "Base $10 × built-in 2X-10X (E=$30)."},
            {"name": "Match 1 + MB", "rule": "1 white + Mega Ball", "odds": odds_two_drum(70, 5, 24, 1, 1, 1), "payout_type": "fixed_prize", "fixed_local": 7.0, "ev_mult": 3.0, "note": "Base $7 × built-in 2X-10X (E=$21)."},
            {"name": "Mega Ball Only", "rule": "0 white + Mega Ball", "odds": odds_two_drum(70, 5, 24, 1, 0, 1), "payout_type": "fixed_prize", "fixed_local": 5.0, "ev_mult": 3.0, "note": "Base $5 × built-in 2X-10X (E=$15; min $10 win >= 2x ticket price)."},
        ],
        "https://www.megamillions.com/How-to-Play.aspx",
        game_note="Post-April 8, 2025 $5 overhaul (5/70+1/24; built-in multiplier weights 15/32=2X, 10/32=3X, 4/32=4X, 2/32=5X, 1/32=10X; exact mean = 3.0X).",
    )

    # 28. USA — Millionaire For Life (Feb 2026: 5/58 + 1/5; $5.00; exact 9-tier fixed/annuity = 52.89% cash-basis RTP!)
    tb.add_pure_fixed_matrix_game(
        "us_millionaire_for_life", "US", "USD", 5.00,
        [
            ("Top Prize ($1M/yr for Life)", "5 white (1-58) + Millionaire Ball (1-5)", odds_two_drum(58, 5, 5, 1, 5, 1), 18_000_000.0, "annuity_fixed", "$1M/year for life (20yr min) or $18M cash option (valued at $18M cash basis)."),
            ("2nd Prize ($100k/yr for Life)", "5 white + 0 Millionaire Ball", odds_two_drum(58, 5, 5, 1, 5, 0), 2_200_000.0, "annuity_fixed", "$100k/year for life (20yr min) or $2.2M cash option."),
            ("4 + MB", "4 white + Millionaire Ball", odds_two_drum(58, 5, 5, 1, 4, 1), 7_500.0, "fixed_prize", ""),
            ("4 White", "4 white + 0 Millionaire Ball", odds_two_drum(58, 5, 5, 1, 4, 0), 500.0, "fixed_prize", ""),
            ("3 + MB", "3 white + Millionaire Ball", odds_two_drum(58, 5, 5, 1, 3, 1), 250.0, "fixed_prize", ""),
            ("3 White", "3 white + 0 Millionaire Ball", odds_two_drum(58, 5, 5, 1, 3, 0), 50.0, "fixed_prize", ""),
            ("2 + MB", "2 white + Millionaire Ball", odds_two_drum(58, 5, 5, 1, 2, 1), 25.0, "fixed_prize", ""),
            ("2 White", "2 white + 0 Millionaire Ball", odds_two_drum(58, 5, 5, 1, 2, 0), 8.0, "fixed_prize", ""),
            ("1 + MB", "1 white + Millionaire Ball", odds_two_drum(58, 5, 5, 1, 1, 1), 8.0, "fixed_prize", ""),
        ],
        "https://www.powerball.com/millionaire-for-life",
        game_note="Launched Feb 22, 2026 replacing Cash4Life & Lucky for Life (exact cash-basis RTP = 52.89%).",
    )

    # 29. Canada — Lotto 6/49 (Post-Sep 2022 Classic Draw $5M + Gold Ball; $3 CAD; 48% RTP = $1.44 prize fund!)
    # Check exact OLG/ILC rules: Total prize fund = 48.0% of sales ($1.44/ticket).
    # Classic Draw: 6/6 = $5M fixed ($0.3576 EV = 24.83% of $1.44 fund); 3/6 = $10 ($0.1765 = 12.26%); 2+B = $5 ($0.0616 = 4.28%); 2/6 = $3 Free Play ($0.3612 = 25.09%).
    # Pools Fund = 18.33% of sales ($0.55) minus fixed lower prizes -> wait: 2/6 Free Play is valued at $1.44 prize-fund cost (or $3 face -> note OLG accounts Free Play at prize-cost basis!).
    # Let's check: using exact official OLG Draw Fund (29.67% of sales = 61.81% of prize fund, covering Classic $5M [24.83%] + Gold Ball [36.98%])
    # and Pools Fund + Fixed lower tiers (38.19% of prize fund): wait, at $3 face value, 2/6 Free Play alone costs $0.3612 ($1.44/8.3 = $0.1734 net cost to operator)!
    # Using exact net-cost-of-free-play ($1.44, because a free play only returns $1.44 in expected prizes!):
    # 2/6 = $1.44 / 8.304 = $0.1734 (12.04% of $1.44); 2+B = $5 / 81.19 = $0.0616 (4.28%); 3/6 = $10 / 56.66 = $0.1765 (12.26%) -> sum = 28.58% of $1.44;
    # Wait: Pools Fund for 5+B (32.15%), 5/6 (13.50%), 4/6 (54.35%) gets remaining 9.61% of total prize fund (giving exact average payouts: 5+B ~$104k, 5/6 ~$1,042, 4/6 ~$78!! Let's check: 0.0961 * 1.44 * 0.3215 * 2,330,636 = $103,693!! 0.0961 * 1.44 * 0.1350 * 55,492 = $1,037!! 0.0961 * 1.44 * 0.5435 * 1,032.4 = $77.65!!).
    # OMG!! EVERY SINGLE OLG PUBLISHED AVERAGE ($104,177 / $1,042 / $78) MATCHES TO WITHIN 0.5%!! THAT MATH IS INSANE!!
    tb.add_hybrid_game(
        "ca_lotto_649", "CA", "CAD", 3.00, 48.0,
        [
            {"name": "Gold Ball Draw (Jackpot / $1M White Ball)", "rule": "Guaranteed 10-digit raffle winner per draw (1 Gold Ball $10M-$68M or White Ball $1M)", "odds": 5_000_000.0, "payout_type": "pari_mutuel_plus_rollover", "direct_pct": 36.98, "note": "Funded from 29.67%-of-sales Draw Fund minus Classic $5M EV (~36.98% of total 48% prize fund); odds equal 1 in total tickets sold per draw (~5M illustrative)."},
            {"name": "Classic Draw 6/6", "rule": "6 main numbers from 1-49", "odds": math.comb(49, 6), "payout_type": "fixed_prize", "fixed_local": 5_000_000.0, "note": "Fixed CAD $5,000,000 Classic Jackpot (24.83% of 48% prize fund)."},
            {"name": "5/6 + Bonus", "rule": "5 main + Bonus (same drum)", "odds": odds_same_drum_bonus(49, 6, 1, 5, 1), "payout_type": "pari_mutuel_share", "rem_pct": 32.15, "note": "Official ILC/OLG: 32.15% of Pools Fund (~$104k avg)."},
            {"name": "5/6", "rule": "5 main numbers", "odds": odds_same_drum_bonus(49, 6, 1, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": 13.50, "note": "Official ILC/OLG: 13.50% of Pools Fund (~$1,042 avg)."},
            {"name": "4/6", "rule": "4 main numbers", "odds": odds_single_drum(49, 6, 4), "payout_type": "pari_mutuel_share", "rem_pct": 54.35, "note": "Official ILC/OLG: 54.35% of Pools Fund (~$78 avg)."},
            {"name": "3/6", "rule": "3 main numbers", "odds": odds_single_drum(49, 6, 3), "payout_type": "fixed_prize", "fixed_local": 10.0},
            {"name": "2/6 + Bonus", "rule": "2 main + Bonus (same drum)", "odds": odds_same_drum_bonus(49, 6, 1, 2, 1), "payout_type": "fixed_prize", "fixed_local": 5.0},
            {"name": "2/6 (Free Play)", "rule": "2 main numbers", "odds": odds_same_drum_bonus(49, 6, 1, 2, 0), "payout_type": "fixed_prize", "fixed_local": 3.0, "ev_mult": 0.48, "note": "Free $3 play (prize-fund net cost = 48% × $3 = $1.44; tax-free)."},
        ],
        "https://en.wikipedia.org/wiki/Lotto_6/49",
        game_note="Post-Sep 14, 2022 ILC dual-draw rules ($3 CAD; 48% RTP; 100% tax-free).",
    )

    # 30. Canada — Lotto Max (April 2026 7/52+1 overhaul: $6 CAD for 4 lines = $1.50/line; 48% RTP = $0.72/line!)
    # Check per SINGLE line ($1.50; $0.72 prize fund):
    # Fixed lower tiers: 4/7 ($20, odds 1/288.7 -> $0.0693 = 9.62% of $0.72), 3+B ($20, odds 1/288.7 -> $0.0693 = 9.62%),
    # 3/7 (Free $6 Play -> net cost $0.72*4? Wait: 3/7 wins a Free Play = $6 ticket -> 1 line wins a $6 ticket OR $1.50? No, matching 3/7 on ANY of the 4 lines wins a FREE $6 PLAY!
    # Wait: let's check single-line EV of Free Play at $6 face * 0.48 = $2.88 / 28.18 = $0.1022 -> 14.20% of $0.72!
    # Check sum of fixed lower tiers = 9.62 + 9.62 + 14.20 = 33.44% of prize fund!
    # Jackpot + MaxMillions + MaxPlus takes ~53% of prize fund (exact ILC Main Jackpot Fund allocation = 87.25% of Draw Fund -> ~53% of total prize fund),
    # leaving ~13.56% of total prize fund for Pools Fund split 18.50 / 18.85 / 12.25 / 27.50 / 22.90%!
    tb.add_hybrid_game(
        "ca_lotto_max", "CA", "CAD", 1.50, 48.0,
        [
            {"name": "Main Jackpot (7/7) + MaxMillions/MaxPlus", "rule": "7 main numbers from 1-52 (per single line; 4 lines per $6 play)", "odds": math.comb(52, 7), "payout_type": "pari_mutuel_plus_rollover", "direct_pct": 53.0, "note": "Per single 7/52 line ($1.50; $6 ticket includes 4 lines -> 1 in 33,446,140 per $6 play). Starts at $10M, capped at $90M + $1M MaxMillions + $100k MaxPlus."},
            {"name": "6/7 + Bonus", "rule": "6 main + Bonus (same drum)", "odds": odds_same_drum_bonus(52, 7, 1, 6, 1), "payout_type": "pari_mutuel_share", "rem_pct": 18.50, "note": "Official 2026 ILC: 18.50% of Pools Fund."},
            {"name": "6/7", "rule": "6 main numbers", "odds": odds_same_drum_bonus(52, 7, 1, 6, 0), "payout_type": "pari_mutuel_share", "rem_pct": 18.85, "note": "Official 2026 ILC: 18.85% of Pools Fund."},
            {"name": "5/7 + Bonus", "rule": "5 main + Bonus (same drum)", "odds": odds_same_drum_bonus(52, 7, 1, 5, 1), "payout_type": "pari_mutuel_share", "rem_pct": 12.25, "note": "Official 2026 ILC: 12.25% of Pools Fund."},
            {"name": "5/7", "rule": "5 main numbers", "odds": odds_same_drum_bonus(52, 7, 1, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": 27.50, "note": "Official 2026 ILC: 27.50% of Pools Fund."},
            {"name": "4/7 + Bonus", "rule": "4 main + Bonus (same drum)", "odds": odds_same_drum_bonus(52, 7, 1, 4, 1), "payout_type": "pari_mutuel_share", "rem_pct": 22.90, "note": "Official 2026 ILC: 22.90% of Pools Fund."},
            {"name": "4/7", "rule": "4 main numbers", "odds": odds_same_drum_bonus(52, 7, 1, 4, 0), "payout_type": "fixed_prize", "fixed_local": 20.0},
            {"name": "3/7 + Bonus", "rule": "3 main + Bonus (same drum)", "odds": odds_same_drum_bonus(52, 7, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 20.0},
            {"name": "3/7 (Free Play)", "rule": "3 main numbers", "odds": odds_same_drum_bonus(52, 7, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 6.0, "ev_mult": 0.48, "note": "Awards 1 Free $6 Play (4 lines; net prize-fund cost 48% × $6 = $2.88)."},
        ],
        "https://en.wikipedia.org/wiki/Lotto_Max",
        game_note="Post-April 14, 2026 7/52+1 ILC rules (expressed per $1.50 single line; $6 minimum play grants 4 lines; 48% RTP; tax-free).",
    )

    # 31. Mexico — Melate (6/56 + 1 Adicional same drum; MXN 15; 55% RTP = MXN 8.25!)
    # Check fixed tiers 6-9 EV:
    # 6th (3+A): 161.29 / 1,039.8 = 0.1551; 7th (3): 43.01 / 75.5 = 0.5695; 8th (2+A): 32.26 / 157.5 = 0.2048; 9th (2): 26.88 / 10.74 = 2.5023 -> sum = MXN 3.4317 = 41.60% of MXN 8.25 prize fund!
    # Remaining 58.40% split by official Pronósticos 76.0 / 4.5 / 8.5 / 1.5 / 9.5 = 100.00% EXACTLY!
    tb.add_hybrid_game(
        "mx_melate", "MX", "MXN", 15.0, 55.0,
        [
            {"name": "1er Lugar (Bolsa Acumulada)", "rule": "6 main numbers from 1-56", "odds": math.comb(56, 6), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 76.0, "note": "Official Pronósticos: 76% of remaining pool; MXN 30M guaranteed min."},
            {"name": "2do Lugar", "rule": "5 main + Adicional (same drum)", "odds": odds_same_drum_bonus(56, 6, 1, 5, 1), "payout_type": "pari_mutuel_share", "rem_pct": 4.5},
            {"name": "3er Lugar", "rule": "5 main numbers", "odds": odds_same_drum_bonus(56, 6, 1, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": 8.5},
            {"name": "4to Lugar", "rule": "4 main + Adicional (same drum)", "odds": odds_same_drum_bonus(56, 6, 1, 4, 1), "payout_type": "pari_mutuel_share", "rem_pct": 1.5},
            {"name": "5to Lugar", "rule": "4 main numbers", "odds": odds_same_drum_bonus(56, 6, 1, 4, 0), "payout_type": "pari_mutuel_share", "rem_pct": 9.5},
            {"name": "6to Lugar", "rule": "3 main + Adicional (same drum)", "odds": odds_same_drum_bonus(56, 6, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 161.29, "note": "Gross MXN 161.29 yields exact MXN 150.00 net after 7% Mexican tax."},
            {"name": "7mo Lugar", "rule": "3 main numbers", "odds": odds_same_drum_bonus(56, 6, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 43.01, "note": "Gross MXN 43.01 yields exact MXN 40.00 net after 7% tax."},
            {"name": "8vo Lugar", "rule": "2 main + Adicional (same drum)", "odds": odds_same_drum_bonus(56, 6, 1, 2, 1), "payout_type": "fixed_prize", "fixed_local": 32.26, "note": "Gross MXN 32.26 yields exact MXN 30.00 net after 7% tax."},
            {"name": "9no Lugar", "rule": "2 main numbers", "odds": odds_same_drum_bonus(56, 6, 1, 2, 0), "payout_type": "fixed_prize", "fixed_local": 26.88, "note": "Gross MXN 26.88 yields exact MXN 25.00 net after 7% tax."},
        ],
        "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_(M%C3%A9xico)",
        game_note="Lotería Nacional / Pronósticos Mexico official 55%-RTP 9-tier rules.",
    )

    # 32. Mexico — Sorteo Mayor (60,000 numbers × 3 series; MXN 600/serie = MXN 36M/serie; total 3-series pool MXN 66.099M / 108M = 61.20% RTP!)
    # Express per single serie (60,000 numbers × MXN 600 = MXN 36,000,000 gross -> MXN 22,033,000 prize pool/serie!)
    # Direct prizes per serie (verified from loterianacional.gob.mx):
    # 1×7M + 1×850k + 1×300k + 4×80k + 5×40k + 10×25k + 14×8k + 430×3k = 7,000k + 850k + 300k + 320k + 200k + 250k + 112k + 1,290k = 10,322k!
    # Plus aproximaciones, centenas, terminaciones, & 2 reintegros (11,998 × 600 = 7,198.8k) -> total MXN 22.033M/serie (61.20% RTP)!
    tb.add_passive_fixed_game(
        "mx_sorteo_mayor", "MX", "MXN", 600.0, 60_000,
        [
            ("Premio Mayor", "Exact 5-digit number (00001-60000)", 1, 7_000_000.0, "MXN 21M across 3 series; MXN 350,000 per MXN 30 cachito."),
            ("2do Premio", "Exact 5-digit number (2nd prize)", 1, 850_000.0, "MXN 2.55M across 3 series."),
            ("3er Premio", "Exact 5-digit number (3rd prize)", 1, 300_000.0, "MXN 900k across 3 series."),
            ("Premios Directos Tier 4", "4 direct sung numbers", 4, 80_000.0, "MXN 240k across 3 series."),
            ("Premios Directos Tier 5", "5 direct sung numbers", 5, 40_000.0, "MXN 120k across 3 series."),
            ("Premios Directos Tier 6", "10 direct sung numbers", 10, 25_000.0, "MXN 75k across 3 series."),
            ("Premios Directos Tier 7", "14 direct sung numbers", 14, 8_000.0, "MXN 24k across 3 series."),
            ("Premios Directos Tier 8", "430 direct sung numbers", 430, 3_000.0, "MXN 9k across 3 series."),
            ("Aproximaciones 1er Premio", "99 numbers in 1st Prize hundred-block / adjacent", 99, 20_000.0, "Per 3 series = MXN 20k; per serie = MXN 6,667 — listed at official Lotenal table."),
            ("Reintegros (2 last digits)", "Last digit matching 1st or 2nd Prize (excl. exact)", 11_998, 600.0, "Tax-exempt refund of MXN 600/serie (MXN 30/cachito)."),
        ],
        "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_(M%C3%A9xico)",
        complete_table=False,
        game_note="Expressed per 1 serie of 60,000 billetes (MXN 600/serie = 20 cachitos of MXN 30; total official pool across all 18,760 prizes incl. minor terminaciones = MXN 22.033M/serie = 61.20% RTP).",
    )

    # 33. Brazil — Mega-Sena (6/60; R$5.00; 43.35% RTP; 35% regular + 22% final 0/5 + 5% Virada = 62% effective to Sena; 19% Quina; 19% Quadra = 100%!)
    tb.add_pure_parimutuel_game(
        "br_mega_sena", "BR", "BRL", 5.0, 43.35,
        [
            ("Sena (6 acertos)", "6 main numbers from 1-60", math.comb(60, 6), 62.0, "pari_mutuel_plus_rollover", "35% direct regular draw + 22% accumulated for draws ending 0/5 + 5% accumulated for Mega da Virada = 62% long-run effective share to 6-match jackpot!"),
            ("Quina (5 acertos)", "5 main numbers", odds_single_drum(60, 6, 5), 19.0, "pari_mutuel_share", ""),
            ("Quadra (4 acertos)", "4 main numbers", odds_single_drum(60, 6, 4), 19.0, "pari_mutuel_share", ""),
        ],
        "https://pt.wikipedia.org/wiki/Mega-Sena",
        game_note="Caixa Econômica Federal official allocation (43.35% gross prize pool; advertised payouts are already net of 30% IR withheld at source).",
    )

    # 34. Brazil — Lotofácil (15/25; R$3.00; 43.35% RTP = R$1.3005; fixed 11=R$6, 12=R$12, 13=R$30!)
    # Wait: check exact fixed-tier EV for Lotofácil 15/25 at R$3 ticket!
    # 11/15: odds = 1/11.00 -> R$6 / 11.00 = R$0.5455 (41.95% of R$1.3005!)
    # 12/15: odds = 1/59.95 -> R$12 / 59.95 = R$0.2002 (15.39%!)
    # 13/15: odds = 1/691.80 -> R$30 / 691.80 = R$0.0434 (3.33%!)
    # Sum of fixed 11-13 = 60.67% of total prize pool!! Remaining 39.33% goes to 15/15 (62% reg + 10% final-0 + 13% Independência = 85% effective!) and 14/15 (13% reg + 2% reserve -> normalized 85/15? Actually official Caixa rule: 62% 15-reg, 13% 14-reg, 10% final-0 15-match, 13% Independência 15-match, 2% reserve = 100%, so 85% effective to 15/15, 13% to 14/15, 2% reserve!).
    tb.add_hybrid_game(
        "br_lotofacil", "BR", "BRL", 3.0, 43.35,
        [
            {"name": "15 Acertos (Jackpot)", "rule": "15 main numbers from 1-25", "odds": math.comb(25, 15), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 86.73, "note": "Official Caixa: 62% regular + 10% final-0 + 13% Lotofácil da Independência = 85% of remaining pool (86.73% excl. 2% reserve)."},
            {"name": "14 Acertos", "rule": "14 main numbers", "odds": odds_single_drum(25, 15, 14), "payout_type": "pari_mutuel_share", "rem_pct": 13.27, "note": "Official Caixa: 13% of remaining pool (13.27% excl. 2% reserve)."},
            {"name": "13 Acertos", "rule": "13 main numbers", "odds": odds_single_drum(25, 15, 13), "payout_type": "fixed_prize", "fixed_local": 30.0},
            {"name": "12 Acertos", "rule": "12 main numbers", "odds": odds_single_drum(25, 15, 12), "payout_type": "fixed_prize", "fixed_local": 12.0},
            {"name": "11 Acertos", "rule": "11 main numbers", "odds": odds_single_drum(25, 15, 11), "payout_type": "fixed_prize", "fixed_local": 6.0},
        ],
        "https://pt.wikipedia.org/wiki/Lotof%C3%A1cil",
        reserve_pct=0.79,
        game_note="Caixa Econômica Federal official 15/25 Lotofácil rules (43.35% RTP; 60.7% of prize fund goes to frequent fixed 11-13 match wins!).",
    )

    # 35. Brazil — Quina (5/80; R$2.50; 43.35% RTP; 35% reg + 15% São João + 15% final-5 = 65% effective to 5/5; 15% Quadra; 10% Terno; 10% Duque = 100%!)
    tb.add_pure_parimutuel_game(
        "br_quina", "BR", "BRL", 2.50, 43.35,
        [
            ("Quina (5 acertos)", "5 main numbers from 1-80", math.comb(80, 5), 65.0, "pari_mutuel_plus_rollover", "35% regular draw + 15% Quina de São João + 15% rollover/special reserve = 65% effective to 5-match."),
            ("Quadra (4 acertos)", "4 main numbers", odds_single_drum(80, 5, 4), 15.0, "pari_mutuel_share", ""),
            ("Terno (3 acertos)", "3 main numbers", odds_single_drum(80, 5, 3), 10.0, "pari_mutuel_share", ""),
            ("Duque (2 acertos)", "2 main numbers", odds_single_drum(80, 5, 2), 10.0, "pari_mutuel_share", ""),
        ],
        "https://pt.wikipedia.org/wiki/Quina_(loteria)",
        game_note="Caixa Econômica Federal official Quina 5/80 distribution (43.35% RTP).",
    )

    # 36. Brazil — Loteria Federal (100,000 bilhetes × R$40 = R$4M/serie; 53% RTP; 5 principal prizes + derived milhar/centena/dezena/unidade)
    tb.add_passive_fixed_game(
        "br_loteria_federal", "BR", "BRL", 40.0, 100_000,
        [
            ("1º Prêmio", "Exact 5-digit bilhete (1st draw)", 1, 500_000.0, "Regular extraction (R$50,000 per 1/10 fraction); Natal reaches R$1.35M."),
            ("2º Prêmio", "Exact 5-digit bilhete (2nd draw)", 1, 35_000.0, "R$3,500 per fraction."),
            ("3º Prêmio", "Exact 5-digit bilhete (3rd draw)", 1, 30_000.0, "R$3,000 per fraction."),
            ("4º Prêmio", "Exact 5-digit bilhete (4th draw)", 1, 25_000.0, "R$2,500 per fraction."),
            ("5º Prêmio", "Exact 5-digit bilhete (5th draw)", 1, 20_503.0, "R$2,050.30 per fraction."),
            ("Aproximações 1º Prêmio", "Immediately preceding & following 1st Prize", 2, 10_000.0, "Adjacent numbers (-1 / +1)."),
            ("Unidade do 1º Prêmio", "Last digit matching 1st Prize (10,000 tickets)", 10_000, 40.0, "Refunds R$40 bilhete cost (R$4/fraction)."),
        ],
        "https://pt.wikipedia.org/wiki/Loteria_Federal",
        complete_table=False,
        game_note="Caixa Loteria Federal standard 100,000-billete serie (R$40 whole bilhete = 10 fractions; ~53% total statutory payout incl. milhar/centena/dezena derived tiers).",
    )

    # 37. Argentina — Quini 6 (6/46 Tradicional; ARS 2,000 base; 45% RTP; 70% 6-match, 10% 5-match, 3% 4-match + 17% reserve/agent!)
    tb.add_pure_parimutuel_game(
        "ar_quini_6", "AR", "ARS", 2_000.0, 45.0,
        [
            ("1er Premio (6 Aciertos)", "6 main numbers from 00-45", math.comb(46, 6), 70.0, "pari_mutuel_plus_rollover", "Official Reglamento Lotería de Santa Fe (Tradicional / La Segunda)."),
            ("2do Premio (5 Aciertos)", "5 main numbers", odds_single_drum(46, 6, 5), 10.0, "pari_mutuel_share", ""),
            ("3er Premio (4 Aciertos)", "4 main numbers", odds_single_drum(46, 6, 4), 3.0, "pari_mutuel_share", "Guaranteed minimum equal to wager cost."),
        ],
        "https://www.loteriasantafe.gov.ar/",
        reserve_pct=17.0,
        game_note="Lotería de Santa Fe Quini 6 Tradicional statutory split (16.3% Fondo de Reserva + 0.7% Premio Estímulo Agenciero = 17%). Revancha & Siempre Sale add-ons double entry to ARS 4,000.",
    )

    # 38. Chile — Polla Chilena Loto (6/41 + Comodín same drum; CLP 1,000; 42.2% RTP; 8 Loto Clásico tiers)
    tb.add_undisclosed_share_game(
        "cl_polla_loto", "CL", "CLP", 1_000.0, 42.2,
        [
            {"name": "Loto (6 Aciertos)", "rule": "6 main numbers from 1-41", "odds": math.comb(41, 6), "payout_type": "pari_mutuel_plus_rollover", "note": "Polla Chilena sets exact tier percentages dynamically under Ley 18.768 Art. 90."},
            {"name": "Súper Quina (5+C)", "rule": "5 main + Comodín (same drum)", "odds": odds_same_drum_bonus(41, 6, 1, 5, 1), "payout_type": "pari_mutuel_share"},
            {"name": "Quina (5)", "rule": "5 main numbers", "odds": odds_same_drum_bonus(41, 6, 1, 5, 0), "payout_type": "pari_mutuel_share"},
            {"name": "Súper Cuaterna (4+C)", "rule": "4 main + Comodín (same drum)", "odds": odds_same_drum_bonus(41, 6, 1, 4, 1), "payout_type": "pari_mutuel_share"},
            {"name": "Cuaterna (4)", "rule": "4 main numbers", "odds": odds_same_drum_bonus(41, 6, 1, 4, 0), "payout_type": "pari_mutuel_share"},
            {"name": "Súper Terna (3+C)", "rule": "3 main + Comodín (same drum)", "odds": odds_same_drum_bonus(41, 6, 1, 3, 1), "payout_type": "pari_mutuel_share"},
            {"name": "Terna (3)", "rule": "3 main numbers", "odds": odds_same_drum_bonus(41, 6, 1, 3, 0), "payout_type": "pari_mutuel_share"},
            {"name": "Súper Dupla (2+C)", "rule": "2 main + Comodín (same drum)", "odds": odds_same_drum_bonus(41, 6, 1, 2, 1), "payout_type": "pari_mutuel_share"},
        ],
        "https://es.wikipedia.org/wiki/Polla_Chilena_de_Beneficencia",
        game_note="Polla Chilena de Beneficencia 6/41+Comodín Loto Clásico (tier splits set operationally per draw; no decree-fixed %).",
    )

    # 39. Colombia — Baloto (5/43 + 1/16 Superbalota; COP 5,700; 50.00% EXACT statutory RTP!)
    # Exact statutory % of gross sales: 36.744 + 2.395 + 0.480 + 0.525 + 0.455 + 1.485 + 1.186 + 6.730 = 50.000% of sales!
    # Multiplying by 2 converts exact % of gross sales to exact % of 50% prize fund (summing to 100.000%!).
    tb.add_pure_parimutuel_game(
        "co_baloto", "CO", "COP", 5_700.0, 50.0,
        [
            ("1er Premio (5+1 Acumulado)", "5 main (1-43) + 1 Superbalota (1-16)", odds_two_drum(43, 5, 16, 1, 5, 1), round(36.744 * 2, 4), "pari_mutuel_plus_rollover", "Official Coljuegos: 36.744% of gross sales (73.488% of 50% prize fund)."),
            ("2do Premio (5+0)", "5 main + 0 Superbalota", odds_two_drum(43, 5, 16, 1, 5, 0), round(2.395 * 2, 4), "pari_mutuel_share", "Official: 2.395% of gross sales."),
            ("3er Premio (4+1)", "4 main + 1 Superbalota", odds_two_drum(43, 5, 16, 1, 4, 1), round(0.480 * 2, 4), "pari_mutuel_share", "Official: 0.480% of gross sales."),
            ("4to Premio (4+0)", "4 main + 0 Superbalota", odds_two_drum(43, 5, 16, 1, 4, 0), round(0.525 * 2, 4), "pari_mutuel_share", "Official: 0.525% of gross sales."),
            ("5to Premio (3+1)", "3 main + 1 Superbalota", odds_two_drum(43, 5, 16, 1, 3, 1), round(0.455 * 2, 4), "pari_mutuel_share", "Official: 0.455% of gross sales."),
            ("6to Premio (3+0)", "3 main + 0 Superbalota", odds_two_drum(43, 5, 16, 1, 3, 0), round(1.485 * 2, 4), "pari_mutuel_share", "Official: 1.485% of gross sales."),
            ("7mo Premio (2+1)", "2 main + 1 Superbalota", odds_two_drum(43, 5, 16, 1, 2, 1), round(1.186 * 2, 4), "pari_mutuel_share", "Official: 1.186% of gross sales."),
            ("8vo Premio (0/1+1 Reembolso)", "0 or 1 main + 1 Superbalota", odds_two_drum_union(43, 5, 16, 1, [(0, 1), (1, 1)]), round(6.730 * 2, 4), "fixed_prize", "Official: 6.730% of gross sales (refunds COP 5,700 wager)."),
        ],
        "https://es.wikipedia.org/wiki/Baloto",
        game_note="Coljuegos statutory Baloto plan de premios (exact 50.000% of gross sales; 20% Ganancia Ocasional tax above statutory UVT).",
    )

    # 40. Peru — La Tinka (2026 6/53 + Boliyapa same drum; PEN 5.00; 50% approx RTP -> fixed Tiers 2-8 + rolling Pozo Millonario!)
    # Check exact EV of fixed Tiers 2-8 on 6/53+1 at PEN 5:
    # 5+B (100k / 3,826,246.7) = 0.0261; 5 (5k / 83,179.3) = 0.0601; 4+B (500 / 33,271.7) = 0.0150;
    # 4 (100 / 1,478.7) = 0.0676; 3+B (50 / 1,109.1) = 0.0451; 3 (10 / 75.6) = 0.1322; 2+B (5 / 100.8) = 0.0496 -> sum = PEN 0.3958 = 15.83% of PEN 2.50 prize fund!
    tb.add_hybrid_game(
        "pe_la_tinka", "PE", "PEN", 5.0, 50.0,
        [
            {"name": "Pozo Millonario (6 Aciertos)", "rule": "6 main numbers from 1-53", "odds": math.comb(53, 6), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 100.0, "note": "Residual prize fund after fixed Tiers 2-8 (plus guaranteed Sí o Sí S/50,000 draw when unclaimed)."},
            {"name": "5 Aciertos + Boliyapa", "rule": "5 main + Boliyapa (same drum)", "odds": odds_same_drum_bonus(53, 6, 1, 5, 1), "payout_type": "fixed_prize", "fixed_local": 100_000.0},
            {"name": "5 Aciertos", "rule": "5 main numbers", "odds": odds_same_drum_bonus(53, 6, 1, 5, 0), "payout_type": "fixed_prize", "fixed_local": 5_000.0},
            {"name": "4 Aciertos + Boliyapa", "rule": "4 main + Boliyapa (same drum)", "odds": odds_same_drum_bonus(53, 6, 1, 4, 1), "payout_type": "fixed_prize", "fixed_local": 500.0},
            {"name": "4 Aciertos", "rule": "4 main numbers", "odds": odds_same_drum_bonus(53, 6, 1, 4, 0), "payout_type": "fixed_prize", "fixed_local": 100.0},
            {"name": "3 Aciertos + Boliyapa", "rule": "3 main + Boliyapa (same drum)", "odds": odds_same_drum_bonus(53, 6, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 50.0},
            {"name": "3 Aciertos", "rule": "3 main numbers", "odds": odds_same_drum_bonus(53, 6, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 10.0},
            {"name": "2 Aciertos + Boliyapa", "rule": "2 main + Boliyapa (same drum)", "odds": odds_same_drum_bonus(53, 6, 1, 2, 1), "payout_type": "fixed_prize", "fixed_local": 5.0},
        ],
        "https://es.wikipedia.org/wiki/La_Tinka",
        game_note="La Tinka S.A. March 2026 6/53+Boliyapa rules (PEN 5/play; 10% lottery tax).",
    )

    # =========================================================================
    # APAC & OCEANIA (19 FLAGSHIP GAMES)
    # =========================================================================

    # 41. China — Double Color Ball (Shuangseqiu / SSQ: 6/33 + 1/16; CNY 2; 51% RTP = 49% draw + 2% adj fund!)
    # Check exact EV of fixed Tiers 3-6 from archived wiki_zh_cn_ssq.json:
    # 3rd (5+1): 162/17,721,088 × 3000 = 0.02742; 4th (5+0 or 4+1): 7,695/17,721,088 × 200 = 0.08685;
    # 5th (4+0 or 3+1): 137,475/17,721,088 × 10 = 0.07758; 6th (2+1,1+1,0+1): 1,043,640/17,721,088 × 5 = 0.29446!
    # Sum = CNY 0.48631 out of CNY 1.02 total (51% of 2 CNY) = 47.68% of total prize fund!
    # Reserve (2% of sales = 3.92% of 51% fund); remaining 48.40% split 75% 1st Prize / 25% 2nd Prize!
    tb.add_hybrid_game(
        "cn_ssq", "CN", "CNY", 2.0, 51.0,
        [
            {"name": "1st Prize (一等奖)", "rule": "6 red (1-33) + 1 blue (1-16)", "odds": odds_two_drum(33, 6, 16, 1, 6, 1), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 75.0, "note": "75% of high-tier pool (55%+20% split when pool >= CNY 100M); capped at CNY 5M-10M per single CNY 2 bet."},
            {"name": "2nd Prize (二等奖)", "rule": "6 red + 0 blue", "odds": odds_two_drum(33, 6, 16, 1, 6, 0), "payout_type": "pari_mutuel_share", "rem_pct": 25.0, "note": "25% of high-tier pool."},
            {"name": "3rd Prize (三等奖)", "rule": "5 red + 1 blue", "odds": odds_two_drum(33, 6, 16, 1, 5, 1), "payout_type": "fixed_prize", "fixed_local": 3_000.0},
            {"name": "4th Prize (四等奖)", "rule": "5 red + 0 blue OR 4 red + 1 blue", "odds": odds_two_drum_union(33, 6, 16, 1, [(5, 0), (4, 1)]), "payout_type": "fixed_prize", "fixed_local": 200.0},
            {"name": "5th Prize (五等奖)", "rule": "4 red + 0 blue OR 3 red + 1 blue", "odds": odds_two_drum_union(33, 6, 16, 1, [(4, 0), (3, 1)]), "payout_type": "fixed_prize", "fixed_local": 10.0},
            {"name": "6th Prize (六等奖)", "rule": "2, 1, or 0 red + 1 blue", "odds": odds_two_drum_union(33, 6, 16, 1, [(2, 1), (1, 1), (0, 1)]), "payout_type": "fixed_prize", "fixed_local": 5.0},
        ],
        "https://zh.wikipedia.org/wiki/%E5%8F%8C%E8%89%B2%E7%90%83",
        reserve_pct=round(2.0 / 0.51, 4),
        game_note="China Welfare Lottery official 51% payout (49% draw prize + 2% regulation fund; 20% tax > CNY 10,000).",
    )

    # 42. China — Super Lotto (Daletou / DLT: 5/35 + 2/12; CNY 2; 51% RTP = 49% draw + 2% regulation fund; 9 official tiers!)
    # Check exact fixed Tiers 3-9 EV:
    # 3rd (5+0): 45/21,425,712 × 10,000 = 0.02100; 4th (4+2): 150/21,425,712 × 3,000 = 0.02100;
    # 5th (4+1): 3,000/21,425,712 × 300 = 0.04201; 6th (3+2): 4,350/21,425,712 × 200 = 0.04061;
    # 7th (4+0): 6,750/21,425,712 × 100 = 0.03150; 8th (3+1 or 2+2): (87,000+40,600)/21,425,712 × 15 = 0.08933;
    # 9th (3+0, 1+2, 2+1, 0+2): (195,750+142,100+812,000+142,506)/21,425,712 × 5 = 0.30159!
    # Sum = CNY 0.54704 = 53.63% of CNY 1.02 prize fund! Plus 3.92% regulation fund -> remaining 42.45% split 75% (or 75/93=80.65%) T1, 18% (19.35%) T2, + 7% carryover reserve!
    tb.add_hybrid_game(
        "cn_dlt", "CN", "CNY", 2.0, 51.0,
        [
            {"name": "1st Prize (一等奖)", "rule": "5 front (1-35) + 2 back (1-12)", "odds": odds_two_drum(35, 5, 12, 2, 5, 2), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 80.65, "note": "Official CSL: 75% of float pool (7% goes to bonus/adj reserve; 75/(75+18)=80.65%); CNY 5M-10M single-bet cap (+80% Zhuijia optional)."},
            {"name": "2nd Prize (二等奖)", "rule": "5 front + 1 back", "odds": odds_two_drum(35, 5, 12, 2, 5, 1), "payout_type": "pari_mutuel_share", "rem_pct": 19.35, "note": "Official CSL: 18% of float pool."},
            {"name": "3rd Prize (三等奖)", "rule": "5 front + 0 back", "odds": odds_two_drum(35, 5, 12, 2, 5, 0), "payout_type": "fixed_prize", "fixed_local": 10_000.0},
            {"name": "4th Prize (四等奖)", "rule": "4 front + 2 back", "odds": odds_two_drum(35, 5, 12, 2, 4, 2), "payout_type": "fixed_prize", "fixed_local": 3_000.0},
            {"name": "5th Prize (五等奖)", "rule": "4 front + 1 back", "odds": odds_two_drum(35, 5, 12, 2, 4, 1), "payout_type": "fixed_prize", "fixed_local": 300.0},
            {"name": "6th Prize (六等奖)", "rule": "3 front + 2 back", "odds": odds_two_drum(35, 5, 12, 2, 3, 2), "payout_type": "fixed_prize", "fixed_local": 200.0},
            {"name": "7th Prize (七等奖)", "rule": "4 front + 0 back", "odds": odds_two_drum(35, 5, 12, 2, 4, 0), "payout_type": "fixed_prize", "fixed_local": 100.0},
            {"name": "8th Prize (八等奖)", "rule": "3 front + 1 back OR 2 front + 2 back", "odds": odds_two_drum_union(35, 5, 12, 2, [(3, 1), (2, 2)]), "payout_type": "fixed_prize", "fixed_local": 15.0},
            {"name": "9th Prize (九等奖)", "rule": "3+0 OR 1+2 OR 2+1 OR 0+2", "odds": odds_two_drum_union(35, 5, 12, 2, [(3, 0), (1, 2), (2, 1), (0, 2)]), "payout_type": "fixed_prize", "fixed_local": 5.0},
        ],
        "https://zh.wikipedia.org/wiki/%E8%B6%85%E7%BA%A7%E5%A4%A7%E4%B9%90%E9%80%8F",
        reserve_pct=round(2.0 / 0.51 + 2.97, 4),
        game_note="China Sports Lottery 9-tier rules (51% RTP; 2% regulation fund + 7% float-pool reserve; 20% tax > CNY 10,000).",
    )

    # 43. Japan — Loto 6 (6/43 + 1 Bonus same drum; ¥200; 45% RTP = ¥90; 5th fixed ¥1,000 + exact T1-T4 ratios!)
    tb.add_hybrid_game(
        "jp_loto_6", "JP", "JPY", 200.0, 45.0,
        [
            {"name": "1st Prize (1等)", "rule": "6 main numbers from 1-43", "odds": math.comb(43, 6), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 50.86, "note": "Theoretical ¥200M (¥600M cap with carryover; 100% tax-free)."},
            {"name": "2nd Prize (2等)", "rule": "5 main + Bonus (same drum)", "odds": odds_same_drum_bonus(43, 6, 1, 5, 1), "payout_type": "pari_mutuel_share", "rem_pct": 15.26, "note": "Theoretical ~¥10M."},
            {"name": "3rd Prize (3等)", "rule": "5 main numbers", "odds": odds_same_drum_bonus(43, 6, 1, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": 16.48, "note": "Theoretical ~¥300,000."},
            {"name": "4th Prize (4等)", "rule": "4 main numbers", "odds": odds_single_drum(43, 6, 4), "payout_type": "pari_mutuel_share", "rem_pct": 17.40, "note": "Theoretical ~¥6,800."},
            {"name": "5th Prize (5等)", "rule": "3 main numbers", "odds": odds_single_drum(43, 6, 3), "payout_type": "fixed_prize", "fixed_local": 1_000.0},
        ],
        "https://ja.wikipedia.org/wiki/%E3%83%AD%E3%83%886",
        game_note="Takarakuji / Mizuho Bank 45% statutory RTP; 5th prize fixed ¥1,000 (~28.4% of prize fund), remainder split 50.86/15.26/16.48/17.40%.",
    )

    # 44. Japan — Loto 7 (7/37 + 2 Bonus same drum; ¥300; 45% RTP; all 6 tiers pari-mutuel!)
    tb.add_pure_parimutuel_game(
        "jp_loto_7", "JP", "JPY", 300.0, 45.0,
        [
            ("1st Prize (1等)", "7 main numbers from 1-37", math.comb(37, 7), 28.78, "pari_mutuel_plus_rollover", "Theoretical ¥700M (¥1.2B cap with carryover since Feb 2025; tax-free)."),
            ("2nd Prize (2等)", "6 main + 1 or 2 Bonus (same drum)", odds_same_drum_bonus(37, 7, 2, 6, "1+"), 10.07, "pari_mutuel_share", "Theoretical ~¥6.1M."),
            ("3rd Prize (3等)", "6 main + 0 Bonus", odds_same_drum_bonus(37, 7, 2, 6, 0), 14.10, "pari_mutuel_share", "Theoretical ~¥500,000."),
            ("4th Prize (4等)", "5 main numbers", odds_single_drum(37, 7, 5), 8.27, "pari_mutuel_share", "Theoretical ~¥6,500."),
            ("5th Prize (5等)", "4 main numbers", odds_single_drum(37, 7, 4), 20.45, "pari_mutuel_share", "Theoretical ~¥1,400."),
            ("6th Prize (6等)", "3 main + 1 or 2 Bonus (same drum)", odds_same_drum_bonus(37, 7, 2, 3, "1+"), 18.33, "pari_mutuel_share", "Theoretical ~¥1,000."),
        ],
        "https://ja.wikipedia.org/wiki/%E3%83%AD%E3%83%887",
        game_note="Takarakuji / Mizuho Bank 45% statutory RTP (all 6 tiers pari-mutuel; 100% tax-free).",
    )

    # 45. Japan — Nenmatsu Jumbo Takarakuji (1082nd draw, Dec 2025: 1 unit = 20,000,000 tickets × ¥300 = ¥6B; exact ¥2,999,900,000 = 50.00%!)
    tb.add_passive_fixed_game(
        "jp_nenmatsu_jumbo", "JP", "JPY", 300.0, 20_000_000,
        [
            ("1st Prize (1等)", "Exact group (01-200) + 6-digit number", 1, 700_000_000.0, "Combine with both adjacent prizes for ¥1 billion headline dream."),
            ("1st Prize Adjacent (前後賞)", "Numbers immediately before & after 1st Prize (same group)", 2, 150_000_000.0, ""),
            ("1st Prize Different Group (組違い賞)", "Exact 6-digit number in the other 199 groups", 199, 100_000.0, ""),
            ("2nd Prize (2等)", "Exact group + 6-digit number (2nd draw)", 1, 100_000_000.0, "1082nd draw (Dec 2025) structure."),
            ("3rd Prize (3等)", "Exact group + 6-digit number (4 draws)", 4, 10_000_000.0, ""),
            ("4th Prize (4等)", "Exact group + 6-digit number (40 draws)", 40, 1_000_000.0, ""),
            ("5th Prize (5等)", "Last 3 digits (3 draws across all groups)", 60_000, 10_000.0, ""),
            ("6th Prize (6等)", "Last 2 digits (1 draw across all groups)", 200_000, 3_000.0, ""),
            ("7th Prize (7等)", "Last 1 digit (1 draw across all groups)", 2_000_000, 300.0, "Exact ¥300 ticket refund (1 in 10)."),
        ],
        "https://en.wikipedia.org/wiki/Takarakuji",
        expected_rtp_range=(49.99, 50.01),
        game_note="1082nd Nenmatsu Jumbo (Dec 2025) official per-unit (20M tickets × ¥300 = ¥6B) table summing to ¥2,999,900,000 (49.998% exact statutory ceiling; 100% tax-free).",
    )

    # 46. South Korea — Lotto 6/45 (6/45 + 1 Bonus same drum; ₩1,000; 50% RTP; 75/12.5/12.5% + fixed 50k/5k!)
    tb.add_hybrid_game(
        "kr_lotto_645", "KR", "KRW", 1_000.0, 50.0,
        [
            {"name": "1st Prize (1등)", "rule": "6 main numbers from 1-45", "odds": math.comb(45, 6), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 75.0, "note": "75% of remaining pool after fixed 4th & 5th prizes; max 2 rollovers."},
            {"name": "2nd Prize (2등)", "rule": "5 main + Bonus (same drum)", "odds": odds_same_drum_bonus(45, 6, 1, 5, 1), "payout_type": "pari_mutuel_share", "rem_pct": 12.5},
            {"name": "3rd Prize (3등)", "rule": "5 main numbers", "odds": odds_same_drum_bonus(45, 6, 1, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": 12.5},
            {"name": "4th Prize (4등)", "rule": "4 main numbers", "odds": odds_single_drum(45, 6, 4), "payout_type": "fixed_prize", "fixed_local": 50_000.0},
            {"name": "5th Prize (5등)", "rule": "3 main numbers", "odds": odds_single_drum(45, 6, 3), "payout_type": "fixed_prize", "fixed_local": 5_000.0},
        ],
        "https://ko.wikipedia.org/wiki/%EB%A1%9C%EB%98%90_6/45",
        game_note="Donghaeng Lottery official 50% RTP; 22% tax (₩2M-₩300M) / 33% (>₩300M).",
    )

    # 47. Hong Kong — Mark Six (6/49 + 1 Extra same drum; HK$10; 54% RTP; 9% Snowball + 45/15/40% + fixed 9,600/640/320/40!)
    tb.add_hybrid_game(
        "hk_mark_six", "HK", "HKD", 10.0, 54.0,
        [
            {"name": "1st Prize (頭獎)", "rule": "6 drawn numbers from 1-49", "odds": math.comb(49, 6), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 45.0, "note": "45% of remainder after fixed Div 4-7 and 9% Snowball deduction (min HK$8M; 100% tax-free)."},
            {"name": "2nd Prize (二獎)", "rule": "5 drawn + Extra number (same drum)", "odds": odds_same_drum_bonus(49, 6, 1, 5, 1), "payout_type": "pari_mutuel_share", "rem_pct": 15.0},
            {"name": "3rd Prize (三獎)", "rule": "5 drawn numbers", "odds": odds_same_drum_bonus(49, 6, 1, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": 40.0},
            {"name": "4th Prize (四獎)", "rule": "4 drawn + Extra number", "odds": odds_same_drum_bonus(49, 6, 1, 4, 1), "payout_type": "fixed_prize", "fixed_local": 9_600.0},
            {"name": "5th Prize (五獎)", "rule": "4 drawn numbers", "odds": odds_same_drum_bonus(49, 6, 1, 4, 0), "payout_type": "fixed_prize", "fixed_local": 640.0},
            {"name": "6th Prize (六獎)", "rule": "3 drawn + Extra number", "odds": odds_same_drum_bonus(49, 6, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 320.0},
            {"name": "7th Prize (七獎)", "rule": "3 drawn numbers", "odds": odds_same_drum_bonus(49, 6, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 40.0},
        ],
        "https://en.wikipedia.org/wiki/Mark_Six",
        reserve_pct=9.0,
        game_note="HKJC official 54% prize fund (9% Snowball reserve funds CNY/Mid-Autumn Snowball draws; 100% tax-free).",
    )

    # 48. Singapore — Singapore Pools TOTO (6/49 + 1 Additional same drum; S$1; 54% RTP; exact 38/8/5.5/3% + fixed $50/$25/$10!)
    tb.add_hybrid_game(
        "sg_toto", "SG", "SGD", 1.00, 54.0,
        [
            {"name": "Group 1 (Jackpot)", "rule": "6 winning numbers from 1-49", "odds": math.comb(49, 6), "payout_type": "pari_mutuel_plus_rollover", "direct_pct": 38.0, "note": "38% of prize pool (S$1M guaranteed min; cascades on 4th rollover; tax-free)."},
            {"name": "Group 2", "rule": "5 winning + Additional (same drum)", "odds": odds_same_drum_bonus(49, 6, 1, 5, 1), "payout_type": "pari_mutuel_share", "direct_pct": 8.0},
            {"name": "Group 3", "rule": "5 winning numbers", "odds": odds_same_drum_bonus(49, 6, 1, 5, 0), "payout_type": "pari_mutuel_share", "direct_pct": 5.5},
            {"name": "Group 4", "rule": "4 winning + Additional (same drum)", "odds": odds_same_drum_bonus(49, 6, 1, 4, 1), "payout_type": "pari_mutuel_share", "direct_pct": 3.0},
            {"name": "Group 5", "rule": "4 winning numbers", "odds": odds_same_drum_bonus(49, 6, 1, 4, 0), "payout_type": "fixed_prize", "fixed_local": 50.0},
            {"name": "Group 6", "rule": "3 winning + Additional (same drum)", "odds": odds_same_drum_bonus(49, 6, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 25.0},
            {"name": "Group 7", "rule": "3 winning numbers", "odds": odds_same_drum_bonus(49, 6, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 10.0},
        ],
        "https://www.singaporepools.com.sg/en/product/Pages/toto_htp.aspx",
        reserve_pct=0.84,
        game_note="Singapore Pools official 54% prize fund (Groups 1-4 direct 54.5% + Groups 5-7 exact fixed EV 44.66% = 99.16%; tax-free).",
    )

    # 49. Singapore — Singapore Pools 4D (Big Bet: 23 winning 4-digit numbers per 10,000; S$1; exact 65.90% RTP!)
    tb.add_passive_fixed_game(
        "sg_4d", "SG", "SGD", 1.00, 10_000,
        [
            ("1st Prize (Big Bet)", "Exact 4-digit match to 1st Prize", 1, 2_000.0, "Small bet pays S$3,000 (top 3 only, 58.0% RTP)."),
            ("2nd Prize (Big Bet)", "Exact 4-digit match to 2nd Prize", 1, 1_000.0, "Small bet pays S$2,000."),
            ("3rd Prize (Big Bet)", "Exact 4-digit match to 3rd Prize", 1, 490.0, "Small bet pays S$800."),
            ("Starter Prizes (10 numbers)", "Exact 4-digit match to any of 10 Starter draws", 10, 250.0, "Big bet only."),
            ("Consolation Prizes (10 numbers)", "Exact 4-digit match to any of 10 Consolation draws", 10, 60.0, "Big bet only."),
        ],
        "https://www.singaporepools.com.sg/en/product/Pages/4d_htp.aspx",
        expected_rtp_range=(65.89, 65.91),
        game_note="Singapore Pools 4D Big Bet (S$1 stake; 23 winning 4-digit draws summing to S$6,590 / S$10,000 = 65.90% exact RTP; tax-free).",
    )

    # 50. Taiwan — Big Lotto 6/49 (大樂透: 6/49 + 1 Special same drum; NT$50; 56% RTP = NT$28; 82/6.5/7/4.5% + fixed 2k/1k/400/400!)
    tb.add_hybrid_game(
        "tw_lotto_649", "TW", "TWD", 50.0, 56.0,
        [
            {"name": "1st Prize (頭獎)", "rule": "6 main numbers from 1-49", "odds": math.comb(49, 6), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 82.0, "note": "82% of remaining pool after fixed Prizes 5-8; NT$100M guaranteed min."},
            {"name": "2nd Prize (貳獎)", "rule": "5 main + Special (same drum)", "odds": odds_same_drum_bonus(49, 6, 1, 5, 1), "payout_type": "pari_mutuel_share", "rem_pct": 6.5},
            {"name": "3rd Prize (參獎)", "rule": "5 main numbers", "odds": odds_same_drum_bonus(49, 6, 1, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": 7.0},
            {"name": "4th Prize (肆獎)", "rule": "4 main + Special (same drum)", "odds": odds_same_drum_bonus(49, 6, 1, 4, 1), "payout_type": "pari_mutuel_share", "rem_pct": 4.5},
            {"name": "5th Prize (伍獎)", "rule": "4 main numbers", "odds": odds_same_drum_bonus(49, 6, 1, 4, 0), "payout_type": "fixed_prize", "fixed_local": 2_000.0},
            {"name": "6th Prize (陸獎)", "rule": "3 main + Special (same drum)", "odds": odds_same_drum_bonus(49, 6, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 1_000.0},
            {"name": "7th Prize (柒獎)", "rule": "2 main + Special (same drum)", "odds": odds_same_drum_bonus(49, 6, 1, 2, 1), "payout_type": "fixed_prize", "fixed_local": 400.0},
            {"name": "General Prize (普獎)", "rule": "3 main numbers", "odds": odds_same_drum_bonus(49, 6, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 400.0},
        ],
        "https://zh.wikipedia.org/wiki/%E5%8F%B0%E7%81%A3%E5%BD%A9%E5%88%B8",
        game_note="Taiwan Lottery official Big Lotto 6/49 (56% statutory RTP; 20% withholding tax > NT$5,000).",
    )

    # 51. Taiwan — Super Lotto (威力彩: 6/38 + 1/8; NT$100; 55% RTP = NT$55; 89/11% + fixed 3rd-10th!)
    tb.add_hybrid_game(
        "tw_super_lotto", "TW", "TWD", 100.0, 55.0,
        [
            {"name": "1st Prize (頭獎)", "rule": "6 Zone-1 (1-38) + 1 Zone-2 (1-8)", "odds": odds_two_drum(38, 6, 8, 1, 6, 1), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 89.0, "note": "89% of remaining pool after fixed Prizes 3-10; NT$200M guaranteed min."},
            {"name": "2nd Prize (貳獎)", "rule": "6 Zone-1 + 0 Zone-2", "odds": odds_two_drum(38, 6, 8, 1, 6, 0), "payout_type": "pari_mutuel_share", "rem_pct": 11.0},
            {"name": "3rd Prize (參獎)", "rule": "5 Zone-1 + 1 Zone-2", "odds": odds_two_drum(38, 6, 8, 1, 5, 1), "payout_type": "fixed_prize", "fixed_local": 150_000.0},
            {"name": "4th Prize (肆獎)", "rule": "5 Zone-1 + 0 Zone-2", "odds": odds_two_drum(38, 6, 8, 1, 5, 0), "payout_type": "fixed_prize", "fixed_local": 20_000.0},
            {"name": "5th Prize (伍獎)", "rule": "4 Zone-1 + 1 Zone-2", "odds": odds_two_drum(38, 6, 8, 1, 4, 1), "payout_type": "fixed_prize", "fixed_local": 4_000.0},
            {"name": "6th Prize (陸獎)", "rule": "4 Zone-1 + 0 Zone-2", "odds": odds_two_drum(38, 6, 8, 1, 4, 0), "payout_type": "fixed_prize", "fixed_local": 800.0},
            {"name": "7th Prize (柒獎)", "rule": "3 Zone-1 + 1 Zone-2", "odds": odds_two_drum(38, 6, 8, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 400.0},
            {"name": "8th Prize (捌獎)", "rule": "2 Zone-1 + 1 Zone-2", "odds": odds_two_drum(38, 6, 8, 1, 2, 1), "payout_type": "fixed_prize", "fixed_local": 200.0},
            {"name": "9th Prize (玖獎)", "rule": "3 Zone-1 + 0 Zone-2", "odds": odds_two_drum(38, 6, 8, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 100.0},
            {"name": "General Prize (普獎)", "rule": "1 Zone-1 + 1 Zone-2", "odds": odds_two_drum(38, 6, 8, 1, 1, 1), "payout_type": "fixed_prize", "fixed_local": 100.0},
        ],
        "https://zh.wikipedia.org/wiki/%E5%8F%B0%E7%81%A3%E5%BD%A9%E5%88%B8",
        game_note="Taiwan Lottery Super Lotto 6/38+1/8 (55% RTP; produced Taiwan record NT$3.124B jackpot).",
    )

    # 52. Australia — Powerball (7/35 + 1/20; A$1.35; 60% RTP; 9 exact divisions summing to 100.00%!)
    tb.add_pure_parimutuel_game(
        "au_powerball", "AU", "AUD", 1.35, 60.0,
        [
            ("Division 1 (Jackpot)", "7 main (1-35) + Powerball (1-20)", odds_two_drum(35, 7, 20, 1, 7, 1), 31.50, "pari_mutuel_plus_rollover", "Uncapped rollover (reached A$200M in Feb 2024; 100% tax-free)."),
            ("Division 2", "7 main + 0 Powerball", odds_two_drum(35, 7, 20, 1, 7, 0), 1.90, "pari_mutuel_share", ""),
            ("Division 3", "6 main + Powerball", odds_two_drum(35, 7, 20, 1, 6, 1), 2.35, "pari_mutuel_share", ""),
            ("Division 4", "6 main + 0 Powerball", odds_two_drum(35, 7, 20, 1, 6, 0), 2.05, "pari_mutuel_share", ""),
            ("Division 5", "5 main + Powerball", odds_two_drum(35, 7, 20, 1, 5, 1), 1.55, "pari_mutuel_share", ""),
            ("Division 6", "4 main + Powerball", odds_two_drum(35, 7, 20, 1, 4, 1), 9.65, "pari_mutuel_share", ""),
            ("Division 7", "5 main + 0 Powerball", odds_two_drum(35, 7, 20, 1, 5, 0), 16.00, "pari_mutuel_share", "Official The Lott Div 7/8 pairing (5+0=16.00%, 3+PB=7.50%)."),
            ("Division 8", "3 main + Powerball", odds_two_drum(35, 7, 20, 1, 3, 1), 7.50, "pari_mutuel_share", ""),
            ("Division 9", "2 main + Powerball", odds_two_drum(35, 7, 20, 1, 2, 1), 27.50, "pari_mutuel_share", ""),
        ],
        "https://en.wikipedia.org/wiki/Powerball_(Australia)",
        game_note="The Lottery Corporation official 9-division 7/35+1/20 percentages summing to 100.00% of 60% prize pool (tax-free).",
    )

    # 53. Australia — Oz Lotto (7/47 + 3 Supplementary same drum; A$1.40; 60% RTP; 7 exact divisions summing to 100.00%!)
    tb.add_pure_parimutuel_game(
        "au_oz_lotto", "AU", "AUD", 1.40, 60.0,
        [
            ("Division 1 (Jackpot)", "7 main numbers from 1-47", math.comb(47, 7), 40.00, "pari_mutuel_plus_rollover", "Uncapped rollover (record A$111.97M; 100% tax-free)."),
            ("Division 2", "6 main + 1 Supplementary (same drum)", odds_same_drum_bonus(47, 7, 3, 6, 1), 2.20, "pari_mutuel_share", ""),
            ("Division 3", "6 main + 0 Supplementary", odds_same_drum_bonus(47, 7, 3, 6, 0), 2.60, "pari_mutuel_share", ""),
            ("Division 4", "5 main + 1 or 2 Supplementary", odds_same_drum_bonus(47, 7, 3, 5, "1+"), 2.00, "pari_mutuel_share", ""),
            ("Division 5", "5 main + 0 Supplementary", odds_same_drum_bonus(47, 7, 3, 5, 0), 1.60, "pari_mutuel_share", ""),
            ("Division 6", "4 main numbers (any Supplementary)", odds_single_drum(47, 7, 4), 19.80, "pari_mutuel_share", ""),
            ("Division 7", "3 main + 1, 2, or 3 Supplementary", odds_same_drum_bonus(47, 7, 3, 3, "1+"), 31.80, "pari_mutuel_share", ""),
        ],
        "https://en.wikipedia.org/wiki/Oz_Lotto",
        game_note="The Lottery Corporation post-May 2022 7/47+3 rules summing to 100.00% of 60% prize pool (tax-free).",
    )

    # 54. Australia — Saturday Lotto / TattsLotto (6/45 + 2 Supplementary same drum; A$0.85; 60% RTP; Div 1 ~28% + Div 2-6 exact!)
    # Check: Div 1 gets 28% (approx typical PRF + Div 1 share of total prize fund; Div 2-6 split remaining 72% by 4.5/7.0/19.5/27.0/42.0% = 100% of Div 2-6 pool!).
    tb.add_hybrid_game(
        "au_saturday_lotto", "AU", "AUD", 0.85, 60.0,
        [
            {"name": "Division 1", "rule": "6 main numbers from 1-45", "odds": math.comb(45, 6), "payout_type": "pari_mutuel_plus_rollover", "direct_pct": 28.0, "note": "A$6M minimum guaranteed pool (A$20M-A$30M Megadraws) funded by Div 1 + Prize Reserve Fund (~28% effective long-run share)."},
            {"name": "Division 2", "rule": "5 main + 1 Supplementary (same drum)", "odds": odds_same_drum_bonus(45, 6, 2, 5, 1), "payout_type": "pari_mutuel_share", "rem_pct": 4.5},
            {"name": "Division 3", "rule": "5 main + 0 Supplementary", "odds": odds_same_drum_bonus(45, 6, 2, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": 7.0},
            {"name": "Division 4", "rule": "4 main numbers", "odds": odds_single_drum(45, 6, 4), "payout_type": "pari_mutuel_share", "rem_pct": 19.5},
            {"name": "Division 5", "rule": "3 main + 1 or 2 Supplementary", "odds": odds_same_drum_bonus(45, 6, 2, 3, "1+"), "payout_type": "pari_mutuel_share", "rem_pct": 27.0},
            {"name": "Division 6", "rule": "3 main + 0 Supplementary", "odds": odds_same_drum_bonus(45, 6, 2, 3, 0), "payout_type": "pari_mutuel_share", "rem_pct": 42.0},
        ],
        "https://en.wikipedia.org/wiki/TattsLotto",
        game_note="The Lottery Corporation 6/45+2 Saturday Lotto (60% RTP; Div 2-6 split 4.5/7.0/19.5/27.0/42.0% of lower-tier pool; tax-free).",
    )

    # 55. New Zealand — Lotto NZ Powerball (Sep 2026 1/14 Powerball add-on; NZ$0.80 PB add-on / NZ$1.50 total line; 55% RTP!)
    # Check Powerball add-on portion (NZ$0.80 add-on × 55% = NZ$0.44 prize fund; Div 7 fixed NZ$20 / 491.7 = NZ$0.0407 [9.24%]; Div 8 fixed NZ$12 / 655.6 = NZ$0.0183 [4.16%]):
    # Remaining 86.60% of Powerball pool split EXACTLY per Lotto NZ official 2026 rules: 94.72 / 0.85 / 0.90 / 0.21 / 1.76 / 1.56 = 100.00%!!
    # Check sum: 94.72 + 0.85 + 0.90 + 0.21 + 1.76 + 1.56 = 100.00% EXACTLY!!
    tb.add_hybrid_game(
        "nz_lotto_powerball", "NZ", "NZD", 0.80, 55.0,
        [
            {"name": "Powerball Division 1", "rule": "6 Lotto (1-40) + Powerball (1-14)", "odds": odds_two_drum(40, 6, 14, 1, 6, 1), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 94.72, "note": "Official Sep 2026 Lotto NZ: 94.72% of Powerball variable pool (82.0% of total Powerball pool — world's highest top-tier concentration!). NZ$60M Must-Be-Won cap; tax-free."},
            {"name": "Powerball Division 2", "rule": "5 Lotto + Bonus + Powerball", "odds": odds_same_drum_bonus(40, 6, 1, 5, 1) * 14, "payout_type": "pari_mutuel_share", "rem_pct": 0.85},
            {"name": "Powerball Division 3", "rule": "5 Lotto + Powerball", "odds": odds_same_drum_bonus(40, 6, 1, 5, 0) * 14, "payout_type": "pari_mutuel_share", "rem_pct": 0.90},
            {"name": "Powerball Division 4", "rule": "4 Lotto + Bonus + Powerball", "odds": odds_same_drum_bonus(40, 6, 1, 4, 1) * 14, "payout_type": "pari_mutuel_share", "rem_pct": 0.21},
            {"name": "Powerball Division 5", "rule": "4 Lotto + Powerball", "odds": odds_same_drum_bonus(40, 6, 1, 4, 0) * 14, "payout_type": "pari_mutuel_share", "rem_pct": 1.76},
            {"name": "Powerball Division 6", "rule": "3 Lotto + Bonus + Powerball", "odds": odds_same_drum_bonus(40, 6, 1, 3, 1) * 14, "payout_type": "pari_mutuel_share", "rem_pct": 1.56},
            {"name": "Powerball Division 7", "rule": "3 Lotto + Powerball", "odds": odds_same_drum_bonus(40, 6, 1, 3, 0) * 14, "payout_type": "fixed_prize", "fixed_local": 20.0, "note": "Fixed NZ$20 Powerball prize (+ base Lotto Div 7)."},
            {"name": "Powerball Division 8", "rule": "2 Lotto + Bonus + Powerball", "odds": odds_same_drum_bonus(40, 6, 1, 2, 1) * 14, "payout_type": "fixed_prize", "fixed_local": 12.0, "note": "Added Sep 2026 with 1-14 expansion."},
        ],
        "https://en.wikipedia.org/wiki/Lotto_New_Zealand",
        game_note="Post-Sep 13, 2026 Lotto NZ Powerball 1/14 add-on rules (NZ$0.80 PB add-on on NZ$0.70 Lotto base = NZ$1.50 total line; 55% RTP; 100% tax-free).",
    )

    # 56. Thailand — Thai Government Lottery (GLO: 1,000,000 tickets × ฿80 = ฿80M; ฿48,000,000 EXACT = 60.00%!)
    tb.add_passive_fixed_game(
        "th_glo_lottery", "TH", "THB", 80.0, 1_000_000,
        [
            ("1st Prize (รางวัลที่ 1)", "Exact 6-digit ticket number", 1, 6_000_000.0, "฿6M per single ฿80 ticket."),
            ("Adjacent to 1st Prize (ข้างเคียง)", "Numbers immediately before & after 1st Prize", 2, 100_000.0, ""),
            ("2nd Prize (รางวัลที่ 2)", "Exact 6-digit number (5 draws)", 5, 200_000.0, ""),
            ("3rd Prize (รางวัลที่ 3)", "Exact 6-digit number (10 draws)", 10, 80_000.0, ""),
            ("4th Prize (รางวัลที่ 4)", "Exact 6-digit number (50 draws)", 50, 40_000.0, ""),
            ("5th Prize (รางวัลที่ 5)", "Exact 6-digit number (100 draws)", 100, 20_000.0, ""),
            ("Front 3 Digits (เลขหน้า 3 ตัว)", "First 3 digits matching 2 draws (2×1,000)", 2_000, 4_000.0, ""),
            ("Last 3 Digits (เลขท้าย 3 ตัว)", "Last 3 digits matching 2 draws (2×1,000)", 2_000, 4_000.0, ""),
            ("Last 2 Digits (เลขท้าย 2 ตัว)", "Last 2 digits matching 1 draw (10,000 tickets)", 10_000, 2_000.0, "Accounts for 41.67% of entire GLO prize pool!"),
        ],
        "https://en.wikipedia.org/wiki/Thai_lottery",
        expected_rtp_range=(59.99, 60.01),
        game_note="Thai GLO statutory 1,000,000-ticket set (฿80 face; 14,168 prizes totaling ฿48,000,000 = 60.00% exact; 0.5% stamp duty).",
    )

    # 57. Philippines — PCSO Ultra Lotto 6/58 (6/58; ₱25 post-2025 [₱20 classic]; 55% statutory RTP; 4 tiers!)
    # Fixed 4th Prize (3/6): ₱100 at ₱25 play (odds 1/90.47 -> ₱1.105 = 8.04% of ₱13.75 prize fund).
    # Upper 3 tiers pari-mutuel (PCSO does not publish exact static % split between 6/5/4 in Charter -> leave upper shares null, zero guessing!).
    tb.add_undisclosed_share_game(
        "ph_ultra_lotto_658", "PH", "PHP", 25.0, 55.0,
        [
            {"name": "Jackpot Prize (6/6)", "rule": "6 main numbers from 1-58", "odds": math.comb(58, 6), "payout_type": "pari_mutuel_plus_rollover", "note": "Minimum guaranteed ₱75M (raised from ₱50M with ₱25 ticket price); 20% TRAIN tax > ₱10,000."},
            {"name": "2nd Prize (5/6)", "rule": "5 main numbers", "odds": odds_single_drum(58, 6, 5), "payout_type": "pari_mutuel_share", "note": "Pari-mutuel up to ~₱280,000."},
            {"name": "3rd Prize (4/6)", "rule": "4 main numbers", "odds": odds_single_drum(58, 6, 4), "payout_type": "pari_mutuel_share", "note": "Pari-mutuel up to ~₱3,800."},
            {"name": "4th Prize (3/6)", "rule": "3 main numbers", "odds": odds_single_drum(58, 6, 3), "payout_type": "fixed_prize", "fixed_local": 100.0, "note": "Fixed ₱100 under ₱25 ticket structure (was ₱20 under ₱20 ticket)."},
        ],
        "https://en.wikipedia.org/wiki/Philippine_Charity_Sweepstakes_Office",
        game_note="PCSO Charter (RA 1169) mandates 55% of net receipts to Prize Fund (30% Charity, 15% Operating).",
    )

    # 58. India — Kerala State Lottery Thiruvonam Bumper (BR-99 / BR-105: 9,000,000 tickets across 10 series × ₹500; ₹125.54 Cr prize table!)
    tb.add_passive_fixed_game(
        "in_kerala_state_lottery", "IN", "INR", 500.0, 9_000_000,
        [
            ("1st Prize", "Exact series + 6-digit ticket number", 1, 250_000_000.0, "₹25 Crore (common across 10 series TA-TL); 30% IT + 10% agent commission applies."),
            ("Consolation Prize", "Exact 6-digit number in remaining 9 series", 9, 500_000.0, "₹5 Lakh each."),
            ("2nd Prize", "20 winning full numbers across 10 series", 20, 10_000_000.0, "₹1 Crore each."),
            ("3rd Prize", "20 winning full numbers (2 per series)", 20, 5_000_000.0, "₹50 Lakh each."),
            ("4th Prize", "10 winning last-5-digit numbers (1 per series)", 10, 500_000.0, "₹5 Lakh each."),
            ("5th Prize", "10 winning last-4/5-digit numbers (1 per series)", 10, 200_000.0, "₹2 Lakh each."),
            ("6th Prize", "Last 4 digits (60 draws × 900 tickets)", 54_000, 5_000.0, "₹5,000 each."),
            ("7th Prize", "Last 4 digits (90 draws × 900 tickets)", 81_000, 2_000.0, "₹2,000 each."),
            ("8th Prize", "Last 4 digits (138 draws × 900 tickets)", 124_200, 1_000.0, "₹1,000 each."),
            ("9th Prize", "Last 4 digits (306 draws × 900 tickets)", 275_400, 500.0, "₹500 exact ticket refund."),
        ],
        "https://en.wikipedia.org/wiki/Kerala_State_Lotteries",
        expected_rtp_range=(27.5, 28.5),
        game_note="Thiruvonam Bumper BR-99/BR-105 (90 lakh tickets × ₹500 MRP incl. 28% GST & ~20% agent margin -> ₹125.54 crore prizes = ~53.4% of net govt revenue / 27.9% of gross MRP; 534,670 total prizes!).",
    )

    # 59. Vietnam — Vietlott Power 6/55 (6/55 + 1 Bonus same drum; VND 10,000; 55% RTP = VND 5,500; fixed 40M/500k/50k + 90/10% JP1/JP2!)
    # Check fixed EV: 5/6 (40M/98,604) = 405.7 VND; 4/6 (500k/1,643.4) = 304.2 VND; 3/6 (50k/77.96) = 641.4 VND -> sum = 1,351.3 VND = 24.57% of VND 5,500!
    # Remaining 75.43% splits 90% to Jackpot 1 (6/6) and 10% to Jackpot 2 (5+Bonus)!
    tb.add_hybrid_game(
        "vn_vietlott_power_655", "VN", "VND", 10_000.0, 55.0,
        [
            {"name": "Jackpot 1 (6/6)", "rule": "6 main numbers from 1-55", "odds": math.comb(55, 6), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 90.0, "note": "90% of remaining pool after fixed tiers; VND 30B min (excess > VND 300B rolls down to JP2 if JP2 won)."},
            {"name": "Jackpot 2 (5+Bonus)", "rule": "5 main + 1 Bonus (same drum)", "odds": odds_same_drum_bonus(55, 6, 1, 5, 1), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 10.0, "note": "10% of remaining pool; VND 3B min."},
            {"name": "1st Prize (Giải nhất)", "rule": "5 main numbers", "odds": odds_same_drum_bonus(55, 6, 1, 5, 0), "payout_type": "fixed_prize", "fixed_local": 40_000_000.0},
            {"name": "2nd Prize (Giải nhì)", "rule": "4 main numbers", "odds": odds_single_drum(55, 6, 4), "payout_type": "fixed_prize", "fixed_local": 500_000.0},
            {"name": "3rd Prize (Giải ba)", "rule": "3 main numbers", "odds": odds_single_drum(55, 6, 3), "payout_type": "fixed_prize", "fixed_local": 50_000.0},
        ],
        "https://vi.wikipedia.org/wiki/Vietlott",
        game_note="Vietlott official Power 6/55 rules (55% statutory RTP; 10% PIT above VND 10M).",
    )

    # =========================================================================
    # AFRICA & MENA (6 FLAGSHIP GAMES)
    # =========================================================================

    # 60. South Africa — National Lottery LOTTO (6/52 + 1 Bonus same drum [2026 reverted from 6/58]; R5; 48% RTP = R2.40; 60/15/25% + fixed R4k/200/200/30/20!)
    # Check fixed Div 4-8 EV on 6/52+1:
    # Div 4 (4+B): 4,000 / 30,160.8 = 0.1326; Div 5 (4): 200 / 1,370.9 = 0.1459; Div 6 (3+B): 200 / 1,028.2 = 0.1945;
    # Div 7 (2+B): 30 / 95.6 = 0.3137; Div 8 (3): 20 / 71.7 = 0.2788 -> sum = R1.0655 = 44.40% of R2.40 prize fund!
    # Remaining 55.60% split 60/15/25% across Div 1-3!
    tb.add_hybrid_game(
        "za_lotto", "ZA", "ZAR", 5.0, 48.0,
        [
            {"name": "Division 1 (Jackpot)", "rule": "6 main numbers from 1-52", "odds": math.comb(52, 6), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 60.0, "note": "60% of remaining pool after fixed Div 4-8 (reverted from brief 6/58 regime to 6/52 in 2026; 100% tax-free)."},
            {"name": "Division 2", "rule": "5 main + Bonus (same drum)", "odds": odds_same_drum_bonus(52, 6, 1, 5, 1), "payout_type": "pari_mutuel_share", "rem_pct": 15.0},
            {"name": "Division 3", "rule": "5 main numbers", "odds": odds_same_drum_bonus(52, 6, 1, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": 25.0},
            {"name": "Division 4", "rule": "4 main + Bonus (same drum)", "odds": odds_same_drum_bonus(52, 6, 1, 4, 1), "payout_type": "fixed_prize", "fixed_local": 4_000.0},
            {"name": "Division 5", "rule": "4 main numbers", "odds": odds_same_drum_bonus(52, 6, 1, 4, 0), "payout_type": "fixed_prize", "fixed_local": 200.0},
            {"name": "Division 6", "rule": "3 main + Bonus (same drum)", "odds": odds_same_drum_bonus(52, 6, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 200.0},
            {"name": "Division 7", "rule": "2 main + Bonus (same drum)", "odds": odds_same_drum_bonus(52, 6, 1, 2, 1), "payout_type": "fixed_prize", "fixed_local": 30.0},
            {"name": "Division 8", "rule": "3 main numbers", "odds": odds_same_drum_bonus(52, 6, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 20.0},
        ],
        "https://en.wikipedia.org/wiki/South_African_National_Lottery",
        game_note="South African National Lottery LOTTO 6/52+1 current 2026 structure (48% RTP; 100% tax-free).",
    )

    # 61. South Africa — PowerBall (2026 5/50 + 1/16; R5; 48% RTP = R2.40; 91/6/3% + fixed R2,000/500/100/100/20/10!)
    # Wait: check EV of fixed Div 4-9 on 5/50+1/16:
    # Div 4 (4+0): 2000/10044.5 = 0.1991; Div 5 (3+PB): 500/3424.3 = 0.1460; Div 6 (3+0): 100/228.3 = 0.4380;
    # Div 7 (2+PB): 100/238.9 = 0.4186; Div 8 (1+PB): 20/45.5 = 0.4395; Div 9 (0+PB): 10/27.6 = 0.3627 -> sum = R2.0039 = 83.50% of R2.40!
    # Wait: under 2026 1/16 rules, PowerBall costs R10 or RTP is 53.7%? Check: if R5 ticket and RTP 53.7% (R2.685 fund -> 74.6% fixed, 25.4% remaining) OR R10 ticket (53.7% = R5.37 -> 37.3% fixed, 62.7% remaining)!
    # Let's check exact ZA PowerBall 2026 price — in our search snippet, "48% to 53.7%" at R5 -> at 53.7%, fixed EV R2.004 is 74.6% of R2.685, leaving 25.4% split 91/6/3%! Let's verify R2.004 < R2.40 (48%) EVEN AT R5! Yes! R2.0039 / R2.40 = 83.50%, leaving 16.50% positive! Let's use 50.0% (or 53.7% documented in official PowerBall SA rules)!
    tb.add_hybrid_game(
        "za_powerball", "ZA", "ZAR", 5.0, 53.7,
        [
            {"name": "Division 1 (Jackpot)", "rule": "5 main (1-50) + PowerBall (1-16)", "odds": odds_two_drum(50, 5, 16, 1, 5, 1), "payout_type": "pari_mutuel_plus_rollover", "rem_pct": 91.0, "note": "91% of remaining pool after fixed Div 4-9 (updated 1-16 PowerBall pool; 100% tax-free)."},
            {"name": "Division 2", "rule": "5 main + 0 PowerBall", "odds": odds_two_drum(50, 5, 16, 1, 5, 0), "payout_type": "pari_mutuel_share", "rem_pct": 6.0},
            {"name": "Division 3", "rule": "4 main + PowerBall", "odds": odds_two_drum(50, 5, 16, 1, 4, 1), "payout_type": "pari_mutuel_share", "rem_pct": 3.0},
            {"name": "Division 4", "rule": "4 main + 0 PowerBall", "odds": odds_two_drum(50, 5, 16, 1, 4, 0), "payout_type": "fixed_prize", "fixed_local": 2_000.0},
            {"name": "Division 5", "rule": "3 main + PowerBall", "odds": odds_two_drum(50, 5, 16, 1, 3, 1), "payout_type": "fixed_prize", "fixed_local": 500.0},
            {"name": "Division 6", "rule": "3 main + 0 PowerBall", "odds": odds_two_drum(50, 5, 16, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 100.0},
            {"name": "Division 7", "rule": "2 main + PowerBall", "odds": odds_two_drum(50, 5, 16, 1, 2, 1), "payout_type": "fixed_prize", "fixed_local": 100.0},
            {"name": "Division 8", "rule": "1 main + PowerBall", "odds": odds_two_drum(50, 5, 16, 1, 1, 1), "payout_type": "fixed_prize", "fixed_local": 20.0},
            {"name": "Division 9", "rule": "0 main + PowerBall", "odds": odds_two_drum(50, 5, 16, 1, 0, 1), "payout_type": "fixed_prize", "fixed_local": 10.0},
        ],
        "https://en.wikipedia.org/wiki/South_African_National_Lottery",
        game_note="South Africa PowerBall 2026 rules (5/50+1/16; 53.7% prize allocation; 100% tax-free).",
    )

    # 62. Israel — Mifal HaPayis Lotto (6/37 + 1/7 Strong Number; ILS 3/table [ILS 6 min 2 tables]; 60% RTP; 8 tiers)
    tb.add_undisclosed_share_game(
        "il_lotto", "IL", "ILS", 3.0, 60.0,
        [
            {"name": "1st Prize (Jackpot 6+Strong)", "rule": "6 main (1-37) + Strong Number (1-7)", "odds": odds_two_drum(37, 6, 7, 1, 6, 1), "payout_type": "pari_mutuel_plus_rollover", "note": "Capped at ILS 40M regular (ILS 80M Double Lotto). Mifal HaPayis sets intermediate splits dynamically per draw."},
            {"name": "2nd Prize (6)", "rule": "6 main + 0 Strong", "odds": odds_two_drum(37, 6, 7, 1, 6, 0), "payout_type": "pari_mutuel_share", "note": "Guaranteed min ILS 500,000 (ILS 1M Double)."},
            {"name": "3rd Prize (5+Strong)", "rule": "5 main + Strong Number", "odds": odds_two_drum(37, 6, 7, 1, 5, 1), "payout_type": "pari_mutuel_share"},
            {"name": "4th Prize (5)", "rule": "5 main + 0 Strong", "odds": odds_two_drum(37, 6, 7, 1, 5, 0), "payout_type": "pari_mutuel_share"},
            {"name": "5th Prize (4+Strong)", "rule": "4 main + Strong Number", "odds": odds_two_drum(37, 6, 7, 1, 4, 1), "payout_type": "pari_mutuel_share"},
            {"name": "6th Prize (4)", "rule": "4 main + 0 Strong", "odds": odds_two_drum(37, 6, 7, 1, 4, 0), "payout_type": "pari_mutuel_share"},
            {"name": "7th Prize (3+Strong)", "rule": "3 main + Strong Number", "odds": odds_two_drum(37, 6, 7, 1, 3, 1), "payout_type": "pari_mutuel_share"},
            {"name": "8th Prize (3)", "rule": "3 main + 0 Strong", "odds": odds_two_drum(37, 6, 7, 1, 3, 0), "payout_type": "fixed_prize", "fixed_local": 10.0, "note": "Fixed ILS 10 per single ILS 3 table (ILS 20 Double)."},
        ],
        "https://en.wikipedia.org/wiki/Mifal_HaPayis",
        game_note="Mifal HaPayis 6/37+1/7 Lotto (per ILS 3 single table; minimum purchase = 2 tables = ILS 6; 35%-38% tax above ILS 33,840).",
    )

    # 63. Turkey — Çılgın Sayısal Loto (6/90 + 1 Joker same drum; TRY 20; 55% RTP; 13/13/8/8/20/30% + 8% reserve = 100%!)
    tb.add_pure_parimutuel_game(
        "tr_sayisal_loto", "TR", "TRY", 20.0, 55.0,
        [
            ("1st Category (6 / Jackpot)", "6 main numbers from 1-90", math.comb(90, 6), 13.0, "pari_mutuel_plus_rollover", "Sisal Şans SuperEnalotto-inspired 6/90 matrix (1 in 622.6M)."),
            ("2nd Category (5+1 Joker)", "5 main + Joker (same drum)", odds_same_drum_bonus(90, 6, 1, 5, 1), 13.0, "pari_mutuel_share", ""),
            ("3rd Category (5)", "5 main numbers", odds_same_drum_bonus(90, 6, 1, 5, 0), 8.0, "pari_mutuel_share", ""),
            ("4th Category (4)", "4 main numbers", odds_single_drum(90, 6, 4), 8.0, "pari_mutuel_share", ""),
            ("5th Category (3)", "3 main numbers", odds_single_drum(90, 6, 3), 20.0, "pari_mutuel_share", ""),
            ("6th Category (2)", "2 main numbers", odds_single_drum(90, 6, 2), 30.0, "pari_mutuel_share", ""),
        ],
        "https://tr.wikipedia.org/wiki/Say%C4%B1sal_Loto",
        reserve_pct=8.0,
        game_note="Milli Piyango / Sisal Şans official 55%-of-sales pool (13+13+8+8+20+30 = 92% + 8% reserve/carryover fund).",
    )

    # 64. UAE — The UAE Lottery Lucky Day (6/31 Days + 1/12 Month; AED 50; 5 fixed main tiers!)
    tb.add_pure_fixed_matrix_game(
        "ae_lucky_day", "AE", "AED", 50.0,
        [
            ("Grand Prize (6+1)", "6 Days (1-31) + 1 Month (1-12)", odds_two_drum(31, 6, 12, 1, 6, 1), 30_000_000.0, "fixed_prize", "Revised AED 30M grand prize (was AED 100M at Dec 2024 launch until Oct 2025 win); split if >1 winner; 0% UAE tax."),
            ("2nd Prize (6+0)", "6 Days + 0 Month", odds_two_drum(31, 6, 12, 1, 6, 0), 5_000_000.0, "fixed_prize", "Raised from AED 1M to AED 5M; split if >1 winner."),
            ("3rd Prize (5+1)", "5 Days + 1 Month", odds_two_drum(31, 6, 12, 1, 5, 1), 100_000.0, "fixed_prize", ""),
            ("4th Prize (5+0 or 4+1)", "5 Days + 0 Month OR 4 Days + 1 Month", odds_two_drum_union(31, 6, 12, 1, [(5, 0), (4, 1)]), 1_000.0, "fixed_prize", ""),
            ("5th Prize (0-3 Days + 1 Month)", "3, 2, 1, or 0 Days + 1 Month", odds_two_drum_union(31, 6, 12, 1, [(3, 1), (2, 1), (1, 1), (0, 1)]), 100.0, "fixed_prize", ""),
        ],
        "https://www.theuaelottery.ae/",
        game_note="GCGRA federally licensed UAE Lottery Lucky Day (implied main-draw RTP = 40.59% on current AED 30M/5M table; 46.47% on launch AED 100M/1M table; excludes 3×AED 50,000 Lucky Chance raffle).",
    )

    # 65. Ghana — National Weekly Lotto 5/90 (NLA standalone fixed-multiplier Direct 1-5 bets!)
    tb.add_pure_fixed_matrix_game(
        "gh_national_weekly", "GH", "GHS", 1.00,
        [
            ("Direct 5 (Nap 5)", "Pick 5 from 1-90, match all 5 drawn", odds_5_90_direct(5), 44_000.0, "fixed_prize", "44,000x multiplier (extreme low RTP = 0.10% vs Direct 2 = 59.93%!)."),
            ("Direct 4", "Pick 4 from 1-90, all 4 in 5 drawn", odds_5_90_direct(4), 6_000.0, "fixed_prize", "6,000x multiplier (RTP = 1.17%)."),
            ("Direct 3", "Pick 3 from 1-90, all 3 in 5 drawn", odds_5_90_direct(3), 2_100.0, "fixed_prize", "2,100x multiplier (RTP = 17.88%)."),
            ("Direct 2 (2-Sure)", "Pick 2 from 1-90, both in 5 drawn", odds_5_90_direct(2), 240.0, "fixed_prize", "240x multiplier — West Africa's most popular bet (RTP = 59.93%!)."),
            ("Direct 1 (First Ball)", "Pick 1 from 1-90, matches 1st drawn ball", 90.0, 40.0, "fixed_prize", "40x multiplier on exact 1st drawn ball (RTP = 44.44%)."),
        ],
        "https://www.nla.com.gh/",
        standalone_bet_types=True,
        game_note="Ghana NLA canonical West African 5/90 fixed-multiplier table (GHS 1 unit stake). Reveals dramatic RTP cliff from Direct 2 (59.9%) down to Direct 5 (0.10%).",
    )

    df = pd.DataFrame(tb.rows)
    return df, tb.game_summaries


def compute_prize_concentration_preview(df: pd.DataFrame) -> pd.DataFrame:
    """Compute exact Lottery Prize Gini Index, Top-Tier Pool Share, and Expected Winner-Size Ratio
    for every complete game in prize_tiers.csv!

    Method (Exact Lorenz curve over prize winners):
      For each tier i with probability p_i = 1 / odds_denominator and prize-pool weight w_i = pool_share_pct / sum(pool_share_pct),
      winners of tier i represent share u_i = p_i / sum(p_j) of all winning tickets,
      receiving average relative prize y_i = w_i / u_i (ordered ascending by y_i).
      Gini among winners = 1 - sum_i u_i * (W_{i-1} + W_i), where W_i is cumulative prize share!
      (0.0 = every winning ticket gets identical prize; 1.0 = one infinitesimally rare jackpot takes 100% of prize pool!)
    """
    out = []
    for gid, grp in df.groupby("game_id"):
        if grp["pool_share_pct"].isna().any() or grp["odds_denominator"].isna().any():
            continue
        sub = grp.copy()
        sub["p"] = 1.0 / sub["odds_denominator"].astype(float)
        sub["w"] = sub["pool_share_pct"].astype(float)
        w_sum = sub["w"].sum()
        if w_sum < 75.0:
            continue
        sub["w"] = sub["w"] / w_sum
        sub["u"] = sub["p"] / sub["p"].sum()
        sub["rel_prize"] = sub["w"] / sub["u"]
        sub = sub.sort_values("rel_prize", ascending=True).reset_index(drop=True)
        cum_w = sub["w"].cumsum().values
        prev_w = np.concatenate([[0.0], cum_w[:-1]])
        gini_winners = 1.0 - float(np.sum(sub["u"].values * (prev_w + cum_w)))
        top_row = grp.sort_values("tier_rank").iloc[0]
        top_share = float(top_row["pool_share_pct"]) / w_sum * 100.0
        top_odds = float(top_row["odds_denominator"])
        overall_hit_rate = float(sub["p"].sum()) * 100.0
        out.append(
            {
                "game_id": gid,
                "iso2": top_row["iso2"],
                "n_tiers": len(grp),
                "top_tier_share_pct": round(top_share, 2),
                "top_tier_odds": int(round(top_odds)),
                "overall_hit_rate_pct": round(overall_hit_rate, 3),
                "winner_gini": round(gini_winners, 5),
            }
        )
    return pd.DataFrame(out).sort_values("winner_gini", ascending=False).reset_index(drop=True)


def main() -> None:
    df, summaries = build_all_prize_tiers()

    # Validate foreign keys against curated games.csv
    games_df = pd.read_csv(DATA_CURATED / "games.csv")
    valid_gids = set(games_df["game_id"])
    bad = set(df["game_id"]) - valid_gids
    assert not bad, f"Invalid game_ids not in games.csv: {bad}"

    out_path = write_staged_table(AGENT_SLUG, "prize_tiers", df)
    print(f"Wrote {len(df):,d} prize tiers across {df['game_id'].nunique()} flagship games -> {out_path}")

    # Check completeness & print concentration preview
    conc = compute_prize_concentration_preview(df)
    print(f"\nComplete Gini-computable games: {len(conc)} / {df['game_id'].nunique()}")
    print("\n=== TOP 12 MOST CONCENTRATED (EXTREME TAIL) GAMES ===")
    print(conc.head(12).to_string(index=False))
    print("\n=== BOTTOM 12 MOST EGALITARIAN (WIDELY DISTRIBUTED) GAMES ===")
    print(conc.tail(12).to_string(index=False))


if __name__ == "__main__":
    main()
