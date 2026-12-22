import json

import psycopg
from psycopg.types.json import Jsonb

from etl.cargar import DSN, SQL_TABLA, SQL_UPSERT

with open("tests/fixtures/proceso_ejemplo.json", encoding="utf-8") as f:
    rec = json.load(f)

with psycopg.connect(DSN) as conn:
    conn.execute(SQL_TABLA)
    conn.execute(SQL_UPSERT, (rec["ocid"], "2025-12", Jsonb(rec)))
    conn.execute("create schema if not exists ml")
    conn.execute("create table if not exists ml.puntajes (id text primary key, puntaje_ml numeric)")
print("Muestra cargada")