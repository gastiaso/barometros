# Metadatos para la web: estudios, conceptos con sus categorías y tramos, líderes y rupturas

etiquetas_lista <- function(mapa, col_id, col_etq) {
  mapa |>
    dplyr::filter(!.data[[col_id]] %in% names(NO_RESPUESTA)) |>
    dplyr::arrange(dplyr::desc(mes)) |>
    dplyr::distinct(id = .data[[col_id]], .keep_all = TRUE) |>
    dplyr::transmute(id, etiqueta = sub("^\\(NO LEER\\)\\s*", "", .data[[col_etq]]))
}

# Etiquetas más cortas para leyendas y tablas (el identificador sigue siendo la categoría del CIS)
ETIQUETAS_CORTAS <- list(
  situacion_profesional = c(
    "Profesional o trabajador/a autónomo/a (sin asalariados/as)" = "Autónomo/a sin asalariados",
    "Empresario/a o profesional con asalariados/as" = "Empresario/a con asalariados",
    "Ayuda familiar (sin remuneración reglamentada en la empresa o negocio de un/a familiar)" = "Ayuda familiar sin remuneración"),
  nacionalidad = c("La nacionalidad española" = "Solo española", "La nacionalidad española y otra" = "Española y otra")
)

# Menciones sustantivas por persona en las preguntas de problemas (hasta tres por bloque), ponderadas con el peso del
# CIS, por estudio: diagnóstico de la deriva del protocolo de campo (R30). NS/NC/NP, «Ninguno» (PROB_094) y los códigos
# sin mapa no cuentan como mención. Se publica en inventario/menciones_problemas.csv y, las medias, en metadatos.json.
PROBLEMA_NINGUNO <- "PROB_094"
menciones_problemas <- function(d) {
  sustantiva <- function(x) { x <- as.character(x); !is.na(x) & !x %in% c(names(NO_RESPUESTA), "SIN_MAPA", PROBLEMA_NINGUNO) }
  resumen <- function(bloque) {
    cols <- paste0(bloque, "_", 1:3)
    n <- Reduce(`+`, lapply(cols, \(k) as.integer(sustantiva(d[[k]]))))
    preguntada <- Reduce(`|`, lapply(cols, \(k) !is.na(d[[k]])))
    tibble::tibble(estudio = d$estudio, mes = d$mes, w = d$peso, n = n, preguntada = preguntada) |>
      dplyr::filter(preguntada, !is.na(w)) |>
      dplyr::group_by(estudio, mes) |>
      dplyr::summarise(media = round(sum(n * w) / sum(w), 3), tres = round(100 * sum(w[n == 3]) / sum(w), 1),
                       cero = round(100 * sum(w[n == 0]) / sum(w), 1), .groups = "drop")
  }
  esp <- resumen("prob_esp"); per <- resumen("prob_per")
  names(esp)[3:5] <- c("menciones_esp", "tres_esp", "cero_esp")
  names(per)[3:5] <- c("menciones_per", "tres_per", "cero_per")
  dplyr::full_join(esp, per, by = c("estudio", "mes")) |> dplyr::arrange(mes)
}

