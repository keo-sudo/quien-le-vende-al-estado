select proveedor_id, ruc
from {{ ref('dim_proveedor') }}
where ruc is not null and ruc !~ '^(10|15|17|20)[0-9]{9}$'
