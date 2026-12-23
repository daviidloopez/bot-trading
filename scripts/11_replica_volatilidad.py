"""Ronda 2, adenda: ¿los predictores que ganan en el Nasdaq ganan también en otras bolsas?

    python scripts/11_replica_volatilidad.py     (después de los scripts 04 y 10)
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import predictores as pr, validacion as val  # noqa: E402
from src.data import cargar  # noqa: E402

REF, GANADORES = "EMA 0,94", ["HAR intradía", "LightGBM", "Combinación", "GJR-GARCH"]


def replicar(nombre):
    c = cargar(nombre)
    c = c[c.index >= "1985-01-01"]
    con_rango = (c.high > c.low).groupby(c.index.year).mean()
    primer = int(con_rango[con_rango >= 0.99].index[0])
    c = c[c.index.year >= primer]
    r = (100 * np.log(c.close).diff()).dropna()
    fina = ((100 * np.log(c.high / c.low)) ** 2 / (4 * np.log(2))).reindex(r.index)
    d = pr.Datos(r.to_numpy(), r.index.year.to_numpy(), (1, 5, 22), fina.to_numpy())
    lista = {k: m for k, m in pr.modelos(d).items() if k in (REF, "EMA ajustada", "GJR-GARCH", "HAR intradía", "LightGBM")}
    H, _, _ = pr.predecir_por_anios(d, primer + 4, 1, lista)
    f = d.anios >= primer + 4
    q = {k: pr.qlike(d.r2[f], x[f]) for k, x in H.items()}
    filas = []
    for k in GANADORES:
        t, p = val.diebold_mariano(q[REF], q[k])
        filas.append({"mercado": nombre, "desde": primer + 4, "dias": int(f.sum()), "modelo": k, "mejora": (q[REF] - q[k]).mean(), "t": t, "p": p})
    return filas


def diagnosticos():
    s = pd.read_parquet(RAIZ / "data" / "processed" / "prediccion_NDX.parquet")
    q = {k: pr.qlike(s.r ** 2, s[k]) for k in s.columns if k != "r"}
    for a, b in (("HAR intradía", "LightGBM"), ("HAR intradía", "GJR-GARCH"), ("HAR intradía", "Combinación")):
        t, p = val.diebold_mariano(q[a], q[b])
        print(f"Nasdaq, {b} frente a {a}: mejora {(q[a] - q[b]).mean():+.4f}, t = {t:.2f}, p = {p:.3f}")
    dec = s.index.year // 10 * 10
    print("\nNasdaq, varianza predicha / real por décadas (1 = sin sesgo)")
    print(pd.DataFrame({k: s[k].groupby(dec).mean() / (s.r ** 2).groupby(dec).mean() for k in (REF, "GJR-GARCH", "HAR intradía")}).round(2).T.to_string())
    c = cargar("NDX")
    noche = (np.log(c.open / c.close.shift()) ** 2).groupby(c.index.year // 10 * 10).mean()
    total = (np.log(c.close).diff() ** 2).groupby(c.index.year // 10 * 10).mean()
    # Ojo: en Yahoo, la apertura del Nasdaq repite el cierre anterior hasta 2001. Las décadas de 1980 y 1990 no valen
    print("Parte de la varianza que ocurre entre el cierre y la apertura:", (noche / total).round(2).to_dict())
    s = pd.read_parquet(RAIZ / "data" / "processed" / "prediccion_BTCEUR.parquet")
    f = ~((s.index >= "2020-03-01") & (s.index < "2020-04-01"))
    print("\nBTC sin marzo de 2020:")
    for k in ("HAR intradía", "Combinación", "GJR-GARCH", "Constante"):
        d = pr.qlike(s.r ** 2, s[REF]) - pr.qlike(s.r ** 2, s[k])
        t, p = val.diebold_mariano(d[f], 0 * d[f])
        print(f"  {k:13s} mejora {d[f].mean():+.4f} (con marzo {d.mean():+.4f}), t = {t:.2f}, p = {p:.3f}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(4) as g:
        t = pd.DataFrame([x for r in g.map(replicar, ["SP500", "RUSSELL2000", "DAX", "FTSE100", "NIKKEI", "HANGSENG"]) for x in r])
    t["p_holm"] = val.holm(t.p)
    t["ok"] = (t.p_holm < 0.05) & (t.mejora > 0)
    t.round(6).to_csv(RAIZ / "informes" / "volatilidad_replica.csv", index=False)
    print(t.drop_duplicates("mercado")[["mercado", "desde", "dias"]].to_string(index=False))
    print("\nMejora de QLIKE (p corregido)")
    t["txt"] = [f"{m:+.3f} ({p:.3f})" for m, p in zip(t.mejora, t.p_holm)]
    print(t.pivot(index="mercado", columns="modelo", values="txt").to_string())
    print("\nMercados superados:", t.groupby("modelo").ok.sum().to_dict(), "(hacen falta 4)\n")
    diagnosticos()
