"""Fetch and archive PwC Worldwide Tax Summaries and primary official lottery/tax references.

Writes strictly inside data/raw/agent_w2_tax_legal_world_audit/.
"""

from __future__ import annotations

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "agent_w2_tax_legal_world_audit"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

# PwC Worldwide Tax Summaries slugs mapped to ISO2
PWC_SLUGS: dict[str, str] = {
    "DZ": "algeria",
    "AO": "angola",
    "AM": "armenia",
    "BM": "bermuda",
    "BW": "botswana",
    "KH": "cambodia",
    "CM": "republic-of-cameroon",
    "KY": "cayman-islands",
    "TD": "chad",
    "CO": "colombia",
    "CG": "republic-of-congo",
    "CD": "democratic-republic-of-the-congo",
    "CY": "cyprus",
    "EC": "ecuador",
    "EG": "egypt",
    "SV": "el-salvador",
    "GQ": "equatorial-guinea",
    "SZ": "eswatini",
    "FJ": "fiji",
    "GA": "gabon",
    "GE": "georgia",
    "GH": "ghana",
    "GY": "guyana",
    "CI": "ivory-coast",
    "JO": "jordan",
    "XK": "kosovo",
    "KG": "kyrgyzstan",
    "LA": "lao-pdr",
    "LB": "lebanon",
    "MG": "madagascar",
    "MW": "malawi",
    "MU": "mauritius",
    "ME": "montenegro",
    "MA": "morocco",
    "MZ": "mozambique",
    "NA": "namibia",
    "NI": "nicaragua",
    "NG": "nigeria",
    "PK": "pakistan",
    "PG": "papua-new-guinea",
    "PY": "paraguay",
    "SN": "senegal",
    "RS": "serbia",
    "TR": "turkey",
    "ZM": "zambia",
    "ZW": "zimbabwe",
}

