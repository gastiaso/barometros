"""Lee los ficheros de datos en ASCII de ancho fijo del CIS (DAnnnn) con su sintaxis SPSS (ESnnnn).

Hasta 2019 los ZIP del CIS traen, además del .sav, los datos en ASCII y la sintaxis que los describe. Para casi
todo 2012 y para septiembre de 2015 no hay .sav, y los .sav anteriores a 2020 que el CIS regeneró en 2021 mezclan
codificaciones («Andaluc�a») o no traen etiquetas. La sintaxis está en cp1252 y es limpia: de ella salen los
nombres, las columnas, las etiquetas de variable y de valor y los valores perdidos.

leer(sintaxis, datos) -> (DataFrame, metadatos) con metadatos = {"etiquetas": {var: etiqueta},
    "valores": {var: {codigo: etiqueta}}, "perdidos": {var: [codigos]}}
a_sav(sintaxis, datos, destino) escribe un .sav en UTF-8 con todo lo anterior.
"""
import re

import pandas as pd

NOMBRE = r"[A-Za-z@#$][A-Za-z0-9_@#$]*"


def _texto(b):
    return b.decode("cp1252", "replace") if isinstance(b, bytes) else b


def _comando(texto, nombre):
    """Cuerpo de un comando SPSS (desde su nombre hasta el punto final de línea). Puede repetirse: devuelve todos."""
    patron = re.compile(rf"^\s*{nombre}\b(.*?)\.\s*$", re.I | re.S | re.M)
    return [m.group(1) for m in patron.finditer(texto)]


def _expandir_to(a, b):
    """«P501 TO P503» en DATA LIST: mismo prefijo, sufijo numérico con la anchura del primero."""
    ma, mb = re.fullmatch(r"(.*?)(\d+)", a), re.fullmatch(r"(.*?)(\d+)", b)
    if not ma or not mb or ma.group(1).upper() != mb.group(1).upper():
        raise ValueError(f"TO no expandible en DATA LIST: {a} TO {b}")
    ancho = len(ma.group(2))
    return [f"{ma.group(1)}{i:0{ancho}d}".upper() for i in range(int(ma.group(2)), int(mb.group(2)) + 1)]


def _data_list(texto):
    cuerpo = _comando(texto, "DATA LIST")[0]
    cuerpo = re.sub(r"^\s*FILE\s*=\s*'[^']*'", "", cuerpo, flags=re.I)
    cuerpo = re.sub(r"^\s*/", " ", cuerpo.strip())
    tokens = re.findall(rf"\d+\s*-\s*\d+(?:\s*\(\s*(?:A|\d+)\s*\))?|\d+(?:\s*\(\s*(?:A|\d+)\s*\))?|{NOMBRE}|/", cuerpo, re.I)
    campos, pendientes, i = [], [], 0
    while i < len(tokens):
        t = tokens[i]
        if t == "/":
            i += 1
            continue
        if re.match(r"\d", t):
            m = re.fullmatch(r"(\d+)(?:\s*-\s*(\d+))?(?:\s*\(\s*(A|\d+)\s*\))?", t, re.I)
            ini, fin = int(m.group(1)), int(m.group(2) or m.group(1))
            tipo = (m.group(3) or "").upper()
            ancho_total = fin - ini + 1
            if not pendientes or ancho_total % len(pendientes):
                raise ValueError(f"DATA LIST: {pendientes} no reparte {ini}-{fin}")
            ancho = ancho_total // len(pendientes)
            for k, v in enumerate(pendientes):
                campos.append({"var": v, "ini": ini + k * ancho, "ancho": ancho,
                               "texto": tipo == "A", "decimales": int(tipo) if tipo.isdigit() else 0})
            pendientes = []
            i += 1
        elif t.upper() == "TO":
            pendientes[-1:] = _expandir_to(pendientes[-1], tokens[i + 1])
            i += 2
        else:
            pendientes.append(t.upper())
            i += 1
    if pendientes:
        raise ValueError(f"DATA LIST: variables sin columnas al final: {pendientes}")
    return campos


