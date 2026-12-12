"""Descarga y comprueba los ZIP del CIS de marzo de 2006 a diciembre de 2020.

Los 64 ZIP de 2021 en adelante están en el repositorio (datos/raw/). Los 160 de 2006-2020 (148 MB) no: están
adjuntos a la release FUENTES de GitHub, y datos/fuentes_2006_2020.sha256 fija la huella de cada uno. Este script
baja a datos/raw_2006_2020/ los que falten o no cuadren y se para si alguna huella no coincide.

Uso: python scripts/fuentes.py <raíz del proyecto>

Para regenerar la release (solo si cambia algún ZIP, con las huellas ya actualizadas):
  gh release create fuentes-2006-2020 datos/raw_2006_2020/MD*.zip --latest=false \
     --title "Microdatos del CIS, 2006-2020 (fuentes)" --notes "ZIP originales del CIS; huellas en datos/fuentes_2006_2020.sha256"
"""
import hashlib, os, sys, time, urllib.request

REPO = "gastiaso/barometros"
FUENTES = "fuentes-2006-2020"

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
destino = os.path.join(ROOT, "datos", "raw_2006_2020")
os.makedirs(destino, exist_ok=True)


def huella(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


manifiesto = [l.split() for l in open(os.path.join(ROOT, "datos", "fuentes_2006_2020.sha256"), encoding="utf-8")
              if l.strip()]
bajados = 0
for esperado, nombre in manifiesto:
    ruta = os.path.join(destino, nombre)
    if os.path.exists(ruta) and huella(ruta) == esperado:
        continue
    url = f"https://github.com/{REPO}/releases/download/{FUENTES}/{nombre}"
    for intento in range(4):
        try:
            urllib.request.urlretrieve(url, ruta + ".part")
            break
        except OSError as e:
            if intento == 3:
                sys.exit(f"No se pudo bajar {url}: {e}")
            time.sleep(5 * (intento + 1))
    os.replace(ruta + ".part", ruta)
    if huella(ruta) != esperado:
        sys.exit(f"{nombre}: la huella no coincide con datos/fuentes_2006_2020.sha256")
    bajados += 1
print(f"ok: {len(manifiesto)} ZIP de 2006-2020 comprobados ({bajados} descargados)")
