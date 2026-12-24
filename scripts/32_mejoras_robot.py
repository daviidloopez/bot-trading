"""Ronda 9: tres mejoras posibles para el robot (medidor bueno, varias velocidades y más mercados).

    python scripts/32_mejoras_robot.py calibrar     (mercados inventados)
    python scripts/32_mejoras_robot.py              (datos reales, hasta 2024)

Reglas y criterios en experimentos/protocolo_ronda9.md, escritos antes que este archivo.
"""
import importlib.util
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
from src import data, validacion as val  # noqa: E402
from src.backtest_vec import COSTES, backtest, cargar_mercado, construir_mercado  # noqa: E402
from src.engine import AnalistaDeTabla, cargar_velas  # noqa: E402
from src.engine.cartera import simular_cartera  # noqa: E402
from src.simulador import mercado_sintetico  # noqa: E402
from src.strategies.cruce_medias import cruce_medias  # noqa: E402

_e = importlib.util.spec_from_file_location("ronda5", RAIZ / "scripts" / "21_segundo_analisis.py")
r5 = importlib.util.module_from_spec(_e)
_e.loader.exec_module(r5)

TRES, CINCO = ["NDX", "EURUSD", "BTCEUR"], ["NDX", "EURUSD", "BTCEUR", "GLD", "IEF"]
DESDE, ENTRA_BTC = "2006-01-02", pd.Timestamp("2015-10-01", tz="UTC")
UNA, MEZCLA = "50/200", "Tres velocidades"
PARES = {UNA: [(50, 200)], MEZCLA: [(12, 50), (25, 100), (50, 200)]}
B = 4000


# ------------------------------------------------------------ H1: ¿es más estable el riesgo?
def inestabilidad_mensual(r: pd.Series, var: pd.Series) -> pd.Series:
    """Logaritmo de lo que se movió cada mes una cuenta que invierte 1 / movimiento previsto."""
    y2 = r ** 2 / var
    mes = y2.index.tz_localize(None).to_period("M")
    return np.log(y2.groupby(mes).mean())


def bajada(E: np.ndarray, C: np.ndarray) -> np.ndarray:
    """Cuánto baja la inestabilidad (en tanto por uno) de C respecto a E. Meses en el primer eje; los huecos no cuentan."""
    return 1 - np.nanstd(C, axis=0, ddof=1) / np.nanstd(E, axis=0, ddof=1)


def prueba_h1(E: pd.DataFrame, C: pd.DataFrame, B=B, semilla=0) -> dict:
    """E y C: tabla de meses × mercados con cada medidor."""
    idx = val.indices_bootstrap(len(E), B, 6, np.random.default_rng(semilla))
    real = bajada(E.to_numpy(), C.to_numpy())
    remuestras = np.array([bajada(E[c].to_numpy()[idx], C[c].to_numpy()[idx]) for c in E])          # mercados × B
    media = remuestras.mean(0)
    return {"bajada_media": float(real.mean()), "bajo": float(np.percentile(media, 2.5)), "alto": float(np.percentile(media, 97.5)), "p": float((media <= 0).mean()),
            "por_mercado": {c: {"bajada": float(real[k]), "bajo": float(np.percentile(remuestras[k], 2.5)), "alto": float(np.percentile(remuestras[k], 97.5))} for k, c in enumerate(E)}}


def coste_anual(mueve: pd.Series, objetivo: float, coste: float, dias_anio: int, banda=0.2) -> float:
    """Comisiones de llevar siempre el mismo riesgo, sin apalancar y ajustando solo si se desvía más que la banda. En % al año."""
    tiene, gastado = 0.0, 0.0
    for deseada in np.minimum(1.0, objetivo / mueve.to_numpy()):
        if abs(deseada - tiene) > banda * tiene:
            gastado += coste * abs(deseada - tiene)
            tiene = deseada
    return 100 * gastado / len(mueve) * dias_anio


