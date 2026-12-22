# Armonización: .sav de cada estudio -> microdatos con categorías comunes

cargar_insumos <- function(f_crosswalk, f_estudios, f_partidos, f_problemas, f_candidatos, f_lideres,
                           f_rupturas, f_conceptos, f_decisiones, f_sin_etiqueta, f_variables) {
  leer <- function(f) readr::read_csv(f, col_types = readr::cols(.default = "c"), progress = FALSE)
  cw <- leer(f_crosswalk)
  # códigos de partido sin etiqueta (o con el código como etiqueta) en el .sav, resueltos a mano con su fuente;
  # prevalecen sobre el mapa automático
  sin_etq <- leer(f_sin_etiqueta)
  est <- leer(f_estudios)
  partidos <- dplyr::bind_rows(
    dplyr::transmute(sin_etq, estudio, mes = est$mes[match(estudio, est$estudio)], concepto,
                     variable = NA_character_, codigo, etiqueta, partido_armonizado, es_no_respuesta = "False"),
    leer(f_partidos)) |>
    dplyr::distinct(estudio, concepto, codigo, .keep_all = TRUE)
  # Tramos de cada concepto: una ruptura C abre un tramo nuevo (las categorías de un tramo a otro no son comparables)
  cw <- cw |>
    dplyr::arrange(concepto, mes) |>
    dplyr::group_by(concepto) |>
    dplyr::mutate(tramo = cumsum(nivel_final %in% "C") + 1L) |>
    dplyr::ungroup()
  list(
    crosswalk = cw,
    estudios = est,
    partidos = partidos,
    codigos_sin_etiqueta = sin_etq,
    problemas = leer(f_problemas),
    candidatos = leer(f_candidatos),
    # valoración de líderes: batería VALORALIDERES_k; en 3307 (ene-2021) es P25_k, con el nombre como etiqueta.
    # Antes de 2021, las baterías que detecta 02_crosswalk.py (bloque VALORALIDERES; P{nn}{kk} y, de nov-2019 a dic-2020,
    # las de BATERIAS_A_MANO), con su escala:
    # 0-10 hasta ene-2019 y 1-10 desde feb-2019 (columna escala; vacía = 1-10)
    lideres = dplyr::bind_rows(
      leer(f_lideres) |> dplyr::filter(bloque == "VALORALIDERES"),
      leer(f_variables) |> dplyr::filter(estudio == "3307", grepl("^P25_[0-9]+$", variable)) |>
        dplyr::transmute(mes, estudio, lider = etiqueta, lider_norm = norm_etiqueta(etiqueta), bloque = "VALORALIDERES",
                         variable)),
    # valoración de ministros (trimestral): batería VALMINIS_k, con el nombre del ministro como etiqueta de la variable;
    # en 3307 (ene-2021) es P20_k y en 3318 (abr-2021), P28_k. Antes de 2021, la batería de ministros de lideres.csv
    # (bloque VALMINIS), en escala 0-10 hasta ene-2019
    ministros = dplyr::bind_rows(
      leer(f_variables) |>
        dplyr::filter(grepl("^VALMINIS_[0-9]+$", variable) | (estudio == "3307" & grepl("^P20_[0-9]+$", variable)) |
                        (estudio == "3318" & grepl("^P28_[0-9]+$", variable))) |>
        dplyr::transmute(estudio, mes, variable, ministro = etiqueta,
                         id = paste0("ministro_", gsub(" ", "_", norm_etiqueta(etiqueta)))),
      leer(f_lideres) |> dplyr::filter(bloque == "VALMINIS") |>
        dplyr::transmute(estudio, mes, variable, ministro = lider, id = paste0("ministro_", gsub(" ", "_", lider_norm)),
                         escala)),
    rupturas = leer(f_rupturas),
    conceptos = leer(f_conceptos),
    decisiones = leer(f_decisiones)
  )
}

