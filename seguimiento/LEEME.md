# Medidor diario de riesgo

Cada mañana a las 08:30 tu ordenador calcula cuánto puede moverse cada activo en su próxima sesión y lo apunta. **No opera, no usa dinero y no dice hacia dónde irá el precio.**

## Qué mirar

Abre **`hoy.md`**, que se actualiza solo. Ejemplo de cómo se lee una fila:

> *Nasdaq 100 · ±1,9 % · 3,3 % · 5,0 % · agitado*

- Lo normal es que se mueva alrededor de un 1,9 %, arriba o abajo.
- Solo 1 de cada 20 días debería caer más de un 3,3 %, y solo 1 de cada 100, más de un 5,0 %.
- "Agitado" es comparado con su propia historia hasta 2024: está en el 25 % de días con más volatilidad.

## Los archivos

| Archivo | Qué es | ¿En GitHub? |
|---|---|---|
| `hoy.md` | El resumen para leer | No, cambia cada día |
| `predicciones.csv` | Todas las predicciones. Solo crece, nunca se corrige | Sí |
| `parametros.json` | Los números de los modelos, congelados con datos hasta 2024 | Sí |
| `medidor.log` | El diario técnico, por si algo falla | No |

## Qué tienes que hacer

Nada, salvo tener el ordenador encendido y la sesión iniciada en algún momento de la mañana. Si a las 08:30 está apagado, lo hará al encenderlo. Si lo enciendes demasiado tarde, ese día queda apuntado como "no a tiempo" y no cuenta. Es a propósito: rellenar después sería hacer trampas.

## Pararlo

- **Un tiempo:** crea un archivo vacío llamado `PAUSA` en esta carpeta. Bórralo para reanudar.
- **Para siempre**, en PowerShell:

```powershell
Unregister-ScheduledTask -TaskName 'Medidor de riesgo (bot-trading)'
```

## Cuándo sabremos algo

La primera revisión es a las 60 sesiones y el análisis principal a las 250, alrededor de un año. Las reglas se fijaron antes de empezar: [protocolo_medidor.md](../experimentos/protocolo_medidor.md).
