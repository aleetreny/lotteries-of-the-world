"""Qué fuentes de sorteos se pueden listar en la web: todas menos las que prohíben expresamente republicar sus resultados."""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIT = json.load(open(ROOT / "pipeline/collectors/agent_w5_rights_and_official_supplements/draw_host_rights_audit.json", encoding="utf-8"))["source_ids"]
UNCLEAR = {"raw.githubusercontent.com", "docs.google.com", "www.datos.gov.co", "es.wikipedia.org", "www.africanlottery.net", "www.loterija.si", "www.lotteryextreme.com",
    "www.texaslottery.com", "api.michiganlottery.com", "www.njlottery.com", "api-solutions.ohiolottery.com", "www.walottery.com", "www.coloradolottery.com", "wordpresswebapi.azurewebsites.net",
    "www.idaholottery.com", "www.ctlottery.org", "lottery.sd.gov", "www.brightstarlottery.it", "resultadosloteriascol.com",
    # revisión de diciembre de 2026: México está en su catálogo de datos abiertos; en las demás no hay una prohibición clara sobre los números
    "www.loterianacional.gob.mx", "www.valottery.com", "dclottery.com", "api.lotterywest.wa.gov.au", "www.mslottery.com", "www.powerball.com", "statics.win2day.at", "www.baloto.com"}   # condiciones vagas o sin aclarar para los resultados: se publican y se citan


def banned_sources():
    """Fuentes ya auditadas que lo prohíben. Las agent_w6_* se revisan al recogerlas y ninguna está aquí."""
    return {s["source_id"] for s in AUDIT if s["audited_classification"].startswith("EXCL")
            and s["host"] not in UNCLEAR and (not s.get("sub_reference") or s["sub_reference"].startswith("explicitly_prohibited"))}


def host_of(url):
    """La web de la que sale un archivo; en una copia de web.archive.org, la web original."""
    m = re.search(r"https?://(?:web\.archive\.org/web/[^/]+/(?:https?:/+)?)?([^/:?]+)", url or "")
    return m[1] if m else ""
