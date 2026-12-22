"""Universo de la ronda 3: 26 fondos cotizados y 9 divisas frente al dólar.

    python -m src.universo      (descarga lo que falte)
"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from src import data

CLASES = {"Bolsa": ["SPY", "QQQ", "IWM", "EFA", "EEM", "EWJ", "EWZ", "FXI"], "Inmobiliario": ["VNQ"],
          "Bonos": ["TLT", "IEF", "LQD", "HYG", "TIP"], "Materias primas": ["GLD", "SLV", "USO", "UNG", "DBA", "DBB"],
          "Divisas": ["FXE", "FXY", "FXB", "FXA", "FXC", "UUP"]}
FONDOS = [f for g in CLASES.values() for f in g]
# Serie de la Reserva Federal y si hay que invertirla para tener "dólares por unidad"
DIVISAS = {"GBP": ("DEXUSUK", False), "JPY": ("DEXJPUS", True), "CHF": ("DEXSZUS", True), "CAD": ("DEXCAUS", True),
           "AUD": ("DEXUSAL", False), "NZD": ("DEXUSNZ", False), "SEK": ("DEXSDUS", True), "NOK": ("DEXNOUS", True), "DKK": ("DEXDNUS", True)}


def descargar():
    from src.certificados import preparar_certificados
    preparar_certificados()

    def guardar(nombre, funcion):
        ruta = data.LIMPIOS / f"{nombre}.parquet"
        if not ruta.exists():
            data.limpiar(data._con_cache(nombre, funcion, False), True)[0].to_parquet(ruta)

    def fondos():
        for f in FONDOS:
            guardar(f, lambda: data._yahoo(f))
            time.sleep(0.1)
    with ThreadPoolExecutor(5) as g:
        tareas = [g.submit(fondos)] + [g.submit(guardar, f"FX_{k}", lambda s=s: data._fred(s)) for k, (s, _) in DIVISAS.items()]
        for t in tareas:
            t.result()


def precios_fondos() -> pd.DataFrame:
    """Precios ajustados por dividendos, solo días en que cotizan todos."""
    return pd.concat({f: data.cargar(f).adj_close for f in FONDOS}, axis=1, join="inner").dropna()


def precios_divisas() -> pd.DataFrame:
    c = {k: (1 / data.cargar(f"FX_{k}").close if inv else data.cargar(f"FX_{k}").close) for k, (_, inv) in DIVISAS.items()}
    return pd.concat(c, axis=1, join="inner").dropna()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    descargar()
    for n, p in (("Fondos", precios_fondos()), ("Divisas", precios_divisas())):
        r = p.pct_change().dropna()
        z = (r / r.std()).abs()
        ida_y_vuelta = ((r.abs() > 0.08) & ((r + r.shift(-1)).abs() < 0.2 * r.abs())).sum()
        print(f"{n}: {p.shape[1]} series, {len(p)} días, {p.index[0].date()} a {p.index[-1].date()} | mayor hueco {p.index.to_series().diff().dt.days.max():.0f} días")
        print("  días sin cambio (%):", {k: round(v * 100, 1) for k, v in (r == 0).mean().nlargest(4).items()})
        print("  mayores saltos (en sigmas):", {k: (round(z[k].max(), 1), str(z[k].idxmax().date()), f"{r[k][z[k].idxmax()]:+.1%}") for k in z.max().nlargest(5).index})
        print("  picos de ida y vuelta (>8 % y se deshacen al día siguiente):", {k: int(v) for k, v in ida_y_vuelta.items() if v})
