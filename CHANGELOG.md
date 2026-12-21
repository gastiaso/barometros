# Cambios

Registro de los cambios que afectan a los datos publicados (Parquet, columnas de la web), al método o a lo que ve quien usa la web. Los arreglos menores quedan en el historial de git. Fechas en formato AAAA-MM-DD; el último barómetro incorporado figura entre paréntesis.

## v2026-11 (21 de diciembre de 2026): barómetro de noviembre de 2026, estudio 3587

Un barómetro más: 225 en total y 691.769 entrevistas. Los 224 anteriores no cambian, salvo la columna de Íñigo Méndez de Vigo (abajo).

El barómetro de noviembre:

- **Muestra** de 8.034 entrevistas (lo habitual son 4.000-5.000), con un mínimo de 200 por comunidad. Campo del 10 al 17 de noviembre, antes de las generales del día 29.
- **Sin valoración de líderes ni de ministros**: el cuestionario solo pregunta por la confianza en Pedro Sánchez y en Alberto Núñez Feijóo, que no se incorpora. Las series de líderes tienen un hueco ese mes.
- **Ruptura R43 (B)**: la intención de voto lleva enunciado preelectoral («Y en las próximas elecciones generales al Parlamento español, ¿a qué partido votará Ud.?»). La heredan la intención recodificada y voto + simpatía, como en junio y julio de 2023 (R07).
- **Ruptura R44 (B), de Sumar a Frente Amplio**, en las seis preguntas de partido. Sumar deja de figurar en la lista del CIS y pasa a ser «Frente Amplio (CHA-FA en Aragón y Comuns-FA en Cataluña)». La recodificación separa además Compromís: Front Valencià, Ara Més-Front Ampli y UPC, que recogen respuestas de Frente Amplio y de Podemos. En la intención recodificada, Sumar pasa del 4,5 % al 0 %, Frente Amplio del 0 % al 4,1 % y Podemos del 2,2 % al 0,5 %. Sumar y Frente Amplio siguen siendo series distintas.
- **Recuerdo de voto**: sigue siendo el de las generales de julio de 2023; la referencia de `peso_recuerdo` no cambia.
- **Paneles por defecto**: el de intención de voto por edad incluye a Frente Amplio junto a Sumar; sin eso, en noviembre quedaba dentro de «Resto de respuestas».

Partidos y candidatos:

- «Frente Amplio (CHA-FA en Aragón y Comuns-FA en Cataluña)» va con `FRENTE_AMPLIO`; «Coalición Canaria-Municipalistas Primero Canarias», con `CC`; «Compromís: Front Valencià», con `COMPROMIS_PODEMOS_EUPV` (mismo código, 1004), que en la web sigue llamándose «Compromís-Podemos-EUPV».
- Identificadores nuevos: `UPN_PP`, `UPC`, `ARA_MES_FRONT_AMPLI`, `DEMOCRACIA_21`, `IUSTITIA_EUROPA`, `PCTE` y `COALICION_PSOE_IZQUIERDAS`.
- `UPN_PP` recoge también el código 1501 de la intención recodificada, que el fichero etiqueta «UPN»: son 33 entrevistas de Navarra, 26 que dijeron «PP» y 7 que dijeron «UPN-PP». `UPN` se mantiene en cercanía y en el recuerdo de 2023.
- Las respuestas sin partido concreto («la izquierda», «la derecha») van a `OTROS_PARTIDOS_DE_IZQUIERDA` y `OTROS_PARTIDOS_DE_DERECHA`, que ya existían en 2023.
- **Los identificadores de candidatos quedan fijos** (`ULTIMO_ESTUDIO_NUMERADO`, `05_revision.py`): los nuevos toman los números siguientes en vez de renumerar a los demás. Emilio Delgado es `CAND_056`; Ada Colau sigue siendo `CAND_049`, el que tenía desde diciembre de 2018. Lo mismo vale para los problemas.
- **Las etiquetas de las variables cerradas también quedan fijas** (`REFERENCIA_HASTA`, `R/armonizar.R`): la referencia es el último barómetro de cada tramo hasta octubre de 2026, no el último publicado. El .sav de 3587 escribe de otra forma Ceuta, Melilla y Baleares y corta a 120 caracteres seis niveles de estudios; sin esto habrían cambiado en toda la serie, y el mapa por comunidades habría perdido Ceuta y Melilla.

