# Protocolo de la ronda 8: redes neuronales

> Escrito y guardado en Git **antes** de programar las redes y de mirar ningún resultado. Fecha: 23-12-2026. El test sigue cerrado (datos hasta el 31-12-2024).

## 1. La pregunta

En la ronda 7, los modelos clásicos no acertaron la dirección, pero sí si la semana sería más movida de lo normal. **¿Consigue algo más una red neuronal?**

**Lo que ya se sabía al escribir esto:**
- Los resultados de la ronda 7, con los mismos mercados, semanas y preguntas. No son datos nuevos.
- Kronos, una red enorme ya entrenada, perdió contra una fórmula de cuatro números (ronda 4).
- Solo se ha medido cuánto tardan en entrenar, con respuestas inventadas.

## 2. Datos

Los de la ronda 7: 29 mercados, una fila por semana, las mismas dos preguntas y el mismo examen (2008-2024).

## 3. Las redes

Pequeñas a propósito: hay unas 25.000 filas, y muchas dicen casi lo mismo. **No se prueba ningún otro tamaño.**

| Red | Qué ve | Tamaño | Entrenamiento |
|---|---|---|---|
| **Densa** | Los 12 datos de la ronda 7 | 12 → 32 → 16 → 1 | AdamW, ritmo 0,001, 40 vueltas como mucho |
| **LSTM** (red con memoria) | Los últimos 60 días, uno a uno: rentabilidad y recorrido, medidos en movimientos típicos | Memoria de 16 números | AdamW, ritmo 0,002, 12 vueltas como mucho |
| **Mezcla (la principal)** | — | Media de las dos | — |

- Las dos: apagado al azar del 20 % (*dropout*), freno a los pesos de 0,01 y grupos de 512 filas.
- **Cuándo parar:** el último 15 % de las semanas de estudio se reserva para vigilar. Se para cuando el error ahí deja de bajar (5 vueltas de paciencia la densa, 3 la LSTM) y se usa la mejor.
- Cada red se entrena 3 veces con distinto punto de partida y se promedia.
- Se reentrena cada dos años (2008, 2010... 2024), solo con lo conocido el 1 de enero.

## 4. Qué hace falta para aprobar

| | Pregunta | Prueba, a una cola |
|---|---|---|
| **H1** | ¿Predice la dirección? | Menos error que decir siempre la frecuencia vista. Diebold-Mariano semanal |
| **H2** | ¿Gana algo? | Sharpe mayor que cero tras costes, con la misma cartera de la ronda 7, y también con costes dobles |
| **H3** | ¿Mejora a lo sencillo en la agitación? | Menos error que la mezcla de la ronda 7 al decir si la semana será más movida de lo normal |

Las tres, solo para la mezcla de redes, con p < 0,05 tras corregir con Holm.

- H1 y H2 aprobadas → señal candidata, pendiente de réplica.
- H3 aprobada → se estudiará añadirla al medidor. Si no, no compensa la complicación.
- Ninguna → no se usan redes en el robot.

## 5. Los controles

Como en la ronda 7: respuestas inventadas sin nada que encontrar, con una regla sencilla que acierta el 54 % y con una retorcida que acierta el 54 %, que los modelos clásicos no vieron.
Interesa saber si las redes la ven. Una sola red de cada tipo por universo, por tiempo.

## 6. Kronos como señal de compra

El plan incluía convertir los pronósticos de Kronos en señales y simularlas. **No se hará con los datos abiertos:** solo son limpios los posteriores a junio de 2024, y quedan 184 días. Ninguna
estrategia se puede juzgar con eso. La dirección ya se miró ahí: 47,8 % de aciertos (prueba 67). Los datos desde 2025 darían casi dos años, pero forman parte del test y abrirlo es otra decisión.

## 7. Limitaciones conocidas

- Mismos datos que la ronda 7: si algo aprueba, será la segunda vez que se mira.
- Redes pequeñas en un ordenador sin tarjeta gráfica. No dice nada de modelos enormes con otros datos.
- Los fondos elegidos siguen existiendo hoy.

## Adenda 1 (23-12-2026): resultado de los controles inventados

> Escrita **antes** de entrenar con las respuestas reales. No cambia ni las redes ni los criterios.

| Regla escondida | Densa | Memoria | **Mezcla, H1** | Mezcla, H2 |
|---|---|---|---|---|
| Ninguna (monedas al aire) | 0 de 7 | 0 de 7 | **0 de 7** | 0 de 7 |
| Sencilla, acierta el 54 % | 1 de 7 | 0 de 7 | **6 de 7** | 3 de 7 |
| Retorcida, acierta el 54 % | 0 de 7 | 0 de 7 | **0 de 7** | 0 de 7 |

- No ven fantasmas. Mezcladas encuentran una regla sencilla; por separado, casi nunca.
- La regla retorcida y débil se les escapa, como a los modelos clásicos. Con estos datos, una red pequeña no ve más lejos.
