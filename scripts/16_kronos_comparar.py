"""Ronda 4: Kronos frente al HAR (protocolo_kronos.md).

    python scripts/16_kronos_comparar.py      (entorno normal, después del script 15)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import predictores as pr, validacion as val  # noqa: E402
from src.data import cargar_horarias  # noqa: E402

CORTE = pd.Timestamp("2024-07-01", tz="UTC")


def preparar() -> tuple[pd.DataFrame, pd.Series]:
    c = cargar_horarias().close
    r = 100 * np.log(c).diff()
    rv = (r ** 2).groupby(r.index.normalize()).sum()
    rv = rv[rv.index >= "2016-04-18"]
    ret = 100 * np.log(c.groupby(c.index.normalize()).last()).diff().reindex(rv.index)
    # Los filtros trabajan sobre la varianza horaria sumada, que es lo que se puntúa
    d = pr.Datos(np.sqrt(rv.to_numpy()), rv.index.year.to_numpy(), (1, 7, 30))
    n = int((rv.index < CORTE).sum())
    H = pd.DataFrame({"HAR": pr.HAR().predecir(d, pr.HAR().ajustar(d, n, 1), 1), "EMA 0,94": pr.EMA(0.94).predecir(d, 0.94, 1)}, index=rv.index)
    H["Últimas 24 h"] = rv.shift(1)
    h488 = (r ** 2).rolling(488).mean() * 24
    h488 = h488[h488.index.hour == 23]                      # valor al terminar cada día...
    h488.index = h488.index.normalize() + pd.Timedelta(days=1)   # ...que sirve para el siguiente
    H["Media de 488 h"] = h488.reindex(rv.index)
    k = pd.concat([pd.read_parquet(p) for p in sorted((RAIZ / "data" / "processed").glob("kronos_*_4.parquet"))])
    assert len(k) == 366 * 30 and not k.duplicated(["dia", "futuro"]).any()
    g = k.groupby("dia")
    H = H[H.index >= "2024-01-01"].copy()
    H["Kronos ×1"] = k[k.futuro == 0].set_index("dia")["var"]
    H["Kronos ×30"] = g["var"].mean()
    y = rv.reindex(H.index)
    factor = (y.cumsum() / H["Kronos ×30"].cumsum()).shift(1)            # solo días ya terminados
    H["Kronos ×30 calibrado"] = H["Kronos ×30"] * factor
    H["_ret_kronos"], H["_ret"], H["_factor"] = g["ret"].mean(), ret.reindex(H.index), factor
    return H, y


def tabla(H, y):
    filas = []
    for m in [c for c in H if not c.startswith("_")]:
        q, ref = pr.qlike(y, H[m]), pr.qlike(y, H["HAR"])
        t, p = val.diebold_mariano(ref, q)
        filas.append({"modelo": m, "qlike": q.mean(), "mejora_sobre_HAR": (ref - q).mean(), "t": t, "p": p, "pred/real": H[m].mean() / y.mean(),
                      "MAE_vol": np.abs(np.sqrt(H[m]) - np.sqrt(y)).mean(), "R2_var": 1 - ((y - H[m]) ** 2).sum() / ((y - y.mean()) ** 2).sum(),
                      "correlacion_log": np.corrcoef(np.log(H[m]), np.log(y))[0, 1]})
    return pd.DataFrame(filas).sort_values("qlike")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    H, y = preparar()
    f = H.index >= CORTE
    t = tabla(H[f], y[f])
    principales = ["Kronos ×30", "Kronos ×30 calibrado"]
    x = t.set_index("modelo").loc[principales]
    holm = dict(zip(principales, val.holm(x.p)))
    print(f"### Julio-diciembre de 2024 ({f.sum()} días). Es lo que cuenta\n{t.round(3).to_string(index=False)}")
    for m in principales:
        v = "Kronos es mejor" if holm[m] < 0.05 and x.mejora_sobre_HAR[m] > 0 else "Kronos es peor" if holm[m] < 0.05 else "empate no resuelto"
        print(f"  {m}: p corregido = {holm[m]:.4f} -> {v}")
    antes = H.index[(~f) & (H.index >= "2024-02-01")]
    ta = tabla(H.loc[antes], y[antes])
    print(f"\n### Febrero-junio de 2024 ({len(antes)} días). Kronos pudo ver estos datos\n{ta.round(3).to_string(index=False)}")
    s = H[f]
    acierto = float((np.sign(s._ret_kronos) == np.sign(s._ret)).mean())
    print(f"\nDirección: acierta {acierto:.1%} de {f.sum()} días (días que subió: {(s._ret > 0).mean():.1%}; Kronos dice 'sube' {(s._ret_kronos > 0).mean():.1%}) | "
          f"correlación de rangos {spearmanr(s._ret_kronos, s._ret).statistic:+.3f} (p = {spearmanr(s._ret_kronos, s._ret).pvalue:.2f})")
    print("Factor de calibración:", H._factor[f].iloc[[0, -1]].round(2).tolist())
    H.assign(real=y).to_parquet(RAIZ / "data" / "processed" / "kronos_comparacion.parquet")
    (RAIZ / "informes" / "kronos.json").write_text(json.dumps({
        "julio_diciembre": t.round(5).to_dict("records"), "febrero_junio": ta.round(5).to_dict("records"), "p_holm": holm,
        "acierto_direccion": acierto, "dias_que_subio": float((s._ret > 0).mean())}, ensure_ascii=False, indent=1), encoding="utf-8")
