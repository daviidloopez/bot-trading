# Protocolo de la ronda 9: tres mejoras posibles para el robot

> Escrito y guardado en Git **antes** de mirar ningún resultado. Fecha: 23-12-2026. El test sigue cerrado (datos hasta el 31-12-2024).

## 1. La pregunta

El robot ya funciona con dinero ficticio. **¿Hay algún cambio sencillo que lo mejore de verdad?** Se prueban tres, y solo tres:

| | Cambio | Por qué podría servir |
|---|---|---|
| **H1** | Repartir el dinero con el medidor bueno (Combinación) en vez del sencillo (EMA 0,94) | Predecir la agitación es lo único que se ha demostrado aquí, y el robot no lo aprovecha |
| **H2** | Mezclar tres velocidades (12/50, 25/100 y 50/200) en vez de usar solo 50/200 | No depender de un número elegido a mano |
| **H3** | Añadir oro (GLD) y bonos de Estados Unidos (IEF) a los tres mercados | Mercados que se mueven por motivos distintos se compensan |

**Lo que ya se sabía al escribir esto, y quita valor a la prueba:**
- La Combinación ya ganó a la EMA prediciendo (ronda 2): claro en Nasdaq, pequeño en EURUSD y sin demostrar en Bitcoin. Aquí se mide otra cosa: si eso se nota en el riesgo de la cuenta.
- El cruce 50/200 no ha aprobado nunca. H2 no pregunta si gana, sino si la mezcla es mejor que él.
- **Oro y bonos se eligen sabiendo que les fue bien** entre 2006 y 2020. Son los representantes habituales de las dos clases que faltan, pero la elección no es inocente.
- La literatura es fría: mezclar velocidades parecidas aporta poco, y ajustar el tamaño a la volatilidad no mejora de forma sistemática fuera de muestra. Diversificar es lo mejor respaldado.

## 2. Cómo se mide cada una

### H1. ¿Es más estable el riesgo?

Se juzga por **riesgo**, no por ganancias, como manda la decisión D13. Si se invierte en proporción a 1 / movimiento previsto, un medidor perfecto daría una cuenta que se mueve siempre igual.

- Datos: predicciones de la ronda 2, hechas año a año solo con el pasado. Nasdaq (1990-2024), EURUSD (2003-2024) y Bitcoin (2019-2024).
- Cada día, `y = retorno / movimiento previsto`. Cada mes, el logaritmo de la media de `y²`. **Inestabilidad** = desviación típica de esos valores mensuales.
- Resultado: cuánto baja la inestabilidad con la Combinación, en porcentaje, de media en los tres mercados.
- Bootstrap por bloques de meses del calendario, los mismos para los tres (4.000 repeticiones, 6 meses de media), a una cola.

**Aprueba si** p corregida < 0,05, mejora en los tres mercados y las comisiones suben menos de 0,10 puntos al año en cada uno (ajustando solo si se desvía más de un 20 %).

### H2. ¿Es mejor mezclar velocidades?

- Los 29 mercados de la ronda 5, solo largos, con sus mismos datos y costes. Desde 2001 o desde que cada uno tiene un año de historia.
- Mezcla: media de las tres señales (0, 1/3, 2/3 o 1 del dinero).
- Una cartera por regla, igual que en la ronda 5. Diferencia de Sharpe semanal con bootstrap por bloques (4.000 repeticiones, 8 semanas), a una cola.

**Aprueba si** p corregida < 0,05 y mejora en al menos 20 de los 29 mercados.

### H3. ¿Es mejor una cartera con cinco mercados?

- El simulador por eventos y **las mismas reglas del robot**: cruce 50/200, reparto por riesgo, máximo del 40 %, ajuste si se desvía un 20 %. Oro y bonos, solo largos.
- Precios ajustados por dividendos y coste del 0,05 % en GLD e IEF. Cambio a euros, cubierto.
- Desde el 2 de enero de 2006 (cuando el oro ya tiene un año de historia) hasta 2024. Bitcoin entra en octubre de 2015, como en la ronda 6.
- Diferencia de Sharpe semanal, con el mismo bootstrap que H2.

**Aprueba si** p corregida < 0,05 y sigue siendo mejor con costes dobles.

Las tres p se corrigen juntas con Holm.

## 3. Antes de los datos reales

Se pasa cada prueba por mercados inventados donde se sabe la respuesta: sin diferencia de verdad, no debería aprobar más de un 5 % de las veces, con el margen del azar. Si no lo cumple, se arregla antes de seguir.

## 4. Se mira, pero no decide

- H1: cada mercado por separado, y con la EMA ajustada en lugar de la Combinación.
- H2: cuánto cambia el Sharpe al mover los números un 20 % arriba y abajo, con una velocidad y con la mezcla.
- H3: caída máxima, tal cual y a igual riesgo; añadir solo oro o solo bonos; y la cartera de cinco comprada y sin tocar.

## 5. Qué se hará con el resultado

- **El robot en marcha no se toca.** Sus reglas están congeladas, y cambiarlas significa empezar otra cuenta.
- Lo que apruebe se propone para una **segunda cuenta ficticia** en paralelo. Lo decide David.
- Si H3 no aprueba, pero la caída máxima baja al menos una cuarta parte sin perder Sharpe, se propone igualmente como opción **de prudencia**, diciendo que no está demostrada.
- Lo que no apruebe se queda fuera.

## 6. Limitaciones conocidas

- Con 19 años, H3 solo detectaría mejoras grandes. Lo más probable es "no demostrado".
- Es la novena ronda con casi los mismos datos. Cada intento resta crédito al siguiente.
