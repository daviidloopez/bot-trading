"""Simulador por eventos: procesa la historia vela a vela, como un robot en directo.

    MENSAJERO → ANALISTA → JEFE DE RIESGOS → BRÓKER → CONTABLE

Ejemplo:

    m = cargar_mercado("BTCEUR")
    r = simular(m, Analista(cruce_medias), JefeDeRiesgos(objetivo=1.0, stop=0.05), cargar_velas(m))
    r.diario, r.operaciones
"""
from src.engine.motor import Resultado, cargar_velas, simular
from src.engine.piezas import (Analista, AnalistaDeTabla, Broker, Contable, JefeDeRiesgos, Mensajero, Operacion, Orden,
                               SegundoAnalisis, Vela, medidor_simple)

__all__ = ["Analista", "AnalistaDeTabla", "Broker", "Contable", "JefeDeRiesgos", "Mensajero", "Operacion", "Orden",
           "Resultado", "SegundoAnalisis", "Vela", "cargar_velas", "medidor_simple", "simular"]
