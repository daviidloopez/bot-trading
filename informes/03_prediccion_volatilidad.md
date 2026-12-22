# Informe 3: predecir la volatilidad

*22-12-2026. Segunda ronda. Periodo de desarrollo hasta el 31-12-2024; el test sigue cerrado. Reglas fijadas de antemano en [protocolo_ronda2.md](../experimentos/protocolo_ronda2.md).*

## En resumen

- **La volatilidad sí se puede predecir, y se confirma en otros mercados.** Es el primer resultado del proyecto que supera la réplica.
- **El mejor compromiso es combinar tres filtros.** Mejora a la referencia en el Nasdaq y en los seis mercados de réplica.
- **Casi todo el mérito es del filtro más simple.** En Nasdaq y EURUSD, una media exponencial de una línea consigue cerca del 90 % de la mejora total que hemos logrado sobre no hacer nada (volatilidad constante).
- **La inteligencia artificial no aporta más** que una fórmula con cuatro números.
- **Esto sirve para medir el riesgo, no para ganar dinero.** Saber cuánto se moverá no dice hacia dónde.

![Envolvente del Nasdaq](graficos/envolvente_nasdaq.png)

*La zona azul se calcula cada día con datos hasta el día anterior.*

## 1. Qué se comparó

Diez formas de contestar a "¿cuánto se moverá mañana?", desde una media constante hasta LightGBM. La **referencia** es la EMA 0,94: la varianza de mañana es un 94 % la de hoy y un 6 % el movimiento de hoy al cuadrado.

Antes se comprobó el método en 120 mercados simulados donde se conoce la volatilidad verdadera. Da un 3 % de falsas alarmas y detecta el 95 % de las mejoras reales del GJR-GARCH. A diferencia de la ronda 1, **aquí el instrumento es sensible**.

## 2. Resultados

![Mejora de cada predictor](graficos/mejora_predictores.png)

*A la derecha del cero, mejor que la referencia. Los intervalos no descuentan que se hacen 26 comparaciones; la tabla sí.*

| Activo | Modelos que mejoran a la referencia, ya corregidos | Lectura |
|---|---|---|
| Nasdaq | HAR intradía, LightGBM, Combinación y GJR-GARCH | Mejora clara |
| EURUSD | EMA ajustada (p = 0,03) | Mejora pequeña: basta con dar más memoria al filtro |
| Bitcoin | Ninguno (el mejor, p = 0,24) | Las mejoras son mayores, pero 6 años son pocos |

**Lo que los números cuentan de cada mercado:**
- **En el Nasdaq las bajadas asustan más.** Una caída agita el día siguiente unas cuatro veces más que una subida del mismo tamaño.
- **En EURUSD esa diferencia casi no existe.** Tiene lógica: que baje el euro es que sube el dólar.
- **El EURUSD tiene más memoria.** Un sobresalto tarda unos 23 días en perder la mitad de su efecto; en el Nasdaq, unos 10.

## 3. ¿Se repite en otros mercados?

![Réplica](graficos/replica_volatilidad.png)

| Modelo | Mercados en los que mejora, de 6 (hacían falta 4) | ¿Se mantiene? |
|---|---|---|
| **Combinación** | **6** | Sí |
| HAR intradía | 5 | Sí |
| GJR-GARCH | 4 | Sí |
| LightGBM | 4 | Sí |

La Combinación solo es la mejor en dos de los seis, pero nunca falla. Promediar modelos que se equivocan de forma distinta reduce el error, igual que promediar varias medidas ruidosas. Las seis bolsas se mueven en parte juntas, así que no son seis pruebas del todo independientes.

## 4. ¿Para qué sirve?

El **VaR del 1 %** es una frase: "mañana no perderé más de X, salvo 1 de cada 100 días". Contamos cuántas veces falla en el Nasdaq:

| Modelo | Fallos suponiendo campana normal | Fallos con la distribución real | ¿Fallan en rachas? |
|---|---|---|---|
| Constante | 2,1 % | 1,0 % | **Sí** |
| EMA 0,94 | 1,8 % | 1,2 % | No |
| GJR-GARCH | 1,7 % | 1,1 % | No |
| HAR intradía | 1,8 % | 1,3 % | No |

*Lo prometido es el 1,0 %.*

- **La campana normal falla casi el doble de lo que promete**, sea cual sea el modelo. Es el precio de ignorar las colas gruesas.
- **La volatilidad constante acierta en el número total y aun así no sirve:** todos sus fallos llegan juntos, en plena crisis. Es como un paraguas que solo falla cuando llueve.
- **El mejor en predicción no es el mejor en riesgo.** El HAR intradía se queda corto un 10 % de media. La explicación más probable es que el máximo y el mínimo del día no ven lo que ocurre con la bolsa cerrada, que en esta década es el 36 % de la varianza.

## 5. ¿Se cumplió lo que se esperaba?

Estaba escrito antes de empezar:

| Se esperaba | Pasó |
|---|---|
| EURUSD: mejoras pequeñas o ninguna | Sí |
| Nasdaq: ventaja del GJR | Sí, aunque otros tres van por delante |
| Bitcoin: ventaja del HAR intradía | Es el primero, pero no queda demostrado |
| LightGBM sin ventaja clara | **No del todo:** en el Nasdaq mejora a la referencia y empata con el HAR intradía (p = 0,49) |

## 6. Límites

- La volatilidad verdadera no se ve; se puntúa contra el movimiento del día, que es muy ruidoso.
- La mejora del EURUSD no se ha repetido en otras divisas.
- En Bitcoin, el resultado no depende solo de marzo de 2020: sin ese mes la mejora del HAR intradía sigue siendo parecida (0,10 frente a 0,12).
- No se han vuelto a probar estrategias con estas predicciones. Sería otra prueba más sobre los mismos datos y tendría que contarse como tal.

## Cómo repetirlo

Scripts 09 a 12 de `scripts/`, en orden (antes, el 04, que descarga las bolsas de réplica). Tablas: [volatilidad.csv](volatilidad.csv), [volatilidad_replica.csv](volatilidad_replica.csv) y [riesgo.csv](riesgo.csv).

## Fuentes

- Hansen y Lunde (2005), [A Forecast Comparison of Volatility Models: Does Anything Beat a GARCH(1,1)?](https://econpapers.repec.org/RePEc:jae:japmet:v:20:y:2005:i:7:p:873-889) En divisas no encuentran nada mejor; en acciones de IBM sí, los modelos asimétricos. Coincide con lo nuestro.
- Patton (2011), [Volatility Forecast Comparison Using Imperfect Volatility Proxies](https://econpapers.repec.org/RePEc:eee:econom:v:160:y:2011:i:1:p:246-256).
- Audrino y Chassot, [HARd to Beat](https://arxiv.org/html/2406.08041v1). En 1.445 acciones, el HAR gana al aprendizaje automático con las mismas entradas.

*De estos tres se han consultado los resúmenes, no los artículos completos.*
