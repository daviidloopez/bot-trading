# Robot con dinero ficticio

Cada mañana decide qué compraría o vendería en Nasdaq 100, EURUSD y Bitcoin con **1.000 € ficticios**, y lo apunta. **No hay bróker, ni cuenta, ni claves, ni órdenes de verdad.**

No se espera que gane: en las pruebas no demostró ventaja ([informe 7](../informes/07_cartera_completa.md)). Sirve para comprobar **si en directo hace lo mismo que en el simulador**. Las reglas
están en [su protocolo](../experimentos/protocolo_robot.md).

Reparte el dinero según lo que se mueve cada mercado: en Nasdaq, con el medidor que mejor funcionó en las bolsas ([informe 10](../informes/10_mejoras_robot.md)); en EURUSD y Bitcoin, con uno sencillo.

## Ponerlo en marcha

Con el entorno del [README](../README.md) ya creado y los datos descargados, primero un ensayo que no estrena la cuenta:

```powershell
python -m src.robot --ensayo
```

Y para que decida solo cada mañana en Windows:

```powershell
.\scripts\programar_robot.ps1
```

Lo intenta cada hora entre las 08:45 y las 22:45, y en cuanto ha decidido, los demás intentos no hacen nada. Solo hace falta tener el ordenador encendido y la sesión iniciada en algún momento del día.

## Verlo como en un bróker

```powershell
python -m src.panel --repeticion
.\scripts\acceso_directo.ps1
```

Lo primero graba una repetición de 2023 y 2024 (tarda cerca de un minuto) y crea `panel.html`. Lo segundo pone un acceso directo, "Mi robot", en el escritorio. El robot rehace el panel cada mañana.

![El panel, con la repetición de 2023 y 2024](../informes/graficos/panel.png)

- **Todo en una pantalla,** sin bajar, en el ordenador y en el móvil. Cada mercado de la lista se ve en el gráfico al tocarlo.
- **En directo:** la cuenta, las posiciones, el diario, el medidor de riesgo y el horario del día. El precio de Bitcoin se mueve en vivo (Kraken); los demás se actualizan cada mañana.
- **Repetición:** lo que habría hecho cada mañana de 2023 y 2024, a cámara rápida.
- Los gráficos en directo enseñan solo los últimos 90 días, para no destapar el periodo de test.

## Los archivos

Se crean en `seguimiento/robot/` y se quedan en tu ordenador.

| Archivo | Qué es |
|---|---|
| `panel.html` | El panel. Se abre con doble clic |
| `hoy.md` | El mismo resumen, en texto |
| `decisiones.csv` | Qué decidió cada día en cada mercado, y a qué hora |
| `operaciones.csv` | Qué compró y vendió, a qué precio y con qué comisión |
| `cuenta.csv` | Cuánto dinero ficticio había al cerrar cada día |
| `estado.json` | Por dónde va. No lo edites |

## Pararlo

- **Pausa:** crea un archivo llamado `PAUSA` en `seguimiento/robot/`. No decide nada hasta que lo borres.
- **Freno automático:** si la cuenta cae un 15 % desde su máximo, vende todo y se pausa solo.
- **Quitarlo:** `Unregister-ScheduledTask -TaskName 'Robot ficticio (bot-trading)'`

## Compararlo con el simulador

```powershell
python -m src.robot --comparar
```

En el [ensayo](../scripts/31_ensayo_robot.py) con 2023 y 2024, encendido cada medianoche coincidió con el simulador al céntimo. Encendido por las mañanas, en ocho semanas se separó menos de un 0,35 %
el 95 % de las veces, por comprar Bitcoin unas horas más tarde.
