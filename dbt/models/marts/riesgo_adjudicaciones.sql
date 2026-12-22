select
    r.*,
    coalesce(m.puntaje_ml, 0) as puntaje_ml,
    round(0.6 * r.puntaje_reglas + 0.4 * coalesce(m.puntaje_ml, 0), 1) as riesgo,
    case
        when 0.6 * r.puntaje_reglas + 0.4 * coalesce(m.puntaje_ml, 0) >= 60 then 'alto'
        when 0.6 * r.puntaje_reglas + 0.4 * coalesce(m.puntaje_ml, 0) >= 35 then 'medio'
        else 'bajo'
    end as nivel_riesgo
from {{ ref('alertas_reglas') }} r
left join {{ source('ml', 'puntajes') }} m using (id)