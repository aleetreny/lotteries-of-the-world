STATUS: COMPLETE

# NO-GO · Lottery Atlas v1.0.0 · Reauditoría independiente previa a Zenodo

**No publicar `release/lottery-atlas-zenodo-core-v1.0.0.tar.gz`.** El filtro conserva 4.594 órdenes de extracción de LotteryCorner bajo el identificador de una fuente oficial. Otros 5.592 sorteos llevan recuentos de ganadores aportados por fuentes excluidas. Esos datos entran incluso en la regresión publicada. El paquete contiene además las nueve cotizaciones que declara retiradas, un sorteo espurio y varias conclusiones incompatibles con sus propias tablas. El instalador documentado falla en un entorno vacío.

**Identidad verificada** · 22–23 de diciembre de 2026 · `main` · `b90f148ba33da793d72b9e0c3e69199a8837f4c1` · 109.385.492 bytes · SHA-256 `791c99bdacba69672ba7a6a32dd5484247d127bd9be961a6a5f9f293b0210416`. La decisión corresponde exclusivamente a estos bytes. Se pueden reproducir las 27 tablas con el entorno ya instalado. Esa prueba comienza después de la selección de fuentes.

## 1. Resultado

|Severidad|Total|Criterio y controles|
|---|---:|---|
|CRITICAL|6|Causa suficiente para suspender el depósito actual. R01–R06.|
|MAJOR|12|Altera evidencia, inferencia, trazabilidad o capacidad de verificación. R07–R18.|
|MINOR|3|Defectos acotados de formato, documentación o precisión. R19–R21.|
|VERIFIED PASS|10|Pruebas positivas con alcance explícito. P01–P10.|

Cada R agrupa una causa corregible. Los P son controles independientes. La matriz histórica al final evalúa **70** incidencias previas, con solapamiento entre auditores. No se suman a las R. De los 70 hallazgos, **29 están cerrados, 38 parcialmente cerrados y 3 abiertos**. Los hallazgos menores previos se integran cuando afectan a las pruebas solicitadas.

**Guía de reproducción.** Cada bloque SQL presupone una conexión DuckDB de solo lectura al producto indicado y el directorio de trabajo en la raíz correspondiente. Cuando el texto compara ambas bases, ejecutar el bloque en cada una. En los fragmentos Python que cruzan datos locales y distribuidos, partir de la raíz local con este preámbulo. Tras comprobar el hash y los miembros del tar, extraerlo en un directorio temporal vacío con `tar -xzf release/lottery-atlas-zenodo-core-v1.0.0.tar.gz -C "$D"`. Ajustar la ruta del ejemplo si se usa otro directorio.

```python
from pathlib import Path
import duckdb
core = Path("/tmp/astra_reaudit_scratch/lottery-atlas-zenodo-core-v1.0.0")
c = duckdb.connect(str(core/"data/db/lottery_atlas.duckdb"),read_only=True)
```

Usé como raíz el repositorio `/Users/alejandrotreny/Proyectos/lottery`. Las referencias a archivos distribuidos son relativas a la raíz interna del tar, idéntica a `release/zenodo_core_v1.0.0/`. `local` designa la raíz de investigación, en particular `data/raw/` y los Parquet originales `data/staged/*/draws.parquet`. Las referencias `archivo:línea` usan numeración desde 1. Consulté los originales en modo de solo lectura y trabajé en copias bajo `/tmp/astra_reaudit_scratch`. No ejecuté colectores de producción, acciones de publicación ni cambios de versión.

|Medida comprobada|Core extraído|local_full|
|---|---:|---:|
|Sorteos / primarios|1.778.101 / 1.776.716|3.049.141 / 3.033.356|
|Juegos / regímenes con datos / jurisdicciones|267 / 365 / 35|573 / 787 / 120|
|Ventana|1939-01-07 a 2026-12-22|1812-12-18 a 2026-12-22|
|Ganadores informados / ceros|195.182 / 139.629|343.903 / 223.996|
|Estadísticas / frecuencias / terminaciones|360 / 14.515 / 110|755 / 30.217 / 230|

## 2. Bloqueos críticos

### R01 · CRITICAL · Se transfieren campos desde fuentes expresamente excluidas

`pipeline/transform/build_database.py:733–769,861–890` selecciona la fila base por prioridad, rellena sus huecos desde otras filas del mismo `draw_id` y solo después filtra por el `source_id` superviviente. `pipeline/package_zenodo_core.py:59–63,89–94` fija el resultado en el único Parquet de staging. Comparé, para cada valor no vacío, **todas** las candidatas originales del mismo ID que contienen el valor final. Exigí que ninguna perteneciese a la fuente publicada y que todas fueran `needs_review`.

|Campo publicado|Fuente descartada que suministra el valor|Filas distintas|Efecto|
|---|---|---:|---|
|`main_numbers_drawn_order`|`w4_nm_roadrunner`, www.lotterycorner.com|4.594|Bajo `w5_nm_roadrunner_official`, un exportador con `sort=numerical`|
|`jackpot_winners`|www.minhngoc.net.vn|2.841|Vietlott Power 655 y Mega 645, 1.437 y 1.404|
|`jackpot_local`|www.minhngoc.net.vn|2.841|Mismos sorteos de Vietnam|
|`jackpot_winners`|www.combinacionganadora.com|2.751|Revanchita 751, Melate 750, Revancha 750, Melate Retro 500|

