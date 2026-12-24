# Protocolo de la ronda 10: ¿el medidor bueno da un riesgo más estable en las bolsas?

> Escrito y guardado en Git **antes** de mirar ningún resultado. Fecha: 24-12-2026. El test sigue cerrado (datos hasta el 31-12-2024).

## 1. La pregunta

En la ronda 9, repartir con el medidor bueno (Combinación) no aprobó: mejoró en Nasdaq (+15 %), nada claro en Bitcoin y empeoró en EURUSD. Quedarse solo con el Nasdaq sería elegir después de
ver las respuestas. **¿Pasa lo mismo en otras bolsas, o fue cosa del Nasdaq?**

Una sola hipótesis: *en índices de bolsa, invertir según el medidor bueno mantiene el riesgo más estable que hacerlo según el sencillo.*

**Lo que ya se sabía al escribir esto:** en estas seis bolsas la Combinación ya predijo mejor el día siguiente (ronda 2). La ronda 9 enseñó que eso no garantiza un riesgo más estable: en EURUSD ocurrió lo contrario.

## 2. Cómo se mide

- **Mercados:** S&P 500, Russell 2000, DAX, FTSE 100, Nikkei y Hang Seng. Los mismos datos y años que en la réplica de la ronda 2. El Nasdaq no cuenta: es el que dio la idea.
- **Predicciones:** cada año, con parámetros ajustados solo con los años anteriores.
- **Medida:** la misma *inestabilidad* de la ronda 9 (H1), con el mismo código y el mismo bootstrap por meses (4.000 repeticiones, bloques de 6 meses, los mismos meses para las seis).

**Aprueba si** se cumple todo:
1. p < 0,05, a una cola, en la media de las seis.
2. Mejora en al menos 5 de las 6.
3. Las comisiones suben menos de 0,10 puntos al año en cada una (coste del 0,03 %, como el Nasdaq).

## 3. Se mira, pero no decide

- Cada bolsa por separado, y antes y después de 2010.
- Cuánto cambiaría de verdad el reparto del robot: diferencia media entre la parte de Nasdaq con un medidor y con otro. No se mira cuánto habría ganado.

## 4. Qué se hará con el resultado

- **Aprueba** → se propone usar el medidor bueno **solo en el Nasdaq**. No haría ganar más: haría el riesgo más parejo. Lo decide David, porque cambiar las reglas del robot significa empezar otra cuenta.
- **No aprueba** → se cierra el tema y el robot sigue con el sencillo.

## 5. Limitaciones conocidas

- Las seis bolsas suben y bajan bastante a la vez: no son seis pruebas independientes. Por eso se remuestrean los mismos meses en todas.
- Mide riesgo, no ganancias.