# Lectura de un estudio: códigos por concepto y diccionario de etiquetas (sin armonizar todavía)
leer_estudio <- function(estudio, ruta, insumos) {
  # las filas marcadas AUSENTE en la revisión no se leen aunque tengan variable emparejada
  cw <- dplyr::filter(insumos$crosswalk, .data$estudio == !!estudio, !is.na(variable), !nivel_final %in% "AUSENTE")
  cw <- dplyr::filter(cw, concepto != "tipo_telefono")
  lid <- dplyr::filter(insumos$lideres, .data$estudio == !!estudio)
  mins <- dplyr::filter(insumos$ministros, .data$estudio == !!estudio)
  vars <- unique(c(cw$variable, lid$variable, mins$variable))
  sav <- haven::read_sav(ruta, user_na = TRUE, col_select = dplyr::all_of(vars))
  pares <- stats::setNames(cw$variable, cw$concepto)
  if (nrow(lid)) pares <- c(pares, stats::setNames(lid$variable, paste0("lider_", gsub(" ", "_", lid$lider_norm))))
  if (nrow(mins)) pares <- c(pares, stats::setNames(mins$variable, mins$id))
  valores <- purrr::map(pares, \(v) valores_sav(sav[[v]]))
  dic <- purrr::imap(valores, \(x, k) dplyr::count(x, codigo, etiqueta, nr) |> dplyr::mutate(concepto = k)) |>
    purrr::list_rbind() |>
    dplyr::mutate(estudio = estudio, .before = 1)
  list(estudio = estudio, mes = cw$mes[1], n = nrow(sav), valores = valores, dic = dic)
}

# Etiqueta canónica de las variables cerradas. Dentro de cada tramo se toma como referencia el último estudio:
# una etiqueta se lleva a la de referencia si coincide normalizada o si, con el mismo código, es una variante
# cosmética. Si no, se conserva la propia y queda en el registro para revisión.
# Las etiquetas ya publicadas no cambian con cada barómetro: la referencia es el último estudio de cada tramo hasta
# REFERENCIA_HASTA (el último de la v2026-10), no uno posterior. En 3587 el .sav corta a 120 caracteres las del nivel de
# estudios y escribe de otra forma Ceuta, Melilla y Baleares, que son claves del mapa y de los paneles guardados. Un
# tramo que empiece después toma su último estudio, y una categoría que aparezca después conserva su etiqueta.
REFERENCIA_HASTA <- "2026-10"
canon_cerradas <- function(lecturas, insumos) {
  dic <- purrr::map(lecturas, "dic") |> purrr::list_rbind() |>
    dplyr::filter(concepto %in% CONCEPTOS_CERRADOS, !is.na(codigo))
  tramos <- dplyr::select(insumos$crosswalk, concepto, estudio, mes, tramo)
  dic <- dplyr::inner_join(dic, tramos, by = c("concepto", "estudio"))
  sust <- dplyr::filter(dic, !nr)
  ref <- sust |>
    dplyr::group_by(concepto, tramo) |>
    dplyr::filter(mes == if (any(mes <= REFERENCIA_HASTA)) max(mes[mes <= REFERENCIA_HASTA]) else max(mes)) |>
    dplyr::distinct(concepto, tramo, codigo, etiqueta_ref = etiqueta) |>
    dplyr::ungroup()
  sust <- sust |>
    dplyr::distinct(concepto, tramo, estudio, mes, codigo, etiqueta) |>
    dplyr::left_join(dplyr::rename(ref, codigo_ref = codigo), by = c("concepto", "tramo"), relationship = "many-to-many") |>
    dplyr::group_by(concepto, tramo, estudio, mes, codigo, etiqueta) |>
    dplyr::summarise(
      # 1) misma etiqueta normalizada en el estudio de referencia; 2) mismo código dentro del tramo (las
      # rupturas C ya separan los cambios de categorías, así que dentro de un tramo el código es estable);
      # 3) etiqueta propia (categoría que no existe en el estudio de referencia)
      categoria = {
        e <- dplyr::first(etiqueta)
        igual <- etiqueta_ref[!is.na(e) & norm_etiqueta(etiqueta_ref) == norm_etiqueta(e)]
        mismo <- etiqueta_ref[codigo_ref == dplyr::first(codigo)]
        if (length(igual)) igual[1]
        else if (length(mismo)) mismo[1]
        else if (is.na(e)) cod_chr(dplyr::first(codigo))
        else e
      },
      similitud = if (is.na(dplyr::first(etiqueta))) NA_real_ else
        round(1 - utils::adist(norm_etiqueta(dplyr::first(etiqueta)), norm_etiqueta(categoria))[1, 1] /
                max(nchar(norm_etiqueta(dplyr::first(etiqueta))), nchar(norm_etiqueta(categoria)), 1), 2),
      orden = min(codigo_ref[etiqueta_ref %in% categoria], dplyr::first(codigo) + 1e4),
      .groups = "drop"
    ) |>
    dplyr::left_join(dplyr::distinct(ref, concepto, tramo, categoria = etiqueta_ref) |> dplyr::mutate(en_ref = TRUE),
                     by = c("concepto", "tramo", "categoria")) |>
    dplyr::mutate(registro = dplyr::case_when(
      is.na(en_ref) & is.na(etiqueta) ~ "código sin etiqueta",
      is.na(en_ref) ~ "categoría ausente en el estudio de referencia",
      is.na(etiqueta) ~ "código sin etiqueta (se usa la del estudio de referencia)",
      categoria != etiqueta ~ "variante de etiqueta",
      TRUE ~ ""
    ))
  nr <- dic |>
    dplyr::filter(nr) |>
    dplyr::distinct(concepto, tramo, estudio, mes, codigo, etiqueta) |>
    dplyr::mutate(categoria = tipo_no_respuesta(etiqueta, codigo), orden = 1e6, registro = "")
  dplyr::bind_rows(sust, nr) |>
    dplyr::mutate(categoria = sub("^\\(NO LEER\\)\\s*", "", categoria)) |>   # instrucción al entrevistador, no parte de la categoría
    dplyr::select(concepto, tramo, estudio, mes, codigo, etiqueta, categoria, orden, similitud, registro)
}

