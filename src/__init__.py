"""Código del proyecto. Se importa como paquete: `from src import data`."""
import os

# Un hilo de cálculo por proceso: los scripts ya reparten el trabajo entre varios procesos
# y, si cada uno abre además sus propios hilos, se estorban.
for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
