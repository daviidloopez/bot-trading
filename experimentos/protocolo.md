# Protocolo de la primera ronda de pruebas

> Escrito y guardado en Git **antes** de ejecutar ningún backtest con datos reales. Es la forma de no hacernos trampas:
> si los criterios se eligen después de ver los resultados, siempre se encuentra uno que aprueba.

Fecha: 22-12-2026

## 1. Hipótesis nula

"El mercado es un paseo aleatorio (con su deriva de fondo) y ninguna regla sencilla acierta el momento de entrar y salir."

## 2. Datos

| Activo | Serie | Periodo de desarrollo | Por qué esta fuente |
|---|---|---|---|
| EURUSD | Tipo de referencia diario del BCE | 1999 – 2024 | El EURUSD de Yahoo está mal (ver auditoría) |
| BTCEUR | Yahoo `BTC-EUR` | 2014 – 2024 | La serie más larga; coincide con Bitstamp y Binance |
| Nasdaq 100 | Yahoo `^NDX` | 1985 – 2024 | Índice oficial, sin dividendos |

- **Test bajo llave:** del 01-01-2025 en adelante. El programa se niega a leerlo.
- Todas las señales usan **solo cierres**. El primer año de cada activo es de calentamiento y no se evalúa.

## 3. Reglas de simulación

- La posición decidida al cierre de hoy cobra el movimiento de mañana (`shift(1)`). Sin apalancamiento.
- El Sharpe se mide sobre lo ganado **por encima de tener el dinero en el banco**.
- Costes por cada cambio de posición: EURUSD 0,01 %, Nasdaq 0,03 %, BTC 0,40 %.
- Costes de mantener: corto en BTC 5 % anual; EURUSD, diferencia de tipos euro-dólar más 0,5 % anual del bróker.
- Son **hipótesis razonables, no tarifas de un bróker concreto**; por eso se repite todo con el doble de costes.

## 4. Qué se prueba

El catálogo cerrado de `src/catalogo.py`: 43 pruebas con parámetros "de libro", sin optimizar.
EURUSD con largos y cortos, Nasdaq solo largos y BTC de las dos formas porque el Nasdaq tiene una tendencia de fondo muy alcista y en BTC conviene comparar las dos.

## 5. Qué hace falta para aprobar (TODAS)

| # | Criterio | Pregunta que responde |
|---|---|---|
| C1 | Sharpe neto mayor que el de comprar y mantener (en EURUSD, además mayor que 0) | ¿Aporta algo frente a no hacer nada? |
| C2 | Test de momento con p < 0,05, **corregido** por el nº de estrategias probadas en ese activo | ¿Acierta cuándo entrar o solo estaba comprada? |
| C3 | Sharpe deflactado > 0,95 | ¿Sigue siendo creíble sabiendo cuántas cosas hemos probado? |
| C4 | Sharpe neto por encima de comprar y mantener también con costes dobles **y** un día más de retraso | ¿Depende de una ejecución perfecta? |
| C5 | Supera a comprar y mantener en al menos 3 de 4 subperiodos iguales | ¿Fue una sola racha? |

Aprobar en desarrollo **no** es "funciona": da derecho a gastar la única bala del test.

## 6. Análisis adicionales (informan, no aprueban)

- Rejillas de parámetros: mapa de calor, probabilidad de sobreajuste (PBO) y walk-forward.
- Machine learning exploratorio (regresión logística y LightGBM) en walk-forward.
- Cartera con los tres activos.

## 7. Límites conocidos de antemano

- **Potencia:** el error de medida de un Sharpe anual es de aproximadamente 1/√años: ±0,2 en EURUSD, ±0,33 en BTC y ±0,16 en
  Nasdaq. Una ventaja pequeña pero real puede quedar por debajo de lo detectable. "No aprobado" significa **no demostrado**, no "demostrado que no sirve".
