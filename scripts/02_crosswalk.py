"""Borrador de crosswalk concepto x estudio para los barómetros CIS (mar 2006 - oct 2026).

Lee los .sav extraídos y genera, en OUT:
  conceptos.csv                 especificación de conceptos y reglas de emparejamiento
  crosswalk_borrador.csv        concepto x estudio: variable emparejada, método, cambios detectados, nivel propuesto (A/B/C)
  matriz_cobertura.csv          concepto x mes con la variable usada y el nivel ("—" si falta)
  lideres.csv                   estudio x líder: VALORALIDERES_k / LIDERESCONOCE_k y, antes de 2021, las baterías P{nn}{kk}
                                de líderes (VALORALIDERES) y ministros (VALMINIS), con su escala (0-10 hasta ene-2019, 1-10 después);
                                de nov-2019 a dic-2020, las de BATERIAS_A_MANO
  codigos_listas.csv            listas abiertas (partidos, candidatos, problemas): código -> etiqueta por estudio
  codigos_cambio_significado.csv códigos cuyo significado cambia entre estudios
  partidos_etiquetas.csv        etiquetas de partido distintas, con propuesta de partido armonizado (a revisar)
  rupturas_candidatas.csv       semilla del registro de rupturas
  estudios.csv (se amplía)      + fechas de campo y deff
"""
import csv, glob, json, os, re, sys, unicodedata, collections, datetime, difflib
import pyreadstat

S = sys.argv[1] if len(sys.argv) > 1 else "."
OUT = os.path.join(S, "inventario")

# ---------------------------------------------------------------- utilidades
def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(no leer\)", "", s)
    s = re.sub(r"\[recodificad[ao]\]", "", s)
    return re.sub(r"[^a-z0-9+]+", " ", s).strip()

MISSING_RX = re.compile(r"^(n s|n c|n p|n r|ns|nc|np|no procede|no sabe|no contesta|no recuerda|no conoce|"
                        r"no lo sabe|no lo la conoce|n s n r|n s n c)\b")

def is_missing_label(lab):
    return bool(MISSING_RX.match(norm(lab)))

def code_str(k):
    return str(int(k)) if isinstance(k, float) and k.is_integer() else str(k)

SINONIMOS = [(r"\bparado a\b", "en paro"), (r"\btrab\b", "trabajadores"), (r"\bsup\b", "superior"),
             (r"\bdomingos o festivos\b", "domingos y festivos"),
             (r"\bf p\b", "fp"), (r"\bformacion profesional\b", "fp"), (r"\blicenciado\b", "licenciatura")]
# Equivalencias de un solo concepto (no valen para las listas de partidos o problemas): la provincia uniprovincial
# rotulada con su capital en 2006-2013 (26 «Logroño» / «Rioja (La)», 33, 39), los nombres en la lengua cooficial
# y «Sus labores» / «Trabajo doméstico no remunerado».
SINONIMOS_CONCEPTO = {
    "provincia": [(r"^logrono$", "rioja la"), (r"^oviedo$", "asturias"), (r"^santander$", "cantabria"),
                  (r"\bgipuzkoa\b", "guipuzcoa"), (r"\bbizkaia\b", "vizcaya"), (r"^(illes balears|balears illes)$", "baleares"),
                  (r"\bcastello\b", "castellon")],
    "ccaa": [(r"^(balears iles|balears illes|illes balears)$", "baleares islas")],
    "sitlab": [(r"^trabajo domestico no remunerado$", "sus labores")],
}


def related(a, b, cid=None):
    """True si dos etiquetas normalizadas son variantes cosméticas: truncado, abreviatura, orden de palabras
    o redacción casi idéntica. False si apuntan a categorías distintas (p. ej. «PP» vs «PSOE»)."""
    for rx, rep in SINONIMOS + SINONIMOS_CONCEPTO.get(cid, []):
        a, b = re.sub(rx, rep, a), re.sub(rx, rep, b)
    if a == b or a.startswith(b) or b.startswith(a):
        return True
    ta, tb = a.split(), b.split()
    short, long_ = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    contain = sum(t in set(long_) for t in short) / max(1, len(short))
    if cid:
        # categorías cerradas: sin las marcas de género y las partículas («trabajador/a autónomo/a» frente a
        # «trabajador autónomo (sin asalariados)»), todas las palabras de la más corta están en la otra
        la, lb = [t for t in ta if len(t) > 2], [t for t in tb if len(t) > 2]
        cs, cl = (la, lb) if len(la) <= len(lb) else (lb, la)
        if len(cs) >= 2 and all(t in set(cl) for t in cs):
            return True
    n = min(len(a), len(b))
    ratio_prefix = difflib.SequenceMatcher(None, a[:n], b[:n]).ratio()
    return contain >= 0.75 or difflib.SequenceMatcher(None, a, b).ratio() >= 0.85 or (n >= 40 and ratio_prefix >= 0.8) or (n >= 30 and a[:30] == b[:30]) or (n >= 45 and ta[0] == tb[0])

