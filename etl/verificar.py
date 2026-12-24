"""Compara las adjudicaciones exportadas con las ya publicadas en git; falla si faltan datos."""
import io
import subprocess
import sys

import pyarrow.parquet as pq

RUTA = "publicado/fct_adjudicaciones.parquet"

anterior = subprocess.run(["git", "show", f"HEAD:{RUTA}"], capture_output=True, check=True).stdout
antes = pq.read_metadata(io.BytesIO(anterior)).num_rows
ahora = pq.read_metadata(RUTA).num_rows
print(f"Adjudicaciones: antes {antes:,}, ahora {ahora:,}")
if ahora < antes * 0.98:
    sys.exit("Hay menos datos que antes: no se publica nada")
