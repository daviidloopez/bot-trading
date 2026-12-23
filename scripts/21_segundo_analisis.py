"""Ronda 5: ¿sirve un segundo análisis antes de volver a entrar tras el límite de pérdidas?

    python scripts/21_segundo_analisis.py calibrar     (mercados inventados)
    python scripts/21_segundo_analisis.py              (los 29 mercados)

Reglas y criterios en experimentos/protocolo_ronda5.md, escritos antes que este archivo.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import data, validacion as val  # noqa: E402
from src.backtest_vec import Mercado  # noqa: E402
from src.engine import AnalistaDeTabla, JefeDeRiesgos, SegundoAnalisis, simular  # noqa: E402
from src.simulador import mercado_sintetico  # noqa: E402
from src.strategies.cruce_medias import cruce_medias  # noqa: E402

CLASES = {"Bolsa": ["SPY", "QQQ", "IWM", "EFA", "EEM", "EWJ", "EWZ", "FXI", "VNQ", "DAX", "NIKKEI", "HANGSENG"],
          "Bonos": ["TLT", "IEF", "LQD", "HYG", "TIP"], "Materias primas": ["GLD", "SLV", "USO", "UNG", "DBA", "DBB"],
          "Divisas": ["FXE", "FXY", "FXB", "FXA", "FXC"], "Cripto": ["BTCEUR"]}
CLASE = {n: c for c, g in CLASES.items() for n in g}
DESDE = pd.Timestamp("2001-01-01", tz="UTC")
PRINCIPALES = ["A. Sin límite", "B. Esperar", "C. Entrar", "D. Recupera", "E. Segundo análisis"]


def reglas() -> dict:
    """Un jefe de riesgos nuevo por regla. Las variantes solo miden la sensibilidad."""
    def e(movimientos=5.0, **kw):
        return JefeDeRiesgos(stop_movimientos=movimientos, tras_stop=SegundoAnalisis(**kw))
    simples = {n: JefeDeRiesgos(stop_movimientos=5.0, tras_stop=t)
               for n, t in zip(PRINCIPALES[1:4], ("esperar", "entrar", "recupera"))}
    return {PRINCIPALES[0]: JefeDeRiesgos(), **simples, PRINCIPALES[4]: e(),
            "E, límite a 3": e(3.0), "E, límite a 8": e(8.0), "E, recuperación 1": e(recuperacion=1.0),
            "E, recuperación 3": e(recuperacion=3.0), "E, calma 0 %": e(calma=0.0), "E, calma 20 %": e(calma=0.2),
            "E, paciencia 20": e(paciencia=20), "E, paciencia 250": e(paciencia=250)}


def cargar(nombre: str) -> tuple[Mercado, pd.DataFrame]:
    """Velas ajustadas por dividendos y mercado con el dinero parado en letras del Tesoro."""
    v = data.cargar(nombre)
    v = v[v.index >= DESDE - pd.Timedelta(days=500)]
    v = v[["open", "high", "low", "close"]].mul(v.adj_close / v.close, axis=0)
    dias = v.index.to_series().diff().dt.days.fillna(0)
    t = data.cargar("TBILL").close / 100
    caja = t.reindex(v.index.union(t.index)).ffill().reindex(v.index).shift(1).fillna(0) * dias / 365
    cripto = nombre == "BTCEUR"
    return Mercado(nombre, v.close, v.close.pct_change().fillna(0) - caja, caja, dias, 365 if cripto else 252,
                   0.004 if cripto else 0.0005, 0.0, 0.0), v


def medir(m: Mercado, velas: pd.DataFrame, nombres=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Retornos netos semanales de cada regla y una fila de datos por regla."""
    desde = max(DESDE, m.cierre.index[m.dias_anio + 1]) if m.nombre != "SINTETICO" else m.cierre.index[m.dias_anio + 1]
    analista = AnalistaDeTabla(cruce_medias(m.cierre, 50, 200).clip(lower=0))
    semanas, filas, base = {}, [], None
    for nombre, jefe in reglas().items():
        if nombres and nombre not in nombres:
            continue
        r = simular(m, analista, jefe, velas, desde=desde)
        d, motivos = r.diario, r.operaciones.motivo.value_counts()
        base = d if base is None else base
        fuera = (base.pos > 0) & (d.pos == 0)
        semanas[nombre] = d.neto.resample("W-FRI").sum()
        filas.append({"mercado": m.nombre, "regla": nombre, "sharpe": val.sharpe_vela(semanas[nombre]) * 52 ** .5,
                      "saltos": int(motivos.get("stop", 0)), "reentradas": int(motivos.get("reentrada", 0)),
                      "dias_comprado_A": int((base.pos > 0).sum()), "dias_fuera": int(fuera.sum()),
                      "mercado_estando_fuera": float(m.exceso.reindex(d.index)[fuera].sum()),
                      "coste_anual": float(d.costes.sum() / len(d) * m.dias_anio)})
    return pd.DataFrame(semanas), pd.DataFrame(filas)


