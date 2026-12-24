"""Builds the Zenodo package of Lotteries of the World from the project database.

    PYTHONPATH=. .venv/bin/python pipeline/package_zenodo.py

Writes release/lotteries-of-the-world-v2.0.0/ and its .tar.gz. It never talks to Zenodo.
Every draw whose source allows republication, or says nothing against it, goes in. Draws whose source forbids it in
writing stay out, and so does any single field (a jackpot, a winner count) that came from such a source. All statistics
in the package are computed again on the draws that ship.
"""
from __future__ import annotations
import csv, gzip, hashlib, json, os, re, shutil, subprocess, sys, tarfile
from pathlib import Path
import duckdb, pandas as pd
from pipeline.build_release_docs import DERIVED_TABLES, generate_codebook
from pipeline.schema import REPO_ROOT, SCHEMAS
from web.tools.draw_rights import AUDIT, FORBID, ROOT, banned_sources, host_of

VERSION = "2.0.0"
NAME = f"lotteries-of-the-world-v{VERSION}"
TITLE = "Lotteries of the World — Draws, Games, Money, Rules and History of National Lotteries"
DOI = "10.5281/zenodo.25611722"
PKG = REPO_ROOT / "release" / NAME
TAR = REPO_ROOT / "release" / f"{NAME}.tar.gz"
SRC = REPO_ROOT / "data/db/lottery_atlas.duckdb"
FULL = REPO_ROOT / "data/curated"
AUDIT_HOSTS = json.loads((ROOT / "pipeline/collectors/agent_w5_rights_and_official_supplements/draw_host_rights_audit.json").read_text())["hosts"]

GROUPS = {
    "open_licence": "The source gives an open licence or says in writing that the data may be reused with credit.",
    "official_no_prohibition": "The lottery itself or a public body. No open licence, and no rule against republishing results was found.",
    "unclear_terms": "Another website, or an official one with vague or partial terms. No permission, and no explicit prohibition was found.",
}
FREE = ("3-digit-lottery.com", "4-digit-lottery.com", "lottery-winners-numbers.com", "www.africanlottery.net")      # permiso escrito, sin licencia con nombre
VAGUE = ("www.coloradolottery.com", "wordpresswebapi.azurewebsites.net", "www.loterija.si", "statics.win2day.at", "www.loterianacional.gob.mx", "www.walottery.com")
OFFICIAL = """www.palottery.pa.gov vtlottery.com www.delottery.com wilottery.com www.illinoislottery.com illinoislottery.com www.veikkaus.fi nmlotterydynamic.sks.com www.saartoto.de flalottery.com
bet.szerencsejatek.hu www.in.gov api2.oregonlottery.org api.oregonlottery.org www.oregonlottery.org oregonlottery.org loterianacional.gob.do unl.ua api.norsk-tipping.no www.opap.gr www.tipos.sk
www.guyana-lottery.com www.mainelottery.com www.dlb.lk www.lottery.ok.gov fwnk.cw www.damacai.com.my zambiamillions.com www.mdlottery.com www.msla.state.md.us www.rilot.com rilot.com www.lutrija.hr
www.national-lottery.co.uk www.loteria.gub.uy www.lnb.gob.pa www.kslottery.com apivx.misli.az www.nla.gd www.jogossantacasa.pt www.perdana4d.com loteriadelrisaralda.com prod.game-data.gambytservices.com
www.lotto.is lottery.nd.gov www.megamillions.com www.montanalottery.com www.dhlottery.co.kr www.lnb.gob.sv www.lottery.nd.gov loteriadelmeta.gov.co www.vincicasa.it loteriadelhuila.com www.millipiyango.gov.tr delotterywebcontent.blob.core.windows.net""".split()
TERMS = {
    "www.lotteryextreme.com": "No terms of use, legal notice or disclaimer on the site.",
    "www.lotteryinformation.us": "No terms of use on the site. Its robots.txt allows every page.",
    "loto24.kz": "No terms of use on the site. The same publisher offers its Kazakhstan data under CC BY 4.0 on Hugging Face.",
    # lo que dice la web, leído en diciembre de 2026, cuando la nota de recogida no lo recoge bien
    "www.loterianacional.gob.mx": "gob.mx terms: \"La información del portal gob.mx es pública a menos que se indique lo contrario\"; whoever reproduces it must cite the address and date. The same page tells users not to distribute \"los materiales\", so its scope is unclear.",
    "www.datos.gov.co": "CC BY-SA 4.0, as each dataset states on datos.gov.co.",
    "www.loterija.si": "Legal notice allows reproduction for non-commercial purposes only.",
    "www.coloradolottery.com": "Terms of Service 3.11 restrict automated access. They do not mention republishing results.",
    "wordpresswebapi.azurewebsites.net": "Puerto Rico Treasury (Hacienda): the terms reserve rights and state that they are not a licence. They do not mention results.",
    "statics.win2day.at": "The legal notices of lotterien.at and win2day.at contain no rule on reproducing results.",
    "www.walottery.com": "No terms of use found on the site; only a privacy notice.",
    "www.africanlottery.net": "Terms page: \"The lottery results are publicly free to use and not copyrighted\".",
}


