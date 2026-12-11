# Reponderación por recuerdo de voto (opcional en la web; no sustituye a la ponderación del CIS)
#
# Dentro de cada barómetro, ajuste iterativo (raking) de los pesos del CIS a cinco márgenes:
#  - participación de quienes podían votar, sobre todos ellos: la de los residentes en España (sin el voto exterior)
#    en las generales de referencia. Votó o no votó sale del recuerdo y, si el recuerdo es NS/NC/no recuerda, de la
#    pregunta de participación. Solo quedan fuera quienes no tenían edad o derecho a voto y quienes no responden a
#    ninguna de las dos;
#  - reparto de los votantes que recuerdan su voto entre los partidos principales y «otros» (resto de partidos,
#    blanco y nulo), con las cuotas sobre votantes de la elección. Quien votó pero no recuerda a quién no entra aquí;
#  - sexo, grupo de edad y nivel de estudios, con la distribución que da el propio peso del CIS, para que el ajuste
#    por recuerdo no la altere.
# La referencia es noviembre de 2019 hasta agosto de 2023 y julio de 2023 desde septiembre de 2023 (R09): el barómetro
# postelectoral de septiembre (3420) toma el recuerdo y la participación de su módulo postelectoral, que ya preguntan por el 23J.
# Antes, la de cada estudio (REFERENCIA_RECUERDO, R31): 2004, 2008, 2011, 2015, 2016, abril y noviembre de 2019.
# Hasta oct-2026 el margen de recuerdo era uno solo (participación y partidos) y excluía a quien no recordaba o no
# contestaba; como casi todos ellos votaron, la abstención sobre el total quedaba por debajo de la real.

# Antes de 2021 la referencia del recuerdo va por estudio, no por mes (R31): el primer barómetro que pregunta por cada
# elección. 2917 (nov-2011) y 3121 (dic-2015) son anteriores al 20N y al 20D; 3267 (nov-2019), anterior al 10N; en 3269
# (dic-2019, postelectoral) el recuerdo sale del módulo postelectoral (B22R), que ya pregunta por el 10N.
REFERENCIA_RECUERDO <- c("2636" = "2004-03", "2758" = "2008-03", "2923" = "2011-11", "3124" = "2015-12",
                         "3146" = "2016-06", "3247" = "2019-04", "3269" = "2019-11")
eleccion_referencia <- function(estudio, mes) {
  if (mes >= "2023-09") return("2023-07")
  desde <- as.integer(names(REFERENCIA_RECUERDO))
  unname(REFERENCIA_RECUERDO[max(which(desde <= as.integer(estudio)))])
}

# Celdas del reparto de los votantes: los partidos con al menos el 5 % de los votantes en la elección de referencia,
# con sus coaliciones y confluencias (las cifras sumadas en inventario/resultados_electorales.csv); el resto, «OTROS».
CELDAS_RECUERDO <- list(
  "2023-07" = c(PP = "PP", PSOE = "PSOE", VOX = "VOX", SUMAR = "SUMAR"),
  "2019-11" = c(PSOE = "PSOE", PP = "PP", VOX = "VOX", UNIDAS_PODEMOS = "UP", EN_COMU_PODEM = "UP",
                EN_COMUN_UP = "UP", PODEMOS = "UP", CS = "CS"),
  "2019-04" = c(PSOE = "PSOE", PP = "PP", CS = "CS", VOX = "VOX", UNIDAS_PODEMOS = "UP", EN_COMU_PODEM = "UP",
                EN_COMUN_UP = "UP", PODEMOS = "UP"),
  "2016-06" = c(PP = "PP", PSOE = "PSOE", CS = "CS", UNIDAS_PODEMOS = "UP", EN_COMU_PODEM = "UP",
                COMPROMIS_PODEMOS_EUPV = "UP", EN_MAREA = "UP", PODEMOS = "UP"),
  "2015-12" = c(PP = "PP", PSOE = "PSOE", CS = "CS", PODEMOS = "PODEMOS", EN_COMU_PODEM = "PODEMOS",
                COMPROMIS_PODEMOS = "PODEMOS", EN_MAREA = "PODEMOS"),
  "2011-11" = c(PP = "PP", PSOE = "PSOE", IU = "IU"),
  "2008-03" = c(PSOE = "PSOE", PP = "PP"),
  "2004-03" = c(PSOE = "PSOE", PP = "PP")
)
FUERA_DEL_AJUSTE <- c("NO_TENIA_EDAD", "SIN_DERECHO_VOTO", "NS", "NC", "NR", "NP")
SIN_DERECHO <- c("NO_TENIA_EDAD", "SIN_DERECHO_VOTO", "NP")
# pregunta de participación (participacion_g), por etiqueta
PARTICIPACION_VOTO <- c("Votó", "Fue a votar y votó", "Fué a votar y votó", "Votó por correo",
                        "Fue a votar y votó/Votó por correo", "Votó en el colegio electoral")
