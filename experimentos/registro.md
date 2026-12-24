# Registro de experimentos

> Cada prueba se anota aquí, **también las que salen mal**. Así se evita el *data snooping*: si pruebas 50 cosas y solo recuerdas la que salió bien, te engañas.

## Ronda 1: estrategias de libro (22-12-2026)

Velas diarias, periodo de desarrollo, con costes. Reglas en [protocolo.md](protocolo.md); tabla completa en [estrategias.csv](../informes/estrategias.csv).
LC = largos y cortos; SL = solo largos. *p corr.* = probabilidad de verlo por suerte, contando todas las pruebas de ese activo.

| # | Activo | Estrategia | Periodo | Sharpe | Máx. caída | CAGR | Nº ops | p corr. | ¿Más Sharpe que comprar y mantener? | Criterios cumplidos |
|---|---|---|---|---|---|---|---|---|---|---|
| — | EURUSD | Comprar y mantener | 1999-2024 | −0,01 | −44 % | 1,0 % | 1 |  |  | referencia |
| 1 | EURUSD | Cruce medias 50/200 [LC] | 1999-2024 | 0,03 | −27 % | 1,4 % | 43 | 0,95 | Sí | 2 de 5 |
| 2 | EURUSD | Precio > media 200 [LC] | 1999-2024 | 0,24 | −26 % | 3,4 % | 173 | 0,46 | Sí | 3 de 5 |
| 3 | EURUSD | Momentum 12 meses [LC] | 1999-2024 | −0,04 | −49 % | 0,8 % | 174 | 0,99 | No | 2 de 5 |
| 4 | EURUSD | Momentum 1+3+12 meses [LC] | 1999-2024 | 0,08 | −29 % | 1,9 % | 408 | 0,75 | Sí | 3 de 5 |
| 5 | EURUSD | Donchian 20/10 [LC] | 1999-2024 | −0,03 | −40 % | 1,0 % | 287 | 0,97 | No | 0 de 5 |
| 6 | EURUSD | Donchian 55/20 [LC] | 1999-2024 | 0,13 | −28 % | 2,3 % | 113 | 0,72 | Sí | 3 de 5 |
| 7 | EURUSD | RSI 14 (30/70) [LC] | 1999-2024 | −0,07 | −18 % | 1,1 % | 86 | 1,00 | No | 0 de 5 |
| 8 | EURUSD | Bollinger 20,2 [LC] | 1999-2024 | −0,20 | −30 % | 0,0 % | 207 | 1,00 | No | 0 de 5 |
| 9 | EURUSD | RSI 2 con tendencia [LC] | 1999-2024 | 0,04 | −18 % | 1,7 % | 265 | 0,88 | Sí | 1 de 5 |
| 10 | EURUSD | Momentum 12m + filtro volatilidad [LC] | 1999-2024 | −0,16 | −51 % | 0,0 % | 282 | 1,00 | No | 1 de 5 |
| 11 | EURUSD | Momentum 12m + volatilidad objetivo [LC] | 1999-2024 | −0,04 | −46 % | 0,9 % | 174 | 0,99 | No | 2 de 5 |
| — | BTCEUR | Comprar y mantener | 2015-2024 | 1,29 | −83 % | 92,8 % | 1 |  |  | referencia |
| 12 | BTCEUR | Cruce medias 50/200 [LC] | 2015-2024 | 0,82 | −82 % | 39,2 % | 16 | 0,73 | No | 0 de 5 |
| 13 | BTCEUR | Precio > media 200 [LC] | 2015-2024 | 0,83 | −88 % | 41,0 % | 62 | 0,60 | No | 0 de 5 |
| 14 | BTCEUR | Momentum 12 meses [LC] | 2015-2024 | 0,98 | −89 % | 55,7 % | 32 | 0,88 | No | 0 de 5 |
| 15 | BTCEUR | Momentum 1+3+12 meses [LC] | 2015-2024 | 1,13 | −73 % | 56,6 % | 158 | 0,18 | No | 0 de 5 |
| 16 | BTCEUR | Donchian 20/10 [LC] | 2015-2024 | 0,70 | −84 % | 27,9 % | 129 | 0,20 | No | 0 de 5 |
| 17 | BTCEUR | Donchian 55/20 [LC] | 2015-2024 | 0,81 | −77 % | 35,8 % | 54 | 0,50 | No | 0 de 5 |
| 18 | BTCEUR | RSI 14 (30/70) [LC] | 2015-2024 | −0,81 | −99 % | −41,6 % | 52 | 1,00 | No | 0 de 5 |
| 19 | BTCEUR | Bollinger 20,2 [LC] | 2015-2024 | −1,15 | −100 % | −54,9 % | 103 | 1,00 | No | 0 de 5 |
| 20 | BTCEUR | RSI 2 con tendencia [LC] | 2015-2024 | −0,15 | −75 % | −9,6 % | 145 | 0,99 | No | 0 de 5 |
| 21 | BTCEUR | Cruce medias 50/200 [SL] | 2015-2024 | 1,25 | −66 % | 76,2 % | 8 | 0,90 | No | 0 de 5 |
| 22 | BTCEUR | Precio > media 200 [SL] | 2015-2024 | 1,33 | −66 % | 80,9 % | 31 | 0,57 | Sí | 1 de 5 |
| 23 | BTCEUR | Momentum 12 meses [SL] | 2015-2024 | 1,26 | −80 % | 81,7 % | 16 | 0,94 | No | 0 de 5 |
| 24 | BTCEUR | Momentum 1+3+12 meses [SL] | 2015-2024 | 1,40 | −59 % | 71,7 % | 79 | 0,14 | Sí | 1 de 5 |
| 25 | BTCEUR | Donchian 20/10 [SL] | 2015-2024 | 1,31 | −68 % | 63,5 % | 71 | 0,15 | Sí | 1 de 5 |
| 26 | BTCEUR | Donchian 55/20 [SL] | 2015-2024 | 1,46 | −58 % | 75,6 % | 27 | 0,11 | Sí | 3 de 5 |
| 27 | BTCEUR | RSI 14 (30/70) [SL] | 2015-2024 | 0,47 | −58 % | 11,0 % | 20 | 1,00 | No | 0 de 5 |
| 28 | BTCEUR | Bollinger 20,2 [SL] | 2015-2024 | 0,09 | −80 % | −3,7 % | 46 | 1,00 | No | 0 de 5 |
| 29 | BTCEUR | RSI 2 con tendencia [SL] | 2015-2024 | 0,14 | −39 % | 0,4 % | 86 | 1,00 | No | 0 de 5 |
| 30 | BTCEUR | Comprado + filtro volatilidad [SL] | 2015-2024 | 1,03 | −80 % | 53,0 % | 47 | 1,00 | No | 0 de 5 |
| 31 | BTCEUR | Comprado + volatilidad objetivo [SL] | 2015-2024 | 1,24 | −73 % | 70,6 % | 1 | 1,00 | No | 0 de 5 |
| — | NDX | Comprar y mantener | 1986-2024 | 0,52 | −83 % | 14,1 % | 1 |  |  | referencia |
| 32 | NDX | Cruce medias 50/200 [SL] | 1986-2024 | 0,61 | −40 % | 14,0 % | 24 | 0,46 | Sí | 4 de 5 |
| 33 | NDX | Precio > media 200 [SL] | 1986-2024 | 0,56 | −56 % | 12,1 % | 135 | 0,68 | Sí | 4 de 5 |
| 34 | NDX | Momentum 12 meses [SL] | 1986-2024 | 0,56 | −46 % | 13,2 % | 67 | 0,80 | Sí | 3 de 5 |
| 35 | NDX | Momentum 1+3+12 meses [SL] | 1986-2024 | 0,53 | −36 % | 9,7 % | 254 | 0,56 | Sí | 2 de 5 |
| 36 | NDX | Donchian 20/10 [SL] | 1986-2024 | 0,36 | −44 % | 7,2 % | 237 | 0,99 | No | 0 de 5 |
| 37 | NDX | Donchian 55/20 [SL] | 1986-2024 | 0,45 | −43 % | 8,5 % | 110 | 0,89 | No | 0 de 5 |
| 38 | NDX | RSI 14 (30/70) [SL] | 1986-2024 | 0,11 | −45 % | 3,6 % | 45 | 1,00 | No | 0 de 5 |
| 39 | NDX | Bollinger 20,2 [SL] | 1986-2024 | 0,29 | −47 % | 6,8 % | 160 | 0,96 | No | 0 de 5 |
| 40 | NDX | RSI 2 con tendencia [SL] | 1986-2024 | 0,39 | −37 % | 6,7 % | 316 | 0,31 | No | 0 de 5 |
| 41 | NDX | Comprado + filtro volatilidad [SL] | 1986-2024 | 0,58 | −81 % | 13,3 % | 136 | 0,36 | Sí | 4 de 5 |
| 42 | NDX | Comprado + volatilidad objetivo [SL] | 1986-2024 | 0,67 | −52 % | 13,8 % | 1 | 0,03 | Sí | 5 de 5 |
| 43 | NDX | Cambio de mes [SL] | 1986-2024 | 0,43 | −35 % | 7,6 % | 460 | 0,30 | No | 0 de 5 |