def run(*cmds):
    """A la vez, los que no dependen unos de otros."""
    ps = [subprocess.Popen([sys.executable, "-m", *map(str, c)], cwd=REPO_ROOT, env={**os.environ, "PYTHONPATH": str(REPO_ROOT)}, stdout=subprocess.DEVNULL) for c in cmds]
    if any([p.wait() for p in ps]): raise SystemExit(f"falla alguno de {[c[0] for c in cmds]}")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20): h.update(b)
    return h.hexdigest()


def tidy(s):
    """Sin las notas internas de la versión 1 («excluded from Zenodo Core») ni el nombre antiguo."""
    s = re.sub(r"\s*\[[^\]]*(Zenodo Core|Audited Wave|excluded from)[^\]]*\]", "", s or "")
    s = re.sub(r"[;,]?\s*excluded from Zenodo Core[^.;\]]*", "", s)
    return re.sub(r"^(Excluded [^:]*(policy|audit|C01)[^:]*|Prohibited( \([^)]*\))?): ", "", s).replace(" (2026-12-24)", "").strip()


def plain_terms(s):
    """La nota de cada fuente sin las etiquetas y rutas del equipo que la recogió."""
    s = re.sub(r"\s*\((rights )?class: [^)]*\)\.?|\s*\([^()]*(saved|vetted)[^()]*\)|,? saved (verbatim|locally)( in \S+)?|\s*Homepage saved verbatim[^.]*\.html\.", "", tidy(s))
    s = re.sub(r"^(silent_or_unclear|permissive_explicit_download|open_license|official_public_facts)\s*(:|(?=\())\s*", "", s)
    s = re.sub(r";?\s*silent_or_unclear\s*(?=[;)—.]|$)", "", s).replace("(; ", "(").replace("()", "").strip()
    return s if s and s not in ("Official Public Draw Results (Facts)", "Unspecified (Official public draw facts)") else "No terms noted. Treated as unclear."


def group_of(host, tier, lic):
    if host in VAGUE: return "unclear_terms"
    if host in FREE or tier in ("open_cc", "open_public_domain", "open_cc_by_sa", "open_odbl") or re.search(r"open_license: MIT|\bMIT License declared", lic or ""): return "open_licence"
    return "official_no_prohibition" if host in OFFICIAL else "unclear_terms"


