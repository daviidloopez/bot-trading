"""Cómo reparte el dinero la cartera de tres mercados. Mira su comportamiento, no cuánto gana: eso necesita un protocolo.

    python scripts/23_cartera_tres_mercados.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.backtest_vec import cargar_mercado  # noqa: E402
from src.engine import AnalistaDeTabla, cargar_velas  # noqa: E402
from src.engine.cartera import simular_cartera  # noqa: E402
from src.strategies.cruce_medias import cruce_medias  # noqa: E402

DESDE = "2015-10-01"                    # Bitcoin necesita un año de historia


def cartera():
    entrada = {}
    for n in ("NDX", "BTCEUR", "EURUSD"):
        m = cargar_mercado(n)
        pos = cruce_medias(m.cierre, 50, 200)
        entrada[n] = (m, AnalistaDeTabla(pos if n == "EURUSD" else pos.clip(lower=0)), cargar_velas(m))      # solo el EURUSD va también en corto
    return simular_cartera(entrada, desde=DESDE)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    r = cartera()
    d, o = r.diario, r.operaciones
    anios, nombres = len(d) / 365, ["NDX", "BTCEUR", "EURUSD"]
    print(f"{d.index[0].date()} a {d.index[-1].date()}")
    print("Parte media del dinero (%):", (100 * d[nombres].abs().mean()).round(1).to_dict(), "| guardado:", round(100 * d.guardado.mean(), 1))
    print("Días con señal (%):", (100 * (d[nombres].abs() > 0).mean()).round(0).to_dict())
    print(f"Guardado: mínimo {d.guardado.min():.1%}, máximo {d.guardado.max():.1%}; todo guardado el {(d.guardado > 0.999).mean():.0%} de los días")
    print("Operaciones al año:", (o.groupby(["mercado", "motivo"]).size() / anios).round(1).to_dict(), f"| coste al año por cada 1.000 €: {1000 * d.costes.sum() / anios:.2f}")
    print(f"La cuenta se mueve un {100 * d.neto.std():.2f} % al día, {100 * d.neto.std() * np.sqrt(365):.1f} % al año")
