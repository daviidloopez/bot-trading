"""Ronda 6: la cartera completa frente a comprar y no tocar nada.

    python scripts/24_cartera_completa.py

Reglas y criterios en experimentos/protocolo_ronda6.md, escritos antes que este archivo.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import validacion as val  # noqa: E402
from src.backtest_vec import cargar_mercado  # noqa: E402
from src.engine import AnalistaDeTabla, cargar_velas, medidor_simple  # noqa: E402
from src.engine.cartera import JefeDeCartera, simular_cartera  # noqa: E402
from src.strategies.cruce_medias import cruce_medias  # noqa: E402
from src.strategies.media_larga import media_larga  # noqa: E402

NOMBRES = ["NDX", "EURUSD", "BTCEUR"]
DESDE, ENTRA_BTC = "2001-01-02", pd.Timestamp("2015-10-01", tz="UTC")
P, R, Q = "P. Cartera completa", "R. Comprar y mantener", "Q. Mismo dinero"
CASOS = {P: {}, R: {"senal": "siempre"}, Q: {"por_riesgo": False},
         P + ", costes dobles": {"coste": 2}, R + ", costes dobles": {"senal": "siempre", "coste": 2}, Q + ", costes dobles": {"por_riesgo": False, "coste": 2},
         "P, sin máximo": {"tope": 1.0}, "P, banda 0 %": {"banda": 0.0}, "P, banda 50 %": {"banda": 0.5},
         "P, Bitcoin también en corto": {"corto_btc": True}, "P, media de 200": {"senal": "media"}}


def senal(n: str, cierre: pd.Series, cual: str, corto_btc: bool) -> pd.Series:
    if cual == "siempre":
        return pd.Series(1.0, index=cierre.index)
    pos = media_larga(cierre, 200) if cual == "media" else cruce_medias(cierre, 50, 200)
    return pos if n == "EURUSD" or (corto_btc and n == "BTCEUR") else pos.clip(lower=0)


def correr(caso: str):
    op = {"senal": "cruce", "coste": 1, "corto_btc": False} | CASOS[caso]
    entrada = {}
    for n in NOMBRES:
        m = cargar_mercado(n)
        velas = cargar_velas(m)
        m = replace(m, coste=m.coste * op["coste"], recargo=m.recargo * op["coste"])
        entrada[n] = (m, AnalistaDeTabla(senal(n, m.cierre, op["senal"], op["corto_btc"])), velas)
    jefe = JefeDeCartera(**{k: op[k] for k in ("banda", "tope", "por_riesgo") if k in op})
    r = simular_cartera(entrada, jefe, desde=DESDE, entrada={"BTCEUR": ENTRA_BTC})
    return caso, r.diario, len(r.operaciones)


def sharpe(x) -> float:
    return val.sharpe_vela(x) * 52 ** 0.5


def peor_caida(x: pd.Series, vol=None) -> float:
    if vol:
        x = x * vol / (x.std() * 52 ** 0.5)
    c = (1 + x).cumprod()
    return float((c / c.cummax().clip(lower=1.0) - 1).min())


def comparar(s: pd.DataFrame, a: str, b: str) -> dict:
    x = val.bootstrap_sharpe(s[[a]].to_numpy(), s[b].to_numpy(), 52, B=4000, bloque=8)[0]
    return {"dif": sharpe(s[a]) - sharpe(s[b]), "dif_bajo": x[2], "dif_alto": x[3], "p": x[4]}


# ------------------------------------------------------------ ¿acierta el momento?
def piezas_semanales():
    """Señal y parte de cada mercado al acabar cada semana, y lo que rinde la semana siguiente (sin comisiones)."""
    x, s, w = {}, {}, {}
    for n in NOMBRES:
        m = cargar_mercado(n)
        x[n] = m.exceso.resample("W-FRI").sum()
        s[n] = senal(n, m.cierre, "cruce", False).resample("W-FRI").last()
        c = m.cierre
        ultimos = c.groupby(c.index.to_period("W-FRI").astype(str) if c.index.tz is None else c.index.tz_localize(None).to_period("W-FRI")).size().cumsum()
        w[n] = pd.Series([1 / (medidor_simple(c.iloc[:k]) * np.sqrt(m.dias_anio)) for k in ultimos], index=x[n].index[-len(ultimos):])
    x, s, w = (pd.DataFrame(d) for d in (x, s, w))
    for d in (x, s, w):
        d.loc[d.index < ENTRA_BTC, "BTCEUR"] = 0.0
    w = w.div(w.sum(axis=1), axis=0).clip(upper=0.4)
    s, w = s.shift(1), w.shift(1)
    dentro = x.index >= pd.Timestamp(DESDE, tz="UTC")
    return (d[dentro].fillna(0.0) for d in (x, s, w))


def momento():
    x, s, w = piezas_semanales()
    aporta, S, T = (x * w).to_numpy(), s.to_numpy(), len(x)
    ini = int((x.index < ENTRA_BTC).sum())
    largo = T - ini

    def cartera(k):
        d = np.roll(S, k, axis=0)
        d[:, 2] = 0.0
        d[ini:, 2] = np.roll(S[ini:, 2], k)                 # Bitcoin se desliza dentro de su propia historia
        return pd.Series((d * aporta).sum(axis=1))
    real = cartera(0)
    ks = [k for k in range(26, T - 25) if 26 <= k % largo <= largo - 26]
    otros = [cartera(k) for k in ks]
    sh, dd = np.array([sharpe(o) for o in otros]), np.array([peor_caida(o) for o in otros])
    return {"desplazamientos": len(ks), "sharpe_real": sharpe(real), "sharpe_tipico": float(np.median(sh)), "p_sharpe": float((sh >= sharpe(real)).mean()),
            "caida_real": peor_caida(real), "caida_tipica": float(np.median(dd)), "p_caida": float((dd >= peor_caida(real)).mean())}, real.set_axis(x.index)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(min(6, os.cpu_count() - 1)) as g:
        futuro = g.submit(momento)
        res = {c: (d, k) for c, d, k in g.map(correr, CASOS)}
        mom, aprox = futuro.result()
    s = pd.DataFrame({c: d.neto.resample("W-FRI").sum() for c, (d, _) in res.items()})
    tot = pd.DataFrame({c: d.total for c, (d, _) in res.items()})
    sal = {"semanas": len(s), "hipotesis": {}, "carteras": {}, "desde_2015": {}, "momento": mom}
    for h, ref in (("H1", R), ("H2", Q)):
        sal["hipotesis"][h] = comparar(s, P, ref) | {"dif_costes_dobles": sharpe(s[P + ", costes dobles"]) - sharpe(s[ref + ", costes dobles"])}
    for h, p in zip(("H1", "H2"), val.holm([sal["hipotesis"][h]["p"] for h in ("H1", "H2")])):
        x = sal["hipotesis"][h]
        x["p_holm"], x["aprueba"] = float(p), bool(p < 0.05 and x["dif"] > 0 and x["dif_costes_dobles"] > 0)
    anios = len(s) / 52
    for c, (d, k) in res.items():
        curva = (1 + d.total).cumprod()
        sal["carteras"][c] = {"sharpe": sharpe(s[c]), "ganancia_anual": float(curva.iloc[-1] ** (1 / anios) - 1), "vol": float(s[c].std() * 52 ** 0.5),
                              "caida": float((curva / curva.cummax() - 1).min()), "caida_igual_riesgo": peor_caida(s[c], 0.10), "guardado": float(d.guardado.mean()),
                              "coste_anual": float(d.costes.sum() / anios), "operaciones_anio": k / anios}
        t = s.loc[s.index >= ENTRA_BTC, c]
        sal["desde_2015"][c] = {"sharpe": sharpe(t), "caida_igual_riesgo": peor_caida(t, 0.10)}
    sal["desde_2015"]["P frente a R"] = comparar(s[s.index >= ENTRA_BTC], P, R)
    sal["parecido_cuenta_semanal"] = float(aprox.corr(s[P]))
    (RAIZ / "informes" / "cartera_completa.json").write_text(json.dumps(sal, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    s.round(7).to_csv(RAIZ / "informes" / "cartera_completa_semanal.csv")
    tot.to_parquet(RAIZ / "data" / "processed" / "ronda6_diario.parquet")
    print(json.dumps({k: sal[k] for k in ("semanas", "hipotesis", "momento", "parecido_cuenta_semanal")}, ensure_ascii=False, indent=1, default=float))
    print(pd.DataFrame(sal["carteras"]).T.round(3).to_string())
    print(pd.DataFrame({k: v for k, v in sal["desde_2015"].items() if k in (P, R, Q)}).T.round(3).to_string(), "\n", sal["desde_2015"]["P frente a R"])