def h1() -> dict:
    meses, costes = {m: {} for m in ("EMA 0,94", "Combinación", "EMA ajustada")}, {}
    for a in TRES:
        s = pd.read_parquet(data.LIMPIOS / f"prediccion_{a}.parquet")
        s = s[s.index < data.INICIO_TEST]
        for m in meses:
            meses[m][a] = inestabilidad_mensual(s.r, s[m])
        objetivo = float(np.sqrt(s["EMA 0,94"]).median())
        costes[a] = {m: coste_anual(np.sqrt(s[m]), objetivo, COSTES[a], data.DIAS_ANIO[a]) for m in ("EMA 0,94", "Combinación")}
    t = {m: pd.DataFrame(d) for m, d in meses.items()}
    sal = prueba_h1(t["EMA 0,94"], t["Combinación"]) | {"costes": costes, "con_EMA_ajustada": prueba_h1(t["EMA 0,94"], t["EMA ajustada"])}
    sal["inestabilidad"] = {m: {a: float(d[a].std()) for a in TRES} for m, d in t.items()}
    sal["mejora_en_todos"] = all(x["bajada"] > 0 for x in sal["por_mercado"].values())
    sal["costes_bien"] = all(c["Combinación"] - c["EMA 0,94"] < 0.10 for c in costes.values())
    return sal


# ------------------------------------------------------------ H2: ¿es mejor mezclar velocidades?
def mezclar(cierre: pd.Series, pares, escala=(1.0, 1.0)) -> pd.Series:
    """Media de varios cruces de medias, solo largos."""
    return sum(cruce_medias(cierre, round(r * escala[0]), round(l * escala[1])).clip(lower=0) for r, l in pares) / len(pares)


def semanas_h2(args) -> tuple[str, pd.DataFrame, dict]:
    nombre, m = args if isinstance(args, tuple) else (args, r5.cargar(args)[0])
    cien = m.cierre.index[m.dias_anio + 1]
    desde = cien if m.nombre == "SINTETICO" else max(r5.DESDE, cien)
    sal, extra = {}, {}
    for regla, pares in PARES.items():
        d = backtest(m, mezclar(m.cierre, pares), desde=desde)
        sal[regla] = d.neto.resample("W-FRI").sum()
        extra[regla] = {"sharpe": val.sharpe_vela(sal[regla]) * 52 ** .5, "invertido": float(d.pos.mean()), "coste": float(100 * d.costes.sum() / len(d) * m.dias_anio)}
    if m.nombre != "SINTETICO":
        for regla, pares in PARES.items():
            for e in ((a, b) for a in (0.8, 1.0, 1.2) for b in (0.8, 1.0, 1.2)):
                sal[f"{regla} x{e[0]}/{e[1]}"] = backtest(m, mezclar(m.cierre, pares, e), desde=desde).neto.resample("W-FRI").sum()
    return nombre, pd.DataFrame(sal), extra


def h2(grupo) -> dict:
    res = list(grupo.map(semanas_h2, r5.CLASE))
    c = r5.carteras({n: s for n, s, _ in res})
    t = pd.DataFrame({n: {f"{r}|{k}": v for r, d in e.items() for k, v in d.items()} for n, _, e in res}).T
    t.insert(0, "clase", t.index.map(r5.CLASE))
    t.round(4).to_csv(RAIZ / "informes" / "ronda9_velocidades.csv")
    sal = r5.comparar(c, MEZCLA, UNA, B)
    mejor = t[f"{MEZCLA}|sharpe"] > t[f"{UNA}|sharpe"]
    sal |= {"semanas": len(c), "mercados_mejor": int(mejor.sum()), "mercados": len(t), "por_clase": mejor.groupby(t.clase).agg(["sum", "size"]).to_dict("index"),
            "invertido": {r: float(t[f"{r}|invertido"].mean()) for r in PARES}, "coste": {r: float(t[f"{r}|coste"].mean()) for r in PARES},
            "caida_igual_riesgo": {r: r5.caida_igual_riesgo(c[r]) for r in PARES}}
    sal["moviendo_los_numeros"] = {r: sorted(round(val.sharpe_vela(c[k]) * 52 ** .5, 3) for k in c if k.startswith(f"{r} x")) for r in PARES}
    return sal


# ------------------------------------------------------------ H3: ¿es mejor con cinco mercados?
CASOS = {"Tres": {}, "Cinco": {"mercados": CINCO}, "Tres, costes dobles": {"coste": 2}, "Cinco, costes dobles": {"mercados": CINCO, "coste": 2},
         "Tres y oro": {"mercados": TRES + ["GLD"]}, "Tres y bonos": {"mercados": TRES + ["IEF"]},
         "Tres, sin tocar": {"siempre": True}, "Cinco, sin tocar": {"mercados": CINCO, "siempre": True}}