- **Sesgo de selección previo:** las reglas de libro son famosas porque funcionaron en el pasado, que incluye parte de estos datos.
- **Elegimos activos ganadores:** Nasdaq y Bitcoin se estudian hoy precisamente porque subieron muchísimo.
- **El test no es del todo virgen:** la IA que escribe el código (Claude) se entrenó con textos que llegan hasta 2026 y conoce a grandes rasgos lo ocurrido en 2025 y 2026.
  La única prueba realmente limpia es el paper trading hacia delante.

---

# Adenda 1: réplica de la única candidata

> Escrita **después** de la ronda 1 (aprobó 1 de 43: "Comprado + volatilidad objetivo" en Nasdaq) y **antes** de ver ningún dato de los
> mercados de abajo.

**Por qué:** su p corregido (0,029) solo descuenta las 12 pruebas del Nasdaq. Descontando también que miramos tres activos sería ≈ 0,09
(Bonferroni × 3), que no es significativo. Hace falta evidencia independiente sin gastar el test.

**Qué:** la misma regla, sin tocar un solo parámetro, en:
- **S&P 500 de 1928 a 1985**: otro índice y otra época, anterior a todos nuestros datos. Es la prueba principal.
- S&P 500 desde 1986, Russell 2000, DAX, FTSE 100, Nikkei 225 y Hang Seng hasta 2024. Están correlacionados entre sí y con el
  Nasdaq, así que cuentan como apoyo, no como seis pruebas independientes.
- QQQ (fondo real, con dividendos), como comprobación de que no depende de usar el índice.

**La candidata se mantiene solo si** (a) en el S&P 500 de 1928-1985 el test de momento da p < 0,05 **y** (b) mejora el Sharpe de comprar y
mantener en al menos 5 de los 6 mercados de apoyo.

**También se mira** (informativo): sensibilidad a la ventana de volatilidad (10 a 120 días), y un control en mercados sintéticos donde
la rentabilidad crece con la varianza, en los que esta regla no debería aportar nada.

Fuera de EE. UU. no tenemos el tipo de interés local, así que en DAX, FTSE, Nikkei y Hang Seng se compara sin descontar la caja (a los dos por igual).

---

# Adenda 2: detalle de los análisis informativos (sección 6)

> Escrita antes de ejecutarlos. No pueden aprobar nada; sirven para aprender y decidir la siguiente ronda.

- **Rejillas:** cuatro familias (cruce de medias, momentum, Donchian y RSI), 80 configuraciones por activo. Se calcula la PBO con 16 bloques y un walk-forward
  anual que cada enero elige, entre todas, la mejor hasta la fecha (mínimo 4 años de historia).
- **Machine learning:** predecir si el activo sube en las 5 velas siguientes. Variables: retornos pasados (1, 5, 21, 63 y 252 velas) divididos por la
  volatilidad, cociente de volatilidades, RSI 14 y distancia a la media de 200. Regresión logística y LightGBM con parámetros fijos, sin
  ajustarlos. Reentreno anual solo con el pasado y 5 velas de purga. Posición = media de las 5 últimas señales.
- **Trampa a propósito:** el mismo LightGBM evaluado con partición aleatoria, para medir cuánto engaña.
- **Cartera:** un tercio en cada activo, comprado frente a momentum 1+3+12 meses.

---

# Adenda 3: réplica del cruce de medias 50/200

> Escrita **antes** de probar esta estrategia fuera de los tres activos de la ronda 1.

El cruce de medias 50/200, solo largos, no aprobó en el Nasdaq (p corregido 0,46), pero tuvo casi la misma ganancia que comprar y mantener con la mitad de caída.
Se repite sin tocar nada en los mismos mercados y con el mismo listón que la adenda 1:

- **(a)** p < 0,05 en el S&P 500 de 1928 a 1985, **y** (b) más Sharpe que comprar y mantener en al menos 5 de los 6 mercados de apoyo.
- Informativo: en cuántos mercados reduce la caída máxima.

Estos mercados ya se usaron con otra estrategia, así que cuenta como un intento más.
