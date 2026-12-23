"""El bucle del simulador por eventos. Un día es siempre igual:

    1. Se cobran o pagan los intereses de la noche.
    2. Abre el mercado: el bróker ejecuta lo que se decidió AYER.
    3. Durante el día, el bróker vigila el límite de pérdidas (stop).
    4. Cierra: el contable apunta. El analista opina y el jefe de riesgos decide lo de MAÑANA.
"""
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from src.backtest_vec import Mercado
from src.data import cargar
from src.engine.piezas import Analista, Broker, Contable, JefeDeRiesgos, Mensajero, Operacion

FUENTE = {"EURUSD": "BCE_EURUSD"}
APERTURAS_COPIADAS = 0.2        # si más de este porcentaje repite el cierre anterior, no son aperturas de verdad


@dataclass
class Resultado:
    diario: pd.DataFrame        # mismas columnas que el simulador rápido (sirve para `metrics.resumen`) + capital
    operaciones: pd.DataFrame


def cargar_velas(m: Mercado, incluir_test: bool = False) -> pd.DataFrame:
    """Velas completas con las mismas fechas que el mercado. El EURUSD del BCE solo tiene un precio por día."""
    v = cargar(FUENTE.get(m.nombre, m.nombre), incluir_test).reindex(m.cierre.index)
    return v.reindex(columns=["open", "high", "low", "close"])


def _fecha(desde, indice: pd.DatetimeIndex) -> pd.Timestamp:
    if desde is None:
        return indice[0]
    desde = pd.Timestamp(desde)
    return desde.tz_localize(indice.tz) if desde.tz is None else desde


def _comprobar(velas: pd.DataFrame, m: Mercado, ejecucion: str, con_stop: bool, desde):
    if ejecucion not in ("apertura", "cierre"):
        raise ValueError("ejecucion debe ser 'apertura' o 'cierre'")
    if not velas.index.equals(m.cierre.index):
        raise ValueError("Las velas y el mercado no tienen las mismas fechas")
    usadas = velas[velas.index >= desde]
    if (ejecucion == "apertura" or con_stop) and usadas.isna().any().any():
        raise ValueError("Faltan aperturas, máximos o mínimos: usa ejecucion='cierre' y sin stop")
    if ejecucion == "apertura" or con_stop:
        copiadas = ((usadas.open / velas.close.shift().reindex(usadas.index) - 1).abs() < 1e-6).mean()
        if copiadas > APERTURAS_COPIADAS:
            raise ValueError(f"El {copiadas:.0%} de las aperturas repite el cierre anterior: no son de fiar. "
                             "En el Nasdaq de Yahoo ocurre antes de 2001: usa desde='2001-01-02'")


def simular(m: Mercado, analista: Analista, jefe: JefeDeRiesgos | None = None, velas: pd.DataFrame | None = None,
            ejecucion: str = "apertura", capital: float = 1000.0, desde=None) -> Resultado:
    """Simula vela a vela.

    ejecucion: "apertura" = se compra al abrir el día siguiente (lo realista);
               "cierre"   = al mismo cierre con el que se decide, como supone el simulador rápido. Sirve para compararlos.
    desde:     primer día que cuenta. Lo anterior solo sirve para que la estrategia tenga historia.
    """
    if velas is None:
        velas = m.cierre.to_frame("close").reindex(columns=["open", "high", "low", "close"])
    jefe = jefe or JefeDeRiesgos()
    jefe.empezar()
    desde = _fecha(desde, m.cierre.index)
    _comprobar(velas, m, ejecucion, jefe.stop is not None, desde)

    primero = int(m.cierre.index.searchsorted(desde))
    caja = m.caja.to_numpy(float)
    financiacion = (m.exceso - m.cierre.pct_change().fillna(0.0)).to_numpy(float)
    plazo = m.dias.to_numpy(float) / 365
    mensajero, broker, contable = Mensajero(velas), Broker(m.coste), Contable(capital)
    pendiente, cierre_ayer, capital_ayer, gastos_ayer, filas = None, np.nan, capital, 0.0, []

    for t in range(len(velas)):
        vela = mensajero.siguiente()
        if t >= primero:
            pos = contable.fraccion(cierre_ayer)
            if t:                                                                 # 1. la noche
                recargo = m.recargo + (m.prestamo if contable.unidades < 0 else 0.0)
                contable.pasar_la_noche(cierre_ayer, caja[t], financiacion[t], recargo * plazo[t])
            if pendiente is not None:                                             # 2. la apertura
                broker.ejecutar(pendiente, vela.apertura, vela.fecha, contable)
                pendiente = None
            if ejecucion == "apertura":
                pos = contable.fraccion(vela.apertura)
            if broker.vigilar_stop(jefe.precio_stop(contable), vela, contable):   # 3. durante el día
                jefe.ha_saltado_el_stop(contable.operaciones[-1])
            hoy = contable.capital(vela.cierre)                                   # 4. el cierre
            if hoy <= 0:
                raise RuntimeError(f"Cuenta a cero el {vela.fecha.date()}")
            filas.append((vela.fecha, pos, (contable.gastos - gastos_ayer) / capital_ayer, hoy / capital_ayer - 1, hoy))
            capital_ayer, gastos_ayer = hoy, contable.gastos
        if t >= primero - 1:                                                      # la decisión para mañana
            opinion = analista.opinar(mensajero.historia)
            orden = jefe.decidir(opinion, mensajero.historia, contable.fraccion(vela.cierre))
            if ejecucion == "apertura":
                pendiente = orden
            elif orden is not None:
                broker.ejecutar(orden, vela.cierre, vela.fecha, contable)
        cierre_ayer = vela.cierre

    d = pd.DataFrame(filas, columns=["fecha", "pos", "costes", "total", "capital"]).set_index("fecha")
    d.insert(2, "neto", d.total - m.caja.reindex(d.index))
    ops = pd.DataFrame([asdict(o) for o in contable.operaciones], columns=list(Operacion.__dataclass_fields__))
    return Resultado(d, ops)