# Correcciones de errores del fichero del CIS --------------------------------------------------------------
# 3582 (oct-2026): ESTUDIOS viene vacío (5.010 de 5.024 casos como N.C.). Se reconstruye desde NIVELESTENTREV
# con la correspondencia NIVELESTENTREV -> ESTUDIOS de los estudios del mismo tramo (la más frecuente por código).
CORRECCIONES <- list(
  list(estudio = "3582", concepto = "estudios", desde = "nivel_estudios", aprender_de = c("3571", "3577"),
       motivo = "ESTUDIOS vacío en el fichero del CIS (5.010 de 5.024 casos como N.C.); reconstruido desde NIVELESTENTREV")
)

aplicar_correcciones <- function(lecturas) {
  ids <- purrr::map_chr(lecturas, "estudio")
  for (cc in CORRECCIONES) {
    i <- match(cc$estudio, ids)
    if (is.na(i)) next
    tabla <- purrr::map(lecturas[match(cc$aprender_de, ids)], \(l)
      tibble::tibble(origen = l$valores[[cc$desde]]$codigo, destino = l$valores[[cc$concepto]]$codigo)) |>
      purrr::list_rbind() |>
      dplyr::count(origen, destino) |>
      dplyr::slice_max(n, n = 1, by = origen, with_ties = FALSE)
    x <- lecturas[[i]]$valores[[cc$concepto]]
    origen <- lecturas[[i]]$valores[[cc$desde]]$codigo
    nuevo <- tabla$destino[match(origen, tabla$origen)]
    etiquetas <- dplyr::distinct(dplyr::bind_rows(x, purrr::map(lecturas[match(cc$aprender_de, ids)],
                                                                \(l) l$valores[[cc$concepto]])), codigo, etiqueta, nr)
    etiquetas <- etiquetas[!duplicated(etiquetas$codigo), ]
    lecturas[[i]]$valores[[cc$concepto]] <- tibble::tibble(
      codigo = nuevo, etiqueta = etiquetas$etiqueta[match(nuevo, etiquetas$codigo)],
      nr = etiquetas$nr[match(nuevo, etiquetas$codigo)])
    lecturas[[i]]$dic <- dplyr::bind_rows(
      dplyr::filter(lecturas[[i]]$dic, concepto != cc$concepto),
      dplyr::count(lecturas[[i]]$valores[[cc$concepto]], codigo, etiqueta, nr) |>
        dplyr::mutate(concepto = cc$concepto, estudio = cc$estudio))
    lecturas[[i]]$correcciones <- c(lecturas[[i]]$correcciones, cc$motivo)
  }
  lecturas
}

grupo_edad <- function(e) {
  cut(e, c(17, 24, 34, 44, 54, 64, Inf), labels = c("18-24", "25-34", "35-44", "45-54", "55-64", "65 y más")) |>
    as.character() |> tidyr::replace_na("NC")
}

# Grupo ocupacional a partir de la ocupación recodificada por el CIS (grandes grupos de la CNO-11 y situaciones
# de inactividad). No es un esquema de clase social: agrupa ocupaciones con un nivel de cualificación parecido.
GRUPOS_OCUPACION <- c(
  "Directivos y profesionales", "Técnicos y administrativos", "Servicios y comercio",
  "Trabajadores manuales cualificados", "Ocupaciones elementales", "Otras ocupaciones", "En paro",
  "Jubilados y pensionistas", "Estudiantes", "Trabajo doméstico no remunerado", "Otra situación inactiva")
