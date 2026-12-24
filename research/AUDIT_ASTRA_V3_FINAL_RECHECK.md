# Lottery Atlas v1.0.0 · Reevaluación independiente previa a Zenodo

**VERDICT: NO-GO**

**No depositar este archivo.** Dos operadores que exigen permiso escrito para reutilizar contenido aportan 11.082 sorteos. Otras 2.539 filas canadienses conservan la misma etiqueta de procedencia que motivó la retirada de MegaDice. También persisten un riesgo de identificación, una prueba temporal mal ordenada y una sobreestimación de la verificación independiente de Banco. Las 27 tablas sí se reproducen íntegramente.

**Balance del 24 de diciembre de 2026** · **7/17 cerrados**, **10 parciales** y **2 hallazgos nuevos**. Quedan **3 críticos, 7 mayores y 2 menores**. Conservo la gravedad de V2 para cada expediente parcial. Exijo su criterio de cierre completo, incluidas las entradas distribuidas y las afirmaciones que acompañan al dato. Los defectos nuevos se cuentan una sola vez. La decisión aplica la política de admisión de Core. El alcance jurídico de una cláusula sobre hechos aislados requiere una valoración separada.

**Objeto** · SHA-256 `25ddcbf813ca8108c46d87003729a8e1e3f18d25e0faa1b4cff19a8b44899886`, 55.772.647 bytes. Repositorio en `a9ba8eef89c3497194a512c99b6dd8b3b4174939`. Leí primero `research/AUDIT_ASTRA_V2_FINAL_GO_NOGO.md`. Audité el tar extraído, una reconstrucción independiente y los datos de origen y `local_full` en solo lectura. Las rutas relativas siguientes corresponden al tar salvo indicación. `W5` designa `pipeline/collectors/agent_w5_rights_and_official_supplements/`.

## Cierre de los 17 hallazgos

|ID|Estado|Resultado comprobado|
|---|---|---|
|C01|PARCIAL|886/886 decisiones y 25/25 fichas fechadas. WestLotto y Lotto Jordan requieren permiso escrito. Brightstar merece revisión específica.|
|C02|PARCIAL|Se retiraron las 4.683 filas solicitadas y LottoLens. Sobreviven 2.539 filas etiquetadas `lottonumbers`. Las 12 fichas indican cambios, con créditos por completar.|
|C03|PARCIAL|Cero apariciones de las ocho tasas retiradas. Persiste una dependencia circular en la asignación país–moneda.|
|C04|CERRADO|Cero IDs exclusivos de Core. Los 11 eventos filipinos coinciden con PCSO en fecha y combinación.|
|M01|PARCIAL|Cero coincidencias de los nueve controles históricos. Persisten datos que permiten identificar a particulares.|
|M02|PARCIAL|Las cuatro tablas finales y los residuos pasan. Una fila distribuida de HKJC aún mezcla ejercicios.|
|M03|PARCIAL|Probabilidades corregidas. El fondo y los pesos de Irlanda siguen en conflicto con las reglas vigentes.|
|M04|PARCIAL|Ontario y Virginia pasan. Maine cambia de significación nominal. Quedan sesiones mal ordenadas o sin resolver.|
|M05|CERRADO|Cero pares primarios repetidos en Ghana. Las ocho segundas observaciones quedan aisladas.|
|M06|CERRADO|Cero enlaces erróneos en las nueve referencias señaladas. Los 3.472 pares de ejemplo ID–hash son correctos.|
|M07|CERRADO|304 campos de 152 sorteos concuerdan con un donante admisible en EUR. El control automático tiene un defecto independiente, X01.|
|M08|PARCIAL|Solo 6/7 ensayos requeridos devuelven error. Una edad aislada pasa inadvertida.|
|M09|CERRADO|Cero discrepancias de posición en 395.004 sorteos Core y 1.624.006 Full de tipo `digits_draw`.|
|M10|PARCIAL|Joker, 17 sorteos sin contraste y LONACI corregidos. La ventana de Banco tiene 2.923 verificaciones internas.|
|N01|CERRADO|Cero diferencias de multiconjunto, cero nulos de texto y variación auxiliar inferior a la tolerancia declarada.|
|N02|CERRADO|Los tres diagnósticos se reproducen byte por byte. Los dos archivos de origen se distinguen de los reconstruibles.|
|N03|PARCIAL|Pasan los rótulos y controles solicitados. El nuevo desglose de las 35 licencias GitHub aún asigna una de ellas al grupo equivocado.|

## Integridad y reproducción

Desde la raíz del proyecto, con un directorio temporal exclusivo, seguí esta secuencia equivalente. Las siete órdenes proceden literalmente del README y se pueden inspeccionar en el fichero temporal de comandos.

