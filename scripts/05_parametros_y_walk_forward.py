"""Rejillas de parámetros, probabilidad de sobreajuste y walk-forward.

    python scripts/05_parametros_y_walk_forward.py
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import metrics, validacion as val  # noqa: E402
from src.backtest_vec import backtest, cargar_mercado, comprar_y_mantener  # noqa: E402
from src.strategies.cruce_medias import cruce_medias  # noqa: E402
from src.strategies.donchian import donchian  # noqa: E402
from src.strategies.momentum import momentum  # noqa: E402
from src.strategies.reversion import rsi_clasico  # noqa: E402

REJILLA = (
    [("Cruce de medias", (r, l)) for r in (5, 10, 20, 30, 50) for l in (75, 100, 150, 200, 250, 300)]
    + [("Momentum", (n,)) for n in (10, 20, 30, 45, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330)]
    + [("Donchian", (e, s)) for e in (10, 20, 40, 60, 80, 100) for s in (5, 10, 20)]
    + [("RSI", (n, b)) for n in (2, 5, 9, 14, 21, 28) for b in (20, 25, 30)])
assert len(REJILLA) == 80


def senal(c, familia, p):
    if familia == "Cruce de medias":
        return cruce_medias(c, *p)
    if familia == "Momentum":
        return momentum(c, p)
    if familia == "Donchian":
        return donchian(c, *p)
    return rsi_clasico(c, p[0], p[1], 100 - p[1])


def estudiar(args):
    activo, solo_largos = args
    m = cargar_mercado(activo)
    d, da = m.cierre.index[331], m.dias_anio
    pos = [senal(m.cierre, f, p) for f, p in REJILLA]
    if solo_largos:
        pos = [p.clip(lower=0) for p in pos]
    res = [backtest(m, p, desde=d) for p in pos]
    R = np.column_stack([r.neto for r in res])
    base = backtest(m, comprar_y_mantener(m), desde=d).neto
    anios = base.index.year.to_numpy()
    dentro, eleccion = val.walk_forward(R, anios)
    f = np.where(dentro)[0]
    # Posición realmente mantenida al ir cambiando de configuración: se recalculan sus costes
    P = np.column_stack([p.to_numpy() for p in pos])[-len(R):]
    cosida = pd.Series(0.0, index=m.cierre.index)
    cosida.iloc[len(cosida) - len(R) + f] = P[f, eleccion[f]]
    wf = backtest(m, cosida, desde=base.index[f[0]]).neto
    fam = np.array([x for x, _ in REJILLA])
    sharpes = [metrics.sharpe(R[:, k], da) for k in range(80)]
    k = int(np.argmax(sharpes))
    base_wf = base.iloc[f[0]:]
    return {
        "activo": f"{activo} [{'SL' if solo_largos else 'LC'}]", "byh_todo": metrics.sharpe(base, da),
        "mejor_config": f"{REJILLA[k][0]} {REJILLA[k][1]}", "sharpe_mejor": sharpes[k], "sharpe_mediana": float(np.median(sharpes)),
        "pbo": val.pbo(R)[0], "pbo_familias": {x: val.pbo(R[:, fam == x])[0] for x in dict.fromkeys(fam)},
        "wf_desde": str(base_wf.index[0].date()), "sharpe_wf": metrics.sharpe(wf, da), "byh_wf": metrics.sharpe(base_wf, da),
        "sharpes": sharpes, "cambios_config": int((np.diff(eleccion[f]) != 0).sum()),
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    casos = [("EURUSD", False), ("BTCEUR", False), ("BTCEUR", True), ("NDX", True)]
    with ProcessPoolExecutor(4) as g:
        t = list(g.map(estudiar, casos))
    (RAIZ / "informes" / "parametros.json").write_text(
        json.dumps({"rejilla": REJILLA, "resultados": t}, ensure_ascii=False), encoding="utf-8")
    print(pd.DataFrame(t).drop(columns=["sharpes", "pbo_familias"]).round(2).T.to_string())
    print(pd.DataFrame({x["activo"]: x["pbo_familias"] for x in t}).round(2).to_string())