Estimación y validación:

- **«Construye tu estimación»**: rejilla de noviembre añadida; la de los demás barómetros no cambia. Desde noviembre de 2026, Compromís: Front Valencià, UPC y Ara Més-Front Ampli se suman en Sumar, con Frente Amplio, como en la intención directa: 93 de las entrevistas que el CIS recodifica en esas tres filas dijeron «Frente Amplio». El CIS las publica aparte (Frente Amplio, 5,7 %; Compromís: Front Valencià, 1,8 %; UPC, 0,4 %; Ara Més-Front Ampli, 0,3 %), y la web las suma también en su estimación (8,2 %) para comparar lo mismo. UPN-PP se suma en el PP, como hace el CIS en su nota.
- **102 cifras de referencia nuevas** (99 del avance de resultados y 3 de la nota de estimación), 1.364 en total. Por primera vez hay de problemas, preferencia como presidente, cercanía y recuerdo.
- `10_referencias_notas.py` y `cotejo_estimacion_cis.py` leen el formato nuevo de la nota, que añade el intervalo de cada partido.

Correcciones:

- **Íñigo Méndez de Vigo, en una sola columna.** En julio y octubre de 2015 la batería de ministros lo nombra con los dos apellidos, y el Parquet lo separaba en `ministro_inigo_mendez_de_vigo_y_montojo` (2015) y `ministro_inigo_mendez_de_vigo` (2017-2018). La primera columna desaparece y sus 790 valoraciones pasan a la segunda (`ALIAS_LIDERES` en `02_crosswalk.py`). Ningún otro líder ni ministro estaba partido.
- **Corregida la entrada de la v2026-10.1**: decía que `peso_recuerdo` no tiene dato antes de 2021, y lo tiene en los 224 barómetros.

## v2026-10.1 (12 de diciembre de 2026): la serie empieza en marzo de 2006

