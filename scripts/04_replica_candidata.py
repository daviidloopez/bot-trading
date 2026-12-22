"""Adenda 1: ¿se repite la única candidata en mercados que no se usaron para elegirla?

    python scripts/04_replica_candidata.py
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import data, metrics, validacion as val  # noqa: E402
from src.backtest_vec import Mercado, backtest, cargar_mercado, comprar_y_mantener  # noqa: E402
from src.catalogo import inicio_evaluacion  # noqa: E402
from src.strategies.volatilidad import volatilidad_objetivo  # noqa: E402

INDICES = {"SP500": "^GSPC", "RUSSELL2000": "^RUT", "DAX": "^GDAXI", "FTSE100": "^FTSE", "NIKKEI": "^N225", "HANGSENG": "^HSI"}


def descargar():
    from src.certificados import preparar_certificados
    preparar_certificados()
    for n, s in INDICES.items():
        ruta = data.LIMPIOS / f"{n}.parquet"
        if not ruta.exists():
            df, parte = data.limpiar(data._con_cache(n, lambda: data._yahoo(s), False), True)
            df.to_parquet(ruta)
            print(n, parte["desde"], parte["filas_limpias"], "imposibles:", parte["H_o_L_imposibles"])


def mercado(nombre, columna="close", desde=None, hasta=None, con_caja=True) -> Mercado:
    base = cargar_mercado("NDX")
    c = data.cargar(nombre)[columna]
    c = c.loc[desde:hasta]
    dias = c.index.to_series().diff().dt.days.fillna(0)
    t = data.cargar("TBILL").close / 100
    caja = t.reindex(c.index.union(t.index)).ffill().reindex(c.index).shift(1).fillna(0) * dias / 365
    if not con_caja:
        caja = caja * 0
    return Mercado(nombre, c, c.pct_change().fillna(0) - caja, caja, dias, 252, base.coste, 0.0, 0.0)


def medir(nombre, m, n=20, estrategia=None) -> dict:
    d = inicio_evaluacion(m)
    b = backtest(m, comprar_y_mantener(m), desde=d)
    posicion = estrategia(m.cierre) if estrategia else volatilidad_objetivo(m.cierre, n=n)
    e = backtest(m, posicion, desde=d)
    p, _ = val.test_momento(e.pos.to_numpy(), m.exceso[m.exceso.index >= d].to_numpy())
    ic = val.bootstrap_sharpe(e.neto.to_numpy()[:, None], b.neto.to_numpy(), 252, B=600)[0]
    rb, re = metrics.resumen(b, 252), metrics.resumen(e, 252)
    return {"mercado": nombre, "desde": str(d.date()), "hasta": str(m.cierre.index[-1].date()),
            "sharpe_byh": rb["sharpe"], "sharpe_vol": re["sharpe"], "dif": re["sharpe"] - rb["sharpe"],
            "dif_bajo": ic[2], "dif_alto": ic[3], "p": p[0], "caida_byh": rb["max_caida"], "caida_vol": re["max_caida"],
            "cagr_byh": rb["CAGR"], "cagr_vol": re["CAGR"], "expos": re["exposicion"]}


def tarea(cual):
    if cual == "PRINCIPAL":
        return medir("S&P 500 1928-1985 (principal)", mercado("SP500", hasta="1985-12-31"))
    if cual == "SP500":
        return medir("S&P 500 desde 1986", mercado("SP500", desde="1985-01-01"))
    if cual == "QQQ":
        return medir("QQQ con dividendos", mercado("QQQ", "adj_close"))
    if isinstance(cual, int):
        return medir(f"Nasdaq, ventana {cual}", cargar_mercado("NDX"), n=cual)
    return medir(cual, mercado(cual, con_caja=cual == "RUSSELL2000"))


def control(semillas):
    """Mercados donde la rentabilidad esperada crece con la varianza: aquí la regla NO debe servir."""
    from src.simulador import mercado_sintetico
    fuera = []
    for s in semillas:
        m = mercado_sintetico(T=252 * 38, vol_anual=0.27, semilla=1000 + s)
        # varianza local suavizada CENTRADA: solo para fabricar el mercado, nunca para operar
        v = (m.exceso ** 2).rolling(61, center=True, min_periods=1).mean()
        r = m.exceso - m.exceso.mean() + 0.14 / 252 * v / v.mean()
        m.exceso, m.cierre = r, 100 * (1 + r).cumprod()
        d = inicio_evaluacion(m)
        e = backtest(m, volatilidad_objetivo(m.cierre), desde=d)
        fuera.append(val.test_momento(e.pos.to_numpy(), r[r.index >= d].to_numpy())[0][0] < 0.05)
    return fuera


def por_tramos():
    """¿Viene la ventaja del Nasdaq de una sola época? Por tramos y sin la burbuja (1998-2003)."""
    m = cargar_mercado("NDX")
    d = inicio_evaluacion(m)
    b, e = backtest(m, comprar_y_mantener(m), desde=d), backtest(m, volatilidad_objetivo(m.cierre), desde=d)
    x = m.exceso[m.exceso.index >= d]
    for q in np.array_split(np.arange(len(b)), 4):
        s1, s2 = metrics.sharpe(b.neto.iloc[q], 252), metrics.sharpe(e.neto.iloc[q], 252)
        print(f"  {b.index[q[0]].date()} a {b.index[q[-1]].date()}: comprar {s1:.2f} | volatilidad {s2:.2f}")
    f = (b.index < "1998-01-01") | (b.index >= "2004-01-01")
    p, _ = val.test_momento(e.pos[f].to_numpy(), x[f].to_numpy())
    print(f"  sin 1998-2003: comprar {metrics.sharpe(b.neto[f], 252):.2f} | volatilidad {metrics.sharpe(e.neto[f], 252):.2f} | p = {p[0]:.3f}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    descargar()
    lista = ["PRINCIPAL", "SP500", "RUSSELL2000", "DAX", "FTSE100", "NIKKEI", "HANGSENG", "QQQ", 10, 20, 40, 60, 120]
    with ProcessPoolExecutor(6) as g:
        ctrl = [g.submit(control, range(i, i + 25)) for i in range(0, 150, 25)]
        t = pd.DataFrame(list(g.map(tarea, lista)))
        falsas = np.mean([x for f in ctrl for x in f.result()])
    t.round(5).to_csv(RAIZ / "informes" / "replica.csv", index=False)
    print(t.round(3).to_string(index=False))
    a, b = t.p[0] < 0.05, int((t.dif[1:7] > 0).sum())
    print(f"\n(a) S&P 1928-1985 p<0,05: {a} | (b) mejoran {b} de 6 | se mantiene: {bool(a and b >= 5)}")
    print(f"Control sintético (rentabilidad ∝ varianza): salta el {falsas:.1%} de 150 mercados")
    print("Nasdaq por tramos (Sharpe):")
    por_tramos()
