"""Varios mercados con un solo monedero.

Cada mercado tiene su analista y una parte del dinero reservada, más pequeña cuanto más se mueve: así todos aportan un riesgo
parecido. Si un analista dice "fuera", su parte se queda guardada; no se reparte entre los demás, porque eso subiría el riesgo.

    r = simular_cartera({"NDX": (m1, analista1, velas1), "BTCEUR": (m2, analista2, velas2)})

Cada mercado sigue su calendario: Bitcoin cotiza los fines de semana y la bolsa no. Las posiciones en otra moneda se
suponen con el cambio cubierto: cuenta lo que rinde cada mercado por encima de su propia caja.
"""
from dataclasses import asdict

import numpy as np
import pandas as pd

from src.backtest_vec import Mercado
from src.data import cargar
from src.engine.motor import Resultado, _comprobar, _fecha
from src.engine.piezas import Mensajero, Operacion, medidor_simple


class JefeDeCartera:
    """Reparte por riesgo y solo toca un mercado si su cantidad se ha desviado más que `banda`.

    Excepción: si un corto sale mal, la posición crece mientras el capital baja, y la suma puede pasar del dinero que hay.
    En ese caso se recorta sin esperar a la banda (con un 1 % de margen, para no pagar comisión por céntimos).

    tope: máximo del capital en un solo mercado. Lo que sobra se guarda; no pasa a los demás.
    por_riesgo: False reparte a partes iguales. Solo sirve para comparar.
    medidores: mercados con un medidor propio -> tabla con lo que esperaba cada día, al cerrar, para la sesión siguiente (en %).
    """

    MARGEN = 0.01

    def __init__(self, banda: float = 0.2, tope: float = 0.4, medidor=medidor_simple, por_riesgo: bool = True,
                 medidores: dict[str, pd.Series] | None = None):
        if banda < 0 or not 0 < tope <= 1:
            raise ValueError("Límites de riesgo sin sentido")
        self.banda, self.tope, self.medidor, self.por_riesgo, self.medidores = banda, tope, medidor, por_riesgo, medidores or {}
        self.empezar({})

    def empezar(self, dias_anio: dict[str, int]):
        self.dias_anio, self._opinion, self._mueve = dias_anio, dict.fromkeys(dias_anio, 0.0), dict.fromkeys(dias_anio, np.inf)

    def ver(self, nombre: str, historia: pd.Series):
        """Un mercado ha cerrado: se actualiza cuánto se mueve, en la misma escala anual para todos."""
        if nombre in self.medidores:                          # si falta el día, da error: mejor parar que medir mal sin saberlo
            mueve = float(self.medidores[nombre].loc[historia.index[-1]])
            mueve = np.inf if np.isnan(mueve) else mueve      # todavía sin historia: no se invierte
        else:
            mueve = self.medidor(historia)
        mueve *= np.sqrt(self.dias_anio[nombre])
        self._mueve[nombre] = mueve if self.por_riesgo or not np.isfinite(mueve) else 1.0

    def partes(self) -> dict[str, float]:
        """Parte del dinero reservada a cada mercado, sin pasar del tope. Un mercado sin historia suficiente no cuenta todavía."""
        inversa = {n: 1 / x for n, x in self._mueve.items()}
        total = sum(inversa.values())
        return {n: min(self.tope, x / total) if total else 0.0 for n, x in inversa.items()}

    def decidir(self, nombre: str, opinion: float, actual: float, ocupado: float = 0.0) -> tuple[float, str] | None:
        """(parte del capital que se quiere tener, motivo), o None si no hay que tocar nada.

        actual: parte del capital en este mercado ahora. ocupado: la de todos los mercados juntos, sin signo.
        """
        if not abs(opinion) <= 1 + 1e-9:
            raise ValueError(f"Opinión no válida en {nombre}: {opinion}")
        cambia, self._opinion[nombre] = opinion != self._opinion[nombre], opinion
        deseada = opinion * self.partes()[nombre]
        recortar = ocupado > 1 + self.MARGEN and abs(actual) > abs(deseada)
        if deseada == actual or not (cambia or recortar or abs(deseada - actual) > self.banda * abs(actual)):
            return None
        return deseada, "señal" if cambia else "ajuste"


class Monedero:
    """El contable de la cartera: un solo efectivo y las unidades de cada mercado."""

    def __init__(self, capital: float, costes: dict[str, float]):
        self.efectivo, self.costes, self.gastos = float(capital), costes, 0.0
        self.unidades, self.precios = dict.fromkeys(costes, 0.0), dict.fromkeys(costes, 0.0)
        self.operaciones: list[dict] = []

    def valor(self, nombre: str) -> float:
        return self.unidades[nombre] * self.precios[nombre]

    @property
    def capital(self) -> float:
        return self.efectivo + sum(map(self.valor, self.unidades))

    def fraccion(self, nombre: str) -> float:
        return self.valor(nombre) / self.capital

    def ejecutar(self, nombre: str, fraccion: float, motivo: str, fecha):
        """Compra o vende hasta tener `fraccion` del capital, sin pasar nunca del dinero que hay."""
        c, capital, valor, precio = self.costes[nombre], self.capital, self.valor(nombre), self.precios[nombre]
        d = np.sign(fraccion * capital - valor)
        nuevo = fraccion * (capital + c * d * valor) / (1 + fraccion * c * d)          # la comisión sale del mismo dinero
        ocupado = sum(abs(self.valor(n)) for n in self.unidades if n != nombre)
        tope = max(0.0, (capital - ocupado + c * abs(valor)) / (1 + c))
        if abs(nuevo) > max(tope, abs(valor)):
            nuevo = np.sign(nuevo) * max(tope, abs(valor) if nuevo * valor > 0 else 0.0)
        unidades = nuevo / precio - self.unidades[nombre]
        if not unidades:
            return
        comision = c * abs(unidades) * precio
        self.efectivo -= unidades * precio + comision
        self.unidades[nombre] = nuevo / precio
        self.gastos += comision
        self.operaciones.append({"mercado": nombre} | asdict(Operacion(fecha, motivo, unidades, precio, comision)))


