# Protocolo de la ronda 2: predecir la volatilidad

> Escrito y guardado en Git **antes** de programar los modelos y de ver ningún resultado. Fecha: 22-12-2026.
> Continúa el [protocolo de la ronda 1](protocolo.md). El test (desde el 01-01-2025) sigue cerrado.

## 1. La pregunta

La ronda 1 mostró que el tamaño de los movimientos tiene memoria. Ahora: **¿qué filtro predice mejor la volatilidad de mañana, y
mejora de verdad a uno muy sencillo?** El objetivo es medir el riesgo, no ganar dinero.

**Hipótesis nula:** ningún modelo mejora a la media exponencial con factor 0,94 (la regla clásica de RiskMetrics).

## 2. Qué se predice y cómo se puntúa

- La volatilidad **no se puede observar**; solo se ve el movimiento de cada día. Se usa el retorno al cuadrado como medida: muy ruidosa, pero sin sesgo.
- Puntuación: **QLIKE** = ln(h) + r²/h, donde h es la varianza predicha. Menos es mejor. Es una de las funciones que ordena bien los modelos aunque la medida tenga ruido (Patton, 2011).
- Plazo principal: 1 día. Secundario: media de los 21 días siguientes (informativo).

## 3. Los modelos (lista cerrada)

| Modelo | Qué es | EURUSD | BTC | Nasdaq |
|---|---|---|---|---|
| Constante | Media de toda la historia pasada | ✓ | ✓ | ✓ |
| Media de 20 | Filtro FIR | ✓ | ✓ | ✓ |
| **EMA 0,94** | Filtro IIR fijo. **La referencia** | ✓ | ✓ | ✓ |
| EMA ajustada | Igual, con el factor estimado | ✓ | ✓ | ✓ |
| GARCH(1,1) | IIR que además vuelve a un nivel medio | ✓ | ✓ | ✓ |
| GJR-GARCH | GARCH que reacciona distinto a subidas y bajadas | ✓ | ✓ | ✓ |
| HAR | Suma ponderada de las medias de un día, una semana y un mes | ✓ | ✓ | ✓ |
| HAR intradía | HAR con una medida más fina: velas de 1 h en BTC; máximo y mínimo del día en Nasdaq | — | ✓ | ✓ |
| LightGBM | Aprende a corregir la EMA 0,94 | ✓ | ✓ | ✓ |
| Combinación | Media geométrica de EMA ajustada, GJR y HAR (intradía si hay) | ✓ | ✓ | ✓ |

- Los parámetros se estiman minimizando la misma QLIKE y se reajustan **cada enero solo con años anteriores**.
- LightGBM usa parámetros fijos, sin buscar los mejores.
- Evaluación: EURUSD 2003-2024, Nasdaq 1990-2024 y BTC 2019-2024 (las velas horarias empiezan en 2016).

## 4. Qué hace falta para decir que un modelo mejora a la EMA 0,94

| # | Criterio |
|---|---|
| V1 | QLIKE menor, con p < 0,05 en el test de Diebold-Mariano, **corregido por Holm** contando todos los modelos y los tres activos |
| V2 | QLIKE menor en al menos 3 de 4 subperiodos iguales |

## 5. ¿Sirve para algo? (informativo)

- **Medida del riesgo (VaR):** decir cada día "mañana no perderé más de X, salvo 1 de cada 100 veces" y contar cuántas veces falla. Se comprueba el número de fallos (Kupiec) y que no vengan en rachas (Christoffersen). Con campana normal y con la distribución real de los errores pasados.
- **Control de ganancia:** dividir cada movimiento entre la volatilidad predicha debería dejar un ruido de nivel constante.

## 6. Qué se espera encontrar

Se apunta para comprobar después si se cumple. Según lo publicado: en EURUSD, mejoras pequeñas o ninguna; en Nasdaq, ventaja del GJR; en Bitcoin, ventaja del HAR intradía; y LightGBM sin ventaja clara.

## 7. Límites conocidos

- Con datos tan ruidosos, mejoras pequeñas pueden no ser significativas, sobre todo en BTC (6 años).
- Mejorar la predicción del riesgo **no** implica ganar más dinero.
- El máximo y mínimo del día en el Nasdaq no ven el salto entre el cierre y la apertura siguiente.

---

# Adenda: réplica en otros mercados

> Escrita **después** de ver los resultados de los tres activos y **antes** de calcular nada en los mercados de abajo.

En el Nasdaq cumplen V1 y V2 cuatro modelos: HAR intradía, LightGBM, Combinación y GJR-GARCH. En EURUSD, la EMA ajustada. En BTC, ninguno.

**Réplica:** los cuatro modelos del Nasdaq, sin cambiar nada, en S&P 500, Russell 2000, DAX, FTSE 100, Nikkei 225 y Hang Seng. Datos desde 1985
(o desde el primer año en que al menos el 99 % de los días tienen máximo distinto del mínimo) hasta 2024; se evalúa a partir del quinto año.

**Un modelo se mantiene si** mejora a la EMA 0,94 con p < 0,05, corregido por Holm contando las 24 comparaciones, en **al menos 4 de los 6** mercados.

**Diagnósticos (informativos):** si LightGBM mejora al HAR intradía; cómo cambia el sesgo del HAR intradía por décadas; y si el resultado de BTC depende de marzo de 2020.
