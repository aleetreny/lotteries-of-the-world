# Lottery Atlas · Zenodo Core v1.0.0 · Auditoría final independiente

STATUS: COMPLETE

**VERDICT: NO-GO**

24 de diciembre de 2026 · Política 1 + B · rama `main` · commit `98defe11d285c6596b25d151dec18e66738da8c2`

**Recomiendo retener el depósito.** La instalación limpia funciona y las 27 tablas de la base se reconstruyen con los mismos valores. El propio archivo reproduce también tipos de cambio retirados, once fechas incorrectas y datos personales que la ficha promete haber anonimizado. La aplicación mecánica de las listas 1 + B pasa. Las declaraciones de derechos sobre varias fuentes admitidas exceden la evidencia disponible.

**Balance de 24 expedientes previos** · 10 CLOSED · 13 PARTIAL · 1 OPEN. **Hallazgos de esta revisión** · 4 CRITICAL · 10 MAJOR · 3 MINOR. Los 17 hallazgos agrupan defectos residuales y descubrimientos nuevos. Varios afectan al mismo expediente. No deben sumarse a los 24.

## Alcance y criterio de decisión

Leí `research/AUDIT_ASTRA_V1_POST_REMEDIATION.md`, `research/AUDIT_ASTRA_PRE_ZENODO.md` y `research/AUDIT_CLAUDE_OPUS_PRE_ZENODO.md`. Contrasté sus afirmaciones con el archivo entregable, el árbol preparado, las fuentes y tablas locales, copias de prueba y referencias externas. No modifiqué los originales ni ejecuté ninguna operación de publicación. La revisión de derechos identifica discrepancias de evidencia y riesgo de distribución. Determinar el alcance contractual de cada acceso o la aplicación de una excepción requiere una decisión documentada del responsable del depósito.

En todo el informe, `R` representa `/Users/alejandrotreny/Proyectos/lottery`, `A` la raíz extraída `lottery-atlas-zenodo-core-v1.0.0` y `C` la reconstrucción vacía. Las rutas relativas corresponden a `A` salvo `R/`, indicado expresamente para fuentes que no se distribuyen. `W5` abrevia `pipeline/collectors/agent_w5_rights_and_official_supplements`. Las consultas usan DuckDB sobre `A/data/db/lottery_atlas.duckdb` en solo lectura y `A` como directorio actual. Sustituir `<R>` por la ruta anterior. Las pruebas destructivas se aplican exclusivamente a copias temporales independientes.

CLOSED significa que pasa la prueba específica de la incidencia original. PARTIAL indica un cambio verificable con una condición material pendiente. OPEN indica que sigue faltando la garantía central. El cierre de una prueba concreta no se extiende a poblaciones distintas. La cobertura de IDs es exhaustiva. Las comprobaciones externas de términos y de documentos históricos tienen el alcance que se detalla a continuación. No certifiqué la vigencia de cada enlace externo, la titularidad de cada hecho ni la inexistencia universal de nombres mediante una lista finita.

## Matriz de cierre

|ID|Estado|Prueba independiente y resultado|
|---|---|---|
|R01|PARTIAL|Consulta de los ocho campos contra 3.854.413 entradas locales, cero aportes exclusivamente vetados. Quedan 3.809 valores de cofuentes admisibles sin trazabilidad por campo, M07.|
|R02|PARTIAL|Cero filas de los seis repositorios y de los 76 sorteos vetados en base y staging. Las fuentes reales de LottoLens y MegaDice y la autorización de reutilización siguen sin aclarar, C02.|
|R03|PARTIAL|Contraste de países, PS, Tesoro y tres conversiones anuales de Taiwán correcto. El JSON contiene las nueve tasas antiguas y sobreviven derivados y dependencia de la taxonomía, C03 y M02.|
|R04|PARTIAL|886/886 decisiones, 248/248 activas admisibles según la lista, cero filas de los 11 dominios vetados, 13 conservados. Hay condiciones incompatibles con la justificación publicada, C01.|
|R05|CLOSED|Ausentes ambos IDs estadounidenses en local y Core. Los 1.182 sorteos de Lotto America excluyen martes y mutar la fecha falla. C04 y M05 afectan a otras series.|
|R06|CLOSED|Python 3.12.14 vacío, instalación y pip check con salida 0, siete órdenes literales con salida 0 y reconstrucción exacta de las 27 tablas.|
|R07|CLOSED|Revisión de literales, asignaciones, URLs, cabeceras, credenciales y AST del código entregado y colectores W5 locales. Cero secretos operativos incrustados identificados.|
|R08|CLOSED|Reconciliación de 1.017 Eurojackpot con Veikkaus, dos ganadores el 10-02-2017, 192 récords clasificados y ventanas selectivas marcadas. El importe húngaro sigue teniendo alcance nacional.|
|R09|CLOSED|Reestimación independiente del Estudio 3. Los mismos 31 pares juego-régimen en ambas ramas. 66.943 observaciones antes de absorber efectos y 66.941 después. Ver recuentos condicionales abajo.|
|R10|CLOSED|92 estimaciones separadas en cuatro niveles y 15 exclusiones. Enumeración condicionada de 100.000 números de El Niño y 14.000.000 € exactos. M03 afecta a los insumos irlandeses.|
|R11|CLOSED|26 experimentos, 24 DOI, exclusión italiana de la clasificación pura y agregado de premios no cobrados de 3.121.584.894,46 USD sin volver a sumar estados.|
|R12|PARTIAL|Ocho controles históricos ausentes de los 414 ficheros y protección por hashes. Quedan una persona identificada y edades en datos y código, M01.|
|R13|PARTIAL|Cotejo visual de los dos informes de HKJC, recálculo de Colombia y cruce de ámbitos fiscales satisfactorios en las series corregidas. Persisten mezclas de año y perímetro en otras tablas, M02.|
|R14|PARTIAL|Fechas de Delaware, Tri-State y Eslovaquia, espacios de La Mini y Keno y bombos irlandeses corregidos. Dos categorías irlandesas incompatibles con 6/45 y calendarios pendientes, M03 y M05.|
|R15|CLOSED|Un primario en cada uno de 1.385 grupos Core y 15.552 locales. Coinciden fecha y bolas principales en Core. La comprobación no detecta duplicados sin agrupar, M05.|
|R16|CLOSED|Terminaciones por régimen, 110 filas, 11 regímenes, 14.418 sorteos. Replicados cuatro avisos principales y dos de bonus, y los cuatro ajustes BH. La ordenación intradía es un problema distinto, M04.|
|R17|PARTIAL|Recuentos principales, literatura, dos denominadores, agregación y cruces forenses contrastados. La explicación de 1.695 exclusiones y la cobertura independiente son inexactas, M10 y N03.|
|R18|PARTIAL|Las tres pruebas negativas pedidas fallan correctamente. Cuatro mutaciones adicionales pasan indebidamente y la entrada del paquete ya está fusionada, M08.|
|R19|PARTIAL|Parquet de terminaciones presente. Paridad de valores en los cuatro productos bajo la convención publicada. Cinco nulos de texto no sobreviven de forma inequívoca en CSV y persiste deriva mínima auxiliar, N01.|
|R20|PARTIAL|620 columnas de 32 relaciones con recuento, tipo y descripción. Cero definiciones reducidas a un guion largo. La semántica posicional contradice 125.015 filas, M09.|
|R21|CLOSED|El log de remediación se reproduce byte a byte y se conserva separado el de origen. El fichero adicional de exclusiones pierde sus recuentos al reconstruir, N02.|
|Astra C13|OPEN|Cero conflictos de nivel para el mismo hash y licencia propia delimitada. Falta base suficiente para presentar toda la selección como depurada. C01–C03.|
|Astra M04|PARTIAL|Dos columnas diagnósticas nuevas separan 26 completas y 101 parciales. Siete de las 26 etiquetadas exactas difieren un céntimo. Ver M02.|
|Opus M18|PARTIAL|1.173/5.686 portadas frente a las 1.388 anteriores. El índice por dominio no acredita el dato y se han introducido enlaces ajenos al juego, M06.|

## CRITICAL

### C01 · La lista de admisión incluye operadores con restricciones expresas

`W5/draw_host_rights_audit.json`, `docs/THIRD_PARTY_NOTICES.md:15–17`, `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md:3–15`, `docs/DATACARD.md:60` y `.zenodo.json:6`. Comparé los hosts efectivos con las decisiones. Solo `www.mbnet.com.pl` de los 49 activos tiene `checked_urls` no vacío en el objeto del host. Un campo vacío por sí solo no demuestra que nadie hiciera la comprobación. Estas condiciones publicadas sí obligan a revisar la afirmación de ausencia de restricciones.