```sh
R="$PWD"
T=$(mktemp -d /tmp/atlas-recheck.XXXXXXXX)
F="$R/release/lottery-atlas-zenodo-core-v1.0.0.tar.gz"
A="$T/lottery-atlas-zenodo-core-v1.0.0"
C="$T/clean"
export PYTHONDONTWRITEBYTECODE=1 TMPDIR="$T"
shasum -a 256 "$F"
cat "$F.sha256"
tar -tzf "$F" > "$T/paths"
tar -xzf "$F" -C "$T"
cd "$A"
shasum -a 256 -c CHECKSUMS.sha256
"$(uv python find 3.12)" -m venv "$T/venv"
. "$T/venv/bin/activate"
pip install -r requirements.txt && pip check
mkdir -p "$C/data"
cp -R pipeline "$C/"
cp -R data/staged "$C/data/"
grep '^PYTHONPATH=' README.md > "$T/commands"
test "$(wc -l < "$T/commands")" -eq 7
cd "$C"
bash -ex "$T/commands"
```

El hash coincide con el encargo y el fichero contiguo. **415/415** verificaciones internas correctas. De 416 ficheros, solo el propio `CHECKSUMS.sha256` queda fuera del listado. Sin rutas de escape, brutos ni directorio web. Python 3.12.14, DuckDB 2.0.1, dependencias válidas. De las siete órdenes, 7/7 devolvieron 0. La validación no encontró huérfanos en 42 relaciones, sorteos sin régimen ni bolas fuera de rango. Verifiqué además tamaño y SHA-256 de los **1.939** originales locales del manifiesto, 2.760.627.715 bytes, cero desacuerdos.

**N01.** En `A`, con `d` conectado a `data/db/lottery_atlas.duckdb` en solo lectura y la base de `C` adjunta como `regen`, contrasté tipos, orden, cabeceras y los dos sentidos de `EXCEPT ALL`. El lector conserva los campos de texto vacíos como tales. Ninguna sustitución posterior de nulos. Núcleo de la comparación reproducible para las 27 tablas y 806.104 filas, 81 comparaciones con diferencia cero.

```python
for (t,) in d.execute("""SELECT table_name FROM information_schema.tables
 WHERE table_catalog=current_database() AND table_type='BASE TABLE'""").fetchall():
    cols = dict(x[:2] for x in d.execute(f"DESCRIBE {t}").fetchall())
    vs = [k for k,v in cols.items() if v == "VARCHAR"]
    assert not any(d.execute(f"SELECT count(*) FROM {t} WHERE {k} IS NULL").fetchone()[0] for k in vs)
    p = "data/curated/" + t
    f = p + (".csv.gz" if t == "draws" else ".csv")
    csvq = f"""read_csv('{f}',header=true,auto_detect=false,columns={cols!r},
              delim=',',quote='"',escape='"',nullstr='',force_not_null={vs!r})"""
    for s in [f"regen.{t}", f"read_parquet('{p}.parquet')", csvq]:
        for a,b in [(t,s),(s,t)]:
            assert d.execute(f"SELECT count(*) FROM (SELECT * FROM {a} EXCEPT ALL SELECT * FROM {b})").fetchone()[0] == 0
```

Las cinco celdas señaladas de `JG`, `gb_nsandi` y `gb_premium_bonds` son cadenas vacías en la propia base. Los cinco informes regenerados coinciden byte a byte. En `conscious_selection_by_sphere.csv` la diferencia máxima es 8,33 × 10⁻¹⁶, inferior a 10⁻¹³.

**N02.** `cmp "$A/data/curated/$f" "$C/data/curated/$f"` da igualdad para `remediation_log.json`, `provenance_granularity_index.csv` y `zenodo_core_excluded_draw_sources.csv`. En el último, las 747 filas llevan `not_observable_in_core_subset` y recuento vacío. En `build_origin_excluded_draw_sources.csv` las 747 llevan `observed_in_local_full_build`, 664 positivas, suma 2.255.036 y cero diferencias por ID frente a Full. `build_origin_audit_log.json` conserva 789.421 → 789.420, la baja de Lotto America y 4.683 exclusiones canadienses. El cero de `excluded_source_ids_with_draws_in_input` se refiere a la entrada ya filtrada. Los totales originales se recuperan del CSV de origen.

### M08 y X01 · Pruebas sobre copias desechables

Cada ensayo partió de una copia independiente. Para los cinco primeros actualicé exactamente una fila. Para el sexto copié `pipeline/` omitiendo solo `W5/draw_host_rights_audit.json`. Desde la raíz de cada copia usé `PYTHONPATH=. python pipeline/validate.py --db "$COPY" --mode zenodo_core --skip-raw-check --no-report`. Para el séptimo usé `PYTHONPATH=. python pipeline/transform/build_database.py --mode zenodo_core --staged-dir "$EMPTY" --out-dir "$NEW"`.

