select distinct on (p->>'id')
    p->>'id'                                  as entidad_id,
    trim(both '"' from p->>'name')            as entidad_nombre,
    (select x->>'id'
       from jsonb_array_elements(coalesce(p->'additionalIdentifiers', '[]'::jsonb)) x
      where x->>'scheme' = 'PE-RUC' limit 1)  as ruc,
    p->'address'->>'department'               as departamento,
    p->'address'->>'region'                   as provincia
from {{ source('raw', 'releases') }} r
cross join lateral jsonb_array_elements(r.data->'parties') p
where p->'roles' ? 'buyer'
order by p->>'id', r.mes desc