# Informe 2: qué suele funcionar, según lo publicado

*22-12-2026. Búsqueda hecha antes de elegir las estrategias.*

**Cómo leerlo:** 📄 indica que se ha leído el propio artículo; 🔎, que solo se han visto resúmenes de buscador y conviene comprobarlo antes de citarlo.

| Idea | Qué dice la evidencia | Qué salió en nuestras pruebas |
|---|---|---|
| Seguir la tendencia | A favor, **en muchos mercados a la vez** 📄 | Mejora algo en cada activo, pero no es significativo |
| Tendencia en divisas | Funcionó en los 70 y 80; las reglas de medias dejaron de hacerlo a principios de los 90 📄 | Coincide: nada significativo desde 1999 |
| Media de 200 sesiones en bolsa | Mixta: reduce caídas, pero fuera de muestra no bate con claridad al mercado 🔎 | Coincide |
| Tendencia en Bitcoin | A favor del momentum, con dudas por costes y por resultados fuera de muestra 🔎 | Lo más prometedor, sin llegar a demostrarse |
| Invertir menos con volatilidad alta | Discutida: el resultado original no se sostiene bien en tiempo real 🔎 | Coincide: funciona en Nasdaq y no se replica |
| Poner un límite de pérdidas (*stop*) | Depende: ayuda si las caídas tienden a continuar y resta si el precio es azar 🔎. Sobre una media de 200 sesiones no añadió valor 🔎 | Coincide: no se distingue de la suerte en 29 mercados ([informe 6](06_segundo_analisis.md)) |
| Modelos grandes de velas (Kronos) | Solo aparecen resultados de sus autores 🔎 | Peor que una fórmula de cuatro números para la volatilidad de BTC ([informe 5](05_kronos.md)) |

## Detalles que nos afectan

**Tendencia: hacen falta muchos mercados.** 📄 Hurst, Ooi y Pedersen (2017) estudian 67 mercados entre 1880 y 2016. Cada uno por separado tiene un Sharpe medio de alrededor de 0,4 antes de costes. Para distinguir 0,4 de cero con un solo mercado hacen falta unos 25 años. Su fuerza viene de sumar muchos mercados poco relacionados, igual que promediar muchas medidas ruidosas. Ojo: los autores trabajan en una gestora que vende este tipo de fondos.

**Las ventajas caducan.** 📄 Neely, Weller y Ulrich comprueban que las reglas técnicas en divisas ganaban dinero de verdad en los 70 y 80, y que la ventaja de filtros y medias móviles había desaparecido a principios de los 90. Lo interpretan como un mercado que se adapta.

**Un backtest sin decir cuántas pruebas se hicieron no vale.** 📄 Es la tesis de Bailey y López de Prado (2014). De ahí salen el Sharpe deflactado y la probabilidad de sobreajuste. Nuestro código reproduce el ejemplo numérico de su artículo (`tests/test_validacion.py`).

**Kronos: cuidado con las fechas.** 📄 Se entrenó con datos hasta junio de 2024, incluidas criptomonedas, divisas e índices. Evaluarlo antes de esa fecha es preguntarle por un examen que ya ha visto. Solo valdría de julio de 2024 en adelante.

## Volver a entrar después de un límite de pérdidas

*Añadido el 23-12-2026, antes de probar nada sobre este tema.*

**La respuesta depende de cómo se mueva el precio.** 🔎 Kaminski y Lo (2014) estudian reglas de salir y volver a entrar. Si el precio es un paseo aleatorio, el límite siempre resta rentabilidad esperada, porque te saca de un activo que de media sube. Si las caídas tienden a continuar, puede ayudar.

**Se vuelve cuando la recuperación es suficiente, no por el calendario.** 🔎 Klement (2013) y Lo y Remorov (2017) vuelven a entrar cuando la subida acumulada desde la salida supera un umbral. Klement lo mide **según lo que suele moverse cada activo**: lo que en el EURUSD es una gran subida, en Bitcoin es ruido. En su resumen, las reglas mejoran el resultado ajustado al riesgo en épocas largas de bajadas, pero no en las de subidas.

