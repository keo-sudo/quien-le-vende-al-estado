with f as (select * from {{ ref('fct_adjudicaciones') }}),
p95 as (
    select percentile_cont(0.95) within group (order by monto_adjudicado) as v from f
),
frac as (
    select id,
           count(*) over (
               partition by entidad_id, proveedor_id
               order by fecha_adjudicacion
               range between interval '30 days' preceding and interval '30 days' following
           ) as adj_30d
    from f where fecha_adjudicacion is not null
),
reglas as (
    select
        f.id, f.ocid, f.proveedor_id, f.entidad_id,
        f.monto_estimado, f.monto_adjudicado, f.fecha_adjudicacion,
        coalesce(f.num_postores = 1, false)                                     as r_unico_postor,
        coalesce(f.fecha_adjudicacion = d.primera_adjudicacion
                 and f.monto_adjudicado >= p95.v, false)                        as r_proveedor_nuevo,
        coalesce(f.monto_estimado > 0 and f.monto_adjudicado
                 between 0.995 * f.monto_estimado and f.monto_estimado, false)  as r_monto_igual_estimado,
        coalesce(fr.adj_30d >= 3, false)                                        as r_fraccionamiento
    from f
    join {{ ref('dim_proveedor') }} d using (proveedor_id)
    cross join p95
    left join frac fr using (id)
)
select *,
       30 * r_unico_postor::int
     + 30 * r_proveedor_nuevo::int
     + 25 * r_fraccionamiento::int
     + 15 * r_monto_igual_estimado::int as puntaje_reglas
from reglas