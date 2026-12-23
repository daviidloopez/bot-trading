# Protocolo de la ronda 5: un segundo análisis tras el límite de pérdidas

> Escrito y guardado en Git **antes** de programar el segundo análisis y de mirar ningún resultado. Fecha: 23-12-2026. El test sigue cerrado (datos hasta el 31-12-2024).

## 1. La pregunta

El robot compra, el precio cae, salta el límite de pérdidas y vende. La estrategia sigue diciendo "compra". ¿Sirve de algo hacer un **segundo análisis**
antes de volver, en vez de volver sin más, no volver, o no poner ningún límite?

**Lo que ya se sabía al escribir esto:**
- Lo publicado ([informe 2](../informes/02_que_dice_la_literatura.md)) hace esperar poco: sobre una regla de tendencia, los límites habituales no añadían valor.
- En BTC y Nasdaq se miró cuántas veces salta un límite del 5 % y cuánto tiempo se queda fuera el robot (prueba 76). **No se miraron ganancias.**

## 2. Qué se simula

- **Estrategia:** cruce de medias 50/200, solo largos. Una sola, sin ajustar.
- **Ejecución:** simulador por eventos, compra a la apertura siguiente, todo el capital, sin apalancamiento.
- **Límite de pérdidas:** a **5 movimientos típicos** por debajo del precio de compra. El movimiento típico es el del medidor simple (EMA 0,94) al decidir la compra.
  Un porcentaje fijo no vale: un 5 % es mucho en bonos y poco en Bitcoin.
- **Costes:** 0,05 % por operación; 0,40 % en Bitcoin. El dinero parado cobra las letras del Tesoro de EE. UU.

| Regla | Tras saltar el límite, mientras la estrategia siga diciendo "compra" |
|---|---|
| A. Sin límite | (nunca salta) |
| B. Esperar | No vuelve hasta que la estrategia cambie de opinión |
| C. Entrar | Vuelve al día siguiente |
| D. Recupera | Vuelve cuando un cierre supera el precio de venta |
| **E. Segundo análisis** | Las tres preguntas de abajo |

**El segundo análisis**, cada cierre posterior al día de la venta:
1. **¿Sigue la tendencia a favor?** La estrategia mantiene su opinión. Si cambia, se olvida todo y manda la señal nueva.
2. **¿La recuperación supera el temblor normal?** El cierre está al menos **2 movimientos típicos** por encima del cierre más bajo desde la venta.
3. **¿Se está calmando?** El medidor ha bajado al menos un **10 %** desde su máximo desde la venta. No se exige calma total, porque los rebotes suelen llegar con el mercado agitado.

Si las tres se cumplen, vuelve a entrar. Si no, espera. Si pasan **60 sesiones**, lo da por fallo y no vuelve hasta una señal nueva.

## 3. Mercados (29)

| Clase | Mercados |
|---|---|
| Bolsa e inmobiliario (12) | SPY, QQQ, IWM, EFA, EEM, EWJ, EWZ, FXI, VNQ, DAX, Nikkei, Hang Seng |
| Bonos (5) | TLT, IEF, LQD, HYG, TIP |
| Materias primas (6) | GLD, SLV, USO, UNG, DBA, DBB |
| Divisas (5) | FXE, FXY, FXB, FXA, FXC |
| Cripto (1) | BTC en euros |

Fondos ajustados por dividendos. Se evalúa desde enero de 2001, o desde que hay un año de historia.

**Descartados por los datos, antes de ver resultados:** S&P 500, Russell 2000, FTSE 100 y ^NDX (aperturas copiadas del cierre anterior en Yahoo; los sustituyen
SPY, IWM y QQQ, salvo el FTSE), y UUP (8 mínimos a más de 5 movimientos típicos del resto de la vela, sospechosos de ser errores).

## 4. Cómo se mide

Los mercados se mueven en parte juntos, así que no son 29 pruebas independientes. Por eso:
1. De cada mercado y regla se toman los retornos netos **semanales** por encima de la caja, divididos por la volatilidad semanal de ese mercado con la regla A.
2. Cada semana se promedian los mercados disponibles: queda una cartera por regla.
3. Se comparan los Sharpe de dos carteras con bootstrap por bloques (4.000 repeticiones, bloques de 8 semanas de media). p a una cola.

| | Comparación | Aprueba si (las dos cosas) |
|---|---|---|
| **H1** | E frente a A: ¿sirve un límite con segundo análisis? | p < 0,05 y mejora el Sharpe en al menos 2 de cada 3 mercados en los que haya saltado |
| **H2** | E frente a D: ¿aporta algo sobre la regla sencilla? | Lo mismo |

Las dos p se corrigen con Holm. Si en total el límite salta menos de 100 veces con la regla E, el resultado será "no concluyente".

**Qué se hará con el resultado:**
- H1 y H2 aprobadas → el segundo análisis pasa a ser la regla por defecto.
- H1 suspendida → el robot no llevará límite de pérdidas por defecto.
- H1 aprobada y H2 suspendida → se queda la regla sencilla (D), si también mejora a A.

## 5. Se mira, pero no decide

- Reglas B, C y D frente a A.
- **Caída máxima a igual riesgo:** con las carteras escaladas a la misma volatilidad. Es lo que más se espera de un límite de pérdidas.
- Qué hizo el mercado mientras el robot estaba fuera por el límite.
- Sensibilidad, cambiando una cosa cada vez: límite a 3 y 8 movimientos; recuperación de 1 y 3; calma del 0 % y 20 %; paciencia de 20 y 250 sesiones. **No se elegirá la mejor.**
- Resultado por clases y sin BTC ni QQQ.

## 6. Antes de los datos reales

Se pasa por mercados inventados para comprobar que el instrumento acierta el sentido:
- Precio al azar con tendencia de fondo a subir: el límite **no** debe aprobar.
- Mercado con tendencias fuertes que cambian de golpe: se mira si el límite ayuda y si se detecta.

## 7. Limitaciones conocidas

- Con velas diarias, el límite se ejecuta a su precio o a la apertura si el día abre por debajo. En la realidad puede ser algo peor.
- Una sola estrategia, lenta. Con otra más rápida podría salir distinto.
- Los fondos elegidos siguen existiendo hoy, y varios han subido mucho.
