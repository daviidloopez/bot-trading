# Medidor diario de riesgo

Cada día calcula cuánto puede moverse cada activo (Nasdaq 100, EURUSD y Bitcoin en euros) en su próxima sesión, lo apunta y después lo compara con lo que ocurrió. **No opera, no usa dinero y no dice hacia dónde irá el precio.**

## Ponerlo en marcha

Con el entorno del [README](../README.md) ya creado y los datos descargados:

```powershell
python -m src.medidor
```

Para que se ejecute solo cada mañana en Windows:

```powershell
.\scripts\programar_medidor.ps1
```

Lo intenta cada hora entre las 08:30 y las 14:30, por si el ordenador estaba apagado o los datos aún no habían salido. En cuanto tiene las tres predicciones del día, no hace nada más. Solo hace falta tener el ordenador encendido y la sesión iniciada en algún momento de la mañana.

## Cómo leer el resultado

Abre `seguimiento/hoy.md`. Un ejemplo de fila:

> *Nasdaq 100 · ±1,9 % · 3,3 % · 5,0 % · agitado*

- Lo normal es que se mueva alrededor de un 1,9 %, arriba o abajo.
- Solo 1 de cada 20 días debería caer más de un 3,3 %, y solo 1 de cada 100, más de un 5,0 %.
- "Agitado" es en comparación con su propia historia hasta 2024: está en el 25 % de días con más volatilidad.

## Los archivos

| Archivo | Qué es |
|---|---|
| `parametros.json` | Los números de los modelos, congelados con datos hasta 2024. Viene con el proyecto |
| `hoy.md` | El resumen para leer. Se crea al ejecutarlo |
| `predicciones.csv` | Todas tus predicciones. Solo crece, nunca se corrige |
| `medidor.log` | El diario técnico, por si algo falla |

Si se ejecuta demasiado tarde, la predicción de ese día queda como "no a tiempo" y no cuenta. Es a propósito: rellenar después sería hacer trampas.

## Pararlo

- **Un tiempo:** crea un archivo vacío llamado `PAUSA` en esta carpeta. Bórralo para reanudar.
- **Para siempre:**

```powershell
Unregister-ScheduledTask -TaskName 'Medidor de riesgo (bot-trading)'
```

Las reglas y cuándo se podrán sacar conclusiones: [protocolo_medidor.md](../experimentos/protocolo_medidor.md).
