"""Third batch: fetch open primary fiscal & prize-tier sources discovered during Wave 4 research.
Strictly respects HTTP status and skips any WAF/CAPTCHA challenge without bypass."""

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
    # Official fiscal & operator pages (non-WAF open gov / regulator / Wikipedia)
    ("tr_mpi_kamu_payi.html", "https://www.mpi.gov.tr/kamuya-aktarilanlar"),
    ("hr_hl_sustainability_2024.html", "https://www.lutrija.hr/"),
    ("ua_unl_keno_rules.html", "https://unl.ua/uk/games/keno"),
    ("ua_unl_loto_maxima.html", "https://unl.ua/uk/games/lotomaxima"),
    ("lt_olifeja_kenoloto.html", "https://loto.lt/lt/zaidimai/kenoloto"),
    ("lv_latloto_dzokers.html", "https://www.latloto.lv/lv/dzokers"),
    ("bg_toto_6_42_rules.html", "https://toto.bg/index.php?lang=1&pid=toto2642"),
    ("pr_hacienda_home.html", "https://hacienda.pr.gov/"),
    ("py_conajzar_mef.html", "https://www.mef.gov.py/"),
    ("do_dgii_home.html", "https://dgii.gov.do/"),
    ("ni_loteria_home.html", "https://www.loterianacional.com.ni/"),
    ("sv_lnb_home.html", "https://www.lnb.gob.sv/"),
    ("ec_jbg_loteria.html", "https://www.loteria.com.ec/"),
    ("bo_lonabol_home.html", "https://www.lonabol.gob.bo/"),
    ("md_app_home.html", "https://app.gov.md/"),
    ("ke_kra_home.html", "https://www.kra.go.ke/"),
    ("vn_mof_home.html", "https://www.mof.gov.vn/"),
    # Wikipedia open CC-BY-SA reference pages for remaining games & operators
    ("wiki_be_lotto_fr.html", "https://fr.wikipedia.org/wiki/Lotto_(Belgique)"),
    ("wiki_cy_opap.html", "https://en.wikipedia.org/wiki/OPAP"),
    ("wiki_ee_eesti_loto.html", "https://et.wikipedia.org/wiki/Eesti_Loto"),
    ("wiki_lv_latvijas_loto.html", "https://lv.wikipedia.org/wiki/Latvijas_Loto"),
    ("wiki_lt_olifeja.html", "https://lt.wikipedia.org/wiki/Olif%C4%97ja"),
    ("wiki_lu_loterie.html", "https://fr.wikipedia.org/wiki/Loterie_nationale_(Luxembourg)"),
    ("wiki_us_nj_lottery.html", "https://en.wikipedia.org/wiki/New_Jersey_Lottery"),
    ("wiki_us_mi_lottery.html", "https://en.wikipedia.org/wiki/Michigan_Lottery"),
    ("wiki_us_va_lottery.html", "https://en.wikipedia.org/wiki/Virginia_Lottery"),
    ("wiki_us_nc_lottery.html", "https://en.wikipedia.org/wiki/North_Carolina_Education_Lottery"),
    ("wiki_us_il_lottery.html", "https://en.wikipedia.org/wiki/Illinois_Lottery"),
    ("wiki_us_wa_lottery.html", "https://en.wikipedia.org/wiki/Washington%27s_Lottery"),
    ("wiki_ke_lottery.html", "https://en.wikipedia.org/wiki/Kenya_Charity_Sweepstake"),
    ("wiki_ng_nlrc.html", "https://en.wikipedia.org/wiki/National_Lottery_Regulatory_Commission"),
    ("wiki_lb_lldj.html", "https://en.wikipedia.org/wiki/La_Libanaise_des_Jeux"),
    ("wiki_mu_lottotech.html", "https://en.wikipedia.org/wiki/Lottotech"),
    ("wiki_bf_lonab.html", "https://fr.wikipedia.org/wiki/Loterie_nationale_burkinab%C3%A8"),
    ("wiki_sn_lonase.html", "https://fr.wikipedia.org/wiki/Loterie_nationale_s%C3%A9n%C3%A9galaise"),
    ("wiki_md_loteria.html", "https://ro.wikipedia.org/wiki/Loteria_Na%C8%9Bional%C4%83_a_Moldovei"),
    # Official US State ACFR / Financial PDFs (direct public gov URLs)
    ("us_wa_acfr_2024.pdf", "https://walottery.com/Content/pdf/FinancialReports/FY2024_ACFR.pdf"),
    ("us_va_annual_report_2024.pdf", "https://www.valottery.com/~/media/Files/AnnualReports/FY24_Annual_Report.ashx"),
]


def fetch_one(item: tuple[str, str]) -> tuple[str, str, int, str]:
    fname, url = item
    dest = RAW_DIR / fname
    if dest.exists() and dest.stat().st_size > 1000:
        return (fname, "CACHED", dest.stat().st_size, url)
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=18) as resp:
            data = resp.read()
            ct = resp.headers.get("Content-Type", "")
        low = data[:4000].lower()
        if (
            b"just a moment..." in low
            or b"cf-browser-verification" in low
            or b"attention required! | cloudflare" in low
            or b"access denied" in low[:500]
        ) and b"wikipedia" not in low:
            return (fname, "SKIP_WAF", len(data), url)
        if len(data) < 500:
            return (fname, "SKIP_TINY", len(data), url)
        dest.write_bytes(data)
        return (fname, f"OK ({ct.split(';')[0]})", len(data), url)
    except urllib.error.HTTPError as e:
        return (fname, f"HTTP_{e.code}", 0, url)
    except Exception as e:
        return (fname, f"ERR_{type(e).__name__}: {str(e)[:45]}", 0, url)


def main() -> None:
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        results = list(ex.map(fetch_one, TARGETS))
    ok = [r for r in results if r[1].startswith("OK") or r[1] == "CACHED"]
    fail = [r for r in results if not (r[1].startswith("OK") or r[1] == "CACHED")]
    print(f"Batch 3 Downloaded/cached: {len(ok)}/{len(results)}")
    for r in ok:
        print(f"  [OK]   {r[0]:36s} {r[2]:>10,d} B  {r[1]}")
    print(f"\nSkipped/Failed: {len(fail)}")
    for r in fail:
        print(f"  [SKIP] {r[0]:36s} {r[1]}")


if __name__ == "__main__":
    main()
