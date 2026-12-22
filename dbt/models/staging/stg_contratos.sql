select
    r.ocid,
    c->>'id'                                       as contrato_id,
    c->>'awardID'                                  as adjudicacion_id,
    c->>'title'                                    as titulo,
    nullif(c->'value'->>'amount', '')::numeric     as monto_contrato,
    c->'value'->>'currency'                        as moneda,
    (c->>'dateSigned')::timestamptz                as fecha_firma,
    (c->'period'->>'startDate')::timestamptz       as fecha_inicio,
    (c->'period'->>'endDate')::timestamptz         as fecha_fin
from {{ source('raw', 'releases') }} r
cross join lateral jsonb_array_elements(coalesce(r.data->'contracts', '[]'::jsonb)) c