#!/usr/bin/env python3
"""Step 2: Parse all 58 raw European lottery archives into canonical staged tables.

Outputs written strictly inside data/staged/agent_europe_draws/:
  - games.csv
  - game_rule_regimes.csv
  - draws.parquet
  - sources_manifest.csv
"""

from __future__ import annotations

import ast
import csv
import gzip
import io
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.collectors.agent_europe_draws.metadata_loader import get_games_and_regimes  # noqa: E402
from pipeline.schema import (  # noqa: E402
    build_source_entry,
    json_int_list,
    make_draw_id,
    write_staged_table,
)

AGENT_SLUG = "agent_europe_draws"
RAW_DIR = REPO_ROOT / "data" / "raw" / AGENT_SLUG

OSLO_TZ = ZoneInfo("Europe/Oslo")
HEL_TZ = ZoneInfo("Europe/Helsinki")

RUOTA_NAMES = {
    "BA": "Bari",
    "CA": "Cagliari",
    "FI": "Firenze",
    "GE": "Genova",
    "MI": "Milano",
    "NA": "Napoli",
    "PA": "Palermo",
    "RM": "Roma",
    "RN": "Nazionale",
    "TO": "Torino",
    "VE": "Venezia",
}

HU_DAY_MAP = {
    "hétfő": 1,
    "kedd": 2,
    "szerda": 3,
    "csütörtök": 4,
    "péntek": 5,
    "szombat": 6,
    "vasárnap": 7,
}


def parse_float_eu(val: Any) -> float | None:
    if val is None:
        return None
    s = str(val).strip()
    if not s:
        return None
    s = re.sub(r"(?:EUR|Ft|FRF|GBP|CHF|PLN|NOK|€|£)", "", s, flags=re.I)
    s = s.replace("\xa0", "").replace(" ", "")
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        v = float(s)
        return v if v >= 0 else None
    except ValueError:
        return None


def parse_int_clean(val: Any) -> int | None:
    if val is None:
        return None
    s = str(val).strip().replace("\xa0", "").replace(" ", "").replace(",", "")
    if not s:
        return None
    try:
        return int(float(s))
    except ValueError:
        return None


def iso_date_from_week(year: int, week: int, weekday: int) -> str:
    """Safely map (ISO year, week, weekday 1..7) to YYYY-MM-DD even if raw week=53 in a 52-week year."""
    try:
        return date.fromisocalendar(year, week, weekday).isoformat()
    except ValueError:
        jan4 = date(year, 1, 4)
        wk1_mon = jan4 - timedelta(days=jan4.isoweekday() - 1)
        return (wk1_mon + timedelta(days=(week - 1) * 7 + (weekday - 1))).isoformat()


def parse_fdj_date(raw: str) -> str | None:
    s = raw.strip()
    if not s:
        return None
    if re.fullmatch(r"\d{8}", s):
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
    if m:
        return f"{int(m.group(3)):04d}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    m2 = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2})", s)
    if m2:
        yy = int(m2.group(3))
        yyyy = 2000 + yy if yy < 50 else 1900 + yy
        return f"{yyyy:04d}-{int(m2.group(2)):02d}-{int(m2.group(1)):02d}"
    return None


def make_row(
    *,
    game_id: str,
    iso2: str,
    draw_date: str,
    seq: int | str = 1,
    draw_number: str = "",
    main_numbers: list[int] | None = None,
    main_numbers_drawn_order: list[int] | None = None,
    bonus_numbers: list[int] | None = None,
    sort_bonus: bool = True,
    ticket_number_str: str = "",
    extra_label: dict[str, Any] | None = None,
    jackpot_local: float | None = None,
    jackpot_currency: str | None = None,
    jackpot_winners: int | None = None,
    total_prize_pool_local: float | None = None,
    source_id: str,
) -> dict[str, Any]:
    return {
        "draw_id": make_draw_id(game_id, draw_date, seq),
        "game_id": game_id,
        "iso2": iso2,
        "draw_date": draw_date,
        "draw_year": int(draw_date[:4]),
        "draw_number": str(draw_number) if draw_number not in (None, "") else "",
        "main_numbers": json_int_list(main_numbers, sort=True),
        "main_numbers_drawn_order": json_int_list(main_numbers_drawn_order, sort=False),
        "bonus_numbers": json_int_list(bonus_numbers, sort=sort_bonus),
        "ticket_number_str": ticket_number_str or "",
        "extra_label": json.dumps(extra_label, ensure_ascii=False, separators=(",", ":")) if extra_label else "",
        "jackpot_local": jackpot_local,
        "jackpot_currency": jackpot_currency if jackpot_local is not None else None,
        "jackpot_winners": jackpot_winners,
        "total_prize_pool_local": total_prize_pool_local,
        "source_id": source_id,
    }


# =============================================================================
# PARSERS
# =============================================================================


def parse_es_el_gordo(draws: list[dict[str, Any]], counts: Counter[str]) -> None:
    src = "agent_europe_draws_es_el_gordo_wiki"
    html = json.loads((RAW_DIR / "spain/es_el_gordo_navidad_wiki.json").read_text(encoding="utf-8"))["parse"]["text"]["*"]
    t0 = BeautifulSoup(html, "html.parser").find("table", class_="wikitable")
    seen_yr: Counter[int] = Counter()
    for tr in t0.find_all("tr")[1:]:
        tds = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
        if len(tds) < 2:
            continue
        ym = re.search(r"(18\d\d|19\d\d|20\d\d)", tds[0])
        nm = re.search(r"(\d{4,5})", tds[1].replace(".", "").replace(" ", ""))
        if not ym or not nm:
            continue
        yr = int(ym.group(1))
        seen_yr[yr] += 1
        dstr = "1812-12-18" if yr == 1812 else f"{yr:04d}-12-22"
        ticket = nm.group(1).zfill(5)
        sold_in = tds[2].strip() if len(tds) > 2 else ""
        extra = {"sold_in": sold_in} if sold_in else None
        draws.append(
            make_row(
                game_id="es_el_gordo_navidad",
                iso2="ES",
                draw_date=dstr,
                seq=seen_yr[yr],
                draw_number=str(yr),
                ticket_number_str=ticket,
                extra_label=extra,
                source_id=src,
            )
        )
        counts[src] += 1


def parse_es_el_nino(draws: list[dict[str, Any]], counts: Counter[str]) -> None:
    src = "agent_europe_draws_es_el_nino_html"
    html = (RAW_DIR / "spain/es_el_nino_estadisticas.html").read_text(encoding="utf-8", errors="replace")
    t0 = BeautifulSoup(html, "html.parser").find("table")
    seen_yr: Counter[int] = Counter()
    for tr in t0.find_all("tr")[1:]:
        tds = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
        if len(tds) < 2:
            continue
        if not re.fullmatch(r"\d{4}", tds[0]):
            continue
        nm = re.search(r"\d{4,5}", tds[1].replace(".", "").replace(" ", ""))
        if not nm:
            continue
        yr = int(tds[0])
        seen_yr[yr] += 1
        day = 5 if yr <= 1998 else 6
        dstr = f"{yr:04d}-01-{day:02d}"
        draws.append(
            make_row(
                game_id="es_el_nino",
                iso2="ES",
                draw_date=dstr,
                seq=seen_yr[yr],
                draw_number=str(yr),
                ticket_number_str=nm.group(0).zfill(5),
                source_id=src,
            )
        )
        counts[src] += 1