## Otros experimentos (22-12-2026)

| # | Experimento | Resultado | Conclusión |
|---|---|---|---|
| 44 | Calibración con 1.000 mercados sintéticos | 1,5 % de falsas alarmas; detecta el 90 % de las tendencias fuertes y el 6,5 % de las moderadas (25 años) | Instrumento prudente y poco sensible |
| 45 | Réplica de la candidata (volatilidad objetivo) en S&P 500 1928-1985 y 6 mercados más | p = 0,70 en la prueba principal; mejora en 4 de 6 | **No se mantiene** |
| 46 | Candidata en el Nasdaq sin 1998-2003 | Sharpe 0,73 frente a 0,64; p = 0,005 | No la explica la burbuja. Sin explicar |
| 47 | 80 configuraciones por activo, PBO y walk-forward | PBO entre 41 % y 67 %; el walk-forward solo mejora a comprar y mantener en EURUSD (0,11 frente a −0,15) | Optimizar es casi lanzar una moneda |
| 48 | Regresión logística y LightGBM a 5 días | AUC entre 0,48 y 0,53; ningún p < 0,05 | Sin capacidad de predicción demostrable |
| 49 | LightGBM con partición aleatoria (trampa) | AUC entre 0,59 y 0,63 | Mezclar pasado y futuro engaña |
| 50 | Mismas estrategias con EURUSD de Yahoo y del BCE | RSI 14 pasa de −0,04 a 0,32 con los datos malos | Se descarta Yahoo para EURUSD |
| 51 | Bitcoin con Yahoo y con Bitstamp desde 2017 | El Sharpe cambia 0,04 de media y 0,10 como mucho | La fuente no altera las conclusiones |
| 52 | Cartera de un tercio por activo, 2015-2024 | Momentum: Sharpe 1,44 y caída del 24 %. Comprada: 1,35 y 44 % | Pista a favor de diversificar; pocos años |

