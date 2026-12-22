import os
import numpy as np
import pandas as pd
import psycopg
from sklearn.ensemble import IsolationForest

DSN = os.getenv("DATABASE_URL", "postgresql://compras:compras@localhost:5433/compras")

SQL = """
with pe as (
    select entidad_id, proveedor_id, sum(monto_adjudicado) as m
    from analytics_marts.fct_adjudicaciones group by 1, 2
), ent as (select entidad_id, sum(m) as total from pe group by 1)
select f.id,
       coalesce(f.monto_adjudicado, 0)                              as monto,
       coalesce(f.monto_adjudicado / nullif(f.monto_estimado, 0), 1) as ratio_estimado,
       coalesce(f.num_postores, 1)                                  as postores,
       d.num_procesos_ganados                                       as ganados,
       coalesce(pe.m / nullif(ent.total, 0), 0)                     as concentracion,
       coalesce(f.fecha_adjudicacion - f.fecha_convocatoria, 0)     as dias,
       f.categoria, d.tipo_proveedor
from analytics_marts.fct_adjudicaciones f
join analytics_marts.dim_proveedor d using (proveedor_id)
left join pe using (entidad_id, proveedor_id)
left join ent using (entidad_id)
"""

def main():
    with psycopg.connect(DSN) as conn:
        cur = conn.execute(SQL)
        df = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])

    X = pd.DataFrame({
        "log_monto": np.log1p(df.monto.astype(float)),
        "ratio_estimado": df.ratio_estimado.astype(float).clip(0, 3),
        "postores": df.postores.astype(float),
        "log_ganados": np.log1p(df.ganados.astype(float)),
        "concentracion": df.concentracion.astype(float),
        "dias": df.dias.astype(float).clip(-30, 730),
    })
    X = pd.concat([X, pd.get_dummies(df[["categoria", "tipo_proveedor"]].fillna("na"), dtype=float)], axis=1)

    modelo = IsolationForest(n_estimators=200, random_state=42, n_jobs=-1).fit(X)
    rareza = -modelo.score_samples(X)
    df["puntaje_ml"] = (pd.Series(rareza).rank(pct=True) * 100).round(1)

    with psycopg.connect(DSN) as conn:
        conn.execute("create schema if not exists ml")
        conn.execute("create table if not exists ml.puntajes (id text primary key, puntaje_ml numeric)")
        conn.execute("truncate ml.puntajes")
        with conn.cursor().copy("copy ml.puntajes (id, puntaje_ml) from stdin") as cp:
            for fila in df[["id", "puntaje_ml"]].itertuples(index=False):
                cp.write_row(fila)
    print(f"Listo: {len(df)} adjudicaciones con puntaje ML")

if __name__ == "__main__":
    main()