def carteras(semanales: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Una cartera por regla: media semanal de los mercados disponibles, cada uno dividido por su volatilidad con la regla A."""
    partes = {n: s / s.iloc[:, 0].std() for n, s in semanales.items()}
    return pd.concat(partes, axis=1).T.groupby(level=1, sort=False).mean().T.dropna()


def comparar(c: pd.DataFrame, regla: str, ref: str, B=4000) -> dict:
    x = val.bootstrap_sharpe(c[[regla]].to_numpy(), c[ref].to_numpy(), 52, B=B, bloque=8)[0]
    s = {k: val.sharpe_vela(c[k]) * 52 ** .5 for k in (regla, ref)}
    return {"sharpe": s[regla], "sharpe_ref": s[ref], "dif": s[regla] - s[ref], "dif_bajo": x[2], "dif_alto": x[3], "p": x[4]}


def caida_igual_riesgo(r: pd.Series, vol=0.10) -> float:
    curva = (1 + r * vol / (r.std() * 52 ** .5)).cumprod()
    return float((curva / curva.cummax().clip(lower=1.0) - 1).min())


# ------------------------------------------------------------ mercados inventados
def velas_inventadas(m: Mercado, semilla: int, pasos=12) -> pd.DataFrame:
    """Recorrido dentro del día: un puente al azar entre el cierre de ayer y el de hoy."""
    rng, x = np.random.default_rng(semilla), np.log(m.cierre.to_numpy())
    r = np.diff(x, prepend=x[0])
    s = np.sqrt(pd.Series(r ** 2).ewm(alpha=0.06).mean().shift().bfill().to_numpy())
    w = np.cumsum(rng.normal(size=(len(x), pasos)), axis=1) / pasos ** .5
    k = np.arange(1, pasos + 1) / pasos
    camino = (x - r)[:, None] + r[:, None] * k + s[:, None] * (w - w[:, -1:] * k)
    abre = camino[:, 2]                                                    # la noche es una parte del recorrido
    return pd.DataFrame({"open": np.exp(abre), "high": np.exp(np.maximum(camino[:, 2:].max(1), x)),
                         "low": np.exp(np.minimum(camino[:, 2:].min(1), x)), "close": m.cierre}, index=m.cierre.index)


def inventado(args):
    caso, universo, k = args
    semilla = 1000 * universo + k
    op = {"azar": dict(sharpe_deriva=0.4), "tendencias": dict(sharpe_deriva=0.4, tendencia=3.0, vida_media=150)}[caso]
    m = mercado_sintetico(T=3000, semilla=semilla, **op)
    m.coste = 0.0005
    s, f = medir(m, velas_inventadas(m, semilla), [PRINCIPALES[0], PRINCIPALES[3], PRINCIPALES[4]])
    return caso, universo, k, s, f


def calibrar(grupo, universos=8, mercados=12):
    tareas = [(c, u, k) for c in ("azar", "tendencias") for u in range(universos) for k in range(mercados)]
    todo = list(grupo.map(inventado, tareas, chunksize=4))
    for caso in ("azar", "tendencias"):
        filas = []
        for u in range(universos):
            c = carteras({f"{k}": s for cc, uu, k, s, _ in todo if (cc, uu) == (caso, u)})
            filas.append({"E-A": comparar(c, PRINCIPALES[4], PRINCIPALES[0], 1000), "E-D": comparar(c, PRINCIPALES[4], PRINCIPALES[3], 1000)})
        f = pd.concat([f for cc, *_, f in todo if cc == caso])
        print(f"\n{caso}: {f[f.regla == PRINCIPALES[4]].saltos.sum() / universos:.0f} saltos por universo de {mercados} mercados")
        for h in ("E-A", "E-D"):
            d, p = np.array([x[h]["dif"] for x in filas]), np.array([x[h]["p"] for x in filas])
            print(f"  {h}: cambio medio de Sharpe {d.mean():+.3f} (de {d.min():+.3f} a {d.max():+.3f}); p < 0,05 en {(p < .05).sum()} de {universos}")


# ------------------------------------------------------------ mercados reales
def real(nombre):
    return nombre, *medir(*cargar(nombre))


def principal(grupo):
    res = list(grupo.map(real, CLASE))
    semanales, t = {n: s for n, s, _ in res}, pd.concat([f for *_, f in res], ignore_index=True)
    t.insert(1, "clase", t.mercado.map(CLASE))
    c = carteras(semanales)
    a, d, e = PRINCIPALES[0], PRINCIPALES[3], PRINCIPALES[4]
    sh, saltos = t.pivot(index="mercado", columns="regla", values="sharpe"), t.pivot(index="mercado", columns="regla", values="saltos")
    sal = {"semanas": len(c), "desde": str(c.index[0].date()), "saltos_E": int(saltos[e].sum()), "hipotesis": {}, "reglas": {}, "clases": {}}
    for h, ref in (("H1", a), ("H2", d)):
        con = saltos[e] > 0
        x = comparar(c, e, ref)
        x["mercados_mejor"], x["mercados_con_saltos"] = int((sh[e] > sh[ref])[con].sum()), int(con.sum())
        sal["hipotesis"][h] = x
    for h, p in zip(("H1", "H2"), val.holm([sal["hipotesis"][h]["p"] for h in ("H1", "H2")])):
        x = sal["hipotesis"][h]
        x["p_holm"] = float(p)
        x["aprueba"] = bool(p < 0.05 and x["mercados_mejor"] >= 2 / 3 * x["mercados_con_saltos"])
    for regla in c.columns:
        x = comparar(c, regla, a) if regla != a else {"sharpe": val.sharpe_vela(c[a]) * 52 ** .5, "dif": 0.0}
        g = t[t.regla == regla]
        x |= {"mercados_mejor_que_A": int((sh[regla] > sh[a]).sum()), "caida_igual_riesgo": caida_igual_riesgo(c[regla]),
              "saltos": int(g.saltos.sum()), "reentradas": int(g.reentradas.sum()),
              "dias_fuera": float(g.dias_fuera.sum() / g.dias_comprado_A.sum()),
              "mercado_estando_fuera_medio": float(g.mercado_estando_fuera.mean())}
        sal["reglas"][regla] = x
    grupos = {k: v for k, v in CLASES.items()} | {"Sin BTC ni QQQ": [n for n in CLASE if n not in ("BTCEUR", "QQQ")]}
    for k, nombres in grupos.items():
        cc = carteras({n: semanales[n] for n in nombres})
        sal["clases"][k] = {"E-A": comparar(cc, e, a)["dif"], "E-D": comparar(cc, e, d)["dif"], "D-A": comparar(cc, d, a)["dif"]}
    t.round(6).to_csv(RAIZ / "informes" / "segundo_analisis.csv", index=False)
    c.round(6).to_csv(RAIZ / "data" / "processed" / "ronda5_carteras.csv")
    (RAIZ / "informes" / "segundo_analisis.json").write_text(json.dumps(sal, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print(json.dumps({k: sal[k] for k in ("semanas", "desde", "saltos_E", "hipotesis")}, ensure_ascii=False, indent=1, default=float))
    print(pd.DataFrame(sal["reglas"]).T.drop(columns="sharpe_ref").astype(float).round(3).to_string())
    print(pd.DataFrame(sal["clases"]).T.round(3).to_string())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(min(6, os.cpu_count() - 1)) as g:
        calibrar(g) if "calibrar" in sys.argv else principal(g)