# Additional official/authoritative reference URLs to fetch & archive
PRIMARY_REFS: list[tuple[str, str, str, str, str]] = [
    # (ref_key, iso2_list, title, url, license_or_terms)
    (
        "pacific_lottery_network",
        "FJ,CK,NR,WS",
        "Pacific Lottery Network Official Portal (Fiji, Cook Islands, Nauru, Samoa)",
        "https://www.pacificlotterynetwork.com/",
        "Official Public Portal (Facts)",
    ),
    (
        "lotto_jordan_rules",
        "JO",
        "Jordan Charity Lottery (Lotto Jordan / GUVS) Official Portal",
        "https://www.lottojordan.com/en",
        "Official Operator Website (Facts)",
    ),
    (
        "lottotech_mauritius",
        "MU",
        "Lottotech Ltd (Mauritius National Lottery) Official Website",
        "https://www.lottotech.mu/",
        "Official Operator Website (Facts)",
    ),
    (
        "landsloterij_curacao",
        "CW",
        "Landsloterij Curaçao Official Website",
        "https://www.landsloterij.org/",
        "Official State Lottery Website (Facts)",
    ),
    (
        "lotto_aruba",
        "AW",
        "Fundacion Lotto pa Deporte (Aruba) Official Website",
        "https://www.lottoaruba.com/",
        "Official Lottery Foundation Website (Facts)",
    ),
    (
        "nla_ghana",
        "GH",
        "National Lottery Authority (Ghana) Official Portal",
        "https://www.nla.com.gh/",
        "Official State Authority Website (Facts)",
    ),
    (
        "frcs_fiji_gtt",
        "FJ",
        "Fiji Revenue and Customs Service (FRCS) Gambling Turnover Tax",
        "https://www.frcs.org.fj/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "belastingdienst_suriname",
        "SR",
        "Belastingdienst Suriname Official Tax Portal",
        "https://www.belastingdienst.sr/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "lldj_lebanon",
        "LB",
        "La Libanaise des Jeux (Lebanon National Lottery) Official Portal",
        "https://www.lldj.com/",
        "Official Operator Website (Facts)",
    ),
    (
        "drc_bhutan",
        "BT",
        "Department of Revenue and Customs (Bhutan) Official Portal",
        "https://www.drc.gov.bt/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "matsne_georgia_tax_code",
        "GE",
        "Legislative Herald of Georgia (Matsne) — Tax Code of Georgia",
        "https://matsne.gov.ge/en/document/view/1043717",
        "Official State Legislation (Public Domain)",
    ),
    (
        "burs_botswana",
        "BW",
        "Botswana Unified Revenue Service (BURS) Official Portal",
        "https://www.burs.org.bw/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "zra_zambia",
        "ZM",
        "Zambia Revenue Authority (ZRA) Official Portal",
        "https://www.zra.org.zm/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "zimra_zimbabwe",
        "ZW",
        "Zimbabwe Revenue Authority (ZIMRA) Official Portal",
        "https://www.zimra.co.zw/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "fbr_pakistan",
        "PK",
        "Federal Board of Revenue (Pakistan) Official Portal",
        "https://www.fbr.gov.pk/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "bb_bangladesh_prizebond",
        "BD",
        "Bangladesh Bank Prize Bond Official Page",
        "https://www.bb.org.bd/en/index.php/investfacility/prizebond",
        "Official Central Bank Website (Facts)",
    ),
    (
        "nbe_egypt",
        "EG",
        "National Bank of Egypt Official Portal",
        "https://www.nbe.com.eg/",
        "Official State Bank Website (Facts)",
    ),
    (
        "tcigamingcc",
        "TC",
        "Turks and Caicos Islands Gaming Control Commission",
        "https://www.tcigamingcc.tc/",
        "Official Gaming Regulator Website (Facts)",
    ),
    (
        "bgc_bermuda",
        "BM",
        "Bermuda Gaming Commission Official Website",
        "https://www.bgc.bm/",
        "Official Gaming Regulator Website (Facts)",
    ),
    (
        "gca_samoa",
        "WS",
        "Samoa Gambling Control Authority Official Portal",
        "https://www.gca.gov.ws/",
        "Official Gaming Regulator Website (Facts)",
    ),
    (
        "service_public_nc",
        "NC",
        "Service-Public Nouvelle-Calédonie — Lotos & Jeux",
        "https://service-public.nc/",
        "Official Territorial Government Portal (Facts)",
    ),
    (
        "dgi_burkina_faso",
        "BF",
        "Direction Générale des Impôts du Burkina Faso",
        "https://www.dgi.bf/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "atk_kosovo",
        "XK",
        "Tax Administration of Kosovo (ATK) Official Portal",
        "https://www.atk-ks.org/en/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "lnb_el_salvador",
        "SV",
        "Lotería Nacional de Beneficencia de El Salvador",
        "https://www.lnb.gob.sv/",
        "Official State Lottery Website (Facts)",
    ),
    (
        "leh_haiti",
        "HT",
        "Loterie de l'État Haïtien (LEH) Official Portal",
        "https://lehhaiti.com/",
        "Official State Lottery Website (Facts)",
    ),
    (
        "gra_guyana",
        "GY",
        "Guyana Revenue Authority (GRA) Official Portal",
        "https://www.gra.gov.gy/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "lra_liberia",
        "LR",
        "Liberia Revenue Authority (LRA) Official Portal",
        "https://www.lra.gov.lr/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "nra_sierra_leone",
        "SL",
        "National Revenue Authority (Sierra Leone) Official Portal",
        "https://www.nra.gov.sl/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "dgi_nicaragua",
        "NI",
        "Dirección General de Ingresos (Nicaragua) Official Portal",
        "https://www.dgi.gob.ni/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "mef_guinea_bissau",
        "GW",
        "Ministério das Finanças da Guiné-Bissau (DGCI)",
        "https://www.mef.gw/",
        "Official Ministry of Finance Portal (Facts)",
    ),
    (
        "rsl_lesotho",
        "LS",
        "Revenue Services Lesotho (RSL) Official Portal",
        "https://www.rsl.org.ls/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "mra_malawi",
        "MW",
        "Malawi Gaming and Lotteries Authority (MAGLA)",
        "https://www.magla.org.mw/",
        "Official Gaming Regulator Website (Facts)",
    ),
    (
        "dgi_guinea",
        "GN",
        "Direction Générale des Impôts de Guinée",
        "https://www.dgi.gov.gn/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "obr_burundi",
        "BI",
        "Office Burundais des Recettes (OBR) Official Portal",
        "https://www.obr.bi/",
        "Official Government Tax Authority (Facts)",
    ),
    (
        "irc_png",
        "PG",
        "Internal Revenue Commission (Papua New Guinea)",
        "https://irc.gov.pg/",
        "Official Government Tax Authority (Facts)",
    ),
]


