"""Diagnóstico posterior (no estaba en el protocolo): ¿por qué falla Kronos en volatilidad?

    .venv-kronos\\Scripts\\python.exe scripts/18_kronos_diagnostico.py

Pasa velas REALES por el tokenizador y las reconstruye, sin predecir nada: mide cuánto ruido añade
la cuantificación a los movimientos de una hora.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src.ml import kronos_rapido as kr  # noqa: E402

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    v = pd.read_parquet(RAIZ / "data" / "raw" / "BTC_1H.parquet")
    v = v[v.index < pd.Timestamp("2025-01-01", tz="UTC")]
    v["amount"] = v.volume * v[["open", "high", "low", "close"]].mean(axis=1)
    X = v.to_numpy(np.float32)
    tok, _ = kr.cargar()
    filas = []
    dias = pd.date_range("2024-07-01", "2024-12-31", tz="UTC")
    with torch.inference_mode():
        for dia in dias:
            i = v.index.get_loc(dia)
            x = X[i - 488:i]
            m, s = x.mean(0), x.std(0)
            z = torch.from_numpy(np.clip((x - m) / (s + 1e-5), -5, 5))[None]
            y = tok.decode(tok.encode(z, half=True), half=True)[0].numpy() * (s + 1e-5) + m
            real, rec = (100 * np.diff(np.log(q[:, 3])) for q in (x, y))
            filas.append({"dia": dia, "var_real": (real ** 2).mean() * 24, "var_reconstruida": (rec ** 2).mean() * 24, "ruido": ((rec - real) ** 2).mean() * 24,
                          "real_24h": (real[-24:] ** 2).sum(), "reconstruida_24h": (rec[-24:] ** 2).sum(),
                          "dispersion_precio": 100 * s[3] / m[3], "error_precio": 100 * np.abs(y[:, 3] / x[:, 3] - 1).mean()})
    d = pd.DataFrame(filas).set_index("dia")
    k = pd.concat([pd.read_parquet(p) for p in sorted((RAIZ / "data" / "processed").glob("kronos_*_4.parquet"))]).groupby("dia")["var"]
    d["kronos"], d["kronos_mediana"] = k.mean(), k.median()
    cor = lambda a, b: float(np.corrcoef(np.log(d[a]), np.log(d[b]))[0, 1])
    sal = {"varianza_real": d.var_real.mean(), "varianza_reconstruida": d.var_reconstruida.mean(), "ruido_sobre_real": float((d.ruido / d.var_real).mean()),
           "error_medio_precio_pct": d.error_precio.mean(), "corr_24h_real_vs_reconstruida": cor("real_24h", "reconstruida_24h"),
           "corr_kronos_vs_dispersion_del_precio": cor("kronos", "dispersion_precio"), "corr_kronos_vs_volatilidad_ventana": cor("kronos", "var_real"),
           "corr_kronos_vs_ultimas_24h": cor("kronos", "real_24h"), "corr_ruido_vs_dispersion": cor("ruido", "dispersion_precio")}
    print(json.dumps({a: round(float(b), 3) for a, b in sal.items()}, indent=1))
    d.to_parquet(RAIZ / "data" / "processed" / "kronos_diagnostico.parquet")
    (RAIZ / "informes" / "kronos_diagnostico.json").write_text(json.dumps(sal, indent=1, default=float), encoding="utf-8")
