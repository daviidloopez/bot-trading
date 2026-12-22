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
| Modelos grandes de velas (Kronos) | Solo aparecen resultados de sus autores 🔎 | Peor que una fórmula de cuatro números para la volatilidad de BTC ([informe 5](05_kronos.md)) |

## Detalles que nos afectan

**Tendencia: hacen falta muchos mercados.** 📄 Hurst, Ooi y Pedersen (2017) estudian 67 mercados entre 1880 y 2016. Cada uno por separado tiene un Sharpe medio de alrededor de 0,4 antes de costes. Para distinguir 0,4 de cero con un solo mercado hacen falta unos 25 años. Su fuerza viene de sumar muchos mercados poco relacionados, igual que promediar muchas medidas ruidosas. Ojo: los autores trabajan en una gestora que vende este tipo de fondos.

**Las ventajas caducan.** 📄 Neely, Weller y Ulrich comprueban que las reglas técnicas en divisas ganaban dinero de verdad en los 70 y 80, y que la ventaja de filtros y medias móviles había desaparecido a principios de los 90. Lo interpretan como un mercado que se adapta.

**Un backtest sin decir cuántas pruebas se hicieron no vale.** 📄 Es la tesis de Bailey y López de Prado (2014). De ahí salen el Sharpe deflactado y la probabilidad de sobreajuste. Nuestro código reproduce el ejemplo numérico de su artículo (`tests/test_validacion.py`).

**Kronos: cuidado con las fechas.** 📄 Se entrenó con datos hasta junio de 2024, incluidas criptomonedas, divisas e índices. Evaluarlo antes de esa fecha es preguntarle por un examen que ya ha visto. Solo valdría de julio de 2024 en adelante.

## Qué falta por leer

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
- [Tarifas de Kraken Pro](https://www.kraken.com/pro/fees)