def build_db(db):
    """Copia limpia de la base, sin nada de las fuentes que prohíben publicar."""
    banned = banned_sources()
    con = duckdb.connect(str(db)); con.execute(f"attach '{SRC}' as s (read_only)")
    tables = [r[0] for r in con.execute("select table_name from duckdb_tables() where database_name='s' order by 1").fetchall()]
    con.register("ban", pd.DataFrame({"source_id": sorted(banned)}))
    for t in tables:
        where = " where source_id not in (select source_id from ban)" if t == "draws" else ""
        con.execute(f'create table "{t}" as select * from s."{t}"{where}')
    lost = con.execute("""select d.game_id,d.iso2,g.game_name,m.url,d.draw_date from s.draws d join s.games g using(game_id) join s.sources_manifest m using(source_id)
        where d.is_primary_record and d.source_id in (select source_id from ban)""").df()
    # un campo suelto que venía de una fuente que lo prohíbe se queda vacío
    fix, blank = [], 0
    for i, x, mn, tk, order in con.execute("select draw_id,supplemental_source_ids,main_numbers,ticket_number_str,main_numbers_drawn_order from draws where supplemental_source_ids<>''").fetchall():
        o = json.loads(x); no = {k for k, v in o.items() if v in banned}
        if not no: continue
        left = json.dumps({k: v for k, v in o.items() if k not in no}, separators=(",", ":")) if len(no) < len(o) else ""
        ours = re.findall(r"\d+", mn or "")      # el billete «407» o el orden que ya dicen los números de la fuente buena no son un dato ajeno
        if tk == "".join(ours): no.discard("ticket_number_str")
        if order == mn: no.discard("main_numbers_drawn_order")
        assert no <= {*FIELDS, "ticket_number_str", "main_numbers_drawn_order"}, no
        blank += len(no - {"jackpot_currency"}); fix.append((i, left, *[c in no for c in FIELDS]))
    if fix:
        con.register("fix", pd.DataFrame(fix, columns=["draw_id", "sup", *FIELDS]))
        con.execute("update draws set supplemental_source_ids=f.sup, " + ", ".join(f"{c}=case when f.{c} then {'NULL' if c in NUMERIC else chr(39) * 2} else draws.{c} end" for c in FIELDS) + " from fix f where f.draw_id=draws.draw_id")
        con.execute("update draws set jackpot_currency='' where jackpot_local is null and total_prize_pool_local is null and draw_id in (select draw_id from fix where jackpot_local or total_prize_pool_local)")
        con.execute("update draws set jackpot_winners_status='not_reported' where jackpot_winners is null and draw_id in (select draw_id from fix where jackpot_winners)")
    # si de un sorteo compartido solo queda la copia de otro país, esa copia pasa a contar
    up = con.execute("""with had as (select distinct shared_draw_group_id g from s.draws where shared_draw_group_id<>'' and is_primary_record),
        now as (select shared_draw_group_id g, min(draw_id) i, bool_or(is_primary_record) p from draws where shared_draw_group_id<>'' group by 1)
        select i from now join had using(g) where not p""").df()
    con.register("up", up); con.execute("update draws set is_primary_record=true where draw_id in (select i from up)")
    con.execute("update draws set shared_draw_group_id='' where shared_draw_group_id in (select shared_draw_group_id from draws where shared_draw_group_id<>'' group by 1 having count(*)=1)")
    # récords: ¿sigue el sorteo aquí?
    con.execute("""create temp table w as select game_id,draw_date,max(jackpot_winners) w from draws group by all""")
    con.execute("""update jackpot_records set draw_reconciliation_status='draw_not_in_build' where not exists (select 1 from w where w.game_id=jackpot_records.game_id and w.draw_date=jackpot_records.draw_date)""")
    con.execute("""update jackpot_records set draw_reconciliation_status='draw_present_winner_count_unreported' where exists (select 1 from w where w.game_id=jackpot_records.game_id and w.draw_date=jackpot_records.draw_date and w.w is null)""")
    # fuentes: permiso y cuántos sorteos trae cada una
    m = con.execute("select * from sources_manifest").df()
    n = dict(con.execute("select source_id,count(*) from draws group by 1").fetchall())
    m["host"] = m.url.map(host_of)
    raw = m.license_or_terms.map(tidy)
    m["license_or_terms"] = [TERMS.get(h) or t for h, t in zip(m.host, m.license_or_terms.map(plain_terms))]
    m["n_draws"] = m.source_id.map(n).fillna(0).astype(int)
    m["terms_group"] = [("republication_forbidden" if s in banned else "") if not k else group_of(h, t, l) for s, k, h, t, l in zip(m.source_id, m.n_draws, m.host, m.zenodo_tier, raw)]
    m["notes"] = m.notes.map(tidy); m["title"] = m.title.map(tidy)
    con.register("m", m.drop(columns=["zenodo_tier", "zenodo_core_included", "zenodo_core_disposition"]))
    con.execute("create or replace table sources_manifest as select * from m order by source_id")
    for t in tables:      # el nombre antiguo, fuera de los textos
        for c, ty in [(r[0], r[1]) for r in con.execute(f'describe "{t}"').fetchall()]:
            if ty == "VARCHAR" and t != "draws": con.execute(f"""update "{t}" set "{c}"=replace("{c}",'Lottery Atlas','Lotteries of the World') where "{c}" like '%Lottery Atlas%'""")
    for name, sql in con.execute("select view_name,sql from duckdb_views() where database_name='s' and not internal").fetchall():
        con.execute(sql)
    con.close()
    return lost, blank, len(up)


