"""Dos redes neuronales pequeñas para la ronda 8. Solo necesita numpy y torch (entorno .venv-kronos).

Una neurona suma sus entradas con pesos y pasa el resultado por una curva. Entrenar es: predecir, medir el error, calcular
cuánto contribuyó cada peso (retropropagación) y moverlos un poco en la dirección que lo reduce. Y repetir.
"""
import numpy as np
import torch
from torch import nn

torch.set_num_threads(1)                    # un hilo por proceso: el reparto lo hace el script


class Densa(nn.Module):
    """Los 12 datos de la semana entran a la vez."""
    ritmo, vueltas, paciencia = 1e-3, 40, 5

    def __init__(self, entradas: int = 12):
        super().__init__()
        self.capas = nn.Sequential(nn.Linear(entradas, 32), nn.ReLU(), nn.Dropout(0.2), nn.Linear(32, 16), nn.ReLU(), nn.Dropout(0.2), nn.Linear(16, 1))

    def forward(self, x):
        return self.capas(x).squeeze(1)


class Memoria(nn.Module):
    """LSTM: lee los días uno a uno y lleva 16 números de memoria. En cada paso decide qué olvida, qué apunta y qué enseña."""
    ritmo, vueltas, paciencia = 2e-3, 12, 3

    def __init__(self, entradas: int = 2, memoria: int = 16):
        super().__init__()
        self.lstm, self.apagado, self.salida = nn.LSTM(entradas, memoria, batch_first=True), nn.Dropout(0.2), nn.Linear(memoria, 1)

    def forward(self, x):
        return self.salida(self.apagado(self.lstm(x)[0][:, -1])).squeeze(1)


def separar(semana: np.ndarray, sale: np.ndarray, sabe: np.ndarray, parte: float = 0.15):
    """Estudio y vigilancia, en orden: se vigila con las últimas semanas y no se estudia nada que se resuelva dentro de ellas."""
    semanas = np.unique(semana[sabe])
    corte = semanas[int(len(semanas) * (1 - parte))]
    return sabe & (sale < corte), sabe & (semana >= corte)


def entrenar(tipo, X: np.ndarray, y: np.ndarray, estudia: np.ndarray, vigila: np.ndarray, semilla: int = 0):
    """Entrena una red y devuelve una función que da probabilidades. Se queda con la mejor vuelta según la vigilancia."""
    torch.manual_seed(semilla)
    ejes = tuple(range(X.ndim - 1))
    media, desvio = X[estudia].mean(axis=ejes), X[estudia].std(axis=ejes) + 1e-9          # solo con lo que estudia

    def preparar(Z):
        return torch.tensor(np.clip((Z - media) / desvio, -5, 5), dtype=torch.float32)
    red, falla = tipo(X.shape[-1]), nn.BCEWithLogitsLoss()
    paso = torch.optim.AdamW(red.parameters(), lr=tipo.ritmo, weight_decay=0.01)
    A, B, C, D = preparar(X[estudia]), torch.tensor(y[estudia], dtype=torch.float32), preparar(X[vigila]), torch.tensor(y[vigila], dtype=torch.float32)
    mejor, guardado, espera = np.inf, None, 0
    for _ in range(tipo.vueltas):
        red.train()
        for i in torch.randperm(len(A)).split(512):
            paso.zero_grad()
            falla(red(A[i]), B[i]).backward()                       # retropropagación
            paso.step()
        red.eval()
        with torch.no_grad():
            error = falla(red(C), D).item()
        if error < mejor - 1e-6:
            mejor, guardado, espera = error, {k: v.clone() for k, v in red.state_dict().items()}, 0
        else:
            espera += 1
            if espera >= tipo.paciencia:
                break
    red.load_state_dict(guardado)

    def probabilidad(Z):
        with torch.no_grad():
            return torch.sigmoid(red(preparar(Z))).numpy().astype(float)
    return probabilidad


def predecir_bloque(datos: dict, y: np.ndarray, anio: int, tipo, semilla: int, anios: int = 2) -> tuple[np.ndarray, np.ndarray, float]:
    """Entrena con lo conocido el 1 de enero de `anio` y predice esos años: (filas, probabilidades, frecuencia vista)."""
    corte, fin = np.datetime64(f"{anio}-01-01"), np.datetime64(f"{anio + anios}-01-01")
    vale = np.isfinite(y)
    sabe, toca = vale & (datos["sale"] < corte), vale & (datos["semana"] >= corte) & (datos["semana"] < fin)
    X = datos["dias"] if tipo is Memoria else datos["semanales"]
    modelo = entrenar(tipo, X, y, *separar(datos["semana"], datos["sale"], sabe), semilla)
    return np.flatnonzero(toca), modelo(X[toca]), float(y[sabe].mean())