PARTICIPACION_ABST <- c("No votó", "Prefirió no votar/Me abstuve", "Prefirió no votar", "No fue a votar porque no pudo",
                        "Fue a votar pero no pudo hacerlo")
# «No estaba legalizado el partido al que quería votar» (2008, ANV): no dice si votó otra cosa, en blanco o nulo
PARTICIPACION_FUERA <- c("No tenía edad para votar", "No tenía derecho a voto", "No estaba legalizado el partido al que quería votar",
                         "NS", "NC", "NR", "NP")

# Objetivos por elección. Una elección sin los cuatro datos de participación (falta el voto CERA de 2004 a 2015) queda
# fuera: sus estudios no tienen peso_recuerdo.
DATOS_PARTICIPACION <- c("censo_total", "censo_cera", "votantes_total", "votantes_cera")
objetivos_recuerdo <- function(resultados) {
  r <- split(resultados, resultados$eleccion)
  r <- r[vapply(r, \(x) all(DATOS_PARTICIPACION %in% x$dato), logical(1))]
  purrr::imap(r, \(x, el) {
    v <- stats::setNames(as.numeric(x$valor), x$dato)
    part <- (v[["votantes_total"]] - v[["votantes_cera"]]) / (v[["censo_total"]] - v[["censo_cera"]])
    partidos <- setdiff(names(v), c("censo_total", "censo_cera", "votantes_total", "votantes_cera"))
    cuota <- v[partidos] / v[["votantes_total"]]
    list(participacion = c(VOTO = part, ABST = 1 - part), voto = c(cuota, OTROS = 1 - sum(cuota)))
  })
}

# partido recordado (NA si no votó, no recuerda o no podía votar)
celda_recuerdo <- function(rec, eleccion) {
  rec <- as.character(rec)
  mapa <- CELDAS_RECUERDO[[eleccion]]
  dplyr::case_when(
    is.na(rec) | rec %in% c(FUERA_DEL_AJUSTE, "NO_VOTO") ~ NA_character_,
    rec %in% names(mapa) ~ unname(mapa[rec]),
    TRUE ~ "OTROS"
  )
}

# votó (VOTO) o no (ABST) entre quienes podían votar: del recuerdo y, si no lo da, de la pregunta de participación
celda_participacion <- function(rec, part) {
  rec <- as.character(rec); part <- as.character(part)
  desconocida <- setdiff(unique(part[!is.na(part)]), c(PARTICIPACION_VOTO, PARTICIPACION_ABST, PARTICIPACION_FUERA))
  if (length(desconocida)) stop("participacion_g: categorías sin clasificar: ", paste(desconocida, collapse = ", "))
  dplyr::case_when(
    rec %in% SIN_DERECHO ~ NA_character_,
    rec == "NO_VOTO" ~ "ABST",
    !is.na(rec) & !rec %in% FUERA_DEL_AJUSTE ~ "VOTO",
    part %in% PARTICIPACION_VOTO ~ "VOTO",
    part %in% PARTICIPACION_ABST ~ "ABST",
    TRUE ~ NA_character_
  )
}

MARGENES_SOCIO <- c("sexo", "edad_g", "estudios")
RAKING_TOL <- 1e-6
RAKING_MAX_ITER <- 200
# Cota de seguridad del factor de ajuste (peso reponderado / peso del CIS). El ajuste de la participación necesita
# factores altos para quien declara no haber votado (hasta 5,0 en los barómetros publicados), así que la cota no
# puede ser la habitual de 0,3-3 sin deshacer ese ajuste: está puesta donde los datos actuales no la tocan y solo
# actuaría ante un barómetro con un recuerdo mucho más desviado. Si recorta, se vuelve a rastrillar desde los pesos
# recortados (hasta RAKING_PASADAS veces); el recorte y el desvío que deja en los márgenes se publican en
# inventario/deff_recuerdo.csv (pct_recortado, desvio_max).
RAKING_FACTOR <- c(0.2, 5)
RAKING_PASADAS <- 5

