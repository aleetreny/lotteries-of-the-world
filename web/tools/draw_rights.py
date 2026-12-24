"""Qué fuentes de sorteos se pueden listar en la web: todas menos las que prohíben expresamente republicar sus resultados."""
import csv, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIT = json.load(open(ROOT / "pipeline/collectors/agent_w5_rights_and_official_supplements/draw_host_rights_audit.json", encoding="utf-8"))["source_ids"]
UNCLEAR = {"raw.githubusercontent.com", "docs.google.com", "www.datos.gov.co", "es.wikipedia.org", "www.africanlottery.net", "www.loterija.si", "www.lotteryextreme.com",
    "www.walottery.com", "www.coloradolottery.com", "wordpresswebapi.azurewebsites.net", "resultadosloteriascol.com", "www.loterianacional.gob.mx", "statics.win2day.at"}   # condiciones vagas, permisivas o que no tocan los resultados: se publican y se citan
# Leídas una a una el 24 de diciembre de 2026, estas sí prohíben por escrito copiar o publicar lo que hay en su web. Sus sorteos salen de otra fuente o no se listan.
FORBID = {
    "www.texaslottery.com": "All logos, text, content [...] may not be used or reproduced without the prior express written permission", "api.michiganlottery.com": "You may not reproduce, [...] display, publish, distribute, or transmit the Services or content",
    "www.njlottery.com": "You may not use, reproduce, [...] display, publish, distribute [...] any such materials or content", "api-solutions.ohiolottery.com": "This website, and the materials on or accessible via it, may not be copied, distributed, published",
    "www.idaholottery.com": "publish, transmit, distribute, display [...] any of the contents of this site [...] without the prior written consent", "www.ctlottery.org": "Written permission is required from the CT Lottery in order to reproduce, distribute or display any images or content",
    "lottery.sd.gov": "you may not use, modify, reproduce, distribute, transmit, republish", "www.valottery.com": "Without Our express written consent, You agree not to: copy, reproduce, [...] publish, distribute",
    "dclottery.com": "You may not copy, download or use the content of this Site in any other manner whatsoever", "www.brightstarlottery.it": "i contenuti testuali e grafici [...] non possono [...] essere copiati, riprodotti, [...] pubblicati o distribuiti",
    "api.lotterywest.wa.gov.au": "No content on Our Digital Channels may be reproduced without Lotterywest’s prior written consent", "www.mslottery.com": "Any reproduction, retransmission, distribution or republication [...] is expressly prohibited",
    "www.powerball.com": "may not be copied, distributed, published [...] without express written consent by MUSL", "www.baloto.com": "Cualquier reproducción o redistribución está expresamente prohibida",
    "www.minhngoc.net.vn": "Bạn không sao chép, xuất bản hoặc sử dụng lại Nội dung", "www.nfd.com.tw": "所有內容或圖片，版權所有，請勿仿製或拷貝", "domlottery.com": "Reproduction is prohibited other than in accordance with the copyright notice",
    "www.thecaribbeanlottery.com": "No copying, redistribution, retransmission, publication or commercial exploitation of downloaded material will be permitted without the express permission of IGT",
    "www.ohiolottery.com": "does not grant the right to use, copy, or reproduce [...] any of the copyrighted contents of this website without prior express written permission", "www.6richtige.ch": "Sie dürfen ohne vorherige Rücksprache weder kopiert noch weiter verwendet werden",
    "www.combinacionganadora.com": "El usuario se compromete a utilizar los contenidos [...] para su propio uso y necesidades [...] no concede ninguna otra licencia o autorización de uso de ninguna clase"}


def banned_sources():
    """Fuentes que lo prohíben: las de la primera auditoría y, venga de donde venga el archivo, las de las webs de FORBID (menos sus copias antiguas en web.archive.org, de antes de la prohibición)."""
    later = {r["source_id"] for p in ("data/curated/sources_manifest.csv", "data/backup_pre_w6/curated/sources_manifest.csv") if (ROOT / p).exists()
             for r in csv.DictReader(open(ROOT / p, encoding="utf-8")) if host_of(r["url"]) in FORBID and not ("web.archive.org" in r["url"] and "silent_or_unclear" in r["license_or_terms"])}
    return later | {s["source_id"] for s in AUDIT if s["audited_classification"].startswith("EXCL")
            and s["host"] not in UNCLEAR and (not s.get("sub_reference") or s["sub_reference"].startswith("explicitly_prohibited"))}


def host_of(url):
    """La web de la que sale un archivo; en una copia de web.archive.org, la web original."""
    m = re.search(r"https?://(?:web\.archive\.org/web/[^/]+/(?:https?:/+)?)?([^/:?]+)", url or "")
    return m[1] if m else ""
