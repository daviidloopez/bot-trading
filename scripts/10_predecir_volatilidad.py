"""Ronda 2: comparación de predictores de volatilidad con datos reales (protocolo_ronda2.md).

    python scripts/10_predecir_volatilidad.py
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import predictores as pr, validacion as val  # noqa: E402

REF = "EMA 0,94"


def estudiar(args):
    activo, h = args
    d, fechas, primero = pr.cargar_datos(activo)
    H, params, cuantiles = pr.predecir_por_anios(d, primero, h)
    y = pr.objetivo(d.r2, h)
    f = (d.anios >= primero) & ~np.isnan(y)
    y, r, anios = y[f], d.r[f], d.anios[f]
    H = {k: x[f] for k, x in H.items()}
    Q = {k: pr.qlike(y, x) for k, x in H.items()}
    partes = np.array_split(np.arange(len(y)), 4)
    filas, riesgo = [], []
    for k, x in H.items():
        t, p = val.diebold_mariano(Q[REF], Q[k], None if h == 1 else 2 * h)
        filas.append({"activo": activo, "horizonte": h, "modelo": k, "qlike": Q[k].mean(), "mejora": Q[REF].mean() - Q[k].mean(),
                      "t": t, "p": p, "subperiodos": sum(Q[k][i].mean() < Q[REF][i].mean() for i in partes),
                      "sesgo": x.mean() / y.mean(), "dias": len(y)})
        if h > 1:
            continue
        z = r / np.sqrt(x)
        rms = np.sqrt([np.mean(z[i:i + 21] ** 2) for i in range(0, len(z) - 20, 21)])
        fila = {"activo": activo, "modelo": k, "curtosis_z": float(pd.Series(z).kurt() + 3), "irregularidad": rms.std() / rms.mean()}
        for j, (nivel, normal) in enumerate(((0.01, -2.3263), (0.05, -1.6449))):
            reales = np.array([cuantiles[k][a][j] for a in anios]) if k in cuantiles else None
            for nombre, c in (("normal", normal), ("real", reales)):
                if c is None:
                    continue
                fallo = r < c * np.sqrt(x)
                fila |= {f"fallos_{nombre}_{nivel}": fallo.mean(), f"p_kupiec_{nombre}_{nivel}": val.kupiec(int(fallo.sum()), len(r), nivel),
                         f"p_rachas_{nombre}_{nivel}": val.christoffersen(fallo)}
        riesgo.append(fila)
    par = {k: {a: (list(map(float, np.atleast_1d(v)))) for a, v in params[k].items()} for k in params
           if k in ("EMA ajustada", "GARCH(1,1)", "GJR-GARCH", "HAR", "HAR intradía")}
    if h == 1:
        series = pd.DataFrame({"r": r, **H}, index=fechas[f])
        series.to_parquet(RAIZ / "data" / "processed" / f"prediccion_{activo}.parquet")
    return filas, riesgo, {activo: par} if h == 1 else {}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    pr.cargar_datos("BTCEUR")            # por si hay que descargar las velas horarias
    with ProcessPoolExecutor(4) as g:
        res = list(g.map(estudiar, [(a, h) for a in ("NDX", "EURUSD", "BTCEUR") for h in (1, 21)]))
    t = pd.DataFrame([x for r in res for x in r[0]])
    riesgo = pd.DataFrame([x for r in res for x in r[1]])
    # Holm sobre TODAS las comparaciones del plazo principal (1 día)
    f = (t.horizonte == 1) & (t.modelo != REF)
    t.loc[f, "p_holm"] = val.holm(t.p[f])
    t["V1"], t["V2"] = (t.p_holm < 0.05) & (t.mejora > 0), t.subperiodos >= 3
    t.round(6).to_csv(RAIZ / "informes" / "volatilidad.csv", index=False)
    riesgo.round(5).to_csv(RAIZ / "informes" / "riesgo.csv", index=False)
    (RAIZ / "informes" / "volatilidad_parametros.json").write_text(json.dumps({k: v for r in res for k, v in r[2].items()}, ensure_ascii=False), encoding="utf-8")
    for (h, a), g in t.groupby(["horizonte", "activo"], sort=False):
        print(f"\n### {a}, {h} día(s), {g.dias.iloc[0]} velas")
        cols = ["modelo", "mejora", "t", "p"] + (["p_holm"] if h == 1 else []) + ["subperiodos", "sesgo"]
        print(g.sort_values("mejora", ascending=False)[cols].round(4).to_string(index=False))
    print("\n### Riesgo: % de fallos del VaR (p de Kupiec / p de rachas)")
    for a, g in riesgo.groupby("activo", sort=False):
        print(a)
        print(pd.DataFrame({"modelo": g.modelo, "curt": g.curtosis_z.round(1), "irreg": g.irregularidad.round(3), **{
            f"{n[:4]} {int(q * 100)}%": [f"{x:.2%} ({k:.2f}/{c:.2f})" for x, k, c in zip(g[f"fallos_{n}_{q}"], g[f"p_kupiec_{n}_{q}"], g[f"p_rachas_{n}_{q}"])]
            for n in ("normal", "real") for q in (0.01, 0.05)}}).to_string(index=False))
