# Contexto, Visión y ADN Editorial (`lottery-atlas`)

## 1. Propósito del Proyecto

Construir el mayor repositorio abierto, riguroso y comparable del mundo sobre **loterías nacionales**, con una doble salida:

1. **Base de datos científica abierta en Zenodo** (DuckDB + Parquet + CSV + Codebook + manifiesto SHA-256): el primer compendio armonizado que une economía pública de loterías (volumen de ventas, premios repartidos, RTP, fiscalidad, causas sociales), taxonomía de mecánicas y cambios de reglas, historia/tradiciones nacionales y cientos de miles de sorteos históricos con auditoría estadística por régimen.
2. **Atlas Web Editorial Estático (Fase 2)** inspirado en la sobriedad museística de [*Flags, Year by Year* (`Computational-Vexillology`)](https://aleetreny.github.io/Computational-Vexillology/):
   - Papel blanco puro (`#ffffff`), tinta negra (`#141414`), reglas de `1px`, tipografía monoespaciada (`DM Mono` + números tabulares) y cero ruido decorativo de "dashboard genérico".
   - El color solo codifica información sustantiva (p. ej. familia de mecánica, intensidad de gasto/premio per cápita, RTP o desviaciones estadísticas).

## 2. ¿Mapa o una metáfora mejor para la Fase 2?

A diferencia de banderas o faros, una lotería nacional no es primariamente espacial, sino **comparativa, temporal y combinatoria**. Ideas arquitectónicas a evaluar tras ver los datos reales:

- **Vista 1 — Matriz / Índice Mundial Comparativo ("The Global Ledger"):** Todos los países como fichas/bandas horizontales ordenables y agrupables por premios repartidos al año, gasto per cápita, RTP (%), antigüedad (desde 1726), fiscalidad o familia mecánica (Bombo pasivo *billete* vs. Matriz $k/N$ vs. Ruedas regionales vs. Prohibida). Al abrir un país se despliega el expediente completo (*drawer* editorial como en *Flags*).
- **Vista 2 — Línea de Tiempo Histórica (1441–2026):** Evolución de la adopción mundial de loterías nacionales, oleadas de monopolios estatales y escalada de dificultad de jackpots ("jackpot fatigue").
- **Vista 3 — Laboratorio de Distribuciones y Números:** Comparador interactivo de frecuencias de bolas, *terminaciones* (0–9 en El Gordo desde 1812), sumas, repeticiones y p-valores corregidos (FDR) por régimen de reglas, contrastando mitos populares ("números calientes") con casos históricos reales de fraude o sesgo físico (p. ej. Italia 1995, Pensilvania 1980, Filipinas 2022).
- **Vista 4 — Mapa Coroplético Auxiliar (opcional como lente secundaria):** Útil para ver geografía de mecánicas (p. ej. tradición hispana/japonesa/tailandesa del billete pasivo vs. tradición anglo-europea de matrices 6/49 o 5/50+2/12 vs. países donde está prohibida).

## 3. Foco de la Fase 1 (Actual)

Recolección masiva multiagente, trazabilidad total, limpieza, unificación en DuckDB/Parquet/CSV y batería estadística completa en local antes de diseñar ni una sola línea de interfaz.
