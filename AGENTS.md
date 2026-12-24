# AGENTS.md — Protocolo Maestro para Agentes (`lotteries-of-the-world`)

Este repositorio aloja **Loterías del mundo**, el repositorio global de datos históricos, culturales, económicos y de sorteos históricos de loterías nacionales del mundo, preparado para publicación científica abierta en **Zenodo** y con una web estática que lo explora entero (`web/`).

## Reglas de Oro (Innegociables)

1. **Cero datos inventados o sintéticos:** Todo registro de sorteo, cifra financiera, fecha histórica, tasa fiscal o enlace de fuente debe provenir de una fuente primaria o verificable (API oficial, portal de datos abiertos, informe anual WLA/EL/operador, archivo histórico oficial, Wikipedia/Wikidata verificada, repositorio abierto con licencia comprobable). Si un dato no existe o no está verificado, dejar `null` y documentarlo en `notes`.
2. **Segmentación estricta por régimen de reglas (`game_rule_regimes`):** Nunca mezclar sorteos con distinto universo de bolas (p. ej. UK Lotto 6/49 vs. 6/59, Powerball 5/59+1/35 vs. 5/69+1/26, EuroMillions 2/9 vs. 2/11 vs. 2/12) en un mismo test estadístico sin registrar las fechas exactas de cambio de matriz.
3. **Trazabilidad y licencias para Zenodo:** Cada archivo bruto descargado se guarda en `data/raw/<agent_slug>/` y se registra en `sources_manifest` con `source_id`, `url`, `accessed_at`, `sha256`, `license_or_terms` y `zenodo_tier` (`open_public_domain`, `open_cc`, `public_facts_only`, `needs_review`).
4. **Aislamiento entre agentes en paralelo:** Cada agente especialista escribe EXCLUSIVAMENTE dentro de:
   - `pipeline/collectors/<agent_slug>/` (sus scripts reproducibles)
   - `data/raw/<agent_slug>/` (descargas brutas)
   - `data/staged/<agent_slug>/` (tablas normalizadas siguiendo `pipeline/schema.py`)
   Ningún agente modifica carpetas de otros agentes ni la base DuckDB central durante la fase de recolección.
5. **Zenodo:** Nunca ejecutar `zenodo-mac publish` sin revisión completa de integridad, auditoría de licencias y autorización explícita del usuario.
6. **La web (`web/`) ya existe y está en desarrollo** (Fase 2, desde diciembre de 2026). Lee `web/README.md` antes de tocarla. Solo lee la base de datos: `web/tools/export_data.py` genera sus datos y nada en `web/` modifica DuckDB, `data/` ni el paquete de Zenodo. Los errores de datos se corrigen en el `pipeline/`; en la web solo se corrigen nombres visibles, traducciones y fechas de imágenes. Los commits van sin línea `Co-Authored-By`. Se publica sola en GitHub Pages con cada cambio de `web/` en `main`. Las listas de sorteos de las fuentes que prohíben republicarlas no se exportan: no uses `--full` en lo que vaya a git. El README técnico es `docs/DATASET.md`; el de la raíz se escribe a mano. Su estética (cartel de lotería de los años treinta) está aprobada: se amplía, no se cambia.
7. **Nombre:** el proyecto se llama «Loterías del mundo» / «Lotteries of the World». La palabra «Atlas» no se usa en nada nuevo; solo queda en la versión 1.0.0 de Zenodo y en nombres de archivo internos. La versión 2.0.0 (DOI 10.5281/zenodo.25611722) ya lleva el nombre nuevo; se prepara con `pipeline/package_zenodo.py`.
