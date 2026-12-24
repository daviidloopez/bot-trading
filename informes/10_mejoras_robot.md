# Informe 10: tres mejoras posibles para el robot

*24-12-2026. Rondas 9 y 10. Datos hasta el 31-12-2024; el test sigue cerrado. Reglas fijadas de antemano en [protocolo_ronda9.md](../experimentos/protocolo_ronda9.md) y [protocolo_ronda10.md](../experimentos/protocolo_ronda10.md).*

## En resumen

- **Ninguna de las tres aprueba** para los tres mercados del robot.
- **El medidor bueno sirve en las bolsas, no en todo.** En Nasdaq hacía el riesgo un 15 % más estable, pero en EURUSD lo empeoraba. Se repitió en otras seis bolsas, con reglas nuevas, y **ahí sí aprueba**: un 11 % más estable, en las seis.
- **No hace ganar más.** Hace el riesgo más parejo, y en el robot el cambio sería pequeño.
- **Mezclar velocidades** sale un poco mejor, sin que se pueda distinguir de la suerte. Eso sí, hace que el resultado dependa menos del número elegido.
- **Añadir oro y bonos** baja el riesgo, pero también la ganancia, en la misma proporción.

![Las tres mejoras y su margen de duda](graficos/mejoras_robot.png)

## 1. Resultado

| Cambio | Cuánto mejora (95 %) | p corregida | Otras condiciones | ¿Aprueba? |
|---|---|---|---|---|
| **H1.** Repartir con el medidor bueno | Riesgo un 1,9 % más estable (−1,7 a +5,3) | 0,40 | Debía mejorar en los tres mercados: lo hace en dos. En Bitcoin las comisiones suben 0,23 puntos al año; el máximo era 0,10 | **No** |
| **H2.** Mezclar tres velocidades | +0,06 de Sharpe (−0,13 a +0,23) | 0,53 | Mejora en 18 de 29 mercados; hacían falta 20 | **No** |
| **H3.** Añadir oro y bonos | −0,01 de Sharpe (−0,40 a +0,38) | 0,53 | Con costes dobles, también −0,01 | **No** |

## 2. El medidor bueno: predecir mejor no siempre se nota

| Mercado | Riesgo de la cuenta con el medidor bueno |
|---|---|
| Nasdaq | 15 % más estable (12 a 19) |
| Bitcoin | 2 % más estable (−7 a +10): no se distingue de cero |
| EURUSD | 11 % **menos** estable (6 a 18) |

En los tres, el medidor bueno se equivoca menos al predecir **el día siguiente**, como ya decía la ronda 2. Pero el sencillo reacciona más deprisa, y eso mantiene la cuenta más pareja **de un mes a otro**.
Son dos preguntas distintas, y un buen resultado en una no se hereda en la otra.

El dato de Nasdaq es claro. Pero usarlo solo ahí sería elegir después de ver las respuestas. Por eso se hizo la ronda 10.

### La ronda 10: ¿y en otras bolsas?

Una sola pregunta, en seis bolsas que no habían dado la idea. **Aprueba**: el riesgo es un **11 % más estable** (8 a 14; p < 0,001) y mejora en las seis.

| Bolsa | Desde | Riesgo más estable (95 %) | Comisiones de más al año |
|---|---|---|---|
| Russell 2000 | 1991 | 16 % (10 a 21) | 0,02 puntos |
| Nikkei | 1993 | 15 % (11 a 18) | 0,01 |
| DAX | 1998 | 13 % (10 a 16) | 0,01 |
| S&P 500 | 1989 | 11 % (6 a 16) | 0,02 |
| FTSE 100 | 1989 | 8 % (5 a 11) | 0,01 |
| Hang Seng | 1994 | 3 % (−3 a 8) | 0,01 |

Se mantiene antes de 2010 (9 %) y después (13 %). Se recalculó por otro camino, con las mismas cifras, y se comprobó que ninguna predicción ve el futuro.

**Cuánto se notaría en el robot: poco.** La parte del Nasdaq cambiaría 1,4 puntos de media (6 como mucho), porque su peso también depende de los otros dos mercados.

