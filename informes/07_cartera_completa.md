# Informe 7: la cartera completa frente a comprar y no tocar nada

*23-12-2026. Sexta ronda. Datos hasta el 31-12-2024; el test sigue cerrado. Reglas fijadas de antemano en [protocolo_ronda6.md](../experimentos/protocolo_ronda6.md).*

## En resumen

- **No hay ventaja demostrada.** La cartera tiene un Sharpe de 0,74 y comprar y mantener, 0,68. La diferencia puede ser suerte (p = 0,41).
- **Cae la mitad:** un 12 % en su peor momento, frente a un 23 %. A cambio, gana algo menos: 6,1 % al año frente a 6,9 %.
- **Repartir por riesgo no mejora a poner el mismo dinero en cada mercado.** De hecho, sale peor, casi todo por la subida de Bitcoin.
- **Con tres mercados solo se vería una mejora enorme.** Esta prueba no podía dar mucho más de sí, y así constaba antes de hacerla.

![Cartera frente a comprar y mantener](graficos/cartera_completa.png)

## 1. Qué se comparó

Nasdaq 100, EURUSD y Bitcoin (desde octubre de 2015), de 2001 a 2024, con el simulador por eventos y con comisiones.

| | Señal | Reparto |
|---|---|---|
| **P. La cartera** | Cruce de medias 50/200 | Por riesgo, máximo del 40 % por mercado |
| **R. Comprar y mantener** | Siempre comprado | El mismo |
| **Q. Mismo dinero** | Cruce de medias 50/200 | A partes iguales |

## 2. Resultado

| | Sharpe | Ganancia anual | Peor caída | Peor caída a igual riesgo | Dinero guardado |
|---|---|---|---|---|---|
| **P. La cartera** | 0,74 | 6,1 % | **−12 %** | −20 % | 37 % |
| R. Comprar y mantener | 0,68 | 6,9 % | −23 % | −26 % | 29 % |
| Q. Mismo dinero | 0,97 | 15,5 % | −28 % | −15 % | 26 % |

| Pregunta | Diferencia de Sharpe (95 %) | p corregida | ¿Aprueba? |
|---|---|---|---|
| H1. ¿Aporta algo la señal? (P − R) | +0,05 (−0,39 a +0,50) | 0,83 | **No** |
| H2. ¿Aporta algo repartir por riesgo? (P − Q) | −0,23 (−0,47 a +0,02) | 0,96 | **No** |

## 3. ¿Por qué gana tanto "el mismo dinero"?

Porque pone un tercio en Bitcoin, y Bitcoin se multiplicó. **Casi tres cuartas partes de su ganancia vienen de ahí** (228 de 316 puntos). Hasta 2015, sin Bitcoin, las dos formas de
repartir quedan parecidas: 0,45 frente a 0,40.

Sabemos que Bitcoin subió porque ya ha pasado. En 2015 nadie podía saberlo, y elegir este reparto ahora sería apostar a que se repite.

## 4. ¿Acierta el momento de salir?

Se deslizan las señales en el tiempo: el mismo tiempo invertido, pero en momentos equivocados. Son 1.100 versiones.

| | La cartera | Lo típico con momentos equivocados | Versiones iguales o mejores |
|---|---|---|---|
| Sharpe | 0,74 | 0,51 | 13 % |
| Peor caída | −15 % | −23 % | 7 % |

*(Sin comisiones y con cuentas semanales; por eso la caída no coincide con la de arriba.)*

Es una pista de que salir a tiempo reduce las caídas, igual que en la prueba 71. No llega para afirmarlo.

## 5. Cambiar los ajustes

Sharpe de la cartera al cambiar una sola cosa: sin máximo por mercado, 0,54; ajustando a diario, 0,71; ajustando si se desvía un 50 %, 0,77; Bitcoin también en corto, 0,60;
con la media de 200, 0,78. **No se ha elegido la mejor.** Ninguna cambia la conclusión.

## 6. Qué se decide

- **La señal no se da por buena.** El robot puede pasar a la fase de dinero ficticio como ejercicio de ingeniería, sin esperar que gane.
- **Se mantiene el reparto por riesgo, por prudencia.** Es lo que fijaba el protocolo si reducía la caída máxima, y la reduce del 28 % al 12 %. Pero a igual riesgo no es así: cae menos
  porque arriesga menos, no porque reparta mejor.

## 7. Límites de esta prueba

- Haría falta una mejora de Sharpe de unos 0,6 para detectarla el 80 % de las veces. "No demostrado" no es "no sirve".
- El cruce 50/200 ya se había probado en estos mercados: no son datos nuevos.
- Nasdaq y Bitcoin se eligieron sabiendo que hoy existen y que subieron.
- Se repitió la cuenta por otro camino, semanal y sin el simulador: Sharpe de 0,74, 0,70 y 0,93, frente a 0,74, 0,68 y 0,97.

Datos: [cartera_completa.json](cartera_completa.json) y [cartera_completa_semanal.csv](cartera_completa_semanal.csv). Código: `scripts/24_cartera_completa.py`.