grupo_ocupacion <- function(x) {
  e <- norm_etiqueta(x)
  g <- dplyr::case_when(
    grepl("^(directores|profesionales cientificos)", e) ~ GRUPOS_OCUPACION[1],
    grepl("^(tecnicos|personal de apoyo administrativo)", e) ~ GRUPOS_OCUPACION[2],
    grepl("^trabajadores as de los servicios", e) ~ GRUPOS_OCUPACION[3],
    grepl("^(agricultores|oficiales|operadores)", e) ~ GRUPOS_OCUPACION[4],
    grepl("^ocupaciones elementales", e) ~ GRUPOS_OCUPACION[5],
    grepl("^(ocupaciones militares|otra o ocupacion|otra ocupacion)", e) ~ GRUPOS_OCUPACION[6],
    grepl("^parados", e) ~ GRUPOS_OCUPACION[7],
    grepl("^jubilad", e) ~ GRUPOS_OCUPACION[8],
    grepl("^estudiante", e) ~ GRUPOS_OCUPACION[9],
    grepl("^trabajo domestico", e) ~ GRUPOS_OCUPACION[10],
    grepl("^otra situacion inactiva", e) ~ GRUPOS_OCUPACION[11],
    x %in% names(NO_RESPUESTA) ~ x
  )
  sin <- !is.na(x) & is.na(g)
  if (any(sin)) stop("Ocupación sin grupo: ", paste(unique(x[sin]), collapse = "; "))
  g
}

grupo_ideologia <- function(v) {
  dplyr::case_when(v %in% 1:2 ~ "Izquierda (1-2)", v %in% 3:4 ~ "Centro izquierda (3-4)",
                   v %in% 5:6 ~ "Centro (5-6)", v %in% 7:8 ~ "Centro derecha (7-8)", v %in% 9:10 ~ "Derecha (9-10)")
}

# Códigos que no están en la lista del propio cuestionario ni en el .sav (errores de grabación): pasan a N.C.
CODIGOS_FUERA_DE_LISTA <- list(
  list(estudio = "2859", concepto = "prob_per_3", codigo = 33,
       motivo = "Ene-2011: un caso con el código 33 en la tercera mención; la lista de 2859 acaba en el 32 («Ley antitabaco»).")
)

# Aplica un mapa (estudio, código) -> id; los códigos de no respuesta no mapeados toman su tipo (NS/NC/NR/NP).
# El 0 sin etiqueta es «no procede»: de 2006 a 2012, la segunda y la tercera mención de problemas lo usan para quien
# no da más respuestas (P502, P702… sin etiqueta para el 0).
mapear <- function(x, mapa_codigos, mapa_ids) {
  id <- mapa_ids[match(cod_chr(x$codigo), mapa_codigos)]
  sin <- is.na(id) & !is.na(x$codigo)
  id[sin & is.na(x$etiqueta) & x$codigo %in% c(0, -99)] <- "NP"
  sin <- is.na(id) & !is.na(x$codigo)
  id[sin & x$nr] <- tipo_no_respuesta(x$etiqueta[sin & x$nr], x$codigo[sin & x$nr])
  id[is.na(id) & !is.na(x$codigo)] <- "SIN_MAPA"
  id
}