def _extract_pwc_excerpts(html: str) -> dict[str, list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    # Remove scripts/styles/nav
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    excerpts: list[str] = []
    kws = [
        r"lotter\w*",
        r"gambl\w*",
        r"betting",
        r"winn?ing\w*",
        r"prize\w*",
        r"games of chance",
        r"raffle\w*",
        r"sweepstake\w*",
        r"exempt income",
        r"windfall",
    ]
    pattern = re.compile("|".join(kws), re.I)
    seen_spans: list[tuple[int, int]] = []
    for m in pattern.finditer(text):
        s = max(0, m.start() - 120)
        e = min(len(text), m.end() + 260)
        if any(not (e < os or s > oe) for os, oe in seen_spans):
            continue
        seen_spans.append((s, e))
        excerpts.append(text[s:e])
    return {"length": len(text), "excerpts": excerpts[:12]}


def fetch_pwc(iso2: str, slug: str) -> dict:
    out_dir = RAW_DIR / "pwc"
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {"iso2": iso2, "slug": slug, "pages": []}
    for section in ["individual/income-determination", "individual/taxes-on-personal-income"]:
        url = f"https://taxsummaries.pwc.com/{slug}/{section}"
        sec_key = section.replace("/", "_")
        out_file = out_dir / f"pwc_{iso2.lower()}_{sec_key}.html"
        try:
            r = requests.get(url, headers=HEADERS, timeout=18, allow_redirects=True)
            if r.status_code == 200 and len(r.content) > 5000:
                out_file.write_bytes(r.content)
                info = _extract_pwc_excerpts(r.text)
                results["pages"].append(
                    {
                        "section": section,
                        "url": r.url,
                        "status": r.status_code,
                        "bytes": len(r.content),
                        "file": str(out_file.relative_to(REPO_ROOT)),
                        "excerpts": info["excerpts"],
                    }
                )
            else:
                results["pages"].append({"section": section, "url": url, "status": r.status_code, "bytes": len(r.content)})
        except Exception as e:
            results["pages"].append({"section": section, "url": url, "error": str(e)})
    return results


def fetch_primary(item: tuple[str, str, str, str, str]) -> dict:
    ref_key, iso2_list, title, url, lic = item
    out_dir = RAW_DIR / "primary"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{ref_key}.html"
    try:
        r = requests.get(url, headers=HEADERS, timeout=18, allow_redirects=True, verify=True)
        if r.status_code == 200 and len(r.content) > 500:
            out_file.write_bytes(r.content)
            return {
                "ref_key": ref_key,
                "iso2_list": iso2_list,
                "title": title,
                "url": r.url,
                "license_or_terms": lic,
                "status": r.status_code,
                "bytes": len(r.content),
                "file": str(out_file.relative_to(REPO_ROOT)),
            }
        return {
            "ref_key": ref_key,
            "iso2_list": iso2_list,
            "title": title,
            "url": url,
            "license_or_terms": lic,
            "status": r.status_code,
            "bytes": len(r.content),
        }
    except Exception as e:
        return {
            "ref_key": ref_key,
            "iso2_list": iso2_list,
            "title": title,
            "url": url,
            "license_or_terms": lic,
            "error": str(e),
        }


def main() -> None:
    t0 = time.time()
    pwc_results: list[dict] = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(fetch_pwc, iso, slug) for iso, slug in PWC_SLUGS.items()]
        for f in as_completed(futs):
            pwc_results.append(f.result())
    pwc_results.sort(key=lambda x: x["iso2"])

    primary_results: list[dict] = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(fetch_primary, item) for item in PRIMARY_REFS]
        for f in as_completed(futs):
            primary_results.append(f.result())
    primary_results.sort(key=lambda x: x["ref_key"])

    index = {"pwc": pwc_results, "primary": primary_results}
    idx_path = RAW_DIR / "fetched_references_index.json"
    idx_path.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")

    ok_pwc = sum(1 for r in pwc_results for p in r["pages"] if p.get("status") == 200)
    ok_pri = sum(1 for r in primary_results if r.get("status") == 200)
    print(f"Done in {time.time() - t0:.1f}s | PwC pages archived: {ok_pwc}/{len(PWC_SLUGS)*2} | Primary portals archived: {ok_pri}/{len(PRIMARY_REFS)}")

    # Print lottery/gambling/winnings excerpts from PwC pages
    print("\n=== PwC LOTTERY / GAMBLING / WINNINGS EXCERPTS ===")
    for r in pwc_results:
        hits = []
        for p in r["pages"]:
            for ex_txt in p.get("excerpts", []):
                if re.search(r"lotter|gambl|betting|winn?ing|prize|chance|raffle|windfall", ex_txt, re.I):
                    hits.append(f"[{p['section']}] {ex_txt}")
        if hits:
            print(f"\n--- {r['iso2']} ({r['slug']}) ---")
            for h in hits[:4]:
                print("  ", h[:350])


if __name__ == "__main__":
    main()
