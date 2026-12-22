# Protocolo de la ronda 4: ¿aporta algo Kronos?

> Escrito y guardado en Git **antes** de ejecutar el modelo. Fecha: 22-12-2026. El test (desde el 01-01-2025) sigue cerrado.

## 1. La pregunta

Kronos es un modelo de IA preentrenado con más de 12.000 millones de velas. **¿Predice la volatilidad de Bitcoin mejor que una fórmula con cuatro números?**

En su artículo se compara con ARCH y GARCH, pero no aparece el HAR, que en nuestra ronda 2 fue el mejor en BTC. Esa es la comparación que falta.

## 2. Diseño

- **Modelo:** Kronos-small (24,7 millones de parámetros), pesos y código oficiales en versiones fijas, sin reentrenar.
- **Tarea:** cada día a las 00:00 UTC recibe las 488 velas horarias anteriores de BTC/EUR (Bitstamp) y genera las 24 siguientes. El máximo del modelo son 512.
- **Lo que se puntúa:** la varianza del día, suma de los 24 retornos horarios al cuadrado. Es la definición del propio artículo.
- **Periodo que cuenta: del 01-07-2024 al 31-12-2024 (184 días).** Kronos se entrenó con datos hasta junio de 2024; antes de esa fecha podría haber visto las respuestas.

| Predictor | Qué es |
|---|---|
| **Kronos ×30** (principal) | Media de la varianza de 30 futuros simulados, con los ajustes del artículo para volatilidad (temperatura 0,9 y top-p 0,9) |
| **Kronos ×30 calibrado** (principal) | Igual, multiplicado por un factor que corrige si se queda corto o largo. Usa solo días anteriores |
| Kronos ×1 | Un solo futuro, que es lo que usa el artículo (informativo) |
| **HAR** (el rival) | Medias de 1, 7 y 30 días, ajustado con datos hasta junio de 2024 y después congelado |
| EMA 0,94, últimas 24 h, y media de las mismas 488 horas | Referencias sencillas |

**Detalle de cálculo, fijado antes de ejecutar:** en los futuros de Kronos se suman los 23 retornos entre velas generadas, como en la fórmula del artículo, y se multiplica
por 24/23. El salto entre la última vela real y la primera generada no se cuenta, porque mezcla un precio real con uno reconstruido por el modelo.

El factor de calibración se calcula con los días de 2024 anteriores a cada predicción. Incluye meses que Kronos pudo ver, pero solo se usa para la escala.

## 3. Qué hace falta para decir que Kronos aporta algo

Que alguna de las dos versiones principales tenga menor QLIKE que el HAR en el periodo que cuenta, con p < 0,05 (Diebold-Mariano, corregido por Holm contando las dos).
Si el HAR es mejor con p < 0,05, se dirá que Kronos es peor. En otro caso, **empate no resuelto**.

## 4. Informativo, sin conclusiones firmes

- **¿Recuerda lo que vio?** Se compara su desventaja o ventaja frente al HAR en enero-junio (pudo verlo) y en julio-diciembre (no pudo).
- **Dirección:** cuántas veces acierta el signo del día. Con 184 días, el margen es de ±7 puntos: un 55 % no significaría nada.
- MAE y R², las medidas del artículo.

## 5. Límites conocidos

- 184 días y un solo activo. Es una prueba pequeña.
- BTC/EUR en Bitstamp puede no ser igual que las series con las que se entrenó (el artículo cita contratos de Binance).
- Solo la versión pequeña del modelo y sin reentrenarlo para esta tarea.

## 6. Qué se espera encontrar

Que Kronos ×30 se quede corto, porque el top-p recorta los movimientos extremos. Que calibrado se acerque a la EMA sin batir al HAR. Y que en dirección acierte como una moneda.