**Decisión (24-12-2026):** el robot lo usa en el Nasdaq desde su segunda cuenta ficticia, sin esperar que gane más.

## 3. Mezclar velocidades: menos dependencia de un número

Se movieron los números de las medias un 20 % arriba y abajo (nueve versiones):

| | Sharpe más bajo | Sharpe más alto | Diferencia |
|---|---|---|---|
| Solo 50/200 | 0,42 | 0,53 | 0,11 |
| Tres velocidades | 0,47 | 0,52 | 0,04 |

Con una sola velocidad, el resultado depende bastante de la suerte al elegir los números. Con tres, menos. Es una ventaja razonable, pero cuesta más comisiones (0,23 % al año frente a 0,09 %) y no era el criterio.

## 4. Oro y bonos: menos riesgo y menos ganancia

De 2006 a 2024, con el simulador por eventos:

| Cartera | Sharpe | Ganancia anual | Peor caída | Peor caída a igual riesgo |
|---|---|---|---|---|
| **Tres mercados** (la del robot) | 0,85 | 6,6 % | −11,7 % | −17,1 % |
| **Cinco mercados** | 0,84 | 5,3 % | −8,7 % | −20,7 % |
| Tres y oro | 0,82 | 6,6 % | −10,9 % | −19,1 % |
| Tres y bonos | 0,79 | 4,8 % | −9,1 % | −19,9 % |
| Tres, comprados y sin tocar | 0,78 | 7,5 % | −22,9 % | −25,8 % |
| Cinco, comprados y sin tocar | 0,78 | 5,9 % | −21,0 % | −31,5 % |

Con cinco mercados la peor caída baja una cuarta parte, pero solo porque la cartera arriesga menos: **a igual riesgo cae más**. Tampoco cumple la condición de prudencia del protocolo, que pedía no perder nada de Sharpe.

## 5. ¿Se puede fiar uno de esta prueba?

- **Mercados inventados.** Sin ventaja de verdad, las pruebas aprueban entre el 0,8 % y el 4,5 % de las veces. Con ventaja, H1 y H2 la ven a menudo (93 % y 84 %); **H3, solo el 20 %**.
- **Un detalle de la calibración.** En la primera pasada, H2 dio un 10 % de falsas alarmas. Se repitió con más casos y con el criterio completo antes de mirar los datos reales, y bajó al 4,5 %.
- **Por otro camino.** Las tres se recalcularon sin usar el código del proyecto. H1 y H2 coinciden en todas las cifras. H3, con una cuenta simplificada, da 0,837 y 0,831 frente a 0,845 y 0,838.

## 6. Límites

- H3 solo podía ver mejoras enormes. "No demostrado" no es "no sirve".
- Oro y bonos se eligieron sabiendo que les fue bien. Ni así aprueban.
- Son ya diez rondas con casi los mismos datos: seguir buscando aquí aporta cada vez menos. Lo que más puede enseñar ahora son los **datos nuevos**, los del robot y el medidor en marcha.

Datos: [ronda9.json](ronda9.json), [ronda10.json](ronda10.json), [ronda9_velocidades.csv](ronda9_velocidades.csv), [ronda9_carteras_semanal.csv](ronda9_carteras_semanal.csv) y [calibracion_ronda9.json](calibracion_ronda9.json). Código: `scripts/32_mejoras_robot.py` y `scripts/34_medidor_en_bolsas.py`.

**De dónde salieron las ideas:** sobre ajustar el tamaño a la volatilidad, [Cederburg y otros (2020)](https://experts.arizona.edu/en/publications/on-the-performance-of-volatility-managed-portfolios/); sobre las velocidades, [Graham Capital (2018)](https://www.cmegroup.com/education/files/speed-of-trend-graham-research-march-2018.pdf) y [Levine y Pedersen](https://research-api.cbs.dk/ws/files/60084063/lasse_heje_pedersen_et_al_which_trend_is_your_friend_publishersversion.pdf); sobre diversificar, [Graham Capital (2017)](https://www.grahamcapital.com/blog/market-diversification).