# ---------------------------------------------------------------- conceptos
# (id, bloque, tipo, descripcion, nombres candidatos, regex etiqueta, ocurrencia)
CONCEPTOS = [
    ("prob_esp_1", "serie", "abierta", "Primer problema de España", ["PESPANNA1"], r"^primer problema$", 0),
    ("prob_esp_2", "serie", "abierta", "Segundo problema de España", ["PESPANNA2"], r"^segundo problema$", 0),
    ("prob_esp_3", "serie", "abierta", "Tercer problema de España", ["PESPANNA3"], r"^tercer problema$", 0),
    ("prob_per_1", "serie", "abierta", "Primer problema que más afecta personalmente", ["PPERSONAL1"], r"^primer problema$", 1),
    ("prob_per_2", "serie", "abierta", "Segundo problema personal", ["PPERSONAL2"], r"^segundo problema$", 1),
    ("prob_per_3", "serie", "abierta", "Tercer problema personal", ["PPERSONAL3"], r"^tercer problema$", 1),
    ("eco_esp", "serie", "cerrada", "Valoración de la situación económica general de España", ["ECOESP"],
     r"situacion economica general de espana", 0),
    ("eco_per", "serie", "cerrada", "Valoración de la situación económica personal actual", ["ECOPER"],
     r"situacion economica personal actual", 0),
    ("ideologia", "serie+cruce", "escala", "Autoubicación ideológica (1-10)", ["ESCIDEOL"], r"autoubicacion ideologica", 0),
    ("intencion_voto", "serie", "abierta", "Intención de voto en generales (directa)", ["INTENCIONG"],
     r"^intencion de voto en (unas )?(supuestas )?(las )?elecciones generales", 0),
    ("intencion_voto_r", "serie", "abierta", "Intención de voto en generales [recodificada CIS]", ["INTENCIONGR"], None, 0),
    ("intencion_alternativa", "serie", "abierta", "Intención de voto alternativo", ["INTENCIONGALTER"], None, 0),
    ("voto_simpatia", "serie", "abierta", "Voto + simpatía", ["VOTOSIMG", "VOTOSIM"], r"^voto simpatia", 0),
    ("simpatia", "serie", "abierta", "Partido por el que siente más simpatía", ["SIMPATIA"], r"mas simpatia", 0),
    ("cercania", "serie", "abierta", "Partido más cercano a sus ideas", ["CERCANIA"], r"mas cercano a sus ideas", 0),
    ("pref_presidente", "serie", "abierta", "Preferencia personal como presidente del Gobierno", ["PREFPTE"],
     r"preferencia personal como presidente", 0),
    ("prob_votar", "serie", "escala", "Probabilidad de ir a votar en unas generales (0-10)", ["PROBVOTO"],
     r"probabilidad .*vot", 0),
    ("participacion_g", "cruce", "cerrada", "Participación en las últimas generales", ["PARTICIPACIONG"],
     r"^participacion electoral en las elecciones generales", 0),
    ("recuerdo_voto", "cruce", "abierta", "Recuerdo de voto en las últimas generales (con participación)", ["RECUERDO"], None, 0),
    ("recuerdo_votantes_r", "cruce", "abierta", "Recuerdo de voto de los votantes [recodificada CIS]", ["RECUVOTOGR"], None, 0),
    ("sexo", "cruce", "cerrada", "Sexo", ["SEXO"], None, 0),
    ("edad", "cruce", "continua", "Edad", ["EDAD"], None, 0),
    ("ccaa", "cruce", "cerrada", "Comunidad autónoma", ["CCAA"], None, 0),
    ("provincia", "cruce", "cerrada", "Provincia", ["PROV"], None, 0),
    ("tamuni", "cruce", "cerrada", "Tamaño de municipio", ["TAMUNI"], None, 0),
    ("estudios", "cruce", "cerrada", "Estudios (recodificación CIS, 6 niveles)", ["ESTUDIOS"], None, 0),
    ("nivel_estudios", "cruce", "cerrada", "Nivel de estudios detallado", ["NIVELESTENTREV"], None, 0),
    ("sitlab", "cruce", "cerrada", "Situación laboral", ["SITLAB"], None, 0),
    ("ocupacion_r", "cruce", "cerrada", "Población activa e inactiva (CNO11 recodificada)", ["CNO11R"], None, 0),
    ("clase_subjetiva", "cruce", "cerrada", "Identificación subjetiva de clase", ["CLASESUB"], None, 0),
    ("clase_social", "cruce", "cerrada", "Clase social subjetiva (detallada)", ["CLASESOCIAL"], None, 0),
    ("religiosidad", "cruce", "cerrada", "Religiosidad", ["RELIGION"], None, 0),
    ("practica_religiosa", "cruce", "cerrada", "Frecuencia de asistencia a oficios religiosos", ["PRACTICARELIG6", "PRACTICARELIG", "FRECUENCIARELI"], None, 0),
    ("estado_civil", "cruce", "cerrada", "Estado civil", ["ECIVIL"], None, 0),
    ("ingresos_hogar", "cruce", "cerrada", "Ingresos netos del hogar", ["INGRESHOG"], r"ingresos netos del hogar", 0),
    ("situacion_profesional", "cruce", "cerrada", "Situación profesional", ["RELALAB"],
     r"^situacion profesional de la persona entrevistada", 0),
    ("nacionalidad", "cruce", "cerrada", "Nacionalidad (española o española y otra)", ["NACIONALIDAD", "P0"],
     r"^nacionalidad de la persona entrevistada", 0),
    ("lugar_nacimiento", "cruce", "cerrada", "Lugar de nacimiento (España u otro país)", ["PAISNAC"], r"^lugar de nacimiento pais", 0),
    ("tipo_telefono", "tecnica", "cerrada", "Tipo de teléfono (fijo/móvil)", ["TIPO_TEL"], None, 0),
    ("peso", "tecnica", "continua", "Ponderación de la muestra general", ["PESO", "PESO_V2"],
     r"^ponderacion|coeficientes de ponderacion", 0),
    ("peso_ccaa", "tecnica", "continua", "Ponderación por CCAA", ["PESOCCAA"], None, 0),
]
# ---------------------------------------------------------------- estudios anteriores a 2020
# Hasta diciembre de 2019 (código menor que ESTUDIO_NOMBRES_ACTUALES) las variables no tienen los nombres de hoy
# (P501, P22…) y las etiquetas dicen otra cosa («Problemas principales que existen actualmente en España», «Sexo del
# entrevistado»). Si el nombre y la etiqueta actuales no encuentran el concepto, se prueba primero la etiqueta antigua
# (con su ocurrencia) y después la firma de las categorías (FIRMAS), que sirve para los 29 estudios de 2006-2013 sin
# etiquetas de variable. Las firmas se comprueban en cada ejecución contra los estudios que sí traen etiquetas.
ESTUDIO_NOMBRES_ACTUALES = 3271   # enero de 2020
ENT = r"de(l| la persona) entrevistad[oa]"
NO_MR = r"(?!.*\bmr$)"            # P701R, P801R: respuesta múltiple recodificada, no la pregunta ordinal
ETIQUETAS_ANTIGUAS = {
    **{f"prob_esp_{k}": (rf"^problemas? principal(es)? que exist(en|e) actualmente en espana{NO_MR}", k - 1) for k in (1, 2, 3)},
    **{f"prob_per_{k}": (rf"^problemas? sociales? que (personalmente afectan? mas|afectan? mas personalmente){NO_MR}", k - 1)
       for k in (1, 2, 3)},
    "eco_per": (r"^valoracion de la situacion economica personal$", 0),
    "intencion_voto_r": (r"^intencion de voto en supuestas elecciones generales recodificada$", 0),
    "voto_simpatia": (r"^voto ?\+? ?simpatia", 0),
    "recuerdo_voto": (r"^recuerdo de voto en las elecciones generales de \d{4}$", 0),
    "recuerdo_votantes_r": (r"^recuerdo de voto en las elecciones generales de .*de los votantes recodificada$", 0),
    "sexo": (rf"^sexo {ENT}$", 0),
    "edad": (rf"^edad {ENT}$", 0),
    "nivel_estudios": (r"^nivel de estudios alcanzado por la persona entrevistada$", 0),
    "sitlab": (rf"^situacion laboral {ENT}$", 0),
    "situacion_profesional": (rf"^situacion profesional {ENT}$", 0),
    "religiosidad": (rf"^religiosidad {ENT}$", 0),
    "practica_religiosa": (r"^frecuencia de asistencia a oficios religiosos$", 0),
    "estado_civil": (rf"^estado civil {ENT}$", 0),
    "nacionalidad": (rf"^nacionalidad {ENT}$", 0),
    "ingresos_hogar": (r"^(nivel de )?ingresos (netos )?del hogar$|^ingresos hogar$", 0),
}