## Ronda 2: predecir la volatilidad (22-12-2026)

Reglas en [protocolo_ronda2.md](protocolo_ronda2.md). Mejora = diferencia de QLIKE frente a la EMA 0,94; p corregido por Holm.

| # | Experimento | Resultado | Conclusión |
|---|---|---|---|
| 53 | Calibración con 120 mercados simulados | 3 % de falsas alarmas; detecta el 95 % de las mejoras del GJR | Instrumento sensible |
| 54 | 10 predictores en Nasdaq, 1990-2024 | HAR intradía +0,055, LightGBM +0,049, Combinación +0,046, GJR +0,031 (p < 0,001) | Mejoran a la referencia |
| 55 | 9 predictores en EURUSD, 2003-2024 | EMA ajustada +0,015 (p = 0,03); el resto no | Mejora pequeña |
| 56 | 10 predictores en BTC, 2019-2024 | HAR intradía +0,120 (p = 0,24) | No demostrado; pocos años |
| 57 | Réplica en 6 bolsas | Combinación 6 de 6, HAR intradía 5, GJR 4, LightGBM 4 (hacían falta 4) | **Se mantienen** |
| 58 | VaR del 1 % en Nasdaq | Campana normal: 1,6-2,2 % de fallos. Distribución real: 1,1-1,3 % en los modelos de filtro | La campana normal subestima el riesgo |
| 59 | Predicción a 21 días (informativo) | Combinación: +0,048 en Nasdaq, +0,017 en EURUSD, +0,160 en BTC | Misma lectura |

