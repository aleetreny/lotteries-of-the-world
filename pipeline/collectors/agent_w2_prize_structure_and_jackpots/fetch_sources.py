"""Fetch and archive authoritative lottery prize-structure & jackpot-record sources.

Uses polite batched Wikimedia Query API requests (max 20 titles/request per wiki)
plus direct official operator pages, storing all raw artifacts strictly under:
    data/raw/agent_w2_prize_structure_and_jackpots/
Never bypasses CAPTCHA/anti-bot gates; skips any non-200 or challenged response cleanly.
"""

from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, build_source_entry, utc_now_iso

AGENT_SLUG = "agent_w2_prize_structure_and_jackpots"
RAW_DIR = DATA_RAW / AGENT_SLUG
USER_AGENT = "LotteryAtlasDataset/1.0 (https://github.com/lottery-atlas; academic-open-data)"


@dataclass(frozen=True)
class DirectSource:
    source_id: str
    filename: str
    title: str
    url: str
    license_or_terms: str
    zenodo_tier: str
    notes: str = ""


@dataclass(frozen=True)
class WikiSource:
    source_id: str
    lang: str
    page: str
    filename: str
    title: str
    notes: str = ""


DIRECT_SOURCES: list[DirectSource] = [
    DirectSource(
        "w2_6_powerball_official",
        "powerball_official.html",
        "Powerball Official Prize Chart & Rules (MUSL)",
        "https://www.powerball.com/powerball-prize-chart",
        "Official Public Game Rules (Facts)",
        "public_facts_only",
        "Official US Powerball 9-tier prize chart and odds.",
    ),
    DirectSource(
        "w2_6_megamillions_official",
        "megamillions_official.html",
        "Mega Millions Official How To Play & 2025 $5 Prize Matrix",
        "https://www.megamillions.com/How-to-Play.aspx",
        "Official Public Game Rules (Facts)",
        "public_facts_only",
        "Official Mega Millions April 2025 5/70+1/24 $5 built-in multiplier rules.",
    ),
    DirectSource(
        "w2_6_millionaire_for_life",
        "millionaire_for_life_official.html",
        "Millionaire For Life Official Game Info (MUSL 2026)",
        "https://www.powerball.com/millionaire-for-life",
        "Official Public Game Rules (Facts)",
        "public_facts_only",
        "Official 2026 US multi-state 5/58+1/5 lifetime annuity game.",
    ),
    DirectSource(
        "w2_6_gh_nla_official",
        "gh_nla_official.html",
        "Ghana National Lottery Authority (NLA) Official Site (5/90)",
        "https://www.nla.com.gh/",
        "Official Public Game Rules (Facts)",
        "public_facts_only",
        "Ghana NLA 5/90 official operator reference.",
    ),
    DirectSource(
        "w2_6_ae_uae_lottery",
        "ae_uae_lottery_official.html",
        "The UAE Lottery Official Portal (Lucky Day 6/31+1/12)",
        "https://www.theuaelottery.ae/",
        "Official Public Game Rules (Facts)",
        "public_facts_only",
        "Official federally licensed UAE Lottery Lucky Day reference.",
    ),
    DirectSource(
        "w2_6_singaporepools_toto",
        "sg_singaporepools_toto.html",
        "Singapore Pools TOTO Official How To Play & Prize Groups",
        "https://www.singaporepools.com.sg/en/product/Pages/toto_htp.aspx",
        "Official Public Game Rules (Facts)",
        "public_facts_only",
        "Official Singapore Pools TOTO 6/49 7-group prize allocation rules.",
    ),
    DirectSource(
        "w2_6_singaporepools_4d",
        "sg_singaporepools_4d.html",
        "Singapore Pools 4D Official How To Play & Fixed Payout Table",
        "https://www.singaporepools.com.sg/en/product/Pages/4d_htp.aspx",
        "Official Public Game Rules (Facts)",
        "public_facts_only",
        "Official Singapore Pools 4D Big/Small payout table.",
    ),
]