ESCALA_5 = {"muy buena", "buena", "regular", "mala", "muy mala"}


# Valoración de líderes y de ministros antes de 2021: baterías P{pregunta}{nn}, con el nombre como etiqueta de la
# variable y «No conoce» entre las etiquetas de valor. En los barómetros trimestrales hay dos: primero la de líderes y
# después la de ministros. Con una sola, es de líderes, salvo en 2914 (oct-2011), que solo trae la de ministros.
SOLO_MINISTROS = {"2914"}
# La misma persona con otra grafía en la etiqueta («Mª», «M0», nombre truncado, sin el primer nombre o con los dos apellidos).
ALIAS_LIDERES = {"xabier mikel errekondo": "mikel errekondo", "m0 teresa fernandez de la vega": "ma teresa fernandez de la vega",
                 "migue arias canete": "miguel arias canete", "inigo mendez de vigo y montojo": "inigo mendez de vigo"}
PARTICULAS = {"de", "del", "la", "las", "los", "i", "y", "e", "da", "dos"}
# De noviembre de 2019 (tableta) a diciembre de 2020 las baterías se llaman {pregunta}_{k} y no hay regla que las separe:
# en 2020 hay antes otra de 1 a 10 sobre lo que cada líder «está diciendo y haciendo sobre la COVID-19» (en 3292-3307
# con las mismas etiquetas), la ubicación ideológica de los líderes (ESCIDEOLPOLI, C5 en 3269) y, en 3277, 3300 y
# 3303, una de líderes catalanes (CX10) para la submuestra de Cataluña. En 3283 y 3288 la general no etiqueta
# «No conoce». Se fija a mano, comprobado en cada cuestionario: la pregunta «¿Qué valoración le merece…?». 3307
# (ene-2021, P25 y P20) se lee en R/armonizar.R, como antes.
BATERIAS_A_MANO = {
    "3267": {"VALORALIDERES": "A16"}, "3269": {"VALORALIDERES": "B29"}, "3271": {"VALORALIDERES": "A16"},
    "3273": {"VALORALIDERES": "B15"}, "3277": {"VALORALIDERES": "A17", "VALMINIS": "A21"},
    "3279": {"VALORALIDERES": "P31"}, "3281": {"VALORALIDERES": "P33"}, "3283": {"VALORALIDERES": "P22"},
    "3288": {"VALORALIDERES": "P22"}, "3292": {"VALORALIDERES": "P27"}, "3296": {"VALORALIDERES": "P27", "VALMINIS": "P22"},
    "3300": {"VALORALIDERES": "P25"}, "3303": {"VALORALIDERES": "P25"},
}


