import os
import datetime as dt
import requests
from pathlib import Path

BASE = "https://contratacionesabiertas.oece.gob.pe/api/v1/file/seace_v3/json/{a}/{m:02d}"
CARPETA = Path("data/raw")
DESDE = os.getenv("DESDE", "2025-01")
REFRESCAR = int(os.getenv("REFRESCAR_MESES", "12"))
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) quien-le-vende-al-estado/1.0",
    "Referer": "https://contratacionesabiertas.oece.gob.pe/descargas",
}

def meses(desde, hasta):
    a, m = map(int, desde.split("-"))
    while (a, m) <= hasta:
        yield a, m
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)

def descargar(a, m, destino):
    with requests.get(BASE.format(a=a, m=m), headers=HEADERS, stream=True, timeout=120) as r:
        if r.status_code == 404:
            print(f"{a}-{m:02d}: no disponible"); return
        r.raise_for_status()
        tmp = destino.with_suffix(".part")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
        tmp.replace(destino)
    print(f"{a}-{m:02d}: descargado ({destino.stat().st_size / 1e6:.1f} MB)")

if __name__ == "__main__":
    CARPETA.mkdir(parents=True, exist_ok=True)
    hoy = dt.date.today()
    lista = list(meses(DESDE, (hoy.year, hoy.month)))
    recientes = set(lista[-REFRESCAR:])
    for a, m in lista:
        destino = CARPETA / f"{a}-{m:02d}_seace_v3_json.zip"
        if destino.exists() and (a, m) not in recientes:
            print(f"{a}-{m:02d}: ya existe, se omite"); continue
        descargar(a, m, destino)