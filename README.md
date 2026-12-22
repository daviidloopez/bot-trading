# bot-trading

Proyecto de aprendizaje sobre **estadística, probabilidad y procesado de señal** aplicados a los mercados.

> **Esto no es un bot rentable ni promete serlo.** No hay señales que copiar, ni consejos de inversión, ni dinero real.
> La pregunta no es "¿cómo gano dinero?", sino **"¿cómo sé si una estrategia funciona o si ha tenido suerte?"**.

Es el proyecto personal de un estudiante de ingeniería. Trata el trading como un problema de ingeniería: hay una señal con muchísimo ruido, un instrumento de medida que hay que calibrar y una hipótesis que hay que intentar tumbar.

## La idea

Se parte de la hipótesis nula: **el mercado es un paseo aleatorio y ninguna regla sencilla lo bate después de costes**. Todo el código existe para intentar rechazarla con honestidad:

- Los criterios para aprobar se escriben y se guardan en Git **antes** de ver los resultados.
- Siempre con costes, sin apalancamiento y comparando con comprar y mantener.
- Los datos de 2025 en adelante están **bajo llave**: no se ha evaluado nada con ellos. El medidor diario solo los lee como entrada.
- Se cuenta cuántas cosas se han probado, y se anotan también las que salen mal.

## Resultados

### Ronda 1: ¿hay estrategias que acierten el momento?

| Pregunta | Respuesta |
|---|---|
| ¿Cuántas estrategias de libro se probaron? | 43, sobre EURUSD, Bitcoin en euros y Nasdaq 100 |
| ¿Cuántas aprobaron los cinco criterios? | 1 |
| ¿Superó la prueba en otros mercados? | No |
| **¿Cuántas quedan en pie?** | **0** |

![Sharpe de las 43 pruebas con su margen de error](informes/graficos/sharpe_43_pruebas.png)

*Cada punto es una estrategia, con su intervalo del 95 %. La línea discontinua es comprar y mantener. LC = largos y cortos; SL = solo largos.*

No significa que "nada funcione". Con un solo activo, el método solo detecta ventajas grandes, y así se dice en el informe. Lo más útil que hemos aprendido:

1. **Los datos malos fabrican estrategias ganadoras.** El EURUSD gratuito de Yahoo tiene errores que hacen parecer rentable la reversión a la media. Con datos del Banco Central Europeo, la ventaja desaparece.
2. **Probar muchas cosas garantiza "descubrir" algo.** En un mercado simulado sin nada que encontrar, 11 estrategias dan una falsa alarma el 24 % de las veces si no se corrige.
3. **La dirección apenas se puede predecir; el tamaño de los movimientos, sí.** De ahí sale la segunda ronda.

### Ronda 2: ¿se puede predecir la volatilidad?

**Sí, y se confirma en otros mercados.** Combinar tres filtros mejora a la referencia clásica (RiskMetrics) en el Nasdaq y en las seis bolsas de réplica. Sirve para medir el riesgo, no para ganar dinero.

![Volatilidad predicha el día antes frente al movimiento real del Nasdaq](informes/graficos/envolvente_nasdaq.png)

### Ronda 3: ¿funciona la tendencia sumando muchos mercados?

**No se puede demostrar.** Con 26 fondos cotizados entre 2008 y 2024 no pasa ninguno de los cuatro criterios. En divisas la misma regla sí funcionó hasta los 90, y la ventaja se fue apagando:

![Sharpe por décadas de la tendencia en nueve divisas](informes/graficos/declive_divisas.png)

### Ronda 4: ¿ayuda un modelo de IA preentrenado?

**En nuestra prueba, no.** Kronos, con 24,7 millones de parámetros, predice la volatilidad de Bitcoin peor que una fórmula con cuatro. Es una prueba pequeña: la versión reducida, sin reentrenar y en seis meses.

![Volatilidad de Bitcoin: real, HAR y Kronos](informes/graficos/kronos_frente_a_har.png)

### En marcha: un medidor de riesgo con datos nuevos

Desde el 23-12-2026, un programa apunta cada mañana cuánto espera que se mueva cada activo y después lo compara con lo ocurrido. No opera. Los parámetros están congelados con datos hasta 2024 y las [reglas](experimentos/protocolo_medidor.md) se fijaron antes de empezar. Las instrucciones están en [`seguimiento/`](seguimiento/LEEME.md).

Lectura recomendada: informes [1 (estrategias)](informes/01_primera_ronda.md), [2 (literatura)](informes/02_que_dice_la_literatura.md), [3 (volatilidad)](informes/03_prediccion_volatilidad.md), [4 (tendencia en muchos mercados)](informes/04_tendencia_muchos_mercados.md) y [5 (Kronos)](informes/05_kronos.md).

## Cómo funciona

```
datos  →  señal  →  posición (con un día de retraso)  →  costes  →  métricas  →  batería estadística
```

| Carpeta | Contenido |
|---|---|
| `src/` | Datos, indicadores hechos a mano, estrategias, motor de backtest, métricas y validación |
| `scripts/` | Los experimentos, numerados en orden |
| `tests/` | Pruebas automáticas, incluida la de que ninguna estrategia mira el futuro |
| `experimentos/` | Protocolo escrito de antemano y registro de todas las pruebas |
| `informes/` | Resultados, tablas y gráficos |
| `seguimiento/` | Medidor diario de riesgo y su registro de predicciones |

La batería de validación incluye un test de permutación con corrección por pruebas múltiples, Sharpe deflactado, probabilidad de sobreajuste (CSCV), bootstrap por bloques, walk-forward y réplica en otros mercados.

## Cómo reproducirlo

Hace falta Python 3.12. En PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.data
pytest
```

Después, ejecuta los archivos de `scripts/` en orden. Los datos se descargan de fuentes gratuitas (Yahoo Finance, Banco Central Europeo, FRED, Bitstamp y Binance) y no se incluyen en el repositorio. Esas fuentes pueden corregir datos pasados, así que tus números pueden variar ligeramente.

## Uso de inteligencia artificial

Este proyecto está hecho con **Claude** (Anthropic). El código y los informes los escribe Claude; yo dirijo el proyecto, decido qué se investiga y estudio e interpreto los resultados. Lo indico aquí en lugar de en cada commit para que la lista de contribuidores muestre solo a personas.

## Estado

Proyecto en curso.

---

**Aviso:** contenido exclusivamente educativo. Nada de lo publicado aquí es una recomendación de inversión.