def es_nombre(l):
    "Nombre de persona: las palabras que no son partículas empiezan por mayúscula."
    pal = [w for w in re.split(r"[\s\-]+", l.strip()) if w]
    return len(pal) >= 2 and all(w[0].isupper() for w in pal if w.lower() not in PARTICULAS and w[0].isalpha())


def baterias_antiguas(c, names, labs, vls):
    grupos = collections.OrderedDict()
    for v in names:
        m = re.fullmatch(r"(P\d+[A-Z]?)(\d\d)", v)
        if m and any("conoce" in str(l).lower() for l in (vls.get(v) or {}).values()) and es_nombre(labs[v]):
            grupos.setdefault(m.group(1), []).append(v)
    bats = [vs for vs in grupos.values() if len(vs) >= 4]
    bats.sort(key=lambda vs: int(re.match(r"P(\d+)", vs[0]).group(1)))
    if not bats:
        return {}
    if len(bats) == 1:
        return {("VALMINIS" if c in SOLO_MINISTROS else "VALORALIDERES"): bats[0]}
    if len(bats) > 2:
        sys.exit(f"{c}: más de dos baterías de valoración ({[vs[0] for vs in bats]})")
    return {"VALORALIDERES": bats[0], "VALMINIS": bats[1]}


def firmas(names, vls):
    """Concepto -> variable según las categorías, para estudios sin etiquetas de variable."""
    # Solo las preguntas del cuestionario (P…): en 2649 y 2666 hay después una tabla de convivientes (SEXO01-11,
    # EDAD01-11, CIVIL01-11) con las mismas categorías.
    names = [v for v in names if re.match(r"P\d", v)]
    sust = {v: {code_str(k): norm(l) for k, l in (vls.get(v) or {}).items() if not is_missing_label(l)} for v in names}
    texto = {v: " | ".join(s.values()) for v, s in sust.items()}

    def primera(*rxs):
        return next((v for v in names if all(re.search(rx, texto[v]) for rx in rxs)), "")

    # Datos sociodemográficos: la última variable que encaja. Antes puede haber la misma pregunta sobre el cónyuge u
    # otro módulo (2766, 3017, 3175); después, en estos estudios, no hay ninguna.
    def ultima(*rxs):
        return next((v for v in reversed(names) if all(re.search(rx, texto[v]) for rx in rxs)), "")

    out = {"eco_esp": next((v for v in names if set(sust[v].values()) == ESCALA_5), ""),
           "ideologia": next((v for v in names if len(sust[v]) == 2 and "izquierda" in sust[v].get("1", "")
                              and "derecha" in sust[v].get("10", "")), ""),
           "religiosidad": ultima(r"\bcatolico", r"\bateo"),
           "practica_religiosa": ultima(r"casi nunca", r"domingos"),
           "sitlab": ultima(r"(^| )trabaja($| )", r"jubilad"),
           "situacion_profesional": ultima(r"asalariad[oa]( a)? fij"),
           "nivel_estudios": ultima(r"menos de 5 anos de escolarizacion"),
           "estado_civil": ultima(r"casad", r"solter"),
           "intencion_voto": primera(r"(^| )psoe($| )", r"no votaria"),
           "recuerdo_voto": primera(r"(^| )psoe($| )", r"no voto|no tenia edad"),
           "participacion_g": primera(r"fue a votar y voto")}
    # sexo: la primera variable hombre/mujer; la edad, la primera de las tres siguientes sin categorías con etiqueta
    # (en 2649 entre las dos va el estado civil)
    for i, v in enumerate(names):
        if set(sust[v].values()) == {"hombre", "mujer"}:
            edad = next((w for w in names[i + 1:i + 4] if not sust[w]), "")
            if edad:
                out["sexo"], out["edad"] = v, edad
                break
    # problemas: grupos Pn01-Pn03 con la lista de problemas; el primero es España y el segundo, personal
    grupos = collections.OrderedDict()
    for v in names:
        m = re.fullmatch(r"(P\d+)0([123])", v)
        if m and len(sust[v]) >= 25 and re.search(r"(^| )el paro($| )", texto[v]):
            grupos.setdefault(m.group(1), {})[int(m.group(2))] = v
    completos = [g for g in grupos.values() if len(g) == 3]
    for pref, g in zip(("prob_esp", "prob_per"), completos):
        for k in (1, 2, 3):
            out[f"{pref}_{k}"] = g[k]
    return out


