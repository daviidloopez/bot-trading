# Informe 9: ¿consigue algo más una red neuronal?

*23-12-2026. Octava ronda. Datos hasta el 31-12-2024; el test sigue cerrado. Reglas fijadas de antemano en [protocolo_ronda8.md](../experimentos/protocolo_ronda8.md).*

## En resumen

- **La dirección, tampoco.** Dos redes y su mezcla aciertan el 50,1 % de las semanas. Siguiéndolas se pierde: Sharpe de −0,17 tras costes.
- **La agitación, sí, pero no mejor que los modelos sencillos** de la [ronda 7](08_machine_learning.md).
- **No se usan redes en el robot.** Complican todo y no aportan nada medible.

![Más complicado no es mejor](graficos/redes.png)

## 1. Las redes

Mismos 29 mercados, mismas semanas y mismo examen (2008-2024) que en la ronda 7. Redes pequeñas, porque hay unas 25.000 filas y muchas dicen casi lo mismo.

| Red | Qué ve |
|---|---|
| **Densa** (961 pesos) | Los 12 datos de la semana, de golpe |
| **Con memoria**, LSTM (1.297 pesos) | Los últimos 60 días, uno a uno. Decide qué recordar y qué olvidar |
| **Mezcla** | La media de las dos. Es la que cuenta |

## 2. Resultado

| Pregunta | Resultado | p corregida | ¿Aprueba? |
|---|---|---|---|
| H1. ¿Predice la dirección? | Un poco menos de error que no saber nada (p = 0,07) | 0,22 | **No** |
| H2. ¿Gana dinero tras costes? | Sharpe −0,17 (−0,70 a +0,31) | 1,00 | **No** |
| H3. ¿Mejora a los modelos sencillos en la agitación? | Más error que ellos (p = 0,98) | 1,00 | **No** |

En H1 el error baja muy poco, pero los aciertos se quedan en el 50,1 %. Aunque fuera real, no serviría para operar.

| ¿Será una semana más movida de lo normal? | Aciertos | Mejora del error (× 1.000) |
|---|---|---|
| **Modelos sencillos (ronda 7)** | 54,6 % | **9,1** |
| Red densa | 55,5 % | 7,0 |
| Red con memoria | 53,4 % | 2,2 |
| Mezcla de redes | 55,0 % | 5,7 |

Aciertan parecido, pero las redes afinan peor sus probabilidades. La red con memoria es la que menos sabe: a partir de los días sueltos no llega a descubrir lo que los 12 datos ya le dan hecho a la otra.

## 3. ¿Es una comparación justa?

- **Las redes se reentrenan cada dos años y los modelos sencillos, cada año.** Se repitió con los sencillos también cada dos años: las redes siguen sin mejorarlos (p = 0,86). *(Comprobación añadida después.)*
- **Juntar redes y modelos sencillos** tampoco mejora a los sencillos solos (p = 0,81).
- **Con respuestas inventadas**, la mezcla de redes no vio nada en monedas al aire (0 de 7) y encontró una regla sencilla (6 de 7). Una retorcida y débil se le escapa (0 de 7).

## 4. ¿Y Kronos?

El plan era convertir sus pronósticos en señales de compra. Solo son limpios los datos posteriores a su entrenamiento, y hasta 2024 quedan **184 días**. Con eso no se puede juzgar ninguna estrategia.
Lo que se miró allí, la dirección, fue una moneda: 47,8 % ([informe 5](05_kronos.md)).

## 5. Qué nos llevamos

Las redes brillan con imágenes o texto, donde hay millones de ejemplos y la señal es fuerte. Aquí hay pocos ejemplos, casi todo es ruido, y la única señal clara, la agitación, ya la recoge
una fórmula sencilla.

## 6. Límites de esta prueba

- Redes pequeñas y ajustes fijados de antemano. No dice nada de modelos enormes con otros datos.
- Son los mismos datos de la ronda 7.
- Solo precios.

Datos: [redes.json](redes.json). Código: `src/ml/redes.py`, `scripts/28_redes.py` y `scripts/29_entrenar_redes.py`.

## Cómo repetirlo

Hace falta el entorno de Kronos, que tiene PyTorch (`requirements-kronos.txt`):

```powershell
python scripts/28_redes.py preparar
.venv-kronos\Scripts\python scripts/29_entrenar_redes.py
python scripts/28_redes.py
```