def interes_euros(fechas: pd.DatetimeIndex, euribor: pd.Series | None = None) -> pd.Series:
    """Interés de cada periodo del dinero guardado: euríbor a 3 meses, con el último dato ya publicado."""
    t = (cargar("EURIBOR3M").close if euribor is None else euribor).shift(1)
    t = t.reindex(fechas.union(t.index)).ffill().reindex(fechas).shift(1).fillna(0.0)
    return t / 100 * fechas.to_series().diff().dt.days.fillna(0) / 365


def simular_cartera(mercados: dict[str, tuple[Mercado, object, pd.DataFrame]], jefe: JefeDeCartera | None = None,
                    caja: pd.Series | None = None, capital: float = 1000.0, desde=None, entrada: dict | None = None) -> Resultado:
    """Simula día a día. Se decide al cierre y cada orden se ejecuta en la siguiente apertura de SU mercado.

    mercados: nombre -> (mercado, analista, velas). Si solo hay un precio por día (EURUSD del BCE), se ejecuta a ese precio al día siguiente.
    caja:     interés de cada fecha para el dinero guardado. Por defecto, el euríbor.
    entrada:  nombre -> primer día en que ese mercado cuenta. Hasta entonces no tiene parte reservada.
    """
    jefe = jefe or JefeDeCartera()
    jefe.empezar({n: m.dias_anio for n, (m, *_) in mercados.items()})
    fechas = pd.DatetimeIndex(sorted(set().union(*(m.cierre.index for m, *_ in mercados.values()))))
    desde = _fecha(desde, fechas)
    entrada = {n: _fecha(f, fechas) for n, f in (entrada or {}).items()}
    caja = (interes_euros(fechas) if caja is None else caja.reindex(fechas).fillna(0.0)).to_numpy(float)
    piezas = {}
    for n, (m, analista, velas) in mercados.items():
        if velas[["open", "high", "low"]].isna().all().all():
            velas = velas.assign(open=velas.close, high=velas.close, low=velas.close)
        _comprobar(velas, m, "apertura", False, desde)
        financiacion = (m.exceso - m.cierre.pct_change().fillna(0.0)).to_numpy(float)
        piezas[n] = (m, analista, Mensajero(velas), financiacion, m.dias.to_numpy(float) / 365, set(m.cierre.index))
    monedero, pendientes = Monedero(capital, {n: m.coste for n, (m, *_) in mercados.items()}), {}
    contador, filas, ayer, gastos_ayer = dict.fromkeys(piezas, -1), [], capital, 0.0
    primero = int(fechas.searchsorted(desde))

    for t, fecha in enumerate(fechas):
        velas = {}
        for n, (*_, dias) in piezas.items():
            if fecha in dias:
                velas[n] = piezas[n][2].siguiente()
                contador[n] += 1
        if t >= primero:
            monedero.efectivo += caja[t] * monedero.capital                                  # 1. la noche
            for n in velas:
                m, _, _, financiacion, plazo, _ = piezas[n]
                valor, k = monedero.valor(n), contador[n]
                recargo = (m.recargo + (m.prestamo if valor < 0 else 0.0)) * plazo[k] * abs(valor)
                monedero.efectivo += financiacion[k] * valor - recargo
                monedero.gastos += recargo
            for n, v in velas.items():                                                       # 2. las aperturas
                monedero.precios[n] = v.apertura
            hoy = [(n, *pendientes.pop(n)) for n in velas if n in pendientes]
            for n, fraccion, motivo in sorted(hoy, key=lambda o: abs(o[1]) - abs(monedero.fraccion(o[0]))):    # primero, las que liberan dinero
                monedero.ejecutar(n, fraccion, motivo, fecha)
        for n, v in velas.items():                                                           # 3. los cierres
            monedero.precios[n] = v.cierre
            if n not in entrada or fecha >= entrada[n]:
                jefe.ver(n, piezas[n][2].historia)
        if t >= primero:
            total = monedero.capital
            if total <= 0:
                raise RuntimeError(f"Cuenta a cero el {fecha.date()}")
            filas.append((fecha, total, total / ayer - 1, (monedero.gastos - gastos_ayer) / ayer, *(monedero.fraccion(n) for n in piezas)))
            ayer, gastos_ayer = total, monedero.gastos
        if t >= primero - 1:                                                                 # 4. las decisiones para mañana
            ocupado = sum(abs(monedero.fraccion(n)) for n in piezas)
            for n in velas:
                if n in entrada and fecha < entrada[n]:
                    continue
                orden = jefe.decidir(n, piezas[n][1].opinar(piezas[n][2].historia), monedero.fraccion(n), ocupado)
                if orden is None:
                    pendientes.pop(n, None)
                else:
                    pendientes[n] = orden

    d = pd.DataFrame(filas, columns=["fecha", "capital", "total", "costes", *piezas]).set_index("fecha")
    d.insert(2, "neto", d.total - caja[primero:])
    d["pos"] = d[list(piezas)].abs().sum(axis=1)
    d["guardado"] = 1 - d.pos
    return Resultado(d, pd.DataFrame(monedero.operaciones, columns=["mercado", *Operacion.__dataclass_fields__]))