construir_metadatos <- function(d, canon, insumos, lecturas) {
  cw <- insumos$crosswalk
  conc <- insumos$conceptos
  est <- insumos$estudios
  correcciones <- purrr::map(lecturas, \(l) list(estudio = l$estudio, correcciones = l$correcciones)) |>
    purrr::keep(\(x) length(x$correcciones) > 0)
  et_part <- etiquetas_lista(insumos$partidos, "partido_armonizado", "etiqueta") |>
    dplyr::mutate(etiqueta = dplyr::case_when(
      id == "NO_VOTA_NINGUNO" ~ "No votaría o ninguno",
      id == "FRENTE_AMPLIO" ~ "Frente Amplio",   # desde nov-2026, «Frente Amplio (CHA-FA en Aragón y Comuns-FA en Cataluña)»
      id == "COMPROMIS_PODEMOS_EUPV" ~ "Compromís-Podemos-EUPV",   # desde nov-2026 el CIS llama a ese código «Compromís: Front Valencià»
      TRUE ~ etiqueta))
  et_prob <- etiquetas_lista(insumos$problemas, "id_armonizado", "etiqueta_armonizada")
  et_cand <- etiquetas_lista(insumos$candidatos, "id_armonizado", "etiqueta_armonizada")
  et_nr <- tibble::tibble(id = names(NO_RESPUESTA), etiqueta = unname(NO_RESPUESTA))

  categorias <- function(k) {
    presentes <- levels(d[[k]])
    if (is.null(presentes)) return(NULL)
    tab <- if (k %in% CONCEPTOS_PARTIDO) et_part else if (k %in% CONCEPTOS_PROBLEMA) et_prob
           else if (k == "pref_presidente") et_cand else NULL
    if (k %in% CONCEPTOS_CERRADOS) {
      ord <- canon |> dplyr::filter(concepto == k) |> dplyr::arrange(dplyr::desc(tramo), orden) |>
        dplyr::distinct(categoria)
      tab <- tibble::tibble(id = ord$categoria, etiqueta = ord$categoria)
    }
    if (k == "ideologia_cat") tab <- tibble::tibble(id = as.character(1:10), etiqueta = c("1 Izquierda", 2:9, "10 Derecha"))
    if (k == "ideologia_g") tab <- tibble::tibble(id = c("Izquierda (1-2)", "Centro izquierda (3-4)", "Centro (5-6)",
                                                         "Centro derecha (7-8)", "Derecha (9-10)"), etiqueta = id)
    if (k == "edad_g") tab <- tibble::tibble(id = c("18-24", "25-34", "35-44", "45-54", "55-64", "65 y más"), etiqueta = id)
    if (k == "ocupacion_g") tab <- tibble::tibble(id = GRUPOS_OCUPACION, etiqueta = id)
    if (k == "ingresos_hogar") tab <- tibble::tibble(
      id = c("Menos de 1.100 €", "De 1.100 a 1.800 €", "De 1.801 a 2.700 €", "De 2.701 a 3.900 €",
             "De 3.901 a 5.000 €", "Más de 5.000 €", "Más de 3.900 €"), etiqueta = id)
    if (k %in% names(ETIQUETAS_CORTAS)) {
      cortas <- ETIQUETAS_CORTAS[[k]]
      tab$etiqueta <- dplyr::coalesce(unname(cortas[tab$id]), tab$etiqueta)
    }
    tab <- dplyr::bind_rows(dplyr::filter(tab, !id %in% et_nr$id), et_nr)
    tab <- dplyr::filter(tab, id %in% presentes) |> dplyr::distinct(id, .keep_all = TRUE)
    faltan <- setdiff(presentes, tab$id)
    dplyr::bind_rows(tab, tibble::tibble(id = faltan, etiqueta = faltan)) |> dplyr::mutate(no_respuesta = id %in% et_nr$id)
  }

  estado_estudios <- function(k) {
    x <- dplyr::filter(cw, concepto == k) |> dplyr::arrange(mes)
    if (!nrow(x)) return(NULL)
    dplyr::transmute(x, estudio, mes, nivel = nivel_final, tramo, nota = dplyr::if_else(nivel_final == "A" | nota_publica %in% "", NA_character_, nota_publica))
  }

  derivados <- list(
    ideologia_cat = list(etiqueta = "Autoubicación ideológica (1-10)", base = "ideologia"),
    ideologia_g = list(etiqueta = "Ideología (5 grupos)", base = "ideologia"),
    edad_g = list(etiqueta = "Edad (6 grupos)", base = "edad"),
    ocupacion_g = list(etiqueta = "Grupo ocupacional (CNO-11 agrupada)", base = "ocupacion_r")
  )
  cols <- setdiff(names(d), c("estudio", "mes", "peso", "peso_ccaa"))
  lideres <- grep("^(lider|ministro)_", cols, value = TRUE)
  # nombre: el del estudio más reciente; escala: 0-10 hasta ene-2019 y 1-10 después (vacía = 1-10)
  nom_lider <- dplyr::bind_rows(
    insumos$lideres |> dplyr::transmute(id = paste0("lider_", gsub(" ", "_", lider_norm)), lider, mes, escala),
    insumos$ministros |> dplyr::transmute(id, lider = ministro, mes, escala)) |>
    dplyr::mutate(escala = dplyr::coalesce(escala, "1-10")) |>
    dplyr::arrange(dplyr::desc(mes)) |>
    dplyr::summarise(lider = dplyr::first(lider),
                     escala = if (all(escala == "0-10")) "0-10" else if (all(escala == "1-10")) "1-10"
                              else "0-10 hasta ene-2019; 1-10 desde feb-2019", .by = id)
  conceptos <- purrr::map(stats::setNames(cols, cols), \(k) {
    base <- if (k %in% names(derivados)) derivados[[k]]$base else k
    fila <- dplyr::filter(conc, concepto == base)
    list(
      etiqueta = if (k %in% names(derivados)) derivados[[k]]$etiqueta
                 else if (k %in% lideres) paste0("Valoración de ", nom_lider$lider[match(k, nom_lider$id)], " (", nom_lider$escala[match(k, nom_lider$id)], ")")
                 else fila$descripcion[1],
      bloque = if (k %in% lideres) "serie" else if (k %in% c("edad_g", "ideologia_g", "ocupacion_g")) "cruce" else fila$bloque[1],
      tipo = if (is.numeric(d[[k]])) "numerica" else "categorica",
      categorias = categorias(k),
      estudios = estado_estudios(base),
      rupturas = insumos$rupturas$ruptura_id[purrr::map_lgl(insumos$rupturas$conceptos_afectados, \(ca) {
        toks <- strsplit(ca, "[,;() ]+")[[1]]
        any(toks == base | toks == "todas" |
              (endsWith(toks, "*") & startsWith(base, sub("\\*$", "", toks))) |
              (toks == "valoracion_lideres" & startsWith(k, "lider_")) |
              (toks == "valoracion_ministros" & startsWith(k, "ministro_")))
      })]
    )
  })
  list(
    fuente = "Centro de Investigaciones Sociológicas (CIS), barómetros mensuales. Elaboración propia.",
    generado = format(Sys.time(), "%Y-%m-%d %H:%M"),
    no_respuesta = as.list(NO_RESPUESTA),
    estudios = dplyr::select(est, estudio, mes, titulo, n, deff = deff_kish, fecha_campo_inicio, fecha_campo_fin) |>
      dplyr::mutate(n = as.integer(n), deff = as.numeric(deff)) |>
      dplyr::left_join(dplyr::transmute(deff_recuerdo(d), estudio = as.character(estudio), deff_recuerdo), by = "estudio") |>
      dplyr::left_join(dplyr::transmute(deff_estudios(d), estudio = as.character(estudio), deff_estudios), by = "estudio") |>
      dplyr::left_join(dplyr::transmute(menciones_problemas(d), estudio = as.character(estudio), menciones_esp, menciones_per), by = "estudio"),
    correcciones = correcciones,
    conceptos = conceptos,
    rupturas = insumos$rupturas
  )
}

escribir_metadatos <- function(meta, ruta) {
  dir.create(dirname(ruta), recursive = TRUE, showWarnings = FALSE)
  jsonlite::write_json(meta, ruta, auto_unbox = TRUE, na = "null", null = "null", dataframe = "rows", pretty = FALSE)
  ruta
}