LISTAS_PARTIDO = {"intencion_voto", "intencion_voto_r", "intencion_alternativa", "voto_simpatia", "simpatia",
                  "cercania", "recuerdo_voto", "recuerdo_votantes_r"}

# Propuesta de partido armonizado por expresión regular sobre la etiqueta normalizada (revisable).
PARTIDOS_RX = [
    ("ESCANOS_BLANCO", r"escanos en blanco"), ("BLANCO", r"^en blanco$|^voto en blanco$"),
    ("NULO", r"voto nulo|^nulo$"), ("NINGUNO", r"^ninguno"),
    ("SIN_DERECHO", r"no tenia edad|no tenia derecho"), ("NO_VOTO", r"^no voto$|no fue a votar|prefirio no votar|me abstuve"),
    ("NO_VOTARIA", r"no votaria|abstencion"),
    ("PSOE", r"^psoe$|^psc$|psc psoe|^psoe "), ("PP", r"^pp$|^pp |partido popular"), ("VOX", r"^vox$"),
    ("SUMAR", r"^sumar$|^sumar |movimiento sumar"), ("EN_COMUN_GAL", r"en comun"), ("EN_COMU_CAT", r"en comu podem"),
    ("ELKARREKIN", r"elkarrekin"), ("PODEMOS", r"^podemos$"), ("UP", r"unidas podemos|^up$|podemos iu"),
    ("CS", r"^c s$|ciudadanos"), ("MAS_PAIS", r"mas pais"), ("COMPROMIS", r"compromis"), ("ERC", r"^erc"),
    ("JUNTS", r"^junts|jxcat"), ("BILDU", r"bildu"), ("PNV", r"pnv"), ("BNG", r"^bng"), ("CUP", r"^cup"),
    ("CC", r"^cca?( pnc)?$|coalicion canaria"), ("UPN", r"^upn$|^na\+?$|navarra suma"), ("PACMA", r"pacma"),
    ("TERUEL_EXISTE", r"teruel"), ("SALF", r"se acabo la fiesta|^salf$"), ("IU", r"^iu$"),
    ("OTRO", r"^otro|^otros"),
    ("NS_NC", r"^n s$|^n c$|no sabe|no recuerda|^n r$|todavia no lo ha decidido|no lo sabe|duda"),
]

def partido_propuesto(lab_norm):
    for pid, rx in PARTIDOS_RX:
        if re.search(rx, lab_norm):
            return pid
    return ""

# ---------------------------------------------------------------- estudios
estudios = list(csv.DictReader(open(f"{OUT}/estudios.csv", encoding="utf-8")))
sav_of = {e["estudio"]: [p for p in glob.glob(f"{S}/datos/extract/{e['estudio']}/*") if p.lower().endswith(".sav")][0]
          for e in estudios}

cw_rows, lider_rows, lista_rows = [], [], []
control_firmas = {True: [], False: []}   # estudios antiguos con etiqueta: ¿la firma da la misma variable?
prev = {}                       # concepto -> info del último estudio con el concepto
modal_name = {c[0]: c[4][0] for c in CONCEPTOS}

# Variable impuesta a mano para un concepto en un estudio (inventario/variables_manuales.csv): cuando el emparejamiento
# automático acierta con el nombre pero no con el sentido. Caso: en 3420 (postelectoral del 23J) RECUERDO sigue
# preguntando por 2019 y el módulo postelectoral (RECUERDO1, PARTICIPACIONG1, RECUVOTOG1R) pregunta por las últimas
# generales, que es lo que mide el concepto.
ruta_vm = os.path.join(OUT, "variables_manuales.csv")
VARIABLES_MANUALES = {(r["concepto"], r["estudio"]): r["variable"]
                      for r in csv.DictReader(open(ruta_vm, encoding="utf-8"))} if os.path.exists(ruta_vm) else {}

# Fechas de campo de las fichas técnicas (inventario/fechas_campo_2006_2020.csv), para los estudios cuyos datos no traen
# la fecha de cada entrevista (IA_E1_*). Se sacaron del texto de las fichas; la de 3024, escaneada, se leyó a mano.
FECHAS_FICHA = {r["estudio"]: r for r in csv.DictReader(open(os.path.join(OUT, "fechas_campo_2006_2020.csv"), encoding="utf-8"))}