FIELDS = ["bonus_numbers", "ticket_number_str", "main_numbers_drawn_order", "draw_number", "extra_label", "jackpot_local", "jackpot_currency", "jackpot_winners", "total_prize_pool_local"]
NUMERIC = {"jackpot_local", "jackpot_winners", "total_prize_pool_local"}


def missing(con, lost, out):
    """Lo que falta: sorteos que tenemos pero no se pueden publicar, juegos sin ningún sorteo y años anteriores sin encontrar."""
    rows = []
    for (g, i, name, h), d in lost.assign(host=lost.url.map(host_of)).groupby(["game_id", "iso2", "game_name", "host"]):
        why = FORBID.get(h) or tidy(next((s.get("audited_rationale", "") for s in AUDIT if s["host"] == h), "") or AUDIT_HOSTS.get(h, {}).get("sample_rationale", ""))
        rows.append([g, i, name, "source_forbids_republication", d.draw_date.min(), d.draw_date.max(), len(d), h, why])
    have = {r[0] for r in rows}
    for g, i, name, ly, a, st in con.execute("""select g.game_id,g.iso2,g.game_name,g.launch_year,min(d.draw_date),g.status from games g left join draws d using(game_id) group by all order by 1""").fetchall():
        if a is None and g not in have: rows.append([g, i, name, "no_draws_found", str(ly or ""), "", "", "", "No list of past draws was found that may be republished."])
        elif a and ly and int(a[:4]) > int(ly) + 0 and not (g in have and min(r[4] for r in rows if r[0] == g) < a): rows.append([g, i, name, "earlier_years_not_found", str(ly), a, "", "", f"The game started in {ly}; the first draw here is {a}."])
    m = pd.DataFrame(rows, columns=["game_id", "iso2", "game_name", "kind", "from", "to", "n_draws_known", "source_host", "reason"]).sort_values(["kind", "game_id"])
    m.to_csv(out, index=False)
    return m


