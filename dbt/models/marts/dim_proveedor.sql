select
    proveedor_id,
    max(ruc)                                                         as ruc,
    (array_agg(proveedor_nombre order by fecha_adjudicacion desc nulls last))[1] as proveedor_nombre,
    max(tipo_proveedor)                                              as tipo_proveedor,
    min(fecha_adjudicacion)::date                                    as primera_adjudicacion,
    count(distinct ocid)                                             as num_procesos_ganados
from {{ ref('adjudicaciones_vigentes') }}
group by proveedor_id
