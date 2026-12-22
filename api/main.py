import os
from typing import Literal
import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, HTTPException, Query

DSN = os.getenv("DATABASE_URL", "postgresql://compras:compras@localhost:5433/compras")
M = "analytics_marts"

app = FastAPI(
    title="¿Quién le vende al Estado? — API",
    version="1.0.0",
    description="Compras públicas del Perú (OECE / SEACE, estándar OCDS). "
                "Las alertas son señales para revisar, no acusaciones.",
)

def consultar(sql, params=None):
    with psycopg.connect(DSN, row_factory=dict_row) as conn:
        return conn.execute(sql, params or {}).fetchall()

@app.get("/salud", tags=["sistema"])
def salud():
    return {"ok": True}

@app.get("/ranking/proveedores", tags=["rankings"])
def ranking(anio: int | None = None, limit: int = Query(10, ge=1, le=100)):
    return consultar(f"""
        select d.proveedor_id, d.ruc, d.proveedor_nombre, d.tipo_proveedor,
               count(*) as adjudicaciones, sum(f.monto_adjudicado) as monto_total
        from {M}.fct_adjudicaciones f join {M}.dim_proveedor d using (proveedor_id)
        where %(anio)s::int is null or extract(year from f.fecha_adjudicacion) = %(anio)s::int
        group by 1, 2, 3, 4 order by monto_total desc nulls last limit %(limit)s
    """, {"anio": anio, "limit": limit})

@app.get("/proveedores/buscar", tags=["proveedores"])
def buscar(q: str = Query(..., min_length=3), limit: int = Query(20, ge=1, le=100)):
    return consultar(f"""
        select proveedor_id, ruc, proveedor_nombre, tipo_proveedor, num_procesos_ganados
        from {M}.dim_proveedor
        where proveedor_nombre ilike %(patron)s or ruc = %(q)s
        order by num_procesos_ganados desc limit %(limit)s
    """, {"patron": f"%{q}%", "q": q, "limit": limit})

@app.get("/proveedores/{proveedor}", tags=["proveedores"])
def detalle(proveedor: str):
    filas = consultar(f"select * from {M}.dim_proveedor where proveedor_id = %(p)s or ruc = %(p)s",
                      {"p": proveedor})
    if not filas:
        raise HTTPException(404, "Proveedor no encontrado")
    p = filas[0]
    entidades = consultar(f"""
        select e.entidad_nombre, e.departamento, count(*) as adjudicaciones,
               sum(f.monto_adjudicado) as monto_total
        from {M}.fct_adjudicaciones f join {M}.dim_entidad e using (entidad_id)
        where f.proveedor_id = %(id)s
        group by 1, 2 order by monto_total desc nulls last limit 10
    """, {"id": p["proveedor_id"]})
    alertas = consultar(f"""
        select nivel_riesgo, count(*) as casos from {M}.riesgo_adjudicaciones
        where proveedor_id = %(id)s group by 1
    """, {"id": p["proveedor_id"]})
    return {"proveedor": p, "principales_entidades": entidades, "alertas": alertas}

@app.get("/alertas", tags=["alertas"])
def alertas(nivel: Literal["alto", "medio", "bajo"] = "alto",
            limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    return consultar(f"""
        select r.ocid, d.proveedor_nombre, d.ruc, e.entidad_nombre,
               r.monto_estimado, r.monto_adjudicado, r.fecha_adjudicacion,
               r.riesgo, r.puntaje_reglas, r.puntaje_ml,
               r.r_unico_postor, r.r_proveedor_nuevo, r.r_monto_igual_estimado, r.r_fraccionamiento
        from {M}.riesgo_adjudicaciones r
        join {M}.dim_proveedor d using (proveedor_id)
        join {M}.dim_entidad e using (entidad_id)
        where r.nivel_riesgo = %(nivel)s
        order by r.riesgo desc limit %(limit)s offset %(offset)s
    """, {"nivel": nivel, "limit": limit, "offset": offset})