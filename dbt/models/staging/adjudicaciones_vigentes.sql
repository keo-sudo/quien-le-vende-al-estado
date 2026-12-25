{{ config(materialized='table') }}
-- Quita las adjudicaciones que quedaron sin efecto porque la entidad volvió a convocar la misma compra.
-- Se descarta una adjudicación solo si no tiene contrato y existe un proceso posterior, ya adjudicado,
-- de la misma entidad, con la misma categoría y descripción, y un monto estimado parecido (10%).
with con_contrato as (
    select distinct ocid, adjudicacion_id from {{ ref('stg_contratos') }}
),
procesos as (
    select p.ocid, p.entidad_id, p.categoria, p.monto_estimado, p.fecha_convocatoria,
           regexp_replace(upper(p.descripcion), '[^A-Z0-9]', '', 'g') as clave,
           max(a.fecha_adjudicacion)                                  as fecha_adjudicacion
    from {{ ref('stg_procesos') }} p
    join {{ ref('stg_adjudicaciones') }} a using (ocid)
    group by 1, 2, 3, 4, 5, 6
),
reemplazados as (
    select distinct v.ocid
    from procesos v
    join procesos n
      on n.entidad_id = v.entidad_id
     and n.categoria = v.categoria
     and n.clave = v.clave
     and (n.fecha_convocatoria, n.fecha_adjudicacion, n.ocid) > (v.fecha_convocatoria, v.fecha_adjudicacion, v.ocid)
     and abs(n.monto_estimado - v.monto_estimado) <= 0.10 * v.monto_estimado
    where length(v.clave) >= 30
)
select a.*
from {{ ref('stg_adjudicaciones') }} a
left join con_contrato c using (ocid, adjudicacion_id)
left join reemplazados r using (ocid)
where c.ocid is not null or r.ocid is null