Son **10.186 sorteos distintos** en estos tres grupos, con 13.027 celdas afectadas. No conté como filtración las coincidencias que también constan en la fuente declarada. En `us_nm_roadrunner_cash_1998-02-17_1`, `data/raw/agent_w5_us_official_west_midwest/nm_roadrunnercash.csv:9536` da `5,12,18,21,28`. El staging oficial carece de orden. `data/raw/agent_w4_all_50_us_states_complete/us_lc/nm_roadrunner_cash.json` y su staging aportan `[5,18,12,28,21]`, que aparece con el ID oficial en los cuatro formatos. Las [condiciones de LotteryCorner](https://www.lotterycorner.com/terms-and-conditions) exigen consentimiento escrito para republicar resultados. Ninguno está acreditado en el depósito.

El CSV `data/raw/agent_north_america/mx_revanchita.csv:1` carece de columna de ganadores. El enriquecimiento procede de `pipeline/collectors/agent_w4_winner_counts_and_jackpots_surge/05_parse_verify_and_stage.py:1636–1639`. Caso testigo `mx_revanchita_2022-03-16_1`, un ganador. `data/curated/conscious_selection_by_game.csv:27,32,42` incorpora los dos juegos vietnamitas y Melate Retro. **Las 500 observaciones de América Latina en el análisis agrupado Core dependen de este enriquecimiento.**

Reproducción desde la raíz local con la base extraída abierta como `c` en modo de solo lectura. Al sustituir `NOT own AND held` por `NOT own AND NOT held` aparecen otros donantes, incluidos 152 recuentos de Eurojackpot de Hugging Face y 27 de GitHub con distinta procedencia de la declarada. Requieren trazabilidad propia.

```python
for col in ("main_numbers_drawn_order", "jackpot_winners", "jackpot_local",
            "bonus_numbers", "draw_number", "extra_label", "ticket_number_str",
            "total_prize_pool_local"):
    print(col, c.execute(f"""
      WITH w AS (
        SELECT d.draw_id, d.game_id, split_part(s.url,'/',3) AS host,
          bool_or(a.source_id=d.source_id) OVER (PARTITION BY d.draw_id) AS own,
          bool_and(s.zenodo_tier='needs_review') OVER (PARTITION BY d.draw_id) AS held
        FROM read_parquet('data/staged/*/draws.parquet', union_by_name=true) a
        JOIN draws d ON a.draw_id=d.draw_id AND a.{col}=d.{col}
        JOIN sources_manifest s ON a.source_id=s.source_id
        WHERE nullif(d.{col}::varchar,'') IS NOT NULL)
      SELECT host,game_id,count(DISTINCT draw_id) FROM w
      WHERE NOT own AND held GROUP BY ALL ORDER BY 3 DESC
    """).fetchall())
```

**Corrección** · Filtrar aportantes antes de seleccionar o completar filas. Mantener el ID de procedencia por campo y descartar campos sin respaldo admisible. Exigir concordancia de juego, sesión, matriz y bolas antes de fusionar. Recalcular análisis y aplicar una prueba de independencia que compare el Core con una construcción donde se hayan retirado físicamente los aportantes excluidos.

### R02 · CRITICAL · Fuentes de segundo nivel prohibidas y licencias de código tratadas como licencias de datos

En `data/raw/agent_w3_global_draws_deepening_a/canada_lottizen/`, `western_pick_2_draws.csv:3142–3160`, `western_pick_3_draws.csv:3136–3154`, `western_pick_4_draws.csv:3133–3151` y `western_extra_draws.csv:5130–5148`, **76/76** registros del 30 de noviembre al 18 de diciembre de 2026 coinciden por fecha y dígitos con Core. Los 76 mencionan LotteryExtreme, 36 como proveedor único y 24 también LotteryGuru. `pipeline/collectors/agent_w3_global_draws_deepening_a/01_download_tx_and_canada.py:107–112,169–177` conserva la identidad del distribuidor. Examinar la columna de origen del CSV como texto, concatenar `n1…nK` sin conversión a enteros y cotejar `ticket_number_str` por juego y fecha. El [catálogo canadiense](https://huggingface.co/datasets/lottizen/canada-lottery-draw-history) declara CC BY y documenta proveedores adicionales. Esa etiqueta deja abierta la autorización de los originales.

`docs/THIRD_PARTY_NOTICES.md:39–50` afirma cobertura de datos, con la columna de licencias de los siete repositorios vacía. Consulté contenido de LICENSE y metadatos de GitHub, junto con los README disponibles. El alcance publicado contradice dos de las licencias atribuidas.

|Repositorio|Filas|Resultado de revisión|
|---|---:|---|
|[daowa89/lottery-archive](https://github.com/daowa89/lottery-archive#license)|580|README 184–191 limita MIT a scripts. Datos sujetos a terceros y aviso de uso personal/no comercial. AT 11 y DE 569.|
|[pawn002/lotto-research](https://github.com/pawn002/lotto-research#data-provenance)|2.734|README 348–359 limita ISC al código. `superlotto_mirror.csv` procede de lotto.net. El portal identifica a [Take That Ltd en una promoción](https://www.lotto.net/competitions) y a [Fortuna en privacidad](https://www.lotto.net/privacy-policy). No imputo automáticamente los términos de lottery.net a este dominio.|
|[MRJonam91/millionday](https://github.com/MRJonam91/millionday)|3.209|MIT del proyecto. README línea 11 remite parte de los datos a Lottochaos CC BY 4.0. Falta reflejar la cadena.|
|[erseler/scrap-superloto](https://github.com/erseler/scrap-superloto)|562|MIT en repo de extracción. Verificar los derechos del origen.|
|[federicodiluca/la-scimmia-vince](https://github.com/federicodiluca/la-scimmia-vince)|4.322|MIT localizado. Falta separar el alcance sobre resultados.|
|[vietvudanh/vietlott-data](https://github.com/vietvudanh/vietlott-data)|5.102|MIT cuyo aviso identifica a Python Packaging Authority. `README.md` en HEAD respondió 404. El enriquecimiento de R01 viene de otro sitio.|
|[remo65588-boop/lottolens-ph-public-data](https://github.com/remo65588-boop/lottolens-ph-public-data)|11.491|CC BY 4.0 explícita. Mantener atribución, URL, versión y cambios.|

Reproducción del cruce canadiense por fecha, fichero y boleto completo, conservando el cero inicial.

```python
import csv, re
b = Path("data/raw/agent_w3_global_draws_deepening_a/canada_lottizen")
found = []
for p in b.glob("western*csv"):
    tickets = set(c.execute("""SELECT draw_date,ticket_number_str FROM draws
        JOIN sources_manifest USING(source_id) WHERE local_path LIKE ?""",
        ["%/"+p.name]).fetchall())
    with p.open() as f:
        for r in csv.DictReader(f):
            v = "".join(t for k,t in r.items() if re.fullmatch("n[0-9]+",k))
            if "lotteryextreme" in r["source"] and (r["draw_date"],v) in tickets:
                found.append(r["source"])
assert (len(found),sum("lotteryguru" in t for t in found))==(76,24)
```

**Corrección** · Reconstruir cada fila con procedencia hasta el primer proveedor, aplicar la política de exclusión también a cofuentes, sustituir o retirar lotes sin base documentada y generar las obligaciones reales de atribución. Ver [CC BY 4.0, art. 3](https://creativecommons.org/licenses/by/4.0/legalcode.en). No se infiere infracción de cada hecho individual a partir de una licencia del repositorio.

### R03 · CRITICAL · Divisas y taxonomía retiradas solo parcialmente

`docs/EXCLUSIONS_AND_LICENSE_AUDIT.md:3,11–15` y `README.md:14` prometen sustitución completa. `pipeline/package_zenodo_core.py:75–87` copia el staging ajeno a sorteos. **Las nueve tasas de `data/staged/agent_global_registry/countries.csv` para 2026 coinciden con `data/raw/agent_global_registry/open_er_api_usd_latest.json`**, incluidas TW 33,043897 y VE 948,4638, líneas 205 y 214. Las [condiciones de ExchangeRate-API](https://www.exchangerate-api.com/terms) restringen la redistribución. `data/curated/operator_financials.csv:513–515` conserva para TW 2023–25 el cociente ventas locales/USD de 33,043897 en las tres filas. Una tasa implícita demuestra dependencia numérica que se debe explicar, sin equipararla jurídicamente a la copia de las tasas.

En las tablas finales de ambos motores hay cero URL de esos dos proveedores en `countries.source_urls`. AF, CU, GN, MM, PS, SO, TM, TW, VE coinciden con `us_treasury_rates_of_exchange_2025_2026.json` a 2026-09-30, respectivamente 65,15 / 24 / 8.795 / 3.669,5 / 51,89 / 568 / 3,491 / 31,864 / 621,465. CU coincide por valor con ambas fuentes. PS usa la cotización EGP de Egipto y requiere justificación. Verifiqué el material UN M49, World Bank EN/ES e ISO 4217 archivado. `pipeline/collectors/agent_global_registry/build_staged.py:575,617–635,644–675` usa la selección, nombres y moneda de mledoze. `pipeline/transform/remediation.py:314–368` sustituye tasas, URL, ISO3 y regiones. En **223/223** pares EN/ES comunes siguen exactamente `name.common` y `translations.spa.common` del JSON mledoze, con discrepancias frente a World Bank en BJ, BN, BT, BY y CD, entre otros. El código confirma el linaje. Los nombres coincidentes por sí solos no resolverían el alcance de [ODbL](https://raw.githubusercontent.com/mledoze/countries/master/LICENSE).

```python
import pandas as pd, json
from pathlib import Path
src = Path("data/raw/agent_global_registry")
fx = json.loads((src/"open_er_api_usd_latest.json").read_text())["rates"]
m = {r["cca2"]: r for r in json.loads((src/"mledoze_countries_all.json").read_text())}
a = pd.read_csv(core/"data/staged/agent_global_registry/countries.csv", keep_default_na=False)
print([(r.iso2,r.fx_local_per_usd) for r in a.itertuples()
       if str(r.fx_year).startswith("2026") and float(r.fx_local_per_usd)==fx[r.currency_code]])
print(sum(r.country_name_en==m[r.iso2]["name"]["common"] and
          r.country_name_es==m[r.iso2]["translations"]["spa"]["common"]
          for r in a.itertuples() if r.iso2 in m))
```

**Corrección** · Generar el staging desde fuentes abiertas independientes, incluyendo selección de territorios, nombres y monedas. Auditar toda conversión dependiente por año, fuente y fecha. Regenerar las tablas y escanear todas las representaciones entregadas.

### R04 · CRITICAL · La declaración de cobertura jurídica omite las 106 fuentes estadounidenses de Wave 5

`pipeline/collectors/agent_w5_rights_and_official_supplements/draw_host_rights_audit.json` contiene 766 entradas `source_ids`. La intersección con las 106 fuentes W5 US activas es **cero**. `pipeline/transform/remediation.py:1316–1377` admite fuentes según el host cuando falta una decisión específica. `docs/DATACARD.md:59`, `docs/THIRD_PARTY_NOTICES.md:15–17` y `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md:3` exceden lo demostrado. El generador está en `pipeline/build_release_docs.py:249,274,305`.

Revisé el operador, las respuestas HTTP y los textos públicos disponibles para los 24 hosts. Hay 11 con reserva y 13 pendientes de acreditar. **Reserva** significa que existe una cláusula de acceso, copia o uso que exige resolver su alcance. **Pendiente** indica que la comprobación no estableció una licencia de redistribución, con el motivo indicado. Un operador público, una descarga CSV o un hecho numérico no acreditan por sí solos permiso para recolectar masivamente y sublicenciar una base. Las condiciones del sitio pueden tener alcance distinto para una API de proveedor. Esta evaluación no declara ilícitos todos los usos ni asume que las reglas federales de EE. UU. rijan las loterías estatales.

|Host comprobado|IDs|Sorteos|Evidencia y decisión|
|---|---:|---:|---|
|api-solutions.ohiolottery.com|27|59.380|Reserva. [Ohio](https://www.ohiolottery.com/about/about-the-ohio-lottery/legal/terms-conditions/terms-of-use-for-the-ohio-lottery-website) protege contenidos y bases. Aclarar reproducción y acceso del proveedor.|
|api.michiganlottery.com|5|69.541|Reserva. [Michigan](https://www.michiganlottery.com/terms-of-use) limita uso de contenidos. Verificar excepción del histórico.|
|api.oregonlottery.org|3|7.422|Pendiente. [Oregon](https://www.oregonlottery.org/about/legal/) remite a privacidad.|
|dclottery.com|3|54.292|Pendiente. [DC](https://dclottery.com/terms-and-conditions-use) sin concesión al dataset acreditada.|
|files.floridalottery.com|1|9.070|Reserva. [Florida](https://floridalottery.com/terms-of-use) restringe publicación y distribución de materiales.|
|gas-v2.p1.awc.lotteryservices.net|4|61.133|Pendiente. Proveedor enlazado desde Georgia. [Condiciones](https://www.galottery.com/en-us/content/termsandconditions.html) servidas en parte por aplicación dinámica.|
|lottery.sd.gov|1|48|Reserva. [South Dakota](https://lottery.sd.gov/terms-and-conditions/) limita uso a fines personales/informativos.|
|louisianalottery.com|5|29.908|Pendiente. [Consulta de términos](https://louisianalottery.com/terms-and-conditions/) devolvió 403.|
|nclottery.com|1|3.827|Reserva. [North Carolina](https://nclottery.com/disclaimer) restringe extracción y reutilización pública.|
|nmlotterydynamic.sks.com|7|30.863|Pendiente. Proveedor enlazado por [New Mexico](https://www.nmlottery.com/lottery-info/rules-policies-and-procedures/). Las reglas de juego no resuelven la reutilización.|
|prod.game-data.gambytservices.com|1|709|Pendiente. [Wyoming](https://wyolotto.com/games/cowboy-draw) y el JS de la aplicación coinciden en identificador y servicio. [Condiciones](https://wyolotto.com/terms-and-conditions) sin licencia del exportador establecida.|
|ris.p1.awc.lotteryservices.net|2|1.095|Pendiente. [Rhode Island](https://www.rilot.com/en-us/about-us/terms-and-conditions.html) enlaza al proveedor. Lenguaje de plantillas de alcance incierto.|
|vtlottery.com|4|52.269|Pendiente. [Vermont](https://vtlottery.com/about/disclaimer) ofrece aviso de responsabilidad.|
|wilottery.com|6|58.530|Pendiente. [Wisconsin](https://wilottery.com/privacy) trata privacidad.|
|www.coloradolottery.com|3|22.454|Reserva. [Colorado, apartado 3.11](https://www.coloradolottery.com/terms-of-service/) limita robots y otros medios de acceso a datos.|
|www.ctlottery.org|6|10.571|Reserva. [Connecticut](https://www.ctlottery.org/terms-and-conditions) limita publicación comercial. Revisar además [permiso de copia](https://www.ctlottery.org/privacy-policy).|
|www.delottery.com|4|59.793|Pendiente. [Delaware](https://www.delottery.com/Privacy-Policy) cubre privacidad.|
|www.idaholottery.com|3|12.974|Reserva. [Idaho](https://www.idaholottery.com/pages/terms-and-conditions) restringe la utilización de materiales.|
|www.mainelottery.com|1|3.647|Pendiente. [Políticas del estado](https://www.maine.gov/portal/policies.html) con acceso bloqueado.|
|www.mslottery.com|4|11.873|Pendiente. [Mississippi](https://www.mslottery.com/) respondió 403.|
|www.njlottery.com|4|67.645|Reserva. [New Jersey](https://www.njlottery.com/en-us/lottery/termsconditions.html) limita uso de materiales.|
|www.palottery.pa.gov|7|95.252|Pendiente. [Política estatal](https://www.pa.gov/privacy-policy/) y [términos iLottery](https://www.pailottery.com/terms-and-conditions) con 403 para estos últimos. Aclarar aplicabilidad.|
|www.powerball.com|1|8.406|Reserva. [MUSL](https://www.powerball.com/terms-conditions) contempla expresamente bases de datos y copia.|
|www.walottery.com|3|25.709|Reserva. [Washington](https://www.walottery.com/Privacy/) contempla uso personal.|

```python
import json
f = core/"pipeline/collectors/agent_w5_rights_and_official_supplements/draw_host_rights_audit.json"
audit = {r["source_id"] for r in json.loads(f.read_text())["source_ids"]}
active = dict(c.execute("""SELECT DISTINCT source_id,agent_slug FROM draws
    JOIN sources_manifest USING(source_id)""").fetchall())
w5 = {i for i,a in active.items() if "w5_us" in a}
assert (len(audit),len(active),len(w5),len(w5 & audit))==(766,324,106,0)
assert set(active)-audit==w5
```

Los cuatro servicios externos de Georgia, Rhode Island, Nuevo México y Wyoming muestran vinculación técnica con los operadores. Deben identificarse como servicios delegados. **Corrección** · Hacer obligatoria una decisión por fuente, versión, método de descarga y uso concreto. Conservar evidencia fechada y base jurídica, obtener permiso o sustituir, mantener en cuarentena lo pendiente y limitar la licencia a derechos que el depositante pueda conceder.

### R05 · CRITICAL · Un sorteo espurio se publica como primario en ambos productos

`data/raw/agent_w5_us_official_west_midwest/nm_lottoamerica.csv:118–120` y `pipeline/collectors/agent_w5_us_official_west_midwest/03_build_and_validate.py:372–405`. `us_lotto_america_2026-03-24_1` es el **único martes** de 1.183 resultados, frente a 232 lunes, 475 miércoles y 475 sábados. Repite íntegramente el lunes 23, bolas 3, 6, 10, 32, 34, estrella 9 y multiplicador 3. El miércoles 25 tiene otro resultado. Contraste con [calendario MUSL](https://www.powerball.com/LOTTO-AMERICA), [23 de marzo](https://www.powerball.com/draw-result?date=2026-03-23&gc=lotto-america&hl=en-US) y [25 de marzo](https://www.powerball.com/draw-result?date=2026-03-25&gc=lotto-america&hl=en-US).

```sql
SELECT dayname(draw_date::DATE),count(*) FROM draws
WHERE game_id='us_lotto_america' GROUP BY 1;
SELECT draw_id,main_numbers,bonus_numbers,extra_label,is_primary_record
FROM draws WHERE game_id='us_lotto_america'
AND draw_date BETWEEN '2026-03-23' AND '2026-03-25' ORDER BY draw_date;
```

**Corrección** · Retirar el 24 de marzo a cuarentena y conservar el CSV sin alteraciones. Validar calendarios por régimen con excepciones documentadas, contrastar resultados repetidos y recalcular la estadística y las coberturas.

### R06 · CRITICAL · Falla la reproducción desde las dependencias publicadas

En Darwin arm64, Python 3.12.14, `README.md:60–62` falla con `No matching distribution found for soupsieve==4.15.0` en `requirements.txt:27`. La instalación usada por el proyecto contiene `soupsieve==4.1.6` y `formulaic==1.2.2`, frente a `formulaic==1.2.1` en la línea 9. Ambas diferencias se comprobaron con `importlib.metadata.version`. Sustituir solo esos dos pines en una copia temporal permitió instalación y `pip check` correctos. La reproducción analítica descrita en P03 se hizo con el intérprete exigido del proyecto.

```sh
# En una extracción temporal. P es la ruta absoluta a .venv/bin/python del proyecto.
"$P" -m venv ../prueba
../prueba/bin/python -m pip install -r requirements.txt
```

**Corrección** · Regenerar las versiones desde el entorno realmente validado, documentar plataforma y Python, ejecutar instalación desde cero y repetir el proceso entero con ese entorno en CI antes de volver a empaquetar.

## 3. Hallazgos mayores

### R07 · MAJOR · Material de acceso incorporado al código del depósito

`pipeline/collectors/agent_w5_us_official_west_midwest/01_download_bulk_exports.py:239–248` incluye un par usuario/contraseña de invitado y solicita un token de Ohio. `pipeline/collectors/agent_w5_us_official_east_south/download_direct.py:228–229` y `download_pa_nj_ga.py:210–211` contienen claves literales que los comentarios describen como públicas. `agent_w5_us_official_west_midwest/02_download_api_and_archives.py:222–230,282–283` obtiene parámetros en ejecución. Comprobé los literales del tar de forma estática. No probé credenciales ni establecí si son confidenciales, vigentes o privilegiadas. Buscar solo rutas y números de línea, sin volcar valores.

```python
for p in (core/"pipeline/collectors").glob("agent_w5_us*/*.py"):
    for n,line in enumerate(p.read_text().splitlines(),1):
        if any(s in line.lower() for s in ("password","api-key","authorization","apikey")):
            print(p.name,n)
```

Retirar los literales distribuidos, revisar con los titulares el uso permitido y requerir configuración externa solo para descargas autorizadas. El rebuild desde staging funciona sin iniciar sesión.

### R08 · MAJOR · Los contadores y las tablas de récords mezclan poblaciones

`pipeline/collectors/agent_w5_us_official_east_south/build_staged.py:411–422` usa la disponibilidad de ganadores de cualquier categoría como condición para informar la primera. En `us_nj_pick_6` antes de 2015-03-09 hay **3.336** filas, **129 positivas, cero ceros y 3.207 nulas**. Desde ese día las 1.307 tienen cifra. El régimen r05 mezcla ambos periodos y aporta 849 observaciones, 135 positivas. La ausencia histórica es compatible con registro selectivo por resultado. El estado derivado en `pipeline/transform/remediation.py:1014–1019` solo clasifica el valor. No acredita que se haya observado un sorteo sin ganadores. El criterio de `README.md:13` es excesivo.

```sql
SELECT draw_date<'2015-03-09' AS antiguo, count(*),count(jackpot_winners),
       countif(jackpot_winners=0),countif(jackpot_winners>0)
FROM draws WHERE game_id='us_nj_pick_6' GROUP BY 1;
SELECT j.record_id,j.n_winning_tickets,d.jackpot_winners
FROM jackpot_records j JOIN draws d USING(game_id,draw_date)
WHERE j.n_winning_tickets<>d.jackpot_winners ORDER BY 1;
SELECT count(*) FROM jackpot_records ANTI JOIN draws USING(game_id,draw_date);
```

Cinco récords en Core y doce en local tienen al menos un recuento discrepante. Hay 94 y 21 fechas sin cruce, respectivamente, entre 192 récords. La cobertura de Core explica una parte. Eurojackpot 2017-02-10 cuenta un boleto húngaro frente a dos paneuropeos. `mx_revanchita_2024-06-05` da uno frente a cero. `es_la_primitiva_2015-10-15` da uno frente a cero y €101.724.559 frente a €98.440.117,36 en `data/raw/agent_w2_europe_draws_expansion/enrichment/hf_la_primitiva_results.csv:1384`. Los otros dos Core son `ca_lotto_649_2023-09-27` y `es_el_gordo_primitiva_2011-08-07`. Una diferencia de alcance es una hipótesis comprobable, no prueba de que cada récord sea falso. Registrar alcance, categoría, sorteo, boletos frente a personas y estado de conciliación. Separar las ventanas que solo informan positivos y repetir los estimadores en ventanas completas.

### R09 · MAJOR · La muestra unificada del Estudio 3 se amplía al agrupar

`pipeline/analysis/run_novel_studies.py:437–452,508–525` elige el mayor régimen válido por juego y luego filtra solo por `game_id`. `research/NOVEL_EMPIRICAL_STUDIES.md:123` y `research/WAVE4_GRAND_FINALE_SYNTHESIS.md:184–186` presentan una muestra común.

|Universo|Por juego|Regímenes que cumplen 100 sorteos y 25 positivos|Agrupados antes y después de retirar celdas unitarias|Filas adicionales antes de retirar|
|---|---|---:|---|---:|
|Core|41 juegos, 86.305 filas|77|86 regímenes, 119.895 → 119.890|33.590|
|Local|75 juegos, 163.642 filas|125|143 regímenes, 204.300 → 204.295|40.658|

```sql
WITH g AS (SELECT game_id,regime_id AS best FROM
  read_csv_auto('data/curated/conscious_selection_by_game.csv')),
a AS (SELECT d.*,g.best FROM draws d JOIN g USING(game_id)
  JOIN games USING(game_id) JOIN game_rule_regimes r USING(game_id,regime_id)
  WHERE is_primary_record AND jackpot_winners IS NOT NULL AND main_numbers<>''
  AND r.main_pool_n>=35 AND r.main_pick_k BETWEEN 5 AND 7
  AND mechanic_family IN ('matrix_draw','matrix_plus_bonus'))
SELECT count(*),count(DISTINCT regime_id),countif(regime_id<>best) FROM a;
```

Los efectos fijos sí separan juego, régimen y año. La falta de correspondencia se refiere a elegibilidad y estimando. Unir por ambas claves o definir dos muestras distintas y publicar el flujo de inclusión. Retirar antes los campos de R01 y hacer sensibilidad a R08. Reestimé con las seis covariables, transformaciones `log1p` y log condicional, leverage `1/n_celda + x'(X'X)^−1 x` y puntuaciones agrupadas por juego con t de G−1 grados. Para la variable calendario, Core Europa β 0,23154, p agrupada 0,00611, 19 juegos. Asia oriental y sudoriental β 0,24010, p 0,31359, tres juegos. América Latina β 0,13298 con un juego carece de inferencia agrupada. El contraste asiático de los dígitos 8 y 4 da 0,20242 (EE 0,14782) frente a 0,19393 (0,07482) en local. Evitar extrapolación cultural con tan pocos grupos.

### R10 · MAJOR · El Gini de 92 juegos mezcla tres clases de evidencia

`README.md:30` y `research/NOVEL_EMPIRICAL_STUDIES.md:3,9,15` llaman exactos o certificados a 92 casos. `data/curated/lottery_gini_index.csv` tiene **59** repartos completos, **20** tablas fijas, **12** repartos parciales reescalados y **1** simulación. `lottery_gini_exclusions.csv` retira 15, incluidos nueve menús de apuestas y Staatsloterij. Para 91 recalculé `p=1/odds`, `H=Σp`, `w=p/H`, valor fijo o cuota/p, `G=Σwᵢwⱼ|vᵢ−vⱼ|/(2Σwᵢvᵢ)` y `1−H+HG`. Coinciden al redondeo bajo esos supuestos. Doce requieren advertencia por masa omitida.

En `pipeline/analysis/run_novel_studies.py:188–219` El Niño fija tres dígitos distintos de reintegro, asigna 10.000 en vez de 9.999 al primero y sortea independientemente los 999 premios de terminación de dos dígitos. Estos comparten la última cifra del primer premio por construcción. Se añaden €200 frente al vector comentado. La semilla 2026 reproduce 35,419% de aciertos frente al 32,30% del comentario. Validar las intersecciones y masa total mediante enumeración de billetes condicionada al resultado o excluir el juego del ranking exacto. Separar filas parciales y modeladas.

```sql
SELECT calc_method,count(*),min(pool_share_sum_raw_pct),max(pool_share_sum_raw_pct)
FROM read_csv_auto('data/curated/lottery_gini_index.csv') GROUP BY 1;
SELECT reason,count(*) FROM read_csv_auto('data/curated/lottery_gini_exclusions.csv')
GROUP BY 1;
SELECT overall_hit_rate_pct FROM read_csv_auto('data/curated/lottery_gini_index.csv')
WHERE game_id='es_el_nino';
```

### R11 · MAJOR · Agregación de premios caducados y clasificación incorrecta de experimentos

`pipeline/analysis/run_wave4_studies.py:230–234,563` usa `National|United States` y capta también los estados. `research/WAVE4_GRAND_FINALE_SYNTHESIS.md:72` comunica 2.440 millones USD de EE. UU. y 3.520 millones globales, declarando excluidos los estados. Seleccionando el ID nacional resulta **2.040.000.000 + 1.081.584.894,46 = 3.121.584.894,46 USD**. La diferencia es **401.387.152,49 USD**. Son fechas y perímetros heterogéneos. Eliminar cualquier interpretación de mínimo mundial anual.

`pipeline/analysis/run_wave3_studies.py:522` busca una categoría en singular. `research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md:343–345` publica **0/0**. El plural real arroja **26 experimentos, 24 con patrón DOI**. Derivar ambos informes de categorías validadas y exigir pruebas de suma disjunta y conteo.

```sql
SELECT CASE WHEN iso2<>'US' THEN 'otros' WHEN unclaimed_id='uncl_agg_us_national'
            THEN 'nacional' ELSE 'estados' END AS grupo, sum(amount_usd)
FROM unclaimed_prizes_and_payout_rules
WHERE record_type='annual_unclaimed_aggregate' GROUP BY 1;
SELECT count(*), countif(regexp_matches(academic_doi_or_ref,'10\.[0-9]{4,9}/'))
FROM famous_cases_dossier WHERE case_category='economic_natural_experiments';
```

### R12 · MAJOR · Una ganadora sigue identificada por nombre en el dossier y en la cronología

Las siete fichas cuestionadas en Opus M22 están corregidas en `data/curated/jackpot_records.csv:3,15,23–25,27,151`. La promesa de anonimización de `docs/DATACARD.md:57` y `README.md:24` se extiende al dossier. El caso de los cuatro premios de Texas contiene nombre y apellido en el ID, el título, el relato y el enlace. Es un caso de coincidencia estadística, sin referencia a un cargo institucional o acusación judicial que justifique la excepción indicada. No reproduzco el nombre. Localicé la misma identidad en los dos motores, en los CSV y Parquet curados y en los siguientes lugares.

- `data/curated/famous_cases_dossier.csv:55` y `data/curated/historical_timeline.csv:321`.
- `data/staged/agent_w4_cultural_civic_media_deep_museum/famous_cases_dossier.csv:15` y `historical_timeline.csv:62` en la misma carpeta.
- `pipeline/collectors/agent_w4_cultural_civic_media_deep_museum/famous_cases_w4_data.py:240–254`, `historical_timeline_w4_data.py:865–875` y `fetch_verification_w4.py:266` del mismo colector.

```sql
SELECT count(*), countif(t.event_id IS NOT NULL)
FROM famous_cases_dossier f LEFT JOIN historical_timeline t USING(event_id)
WHERE f.case_id LIKE 'w4_case_2010_us_%four_time_texas_winner';
```

Antes del depósito, resolver si se conserva el caso. Si se anonimiza, sustituir claves enlazadas, URL y texto libre a la vez. Comprobar también staging, ejemplos, scripts y metadatos de la base reconstruida desde cero. En los casos documentados de interés público hay que justificar y describir el criterio real. La publicidad de una fuente no implica anonimato. Este hallazgo se refiere a la promesa de la edición y no establece una infracción legal.

### R13 · MAJOR · Mark Six sigue descuadrado y hay inconsistencias de perímetro fiscal

`pipeline/transform/remediation.py:404–421` sustituye las ventas consolidadas por constantes. Leí el [informe anual de HKJC 2024/25](https://corporate.hkjc.com/consvc.hkjc.com/-/media/Sites/JCEW/Corporate/image/news-and-publications/annual-report-2425.pdf?rev=ac6bc26f529d40ceb5bd427de1e0591a&sc_lang=en-US#page=273), copia local `data/raw/agent_w3_game_profitability/hk_hkjc_ar_2425_en.pdf`, página PDF 273, filas de apuestas y premios de lotería. El [comunicado del club](https://corporate.hkjc.com/en-us/news-and-publications/corporate-news/2025-08/news_2025082901950) también sitúa 2025 en aproximadamente 9.000 millones. Cifras en millones de HKD.

|Ejercicio|Ventas de operador|Ventas del panel y del informe|Desviación del operador|Premios de operador / informe|
|---|---:|---:|---:|---:|
|2024|8.500|8.562|−62|4.622,4 / 4.624|
|2025|8.600|8.993|−393|4.854,6 / 4.856|
|2026|9.400|9.372 en el panel|+28 frente al panel|No uso esta diferencia de redondeo como prueba de error material.|

Ver `data/curated/operator_financials.csv:308–310`, `macro_shock_longitudinal_panel.csv:315–317`, `game_profitability_economics.csv:89`. El RTP 2025 de 56,45% resulta de dividir por ventas incorrectas. El informe implica aproximadamente 54,00%. La vista corriente de HK usa 2026 y da 54%, lo que oculta el problema histórico.

```sql
SELECT fiscal_year,gross_sales_local,lottery_sales_local,prizes_paid_local,
       payout_ratio_pct
FROM operator_financials JOIN macro_shock_longitudinal_panel USING(iso2,fiscal_year)
WHERE iso2='HK' AND fiscal_year>=2024 ORDER BY 1;

SELECT f.iso2,f.scope_flag,v.includes_blended_casino_sports
FROM state_fiscal_capture f JOIN v_country_economics v USING(iso2)
WHERE f.jurisdiction_level='national' AND f.scope_flag<>'ggr_only_basis'
  AND (f.scope_flag='blended_casino_sports')<>v.includes_blended_casino_sports;
```

Otros resultados de la conciliación en ambos productos, con los mismos registros subyacentes.

- **Colombia.** `data/curated/game_profitability_economics.csv:44–48` marca las tres partes regionales, que suman 105.375.982,27 USD de ventas. El juego Baloto queda separado. Releí `data/raw/agent_w3_state_fiscal_capture/co_coljuegos_loterias_sales_2024.json` y `co_coljuegos_loterias_transfers_2024.json` del mismo directorio. Las 180 ventas suman 899.127.026.000 COP y las 8.628 transferencias 257.795.700.967 COP antes de exclusiones. `data/curated/state_fiscal_capture.csv:50` conserva en texto 254,73 mil millones y 28,67% aunque su cociente tabular es 62.572.766,40 / 220.861.465,49 = 28,3312%. El texto mezcla dos universos. Documentar la lista exacta de códigos, tipo de cambio y conciliación contable y generar la nota desde las mismas filas.
- **Italia y Canadá.** `state_fiscal_capture.csv:5,9` y `research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md:18,22,90`. Canadá deja en blanco las ventas y el porcentaje sobre ventas al mezclar ámbitos. Italia advierte de VLT en el desglose, pero mantiene la etiqueta `pure_lottery` y 20,24% incluyendo retención parcialmente ajena. La transferencia estricta da 15,50%. Evitar que el total ampliado entre como dato puro en rankings y correlaciones.
- **Alcance.** La consulta devuelve AZ, BF, BJ, DO, HR, JM, KE, MD y PY. La misma comparación con el panel macro da cero discordancias. Un país sin ventas observadas no debe aparecer implícitamente «puro» por defecto. Separar ausencia de clasificación y diferencia legítima de producto por operador y año. No deduzco nueve clasificaciones erróneas de la mera diferencia.
- **Identidad fiscal.** Solo 26 de 127 filas tienen poblados los tres componentes de `total_state_capture_usd`. Con `coalesce(campo,0)` para los tres, 11 diferencias superan medio céntimo y el máximo redondeado es un céntimo. Conservar nulos, marcar totales independientes y definir tolerancia. `operator_financials` incluye dos casos de premios más fines sociales superiores a ventas brutas, Sisal 2023 y Missouri 2019. Exigir conciliación temporal antes de sumar. Los 222 márgenes brutos comparables coinciden con 100 menos RTP y no vi inversiones en el margen efectivo.

### R14 · MAJOR · Fechas de catálogo, probabilidades y componentes no corresponden a los sorteos

`data/curated/games.csv:399,523` y `game_rule_regimes.csv:545,730`. Las nuevas fuentes sitúan **1.422 sorteos antes del lanzamiento publicado** en ambas bases. Delaware Play 4 tiene 142 del 11-01-1980 al 28-12-1981 frente a 1982. El [operador de Delaware](https://www.delottery.com/About-Us/Timeline/List) fecha las primeras ventas el 05-01-1980. Tri-State Pick 3 tiene 1.280 del 10-11-1980 al 31-12-1984 frente a 1985. [Vermont](https://vtlottery.com/about/about-us) distingue noviembre de 1980 del paso al juego triestatal en junio de 1995. Corregir metadatos y distinguir la historia de Vermont de la operación común. No borrar esos sorteos por la incoherencia del catálogo.

**Québec La Mini.** `data/curated/games.csv:83` y `game_rule_regimes.csv:103` dan 1.000.000 combinaciones, de 000000 a 999999. [Loto-Québec](https://loteries.lotoquebec.com/loteries/fr/loteries/la-mini) publica 1 entre **900.000**. Ninguno de los 686 números empieza en cero, con primeros dígitos 1–9 en frecuencias 89, 73, 63, 75, 65, 87, 71, 82 y 81. Bajo el catálogo, la probabilidad de esa ausencia es 0,9 elevado a 686. El análisis de los cinco dígitos finales es coherente con su propio objetivo. Hay que corregir la probabilidad, modelar el primer dígito y fechar la regla histórica con fuente primaria.

```sql
SELECT game_id,launch_year,min(draw_date),max(draw_date),count(*)
FROM draws JOIN games USING(game_id)
WHERE draw_year<launch_year OR draw_year>end_year GROUP BY ALL;
SELECT left(ticket_number_str,1),count(*) FROM draws
WHERE game_id='ca_quebec_la_mini' GROUP BY 1 ORDER BY 1;
SELECT regime_id,count(*) FROM draws JOIN game_rule_regimes USING(game_id,regime_id)
WHERE coalesce(len(try_cast(bonus_numbers AS INTEGER[])),0)<>coalesce(bonus_pick_m,0)
GROUP BY 1 ORDER BY 2 DESC;
SELECT game_id,odds_denominator,g.jackpot_odds_denominator
FROM prize_tiers JOIN games g USING(game_id)
WHERE tier_rank=1 AND abs(odds_denominator-g.jackpot_odds_denominator)>1;
```

Persisten cuatro diferencias de longitud del bonus en Core, tres en Ontario Mega Dice y una en Vietlott Power 655. Local contiene 2.312, incluidas 1.500 del r02 argentino tras la cuarentena, 318 de Croacia, 285 de Bonoloto y 149 de Leidsa. Son huecos o componentes heterogéneos que requieren un motivo por fila. En particular, 1.318 sorteos Core y 13.870 locales cumplen `bonus_pool_b>0 AND bonus_pool_b<>bonus_max_val-bonus_min_val+1`. Sustituir el intervalo único por una definición por componente. La última consulta identifica seis diferencias de evento o edición entre premios y juego, en `ca_lotto_649`, `cz_sportka`, `ie_lotto`, `in_kerala_state_lottery`, `lt_keno` y `mt_lotto`. Irlanda aún tiene 10.737.573 frente al nuevo 8.145.060. Vincular cada apuesta y tabla de pagos a su régimen efectivo.

**Otros calendarios.** En Ghana siguen 304/3.303 fechas discrepantes aplicando la consulta Opus M14 de lunes a sábado para `gh_monday_special`, `gh_lucky_tuesday`, `gh_midweek`, `gh_fortune_thursday`, `gh_friday_bonanza` y `gh_national_weekly`. Corroborar fechas, posibles aplazamientos y etiquetas. Ambos productos tienen 4.833 registros con `extra_label LIKE '%date_derived%'`. Mantener la precisión de origen en las asignaciones de régimen y en las pruebas temporales.

### R15 · MAJOR · Identificadores compartidos incompletos y riesgo de solapamiento

En `pipeline/transform/remediation.py:1050–1110` se construyen claves por fecha sin sesión. Para África occidental solo se marca la copia. La consulta siguiente devuelve **1.385 grupos Core y los 1.385 sin primario etiquetado**. En local son 15.383 grupos, 1.398 sin primario y 169 con varios. Con la fecha y las bolas principales, las 1.385 copias de Costa de Marfil sí encuentran un sorteo primario de Ghana y una admite dos candidatos. La exclusión estadística de las copias funciona. Falta un enlace inequívoco para auditar el evento.

```sql
WITH g AS (
 SELECT shared_draw_group_id,countif(is_primary_record) n
 FROM draws WHERE shared_draw_group_id<>'' GROUP BY 1)
SELECT count(*),countif(n=0),countif(n>1) FROM g;

WITH t AS (
 SELECT *,lag(draw_date::DATE) OVER w prev,lag(source_id) OVER w src
 FROM draws JOIN games USING(game_id)
 WHERE mechanic_family<>'digits_draw' AND len(try_cast(main_numbers AS INT[]))>=5
 WINDOW w AS (PARTITION BY game_id,main_numbers,bonus_numbers ORDER BY draw_date,draw_id))
SELECT count(*),count(DISTINCT game_id),countif(src<>source_id)
FROM t WHERE draw_date::DATE-prev BETWEEN 1 AND 2;
```

La segunda consulta da 20 repeticiones en seis juegos Core, ninguna entre fuentes, y 87 en 19 juegos locales, una entre fuentes. Hay 26 de Maryland Bonus Match 5 en local. En `us_co_cash_5` los días 25 y 26 de diciembre de 2001 comparten [5,8,13,19,25] entre `w3a_co_cash5` y `w5_co_cash5_official`. Solo el segundo llega al Core. Investigar festivos y cierres de archivo antes de deduplicar. No proyecto la certeza de R05 a estos indicios. Generar una clave estable por evento y sesión y exigir un único primario activo o motivo de excepción verificable.

### R16 · MAJOR · La segmentación y la calibración declaradas no se cumplen en todas las pruebas

`docs/DATACARD.md:49–51` y `research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md:7–17` anuncian segmentación estricta. `pipeline/analysis/run_statistics.py:405–414,519–525` agrupa las terminaciones por juego. En Core se fusiona un sorteo tailandés de 2011 con 47 de 2025–26 y se publica `th_glo_lottery_all_terminaciones`. Local agrega 764 de Tailandia, 119 de El Niño y 215 de Navidad entre regímenes en cada juego. Aunque el último dígito pueda tener el mismo soporte, no consta una justificación del agrupamiento ni una prueba por régimen. Documentar el nulo por periodo, calcular por régimen y dejar las combinaciones justificadas como sensibilidad separada.

```sql
SELECT game_id,regime_id,min(draw_date),max(draw_date),count(*)
FROM draws JOIN games USING(game_id)
WHERE is_primary_record AND mechanic_family='passive_raffle_ticket'
GROUP BY 1,2 ORDER BY 1,2;
SELECT countif(min_expected_cell_count<5),
       countif(bonus_n_draws>0 AND bonus_n_draws*bonus_pick_m/bonus_pool_b<5)
FROM draw_statistics;
```

La segunda consulta da 4 y 1 en Core, 38 y 6 en local. La corrección de covarianza no hace exacta la cola asintótica de χ². `ru_russian_lotto_r01` explicita 178 exclusiones y conserva 161 resultados condicionados a longitud 86 sin justificar el proceso de parada. Ver `pipeline/analysis/run_statistics.py:113–170,266–325`. Usar el diseño de cada juego, declarar el criterio de inclusión y comprobar calibración en muestras pequeñas. Publicar incertidumbre y multiplicidad de ventanas exploratorias aparte del BH de las cuatro familias. Las fechas inferidas de Malta y Paraguay también impiden certificar que la separación temporal sea exacta en toda la colección.


### R17 · MAJOR · Informes generados con constantes, denominadores cruzados y conclusiones sin respaldo

No se cumple el objetivo de cero cifras empíricas escritas a mano. P09 detalla además el desajuste de fechas de SSQ. Comparé el contenido de los informes y los generadores de la copia distribuida y de la raíz. El código puede reproducir un número literal aunque cambie la muestra.

|Localización reproducible|Resultado de contraste y corrección|
|---|---|
|`pipeline/analysis/run_wave3_studies.py:627,631,663,787–792`|15,50%, los tres importes CAIXA, 2,01% y varias ventanas forenses están escritos literalmente. Algunos son correctos hoy. Usar cálculos y registros de referencia trazables, con pruebas que fallen si cambia el denominador.|
|`research/WAVE4_GRAND_FINALE_SYNTHESIS.md:113–115` y `pipeline/analysis/run_wave4_studies.py:251–291`|Se llaman monopolios estatales emparejados a 25 mercados de ventas brutas. Hay siete corporaciones estatales, seis concesiones únicas, cinco monopolios subnacionales, cuatro agencias y tres mercados de licencias múltiples. No hay emparejamiento uno a uno por país y año. Etiquetar la comparación descriptiva y presentar sensibilidad por ámbito y propietario.|
|Mismo informe, líneas 140, 210–212|La cifra de 224 soberanos/territorios incluye un agregado. Hay 223, más JG e INTL. «78 de 35» mezcla el registro mundial de hardware con el subconjunto de sorteos. La intersección por código es 27 de 35, y por juego con prueba 26 códigos, 135 juegos, 220 pruebas. El texto sigue dejando pendiente el archivo chino que ya existe localmente.|
|`README.md:7,13,24,27,30–31,48–53`|Las afirmaciones de cero fantasmas, ganadores verificados, anonimización, 92 repartos exactos y récords conciliados exceden la evidencia. Los 72 registros de premios sin reclamar cubren 22 códigos, 14 solo entre billetes individuales. La descripción de Navidad y las ruedas desde 1871 corresponde al producto local. En Core no está Navidad e Italia comienza en 1939.|
|`research/NOVEL_EMPIRICAL_STUDIES.md:66–69`|493 regímenes con fecha en 282 juegos Core y 494 en 283 locales. Los 104 juegos con cambios tienen **315** regímenes en ambas bases. Separar los dos denominadores.|
|`research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md:47,109–119,125–131,162–177`|La ventana digital de 5.412 filas usa el nombre con «Digital». Añadir los dos turnos `Special Weekend` da 6.242. El texto alterna cinco y siete turnos. Las 7.511 filas de control se obtienen restando 1.602 de 9.113, mientras la marca de duplicación en la base actual señala 1.385 copias de Costa de Marfil. Publicar las claves y filtros de ambos controles. Ni una intersección media ni un histograma identifican independencia, dispositivo o mecanismo causal.|
|`research/WAVE4_NEW_ANOMALIES_FORENSICS.md:20–30,133–147,173,182,186–208`|La concordancia de archivos no elimina errores comunes ni acredita independencia de procedencia o causa de la pauta. En Ucrania, posiciones 2–20 juntas dan p=0,000108. Evitar caracterizarlas como uniformes. La reserva sobre el cambio de Québec es adecuada. Etiquetar hipótesis y conservar el inventario de las versiones históricas.|
|`research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md:20–25,33–46`|El recuento 612.146 / 166 / 47 está identificado como Wave 2. Falta un corte congelado reproducible para comprobarlo. No usarlo para comparar el Core ni atribuir primacía mundial. Las búsquedas descritas no permiten demostrar la inexistencia de cualquier precedente.|

```sql
SELECT count(DISTINCT h.iso2),count(DISTINCT h.game_id),count(*),sum(n_draws)
FROM draw_statistics JOIN draw_hardware_and_rng h USING(game_id);
SELECT state_monopoly_model,count(*) FROM v_country_economics
WHERE weighted_rtp_pct IS NOT NULL AND prizes_coverage_pct>=80
  AND accounting_basis='GROSS_SALES' GROUP BY 1;
SELECT count(DISTINCT iso2),
       count(DISTINCT iso2) FILTER (record_type<>'annual_unclaimed_aggregate')
FROM unclaimed_prizes_and_payout_rules;
SELECT json_extract_string(extra_label,'$.draw_name') AS turno,count(*)
FROM draws WHERE game_id='ci_loto_bonheur_5_90' AND draw_year>=2023
GROUP BY 1 ORDER BY 2 DESC;
```

Usar plantillas con denominador, universo y fecha explícitos. Verificar cada cifra de portada contra una consulta y obligar a que las instantáneas no regenerables se identifiquen por versión y respaldo. Separar las afirmaciones de la colección local de la evidencia efectivamente depositada.

### R18 · MAJOR · El validador acepta errores materiales y el Core no reproduce la selección legal

`pipeline/validate.py:166–214,260–295` comprueba extremos principales, algunas colisiones y casos concretos. En una copia desechable del DuckDB extraído comprobé una diferencia de una fila frente al original. Cambiar solo el bonus de Lotto America a 99, cuando `bonus_max_val=10`, dejó el resultado en **código 0, cero errores y cero valores fuera de rango**. El original contiene el 9 y pasa el barrido independiente de límites. Esta prueba negativa es exclusiva de la copia temporal y no describe un 99 real en el depósito.

```sh
# Desde una copia de trabajo aislada en el directorio temporal
cp data/db/lottery_atlas.duckdb ../mut.duckdb
"$P" -c "import duckdb; c=duckdb.connect('../mut.duckdb'); c.execute(\"UPDATE draws SET bonus_numbers='[99]' WHERE draw_id='us_lotto_america_2026-03-24_1'\"); c.close()"
PYTHONPATH=. "$P" pipeline/validate.py --db ../mut.duckdb --mode zenodo_core --skip-raw-check --no-report
```

El filtro comprueba URL de la fuente final, no aportantes, cofuentes ni staging. Solo coteja ciertas tasas antiguas de TW, VE y AF, y para AF usa 63,363506 en lugar de la observada 66,938277. El bloque de sitios no enumera `za.national-lottery.com`, `lottery.net` ni el usuario `husseinelsaadii`. Los guardas para Georgia y Sudáfrica no comprueban otros calendarios.

El paquete usa un Parquet ya filtrado. En `pipeline/transform/remediation.py:1340–1350` las fuentes que ya no tienen sorteos se reclasifican como referencias. De 472 fuentes excluidas, 36 quedan con `zenodo_core_included=true` y `pointer_only_reference`, asociadas a 68.989 exclusiones. Esto no significa que se hayan publicado esas 68.989 filas. El indicador resulta ambiguo para un consumidor. Difieren 472 filas del manifiesto entre bases. La cuenta histórica de exclusiones sí concuerda con la diferencia de conjuntos. `pipeline/transform/build_database.py:1274–1279` no vuelve a escribir ese CSV desde el staging Core. También se pierde la fecha de `sk_loto_5_35_r01` al inferirla de la presencia de sorteos en `pipeline/transform/remediation.py:753–760`. En local hay 2.446 y el primero es de 1995-01-01. En Core falta la fecha pese a que la nota mantiene 1995.

```sql
SELECT zenodo_core_included,zenodo_core_disposition,count(*),sum(n_draws_excluded)
FROM 'data/curated/zenodo_core_excluded_draw_sources.csv'
JOIN sources_manifest USING(source_id) GROUP BY 1,2;
```

**Corrección** · Comprobar parseo, tamaño, límites de cada tambor, unicidad según diseño, pertenencia temporal, primarios, calendarios y procedencia por campo. Añadir casos negativos a CI. Mantener el manifiesto de decisiones y las fechas como entradas versionadas independientes de la presencia de filas. Separar inclusión de metadatos de permiso de distribución de resultados.

## 4. Hallazgos menores

### R19 · MINOR · Paridad de formatos incompleta y redondeo no determinista

`pipeline/analysis/run_statistics.py:551–577` escribe `terminaciones_statistics.csv` y su tabla DuckDB, sin `terminaciones_statistics.parquet` en ninguno de los dos árboles. Faltan 110 filas en ese formato en Core y 230 en local. El resto de formatos disponibles se contrastan en P03. La consulta de `v_country_economics` en paralelo produce diferencias variables de pocos bits respecto al CSV y al rebuild, hasta 0,00000382 USD en los cotejos. En una reconstrucción la diferencia máxima de `conscious_selection_by_sphere.csv` fue 7,78 × 10⁻¹⁵. Publicar el Parquet restante y usar literales decimales, orden o tolerancias documentadas. Distinguir equivalencia numérica y reproducción byte a byte.

```python
for p in (core/"data/curated").glob("*.parquet"):
    print(p.stem)
print((core/"data/curated/terminaciones_statistics.parquet").exists())
```

### R20 · MINOR · Contrato y tipos descritos de manera imprecisa

`docs/DATA_SCHEMA.md:3,193–203,220–228,282` separa staging y curado, pero cifra en 51 las columnas de `draw_statistics`. Son 57. En el contrato de `main_numbers` se exige orden ascendente y 723.992 filas Core no lo presentan, 479.116 de W5 estadounidense. Los juegos de dígitos requieren conservar posición y ceros iniciales. Corregir el contrato, no ordenar esos valores. `jackpot_local` aún mezcla importe anunciado y pagado. Faltan unidad y base explícitas. El enum de licencias de la línea 221 requiere incorporar categorías curadas como `open_cc_by_sa` si se aplica a la entrega. Sustituir la referencia al «suelo» anual en la línea 282 por la definición de R11.

```sql
SELECT count(*) FROM information_schema.columns WHERE table_name='draw_statistics';
SELECT count(*),countif(s.agent_slug LIKE '%w5_us%') FROM draws d
JOIN sources_manifest s USING(source_id)
WHERE main_numbers<>'' AND main_numbers::INT[]<>list_sort(main_numbers::INT[]);
```

### R21 · MINOR · Falta distinguir instantáneas de entrada y transformaciones ejecutadas

`data/curated/remediation_log.json:27–65` describe operaciones sobre las fuentes locales, entre ellas 15.785 secundarios. Al reconstruir desde el tar los bloques `remediated_draws`, `remediated_games_and_regimes` y `zenodo_core_filter` cambian. Las estadísticas de registros del manifiesto tampoco pueden interpretarse como filas finalmente publicadas. Para 14 de 324 fuentes activas difieren. Documentar el punto de medición, preservar el log original como evidencia de creación y guardar por separado los diagnósticos de reproducción.

```sql
SELECT count(*) FROM sources_manifest
JOIN (SELECT source_id,count(*) AS n FROM draws GROUP BY 1) USING(source_id)
WHERE n<>record_count;
```


## 5. Diez verificaciones positivas y su alcance

### P01 · VERIFIED PASS · Identidad y aislamiento del archivo

Desde la raíz, `(cd release && shasum -a 256 -c lottery-atlas-zenodo-core-v1.0.0.tar.gz.sha256)` dio OK. Inspeccioné los miembros con `tarfile` antes de trabajar en la extracción. Hay **412 archivos regulares** únicos, sin rutas ascendentes, enlaces simbólicos, enlaces duros ni miembros especiales. Los SHA-256 de los 412 contenidos coinciden entre el tar, la extracción y el árbol de entrega. `shasum -a 256 -c CHECKSUMS.sha256` validó 411/411 archivos, excluido el propio listado. No hay rutas `data/raw/`, archivos internos `AUDIT_*.md` ni archivos completos con digest de un bruto. Es un control de archivos. R01–R03 muestran por qué también hay que verificar valores derivados.

### P02 · VERIFIED PASS · Identidad relacional e integridad local

Entorno de las consultas y recálculos independientes, `.venv/bin/python` 3.12.14, DuckDB 2.0.1, pandas 3.1.2, SciPy 1.18.1, statsmodels 0.15.0 y PyArrow 27.0.0. Abrí los originales con `read_only=True`. Para ambas bases, **24/24 PK sin nulos, blancos ni repeticiones, 42/42 FK sin huérfanos**. Incluye cronología, PPP y Premium Bonds, sin excepciones nominales. Se excluyeron únicamente las referencias opcionales vacías. Verifiqué además `(game_id,regime_id)` conjuntamente, fechas, año y extremos de ambos componentes. Cero asignaciones desconocidas, intervalos superpuestos, fechas posteriores al corte, arrays no vacíos ilegibles, bolas fuera de rango o solapamientos declarados de tambor común. Las restricciones se evalúan externamente, no hay constraints físicos en DuckDB.

En `local_full` verifiqué con lectura completa **1.939 rutas registradas, 1.939 archivos, 2.760.627.715 bytes**, sin faltantes ni sobrantes, 1.939 tamaños y SHA-256 coincidentes. Cero conflictos de nivel para el mismo hash. Este test se puede repetir desde la raíz local, con `core` apuntando a la extracción.

```python
import sys, hashlib, duckdb
from pathlib import Path
sys.path.insert(0,str(core))
from pipeline.validate import PK_SPECS, FK_SPECS
assert (len(PK_SPECS),len(FK_SPECS))==(24,42)
for base in [core,Path.cwd()]:
    c=duckdb.connect(str(base/"data/db/lottery_atlas.duckdb"),read_only=True)
    for t,keys in PK_SPECS:
        bad=" OR ".join(f"nullif(trim({k}::varchar),'') IS NULL" for k in keys)
        k=",".join(keys)
        assert c.execute(f"SELECT count(*)>0 AND count(*)=count(DISTINCT ({k})) "
                         f"AND countif({bad})=0 FROM {t}").fetchone()[0],t
    for t,x,u,y in FK_SPECS:
        assert not c.execute(f"SELECT 1 FROM {t} a ANTI JOIN {u} b "
                             f"ON a.{x}=b.{y} WHERE trim(a.{x})<>'' LIMIT 1").fetchall(),(t,x)
files={str(p):p for p in Path("data/raw").rglob("*") if p.is_file()}
manifest=c.execute("SELECT local_path,file_bytes,sha256 FROM sources_manifest").fetchall()
assert len(files)==len(manifest)==1939 and set(files)=={r[0] for r in manifest}
for path,n,sha in manifest:
    assert files[path].stat().st_size==n
    with files[path].open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==sha
```

### P03 · VERIFIED PASS · Reconstrucción de tablas desde staging con el entorno disponible

En una copia aislada, `--staged-dir` dirigido a un directorio vacío produjo **salida 1** antes de modificar los 46 CSV y CSV comprimidos contrastados con sus hashes. Para el segundo rebuild utilicé otra raíz temporal con el código y los inputs extraídos, sin DuckDB, sin `data/raw` y sin resultados curados anteriores. Pasaron los cinco programas analíticos y `validate.py --mode zenodo_core --skip-raw-check` con **salida 0**. Los cuatro informes generados y el informe de integridad coincidieron byte por byte en esa ejecución. También contrasté los cuatro informes regenerados de la base completa con los de investigación. Una comparación lógica de los dos builds Core con la entrega da **27/27 tablas iguales**. Las vistas reproducen los resultados dentro del redondeo de R19.

```sh
# P absoluto al intérprete indicado y E a la extracción. D es una carpeta temporal vacía.
mkdir -p "$D/data" "$D/research" "$D/empty"
cp -R "$E/pipeline" "$D/"
cp -R "$E/data/staged" "$D/data/"
cd "$D"
export PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1
"$P" pipeline/transform/build_database.py --staged-dir "$D/empty" --mode zenodo_core --out-dir .
# Se espera 1 en la línea anterior. A continuación se usa el staging real.
"$P" pipeline/transform/build_database.py --mode zenodo_core --out-dir .
for script in run_statistics run_novel_studies generate_findings_report run_wave3_studies run_wave4_studies
do
  "$P" "pipeline/analysis/$script.py" || exit 1
done
"$P" pipeline/validate.py --mode zenodo_core --skip-raw-check
```

Comprobé cabeceras, columnas, cardinalidad y multiconjuntos mediante `EXCEPT ALL` bidireccional, y `FULL JOIN` por `draw_id` único con `IS DISTINCT FROM` campo a campo para sorteos. CSV tipado por `DESCRIBE`, sin inferir `NA` ni convertir dígitos en enteros, normalizando NULL y vacío solo en texto de CSV. En ambas raíces coinciden las 24 tablas canónicas y las derivadas disponibles en cada formato. En Core, **1.778.101 filas y 20 campos** en DuckDB, `data/curated/draws.parquet` y `draws.csv.gz`, y **las mismas filas y 16 campos de entrada** en `data/staged/zenodo_core_draws/draws.parquet`. Los cuatro campos derivados se vuelven a crear. Comprobé los CSV de las vistas publicadas. El alcance es reproducción analítica desde staging con el entorno indicado. R06, R18, R19 y R21 delimitan lo que queda fuera de este pase.

### P04 · VERIFIED PASS · Lista directa de fuentes y archivos auxiliares

En los cuatro soportes, todos los `source_id` y las filas por ID coinciden. Al unir cada ID con `sources_manifest`, **324 IDs, 324 URL, 60 hosts, 73 textos de condiciones** y tres niveles activos, sin URL malformadas o metadatos de licencia vacíos. Los 218 IDs directos anteriores a W5 US están en el fichero de dictámenes individuales y los otros 106 se detallan en R04.

|Nivel directo|IDs|Sorteos|
|---|---:|---:|
|`open_public_domain`|15|127.720|
|`open_cc`|65|215.738|
|`public_facts_only`|244|1.434.643|

Cero coincidencias **como fuente directa** buscando sin distinguir mayúsculas en ID, URL y términos por LotteryCorner, Magayo, LotteryExtreme, Lottolyzer, LotteryGuru, lottery.co.uk, irishlottery.com, za.national-lottery.com, lottery.net, resultadosloteriascol.com, loteriadela1.com, loteriascaixa-api.herokuapp.com, husseinelsaadii, 17500.cn, silop.it, pilio.idv.tw, es.wikipedia.org o GPL-3.0. No detecté un octavo repositorio GitHub. Este resultado no permite declarar licencia de datos para los siete de R02. La diferencia entre local y Core por `draw_id` coincide con los **472 IDs y 1.271.040 exclusiones** del CSV, cero diferencias por ID. Todos los ID de sorteos Core existen en local con la misma fuente, bolas principales, ganadores y régimen.

```sql
SELECT d.source_id,split_part(m.url,'/',3) AS host,m.url,m.license_or_terms,
       m.zenodo_tier,m.zenodo_core_disposition,count(*) AS registros
FROM draws d JOIN sources_manifest m USING(source_id)
GROUP BY ALL ORDER BY host,d.source_id;
```

- **Polonia.** Siete IDs, 40.823 sorteos. `data/raw/agent_w5_rights_and_official_supplements/pl_mbnet_bazy_losowan_cc0.html` y `pl_mbnet_regulamin.html`. La [página de descarga de MBNet](https://www.mbnet.com.pl/bazy-losowan) identifica expresamente CC0 sobre los datos.
- **Hugging Face.** Contrasté `cardData.license` de los 12 datasets de `docs/THIRD_PARTY_NOTICES.md:27–38`. Todos indican `cc-by-4.0`. Entre los proveedores directos hay 54 IDs y 188.003 sorteos, en 11 datasets. `huayreview/thai-lottery-results` aporta 48, `lottizen/canada-lottery-draw-history` 169.652 y `lottotayo/pcso-lotto-results` 1.056. En `lottopredictions`, El Gordo de la Primitiva 636, EuroDreams 327, Eurojackpot 0 directos, EuroMillions 1.068, La Primitiva 1.318, Lotto Poland 2.448, Mega Millions 2.567, Mini Lotto 7.411 y Powerball 1.472. Hay aportes indirectos, incluidos los descritos en R01 y R02.
- **Ficheros W5.** Revisé 31/31, 7.457.183 bytes de `data/raw/agent_w5_rights_and_official_supplements/`. Siete de taxonomía y divisas, dos de MBNet, una tabla DLT y las 21 entradas de `pipeline/collectors/agent_w5_rights_and_official_supplements/04_archive_forensic_evidence.py`. Comprobé parseo de JSON y XML, títulos y cuerpo HTML, los dos PDF portugueses de dos y cuatro páginas y el CRC del ZIP FDJ. Los cuatro antiguos IDs con 404 ya no figuran. En el script, líneas 228–282, la página 4D reemplaza uno, TOTO reemplaza dos y LLDJ otro, con páginas adicionales de reglas y premios. Los archivos `sg_singaporepools_{4d,toto}_microsite.html` y `lb_lldj_loto_{about,how_to_play,prizes}.html` son contenido válido. Una búsqueda de títulos de error conocidos en todo el HTML local no halló coincidencias.

### P05 · VERIFIED PASS · Barrido de Wave 5 estadounidense y correcciones anteriores de ganadores

Mismo núcleo W5 US en ambos motores, del 22-05-1975 al 22-12-2026. **756.411 primarios, 80 juegos, 97 regímenes, 106 archivos, 24 hosts y 99.879 registros anteriores a 2000**. Son filas atribuidas al lote y no un incremento neto de 756.411 frente a la edición anterior. Para los mismos 80 juegos, local añade **151.880** observaciones de otras fuentes en 40 juegos. Volví a calcular los controles con y sin esa historia.

|Control|W5 US en Core|Los 80 juegos en local|
|---|---:|---:|
|Filas|756.411|908.291|
|Duplicados por juego, fecha y sesión JSON|0|0|
|Longitud principal errónea / extremos inválidos / fuera de intervalo|0 / 0 / 0|0 / 0 / 0|
|Diferencias de longitud del bonus|0|2 anteriores en Rhode Island|
|Boletos de dígitos / cero inicial|561.214 / 56.242|683.126 / 68.312|
|Posiciones examinadas / máximo valor absoluto de z para ceros|144 / 2,57|144 / 3,02|
|Pares de fuentes distintas a un día, misma combinación|7|379|

Se conservaron los ceros en los boletos de longitud 2–5 presentes. La concatenación de los dígitos coincide con `ticket_number_str`. Para cada posición usé `(ceros−0,1n)/√(0,09n)`. Analicé por régimen y tambor las secuencias crecientes de mínimos y máximos acumulados desde ambos extremos. Para un rango de d valores ausentes en m sorteos y k extracciones entre N valores, el diagnóstico de ventana fija es `[C(N−d,k)/C(N,k)]^m` o `[(N−d)/N]^(km)` con reemplazo. El máximo de −log10 fue 4,39, falta de cero en los primeros 24 Play 4 de Delaware. No es un valor p ajustado a las múltiples búsquedas ni prueba una transición de reglas. En los 80 juegos no encontré otra ruptura de soporte concluyente. Los 97 regímenes W5 tienen estadísticas.

Los siete pares del Core son Connecticut Play 3, con archivos de sesiones distintas. En local son 309 entre fuentes antiguas, 7 entre W5, 29 de W5 a otra fuente y 34 en sentido inverso. Solo el par de Colorado de R15 es matricial de cinco o más bolas entre fuentes. R05 procede de una sola fuente. Revisé también días de semana infrecuentes. Las diez fechas raras de Pick 6 de Nueva Jersey incluyen varias Navidades y dos excepciones fuera de diciembre. Requieren confirmación por el operador. Los resultados iguales entre sesiones distintas de juegos de soporte pequeño no son automáticamente duplicados.

**Ganadores W5.** 49.070 registros informados en 12 juegos y 18 regímenes, 36.979 ceros y 12.091 positivos. Examiné las rachas por régimen y año, con los faltantes como interrupciones. En 16 de 199 combinaciones juego-año con información no figura un solo cero. En Oregon Megabucks r02 hay hasta 102 consecutivos en 655 registros y en NJ Pick 6 r05 hay 86 en 849. En el tramo de este último desde 09-03-2015 hay 714 ceros en 739, frente a los 110 positivos anteriores de r05 sin ceros informados. La tasa depende del periodo de notificación. R08 impide usar la racha conjunta como evidencia concluyente de ceros falsos.

```sql
WITH t AS (SELECT d.*,s.agent_slug LIKE '%w5_us%' AS w
           FROM draws d JOIN sources_manifest s USING(source_id)),
g AS (SELECT * FROM t WHERE game_id IN (SELECT game_id FROM t WHERE w))
SELECT a.w,b.w,count(*) FROM g a JOIN g b
  ON a.game_id=b.game_id AND a.draw_date::DATE+1=b.draw_date::DATE
  AND a.main_numbers=b.main_numbers AND a.bonus_numbers=b.bonus_numbers
  AND a.source_id<>b.source_id GROUP BY 1,2;
```

**Remediaciones contrastadas.** En las once ventanas de `pipeline/transform/remediation.py:248–261` quedan cero valores informados entre 5.248 filas Core y 11.657 locales. El estado concuerda con el valor en todos los registros. En Veikkaus, 1.017/1.017 combinaciones de cinco más dos coinciden con el recuento de primera división y 172 son positivas. Para Dupla Sena local, 3.047/3.047 segundas extracciones coinciden con la segunda categoría identificada por la descripción «6 acertos» en el JSON de CAIXA. Entre los 1.031 resultados turcos hasta 2016, los 278 ceros corresponden a `Devir` y no queda ningún positivo numérico sin recuento acreditado. El ZIP de FDJ contiene 718 filas y da cero ganadores europeos el 11-10-2024. El récord erróneo de 200 millones ya no existe.

### P06 · VERIFIED PASS · Segmentaciones ejecutadas y cuatro familias BH

Verifiqué los 15 cortes de `pipeline/transform/remediation.py:580–752` y sus 16 filas nuevas en el catálogo, con máximos y conteos sobre los resultados locales. En Core los regímenes nuevos examinados no tienen sorteos de esos lotes y el contraste de resultados corresponde a local. Las fechas siguientes son las codificadas, con las reservas indicadas.

|Juego o grupo|Corte y prueba local|
|---|---|
|Sudáfrica Lotto y Plus 1 y 2|01-06-2026, 58 filas por juego pasan a 6/52. Máximo principal 52 en los tres.|
|Sudáfrica Powerball y Plus|01-06-2026, 58 por juego con 5/50 y bonus 1/16, máximo de bonus 16.|
|Irlanda y Arizona|05-09-2026, 47 filas de 6/45. 15-06-2026, 82 de 6/40.|
|Bélgica|273 de 6/40 y 2.422 de 6/42 desde 30-04-1983. La presencia de 41 contradice la fecha retrospectiva posterior.|
|Portugal|143 de 6/45, 124 de 6/47 desde 02-01-1988 y 1.088 de 6/49 desde 19-05-1990.|
|Nebraska e Illinois|204 de 5/35 y 7.135 de 5/38 desde 24-09-2001. 129 de 6/48 y 3.129 de 6/52 desde 14-04-1999.|
|Malta|43 de 5/45 y 100 de 5/49 desde 11-07-2025. El propio registro indica confirmación pendiente.|
|Paraguay Mega Pozo, Chance y Revancha|Cada juego tiene 10 de 6/40 y 21 de 6/36 desde 11-10-2026. Los máximos son compatibles, falta acreditar el día exacto.|

Ningún régimen conserva `effective_from='1995-01-01'` con primera observación desde 2020. Jamaica tiene 159 resultados con máximo 38 y Uzbekistán 107 con bonus separado de máximo 20. La cuarentena suiza resuelve la otra colisión. Los dos juegos fantasma anteriores dan cero filas bajo los predicados originales. El máximo diario de Georgia Cash 4 antes del 12-02-2017 es dos. La presencia de R05 impide extender ese resultado a todo el histórico.

Recalculé frecuencias, estadísticos principales y de bonus, medias de sumas e intersecciones cronológicas con los primarios. Apliqué la transformación específica antes de cada cálculo, y para Italia excluí la transición entre ruedas. Después apliqué `scipy.stats.false_discovery_control` separadamente a cada familia no nula. Ceros desacuerdos de decisión. Diferencia máxima de q de 2,23 × 10⁻¹⁶ o menor.

|Familia|Core, ensayos / nominales / BH|Local, ensayos / nominales / BH|
|---|---:|---:|
|Principal|360 / 24 / 5|755 / 65 / 13|
|Bonus|56 / 3 / 0|113 / 5 / 0|
|Suma|349 / 28 / 2|732 / 72 / 3|
|Retardo 1|260 / 5 / 0|577 / 29 / 0|

Los dos rechazos de suma en Core son Finlandia r03 e Italia r01. Local añade DLT. Los cinco principales Core son Ontario Daily Keno, LONACI, Québec Banco, Super 66 y Spiel 77. Los tests cubren 1.775.022 de 1.776.716 primarios Core en 264 juegos y 3.031.147 de 3.033.356 locales en 553 juegos. Las diferencias de 1.694 y 2.209 se deben hacer visibles con su causa por régimen.

- `jp_bingo_5` local, 501/501 con un número por cada bloque de cinco, 32 grados de libertad, desviación de la suma 4, consecutivos esperados 0,28 y varianza del solapamiento 1,28.
- `ca_western_lightning_lotto`, unión de seis bolas sobre 49 en 943 fechas. Solapamiento 0,7473 y z=0,511. Las 426 filas del nuevo formato están etiquetadas, 424 con la mayor bola en la columna de bonus. Western Extra y TAG tienen espacios de 6.000.000 y 600.000 y medias de solapamiento de los sufijos 2,1912 y 1,6901. La Mini da 1,6628.
- `ar_loto_plus_r02` local, cero bonus truncados del origen objetado después del corte. Quedan 150 observaciones de bonus, p=0,15376. El hallazgo anterior desaparece.


### P07 · VERIFIED PASS · Bases contables, captura fiscal y rentabilidad por categorías

Reconstruí la selección de `v_country_economics` en ambas bases a partir de `operator_financials`, confrontándola con `pipeline/transform/build_database.py:1128–1221`. Son 1.146 registros de 64 códigos, 1.135 con ventas, 728 con premios y 789 con aportaciones a buenas causas. La vista contiene 224 filas. Al depurar agregados y aplicar la preferencia por observaciones cercanas con premios, hay 51 jurisdicciones con ventas brutas y 13 con ingreso bruto del juego (GGR), con dos presentes en ambos conjuntos. En la vista se eligen 51 de ventas brutas y 11 de GGR, 62 en total. Cero desviaciones al sumar las buenas causas por separado en cada base. Solo 25 tienen RTP ponderado observado con cobertura ≥80%, sin casos en el tramo del 80% a menos del 100%. Las imputaciones nominales quedan separadas. Compruebo 57,266% en Canadá para los operadores cubiertos (OLG y WCLC), 67,033% en EE. UU. y 42,106% en Brasil. R13 limita la interpretación de la comparabilidad entre países.

**Brasil.** `data/raw/agent_w3_game_profitability/br_caixa_df_2024.pdf`, p. 21, frente a `data/curated/operator_financials.csv:40` y `state_fiscal_capture.csv:10`. En millones de BRL, ventas sin LOTEX 25.908,891, premios netos 8.849,718 e IRRF 2.059,566. Premios brutos 10.909,284, RTP bruto 42,10633%. Destinos sociales 10.043,754 más IRRF dan 12.103,320 y 46,71493% sobre ventas. `br_caixa_sorte_numeros.pdf`, p. 8, da 2.148,668 en un perímetro diferente. No sumé ambos importes ni resté dos veces la retención.

**EE. UU.** Abrí `data/raw/agent_w3_state_fiscal_capture/census_GS00STATEFIN02_lottery.zip` y sumé `GS00STATEFIN02.dat` con año 2024 y `GEOTYPE<>1`. Z51–Z54 suman 104.680.929, 70.170.462, 4.853.080 y 29.657.386 miles de USD. En `census_FY2024_STC_Detailed_Table.xlsx`, fila 6, T00 para 50 estados excluye DC. Se reproduce la columna C de 1.472.039.413 al excluir 10.405.794 de DC. Al quitar además AL, AK, HI, NV y UT quedan 1.414.144.648 miles en 45 estados. El mismo numerador da 2,014714% y 2,097196% respectivamente. El 0,9408% nacional almacenado usa una tercera base de 3.152.474,6 millones USD, derivada del Banco Mundial. La nota fiscal la llama central o federal y el informe Wave 3, línea 9, la llama federal más estatal. Conciliar esas etiquetas antes de usarla como medida agregada. La suma de las 45 transferencias coincide con el total estadounidense y se cuenta una sola vez.

Los 82 registros nacionales de 2022–26, 51 puros, 20 mixtos y 11 GGR según sus etiquetas, suman 104.399.186.751,27 USD de captura. Entre las 45 filas estatales de EE. UU., 23 tienen educación como destino principal. Son ejercicios distintos. Repliqué `research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md:9,109–122` al excluir carteras y subcomponentes anidados. Ventas y beneficio directo, en miles de millones de USD, dan 83,2801 y 30,123 para sorteos, 88,4094 y 15,9964 para instantáneas y 104,9591 y 13,2651 para apuestas deportivas. La mediana del margen de dígitos diarios es 39,68%.

```sql
SELECT scope_flag,count(*),sum(total_state_capture_usd)
FROM state_fiscal_capture WHERE jurisdiction_level='national' GROUP BY 1;
SELECT product_category,count(*),sum(annual_sales_usd)/1e9,
       sum(net_state_profit_usd)/1e9,median(net_state_profit_margin_pct)
FROM game_profitability_economics
WHERE product_category<>'portfolio_aggregate' AND NOT is_nested_subcomponent
GROUP BY 1;
```

### P08 · VERIFIED PASS · Reestimaciones económicas y estadísticas en ambos productos

**Estudios 1–4.** Ver `research/NOVEL_EMPIRICAL_STUDIES.md:7–172`. La clasificación de los 92 Gini y las limitaciones de comparabilidad se detallan en R10. Reproduje la regresión del Estudio 3 con ceros, apalancamiento completo y agrupación por juego donde hay más de un grupo. R01, R08 y R09 impiden certificar la muestra o una interpretación del comportamiento individual.

- Para el Estudio 2 obtuve 493 regímenes matriciales fechados en 282 juegos Core y 494 en 283 locales, excluidos los híbridos como `no_extra`. Los **104** juegos con cambios usan **315** regímenes en ambos productos. Empeoran las probabilidades en 75, mejoran en 14 y no cambian en 15. La cohorte fija de 1990 tiene 54 juegos y un denominador mediano de 8.857.250 entonces y 13.983.816 en 2005, 2010 y 2026. La sección transversal de 2026 tiene 274 juegos y mediana 7.059.052. Ni la serie transversal ni la cohorte estiman fatiga del comprador.
- **Reserva de comparabilidad.** `data/curated/jackpot_fatigue_panel.csv:104` presenta Argentina como 0,04×. En `game_rule_regimes.csv:9–10` se pasa de `comb(42,6)*comb(10,2)=236060370` a `comb(46,6)=9366819`. En el régimen nuevo la única bola adicional sirve de multiplicador según la nota. El rótulo `6/46+1/10` no basta para reconstruir esa probabilidad. Identificar para cada régimen el premio y el papel de cada bola, o separar las redefiniciones del premio en el resumen de cambios. La cifra se reproduce bajo la convención del catálogo.
- Para el Estudio 4 tomé solo premios observados y alcance puro. Para Pearson, el RTP bruto da r = −0,48660, p = 0,06586 (15 países). Sin Brasil da −0,31136 y 0,27854 (14). El escenario de gravamen máximo da −0,57443 y 0,02511, o −0,36205 y 0,20335 sin Brasil. Los pares ρ y p de Spearman son −0,26786 y 0,33444, −0,09890 y 0,73659, −0,54643 y 0,03507, −0,44176 y 0,11378 en el mismo orden. El resultado depende del país y del escenario. Es una asociación ecológica.

**Macroeconomía.** Reestimé `research/WAVE4_GRAND_FINALE_SYNTHESIS.md:9–21` desde 594 filas y 44 economías. Definí el crecimiento real como `100*(crecimiento_nominal−IPC)/(100+IPC)` y usé casos completos de este y PIB. El recorte conserva valores absolutos ≤60. Exigí al menos cuatro observaciones por país tras filtrar. Centré regresores y respuesta por país, estimé por mínimos cuadrados y sumé productos externos de los vectores de puntuación de cada país para la covarianza agrupada, con corrección `G/(G−1) × (N−1)/(N−G−k)` y referencia t de G−1 grados de libertad. Cada celda da coeficiente y p bilateral.

|Modelo|N / G|PIB|2009|2020|2021|
|---|---:|---:|---:|---:|---:|
|Recortado|496 / 31|1,3299 (0,000014)|7,8432 (0,00123)|−1,3022 (0,629)|−2,5768 (0,414)|
|Sin recortar|506 / 31|2,0932 (0,185)|4,3445 (0,393)|0,2930 (0,967)|−8,7232 (0,358)|
|Sin regresor PIB, misma muestra recortada|496 / 31|—|0,9083 (0,732)|−9,7231 (0,00558)|2,6596 (0,433)|
|Puro bruto recortado|273 / 17|1,2530 (0,000778)|7,9364 (0,00273)|2,0643 (0,622)|−1,4700 (0,766)|

Antes de 2020, exigiendo cambios de paro en años contiguos, obtuve 324/24 y coeficientes PIB 0,9175 (p = 0,01990), paro −0,8194 (0,07758). En puro bruto 180/14, 0,8912 (0,05992) y −1,3858 (0,12160). No hay fundamento para presentar el efecto de 2009 como resistente a todas las especificaciones.

En 2020 hay 25 casos, 14 puros y 11 mixtos. Las 17 cuotas digitales conocidas proceden de 2022, 2023 y 2024 (1, 1 y 15). Al umbral del 20%, entre los puros entran BE, CZ, GB, DE, AU y JP frente a IE, **TW**, CN, FR y ES. Italia carece de cuota. Las medianas de crecimiento real son +2,3508% y −7,8666%, U = 20, p bilateral = 0,42857. La medición posterior impide concluir que la digitalización evitó la caída.

**Comparaciones adicionales.**

- Caridad y Estado, Mann–Whitney bilateral, excluyendo consolidados, ahorro vinculado a premios e internacionales. En RTP bruto observado, 8 frente a 25 y medianas 39,36 y 63,5826%, p = 0,00023984. En transferencias, 16 frente a 53 y 33,025 y 15,51%, p = 0,00001932. Frente a captura total, 16 frente a 58 y 33,025 y 22,33425%, p = 0,00166127. Estos contrastes comparten base de medición, sin emparejamiento individual.
- Nueve encuestas de selección automática. Las intersecciones analíticas dan 5 casos Core (r = 0,40451) y 8 locales (r = 0,51814). En participación, 27 cuotas en línea y 26 con PIB PPA, ρ = 0,35656 y p = 0,07378. Ocho índices de Suits de −0,42 a −0,10. Entre los últimos precios de 99 juegos, 179,02 frente a 0,57 minutos equivalen a 314,1×. El primero compra un entero costarricense de diez fracciones. El segundo precio más alto, 168,41, da 295,5×. La comparación depende de la unidad.
- Equipos de sorteo con prueba principal, 220/360 regímenes Core en 135 juegos, 26 jurisdicciones y 1.156.131 sorteos. Local 425/755 en 255 juegos, 74 jurisdicciones y 1.838.743 sorteos. En Core, neumático frente a gravedad (114/54) da p bilateral de Mann–Whitney sobre χ² reducido y Fisher sobre rechazo nominal de 0,71251 y 0,75343. Frente a digital/cuántico (114/37), 0,72764 y 1. Local, 207/105 da 0,58425 y 0,44444, y 207/60 da 0,79111 y 0,63844. Usé el mismo comparador en ambos informes. No identifican causalidad ni certifican el equipo de cada fecha.


### P09 · VERIFIED PASS · Recuentos forenses, archivos y contrastes independientes

Recalculé con sustitución donde procedía y, para k bolas distintas de N, con el estadístico de Pearson multiplicado por `(N−1)/(N−k)` y cola χ² de N−1 grados de libertad. Para los casos ausentes en Core usé la base local. Los contrastes de ventanas elegidas tras inspección son descriptivos. No dan por sí solos evidencia de fraude, causa mecánica ni capacidad predictiva.

**China.** La copia `w5_cn_dlt_500com_07001_13101` tiene **962/962** correspondencias exactas de número, fecha, cinco bolas y dos bonus. Se puede reproducir desde la raíz local con el siguiente código.

```python
import duckdb
from pathlib import Path
from bs4 import BeautifulSoup
p = Path("data/raw/agent_w5_rights_and_official_supplements/cn_dlt_500com_07001_13101.html")
rows = BeautifulSoup(p.read_bytes(), "lxml").select("#tdata tr")
v = [[a.get_text(strip=True) for a in row.select("td")] for row in rows]
w = [(int(t[0]),t[14],sorted(map(int,t[1:6])),sorted(map(int,t[6:8])))
     for t in v if len(t)>=15 and t[0].isdigit()]
with duckdb.connect("data/db/lottery_atlas.duckdb",read_only=True) as db:
    y = db.execute("""SELECT draw_number::int,draw_date,main_numbers::int[],bonus_numbers::int[]
        FROM draws WHERE game_id='cn_dlt' AND draw_number::int BETWEEN 7001 AND 13101""").fetchall()
assert len(w)==len(y)==len({r[0] for r in w})==962 and sorted(w)==sorted(y)
```

DLT hasta el 31-08-2013 da χ² = 283,510, p = 3,91 × 10⁻⁴¹. En las 2.002 fechas posteriores da 35,141 y 0,413865. El tambor trasero en las 962 da p = 0,30893. Las bolas 29–35 acumulan 199, 182, 173, 200, 216, 171 y 201 apariciones. Su suma es 1.342, frente a 962 esperadas, z = 14,5824. Convolucioné 962 veces la masa hipergeométrica (35, 7, 5), con cola desde 1.342 de 3,80669 × 10⁻⁴⁵ para ese bloque y periodo prefijados.

**Corrección adicional de R17.** `research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md:77` local y `pipeline/analysis/generate_findings_report.py:120` atribuyen 1.593 resultados SSQ a la misma ventana. Es la serie **23-02-2003 a 31-12-2013** (p = 0,25592). Entre el 30-05-2007 y el 31-08-2013 hay **961**, p = 0,71457. Solo 2007–2013 por años completos da 1.075, p = 0,66318. Calcular el control para las mismas fechas y publicar sus propios n y p.

```sql
SELECT min(draw_date),max(draw_date),count(*),
       countif(draw_date BETWEEN '2007-05-30' AND '2013-08-31')
FROM draws WHERE game_id='cn_ssq' AND draw_year<=2013;
```

**Wave 3.**

- Lituania `lt_jega` contra el archivo de loterijos.net, 1.252/1.252 claves de 2006–09 con principales y bonus exactos. χ² principal 241,064 y bonus 207,409.
- Letonia `lv_keno`, 2011–16, 6.549 resultados, χ² = 438,329, p = 1,778 × 10⁻⁵⁸. Los cinco grupos de diez y el último de doce números dan 21.773, 20.106, 21.157, 20.332, 21.682 y 25.930. El último grupo requiere otra esperanza.
- LONACI, `json_extract_string(extra_label,'$.draw_name') ILIKE '%digital%'` desde 2023 da 5.412 filas. χ² ganadores 342,799, máquina 223,274 y conjunto 469,966. Hay 5.548 números de dos cifras repetidas entre 54.120. De abril de 2023 a noviembre de 2026 hay 5.057 filas y p conjunto = 2,195 × 10⁻⁵⁷. Ver las reservas de R17.
- Super 66, con posiciones recuperadas de `ticket_number_str`. En 1990–2004 y 1991–2005 hay 783 filas por ventana. Las p agrupadas son 5,052 × 10⁻¹¹ y 9,781 × 10⁻¹⁰ y las correlaciones medias entre perfiles por posición son 0,42848 y 0,40068. En 2006–26 hay 1.094, p = 0,20824 agrupada. Por posición persisten p nominales de 0,00657 y 0,03421.
- Para Letonia, LONACI y Super 66 no encontré segunda serie completa trazable que permita repetir los mismos cotejos que en China y Lituania.

**Wave 4.** Releí `data/raw/agent_w4_complete_hardware_participation_prices/`. Uní cada archivo por fecha, añadiendo sesión en Ontario. Comparé conjuntos ordenados de bolas y el boleto literal en Alemania. La última columna mide coincidencias completas de la clave y todos sus valores.

|Archivo|Claves del archivo|Comunes|Exactas|
|---|---:|---:|---:|
|`ca_ontario_daily_keno_lottonumbers_2015_2025.json`|8.027|7.966|7.964|
|`de_spiel77_dielottozahlende_2000_2013.json`|1.322|1.278|1.278|
|`ca_quebec_banco_verified_years.json`|3.653|3.653|3.653|
|`ua_keno_lotorezultaty.csv`|9.386|9.386|9.385|
|Total|22.388|22.283|22.280|

El 99,987% utiliza las claves comunes. Hay 105 claves externas sin pareja y 429.046 campos individuales comparables. Los conflictos son Ontario tarde del 10-05-2019 y 27-03-2020, y Ucrania el 28-01-2022.

- Ontario, hasta marzo de 2020, 4.289 y p = 7,14 × 10⁻¹⁰. Solo 2015–19, 3.601 y 1,344 × 10⁻⁸. Abril de 2020 a diciembre de 2024, 3.462 y 5,535 × 10⁻⁵², con 813 apariciones del 33. Desde 2025, 1.434 y 0,39279. Pick 3 y Pick 4 de 2020–24 tienen 3.646 cada uno y p de 0,82848 y 0,59667.
- Spiel 77, miércoles del 06-12-2000 al 26-12-2012, posiciones 2–7, n = 627, χ² = 168,468, dígitos 2 y 9 con 228 y 213 apariciones. Desde 2013, 470 miércoles, 264 y 253. Sábados hasta 1998, todos los dígitos, n = 1.249, 859 y 912.
- Québec Banco, 1989–93, 1994–2013, 2014 al 21-02-2016 y desde el 22-02-2016. Intersecciones medias consecutivas de 5,6541, 5,7612, 5,6376 y 5,7128. El contraste de frecuencias en la segunda ventana da p = 2,003 × 10⁻¹¹.
- Ucrania. El orden que conserva la fuente secundaria da p = 1,60 × 10⁻²⁴ para la primera bola. Posiciones 2–20 juntas, 0,000108. La posición 16 da 0,0187 nominal. El orden de esa fuente no se identifica de forma independiente con el orden físico.

**Comparativos.** Once ruedas italianas, 77.704 filas Core y 105.915 locales, p mínima de 0,03777 y 0,03733, q mínima 0,33401 y 0,24385. Milán, enero de 1995 a enero de 1999, 312 sorteos y p = 0,84049. Navidad en local, 215 sorteos, 32 terminaciones en 5 y ocho en 1, p = 0,013285 y q = 0,321103. El Niño 119 y p = 0,287405, Federal de Brasil 6.109 y p = 0,924921. Véase R16 sobre mezcla de regímenes en los contrastes de terminaciones.

### P10 · VERIFIED PASS · Metadatos de publicación, literatura, medios y rectificaciones judiciales

**Identidad y documentación.** `LICENSE:1–16` distingue código MIT y aportación propia CC BY 4.0. `CITATION.cff:1–13` y `.zenodo.json:1–14` concuerdan en versión 1.0.0, fecha 2026-12-22, tipo dataset, persona autora, afiliación, ORCID y licencia de datos. No autentiqué la identidad ni simulé el depósito. El encabezado de licencia no resuelve R01–R04. Analicé los árboles de sintaxis de 196 ficheros Python y busqué rutas absolutas locales de usuario e instalación. No encontré dependencias de esas rutas. Hay 22 capturas amplias de excepciones con `pass`. Revisar las de los colectores antes de nuevas ingestas.

En `docs/CODEBOOK.md` comparé los nombres, tipos y valores presentes de 614 columnas en 32 relaciones por base. Cero discrepancias numéricas, pero 534 descripciones contienen solo un guion. En `docs/DATACARD.md`, cero diferencias en los 25 primeros recuentos. EE. UU. concentra 1.188.417 sorteos Core (66,84%) y 1.906.462 locales (62,5%). Con ≤100 sorteos hay 3 y 24 jurisdicciones respectivamente. Con ≤31 hay 3 y 60 juegos. Las dimensiones del catálogo no garantizan una serie histórica para cada jurisdicción.

**Literatura.** `research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md:3–19` se refiere a Wave 1. Reconté 361 eventos, 77 códigos de jurisdicción, 198 fechas exactas, 41 enlaces DOI y tradiciones de 81 países. Los 11 archivos de procedencia suman 1.345.296 bytes. En `research/ACADEMIC_LITERATURE.csv` hay 91 DOI distintos, 27 documentos abiertos, años 1960–2025 y 11.454 citas registradas, mediana 53. En `research/ACADEMIC_LITERATURE_W2_EXPANSION.csv` hay 296 obras (91 + 205), 294 DOI distintos y dos registros solo con arXiv, 1954–2026. Son 108 desde 2020 y 28 en 2026, 249 artículos, 38 prepublicaciones y nueve de otros tipos. El lote de 34 archivos suma 3.636.321 bytes. La columna `abstract_snippet` se retiró de los dos CSV distribuidos. Las citas miden la captura archivada.

`research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md:15,35–46,64,87` y `data/raw/agent_w5_rights_and_official_supplements/zenodo_record_23578009_zhang_dlt.json` permiten distinguir el [DOI de concepto de DLT](https://doi.org/10.5281/zenodo.23578009) de la [versión 23578010](https://doi.org/10.5281/zenodo.23578010) y del [SSQ 23553949](https://doi.org/10.5281/zenodo.23553949). Prioridad correctamente atribuida en esa referencia. R17 trata el alcance de las afirmaciones de novedad.

**Medios y personas.** Entre 343 filas de `archival_media_manifest`, cero `author_credit` con corchetes angulares de HTML y cero URL de licencia vacías. Hay 173 referencias BY-SA. Son metadatos de localización, cada archivo requiere revisar su propia atribución y condiciones antes de reutilizarlo. R12 impide certificar anonimización del paquete.

**Casos.** Las 100 filas del dossier tienen URL de fuente y 88 referencias con forma de DOI. Releí los seis casos de Opus C3 en las tablas y su contexto, con estos resultados.

- `data/curated/famous_cases_dossier.csv:78` distingue las ocho condenas de la absolución del exdirector en Operación 13. Corresponde a la información publicada sobre [primera instancia](https://www.diariolibre.com/actualidad/nacional/2023/03/07/dicent-absuelto-de-fraude-en-loteria-condenan-a-ocho/2246952), [apelación](https://proceso.com.do/2024/03/14/corte-apelacion-ratifica-sentencia-que-dejo-libres-imputados-en-operacion-13/) y [confirmación en casación](https://7segundos.com.do/suprema-corte-confirma-absolucion-de-luis-maisichell-dicent-en-operacion-13/10/02/2026/).
- En la línea 60, Melate 2518 está clasificado como alegación sin condena. La [información sobre prescripción para cuatro acusados](https://vanguardia.com.mx/noticias/cuatro-implicados-en-fraude-al-melate-no-iran-a-la-carcel-delito-prescribio-segun-tribunal-IL3195947) y la [crónica de Reforma reproducida por TV4](https://tv4noticias.com/acaba-impune-fraude-de-melate-de-110-mdp/) respaldan la prudencia de esta clasificación.
- Serbia aparece como error de transmisión o coincidencia, China y el caso de subvenciones sudafricano como gobernanza o corrupción en contratación, Bélgica/Francia como cumplimiento y blanqueo. Ya no se presentan esos cuatro casos como amaño del sorteo con condena. Este control de coherencia y fuentes periodísticas no equivale a verificar todos los expedientes judiciales.

**Granularidad de fuentes.** En las 17 tablas de hechos con `source_url` del test Opus M18, sin `macro_indicators_ppp`, el patrón `^https?://[^/|]+/?$` devuelve 1.388 de 5.686 filas con solo portada. Únicamente 3.014 URL de fila coinciden literalmente con una URL de manifiesto. Entre las portadas hay 131/152 en gobernanza, 166/262 en equipos, 171/336 en precios, 60/127 en captura fiscal y 25/460 en cronología. La cadena literal es un diagnóstico de localización. Redirecciones, URL compuestas y variantes de parámetros requieren revisión. Añadir referencias a la fuente archivada y a su página, tabla o celda concreta.


## 6. Matriz de cierre de las dos auditorías

Contrasté las cabeceras de `research/AUDIT_ASTRA_PRE_ZENODO.md` y `research/AUDIT_CLAUDE_OPUS_PRE_ZENODO.md` con la lista de identificadores de esta sección. El alcance comprende las 24 incidencias críticas y las 46 mayores. Cada fila evalúa el problema original. Un defecto nuevo en otra población dispone de su propia referencia R. `CLOSED` exige que el contraste dirigido se resuelva. `PARTIALLY_CLOSED` indica corrección verificable con una parte material pendiente. `STILL_OPEN` indica que la condición cuestionada sigue presente sin solución suficiente.

|Origen|CLOSED|PARTIALLY_CLOSED|STILL_OPEN|Total|
|---|---:|---:|---:|---:|
|Astra críticas|11|7|1|19|
|Astra mayores|7|15|1|23|
|Opus críticas|3|2|0|5|
|Opus mayores|8|14|1|23|
|Total|29|38|3|70|

### Astra · 19 críticas

|Auditor|ID|Estado|Evidencia específica|
|---|---|---|---|
|Astra|C01|CLOSED|P02. Cero huérfanos en los 42 cruces de ambas bases, incluidas cronología y PPP. Ningún ID especial exento.|
|Astra|C02|CLOSED|P05–P06. Cero filas de noche espurias de Georgia Cash 4 antes del 12-02-2017 y máximo de dos sesiones diarias entonces.|
|Astra|C03|PARTIALLY_CLOSED|P05. Once ventanas sin ceros sustitutivos y recuentos de Türkiye, Brasil y Eurojackpot contrastados. R08. Antes del corte de NJ Pick 6 solo se informan positivos.|
|Astra|C04|CLOSED|P06. Cinco cambios sudafricanos desde junio de 2026, 58 observaciones por juego con 6/52 o bonus de 16.|
|Astra|C05|PARTIALLY_CLOSED|P06. Se aplicaron los 15 cortes. Jamaica, Uzbekistán y la colisión suiza se tratan. Falta prueba de la fecha exacta de Malta y los tres juegos paraguayos. R14.|
|Astra|C06|CLOSED|P06. Western Extra y TAG pasan a seis millones y 600.000. Lightning usa unión de seis bolas y da 0,7473 en 943 fechas. R14 documenta otro error de espacio en La Mini.|
|Astra|C07|CLOSED|P06. El r02 argentino elimina el bonus truncado de la fuente anómala. Con los 150 conservados p = 0,15376 y no hay descubrimientos BH de bonus.|
|Astra|C08|PARTIALLY_CLOSED|R10. Se excluyeron los nueve menús de apuestas, pero 12 repartos reescalados y la simulación de El Niño siguen bajo una afirmación de exactitud.|
|Astra|C09|PARTIALLY_CLOSED|R09. Los efectos fijos distinguen régimen, se incluyen ceros y hay agrupación por juego. Las muestras Core son 86.305 y 119.895 antes de retirar celdas unitarias.|
|Astra|C10|CLOSED|P08. Se documenta el uso retrospectivo de las 17 cuotas de 2022–24. La comparación de seis frente a cinco incluye TW, excluye IT y da p = 0,42857.|
|Astra|C11|PARTIALLY_CLOSED|P02. Los 1.939 archivos cierran por tamaño y hash. P10 y R01. Faltan vínculos precisos para muchas filas y se pierden los donantes de campos.|
|Astra|C12|CLOSED|P04. Cuatro IDs de error retirados, reemplazos de Singapur y Líbano legibles, cero títulos de error conocidos. El patrón del antiguo redireccionador solo aparece en tres aserciones de exclusión.|
|Astra|C13|STILL_OPEN|R01–R04. El paquete conserva material de fuentes vetadas, dos licencias de código atribuidas a datos y 106 IDs W5 admitidos sin dictamen individual. No se acredita la licencia general prometida.|
|Astra|C14|CLOSED|P05. Para el campo cuestionado de Eurojackpot hay 1.017/1.017 recuentos idénticos a primera división de Veikkaus, 172 positivos. Las discrepancias entre récord y sorteo se separan en R08.|
|Astra|C15|CLOSED|P07–P08. 25 RTP ponderados observados y cero por debajo del umbral. Estudio 4 en 15 puros, 14 sin Brasil, con resultados brutos y escenario máximo separados.|
|Astra|C16|PARTIALLY_CLOSED|P09. Los 22.280 aciertos sobre 22.283 claves comunes y 22.388 de origen se reproducen. R17. Persisten conclusiones causales sin evidencia independiente.|
|Astra|C17|CLOSED|P06. Cero resultados de `za_daily_lotto_plus` desde el 01-06-2026. Desaparecen las 204 importaciones del producto base.|
|Astra|C18|PARTIALLY_CLOSED|P04 y R01–R03. Cero atribuciones directas a LotteryCorner y cero enlaces de los antiguos proveedores en países. Persisten 4.594 órdenes, nueve tasas y la dependencia de la selección y nomenclatura anteriores.|
|Astra|C19|CLOSED|P07. CAIXA p. 21, IRRF 2.059,566 millones BRL y RTP previo a retención 42,10633%. La segunda publicación de distinto alcance no se agrega.|

### Astra · 23 mayores

|Auditor|ID|Estado|Evidencia específica|
|---|---|---|---|
|Astra|M01|PARTIALLY_CLOSED|P10 y R20. Se distinguen entrada y curado. Hay extensiones en siete tablas, 614 columnas contrastadas y 57 estadísticas frente a las 51 que declara el esquema.|
|Astra|M02|PARTIALLY_CLOSED|P02. Cero intersecciones prohibidas con bonus de la misma urna. R14. Persisten 4 y 2.312 diferencias de longitud, incluidas ausencias tras cuarentena.|
|Astra|M03|PARTIALLY_CLOSED|Cero filas peruanas fuera de los años del catálogo y un evento 2028 marcado `scheduled_future`. R14. Quedan 4.833 fechas derivadas, 304 discordancias de día en Ghana y 1.422 sorteos anteriores a su lanzamiento.|
|Astra|M04|STILL_OPEN|R13. Solo 26/127 filas con los tres componentes fiscales completos. Imputando cero, 11 exceden medio céntimo. Una identidad universal no queda probada.|
|Astra|M05|PARTIALLY_CLOSED|P06. Bingo 5 usa desviación 4, adyacencias 0,28 y varianza 1,28. R16. Se declaran 178 exclusiones rusas, sigue sin justificarse condicionar a longitud 86.|
|Astra|M06|PARTIALLY_CLOSED|P06 y R16. Cuatro BH reproducidos. Hay 4/1 y 38/6 pruebas principales y de bonus con expectativas inferiores a cinco, además de terminaciones agrupadas entre regímenes.|
|Astra|M07|PARTIALLY_CLOSED|P08 y R17. Se excluyen híbridos y se fija la cohorte. Se confunden 493 regímenes elegibles con los 315 de juegos con cambios. Debe explicitarse el evento premiado argentino.|
|Astra|M08|CLOSED|R09. El apalancamiento HC3 incorpora la contribución de la celda absorbida. La reestimación con seis regresores y agrupación por juego reproduce las pendientes e inferencia donde se puede estimar.|
|Astra|M09|CLOSED|P07–P08. Estudio descrito como ecológico, con impuesto máximo como escenario. El p bruto 0,06586 pasa a 0,27854 sin Brasil. Se evita descontar dos veces el IRRF.|
|Astra|M10|CLOSED|P08. Reproducidas las cuatro especificaciones, corrección por efectos absorbidos y dos muestras anteriores a 2020. La p de 2009 pasa de 0,00123 a 0,393 sin recorte. R13 afecta a la interpretación del alcance.|
|Astra|M11|PARTIALLY_CLOSED|P08. Comparaciones bilaterales y cruce de selección automática reproducidos. R11. Se suman de nuevo 401.387.152,49 USD de estados estadounidenses.|
|Astra|M12|CLOSED|P08. El mismo grupo de gravedad y la misma agrupación digital/cuántica se comparan con el neumático. Coinciden 220 y 425 pruebas con equipo, cada una en su producto.|
|Astra|M13|CLOSED|P07. Las 45 aportaciones coinciden con la nacional. Se distinguen 2,01471% y 2,09720%. Los tres componentes colombianos se excluyen del agregado por producto. Ver R13 para la distinta definición de flujos.|
|Astra|M14|CLOSED|P01 y P10. 343 fichas de localización, 173 BY-SA, cero créditos con marcas HTML y cero licencias sin URL. El tar no incorpora los originales multimedia.|
|Astra|M15|PARTIALLY_CLOSED|P01, P03 y P10. Ya hay licencia, metadatos de versión y hashes. R06 y R19. Las dependencias publicadas fallan desde cero y falta un Parquet.|
|Astra|M16|PARTIALLY_CLOSED|R14 y P08. Hay seis discrepancias entre probabilidades de primer premio y juego. El extremo de precio compara un entero con otras unidades. De 192 récords, 191 tienen importe neto estimado.|
|Astra|M17|PARTIALLY_CLOSED|R13. Se marcan los tres subcomponentes colombianos. Sisal 2023 y Missouri 2019 aún suman premios más aportaciones del 107,31% y 101,40%. Mark Six no cuadra con su informe.|
|Astra|M18|PARTIALLY_CLOSED|P10 y R17–R21. Se reproducen las cifras de portada de cobertura y tablas, pero siguen afirmaciones excesivas sobre privacidad, verificación y segmentación. El contrato de producto contiene cifras antiguas.|
|Astra|M19|PARTIALLY_CLOSED|P06 y P09. Se corrigieron los cuatro bloques de pruebas, el z de DLT y los denominadores italianos. El control SSQ local aún usa 1.593 en lugar de las 961 fechas comparables.|
|Astra|M20|PARTIALLY_CLOSED|P09. Se reproducen ventanas y conteos de LT, LV, CI y AU. R17. Alternan cinco y siete turnos en LONACI y quedan definiciones incompatibles del control.|
|Astra|M21|CLOSED|P09. El pico de Ontario, dígitos alemanes, retardos de Québec y posiciones ucranianas se replican. Las líneas 172–174 ya registran p = 0,000108, la posición 16 y las cinco etiquetas latinas. Las reservas de interpretación corresponden a C16.|
|Astra|M22|PARTIALLY_CLOSED|P03 y P10. 196 AST válidos y rechazo de staging vacío. R18. El validador aprueba un bonus deliberadamente imposible en la copia y no sigue todos los orígenes de campo.|
|Astra|M23|PARTIALLY_CLOSED|R15. Quedan 20 y 87 candidatos a uno o dos días, incluido un cruce entre fuentes en Colorado. R05 confirma un caso nuevo en Lotto America. Los demás son candidatos, no bajas automáticas.|


### Opus · 5 críticas

|Auditor|ID|Estado|Evidencia específica|
|---|---|---|---|
|Opus|C1|CLOSED|P06. Cero filas espurias según los dos predicados originales de Georgia y Sudáfrica. R05 identifica una regresión diferente en el lote nuevo.|
|Opus|C2|CLOSED|P05. Once ventanas sin recuentos informados, Dupla Sena 3.047/3.047 y Veikkaus 1.017/1.017, y 278 ceros turcos con marca de acumulación. R08 impide generalizar la corrección a los demás juegos.|
|Opus|C3|CLOSED|P10. Se rectificaron el resultado del exdirector en Operación 13, la prescripción de Melate y la clasificación de las otras cuatro fichas señaladas.|
|Opus|C4|PARTIALLY_CLOSED|P04. Cero filas con LotteryCorner como proveedor directo. R01. El orden de 4.594 sorteos de Nuevo México depende todavía de ese proveedor.|
|Opus|C5|PARTIALLY_CLOSED|P06. Quince divisiones y cero fechas 01-01-1995 con primera observación desde 2020. Faltan pruebas independientes de cuatro cortes, y R18 muestra la pérdida de una fecha real al filtrar.|

### Opus · 23 mayores

|Auditor|ID|Estado|Evidencia específica|
|---|---|---|---|
|Opus|M1|CLOSED|P02. Los 54 huérfanos previos ya no aparecen. Los 42 cruces incluyen Premium Bonds y ambas tablas omitidas.|
|Opus|M2|CLOSED|P07. Cero diferencias entre buenas causas totales y la base seleccionada. Donde coexisten las dos magnitudes se conserva la de ventas brutas sin agregar la de GGR.|
|Opus|M3|PARTIALLY_CLOSED|R13. Cero conflictos con el panel macro, nueve entre la vista y las filas fiscales nacionales ajenas a GGR. La falta de cobertura no debe codificarse como pureza.|
|Opus|M4|CLOSED|P07 y P08. Brasil entra antes del IRRF. Se publican solo observaciones con premios y la sensibilidad sin Brasil. La p del escenario fiscal pasa de 0,02511 a 0,20335.|
|Opus|M5|PARTIALLY_CLOSED|R09. Se agrupa por juego y se diferencia la estimación condicional. Quedan 500 filas de un solo juego latinoamericano Core, tres grupos asiáticos y 33.590 filas adicionales al agrupar.|
|Opus|M6|PARTIALLY_CLOSED|R10. Quince exclusiones, entre ellas los nueve menús y Staatsloterij. El Niño se simula con dependencias insuficientes y doce casos reescalan repartos parciales.|
|Opus|M7|PARTIALLY_CLOSED|P08 y R17. Se separan las 54 matrices de la cohorte de 1990 y las 274 activas en 2026. Persisten el cruce 493/315 y la ambigüedad del cambio de evento premiado en Argentina.|
|Opus|M8|CLOSED|P08. Se muestran estimaciones recortadas, íntegras, sin PIB y de ventas brutas puras. 2009 sin PIB da 0,9083 con p = 0,732. Se explicita que la cuota digital es posterior.|
|Opus|M9|PARTIALLY_CLOSED|R11 y R17. Las comparaciones de equipos se generan, pero siguen constantes en `run_wave3_studies.py:627,631,663,787–792` y hay un conteo 0/0 frente a 26/24.|
|Opus|M10|CLOSED|P06. Se presentan las cuatro familias y los rechazos de suma, dos y tres. Se advierte el exceso residual. Excluidos los nueve juegos investigados quedan 19/355 y 56/746 rechazos nominales principales.|
|Opus|M11|PARTIALLY_CLOSED|P09. DLT y Lituania se cotejan por completo y cuatro archivos W4 con sus denominadores. Tres casos tienen solo una fuente completa. R17. Wave 4 aún deja pendiente el archivo DLT disponible.|
|Opus|M12|PARTIALLY_CLOSED|P09. La ventana de Ontario 2015–19 rechaza y los controles alemanes dan 264/253 y 859/912. R17. La selección de los controles de Ghana y LONACI conserva dos definiciones.|
|Opus|M13|CLOSED|P10. El JSON de Zenodo confirma DLT 23578009/23578010 y distingue SSQ 23553949. Se corrigió la atribución central.|
|Opus|M14|PARTIALLY_CLOSED|P06. Lightning agrupa las seis bolas, el bonus argentino queda en cuarentena. R14 y R20. Hay 304/3.303 fechas ghanesas discordantes y 723.992 vectores Core no ascendentes pese al contrato.|
|Opus|M15|PARTIALLY_CLOSED|R15. Se excluyen del análisis 1.385 secundarios Core y 15.785 locales. Persisten 1.398 grupos locales sin primario etiquetado y 169 con varios.|
|Opus|M16|PARTIALLY_CLOSED|P04 y P10. Se separan punteros y archivos, desaparece el texto de resúmenes y se conservan los créditos. R01–R04. La licencia de un repositorio no acredita los derechos sobre datos de terceros.|
|Opus|M17|CLOSED|P02. Correspondencia de 1.939/1.939 rutas con sus tamaños y SHA-256. Cero archivos sin registrar en el árbol actual.|
|Opus|M18|STILL_OPEN|P10. Las portadas siguen siendo el único enlace en 1.388/5.686 filas (24,41%), con 131/152 en gobernanza. El hash del archivo no enlaza la cifra a la tabla original.|
|Opus|M19|CLOSED|P03. Sin staging, salida 1 y 46 CSV con hashes intactos. Con staging del paquete y entorno ya instalado, salida 0 y 27 tablas reproducidas. R06 es un problema distinto.|
|Opus|M20|PARTIALLY_CLOSED|P01 y P10. Hay LICENSE, CODEBOOK, hashes y dependencias fijadas. R06, R19 y R20. Falla la instalación, falta el Parquet de terminaciones y 534 definiciones del libro de códigos están vacías.|
|Opus|M21|PARTIALLY_CLOSED|P06–P10 y R17. Se actualizan recuentos centrales. Permanecen 78 de 35, el denominador del panel matricial y cifras de cronologías y controles con distinta cobertura.|
|Opus|M22|PARTIALLY_CLOSED|R12. Las siete fichas de récords están corregidas. La identidad de la ganadora de Texas sigue en claves, narración, enlaces y scripts de la entrega.|
|Opus|M23|PARTIALLY_CLOSED|R08 y P05. El falso récord europeo de 2024 desaparece. De 192 registros persisten 5/12 conflictos de conteo y 94/21 sin fecha emparejada en Core/local.|

## 7. Límites y decisión de depósito

- **Cobertura.** Se auditaron el archivo identificado al principio y los árboles presentes durante la revisión, con corte de datos del 22-12-2026. La igualdad de contenidos entre formatos no demuestra completitud histórica. Los contrastes de calendarios, duplicados, límites y rachas detectan incompatibilidades, pero no pueden descartar sorteos omitidos o errores compartidos por varias fuentes. En particular, el tar sin brutos permite reproducir las tablas desde su selección ya filtrada, pero por sí solo no permite reauditar todos los donantes ni reconstruir la decisión de exclusión.
- **Derechos y privacidad.** Esta revisión registra evidencia y riesgo de publicación. No certifica legalidad por jurisdicción, inexistencia de permisos privados o ausencia de cualquier identificación indirecta. Inspeccioné los registros de fuentes, condiciones localizables y los casos indicados. Hubo respuestas bloqueadas y textos que no trataban la redistribución. No ejecuté los colectores, no usé los literales de acceso y no repetí todas las descargas históricas. Las fuentes periodísticas de P10 no sustituyen expedientes completos.
- **Inferencia y documentos.** Los resultados numéricos indicados proceden de recálculos, cotejos de filas y lectura de los documentos identificados. No certifiqué que todas las cifras narrativas de terceros, atribuciones de prioridad o instantáneas de fases anteriores sin datos congelados puedan reconstruirse. En particular, el total histórico señalado en R17 queda sin acreditación independiente. No extrapolo el acuerdo en los informes generados a una validación de sus constantes. Las pruebas exploratorias de periodo y subgrupo carecen de corrección universal por selección.
- **Entorno.** El ensayo de instalación se limita a la plataforma y al índice disponibles. El rebuild satisfactorio usa el entorno local indicado por el encargo. Los hashes verifican identidad de los ficheros concretos. Hay diferencias numéricas de último bit y no se garantiza identidad binaria entre ejecuciones o plataformas. No se realizó un envío de prueba ni se gestionó un DOI de publicación.

### Condiciones para volver a evaluar

1. **Reconstruir la selección desde las candidatas originales.** Registrar proveedor por campo y cofuentes, exigir una decisión documentada para cada método y destino, y retirar o reemplazar las dependencias pendientes. Verificar de nuevo el staging, las conversiones, los metadatos y las cuatro representaciones. La ausencia de una URL en la tabla final no basta.
2. **Rectificar el evento de marzo, los calendarios, los recuentos y el enlace entre sorteos compartidos.** Resolver los casos sin soporte, documentar las ausencias y convertir R05, R14, R15 y R18 en controles de validación que fallen con ejemplos conocidos.
3. **Regenerar resultados y documentación tras la depuración.** Conciliar bases financieras, fijar los eventos premiados y denominadores, calibrar las familias, separar muestras, corregir las agregaciones y hacer verificables las cifras de portada. Revisar todas las copias de identificadores personales y material de acceso antes de empaquetar.
4. **Probar el nuevo depósito íntegro.** Instalar desde cero con sus dependencias, reconstruir sin resultados preexistentes y repetir hashes, comparación de relaciones y pruebas negativas. Publicar las limitaciones residuales y someter el nuevo archivo, identificado por su propio SHA-256, a una nueva decisión.

**Dictamen final · NO-GO.** La evidencia de R01, R03 y R05 se reproduce directamente con los archivos entregados y sus fuentes locales. La instalación documentada falla además en R06. Estos resultados bastan para rechazar esta versión incluso si se resolvieran favorablemente las interpretaciones jurídicas pendientes. El único resultado escrito en el repositorio es este informe. No se modificaron los datos ni el código y no se publicó ningún archivo.