def parse_spain_lotoideas(draws: list[dict[str, Any]], counts: Counter[str]) -> None:
    # La Primitiva (2 sheets)
    seen_prim: set[str] = set()
    for rel, src in [
        ("spain/es_la_primitiva_1985_2012.csv", "agent_europe_draws_es_primitiva_1985_2012"),
        ("spain/es_la_primitiva_2013_2026.csv", "agent_europe_draws_es_primitiva_2013_2026"),
    ]:
        with (RAW_DIR / rel).open("r", encoding="utf-8-sig") as f:
            for row in list(csv.reader(f))[1:]:
                if not row or not re.match(r"^\d{1,2}/\d{1,2}/\d{4}$", row[0].strip()):
                    continue
                dstr = datetime.strptime(row[0].strip(), "%d/%m/%Y").strftime("%Y-%m-%d")
                if dstr in seen_prim:
                    continue
                mains = [parse_int_clean(row[i]) for i in range(1, 7)]
                if any(x is None for x in mains):
                    continue
                comp = parse_int_clean(row[7]) if len(row) > 7 else None
                reint = parse_int_clean(row[8]) if len(row) > 8 else None
                joker = row[9].strip() if len(row) > 9 else ""
                bonus = [x for x in (comp, reint) if x is not None]
                extra: dict[str, Any] = {}
                if comp is not None:
                    extra["complementario"] = comp
                if reint is not None:
                    extra["reintegro"] = reint
                if joker:
                    extra["joker"] = joker
                seen_prim.add(dstr)
                draws.append(
                    make_row(
                        game_id="es_la_primitiva",
                        iso2="ES",
                        draw_date=dstr,
                        main_numbers=[int(x) for x in mains],
                        bonus_numbers=bonus,
                        sort_bonus=False,
                        extra_label=extra or None,
                        source_id=src,
                    )
                )
                counts[src] += 1

    # BonoLoto (2 sheets)
    seen_bono: set[str] = set()
    for rel, src in [
        ("spain/es_bonoloto_1988_2012.csv", "agent_europe_draws_es_bonoloto_1988_2012"),
        ("spain/es_bonoloto_2013_2026.csv", "agent_europe_draws_es_bonoloto_2013_2026"),
    ]:
        with (RAW_DIR / rel).open("r", encoding="utf-8-sig") as f:
            for row in list(csv.reader(f))[1:]:
                if not row or not re.match(r"^\d{1,2}/\d{1,2}/\d{4}$", row[0].strip()):
                    continue
                dstr = datetime.strptime(row[0].strip(), "%d/%m/%Y").strftime("%Y-%m-%d")
                if dstr in seen_bono:
                    continue
                mains = [parse_int_clean(row[i]) for i in range(1, 7)]
                if any(x is None for x in mains):
                    continue
                comp = parse_int_clean(row[7]) if len(row) > 7 else None
                reint = parse_int_clean(row[8]) if len(row) > 8 else None
                bonus = [x for x in (comp, reint) if x is not None]
                extra = {}
                if comp is not None:
                    extra["complementario"] = comp
                if reint is not None:
                    extra["reintegro"] = reint
                seen_bono.add(dstr)
                draws.append(
                    make_row(
                        game_id="es_bonoloto",
                        iso2="ES",
                        draw_date=dstr,
                        main_numbers=[int(x) for x in mains],
                        bonus_numbers=bonus,
                        sort_bonus=False,
                        extra_label=extra or None,
                        source_id=src,
                    )
                )
                counts[src] += 1

    # El Gordo de la Primitiva (2005-2026)
    src_gp = "agent_europe_draws_es_gordo_primitiva"
    seen_gp: set[str] = set()
    with (RAW_DIR / "spain/es_el_gordo_primitiva_2005_2026.csv").open("r", encoding="utf-8-sig") as f:
        for row in list(csv.reader(f))[1:]:
            if not row or not re.match(r"^\d{1,2}/\d{1,2}/\d{4}$", row[0].strip()):
                continue
            dstr = datetime.strptime(row[0].strip(), "%d/%m/%Y").strftime("%Y-%m-%d")
            if dstr in seen_gp:
                continue
            mains = [parse_int_clean(row[i]) for i in range(1, 6)]
            clave = parse_int_clean(row[6]) if len(row) > 6 else None
            if any(x is None for x in mains):
                continue
            seen_gp.add(dstr)
            draws.append(
                make_row(
                    game_id="es_el_gordo_primitiva",
                    iso2="ES",
                    draw_date=dstr,
                    main_numbers=[int(x) for x in mains],
                    bonus_numbers=[clave] if clave is not None else [],
                    source_id=src_gp,
                )
            )
            counts[src_gp] += 1

    # Lototurf (2005-2026)
    src_lt = "agent_europe_draws_es_lototurf"
    seen_lt: set[str] = set()
    with (RAW_DIR / "spain/es_lototurf_2005_2026.csv").open("r", encoding="utf-8-sig") as f:
        for row in list(csv.reader(f))[1:]:
            if not row or not re.match(r"^\d{1,2}/\d{1,2}/\d{4}$", row[0].strip()):
                continue
            dstr = datetime.strptime(row[0].strip(), "%d/%m/%Y").strftime("%Y-%m-%d")
            if dstr in seen_lt:
                continue
            mains = [parse_int_clean(row[i]) for i in range(1, 7)]
            horses = [int(x) for x in re.findall(r"\d+", row[7])] if len(row) > 7 and row[7].strip() else []
            reint = parse_int_clean(row[8]) if len(row) > 8 else None
            if any(x is None for x in mains):
                continue
            bonus = horses + ([reint] if reint is not None else [])
            extra: dict[str, Any] = {}
            if len(horses) == 1:
                extra["horse"] = horses[0]
            elif len(horses) > 1:
                extra["horses"] = horses
                extra["dead_heat"] = True
            if reint is not None:
                extra["reintegro"] = reint
            seen_lt.add(dstr)
            draws.append(
                make_row(
                    game_id="es_lototurf",
                    iso2="ES",
                    draw_date=dstr,
                    main_numbers=[int(x) for x in mains],
                    bonus_numbers=bonus,
                    sort_bonus=False,
                    extra_label=extra or None,
                    source_id=src_lt,
                )
            )
            counts[src_lt] += 1


def _read_fdj_zip_rows(zip_path: Path) -> list[dict[str, str]]:
    with zipfile.ZipFile(zip_path) as zf:
        fn = zf.namelist()[0]
        raw_bytes = zf.read(fn)
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1", errors="replace")
    reader = csv.DictReader(io.StringIO(text), delimiter=";")
    rows = []
    for r in reader:
        cleaned = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items() if k is not None}
        if cleaned:
            rows.append(cleaned)
    return rows


