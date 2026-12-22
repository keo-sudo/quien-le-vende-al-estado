select entidad_id, entidad_nombre, ruc, departamento, provincia
from {{ ref('stg_entidades') }}