# Informe 1: primera ronda de pruebas

*22-12-2026. Periodo de desarrollo hasta el 31-12-2024. El test (2025 en adelante) sigue cerrado.*

## En resumen

- **Probamos 43 estrategias de libro. Ninguna queda en pie.** Una aprobó los cinco criterios (Nasdaq ajustando la exposición según la volatilidad), pero no superó la repetición en otros mercados.
- **Eso no demuestra que no funcionen.** Con un solo activo y 10-40 años de datos, nuestro instrumento solo detecta ventajas grandes.
- **El EURUSD de Yahoo está mal**, y sus errores fabrican estrategias que parecen ganar dinero. Lo hemos cambiado por el tipo oficial del Banco Central Europeo.
- **Lo que sí se puede predecir es cuánto se moverá el mercado, no hacia dónde.** Es la pista más prometedora para seguir.
- **El test sigue sin abrirse.** Ninguna estrategia se ha ganado gastarlo.

## 1. Primero, los datos

Antes de medir hay que calibrar. Cada serie se comparó con otra independiente (`scripts/01_auditoria_datos.py`):

| Serie | Comparada con | Resultado |
|---|---|---|
| EURUSD de Yahoo | Banco Central Europeo | **Mala.** En 2023 y 2024, apertura = cierre en el 98-100 % de los días. En 2008, varios precios de agosto aparecen en otros meses porque la fecha tiene el día y el mes cambiados |
| Bitcoin en euros de Yahoo | Bitstamp y Binance | Buena. Correlación de retornos 0,987 con Bitstamp |
| Nasdaq 100 de Yahoo | QQQ, un fondo real | Buena. Correlación 0,979 |

**¿Importa mucho?** Estas son las mismas estrategias con los dos EURUSD:

![Los datos malos fabrican reversión a la media](graficos/datos_malos.png)

RSI, Bollinger y RSI 2 pasan de no ganar nada a parecer rentables. La causa: un precio erróneo es un pico que al día siguiente "vuelve", justo lo que busca la reversión a la media. Con datos malos habríamos celebrado un error de Yahoo.

## 2. Después, el instrumento

Antes de usar la batería con datos reales se probó en mercados inventados, donde la respuesta es conocida:

![Calibración](graficos/calibracion.png)

- **Un paseo aleatorio, donde no hay nada que encontrar, "descubre" algo el 24 % de las veces** si no se tiene en cuenta que se han probado 11 estrategias. Corrigiendo, el 1,5 %.
- **Con una tendencia moderada solo la detectamos el 6,5 % de las veces.** Por eso "no aprobada" significa "no demostrada".

## 3. Las 43 pruebas

![Sharpe de las 43 pruebas](graficos/sharpe_43_pruebas.png)

*Cada punto es una estrategia; la raya es el margen de error; la línea discontinua, comprar y mantener. LC = largos y cortos, SL = solo largos.*

El **Sharpe** es lo que ganas dividido entre lo que oscila. Fíjate en lo anchas que son las rayas: la mayoría incluyen a comprar y mantener.

| Activo | Lo mejor que salió | Sharpe | Comprar y mantener | Caída máxima (frente a comprar) | ¿Aprueba? |
|---|---|---|---|---|---|
| EURUSD | Precio > media de 200 | 0,24 | −0,01 | −26 % (−44 %) | No: p corregido 0,46 |
| Bitcoin | Donchian 55/20, solo largos | 1,46 | 1,29 | −58 % (−83 %) | No: p corregido 0,11 |
| Nasdaq | Volatilidad objetivo | 0,67 | 0,52 | −52 % (−83 %) | **Sí en la ronda 1** |

*p corregido: probabilidad de ver algo así por suerte, contando todas las pruebas hechas en ese activo. Pedíamos menos de 0,05.*

Lo que se repite:
- **En general, seguir la tendencia sale mejor que ir contra ella.** En Bitcoin la reversión con cortos es ruinosa: Bollinger pierde el 99,9 %.
- **En Bitcoin, los cortos restan.** En las nueve reglas, la versión solo largos tiene mejor Sharpe que la de largos y cortos.
- **En Bitcoin y Nasdaq, la tendencia no gana más: sufre menos.** Renta parecido o menos que comprar y mantener, con caídas casi siempre bastante más pequeñas.

## 4. La única aprobada, a examen

La regla: cuando el Nasdaq está más agitado de lo normal, invertir menos. En el papel, casi la misma rentabilidad (13,8 % anual frente a 14,1 %) con mucha menos caída:

![Candidata en el Nasdaq](graficos/candidata_nasdaq.png)

Pero su p corregido (0,029) solo contaba las pruebas del Nasdaq. Contando que miramos tres activos sería ≈ 0,09. Así que, **antes de mirar**, se escribió qué tenía que pasar en otros mercados y se probó sin tocar nada:

![Réplica](graficos/replica.png)

| Condición escrita de antemano | Resultado |
|---|---|
| Funciona en el S&P 500 de 1928 a 1985 (p < 0,05) | **No**: p = 0,70, y el Sharpe es algo peor |
| Mejora en al menos 5 de 6 mercados más | **No**: mejora en 4, y por muy poco |

**No se mantiene**, según la regla que escribimos antes de mirar. Pero tampoco es un caso cerrado:

