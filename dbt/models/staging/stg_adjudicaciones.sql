select
    r.ocid,
    a->>'id'                                          as adjudicacion_id,
    s->>'id'                                          as proveedor_id,
    trim(both '"' from s->>'name')                    as proveedor_nombre,
    case when s->>'id' ~ '^PE-RUC-(10|15|17|20)[0-9]{9}$'
         then substring(s->>'id' from 8) end          as ruc,
    case
        when s->>'id' ~ '^PE-RUC-(10|15|17|20)[0-9]{9}$' then 'empresa'
        when s->>'id' ~ '^PE-RUC-99[0-9]{9}$'            then 'extranjero'
        else 'consorcio u otro'
    end                                               as tipo_proveedor,
    nullif(a->'value'->>'amount', '')::numeric        as monto_adjudicado,
    a->'value'->>'currency'                           as moneda,
    (a->>'date')::timestamptz                         as fecha_adjudicacion
from {{ source('raw', 'releases') }} r
cross join lateral jsonb_array_elements(coalesce(r.data->'awards', '[]'::jsonb)) a
cross join lateral jsonb_array_elements(coalesce(a->'suppliers', '[]'::jsonb)) s