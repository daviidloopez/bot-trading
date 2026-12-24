# Protocolo del robot en directo con dinero ficticio

> Escrito y guardado en Git **antes** de la primera decisión. Fecha: 23-12-2026.

## 1. Qué es

Cada mañana el robot mira los precios, decide qué compraría o vendería en Nasdaq 100, EURUSD y Bitcoin, y lo apunta. **El dinero es ficticio: 1.000 €. No hay bróker, ni cuenta, ni claves,
ni órdenes de verdad.**

**No se espera que gane.** En las pruebas, esta cartera no demostró ventaja sobre comprar y mantener ([informe 7](../informes/07_cartera_completa.md)). Lo que se comprueba es otra cosa:
**si en directo hace lo mismo que en el simulador.** Es la prueba que suelen suspender los bots que "funcionaban en el backtest".

## 2. Las reglas, congeladas

Las de la ronda 6, sin tocar nada: cruce de medias 50/200 (solo largos en Nasdaq y Bitcoin; largos y cortos en EURUSD), reparto por riesgo con el medidor simple, máximo del 40 % por mercado,
ajuste solo si se desvía más de un 20 %, sin límite de pérdidas, y los mismos costes. Un cambio de reglas significa empezar otra cuenta.

## 3. A qué precio se compra

La regla es una: **el primer precio que exista después de haber decidido.** Nunca uno anterior.

| Mercado | Precio de ejecución |
|---|---|
| Nasdaq | Apertura de la siguiente sesión que empiece después de la decisión |
| EURUSD | Siguiente precio de referencia del BCE (se fija sobre las 14:15, hora española) |
| Bitcoin | Apertura de la siguiente hora en Bitstamp |

El simulador compra Bitcoin a medianoche; el robot, cuando se enciende el ordenador. Esa diferencia es parte de lo que se quiere medir.

## 4. El registro

- `decisiones.csv`, `operaciones.csv` y `cuenta.csv` **solo crecen**. No se corrige ni se borra una fila.
- Cada decisión lleva la hora a la que se tomó y hasta qué día llegaban los datos.
- **Si el ordenador está apagado, ese día no se decide.** Las posiciones siguen como estaban y no se rellena nada después.

## 5. Los frenos

| Qué pasa | Qué hace el robot |
|---|---|
| Existe el archivo `seguimiento/robot/PAUSA` | No decide nada. Las posiciones siguen como están |
| La cuenta cae un **15 %** desde su máximo | Vende todo en cuanto puede, crea `PAUSA` y avisa. En 24 años de simulación, lo peor fue un 12 %: pasar de ahí significa que algo no va como debería |
| La fuente ha cambiado precios antiguos más de un 0,5 % | No decide en ese mercado |
| El último dato tiene más de 5 días | No decide en ese mercado |
| Un precio se mueve más de 12 veces lo normal en un día | No decide en ese mercado: es probable que sea un error |

## 6. Los datos desde 2025

Se leen **solo como entrada**, para saber cómo está el mercado hoy, igual que hace el medidor. No se calcula cómo le habría ido a la cartera entre el 01-01-2025 y la primera decisión. El test
sigue cerrado.

## 7. Qué se comprueba y cuándo

| Momento | Qué se mira | Qué se considera correcto |
|---|---|---|
| Cada día | Que decide y no hay avisos | Una decisión por mercado con datos nuevos |
| **4 semanas** | Que funciona sin ayuda | Al menos el 80 % de los días con el robot en marcha |
| **8 semanas** | **Análisis principal:** se pasa el simulador por esas mismas fechas y se compara | Diferencia final menor del 1 % de la cuenta, y las mismas señales de compra y venta |

La diferencia se explicará por partes: hora de ejecución de Bitcoin, días apagado y datos corregidos después.

**No se sacará ninguna conclusión sobre si gana o pierde.** Ocho semanas no dicen nada: para distinguir de la suerte una estrategia buena harían falta más de diez años.

## Adenda 1 (23-12-2026, antes de la primera decisión)

- **Sesiones que faltan.** Yahoo se salta a veces una sesión reciente del Nasdaq. Si hay velas horarias hasta el final, se reconstruye con ellas (el cierre difiere del oficial un 0,01 % de mediana).
  Si llega más tarde, se procesa entonces, con sus precios. El medidor usa el mismo arreglo.
- **Ensayo con 2023 y 2024**, sin tocar las reglas: coincide con el simulador al céntimo encendido a medianoche. Por las mañanas, la diferencia en 8 semanas es menor del 0,35 % el 95 % de las veces.
  El límite del 1 % se había fijado antes y no cambia.
- **Primera decisión prevista:** 24-12-2026.

## Adenda 2 (23-12-2026, antes de la primera decisión)

Solo robustez. Las reglas, los precios y los límites no cambian.

- **Tipos de interés.** Si la fuente no responde, se usa la última copia guardada, de 30 días como mucho. Solo sirven para calcular los intereses, y cambian muy despacio.
- **Apagones.** Si el ordenador se apaga justo mientras guarda, al repetir el día no se apunta nada dos veces.
- **Avisos.** Si el robot no puede decidir, o lleva dos días o más sin hacerlo, se ve en el panel.

## Adenda 3 (24-12-2026, cinco minutos después de la primera decisión)

- **Corrección.** Esta adenda decía "antes de la primera decisión". No era cierto: el robot decidió a las 12:05, y esto se guardó a las 12:10. No cambia ninguna regla ni aquella decisión, solo
  cuántas veces lo intenta cada día. Las adendas 1 y 2 sí son anteriores.
- **Más intentos al día.** Antes probaba cada hora de 08:45 a 14:45; ahora, hasta las 22:45. Sigue habiendo una sola decisión al día, y la orden se hace al primer precio posterior.
  Motivo: el 24-12 el ordenador estaba suspendido a las 08:45, y el día anterior una tarea lanzada a las 17:32, fuera de su horario, no terminó.

## Adenda 4 (24-12-2026): cuenta 2, con el medidor bueno en el Nasdaq

> Escrita y guardada en Git **antes** de la primera decisión de la cuenta 2.

- **Qué cambia.** Una sola regla: la parte del Nasdaq se calcula con el medidor bueno (Combinación, con los parámetros congelados a 2024 de `seguimiento/parametros.json`). EURUSD y Bitcoin siguen
  con el sencillo. Todo lo demás queda igual.
- **Por qué.** Aprobó en la [ronda 10](protocolo_ronda10.md): en seis bolsas, el riesgo es un 11 % más estable. **No se espera que gane más.** Lo ha decidido David.
- **Cuenta nueva.** Como mandan las reglas, se empieza otra vez con 1.000 €. La cuenta 1 se cierra tras su única decisión (24-12, 12:05), sin haber llegado a comprar nada, y sus archivos se conservan.
- **Freno nuevo.** Si el medidor bueno no se puede calcular, el robot no decide en Nasdaq y avisa. Nunca usa el sencillo en su lugar.
- **Ensayo con 2023 y 2024:** encendido a medianoche, coincide con el simulador al céntimo. Por las mañanas, la diferencia en 8 semanas es menor del 0,35 % el 95 % de las veces.
- **Revisiones:** las mismas fechas y los mismos límites, contados desde el 24-12-2026.
