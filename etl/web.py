"""Genera los JSON que usa la página pública (docs/) a partir de los Parquet publicados."""
import json
from pathlib import Path

import duckdb

ORIGEN, SALIDA = Path("publicado"), Path("docs/datos")


def guardar(nombre, datos):
    ruta = SALIDA / f"{nombre}.json"
    ruta.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":"), default=str), encoding="utf-8")
    print(f"{ruta.as_posix()}: {ruta.stat().st_size / 1e6:.2f} MB")


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()

    def q(sql):
        return con.execute(sql).fetchall()

    r = {t: f"read_parquet('{(ORIGEN / t).as_posix()}.parquet')"
         for t in ("fct_adjudicaciones", "riesgo_adjudicaciones", "dim_proveedor", "dim_entidad", "meta")}
    con.execute(f"""create table t as
        select f.*, year(f.fecha_adjudicacion) as anio, k.riesgo, k.nivel_riesgo, k.puntaje_ml, k.r_unico_postor,
               k.r_proveedor_nuevo, k.r_fraccionamiento, k.r_monto_igual_estimado,
               p.proveedor_nombre as prov, p.ruc, p.tipo_proveedor as tipo, e.entidad_nombre as ent,
               coalesce(e.departamento, 'Sin dato') as dep
        from {r['fct_adjudicaciones']} f
        join {r['riesgo_adjudicaciones']} k on k.id = f.id
        join {r['dim_proveedor']} p on p.proveedor_id = f.proveedor_id
        join {r['dim_entidad']} e on e.entidad_id = f.entidad_id""")
    anios = [a for (a,) in q("select distinct anio from t where anio is not null order by 1")]

    periodos = {}
    for clave, filtro in [("todos", "true")] + [(str(a), f"anio = {a}") for a in anios]:
        monto, n, prov, ent, unico, alto = q(f"""
            select sum(monto_adjudicado), count(*), count(distinct proveedor_id), count(distinct entidad_id),
                   avg((num_postores = 1)::int), count(*) filter (where nivel_riesgo = 'alto') from t where {filtro}""")[0]
        ranking = q(f"""select prov, ruc, tipo, count(*), count(distinct entidad_id), round(sum(monto_adjudicado))
                        from t where {filtro} group by proveedor_id, 1, 2, 3 order by 6 desc nulls last limit 50""")
        periodos[clave] = {
            "monto": monto, "n": n, "prov": prov, "ent": ent, "unico": unico, "alto": alto,
            "niveles": dict(q(f"select nivel_riesgo, count(*) from t where {filtro} group by 1")),
            "meses": q(f"""select strftime(fecha_adjudicacion, '%Y-%m'), round(sum(monto_adjudicado) / 1e6, 1)
                           from t where fecha_adjudicacion is not null and {filtro} group by 1 order by 1"""),
            "regiones": q(f"select dep, round(sum(monto_adjudicado) / 1e6, 1) from t where {filtro} group by 1 order by 2 desc"),
            "ranking": ranking,
        }
    fecha = q(f"select d from {r['meta']}")[0][0]
    guardar("resumen", {"fecha": fecha, "anios": anios, "periodos": periodos})

    # Todas las de riesgo alto y las 1500 de riesgo medio con más puntaje
    guardar("alertas", q("""
        select nivel_riesgo, round(riesgo), prov, ent, round(monto_adjudicado), strftime(fecha_adjudicacion, '%Y-%m-%d'),
               r_unico_postor::int, r_proveedor_nuevo::int, r_fraccionamiento::int, r_monto_igual_estimado::int
        from t where nivel_riesgo in ('alto', 'medio')
        qualify nivel_riesgo = 'alto' or row_number() over (partition by nivel_riesgo order by riesgo desc, id) <= 1500
        order by riesgo desc, fecha_adjudicacion desc, id"""))

    con.execute("create table pr as select row_number() over (order by proveedor_id) - 1 i, * from "
                "(select proveedor_id, any_value(prov) prov, any_value(ruc) ruc from t group by 1)")
    con.execute("create table en as select row_number() over (order by entidad_id) - 1 i, * from "
                "(select entidad_id, any_value(ent) ent, any_value(dep) dep from t group by 1)")
    guardar("proveedores", {
        "proveedores": q("select prov, coalesce(ruc, '') from pr order by i"),
        "entidades": q("select ent, dep from en order by i"),
        "compras": q("""select pr.i, en.i, coalesce(anio, 0), count(*), round(sum(monto_adjudicado))::bigint,
                               count(*) filter (where nivel_riesgo = 'alto')
                        from t join pr using (proveedor_id) join en using (entidad_id) group by 1, 2, 3 order by 1, 5 desc"""),
    })


if __name__ == "__main__":
    main()
