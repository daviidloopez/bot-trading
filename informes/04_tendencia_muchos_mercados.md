# Informe 4: tendencia en muchos mercados a la vez

*22-12-2026. Tercera ronda. Datos hasta el 31-12-2024; el test sigue cerrado. Reglas fijadas de antemano en [protocolo_ronda3.md](../experimentos/protocolo_ronda3.md).*

## En resumen

- **Seguir la tendencia en 26 mercados a la vez tampoco se distingue de la suerte.** Entre 2008 y 2024 no aprueba ninguno de los cuatro criterios.
- **En divisas funcionó, y dejó de hacerlo.** Sharpe de 1,02 hasta 1990 y de 0,13 desde entonces. La diferencia es significativa.
- **Las dos cosas encajan:** una ventaja real puede desaparecer. Que algo funcionara en el pasado no garantiza que siga funcionando.

## 1. Por qué esta prueba

En la ronda 1 la tendencia mejoraba un poco en cada activo, sin llegar a demostrarse. La teoría dice que su fuerza está en sumar muchos mercados. Se usaron 26 fondos cotizados reales (bolsa, bonos, materias primas, divisas e inmobiliario) y la regla del estudio clásico, **sin ajustar nada**.

## 2. Resultado

![Tendencia en 26 mercados](graficos/tendencia_26_mercados.png)

| | Sharpe | Ganancia anual sobre el banco | Caída máxima |
|---|---|---|---|
| **Tendencia, largos y cortos** (la prueba) | 0,18 | 0,9 % | −12 % |
| Tendencia, solo largos (informativa) | 0,33 | 1,0 % | −6 % |
| Siempre comprado | 0,21 | 1,4 % | −22 % |

*Las tres invierten como mucho el 100 % y con mucho peso en bonos y divisas, por eso ganan y oscilan poco.*

| Criterio | Resultado | ¿Pasa? |
|---|---|---|
| R1. Sharpe mayor que cero con más del 95 % de probabilidad | 77 % | No |
| R2. Acierta el momento (p < 0,05) | p = 0,34 | No |
| R3. Aporta algo que no dé estar comprado (p < 0,05) | +1,2 % anual, p = 0,27 | No |
| R4. Aguanta costes dobles y un día de retraso | Sharpe −0,06 | No |

Se esperaba un Sharpe de entre 0,1 y 0,5 sin llegar a ser significativo, y eso ha salido.

**¿Por qué no basta con 26 mercados?** Porque no son 26 independientes: se mueven tan juntos que equivalen a unos 11. Además, 16,6 años dejan un margen de error de ±0,5 en el Sharpe.

**Lo que sí llama la atención:** ganó en los dos peores años del que está siempre comprado. En 2008, +7 % frente a −14 %; en 2022, +4 % frente a −12 %. Es lo que promete la teoría, pero son **dos casos**, y en 2023 perdió un 5 %.

## 3. ¿Caducan las ventajas?

![Declive en divisas](graficos/declive_divisas.png)

La misma regla en nueve divisas frente al dólar, con datos de la Reserva Federal desde 1971:

| | Hasta 1990 | 1991-2024 |
|---|---|---|
| Sharpe | 1,02 | 0,13 |

La diferencia tiene p = 0,002, así que **se confirma** lo que publicaron Neely, Weller y Ulrich. Con un matiz: ellos sitúan el final a principios de los 90, y aquí la caída es gradual y no llega a cero hasta 2010.

**Intento de tumbarlo.** El cálculo no descontaba los intereses de cada moneda, y en los 70 y 80 eran enormes. Se repitió la cuenta con seis divisas que tienen ese dato: 0,96 hasta 1990 y 0,06 después. El declive sigue ahí. Esta comprobación se añadió después de ver el resultado; no estaba en el protocolo.

Lo que no se puede descartar es que operar en los 70 costara bastante más que el 0,02 % supuesto, y que parte de aquella ganancia no fuera alcanzable.

## 4. Qué significa para el proyecto

Tres rondas y una imagen coherente:

| Ronda | Pregunta | Respuesta |
|---|---|---|
| 1 | ¿Acierta el momento alguna estrategia de libro? | No demostrado |
| 2 | ¿Se puede predecir la volatilidad? | **Sí, y se repite en otros mercados** |
| 3 | ¿Funciona la tendencia sumando muchos mercados? | No demostrado; en divisas funcionó y caducó |

La parte útil para un bot no es adivinar la dirección, sino **medir y controlar el riesgo**.

## 5. Límites

- Elegimos fondos que hoy siguen existiendo.
- Son fondos cotizados en EE. UU.; desde España muchos no se pueden comprar directamente. Aquí sirven como datos, no como propuesta de inversión.
- El estudio original usa 67 mercados con futuros y más de un siglo. Esto no lo refuta: muestra que **con 26 fondos y 16 años no se puede confirmar**.

## Cómo repetirlo

```powershell
python -m src.universo
```

Después, los scripts 13 y 14. Todas las cifras: [ronda3.json](ronda3.json).

## Fuentes

- Hurst, Ooi y Pedersen (2017), [A Century of Evidence on Trend-Following Investing](https://fairmodel.econ.yale.edu/ec439/hurst.pdf)
- Neely, Weller y Ulrich (2009), [The Adaptive Markets Hypothesis: Evidence from the Foreign Exchange Market](https://fraser.stlouisfed.org/docs/publications/frbsl_wp/2006-046.pdf)