WIKI_SOURCES: list[WikiSource] = [
    # English Wikipedia (batched!)
    WikiSource("w2_6_euromillions_wiki", "en", "EuroMillions", "wiki_en_euromillions.json", "Wikipedia: EuroMillions (13-tier shares & €250M records)", "EuroMillions prize allocation and record jackpots."),
    WikiSource("w2_6_eurojackpot_wiki", "en", "Eurojackpot", "wiki_en_eurojackpot.json", "Wikipedia: Eurojackpot (12-tier shares & €120M records)", "Eurojackpot prize allocation and €90M/€120M winners."),
    WikiSource("w2_6_eu_vikinglotto_wiki", "en", "Vikinglotto", "wiki_en_vikinglotto.json", "Wikipedia: Vikinglotto (6/48+1/5 rules & €35M records)", "Nordic transnational Vikinglotto rules."),
    WikiSource("w2_6_uk_lotto_wiki", "en", "National Lottery (United Kingdom)", "wiki_en_uk_lotto.json", "Wikipedia: UK National Lottery (Lotto & Thunderball)", "UK Lotto 6/59 & Thunderball rules and £66M record."),
    WikiSource("w2_6_ie_lotto_wiki", "en", "National Lottery (Ireland)", "wiki_en_ie_lotto.json", "Wikipedia: Irish National Lottery (Lotto 6/47 & €19.06M)", "Irish Lotto tiers and record jackpot."),
    WikiSource("w2_6_us_jackpots_wiki", "en", "Lottery jackpot records", "wiki_en_lottery_jackpot_records.json", "Wikipedia: Lottery jackpot records (US & Global)", "Global verified record lottery jackpots ledger."),
    WikiSource("w2_6_powerball_wiki", "en", "Powerball", "wiki_en_us_powerball.json", "Wikipedia: Powerball (MUSL rules & top jackpots)", "US Powerball prize tiers, 68.01% pool, top jackpots."),
    WikiSource("w2_6_megamillions_wiki", "en", "Mega Millions", "wiki_en_us_mega_millions.json", "Wikipedia: Mega Millions (2025 $5 rules & top jackpots)", "US Mega Millions 2025 overhaul and top jackpots."),
    WikiSource("w2_6_ca_lotto649_wiki", "en", "Lotto 6/49", "wiki_en_ca_lotto_649.json", "Wikipedia: Lotto 6/49 (Classic + Gold Ball & records)", "Canada Lotto 6/49 tiers and C$68M/C$64M records."),
    WikiSource("w2_6_ca_lottomax_wiki", "en", "Lotto Max", "wiki_en_ca_lotto_max.json", "Wikipedia: Lotto Max (7/50 & 7/52 rules & C$80M/C$90M)", "Canada Lotto Max tiers and records."),
    WikiSource("w2_6_jp_takarakuji_wiki", "en", "Takarakuji", "wiki_en_jp_takarakuji.json", "Wikipedia: Takarakuji (Nenmatsu Jumbo & Japanese Loto)", "Japan Takarakuji statutory payout framework."),
    WikiSource("w2_6_hk_marksix_wiki", "en", "Mark Six", "wiki_en_hk_marksix.json", "Wikipedia: Mark Six (HKJC 7-division rules & records)", "Hong Kong Mark Six prize rules and HK$193.7M record."),
    WikiSource("w2_6_sg_toto_wiki", "en", "Toto (lottery)", "wiki_en_sg_toto.json", "Wikipedia: Singapore Pools TOTO (7 prize groups & records)", "Singapore TOTO prize groups and S$19.4M record."),
    WikiSource("w2_6_sg_4d_wiki", "en", "4-Digits", "wiki_en_sg_4d.json", "Wikipedia: 4-Digits (Singapore 4D & Malaysia Magnum 4D)", "Southeast Asian 4D fixed payout tables."),
    WikiSource("w2_6_au_powerball_wiki", "en", "Powerball (Australia)", "wiki_en_au_powerball.json", "Wikipedia: Powerball Australia (9 divisions & A$200M)", "Australia Powerball divisions and records."),
    WikiSource("w2_6_au_ozlotto_wiki", "en", "Oz Lotto", "wiki_en_au_ozlotto.json", "Wikipedia: Oz Lotto (7 divisions & A$111.97M)", "Australia Oz Lotto divisions and records."),
    WikiSource("w2_6_au_tattslotto_wiki", "en", "TattsLotto", "wiki_en_au_tattslotto.json", "Wikipedia: TattsLotto / Saturday Lotto (6 divisions)", "Australia Saturday Lotto divisions."),
    WikiSource("w2_6_nz_lotto_wiki", "en", "Lotto New Zealand", "wiki_en_nz_lotto.json", "Wikipedia: Lotto New Zealand (Powerball & NZ$55M record)", "New Zealand Lotto & Powerball divisions and records."),
    WikiSource("w2_6_th_glo_wiki", "en", "Thai lottery", "wiki_en_th_glo.json", "Wikipedia: Thai Government Lottery (1M-ticket table)", "Complete Thai GLO ฿80 / ฿48M statutory prize table."),
    WikiSource("w2_6_ph_pcso_wiki", "en", "Philippine Charity Sweepstakes Office", "wiki_en_ph_pcso.json", "Wikipedia: PCSO Philippines (Ultra Lotto 6/58 & ₱1.18B)", "PCSO 55% prize fund and Philippine record jackpots."),
    WikiSource("w2_6_in_kerala_wiki", "en", "Kerala State Lotteries", "wiki_en_in_kerala.json", "Wikipedia: Kerala State Lotteries (Thiruvonam Bumper)", "Kerala State Lottery statutory framework."),
    WikiSource("w2_6_za_lotto_wiki", "en", "South African National Lottery", "wiki_en_za_lotto.json", "Wikipedia: South African National Lottery (Lotto & PowerBall)", "South Africa Lotto & PowerBall tiers and R232M record."),
    WikiSource("w2_6_il_mifal_wiki", "en", "Mifal HaPayis", "wiki_en_il_mifal.json", "Wikipedia: Mifal HaPayis (Israel Lotto framework)", "Israel Mifal HaPayis Lotto framework."),
    # Spanish Wikipedia (batched!)
    WikiSource("w2_6_el_gordo_wiki_es", "es", "Sorteo Extraordinario de Navidad", "wiki_es_el_gordo.json", "Wikipedia (ES): Sorteo Extraordinario de Navidad (100k table)", "Complete El Gordo 100,000-billete prize table."),
    WikiSource("w2_6_el_nino_wiki_es", "es", "Sorteo Extraordinario del Niño", "wiki_es_el_nino.json", "Wikipedia (ES): Sorteo Extraordinario del Niño (100k table)", "Complete El Niño 100,000-billete prize table."),
    WikiSource("w2_6_primitiva_wiki_es", "es", "Lotería Primitiva de España", "wiki_es_primitiva.json", "Wikipedia (ES): La Primitiva (SELAE categories & records)", "La Primitiva prize categories and records."),
    WikiSource("w2_6_bonoloto_wiki_es", "es", "BonoLoto", "wiki_es_bonoloto.json", "Wikipedia (ES): BonoLoto (SELAE categories & records)", "BonoLoto prize categories and records."),
    WikiSource("w2_6_ar_quini6_wiki", "es", "Quini 6", "wiki_es_ar_quini6.json", "Wikipedia (ES): Quini 6 (Argentina Santa Fe rules)", "Quini 6 6/46 modalities and rules."),
    WikiSource("w2_6_co_baloto_wiki", "es", "Baloto", "wiki_es_co_baloto.json", "Wikipedia (ES): Baloto (Colombia 5/43+1/16 & COP 117B)", "Baloto prize tiers and Colombian records."),
    WikiSource("w2_6_pe_latinka_wiki", "es", "La Tinka", "wiki_es_pe_latinka.json", "Wikipedia (ES): La Tinka (Peru rules & records)", "La Tinka Peru prize tiers and history."),
    WikiSource("w2_6_mx_lotenal_wiki", "es", "Lotería Nacional (México)", "wiki_es_mx_lotenal.json", "Wikipedia (ES): Lotería Nacional México (Sorteo Mayor)", "Mexican traditional lottery and Melate."),
    WikiSource("w2_6_cl_loto_wiki", "es", "Polla Chilena de Beneficencia", "wiki_es_cl_polla.json", "Wikipedia (ES): Polla Chilena de Beneficencia (Loto)", "Chilean Polla Loto statutory structure."),
    # French Wikipedia (batched!)
    WikiSource("w2_6_fr_loto_wiki", "fr", "Loto", "wiki_fr_loto.json", "Wikipedia (FR): FDJ Loto (rangs de gains & records)", "FDJ Loto 5/49+1/10 rules and €30M record."),
    WikiSource("w2_6_eurodreams_wiki_fr", "fr", "EuroDreams", "wiki_fr_eurodreams.json", "Wikipedia (FR): EuroDreams (6 tiers & annuity rules)", "EuroDreams 6/40+1/5 prize structure."),
    # German Wikipedia (batched!)
    WikiSource("w2_6_de_6aus49_wiki", "de", "Lotto", "wiki_de_lotto_6aus49.json", "Wikipedia (DE): LOTTO 6aus49 (9 Gewinnklassen & records)", "German LOTTO 6aus49 rules and €48.58M record."),
    WikiSource("w2_6_at_lotto_wiki", "de", "Österreichische Lotterien", "wiki_de_at_lotto.json", "Wikipedia (DE): Österreichische Lotterien (Lotto 6aus45)", "Austrian Lotto 6/45 rules and €14.9M record."),
    WikiSource("w2_6_ch_swiss_lotto_wiki", "de", "Swiss Lotto", "wiki_de_ch_swiss_lotto.json", "Wikipedia (DE): Swiss Lotto (6/42+1/6 & CHF 70M/64.59M)", "Swiss Lotto rules and record jackpots."),
    # Italian Wikipedia (batched!)
    WikiSource("w2_6_it_superenalotto_wiki", "it", "SuperEnalotto", "wiki_it_superenalotto.json", "Wikipedia (IT): SuperEnalotto (60% montepremi & €371M)", "SuperEnalotto prize pool shares and top jackpots."),
    WikiSource("w2_6_it_lotto_wiki", "it", "Lotto", "wiki_it_lotto.json", "Wikipedia (IT): Gioco del Lotto (fixed multipliers)", "Italian 5/90 Lotto fixed multiplier table."),
    # Portuguese Wikipedia (batched!)
    WikiSource("w2_6_pt_lotaria_wiki", "pt", "Lotaria Nacional", "wiki_pt_lotaria_nacional.json", "Wikipedia (PT): Lotaria Clássica (Santa Casa)", "Portuguese Lotaria Clássica structure."),
    WikiSource("w2_6_br_megasena_wiki", "pt", "Mega-Sena", "wiki_pt_br_megasena.json", "Wikipedia (PT): Mega-Sena (Caixa shares & Mega da Virada)", "Mega-Sena rules and Mega da Virada records."),
    WikiSource("w2_6_br_lotofacil_wiki", "pt", "Lotofácil", "wiki_pt_br_lotofacil.json", "Wikipedia (PT): Lotofácil (Caixa tiers & records)", "Lotofácil 15/25 prize rules."),
    WikiSource("w2_6_br_quina_wiki", "pt", "Quina (loteria)", "wiki_pt_br_quina.json", "Wikipedia (PT): Quina (Caixa 5/80 tiers & records)", "Quina prize rules and Quina de São João."),
    WikiSource("w2_6_br_federal_wiki", "pt", "Loteria Federal", "wiki_pt_br_federal.json", "Wikipedia (PT): Loteria Federal (Caixa 100k bilhetes)", "Loteria Federal passive ticket structure."),
    # Chinese Wikipedia (batched!)
    WikiSource("w2_6_cn_ssq_wiki", "zh", "双色球", "wiki_zh_cn_ssq.json", "Wikipedia (ZH): Double Color Ball (SSQ 6 tiers & ¥680M)", "China Welfare Lottery SSQ rules & records."),
    WikiSource("w2_6_cn_dlt_wiki", "zh", "超级大乐透", "wiki_zh_cn_dlt.json", "Wikipedia (ZH): Super Lotto (DLT 9 tiers & ¥497M)", "China Sports Lottery DLT rules & records."),
    WikiSource("w2_6_tw_lotto_wiki", "zh", "台灣彩券", "wiki_zh_tw_lottery.json", "Wikipedia (ZH): Taiwan Lottery (Big Lotto & Super Lotto)", "Taiwan 6/49 and Super Lotto rules & records."),
    # Japanese Wikipedia (batched!)
    WikiSource("w2_6_jp_loto6_wiki", "ja", "ロト6", "wiki_ja_jp_loto6.json", "Wikipedia (JA): Loto 6 (6/43+1 rules & ¥600M cap)", "Japan Loto 6 prize structure."),
    WikiSource("w2_6_jp_loto7_wiki", "ja", "ロト7", "wiki_ja_jp_loto7.json", "Wikipedia (JA): Loto 7 (7/37+2 rules & ¥1.2B cap)", "Japan Loto 7 prize structure."),
    # Other language editions (1 batched call each!)
    WikiSource("w2_6_nl_staatsloterij_wiki", "nl", "Staatsloterij", "wiki_nl_staatsloterij.json", "Wikipedia (NL): Staatsloterij (Oudejaarstrekking)", "Dutch Staatsloterij rules & €30M top prize."),
    WikiSource("w2_6_pl_lotto_wiki", "pl", "Lotto (gra liczbowa)", "wiki_pl_lotto.json", "Wikipedia (PL): Polish Lotto (51% pool & PLN 36.7M)", "Polish Lotto 6/49 rules and records."),
    WikiSource("w2_6_hu_otoslotto_wiki", "hu", "Ötöslottó", "wiki_hu_otoslotto.json", "Wikipedia (HU): Hungarian Ötöslottó (5/90 & HUF 6.78B)", "Hungarian Ötöslottó rules and records."),
    WikiSource("w2_6_fi_lotto_wiki", "fi", "Lotto (Veikkaus)", "wiki_fi_lotto.json", "Wikipedia (FI): Finnish Lotto (Veikkaus 7/40 & €16.2M)", "Finnish Lotto 41.1% RTP and rules."),
    WikiSource("w2_6_kr_lotto645_wiki", "ko", "로또 6/45", "wiki_ko_kr_lotto645.json", "Wikipedia (KO): South Korea Lotto 6/45 (75/12.5/12.5%)", "Korean Lotto 6/45 rules and ₩40.7B record."),
    WikiSource("w2_6_tr_sayisal_wiki", "tr", "Sayısal Loto", "wiki_tr_sayisal.json", "Wikipedia (TR): Çılgın Sayısal Loto (6/90 rules)", "Turkey Sayısal Loto 6/90 rules."),
    WikiSource("w2_6_cz_sportka_wiki", "cs", "Sportka", "wiki_cs_sportka.json", "Wikipedia (CS): Czech Sportka (6/49 & CZK 400M)", "Czech Sportka rules and record."),
    WikiSource("w2_6_ro_loto_wiki", "ro", "Loteria Română", "wiki_ro_loto.json", "Wikipedia (RO): Loteria Română (Loto 6/49 & RON 50M)", "Romanian Loto 6/49 rules and record."),
    WikiSource("w2_6_gr_tzoker_wiki", "el", "Τζόκερ (παιχνίδι)", "wiki_el_tzoker.json", "Wikipedia (EL): Greece OPAP Tzoker (5/45+1/20)", "Greek Tzoker rules and record jackpots."),
    WikiSource("w2_6_se_lotto_wiki", "sv", "Lotto (Svenska Spel)", "wiki_sv_lotto.json", "Wikipedia (SV): Swedish Lotto 7/35 & Drömvinsten", "Swedish Lotto rules and SEK 237.7M record."),
    WikiSource("w2_6_no_lotto_wiki", "no", "Lotto (Norsk Tipping)", "wiki_no_lotto.json", "Wikipedia (NO): Norwegian Lotto 7/34", "Norwegian Lotto rules and records."),
    WikiSource("w2_6_vn_vietlott_wiki", "vi", "Vietlott", "wiki_vi_vietlott.json", "Wikipedia (VI): Vietlott (Power 6/55 & Mega 6/45)", "Vietnamese Vietlott prize tiers and VND 345B record."),
]