def parse_fdj_archives(draws: list[dict[str, Any]], counts: Counter[str]) -> None:
    seen_ids: set[str] = set()

    def _add(row: dict[str, Any], src: str) -> None:
        if row["draw_id"] not in seen_ids:
            seen_ids.add(row["draw_id"])
            draws.append(row)
            counts[src] += 1

    # 1. EuroMillions (6 official ZIPs)
    for code in ["afa8", "afa9", "afb6", "afc6", "afd6", "afe6"]:
        src = f"agent_europe_draws_fdj_euromillions_{code}"
        for r in _read_fdj_zip_rows(RAW_DIR / f"france_fdj/fdj_euromillions_{code}.zip"):
            dstr = parse_fdj_date(r.get("date_de_tirage", ""))
            if not dstr:
                continue
            mains = [parse_int_clean(r.get(f"boule_{i}")) for i in range(1, 6)]
            stars = [parse_int_clean(r.get(f"etoile_{i}")) for i in range(1, 3)]
            if any(x is None for x in mains) or any(x is None for x in stars):
                continue
            winners = parse_int_clean(
                r.get("nombre_de_gagnant_au_rang1_en_europe")
                or r.get("nombre_de_gagnant_au_rang1_euromillions_en_europe")
            )
            jp = parse_float_eu(r.get("rapport_du_rang1"))
            if jp == 0:
                jp = None
            _add(
                make_row(
                    game_id="eu_euromillions",
                    iso2="INTL",
                    draw_date=dstr,
                    draw_number=r.get("annee_numero_de_tirage", ""),
                    main_numbers=[int(x) for x in mains],
                    main_numbers_drawn_order=[int(x) for x in mains],
                    bonus_numbers=[int(x) for x in stars],
                    jackpot_local=jp,
                    jackpot_currency="EUR" if jp is not None else None,
                    jackpot_winners=winners,
                    source_id=src,
                ),
                src,
            )

    # 2. EuroDreams (1 official ZIP)
    src_ed = "agent_europe_draws_fdj_eurodreams_afa5"
    for r in _read_fdj_zip_rows(RAW_DIR / "france_fdj/fdj_eurodreams_afa5.zip"):
        dstr = parse_fdj_date(r.get("date_de_tirage", ""))
        if not dstr:
            continue
        mains = [parse_int_clean(r.get(f"boule_{i}")) for i in range(1, 7)]
        dream = parse_int_clean(r.get("numero_dream"))
        if any(x is None for x in mains) or dream is None:
            continue
        winners = parse_int_clean(r.get("nombre_de_gagnant_au_rang1_en_europe"))
        _add(
            make_row(
                game_id="eu_eurodreams",
                iso2="INTL",
                draw_date=dstr,
                draw_number=r.get("annee_numero_de_tirage", ""),
                main_numbers=[int(x) for x in mains],
                main_numbers_drawn_order=[int(x) for x in mains],
                bonus_numbers=[dream],
                jackpot_winners=winners,
                source_id=src_ed,
            ),
            src_ed,
        )

    # 3. FDJ Loto (5 official ZIPs: 1976-2026)
    for code in ["afl6", "afm6", "afn6", "afo6", "afp6"]:
        src = f"agent_europe_draws_fdj_loto_{code}"
        for r in _read_fdj_zip_rows(RAW_DIR / f"france_fdj/fdj_loto_{code}.zip"):
            dstr = parse_fdj_date(r.get("date_de_tirage", ""))
            if not dstr:
                continue
            if "boule_6" in r and r.get("boule_6"):
                mains = [parse_int_clean(r.get(f"boule_{i}")) for i in range(1, 7)]
                bonus_val = parse_int_clean(r.get("boule_complementaire"))
                seq = parse_int_clean(r.get("1er_ou_2eme_tirage")) or 1
            else:
                mains = [parse_int_clean(r.get(f"boule_{i}")) for i in range(1, 6)]
                bonus_val = parse_int_clean(r.get("numero_chance"))
                seq = 1
            if any(x is None for x in mains):
                continue
            winners = parse_int_clean(r.get("nombre_de_gagnant_au_rang1"))
            jp = parse_float_eu(r.get("rapport_du_rang1"))
            if jp == 0:
                jp = None
            cur_raw = (r.get("devise") or "").upper()
            curr = cur_raw if cur_raw in ("EUR", "FRF") else ("FRF" if dstr < "2002-01-01" else "EUR")
            _add(
                make_row(
                    game_id="fr_loto",
                    iso2="FR",
                    draw_date=dstr,
                    seq=seq,
                    draw_number=r.get("annee_numero_de_tirage", ""),
                    main_numbers=[int(x) for x in mains],
                    main_numbers_drawn_order=[int(x) for x in mains],
                    bonus_numbers=[bonus_val] if bonus_val is not None else [],
                    jackpot_local=jp,
                    jackpot_currency=curr if jp is not None else None,
                    jackpot_winners=winners,
                    source_id=src,
                ),
                src,
            )

    # 4. FDJ Super Loto & Grand Loto (6 official ZIPs: 1996-2026)
    for slug, code, subtype in [
        ("superloto", "afh6", "super_loto"),
        ("superloto", "afi6", "super_loto"),
        ("superloto", "afj6", "super_loto"),
        ("superloto", "afk6", "super_loto"),
        ("grandloto", "aff6", "grand_loto_noel"),
        ("grandloto", "afg6", "grand_loto"),
    ]:
        src = f"agent_europe_draws_fdj_{slug}_{code}"
        for r in _read_fdj_zip_rows(RAW_DIR / f"france_fdj/fdj_{slug}_{code}.zip"):
            dstr = parse_fdj_date(r.get("date_de_tirage", ""))
            if not dstr:
                continue
            if "boule_6" in r and r.get("boule_6"):
                mains = [parse_int_clean(r.get(f"boule_{i}")) for i in range(1, 7)]
                bonus_val = parse_int_clean(r.get("boule_complementaire"))
            else:
                mains = [parse_int_clean(r.get(f"boule_{i}")) for i in range(1, 6)]
                bonus_val = parse_int_clean(r.get("numero_chance"))
            if any(x is None for x in mains):
                continue
            winners = parse_int_clean(r.get("nombre_de_gagnant_au_rang1"))
            jp = parse_float_eu(r.get("rapport_du_rang1"))
            if jp == 0:
                jp = None
            cur_raw = (r.get("devise") or "").upper()
            curr = cur_raw if cur_raw in ("EUR", "FRF") else ("FRF" if dstr < "2002-01-01" else "EUR")
            _add(
                make_row(
                    game_id="fr_super_loto",
                    iso2="FR",
                    draw_date=dstr,
                    draw_number=r.get("annee_numero_de_tirage", ""),
                    main_numbers=[int(x) for x in mains],
                    main_numbers_drawn_order=[int(x) for x in mains],
                    bonus_numbers=[bonus_val] if bonus_val is not None else [],
                    extra_label={"event_type": subtype},
                    jackpot_local=jp,
                    jackpot_currency=curr if jp is not None else None,
                    jackpot_winners=winners,
                    source_id=src,
                ),
                src,
            )

    # 5. FDJ Keno (5 official ZIPs: 1993-2026)
    for code, k_balls in [("afq6", 20), ("afr6", 20), ("afs6", 20), ("aft6", 20), ("bft6", 16)]:
        src = f"agent_europe_draws_fdj_keno_{code}"
        for r in _read_fdj_zip_rows(RAW_DIR / f"france_fdj/fdj_keno_{code}.zip"):
            dstr = parse_fdj_date(r.get("date_de_tirage", ""))
            if not dstr:
                continue
            mains = [parse_int_clean(r.get(f"boule{i}")) for i in range(1, k_balls + 1)]
            if any(x is None for x in mains):
                continue
            h = (r.get("heure_de_tirage") or "").strip().lower()
            seq = 1 if h in ("", "midi") else 2
            extra: dict[str, Any] = {}
            if h:
                extra["session"] = h
            mult = parse_int_clean(r.get("multiplicateur"))
            if mult is not None:
                extra["multiplier"] = mult
            _add(
                make_row(
                    game_id="fr_keno",
                    iso2="FR",
                    draw_date=dstr,
                    seq=seq,
                    draw_number=r.get("annee_numero_de_tirage", ""),
                    main_numbers=[int(x) for x in mains],
                    extra_label=extra or None,
                    source_id=src,
                ),
                src,
            )

    # 6. FDJ Crescendo (1 official ZIP: 2025-2026)
    src_cr = "agent_europe_draws_fdj_crescendo_afa7"
    cr_rows = _read_fdj_zip_rows(RAW_DIR / "france_fdj/fdj_crescendo_afa7.zip")
    # Group by date so seq=1..7 follows draw hour chronologically
    by_dt: dict[str, list[dict[str, str]]] = defaultdict(list)
    for r in cr_rows:
        dstr = parse_fdj_date(r.get("date_de_tirage", ""))
        if dstr:
            by_dt[dstr].append(r)
    for dstr, group in sorted(by_dt.items()):
        group.sort(key=lambda x: x.get("heure_de_tirage", ""))
        for idx, r in enumerate(group, start=1):
            mains = [parse_int_clean(r.get(f"boule{i}")) for i in range(1, 11)]
            if any(x is None for x in mains):
                continue
            extra = {"draw_time": r.get("heure_de_tirage", "")}
            if r.get("lettre"):
                extra["letter"] = r["lettre"]
            _add(
                make_row(
                    game_id="fr_crescendo",
                    iso2="FR",
                    draw_date=dstr,
                    seq=idx,
                    draw_number=r.get("annee_numero_de_tirage", ""),
                    main_numbers=[int(x) for x in mains],
                    main_numbers_drawn_order=[int(x) for x in mains],
                    extra_label=extra,
                    source_id=src_cr,
                ),
                src_cr,
            )


