"""Ronda 4: Kronos genera 30 futuros de 24 h para cada día de 2024 (protocolo_kronos.md).

    .venv-kronos\\Scripts\\python.exe scripts/15_kronos_generar.py K N     (parte K de N, para repartir el trabajo)

Guarda por día la varianza y el retorno de cada futuro. No calcula ninguna puntuación.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src.ml import kronos_rapido as kr  # noqa: E402

if __name__ == "__main__":
    k, n = int(sys.argv[1]), int(sys.argv[2])
    torch.set_num_threads(1)
    v = pd.read_parquet(RAIZ / "data" / "raw" / "BTC_1H.parquet")
    v = v[v.index < pd.Timestamp("2025-01-01", tz="UTC")]
    assert (v.index.to_series().diff().dropna() == pd.Timedelta(hours=1)).all()
    v["amount"] = v.volume * v[["open", "high", "low", "close"]].mean(axis=1)      # como el código oficial
    X, sellos = v.to_numpy(np.float32), kr.calc_time_stamps(v.index.to_series()).to_numpy(np.float32)
    tok, mod = kr.cargar()
    filas = []
    for dia in pd.date_range("2024-01-01", "2024-12-31", tz="UTC")[k::n]:
        i = v.index.get_loc(dia)                          # primera vela del día a predecir: NO se usa
        torch.manual_seed(int(dia.strftime("%Y%m%d")))
        y = kr.generar(tok, mod, X[i - 488:i], sellos[i - 488:i], sellos[i:i + 24], 30)
        c = np.maximum(y[:, :, 3], 1.0)
        rv = (100 * np.diff(np.log(c), axis=1)) ** 2
        filas += [{"dia": dia, "futuro": j, "var": rv[j].sum() * 24 / 23, "ret": 100 * np.log(c[j, -1] / X[i - 1, 3])} for j in range(30)]
    pd.DataFrame(filas).to_parquet(RAIZ / "data" / "processed" / f"kronos_{k}_{n}.parquet")