# raking de un estudio: w0 = peso del CIS; margenes = lista de list(cel, obj), con cel = celda de cada entrevista
# (NA fuera del margen) y obj = proporciones objetivo dentro del margen; socio = márgenes que conservan el peso del CIS.
# cota: límites del factor de ajuste (RAKING_FACTOR salvo que se pida otra, como hace el peso con estudios de R/pesos.R).
# Devuelve los pesos (w), las iteraciones de la última pasada (iter), qué entrevistas tocaron la cota (recortado) y el
# mayor desvío absoluto, en proporción, entre los márgenes finales y sus objetivos (desvio_max; 0 si converge).
rastrillar <- function(w0, margenes, socio, cota = RAKING_FACTOR) {
  margenes <- lapply(margenes, \(m) {
    dentro <- !is.na(m$cel)
    presentes <- intersect(names(m$obj), unique(m$cel[dentro]))
    list(cel = m$cel, dentro = dentro, obj = m$obj[presentes] / sum(m$obj[presentes]))
  })
  objetivo_socio <- lapply(socio, \(x) tapply(w0, x, sum))
  ajustar <- function(w) {
    for (it in seq_len(RAKING_MAX_ITER)) {
      w_ant <- w
      for (m in margenes) {
        tb <- sum(w[m$dentro])
        actual <- tapply(w[m$dentro], m$cel[m$dentro], sum)
        f <- m$obj[names(actual)] * tb / actual
        w[m$dentro] <- w[m$dentro] * f[m$cel[m$dentro]]
      }
      for (k in seq_along(socio)) {
        actual <- tapply(w, socio[[k]], sum)
        f <- objetivo_socio[[k]][names(actual)] / actual
        w <- w * unname(f[as.character(socio[[k]])])
      }
      if (max(abs(w / w_ant - 1)) < RAKING_TOL) return(list(w = w, iter = it))
    }
    warning("raking sin converger en ", RAKING_MAX_ITER, " iteraciones")
    list(w = w, iter = NA_integer_)
  }
  desvio <- function(w) {
    d1 <- vapply(margenes, \(m) {
      if (!any(m$dentro)) return(0)
      actual <- tapply(w[m$dentro], m$cel[m$dentro], sum) / sum(w[m$dentro])
      max(abs(actual - m$obj[names(actual)]))
    }, numeric(1))
    d2 <- vapply(seq_along(socio), \(k) {
      actual <- tapply(w, socio[[k]], sum) / sum(w)
      max(abs(actual - objetivo_socio[[k]][names(actual)] / sum(w0)))
    }, numeric(1))
    max(c(d1, d2, 0))
  }
  recortado <- rep(FALSE, length(w0))
  w <- w0
  for (pasada in seq_len(RAKING_PASADAS)) {
    r <- ajustar(w)
    f <- r$w / w0
    fuera <- f < cota[1] | f > cota[2]
    w <- if (any(fuera)) w0 * pmin(pmax(f, cota[1]), cota[2]) else r$w
    if (!any(fuera)) break
    recortado <- recortado | fuera
  }
  list(w = w, iter = r$iter, recortado = recortado, desvio_max = desvio(w))
}

ponderar_recuerdo <- function(d, resultados) {
  obj <- objetivos_recuerdo(resultados)
  d$peso_recuerdo <- d$peso
  diag <- list()
  sin_datos <- character()
  for (e in unique(d$estudio)) {
    i <- which(d$estudio == e)
    el <- eleccion_referencia(e, d$mes[i[1]])
    if (is.null(obj[[el]])) {
      d$peso_recuerdo[i] <- NA_real_
      sin_datos <- union(sin_datos, el)
      next
    }
    margenes <- list(
      list(cel = celda_participacion(d$recuerdo_voto[i], d$participacion_g[i]), obj = obj[[el]]$participacion),
      list(cel = celda_recuerdo(d$recuerdo_voto[i], el), obj = obj[[el]]$voto)
    )
    socio <- lapply(MARGENES_SOCIO, \(v) { x <- as.character(d[[v]][i]); x[is.na(x)] <- "NA"; x })
    r <- rastrillar(d$peso[i], margenes, socio)
    d$peso_recuerdo[i] <- r$w
    diag[[length(diag) + 1]] <- tibble::tibble(estudio = e, iteraciones = r$iter,
                                                pct_recortado = 100 * mean(r$recortado), desvio_max = round(r$desvio_max, 6))
  }
  if (length(sin_datos)) message("peso_recuerdo vacío: faltan datos de participación de ", paste(sort(sin_datos), collapse = ", "))
  # diagnóstico del raking por estudio, sin añadir columnas a los microdatos: lo recoge deff_recuerdo()
  attr(d, "raking_recuerdo") <- dplyr::bind_rows(diag)
  d
}

# efecto de diseño de Kish de cada estudio con los pesos reponderados, con el diagnóstico del raking si está
# (iteraciones, % de entrevistas que tocaron la cota del factor y desvío máximo de los márgenes tras el recorte)
deff_recuerdo <- function(d) {
  out <- d |>
    dplyr::group_by(estudio) |>
    dplyr::summarise(deff_recuerdo = dplyr::n() * sum(peso_recuerdo^2) / sum(peso_recuerdo)^2,
                     factor_max = max(peso_recuerdo / peso), factor_min = min(peso_recuerdo / peso), .groups = "drop")
  diag <- attr(d, "raking_recuerdo", exact = TRUE)
  if (!is.null(diag)) out <- dplyr::left_join(out, diag, by = "estudio")
  out
}
