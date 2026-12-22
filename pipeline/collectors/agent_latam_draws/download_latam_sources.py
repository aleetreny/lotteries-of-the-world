"""Download official & open-archive Latin America and Caribbean lottery datasets.

Saves every raw downloaded file untouched under `data/raw/agent_latam_draws/`
so SHA-256 hashes and Zenodo provenance records are 100% reproducible.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_ROOT = REPO_ROOT / "data" / "raw" / "agent_latam_draws"

UA = {
    "User-Agent": "LotteryAtlas-Research/1.0 (+https://zenodo.org; open scientific archive)"
}


def fetch_bytes(session: requests.Session, url: str, params: dict | None = None, timeout: int = 60) -> bytes:
    for attempt in range(3):
        try:
            r = session.get(url, params=params, timeout=timeout)
            r.raise_for_status()
            return r.content
        except Exception as exc:
            if attempt == 2:
                raise
            print(f"  [retry {attempt+1}] {url}: {exc}", flush=True)
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("unreachable")


def save_file(rel_path: str, content: bytes) -> Path:
    out = RAW_ROOT / rel_path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(content)
    print(f"[SAVED] {rel_path:48s} | {len(content)/1024:8.1f} KB", flush=True)
    return out


def download_socrata_all(session: requests.Session, dataset_id: str, where: str | None = None, limit: int = 50000) -> bytes:
    """Paginate Socrata JSON API cleanly and return canonical UTF-8 JSON bytes."""
    rows: list[dict] = []
    offset = 0
    url = f"https://www.datos.gov.co/resource/{dataset_id}.json"
    while True:
        params: dict[str, str | int] = {"$limit": limit, "$offset": offset}
        if where:
            params["$where"] = where
        raw = fetch_bytes(session, url, params=params, timeout=90)
        batch = json.loads(raw.decode("utf-8"))
        if not batch:
            break
        rows.extend(batch)
        if len(batch) < limit:
            break
        offset += limit
    return json.dumps(rows, ensure_ascii=False).encode("utf-8")


def main() -> None:
    session = requests.Session()
    session.headers.update(UA)

    # 1. Colombia — Official Coljuegos Open Data (datos.gov.co)
    print("\n=== 1. COLOMBIA COLJUEGOS (datos.gov.co) ===")
    col_mayor = download_socrata_all(session, "i3kx-3zps", where="lower(tipo_de_premio) like '%mayor%'")
    save_file("colombia/coljuegos_loterias_mayor_i3kx_3zps.json", col_mayor)

    col_medellin = download_socrata_all(session, "4w3i-wxax")
    save_file("colombia/loteria_medellin_mayor_4w3i_wxax.json", col_medellin)

    col_sales = download_socrata_all(session, "2zg4-ahca")
    save_file("colombia/coljuegos_ventas_loterias_2zg4_ahca.json", col_sales)

    col_transfers = download_socrata_all(session, "usa4-yg4a")
    save_file("colombia/coljuegos_transferencias_usa4_yg4a.json", col_transfers)

    # 2. Colombia — Baloto Family (CC BY 4.0 Open CSV)
    print("\n=== 2. COLOMBIA BALOTO FAMILY (CC BY 4.0) ===")
    for fname in ["baloto.csv", "baloto_revancha.csv", "miloto.csv", "colorloto.csv"]:
        data = fetch_bytes(session, f"https://resultadosloteriascol.com/api/download/{fname}")
        save_file(f"colombia/{fname}", data)

    # 3. Argentina — Quini 6
    print("\n=== 3. ARGENTINA QUINI 6 ===")
    save_file(
        "argentina/quini6_alex_2020_2026.json",
        fetch_bytes(session, "https://raw.githubusercontent.com/ALEX451-BIP/quini/main/data.json"),
    )
    save_file(
        "argentina/quini6_lema_2010_2022.txt",
        fetch_bytes(session, "https://raw.githubusercontent.com/Lema04/quini6-data-collector/main/data-Quini6-ARGENTINA.txt"),
    )

    # 4. Peru — La Tinka (1994–2026 complete)
    print("\n=== 4. PERU LA TINKA ===")
    save_file(
        "peru/la_tinka_1994_2026.csv",
        fetch_bytes(session, "https://raw.githubusercontent.com/juanchocce/Tinka-Analytics-Decoding-Patterns/main/data%20historica.csv"),
    )

    # 5. Chile — Polla Chilena Loto & Lotería de Concepción Kino
    print("\n=== 5. CHILE LOTO & KINO ===")
    save_file(
        "chile/polla_loto_2016_2026.csv",
        fetch_bytes(session, "https://raw.githubusercontent.com/HangLoose84/loto-data-pipeline/main/data/loto_historico.csv"),
    )
    save_file(
        "chile/kino_resultados_recent.json",
        fetch_bytes(session, "https://raw.githubusercontent.com/Fernando8955/kino/main/resultados.json"),
    )

    # 6. Uruguay — 5 de Oro
    print("\n=== 6. URUGUAY 5 DE ORO ===")
    save_file(
        "uruguay/5_de_oro_2016_2026.csv",
        fetch_bytes(session, "https://raw.githubusercontent.com/bots83/5deORO/main/data/processed/sorteos.csv"),
    )

    # 7. Puerto Rico — Official Department of Treasury Lottery API
    print("\n=== 7. PUERTO RICO OFFICIAL LOTTERY API ===")
    pr_base = "https://wordpresswebapi.azurewebsites.net/api"
    pr_games = [
        ("loto_cash_gid8.json", f"{pr_base}/ElectronicDrawing/LastElectronicDrawingByDrawingNumber/8/5000"),
        ("revancha_x2_gid9.json", f"{pr_base}/ElectronicDrawing/LastElectronicDrawingByDrawingNumber/9/5000"),
        ("pega4_noche_gid7.json", f"{pr_base}/ElectronicDrawing/LastElectronicDrawingByDrawingNumber/7/5000"),
        ("pega3_noche_gid6.json", f"{pr_base}/ElectronicDrawing/LastElectronicDrawingByDrawingNumber/6/5000"),
        ("pega4_dia_gid4.json", f"{pr_base}/ElectronicDrawing/LastElectronicDrawingByDrawingNumber/4/5000"),
        ("pega3_dia_gid3.json", f"{pr_base}/ElectronicDrawing/LastElectronicDrawingByDrawingNumber/3/5000"),
        ("pega2_noche_gid5.json", f"{pr_base}/ElectronicDrawing/LastElectronicDrawingByDrawingNumber/5/5000"),
        ("pega2_dia_gid2.json", f"{pr_base}/ElectronicDrawing/LastElectronicDrawingByDrawingNumber/2/5000"),
    ]
    for fname, url in pr_games:
        save_file(f"puerto_rico/{fname}", fetch_bytes(session, url, timeout=90))

    # Puerto Rico Traditional Lottery active drawings list + latest detailed draw
    trad_list_raw = fetch_bytes(session, f"{pr_base}/TraditionalDrawing/ActiveDrawings/", timeout=60)
    save_file("puerto_rico/traditional_active_list.json", trad_list_raw)
    trad_latest_raw = fetch_bytes(session, f"{pr_base}/TraditionalDrawing/", timeout=60)
    save_file("puerto_rico/traditional_latest.json", trad_latest_raw)

    # 8. Dominican Republic — CC BY 4.0 Open Data (loteriadela1.com)
    print("\n=== 8. DOMINICAN REPUBLIC OPEN DATA (CC BY 4.0) ===")
    save_file(
        "dominican_republic/loteriadela1_sorteos.csv",
        fetch_bytes(session, "https://loteriadela1.com/datos/sorteos.csv", timeout=60),
    )
    save_file(
        "dominican_republic/loteriadela1_changelog.json",
        fetch_bytes(session, "https://loteriadela1.com/datos/changelog.json", timeout=30),
    )

    # 9. Trinidad & Tobago — NLCB Lotto Plus (2001–2026 complete)
    print("\n=== 9. TRINIDAD & TOBAGO NLCB LOTTO PLUS ===")
    save_file(
        "trinidad_tobago/nlcb_lotto_plus_2001_2026.csv",
        fetch_bytes(session, "https://raw.githubusercontent.com/SimplyTim/LottoPredictor/master/draws.csv"),
    )

    print("\nALL LATAM & CARIBBEAN RAW DOWNLOADS COMPLETE!")


if __name__ == "__main__":
    main()