def docs(con, mis, n_fix):
    q = lambda s: con.execute(s).fetchone()[0]
    N = {"rows": q("select count(*) from draws"), "pri": q("select count(*) from draws where is_primary_record"), "games": q("select count(distinct game_id) from draws"), "cat": q("select count(*) from games"),
         "iso": q("select count(distinct iso2) from draws"), "a": q("select min(draw_date) from draws"), "b": q("select max(draw_date) from draws"), "win": q("select count(*) from draws where jackpot_winners is not null"),
         "src": q("select count(distinct source_id) from draws"), "countries": q("select count(*) from countries where entity_type='sovereign_or_territory'")}
    s = con.execute("select terms_group g, host, sum(n_draws) n, count(*) f, any_value(license_or_terms) lic, any_value(url) url from sources_manifest where n_draws>0 group by 1,2 order by 3 desc").df()
    by = s.groupby("g").agg(n=("n", "sum"), h=("host", "nunique")); held = mis[mis.kind == "source_forbids_republication"]
    N["hosts"] = s.host.nunique(); N["held"] = int(held.n_draws_known.sum()); N["heldgames"] = held.game_id.nunique()
    cell = lambda x: re.sub(r"\s+", " ", str(x)).replace("|", "/")
    D = PKG / "docs"; D.mkdir(exist_ok=True)
    counts = {t: q(f'select count(*) from "{t}"') for t in [*SCHEMAS, *DERIVED_TABLES]}
    desc = {"countries": "who runs the lottery, legal status, tax, population, GDP", "operators": "who runs each lottery", "operator_financials": "sales, prizes and good causes by operator and year", "games": "rules, odds, price, start and end",
            "game_rule_regimes": "every change of rules, with dates", "prize_tiers": "what each prize category pays and its odds", "ticket_price_history": "how prices changed", "jackpot_records": "record prizes", "draws": "every draw", "macro_indicators_ppp": "income, prices and inequality by country", "state_fiscal_capture": "what each state earns from its lottery", "game_profitability_economics": "sales, prizes and margin game by game", "participation_and_demographics": "who plays and how much", "lottery_regulation_and_governance": "laws, regulators, whether winners can stay anonymous", "unclaimed_prizes_and_payout_rules": "prizes nobody collected and deadlines", "macro_shock_longitudinal_panel": "sales through recessions and the pandemic", "charity_and_postcode_lotteries": "lotteries run for charity",
            "historical_timeline": "moments in lottery history", "cultural_traditions_catalog": "customs, dream books, lucky numbers", "civic_projects_funded": "works paid for by lotteries", "famous_cases_dossier": "frauds, flukes and lawsuits, private people anonymised",
            "draw_hardware_and_rng": "machines, balls and random generators", "sources_manifest": "every source file: address, date, SHA-256, terms", "draw_statistics": "tests of randomness, one row per game and set of rules", "ball_frequencies": "how often each ball came out",
            "terminaciones_statistics": "last digits of raffle tickets", "archival_media_manifest": "pointers to pictures on Wikimedia Commons, with author and licence"}
    files = "\n".join(f"| `{t}` | {n:,} | {desc.get(t, t.replace('_', ' '))} |" for t, n in counts.items())
    grp = "\n".join(f"| `draws_{g}` | {int(by.n[g]):,} | {int(by.h[g])} | {GROUPS[g]} |" for g in GROUPS)
    readme = f"""# {TITLE}

Version {VERSION}. By Alejandro Treny Ortega, University College London ([ORCID 0009-0006-5270-0481](https://orcid.org/0009-0006-5270-0481)).

A database of the national lotteries of {N['countries']} countries and territories: {N['pri']:,} draws from {N['games']} games, {N['a']} to {N['b']}, with the rules, prices, odds, money, laws, history and customs around them.
You can look through it at https://aleetreny.github.io/lotteries-of-the-world/. The code that collects and joins the data is at https://github.com/aleetreny/lotteries-of-the-world.

## Open it

`data/lotteries_of_the_world.duckdb` holds every table, ready to query:

```python
import duckdb
con = duckdb.connect("data/lotteries_of_the_world.duckdb", read_only=True)
con.sql("select draw_date, main_numbers from draws where game_id = 'es_la_primitiva' order by 1 desc limit 5")
```

The same tables are in `data/tables/` as CSV and Parquet, and the draws in `data/draws/`. In pandas, read the CSV files with `keep_default_na=False`: the code for Namibia is `NA`.

## The draws, in three files by what their source allows

| File | Rows | Websites | What the source says |
| --- | ---: | ---: | --- |
{grp}

Together they are the `draws` table of the database ({N['rows']:,} rows; {N['rows'] - N['pri']:,} are the same draw sold in a second country, marked `is_primary_record = false`).
Each draw carries a `source_id`. `data/draw_sources.csv` lists each source with its address, what its terms say and how many draws come from it.

**Check the source before you reuse the last two files.** We looked for a rule against republishing and did not find one. That is not a licence, and terms can change. If you need draws with written permission only, use `draws_open_licence`.

## What is not here

- {N['held']:,} draws from {N['heldgames']} games whose only source we found forbids republishing in writing. They are listed by game in `data/missing_draws.csv`, with the reason, and are not in any table or statistic of this package. {n_fix:,} single values (a jackpot, a number of winners, a draw number, the order of the balls) were left blank for the same reason.
- Games with no list of draws, and years before our first draw. They are in the same file.
- The original files. `sources_manifest` gives the address, date and SHA-256 of each one.
- The code that collects the data. It is on GitHub.

## Tables

| Table | Rows | What it holds |
| --- | ---: | --- |
{files}

`data/tables/` has some more CSV files with the results of the studies in `research/`. `docs/CODEBOOK.md` explains every column. `docs/DATACARD.md` tells what to be careful with. `CHECKSUMS.sha256` has the SHA-256 of every file.

## Run the statistics again

```sh
pip install -r requirements.txt
PYTHONPATH=. python -m pipeline.analysis.run_statistics --db data/lotteries_of_the_world.duckdb --curated-dir data/tables
```

## What changed from version 1

- 681,054 draws from 118 games became {N['pri']:,} from {N['games']}.
- Sources with unclear terms are in, credited one by one and in their own file. Version 1 left them out.
- Some official lotteries of version 1 were read again and forbid republishing. Their draws now come from another source or are out.
- New name, and one database file instead of a rebuild from staged inputs.

## Licence

Our own work (how the data is chosen, joined, corrected and described, the tables we wrote and the texts) is under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The code is under MIT. **Neither covers what belongs to others.** Winning numbers are facts and we claim no right over them. Data from Wikipedia and datos.gov.co stays under CC BY-SA 4.0, data from 20minutos.es under CC BY-SA 2.1 ES, and data from datos.gob.do under ODbL 1.0. Credits are in `docs/THIRD_PARTY_NOTICES.md`.

If you run one of these sources and want your data out, open an issue on GitHub and it will be removed from the next version and from the website.

## Cite

> Treny Ortega, A. (2026). *{TITLE}* (Version {VERSION}) [Data set]. Zenodo. https://doi.org/{DOI}
"""
    (PKG / "README.md").write_text(readme, encoding="utf-8")
    top = con.execute("select iso2 as country, count(*) draws, count(distinct game_id) games, round(100.0*count(*)/(select count(*) from draws where is_primary_record),1) as pct, min(draw_date) as first, max(draw_date) as last from draws where is_primary_record group by 1 order by 2 desc limit 25").df()
    st = con.execute("select count(*), sum(reject_uniform_fdr_05::int), count(*) filter(bonus_q_value_fdr<0.05), count(bonus_q_value_fdr) from draw_statistics").fetchone()
    us = q("select 100.0*sum((iso2='US')::int)/count(*) from draws where is_primary_record")
    big = s.groupby("host").n.sum().sort_values(ascending=False)
    (D / "DATACARD.md").write_text(f"""# Data card

## Coverage

{N['pri']:,} draws, {N['games']} games with draws out of {N['cat']} in the catalogue, {N['iso']} countries and territories, {N['a']} to {N['b']}. {N['win']:,} rows say how many people won the top prize.

The draws are uneven. The United States has {us:.1f} % of them, because its daily games are drawn two or more times a day. Compare games or countries, not raw counts.

{top.to_markdown(index=False)}

## Where the draws come from

{N['src']:,} source files from {N['hosts']} websites. The largest is `{big.index[0]}`, with {100 * big.iloc[0] / N['rows']:.0f} % of the draws. Most games rest on a single source. Where two sources overlapped they were compared; if they disagreed, the lottery itself was preferred.

Known limits:

- Some third-party sites copy each other, so two that agree are not always two independent sources.
- For a few games the order of the balls, the extra ball or the time of day of the draw is not known. Those fields are empty, not guessed.
- `jackpot_winners` is empty when the source does not say. `jackpot_winners_status` marks periods in which a source only reported draws with a winner.
- Money is in the currency of the draw. Older amounts are not adjusted for inflation.

## Randomness

{st[0]} sets of rules were tested. After correcting for the number of tests (Benjamini-Hochberg, 5 %), {int(st[1] or 0)} show main numbers that are not uniform, and {int(st[2] or 0)} of {st[3]} show extra balls that are not. A flag is a reason to look, not proof of fraud: errors in an old archive, a physical set of balls or a wrong rule date can all cause one. `research/` has the cases we looked into.

Tests use one set of rules at a time (`regime_id`) and skip repeated copies of a draw. When the expected count of a cell is under 5, `chi2_asymptotic_valid` is false.

## Money and laws

- Sales, revenue and surplus are different things. `accounting_basis` says which one each row is; do not add them.
- Figures by country compare countries, not households.
- National totals of unclaimed prizes mix different years.
- Some addresses in the governance and price tables point to the home page of the regulator, because the exact page moves.

## People

Private winners, claimants and minors are not named. Public officials, historical figures and people convicted in court appear only where the case needs it. A case without a conviction is marked as such.
""", encoding="utf-8")
    hf = s[s.host == "huggingface.co"]
    hfs = con.execute("select regexp_extract(url,'huggingface.co/datasets/([^/]+/[^/?#]+)',1) d, sum(n_draws) n, any_value(license_or_terms) l from sources_manifest where n_draws>0 and url like '%huggingface.co%' group by 1 order by 2 desc").df()
    gh = con.execute("select regexp_extract(url,'githubusercontent.com/([^/]+/[^/]+)',1) d, sum(n_draws) n, any_value(license_or_terms) l from sources_manifest where n_draws>0 and url like '%raw.githubusercontent.com%' group by 1 order by 2 desc").df()
    table = lambda g: "| Website | Draws | What it says |\n| --- | ---: | --- |\n" + "\n".join(f"| {r.host} | {int(r.n):,} | {cell(r.lic)[:420]} |" for r in s[(s.g == g)].itertuples())
    small = lambda d: "| Dataset | Draws | Licence |\n| --- | ---: | --- |\n" + "\n".join(f"| {r.d} | {int(r.n):,} | {cell(r.l)[:200]} |" for r in d.itertuples())
    old = (REPO_ROOT / "docs/THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    macro = old.split("## 1. ")[1].split("\n## 2.")[0] if "## 1. " in old else ""
    (D / "THIRD_PARTY_NOTICES.md").write_text(f"""# Sources and credits

Our CC BY 4.0 licence covers our own work only. Everything below belongs to its authors and keeps its own terms. The text in the last column is what we read on the site in December 2026; the full list, one row per file, is `data/draw_sources.csv`.

## Draws with an open licence or written permission

{table('open_licence')}

Changes made: numbers were put in one format, split by set of rules and checked for repeats. A value taken from a second source is noted in `supplemental_source_ids`.

### Datasets on Hugging Face

{small(hfs)}

### Repositories on GitHub

The licence of a repository may cover only its code. Those without a licence are in the unclear group.

{small(gh)}

## Draws from official lotteries and public bodies

{table('official_no_prohibition')}

## Draws from sources with unclear terms

{table('unclear_terms')}

## {macro.strip()}

## Books, papers and pictures

- Crossref, OpenAlex and arXiv (CC0 metadata) for the lists of literature. No abstracts are included.
- Wikimedia Commons: `archival_media_manifest` has the address, author and licence of each picture. No picture is included.
""", encoding="utf-8")
    fb = held.groupby("source_host").agg(n=("n_draws_known", "sum"), g=("game_id", "nunique"), r=("reason", "first")).sort_values("n", ascending=False).reset_index()
    (D / "EXCLUSIONS_AND_LICENSE_AUDIT.md").write_text(f"""# What was left out, and why

Rule: a draw is in unless its source forbids republishing it in writing. Silence, a copyright line in the footer or vague terms do not keep it out, but they put it in the `unclear_terms` file.

Terms were read between 22 and 24 December 2026. Two readings of the same page can differ. If you think we got one wrong, open an issue on GitHub.

## Sources that forbid it and had no replacement

{N['held']:,} draws from {N['heldgames']} games. `data/missing_draws.csv` has them by game.

| Website | Draws left out | Games | What it says |
| --- | ---: | ---: | --- |
{chr(10).join(f'| {r.source_host} | {int(r.n):,} | {r.g} | {cell(r.r)} |' for r in fb.itertuples())}

## Sources that forbid it and were replaced

These sites also forbid republishing. Their draws are here from another source, or were not used.

{chr(10).join(f'- {h}: "{q_}"' for h, q_ in sorted(FORBID.items()) if h not in set(fb.source_host))}

## Old copies

Some lotteries added a prohibition in recent years. For Illinois, Kansas, Maryland, Montana and Rhode Island we used copies from the Internet Archive that are older than the prohibition, after reading the terms of that time.
""", encoding="utf-8")
    return N, by


def main():
    if PKG.exists(): shutil.rmtree(PKG)      # solo lo que escribió este mismo programa
    for d in ("data/tables", "data/draws", "docs", "research", "pipeline/analysis"): (PKG / d).mkdir(parents=True)
    db, tab, res = PKG / "data/lotteries_of_the_world.duckdb", PKG / "data/tables", PKG / "research"
    lost, n_fix, n_up = build_db(db); print("campos en blanco", n_fix, "| copias que pasan a contar", n_up, "| retenidos", len(lost), flush=True)
    A = "pipeline.analysis."
    run([A + "run_statistics", "--db", db, "--curated-dir", tab])
    run([A + "run_novel_studies", "--db", db, "--curated-dir", tab, "--report", res / "NOVEL_EMPIRICAL_STUDIES.md"], [A + "generate_findings_report", "--db", db, "--report", res / "STATISTICAL_AND_COMPARATIVE_FINDINGS.md"])
    run([A + "run_wave3_studies", "--db", db, "--curated-dir", tab, "--report", res / "WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md"])
    run([A + "run_wave4_studies", "--db", db, "--curated-dir", tab, "--report", res / "WAVE4_GRAND_FINALE_SYNTHESIS.md"])
    con = duckdb.connect(str(db)); con.execute("checkpoint")
    for t in [r[0] for r in con.execute("show tables").fetchall()]:
        if t == "draws" or t.startswith("v_"): continue
        con.execute(f"""copy "{t}" to '{tab / t}.parquet' (format parquet, compression zstd)"""); con.execute(f'select * from "{t}"').df().to_csv(tab / f"{t}.csv", index=False)
    con.execute("select * from v_game_coverage").df().to_csv(tab / "game_coverage_summary.csv", index=False)
    for v, f in (("v_country_economics", "country_economics_comparison"), ("v_state_profit_rankings", "state_profit_rankings"), ("v_game_profitability_rankings", "game_profitability_rankings")):
        con.execute(f"select * from {v}").df().to_csv(tab / f"{f}.csv", index=False)
    for g in GROUPS:
        sel = f"select d.* from draws d join sources_manifest m using(source_id) where m.terms_group='{g}' order by game_id,draw_date,draw_id"; o = PKG / f"data/draws/draws_{g}"
        con.execute(f"copy ({sel}) to '{o}.parquet' (format parquet, compression zstd)"); con.execute(f"copy ({sel}) to '{o}.csv.gz' (format csv, header, compression gzip)")
    con.execute("""select terms_group,host,source_id,title,url,n_draws,first_draw,last_draw,countries,license_or_terms,accessed_at,sha256 from sources_manifest join
        (select source_id,min(draw_date) first_draw,max(draw_date) last_draw,string_agg(distinct iso2,' ' order by iso2) countries from draws group by 1) using(source_id) order by n_draws desc""").df().to_csv(PKG / "data/draw_sources.csv", index=False)
    mis = missing(con, lost, PKG / "data/missing_draws.csv")
    generate_codebook(con, PKG / "docs/CODEBOOK.md", "zenodo")
    p = PKG / "docs/CODEBOOK.md"; t = p.read_text(encoding="utf-8")
    head = "# Codebook\n\nEvery table, column and view of `data/lotteries_of_the_world.duckdb`, read from the file itself. In CSV files read with pandas, use `keep_default_na=False`: the code for Namibia is `NA`. Empty text is `\"\"` and an unknown number is `NULL`. `INTL` stands for lotteries of several countries, and `JG` for the Channel Islands.\n\n"
    t = t[t.index("## Part I "):].replace(" (pointer-only in Zenodo Core)", " (the file is not included)").replace(" or Zenodo Core filtering", "").replace("a secondary Core-eligible source", "a second source")
    p.write_text(head + t, encoding="utf-8")
    N, by = docs(con, mis, n_fix); con.close()
    for f in ("ACADEMIC_LITERATURE.csv", "ACADEMIC_LITERATURE_W2_EXPANSION.csv"): shutil.copy2(REPO_ROOT / "research" / f, res / f)
    for f in ("WAVE3_ANOMALY_FORENSIC_VERIFICATION.md", "WAVE4_NEW_ANOMALIES_FORENSICS.md", "HISTORICAL_AND_ACADEMIC_SYNTHESIS.md"):
        s = (REPO_ROOT / "research" / f).read_text(encoding="utf-8").replace("Lottery Atlas", "Lotteries of the World")
        (res / f).write_text("> Written for version 1. Counts and file names refer to that version, and some draws it studies are not in this package.\n\n" + s, encoding="utf-8")
    for f in ("pipeline/__init__.py", "pipeline/schema.py", "pipeline/analysis/__init__.py", *(f"pipeline/analysis/{x}.py" for x in ("run_statistics", "run_novel_studies", "generate_findings_report", "run_wave3_studies", "run_wave4_studies")), "requirements.txt", "LICENSE", "CITATION.cff"):
        shutil.copy2(REPO_ROOT / f, PKG / f)
    json.dump({"counts": N, "groups": {g: int(by.n[g]) for g in GROUPS}}, open(REPO_ROOT / "release/v2_counts.json", "w"), indent=1); print(N, by, sep="\n")


def pack():
    fs = sorted(p for p in PKG.rglob("*") if p.is_file() and p.name not in ("CHECKSUMS.sha256", ".DS_Store") and "__pycache__" not in p.parts)
    (PKG / "CHECKSUMS.sha256").write_text("".join(f"{sha(p)}  {p.relative_to(PKG).as_posix()}\n" for p in fs))
    with open(TAR, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=6, mtime=0) as gz, tarfile.open(fileobj=gz, mode="w") as tf:
        for p in sorted([*fs, PKG / "CHECKSUMS.sha256"]):
            i = tf.gettarinfo(str(p), arcname=f"{NAME}/{p.relative_to(PKG).as_posix()}"); i.mtime = i.uid = i.gid = 0; i.uname = i.gname = ""
            with open(p, "rb") as f: tf.addfile(i, f)
    (TAR.parent / f"{TAR.name}.sha256").write_text(f"{sha(TAR)}  {TAR.name}\n"); print(TAR.name, round(TAR.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    pack() if "--pack" in sys.argv else main()