def _lista_vars(cabecera, orden):
    """Lista de variables de VALUE LABELS o MISSING VALUES; aquí TO es posicional (orden del diccionario)."""
    toks = re.findall(NOMBRE, cabecera)
    out, i = [], 0
    while i < len(toks):
        if toks[i].upper() == "TO" and out:
            a, b = out[-1], toks[i + 1].upper()
            ia, ib = orden.index(a), orden.index(b)
            out.extend(orden[ia + 1: ib + 1])
            i += 2
        else:
            out.append(toks[i].upper())
            i += 1
    return [v for v in out if v in orden]


def _etiquetas_variable(texto, orden):
    out = {}
    for cuerpo in _comando(texto, r"VARIABLE\s+LABELS?"):
        for v, q, et in re.findall(rf"({NOMBRE})\s*(['\"])(.*?)\2", cuerpo, re.S):
            if v.upper() in orden:
                out[v.upper()] = re.sub(r"\s+", " ", et).strip()
    return out


def _etiquetas_valor(texto, orden):
    out = {}
    for cuerpo in _comando(texto, r"VALUE\s+LABELS?"):
        for bloque in re.split(r"(?:^|\n)\s*/", "\n" + cuerpo):
            m = re.match(rf"\s*((?:{NOMBRE}\s*)+?)(?=\s*-?\d|\s*$)", bloque)
            if not m:
                continue
            vars_ = _lista_vars(m.group(1), orden)
            pares = re.findall(r"(-?\d+(?:\.\d+)?)\s*(['\"])(.*?)\2", bloque[m.end():], re.S)
            for v in vars_:
                out[v] = {float(c): re.sub(r"\s+", " ", et).strip() for c, _, et in pares}
    return out


def _perdidos(texto, orden):
    out = {}
    for cuerpo in _comando(texto, r"MISSING\s+VALUES?"):
        for vars_txt, vals in re.findall(r"([^()/]+)\(([^)]*)\)", cuerpo):
            codigos = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", vals)]
            for v in _lista_vars(vars_txt, orden):
                out[v] = codigos[:3]
    return out


def leer(sintaxis, datos):
    texto = _texto(sintaxis).replace("\r\n", "\n")
    campos = _data_list(texto)
    orden = list(dict.fromkeys(c["var"] for c in campos))
    lineas = _texto(datos).replace("\r\n", "\n").split("\n")
    lineas = [l for l in lineas if l.strip()]
    columnas = {}
    for c in campos:
        crudo = [l[c["ini"] - 1: c["ini"] - 1 + c["ancho"]].strip() for l in lineas]
        if c["texto"]:
            columnas[c["var"]] = crudo
            continue
        # El CIS escribe los decimales con coma («1,1532»). Sin separador, los decimales van implícitos (regla SPSS).
        crudo = pd.Series(crudo).str.replace(",", ".", regex=False)
        valores = pd.to_numeric(crudo.where(crudo != ""), errors="coerce")
        if c["decimales"]:
            con_punto = crudo.str.contains(".", regex=False)
            valores = valores.where(con_punto, valores / 10 ** c["decimales"])
        columnas[c["var"]] = valores.astype(float).values
    df = pd.DataFrame(columnas)[orden]
    meta = {"etiquetas": _etiquetas_variable(texto, orden), "valores": _etiquetas_valor(texto, orden),
            "perdidos": _perdidos(texto, orden), "texto": [c["var"] for c in campos if c["texto"]]}
    return df, meta


def a_sav(sintaxis, datos, destino):
    import pyreadstat
    df, meta = leer(sintaxis, datos)
    numericas = [v for v in df.columns if v not in meta["texto"]]
    pyreadstat.write_sav(
        df, destino,
        column_labels=[meta["etiquetas"].get(v, "") or None for v in df.columns],
        variable_value_labels={v: e for v, e in meta["valores"].items() if v in numericas and e},
        missing_ranges={v: c for v, c in meta["perdidos"].items() if v in numericas and c},
    )
    return df, meta
