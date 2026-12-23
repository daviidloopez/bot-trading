# Informe 6: ¿ayuda un límite de pérdidas con un segundo análisis?

*23-12-2026. Quinta ronda. Datos hasta el 31-12-2024; el test sigue cerrado. Reglas fijadas de antemano en [protocolo_ronda5.md](../experimentos/protocolo_ronda5.md).*

## En resumen

- **No demostrado.** Poner un límite de pérdidas y hacer un segundo análisis antes de volver mejora el Sharpe de 0,44 a 0,47, y solo en 15 de 29 mercados. No se distingue de la suerte.
- **Tampoco mejora con claridad a la regla sencilla** de volver cuando se recupera el precio de venta (0,45).
- **Volver a comprar al día siguiente sí empeora las cosas.** Es lo único que se ve con claridad, aunque no era una de las dos preguntas principales.
- **Consecuencia, decidida antes de mirar:** el robot no llevará límite de pérdidas por defecto.

![Cambio del Sharpe con cada regla](graficos/segundo_analisis.png)

## 1. La idea

Un límite de pérdidas (*stop*) vende cuando la caída llega a cierto punto. El problema viene después: la estrategia sigue diciendo "compra". ¿Se vuelve a entrar?

El **segundo análisis** hace tres preguntas cada día:
1. ¿Sigue la tendencia a favor?
2. ¿La recuperación supera el temblor normal de ese mercado?
3. ¿Se está calmando?

Con tres síes, vuelve. Si no, espera. A las 60 sesiones lo da por fallo.

## 2. Cómo se probó

Cruce de medias 50/200, solo comprando, en **29 mercados** (bolsa, bonos, materias primas, divisas y Bitcoin) desde 2001. El límite está a 5 movimientos típicos de cada
mercado, porque un 5 % es mucho en bonos y poco en Bitcoin. El límite saltó 287 veces.

Antes se pasó por mercados inventados:

| Mercado inventado | Veces que aprueba, de 8 |
|---|---|
| Precio al azar que sube de fondo | 0 |
| Tendencias fuertes que cambian de golpe | 7 |

El método detecta la mejora cuando la hay y es grande.

## 3. Resultado

| Regla | Sharpe | Cambio (intervalo del 95 %) | Mercados en los que mejora | Veces que salta |
|---|---|---|---|---|
| A. Sin límite | 0,44 | — | — | 0 |
| B. Esperar a una señal nueva | 0,51 | +0,07 (−0,09 a +0,23) | 18 de 29 | 218 |
| C. Volver al día siguiente | 0,39 | **−0,05 (−0,08 a −0,01)** | 8 de 29 | 338 |
| D. Volver si se recupera | 0,45 | +0,01 (−0,03 a +0,05) | 16 de 29 | 311 |
| **E. Segundo análisis** | 0,47 | +0,03 (−0,06 a +0,12) | 15 de 29 | 287 |

| Pregunta | p | p corregida | ¿Aprueba? |
|---|---|---|---|
| H1. ¿E mejora a no poner límite? | 0,27 | 0,50 | **No** |
| H2. ¿E mejora a la regla sencilla, D? | 0,25 | 0,50 | **No** |

La regla B tiene el mejor número, pero también el intervalo más ancho. Elegirla ahora sería escoger al ganador después de la carrera.

**Cambiar los ajustes no lo arregla.** Las ocho variantes del segundo análisis dan entre +0,02 y +0,07, siempre con intervalos que incluyen el cero.

## 4. ¿Al menos se sufre menos?

A igual riesgo, la peor caída de la cartera pasa del 26 % al 20 % con el segundo análisis. Parece mucho, pero es un solo episodio: marzo de 2020.
Mirando los mercados uno a uno, la caída es menor en 15 de 29: como lanzar una moneda. *(Este recuento se añadió después de ver el resultado.)*

## 5. ¿Por qué no ayuda más?

- **La estrategia ya tiene su propio límite.** El cruce de medias vende cuando la tendencia se rompe. Coincide con lo que publicaron Clare y otros sobre el S&P 500 ([informe 2](02_que_dice_la_literatura.md)).
- **Volver sale caro.** En marzo de 2023, con el fondo del S&P 500 (SPY, precio ajustado por dividendos), vendió a 362 y volvió a comprar a 382: pagó un 5 % más por lo mismo.
- **Volver sin mirar es lo peor:** se paga comisión y se repite la pérdida mientras el precio sigue cayendo.

## 6. Límites de esta prueba

- **Solo detecta mejoras grandes.** Con estos datos hace falta una mejora de Sharpe de alrededor de 0,12 para detectarla el 80 % de las veces. Una menor puede pasar desapercibida. "No demostrado" no es "no sirve".
- Una sola estrategia, y lenta. Con una más rápida, o sin señal de salida propia, podría ser distinto.
- Los fondos elegidos siguen existiendo hoy, y varios han subido mucho.
- Las 460 ventas y reentradas de la regla E se comprobaron con un cálculo independiente, sin errores.

Datos: [segundo_analisis.csv](segundo_analisis.csv) y [segundo_analisis.json](segundo_analisis.json). Código: `scripts/21_segundo_analisis.py`.
