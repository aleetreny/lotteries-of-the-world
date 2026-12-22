"""Second batch: download direct official PDFs discovered from state/operator index pages + official Wikipedia API pages."""

from __future__ import annotations

import concurrent.futures
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
AGENT_SLUG = "agent_w4_complete_fiscal_profit_prize_tiers"
RAW_DIR = REPO_ROOT / "data" / "raw" / AGENT_SLUG

HEADERS = {
    "User-Agent": "LotteryAtlasResearch/1.0 (academic open dataset; https://github.com/lottery-atlas; mailto:research@lottery-atlas.org)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/pdf,*/*;q=0.8",
}

TARGETS: list[tuple[str, str]] = [
    # Direct official US state lottery PDFs
    ("us_nj_annual_report_2025.pdf", "https://www.njlottery.com/content/dam/portal/pdfs/giving_back/2025/FY2025_NJL_AnnualReport2.pdf"),
    ("us_nj_annual_report_2024.pdf", "https://www.njlottery.com/content/dam/portal/pdfs/giving_back/2024/FY2024_NJL_AnnualReport.pdf"),
    ("us_nc_rttp_2025.pdf", "https://nclottery.com/Content/Docs/FY2025-RTTP.pdf"),
    ("us_nc_rttp_2024.pdf", "https://nclottery.com/Content/Docs/RTTP2024_FINAL_web.pdf"),
    # Hungary Szerencsejáték annual reports index
    ("hu_szerencsejatek_reports_list.html", "https://rolunk.szerencsejatek.hu/hu/eves-beszamolok"),
    # Verified Wikipedia pages (exact canonical titles via MediaWiki REST/HTML)
    ("wiki_no_lotto.html", "https://no.wikipedia.org/wiki/Lotto"),
    ("wiki_se_lotto.html", "https://sv.wikipedia.org/wiki/Lotto"),
    ("wiki_be_nationale_loterij.html", "https://nl.wikipedia.org/wiki/Nationale_Loterij_(Belgi%C3%AB)"),
    ("wiki_be_lotto_nl.html", "https://nl.wikipedia.org/wiki/Lotto_(Belgi%C3%AB)"),
    ("wiki_sk_tipos.html", "https://sk.wikipedia.org/wiki/TIPOS"),
    ("wiki_si_loto.html", "https://sl.wikipedia.org/wiki/Loto"),
    ("wiki_rs_drzavna_lutrija.html", "https://sr.wikipedia.org/wiki/%D0%9B%D0%BE%D1%82%D0%BE"),
    ("wiki_pa_lnb.html", "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_de_Beneficencia_de_Panam%C3%A1"),
    ("wiki_pr_loteria.html", "https://en.wikipedia.org/wiki/Puerto_Rico_Lottery"),
    ("wiki_jm_svl.html", "https://en.wikipedia.org/wiki/Supreme_Ventures"),
    ("wiki_tt_nlcb.html", "https://en.wikipedia.org/wiki/National_Lotteries_Control_Board"),
    ("wiki_my_sportstoto.html", "https://en.wikipedia.org/wiki/Sports_Toto"),
    ("wiki_my_magnum.html", "https://en.wikipedia.org/wiki/Magnum_Corporation"),
    ("wiki_is_lotto.html", "https://is.wikipedia.org/wiki/Lott%C3%B3"),
    ("wiki_mt_national_lottery.html", "https://en.wikipedia.org/wiki/Maltco_Lotteries"),
    ("wiki_co_baloto.html", "https://es.wikipedia.org/wiki/Baloto"),
    ("wiki_cl_polla.html", "https://es.wikipedia.org/wiki/Polla_Chilena_de_Beneficencia"),
    ("wiki_pe_la_tinka.html", "https://es.wikipedia.org/wiki/La_Tinka"),
    ("wiki_ru_stoloto.html", "https://ru.wikipedia.org/wiki/%D0%A1%D1%82%D0%BE%D0%BB%D0%BE%D1%82%D0%BE"),
    ("wiki_ro_loteria.html", "https://ro.wikipedia.org/wiki/Loteria_Rom%C3%A2n%C4%83"),
    ("wiki_cz_sazka.html", "https://cs.wikipedia.org/wiki/Sazka"),
    ("wiki_az_azerlotereya.html", "https://az.wikipedia.org/wiki/Az%C9%99rlotereya"),
    ("wiki_kz_satty.html", "https://ru.wikipedia.org/wiki/%D0%9B%D0%BE%D1%82%D0%B5%D1%80%D0%B5%D1%8F_%D0%B2_%D0%9A%D0%B0%D0%B7%D0%B0%D1%85%D1%81%D1%82%D0%B0%D0%BD%D0%B5"),
    ("wiki_ci_lonaci.html", "https://fr.wikipedia.org/wiki/Loterie_nationale_de_C%C3%B4te_d%27Ivoire"),
    ("wiki_sn_lonase.html", "https://fr.wikipedia.org/wiki/Loterie_nationale_s%C3%A9n%C3%A9galaise"),
    ("wiki_bf_lonab.html", "https://fr.wikipedia.org/wiki/Loterie_nationale_burkinab%C3%A8"),
    ("wiki_bj_lnb.html", "https://fr.wikipedia.org/wiki/Loterie_nationale_du_B%C3%A9nin"),
    ("wiki_lk_nlb.html", "https://en.wikipedia.org/wiki/National_Lotteries_Board"),
    ("wiki_do_leidsa.html", "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_(Rep%C3%BAblica_Dominicana)"),
    ("wiki_ar_quini6.html", "https://es.wikipedia.org/wiki/Quini_6"),
    ("wiki_sv_lnb.html", "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_de_Beneficencia_(El_Salvador)"),
    ("wiki_ni_loteria.html", "https://es.wikipedia.org/wiki/Loter%C3%ADa_Nacional_de_Nicaragua"),
]


def fetch_one(item: tuple[str, str]) -> tuple[str, str, int, str]:
    fname, url = item
    dest = RAW_DIR / fname
    if dest.exists() and dest.stat().st_size > 1000:
        return (fname, "CACHED", dest.stat().st_size, url)
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = resp.read()
            ct = resp.headers.get("Content-Type", "")
        low = data[:4000].lower()
        if (b"just a moment..." in low or b"cf-browser-verification" in low) and b"wikipedia" not in low:
            return (fname, "SKIP_WAF", len(data), url)
        dest.write_bytes(data)
        return (fname, f"OK ({ct.split(';')[0]})", len(data), url)
    except urllib.error.HTTPError as e:
        return (fname, f"HTTP_{e.code}", 0, url)
    except Exception as e:
        return (fname, f"ERR_{type(e).__name__}: {str(e)[:50]}", 0, url)


def main() -> None:
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        results = list(ex.map(fetch_one, TARGETS))
    ok = [r for r in results if r[1].startswith("OK") or r[1] == "CACHED"]
    fail = [r for r in results if not (r[1].startswith("OK") or r[1] == "CACHED")]
    print(f"Batch 2 Downloaded/cached: {len(ok)}/{len(results)}")
    for r in ok:
        print(f"  [OK]   {r[0]:38s} {r[2]:>10,d} B  {r[1]}")
    print(f"\nSkipped/Failed: {len(fail)}")
    for r in fail:
        print(f"  [SKIP] {r[0]:38s} {r[1]}")


if __name__ == "__main__":
    main()
