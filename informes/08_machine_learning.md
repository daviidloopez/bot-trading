# Informe 8: ¿puede aprender un ordenador hacia dónde irá el mercado?

*23-12-2026. Séptima ronda. Datos hasta el 31-12-2024; el test sigue cerrado. Reglas fijadas de antemano en [protocolo_ronda7.md](../experimentos/protocolo_ronda7.md).*

## En resumen

- **La dirección, no.** Tres modelos y su mezcla, con 29 mercados y 17 años de examen, aciertan el 50,7 % de las semanas. No mejoran a decir siempre lo mismo.
- **Siguiéndolos se pierde:** Sharpe de −0,23 después de costes.
- **El tamaño del movimiento, sí.** Con los mismos datos y modelos, saben si la semana será más movida de lo normal (p < 0,001). La máquina funciona; lo que falla es la pregunta.
- **Un examen mal hecho lo disfraza todo.** Mezclando las semanas al azar, el mismo tipo de modelo pasa del 51 % al 67 % de aciertos.

![Sabe cuánto, no hacia dónde](graficos/ml_cuanto_no_donde.png)

## 1. Cómo se hizo

Cada semana y para cada mercado, el modelo ve 12 datos (rentabilidades recientes, agitación, distancia a la media de 200...) y responde: ¿ganará a la caja la semana siguiente?
Se entrena cada año solo con lo que se sabía el 1 de enero. En total, 25.256 respuestas entre 2008 y 2024.

| Modelo | Qué es |
|---|---|
| Regresión logística | Una suma con pesos: cada dato empuja un poco hacia "sube" o "baja" |
| Bosque | 200 árboles de preguntas de sí o no, cada uno con parte de los datos, que votan |
| LightGBM | 200 árboles pequeños en cadena: cada uno corrige los fallos de los anteriores |
| **Mezcla** | La media de los tres. Es la que cuenta |

## 2. Resultado

| Pregunta | Resultado | p corregida | ¿Aprueba? |
|---|---|---|---|
| H1. ¿Predice la dirección? | Algo más de error que no saber nada (p = 0,66) | 1,00 | **No** |
| H2. ¿Gana dinero tras costes? | Sharpe −0,23 (−0,67 a +0,20) | 1,00 | **No** |
| H3. ¿Mejora a una regla de una línea? | −0,33 frente a seguir la tendencia de 12 meses (0,10) | 1,00 | **No** |

| Modelo | Aciertos | Sharpe sin costes | Sharpe con costes |
|---|---|---|---|
| Logística | 50,3 % | −0,24 | −0,43 |
| Bosque | 51,2 % | 0,16 | −0,08 |
| LightGBM | 50,6 % | 0,15 | −0,17 |
| **Mezcla** | 50,7 % | 0,02 | −0,23 |

Estar siempre comprado, sin pensar, da 0,19.

## 3. ¿Y si la máquina está rota?

Se comprobó de dos maneras.

**Con respuestas inventadas**, antes de mirar las reales:

| Regla escondida | La encuentra |
|---|---|
| Ninguna, monedas al aire | 0 de 14 (bien: no ve fantasmas) |
| Sencilla, acierta el 54 % | 5 de 7 |
| Retorcida, acierta el 58 % | 7 de 7 |
| Retorcida, acierta el 54 % | **0 de 14** |

**Con datos reales y otra pregunta:** ¿se moverá la semana que viene más de lo habitual? Acierta el 54,6 %, cuando a ciegas se acertaría la mitad (p < 0,001). Lo que más usa es la agitación reciente, la del propio
mercado y la del conjunto. Coincide con el [informe 3](03_prediccion_volatilidad.md).

## 4. La trampa de los exámenes

![Dos exámenes](graficos/ml_dos_examenes.png)

Pregunta: ¿subirá en los tres meses siguientes? Si las semanas de examen se eligen **al azar**, cada una tiene en el material de estudio a sus vecinas, que comparten casi toda la respuesta: dos
semanas seguidas tienen en común 12 de sus 13 semanas de futuro. El modelo no predice, recuerda. Con años nuevos y en orden, el 67 % se queda en el 51 %, menos que decir siempre "sube" (57 %).

Ante un modelo de bolsa con resultados llamativos, lo primero es preguntar cómo se separó el examen.

## 5. Qué se decide

**No se usa machine learning para la dirección.** Para medir el riesgo sigue el medidor de la ronda 2, que es más sencillo.

## 6. Límites de esta prueba

- **Es ciega a reglas retorcidas y débiles:** una que acertara el 54 % combinando varios datos se le escaparía. No se puede descartar que exista.
- Solo ve precios. Nada de noticias, resultados de empresas ni datos económicos.
- Los ajustes de los modelos se fijaron antes y no se optimizaron.
- Se recalcularon por otro camino 400 respuestas, el error, los aciertos y la cartera completa. Coinciden.

Datos: [machine_learning.json](machine_learning.json) y [machine_learning_semanal.csv](machine_learning_semanal.csv). Código: `src/ml/semanal.py` y `scripts/26_machine_learning.py`.