def _http_get(url: str, retries: int = 2) -> tuple[int, bytes, str]:
    for attempt in range(retries + 1):
        req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json,text/html,*/*"})
        try:
            with urlopen(req, timeout=25) as resp:
                return getattr(resp, "status", 200), resp.read(), ""
        except HTTPError as e:
            if e.code == 429 and attempt < retries:
                time.sleep(2.5 * (attempt + 1))
                continue
            return e.code, b"", str(e)
        except (URLError, Exception) as e:
            return 0, b"", str(e)
    return 0, b"", "exhausted retries"


def fetch_wiki_batches() -> tuple[list[dict], list[tuple]]:
    entries: list[dict] = []
    skipped: list[tuple] = []
    by_lang: dict[str, list[WikiSource]] = defaultdict(list)
    for ws in WIKI_SOURCES:
        by_lang[ws.lang].append(ws)

    for lang, items in by_lang.items():
        # Split into chunks of up to 15 titles per request
        for start in range(0, len(items), 15):
            chunk = items[start : start + 15]
            # Check cache first
            to_fetch = []
            for ws in chunk:
                p = RAW_DIR / ws.filename
                if p.exists() and p.stat().st_size > 200:
                    canonical_url = f"https://{ws.lang}.wikipedia.org/wiki/{quote(ws.page.replace(' ', '_'))}"
                    entries.append(
                        build_source_entry(
                            source_id=ws.source_id,
                            agent_slug=AGENT_SLUG,
                            title=ws.title,
                            url=canonical_url,
                            local_path=p,
                            license_or_terms="CC BY-SA 4.0",
                            zenodo_tier="open_cc",
                            record_count=0,
                            notes=ws.notes,
                        )
                    )
                    print(f"  [CACHED]  {ws.source_id:28s} ({p.stat().st_size:>8,d} B)")
                else:
                    to_fetch.append(ws)

            if not to_fetch:
                continue

            titles_param = "|".join(ws.page for ws in to_fetch)
            params = urlencode(
                {
                    "action": "query",
                    "prop": "revisions",
                    "rvslots": "main",
                    "rvprop": "content|timestamp",
                    "redirects": "1",
                    "formatversion": "2",
                    "format": "json",
                    "titles": titles_param,
                }
            )
            api_url = f"https://{lang}.wikipedia.org/w/api.php?{params}"
            status, body, err = _http_get(api_url)
            if status != 200 or not body:
                for ws in to_fetch:
                    skipped.append((ws.source_id, status, err))
                    print(f"  [SKIPPED] {ws.source_id:28s} ({status}: {err})")
                time.sleep(1.5)
                continue

            data = json.loads(body.decode("utf-8", errors="replace"))
            query = data.get("query", {})
            norm_map = {n["from"]: n["to"] for n in query.get("normalized", [])}
            redir_map = {r["from"]: r["to"] for r in query.get("redirects", [])}
            pages_by_title = {p.get("title", ""): p for p in query.get("pages", [])}

            for ws in to_fetch:
                t = ws.page
                t = norm_map.get(t, t)
                t = redir_map.get(t, t)
                page_obj = pages_by_title.get(t)
                if not page_obj or page_obj.get("missing"):
                    skipped.append((ws.source_id, 404, f"missing title: {ws.page}"))
                    print(f"  [MISSING] {ws.source_id:28s} ({ws.lang}:{ws.page})")
                    continue
                revs = page_obj.get("revisions", [])
                if not revs:
                    skipped.append((ws.source_id, 404, "no revisions"))
                    continue
                out_payload = {
                    "lang": ws.lang,
                    "requested_title": ws.page,
                    "resolved_title": page_obj.get("title"),
                    "pageid": page_obj.get("pageid"),
                    "timestamp": revs[0].get("timestamp"),
                    "wikitext": revs[0].get("slots", {}).get("main", {}).get("content", ""),
                }
                p = RAW_DIR / ws.filename
                p.write_text(json.dumps(out_payload, ensure_ascii=False), encoding="utf-8")
                canonical_url = f"https://{ws.lang}.wikipedia.org/wiki/{quote(page_obj.get('title', ws.page).replace(' ', '_'))}"
                entry = build_source_entry(
                    source_id=ws.source_id,
                    agent_slug=AGENT_SLUG,
                    title=ws.title,
                    url=canonical_url,
                    local_path=p,
                    license_or_terms="CC BY-SA 4.0",
                    zenodo_tier="open_cc",
                    record_count=0,
                    notes=ws.notes,
                )
                entries.append(entry)
                print(f"  [FETCHED] {ws.source_id:28s} ({entry['file_bytes']:>8,d} B)")

            time.sleep(1.2)

    return entries, skipped


def fetch_direct() -> tuple[list[dict], list[tuple]]:
    entries: list[dict] = []
    skipped: list[tuple] = []
    for ds in DIRECT_SOURCES:
        p = RAW_DIR / ds.filename
        if p.exists() and p.stat().st_size > 200:
            entries.append(
                build_source_entry(
                    source_id=ds.source_id,
                    agent_slug=AGENT_SLUG,
                    title=ds.title,
                    url=ds.url,
                    local_path=p,
                    license_or_terms=ds.license_or_terms,
                    zenodo_tier=ds.zenodo_tier,
                    record_count=0,
                    notes=ds.notes,
                )
            )
            print(f"  [CACHED]  {ds.source_id:28s} ({p.stat().st_size:>8,d} B)")
            continue
        status, body, err = _http_get(ds.url, retries=1)
        lower_head = body[:2048].lower()
        if status != 200 or len(body) < 200 or b"cf-challenge" in lower_head or b"just a moment..." in lower_head:
            skipped.append((ds.source_id, status, err or "anti-bot/small"))
            print(f"  [SKIPPED] {ds.source_id:28s} ({status}: {err or 'blocked'})")
            continue
        p.write_bytes(body)
        entry = build_source_entry(
            source_id=ds.source_id,
            agent_slug=AGENT_SLUG,
            title=ds.title,
            url=ds.url,
            local_path=p,
            license_or_terms=ds.license_or_terms,
            zenodo_tier=ds.zenodo_tier,
            record_count=0,
            notes=ds.notes,
        )
        entries.append(entry)
        print(f"  [FETCHED] {ds.source_id:28s} ({entry['file_bytes']:>8,d} B)")
        time.sleep(0.3)
    return entries, skipped


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    # Remove any old unbatched files if leftover
    print("Fetching direct official pages...")
    d_entries, d_skip = fetch_direct()
    print("\nFetching batched Wikipedia reference archives...")
    w_entries, w_skip = fetch_wiki_batches()

    all_entries = d_entries + w_entries
    all_skipped = d_skip + w_skip
    index_path = RAW_DIR / "_fetched_index.json"
    index_path.write_text(
        json.dumps(
            {
                "fetched_at": utc_now_iso(),
                "ok_count": len(all_entries),
                "total": len(DIRECT_SOURCES) + len(WIKI_SOURCES),
                "entries": all_entries,
                "skipped": all_skipped,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"\nArchived {len(all_entries)}/{len(DIRECT_SOURCES) + len(WIKI_SOURCES)} sources into {RAW_DIR}")
    if all_skipped:
        print("Skipped:", all_skipped)


if __name__ == "__main__":
    main()
