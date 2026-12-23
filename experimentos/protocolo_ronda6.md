# Protocolo de la ronda 6: la cartera completa

> Escrito y guardado en Git **antes** de mirar cuánto gana la cartera. Fecha: 23-12-2026. El test sigue cerrado (datos hasta el 31-12-2024).

## 1. La pregunta

El robot ya está completo: tres mercados, una señal para cada uno, reparto por riesgo, máximo por mercado y dinero guardado si no hay señal.
**¿Lo hace mejor que comprar y no tocar nada?**

**Lo que ya se sabía al escribir esto, y quita valor a la prueba:**
- El cruce 50/200 ya se probó por separado en estos tres mercados (ronda 1) y en otros siete (pruebas 70 y 71). No aprobó.
- La regla de invertir menos cuando el mercado se agita tampoco se mantuvo en otros mercados (ronda 1, réplica).
- De la cartera solo se ha mirado cómo reparte el dinero, no cuánto gana.

Así que **no es una prueba con datos vírgenes**. Aprobar aquí no bastaría para creérselo; suspender sí dice algo.

## 2. Qué se simula

| Pieza | Regla |
|---|---|
| Mercados | Nasdaq 100, EURUSD (BCE) y Bitcoin en euros |
| Señal | Cruce de medias 50/200. Solo largos en Nasdaq y Bitcoin; largos y cortos en EURUSD |
| Reparto | Inverso al movimiento de cada mercado (medidor simple, EMA 0,94) |
| Máximo | 40 % del dinero por mercado. Lo que sobra se guarda |
| Ajustes | Se mira cada día y se toca si se desvía más de un 20 % |
| Límite de pérdidas | No lleva (ronda 5) |
| Costes | Los de siempre: 0,03 % en Nasdaq, 0,01 % en EURUSD más un 0,5 % anual, 0,40 % en Bitcoin |
| Dinero guardado | Cobra el euríbor a 3 meses |

**Periodo:** de enero de 2001 (antes las aperturas del Nasdaq no son fiables) a diciembre de 2024. Bitcoin entra el 1 de octubre de 2015, cuando tiene un año de historia; antes, su parte
no existe y la cartera es de dos mercados.

| | Señal | Reparto |
|---|---|---|
| **P. Cartera completa** | Cruce 50/200 | Por riesgo |
| **R. Comprar y mantener** | Siempre comprado en los tres | Por riesgo, con el mismo máximo |
| **Q. Mismo dinero** | Cruce 50/200 | A partes iguales entre los mercados que haya, con el mismo máximo |

R lleva el mismo reparto que P para que la única diferencia sea la señal.

## 3. Qué hace falta para aprobar

Retornos semanales por encima de la caja. Diferencia de Sharpe con bootstrap por bloques (4.000 repeticiones, bloques de 8 semanas de media), a una cola. Las dos p, corregidas con Holm.

| | Comparación | Aprueba si (todo) |
|---|---|---|
| **H1** | P frente a R: ¿aporta algo la señal? | p < 0,05, y sigue siendo mejor con costes dobles |
| **H2** | P frente a Q: ¿aporta algo repartir por riesgo? | Lo mismo |

**Qué se hará con el resultado:**
- H1 aprobada → candidata seria. Haría falta repetirla en otros mercados antes de creérsela.
- H1 suspendida → no hay ventaja demostrada. El robot puede ir igualmente a la fase de dinero ficticio, **como ejercicio de ingeniería** y sin esperar que gane.
- H2 suspendida → se mantiene el reparto por riesgo solo si reduce la caída máxima; es una decisión de prudencia, no de rentabilidad.

## 4. Se mira, pero no decide

- Caída máxima de cada cartera, tal cual y a igual riesgo.
- **¿Acierta el momento?** Se deslizan las señales en el tiempo (todos los desplazamientos posibles de al menos 26 semanas): mismo tiempo invertido, momentos equivocados.
  Se cuenta cuántas veces sale igual o mejor, en Sharpe y en caída máxima.
- Desde octubre de 2015, con los tres mercados.
- Sensibilidad, cambiando una cosa cada vez: sin máximo por mercado; banda del 0 % y del 50 %; Bitcoin también en corto; señal "precio sobre su media de 200". **No se elegirá la mejor.**

## 5. Limitaciones conocidas

- **Tres mercados son pocos.** Solo se detectaría una mejora muy grande. Lo más probable es que salga "no demostrado", aunque hubiera algo.
- Nasdaq y Bitcoin se eligieron sabiendo que hoy existen y que subieron mucho. Eso favorece a R.
- Se supone cubierto el cambio entre euros y dólares.