Revisión de la v2026-10 con el mismo último barómetro (octubre de 2026, estudio 3582) y 160 barómetros más, de marzo de 2006 (estudio 2636) a diciembre de 2020: 224 en total y 683.735 entrevistas (PR #21). Las cifras de 2021-2026 no cambian, salvo «Ninguno», N.S. y N.C. en las preguntas de problemas (al final de esta entrada).

Ampliación a 2006-2020 (PR #21):

- **Fuentes**: los 160 ZIP del CIS van como recursos de la release `fuentes-2006-2020`, no en el repositorio; los baja `scripts/fuentes.py`, que comprueba sus huellas con `datos/fuentes_2006_2020.sha256`. Los estudios sin `.sav` se convierten desde el ASCII y su sintaxis SPSS (`scripts/lib/sintaxis_spss.py`).
- **Crosswalk antes de 2020**: etiquetas antiguas, firma de categorías y nombre más R; las baterías de líderes y ministros de noviembre de 2019 a diciembre de 2020, fijadas a mano. Mapas de problemas, partidos y candidatos de 2006-2020: IU-ICV va con IU, y «Unidos Podemos» (2016-2019), con Unidas Podemos.
- **Pesos**: 1 donde la ficha técnica dice «Ponderación: No procede» (153 de 160); `peso_estudios`, sin dato antes de 2021 (sus márgenes son de 2023); `peso_recuerdo`, con la elección de referencia de cada estudio (ver «Recuerdo de voto»).
- **Rupturas R31-R42**: referencias del recuerdo, escala de líderes (de 0 a 10 hasta enero de 2019), precódigo de problemas desde mayo de 2019, tableta (noviembre de 2019) y teléfono (abril de 2020), COVID y estudios (2013).
- **Enunciados** (`04_enunciados.py`): en persona, hasta marzo de 2020, las dos preguntas de economía leían «regular», y por teléfono no; los cuestionarios escaneados de 2006-2014, sin texto, toman la versión del primero con texto. Diez B falsas de 2018-2019 desaparecen y la economía personal pasa a B en abril de 2020.
- **Recuerdo de voto**: referencia por estudio, con los resultados de la JEC en el BOE y el voto CERA de Infoelectoral y la JEC.
- **Validación**: con las marginales del CIS de los 160 barómetros nuevos coinciden 1.622 de 1.712 pares estudio-concepto y las 1.463 medias de líderes; los 90 pares restantes se explican por cómo tabula el CIS (suma de menciones desde 2019, N.S. en la segunda y tercera mención hasta 2016, intención recodificada, recuerdo sobre votantes).
- **Web**: periodo por defecto desde 2019; el eje empieza en el primer mes con dato; los huecos de más de 6 barómetros cortan la línea; los líderes con escala de 0 a 10 van desplazados. Al abrir, la web descarga 5,6 MB (antes, 3,0 MB).

Cambio en 2021-2026:

- **«Ninguno», N.S. y N.C. en las preguntas de problemas solo cuentan en la primera mención**, como en las marginales del CIS.
  - Desde mayo de 2019 el CIS anota «Ninguno» también en la segunda y la tercera mención de quien no da más problemas, y la web lo sumaba.
  - «Ninguno» como problema personal baja en 2021-2026 del 18-40 % al 5-11 %; N.S. y N.C. bajan unas décimas. El resto de categorías no cambia.
  - Un problema concreto citado después de una primera mención así se conserva: son unos 300 casos en 2006-2026.

## v2026-10 (6 de noviembre de 2026): primera versión etiquetada de los datos

Primera release de los datos (`.github/workflows/version.yml`): Parquet, metadatos, inventario y sumas SHA-256 construidos desde este commit con el entorno fijado. Incluye los niveles 3 y 4 de la auditoría y el peso homogéneo con nivel de estudios, además de lo publicado desde el 24 de octubre. Los datos llegan hasta el barómetro de octubre de 2026 (estudio 3582).

Peso homogéneo con nivel de estudios (PR #18):

- **Nueva columna `peso_estudios`** en el Parquet y en la web: para los barómetros anteriores a noviembre de 2023, el peso del CIS ajustado por raking al nivel de estudios dentro de cada grupo de sexo y edad, con la estructura educativa de noviembre-diciembre de 2023 (`inventario/margenes_estudios.csv`, generado por `scripts/13_margenes_estudios.R`; sustituible por el INE); desde noviembre de 2023, el peso del CIS. Opción «Peso homogéneo con nivel de estudios desde 2021» en el editor de cada panel: con ella R10 deja de cortar las series y queda como ruptura B con nota. `inventario/deff_estudios.csv` y `deff_estudios` en `metadatos.json`. `rastrillar()` admite una cota propia (`cota`); para este peso, [0,2, 10]. Nota metodológica, documentación y README. Las cifras con el peso del CIS y con el peso reponderado por recuerdo no cambian.

Nivel 4 de la auditoría (PR #17):

- **Validación con las notas de estimación del CIS**: `scripts/10_referencias_notas.py` extrae la intención directa recodificada («voto directo en la encuesta») de las 64 notas y la añade a `inventario/referencias_cis.csv` (1.077 cifras nuevas; 1.262 en total). 22 cifras de diez barómetros no cuadran con el fichero publicado (de 0,05 a 0,23 puntos; las mayores, PP y VOX en junio de 2026): quedan con tolerancia y motivo en `inventario/referencias_excepciones.csv` y anotadas en la documentación. `R/validar.R` y la prueba de la web admiten indicadores que suman categorías (`A+B`).
- **Web**: «Qué cambia en el último barómetro» arranca cerrado también en pantallas de menos de 800 px de alto (antes, solo en el móvil); la preferencia de abierto/cerrado se sigue recordando.
- **Tarjeta mensual** (`scripts/12_tarjeta.py`, en cada publicación): imagen de 1200 × 675 con los cambios significativos del último barómetro (los mismos que el resumen de la web) y un texto de hasta 280 caracteres, en `img/tarjeta.png` e `img/tarjeta.txt` de la web publicada.
- **Panel insertable** (`web/embed.html`): botón «Insertar» en cada panel que copia el código de un `iframe`; el panel se pinta solo, con tabla, CSV y PNG, enlaza a la web y avisa de su altura por `postMessage`. `embed.html?preset=<nombre>&i=<n>` para los paneles de los enlaces con nombre.
- **Sensibilidad de la reponderación por recuerdo**: `scripts/11_sensibilidad_recuerdo.R` recalcula la variante «solo votantes» (la anterior a octubre de 2026) para los 64 barómetros; la intención directa de cada partido se mueve menos de 0,25 puntos, «No votaría» hasta 1,5. Tabla en `inventario/sensibilidad_recuerdo.csv`; no se publica un segundo peso.

Nivel 3 de la auditoría (PR #15):

- **Recuerdo y participación de septiembre de 2023 (3420, postelectoral)**: se toman del módulo postelectoral (RECUERDO1, PARTICIPACIONG1, RECUVOTOG1R), que preguntan por las generales del 23J, en vez de las preguntas habituales, que ese mes seguían refiriéndose a 2019. R09 (cambio de referencia del recuerdo) pasa de octubre a septiembre de 2023; la reponderación por recuerdo de ese barómetro se ajusta al 23J (efecto de diseño 1,47 en vez de 1,73). Cambian `recuerdo_voto`, `recuerdo_votantes_r`, `participacion_g` y `peso_recuerdo` del estudio 3420 en el Parquet; el resto de estudios no cambia. Ese mes el voto por correo queda como categoría aparte de la participación. La rejilla de «Construye tu estimación» de septiembre de 2023 (`estimacion/rejilla.csv.gz`) está recalculada con los nuevos pesos: con la corrección por recuerdo, ese mes el PP sube unos 3 puntos y Sumar y VOX bajan unos 2 (M3: PP 34,6 % y PSOE 32,2 % en vez de 31,3 % y 30,9 %); las combinaciones sin corrección no cambian. Nuevo `inventario/variables_manuales.csv` para imponer una variable a un concepto en un estudio (`02_crosswalk.py`).
- **No respuesta precedida de «(NO LEER)»** («(NO LEER) No recuerda») se reconoce como tal; hasta ahora solo afectaba a variables no armonizadas.
- **Deriva de las menciones en las preguntas de problemas (R30)**: el número de problemas que cita cada persona sube sin cambio de enunciado (problemas personales: de 1,7-1,8 a 2,2 de media entre septiembre de 2021 y marzo de 2022, 2,3-2,4 después). Nivel B con nota pública en `prob_per_1` a `prob_per_3` en ese tramo; menciones medias por estudio en `metadatos.json` (`menciones_esp`, `menciones_per`) e `inventario/menciones_problemas.csv`; aviso en la línea de metadatos de los paneles que suman las tres menciones y en la nube de puntos; tabla de estudios de la nota con las menciones medias. Los porcentajes no cambian.
- **Reponderación por recuerdo**: cota de seguridad del factor de ajuste en [0,2, 5] con reajuste si recorta; `inventario/deff_recuerdo.csv` añade `iteraciones`, `pct_recortado` y `desvio_max`. Con los barómetros publicados no recorta nada: los pesos no cambian.
- **R24 verificada**: el cambio de población de referencia de la ponderación (marzo de 2025) se ve en los márgenes de sexo × edad del peso (menos de un punto, constantes antes y después); efecto inferior a dos décimas en las series. Queda como ruptura técnica, sin corte.
- **Nota metodológica**: catálogo de categorías de problemas por barómetro (26 de 97 no están en todos los estudios), desde `inventario/mapa_problemas.csv`.
- **Portada**: «Qué cambia» en el último barómetro (intención, problemas, economía e ideología) con enlace al resumen completo.
- **Web**: el índice de la nota metodológica y las anclas internas abren su pestaña (antes devolvían a la portada); las pestañas se reparten en varias líneas; fuente de rótulos autoalojada (Roboto Condensed variable, subconjunto latino, OFL) en lugar de la condensada de cada sistema; la anchura de las etiquetas de los SVG se mide en canvas (`anchoTexto`) en vez de estimarse por carácter, y en «Comparar» las etiquetas largas van en dos líneas; los atajos M1-M4 de la estimación muestran su descripción; en pantallas bajas la lista de respuestas del editor no tiene desplazamiento propio.
- **Repositorio**: `web/js/app.js` repartido en `comun.js`, `datos.js`, `grafico.js`, `paneles.js`, `editor.js` y `app.js` sin cambio funcional (PR #16); pruebas unitarias de R (`tests/testthat/`, también en CI); entorno de construcción fijado (R 4.6.2 e instantánea por fecha de Posit Package Manager); flujo `version.yml` que publica una release con el Parquet, los metadatos y el inventario al etiquetar `vAAAA-MM`.

Nivel 2 de la auditoría (PR #13):

- **Margen de error**: el efecto de diseño se calcula sobre las entrevistas de la propia base (en un cruce, las del grupo) con la fórmula de Kish, en vez de aplicar a todo el del estudio; para porcentajes, intervalo de Wilson sobre el tamaño efectivo n/deff (no se trunca en cero). Cambian `lo`/`hi` en los CSV exportados y, ligeramente, qué diferencias resultan significativas en los cruces. Las cifras puntuales no cambian.
- **Qué cambia en el último barómetro**: corrección por comparaciones múltiples con Benjamini–Hochberg (tasa de falsos descubrimientos al 5 % sobre todas las comparaciones del resumen) en lugar del umbral fijo del 99 %; se mantienen los umbrales de magnitud.
- **Media móvil** centrada (anterior, ese y siguiente); en el último barómetro de cada tramo, los dos anteriores, y el detalle lo marca como provisional.
- **Rupturas** con etiqueta corta (`etiqueta_corta` en `inventario/rupturas_candidatas.csv`): la guía rotula con ella; tooltips, notas y la tabla de la nota metodológica muestran código y etiqueta.
- **Convocatorias electorales** (`inventario/eventos_electorales.csv`, exportado a `metadatos.json`): capa opcional por panel de series («Elecciones»).
- **Enlaces con nombre**: `#voto`, `#edad`, `#transferencias`, `#lideres`, `#problemas`, `#vivienda`, `#economia`, `#ideologia`, `#recuerdo`, `#puntos`.
- **Entrada**: quien ya ha abierto las series en ese navegador entra directamente en ellas; la guía sigue en su pestaña.
- **Modo daltónico** (botón en la cabecera): paleta categórica segura para deuteranopia y protanopia y un trazo distinto por serie en las líneas; los colores de partido se mantienen.
- **Dispersión**: el tamaño de los puntos es el peso del grupo en la muestra ponderada (antes, el número de entrevistas, que queda como opción); la tabla y el CSV añaden ese peso.
- **Mapa**: tramos con cortes redondeados en vez de cinco de igual amplitud sobre el rango observado; tramado para las comunidades cuyo intervalo incluye el total de España; entrevistas por barómetro en la tabla.
- **Nube de puntos**: si el canvas acelerado del navegador deja el lienzo en negro (visto en Firefox), se repinta en un canvas por software; se repinta también al recuperar el lienzo o volver a la pestaña; rótulo «sin ponderar» dentro del lienzo. La paleta tiene valores por defecto si una variable CSS no se resuelve.
- **eslint** mínimo para `web/js` (`npm run lint`), también en CI antes de construir.

Nivel 1 de la auditoría (PR #12):

- Fuentes de `inventario/resultados_electorales.csv` contrastadas con los resúmenes de la Junta Electoral Central en el BOE (BOE-A-2019-17344 y su corrección BOE-A-2019-18147; BOE-A-2023-18907). Las cifras no cambian; cambia la cita. Las del voto CERA siguen procediendo de las actas de las juntas provinciales recopiladas por España Exterior.
- Nota metodológica: se documenta que la participación objetivo de la reponderación excluye el CERA y el reparto entre partidos lo incluye (menos del 1 % de los votantes); se añade un apartado de abreviaturas.
- README: la validación se describe con su cobertura real (185 cifras en 8 de 64 barómetros, de 1 a 55 por barómetro) y el margen de error como «más realista que el de la ficha técnica», no como «honesto»: incorpora el efecto de diseño de la ponderación, no el del muestreo por conglomerados.
- Web: la serie reponderada por recuerdo deja de ser el segundo panel por defecto y pasa al final del bloque electoral; la imagen de vista previa para redes, que captura la primera fila de paneles, deja de incluirla.
- Web: los gráficos de barras van agrupados por defecto; se apilan al 100 % solo con cruce y cinco o más respuestas marcadas (o si se fuerza en el editor, nueva opción «Disposición»). El panel de intención de voto por edad de la configuración por defecto sigue apilado.
- Web: la nube «Cada punto, una entrevista» lleva dentro del lienzo el rótulo «Sin ponderar · muestra igualada por mes · no es una estimación», también en el PNG y el banner.
- Web: la línea de metadatos y el editor explican que en la media móvil cada punto resume ese barómetro y los dos anteriores; «s. d.» pasa a «sin dato» en el detalle de las líneas; «Comparar» explica «s. c.» cuando no hay comparación posible.
- `requirements.txt` con las dependencias de Python; `scripts/03_revision_xlsx.py` (sustituido por `06_revision_xlsx.py`) eliminado.

## 2026-11-04 (barómetro de octubre de 2026, estudio 3582)

- Nueva vista «Cada punto, una entrevista»: nube de entrevistas sin ponderar en canvas, en la portada y en el explorador.
- CI construye en `ubuntu-24.04`.

## 2026-10-24

- Reponderación por recuerdo: la participación se ajusta sobre todos los que podían votar (antes, solo entre quienes recordaban el voto). Cambia la columna `peso_recuerdo` y `inventario/deff_recuerdo.csv`.
- Veda electoral solo manual (variable `VEDA=1` al generar los datos de la web); se retira la activación automática por fecha.
- Mejoras de rendimiento, accesibilidad, navegación y exportación de la web.

## 2026-10-23

- Intención directa de voto por defecto con la recodificación del CIS (INTENCIONGR); la respuesta literal (INTENCIONG) queda como pregunta aparte.
- Reponderación por recuerdo con raking a sexo, edad y nivel de estudios además del recuerdo.
- Media móvil y acumulación solo con los meses que tienen la respuesta.
- Nuevas rupturas documentadas: preferencia como presidente, ocupación, ingresos y agrupaciones del CIS.
- Partidos: un identificador por opción; líderes y ministros de enero y abril de 2021; las variables AUSENTE no se leen.

## 2026-10-22

- Página de entrada «¿Qué es esto?» y aviso «No es la estimación de voto del CIS» en las series de voto.
- Prueba en Chromium (`scripts/08_prueba_web.py`): la web recalcula las referencias del CIS y debe dar lo mismo que R; las pull requests construyen y prueban la web sin publicarla.
- Resumen «Qué cambia en el último barómetro», bloques de respuestas, nuevos cruces y versión móvil.
- Nuevo nombre, «Barómetro a barómetro»; licencias MIT (código) y CC BY 4.0 (datos); CITATION.cff; metadatos para buscadores y redes.

## 2026-10-21

- Primera publicación: pipeline de armonización en R (microdatos en Parquet, metadatos y validación contra cifras del CIS), inventario y revisión en Python, web en GitHub Pages con series, barras, transferencias, dispersión, mapa, mapa de calor, comparación de barómetros y media móvil.
- Microdatos originales del CIS de los 64 barómetros de enero de 2021 a octubre de 2026.