## Ronda 3: tendencia en muchos mercados (22-12-2026)

Reglas en [protocolo_ronda3.md](protocolo_ronda3.md).

| # | Experimento | Resultado | Conclusión |
|---|---|---|---|
| 60 | Tendencia 1+3+12 meses en 26 fondos, largos y cortos, 2008-2024 | Sharpe 0,18; p del momento 0,34; en condiciones duras −0,06 | **No aprueba** (0 de 4 criterios) |
| 61 | Igual, solo largos (informativo) | Sharpe 0,33; alfa +0,6 % anual (p = 0,25) | No demostrado |
| 62 | La misma regla en 9 divisas, 1972-2024 | Sharpe 1,02 hasta 1990 y 0,13 después; diferencia p = 0,002 | **Se confirma** el declive |
| 63 | Control añadido después: seis divisas contando los intereses | 0,96 hasta 1990 y 0,06 después | Los intereses no explican el declive |

## Ronda 4: Kronos (22-12-2026)

Reglas en [protocolo_kronos.md](protocolo_kronos.md). Volatilidad diaria de BTC, julio a diciembre de 2024.

| # | Experimento | Resultado | Conclusión |
|---|---|---|---|
| 64 | Kronos-small, 30 futuros, frente al HAR | QLIKE 3,79 frente a 3,02 (p < 0,001) | **Kronos es peor** |
| 65 | Igual, calibrado | 3,77 frente a 3,02 (p < 0,001) | **Kronos es peor** |
| 66 | Periodo que pudo ver al entrenarse (febrero-junio de 2024) | También pierde, por 0,67 | No se aprecia que recuerde |
| 67 | Dirección del día siguiente (informativo) | 47,8 % de aciertos en 184 días | Como una moneda |
| 68 | Diagnóstico añadido después | Su volatilidad sigue la dispersión del precio (0,53) más que la agitación reciente (0,24) | Hipótesis, sin demostrar |

## Réplica del cruce de medias 50/200 (22-12-2026)

Reglas en la adenda 3 del [protocolo](protocolo.md). Datos: [replica_cruce.csv](../informes/replica_cruce.csv).

| # | Experimento | Resultado | Conclusión |
|---|---|---|---|
| 70 | Cruce 50/200, solo largos, en S&P 500 1928-1985 y 6 mercados más | Principal: p = 0,016. Más Sharpe en 3 de 6 (hacían falta 5) | **No se mantiene** |
| 71 | Control añadido después: ¿reduce las caídas más que entrar y salir al azar el mismo tiempo? | Cae menos que comprar y mantener en 7 de 7, pero solo en 4 mejor que el azar (≤ 1 % de las veces) | Pista sobre las caídas, sin demostrar |

Los índices no incluyen dividendos, y eso favorece al cruce: comprar y mantener los habría cobrado siempre.

## Ronda 5: segundo análisis tras el límite de pérdidas (23-12-2026)

Reglas en [protocolo_ronda5.md](protocolo_ronda5.md). Cruce 50/200, solo largos, 29 mercados, 2001-2024. Límite a 5 movimientos típicos. Todo frente a no poner límite (Sharpe 0,44), salvo la 78.

