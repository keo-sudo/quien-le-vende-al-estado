select id, monto_adjudicado
from {{ ref('fct_adjudicaciones') }}
where monto_adjudicado < 0
