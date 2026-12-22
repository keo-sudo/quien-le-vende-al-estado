import os
import glob
import zipfile
import ijson
import psycopg
from psycopg.types.json import Jsonb

DSN = os.getenv("DATABASE_URL", "postgresql://compras:compras@localhost:5433/compras")

SQL_TABLA = """
CREATE SCHEMA IF NOT EXISTS raw;
CREATE TABLE IF NOT EXISTS raw.releases (
    ocid text PRIMARY KEY,
    mes text NOT NULL,
    data jsonb NOT NULL,
    cargado_en timestamptz DEFAULT now()
);"""

SQL_UPSERT = """
INSERT INTO raw.releases (ocid, mes, data) VALUES (%s, %s, %s)
ON CONFLICT (ocid) DO UPDATE
SET mes = EXCLUDED.mes, data = EXCLUDED.data, cargado_en = now();"""

def cargar_zip(conn, ruta, lote=1000):
    mes = os.path.basename(ruta)[:7]
    filas, total = [], 0
    with zipfile.ZipFile(ruta) as z, z.open(z.infolist()[0]) as f:
        for rec in ijson.items(f, "records.item.compiledRelease", use_float=True):
            filas.append((rec["ocid"], mes, Jsonb(rec)))
            if len(filas) >= lote:
                conn.cursor().executemany(SQL_UPSERT, filas)
                total += len(filas); filas = []
    if filas:
        conn.cursor().executemany(SQL_UPSERT, filas)
        total += len(filas)
    conn.commit()
    print(f"{mes}: {total} procesos cargados")

if __name__ == "__main__":
    with psycopg.connect(DSN) as conn:
        conn.execute(SQL_TABLA)
        conn.commit()
        for ruta in sorted(glob.glob("data/raw/*.zip")):
            cargar_zip(conn, ruta)