def mercado_y_velas(n: str):
    if n in TRES:
        m = cargar_mercado(n)
        return m, cargar_velas(m)
    v = data.cargar(n)                                       # fondos: precios ajustados por dividendos, en dólares como el Nasdaq
    v = v[["open", "high", "low", "close"]].mul(v.adj_close / v.close, axis=0)
    m = construir_mercado("NDX", v.close, data.cargar("TBILL").close, data.cargar("EURIBOR3M").close)
    return replace(m, nombre=n, coste=0.0005), v.reindex(m.cierre.index)


def correr(caso: str):
    op = {"mercados": TRES, "coste": 1, "siempre": False} | CASOS[caso]
    entrada = {}
    for n in op["mercados"]:
        m, velas = mercado_y_velas(n)
        pos = pd.Series(1.0, index=m.cierre.index) if op["siempre"] else cruce_medias(m.cierre, 50, 200)
        pos = pos if n == "EURUSD" else pos.clip(lower=0)
        entrada[n] = (replace(m, coste=m.coste * op["coste"], recargo=m.recargo * op["coste"]), AnalistaDeTabla(pos), velas)
    r = simular_cartera(entrada, desde=DESDE, entrada={"BTCEUR": ENTRA_BTC})
    return caso, r.diario, len(r.operaciones)


def peor_caida(x: pd.Series) -> float:
    c = (1 + x).cumprod()
    return float((c / c.cummax().clip(lower=1.0) - 1).min())


def h3(grupo) -> dict:
    res = {c: (d, k) for c, d, k in grupo.map(correr, CASOS)}
    s = pd.DataFrame({c: d.neto.resample("W-FRI").sum() for c, (d, _) in res.items()})
    anios = len(s) / 52
    sal = r5.comparar(s, "Cinco", "Tres", B) | {"semanas": len(s), "carteras": {}}
    sh = {c: val.sharpe_vela(s[c]) * 52 ** .5 for c in s}
    sal["dif_costes_dobles"] = sh["Cinco, costes dobles"] - sh["Tres, costes dobles"]
    sal["senal_con_cinco"] = r5.comparar(s, "Cinco", "Cinco, sin tocar", B)
    for c, (d, k) in res.items():
        curva = (1 + d.total).cumprod()
        sal["carteras"][c] = {"sharpe": sh[c], "ganancia_anual": float(curva.iloc[-1] ** (1 / anios) - 1), "vol": float(s[c].std() * 52 ** .5), "caida": peor_caida(d.total),
                              "caida_igual_riesgo": r5.caida_igual_riesgo(s[c]), "guardado": float(d.guardado.mean()), "coste_anual": float(d.costes.sum() / anios), "operaciones_anio": k / anios}
    x = sal["carteras"]
    sal["prudencia"] = bool(x["Cinco"]["caida"] >= 0.75 * x["Tres"]["caida"] and sal["dif"] >= 0)
    s.round(7).to_csv(RAIZ / "informes" / "ronda9_carteras_semanal.csv")
    pd.DataFrame({c: d.total for c, (d, _) in res.items()}).to_parquet(data.LIMPIOS / "ronda9_diario.parquet")
    return sal


# ------------------------------------------------------------ mercados inventados: ¿da falsas alarmas?
def inventado_h1(args) -> float:
    """Dos medidores con el mismo error (o uno con menos): la verdad se conoce."""
    ventaja, u = args
    rng, E, C = np.random.default_rng(u), {}, {}
    for k, T in enumerate((420, 264, 72)):
        h, e = np.zeros(T * 21), rng.normal(0, 0.1, T * 21)
        for t in range(1, len(h)):
            h[t] = 0.98 * h[t - 1] + e[t]
        r2 = np.exp(2 * h) * (rng.standard_t(5, len(h)) / np.sqrt(5 / 3)) ** 2

        def medidor(tam):
            """El movimiento verdadero con un error que dura varias semanas."""
            x = pd.Series(rng.normal(size=len(h))).ewm(alpha=0.06).mean().to_numpy()
            return np.exp(2 * (h + tam * x / x.std()))
        for d, tam in ((E, 0.25), (C, 0.25 * (1 - ventaja))):
            d[k] = pd.Series(np.log((r2 / medidor(tam)).reshape(T, 21).mean(1))).reindex(range(420))
    return prueba_h1(pd.DataFrame(E), pd.DataFrame(C), 1000, u)["p"]