- En el Nasdaq el efecto es firme: funciona con cualquier ventana entre 10 y 120 días y mejora en los cuatro tramos de la historia. La sospecha era que venía de la burbuja de 2000, pero quitando 1998-2003 sigue apareciendo (p = 0,005).
- En la bolsa de EE. UU. moderna se queda a las puertas: p = 0,057 en el S&P 500 desde 1986.
- Puede ser algo propio de ese mercado y de esta época, o la suerte de haber elegido la mejor de muchas. **Con estos datos no se puede distinguir**, y por eso no se da por buena.

## 5. ¿Y si elegimos los mejores parámetros?

Se probaron 80 configuraciones por activo. "Año a año" significa que cada enero se elige la mejor hasta la fecha y se usa ese año, que es lo que se podría haber hecho de verdad:

| Activo | Mejor Sharpe mirando atrás | Año a año | Comprar y mantener (mismos años) | Probabilidad de sobreajuste |
|---|---|---|---|---|
| EURUSD | 0,40 | 0,11 | −0,15 | 57 % |
| Bitcoin, largos y cortos | 1,21 | −0,05 | 1,17 | 41 % |
| Bitcoin, solo largos | 1,53 | 0,96 | 1,17 | 66 % |
| Nasdaq | 0,62 | 0,48 | 0,55 | 67 % |

La **probabilidad de sobreajuste** es la fracción de veces que la mejor configuración en una mitad de la historia queda por debajo de la mediana en la otra. Una moneda daría un 50 %, así que optimizar aquí es más o menos lanzar una moneda.

## 6. ¿Y con inteligencia artificial?

Una prueba muy básica: predecir si el activo sube en los 5 días siguientes.

| Activo | Modelo | AUC (0,5 = azar) | AUC haciendo trampa | Sharpe | Comprar y mantener |
|---|---|---|---|---|---|
| Nasdaq | Logística | 0,51 | 0,53 | 0,53 | 0,52 |
| Nasdaq | LightGBM | 0,51 | 0,59 | 0,49 | 0,52 |
| EURUSD | Logística | 0,52 | 0,53 | 0,05 | −0,04 |
| EURUSD | LightGBM | 0,51 | 0,60 | 0,02 | −0,04 |
| Bitcoin | Logística | 0,48 | 0,54 | 0,90 | 1,17 |
| Bitcoin | LightGBM | 0,53 | 0,63 | 1,19 | 1,17 |

La **trampa** es mezclar días al azar entre entrenamiento y prueba, un error habitual en tutoriales. Hace que un modelo que no sabe nada parezca saber. Ninguno supera el test de momento.

## 7. Lo que sí hay en los datos

![Autocorrelación](graficos/autocorrelacion.png)

- **Azul:** el movimiento de hoy no dice casi nada de la dirección de mañana.
- **Naranja:** el *tamaño* del movimiento de hoy sí informa del tamaño de los siguientes, durante semanas.

La dirección es casi ruido blanco. La volatilidad es una señal con memoria, y se puede filtrar y predecir. Es terreno del procesado de señal.

La **cartera** también ayuda: un tercio en cada activo con momentum tiene caída máxima del 24 %, frente al 44 % de la misma cartera comprada. Son solo 9 años y el periodo de Bitcoin fue excepcional, así que es una pista, no una prueba.

## 8. Qué puede estar mal en este trabajo

- **Los costes son hipótesis.** Para Bitcoin se usó un 0,40 % por cambio de posición. La tarifa pública de Kraken Pro para cuentas pequeñas es del 0,40 % o el 0,80 % según el tipo de orden, así que podría quedarse corto; con el doble tampoco cambia ninguna conclusión.
- **Solo cierres diarios.** No hay stops, ni velas de 4 h, ni efecto de las órdenes en el precio.
- **Elegimos activos ganadores.** Estudiamos Nasdaq y Bitcoin porque ya sabemos que subieron.
- **El Nasdaq va en dólares y sin dividendos**, y no cuento el cambio de divisa.
- **El S&P 500 anterior a 1960** se evalúa sin descontar el interés del dinero, porque nuestra serie de tipos empieza ese año.
- **El Sharpe deflactado (C3) es poco exigente en el Nasdaq:** comprar y mantener ya sale bien, así que lo aprueba cualquier regla que esté casi siempre comprada.
- **El test no es del todo virgen:** la IA que escribe el código se entrenó con textos que llegan hasta 2026. La prueba limpia de verdad son los datos futuros.

## 9. Siguientes pasos

1. **Predecir la volatilidad.** Es lo único con señal clara: comparar filtros (EMA, GARCH) para estimar el riesgo de mañana. Hecho en el [informe 3](03_prediccion_volatilidad.md).
2. **Tendencia en muchos mercados a la vez.** El estudio clásico usa 67; con uno solo no hay potencia para verla. Hecho en el [informe 4](04_tendencia_muchos_mercados.md).
3. **Registrar predicciones con datos futuros.** Los datos nuevos de verdad solo llegan con el tiempo. En marcha: [medidor de riesgo](../seguimiento/LEEME.md).

## Cómo repetirlo

```powershell
.venv\Scripts\Activate.ps1
```
```powershell
python -m src.data
```

Después, los scripts de `scripts/` en orden, del 01 al 08. Tardan entre unos segundos y un minuto cada uno.

Tablas completas: [estrategias.csv](estrategias.csv), [replica.csv](replica.csv), [ml.csv](ml.csv), [cartera.csv](cartera.csv), [parametros.json](parametros.json). Reglas fijadas de antemano: [protocolo.md](../experimentos/protocolo.md).
