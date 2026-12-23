# Protocolo del medidor diario de riesgo

> Escrito y guardado en Git **antes** de registrar la primera predicción. Fecha: 22-12-2026.
> Los datos desde 2025 se leen **solo como entrada** del medidor.

## 1. Qué es

Cada mañana el programa apunta cuánto espera que se mueva cada activo (EURUSD, BTC en euros y Nasdaq 100) en su próxima sesión. Después compara lo
apuntado con lo que ocurrió. **No opera, no usa dinero y no dice hacia dónde irá el precio.**

Es la única prueba con datos realmente nuevos: nadie los conoce cuando se hace la predicción.

## 2. Cómo se respeta la llave del test

- Los parámetros y los umbrales de riesgo se calculan con datos hasta el 31-12-2024 y quedan **congelados** en `seguimiento/parametros.json`.
- Los precios desde 2025 solo pasan por los filtros para saber el estado actual del mercado, igual que un filtro necesita sus últimas muestras.
- No se calcula ninguna métrica sobre el periodo entre el 01-01-2025 y la primera predicción registrada. El test sigue cerrado.

## 3. Reglas del registro

- `seguimiento/predicciones.csv` **solo crece**: nunca se corrige ni se borra una fila.
- Una predicción por activo y sesión. Si el ordenador estuvo apagado, ese día se pierde: **no se rellena después**.
- Solo cuentan las predicciones hechas **a tiempo**: Nasdaq, antes de las 14:30 UTC (apertura); EURUSD, antes de las 13:00 UTC (el BCE fija el precio poco después);
  BTC, cuyo día empieza a las 00:00 UTC, antes de las 12:00 UTC. En todos los casos el cálculo usa solo días ya terminados.

## 4. Qué se comprueba y cuándo

| Momento | Qué se mira | Qué se considera correcto |
|---|---|---|
| Cada día | Que funciona: datos al día, sin errores | Fila nueva por activo |
| 60 sesiones por activo | Revisión de funcionamiento | Entre 1 y 6 fallos del aviso del 5 % (se esperan 3) |
| **250 sesiones por activo** | **Análisis principal**: aviso del 5 % | Entre 7 y 19 fallos (se esperan 12,5) y que no vengan en rachas |

El aviso del 5 % es: "mañana no se perderá más de X, salvo 1 de cada 20 días".

## 5. Qué NO podrá demostrar pronto

Que la Combinación prediga mejor que la EMA 0,94. Con la ventaja medida en la ronda 2, para tener un 80 % de probabilidad de detectarla harían falta unos
**3,4 años en el Nasdaq, 9 en BTC y 23 en EURUSD**. Se apuntan las dos para ir acumulando, pero no se sacarán conclusiones antes de tiempo.

## 6. Cambios de funcionamiento

No afectan a los modelos, los umbrales ni los criterios.

- **23-12-2026, antes de la primera predicción válida del Nasdaq:** Yahoo publica a veces la última vela con el cierre vacío. En ese caso se usa el cierre de la última
  vela horaria de la misma sesión, solo si esta llegó hasta el final. En 127 sesiones, la diferencia con el cierre oficial fue del 0,01 % de mediana. La comprobación
  posterior usa siempre el cierre diario oficial.
- **23-12-2026:** la tarea lo intenta cada hora de la mañana en lugar de una sola vez. Las horas límite no cambian.

## 7. Interruptor

Si existe un archivo llamado `PAUSA` en la carpeta `seguimiento`, el programa no hace nada.