def inventado_h2(args) -> tuple[float, float]:
    """Doce mercados por universo. Con el criterio completo: también debe mejorar en 20 de cada 29."""
    (deriva, tendencia), u = args
    sem, mejor = {}, 0
    for k in range(12):
        m = mercado_sintetico(T=2000, semilla=90000 + 1000 * u + k, sharpe_deriva=deriva, tendencia=tendencia, vida_media=60)
        m.coste = 0.0005
        _, sem[str(k)], x = semanas_h2((str(k), m))
        mejor += x[MEZCLA]["sharpe"] > x[UNA]["sharpe"]
    x = r5.comparar(r5.carteras(sem), MEZCLA, UNA, 1000)
    return x["p"] if mejor / 12 >= 20 / 29 else 1.0, x["dif"]


def inventado_h3(args) -> tuple[float, float]:
    deriva, u = args
    todos = {}
    for k, vol in enumerate((0.2, 0.08, 0.6, 0.15, 0.06)):
        m = mercado_sintetico(T=1500, vol_anual=vol, sharpe_deriva=deriva, semilla=5000 + 10 * u + k)
        velas = pd.DataFrame({"open": np.nan, "high": np.nan, "low": np.nan, "close": m.cierre})
        todos[str(k)] = (m, AnalistaDeTabla(cruce_medias(m.cierre, 50, 200).clip(lower=0)), velas)
    s, cero = {}, pd.Series(0.0, index=m.cierre.index)
    for nombre, n in (("Tres", 3), ("Cinco", 5)):
        d = simular_cartera({k: todos[k] for k in list(todos)[:n]}, caja=cero, desde=m.cierre.index[252]).diario
        s[nombre] = d.neto.resample("W-FRI").sum()
    x = r5.comparar(pd.DataFrame(s), "Cinco", "Tres", 1000)
    return x["p"], x["dif"]


def calibrar(grupo):
    n1, n2, n3 = 120, 200, 40
    f = {("H1", v): grupo.map(inventado_h1, [(v, u) for u in range(n1)], chunksize=5) for v in (0.0, 0.3)}
    f |= {("H2", v): grupo.map(inventado_h2, [(v, u) for u in range(n2)], chunksize=3) for v in ((0.0, 0.0), (0.4, 0.0), (0.4, 2.0))}
    f |= {("H3", v): grupo.map(inventado_h3, [(v, u) for u in range(n3)]) for v in (0.0, 0.5)}
    sal = {}
    for (h, v), r in f.items():
        r = np.array(list(r), dtype=float).reshape(-1, 1 if h == "H1" else 2)
        nombre = {(0.0, 0.0): "sin ventaja ni subida", (0.4, 0.0): "sin ventaja, mercados que suben"}.get(v, "sin ventaja" if v == 0 else "con ventaja")
        sal[f"{h}, {nombre}"] = {"universos": len(r), "aprueba": float((r[:, 0] < 0.05).mean())} | ({} if h == "H1" else {"dif_media": float(r[:, 1].mean())})
    print(pd.DataFrame(sal).T.round(3).to_string())
    (RAIZ / "informes" / "calibracion_ronda9.json").write_text(json.dumps(sal, ensure_ascii=False, indent=1), encoding="utf-8")


def principal(grupo):
    r3, r2, r1 = h3(grupo), h2(grupo), h1()
    sal = {"H1": r1, "H2": r2, "H3": r3}
    for (h, x), p in zip(sal.items(), val.holm([x["p"] for x in sal.values()])):
        x["p_holm"] = float(p)
        x["aprueba"] = bool(p < 0.05 and {"H1": r1["mejora_en_todos"] and r1["costes_bien"], "H2": r2["mercados_mejor"] >= 20, "H3": r3["dif_costes_dobles"] > 0}[h])
    (RAIZ / "informes" / "ronda9.json").write_text(json.dumps(sal, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print(json.dumps({h: {k: v for k, v in x.items() if k != "carteras"} for h, x in sal.items()}, ensure_ascii=False, indent=1, default=float))
    print(pd.DataFrame(r3["carteras"]).T.round(3).to_string())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(min(6, os.cpu_count() - 1)) as g:
        calibrar(g) if "calibrar" in sys.argv else principal(g)