|Ensayo|Alteración|Salida|
|---|---|---:|
|1|`draws`, `draw_id='us_powerball_1992-04-22_1'`, `bonus_numbers='[999]'`|1|
|2|Mismo ID, `bonus_numbers='[]'`|1|
|3|Mismo ID, `main_numbers='[1,1,1,1,1]'`|1|
|4|`UPDATE countries SET fx_local_per_usd=8914.583233 WHERE iso2='GN'`|1|
|5|`UPDATE jackpot_records SET notes='28-year-old' WHERE record_id='us_powerball_2022-11-07'`|**0**|
|6|Falta el JSON de derechos|1|
|7|Directorio de entradas vacío|1|

`pipeline/validate.py:367–377` exige una palabra concreta después de la edad. También acepta `The winner was a 28-year-old.` y rechaza `28-year-old winner`. En otra copia, `bonus_numbers='[6,6]'` para `eu_eurojackpot_2012-03-23_1` devuelve 0. Exigir unicidad dentro de cada bombo sin reemplazo. En el Core real no hay tales duplicados en los bombos múltiples homogéneos. Las 27 igualdades de La Primitiva son entre complementario y reintegro, bombos diferentes.

**X01 nuevo · MAYOR.** En ese Eurojackpot probé por separado `jackpot_currency='USD'`, `supplemental_source_ids=''` y `supplemental_source_ids=replace(supplemental_source_ids,'agent_w2_europe_draws_expansion_hf_eurojackpot','agent_global_registry_worldbank_countries')`. Los tres devuelven 0. `validate.py:395–415` comprueba existencia y la marca del manifiesto. Admite una fuente demográfica como donante del bote. Contrastar campo, evento, divisa e ID con los originales al empaquetar y conservar evidencia verificable para la reconstrucción.

## Derechos y trazabilidad

### C01 · Los 25 hosts efectivos

`SELECT split_part(url,'/',3) h, count(DISTINCT source_id), count(*) FROM draws JOIN sources_manifest USING(source_id) GROUP BY 1 ORDER BY 3 DESC` da 137 IDs directos, 138 con el donante. Contrasté `W5/draw_host_rights_audit.json` con los 16 Parquet originales mediante `read_parquet('data/staged/*/draws.parquet',union_by_name=true)` en el repositorio. Son 3.854.413 entradas y 886 IDs distintos, sin omisiones ni URL discordantes. Hay 747 excluidos, 68 oficiales y 71 abiertos admisibles. Los 25 hosts activos tienen `checked_urls` no vacío y fecha 2026-12-24.

Cero filas de los 33 hosts oficiales excluidos presentes en el inventario (41 dominios con alias), `www.datos.gov.co` o los 35 repositorios GitHub, incluido LottoLens PH. Las 24 bajas de hosts son 22 oficiales, GitHub y Colombia. Crucé también por juego y fecha los CSV originales de `agent_w3_global_draws_deepening_a/canada_lottizen/` con el Parquet distribuido y DuckDB. Cero coincidencias para las 19 filas restringidas de cada uno de Western Extra y Pick 2/3/4, y cero para las 4.607 de MegaDice hasta 2026-07-03. Quedan 164 de MegaDice desde 2026-07-04.

Revisé el 24 de diciembre las páginas del operador o de su administración, incluidas las correspondientes a las API de proveedores. Los tres primeros corresponden a fuentes abiertas. En las otras 22 distingo el alcance observado y las limitaciones de acceso. Una consulta parcial, una portada o el silencio de un aviso dejan pendiente la autorización.

