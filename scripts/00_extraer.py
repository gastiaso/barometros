"""Extrae de cada ZIP de datos/raw y datos/raw_2006_2020 el .sav (a datos/extract/<estudio>/) y los PDF de documentación
(libro de códigos, cuestionario, ficha técnica) a datos/docs/<estudio>/.

Los estudios anteriores a 2020 (código menor que ESTUDIO_SAV) no se leen del .sav del CIS: el .sav falta en casi
todo 2012 y en septiembre de 2015, y los que el CIS regeneró en 2021 mezclan codificaciones o no traen etiquetas.
Para esos estudios se construye un .sav en UTF-8 a partir de los datos en ASCII (DAnnnn) y la sintaxis SPSS
(ESnnnn) que vienen en el mismo ZIP (scripts/lib/sintaxis_spss.py). Los datos coinciden con los del .sav del CIS
en todos los estudios que tienen los dos, salvo en 2754 y 2758: ahí el ASCII codifica como N.C. (99) la segunda y
la tercera mención de problemas que el .sav deja en blanco; ninguna de las dos cuenta como mención.

Uso: python scripts/00_extraer.py <raíz del proyecto>"""
import glob, os, re, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ESTUDIO_SAV = 3271   # enero de 2020: desde aquí, el .sav del CIS

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
convertidos = 0
# datos/raw: los ZIP versionados (2021 en adelante). datos/raw_2006_2020: los de la release (scripts/fuentes.py).
zips = sorted(glob.glob(os.path.join(ROOT, "datos", "raw", "MD*.zip")) +
              glob.glob(os.path.join(ROOT, "datos", "raw_2006_2020", "MD*.zip")))
for z in zips:
    code = re.search(r"MD(\d{4})", os.path.basename(z)).group(1)
    destino = os.path.join(ROOT, "datos", "extract", code)
    os.makedirs(destino, exist_ok=True)
    with zipfile.ZipFile(z) as zf:
        por_nombre = {os.path.basename(n).lower(): n for n in zf.namelist() if not n.endswith("/")}
        for base, n in por_nombre.items():
            if base.endswith(".pdf") and re.match(r"^(codigo|cues|ft)", base):
                os.makedirs(os.path.join(ROOT, "datos", "docs", code), exist_ok=True)
                with open(os.path.join(ROOT, "datos", "docs", code, os.path.basename(n)), "wb") as f:
                    f.write(zf.read(n))
        if int(code) < ESTUDIO_SAV:
            from lib import sintaxis_spss
            es = next(n for b, n in por_nombre.items() if re.fullmatch(rf"es{code}(\.sps)?", b))
            da = next(n for b, n in por_nombre.items() if re.fullmatch(rf"da{code}(\.txt)?", b))
            sintaxis_spss.a_sav(zf.read(es), zf.read(da), os.path.join(destino, f"{code}.sav"))
            convertidos += 1
        else:
            for base, n in por_nombre.items():
                if base.endswith(".sav"):
                    with open(os.path.join(destino, os.path.basename(n)), "wb") as f:
                        f.write(zf.read(n))
print(f"ok ({convertidos} estudios leídos de la sintaxis SPSS)")
