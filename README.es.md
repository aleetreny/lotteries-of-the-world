<p align="right"><a href="README.md">English</a> | Español</p>

<a href="https://aleetreny.github.io/lotteries-of-the-world/"><img src="docs/img/cover.jpg" alt="Portada: la diosa Fortuna, con los ojos vendados, delante de una rueda con un radio por país"></a>

# Loterías del mundo

Todas las loterías nacionales del mundo: sus juegos, su historia, sus costumbres, su dinero y los números que han salido. Cada radio de la rueda es un país. Gírala y la Fortuna, a ciegas, elige uno.

**[Abrir la web](https://aleetreny.github.io/lotteries-of-the-world/)** o **[descargar los datos de Zenodo](https://zenodo.org/records/25611722)**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25611722.svg)](https://doi.org/10.5281/zenodo.25611722)

## Qué hay dentro

| | |
| --- | --- |
| **223** países y territorios | quién organiza la lotería, desde cuándo y dónde está prohibida |
| **608** juegos | reglas, probabilidades, precios y cómo han cambiado |
| **3.580.559** sorteos contados | de 1812 a hoy, en busca de números con suerte (no los hay) |
| **460** momentos de la historia | de la China de los Han al presente |
| **190** costumbres | libros de sueños, niños que cantan, números malditos |
| **100** casos famosos | trampas, casualidades y gente que hizo bien las cuentas |
| **193** obras | murallas, puentes y museos pagados con boletos |
| **343** imágenes | de Wikimedia Commons, cada una con su autor |

Todo está en español y en inglés. En el móvil funciona como una aplicación y se puede añadir a la pantalla de inicio.

![Cuatro pantallas de móvil: la rueda, Japón, El Gordo de Navidad y el calendario de costumbres](docs/img/phone.jpg)

## Cómo citar

La web tiene una [página que copia la cita por ti](https://aleetreny.github.io/lotteries-of-the-world/#/citar), en texto, BibTeX o RIS. También puedes copiarla de aquí.

**Los datos**

> Treny Ortega, A. (2026). *Lotteries of the World — Draws, Games, Money, Rules and History of National Lotteries* (Version 2.0.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25611722

**La web**

> Treny Ortega, A. (2026). *Loterías del mundo* [Sitio web]. https://aleetreny.github.io/lotteries-of-the-world/

Hecho por [Alejandro Treny Ortega](https://orcid.org/0009-0006-5270-0481), University College London.

## Los datos, según dónde los mires

- **Zenodo** guarda la versión para citar y reutilizar: la base completa, con 3.424.097 sorteos de 529 juegos. Van en tres archivos, según lo que permite cada fuente, y cada sorteo dice de cuál sale.
- **La web** lista esos mismos 3.424.097 sorteos uno a uno y enseña cuentas hechas con 3.580.559. Los otros 156.462 vienen de fuentes que prohíben volver a publicar sus resultados: esos juegos muestran sus estadísticas y un enlace a la fuente.
- **[`data/curated/`](data/curated)** tiene las tablas en CSV, sin los sorteos uno a uno.

Las tablas, las comprobaciones y los límites están en la [guía de los datos](docs/DATASET.md), el [libro de códigos](docs/CODEBOOK.md) y la [ficha de los datos](docs/DATACARD.md), en inglés.

## Dónde está cada cosa

| Carpeta | Contenido |
| --- | --- |
| [`web/`](web) | La web. HTML, CSS y JavaScript, sin nada que compilar |
| [`data/curated/`](data/curated) | Las tablas, en CSV |
| [`docs/`](docs) | Guía de los datos, libro de códigos y licencias |
| [`research/`](research) | Hallazgos, estudios y auditorías |
| [`pipeline/`](pipeline) | El Python que reúne, une y comprueba los datos |

## Licencia

El código es [MIT](LICENSE). Los textos, las tablas y las ilustraciones son [CC BY 4.0](LICENSE): úsalos con libertad, citando. Cada fotografía conserva su autor y su licencia. Los números premiados son hechos y no son de nadie; su fuente aparece en la página de cada juego y en [la lista de créditos](docs/THIRD_PARTY_NOTICES.md). Algunas fuentes no ponen condiciones o no son claras: míralas antes de reutilizar sus datos.

¿Has visto un error? [Cuéntalo aquí](https://github.com/aleetreny/lotteries-of-the-world/issues).