def parse_eurojackpot(draws: list[dict[str, Any]], counts: Counter[str]) -> None:
    # Load Hungary official EuroJackpot for prize enrichment (2014-2026)
    hu_ej_meta: dict[str, tuple[int | None, float | None]] = {}
    hu_lines = (RAW_DIR / "hungary/hu_eurojackpot.csv").read_text(encoding="utf-8-sig").splitlines()
    for line in hu_lines[1:]:
        parts = line.split(";")
        if len(parts) < 6:
            continue
        m = re.match(r"(\d{4})\.(\d{2})\.(\d{2})", parts[3].strip())
        if not m:
            continue
        dstr = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        w = parse_int_clean(parts[4])
        jp = parse_float_eu(parts[5])
        if jp == 0:
            jp = None
        hu_ej_meta[dstr] = (w, jp)

    src = "agent_europe_draws_eu_eurojackpot_devbaris"
    seen: set[str] = set()
    with (RAW_DIR / "pan_europe/eu_eurojackpot_devbaris.csv").open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            dstr = r["date"].strip()
            if dstr in seen:
                continue
            mains = [int(r[f"n{i}"]) for i in range(1, 6)]
            euros = [int(r["e1"]), int(r["e2"])]
            hu_w, jp = hu_ej_meta.get(dstr, (None, None))
            # IMPORTANT: hu_eurojackpot.csv reports HUNGARY-ONLY national winners, NEVER pan-European Tier-1 winners!
            # Keep pan-European jackpot_winners=None here so official Veikkaus pan-European Tier-1 counts populate cleanly.
            extra_lbl = json.dumps({"hu_national_tier1_winners": hu_w}) if hu_w is not None else None
            seen.add(dstr)
            draws.append(
                make_row(
                    game_id="eu_eurojackpot",
                    iso2="INTL",
                    draw_date=dstr,
                    main_numbers=mains,
                    bonus_numbers=euros,
                    extra_label=extra_lbl,
                    jackpot_local=jp,
                    jackpot_currency="EUR" if jp is not None else None,
                    jackpot_winners=None,
                    source_id=src,
                )
            )
            counts[src] += 1


def parse_germany_and_austria(draws: list[dict[str, Any]], counts: Counter[str]) -> None:
    # Germany 6aus49 (1955-2026)
    src_de = "agent_europe_draws_de_lotto6aus49"
    seen_de: set[str] = set()
    with (RAW_DIR / "germany/de_lotto_6aus49_daowa89.csv").open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            dstr = r["date"].strip()
            if dstr in seen_de:
                continue
            mains = [int(r[f"n{i}"]) for i in range(1, 7)]
            sz = parse_int_clean(r.get("superzahl"))
            seen_de.add(dstr)
            draws.append(
                make_row(
                    game_id="de_lotto_6aus49",
                    iso2="DE",
                    draw_date=dstr,
                    main_numbers=mains,
                    bonus_numbers=[sz] if sz is not None else [],
                    source_id=src_de,
                )
            )
            counts[src_de] += 1

    # Austria 6aus45 (1986-2026)
    src_at = "agent_europe_draws_at_lotto6aus45"
    seen_at: set[str] = set()
    with (RAW_DIR / "austria/at_lotto_6aus45_daowa89.csv").open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            dstr = r["date"].strip()
            if dstr in seen_at:
                continue
            mains = [int(r[f"n{i}"]) for i in range(1, 7)]
            zz = parse_int_clean(r.get("zusatzzahl"))
            seen_at.add(dstr)
            draws.append(
                make_row(
                    game_id="at_lotto_6aus45",
                    iso2="AT",
                    draw_date=dstr,
                    main_numbers=mains,
                    bonus_numbers=[zz] if zz is not None else [],
                    source_id=src_at,
                )
            )
            counts[src_at] += 1


