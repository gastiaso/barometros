"""Enunciado de cada concepto en el cuestionario de cada estudio y detección de cambios de redacción.

Salidas (inventario/):
  enunciados.csv            concepto x estudio: pregunta (libro de códigos), enunciado, versión, calidad de la extracción
  enunciados_versiones.csv  versiones distintas de cada enunciado, con su periodo
Uso: python scripts/04_enunciados.py <raíz del proyecto>   (requiere haber ejecutado 00, 02 y 03)
"""
import csv, difflib, json, os, re, sys, unicodedata, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib.libro_codigos import parse
from lib.cuestionario import pregunta

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
INV = os.path.join(ROOT, "inventario")
DOCS = os.path.join(ROOT, "datos", "docs")

# conceptos sin pregunta propia en el cuestionario (derivados, muestrales o técnicos)
SIN_PREGUNTA = {"ccaa", "provincia", "tamuni", "tipo_telefono", "peso", "peso_ccaa", "intencion_voto_r",
                "recuerdo_votantes_r", "estudios", "clase_subjetiva", "voto_simpatia", "ocupacion_r", "sexo", "edad"}
# variable cuyo enunciado representa al concepto
VAR_PREGUNTA = {"recuerdo_voto": lambda r, s: "RECUVOTOG"}
MISMA_PREGUNTA = {"prob_esp_2": "prob_esp_1", "prob_esp_3": "prob_esp_1",
                  "prob_per_2": "prob_per_1", "prob_per_3": "prob_per_1"}
# Enunciados de un solo estudio, distintos de los demás y comprobados en el cuestionario: no son una extracción dudosa.
# 3587 (nov-2026): enunciado preelectoral de las generales del 29 de noviembre (R43). En 3410 y 3413 no hizo falta
# anotarlo porque los estudios de antes y de después tienen enunciados distintos entre sí.
ENUNCIADOS_COMPROBADOS = {("intencion_voto", "3587")}


def norm_q(t):
    t = re.split(r"_{3,}", t)[0]
    t = t.split("?")[0] if "?" in t else t
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"\(.*?\)", " ", t)
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    return re.sub(r"^(cambiando de tema|para empezar|y)\s+", "", t)   # frases de transición que dependen del orden del cuestionario


def leidas(t):
    """Opciones que se leen en el propio enunciado («…: muy buena, buena, regular, mala o muy mala?»), o None.

    Cuentan aunque el texto se parezca mucho: en persona (hasta marzo de 2020) las dos preguntas de economía leían
    «regular» y por teléfono no, y la similitud de los dos textos supera el umbral de 0,95. Solo si la pregunta llega
    entera hasta el «?»: un texto cortado (3517) daría una lista incompleta."""
    t = re.split(r"_{3,}", t)[0]
    if "?" not in t:
        return None
    t = t.split("?")[0]
    return frozenset(norm_q(t.rsplit(":", 1)[1]).split()) if ":" in t else None


def misma_version(a, b):
    """a y b: (texto normalizado, opciones leídas)."""
    return sim(a[0], b[0]) >= 0.95 and (a[1] is None or b[1] is None or a[1] == b[1])


def sim(a, b):
    return difflib.SequenceMatcher(None, a, b).ratio()


cw = list(csv.DictReader(open(os.path.join(INV, "crosswalk_borrador.csv"), encoding="utf-8")))
var_of = {(r["concepto"], r["estudio"]): r["variable"] for r in cw}
libros, cues = {}, {}
rows = []
for r in cw:
    cid, c = r["concepto"], r["estudio"]
    if cid in SIN_PREGUNTA or not r["variable"]:
        continue
    base = MISMA_PREGUNTA.get(cid, cid)
    var = VAR_PREGUNTA[cid](r, c) if cid in VAR_PREGUNTA else var_of[(base, c)]
    if c not in libros:
        libros[c] = parse(os.path.join(DOCS, c, "codigo.txt"))
        # el ZIP de 3203 (enero de 2018) no trae cuestionario: sin texto, el enunciado queda «sin_extraccion»
        ruta_cues = os.path.join(DOCS, c, "cues.txt")
        cues[c] = open(ruta_cues, encoding="utf-8", errors="ignore").read().splitlines() if os.path.exists(ruta_cues) else []
    e = libros[c].get(var, {})
    q = pregunta(cues[c], var, e.get("pregunta"))
    rows.append({"concepto": cid, "mes": r["mes"], "estudio": c, "variable": var, "pregunta": e.get("pregunta", ""),
                 "metodo": q["metodo"], "enunciado": q["texto"][:700], "_n": norm_q(q["texto"]), "_o": leidas(q["texto"]),
                 "opciones_cuestionario": json.dumps(q["opciones"], ensure_ascii=False)})

