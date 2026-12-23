"""Ronda 8: entrena las redes. Se ejecuta con el entorno que tiene torch, después de `scripts/28_redes.py preparar`.

    .venv-kronos\\Scripts\\python scripts/29_entrenar_redes.py calibrar
    .venv-kronos\\Scripts\\python scripts/29_entrenar_redes.py
"""
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src.ml import redes  # noqa: E402

DATOS, TIPOS = RAIZ / "data" / "processed", {"Densa": redes.Densa, "Memoria": redes.Memoria}
_cache = {}


def tarea(args):
    nombre, tipo, anio, semilla = args
    if not _cache:
        with np.load(DATOS / "ronda8.npz") as z:
            _cache.update({k: z[k] for k in z.files})
    filas, p, base = redes.predecir_bloque(_cache, _cache[nombre], anio, TIPOS[tipo], semilla)
    return nombre, tipo, pd.DataFrame({"fila": filas, "p": p, "base": base})


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    calibrar = "calibrar" in sys.argv
    with np.load(DATOS / "ronda8.npz") as z:
        nombres = [k for k in z.files if k.startswith("inv_" if calibrar else "real_")]
    # Las redes con memoria tardan más: van primero para repartir mejor el trabajo
    tareas = [(n, t, a, s) for t in ("Memoria", "Densa") for n in nombres for a in range(2008, 2025, 2) for s in range(1 if calibrar else 3)]
    inicio = time.time()
    with ProcessPoolExecutor(min(7, os.cpu_count() - 1)) as g:
        todo = list(g.map(tarea, tareas))
    for n in nombres:
        partes = {t: pd.concat([d for nn, tt, d in todo if (nn, tt) == (n, t)]).groupby("fila").mean() for t in TIPOS}
        pd.DataFrame({"Densa": partes["Densa"].p, "Memoria": partes["Memoria"].p, "base": partes["Densa"].base}).to_parquet(DATOS / f"ronda8_{n}.parquet")
    print(len(tareas), "entrenamientos en", round(time.time() - inicio), "s")