def parse_italy(draws: list[dict[str, Any]], counts: Counter[str]) -> None:
    # 1. Italy Gioco del Lotto (1939-2026, 77,704 wheel draws!)
    src_it = "agent_europe_draws_it_lotto_storico"
    seen_it: set[str] = set()
    with zipfile.ZipFile(RAW_DIR / "italy/it_lotto_storico_1939_2026.zip") as zf:
        lines = zf.read(zf.namelist()[0]).decode("latin-1", errors="replace").splitlines()
    for line in lines:
        parts = line.strip().split("\t")
        if len(parts) < 7:
            continue
        dstr = parts[0].replace("/", "-")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", dstr):
            continue
        ruota = parts[1].strip().upper()
        nums = [parse_int_clean(x) for x in parts[2:7]]
        if any(x is None for x in nums):
            continue
        did = make_draw_id("it_lotto_ruote", dstr, ruota)
        if did in seen_it:
            continue
        seen_it.add(did)
        draws.append(
            make_row(
                game_id="it_lotto_ruote",
                iso2="IT",
                draw_date=dstr,
                seq=ruota,
                main_numbers=[int(x) for x in nums],
                main_numbers_drawn_order=[int(x) for x in nums],
                extra_label={"wheel": ruota, "wheel_name": RUOTA_NAMES.get(ruota, ruota)},
                source_id=src_it,
            )
        )
        counts[src_it] += 1

    # 2. Italy SuperEnalotto (1997-2026) + pools + prizes
    src_se = "agent_europe_draws_it_superenalotto_draws"
    pools: dict[str, tuple[float | None, float | None]] = {}
    with (RAW_DIR / "italy/it_superenalotto_pools.csv").open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pools[r["draw_id"].strip()] = (
                parse_float_eu(r.get("jackpot_carryover_eur")),
                parse_float_eu(r.get("pool_total_eur")),
            )
            counts["agent_europe_draws_it_superenalotto_pools"] += 1
    p6: dict[str, tuple[int | None, float | None]] = {}
    with (RAW_DIR / "italy/it_superenalotto_prizes.csv").open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            counts["agent_europe_draws_it_superenalotto_prizes"] += 1
            if r.get("game") == "superenalotto" and r.get("category") == "Punti 6":
                p6[r["draw_id"].strip()] = (
                    parse_int_clean(r.get("winners")),
                    parse_float_eu(r.get("amount_eur")),
                )

    seen_se: set[str] = set()
    with (RAW_DIR / "italy/it_superenalotto_draws.csv").open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            dstr = r["date"].strip()
            if dstr in seen_se:
                continue
            mains = [int(r[f"n{i}"]) for i in range(1, 7)]
            jolly = parse_int_clean(r.get("jolly"))
            ss = parse_int_clean(r.get("superstar"))
            bonus = [x for x in (jolly, ss) if x is not None]
            extra = {}
            if jolly is not None:
                extra["jolly"] = jolly
            if ss is not None:
                extra["superstar"] = ss
            rec_id = r["id"].strip()
            carryover, pool_tot = pools.get(rec_id, (None, None))
            winners, paid_jp = p6.get(rec_id, (None, None))
            jp = paid_jp if (paid_jp is not None and paid_jp > 0) else carryover
            seen_se.add(dstr)
            draws.append(
                make_row(
                    game_id="it_superenalotto",
                    iso2="IT",
                    draw_date=dstr,
                    draw_number=rec_id,
                    main_numbers=mains,
                    bonus_numbers=bonus,
                    sort_bonus=False,
                    extra_label=extra or None,
                    jackpot_local=jp,
                    jackpot_currency="EUR" if jp is not None else None,
                    jackpot_winners=winners,
                    total_prize_pool_local=pool_tot,
                    source_id=src_se,
                )
            )
            counts[src_se] += 1


def parse_uk_and_ireland(draws: list[dict[str, Any]], counts: Counter[str]) -> None:
    # 1. UK Lotto (Merseyworld 1994-2026)
    src_uk = "agent_europe_draws_gb_lotto_merseyworld"
    raw_txt = (RAW_DIR / "uk/gb_lotto_merseyworld_1994_2026.html").read_text(encoding="latin-1", errors="replace")
    seen_uk: set[str] = set()
    for line in raw_txt.splitlines():
        line = line.strip()
        if not re.match(r"^\d+,", line):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 14:
            continue
        draw_no = parts[0]
        try:
            dstr = datetime.strptime(f"{parts[2]} {parts[3]} {parts[4]}", "%d %b %Y").strftime("%Y-%m-%d")
        except ValueError:
            continue
        if dstr in seen_uk:
            continue
        mains_drawn = [parse_int_clean(parts[i]) for i in range(5, 11)]
        bonus = parse_int_clean(parts[11])
        if any(x is None for x in mains_drawn) or bonus is None:
            continue
        jp = parse_float_eu(parts[12])
        winners = parse_int_clean(parts[13])
        extra = {}
        if len(parts) > 14 and parts[14]:
            extra["machine"] = parts[14]
        if len(parts) > 15 and parts[15]:
            extra["ballset"] = parts[15]
        seen_uk.add(dstr)
        draws.append(
            make_row(
                game_id="gb_lotto",
                iso2="GB",
                draw_date=dstr,
                draw_number=draw_no,
                main_numbers=[int(x) for x in mains_drawn],
                main_numbers_drawn_order=[int(x) for x in mains_drawn],
                bonus_numbers=[bonus],
                extra_label=extra or None,
                jackpot_local=jp if (jp is not None and jp > 0) else None,
                jackpot_currency="GBP" if (jp is not None and jp > 0) else None,
                jackpot_winners=winners,
                source_id=src_uk,
            )
        )
        counts[src_uk] += 1

    # 2. UK Thunderball (1999-2026, all 28 years)
    src_tb = "agent_europe_draws_gb_thunderball_html"
    tb_pages = json.loads(gzip.open(RAW_DIR / "uk/gb_thunderball_1999_2026_html.json.gz", "rt", encoding="utf-8").read())
    seen_tb: set[str] = set()
    for yr, html in sorted(tb_pages.items()):
        if "detected unusual traffic" in html.lower():
            continue
        soup = BeautifulSoup(html, "html.parser")
        for tr in soup.find_all("tr"):
            tds = tr.find_all("td")
            if len(tds) < 2:
                continue
            m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\s+(\d{4})", tds[0].get_text(" ", strip=True))
            if not m:
                continue
            dstr = datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", "%d %B %Y").strftime("%Y-%m-%d")
            if dstr in seen_tb:
                continue
            nums = [int(n) for n in re.findall(r"\d+", tds[1].get_text(" ", strip=True))]
            if len(nums) != 6:
                continue
            seen_tb.add(dstr)
            draws.append(
                make_row(
                    game_id="gb_thunderball",
                    iso2="GB",
                    draw_date=dstr,
                    main_numbers=nums[:5],
                    bonus_numbers=[nums[5]],
                    source_id=src_tb,
                )
            )
            counts[src_tb] += 1

    # 3. UK Set For Life (clean non-CAPTCHA years)
    src_sfl = "agent_europe_draws_gb_set_for_life_html"
    sfl_pages = json.loads(gzip.open(RAW_DIR / "uk/gb_set_for_life_2019_2026_html.json.gz", "rt", encoding="utf-8").read())
    seen_sfl: set[str] = set()
    for yr, html in sorted(sfl_pages.items()):
        if "detected unusual traffic" in html.lower():
            continue
        soup = BeautifulSoup(html, "html.parser")
        for tr in soup.find_all("tr"):
            tds = tr.find_all("td")
            if len(tds) < 2:
                continue
            m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\s+(\d{4})", tds[0].get_text(" ", strip=True))
            if not m:
                continue
            dstr = datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", "%d %B %Y").strftime("%Y-%m-%d")
            if dstr in seen_sfl:
                continue
            nums = [int(n) for n in re.findall(r"\d+", tds[1].get_text(" ", strip=True))]
            if len(nums) != 6:
                continue
            seen_sfl.add(dstr)
            draws.append(
                make_row(
                    game_id="gb_set_for_life",
                    iso2="GB",
                    draw_date=dstr,
                    main_numbers=nums[:5],
                    bonus_numbers=[nums[5]],
                    source_id=src_sfl,
                )
            )
            counts[src_sfl] += 1

    # 4. Irish Lotto (31 clean years spanning all 5 regimes 1988-2019)
    src_ie = "agent_europe_draws_ie_lotto_html"
    ie_pages = json.loads(gzip.open(RAW_DIR / "ireland/ie_lotto_1988_2026_html.json.gz", "rt", encoding="utf-8").read())
    seen_ie: set[str] = set()
    for yr, html in sorted(ie_pages.items()):
        if "detected unusual traffic" in html.lower():
            continue
        soup = BeautifulSoup(html, "html.parser")
        for tr in soup.find_all("tr"):
            tds = tr.find_all("td")
            if len(tds) < 2:
                continue
            m = re.search(r"(\d{1,2})\s*(?:st|nd|rd|th)?\s+([A-Za-z]+)\s+(\d{4})", tds[0].get_text(" ", strip=True))
            if not m:
                continue
            dstr = datetime.strptime(f"{m.group(1)} {m.group(2)[:3]} {m.group(3)}", "%d %b %Y").strftime("%Y-%m-%d")
            if dstr in seen_ie:
                continue
            nums = [int(n) for n in re.findall(r"\d+", tds[1].get_text(" ", strip=True))]
            if len(nums) not in (6, 7):
                continue
            seen_ie.add(dstr)
            draws.append(
                make_row(
                    game_id="ie_lotto",
                    iso2="IE",
                    draw_date=dstr,
                    main_numbers=nums[:6],
                    bonus_numbers=[nums[6]] if len(nums) == 7 else [],
                    source_id=src_ie,
                )
            )
            counts[src_ie] += 1