**Los límites muy ajustados salen caros.** 🔎 Lo y Remorov: los más estrechos rinden peor que comprar y mantener, sobre todo por los costes.

**Los saltos de la noche rompen la promesa.** 📄 Arratia y Dorador (2019): entre el cierre y la apertura el precio puede saltarse el límite, y no tenerlo en cuenta exagera su utilidad. Nuestro simulador por eventos sí lo tiene en cuenta.

**Esperar a la calma también cuesta.** 🔎 Daniel y Moskowitz observan que los rebotes fuertes suelen llegar después de caídas y con la volatilidad todavía alta. Quien espera a que todo esté tranquilo se los pierde.

**Quizá no haga falta.** 🔎 Clare y otros (2012) concluyen que, sobre una regla de media de 200 sesiones en el S&P 500, los límites habituales no añaden valor. La propia señal ya hace de límite. Nuestra ronda 5 apunta en la misma dirección.

## Qué falta por leer

- Los textos completos de Kaminski y Lo, Klement, Lo y Remorov, y Clare y otros. Sus webs bloquean la lectura automática o son de pago: solo se han visto resúmenes.

- *Time Series Momentum: Is It There?* (Huang y otros, 2020), que cuestiona la evidencia de tendencia. La web de la editorial bloquea la lectura automática. Es **la crítica más importante a la idea que mejor ha salido**, así que merece una lectura completa.
- *On the Performance of Volatility-Managed Portfolios* (Cederburg y otros, 2020): solo resúmenes.

## Fuentes

- Hurst, Ooi y Pedersen (2017), [A Century of Evidence on Trend-Following Investing](https://fairmodel.econ.yale.edu/ec439/hurst.pdf)
- Neely, Weller y Ulrich (2009), [The Adaptive Markets Hypothesis: Evidence from the Foreign Exchange Market](https://fraser.stlouisfed.org/docs/publications/frbsl_wp/2006-046.pdf)
- Bailey y López de Prado (2014), [The Deflated Sharpe Ratio](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf)
- Bailey, Borwein, López de Prado y Zhu, [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf)
- [Kronos: A Foundation Model for the Language of Financial Markets](https://arxiv.org/html/2508.02739v1)
- Cederburg y otros (2020), [ficha del artículo](https://econpapers.repec.org/RePEc:eee:jfinec:v:138:y:2020:i:1:p:95-117)
- Zakamulin, [A Comprehensive Look at the Empirical Performance of Moving Average Trading Strategies](https://papers.ssrn.com/abstract=2677212)
- Reglas de medias en Bitcoin, [Annals of Operations Research](https://link.springer.com/article/10.1007/s10479-019-03357-1)
- Kaminski y Lo (2014), [When Do Stop-Loss Rules Stop Losses?](https://dspace.mit.edu/handle/1721.1/114876)
- Lo y Remorov (2017), [Stop-Loss Strategies with Serial Correlation, Regime Switching, and Transactions Costs](https://dspace.mit.edu/handle/1721.1/107017); visto en el [resumen de CXO Advisory](https://www.cxoadvisory.com/equity-premium/stop-losses-on-stock-positions-in-depth)
- Klement (2013), *Assessing Stop-Loss and Re-Entry Strategies*; visto en el [resumen de CXO Advisory](https://www.cxoadvisory.com/technical-trading/intrinsic-momentum-framed-as-stop-lossre-entry-rules/) y en [The Idea Farm](https://news.theideafarm.com/p/stopped-then-what)
- Arratia y Dorador (2019), [On the Efficacy of Stop-Loss Rules in the Presence of Overnight Gaps](https://upcommons.upc.edu/handle/2117/169672)
- Clare, Seaton, Smith y Thomas (2012), [Breaking into the Blackbox](https://ideas.repec.org/p/yor/yorken/12-11.html)
- Daniel y Moskowitz, [Momentum Crashes](https://www.nber.org/papers/w20439)
- [Tarifas de Kraken Pro](https://www.kraken.com/pro/fees)
