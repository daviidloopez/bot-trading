"""Auditoría de datos: comparar cada serie con una fuente independiente.

    python scripts/01_auditoria_datos.py

Como calibrar un instrumento: antes de medir nada, se comprueba contra un patrón.
Solo usa el periodo de desarrollo (el test sigue bajo llave).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data import cargar  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


def comparar(a, b, titulo):
    x = pd.concat([cargar(a).close.rename("a"), cargar(b).close.rename("b")], axis=1, join="inner").dropna()
    r = x.pct_change()
    dif = (x.a / x.b - 1).abs()
    print(f"\n{titulo}: correlación de retornos {r.a.corr(r.b):.3f} | "
          f"diferencia mediana {dif.median():.2%} | máxima {dif.max():.1%} ({dif.idxmax().date()})")


print("1) ¿El 'cierre' del EURUSD de Yahoo es de verdad un cierre? Fracción de días con apertura = cierre")
y = cargar("EURUSD")
print((y.open == y.close).groupby(y.index.year).mean().loc[2018:].map("{:.0%}".format).to_string())

print("\n2) Saltos imposibles del EURUSD de Yahoo: ¿fechas con día y mes intercambiados?")
bce = cargar("BCE_EURUSD").close
r = y.close.pct_change()
for f in r[(r > 0.04)].index:
    girada = pd.Timestamp(year=f.year, month=f.day, day=f.month, tz="UTC")
    print(f"  Yahoo {f.date()} = {y.close[f]:.4f} | BCE ese día = {bce.asof(f):.4f} | "
          f"BCE el {girada.date()} (día y mes al revés) = {bce.asof(girada):.4f}")

comparar("EURUSD", "BCE_EURUSD", "3) EURUSD Yahoo ~ BCE")
comparar("BTCEUR", "BTC_BITSTAMP", "4) BTC Yahoo ~ Bitstamp")
comparar("BTC_BINANCE", "BTC_BITSTAMP", "5) BTC Binance ~ Bitstamp")
q, n = cargar("QQQ"), cargar("NDX")
x = pd.concat([q.adj_close.pct_change().rename("q"), n.close.pct_change().rename("n")], axis=1, join="inner").dropna()
print(f"\n6) Nasdaq 100 (índice) ~ QQQ (fondo real, con dividendos): correlación {x.q.corr(x.n):.3f} | "
      f"QQQ rinde {(x.q.mean() - x.n.mean()) * 252:+.2%} al año respecto al índice")
