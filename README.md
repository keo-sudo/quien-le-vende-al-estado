# ¿Quién le vende al Estado?

[![CI](https://github.com/keo-sudo/quien-le-vende-al-estado/actions/workflows/ci.yml/badge.svg)](https://github.com/keo-sudo/quien-le-vende-al-estado/actions/workflows/ci.yml)
[![Dashboard](https://img.shields.io/badge/dashboard-en%20vivo-38BDF8)](https://quien-le-vende-al-estado.streamlit.app)

Observatorio de las compras públicas del Perú: quién le vende al Estado, cuánto recibe y qué adjudicaciones conviene revisar. Usa los datos abiertos del SEACE desde enero de 2025.

**[Ver el dashboard en vivo](https://quien-le-vende-al-estado.streamlit.app)**

![Resumen del dashboard](docs/img/resumen.png)

> Las alertas son señales para revisar, no acusaciones.

## El problema

El Estado publica sus contrataciones como datos abiertos, pero en archivos JSON mensuales, anidados y difíciles de consultar. Este proyecto los convierte en tablas limpias, mide el riesgo de cada adjudicación y muestra el resultado en un dashboard y una API.

## Hallazgos

Cifras de adjudicaciones entre el 02/01/2025 y el 21/12/2026.

| Indicador | Valor |
|---|---|
| Monto adjudicado | S/ 150,033 millones |
| Adjudicaciones | 123,832 |
| Proveedores | 60,675 |
| Entidades compradoras | 2,913 |

1. **Las obras son pocas, pero se llevan más de la mitad del dinero.** Son el 13% de las adjudicaciones y el 54% del monto.
2. **El gasto está concentrado.** Entre los proveedores con RUC propio, el 1% que más recibe (unos 300) suma el 45% del monto de ese grupo.
3. **La mayor parte va a consorcios.** Los consorcios y otros proveedores sin RUC propio en los datos reúnen el 62% del monto.
4. **El postor único depende del tipo de proceso.** Aparece en el 13% de las adjudicaciones: 81% en Contratación Directa, donde es lo esperable, y solo 0.4% en Licitación Pública.
5. **El 3.2% de las adjudicaciones queda en riesgo alto y suma el 32% del monto.** Una de las reglas busca montos altos, así que parte de esa diferencia viene del propio método.

## Arquitectura

```mermaid
flowchart LR
    A[Datos abiertos OCDS<br/>OECE / SEACE] --> B[ETL en Python]
    B --> C[(PostgreSQL<br/>JSONB)]
    C --> D[dbt<br/>staging y marts]
    D --> E[Reglas +<br/>Isolation Forest]
    E --> F[API FastAPI]
    E --> G[Dashboard Streamlit]
    E --> H[Parquet] --> I[Dashboard publicado]
```

| Carpeta | Qué contiene |
|---|---|
| `etl/` | Descarga mensual, carga a PostgreSQL y exportación a Parquet |
| `dbt/` | Modelos staging y marts, con 12 pruebas de calidad de datos |
| `ml/` | Isolation Forest que puntúa qué tan inusual es cada adjudicación |
| `api/` | API en FastAPI |
| `dashboard/` | Dashboard en Streamlit |
| `tests/` | 10 pruebas con pytest |
| `publicado/` | Tablas finales en Parquet que usa la versión web |

GitHub Actions ejecuta el lint, las pruebas y los modelos de dbt en cada push.

## Cómo se calcula el riesgo

Cada adjudicación recibe un puntaje de 0 a 100: 60% viene de reglas y 40% de machine learning. Es **alto** desde 60 y **medio** desde 35.

| Regla | Puntos | Cuándo se activa |
|---|---|---|
| Único postor | 30 | Se presentó un solo postor |
| Proveedor nuevo con monto alto | 30 | Es su primera adjudicación en los datos y está en el 5% de montos más altos |
| Posible fraccionamiento | 25 | Tres o más adjudicaciones de la misma entidad al mismo proveedor en una ventana de 30 días antes y después |
| Monto casi igual al estimado | 15 | Entre el 99.5% y el 100% del valor estimado |

El modelo compara monto, relación con el valor estimado, postores, procesos ganados, concentración del gasto, tiempos, categoría y tipo de proveedor.

## Cómo ejecutarlo

Necesitas Docker y Python 3.11. Comandos para PowerShell:

```powershell
git clone https://github.com/keo-sudo/quien-le-vende-al-estado.git
cd quien-le-vende-al-estado
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Solo el dashboard**, con los datos ya incluidos en el repositorio:

```powershell
$env:FUENTE = "parquet"
streamlit run dashboard/app.py
```

**El proyecto completo**, desde la descarga (unos 300 MB):

```powershell
docker compose up -d db
python etl/descargar.py
python etl/cargar.py
cd dbt
dbt seed
dbt run --exclude riesgo_adjudicaciones
cd ..
python ml/entrenar.py
cd dbt
dbt run --select riesgo_adjudicaciones
dbt test
cd ..
docker compose up -d --build
```

- Dashboard: http://localhost:8501
- Documentación de la API: http://localhost:8000/docs

## API

| Ruta | Qué devuelve |
|---|---|
| `GET /salud` | Estado del servicio |
| `GET /ranking/proveedores` | Proveedores con mayor monto, con filtro por año |
| `GET /proveedores/buscar?q=` | Búsqueda por nombre o RUC |
| `GET /proveedores/{proveedor}` | Detalle, principales entidades y alertas |
| `GET /alertas` | Adjudicaciones por nivel de riesgo |

## Limitaciones

- **Monedas:** el 2% de las adjudicaciones está en dólares, euros u otra moneda. Se convierten a soles con un solo tipo de cambio, el de la SBS al 22/12/2026 (el real brasileño se calculó aparte), y no con el de cada fecha. Los valores están en `dbt/seeds/tipo_cambio.csv`.
- **Consorcios:** cada consorcio tiene su propio código y los datos usados no lo vinculan con las empresas que lo integran. Por eso casi siempre parece un proveedor nuevo, y el 74% de los casos de riesgo alto son consorcios u otros sin RUC propio.
- **Proveedor nuevo:** significa nuevo desde enero de 2025. Pudo venderle al Estado antes.
- **Sin casos confirmados:** no hay una lista de irregularidades comprobadas para medir la precisión del puntaje. Sirve para priorizar qué revisar.
- **Montos adjudicados:** no equivalen a lo que finalmente se pagó.

## Fuente

[Portal de Contrataciones Abiertas del OECE](https://contratacionesabiertas.oece.gob.pe/descargas) (SEACE, estándar OCDS), con licencia CC BY 4.0.

## Autor

**Renzo Zavala Trejo** · [GitHub](https://github.com/keo-sudo)
