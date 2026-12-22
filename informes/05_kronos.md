# Informe 5: ¿aporta algo Kronos?

*22-12-2026. Cuarta ronda. Datos hasta el 31-12-2024; el test sigue cerrado. Reglas fijadas de antemano en [protocolo_kronos.md](../experimentos/protocolo_kronos.md).*

## En resumen

- **En esta prueba, no.** Para predecir la volatilidad de Bitcoin, Kronos es claramente peor que el HAR, una fórmula con cuatro números.
- **También es peor que la media de los mismos datos que recibe**, sin ningún modelo.
- **En dirección acierta el 48 % de los días**, como una moneda.
- **No es un veredicto sobre Kronos en general.** Es la versión pequeña, sin reentrenar, en un activo y seis meses.

![Kronos frente al HAR](graficos/kronos_frente_a_har.png)

## 1. Cómo se hizo

Kronos es un modelo de IA entrenado con más de 12.000 millones de velas. Cada día recibió las 488 horas anteriores de Bitcoin e imaginó **30 futuros** de 24 horas. La volatilidad media de esos futuros es su predicción.

Solo cuenta de **julio a diciembre de 2024**, porque se entrenó con datos hasta junio de ese año. Antes podría estar recordando en vez de prediciendo.

## 2. Resultado

| Predictor | Puntuación (menos es mejor) | Diferencia con el HAR |
|---|---|---|
| **HAR** | **3,02** | — |
| EMA 0,94 | 3,10 | 0,08 peor (p = 0,055) |
| Media de las mismas 488 horas | 3,15 | 0,13 peor |
| Últimas 24 horas | 3,42 | 0,40 peor |
| Kronos, 30 futuros calibrados | 3,77 | **0,75 peor (p < 0,001)** |
| Kronos, 30 futuros | 3,79 | **0,77 peor (p < 0,001)** |
| Kronos, 1 futuro (como en su artículo) | 4,27 | 1,25 peor |

El HAR le gana el 68 % de los días. No es cosa de unos pocos días malos: quitando los 10 peores de Kronos, la desventaja sigue siendo grande (0,41).

## 3. ¿Será un error nuestro?

Un resultado tan malo merece la misma sospecha que uno demasiado bueno.

| Comprobación | Resultado |
|---|---|
| ¿Nuestro generador rápido da lo mismo que el código oficial? | Sí, hasta el séptimo decimal |
| ¿Los pesos descargados son los oficiales? | Sí, la huella digital coincide |
| ¿Falla la escala, y basta con multiplicar por un factor? | No: de media acierta el nivel, y calibrado apenas mejora |
| ¿Lo estropean unos pocos futuros extremos? | No: con la mediana y escala perfecta sigue en 3,59 |
| ¿Se pierde la información al convertir velas en códigos? | Poco: la agitación de las últimas 24 h se conserva (correlación 0,92) |

**La pista más clara:** la volatilidad que imagina se parece más a cuánto ha variado el *precio* en 20 días (correlación 0,53) que a lo agitado que está el mercado *ahora* (0,24). Kronos ajusta su escala con esa variación del precio. Un Bitcoin que sube despacio y sin sobresaltos tiene mucha variación de precio y poca volatilidad, y ahí puede confundirse. Es una **hipótesis**: estas comprobaciones se hicieron después de ver el resultado.

## 4. ¿Recuerda lo que vio?

No se aprecia. De febrero a junio de 2024, que pudo ver al entrenarse, también pierde contra el HAR por una distancia parecida (0,67 frente a 0,77).

## 5. ¿Se cumplió lo que se esperaba?

| Se esperaba | Pasó |
|---|---|
| Que se quedara corto de volatilidad | **No:** de media acierta el nivel (98 %) |
| Que calibrado se acercara a la EMA | **No:** queda bastante peor |
| Que no batiera al HAR | Sí |
| Dirección como una moneda | Sí |

## 6. Qué nos llevamos

- **Más grande no es mejor.** 24,7 millones de parámetros pierden contra cuatro bien elegidos.
- **Hay que mirar con quién se compara.** El artículo de Kronos incluye ARCH y GARCH entre los rivales de volatilidad, pero no se encontró el HAR.
- **Nuestros resultados no contradicen el artículo.** Evalúa otros mercados, otras frecuencias y con otras medidas.

## 7. Límites

- 184 días y un solo activo.
- Solo la versión pequeña y sin reentrenarla. Ajustarla con datos de Bitcoin podría cambiar el resultado.
- BTC/EUR en Bitstamp puede ser distinto de las series con las que aprendió.

## Cómo repetirlo

Necesita un entorno aparte (`requirements-kronos.txt`) y los pasos de `src/ml/descargar_kronos.py`. Después, los scripts 15 a 18. En un portátil sin tarjeta gráfica potente, generar todo cuesta unos minutos con cuatro procesos. Cifras: [kronos.json](kronos.json) y [kronos_diagnostico.json](kronos_diagnostico.json).

## Fuente

- Shi y otros (2025), [Kronos: A Foundation Model for the Language of Financial Markets](https://arxiv.org/html/2508.02739v1). Código y pesos con licencia MIT.