|Fuente retenida|IDs|Sorteos|Evidencia a resolver|
|---|---:|---:|---|
|[DC Lottery](https://dclottery.com/terms-and-conditions-use)|3|54.292|El uso informativo y los permisos para otras copias y descargas requieren delimitar el uso de `/winning-numbers`. Está entre los 13 aprobados.|
|[Louisiana](https://louisianalottery.com/copyright-and-legal-notice/)|5|29.908|Uso personal no comercial y aprobación por escrito para reproducción o distribución de información. Confirmar el régimen de `/csv/`. También está entre los 13.|
|[Virginia](https://www.valottery.com/termsandconditions)|9|92.396|Consentimiento para copia por terceros. Falta justificar el alcance para `/api/v1/downloadall`.|
|[Singapore Pools, apartado 2.2.3](https://www.singaporepools.com.sg/en/rules/Pages/website-tnc.html)|1|3.047|Restricción de recogida sistemática. El colector itera sobre páginas de resultados.|
|[Swisslos](https://www.swisslos.ch/de/meta/impressum/impressum.html)|1|2.184|Autorización escrita para reutilizar contenido en línea, incluso extractos.|
|[Texas Lottery](https://www.texaslottery.com/export/sites/lottery/Misc/copyright.html)|16|79.845|El aviso exige consentimiento previo para determinados usos de contenido. Verificar los ficheros de resultados.|
|[Juegos ONCE](https://www.juegosonce.es/condiciones-generales)|1|10.276|Comprobar la autorización, excepción aplicable y alcance para el histórico descargado.|

Son **271.948 filas bajo revisión**, incluidas 84.200 de DC y Louisiana. Este recuento mide exposición, sin asumir que todos los términos alcancen a hechos numéricos aislados o que toda fila deba retirarse. Visibilidad pública, licencia de contenidos, condiciones de acceso automatizado y derechos de redistribución son cuestiones distintas. En Singapur revisé `pipeline/collectors/agent_w4_winner_counts_and_jackpots_surge/02_download_official_portals.py:68–130` y la ruta `/en/product/sr/Pages/toto_results.aspx`. Allí se origina el único juego del grupo asiático del Estudio 3. Retirarlo requeriría suprimir o redefinir esa estimación.

```sql
SELECT split_part(url,'/',3) AS host, count(DISTINCT source_id) AS ids, count(*) AS n
FROM draws JOIN sources_manifest USING(source_id) GROUP BY 1 ORDER BY 1;
```

Para OR, GA, NM, WY, RI, VT, WI, DE, ME, MS y PA también comprobé los IDs y la clasificación. La consulta de condiciones no establece una autorización general de cada API. Algunas disposiciones de aplicaciones o cuentas tienen un ámbito diferente. Para los demás dominios internacionales, la comprobación exhaustiva cubre identidad, clasificación y presencia en el paquete. No dispongo de una colección fechada completa de permisos para los 49.

**Cierre mínimo.** Conservar URL efectiva, versión o captura fechada de términos, modalidad de acceso, ámbito y justificación por proveedor. Obtener autorización, justificar la excepción o sustituir o apartar las fuentes en cuestión. Mantener el mismo criterio en todas las oleadas. Regenerar avisos, datos y análisis afectados. La política aprobada no se modificó en esta auditoría.

### C02 · La etiqueta de licencia de dos repositorios no resuelve el origen de 16.099 filas

`docs/THIRD_PARTY_NOTICES.md:23–44` y `docs/DATACARD.md:60`. La [ficha de datos de LottoLens](https://raw.githubusercontent.com/remo65588-boop/lottolens-ph-public-data/main/datapackage.json) declara CC BY 4.0. Su [apartado de licencia](https://github.com/remo65588-boop/lottolens-ph-public-data#license) delimita la concesión sobre documentación y definiciones, y remite los resultados a sus fuentes. En `R/data/raw/agent_apac_draws/ph/lottolens_verified_pcso_snapshot.csv` hay 13.457 entradas. Al enlazar fecha, sesión y combinación con las 11.492 entregadas, 11.486 remiten a [LottoPCSO, que declara su independencia del operador](https://www.lottopcso.com/disclaimer/), seis a `philnews.ph` y cero directamente a PCSO. El rótulo de verificación oficial necesita evidencia adicional. C04 muestra once contraejemplos.

En [lottizen](https://huggingface.co/datasets/lottizen/canada-lottery-draw-history) quedan 4.607/4.771 filas de MegaDice con `source=lottonumbers`. Las 4.607 coinciden por día y seis bolas, 4.604 con bonus y tres sin bonus en ambas representaciones. La etiqueta por sí sola no identifica el dominio. Si corresponde a [LotteryNumbers Canadá, cláusulas 3.1.1 y 3.1.7](https://ca.lottonumbers.com/terms-and-conditions), hay restricciones de extracción y republicación de Take That Ltd, proveedor que la ficha dice excluir. No afirmo esa correspondencia sin la ruta original.

```sql
WITH f AS (
 SELECT draw_date, list_sort([n1,n2,n3,n4,n5,n6]) AS b, bonus, source
 FROM read_csv_auto('<R>/data/raw/agent_w3_global_draws_deepening_a/canada_lottizen/megadice_draws.csv')
)
SELECT f.source,count(*) FROM f JOIN draws d
 ON f.draw_date::DATE=d.draw_date::DATE AND f.b=try_cast(d.main_numbers AS INT[])
 AND ([f.bonus]=try_cast(d.bonus_numbers AS INT[])
      OR (f.bonus IS NULL AND nullif(d.bonus_numbers,'') IS NULL))
WHERE d.game_id='ca_ontario_megadice' GROUP BY 1;
```

Para Filipinas, agrupar por host de `source_url` tras enlazar `draw_date`, `draw_time=json_extract_string(extra_label,'$.draw_time')` y `list_sort(string_split(winning_numbers,'-')::INT[])` con los números ordenados de `agent_apac_draws_ph_pcso_lottolens`. Verificar unicidad por `draw_id`. Las fichas de 12 datasets de Hugging Face devuelven licencia CC BY 4.0. Sus enlaces figuran en los avisos, pero falta indicar de forma trazable los cambios realizados, incluidas fusiones, selección y rectificaciones, según [CC BY 4.0, artículo 3](https://creativecommons.org/licenses/by/4.0/legalcode.en#s3a).

**Cierre mínimo.** Identificar al proveedor original y documentar alcance y cambios, mantener los créditos exigidos, validar o sustituir cada lote dudoso y retirar el calificativo de verificación sin evidencia. No inferir una licencia sobre información ajena solo del descriptor del repositorio.

### C03 · El paquete distribuye literalmente las tasas retiradas

`W5/open_taxonomy_and_fx.json:3614–3942` contiene los valores históricos de `current_db_fx_local_per_usd`. Comparé los nueve no nulos con la respuesta original de ExchangeRate-API. Coinciden **9/9**, incluidos 33,043897 TWD y el antiguo EGP asignado a PS. Los campos de diagnóstico viajan dentro del tar y contradicen `docs/DATACARD.md:60` y `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md:13–15`. Son observaciones de la fuente, además de las conversiones indirectas de M02. Revisión de [condiciones de ExchangeRate-API](https://www.exchangerate-api.com/terms) y aplicación del veto explícito del proyecto. No extiendo automáticamente la restricción a cualquier magnitud derivada.

```python
from pathlib import Path
import json
R = Path("/Users/alejandrotreny/Proyectos/lottery")
p = Path("pipeline/collectors/agent_w5_rights_and_official_supplements")
fx = json.loads((p/"open_taxonomy_and_fx.json").read_text())["fx_replacement"]["target_currencies"]
old = json.loads((R/"data/raw/agent_global_registry/open_er_api_usd_latest.json").read_text())["rates"]
print([k for k,v in fx.items() if v["current_db_fx_local_per_usd"] is not None
       and v["current_db_fx_local_per_usd"] == old[v["current_db_currency_code"]]])
```

El catálogo distribuido sí usa las tasas públicas para AF, CU, GN, MM, PS, SO, TM, TW y VE. Cuba vale 24 en ambas fuentes. Buscar solo igualdad numérica daría un falso positivo allí. La selección de territorios y monedas de `pipeline/collectors/agent_global_registry/build_staged.py:575–655` aún parte de los insumos antiguos. `W5/01_fetch_open_taxonomy_and_fx.py:266–371` hereda `current_db_currency_code` y `pipeline/transform/remediation.py:345–418` no documenta una nueva derivación completa de esa columna. La ausencia de una URL antigua en el CSV no prueba independencia.

**Cierre mínimo.** Generar la taxonomía y divisa con referencias abiertas independientes y conservar esa correspondencia. Sacar los valores vetados del JSON distribuido y de las entradas auxiliares, revisar conversiones por año, aplicar una prueba al paquete entero y regenerar sus huellas.

### C04 · Once sorteos filipinos conservan la combinación correcta en el día equivocado

`pipeline/transform/remediation.py:1054–1069` ordena por combinación y fecha y descarta el registro posterior si cambia la fuente a uno o dos días de distancia. La prioridad temporal no acredita el día oficial. Si se filtra uno de los dos proveedores antes de ejecutar la regla, incluso puede reaparecer el evento incorrecto. En `R/data/raw/agent_apac_draws/ph/lottolens_verified_pcso_snapshot.csv:10897` y en `ph_lotto_642_2025-03-09_1` se publica el domingo 9. [PCSO registra el sábado 8](https://lottomatik.pcso.gov.ph/lotto-results/2025-03-08) con las mismas seis bolas 1, 10, 22, 30, 35, 40 y 75.293.682,40 PHP. Es el único `draw_id` de Core ausente de `local_full`.

```sql
SELECT DISTINCT d.game_id,d.draw_date,s.draw_date AS candidate,s.source_id
FROM draws d JOIN read_parquet('<R>/data/staged/*/draws.parquet',
                               union_by_name=true) s USING(game_id,main_numbers)
WHERE d.source_id='agent_apac_draws_ph_pcso_lottolens' AND d.source_id<>s.source_id
  AND abs(d.draw_date::DATE-s.draw_date::DATE)=1
  AND len(try_cast(d.main_numbers AS INT[]))=6 ORDER BY 1,2;
```

Usé el segundo proveedor para localizar candidatos y las páginas de resultados de PCSO para contrastar fecha, combinación e importe. Cada enlace apunta al día correcto.

|Juego|Fecha en el archivo → fecha de PCSO|
|---|---|
|`ph_lotto_642`|2023-08-02 → [03](https://lottomatik.pcso.gov.ph/lotto-results/2023-08-03), 2025-03-09 → [08](https://lottomatik.pcso.gov.ph/lotto-results/2025-03-08)|
|`ph_grand_lotto_655`|2025-02-07 → [08](https://lottomatik.pcso.gov.ph/lotto-results/2025-02-08), 2025-06-27 → [28](https://lottomatik.pcso.gov.ph/lotto-results/2025-06-28)|
|`ph_super_lotto_649`|2023-02-18 → [19](https://lottomatik.pcso.gov.ph/lotto-results/2023-02-19), 2023-05-06 → [07](https://lottomatik.pcso.gov.ph/lotto-results/2023-05-07)|
|`ph_ultra_lotto_658`|2023-05-06 → [07](https://lottomatik.pcso.gov.ph/lotto-results/2023-05-07), 2024-01-18 → [19](https://lottomatik.pcso.gov.ph/lotto-results/2024-01-19), 2024-02-08 → [09](https://lottomatik.pcso.gov.ph/lotto-results/2024-02-09), 2024-04-22 → [23](https://lottomatik.pcso.gov.ph/lotto-results/2024-04-23), 2024-08-01 → [02](https://lottomatik.pcso.gov.ph/lotto-results/2024-08-02)|

La diferencia neta entre las 3.049.139 filas locales y Core es 1.703.066. Las dos diferencias direccionales de IDs son 1.703.067 solo locales y una solo Core. Sumando las dos exclusiones documentadas se obtienen 1.702.991 + 76 = 1.703.067. La fila reintroducida explica por qué la resta simple no coincide.

**Cierre mínimo.** Validar el calendario y la fecha por juego contra fuentes admisibles, archivar la evidencia, corregir o aislar los once eventos y regenerar claves y análisis. Exigir una justificación para cada alta exclusiva de Core. No resolver un conflicto de fecha tomando por defecto el anterior.

## MAJOR

### M01 · Sigue divulgado un ganador particular y persisten edades

`docs/DATACARD.md:58` promete anonimización de nombres y edades. En el caso de Xi'an de 2004 se identifica con nombre y edad al participante perjudicado, ajeno a la función de acusado o cargo público. Una segunda anotación conserva la edad de un ganador de 2024. Evito reproducir identificadores personales. Localicé el contenido en los siguientes lugares.

- `data/curated/famous_cases_dossier.csv:36`, `data/staged/agent_w3_famous_cases_and_experiments/famous_cases_dossier.csv:18` y `pipeline/collectors/agent_w3_famous_cases_and_experiments/famous_cases_data.py:511–515`.
- `data/curated/historical_timeline.csv:283`, `data/staged/agent_history_culture/historical_timeline.csv:213` y `pipeline/collectors/agent_history_culture/timeline_data.py:1978`.
- `data/curated/jackpot_records.csv:83`, `data/staged/agent_w2_prize_structure_and_jackpots/jackpot_records.csv:83` y `pipeline/collectors/agent_w2_prize_structure_and_jackpots/build_jackpot_records.py:313`.
- Las tres tablas equivalentes en `data/curated/*.parquet` y `data/db/lottery_atlas.duckdb`.

```sql
SELECT case_id FROM famous_cases_dossier WHERE narrative_summary LIKE '%18-year-old rural farmer%';
SELECT event_id FROM historical_timeline WHERE event_id='2004_cn_china_xian_bmw_lottery_fraud_scandal';
SELECT record_id FROM jackpot_records WHERE notes LIKE '%28-year-old bought%';
```

**Cierre mínimo.** Corregir textos fuente, entradas y salidas, hacer revisión contextual de ganador, edad y ocupación en todas las lenguas, incluir controles anonimizados y verificar el tar final. Los ocho hashes existentes de `pipeline/validate.py:297–331` detectan los ocho casos anteriores. Una lista cerrada no detecta una persona distinta.

### M02 · Taiwán mezcla dos ejercicios, Hong Kong dos perímetros y la identidad fiscal admite céntimos

`pipeline/collectors/agent_w3_state_fiscal_capture/build_state_fiscal_capture.py:901–916,1047–1065` y `pipeline/transform/remediation.py:458–468,1460–1479`. Los datos de Taiwán en `data/curated/state_fiscal_capture.csv:18`, `tw_national_2024`, dicen 164.900 millones TWD de ventas y 36.700 de excedente. Coinciden por redondeo con 2025. El PDF `R/data/raw/agent_w3_game_profitability/tw_nta_2024.pdf`, las filas ROC 113 y 114 de `R/data/raw/agent_w4_macro_longitudinal_recession_panel/tw_mof_welfare_lottery_data.csv` y `operator_financials` sitúan 2024 en 132.140 y 29.200 millones, respectivamente. Se usa además el antiguo 33,043897 tanto para el flujo como para la base impositiva. Con el cambio anual aplicado en la tabla de operador, la transferencia de 2024 sería 909.470.326,97 USD frente a 1.110.643.820,25 publicados, una diferencia de **201.173.493,28 USD**. Es una sensibilidad sobre los importes redondeados, no un valor de sustitución certificado.

El cambio antiguo se recupera dividiendo 132.140.000.000 entre 3.998.923.008,38 en `data/curated/operators.csv:212` y `data/curated/game_profitability_economics.csv:155`. Se propaga a `data/curated/game_profitability_rankings.csv:28`. Revisar también `data/staged/agent_global_registry/operators.csv:154`, `data/staged/agent_w2_global_financials_ppp/operators.csv:41`, `data/staged/agent_w3_game_profitability/game_profitability_economics.csv:162` y `data/staged/agent_w3_state_fiscal_capture/state_fiscal_capture.csv:63`.

En `data/curated/operators.csv:113`, HKJC figura en 2025 con ventas de 320.300 millones HKD del grupo, 5.076 millones de premios de la estimación de Mark Six 2026 y ratio 54%. El cociente real de esos dos campos es 1,585%. Ver `pipeline/collectors/agent_apac_draws/03_build_metadata.py:174–190`. En `data/curated/state_fiscal_capture.csv:28` la base expresa 9.400 millones redondeados frente a 9.372 del informe. Este último redondeo explica 11,2 millones de diferencia en la asignación al 40%. Es de menor importancia que la mezcla de ejercicios en el catálogo.

```sql
SELECT operator_id,latest_fiscal_year,annual_sales_local/annual_sales_usd AS fx,
       100*annual_prizes_paid_local/annual_sales_local AS implicit_pct,overall_payout_ratio_pct
FROM operators WHERE operator_id IN ('hk_hkjc','tw_taiwan_lottery');
SELECT fiscal_year,gross_sales_local,good_causes_local,gross_sales_local/gross_sales_usd AS fx
FROM operator_financials WHERE operator_id='tw_taiwan_lottery' AND fiscal_year>=2023;
SELECT fiscal_id,gross_sales_usd,total_state_capture_usd,earmark_breakdown_notes
FROM state_fiscal_capture WHERE iso2 IN ('TW','HK');
SELECT capture_identity_status,count(*),
 countif(abs(components_sum_usd-total_state_capture_usd)>.005) AS cent_differences
FROM state_fiscal_capture GROUP BY 1;
```

El último cruce da 7/26 completas y 4/101 parciales con diferencias de un céntimo, incluida Colombia. La tolerancia implementada es de cinco céntimos. `exact_3_component_sum` no distingue igualdad y redondeo. La suma de los campos conocidos omite los ausentes. No demuestra que el impuesto desconocido sea cero.

**Cierre mínimo.** Alinear año, divisa, universo de ventas y partidas en todas las tablas, volver a calcular márgenes y clasificaciones y separar total observado, suma parcial y coincidencia con tolerancia. Publicar residuo y umbral con los datos.

### M03 · Dos probabilidades irlandesas incompatibles con las categorías 6/45

`pipeline/transform/remediation.py:1516–1531`, `data/curated/prize_tiers.csv` y `research/NOVEL_EMPIRICAL_STUDIES.md:44`. Los dos bombos son de 45 y el número de combinaciones es 8.145.060. Las primeras seis categorías concuerdan al redondear. Las dos restantes usan 47 y 108,62 donde corresponden **48,27560455 y 64,36747274**. La [tabla de Irish National Lottery](https://www.lottery.ie/game-information/lotto) publica 48 y 64 y una posibilidad total de premio de aproximadamente 1 entre 25,4. Las ocho notas siguen invocando reglas de 6/47.

```python
from math import comb
for m,b in [(6,0),(5,1),(5,0),(4,1),(4,0),(3,1),(3,0),(2,1)]:
    print(m,b,comb(45,6)/(comb(6,m)*comb(38,6-m-b)))
```

Hay seis ganadoras, un bonus y 38 bolas restantes. Manteniendo los pesos de premio publicados solo a efectos de sensibilidad, corregir las probabilidades mueve el porcentaje premiado de 3,3603% a 3,9370% y los dos Gini de 0,8437 y 0,99475 a aproximadamente 0,82993 y 0,99330. Sigue siendo una distribución parcial reescalada, con 79,6% asignado.

**Cierre mínimo.** Derivar las ocho categorías por combinatoria, contrastar precios, reserva y pesos con la edición vigente, corregir notas y recalcular el Estudio 1 y las tablas derivadas.

### M04 · El test de retardo uno altera la secuencia de sorteos intradía

`pipeline/analysis/run_statistics.py:233–255` ordena por rueda, fecha, número y clave textual. Cuando falta el número ignora la sesión o la hora. En Ontario la clave ordena la tarde antes del mediodía. En Virginia tampoco representa la secuencia horaria. Recalculé las intersecciones sucesivas dentro del régimen.

```sql
WITH x AS (
 SELECT regime_id,main_numbers::INT[] AS b,
 lag(main_numbers::INT[]) OVER (PARTITION BY regime_id ORDER BY draw_date,
   CASE WHEN game_id='ca_ontario_daily_keno'
        THEN CASE json_extract_string(extra_label,'$.session') WHEN 'midday' THEN 0 ELSE 1 END
        ELSE epoch(strptime(json_extract_string(extra_label,'$.draw_time'),'%I:%M %p')) END,
   draw_id) AS prev
 FROM draws WHERE is_primary_record AND game_id IN ('ca_ontario_daily_keno','us_va_cash_pop')
)
SELECT regime_id,count(*),sum(len(list_intersect(b,prev))),avg(len(list_intersect(b,prev)))
FROM x WHERE prev IS NOT NULL GROUP BY 1;
```

- Ontario, 9.185 sorteos. La media pasa de 5,728114 a 5,722234 y p de 0,440964 a 0,657820.
- Virginia, 21.486 sorteos. Las repeticiones pasan de 1.466 a 1.429 y p de 0,35716 a 0,92736.

Usé la media nula k²/N y varianza por par k²(N−k)²/[N²(N−1)] del propio programa. Ninguno de estos dos ejemplos cruza 0,05. La afirmación de orden cronológico sigue siendo falsa.

**Cierre mínimo.** Ordenar mediante fecha y hora o una secuencia por sesión documentada, excluir del contraste empates irresolubles, repetir la familia y BH y añadir un control donde el orden textual invierta el temporal.

### M05 · Ocho pares ghaneses se cuentan dos veces sin aclarar si son sesiones independientes

En `data/curated/draws.parquet` y `R/data/raw/agent_africa_mena_draws/gh_nla_past_winning.json` aparecen ocho pares con el mismo juego, día, etiqueta y secuencia física, y números de edición diferentes. Tres son de `gh_noon_rush`, dos de `gh_vag_590`, dos de `gh_monday_special` y uno de `gh_fortune_thursday`. El domingo 2026-03-22 las ediciones 999 y 191 de Monday Special comparten [5,12,23,34,45]. La 999 figura también el 2025-09-15. El [archivo de NLA](https://www.nla.com.gh/winning-numbers.html?draw=monday-special) y la copia local son los puntos que debe conciliar el editor.

```sql
SELECT game_id,draw_date,extra_label,main_numbers_drawn_order,list(draw_number)
FROM draws WHERE iso2='GH' AND is_primary_record
GROUP BY 1,2,3,4 HAVING count(*)>1;
```

Los 304 desajustes de día de la semana ya están señalados, pero la marca no demuestra que todos se deban a demora de publicación. Hay además 4.833 fechas marcadas como derivadas en juegos húngaros, población distinta.

**Cierre mínimo.** Conseguir comprobantes de sesión y número de edición, documentar las excepciones o aislar los pares pendientes de los análisis temporales y de independencia. La coincidencia por sí sola no justifica borrar una fila.

### M06 · La mejora automática de enlaces crea citas falsas

`pipeline/transform/build_database.py:1082–1129` sustituye una portada por un enlace profundo si el host ofrece un único candidato. Tres fichas de equipamiento de Quebec apuntan ahora al resultado de Banco de 2010. La cronología ghanesa de 1958 y cinco categorías de premio apuntan al endpoint de sorteos pasados. Compartir un host no verifica el hecho.

```sql
SELECT hardware_id,source_url FROM draw_hardware_and_rng
WHERE hardware_id IN ('hw_ca_quebec_49','hw_ca_quebec_extra','hw_ca_quebec_tout_ou_rien');
SELECT event_id,source_url FROM historical_timeline WHERE iso2='GH' AND year=1958;
SELECT count(*),count(DISTINCT host),count(DISTINCT host) FILTER(WHERE n_archived_manifest_files=0),
 sum(n_url_refs) FILTER(WHERE n_archived_manifest_files=0)
FROM read_csv_auto('data/curated/provenance_granularity_index.csv');
```

Con la definición de Opus sobre las 17 tablas con `source_url` comparables, excluida `macro_indicators_ppp`, 1.173 de 5.686 filas son portadas (20,63%). Hay 114/152 en gobernanza, 142/262 en equipamiento y 137/336 en precios. El índice contiene 2.017 pares tabla-host, 720 hosts y 394 sin archivo asociado, que representan 1.991 referencias. Tiene ejemplos de IDs y carece de campo SHA-256. `docs/DATACARD.md:53` promete una correspondencia que el fichero no materializa.

**Cierre mínimo.** Revertir las sustituciones no comprobadas, enlazar cada dato a un ID, hash y página, fila o versión cuando exista. Declarar los casos pendientes sin inventar precisión. Actualizar la descripción del índice.

### M07 · 3.809 valores de cofuentes autorizadas pierden el ID del aportante

`pipeline/transform/build_database.py:739–756,785–810` filtra antes de fusionar. Pasa el contraste de exclusiones de R01. El resultado solo conserva el identificador de la fila preferente, aunque un segundo proveedor entregue el dato económico. El paquete conserva esa versión fusionada en `data/staged/zenodo_core_draws/draws.parquet`.

```sql
WITH w AS (
 SELECT d.draw_id,d.game_id,
 bool_or(a.source_id=d.source_id) own,
 bool_or(split_part(s.url,'/',3)='huggingface.co' AND s.zenodo_tier<>'needs_review') hf
 FROM read_parquet('<R>/data/staged/*/draws.parquet',union_by_name=true) a
 JOIN draws d ON a.draw_id=d.draw_id AND a.jackpot_local=d.jackpot_local
 JOIN sources_manifest s ON a.source_id=s.source_id GROUP BY 1,2
)
SELECT game_id,count(*) FROM w WHERE NOT own AND hf GROUP BY 1;
```

La consulta da 2.412 importes de bote, repartidos entre EuroMillions 1.734, EuroDreams 327, Mega Millions 199 y Eurojackpot 152. Sustituyendo ambas referencias a `jackpot_local` por `jackpot_winners` se obtienen 1.397 recuentos, respectivamente 1.068, 327 y 2 en los tres primeros. Comprobé concordancia de bolas y bonus. Son celdas y pueden coincidir en un mismo sorteo. La coincidencia con Hugging Face no implica transferencia desde una fuente vetada. Sí impide atribuir el valor al proveedor que figura como único `source_id`.

**Cierre mínimo.** Publicar trazabilidad por campo o por bloque de atributos con identificadores de origen, clave de sesión y regla de selección. Exigir acuerdo de evento, bombos y moneda e incluir esos donantes en el control de derechos.

### M08 · Cuatro controles negativos adicionales no detienen el validador

`pipeline/validate.py:167–215,386–434`. Repetí cada mutación en una copia nueva de la base válida y ejecuté `PYTHONPATH=. python pipeline/validate.py --db "$COPY" --mode zenodo_core --skip-raw-check --no-report`. Todos los cambios SQL afectaron a una fila. Los siguientes cuatro casos terminaron con código 0 y cero fallos.

1. `UPDATE draws SET bonus_numbers='[]' WHERE draw_id='us_lotto_america_2026-03-23_1'` deja sin bola especial un régimen que la exige.
2. `UPDATE draws SET main_numbers='[1,1,1,1,1]' WHERE draw_id='us_lotto_america_2026-03-23_1'` acepta repeticiones en un tambor sin reemplazo.
3. `UPDATE countries SET fx_local_per_usd=8914.583233 WHERE iso2='GN'` restaura la cotización original. La lista numérica de comparación de GN, MM, SO y TM difiere de los cuatro valores históricos correspondientes del JSON.
4. Copiar solo `pipeline/` a un directorio nuevo con `shutil.copytree("pipeline",dest,ignore=shutil.ignore_patterns("draw_host_rights_audit.json"))`, ejecutar allí el mismo validador contra una copia sin cambios. La condición `if ra_p.exists()` omite el control al faltar el fichero.

**Cierre mínimo.** Requerir el archivo de decisiones, validar cardinalidad y unicidad según el régimen y excepciones documentadas, contrastar las tasas contra los insumos abiertos aprobados y automatizar estos cuatro controles junto a los que sí fallan. Mantener el control de procedencia antes del empaquetado. Una reconstrucción desde el Parquet ya fusionado no prueba la selección desde los 16 ficheros de entrada locales.

### M09 · El contrato de dígitos puede producir un número ganador equivocado

`docs/CODEBOOK.md:188–191` y `docs/DATA_SCHEMA.md:194–196` dicen que `main_numbers` preserva el orden posicional. En 125.015 filas de 18 juegos de dígitos difiere del orden de extracción entregado. En `au_super_66_1986-11-08_1` se publica [0,2,3,9,9,9] en esa columna, [2,9,0,9,9,3] en la de extracción y `290993` en el billete. El número verdadero sigue siendo recuperable mediante los otros campos.

```sql
SELECT count(*),count(DISTINCT game_id)
FROM draws JOIN games USING(game_id)
WHERE mechanic_family='digits_draw'
 AND try_cast(main_numbers AS INT[])<>try_cast(main_numbers_drawn_order AS INT[]);
SELECT main_numbers,main_numbers_drawn_order,ticket_number_str
FROM draws WHERE draw_id='au_super_66_1986-11-08_1';
```

**Cierre mínimo.** Fijar y probar el campo posicional de referencia por mecánica, conservar ceros iniciales y sincronizar el contrato, las salidas y los consumidores estadísticos. Comprobar también los casos sin orden físico conocido.

### M10 · La explicación de las exclusiones y la cobertura de verificación son incorrectas

`pipeline/analysis/generate_findings_report.py:235` y `research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md:13` atribuyen los 1.695 sorteos fuera del análisis a muestras de menos de 20 o reglas de parada. En realidad **1.668 son de `hu_joker_r01`**, billetes de seis dígitos con `main_numbers` vacío que omite `pipeline/analysis/run_statistics.py:513–527`. Solo 27 corresponden a muestras pequeñas. El campo `n_excluded_out_of_regime` no registra exclusiones positivas en esta versión de Core.

```sql
SELECT d.regime_id,count(*),countif(nullif(d.main_numbers,'') IS NULL),
 countif(len(d.ticket_number_str)=6)
FROM draws d LEFT JOIN draw_statistics s USING(game_id,regime_id)
WHERE d.is_primary_record AND s.regime_id IS NULL GROUP BY 1 ORDER BY 2 DESC;
```

`docs/DATACARD.md:15` afirma cobertura integral de la ventana para Banco. `research/WAVE4_NEW_ANOMALIES_FORENSICS.md:20–30,143` documenta 3.653 resultados de diez años escogidos frente a 7.305 de la anomalía de 1994–2013. El acuerdo sobre las claves comunes no descarta errores en los años sin comprobar, dependencia entre fuentes o cambios en la mecánica. La cifra ucraniana usa evidencia local fuera de Core.

También en `research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md:109–114` el control histórico de LONACI resta 1.602 y mantiene 7.511. El criterio vigente deja 9.113 − 1.385 = 7.728, χ² corregido 79,042 y p = 0,7660. El resultado cualitativo se mantiene. Filtrar `game_id='ci_loto_bonheur_5_90' AND is_primary_record AND json_extract_string(extra_label,'$.bucket')='standardDraws' AND json_extract_string(extra_label,'$.draw_name') NOT ILIKE '%digital%'`. Separar explícitamente esa serie de la antigua.

**Cierre mínimo.** Derivar y publicar motivos de exclusión por régimen. Analizar Joker con su campo posicional verificado o justificar su exclusión. Ajustar la ficha y las conclusiones de Wave 4 a las ventanas realmente comparadas y distinguir análisis locales de resultados reproducibles con el tar.

## MINOR

### N01 · El CSV normaliza cinco nulos de texto y una exportación auxiliar varía a precisión de máquina

`docs/CODEBOOK.md:8` explica la convención. Con `force_not_null` para texto y normalizando los nulos de texto a cadena vacía en la comparación se alcanza paridad completa. No se conserva por sí sola la distinción SQL en `data/curated/countries.csv` (JG, `notable_annual_event`), `games.csv` (`gb_premium_bonds`, `record_jackpot_currency` y `record_jackpot_date`) y `operators.csv` (`gb_nsandi`, `associations` y `annual_sales_currency`). Son cinco celdas en tres filas. En esas columnas conviven un nulo y, en el mismo orden, 48, 115, 468, 25 y 123 cadenas vacías. Ejemplo reproducible con `SELECT countif(notable_annual_event IS NULL),countif(notable_annual_event='') FROM countries` y la lectura del CSV tipada. No hay discrepancia numérica en las 27 tablas.

`data/curated/conscious_selection_by_sphere.csv` presenta una diferencia absoluta máxima aproximada de 5,71 × 10⁻¹⁵ al comparar columnas numéricas por esfera entre A y C. No afecta las conclusiones. **Cierre mínimo.** Usar marcador reversible para nulos si se promete identidad estricta, declarar el alcance de la equivalencia del CSV y fijar redondeo o tolerancia de coma flotante para auxiliares.

### N02 · El inventario de exclusiones reconstruido muestra ceros

`pipeline/package_zenodo_core.py:128–150` repone el inventario local. `pipeline/transform/build_database.py:1412` y `pipeline/transform/remediation.py:1686–1693` lo generan desde entradas ya filtradas en la reconstrucción. Ejecutar en A y C lo siguiente.

```sql
SELECT count(*),countif(n_draws_excluded>0),sum(n_draws_excluded)
FROM read_csv_auto('data/curated/zenodo_core_excluded_draw_sources.csv');
```

A da 634, 552 y 1.702.991. C da 634, 0 y 0. Los 552 recuentos entregados cuadran por ID con la base local. `remediation_log.json` sí coincide exactamente. **Cierre mínimo.** Tratar el inventario como evidencia de origen, separarlo del diagnóstico de reproducción y marcar como no observables los recuentos que el usuario no puede recalcular con Core.

### N03 · Quedan afirmaciones y rótulos obsoletos

- `W5/draw_host_rights_audit.json:109–110` aún da siete repositorios GitHub por autorizados con MIT/ISC. `docs/CODEBOOK.md:11` conserva esas licencias entre las de sorteos Core. `docs/THIRD_PARTY_NOTICES.md:17` enumera estados como California y Arizona que no aparecen como proveedores activos de sorteos. Replicar con `grep -nE 'MIT|ISC|California|Arizona' docs/{CODEBOOK,THIRD_PARTY_NOTICES}.md` y el recuento por host de C01.
- `research/NOVEL_EMPIRICAL_STUDIES.md:130–159` muestra el tamaño anterior a retirar celdas unitarias y los tamaños finales, con varios `nan` literales. Falta hacer explícita la resta del modelo condicionado. Ver `grep -nE 'singleton|nan' research/NOVEL_EMPIRICAL_STUDIES.md`. En `data/curated/lottery_gini_index.csv` la etiqueta `exact_full_pool` incluye `sg_toto` y `br_lotofacil` con 99,16% y 99,21%. El umbral del 99% no equivale por sí solo a cobertura completa.

**Cierre mínimo.** Generar los resúmenes de licencias desde las decisiones vigentes y los IDs activos, publicar ambos recuentos de celdas unitarias, sustituir valores ausentes por una indicación explicada y documentar el umbral y el tratamiento del remanente en el Estudio 1.

## VERIFIED PASS · Evidencia positiva y límites

### Identidad del artefacto y reconstrucción

- `R/release/lottery-atlas-zenodo-core-v1.0.0.tar.gz` pesa **88.682.757 bytes**. SHA-256 `66c8440de47a28839318c8a01fa5a6f22ab1362f26166c3f7e798cff2c746a88` idéntico al solicitado y al fichero contiguo `lottery-atlas-zenodo-core-v1.0.0.tar.gz.sha256`. Inventario previo a la extracción de 415 miembros regulares únicos, 144.440.840 bytes, sin rutas inseguras, enlaces ni miembros adicionales. Único fichero fuera de la lista, `CHECKSUMS.sha256`. Verificados **414/414** en la extracción y en `R/release/zenodo_core_v1.0.0/`.
- Extraje el archivo en `/tmp/audit_v2_noa/`. Entorno nuevo macOS arm64 con Python 3.12.14 y solo pip 25.0.1 antes de instalar. `pip install -r requirements.txt` y `pip check` terminaron con código 0, sin incompatibilidades. En `C` copié únicamente `pipeline/` y `data/staged/`. No existían `research/`, `data/curated/` ni una base previa. Ejecuté literalmente las siete órdenes del README. **7/7 con salida 0**.

```sh
PYTHONPATH=. python pipeline/transform/build_database.py --mode zenodo_core --out-dir .
PYTHONPATH=. python pipeline/analysis/run_statistics.py
PYTHONPATH=. python pipeline/analysis/run_novel_studies.py
PYTHONPATH=. python pipeline/analysis/generate_findings_report.py
PYTHONPATH=. python pipeline/analysis/run_wave3_studies.py
PYTHONPATH=. python pipeline/analysis/run_wave4_studies.py
PYTHONPATH=. python pipeline/validate.py --mode zenodo_core --skip-raw-check
```

- **27 tablas, 1.367.759 filas**, incluidas 291 de `draw_statistics`, 12.016 de `ball_frequencies` y 110 de `terminaciones_statistics`. Igualdad exacta de multiconjuntos, con orden de columnas y multiplicidad, en DuckDB entregada, Parquet y DuckDB reconstruida. CSV igual bajo la convención de `CODEBOOK.md:8`. N01 detalla por qué no afirmo igualdad SQL estricta de los nulos de texto. Ninguna comparación usa solo totales, muestras o sumas hash. La diferencia inversa se obtiene de las cardinalidades y la diferencia directa con duplicados. Este es el control ejecutado, con `<C>` sustituido por la ruta de reconstrucción.

```python
import duckdb
db = duckdb.connect("data/db/lottery_atlas.duckdb", read_only=True)
db.execute("SET threads=4")
db.execute("SET memory_limit='4GB'")
db.execute("ATTACH '<C>/data/db/lottery_atlas.duckdb' AS rebuilt (READ_ONLY)")
tables = [x[0] for x in db.execute("""SELECT table_name FROM information_schema.tables
 WHERE table_catalog=current_database() AND table_type='BASE TABLE'""").fetchall()]
assert len(tables)==27
for t in tables:
    schema = {x[0]:x[1] for x in db.execute(f"DESCRIBE {t}").fetchall()}
    vs = [x for x in schema if schema[x]=='VARCHAR']
    cols = ','.join(f"""coalesce("{x}",'')""" if x in vs else f'"{x}"' for x in schema)
    file = f"data/curated/{t}.csv"+('.gz' if t=='draws' else '')
    csv = f"""read_csv('{file}',header=true,auto_detect=false,columns={schema!r},
              delim=',',quote='"',escape='"',nullstr='',force_not_null={vs!r})"""
    for src in [f'rebuilt.main.{t}', f"read_parquet('data/curated/{t}.parquet')", csv]:
        assert [x[0] for x in db.execute('DESCRIBE SELECT * FROM '+src).fetchall()]==list(schema)
        left = cols if src==csv else '*'
        a,b = [db.execute('SELECT count(*) FROM '+x).fetchone()[0] for x in (t,src)]
        miss = db.execute(f"SELECT count(*) FROM (SELECT {left} FROM {t} EXCEPT ALL SELECT * FROM {src})").fetchone()[0]
        assert (miss,b-a+miss)==(0,0), (t,src,miss,b-a+miss)
print(len(tables))
```

- `data/curated/remediation_log.json` y `data/curated/provenance_granularity_index.csv` idénticos byte a byte. Presentes `build_origin_audit_log.json` (1.346.074 → 1.346.073 y 76 exclusiones canadienses) y `terminaciones_statistics.parquet`. Los cinco Markdown generados se reproducen byte a byte. El log de origen procede de la construcción completa. No se genera a partir del subconjunto.
- 24 claves primarias y 42 relaciones sin huérfanos. Cero asignaciones de régimen faltantes, fechas fuera de intervalo y valores numéricos fuera de los límites comprobados. Cero colisiones observadas de bonus del mismo bombo y repeticiones indebidas de bolas de matrices en los datos vigentes. Verifiqué de forma separada los 1.939 ficheros locales del manifiesto, sus tamaños y SHA-256, 2.760.627.715 bytes y cero conflictos de nivel para el mismo hash. El comando de validación del tar por sí solo omite esa prueba.
- La base contiene 1.346.073 sorteos, 1.344.688 primarios, 215 juegos y 33 jurisdicciones del 1939-01-07 al 2026-12-22. Hay 152.317 recuentos de ganadores presentes en 19 jurisdicciones. En 15 de 248 IDs activos, `record_count` difiere del resultado final. En Veikkaus, por ejemplo, son 709 de origen y 1.017 finales. El número de países del catálogo no es cobertura de los sorteos.

### Independencia de aportantes y aplicación mecánica de 1 + B

Abrí la base Core de solo lectura y comparé las 16 tablas de staging **del repositorio**, incluidas las excluidas, contra los ocho campos de R01. El resultado es una lista vacía por campo. También contrasté bolas principales y cobertura de fuentes. Esta prueba detecta valores respaldados exclusivamente por proveedores retenidos para revisión. No demuestra el origen original de toda fuente intermediaria. M07 complementa esa prueba con los donantes elegibles.

```python
import duckdb
c = duckdb.connect("data/db/lottery_atlas.duckdb",read_only=True)
for col in ("main_numbers_drawn_order", "jackpot_winners", "jackpot_local",
            "bonus_numbers", "draw_number", "extra_label", "ticket_number_str",
            "total_prize_pool_local"):
    print(col, c.execute(f"""
      WITH w AS (
        SELECT d.draw_id, d.game_id, split_part(s.url,'/',3) AS host,
          bool_or(a.source_id=d.source_id) OVER (PARTITION BY d.draw_id) AS own,
          bool_and(s.zenodo_tier='needs_review') OVER (PARTITION BY d.draw_id) AS held
        FROM read_parquet('/Users/alejandrotreny/Proyectos/lottery/data/staged/*/draws.parquet', union_by_name=true) a
        JOIN draws d ON a.draw_id=d.draw_id AND a.{col}=d.{col}
        JOIN sources_manifest s ON a.source_id=s.source_id
        WHERE nullif(d.{col}::varchar,'') IS NOT NULL)
      SELECT host,game_id,count(DISTINCT draw_id) FROM w
      WHERE NOT own AND held GROUP BY ALL ORDER BY 3 DESC
    """).fetchall())
```

- `W5/draw_host_rights_audit.json` cubre los 886 IDs distintos del universo original sin duplicados y con URL coincidente. 188 oficiales, 64 abiertos y 634 excluidos. Entre los utilizados, 188 oficiales y 60 abiertos en 49 hosts. Cero filas sin decisión admisible tanto en `draws` como en el único `data/staged/zenodo_core_draws/draws.parquet`. Los metadatos de fuentes excluidas se conservan para explicar la exclusión.
- Cero filas de `daowa89/lottery-archive`, `pawn002/lotto-research`, `MRJonam91/millionday`, `erseler/scrap-superloto`, `federicodiluca/la-scimmia-vince` y `vietvudanh/vietlott-data` en ambos productos. Solo LottoLens permanece entre las fuentes directas de GitHub. Revisé los CSV de `R/data/raw/agent_w3_global_draws_deepening_a/canada_lottizen/`. Los ficheros `western_extra_draws.csv` y `western_pick_{2,3,4}_draws.csv` tienen 19 casos cada uno de LotteryExtreme o LotteryGuru. Cero de las 76 claves originales de juego, fecha y resultado sobreviven.
- Los dominios vetados de OH, MI, FL, SD, NC, CO, CT, ID, NJ, MUSL y WA aportan cero sorteos a Core en todas las oleadas frente a 415.443 locales. El filtro debe hacerse por URL efectiva, no por jurisdicción. Permanecen OR, DC, GA, LA, NM, WY, RI, VT, WI, DE, ME, MS y PA con `public_facts_only` y 466.785 filas. [MBNet declara CC0 para sus bases](https://www.mbnet.com.pl/bazy-losowan), 40.823 sorteos. Las cuestiones de autorización de C01 y C02 subsisten.
- En `data/staged/agent_global_registry/countries.csv` (224 filas) y `countries` (225 con JG) no encontré URLs antiguas de mledoze o ExchangeRate-API. Las nueve tasas de sustitución coinciden con el archivo del Tesoro al 2026-09-30. AF 65,15, CU 24, GN 8.795, MM 3.669,5, PS en ILS 3,074, SO 568, TM 3,491, TW 31,864 y VE 621,465. Revisión de nombres bilingües de 222 territorios con Banco Mundial o M49 y tratamiento específico de Taiwán. Los cocientes de `operator_financials` de TW en 2023–2025 son 31,1525, 32,1066 y 31,1663, coherentes con `R/data/raw/agent_w4_macro_longitudinal_recession_panel/bis_fx_twd_annual.csv:42–44`. No hay 33,043897 en esas tres observaciones. C03 y M02 explican las excepciones fuera de esa tabla.

### Seguridad, privacidad y pruebas negativas

Analicé los 196 Python del paquete y los 14 archivos Python de los colectores W5 locales. Revisé cadenas, asignaciones y usos de credenciales, cabeceras, claves de API, secretos de acceso y contraseñas. OH, RI y GA usan variables del entorno. No usé credenciales ni repetí la autenticación o adquisición remota. La conclusión sobre secretos se limita al barrido estático.

Barrí los **414 ficheros** de la lista. Para texto y código usé contenido completo y decodificación de URL, para gzip el texto descomprimido y para Parquet y DuckDB todas las columnas de texto, incluidas las vistas de la base. Probé las huellas frente a siete casos de `git show 121bdfb:data/curated/jackpot_records.csv` y al caso de Texas de `git show b90f148:pipeline/collectors/agent_w4_cultural_civic_media_deep_museum/famous_cases_w4_data.py`. Los ocho controles positivos originales activan sus respectivas huellas y ninguna de esas identidades aparece en el depósito. El validador protege un token y siete pares con SHA-256, sin incrustar los nombres. La revisión contextual adicional encontró M01 y por tanto **falla la garantía general de anonimización**.

|Prueba en copia temporal|Salida observada|
|---|---:|
|`bonus_numbers='[99]'` en `us_lotto_america_2026-03-23_1`|1|
|Insertar el nombre histórico protegido de Texas en `jackpot_records.notes` de `us_powerball_2022-11-07` mediante parámetro, sin imprimirlo|1|
|Cambiar la fecha del sorteo de Lotto America al martes 2026-03-24|1|
|`PYTHONPATH=. python pipeline/transform/build_database.py --mode zenodo_core --staged-dir "$EMPTY" --out-dir "$NEW"` con entrada vacía y salida nueva|1|

Son controles de rechazo satisfactorios. Los cuatro casos de M08 pasaron indebidamente.

### Sorteos, metadatos y estudios

- `us_lotto_america_2026-03-24_1` y `us_co_cash_5_2001-12-25_1` ausentes de ambas bases. Colorado queda además fuera por política. En Core hay 2.770 filas con grupo compartido, 1.385 grupos, exactamente un primario por grupo y ningún secundario sin grupo. En local son 31.337 filas y 15.552 grupos, también con un primario.
- Recalculé desde `R/data/raw/agent_w2_europe_draws_expansion/enrichment/veikkaus_eurojackpot_2012_2026.json.gz` la fecha en Helsinki, bolas y estrellas ordenadas y boletos de la categoría 1 mediante `shareCount`. Concordancia **1.017/1.017**, con 172 recuentos positivos. `eu_eurojackpot_2017-02-10_1` tiene 2, igual que el récord. Los 22.569.528 € del récord son la parte húngara. La columna de bote del sorteo da 44 millones anunciados y requiere conservar esa distinción. De los 192 récords, 81 coinciden, 103 faltan en Core, cinco carecen de recuento y tres declaran distinto alcance o categoría.
- Polonia antes de 2014-02-01 tiene 432 positivos marcados y 4.997 valores ausentes. Nueva Jersey antes de 2015-03-09 tiene 129 y 3.207 en local. Este último juego no está en Core. El Estudio 3 excluye `reported_positive_only_era`. Las tres ausencias de bonus de MegaDice están señaladas como ausentes en origen.
- `us_de_play_4` y `us_tristate_pick_3` tienen año 1980 y primeros regímenes desde 1980-01-11 y 1980-11-10. `ca_quebec_la_mini` tiene 900.000 posibilidades, `lt_keno` 408.074 como denominador redondeado y `sk_loto_5_35_r01` empieza en 1995-01-01. En Irlanda `ie_lotto_r06` establece 6/45 más 1/45 del mismo bombo. La coherencia interna de fechas catalogadas no acredita por sí sola el primer día histórico de cada matriz.
- Estudio 1, `pipeline/analysis/run_novel_studies.py:188–236`. 59 distribuciones por fondo, 20 tablas fijas, 12 parciales reescaladas y una enumeración condicionada. El Niño conserva masa de premio de 14.000.000 €, 36,709% de aciertos y Gini de premiados y de todos los billetes de 0,4422 y 0,79522. Esta realización determinista está condicionada a la configuración elegida de terminaciones y coincidencias. No estima por sí sola el promedio de todas las configuraciones posibles.
- Estudio 2, `research/NOVEL_EMPIRICAL_STUDIES.md:73`. 104 de 283 juegos y 315 de 494 regímenes fechados pertenecen al subconjunto con reformas. Son denominadores diferentes y reproducibles.
- Estudio 3. Partí de 97.453 sorteos primarios elegibles y 62 pares con al menos 100 sorteos y 25 positivos. Elegí el par de mayor tamaño por juego y comparé las claves con `data/curated/conscious_selection_by_game.csv`. Diferencia simétrica vacía. Reestimé seis regresores con efectos de juego, régimen y año en una misma celda, eliminando celdas unitarias antes de estimar, con corrección de leverage HC3 de las indicadoras y agrupación por juego. Los coeficientes del porcentaje de bolas entre 1 y 31 y los tamaños concuerdan con `data/curated/conscious_selection_by_sphere.csv`.

|Grupo|Juegos|Incluye ceros, antes → después|Solo positivos, antes → después|Coeficientes, total y positivos|
|---|---:|---:|---:|---:|
|Europa|17|34.508 → 34.506|13.366 → 13.364|0,24067 y 0,38080|
|Anglopacífico|13|30.639 → 30.639|9.356 → 9.355|0,26491 y 0,36739|
|Asia oriental y sudoriental|1|1.796 → 1.796|1.134 → 1.134|0,61807 y 0,63598|
|Total|31|66.943 → 66.941|23.856 → 23.853|Sin estimación conjunta aquí|

En Europa p agrupado por juego es 0,035879 y 0,072184, respectivamente. El segundo contraste no cruza 0,05. Singapur es una única serie y no permite inferencia entre juegos. El filtro por régimen común funciona.

### Análisis económico y contraste estadístico

- Leí visualmente `R/data/raw/agent_w4_macro_longitudinal_recession_panel/hk_hkjc_ar_2425.pdf`, página PDF 273, y `hk_hkjc_ar_2526.pdf`, página 270. En millones HKD, ventas, premios y suma de gravamen más fondo son 8.562 / 4.624 / 3.425 en 2024, 8.993 / 4.856 / 3.597 en 2025 y 9.372 / 5.061 / 3.749 en 2026. Las asignaciones estatutarias 5.060,88 y 3.748,8 de 2026 redondean a los importes del informe. `operator_financials` concuerda. M02 afecta al catálogo y a la captura fiscal.
- Recalculé en decimal `R/data/raw/agent_w3_state_fiscal_capture/co_coljuegos_loterias_sales_2024.json` y `co_coljuegos_loterias_transfers_2024.json` quitando los símbolos monetarios y separadores. 180 filas de ventas, 899.127.026.000 COP. 8.628 registros de transferencias para los códigos 1, 2, 3, 5 y 9, 254.733.731.995 COP. A 4.071 COP por USD son 220.861.465,49 y 62.572.766,40 USD. Cociente **28,33%**.
- El cruce de ámbito de `v_country_economics` y `state_fiscal_capture` conserva 39 ámbitos puros con bandera falsa y 12 mixtos con bandera verdadera en 82 filas nacionales. Dejé separados 19 casos sin bandera en esas categorías, 11 con base de ingresos netos de juego y el caso de Italia, con ventas de lotería y retención mixta. JM figura como mixto. IT figura sin mezcla de ventas y con `pure_lottery_with_blended_winner_tax` en fiscalidad. Se excluye de la clasificación pura. Su 20,24% con retención y 15,50% sin ella miden magnitudes distintas. Las 82 filas nacionales suman 104.399.186.751,27 USD entre ejercicios, y las 45 estatales de EE. UU. 29.657.386.000,00 USD. Se reproducen las cifras publicadas con los insumos actuales, sujeto a M02. Los cocientes superiores al 100% de Sisal 2023 y Missouri 2019 tienen explicaciones de reservas y desfases en las notas. Los dos ejercicios de Quebec usan ingresos netos de juego como base.
- Wave 3 contiene 26 experimentos naturales y 24 referencias con sintaxis DOI. En Wave 4 hay 37 registros agregados de no cobrados, 24 con importe USD. Los 17 no estadounidenses suman 1.081.584.894,46 USD y `uncl_agg_us_national` aporta 2.040.000.000 USD. Excluidos 401.387.152,49 de subtotales estadounidenses, quedan **3.121.584.894,46 USD**. Es una suma de importes disponibles con periodos heterogéneos.
- Recalculé los cuatro ajustes Benjamini–Hochberg desde los p-valores. Diferencia máxima de q de 2,22 × 10⁻¹⁶. Rechazos al 5% de 5/291 para el contraste principal, 0/52 de bonus, 3/280 de suma y 0/211 temporales. Cuatro indicadores principales y dos de bonus advierten de frecuencias esperadas pequeñas. Los avisos no retiran esos casos de BH. Replicar el ajuste no valida la aproximación asintótica de cada cola. El problema de secuencia M04 se refiere a los p-valores de entrada. Las terminaciones de Tailandia en el segundo régimen emplean 47 resultados. El registro suelto anterior no se agrega a ese régimen.

### P09 y P10 · Informes, enlaces y archivos

Comprobé `README.md`, las cinco guías de `docs/` y los nueve informes de `research/`. Los 38 enlaces relativos revisados resuelven a un destino existente. Contrasté nombres, tipos, recuentos y completitud de 620 campos en las 27 tablas y cinco vistas del código de datos. Ninguna definición contiene únicamente un guion largo. Revisé versión 1.0.0, fecha de lanzamiento declarada 2026-12-22 y la distinción de código MIT y contribución propia CC BY 4.0 en `CITATION.cff`, `LICENSE` y `.zenodo.json`. Los 343 registros multimedia contienen metadatos y enlaces, entre ellos 173 BY-SA. No se entregan bytes de imágenes o PDF originales ni columnas de resúmenes editoriales en los CSV bibliográficos.

|Informe de `research/`|Contraste y alcance|
|---|---|
|`DATA_COMPLETENESS_AUDIT.md`|Idéntico tras reconstruir. El PASS se refiere a las comprobaciones programadas. M08 demuestra su límite.|
|`NOVEL_EMPIRICAL_STUDIES.md`|Idéntico. Tres estudios contrastados arriba. M03 y N03.|
|`STATISTICAL_AND_COMPARATIVE_FINDINGS.md`|Idéntico. 1.342.993 observaciones analizadas de 1.344.688 primarias. M04 y M10.|
|`WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md`|Idéntico. 177 de 291 regímenes con datos de equipo, 109 juegos, 25 jurisdicciones y 907.395 sorteos. M02 y M06.|
|`WAVE4_GRAND_FINALE_SYNTHESIS.md`|Idéntico. 594 observaciones país-año, 44 economías, 1973–2026. Agregado de no cobrados sin duplicar partes estatales.|
|`HISTORICAL_AND_ACADEMIC_SYNTHESIS.md`|Subconjunto W1, 361 hitos, 77 jurisdicciones, 198 fechas exactas y 41 enlaces DOI. 91 publicaciones y 11.454 citas registradas en esa instantánea.|
|`FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md`|Expansión W2 de 296 IDs de publicación, 294 DOI, 249 artículos, 38 preprints y nueve de otros tipos. El punto histórico de 612.146 sorteos, 166 juegos y 47 jurisdicciones no se puede reconstruir únicamente desde Core.|
|`WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`|Contraste con archivos locales de China, Lituania y Letonia y con filas digitales de LONACI. M10 separa dos definiciones de control.|
|`WAVE4_NEW_ANOMALIES_FORENSICS.md`|Repetí la unión estricta por fecha y sesión cuando procede en los cuatro archivos secundarios. Los recuentos cuadran, pero M10 limita la interpretación.|

En `R/data/raw/agent_w5_rights_and_official_supplements/` y los archivos forenses locales contrasté 962/962 resultados de Daletou, 961 resultados SSQ en la ventana comparable con p = 0,71457, 1.252 de Jėga y 6.549 de Letonia con χ² corregido 438,33. LONACI digital de 2023 en adelante da 5.412 y χ² = 342,80, o 6.242 al añadir 830 sesiones de fin de semana. Cuando el juego está excluido se necesita `R/data/db/lottery_atlas.duckdb` para estos controles. Las ventanas elegidas tras inspección son exploratorias.

En los cuatro archivos de Wave 4 hay 22.388 claves disponibles, 22.283 comunes y 22.280 coincidencias exactas sobre 429.046 campos. Ontario 7.964/7.966, Spiel 77 1.278/1.278, Banco 3.653/3.653 y Ucrania 9.385/9.386. Quedan dos discrepancias de Ontario y una ucraniana. Esta última serie requiere la base local. Estos resultados no establecen causalidad ni independencia entre los proveedores.

## Decisión de depósito

**NO-GO para el SHA-256 auditado.** Primero resolver la base de uso por fuente, retirar los valores vetados y el contenido personal, y corregir los eventos filipinos. Después conciliar los ejercicios y los regímenes de premio, reparar el orden de las sesiones, validar los pares ghaneses y restablecer la procedencia de los hechos. Regenerar las tablas y los informes, ejecutar los controles negativos reforzados y volver a verificar un archivo nuevo con su propio hash. Los resultados positivos de instalación e integridad permiten reutilizar ese procedimiento para el siguiente candidato. No constituyen autorización de publicación.
