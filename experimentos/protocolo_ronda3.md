# Protocolo de la ronda 3: tendencia en muchos mercados a la vez

> Escrito y guardado en Git **antes** de descargar los datos de estos mercados. Fecha: 22-12-2026. El test sigue cerrado.

## 1. La pregunta

En la ronda 1, seguir la tendencia mejoraba algo en cada activo, pero no se distinguía de la suerte. Según Hurst, Ooi y Pedersen (2017), un mercado
suelto tiene un Sharpe de alrededor de 0,4 y la fuerza está en sumar muchos. **¿Se ve en 26 mercados a la vez con dinero que un particular podría invertir?**

## 2. Prueba principal: 26 fondos cotizados (ETF)

| Clase | Fondos |
|---|---|
| Bolsa (8) | SPY, QQQ, IWM, EFA, EEM, EWJ, EWZ, FXI |
| Inmobiliario (1) | VNQ |
| Bonos (5) | TLT, IEF, LQD, HYG, TIP |
| Materias primas (6) | GLD, SLV, USO, UNG, DBA, DBB |
| Divisas (6) | FXE, FXY, FXB, FXA, FXC, UUP |

Precios de Yahoo ajustados por dividendos. Son productos reales: ya incluyen sus comisiones y el coste de renovar futuros. Evaluación desde junio de 2008 hasta 2024.

**La regla, única y sin ajustar nada** (la del artículo):
- Señal: media de los signos del retorno de los últimos 21, 63 y 252 días.
- Tamaño: proporcional a 1/volatilidad (EMA 0,94), para que todos aporten un riesgo parecido.
- Se revisa el último día de cada mes. La suma de posiciones nunca pasa del 100 %: sin apalancamiento.
- Costes: 0,05 % por cambio de posición y 1 % anual por mantener cortos.

**Variantes:** T1, largos y cortos (la principal); T2, solo largos. **Referencia:** los mismos fondos con los mismos tamaños, siempre comprados.

## 3. Qué hace falta para aprobar (TODO, y solo para T1)

| # | Criterio |
|---|---|
| R1 | Sharpe mayor que 0 con probabilidad superior al 95 % (Sharpe probabilístico) |
| R2 | Test de momento con p < 0,05: se deslizan a la vez las señales de todos los mercados |
| R3 | Aporta algo a la referencia: el alfa (lo que gana sin deberse a estar comprado) es positivo con p < 0,05 |
| R4 | Sharpe positivo con costes dobles y un día más de retraso |

T2 se informa, pero no aprueba nada.

## 4. Prueba secundaria: ¿caducan las ventajas?

Neely, Weller y Ulrich dicen que la tendencia en divisas ganó dinero hasta finales de los 80 y dejó de hacerlo a principios de los 90. Se aplica la misma regla a
nueve divisas frente al dólar (datos de la Reserva Federal, desde 1971): libra, yen, franco suizo, dólares canadiense, australiano y neozelandés, coronas sueca, noruega y danesa.
Coste de 0,02 %. No se descuenta la diferencia de tipos de interés porque no la tenemos para toda la época.

**Se confirma si** el Sharpe hasta 1990 es mayor que 0 (probabilidad > 95 %) **y** el de 1991-2024 es menor, con p < 0,05 para la diferencia.

## 5. Límites conocidos

- **Potencia:** 16,5 años dan un error de ±0,25 en el Sharpe. Para detectar algo con seguridad razonable haría falta un Sharpe verdadero de 0,6 o más. **Puede volver a salir "no demostrado".**
- **Supervivencia:** elegimos fondos que hoy siguen existiendo.
- La regla es famosa por haber funcionado antes de 2008. Para ella, 2008-2024 es casi todo posterior a su descubrimiento, y eso juega a favor de la prueba.

## 6. Qué se espera encontrar

T1 con Sharpe positivo pero modesto, entre 0,1 y 0,5, y sin llegar a ser significativo; ventaja clara en 2008. En divisas se espera confirmar el declive.
