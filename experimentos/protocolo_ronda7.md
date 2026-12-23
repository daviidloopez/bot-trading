# Protocolo de la ronda 7: machine learning

> Escrito y guardado en Git **antes** de programar y de mirar ningún resultado. Fecha: 23-12-2026. El test sigue cerrado (datos hasta el 31-12-2024).

## 1. La pregunta

En vez de darle la regla al ordenador, se le dan ejemplos para que la busque. **¿Acierta mejor que el azar si un mercado subirá o bajará la semana siguiente? ¿Sirve para algo después de costes?**

**Lo que ya se sabía al escribir esto:**
- En la ronda 1 hubo una exploración con regresión logística y LightGBM en tres mercados por separado. No encontró nada.
- Los 29 mercados son los de la ronda 5. Su tendencia ya se había estudiado en las rondas 3 y 5, sin ventaja demostrada.
- El tamaño de los movimientos sí se puede predecir (ronda 2).

## 2. Datos

- **Los 29 mercados de la ronda 5**, juntos: un solo modelo aprende de todos. De Bitcoin se usan solo los días de lunes a viernes.
- **Una fila por mercado y semana.** Se decide con el último cierre de la semana, se entra en la primera apertura de la siguiente y se sale una semana después. Así las respuestas no se solapan.
- **La respuesta:** ¿la rentabilidad de esa semana supera a la caja? Sí o no.

**Lo que ve el modelo (12 datos, todos conocidos al decidir y medidos en movimientos típicos de cada mercado):** rentabilidad de 1 semana, 1 mes, 3 meses y 12 meses; agitación reciente frente
a la habitual; distancia a la media de 200; RSI de 14; distancia al máximo del año; recorrido dentro del día; rentabilidad del último mes del conjunto de mercados; agitación del conjunto;
y diferencia con el conjunto.

## 3. Modelos

Ajustes fijados aquí, prudentes a propósito. **No se prueba ninguna otra combinación.**

| Modelo | Ajustes |
|---|---|
| Regresión logística | Datos normalizados, C = 0,01 |
| Bosque de árboles | 200 árboles, 5 preguntas como mucho, 200 ejemplos por hoja, 4 datos por pregunta |
| LightGBM | 200 árboles de 8 hojas, ritmo 0,02, 300 ejemplos por hoja, 70 % de filas y 60 % de datos por árbol, L2 = 5 |
| **Mezcla (el principal)** | Media de las tres probabilidades |

**Examen año a año:** para predecir cada año de 2008 a 2024 se entrena solo con lo que se conocía el 1 de enero, desde 2001.

## 4. De la predicción a la cartera

- Comprado si la probabilidad supera la frecuencia de subidas vista al entrenar; en corto si no. Así no se premia decir siempre "sube".
- El dinero se reparte en proporción inversa a la volatilidad y suma el 100 %.
- Costes: 0,05 % de lo que se mueve cada semana; 0,40 % en Bitcoin.

## 5. Qué hace falta para aprobar

| | Pregunta | Prueba, a una cola |
|---|---|---|
| **H1** | ¿Predice? | Menos error (*log-loss*) que decir siempre la frecuencia vista al entrenar. Diebold-Mariano sobre las medias semanales |
| **H2** | ¿Gana algo? | Sharpe mayor que cero tras costes, por bootstrap de bloques de 8 semanas; y también con costes dobles |
| **H3** | ¿Merece la pena la complicación? | Más Sharpe que una regla de una línea (signo de la rentabilidad de 12 meses) con el mismo reparto |

Las tres, solo para la mezcla, con p < 0,05 tras corregir con Holm.

- Las tres aprobadas → señal candidata. Antes de creérsela, réplica en otros mercados.
- H1 aprobada y H2 no → predice algo, pero no lo bastante para pagar costes.
- H1 suspendida → no se usa machine learning para la dirección.

## 6. Los dos controles

1. **Que no vea fantasmas.** Se cambia el signo de las rentabilidades reales por monedas al aire, que caen en parte juntas entre mercados. H1 y H2 no deben aprobar más de un 5 % de las veces, más o menos.
2. **Que vea lo que hay.**
   - Con una ventaja escondida a propósito (acertar el 54 % de las semanas), ¿la encuentra?
   - Con datos reales y los mismos modelos, otra pregunta de la que ya sabemos la respuesta: **¿la semana que viene se moverá más de lo habitual?** (más que la mediana de las 156 semanas anteriores). Si la máquina
     funciona, aquí tiene que aprobar H1.

## 7. Se mira, pero no decide

- Cada modelo por separado; aciertos por años.
- Qué datos usa: cuánto empeora al desordenar cada uno.
- **La trampa del examen mal hecho:** repartir las semanas al azar entre estudio y examen, en vez de respetar el orden, con una pregunta a tres meses. Solo para enseñar cuánto engaña.

## 8. Limitaciones conocidas

- Los fondos elegidos siguen existiendo hoy.
- 29 mercados que se mueven en parte juntos: hay muchos menos ejemplos independientes que filas.
- Solo precios. Nada de noticias, resultados ni datos económicos.

## Adenda 1 (23-12-2026): resultado de los controles inventados

> Escrita **antes** de entrenar con las respuestas reales. No cambia ni los modelos ni los criterios.

| Regla escondida | H1 aprueba | H2 aprueba |
|---|---|---|
| Ninguna (monedas al aire) | 0 de 14 | 0 de 14 |
| Sencilla (tendencia de 3 meses), acierta el 54 % | 5 de 7 | 7 de 7 |
| Retorcida (depende de dos datos a la vez), acierta el 54 % | **0 de 14** | 0 de 14 |
| Retorcida, acierta el 58 % | 7 de 7 | 6 de 7 |

- **No ve fantasmas**, y encuentra una regla sencilla o una retorcida fuerte.
- **Es ciega a una regla retorcida y débil.** Si el resultado es "no aprueba", no se podrá descartar una así.
- Las filas segunda y cuarta se añadieron al ver que la tercera no se detectaba, para saber dónde está el límite. Los modelos no se han retocado para mejorar.
- Para calibrar se usó un bosque equivalente y más rápido (sus predicciones se parecen un 0,93-0,95 a las del bosque del protocolo). Con los datos reales se usa el del protocolo.
