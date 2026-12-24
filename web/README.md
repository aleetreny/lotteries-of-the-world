# Web de Loterías del mundo

Sitio estático sin dependencias ni compilación: HTML, CSS y módulos JS que leen JSON y TSV. En español e inglés.

```sh
# desde la raíz del repo
.venv/bin/python web/tools/export_data.py    # DuckDB -> web/data (unos 10 s)
python3 -m http.server 4173 -d web           # http://localhost:4173
```

`data/` y `media/` se generan, pero van a git porque GitHub Pages las sirve. Al subir cambios de `web/` a `main`, `.github/workflows/pages.yml` publica la web en <https://aleetreny.github.io/lotteries-of-the-world/>.

Las listas de sorteos de las fuentes que prohíben por escrito republicarlas no se exportan; sus cuentas sí. Con `--full` salen todas, solo para verlas en local: no subas ese resultado a git.

## Código

| Archivo | Qué hace |
| --- | --- |
| `js/landing.js` | Portada: la rueda (un radio por país), su física y el buscador |
| `js/country.js`, `js/game.js` | Fichas con capítulos desplegables |
| `js/rooms.js` | Las salas del índice |
| `js/figures.js`, `js/charts.js`, `js/map.js` | Figuras, gráficos y mapa, en SVG |
| `js/icons.js` | Los dibujos planos de cada tema y `mark()`, que los pone al empezar una fila |
| `js/customs.js` | Mes, frecuencia y significado de los números de cada costumbre |
| `js/words.js` | Glosario. `term('bote')` subraya una palabra y muestra su definición |
| `js/app.js`, `css/app.css` | El móvil (hasta 760 px): pestañas, capítulos como pantallas, salas por partes, «Buscar» y «Más» |
| `js/cite.js` | La página de citar: datos, web, autor y la página de la que vienes |
| `js/search.js` | El buscador, común a la portada y a «Buscar» |
| `js/lib.js` | Idioma, formatos, fechas, visor de imágenes y vocabulario del archivo |

Rutas: `#/`, `#/pais/ES`, `#/juego/es_la_primitiva`, `#/paises`, `#/juegos`, `#/historia`, `#/casos`, `#/imagenes`, `#/costumbres`, `#/dinero`, `#/botes`, `#/obras`, `#/bombos`, `#/hallazgos`, `#/biblioteca`, `#/fuentes`, `#/glosario`, `#/citar`, `#/buscar`, `#/mas`.

## Textos en español

El archivo está escrito casi todo en inglés. La traducción vive en `tools/i18n/es.json` y las correcciones a mano en `tools/i18n/es_fixes.json`, que mandan. Un texto que cambie en la base se queda en inglés hasta que se traduzca.

```sh
.venv/bin/python web/tools/collect_texts.py       # reúne los textos (tools/i18n/src.json)
.venv/bin/python web/tools/i18n_work.py split     # prepara lotes con lo que falta
.venv/bin/python web/tools/i18n_work.py merge     # junta los lotes traducidos en es.json
.venv/bin/python web/tools/export_data.py         # avisa de los textos sin traducir
```

Las normas de estilo están en `tools/i18n/GUIA.md`. Los nombres de juegos con sus tildes y eñes, en `tools/names.py`; los organismos reguladores, en `tools/regulators.py`.

## Imágenes

`tools/fetch_media.py` baja las imágenes de Wikimedia Commons en dos tamaños. Es reanudable, va despacio y solo pide los tamaños estándar de Wikimedia, porque los originales los rechaza. Después hay que repetir `export_data.py`; mientras falte una copia local, la web enlaza la de Wikimedia.

`tools/media_dates.json` guarda la fecha del objeto retratado, revisada contra Commons. Si solo se conoce la fecha de la foto, la web lo dice.

## Otras piezas

- `tools/build_map.py` genera `art/world.json` desde Natural Earth 1:50 m (dominio público).
- `tools/art.html` y `tools/render_art.mjs` dibujan la Fortuna y las texturas de aerógrafo. Es una ilustración original.
- `tools/render_social.mjs` hace `art/social.png` (la imagen al compartir) y los iconos a partir de la portada.
- Tipografías: League Spartan y Jost (SIL OFL 1.1).

## Textos en llano

Los datos del archivo se escribieron para especialistas. La web los cuenta para cualquiera, sin tocar la base de datos:

- `tools/i18n/plain.json`: textos reescritos a mano, `{clave: [español, inglés]}`. Tienen prioridad sobre todo lo demás. Aquí están la historia, las costumbres, los casos, las obras, la presentación de países y juegos, las leyes, los impuestos, el anonimato, los premios caducados, quién juega y las loterías benéficas.
- `tools/i18n/es_fixes.json`: correcciones de la traducción al español. Va por delante de `es.json`.
- `plain()` en `tools/export_data.py`: cambios automáticos («matriz 6/49» pasa a «fórmula 6 de 49»; fuera «régimen», «cuota fija», «empíricamente»). Respeta los nombres propios como Lotto 6/49.
- `tools/places.py`: lugares de los premios en español.
- `js/verdicts.js`: la respuesta a «Qué fue» en los casos que la categoría general del archivo no cuenta bien.

La clave de un texto es `key(tidy(texto original en inglés))`, de `tools/texts.py`. Después de cambiar algo, vuelve a ejecutar `.venv/bin/python web/tools/export_data.py` desde la raíz del repositorio.
