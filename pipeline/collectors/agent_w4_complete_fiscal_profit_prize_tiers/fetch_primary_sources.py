"""Concurrently fetch verifiable open primary documents (gov PDFs, audited corporate reports, open data APIs, Wikipedia/operator rulebooks)
into data/raw/agent_w4_complete_fiscal_profit_prize_tiers/ without bypassing any WAF/CAPTCHA."""

from __future__ import annotations

import concurrent.futures
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
AGENT_SLUG = "agent_w4_complete_fiscal_profit_prize_tiers"
RAW_DIR = REPO_ROOT / "data" / "raw" / AGENT_SLUG
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "LotteryAtlasResearch/1.0 (academic open dataset; https://github.com/lottery-atlas; mailto:research@lottery-atlas.org)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/pdf,*/*;q=0.8",
}

TARGETS: list[tuple[str, str]] = [
    # Core open government / corporate PDFs & APIs
    ("allwyn_ar_2025.pdf", "https://investors.opap.gr/~/media/Files/O/Opap-IR/allwyn-international-ag-annual-report-2025-260409.pdf"),
    ("opap_fs_2024.pdf", "https://investors.opap.gr/~/media/Files/O/Opap-IR/Q4%202024/Opap%20Group%20FS%20ENG%202024_final.pdf"),
    ("census_GS00STATEFIN02_lottery.zip", "https://www2.census.gov/programs-surveys/state/data/GS00STATEFIN02.zip"),
    ("co_datos_loterias_transfers_2024.json", "https://www.datos.gov.co/resource/usa4-yg4a.json?$limit=20000"),
    ("co_datos_loterias_sales_2024.json", "https://www.datos.gov.co/resource/2zg4-ahca.json?$limit=20000"),
    # US State Lottery official report index pages / PDFs
    ("us_nj_reports_page.html", "https://www.njlottery.com/en-us/aboutus/givingback/reports.html"),
    ("us_nc_integrity_page.html", "https://nclottery.com/CorporateSocialResponsibility_Integrity"),
    ("us_il_cgfa_wagering_page.html", "https://cgfa.ilga.gov/Resource.aspx?id=25"),
    ("us_va_apa_reports.html", "https://www.apa.virginia.gov/reports/"),
    ("us_wa_annual_reports.html", "https://www.walottery.com/AboutUs/Financials/"),
    ("us_mi_lottery_reports.html", "https://www.michigan.gov/msl/about/financial-information"),
    # European & Global Operator financial & rule pages
    ("ro_loto_bilant_page.html", "https://www.loto.ro/informatii-de-interes-public/bilant-contabil.html"),
    ("hu_szerencsejatek_fin_page.html", "https://rolunk.szerencsejatek.hu/hu/gazdalkodasi-adatok"),
    ("pl_totalizator_2024_page.html", "https://www.totalizator.pl/"),
    ("cy_opap_lotto_rules.html", "https://www.opap.gr/en/lotto-how-to-play"),
    ("lu_high5_rules.html", "https://www.loterie.lu/content/portal/fr/jeux/high-5.html"),
    ("mt_super5_rules.html", "https://www.lottery.mt/super5/how-to-play"),
    ("be_lotto_rules.html", "https://www.loterie-nationale.be/nos-jeux/lotto/comment-jouer"),
    ("sk_tipos_loto_rules.html", "https://www.tipos.sk/loterie/loto"),
    ("si_loterija_loto_rules.html", "https://www.loterija.si/loto"),
    ("hr_lutrija_loto7_rules.html", "https://www.lutrija.hr/loto7"),
    ("hr_lutrija_loto6_rules.html", "https://www.lutrija.hr/loto6"),
    ("is_lotto_rules.html", "https://www.lotto.is/um-lotto/reglur-lotto"),
    ("is_reglugerd_1170_2012.html", "https://island.is/reglugerdir/nr/1170-2012"),
    ("ee_keno_rules.html", "https://www.eestiloto.ee/et/keno/rules"),
    ("lt_jega_rules.html", "https://loto.lt/lt/zaidimai/jega"),
    ("lv_latloto_rules.html", "https://www.latloto.lv/lv/latloto-5-no-35"),
    ("rs_loto_rules.html", "https://www.lutrija.rs/Loto"),
    ("bg_toto_6_49_rules.html", "https://toto.bg/index.php?lang=1&pid=toto2649"),
    ("my_sportstoto_658_rules.html", "https://www.sportstoto.com.my/games_supremetoto.asp"),
    ("my_sportstoto_655_rules.html", "https://www.sportstoto.com.my/games_powertoto.asp"),
    ("my_sportstoto_650_rules.html", "https://www.sportstoto.com.my/games_startoto.asp"),
    ("my_magnum4d_rules.html", "https://www.magnum4d.my/en/how-to-play/4d-classic"),
    ("mu_lottotech_loto_rules.html", "https://www.lottotech.mu/en/loto"),
    ("ma_loterie_loto_rules.html", "https://www.loterie.ma/loto"),
    ("lb_lldj_loto_rules.html", "https://www.lldj.com/en/Games/Loto"),
    ("uy_labanca_5deoro_rules.html", "https://www3.labanca.com.uy/juegos/cinco_de_oro"),
    ("uy_impo_5deoro_decree.html", "https://www.impo.com.uy/bases/decretos/389-2011"),
    ("pr_lotocash_rules.html", "https://loteriasdepuertorico.pr.gov/loteria-electronica/loto-cash/"),
    ("az_azerlotereya_home.html", "https://www.azerlotereya.com/"),
    ("ar_loteria_santafe_home.html", "https://www.loteriasantafe.gov.ar/"),
    ("cr_jps_home.html", "https://www.jps.go.cr/"),
    ("pcso_home.html", "https://www.pcso.gov.ph/"),
    ("lk_nlb_home.html", "https://www.nlb.lk/"),
    ("lk_dlb_home.html", "https://www.dlb.lk/"),
    # Wikipedia open CC-BY-SA rule & reference pages
    ("wiki_no_lotto.html", "https://no.wikipedia.org/wiki/Lotto_(Norsk_Tipping)"),
    ("wiki_dk_lotto.html", "https://da.wikipedia.org/wiki/Lotto_(Danske_Spil)"),
    ("wiki_se_lotto.html", "https://sv.wikipedia.org/wiki/Lotto_(Svenska_Spel)"),
    ("wiki_be_lotto.html", "https://fr.wikipedia.org/wiki/Lotto_(Belgique)"),
    ("wiki_ru_sportloto.html", "https://ru.wikipedia.org/wiki/%D0%A1%D0%BF%D0%BE%D1%80%D1%82%D0%BB%D0%BE%D1%82%D0%BE"),
    ("wiki_my_4d.html", "https://en.wikipedia.org/wiki/4-Digits"),
    ("wiki_uy_5deoro.html", "https://es.wikipedia.org/wiki/5_de_Oro"),
    ("wiki_pa_lnb.html", "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_de_Beneficencia_(Panam%C3%A1)"),
    ("wiki_cr_jps.html", "https://es.wikipedia.org/wiki/Junta_de_Protecci%C3%B3n_Social"),
    ("wiki_ec_loteria.html", "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_del_Ecuador"),
    ("wiki_hr_lutrija.html", "https://hr.wikipedia.org/wiki/Hrvatska_lutrija"),
    ("wiki_sk_loto.html", "https://sk.wikipedia.org/wiki/LOTO_(TIPOS)"),
    ("wiki_si_loterija.html", "https://sl.wikipedia.org/wiki/Loterija_Slovenije"),
    ("wiki_rs_loto.html", "https://sr.wikipedia.org/wiki/%D0%94%D1%80%D0%B6%D0%B0%D0%B2%D0%BD%D0%B0_%D0%BB%D1%83%D1%82%D1%80%D0%B8%D1%98%D0%B0_%D0%A1%D1%80%D0%B1%D0%B8%D1%98%D0%B5"),
    ("wiki_ua_unl.html", "https://uk.wikipedia.org/wiki/%D0%A3%D0%BA%D1%80%D0%B0%D1%97%D0%BD%D1%81%D1%8C%D0%BA%D0%B0_%D0%BD%D0%B0%D1%86%D1%96%D0%BE%D0%BD%D0%B0%D0%BB%D1%8C%D0%BD%D0%B0_%D0%BB%D0%BE%D1%82%D0%B5%D1%80%D0%B5%D1%8F"),
    ("wiki_bg_bst.html", "https://bg.wikipedia.org/wiki/%D0%91%D1%8A%D0%BB%D0%B3%D0%B0%D1%80%D1%81%D0%BA%D0%B8_%D1%81%D0%BF%D0%BE%D1%80%D1%82%D0%B5%D0%BD_%D1%82%D0%BE%D1%82%D0%B0%D0%BB%D0%B8%D0%B7%D0%B0%D1%82%D0%BE%D1%80"),
    ("wiki_tr_milli_piyango.html", "https://tr.wikipedia.org/wiki/Mill%C3%AE_Piyango"),
    ("wiki_mx_lotenal.html", "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_(M%C3%A9xico)"),
    ("wiki_pr_loteria.html", "https://es.wikipedia.org/wiki/Loter%C3%ADa_de_Puerto_Rico"),
    ("wiki_il_mifal_hapais.html", "https://he.wikipedia.org/wiki/%D7%9E%D7%A4%D7%A2%D7%9C_%D7%94%D7%A4%D7%99%D7%A1"),
    ("wiki_vn_vietlott.html", "https://vi.wikipedia.org/wiki/Vietlott"),
    ("wiki_ph_pcso.html", "https://en.wikipedia.org/wiki/Philippine_Charity_Sweepstakes_Office"),
    ("wiki_pl_totalizator.html", "https://pl.wikipedia.org/wiki/Totalizator_Sportowy"),
    ("wiki_hu_szerencsejatek.html", "https://hu.wikipedia.org/wiki/Szerencsej%C3%A1t%C3%A9k_Zrt."),
]


