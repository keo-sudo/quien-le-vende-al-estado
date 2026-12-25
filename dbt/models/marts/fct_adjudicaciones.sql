with contratos as (
    select ocid, adjudicacion_id,
           sum(monto_contrato * t.a_soles) as monto_contratado,
           count(*)                   as num_contratos,
           min(fecha_firma)::date     as fecha_firma
    from {{ ref('stg_contratos') }}
    left join {{ ref('tipo_cambio') }} t using (moneda)
    group by ocid, adjudicacion_id
)
select
    md5(a.ocid || '|' || a.adjudicacion_id || '|' || a.proveedor_id) as id,
    a.adjudicacion_id,
    a.ocid,
    a.proveedor_id,
    p.entidad_id,
    p.tipo_proceso,
    p.categoria,
    p.num_postores,
    p.monto_estimado * tp.a_soles   as monto_estimado,
    a.monto_adjudicado * ta.a_soles as monto_adjudicado,
    c.monto_contratado,
    coalesce(c.num_contratos, 0)    as num_contratos,
    p.fecha_convocatoria::date      as fecha_convocatoria,
    a.fecha_adjudicacion::date      as fecha_adjudicacion,
    c.fecha_firma
from {{ ref('adjudicaciones_vigentes') }} a
join {{ ref('stg_procesos') }} p using (ocid)
left join {{ ref('tipo_cambio') }} ta on ta.moneda = a.moneda
left join {{ ref('tipo_cambio') }} tp on tp.moneda = p.moneda
left join contratos c
       on c.ocid = a.ocid and c.adjudicacion_id = a.adjudicacion_id
