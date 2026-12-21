# Cómo analizar los datos

Esta página es para quien trabaje con el Parquet fuera de la web, en R o en Python, o se lo encargue a un asistente de IA. Explica qué hay en los ficheros, cómo calcula la web y en qué se equivoca un análisis hecho deprisa. Las funciones del final dan las mismas cifras que la web, y las [cifras de control](#cifras-de-control) sirven para comprobarlo.

> **Si se lo encargas a un asistente de IA**, pásale esta página. Pídele que use las funciones tal cual, que reproduzca las cifras de control antes de dar ninguna otra y que diga qué versión de los datos ha usado.

## Qué descargar

| Para | Dónde |
|---|---|
| Lo último | [`barometros_armonizados.parquet`](https://gastiaso.github.io/barometros/datos/descargas/barometros_armonizados.parquet) y [`metadatos.json`](https://gastiaso.github.io/barometros/datos/descargas/metadatos.json). Cambian cada vez que entra un barómetro. |
| Un informe que se pueda repetir | Los adjuntos de una [versión publicada](https://github.com/gastiaso/barometros/releases) (`vAAAA-MM`): `barometros_armonizados_vAAAA-MM.parquet`, `metadatos_vAAAA-MM.json`, el inventario y sus sumas SHA-256. La serie desde 2006 está a partir de la `v2026-10.1`; la `v2026-10` empieza en 2021. |

## Qué hay en el Parquet

Una fila por entrevista y una columna por pregunta armonizada.

- **`estudio`** es el número del CIS y **`mes`**, el mes del barómetro (`AAAA-MM`). Las fechas de campo están en los metadatos.
- **Respuestas.** Unas columnas guardan el texto de la respuesta (`eco_esp`: «Buena», «Mala»…; `edad_g`: «18-24»…) y otras un identificador estable: partidos (`PSOE`, `PP`, `SUMAR`…) y problemas (`PROB_007`). El texto de cada identificador está en los metadatos: `PROB_007` es «La vivienda».
- **No respuesta.** `NS` (no sabe), `NC` (no contesta) y `NR` (no recuerda) son respuestas y entran en la base, como en el CIS. `NP` (no procede) es quien no tenía que contestar: queda fuera de la base.
- **Valores numéricos:** `ideologia` (1-10), `edad`, `prob_votar` (0-10), `lider_*` y `ministro_*` (valoración; vacía si no sabe o no contesta).
- **Una columna vacía en un mes** quiere decir que esa pregunta no se hizo ese mes.
- **Pesos:**

| Columna | Qué es |
|---|---|
| `peso` | La ponderación del CIS. Es la de la web por defecto. Vale 1 en 153 de los 160 barómetros de 2006-2020, cuya ficha técnica dice «Ponderación: No procede». |
| `peso_estudios` | Peso homogéneo con nivel de estudios, para comparar a través de noviembre de 2023 (R10). Estimación propia. **Vacío antes de 2021.** |
| `peso_recuerdo` | Reponderado por recuerdo de voto, con la elección de referencia de cada estudio. Estimación propia: no coincide con las tablas del CIS. |
| `peso_ccaa` | La variable `PESOCCAA` del CIS, tal cual. La web no la usa. Vacía en casi todos los barómetros anteriores a 2021. |

## Qué hay en los metadatos

`metadatos.json` ocupa casi 1 MB: hay que leerlo con código, no pegarlo entero.

- **`conceptos[columna]`:**
  - `etiqueta`, `tipo` y `categorias` (identificador, texto y si es no respuesta);
  - `estudios`: el nivel de comparabilidad en cada barómetro (A, B, C o AUSENTE) y su `tramo`. Dos meses de tramos distintos no se comparan. Está vacío en líderes y ministros;
  - `rupturas`: los identificadores de las rupturas que afectan a la columna, incluidas las que afectan a todas las series.
- **`rupturas`:** las 42 revisadas, con `tipo` (C = no comparable), `mes`, `conceptos_afectados`, `descripcion` y `evidencia`. La documentación técnica tiene la [tabla de las de tipo C](documentacion_tecnica.md#rupturas-c).
- **`estudios`:** número, mes, título, entrevistas, fechas de campo, efectos de diseño y menciones medias de problemas.

## Cómo calcula la web

1. **Porcentaje de una respuesta.** Por barómetro, la suma de pesos de quien la da entre la suma de pesos de la base. La base son las respuestas no vacías y distintas de NP, con NS y NC dentro. La web permite sacarlos.
2. **Problemas.** Es el porcentaje de entrevistados que citan el problema en cualquiera de sus hasta tres menciones, y cada persona cuenta una vez. La base es quien tiene una primera mención distinta de NP. «Ninguno», NS y NC solo cuentan en la primera mención: en el Parquet, en la segunda y la tercera ya son NP.
3. **Medias.** Media ponderada de los valores no vacíos.
4. **Margen de error al 95 %**, con el tamaño efectivo n / deff. El deff es el efecto de diseño de Kish del grupo calculado: n · Σw² / (Σw)².
   - En los porcentajes, el intervalo de Wilson.
   - En las medias, ± 1,96 · √(deff · varianza / n).
   - No incluye el efecto de la estratificación ni de los conglomerados.
5. **Menos de 50 entrevistas** sin ponderar en la base: sin dato.
6. **Un mes en que la respuesta no existía** (el partido no se había fundado, el problema no estaba en la lista) no tiene dato. No es un 0 %.
7. **No se calculan variaciones a través de una ruptura C** de la columna.
8. **Cruces:** se filtra la base por el grupo (por ejemplo, `edad_g == "18-24"`) y se calcula igual, con el efecto de diseño del grupo. Quien no tiene dato en la variable del cruce (vacío o NP) queda fuera; «No contesta» es un grupo más.

## Errores frecuentes

| Error | Qué pasa | Cómo evitarlo |
|---|---|---|
| Buscar «vivienda» en el Parquet | No aparece: es `PROB_007`. «La ocupación de viviendas» (`PROB_081`) es otra respuesta. | Buscar en `conceptos[...].categorias` y usar el identificador. |
| Contar solo la primera mención | La vivienda, en octubre de 2026, da 29,9 % en vez de 55,7 %. | Las tres menciones, como la web y el CIS (`problema()`). Para seguir la tendencia de muchos años, la primera mención: la gente cita cada vez más problemas (R30): como problemas de España, 2,3 de media en marzo de 2006 y 2,7 en octubre de 2026. |
| Comparar líderes antes y después de febrero de 2019 | La escala pasa de 0-10 a 1-10 (R32) en la misma columna, y las medias no son comparables. | No cruzar R32. La etiqueta de los metadatos lo avisa. |
| Usar `peso_estudios` en toda la serie | No tiene dato antes de 2021: según cómo se agregue, la serie empieza en 2021 sin avisar o los meses anteriores salen vacíos. | `peso` antes de 2021. `peso_estudios` sirve para comparar 2021-2023 con lo posterior a noviembre de 2023. |
| Comparar a través de noviembre de 2023 con `peso` | El CIS empezó a ponderar por estudios (R10), y una parte del cambio es solo de ponderación. | `peso_estudios` en 2021-2026, o no cruzar R10. |
| Comparar a través de abril de 2020 | La entrevista pasa a ser telefónica (R35) y cambia todo: por ejemplo, en persona se leía la opción «regular» en las preguntas de economía, y por teléfono no. | Ninguna comparación cruza esta fecha. |
| Seguir el recuerdo de voto | La elección de referencia cambia (R31 y R09), de 2004 a 2023. | Comparar solo dentro del mismo tramo. |
| Llamar «estimación» a la intención de voto | `intencion_voto` es la respuesta directa e `intencion_voto_r` la recodificada por el CIS, no su estimación. | Decir «intención directa». Las estimaciones están en la pestaña «Construye tu estimación», con los supuestos a la vista. |
| Comparar con el «TOTAL» del CIS en problemas | Desde mayo de 2019 el CIS suma las tres menciones y cuenta dos veces a quien repite un código. | Diferencias de décimas: son de método, no un error. |

## Funciones

Las dos versiones dan el mismo resultado. Descargan los ficheros en la carpeta de trabajo y leen solo las columnas que se piden.

### Python (pandas y pyarrow)

```python
import json
import urllib.request

import numpy as np
import pandas as pd

# Última versión. Para una versión fija: https://github.com/gastiaso/barometros/releases/download/<versión>/<fichero>
URL = "https://gastiaso.github.io/barometros/datos/descargas/"
for f in ("barometros_armonizados.parquet", "metadatos.json"):
    urllib.request.urlretrieve(URL + f, f)
with open("metadatos.json", encoding="utf-8") as f:
    meta = json.load(f)

MIN_N = 50                      # la web no muestra nada con menos de 50 entrevistas
NS_NC = ["NS", "NC", "NR"]


def leer(*cols):
    """Solo las columnas que hacen falta, más el mes y los pesos: el fichero entero ocupa cerca de 1 GB en memoria."""
    return pd.read_parquet("barometros_armonizados.parquet",
                           columns=["estudio", "mes", "peso", "peso_estudios", "peso_recuerdo", *cols])


def etiquetas(col):
    """Identificador -> texto de cada respuesta (PROB_007 -> «La vivienda»)."""
    return {c["id"]: c["etiqueta"] for c in meta["conceptos"][col]["categorias"]}


def resumir(mes, w, si):
    """Porcentaje ponderado por mes, con su intervalo de Wilson al 95 % sobre el tamaño efectivo (Kish)."""
    t = pd.DataFrame({"mes": mes, "w": w, "wsi": w * si, "w2": w ** 2})
    g = t.groupby("mes").agg(n=("w", "size"), sw=("w", "sum"), swsi=("wsi", "sum"), sw2=("w2", "sum"))
    p = g.swsi / g.sw
    deff = g.n * g.sw2 / g.sw ** 2
    ne, z = g.n / deff, 1.96
    centro = (p + z * z / (2 * ne)) / (1 + z * z / ne)
    semi = z * np.sqrt(p * (1 - p) / ne + z * z / (4 * ne * ne)) / (1 + z * z / ne)
    r = pd.DataFrame({"pct": 100 * p, "inf": 100 * (centro - semi), "sup": 100 * (centro + semi),
                      "n": g.n, "deff": deff})
    return r[r.n >= MIN_N]


def porcentaje(d, col, resp, peso="peso", sin_nsnc=False):
    """% que da la respuesta `resp` en `col`, por mes. Base: respuesta distinta de NP (no procede).
    NS y NC cuentan en la base, salvo con sin_nsnc=True."""
    x = d[d[col].notna() & (d[col] != "NP") & d[peso].notna()]
    if sin_nsnc:
        x = x[~x[col].isin(NS_NC)]
    x = x[x.mes.isin(x.loc[x[col] == resp, "mes"])]      # un mes sin esa respuesta no tiene dato: no es un 0 %
    return resumir(x.mes, x[peso], (x[col] == resp).astype(float))


def problema(d, resp, tipo="esp", peso="peso"):
    """% que cita `resp` entre sus hasta tres problemas (tipo «esp» o «per»), por mes.
    Base: primera mención distinta de NP."""
    c = [f"prob_{tipo}_{i}" for i in (1, 2, 3)]
    x = d[d[c[0]].notna() & (d[c[0]] != "NP") & d[peso].notna()]
    cita = x[c].isin([resp]).any(axis=1)
    hay = x.mes.isin(x.loc[cita, "mes"])
    return resumir(x.mes[hay], x[peso][hay], cita[hay].astype(float))


def media(d, col, peso="peso"):
    """Media ponderada por mes (ideología, líderes, ministros), con su intervalo al 95 %."""
    x = d[d[col].notna() & d[peso].notna()]
    w, v = x[peso], x[col]
    t = pd.DataFrame({"mes": x.mes, "w": w, "wv": w * v, "wv2": w * v ** 2, "w2": w ** 2})
    g = t.groupby("mes").agg(n=("w", "size"), sw=("w", "sum"), swv=("wv", "sum"), swv2=("wv2", "sum"),
                             sw2=("w2", "sum"))
    m = g.swv / g.sw
    sd = np.sqrt((g.swv2 / g.sw - m ** 2).clip(lower=0))
    deff = g.n * g.sw2 / g.sw ** 2
    se = np.sqrt(deff * sd ** 2 / g.n)
    r = pd.DataFrame({"media": m, "inf": m - 1.96 * se, "sup": m + 1.96 * se, "n": g.n, "deff": deff})
    return r[r.n >= MIN_N]


def comparabilidad(col):
    """Nivel (A, B, C, AUSENTE) y tramo de `col` en cada barómetro, y las rupturas de tipo C que le afectan."""
    k = meta["conceptos"][col]
    niv = pd.DataFrame(k["estudios"])[["mes", "nivel", "tramo"]] if k["estudios"] else None
    rup = pd.DataFrame([r for r in meta["rupturas"] if r["ruptura_id"] in k["rupturas"] and r["tipo"] == "C"])
    return niv, rup[["ruptura_id", "mes", "descripcion"]]
```

Por ejemplo:

```python
d = leer("prob_esp_1", "prob_esp_2", "prob_esp_3", "prob_per_1", "prob_per_2", "prob_per_3", "edad_g")
problema(d, "PROB_007").tail()                            # la vivienda como problema de España
problema(d[d.edad_g == "18-24"], "PROB_007", "per")       # como problema personal, de 18 a 24 años
comparabilidad("prob_esp_1")[1]                           # rupturas C que le afectan
```

### R (dplyr y arrow)

```r
library(dplyr)

# Última versión. Para una versión fija: https://github.com/gastiaso/barometros/releases/download/<versión>/<fichero>
url <- "https://gastiaso.github.io/barometros/datos/descargas/"
for (f in c("barometros_armonizados.parquet", "metadatos.json")) download.file(paste0(url, f), f, mode = "wb")
meta <- jsonlite::fromJSON("metadatos.json")

MIN_N <- 50                     # la web no muestra nada con menos de 50 entrevistas

# Solo las columnas que hacen falta, más el mes y los pesos: el fichero entero ocupa cerca de 1 GB en memoria
leer <- function(...) {
  arrow::read_parquet("barometros_armonizados.parquet",
                      col_select = c("estudio", "mes", "peso", "peso_estudios", "peso_recuerdo", ...))
}

# Identificador -> texto de cada respuesta (PROB_007 -> «La vivienda»)
etiquetas <- function(col) with(meta$conceptos[[col]]$categorias, setNames(etiqueta, id))

# Porcentaje ponderado por mes, con su intervalo de Wilson al 95 % sobre el tamaño efectivo (Kish)
resumir <- function(x) {
  x |>
    summarise(n = n(), sw = sum(w), p = sum(w * si) / sw, deff = n * sum(w^2) / sw^2, .by = mes) |>
    mutate(ne = n / deff, z = 1.96,
           centro = (p + z^2 / (2 * ne)) / (1 + z^2 / ne),
           semi = z * sqrt(p * (1 - p) / ne + z^2 / (4 * ne^2)) / (1 + z^2 / ne),
           pct = 100 * p, inf = 100 * (centro - semi), sup = 100 * (centro + semi)) |>
    filter(n >= MIN_N) |>
    select(mes, pct, inf, sup, n, deff) |>
    arrange(mes)
}

# % que da la respuesta `resp` en `col`, por mes. Base: respuesta distinta de NP (no procede).
# NS y NC cuentan en la base, salvo con sin_nsnc = TRUE.
porcentaje <- function(d, col, resp, peso = "peso", sin_nsnc = FALSE) {
  x <- d |>
    transmute(mes, w = .data[[peso]], v = as.character(.data[[col]])) |>
    filter(!is.na(v), v != "NP", !is.na(w))
  if (sin_nsnc) x <- filter(x, !v %in% c("NS", "NC", "NR"))
  x |>
    filter(mes %in% mes[v == resp]) |>          # un mes sin esa respuesta no tiene dato: no es un 0 %
    mutate(si = v == resp) |>
    resumir()
}

# % que cita `resp` entre sus hasta tres problemas (tipo "esp" o "per"), por mes. Base: primera mención distinta de NP.
problema <- function(d, resp, tipo = "esp", peso = "peso") {
  c <- paste0("prob_", tipo, "_", 1:3)
  d |>
    transmute(mes, w = .data[[peso]], m1 = as.character(.data[[c[1]]]),
              si = m1 %in% resp | as.character(.data[[c[2]]]) %in% resp | as.character(.data[[c[3]]]) %in% resp) |>
    filter(!is.na(m1), m1 != "NP", !is.na(w)) |>
    filter(mes %in% mes[si]) |>
    resumir()
}

# Media ponderada por mes (ideología, líderes, ministros), con su intervalo al 95 %
media <- function(d, col, peso = "peso") {
  d |>
    transmute(mes, w = .data[[peso]], v = .data[[col]]) |>
    filter(!is.na(v), !is.na(w)) |>
    summarise(n = n(), sw = sum(w), media = sum(w * v) / sw, sd = sqrt(pmax(0, sum(w * v^2) / sw - media^2)),
              deff = n * sum(w^2) / sw^2, .by = mes) |>
    mutate(se = sqrt(deff * sd^2 / n), inf = media - 1.96 * se, sup = media + 1.96 * se) |>
    filter(n >= MIN_N) |>
    select(mes, media, inf, sup, n, deff) |>
    arrange(mes)
}

# Nivel (A, B, C, AUSENTE) y tramo de `col` en cada barómetro, y las rupturas de tipo C que le afectan
comparabilidad <- function(col) {
  k <- meta$conceptos[[col]]
  list(niveles = if (length(k$estudios)) k$estudios[, c("mes", "nivel", "tramo")],
       rupturas = subset(meta$rupturas, ruptura_id %in% k$rupturas & tipo == "C", c(ruptura_id, mes, descripcion)))
}
```

Por ejemplo:

```r
d <- leer("prob_esp_1", "prob_esp_2", "prob_esp_3", "prob_per_1", "prob_per_2", "prob_per_3", "edad_g")
problema(d, "PROB_007")
problema(filter(d, edad_g == "18-24"), "PROB_007", "per")
comparabilidad("prob_esp_1")$rupturas
```

## Cifras de control

Con `peso`, sobre el total. La columna «Debe dar» es lo que dan las funciones de esta página; la última, lo que publicó el CIS.

| Cifra | Barómetro | Llamada | Debe dar | CIS |
|---|---|---|---|---|
| La vivienda, problema de España | oct-2026 (3582) | `problema(d, "PROB_007")` | 55,65 % | 55,7 % |
| El paro, problema de España | jun-2012 (2948) | `problema(d, "PROB_001")` | 77,80 % | 77,8 % |
| El paro, problema personal | jun-2012 (2948) | `problema(d, "PROB_001", "per")` | 46,45 % | 46,5 % |
| Intención directa recodificada, PSOE | oct-2026 (3582) | `porcentaje(d, "intencion_voto_r", "PSOE")` | 25,30 % | 25,3 % |
| Economía de España, «muy mala» | oct-2026 (3582) | `porcentaje(d, "eco_esp", "Muy mala")` | 19,53 % | 19,5 % |
| Autoubicación ideológica, media | oct-2026 (3582) | `media(d, "ideologia")` | 4,51 | 4,51 |
| Zapatero, media (0-10) | oct-2007 (2735) | `media(d, "lider_jose_luis_rodriguez_zapatero")` | 4,92 | 4,92 |
| Sánchez, media (1-10) | abr-2020 (3279) | `media(d, "lider_pedro_sanchez")` | 4,96 | 5,0 |

Si una no cuadra a la centésima, algo está mal en el cálculo: la base, el peso o las menciones. Además, cada publicación compara 1.364 cifras de 2021-2026 con las del CIS ([`inventario/referencias_cis.csv`](../inventario/referencias_cis.csv); de problemas, solo la primera mención de la vivienda en noviembre de 2026). Las de 2006-2020 se cotejaron una vez con las marginales del CIS, como explica la documentación técnica.

## Cómo citarlo

> Fuente: Centro de Investigaciones Sociológicas (CIS), barómetros mensuales (microdatos). Armonización: *Barómetro a barómetro* (versión `vAAAA-MM`), https://gastiaso.github.io/barometros/. Elaboración propia.

Lo que se calcule con estos datos es elaboración de quien lo calcula. La fórmula completa y las licencias están en el [README](../README.md#cómo-citar).