def fetch_one(item: tuple[str, str]) -> tuple[str, str, int, str]:
    fname, url = item
    dest = RAW_DIR / fname
    if dest.exists() and dest.stat().st_size > 1000:
        return (fname, "CACHED", dest.stat().st_size, url)
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = resp.read()
            ct = resp.headers.get("Content-Type", "")
        low = data[:4000].lower()
        if (b"just a moment..." in low or b"cf-browser-verification" in low or b"attention required! | cloudflare" in low) and b"wikipedia" not in low:
            return (fname, "SKIP_WAF_CHALLENGE", len(data), url)
        dest.write_bytes(data)
        return (fname, f"OK ({ct.split(';')[0]})", len(data), url)
    except urllib.error.HTTPError as e:
        return (fname, f"HTTP_{e.code}", 0, url)
    except Exception as e:
        return (fname, f"ERR_{type(e).__name__}: {str(e)[:50]}", 0, url)


def fetch_all() -> None:
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        results = list(ex.map(fetch_one, TARGETS))
    ok = [r for r in results if r[1].startswith("OK") or r[1] == "CACHED"]
    fail = [r for r in results if not (r[1].startswith("OK") or r[1] == "CACHED")]
    print(f"Downloaded/cached: {len(ok)}/{len(results)}")
    for r in ok:
        print(f"  [OK]   {r[0]:40s} {r[2]:>10,d} B  {r[1]}")
    print(f"\nSkipped/Failed: {len(fail)}")
    for r in fail:
        print(f"  [SKIP] {r[0]:40s} {r[1]}  ({r[3]})")


if __name__ == "__main__":
    fetch_all()
