"""Las cinco piezas del simulador por eventos. Cada una hace solo su trabajo.

| Pieza         | Nombre habitual | Qué hace                              | Qué no puede hacer    |
|---------------|-----------------|---------------------------------------|-----------------------|
| Mensajero     | DataFeed        | Trae la vela del día                  | Enseñar la de mañana  |
| Analista      | Strategy        | Opina: comprar, vender o esperar      | Tocar el dinero       |
| JefeDeRiesgos | RiskManager     | Decide cuánto, y puede decir que no   | Adivinar el precio    |
| Broker        | Broker          | Ejecuta la orden y cobra su comisión  | Opinar                |
| Contable      | Portfolio       | Apunta cuánto dinero queda            | Dar órdenes           |
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.signal import lfilter


@dataclass(frozen=True)
class Vela:
    fecha: pd.Timestamp
    apertura: float
    maximo: float
    minimo: float
    cierre: float


@dataclass(frozen=True)
class Orden:
    fraccion: float     # parte del capital que se quiere tener invertida, de -1 (corto) a 1 (todo comprado)
    motivo: str         # "señal" (cambia la opinión), "ajuste" (solo la cantidad) o "reentrada" (tras un stop)


@dataclass(frozen=True)
class Operacion:
    fecha: pd.Timestamp
    motivo: str         # "señal", "ajuste", "reentrada" o "stop"
    unidades: float     # compradas (+) o vendidas (-)
    precio: float
    comision: float


# ------------------------------------------------------------ 1. Mensajero
class Mensajero:
    """Entrega las velas de una en una. `historia` solo llega hasta la última entregada."""

    def __init__(self, velas: pd.DataFrame):
        self._fechas = velas.index
        self._datos = velas[["open", "high", "low", "close"]].to_numpy(float)
        self._cierres = velas["close"].astype(float)
        self._t = -1
        self._historia = self._cierres.iloc[:0]

    def siguiente(self) -> Vela | None:
        if self._t + 1 >= len(self._fechas):
            return None
        self._t += 1
        self._historia = self._cierres.iloc[:self._t + 1]
        return Vela(self._fechas[self._t], *self._datos[self._t])

    @property
    def historia(self) -> pd.Series:
        return self._historia


# ------------------------------------------------------------ 2. Analista
class Analista:
    """Envuelve una estrategia de `src/strategies`: cada día le enseña solo el pasado y lee su última opinión."""

    def __init__(self, estrategia):
        self.estrategia = estrategia

    def opinar(self, historia: pd.Series) -> float:
        return float(self.estrategia(historia).iloc[-1])


class AnalistaDeTabla(Analista):
    """Lee opiniones ya calculadas. Mucho más rápido, pero hay que fiarse de que la tabla no mira el futuro."""

    def __init__(self, posicion: pd.Series):
        self.opiniones = dict(zip(posicion.index, posicion.to_numpy(float)))

    def opinar(self, historia: pd.Series) -> float:
        return self.opiniones[historia.index[-1]]


# ------------------------------------------------------------ 3. Jefe de riesgos
def medidor_simple(historia: pd.Series, lam: float = 0.94) -> float:
    """Movimiento típico esperado para mañana, en %: 94 % de lo que se pensaba + 6 % de lo que acaba de pasar."""
    if len(historia) < 22:
        return np.inf                                     # sin datos para medir el riesgo no se invierte
    r2 = (100 * np.diff(np.log(historia.to_numpy()[-500:]))) ** 2      # con 500 velas, lo anterior ya no pesa
    inicio = r2[:20].mean()
    h, _ = lfilter([1 - lam], [1.0, -lam], r2[20:], zi=[lam * inicio])
    return float(np.sqrt(max(h[-1], 1e-12)))


class SegundoAnalisis:
    """Tras saltar el límite de pérdidas, decide cada día si volver, esperar o darlo por fallo.

    La estrategia tiene que seguir opinando lo mismo (de eso se ocupa el jefe de riesgos) y además:
    recuperacion: el cierre se ha alejado del peor cierre desde la venta más de estos movimientos típicos.
    calma:        el medidor ha bajado al menos esto desde su máximo desde la venta (0.1 = 10 %).
    paciencia:    sesiones que espera antes de darlo por fallo.
    """

    def __init__(self, recuperacion: float = 2.0, calma: float = 0.1, paciencia: int = 60, medidor=medidor_simple):
        self.recuperacion, self.calma, self.paciencia, self.medidor = recuperacion, calma, paciencia, medidor

    def empezar(self, sentido: float):
        """Acaba de saltar el límite. sentido: 1 si se había comprado, -1 si se estaba en corto."""
        self.sentido, self.peor, self.maximo, self.dias = sentido, None, 0.0, -1

    def responder(self, historia: pd.Series) -> str:
        cierre, mueve = float(historia.iloc[-1]), self.medidor(historia)
        self.dias += 1
        self.maximo = max(self.maximo, mueve)
        self.peor = cierre if self.peor is None else self.sentido * min(self.sentido * self.peor, self.sentido * cierre)
        if self.dias == 0:                                # el mismo día de la venta no se analiza
            return "esperar"
        if self.dias > self.paciencia:
            return "fallo"
        recuperado = self.sentido * (cierre / self.peor - 1) * 100 >= self.recuperacion * mueve
        calmado = mueve <= (1 - self.calma) * self.maximo
        return "entrar" if recuperado and calmado else "esperar"


class JefeDeRiesgos:
    """Convierte la opinión en una cantidad de dinero.

    objetivo: cuánto debe moverse la cuenta en un día normal, en %. None = obedecer al analista sin más.
    banda:    mira la cantidad todos los días, pero solo la toca si se ha desviado más que esto (0.2 = 20 %).
    stop:     pérdida desde el precio medio de compra a la que se cierra todo (0.02 = 2 %). None = sin límite.
    stop_movimientos: lo mismo, pero medido en movimientos típicos del día en que se decide la compra (5 = cinco veces lo
              que suele moverse ese mercado en un día). Así el límite se adapta a cada mercado.
    tras_stop: qué hacer si salta el stop y el analista sigue opinando lo mismo:
              "esperar" = no volver hasta que cambie de opinión; "entrar" = volver al día siguiente;
              "recupera" (por defecto) = volver cuando un cierre posterior mejore el precio al que se vendió;
              o un SegundoAnalisis.
    medidor:  función que recibe los cierres hasta hoy y devuelve el movimiento típico esperado mañana, en %.

    Nunca pide más dinero del que hay. En cortos, la posición puede pasar algo de -1 entre ajuste y ajuste si el
    precio sube, porque baja el capital: la banda es lo que lo limita.
    """

    def __init__(self, objetivo: float | None = None, banda: float = 0.2, stop: float | None = None, medidor=medidor_simple,
                 tras_stop: "str | SegundoAnalisis" = "recupera", stop_movimientos: float | None = None):
        if objetivo is not None and objetivo <= 0 or banda < 0 or stop is not None and not 0 < stop < 1:
            raise ValueError("Límites de riesgo sin sentido")
        if stop_movimientos is not None and (stop is not None or stop_movimientos <= 0):
            raise ValueError("Elige un solo límite de pérdidas, y mayor que cero")
        if not isinstance(tras_stop, SegundoAnalisis) and tras_stop not in ("esperar", "entrar", "recupera"):
            raise ValueError("tras_stop debe ser 'esperar', 'entrar', 'recupera' o un SegundoAnalisis")
        self.stop_movimientos = stop_movimientos
        self.objetivo, self.banda, self.stop, self.medidor, self.tras_stop = objetivo, banda, stop, medidor, tras_stop
        self.empezar()

    def empezar(self):
        """Olvida lo anterior: cada simulación parte de cero."""
        self._opinion, self._vetado = 0.0, False
        self._salida, self._recien = None, False          # precio y sentido del último stop; ¿ha sido hoy?
        self._distancia = self.stop                       # pérdida, en tanto por uno, a la que se cierra todo

    @property
    def con_stop(self) -> bool:
        return self.stop is not None or self.stop_movimientos is not None

    def decidir(self, opinion: float, historia: pd.Series, actual: float) -> Orden | None:
        """`actual` es la parte del capital invertida ahora mismo. Devuelve None si no hay que tocar nada."""
        if not abs(opinion) <= 1 + 1e-9:                  # también descarta los NaN
            raise ValueError(f"Opinión no válida: {opinion}")
        cambia, self._opinion = opinion != self._opinion, opinion
        if cambia:
            self._vetado, self._salida = False, None
        elif self._vetado and isinstance(self.tras_stop, SegundoAnalisis):
            if self._recien:
                self.tras_stop.empezar(self._salida[1])
            self._vetado = self.tras_stop.responder(historia) != "entrar"
        elif self._vetado and self.tras_stop == "recupera" and not self._recien:
            precio, sentido = self._salida
            self._vetado = (historia.iloc[-1] - precio) * sentido <= 0
        self._recien = False
        if self._vetado:
            return None
        fraccion = opinion
        if self.objetivo is not None and opinion:
            fraccion *= min(1.0, self.objetivo / self.medidor(historia))
        if fraccion == actual:
            return None
        if self.stop_movimientos is not None and (cambia or not actual) and fraccion:
            self._distancia = min(0.9, self.stop_movimientos * self.medidor(historia) / 100)
        if cambia or not actual:                          # sin nada comprado: o es la primera vez, o vuelve tras un stop
            return Orden(fraccion, "reentrada" if self._salida else "señal")
        return Orden(fraccion, "ajuste") if abs(fraccion - actual) > self.banda * abs(actual) else None

    def precio_stop(self, contable: "Contable") -> float | None:
        if self._distancia is None or not contable.unidades:
            return None
        return contable.precio_medio * (1 - self._distancia * np.sign(contable.unidades))

    def ha_saltado_el_stop(self, venta: Operacion):
        self._vetado, self._recien = self.tras_stop != "entrar", True
        self._salida = (venta.precio, -np.sign(venta.unidades))


# ------------------------------------------------------------ 4. Bróker
class Broker:
    """Ejecuta y cobra. `coste` reúne comisión, medio spread y deslizamiento, en tanto por uno del dinero movido."""

    def __init__(self, coste: float):
        self.coste = coste

    def ejecutar(self, orden: Orden, precio: float, fecha, contable: "Contable"):
        c, capital, valor = self.coste, contable.capital(precio), contable.unidades * precio
        # La comisión sale del mismo dinero: se busca V tal que V = fraccion·(capital - c·|V - valor|)
        d = np.sign(orden.fraccion * capital - valor)
        nuevo = orden.fraccion * (capital + c * d * valor) / (1 + orden.fraccion * c * d)
        self._operar(nuevo / precio - contable.unidades, precio, orden.motivo, fecha, contable)

    def vigilar_stop(self, limite: float | None, vela: Vela, contable: "Contable") -> bool:
        """Cierra la posición si la vela toca el límite. Si el día ya abre más allá, se vende a la apertura: peor."""
        if limite is None or not contable.unidades:
            return False
        largo = contable.unidades > 0
        if (vela.minimo > limite) if largo else (vela.maximo < limite):
            return False
        precio = min(vela.apertura, limite) if largo else max(vela.apertura, limite)
        self._operar(-contable.unidades, precio, "stop", vela.fecha, contable)
        return True

    def _operar(self, unidades, precio, motivo, fecha, contable):
        if unidades:
            contable.apuntar(Operacion(fecha, motivo, unidades, precio, self.coste * abs(unidades) * precio))


# ------------------------------------------------------------ 5. Contable
class Contable:
    """Lleva el efectivo, las unidades compradas y el libro de operaciones."""

    def __init__(self, capital: float):
        self.efectivo, self.unidades, self.precio_medio = float(capital), 0.0, np.nan
        self.operaciones: list[Operacion] = []
        self.gastos = 0.0                                 # comisiones y recargos acumulados

    def capital(self, precio: float) -> float:
        return self.efectivo + self.unidades * precio

    def fraccion(self, precio: float) -> float:
        return self.unidades * precio / self.capital(precio) if self.unidades else 0.0

    def pasar_la_noche(self, cierre: float, interes: float, financiacion: float, recargo: float):
        """Intereses desde el cierre anterior: del capital, de financiar la posición y los recargos del bróker."""
        valor = self.unidades * cierre
        self.efectivo += interes * self.capital(cierre) + financiacion * valor - recargo * abs(valor)
        self.gastos += recargo * abs(valor)

    def apuntar(self, op: Operacion):
        antes, despues = self.unidades, self.unidades + op.unidades
        if abs(despues) < 1e-12 * max(abs(antes), 1.0):
            despues = 0.0
        if not despues:
            self.precio_medio = np.nan
        elif antes * despues <= 0:                        # posición nueva o dada la vuelta
            self.precio_medio = op.precio
        elif abs(despues) > abs(antes):                   # ampliar: media ponderada. Reducir no la cambia
            self.precio_medio = (antes * self.precio_medio + op.unidades * op.precio) / despues
        self.efectivo -= op.unidades * op.precio + op.comision
        self.unidades = despues
        self.gastos += op.comision
        self.operaciones.append(op)
