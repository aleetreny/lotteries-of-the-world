# Contexto, Visión y ADN Editorial (`lotteries-of-the-world`)

## 1. Propósito del Proyecto

Construir el mayor repositorio abierto, riguroso y comparable del mundo sobre **loterías nacionales**, con una doble salida:

1. **Base de datos científica abierta en Zenodo** (DuckDB + Parquet + CSV + Codebook + manifiesto SHA-256): el primer compendio armonizado que une economía pública de loterías (volumen de ventas, premios repartidos, RTP, fiscalidad, causas sociales), taxonomía de mecánicas y cambios de reglas, historia/tradiciones nacionales y cientos de miles de sorteos históricos con auditoría estadística por régimen.
2. **Web estática (Fase 2, en `web/`)**, para que cualquiera explore todo el archivo sin conocimientos previos:
   - Estética de cartel de lotería de los años treinta: la Fortuna con los ojos vendados, azul cobalto con aerógrafo, papel crema, rojo bermellón y letras geométricas (League Spartan y Jost). Sustituye a la idea inicial de papel blanco y letra monoespaciada.
   - Una portada muy sencilla, con una rueda en la que cada radio es un país. El detalle aparece poco a poco: rueda, ficha, capítulo, relato.
   - Antes una figura que un párrafo. Cada término raro lleva su definición y todo está en español e inglés.
   - El color solo codifica información.

## 2. Cómo se resolvieron las vistas

La pregunta inicial era si hacía falta un mapa o una metáfora mejor. La respuesta fue la rueda, porque la lotería es sobre todo comparativa, temporal y combinatoria. El mapa quedó como apoyo.

| Idea inicial | En la web |
| --- | --- |
| Índice mundial comparativo | Rueda de portada, «Países» (mapa y lista con diez medidas) y una ficha por país |
| Línea de tiempo (de 205 a. C. a hoy) | «Historia» y el capítulo de historia de cada ficha |
| Laboratorio de números | «Los números» y «Todos los sorteos» en cada juego, y «Hallazgos» |
| Mapa coroplético auxiliar | «Países» y «Obras» |

## 3. Estado

- **Fase 1, datos:** recolección, trazabilidad, unificación en DuckDB/Parquet/CSV y análisis. Versión 1.0.0 en Zenodo (DOI 10.5281/zenodo.25602276) y versión 2.0.0, con los sorteos de la web y las fuentes de condiciones dudosas citadas y aparte (DOI 10.5281/zenodo.25611722).
- **Fase 2, web:** publicada en https://aleetreny.github.io/lotteries-of-the-world/ con GitHub Pages. En el móvil funciona como una aplicación.
