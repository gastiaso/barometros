# Documentación técnica

Detalle del inventario, la revisión y la armonización de los barómetros del CIS que alimentan [Barómetro a barómetro](https://gastiaso.github.io/barometros/). Para una visión general, ver el [README](../README.md).

## Estructura

```
datos/raw/MDxxxx.zip            ZIP originales del CIS de 2021 en adelante (65), tal como se descargan
datos/raw_2006_2020/            los 160 ZIP de 2006-2020: no se versionan, se bajan de la release fuentes-2006-2020
datos/fuentes_2006_2020.sha256  huella de cada uno de esos 160 ZIP
scripts/fuentes.py              baja y comprueba los ZIP de 2006-2020
datos/extract/, datos/docs/     generados por los scripts (no versionar)
inventario/                     salidas (ver abajo)
scripts/00_extraer.py           ZIP -> .sav y PDF (libro de códigos, cuestionario, ficha técnica); antes de 2020, .sav
                                construido desde ASCII + sintaxis SPSS (scripts/lib/sintaxis_spss.py)
scripts/01_inventario.py        metadatos por estudio y por variable
scripts/02_crosswalk.py         emparejamiento concepto x estudio y detección automática de cambios
scripts/03_textos.py            PDF -> texto (cuestionario leído por columnas)
scripts/04_enunciados.py        enunciado de cada concepto en cada cuestionario y versiones
scripts/05_revision.py          crosswalk revisado + mapas de partidos, problemas y candidatos
scripts/06_revision_xlsx.py     inventario/revision.xlsx
scripts/lib/                    parsers del libro de códigos y del cuestionario
_targets.R, R/                  armonización en R: .sav -> microdatos armonizados + metadatos + validación (R/pesos.R: peso homogéneo con estudios)
tests/                          pruebas unitarias de R/ (testthat; Rscript tests/testthat.R)
datos/publicacion/              microdatos.parquet y metadatos.json (generados)
scripts/07_web.R                datos de la web: una columna comprimida por pregunta (web/datos/, generado)
scripts/08_prueba_web.py        prueba en Chromium: la web recalcula las referencias del CIS y debe dar lo mismo que R
scripts/07_estimacion.R         datos de «Construye tu estimación» (web/datos/estimacion.json) desde la rejilla ya calculada
scripts/09_vista_previa.py      imagen para redes (web/img/vista-previa.png): captura de los paneles por defecto
scripts/13_margenes_estudios.R  márgenes de nivel de estudios por sexo × edad para el peso homogéneo (inventario/margenes_estudios.csv)
scripts/12_tarjeta.py           tarjeta del último barómetro para redes (web/img/tarjeta.png y .txt, generados en cada publicación)
scripts/10_referencias_notas.py referencias de validación desde las notas de estimación del CIS (intención directa de los 65 barómetros)
scripts/11_sensibilidad_recuerdo.R sensibilidad de la reponderación por recuerdo a la variante «solo votantes» (inventario/sensibilidad_recuerdo.csv)
estimacion/                     estimación de voto: rejilla de supuestos (rejilla.R), modelos de referencia con remuestreo
                                (modelos.R), estimación publicada por el CIS (estimacion_cis.csv) y resumen (resumen_rejilla.py)
web/                            la web: index.html, embed.html (un panel para iframe), css/ y js/ (d3 autoalojado, sin dependencias externas): comun.js (utilidades y catálogo), datos.js
                                (columnas y agregación), grafico.js (series, barras, comparar), paneles.js, vistas.js (transferencias, dispersión,
                                mapa, calor, nube), guia.js, estimacion.js, editor.js, app.js (estado, nota, «Qué cambia», arranque) y embed.js (arranque de embed.html)
web/fonts/                      fuente de rótulos autoalojada (Roboto Condensed variable, subconjunto latino, OFL 1.1; ver abajo cómo regenerarla)
.github/workflows/publicar.yml  construcción y publicación en GitHub Pages
.github/workflows/version.yml   versión de los datos (release con Parquet, metadatos e inventario) al etiquetar vAAAA-MM
```

**Reparto de lenguajes.** Python (`scripts/`) lee la documentación del CIS y produce el inventario y las tablas de revisión. R (`_targets.R`, `R/`) aplica esas tablas a los microdatos. Las decisiones de armonización viven en CSV editables (`inventario/`), no en el código.

Para reproducir hace falta Python 3 con los paquetes de `requirements.txt` (`pip install -r requirements.txt`; `pandas` lo usan `00_extraer.py`, a través del conversor, y `06_revision_xlsx.py`) y poppler (`pdftotext`, `pdfinfo`). Los comandos se lanzan desde la raíz del proyecto:

```
python scripts/fuentes.py .
python scripts/00_extraer.py .
python scripts/01_inventario.py .
python scripts/02_crosswalk.py .
python scripts/03_textos.py .
python scripts/04_enunciados.py .
python scripts/05_revision.py .
python scripts/06_revision_xlsx.py .
python scripts/10_referencias_notas.py <carpeta con estimacion_<estudio>.pdf>   # referencias desde las notas de estimación (opcional)
Rscript -e 'targets::tar_make()'
Rscript estimacion/rejilla.R          # rejilla de la estimación (cerca de una hora; solo cuando hay barómetro nuevo)
Rscript scripts/07_web.R              # VEDA=1 para la versión sin series electorales
Rscript scripts/07_estimacion.R       # datos de «Construye tu estimación» (nada en modo veda)
python scripts/08_prueba_web.py .     # la web calcula igual que R y que el CIS (Playwright + Chromium)
python scripts/09_vista_previa.py .   # imagen de vista previa para redes
python scripts/12_tarjeta.py .        # tarjeta del mes: cambios significativos (web/img/tarjeta.png) y texto de 280 caracteres (tarjeta.txt)
npm ci && npm run lint                # comprobación estática de web/js (eslint; también en CI)
python3 -m http.server -d web 8000    # vista previa en http://localhost:8000
```

El paso de R necesita los paquetes `targets`, `haven`, `arrow`, `dplyr`, `tidyr`, `purrr`, `readr`, `jsonlite` y `tibble` (y `nnet` para la estimación; `testthat` para las pruebas). Si la validación falla (códigos sin mapa, pesos ausentes o cifras que no reproducen las del CIS), el Parquet no se escribe.

**Versiones.** La construcción en GitHub (`.github/workflows/publicar.yml`) fija la versión de R (4.6.2) y toma los paquetes de una instantánea por fecha de Posit Package Manager (`packagemanager.posit.co/cran/__linux__/noble/AAAA-MM-DD`), así que dos construcciones con el mismo código dan el mismo resultado hasta que se adelante la fecha a mano. Para reproducir ese entorno en local, la misma dirección sirve como repositorio: `options(repos = c(CRAN = "https://packagemanager.posit.co/cran/AAAA-MM-DD"))` antes de `install.packages()`. Si se prefiere un fichero de bloqueo, `renv::init(bare = TRUE); renv::snapshot(type = "explicit")` desde la raíz genera `renv.lock` con las versiones instaladas en el entorno propio (hoy no se versiona ninguno). Las versiones comprobadas del flujo de Python están en `requirements.txt`.

**Fuente de rótulos.** `web/fonts/roboto-condensed-wght.woff2` es Roboto Condensed (variable, eje de peso 100-900) reducida a los caracteres del español (latín básico y suplemento, comillas, guiones, puntos suspensivos, euro, menos). Se genera desde el paquete `@fontsource-variable/roboto-condensed` con fonttools: `pyftsubset roboto-condensed-latin-wght-normal.woff2 --flavor=woff2 --unicodes="U+0020-007E,U+00A0-00FF,U+0152-0153,U+2013-2014,U+2018-201A,U+201C-201E,U+2022,U+2026,U+20AC,U+2212" --layout-features="kern,liga,tnum,pnum,lnum"`. Los rótulos de los SVG usan la fuente del cuerpo (la del sistema) y su anchura se mide en un canvas (`anchoTexto`, `recortarAncho`, `lineasTexto` en `web/js/comun.js`) en lugar de estimarla con píxeles por carácter.

**Pruebas unitarias.** `Rscript tests/testthat.R` comprueba las funciones de armonización que no dependen de los .sav: tipos de no respuesta, agrupación de ocupación e ideología, celdas del recuerdo, objetivos electorales y el raking (márgenes, conservación de sexo/edad/estudios, cota del factor de ajuste). Se ejecutan en CI antes de la armonización.

## Ficheros de `inventario/`

**Revisión (lo que se usa para armonizar)**

| Fichero | Contenido |
|---|---|
| `crosswalk_revisado.csv` | Concepto × estudio (2.560 filas): variable, versión del enunciado, **nivel_final** (A/B/C/AUSENTE), `revisado` (manual / auto), nota con la regla o el motivo y `nota_publica`, la que se muestra en la web |
| `decisiones_manuales.csv` | Las decisiones razonadas que se imponen a la regla automática (entrada editable de `05_revision.py`): nivel y nota de un concepto en un estudio |
| `variables_manuales.csv` | Variable impuesta a mano a un concepto en un estudio (entrada de `02_crosswalk.py`): el módulo postelectoral de 3420 para recuerdo y participación (R09); en la ampliación, la intención de 3269 (postelectoral del 10N) y la simpatía de 3234 (la etiqueta empareja la de las europeas) |
| `fechas_campo_2006_2020.csv` | Fechas de campo de las fichas técnicas de 2006-2020 (entrada de `02_crosswalk.py`), para los estudios cuyos datos no traen la fecha de cada entrevista. La de 3024, ficha escaneada, se leyó a mano |
| `rupturas_candidatas.csv` | Registro de rupturas R01–R44, con evidencia, estado (confirmada / resuelta / descartada / nueva) y `etiqueta_corta` (la que rotula la guía) |
| `eventos_electorales.csv` | Convocatorias electorales (generales, europeas, autonómicas, municipales) que la web puede marcar en el eje de las series; solo convocatorias |
| `enunciados.csv`, `enunciados_versiones.csv` | Enunciado de cada pregunta en cada cuestionario y sus versiones con periodo |
| `enunciados_adicionales.csv` | Enunciados para las fichas de la web que no salen de la extracción automática (intención recodificada, voto + simpatía, líderes y ministros) |
| `mapa_partidos.csv` | Estudio × variable × código → partido armonizado |
| `partidos_armonizados.csv` | Las 195 etiquetas de partido → 165 identificadores, con nota |
| `codigos_sin_etiqueta.csv` | Códigos de partido sin etiqueta (o con una etiqueta ambigua) en el .sav, resueltos a mano con su fuente; prevalecen sobre el mapa automático |
| `mapa_problemas.csv` | Estudio × código → problema armonizado (99 identificadores, incluida la no respuesta) |
| `mapa_candidatos.csv` | Estudio × código → candidato (PREFPTE) |
| `codigos_cambio_significado_revisado.csv` | Los 89 códigos que cambian de etiqueta, verificados contra el libro de códigos o el cuestionario, con su resolución |
| `revision.xlsx` | Todo lo anterior con formato y filtros; columna `comentario` en amarillo para anotaciones |

**Validación de la armonización (generada por R)**

| Fichero | Contenido |
|---|---|
| `referencias_cis.csv` | Cifras publicadas por el CIS que el fichero armonizado debe reproducir: avances de resultados (a mano) y notas de estimación (`scripts/10_referencias_notas.py`) |
| `referencias_excepciones.csv` | Cifras de las notas de estimación que no cuadran con el fichero publicado al redondeo: tolerancia y motivo (entrada editable de `10_referencias_notas.py`) |
| `validacion_cifras_cis.csv` | Cifras publicadas por el CIS frente a las calculadas con el fichero armonizado |
| `validacion_sin_mapa.csv` | Códigos presentes en los datos sin categoría armonizada (debe estar vacío) |
| `validacion_anomalias_no_respuesta.csv` | Estudios con no respuesta muy por encima de la habitual del concepto |
| `registro_etiquetas_cerradas.csv` | Variantes de etiqueta en las variables cerradas y a qué categoría se llevan |
| `deff_recuerdo.csv` | Por estudio, efecto de diseño de los pesos reponderados por recuerdo, factores de ajuste extremos, iteraciones del raking, % de entrevistas recortadas por la cota y desvío máximo de los márgenes |
| `margenes_estudios.csv` | Márgenes de nivel de estudios por celda de sexo × grupo de edad para el peso homogéneo (`R/pesos.R`); por defecto, la distribución ponderada de 3427 y 3431; sustituible por los del INE (entrada editable) |
| `deff_estudios.csv` | Por estudio, efecto de diseño del peso homogéneo, factores extremos, iteraciones, % recortado por la cota y desvío máximo de los márgenes |
| `sensibilidad_recuerdo.csv` | Por estudio y partido, intención directa con el peso del CIS, con el raking actual y con la variante «solo votantes» (`scripts/11_sensibilidad_recuerdo.R`): la variante mueve cada partido menos de 0,25 puntos |
| `menciones_problemas.csv` | Por estudio y bloque de problemas (España, personales): menciones sustantivas medias por persona y % con tres y con ninguna, ponderado (diagnóstico de R30) |

**Inventario automático**

| Fichero | Contenido |
|---|---|
| `barometros_2021_2026.csv` | Los 65 estudios: mes, código y título |
| `barometros_2006_2020.csv` | Los 160 estudios de marzo de 2006 a diciembre de 2020 (en ampliación): mes, código y título. Los anteriores a 2020 se leen de los datos en ASCII y la sintaxis SPSS del ZIP (`scripts/lib/sintaxis_spss.py`) |
| `estudios.csv` | Por estudio: n, variables, peso, efecto de diseño de Kish y fechas de campo |
| `variables_por_estudio.csv` | 13.691 filas estudio × variable, con etiquetas de valor |
| `conceptos.csv` | Los 40 conceptos y su regla de emparejamiento |
| `crosswalk_borrador.csv` | Emparejamiento y cambios detectados solo con los .sav (entrada de la revisión). Columna `metodo`: `nombre`, `etiqueta`, `manual` y, antes de 2020, `etiqueta antigua`, `firma` y `nombre (+R)` (ver «Emparejamiento antes de 2020») |
| `matriz_cobertura.csv`, `lideres.csv`, `codigos_listas.csv`, `codigos_cambio_significado.csv`, `partidos_etiquetas.csv` | Tablas auxiliares del inventario |

## Emparejamiento antes de 2020

Hasta diciembre de 2019 (estudios anteriores a 3271) las variables se llaman por su número de pregunta (P501, P22…) y las etiquetas tienen otra redacción. `02_crosswalk.py` prueba, por este orden:

1. **Nombre** actual (`ESTUDIOS`, `RECUERDO`, `VOTOSIM`, `P0`…) y **etiqueta** actual.
2. **Etiqueta antigua** (`ETIQUETAS_ANTIGUAS`): «Problemas principales que existen actualmente en España» (las tres menciones, por orden), «Sexo del entrevistado», «Situación laboral de la persona entrevistada», etc. Se excluyen las variables de respuesta múltiple recodificada (P701R, «(MR)»).
3. **Firma de las categorías** (`firmas()`), para los 29 estudios de 2006-2013 sin etiquetas de variable. Solo mira las preguntas del cuestionario (`P…`). Por ejemplo:
   - la situación económica de España es la primera escala «muy buena… muy mala»;
   - los problemas, los dos primeros grupos Pn01-Pn03 con la lista de problemas;
   - el sexo, la primera variable «hombre / mujer», y la edad, la primera de las tres siguientes sin categorías;
   - los datos sociodemográficos, la **última** variable que encaja: antes puede ir la misma pregunta sobre el cónyuge u otro módulo.
4. **Nombre + R** para la intención recodificada (P33 → P33R).

Cada ejecución compara la firma con la etiqueta en los estudios que tienen las dos. En diciembre de 2026, coinciden en 2.010 casos y discrepan en uno: la intención de voto de 3234, donde la firma coge la de las europeas, y manda la etiqueta. La pregunta de problemas es ordinal («el principal… ¿y el segundo? ¿y el tercero?») en todo el tramo, como confirman los libros de códigos. Las etiquetas «(3)» y «(3) (ordinal)» de 2009-2012 son solo una diferencia de rotulado.

**Rotulado que alterna (2006-2014).** Muchos `.sav` de esos años rotulan la misma categoría de dos maneras, mes a mes, o etiquetan una categoría unos meses sí y otros no. Para que no abran tramos (nivel C) que no existen:
- `related()` acepta como iguales «F.P.» y «FP», «Formación Profesional» y «FP», «Licenciado» y «Licenciatura» y, en las categorías cerradas, las que solo difieren en marcas de género y partículas («trabajador/a autónomo/a» frente a «trabajador autónomo (sin asalariados)»). Equivalencias de un solo concepto (`SINONIMOS_CONCEPTO`): la provincia uniprovincial con su capital («Logroño» y «Rioja (La)», «Oviedo» y «Asturias», «Santander» y «Cantabria»), los nombres en la lengua cooficial (Gipuzkoa, Bizkaia, Illes Balears, Castelló) y «Sus labores» y «Trabajo doméstico no remunerado».
- `05_revision.py` (`intermitentes()`): una categoría que entra y que el concepto ya tenía antes con la misma etiqueta, o que sale y vuelve después, no cambia la lista: B, no C (Ceuta y Melilla en la provincia, «Otros no reglados», «Otra nacionalidad»…).
- Antes de 2021 quedaban 160 C; ahora 13, todas cambios reales de la lista (R42 en estudios, la religión, los ingresos, la participación en cada elección…). En 2021-2026 no cambia ningún nivel.

**Códigos sin etiqueta (2006-2013).**
- De 2006 a 2012, la segunda y la tercera mención de problemas usan el 0 sin etiqueta para quien no da más respuestas: `mapear()` (`R/armonizar.R`) lo toma como «no procede», no como código sin mapa.
- Algunos `.sav` rotulan la no respuesta «No_sabe» o «No_contesta»; `05_revision.py` las lee como NS y NC.
- La variable RECUERDO [recodificada] de 2788, 2798, 2815 y 3005 usa códigos que su propia sintaxis no etiqueta. Por ejemplo, 5-9 para «Otros», «No tenía edad», «En blanco», «No votó» y «No recuerda»; la sintaxis dice 11 y 95-98.
- Esos códigos, el «En blanco» de la intención de 2761 y 2769 y el N.S. de la simpatía de 2728 están en `codigos_sin_etiqueta.csv`. Cada uno se lee de la marginal publicada por el CIS, con la que coincide caso a caso.
- En 2788 la firma emparejaba la situación laboral del cónyuge, y `variables_manuales.csv` impone la del entrevistado.
- Quedan sin etiqueta el código 9 de nacionalidad en 2812 (9 casos) y el 7 de estudios en 2981 y 2987 (1 caso cada uno).

**Validación contra las marginales del CIS (2006-2020).** La ficha de cada estudio ya no enlaza las marginales de los barómetros antiguos, pero la API pública del catálogo del CIS las sirve (`https://www.cis.es/o/opendata/v1.0/surveys/{N}?nestedFields=documents`, sin clave). Primero se cotejaron 24 barómetros con copias de Internet Archive (un mes de cada año, marzo de 2006, la tableta, el teléfono y los estudios con códigos dudosos); después, los 160, con una marginal de la API por estudio: la página SAS con recuentos (71), la tabla HTML con porcentajes (76) o el PDF (13). El cotejo se hizo una vez, en local, con la versión de la ampliación: los scripts están fuera del repositorio, en las notas de la ampliación (`bajar_marginales_api.py`, `leer_marginales.py`, `cotejar_marginales.py`, `cotejar_lideres.py`), y no forma parte de la validación que impide publicar (`referencias_cis.csv`, solo 2021-2026).
- **2006-2012:** problemas de España y personales, economía, ideología, intención y recuerdo de voto, sexo, estudios, religión y situación laboral coinciden caso a caso.
- **2013-2020:** los porcentajes coinciden con un decimal.
- **Los 160:** coinciden 1.622 de 1.712 pares estudio-pregunta (11 preguntas), con todas sus categorías a menos de 0,06 puntos. En los 71 estudios con recuentos, 4.519 de 4.588 categorías de problemas tienen el mismo número de casos; las demás son N.S., N.C. o «Ninguno» (27) o son de 2917, que está ponderado (42).
- **Los 90 pares que no coinciden** se explican por cómo tabula el CIS: problemas (55; desde mayo de 2019 su total suma las tres menciones y cuenta dos veces a quien repite código; hasta 2016 cuenta el N.S. y el «Ninguno» de la segunda y la tercera mención; quien no da primera mención entra en su base y no en la nuestra), intención de voto (23; desde 2016 solo publica la variable recodificada por territorio, y en 2014-2015 agrupa los partidos pequeños), recuerdo (9; de 2013 a 2016 solo sobre votantes, y en 3296 su marginal no cuadra con su propio fichero), estudios (2) y sexo (1).
- **Líderes y ministros:** las 1.463 medias publicadas en 72 estudios coinciden al decimal, con la escala de 0 a 10 (Zapatero 4,92 en oct-2007) y con la de 1 a 10 (Sánchez 4,96 en abr-2020).
- **«Ninguno», N.S. y N.C. en problemas solo cuentan en la primera mención** (`armonizar_estudio()`: en la segunda y la tercera pasan a NP), como en las marginales del CIS.
  - En jun-2020, «Ninguno» suma el 10,7 % como problema personal.
  - Desde el precódigo (R33), el CIS anota «Ninguno» también en la segunda y la tercera mención de quien no da más problemas. Contado en cualquiera de las tres, subía al 18-40 % (también en 2021-2026).
  - Un problema concreto después de una primera mención así se conserva. En 2006-2026 son unos 300 casos de 1,37 millones de respuestas: 272 con N.C. en la primera, casi todos de 2006-2012, 16 con N.S. y 12 con «Ninguno».
- **Repeticiones.** El CIS suma los porcentajes de cada mención, así que quien repite el mismo código en dos menciones cuenta dos veces. Nosotros contamos personas. En nov-2019, «los políticos» y «Otras respuestas» se repiten en el 0,3 % de las entrevistas, y esa es la diferencia con su TOTAL.

## Niveles

- **A**: comparable tal cual. Puede cambiar el nombre de la variable o el texto de las etiquetas.
- **B**: comparable con una regla de armonización documentada (redacción, códigos de no respuesta, códigos reutilizados en listas abiertas, contexto electoral).
- **C**: no comparable. Cambian las categorías, la definición o el contexto de la pregunta.
- **AUSENTE**: el concepto no está en el estudio (confirmado o derivable).

Resultado de la revisión: **2.357 A, 115 B, 13 C y 75 AUSENTE**.

Cómo se ha revisado:

- 46 filas por decisión manual.
- 1.530 con la regla automática comprobada contra el enunciado del cuestionario y el .sav.
- 915 solo con el .sav: conceptos sin pregunta propia (variables derivadas, muestrales o técnicas) o con enunciado no extraído.
- 69 AUSENTE sin revisión manual (el concepto no está en el estudio).

## Rupturas (C)

| Ruptura | Mes | Qué cambia | Afecta a |
|---|---|---|---|
| R31 | 2008-03, 2011-12, 2016-01, 2016-07, 2019-05 y 2019-12 | Recuerdo y participación pasan a referirse a las últimas generales (2004 → 2008 → 2011 → 2015 → 2016 → abril de 2019 → noviembre de 2019; en 3269, postelectoral, desde su módulo postelectoral: B22R) | recuerdo, participacion_g |
| R42 | 2013-02 | Nivel de estudios: nueva lista (grado, máster, doctorado); ESTUDIOS separa la secundaria en dos etapas | nivel_estudios, estudios |
| R39 | 2013-07 | Ingresos del hogar: nuevos tramos | ingresos_hogar |
| R32 | 2019-02 | Valoración de líderes y ministros: de 0-10 a 1-10 | valoración de líderes y de ministros |
| R38 | 2019-05 | Religiosidad: se separan «Indiferente, no creyente» y «Ateo/a»; práctica: «Varias veces a la semana» (hasta nov-2020) | religiosidad, practica_religiosa |
| R35 | 2020-04 | Entrevista telefónica (CATI) en lugar de en el domicilio | todas las series |
| R23 | 2021-07 | Práctica religiosa: escala de 5 a 6 categorías | practica_religiosa |
| R25 | 2022-03 | Preferencia como presidente: de lista leída a respuesta espontánea | pref_presidente |
| R26 | 2022-03 | Ocupación: de categorías leídas a respuesta codificada | ocupacion_r, ocupacion_g |
| R04 | 2022-05 | Participación: de 7 a 4 opciones | participacion_g |
| R27 | 2022-07 | Ingresos del hogar: nuevos tramos | ingresos_hogar |
| R09 | 2023-09 | Recuerdo y participación pasan a referirse a las generales de 2023 (en 3420, postelectoral, desde su módulo postelectoral: RECUERDO1, PARTICIPACIONG1, RECUVOTOG1R) | recuerdo, participacion_g |
| R19 | 2023-10 | Bloque de intención de voto: nuevo enunciado, precedido de la probabilidad de votar | intención (directa y recodificada), voto + simpatía; B en simpatía e intención alternativa (R28) |
| R10 | 2023-11 | Ponderación con ajuste por nivel educativo (deff 1,1 → ~2) | todas las series |
| R20 | 2024-01 | Nivel de estudios: de «cursados» a «terminados con titulación» | nivel_estudios, estudios y la propia ponderación |

R19 y R22 coinciden con una reordenación del cuestionario en octubre de 2023, seguida un mes después por el cambio de ponderación (R10). **Para las series electorales, octubre-noviembre de 2023 es el corte principal de la ventana.** Decisión sobre R19: la serie se muestra continua, con una marca visual en octubre de 2023, y no se calculan variaciones entre meses situados a ambos lados del corte.

**Peso homogéneo con nivel de estudios (`peso_estudios`, R/pesos.R).** Opcional en la web; resuelve R10. Para cada barómetro anterior a nov-2023, raking del peso del CIS al nivel de estudios dentro de cada celda de sexo × grupo de edad (la distribución de sexo × edad del peso se conserva; quien no da estudios, sexo o edad solo recibe el ajuste de su celda), con los márgenes de `inventario/margenes_estudios.csv`: por defecto, la distribución ponderada de 3427 y 3431 (nov-dic 2023; definición «cursados», la misma que 2021-2023), generada por `scripts/13_margenes_estudios.R` y sustituible por la del INE. Desde nov-2023, `peso_estudios = peso`. Cota del factor en [0,2, 10] (el peso del CIS con estudios llega a factores de 8-17 frente a uno solo con sexo, edad y comunidad); desvío máximo de los márgenes por estudio en `deff_estudios.csv` (hasta 0,04 en mayo de 2023, por celdas casi vacías). Efecto de diseño 2021-2023: de 1,0-1,1 a 1,26-1,69. Efecto en la intención directa 2021-2023: PSOE +0,6, PP −0,6, VOX +0,7 de media (el ajuste del CIS desde nov-2023, medido contra un peso solo con sexo × edad y comunidad: PSOE +0,7, PP −1,2, VOX +1,1, Sumar −1,2); con él, el salto PP de oct a nov de 2023 pasa de +0,4 a +2,1 puntos. Con el peso homogéneo la web trata R10 como B y no corta las variaciones. La validación contra el CIS y la estimación («Construye tu estimación») siguen con `peso`/`peso_recuerdo`.

**Peso antes de 2021.** 153 de los 160 barómetros de 2006-2020 tienen afijación proporcional y no traen `PESO`: su ficha técnica dice «Ponderación: No procede» (`estudios.csv`, columna `ponderacion_ficha`; la de 3024 está escaneada y se leyó a mano), y el peso es 1. `R/armonizar.R` se para si un estudio no trae `PESO` y su ficha no lo dice. Traen `PESO` 2917 (nov-2011) y 3267, 3269, 3277, 3283, 3300 y 3303 (nov-2019 a dic-2020). `peso_estudios` queda vacío (NA) antes de 2021: los márgenes de estudios son de 2023.

**Recuerdo antes de 2021.** La referencia va por estudio (`REFERENCIA_RECUERDO`, R31):

| Elección | Estudios |
|---|---|
| 2004 | 2636-2754 |
| 2008 | 2758-2917 |
| 2011 | 2923-3121 |
| 2015 | 3124-3142 |
| 2016 | 3146-3240 |
| abril de 2019 | 3247-3267 |
| noviembre de 2019 | desde 3269, con el módulo postelectoral |

- Los resultados salen de las resoluciones de la JEC en el BOE (cuadros I y II).
- El voto CERA (censo y votantes) sale de la consulta de resultados de Infoelectoral con «Sólo residentes en el extranjero» para 2004-2016, y de los resultados del voto CERA de la JEC para abril de 2019. Los votantes cuadran con la suma de válidos y nulos.
- Las celdas son los partidos con al menos el 5 % de los votantes, con sus coaliciones y confluencias:
  - 2004 y 2008: PSOE y PP;
  - 2011: PP, PSOE e IU;
  - 2015: PP, PSOE, Podemos (con En Comú, Compromís y En Marea) y Cs;
  - 2016: PP, PSOE, Unidos Podemos (con las confluencias) y Cs;
  - abril de 2019: PSOE, PP, Cs, Unidas Podemos y VOX.
- **Participación de los residentes:** 77,3 % en 2004, 75,3 % en 2008, 71,7 % en 2011, 73,2 % en 2015, 69,8 % en 2016 y 75,7 % en abril de 2019. Sin voto rogado, en 2004 y 2008 votó desde el exterior el 27-32 % del censo CERA; desde 2011, el 5-6 %.
- `objetivos_recuerdo()` deja fuera, con aviso, una elección a la que le falte alguno de los cuatro datos de participación.
- Probado en 22 barómetros de 2006-2020: el raking converge en 9-15 iteraciones, sin recortes, y reproduce el reparto oficial. El efecto de diseño es bajo hasta 2016 (1,03-1,21) y sube en 2019-2020 (1,18-1,37).

## Hallazgos que condicionan el diseño

1. **Los códigos de partido no son estables.**
   - En octubre de 2022 (3380) el CIS renumera toda la lista. Antes era PP=1, PSOE=2 y VOX=18; después, PSOE=1, PP=2 y VOX=3. Está confirmado en los cuestionarios.
   - También se reutilizan códigos de candidato y de problema.
   - La armonización se hace por etiqueta con los `mapa_*.csv`. No se fusionan marcas distintas: UP, Sumar, Podemos, Podemos-IU-AV, Más País… aparecen en los meses en que el CIS las ofrece.
   - Solo se unifican variantes de la misma opción, documentadas en la nota: JxCat/Junts, Sumar/Movimiento Sumar en el mismo código, la errata «Compromiso por País Vasco» y las variantes de CC.
2. **Ponderación (R10).**
   - Desde noviembre de 2023 la muestra efectiva baja de ~3.500 a ~2.000 y el margen al 50 % pasa de ±1,6 a ±2,2 pp.
   - La muestra sin ponderar tiene ≈47-50 % de personas con estudios superiores. Eso explica que el ajuste por nivel educativo duplique el efecto de diseño.
   - Las fichas técnicas no detallan el ajuste. Desde nov-2025 (3530) remiten a la página «Muestra y ponderación» del CIS, que incluye el nivel educativo entre las variables.
   - Según la variación del peso en los microdatos, hasta mayo de 2022 PESO solo corrige el reparto por comunidades (19 valores por estudio; sexo y edad van por cuotas), salvo en oct-2021, ene-2022, abr-2022 y may-2022, en que es constante dentro de comunidad × sexo × edad. Desde jun-2022 es constante dentro de comunidad × sexo × edad × tamaño de municipio; desde nov-2023 entra además el nivel de estudios.
3. **La no respuesta está declarada como *user-missing* en los .sav.** Hay que leer con `haven::read_sav(user_na = TRUE)` o `pyreadstat.read_sav(..., user_missing=True)`. Si no, NS y NC se pierden como NA.
4. **Los códigos de no respuesta varían entre estudios.**
   - Partidos: 98/99 → 998/999 → 9998/9999.
   - Problemas: 98/99 → 998/999.
   - EDAD: 99 o 999 según el estudio, y en 3489 hay una persona real de 99 años.

   Los códigos de no respuesta se toman siempre del propio estudio.
5. **Líderes.** Se emparejan por nombre, no por posición. «No conoce» es unas veces el código 97 y otras un filtro previo (R14).
6. **No existen** las series de situación política ni de situación económica prospectiva: ninguno de los 65 cuestionarios las incluye. La situación económica general y personal falta en marzo de 2022 (R03).
7. **Barómetros atípicos.**
   - 3410 y 3420 son postelectorales, con n de 7.407 y 10.101. En 3410, 3413 y 3420 la intención de voto usa enunciados electorales específicos (B).
   - 3489 amplía la muestra de la Comunitat Valenciana: 1.062 entrevistas, frente a unas 400 en los meses vecinos. Eso explica su deff, sin que haya cambio de método (R11, descartada).
   - 3587 (nov-2026) tiene 8.034 entrevistas, con un mínimo de 200 por comunidad, y es anterior a las generales del 29 de noviembre: la intención de voto lleva enunciado preelectoral (B, R43). No valora a líderes ni a ministros; solo pregunta por la confianza en Pedro Sánchez y en Alberto Núñez Feijóo, que no se incorpora.
   - En 3587, INTENCIONGR y VOTOSIMG reparten por territorio: en Navarra, quien dice «PP» va con UPN-PP (código 1501, con la etiqueta «UPN» en INTENCIONGR; aquí, `UPN_PP`); en la Comunitat Valenciana, quien dice «Frente Amplio» o «Podemos» va con Compromís: Front Valencià (`COMPROMIS_PODEMOS_EUPV`); en Canarias y Baleares, con UPC y Ara Més-Front Ampli. Por eso la suma de cada partido no es la misma en la respuesta literal. Sumar deja de figurar en la lista y pasa a ser «Frente Amplio (CHA-FA en Aragón y Comuns-FA en Cataluña)»: las dos series no se unen, y el cambio queda marcado como R44 (B) en las seis preguntas de partido.
8. **Errores en los ficheros del CIS, corregidos en el pipeline.**
   - 3582 (oct-2026): `ESTUDIOS` viene vacía (5.010 de 5.024 casos como N.C.). Se reconstruye desde `NIVELESTENTREV` con la correspondencia de 3571 y 3577; la distribución resultante coincide con la de 3577 a menos de 0,5 pp. La ponderación no está afectada: `ESCIDEOL` reproduce la cifra publicada.
   - 3502: el código 0 de `INTENCIONGALTER` (1.205 casos filtrados) está etiquetado «N.C.»; se trata como «No procede».
   - Códigos de partido sin etiqueta en 3457, 3502 y 3577, y etiquetas ambiguas en 3405 («PNC») y 3413 («Existe»): se resuelven en `codigos_sin_etiqueta.csv`.
   - Las notas de estimación de 3384, 3403, 3435, 3445, 3478, 3505, 3510, 3514, 3562 y 3567 dan una intención directa que el fichero de microdatos publicado no reproduce exactamente (22 cifras, desviación de 0,05 a 0,23 puntos; las mayores, PP y VOX en 3567 y VOX en 3435). En los ocho barómetros con avance de resultados, el avance sí cuadra: la nota parece calcularse con una versión anterior del fichero. Sin confirmar con el CIS.
9. **No respuesta armonizada por tipo, no por código:** NS (no sabe, «no sabe todavía»), NC (no contesta), NR (no recuerda) y NP (no procede: el entrevistado no recibió la pregunta). NP queda fuera de la base de los porcentajes; NS, NC y NR cuentan en ella, como en las publicaciones del CIS.

## Web

- **Cálculo en el navegador.** Cada vista descarga solo las columnas que necesita (unos cientos de KB) y agrega los microdatos con la ponderación del estudio. No hay servidor.
- **Paneles configurables.** Ocho tipos de gráfico: evolución mensual (líneas, con media móvil de 3 barómetros opcional), un barómetro (barras apiladas al 100 % por grupo), comparación de dos barómetros (con significación), mapa de calor meses × respuestas, transferencias de voto (recuerdo → respuesta actual), dispersión de grupos (dos indicadores, cada punto un electorado o un grupo de perfil), mapa por comunidades y «cada punto, una entrevista» (nube en canvas de todas las entrevistas, sin ponderar y con la muestra igualada por barómetro, coloreada según dos problemas; lleva su propio banner de 1584 × 396). Cruce por una variable de perfil, filtro por otra, periodo, exclusión de NS/NC de la base y margen de error. Hasta 12 respuestas o grupos por panel. Tabla, CSV y PNG por panel; enlace compartible con la configuración.
- **Reponderación por recuerdo de voto (opcional, desactivada por defecto).** `R/recuerdo.R` añade `peso_recuerdo`: raking de los pesos del CIS a cinco márgenes. Participación de todos los que podían votar, con la de los residentes en las generales de referencia (la de cada barómetro antes de 2021, ver «Recuerdo antes de 2021»; 10N 2019 hasta ago-2023; 23J 2023 desde sep-2023, en 3420 con el recuerdo del módulo postelectoral); votó o no votó sale del recuerdo y, si este es NS/NC/no recuerda (≈10 % del peso), de la pregunta de participación. Reparto de los votantes que recuerdan su voto entre los partidos principales y el resto, con las cuotas sobre votantes. Sexo, grupo de edad y estudios: la distribución que da el peso del CIS. Fuera quedan quienes no tenían edad o derecho a voto y quienes no responden a ninguna de las dos preguntas (<1 % del peso). La abstención reponderada sobre el total queda en 29,6-30,1 %. Tolerancia 1e-6, máximo 200 iteraciones. Cota de seguridad del factor de ajuste (peso reponderado / peso del CIS) en [0,2, 5]: si algún peso la supera se recorta y se vuelve a rastrillar (hasta cinco pasadas); una cota más estrecha, como 0,3-3, desharía el ajuste de la participación, que exige factores de hasta 5,0 para quien declara no haber votado. Con los barómetros publicados no recorta nada. Datos en `inventario/resultados_electorales.csv`; efecto de diseño resultante, iteraciones, porcentaje de entrevistas recortadas y desvío máximo de los márgenes en `inventario/deff_recuerdo.csv` (deff de 1,4 a 3,0; recorte y desvío, 0). Hasta oct-2026 había un solo margen de recuerdo que excluía NS/NC: la abstención sobre el total quedaba en 26,7 % de media. Recalculada esa variante para los 64 barómetros (`scripts/11_sensibilidad_recuerdo.R`, `inventario/sensibilidad_recuerdo.csv`), la intención directa de cada partido difiere menos de 0,25 puntos de la del raking actual; solo «No votaría» baja hasta 1,5 puntos. No se publica un segundo peso. Es una estimación propia: no reproduce las tablas del CIS y hereda la deriva del recuerdo.
- **Acumulación de barómetros.** Transferencias, dispersión y mapa suman varios barómetros consecutivos para ganar muestra, sin cruzar rupturas C; en la dispersión, los dos ejes usan los mismos barómetros. La media móvil de las líneas es la misma acumulación con tres barómetros: una estimación conjunta en la que cada estudio pesa según sus entrevistas. Un barómetro sin la pregunta, o en el que la respuesta no existía, no cuenta, y ese mes no tiene punto.
- **Líderes y ministros.** La valoración de líderes (batería VALORALIDERES; P25 en ene-2021) y la de ministros (VALMINIS, trimestral; P20 en ene-2021 y P28 en abr-2021) se emparejan por nombre. Gabriel Rufián no figura en ninguna de las dos baterías: solo aparece en la preferencia como presidente (desde feb-2025). Irene Montero se valora como ministra entre ene-2021 y oct-2023 y aparece en la preferencia como presidente desde dic-2022. Antes de 2021 las dos baterías no tienen nombre propio: son preguntas P{nn}{kk} con el nombre como etiqueta de la variable y «No conoce» entre las de valor. `02_crosswalk.py` las detecta (en los trimestrales, la primera es la de líderes y la segunda la de ministros; 2914, oct-2011, solo trae ministros) y las escribe en `lideres.csv` con su escala. De nov-2019 a dic-2020 se llaman {pregunta}_{k} y se fijan a mano en `BATERIAS_A_MANO`, comprobadas en cada cuestionario: en 2020 hay antes otra batería de 1 a 10 sobre lo que cada líder «está diciendo y haciendo sobre la COVID-19», que no es la valoración general. La escala: **0-10 hasta ene-2019 (3238) y 1-10 desde feb-2019 (3240)**. La media usa los códigos de esa escala. Las dos escalas no se comparan: es una ruptura de tipo C. La misma persona con otra grafía se une con `ALIAS_LIDERES`.
- **Navegación y exportación.** La pestaña activa va en la dirección (`#que`, `#series`, `#est`, `#meth`, `#datos`; la estimación elegida, en `#est=base.votante.reparto.alfa`) y el botón atrás funciona; las pestañas se recorren con las flechas. «Restablecer paneles» pide confirmación y «Quitar» se puede deshacer. El CSV y el PNG de cada panel llevan al pie las rupturas marcadas; en el CSV, los textos que empiezan por `=`, `+`, `-` o `@` llevan un apóstrofo delante para que la hoja de cálculo no los ejecute. La web solo carga de los metadatos las notas de los estudios B; la descarga completa los incluye todos.
- **Serie desde 2006.**
  - Los paneles iniciales, los enlaces con nombre y los paneles nuevos arrancan en enero de 2019 (`DESDE_DEFECTO`, `comun.js`); en «Configurar» se puede volver a marzo de 2006. Un panel guardado o un enlace sin inicio, de antes de la ampliación, arranca también en 2019 (`conPeriodo()`), y el editor guarda siempre el inicio para no confundirlo con «toda la serie».
  - El eje de cada serie empieza en el primer mes con dato: muchas preguntas no existen en toda la serie (la intención directa recodificada, desde abr-2015).
  - La línea salta los meses sin la pregunta, pero se corta en huecos de más de 6 barómetros (`HUECO_MAX`, `grafico.js`). Con 6 no se cortan los líderes trimestrales de 2006-2018.
  - Líderes y ministros se guardan en la web desplazados en uno (0 = sin dato, 1-11 = valores 0-10; campo `desplazamiento` de la columna), porque hasta ene-2019 el 0 es un valor.
  - Con el peso homogéneo con estudios, los meses anteriores a 2021 quedan sin dato (no hay `peso_estudios`).
- **Reglas fijas:** no se muestra ningún punto con menos de 50 entrevistas sin ponderar; margen de error al 95 % con el efecto de diseño de cada estudio; rupturas C marcadas en color y B en punteado; no se calcula la variación mensual a través de una ruptura C (decisión sobre R19).
- **Veda (art. 69.7 LOREG: cinco días antes de la votación, del 24 al 28 de noviembre; la web la mantiene también el 29).** Sin retirada automática. El flujo de publicación conserva un interruptor manual (Actions > Publicar > Run workflow > «Forzar el modo veda») que publica la web sin las series electorales, sin la descarga del fichero completo y con una imagen de vista previa sin series de voto. Un cambio en `main` durante la veda vuelve a publicar en modo normal salvo que se lance a mano con la casilla. «Construye tu estimación» y la probabilidad de ir a votar se retiran también en ese modo.

- **Panel insertable.** `web/embed.html` pinta un solo panel con el mismo motor que el explorador, para ponerlo en otra página con `<iframe>`: `embed.html?p=<panel codificado>` (el botón «Insertar» de cada panel copia el código completo) o `embed.html?preset=<nombre>&i=<n>`; `&tema=claro|oscuro` fuerza el tema. Sin editor ni paneles guardados; «Configurar», «Duplicar» y «Quitar» no aparecen y las notas van plegadas. Avisa de su altura a la página contenedora con `postMessage({ bab: 'altura', altura })`, para quien quiera ajustar el iframe: `addEventListener('message', e => { if (e.data?.bab === 'altura') iframe.style.height = e.data.altura + 'px'; })`. Lleva `noindex`; la prueba de la web lo pinta con tres paneles.

## Estimación de voto («Construye tu estimación»)

- **Rejilla.** `estimacion/rejilla.R` calcula, en cada barómetro, las 240 combinaciones de cuatro supuestos: base (intención directa, INTENCIONGR, o voto + simpatía, VOTOSIMG) × quién vota (todos los que declaran voto en la base; probabilidad de ir a votar 8-10, 9-10 o 10; todos ponderados por probabilidad/10) × reparto de quien no sabe o no contesta (nada; cascada simpatía → cercanía → recuerdo, recuerdo → simpatía → cercanía o cercanía → simpatía → recuerdo; solo simpatía; regresión) × corrección por recuerdo α (0, 0,25, 0,5, 1). Salidas: `rejilla.csv.gz` (estimación y margen por partido) y `rejilla_info.csv.gz` (n, n efectivo, % sin asignar).
- **Detalles.** Votante probable: con escala (desde sep-2022), quien da la probabilidad elegida y no dice que no votaría; sin escala pero con voto declarado, cuenta; sin escala en el barómetro, cuenta quien no dice que no votaría. La cascada asigna la primera respuesta válida; el recuerdo solo si ese partido se ofrece en la intención del barómetro. La regresión es un logit multinomial (`nnet::multinom`, decay 0,01) ajustado en el mismo barómetro sobre quienes declaran voto en la base, con ideología, recuerdo, valoración de los líderes valorados por al menos la mitad, sexo y edad; los indecisos reciben votos fraccionarios. Peso con corrección parcial: peso del CIS × (peso_recuerdo / peso del CIS)^α. Porcentajes sobre voto válido (partidos y en blanco). Las candidaturas se agrupan como en la estimación del CIS (Unidas Podemos hasta mar-2023; en abr-may 2023, Podemos en Unidas Podemos e IU, Más País y Compromís en Sumar; Sumar con sus socios en jun-dic 2023, Podemos aparte desde ene-2024, Frente Amplio con Sumar desde oct-2026). Desde nov-2026 se suman también en Sumar las candidaturas territoriales de ese espacio (Compromís: Front Valencià, UPC y Ara Més-Front Ampli), que el CIS publica aparte: `07_estimacion.R` suma las mismas filas del CIS. UPN-PP se suma en el PP, como en la nota del CIS (18,2 % sobre censo = 18,05 del PP + 0,17 de UPN-PP).
- **Margen de error.** 1,96 · √(p(1 − p)/n efectivo), con n efectivo = (Σw)²/Σw² sobre los votantes con partido. `estimacion/modelos.R` calcula M1 a M4 con remuestreo (B = 100; 25 en M4) para comprobar la aproximación.
- **Modelos de referencia.** M1 = voto + simpatía / todos / sin reparto / α 0; M2 = lo mismo con α 1; M3 = intención directa / probabilidad 9-10 / cascada simpatía → cercanía → recuerdo / α 1; M4 = igual con regresión. La rejilla reproduce `resultados_modelos.csv` en los cuatro (diferencia máxima 0,005, el redondeo).
- **Estimación del CIS.** `estimacion_cis.csv`: transcripción de la nota de estimación de cada barómetro (un PDF por estudio, dirección en la tabla), sobre voto válido. El CIS cambió de modelo en mayo de 2022. `cotejo_estimacion_cis.py` vuelve a leer la tabla del texto de cada PDF (pdftotext) y la coteja fila a fila: coinciden las 1.088 cifras.
- **Cinco generales.** `historico_armonizar.py` lee los microdatos de 11 encuestas del CIS (3114, 3134, 3141, 3238, 3240, 3242, 3257, 3261, 3263, 3411, 3415; se descargan de cis.es y se extraen en `estimacion/extract/<estudio>/`, fuera del repositorio), asigna los partidos por la etiqueta y los agrupa como concurrieron. `historico_rejilla.R` las repondera como la serie principal (participación y reparto del recuerdo de las generales anteriores; resultados en `resultados_historicos.csv`, con el voto exterior de 2011, 2015 y 2016 aproximado), calcula la rejilla con la misma función, añade los barómetros 3410 y 3413 y escribe el error de cada combinación (`historico_rejilla.csv`, `historico_resumen.csv`). El preelectoral 3117 (20D-2015) no se puede descargar: su ficha en cis.es da error.
- **Publicación.** La rejilla va en el repositorio y se recalcula a mano con cada barómetro nuevo; `scripts/07_estimacion.R` la pasa a `web/datos/estimacion.json` y no escribe nada en modo veda. La prueba de la web comprueba los cuatro atajos en el último barómetro y una muestra del resto.

## Pendiente

- R24 (cambio de la población de referencia de la ponderación, mar-2025): verificado en los datos. Los márgenes de sexo × edad que fija el peso son idénticos de jun-2024 a feb-2025 y cambian en mar-2025 a valores nuevos que se mantienen (65 y más: de 25,72 % a 26,02 %; 35-44: de 17,1-17,3 % a 16,4 %); el salto es menor de un punto y no se distingue en comunidad, tamaño de municipio ni estudios. Efecto inferior a dos décimas en los porcentajes nacionales; queda como ruptura técnica, sin corte.
- `referencias_cis.csv`: 1.364 cifras. Intención directa recodificada (INTENCIONGR) de los 65 barómetros desde las notas de estimación del CIS (`scripts/10_referencias_notas.py`; «Otros partidos» y las cifras de 0,1 % ajustadas por el CIS quedan fuera, y las filas que agrupan dos categorías se comprueban como suma, con una décima de tolerancia) y 284 cifras de los avances de resultados de nueve barómetros (entre ellos, ene-2021, oct-2021, oct-2022, oct-2023, mar-2025, mar-2026, oct-2026 y nov-2026) más la serie de ideología. 22 cifras de las notas (10 barómetros) difieren del fichero entre una y dos décimas: `referencias_excepciones.csv` les da tolerancia 0,11 o 0,25 con el motivo. Problemas (la vivienda, en primera mención), preferencia como presidente, cercanía y recuerdo solo tienen referencias en nov-2026; faltan en los demás meses y para simpatía.
- Si el CIS corrige el fichero de 3582, retirar la reconstrucción de `ESTUDIOS`.
- Las 76 comprobaciones de códigos sin lista en el libro de códigos se apoyan solo en el .sav.

Las conclusiones son provisionales. Se derivan de la documentación del CIS y de comprobaciones puntuales en los datos, no de una evaluación del efecto de cada cambio sobre las series.
