"""Exporta las tablas finales (marts) a Parquet para publicar el dashboard sin base de datos."""
import os
from decimal import Decimal
from pathlib import Path

import pandas as pd
import psycopg

DSN = os.getenv("DATABASE_URL", "postgresql://compras:compras@localhost:5433/compras")
SALIDA = Path("publicado")
TABLAS = ["dim_proveedor", "dim_entidad", "fct_adjudicaciones", "riesgo_adjudicaciones"]


def leer(conn, sql):
    cur = conn.execute(sql)
    df = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
    for c in df.columns:
        if df[c].map(lambda v: isinstance(v, Decimal)).any():
            df[c] = df[c].astype(float)
    return df


if __name__ == "__main__":
    SALIDA.mkdir(exist_ok=True)
    with psycopg.connect(DSN) as conn:
        for tabla in TABLAS:
            df = leer(conn, f"select * from analytics_marts.{tabla}")
            ruta = SALIDA / f"{tabla}.parquet"
            df.to_parquet(ruta, index=False, compression="zstd")
            print(f"{tabla}: {len(df):,} filas, {ruta.stat().st_size / 1e6:.1f} MB")
        meta = leer(conn, "select to_char(max(cargado_en), 'DD/MM/YYYY') as d from raw.releases")
        meta.to_parquet(SALIDA / "meta.parquet", index=False)
    print("Listo: archivos en la carpeta publicado/")