| # | Experimento | Resultado | Conclusión |
|---|---|---|---|
| 77 | **H1.** Límite con segundo análisis (E) | +0,03 (−0,06 a +0,12); p corregida = 0,50; mejora en 15 de 29 | **No aprueba** |
| 78 | **H2.** Segundo análisis (E) frente a volver si se recupera (D) | +0,02 (−0,03 a +0,08); p corregida = 0,50; mejora en 14 de 29 | **No aprueba** |
| 79 | Límite y esperar a una señal nueva (B) | +0,07 (−0,09 a +0,23); 18 de 29 | Informativo: no se distingue de cero |
| 80 | Límite y volver al día siguiente (C) | −0,05 (−0,08 a −0,01); 8 de 29 | Informativo: empeora |
| 81 | Límite y volver si se recupera (D) | +0,01 (−0,03 a +0,05); 16 de 29 | Informativo: no se distingue de cero |
| 82 | Ocho variantes de E (sensibilidad) | De +0,02 a +0,07, todas con el cero dentro del intervalo | Los ajustes no cambian la conclusión |

**Consecuencia:** el robot no lleva límite de pérdidas por defecto, como fijaba el protocolo.

## Ronda 6: la cartera completa (23-12-2026)

Reglas en [protocolo_ronda6.md](protocolo_ronda6.md). Nasdaq, EURUSD y BTC (desde 2015), 2001-2024.

| # | Experimento | Resultado | Conclusión |
|---|---|---|---|
| 83 | **H1.** Cartera con cruce 50/200 frente a comprar y mantener, con el mismo reparto | +0,05 de Sharpe (−0,39 a +0,50); p corregida = 0,83 | **No aprueba** |
| 84 | **H2.** Repartir por riesgo frente a poner el mismo dinero | −0,23 (−0,47 a +0,02); p corregida = 0,96 | **No aprueba.** El reparto igual gana por Bitcoin |
| 85 | Señales deslizadas en el tiempo (1.100 desplazamientos) | Igual o mejor Sharpe en el 13 %; igual o menor caída en el 7 % | Informativo: pista sobre las caídas, sin demostrar |
| 86 | Cinco variantes de la cartera (sensibilidad) | Sharpe entre 0,54 y 0,78; la base, 0,74 | Informativo: no cambian la conclusión |

## Ronda 7: machine learning (23-12-2026)

Reglas en [protocolo_ronda7.md](protocolo_ronda7.md). 29 mercados, una fila por semana, examen año a año de 2008 a 2024. Mezcla de regresión logística, bosque y LightGBM.

| # | Experimento | Resultado | Conclusión |
|---|---|---|---|
| 88 | **H1.** ¿Predice si subirá la semana siguiente? | Error mayor que el de la referencia (p = 0,66); acierta el 50,7 % | **No aprueba** |
| 89 | **H2.** ¿Gana algo tras costes? | Sharpe −0,23 (−0,67 a +0,20) | **No aprueba** |
| 90 | **H3.** ¿Mejora a seguir la tendencia de 12 meses? | −0,33 (−0,78 a +0,10) | **No aprueba** |
| 91 | Los tres modelos por separado | Entre el 50,3 % y el 51,2 % de aciertos; Sharpe entre −0,43 y −0,08 | Informativo: ninguno predice |
| 92 | Control: ¿será una semana más movida de lo normal? | Acierta el 54,6 %, p < 0,001 | La máquina funciona |
| 93 | Demostración: examen con semanas al azar frente a años en orden (pregunta a tres meses) | 67 % frente a 51 %; decir siempre "sube", 57 % | El reparto al azar engaña |

## Ronda 8: redes neuronales (23-12-2026)

Reglas en [protocolo_ronda8.md](protocolo_ronda8.md). Mismos datos y examen que la ronda 7. Mezcla de una red densa y una con memoria (LSTM).

| # | Experimento | Resultado | Conclusión |
|---|---|---|---|
| 94 | **H1.** ¿Predicen la dirección? | p = 0,07; corregida, 0,22. Aciertan el 50,1 % | **No aprueba** |
| 95 | **H2.** ¿Ganan algo tras costes? | Sharpe −0,17 (−0,70 a +0,31) | **No aprueba** |
| 96 | **H3.** ¿Mejoran a los modelos de la ronda 7 en la agitación? | Tienen más error (p = 0,98) | **No aprueba** |
| 97 | Cada red por separado | Dirección: 50,2 % y 49,4 %. Agitación: 55,5 % y 53,4 % | Informativo |
| 98 | Añadidas después: modelos sencillos reentrenados cada dos años, y media de sencillos y redes | Las redes no mejoran a los primeros (p = 0,86) ni la media a los sencillos (p = 0,81) | No cambian la conclusión |