# versiones por concepto
by = collections.defaultdict(list)
for x in rows:
    by[x["concepto"]].append(x)
vers_rows = []
for cid, xs in by.items():
    xs.sort(key=lambda x: x["mes"])
    versions = []                         # [(texto_norm, texto_original, opciones_leidas)]
    for x in xs:
        if not x["_n"]:
            x["version"], x["calidad"] = None, "sin_extraccion"
            continue
        # la más parecida, no la primera que pase el umbral: un texto sin «?» (3340) no trae opciones leídas
        cand = [(sim(t, x["_n"]), -i) for i, (t, _, o) in enumerate(versions) if misma_version((t, o), (x["_n"], x["_o"]))]
        vid = -max(cand)[1] if cand else None
        if vid is None:
            versions.append((x["_n"], x["enunciado"], x["_o"]))
            vid = len(versions) - 1
        x["version"], x["calidad"] = vid, "ok"
    # extracciones dudosas: versión que aparece una sola vez, muy distinta de la modal, con vecinos iguales entre sí
    cnt = collections.Counter(x["version"] for x in xs if x["version"] is not None)
    modal = cnt.most_common(1)[0][0] if cnt else None
    for i, x in enumerate(xs):
        if x["version"] is None:
            continue
        prev_v = next((y["version"] for y in reversed(xs[:i]) if y["version"] is not None and y["calidad"] == "ok"), None)
        next_v = next((y["version"] for y in xs[i + 1:] if y["version"] is not None), None)
        if (cid, x["estudio"]) in ENUNCIADOS_COMPROBADOS:
            continue
        if cnt[x["version"]] == 1 and sim(x["_n"], versions[modal][0]) < 0.8 and (prev_v == next_v or next_v is None):
            x["calidad"] = "dudosa (texto de otra pregunta o filtro)"
            x["version"] = prev_v if prev_v is not None else modal
    # sin texto (cuestionarios escaneados de 2006-2014, 3203 sin cuestionario): la versión del estudio anterior; al
    # principio de la serie, la del primero con texto, no la más frecuente (que es la de 2021-2026)
    for i, x in enumerate(xs):
        if x["version"] is None:
            prev_v = next((y["version"] for y in reversed(xs[:i]) if y["version"] is not None), None)
            next_v = next((y["version"] for y in xs[i + 1:] if y["version"] is not None), None)
            x["version"] = prev_v if prev_v is not None else (next_v if next_v is not None else modal)
    # renumerar versiones por orden de aparición entre las extracciones válidas
    order, remap = [], {}
    for x in xs:
        if x["calidad"] == "ok" and x["version"] not in remap:
            remap[x["version"]] = len(order) + 1
            order.append(x["version"])
    prev = None
    for x in xs:
        x["version"] = remap.get(x["version"], x["version"])
        x["cambio_vs_anterior"] = "sí" if (prev is not None and x["version"] != prev) else ""
        prev = x["version"]
    for old, new in remap.items():
        ms = [x["mes"] for x in xs if x["version"] == new]
        vers_rows.append({"concepto": cid, "version": new, "desde": min(ms), "hasta": max(ms), "n_estudios": len(ms),
                          "enunciado": versions[old][1][:700]})

fields = ["concepto", "mes", "estudio", "variable", "pregunta", "metodo", "version", "cambio_vs_anterior", "calidad", "enunciado",
          "opciones_cuestionario"]
with open(os.path.join(INV, "enunciados.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
    w.writeheader()
    w.writerows(sorted(rows, key=lambda x: (x["concepto"], x["mes"])))
with open(os.path.join(INV, "enunciados_versiones.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["concepto", "version", "desde", "hasta", "n_estudios", "enunciado"])
    w.writeheader()
    w.writerows(sorted(vers_rows, key=lambda x: (x["concepto"], x["version"])))
print(len(rows), "enunciados;", collections.Counter(x["calidad"] for x in rows))