def parse_switzerland(draws: list[dict[str, Any]], counts: Counter[str]) -> None:
    src = "agent_europe_draws_ch_swisslotto"
    seen: set[str] = set()
    with (RAW_DIR / "switzerland/ch_swisslotto_1970_2016.csv").open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            dstr = r["# Draw"].strip()
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", dstr) or dstr in seen:
                continue
            mains = [int(x) for x in ast.literal_eval(r["Numbers"])]
            rules_txt = r.get("Rules", "")
            mx = 40 if "1 to 40" in rules_txt else (42 if "1 to 42" in rules_txt else 45)
            comp = parse_int_clean(r.get("Complementary #"))
            lucky = parse_int_clean(r.get("Lucky #"))
            # Quarantine 13 corrupted upstream 1979 rows (zero/duplicate/out-of-range balls)
            if len(mains) != 6 or len(set(mains)) != 6 or min(mains) < 1 or max(mains) > mx:
                continue
            if comp is not None and (comp < 1 or comp > mx):
                continue
            if lucky is not None and (lucky < 1 or lucky > 6):
                continue
            bonus = [lucky] if lucky is not None else ([comp] if comp is not None else [])
            seen.add(dstr)
            draws.append(
                make_row(
                    game_id="ch_swiss_lotto",
                    iso2="CH",
                    draw_date=dstr,
                    main_numbers=mains,
                    bonus_numbers=bonus,
                    source_id=src,
                )
            )
            counts[src] += 1