## Ronda 9: tres mejoras posibles para el robot (24-12-2026)

Reglas en [protocolo_ronda9.md](protocolo_ronda9.md); resultados en el [informe 10](../informes/10_mejoras_robot.md). El robot en marcha no se ha tocado.

| # | Experimento | Resultado | Conclusión |
|---|---|---|---|
| 99 | **H1.** Repartir con el medidor bueno (Combinación) en vez del sencillo | Riesgo un 1,9 % más estable (−1,7 a +5,3); p corregida = 0,40. Nasdaq +15 %, BTC +2 %, EURUSD −11 % | **No aprueba** |
| 100 | **H2.** Mezclar tres velocidades (12/50, 25/100 y 50/200) en 29 mercados | +0,06 de Sharpe (−0,13 a +0,23); p corregida = 0,53; mejora en 18 de 29 | **No aprueba** |
| 101 | **H3.** Añadir oro y bonos a la cartera, 2006-2024 | −0,01 de Sharpe (−0,40 a +0,38); p corregida = 0,53. Peor caída, del 11,7 % al 8,7 %, pero mayor a igual riesgo | **No aprueba** |
| 102 | H1 con la EMA ajustada | Un 9 % menos estable | Informativo: tampoco |
| 103 | H2 moviendo los números un 20 % (nueve versiones de cada) | Sharpe entre 0,42 y 0,53 con una velocidad; entre 0,47 y 0,52 con tres | Informativo: la mezcla depende menos del número elegido |
| 104 | H3 con solo oro, solo bonos y las carteras sin tocar | Sharpe entre 0,78 y 0,82; la del robot, 0,85 | Informativo |

## Ronda 10: el medidor bueno en otras bolsas (24-12-2026)

Reglas en [protocolo_ronda10.md](protocolo_ronda10.md). Sale de la ronda 9, donde solo el Nasdaq mejoró con claridad. Mide si el riesgo es más estable, no si se gana más.

| # | Experimento | Resultado | Conclusión |
|---|---|---|---|
| 105 | Medidor bueno frente al sencillo en seis bolsas, 1989-2024 | Riesgo un 11 % más estable (8 a 14); p < 0,001; mejora en 6 de 6; comisiones, 0,02 puntos más como mucho | **Aprueba** |
| 106 | Por épocas | 9 % hasta 2009 y 13 % desde 2010 | Se mantiene |
| 107 | Cuánto cambiaría el robot si lo usara en el Nasdaq | 1,4 puntos de la cuenta de media; 6 como mucho | Efecto pequeño |

## Comprobación del simulador por eventos (23-12-2026)

No es una búsqueda de estrategias: se comparan los dos simuladores con las 43 pruebas ya registradas. Datos: [validacion_motor.csv](../informes/validacion_motor.csv).

| Comprobación | Resultado |
|---|---|
| Sin comisiones y ajustando a diario | Idénticos: 7,5·10⁻¹⁶ de diferencia máxima en un día |
| Con comisiones y ajustando si se desvía un 20 % | Diferencia de Sharpe: mediana 0,0004; máxima 0,02 en solo largos y 0,075 con cortos |
| Comprar a la apertura siguiente en vez de al cierre (Nasdaq desde 2001, y BTC) | El Sharpe cambia entre −0,04 y +0,04 |

**Cartera de varios mercados.** Con un solo mercado da lo mismo que el simulador por eventos, y con tres, lo mismo que la cuenta directa. Se provocaron siete errores en el código y las pruebas detectaron los siete. Con el cruce 50/200 en Nasdaq, BTC y EURUSD (2015-2024) solo se ha mirado cómo reparte el dinero, **no cuánto gana**: de media, 21 % en Nasdaq, 5 % en BTC, 64 % en EURUSD y 10 % guardado. Para no depender de un solo mercado se fija un máximo del 40 % en cada uno: el EURUSD baja al 38 % y lo guardado sube al 35 %. El 40 % se eligió por concentración de riesgo, sin mirar ganancias.

