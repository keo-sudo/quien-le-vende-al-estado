select
    ocid,
    mes,
    data->'buyer'->>'id'                                   as entidad_id,
    trim(both '"' from data->'buyer'->>'name')             as entidad_nombre,
    data->'tender'->>'title'                               as nomenclatura,
    data->'tender'->>'description'                         as descripcion,
    data->'tender'->>'procurementMethodDetails'            as tipo_proceso,
    data->'tender'->>'mainProcurementCategory'             as categoria,
    nullif(data->'tender'->'value'->>'amount', '')::numeric as monto_estimado,
    data->'tender'->'value'->>'currency'                   as moneda,
    (data->'tender'->>'datePublished')::timestamptz        as fecha_convocatoria,
    nullif(data->'tender'->>'numberOfTenderers', '')::int  as num_postores
from {{ source('raw', 'releases') }}