|Host|IDs|Sorteos|Fuente consultada y alcance|
|---|---:|---:|---|
|huggingface.co|54|184.185|[Colecciones CC BY 4.0](https://huggingface.co/datasets/lottizen/canada-lottery-draw-history). Ver C02.|
|data.ny.gov|8|86.897|[Open NY](https://data.ny.gov/download/77gx-ii52/application/pdf). Reutilización abierta. Evitar equipararla automáticamente a dominio público.|
|www.mbnet.com.pl|7|40.823|[Bases de resultados](https://www.mbnet.com.pl/bazy-losowan). CC0 expresa.|
|www.palottery.pa.gov|7|95.252|[iLottery](https://www.pailottery.com/terms-and-conditions/). Restricciones de cuenta y sistema, incluidos datos. Alcance sobre API pública pendiente. Acceso directo limitado, texto indexado.|
|www.brightstarlottery.it|1|77.704|[Disclaimer, párrafo final](https://www.brightstarlottery.it/informative/disclaimer). **Consentimiento escrito** para copiar textos y gráficos publicados en páginas, con excepción personal. Aclarar el ZIP.|
|www.delottery.com|4|59.793|[Privacidad](https://www.delottery.com/Privacy-Policy). Sin regla específica de resultados localizada.|
|wilottery.com|6|58.530|[Privacidad](https://wilottery.com/privacy). Registros públicos, sin licencia específica localizada.|
|vtlottery.com|4|52.269|[Disclaimer](https://vtlottery.com/about/disclaimer). Exactitud y validación. Política estatal secundaria con HTTP 403.|
|www.veikkaus.fi|6|32.626|[Condiciones](https://www.veikkaus.fi/fi/sopimusehdot). Contenido dinámico parcial, API sin resolver.|
|nmlotterydynamic.sks.com|7|30.862|[Aviso de New Mexico](https://www.nmlottery.com/wp-content/uploads/2020/12/legal-disclaimer_07_31_18.pdf). Garantías, enlaces y formularios. Sin veto específico al CSV localizado.|
|bet.szerencsejatek.hu|5|20.616|[Impresszum](https://bet.szerencsejatek.hu/impresszum). Identificación y datos técnicos.|
|wordpresswebapi.azurewebsites.net|9|17.041|[Loterías de PR](https://loteriasdepuertorico.pr.gov/) y [Hacienda](https://hacienda.pr.gov/condiciones-de-uso). Consentimiento previo en el portal departamental. Alcance de la API pendiente.|
|www.westlotto.de|3|10.741|[Impressum](https://www.westlotto.de/footer/impressum.html). **Permiso escrito para reutilizar cualquier parte del contenido.**|
|api.oregonlottery.org|3|7.422|[Legal](https://www.oregonlottery.org/about/legal/). Privacidad y redes sociales. Sin regla específica de API localizada.|
|api.norsk-tipping.no|3|7.127|[Condiciones de cliente](https://www.norsk-tipping.no/bli-kunde/no/kundevilkaar-og-spilleregler). Alcance de API sin resolver.|
|www.mainelottery.com|1|3.647|[About](https://www.mainelottery.com/about/). Copyright general. [Política estatal](https://www.maine.gov/portal/policies.html) con HTTP 403.|
|loto.mk|1|1.600|[Reglas](https://loto.mk/RulesOfGame). Sin cláusula de reutilización específica localizada.|
|prod.game-data.gambytservices.com|1|709|[Wyoming, §3](https://wyolotto.com/terms-and-conditions). Restricción de la aplicación. Alcance sobre resultados web pendiente.|
|www.dhlottery.co.kr|1|346|[Condiciones](https://www.dhlottery.co.kr/trms/home) y [texto](https://www.dhlottery.co.kr/trms/selectTrms.do). Propiedad intelectual general.|
|lottojordan.com|1|341|[Condiciones, art. 7](https://lottojordan.com/en/about). **Consentimiento previo escrito para el contenido del sitio** que aloja los [resultados](https://lottojordan.com/en/results).|
|lutrijars.com|1|300|[Contacto](https://lutrijars.com/kontakt/). Portada con HTTP 403, copyright en texto indexado.|
|www.jogossantacasa.pt|1|248|[Resultados](https://www.jogossantacasa.pt/web/SCCartazResult/lotClass). Copyright general y condiciones de tarjeta.|
|loterianacional.com.ni|1|163|[Resultados](https://loterianacional.com.ni/sorteo/). Reserva general de derechos.|
|www.lnb.gob.sv|1|153|[Listas](https://www.lnb.gob.sv/servicios/lista-de-premios/). HTTP 403, texto indexado sin licencia concluyente.|
|prociegosysordos.org.gt|1|25|[Resultados](https://prociegosysordos.org.gt/resultados/). Conexión interrumpida, índice sin aviso concluyente.|

El JSON resume Jordania como mera privacidad y Brightstar como solo marcas. Ambos resúmenes omiten cláusulas relevantes. Los [archivos de WestLotto](https://www.westlotto.de/service/downloads/downloads.html) permiten descarga, pero no localicé permiso de redistribución de las tres series, entre ellas `de_spiel_77`, uno de los tres rechazos principales tras BH. El [archivo italiano](https://www.lotto-italia.it/lotto/estratti-ruote) permite consultar el [ZIP](https://www.brightstarlottery.it/STORICO_ESTRAZIONI_LOTTO/storico.zip). Su tratamiento merece decisión explícita por separado. Documentar la base de uso por archivo o sustituir o apartar las fuentes antes de afirmar que todas están libres de restricciones en `.zenodo.json:6`, `docs/DATACARD.md:56` y los avisos.

### C02 · Procedencia bajo la licencia de Hugging Face

Las 12 fichas en sus revisiones fijadas y la API de Hugging Face declaran CC BY 4.0. `docs/THIRD_PARTY_NOTICES.md:50–65` indica cambios para 12/12. Consulté `https://huggingface.co/datasets/{dataset}/raw/{sha}/README.md` con los pares de `huggingface_datasets`. En diez casos ya había cambiado la revisión actual. Según [CC BY 4.0 §3(a)](https://creativecommons.org/licenses/by/4.0/legalcode.en#s3a), conviene conservar también la identificación solicitada de manera razonable. Los enlaces a los repositorios no reproducen expresamente los créditos que solicitan [Lottizen y las agencias](https://huggingface.co/datasets/lottizen/canada-lottery-draw-history/blob/512d1f0765b9b4b4d1be6345af17ab6f0d096ef4/README.md), [Lotto Predictions en nueve fichas](https://huggingface.co/datasets/lottopredictions/eurojackpot-results/blob/ea229c27a5e3e6961079097f4802bb2d0bb63b20/README.md), [Lotto Tayo](https://huggingface.co/datasets/lottotayo/pcso-lotto-results/blob/f5882f6f15973391d1ec57956abd1966d63c8f82/README.md) y [HuayReview](https://huggingface.co/datasets/huayreview/thai-lottery-results/blob/ab3766c7aa4551af548aecb7a5319be17f77a6dc/README.md). Incorporarlos directamente evitaría ambigüedad.

```sql
SELECT game_id,count(*),min(draw_date),max(draw_date)
FROM draws
WHERE json_extract_string(try_cast(extra_label AS JSON),'$.upstream_feed')='lottonumbers'
GROUP BY 1;
```

**Ontario 49** conserva 1.692 de 1.740 filas, 2010-04-07 a 2026-07-01. **Lottario** conserva 847 de 871, 2010-04-03 a 2026-06-27. Repetí la consulta en `data/staged/zenodo_core_draws/draws.parquet` y cotejé `ca_ontario_49_draws.csv` y `ca_lottario_draws.csv` de `data/raw/agent_north_america/` por fecha, seis números y bonus. Coinciden las 2.539. `pipeline/transform/remediation.py:254–263` restringe solo Western y MegaDice. Aplicar idéntico criterio a los dos lotes. La etiqueta común está demostrada. Para atribuirla al dominio de [estas condiciones, §3.1](https://ca.lottonumbers.com/terms-and-conditions), falta confirmar el proveedor. En las 9.676 filas de Lotto Tayo figura PCSO. Los otros diez conjuntos carecen de campo de origen por fila que permita descartar intermediarios.

### C03 · Barrido de tasas y linaje de divisas

Leí los 416 ficheros, incluido el gzip descomprimido, 28 Parquet, 27 tablas y cinco vistas volcadas con DuckDB. Apliqué decodificación URL/HTML, NFKC y búsqueda literal de `66.938277|8914.583233|2095.752097|53.931851|571.262252|3.499994|33.043897|948.4638` con puntos escapados. **Cero coincidencias.** Sí aparecen `open.er-api.com` y `mledoze` en recetas, código, manifiestos, documentación y decisiones de sustitución. Ambas fuentes originales están excluidas en el manifiesto. Cero referencias en `countries`.

Contrasté los nueve cambios con `us_treasury_rates_of_exchange_2025_2026.json`, 2026-09-30. AF 65,15, CU 24, GN 8.795, MM 3.669,5, **PS ILS 3,074**, SO 568, TM 3,491, TW 31,864 y VE 621,465. El valor de PS coincide con `Israel-Shekel`. Las medias anuales de `bis_fx_twd_annual.csv` para 2023–2025 son 31,1525, 32,1066 y 31,1663.

Hay coincidencia de nombres abiertos EN/ES donde constan en W5 (222), tanto en entradas como en finales. Los códigos de moneda existen en `iso4217_list_one.xml`. Sin embargo, `pipeline/collectors/agent_global_registry/build_staged.py:582,623–641` selecciona entidades y monedas desde `mledoze`. `W5/01_fetch_open_taxonomy_and_fx.py:228,268–288,332,350,368,471` lee `curr` de la base anterior y lo copia salvo PS. El XML se usa para contar entradas. `remediation.py:418–466` vuelve a aplicar el mapa. La sustitución íntegra declarada en `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md:15` exige derivar y verificar independientemente las parejas país–moneda y documentar excepciones. Este defecto de procedencia no demuestra una infracción de ODbL.

## Contrastes de datos y de los estudios

### C04, M05, M06, M07 y M09 · Controles que cierran

Ejecuté estas consultas en Core con `ATTACH '/Users/alejandrotreny/Proyectos/lottery/data/db/lottery_atlas.duckdb' AS loc (READ_ONLY)`.

```sql
SELECT count(*) FROM draws ANTI JOIN loc.draws USING(draw_id);
SELECT count(*) FROM draws a JOIN loc.draws b USING(draw_id)
WHERE (a.game_id,a.draw_date,a.main_numbers,a.bonus_numbers)
 IS DISTINCT FROM (b.game_id,b.draw_date,b.main_numbers,b.bonus_numbers);
SELECT game_id,draw_date,extra_label,main_numbers_drawn_order,count(*)
FROM loc.draws WHERE iso2='GH' AND is_primary_record GROUP BY 1,2,3,4 HAVING count(*)>1;
SELECT hardware_id,source_url FROM draw_hardware_and_rng
WHERE hardware_id IN ('hw_ca_quebec_49','hw_ca_quebec_extra','hw_ca_quebec_tout_ou_rien');
SELECT event_id,source_url FROM historical_timeline WHERE iso2='GH' AND year=1958;
SELECT tier_id,source_url FROM prize_tiers WHERE iso2='GH';
SELECT d.game_id,k.key,json_extract_string(k.value,'$') sid,count(*)
FROM draws d,LATERAL json_each(nullif(d.supplemental_source_ids,'')) k GROUP BY 1,2,3;
SELECT count(*),countif(main_numbers IS DISTINCT FROM main_numbers_drawn_order)
FROM draws JOIN games USING(game_id) WHERE mechanic_family='digits_draw';
```

- **C04.** Las dos primeras devuelven 0. De 3.049.139 sorteos Full quedan fuera 2.259.719, exactamente 2.255.036 + 4.683. Verifiqué cada combinación contra las páginas diarias de [PCSO](https://lottomatik.pcso.gov.ph/lotto-results/2025-03-08), sustituyendo la fecha final. En Full, cero filas en las fechas erróneas de `remediation.py:268–278` y una por evento correcto. Para 6/42, 2023-08-03 y 2025-03-08. Para 6/55, 2025-02-08 y 2025-06-28. Para 6/49, 2023-02-19 y 2023-05-07. Para 6/58, 2023-05-07, 2024-01-19, 2024-02-09, 2024-04-23 y 2024-08-02.
- **M05.** Ghana conserva 5.449 primarios de 5.457. Los 15.560 grupos compartidos de Full con más de una fila tienen un único primario. Identificar como histórico el control de `research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md:117`. Su p = 0,26660 usa las 5.457 observaciones. Con primarios obtengo 0,28275.
- **M06.** Tres máquinas de Quebec, el hito de Ghana de 1958 y cinco premios vuelven a portadas. El índice declara su granularidad por tabla y host en `docs/DATACARD.md:49`. Son 2.017 pares y 720 hosts. De ellos, 394 carecen de archivo asociado y representan 1.991 referencias. Comparé por posición `sample_manifest_source_ids` y `sample_manifest_sha256` contra el manifiesto. El índice por dominio sigue sin acreditar cada hecho individual.
- **M07.** Hay 1.096.382 entradas locales para las claves Core y 306.101 claves con varias filas. Comparé nueve campos susceptibles de fusión por `draw_id` y fuente. Las únicas aportaciones identificadas son `jackpot_local` y `jackpot_currency`, 152 cada una, de `agent_w2_europe_draws_expansion_hf_eurojackpot`, `open_cc` admitido. Cero discrepancias de fecha, juego, bolas principales, extras, importe o EUR. En Full las 172 transferencias de importe tienen moneda presente y coincidente.
- **M09.** Repetí la última consulta sobre `loc.draws` y `loc.games`. Cero errores en 44 y 151 juegos, respectivamente. Contrasté también las cadenas de boleto, respetando separadores y prefijos o sufijos de grupo. `hu_joker_r01` figura en `draw_statistics` con 1.668 sorteos, 170 con cero inicial.

### M01 · Privacidad

Validé los nueve controles SHA-256 de `validate.py` contra versiones anteriores obtenidas con `git show` en `121bdfb`, `b90f148` y `98defe1`. En el barrido completo no reaparecen entre 252.161 palabras y pares distintos. Revisé además contexto de edades, nombres y profesiones en varias lenguas. No encontré las edades denunciadas ni la profesión del ganador coreano de 2003. El control por patrones no certifica anonimato universal.

En `data/curated/jackpot_records.csv:53` siguen juntos profesión específica, municipio, fecha e importe de un ganador único, también en las entradas, el generador y las demás salidas. En `unclaimed_prizes_and_payout_rules.csv:45` se identifica a un reclamante civil y en `cultural_traditions_catalog.csv:45` a un menor histórico con edad y circunstancia vulnerable. Estos dos últimos casos no acreditan ganadores. También figura una pareja públicamente conocida de una peña ganadora en `historical_timeline.csv:289`. Los ejemplos exceden la excepción de autoridades y acusados que anuncia `docs/DATACARD.md:54`. Minimizar la información desde el origen, delimitar la afirmación pública y volver a revisar el paquete. Se omiten todos los nombres.

### M02 y M03 · Importes y premios

- **Taiwán.** Contrasté `tw_nta_2024.pdf`, p. 1, con `operators`, `operator_financials`, `state_fiscal_capture` y `game_profitability_economics` en las partidas aplicables. FY2024, 132.140 y 29.200 millones TWD a 32,1066, equivalentes a 4.115.664.691,99 y 909.470.326,97 USD.
- **Hong Kong.** Revisé `hk_hkjc_ar_2425.pdf`, p. 273, y `hk_hkjc_ar_2526.pdf`, p. 270. Mark Six 2025 registra 8.993/4.856/3.597 millones HKD y 54,0/40,0 %. `hk_national_2026` registra 9.372 millones a 7,7971, equivalentes a 1.201.985.353,53 USD. En `data/staged/agent_apac_draws/operators.csv:6` el ejercicio 2025 todavía tiene premios y aportaciones en USD de 650.769.230,77 y 482.051.282,05, exactamente los del cálculo provisional de 2026 en `operator_financials.csv:20`. La fila final usa 622.795.654,79 y 461.325.364,56. Corregir también el texto y la entrada. Unificar la precisión de las ventas de 2025 en rentabilidad y operadores, 1.153.380.003,21 frente a 1.153.377.537,80 USD.
- **Identidad fiscal.** `SELECT capture_identity_status,count(*),countif(abs(capture_identity_residual_usd)>=0.005) FROM state_fiscal_capture GROUP BY 1` devuelve 19 exactas sin infracciones, 7 completas con redondeo, 97 parciales y 4 parciales con redondeo.
- **Irlanda.** Recalculé las ocho categorías con `C(45,6)/(C(6,m)·C(38,6−m−b))` para `m` aciertos y `b` indicador de bonus. `ie_lotto_t07` = 48,275605 y `t08` = 64,367473. Cero textos `6/47` en `prize_tiers`. Las [reglas oficiales, edición 10, §5(3), pp. 11–12](https://cdn1.lottery.ie/uploads/ISSUE_10_PLI_RULES_LOTTO_6_OF_45_SEP_2026_fc4b49ec77.pdf#page=11) dan 52,15 % de ingresos para premios. `games` y el Estudio 1 usan 54 %. Del fondo total corresponden 7,94 % y 5,96 % a las dos últimas categorías, frente a 6,8158 % y 5,1119 %. El 6,16 % de 5 + bonus es un mínimo del fondo mutuo, equivalente al 5,30 % esperado del total. Aplicar una base común a las ocho categorías y separar la reserva del 20,40 % antes de recalcular los Gini publicados de 0,8299 y 0,9933.

### M04 · Secuencia temporal

Revisé los regímenes con contraste de retardo y más de un registro diario, 15 en Core y 78 en Full antes de separar ruedas. Para cada par consecutivo del mismo régimen conté la intersección. Usé media teórica `k²/N`, varianza `k²(N−k)²/[N²(N−1)]` y contraste normal bilateral. Para Maine, la numeración consecutiva 1021–4667 confirma el [horario oficial](https://www.mainelottery.com/games/CashPOP.shtml).

```sql
WITH x AS (
 SELECT main_numbers::INT[] b,lag(main_numbers::INT[]) OVER
 (ORDER BY draw_date,draw_number::INT) p FROM draws
 WHERE regime_id='us_me_cash_pop_r01' AND is_primary_record)
SELECT count(p),sum(len(list_intersect(b,p))) FROM x;
```

|Serie y orden independiente|Intersecciones / pares|p publicada → recalculada|
|---|---:|---|
|Core Ontario Daily Keno, mediodía antes de tarde|52.553 / 9.184|0,65782049 → 0,65782049|
|Full Virginia Cash Pop, `strptime(json_extract_string(extra_label,'$.draw_time'),'%I:%M %p')`|1.429 / 21.485|0,92735979 → 0,92735979|
|Core Maine Cash Pop, número de sorteo|213 / 3.646|**0,68710929 → 0,04591209**|
|Full Maine, cinco sesiones del horario|283 / 4.666|0,76494802 → 0,09951743|
|Full Carolina del Norte, [reglas §H](https://nclottery.com/Content/Docs/Cash_Pop_Rules_11-14-24.pdf#page=2)|263 / 3.826|0,83758774 → 0,60713006|

`pipeline/analysis/run_statistics.py:50–56,82–106,292–315` deja Brunch y Suppertime después de Night Owl en 729 días de Core. Así obtiene 237 repeticiones. Corrigiendo solo Maine, `research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md:18` pasa de 1 a 2 de 123 nominales y sigue en 0 tras BH. En `hu_skandinav_lotto_r01` se omiten los empates internos de 1.419 días pero los extremos de 1.418 pares entre días dependen de `draw_id`. Exigir secuencia completa documentada o excluir también las transiciones afectadas. En Full se detecta además cobertura horaria parcial en 209 fechas de LONACI.

### M10 y N03 · Informes tras las exclusiones

El resumen de **789.420** primarios, 129 juegos, 21 códigos, 1939-01-07 a 2026-12-22 y 109.494 sorteos con ganadores registrados en 13 códigos concuerda. `SELECT regime_id,count(*) FROM draws ANTI JOIN draw_statistics USING(regime_id) WHERE is_primary_record GROUP BY 1` deja 15 en `fi_lotto_r04` y uno en cada uno de `pr_loteria_tradicional_r01` y `th_glo_lottery_r01`, todos por debajo de 20. Quedan 789.403 en 174 regímenes de 128 juegos. Recalculé BH por familia con `scipy.stats.false_discovery_control`. Diferencia máxima 1,11 × 10⁻¹⁶ para los p publicados. Rechazos de principales, extras, suma y retardo de 3/174, 0/40, 2/169 y 0/123.

**Banco.** El JSON local de doble fuente permite reproducir el corte exacto.

```python
import json
from pathlib import Path
p = Path("data/raw/agent_w4_complete_hardware_participation_prices/ca_quebec_banco_verified_years.json")
q = json.loads(p.read_text())["draws"]
print(len(q),sum("1994" <= dt[:4] <= "2013" for dt in q),sorted({dt[:4] for dt in q}))
```

Concuerdan 3.653/3.653 combinaciones archivadas. Solo **2.923/7.305** pertenecen al intervalo 1994–2013, en 1994, 1995, 2000, 2005, 2008, 2010, 2012 y 2013. Las otras 730 son de 2015 y 2018. Corregir `docs/DATACARD.md:15` y `research/WAVE4_GRAND_FINALE_SYNTHESIS.md:208`. Matizar también `WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md:231` y la conclusión de verificación completa de `WAVE4_NEW_ANOMALIES_FORENSICS.md:19,30,132–143`. El contraste histórico se mantiene, χ² = 176,8901. Para Banco, Ontario, Spiel 77 y Ucrania reproduje 22.280 coincidencias de 22.283, con dos discrepancias de Ontario y una de Ucrania.

**LONACI Classic.** En Full, `game_id='ci_loto_bonheur_5_90' AND is_primary_record AND json_extract_string(extra_label,'$.bucket')='standardDraws' AND json_extract_string(extra_label,'$.draw_name') NOT ILIKE '%digital%'` da 7.728, χ² corregido 79,04156 y p = 0,766004. Wave 3 distingue el cálculo antiguo de 7.511.

**Rótulos.** Las 57 filas `exact_full_pool` alcanzan el 100 % y superan el mínimo de 99,9 %. Hay 20 tablas fijas, una enumeración condicionada, 14 aproximaciones y 15 exclusiones. El Estudio 3 informa de 40.763 → 40.761 y 10.943 → 10.940, sin estimación asiática. `rg -n '\b(nan|None)\b' research/*.md` encuentra solo el inicio de frase inglés “None of…” en `FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md:24`. Cero marcadores de ausentes, cero hosts fantasma CA/AZ y cero referencias obsoletas a siete MIT/ISC en `CODEBOOK.md`.

**N03 residual.** `W5/draw_host_rights_audit.json:20` suma seis MIT/ISC, LottoLens y 28 sin licencia o GPL. `Counter((r['spdx_id'],r['data_excluded_by_license']) for r in audit['github_repos'].values())` da 26 sin identificador, 1 GPL, 1 CC BY documental, 5 MIT y 1 ISC sin exclusión expresa, más **1 MIT que excluye expresamente los datos**. Son 27 sin identificador o GPL. El último MIT debe figurar por separado como en `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md:9`. No afecta al filtrado.

### X02 nuevo · MENOR · Metadatos y alcance del depósito

`CITATION.cff` y `.zenodo.json` coinciden en versión 1.0.0, fecha 2026-12-22 y licencia de la compilación. Corregir la descripción de 82 jurisdicciones soberanas, que incluye HK y PR, y la afirmación de depuración íntegra. `LICENSE:6–13` deja sin alcance explícito los 110 ficheros de `data/staged/` y extiende MIT a todo `pipeline/`, incluidos JSON de datos. Distinguir código, datos propios y materiales de terceros. La URL de [código citada](https://github.com/aleetreny/lottery-atlas) devolvió HTTP 404 en GET anónimo durante la revisión. Esto puede deberse a visibilidad privada. El `AGENTS.md` empaquetado coincide con la copia de trabajo, difiere de `git show HEAD:AGENTS.md` y remite en su línea 16 a documentación web ausente. El tar incorpora al menos un cambio posterior al commit indicado.

## Decisión

**NO-GO para el SHA-256 examinado.** Resolver primero derechos y procedencia por fuente, minimizar datos personales y reparar los controles negativos. Alinear después las entradas económicas, los premios, los horarios y las ventanas verificadas. Regenerar el paquete y repetir todo el contraste con su nuevo hash, incluidas las cuatro familias estadísticas si cambia la selección. No se publicó ni se modificó el candidato.

STATUS: COMPLETE