**Defecto de los datos:** en `^NDX` de Yahoo, la apertura repite el cierre anterior casi todos los días antes de 2001. Ningún resultado publicado del Nasdaq depende de ella. Solo la usa un diagnóstico que `scripts/11_replica_volatilidad.py` muestra en pantalla (qué parte de la varianza ocurre de noche) y que no vale antes de 2001.

## Ensayo del robot con dinero ficticio (23-12-2026)

Reglas en [protocolo_robot.md](protocolo_robot.md). No busca estrategias: comprueba que en directo haría lo mismo que el simulador. Revive 2023 y 2024 día a día (`scripts/31_ensayo_robot.py`).

| Cómo se enciende | Diferencia con el simulador tras 2 años | Diferencia en 8 semanas (95 % de las veces) |
|---|---|---|
| Cada medianoche | 0,00 % | 0,00 % |
| Cada mañana | 0,59 % | menos de 0,35 % |
| Por las mañanas, apagado 1 de cada 5 días | 0,32 % | menos de 0,32 % |

**Repetido el 24-12-2026 con las reglas de la cuenta 2** (medidor bueno en el Nasdaq): 0,00 %, 0,21 % y −0,38 % tras dos años; en 8 semanas, 0,00 %, 0,27 % y 0,32 %.

## Exploraciones sueltas

Miradas rápidas a los datos de desarrollo, sin protocolo previo. Sirven para entender, no para aprobar nada, pero también cuentan como intentos.

| # | Pregunta | Resultado | Conclusión |
|---|---|---|---|
| 69 | Nasdaq: ¿qué pasa al día siguiente si el precio está muy por debajo de su media de 200 (el 10 % de días más alejados)? | Se mueve un 2,3 % de media, frente al 1,0 % de un día normal. Sube el 51 % de las veces, frente al 55 % | Avisa de agitación, no de rebote |
| 72 | ¿Agita igual una bajada fuerte que una subida fuerte? (más de 1,5 veces lo esperado) | Movimiento al día siguiente frente a un día tranquilo: Nasdaq, +29 % tras bajar y −6 % tras subir; BTC, +58 % y +42 %; EURUSD, +2 % y +6 % | Asimetría clara solo en el Nasdaq |
| 73 | Con un cierre igual de tranquilo, ¿importa lo que se movió por dentro? | Al día siguiente se mueve más: Nasdaq, un 38 % (27 a 50); BTC, un 50 % (23 a 83) | El recorrido del día aporta información |
| 74 | ¿Y si la Combinación contara dos veces la misma pieza? (Nasdaq) | Repetir la EMA empeora en 30 de 35 años | Conviene que las piezas sean distintas |
| 75 | Ajustar el tamaño a diario o solo si se desvía un 20 % (se miran costes y riesgo, no ganancias) | Coste anual: BTC, 1,64 % y 0,49 %; Nasdaq, 0,18 % y 0,05 %. El riesgo se aleja un 7-8 % de lo pedido | Se adopta el 20 % |
| 76 | Tras un stop del 5 %, ¿esperar, volver al día siguiente o volver al recuperar el precio de venta? (cruce 50/200 solo largos; se mira el comportamiento, no las ganancias) | BTC: fuera el 86 %, 0 % y 3 % de los días con señal de compra; 7, 17 y 15 stops. Nasdaq desde 2001: 20 %, 0 % y 1 %; 6, 7 y 8 stops | Esperar deja fuera demasiado tiempo. Volver sin condición encadena stops en las caídas largas (hasta 8 en 22 sesiones) |
| 87 | Demostración de sobreajuste: árbol de decisión sobre la dirección diaria del Nasdaq, de 1 pregunta a sin límite. Estudia hasta 2009 y se examina en 2010-2024 | Sin límite: 100 % en lo estudiado y 51 % en lo nuevo. Decir siempre "sube": 56 %. Ninguna profundidad supera ese 56 % | Memoriza. Con monedas al aire también llega al 100 % |