def parse_hungary(draws: list[dict[str, Any]], counts: Counter[str]) -> None:
    def _parse_hu_date(s: str) -> str | None:
        m = re.match(r"(\d{4})\.(\d{2})\.(\d{2})", s.strip())
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else None

    # 1. Otoslotto (5/90, 1957-2026)
    src = "agent_europe_draws_hu_otos"
    seen: set[str] = set()
    for line in (RAW_DIR / "hungary/hu_otos.csv").read_text(encoding="utf-8-sig").splitlines():
        p = [x.strip() for x in line.split(";")]
        if len(p) < 16 or not p[0].isdigit():
            continue
        yr, wk = int(p[0]), int(p[1])
        dstr = _parse_hu_date(p[2])
        derived = False
        if not dstr:
            dstr = iso_date_from_week(yr, wk, 6)  # Saturday
            derived = True
        nums = [parse_int_clean(x) for x in p[11:16]]
        if any(x is None for x in nums):
            continue
        seq = 1
        while make_draw_id("hu_otoslotto", dstr, seq) in seen:
            seq += 1
        seen.add(make_draw_id("hu_otoslotto", dstr, seq))
        w = parse_int_clean(p[3])
        jp = parse_float_eu(p[4])
        if jp == 0:
            jp = None
        draws.append(
            make_row(
                game_id="hu_otoslotto",
                iso2="HU",
                draw_date=dstr,
                seq=seq,
                draw_number=f"{yr}-W{wk:02d}",
                main_numbers=[int(x) for x in nums],
                extra_label={"date_derived_from_iso_week": True} if derived else None,
                jackpot_local=jp,
                jackpot_currency="HUF" if jp is not None else None,
                jackpot_winners=w,
                source_id=src,
            )
        )
        counts[src] += 1

    # 2. Hatoslotto (6/45, 1988-2026)
    src = "agent_europe_draws_hu_hatos"
    seen_h: set[str] = set()
    for line in (RAW_DIR / "hungary/hu_hatos.csv").read_text(encoding="utf-8-sig").splitlines():
        p = [x.strip() for x in line.split(";")]
        if len(p) < 20 or not p[0].isdigit():
            continue
        yr, wk = int(p[0]), int(p[1])
        dow_txt = p[2].lower()
        dstr = _parse_hu_date(p[3])
        derived = False
        if not dstr:
            wd = HU_DAY_MAP.get(dow_txt, 7)
            dstr = iso_date_from_week(yr, wk, wd)
            derived = True
        balls = [int(x) for x in p[14:] if x.isdigit()]
        if len(balls) not in (6, 7):
            continue
        seq = 1
        while make_draw_id("hu_hatoslotto", dstr, seq) in seen_h:
            seq += 1
        seen_h.add(make_draw_id("hu_hatoslotto", dstr, seq))
        w = parse_int_clean(p[4])
        jp = parse_float_eu(p[5])
        if jp == 0:
            jp = None
        draws.append(
            make_row(
                game_id="hu_hatoslotto",
                iso2="HU",
                draw_date=dstr,
                seq=seq,
                draw_number=f"{yr}-W{wk:02d}",
                main_numbers=balls[:6],
                bonus_numbers=[balls[6]] if len(balls) == 7 else [],
                extra_label={"date_derived_from_iso_week": True} if derived else None,
                jackpot_local=jp,
                jackpot_currency="HUF" if jp is not None else None,
                jackpot_winners=w,
                source_id=src,
            )
        )
        counts[src] += 1

    # 3. Skandinav lotto (7/35 double draw: seq=1 mechanical, seq=2 manual)
    src = "agent_europe_draws_hu_skandi"
    seen_sk: set[str] = set()
    for line in (RAW_DIR / "hungary/hu_skandi.csv").read_text(encoding="utf-8-sig").splitlines():
        p = [x.strip() for x in line.split(";")]
        if len(p) < 25 or not p[0].isdigit():
            continue
        yr, wk = int(p[0]), int(p[1])
        dstr = _parse_hu_date(p[2])
        derived = False
        if not dstr:
            dstr = iso_date_from_week(yr, wk, 3)  # Wednesday
            derived = True
        balls = [int(x) for x in p[11:25] if x.isdigit()]
        if len(balls) != 14 or dstr in seen_sk:
            continue
        seen_sk.add(dstr)
        w = parse_int_clean(p[3])
        jp = parse_float_eu(p[4])
        if jp == 0:
            jp = None
        for seq, dtype, subset in [(1, "mechanical", balls[:7]), (2, "manual", balls[7:14])]:
            extra: dict[str, Any] = {"draw_type": dtype}
            if derived:
                extra["date_derived_from_iso_week"] = True
            draws.append(
                make_row(
                    game_id="hu_skandinav_lotto",
                    iso2="HU",
                    draw_date=dstr,
                    seq=seq,
                    draw_number=f"{yr}-W{wk:02d}",
                    main_numbers=subset,
                    extra_label=extra,
                    jackpot_local=jp if seq == 1 else None,
                    jackpot_currency="HUF" if (jp is not None and seq == 1) else None,
                    jackpot_winners=w if seq == 1 else None,
                    source_id=src,
                )
            )
            counts[src] += 1

    # 4. Hungarian Keno (20/80, 1996-2026)
    src = "agent_europe_draws_hu_keno"
    raw_keno = [l.split(";") for l in (RAW_DIR / "hungary/hu_keno.csv").read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    # Pre-group missing-date rows by (yr, wk) so we assign Mon..Fri cleanly in chronological order
    missing_groups: dict[tuple[int, int], list[list[str]]] = defaultdict(list)
    dated_rows: list[tuple[str, int, int, list[int], bool]] = []
    for p in raw_keno:
        if len(p) < 24 or not p[0].strip().isdigit():
            continue
        yr, wk = int(p[0].strip()), int(p[1].strip())
        dstr = _parse_hu_date(p[3])
        if dstr:
            nums = [parse_int_clean(x) for x in p[4:24]]
            if not any(x is None for x in nums):
                dated_rows.append((dstr, yr, wk, [int(x) for x in nums], False))
        else:
            missing_groups[(yr, wk)].append(p)
    for (yr, wk), grp in missing_groups.items():
        # CSV is newest-first within each week; reverse to chronological Mon..Fri
        for idx, p in enumerate(reversed(grp), start=1):
            nums = [parse_int_clean(x) for x in p[4:24]]
            if not any(x is None for x in nums):
                dstr = iso_date_from_week(yr, wk, min(idx, 7))
                dated_rows.append((dstr, yr, wk, [int(x) for x in nums], True))
    seen_k: set[str] = set()
    for dstr, yr, wk, nums, derived in dated_rows:
        seq = 1
        while make_draw_id("hu_keno", dstr, seq) in seen_k:
            seq += 1
        seen_k.add(make_draw_id("hu_keno", dstr, seq))
        draws.append(
            make_row(
                game_id="hu_keno",
                iso2="HU",
                draw_date=dstr,
                seq=seq,
                draw_number=f"{yr}-W{wk:02d}",
                main_numbers=nums,
                extra_label={"date_derived_from_iso_week": True} if derived else None,
                source_id=src,
            )
        )
        counts[src] += 1

    # 5. Hungarian Joker (6-digit, 1995-2026)
    src = "agent_europe_draws_hu_joker"
    seen_j: set[str] = set()
    for line in (RAW_DIR / "hungary/hu_joker.csv").read_text(encoding="utf-8-sig").splitlines():
        p = [x.strip() for x in line.split(";")]
        if len(p) < 19 or not p[0].isdigit():
            continue
        yr, wk = int(p[0]), int(p[1])
        dstr = _parse_hu_date(p[2])
        derived = False
        if not dstr:
            dstr = iso_date_from_week(yr, wk, 6)  # Saturday
            derived = True
        digits = [x for x in p[13:19] if re.fullmatch(r"\d", x)]
        if len(digits) != 6 or dstr in seen_j:
            continue
        seen_j.add(dstr)
        w = parse_int_clean(p[3])
        jp = parse_float_eu(p[4])
        if jp == 0:
            jp = None
        draws.append(
            make_row(
                game_id="hu_joker",
                iso2="HU",
                draw_date=dstr,
                draw_number=f"{yr}-W{wk:02d}",
                ticket_number_str="".join(digits),
                extra_label={"date_derived_from_iso_week": True} if derived else None,
                jackpot_local=jp,
                jackpot_currency="HUF" if jp is not None else None,
                jackpot_winners=w,
                source_id=src,
            )
        )
        counts[src] += 1


def parse_poland(draws: list[dict[str, Any]], counts: Counter[str]) -> None:
    specs = [
        ("pl_lotto", "poland/pl_dl_lotto_1957_2026.txt", "agent_europe_draws_pl_lotto", 6),
        ("pl_mini_lotto", "poland/pl_el_minilotto_1976_2026.txt", "agent_europe_draws_pl_minilotto", 5),
        ("pl_multi_multi", "poland/pl_ml_multimulti_1996_2026.txt", "agent_europe_draws_pl_multimulti", 20),
    ]
    for gid, rel, src, expected_k in specs:
        seq_per_date: Counter[str] = Counter()
        for line in (RAW_DIR / rel).read_text(encoding="latin-1", errors="replace").splitlines():
            m = re.match(r"^\s*(\d+)\.\s+(\d{2})\.(\d{2})\.(\d{4})\s+([\d,]+)\s*$", line)
            if not m:
                continue
            dno = m.group(1)
            dstr = f"{m.group(4)}-{m.group(3)}-{m.group(2)}"
            nums = [int(x) for x in m.group(5).split(",") if x.isdigit()]
            if len(nums) != expected_k:
                continue
            seq_per_date[dstr] += 1
            draws.append(
                make_row(
                    game_id=gid,
                    iso2="PL",
                    draw_date=dstr,
                    seq=seq_per_date[dstr],
                    draw_number=dno,
                    main_numbers=nums,
                    source_id=src,
                )
            )
            counts[src] += 1


def parse_norway(draws: list[dict[str, Any]], counts: Counter[str]) -> None:
    src = "agent_europe_draws_no_lotto_api"
    data = json.loads(gzip.open(RAW_DIR / "norway/no_lotto_1986_2026.json.gz", "rt", encoding="utf-8").read())
    seen: set[str] = set()
    for item in data:
        wn = item.get("winnerNumber") or []
        if not wn:
            continue
        dt_utc = datetime.fromisoformat(item["drawDate"].replace("Z", "+00:00"))
        dstr = dt_utc.astimezone(OSLO_TZ).strftime("%Y-%m-%d")
        if dstr in seen:
            continue
        mains_ordered = [
            int(w["number"]) for w in sorted([x for x in wn if x.get("type") == 1], key=lambda z: z.get("drawOrder", 0))
        ]
        bonuses = [int(w["number"]) for w in wn if w.get("type") == 2]
        type3 = [int(w["number"]) for w in wn if w.get("type") == 3]
        if len(mains_ordered) != 7:
            continue
        jp = None
        winners = None
        for pr in item.get("prize") or []:
            if "7" in str(pr.get("name", "")):
                jp = parse_float_eu(pr.get("value"))
                winners = parse_int_clean(pr.get("winners"))
                break
        extra = {"extra_type3_numbers": type3} if type3 else None
        seen.add(dstr)
        draws.append(
            make_row(
                game_id="no_lotto",
                iso2="NO",
                draw_date=dstr,
                draw_number=str(item.get("drawId", "")),
                main_numbers=mains_ordered,
                main_numbers_drawn_order=mains_ordered,
                bonus_numbers=bonuses,
                extra_label=extra,
                jackpot_local=jp if (jp is not None and jp > 0) else None,
                jackpot_currency="NOK" if (jp is not None and jp > 0) else None,
                jackpot_winners=winners,
                source_id=src,
            )
        )
        counts[src] += 1


def parse_veikkaus(draws: list[dict[str, Any]], counts: Counter[str]) -> None:
    specs = [
        ("fi_lotto", "FI", "finland/fi_lotto_1971_2026.json.gz", "agent_europe_draws_fi_lotto_api"),
        ("eu_vikinglotto", "INTL", "pan_europe/eu_vikinglotto_veikkaus_1993_2026.json.gz", "agent_europe_draws_eu_vikinglotto_api"),
    ]
    for gid, iso2, rel, src in specs:
        data = json.loads(gzip.open(RAW_DIR / rel, "rt", encoding="utf-8").read())
        seen_dates: set[str] = set()
        for d in data:
            res = d.get("results") or []
            if not res:
                continue
            r0 = res[0]
            mains = [int(x) for x in (r0.get("primary") or [])]
            bonuses = [int(x) for x in (r0.get("secondary") or [])]
            tertiary = [int(x) for x in (r0.get("tertiary") or [])]
            if not mains:
                continue
            dstr = datetime.fromtimestamp(d["drawTime"] / 1000.0, tz=timezone.utc).astimezone(HEL_TZ).strftime("%Y-%m-%d")
            if dstr in seen_dates:
                continue
            seen_dates.add(dstr)
            # Extract top prize tier (amounts are in cents/pennia -> /100)
            jp = None
            winners = None
            for pt in d.get("prizeTiers") or []:
                if not pt.get("additionalPrizeTier") and pt.get("drawType") == "NORMAL":
                    winners = parse_int_clean(pt.get("shareCount"))
                    sa = pt.get("shareAmount")
                    if sa and sa > 0:
                        jp = round(float(sa) / 100.0, 2)
                    break
            if jp is None:
                for jk in d.get("jackpots") or []:
                    if jk.get("amount") and jk["amount"] > 0:
                        jp = round(float(jk["amount"]) / 100.0, 2)
                        break
            curr = "FIM" if dstr < "2002-01-01" else "EUR"
            extra = {"tertiary_addon": tertiary} if tertiary else None
            draws.append(
                make_row(
                    game_id=gid,
                    iso2=iso2,
                    draw_date=dstr,
                    draw_number=str(d.get("id", "")),
                    main_numbers=mains,
                    bonus_numbers=bonuses,
                    extra_label=extra,
                    jackpot_local=jp,
                    jackpot_currency=curr if jp is not None else None,
                    jackpot_winners=winners,
                    source_id=src,
                )
            )
            counts[src] += 1


def main() -> None:
    games, regimes = get_games_and_regimes()
    draws: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()

    print("=== Parsing all 58 raw archives ===")
    parse_es_el_gordo(draws, counts)
    parse_es_el_nino(draws, counts)
    parse_spain_lotoideas(draws, counts)
    parse_fdj_archives(draws, counts)
    parse_eurojackpot(draws, counts)
    parse_germany_and_austria(draws, counts)
    parse_italy(draws, counts)
    parse_uk_and_ireland(draws, counts)
    parse_switzerland(draws, counts)
    parse_hungary(draws, counts)
    parse_poland(draws, counts)
    parse_norway(draws, counts)
    parse_veikkaus(draws, counts)

    df_draws = pd.DataFrame(draws)
    before = len(df_draws)
    df_draws = df_draws.drop_duplicates(subset=["draw_id"], keep="first").sort_values(
        ["game_id", "draw_date", "draw_id"]
    ).reset_index(drop=True)
    after = len(df_draws)
    print(f"Total parsed draws: {before:,} -> deduplicated: {after:,} across {df_draws['game_id'].nunique()} games")

    # Build sources_manifest.csv from _download_meta.json with exact SHA-256 & record counts
    meta = json.loads((RAW_DIR / "_download_meta.json").read_text(encoding="utf-8"))
    manifest_rows: list[dict[str, Any]] = []
    for entry in meta:
        sid = entry["source_id"]
        local_path = RAW_DIR / entry["rel_path"]
        rec_cnt = counts.get(sid, 0)
        note = ""
        if sid.endswith("_xcheck"):
            note = "Downloaded for independent cross-source reconciliation check (not double-counted in draws.parquet)."
        elif sid == "agent_europe_draws_no_lotto_api":
            note = "Official API returns 2,109 draw records (1986-2026); 792 records (2011-08-27 to 2026-12-19) carry populated winnerNumber arrays."
        elif sid == "agent_europe_draws_ie_lotto_html":
            note = "31 clean archive years (1988-2016, 2018-2019 = 3,110 draws across all 5 regimes); 2017 & 2020-2026 gated by source CAPTCHA and omitted."
        elif sid == "agent_europe_draws_gb_set_for_life_html":
            note = "4 clean archive years (2019, 2020, 2022, 2023); remaining years gated by source CAPTCHA and omitted."
        elif sid == "agent_europe_draws_ch_swisslotto":
            note = "3,316 valid draws (1970-2016) across all 4 regimes; 13 malformed 1979 rows in upstream CSV with zero/duplicate/out-of-range balls quarantined."
        manifest_rows.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=entry["title"],
                url=entry["url"],
                local_path=local_path,
                license_or_terms=entry["license_or_terms"],
                zenodo_tier=entry["zenodo_tier"],
                record_count=rec_cnt,
                notes=note,
            )
        )

    p_games = write_staged_table(AGENT_SLUG, "games", games, as_parquet=False)
    p_regimes = write_staged_table(AGENT_SLUG, "game_rule_regimes", regimes, as_parquet=False)
    p_draws = write_staged_table(AGENT_SLUG, "draws", df_draws, as_parquet=True)
    p_manifest = write_staged_table(AGENT_SLUG, "sources_manifest", manifest_rows, as_parquet=False)

    print(f"Wrote {p_games} ({len(games)} rows)")
    print(f"Wrote {p_regimes} ({len(regimes)} rows)")
    print(f"Wrote {p_draws} ({len(df_draws):,} rows, {p_draws.stat().st_size/1e6:.2f} MB)")
    print(f"Wrote {p_manifest} ({len(manifest_rows)} raw sources)")


if __name__ == "__main__":
    main()