for e in estudios:
    c = e["estudio"]
    p = sav_of[c]
    _, meta = pyreadstat.read_sav(p, metadataonly=True)
    names = meta.column_names
    labs = {v: (meta.column_names_to_labels.get(v) or "").strip() for v in names}
    vls = meta.variable_value_labels

    # ---- emparejamiento
    matched = {}
    antiguo = int(c) < ESTUDIO_NOMBRES_ACTUALES
    por_firma = firmas(names, vls) if antiguo else {}
    for cid, bloque, tipo, desc, cands, rx, occ in CONCEPTOS:
        var, metodo = "", ""
        manual = VARIABLES_MANUALES.get((cid, c))
        if manual:
            if manual not in names:
                sys.exit(f"variables_manuales.csv: {manual} no está en el .sav de {c} ({cid})")
            var, metodo = manual, "manual"
        for cand in cands:
            if var:
                break
            if cand in names:
                var, metodo = cand, "nombre"
        if not var and rx:
            hits = [v for v in names if re.search(rx, norm(labs[v]))]
            if len(hits) > occ:
                var, metodo = hits[occ], "etiqueta"
        if not var and antiguo and cid in ETIQUETAS_ANTIGUAS:
            rx_a, occ_a = ETIQUETAS_ANTIGUAS[cid]
            hits = [v for v in names if re.search(rx_a, norm(labs[v]))]
            if len(hits) > occ_a:
                var, metodo = hits[occ_a], "etiqueta antigua"
        # Antes de 2020 la recodificación del CIS lleva el nombre de la directa con una R (P33 → P33R) y, a menudo,
        # la misma etiqueta: se toma por el nombre.
        if not var and antiguo and cid == "intencion_voto_r" and matched.get("intencion_voto", ("",))[0] + "R" in names:
            var, metodo = matched["intencion_voto"][0] + "R", "nombre (+R)"
        if por_firma.get(cid):
            if not var:
                var, metodo = por_firma[cid], "firma"
            elif metodo.startswith("etiqueta"):
                control_firmas[por_firma[cid] == var].append(f"{c} {cid}: etiqueta {var}, firma {por_firma[cid]}")
        matched[cid] = (var, metodo)

    # ---- lectura de datos para las variables emparejadas + fecha + líderes
    lider_vars = [v for v in names if re.match(r"^(VALORALIDERES|LIDERESCONOCE)_\d+$", v)]
    bloque_de = {v: v.split("_")[0] for v in lider_vars}
    if c in BATERIAS_A_MANO:
        if lider_vars:
            sys.exit(f"{c}: trae VALORALIDERES y está en BATERIAS_A_MANO")
        for bloque, pref in BATERIAS_A_MANO[c].items():
            vs = [v for v in names if re.fullmatch(rf"{pref}_\d+", v) and es_nombre(labs[v])]
            if len(vs) < 4:
                sys.exit(f"{c}: la batería {pref} tiene {len(vs)} variables con nombre de persona")
            lider_vars += vs
            bloque_de.update({v: bloque for v in vs})
    elif antiguo:
        for bloque, vs in baterias_antiguas(c, names, labs, vls).items():
            lider_vars += vs
            bloque_de.update({v: bloque for v in vs})
    usecols = sorted({v for v, _ in matched.values() if v} | {"IA_E1_DIA", "IA_E1_MES", "IA_E1_ANYO"} & set(names)
                     | set(lider_vars))
    df, _ = pyreadstat.read_sav(p, usecols=usecols)

    # fechas de campo
    if {"IA_E1_DIA", "IA_E1_MES", "IA_E1_ANYO"} <= set(df.columns):
        d = df[["IA_E1_ANYO", "IA_E1_MES", "IA_E1_DIA"]].dropna()
        d = d[(d.IA_E1_MES <= 12) & (d.IA_E1_DIA <= 31)]
        fechas = sorted(datetime.date(2000 + int(a), int(m), int(dd)) for a, m, dd in d.itertuples(index=False))
        e["fecha_campo_inicio"], e["fecha_campo_fin"] = fechas[0].isoformat(), fechas[-1].isoformat()
        e["fecha_campo_mediana"] = fechas[len(fechas) // 2].isoformat()
    elif c in FECHAS_FICHA:
        # sin fecha de entrevista en los datos (antes de 2020): la de la ficha técnica; la mediana, el punto medio
        i, f = (datetime.date.fromisoformat(FECHAS_FICHA[c][k]) for k in ("fecha_campo_inicio", "fecha_campo_fin"))
        e["fecha_campo_inicio"], e["fecha_campo_fin"] = i.isoformat(), f.isoformat()
        e["fecha_campo_mediana"] = (i + (f - i) / 2).isoformat()
    # pesos
    e["salto_deff"] = ""
    # antes de 2021: lo que dice la ficha técnica sobre la ponderación. Con «No procede» (afijación proporcional) el
    # .sav no trae PESO y el peso es 1 (R/armonizar.R)
    e["ponderacion_ficha"] = FECHAS_FICHA.get(c, {}).get("ponderacion_ficha", "")

    # ---- líderes
    for v in lider_vars:
        k = int(v.split("_")[-1]) if "_" in v else int(v[-2:])
        miss = {float(x) for x, l in (vls.get(v) or {}).items() if is_missing_label(l)}
        valora = bloque_de[v] != "LIDERESCONOCE"
        # escala: 0-10 si alguien responde 0 y el 0 no es un código de no respuesta; si no, 1-10
        escala = ("0-10" if ((df[v] == 0).any() and 0.0 not in miss) else "1-10") if valora else ""
        lider_rows.append({"mes": e["mes"], "estudio": c, "lider": labs[v], "lider_norm": ALIAS_LIDERES.get(norm(labs[v]), norm(labs[v])),
                           "bloque": bloque_de[v], "posicion": k, "variable": v,
                           "codigos_missing": ";".join(sorted((code_str(x) for x in miss), key=float)),
                           "n_validos_1a10": int(df[v].between(1, 10).sum()) if valora else "",
                           "escala": escala})

    # ---- fila de crosswalk por concepto
    for cid, bloque, tipo, desc, cands, rx, occ in CONCEPTOS:
        var, metodo = matched[cid]
        row = {"concepto": cid, "mes": e["mes"], "estudio": c, "variable": var, "metodo": metodo,
               "etiqueta": labs.get(var, ""), "tipo": tipo}
        if not var:
            row.update({"nivel_propuesto": "AUSENTE", "cambios": "concepto no encontrado en el estudio"})
            cw_rows.append(row)
            continue
        vl = {code_str(k): str(l).strip() for k, l in (vls.get(var) or {}).items()}
        miss = {k for k, l in vl.items() if is_missing_label(l)}
        subst = {k: norm(l) for k, l in vl.items() if k not in miss}
        col = df[var]
        obs = {code_str(x) for x in col.dropna().unique()}
        row["n_validos"] = int(col.notna().sum() - col.isin([float(m) for m in miss if re.fullmatch(r"-?\d+", m)]).sum())
        if tipo == "continua":
            row["rango_observado"] = f"{col.min():g}–{col.max():g}"
        elif tipo == "escala":
            row["rango_observado"] = ",".join(sorted((o for o in obs if o not in miss), key=lambda x: float(x)))
        row["n_categorias"] = len(subst)
        row["codigos_missing"] = ";".join(sorted(miss, key=lambda x: float(x) if re.fullmatch(r"-?\d+(\.\d+)?", x) else 0))

        cambios, nivel = [], "A"
        if var != modal_name[cid]:
            cambios.append(f"nombre distinto ({var})")
        pv = prev.get(cid)
        if pv:
            if norm(labs[var]) != pv["lab"]:
                cambios.append(f"enunciado cambia: «{pv['lab_raw']}» → «{labs[var]}»")
                nivel = "B"
            if pv["miss"] != miss:
                cambios.append(f"códigos de no respuesta cambian: {sorted(pv['miss'])} → {sorted(miss)}")
                nivel = max(nivel, "B")
            if tipo == "cerrada":
                add, rem = set(subst) - set(pv["subst"]), set(pv["subst"]) - set(subst)
                if add or rem:
                    cambios.append("categorías " + " ".join([f"+{k}:{vl[k]}" for k in sorted(add)] +
                                                             [f"-{k}:{pv['subst_raw'][k]}" for k in sorted(rem)]))
                    nivel = "C"
                txt = [k for k in set(subst) & set(pv["subst"]) if subst[k] != pv["subst"][k]]
                if txt:
                    sev = all(related(subst[k], pv["subst"][k], cid) for k in txt)
                    cambios.append(("redacción de categorías" if sev else "SIGNIFICADO de categorías cambia") + ": " +
                                   "; ".join(f"{k}: «{pv['subst_raw'][k]}» → «{vl[k]}»" for k in sorted(txt)))
                    nivel = max(nivel, "B" if sev else "C")
            elif tipo == "escala":
                o_now = {o for o in obs if o not in miss}
                if o_now != pv["obs"]:
                    cambios.append(f"valores observados cambian: {sorted(pv['obs'])} → {sorted(o_now)}")
                    nivel = "C"
            elif tipo == "abierta":
                add = {subst[k] for k in subst} - set(pv["subst"].values())
                rem = set(pv["subst"].values()) - {subst[k] for k in subst}
                reuse = [k for k in set(subst) & set(pv["subst"]) if not related(subst[k], pv["subst"][k])]
                if add or rem:
                    cambios.append(f"lista: {len(add)} etiquetas nuevas, {len(rem)} retiradas")
                if reuse:
                    cambios.append("CÓDIGOS REUTILIZADOS con otro significado: " +
                                   "; ".join(f"{k}: «{pv['subst_raw'][k]}» → «{vl[k]}»" for k in sorted(reuse, key=float)[:6]) +
                                   (" …" if len(reuse) > 6 else ""))
                    nivel = max(nivel, "B")   # no rompe la serie si se armoniza por etiqueta, pero obliga a hacerlo
        row["nivel_propuesto"] = nivel
        row["cambios"] = " | ".join(cambios)
        cw_rows.append(row)
        prev[cid] = {"lab": norm(labs[var]), "lab_raw": labs[var], "miss": miss, "subst": subst,
                     "subst_raw": {k: vl[k] for k in subst},
                     "obs": {o for o in obs if o not in miss}}

        # listas abiertas: código -> etiqueta
        if tipo == "abierta":
            lista = ("partidos" if cid in LISTAS_PARTIDO else "candidatos" if cid == "pref_presidente" else "problemas")
            for k, l in vl.items():
                lista_rows.append({"lista": lista, "concepto": cid, "mes": e["mes"], "estudio": c, "variable": var,
                                   "codigo": k, "etiqueta": l, "etiqueta_norm": norm(l),
                                   "es_no_respuesta": k in miss})

# ---------------------------------------------------------------- saltos de deff (cambio de ponderación)
prev_deff = None
for e in estudios:
    d = float(e["deff_kish"]) if e["deff_kish"] else None
    if prev_deff and d and d / prev_deff > 1.3:
        e["salto_deff"] = f"{prev_deff:.2f}→{d:.2f}"
    prev_deff = d or prev_deff

# ---------------------------------------------------------------- cambios de significado de códigos
code_hist = collections.defaultdict(list)   # (lista, concepto, codigo) -> [(mes, etiqueta_norm, etiqueta)]
for r in lista_rows:
    if r["concepto"] in ("intencion_voto", "recuerdo_voto", "pref_presidente", "prob_esp_1"):
        code_hist[(r["lista"], r["concepto"], r["codigo"])].append((r["mes"], r["etiqueta_norm"], r["etiqueta"]))
sig_rows = []
for (lista, cid, k), hist in code_hist.items():
    variants = collections.OrderedDict()
    for m, ln, l in sorted(hist):
        variants.setdefault(ln, [m, m, l])[1] = m
    if len(variants) < 2:
        continue
    keys = list(variants)
    cosmetic = all(related(keys[0], x) for x in keys[1:])
    sig_rows.append({"lista": lista, "concepto": cid, "codigo": k,
                     "tipo": "redacción/truncado" if cosmetic else "SIGNIFICADO DISTINTO",
                     "variantes": " || ".join(f"{v[2]} ({v[0]}…{v[1]})" for v in variants.values())})
sig_rows.sort(key=lambda r: (r["lista"], r["concepto"], r["tipo"] != "SIGNIFICADO DISTINTO", float(r["codigo"])))

# ---------------------------------------------------------------- partidos: etiquetas distintas
pe = collections.defaultdict(lambda: {"variantes": set(), "conceptos": set(), "codigos": set(), "meses": set()})
for r in lista_rows:
    if r["lista"] != "partidos" or r["es_no_respuesta"]:
        continue
    x = pe[r["etiqueta_norm"]]
    x["variantes"].add(r["etiqueta"]); x["conceptos"].add(r["concepto"]); x["codigos"].add(r["codigo"]); x["meses"].add(r["mes"])
part_rows = []
for ln, x in pe.items():
    part_rows.append({"etiqueta_norm": ln, "variantes": " | ".join(sorted(x["variantes"])),
                      "partido_armonizado_propuesto": partido_propuesto(ln), "partido_armonizado_revisado": "",
                      "codigos_usados": ";".join(sorted(x["codigos"], key=lambda s: float(s) if re.fullmatch(r"-?\d+", s) else 0)),
                      "primer_mes": min(x["meses"]), "ultimo_mes": max(x["meses"]), "n_meses": len(x["meses"]),
                      "conceptos": ";".join(sorted(x["conceptos"]))})
part_rows.sort(key=lambda r: (-r["n_meses"], r["etiqueta_norm"]))

# ---------------------------------------------------------------- matriz de cobertura
meses = [e["mes"] for e in estudios]
mat = collections.defaultdict(dict)
for r in cw_rows:
    mat[r["concepto"]][r["mes"]] = "—" if r["nivel_propuesto"] == "AUSENTE" else f"{r['variable']} [{r['nivel_propuesto']}]"
mat_rows = [{"concepto": cid, **{m: mat[cid].get(m, "") for m in meses}} for cid, *_ in CONCEPTOS]

# ---------------------------------------------------------------- escribir
def dump(name, rows, fields=None):
    fields = fields or list(dict.fromkeys(k for r in rows for k in r))
    with open(f"{OUT}/{name}", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)

dump("conceptos.csv", [{"concepto": c[0], "bloque": c[1], "tipo": c[2], "descripcion": c[3],
                        "nombres_candidatos": ";".join(c[4]), "regex_etiqueta": c[5] or "", "ocurrencia": c[6]}
                       for c in CONCEPTOS])
for r in cw_rows:
    r["revisado"] = ""; r["nivel_final"] = ""; r["nota"] = ""
dump("crosswalk_borrador.csv", cw_rows,
     ["concepto", "mes", "estudio", "variable", "metodo", "etiqueta", "tipo", "n_validos", "n_categorias",
      "rango_observado", "codigos_missing", "nivel_propuesto", "cambios", "revisado", "nivel_final", "nota"])
dump("matriz_cobertura.csv", mat_rows, ["concepto"] + meses)
dump("lideres.csv", lider_rows)
dump("codigos_listas.csv", lista_rows)
dump("codigos_cambio_significado.csv", sig_rows)
dump("partidos_etiquetas.csv", part_rows)
dump("estudios.csv", estudios)

print("crosswalk:", len(cw_rows), "filas;", collections.Counter(r["nivel_propuesto"] for r in cw_rows),
      collections.Counter(r["metodo"] for r in cw_rows))
print(f"firmas frente a etiquetas (antes de 2020): {len(control_firmas[True])} coinciden, "
      f"{len(control_firmas[False])} no:", *control_firmas[False], sep="\n  ")
print("lideres:", len(lider_rows), "| listas:", len(lista_rows), "| cambios significado:",
      collections.Counter(r["tipo"] for r in sig_rows), "| partidos distintos:", len(part_rows))