armonizar_estudio <- function(lectura, canon, insumos) {
  e <- lectura$estudio
  v <- lectura$valores
  out <- tibble::tibble(estudio = as.integer(e), mes = lectura$mes, .rows = lectura$n)
  # Peso del CIS. Antes de 2021 casi todos los barómetros tienen afijación proporcional y no traen PESO: su ficha
  # técnica dice «Ponderación: No procede» (estudios.csv, ponderacion_ficha) y el peso es 1. Sin PESO y sin esa nota,
  # se para: faltaría una ponderación.
  out$peso <- if (!is.null(v$peso)) v$peso$codigo else {
    pf <- insumos$estudios$ponderacion_ficha[match(e, insumos$estudios$estudio)]
    if (is.na(pf) || !startsWith(pf, "No procede")) stop(e, ": el .sav no trae PESO y la ficha no dice «Ponderación: No procede»")
    rep(1, lectura$n)
  }
  out$peso_ccaa <- if (!is.null(v$peso_ccaa)) v$peso_ccaa$codigo else NA_real_
  for (k in CONCEPTOS_PARTIDO) {
    m <- dplyr::filter(insumos$partidos, estudio == e, concepto == k)
    out[[k]] <- if (is.null(v[[k]])) NA_character_ else mapear(v[[k]], m$codigo, m$partido_armonizado)
  }
  for (k in CONCEPTOS_PROBLEMA) {
    m <- dplyr::filter(insumos$problemas, estudio == e, bloque == substr(k, 1, 8))
    out[[k]] <- if (is.null(v[[k]])) NA_character_ else mapear(v[[k]], m$codigo, m$id_armonizado)
  }
  for (x in Filter(\(x) x$estudio == e, CODIGOS_FUERA_DE_LISTA)) {
    out[[x$concepto]][v[[x$concepto]]$codigo %in% x$codigo] <- "NC"
  }
  # NS, NC y «Ninguno» solo cuentan en la primera mención, como en las marginales del CIS. En la segunda y la tercera
  # marcan que no hay más respuestas (desde el precódigo de may-2019, R33, el CIS anota ahí «Ninguno»): pasan a NP.
  # Un problema concreto después de una primera mención así se conserva (unos 300 casos en 2006-2026).
  for (k in grep("_[23]$", CONCEPTOS_PROBLEMA, value = TRUE)) {
    out[[k]][out[[k]] %in% c("NS", "NC", "NR", PROBLEMA_NINGUNO)] <- "NP"
  }
  m <- dplyr::filter(insumos$candidatos, estudio == e)
  out$pref_presidente <- if (is.null(v$pref_presidente)) NA_character_ else mapear(v$pref_presidente, m$codigo, m$id_armonizado)
  for (k in CONCEPTOS_CERRADOS) {
    if (is.null(v[[k]])) { out[[k]] <- NA_character_; next }
    m <- dplyr::filter(canon, estudio == e, concepto == k)
    out[[k]] <- m$categoria[match(v[[k]]$codigo, m$codigo)]
  }
  # escalas y variables continuas
  id <- v$ideologia
  if (is.null(id)) {   # 2997 (sep-2013) no pregunta la ideología (R40)
    out$ideologia <- NA_real_; out$ideologia_cat <- NA_character_; out$ideologia_g <- NA_character_
  } else {
    out$ideologia <- ifelse(!id$nr & id$codigo %in% 1:10, id$codigo, NA_real_)
    out$ideologia_cat <- ifelse(id$nr, tipo_no_respuesta(id$etiqueta, id$codigo), cod_chr(id$codigo))
    out$ideologia_g <- dplyr::coalesce(grupo_ideologia(out$ideologia), ifelse(id$nr, tipo_no_respuesta(id$etiqueta, id$codigo), NA))
  }
  out$ocupacion_g <- grupo_ocupacion(out$ocupacion_r)
  # probabilidad de ir a votar (0-10, desde sep-2022); NS y NC quedan como NA
  pv <- v$prob_votar
  out$prob_votar <- if (is.null(pv)) NA_real_ else ifelse(!pv$nr & pv$codigo %in% 0:10, pv$codigo, NA_real_)
  ed <- v$edad
  out$edad <- ifelse(ed$nr, NA_real_, ed$codigo)
  out$edad_g <- grupo_edad(out$edad)
  # valoración de líderes y ministros: 1-10 (0-10 hasta ene-2019); el resto (no conoce, NS, NC, no procede) queda
  # fuera de la media. Las dos escalas no se comparan: ruptura de tipo C en feb-2019.
  esc <- dplyr::bind_rows(
    dplyr::filter(insumos$lideres, estudio == e) |> dplyr::transmute(id = paste0("lider_", gsub(" ", "_", lider_norm)), escala),
    dplyr::filter(insumos$ministros, estudio == e) |> dplyr::select(id, escala))
  for (k in grep("^(lider|ministro)_", names(v), value = TRUE)) {
    x <- v[[k]]
    validos <- if (identical(esc$escala[match(k, esc$id)], "0-10")) 0:10 else 1:10
    out[[k]] <- ifelse(!x$nr & x$codigo %in% validos, x$codigo, NA_real_)
  }
  out
}

# Une los estudios; las variables categóricas se guardan como diccionario en el Parquet
unir_estudios <- function(armonizados) {
  d <- dplyr::bind_rows(armonizados)
  lideres <- c(sort(grep("^lider_", names(d), value = TRUE)), sort(grep("^ministro_", names(d), value = TRUE)))
  d <- dplyr::relocate(d, estudio, mes, peso, peso_ccaa, dplyr::any_of(c(CONCEPTOS_PARTIDO, "pref_presidente",
                       CONCEPTOS_PROBLEMA, "eco_esp", "eco_per", "ideologia", "ideologia_cat", "ideologia_g")),
                       dplyr::all_of(lideres))
  dplyr::mutate(d, dplyr::across(dplyr::where(is.character) & !dplyr::all_of("mes"), as.factor))
}

escribir_parquet <- function(d, ruta) {
  dir.create(dirname(ruta), recursive = TRUE, showWarnings = FALSE)
  arrow::write_parquet(d, ruta, compression = "zstd", compression_level = 19)
  ruta
}
