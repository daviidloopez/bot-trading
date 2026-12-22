"""¿El generador rápido da lo mismo que el código oficial? Se ejecuta aparte (necesita .venv-kronos):

    .venv-kronos\\Scripts\\python.exe tests/kronos_igual_que_oficial.py
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.ml import kronos_rapido as kr  # noqa: E402
from model.kronos import auto_regressive_inference  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
tok, mod = kr.cargar()
rng = np.random.default_rng(0)
t = pd.Series(pd.date_range("2023-03-01", periods=512, freq="h"))
c = 25000 * np.exp(np.cumsum(rng.normal(0, 0.005, 512)))
x = np.column_stack([c * (1 + rng.normal(0, 0.001, 512)), c * 1.004, c * 0.996, c, rng.gamma(2, 20, 512)])
x = np.column_stack([x, x[:, 4] * x[:, :4].mean(1)]).astype(np.float32)
sello = kr.calc_time_stamps(t).to_numpy(np.float32)
for L, n in ((488, 4), (300, 2)):
    ctx, sx, sy = x[:L], sello[:L], sello[L:L + 24]
    torch.manual_seed(1)
    a = time.perf_counter()
    rapido = kr.generar(tok, mod, ctx, sx, sy, n)
    b = time.perf_counter()
    m, s = ctx.mean(0), ctx.std(0)
    z = torch.from_numpy(np.clip((ctx - m) / (s + 1e-5), -5, 5))[None]
    torch.manual_seed(1)
    oficial = auto_regressive_inference(tok, mod, z, torch.from_numpy(sx)[None], torch.from_numpy(sy)[None], 512, 24, 5, 0.9, 0, 0.9, n)[0, -24:] * (s + 1e-5) + m
    d = time.perf_counter()
    error = np.abs(rapido.mean(0) / oficial - 1)[:, :4].max()
    print(f"contexto {L}, {n} futuros: diferencia máxima {error:.1e} | rápido {b - a:.1f} s, oficial {d - b:.1f} s")
    assert error < 1e-3
torch.manual_seed(2)
a = time.perf_counter()
kr.generar(tok, mod, x[:488], sello[:488], sello[488:], 30)
print(f"30 futuros: {time.perf_counter() - a:.1f} s con {torch.get_num_threads()} hilos")
