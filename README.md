# bot-trading

**Creando un bot de trading desde 0.** En este proyecto no se busca la rentabilidad inmediata, sino desarrollar, a través de la probabilidad, la estadística y la ingeniería, un bot capaz de comprobar técnicas y analizar los mercados correctamente.

> **No es un bot rentable ni promete serlo.** No hay señales que copiar, ni consejos de inversión, ni dinero real.
> La pregunta no es "¿cómo gano dinero?", sino **"¿cómo sé si una técnica funciona o si ha tenido suerte?"**.

## Qué puedes hacer con él

- **Probar tu propia estrategia** con costes realistas y ver si se distingue de la suerte.
- **Repetir los experimentos**: 43 estrategias clásicas, predicción de volatilidad, tendencia en 26 mercados y un modelo de IA.
- **Simular un robot día a día**, con límites de pérdida, tamaño según el riesgo y compra a la apertura siguiente.
- **Poner un robot en marcha con dinero ficticio**, sin bróker ni claves, y verlo en un panel ([cómo](seguimiento/ROBOT.md)).
- **Medir el riesgo cada día** de EURUSD, Bitcoin y Nasdaq 100, sin operar.

## Empezar

Hace falta Python 3.12. En PowerShell:

```powershell
git clone https://github.com/daviidloopez/bot-trading.git
cd bot-trading
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Descarga los datos (fuentes gratuitas, sin claves) y comprueba que todo funciona:

```powershell
python -m src.data
pytest
```

### Probar tu estrategia

Abre [`ejemplo.py`](ejemplo.py), cambia la función `mi_estrategia` y ejecútalo:

```powershell
python ejemplo.py
```

```
Nasdaq 100, 1986-10-01 a 2024-12-31
                               Sharpe   Ganancia anual   Caída máxima
Tu estrategia                    0.52            11.4%         -48.7%
Con el doble de costes           0.51            11.3%         -48.9%
Comprar y mantener               0.52            14.1%         -82.9%

¿Acierta el momento o es suerte? p = 0.19
Por debajo de 0,05 sería llamativo; aquí no se distingue de la suerte.
```

Tu función recibe los precios de cierre y devuelve la posición deseada, entre −1 (corto) y 1 (largo). El motor la aplica **al día siguiente**, para que no pueda mirar el futuro, y descuenta los costes.

### Simularla día a día

El simulador anterior calcula toda la historia de golpe. El de [`src/engine/`](src/engine) avanza vela a vela, como un robot en directo:

```
mensajero  →  analista  →  jefe de riesgos  →  bróker  →  contable
```

```python
from src.backtest_vec import cargar_mercado
from src.engine import Analista, JefeDeRiesgos, cargar_velas, simular
from src.strategies.cruce_medias import cruce_medias

m = cargar_mercado("NDX")
jefe = JefeDeRiesgos(objetivo=1.0, stop=0.05)     # que un día normal mueva la cuenta un 1 %; vender si pierde un 5 %
solo_largos = Analista(lambda cierre: cruce_medias(cierre, 50, 200).clip(lower=0))
r = simular(m, solo_largos, jefe, cargar_velas(m), desde="2001-01-02")
print(r.operaciones.tail())
```

La estrategia solo recibe el pasado, así que no puede mirar el futuro ni por error. Con [`simular_cartera`](src/engine/cartera.py) se combinan varios mercados en una sola cuenta: cada uno recibe menos dinero cuanto más se mueve, con un máximo del 40 %, y si no hay señal, su parte se queda guardada ([ejemplo](scripts/23_cartera_tres_mercados.py)).

Los dos simuladores [dan lo mismo](experimentos/registro.md) en las 43 estrategias cuando no hay comisiones.

## Qué se ha comprobado hasta ahora

| Pregunta | Respuesta | Informe |
|---|---|---|
| ¿Alguna estrategia clásica acierta el momento? | **No demostrado.** De 43, una aprobó y no superó la repetición en otros mercados | [1](informes/01_primera_ronda.md) |
| ¿Se puede predecir la volatilidad? | **Sí**, y se confirma en otras seis bolsas | [3](informes/03_prediccion_volatilidad.md) |
| ¿Funciona seguir la tendencia en 26 mercados a la vez? | **No demostrado.** En divisas funcionó hasta los 90 y se fue apagando | [4](informes/04_tendencia_muchos_mercados.md) |
| ¿Ayuda un modelo de IA preentrenado (Kronos)? | **En esta prueba, no.** Pierde contra una fórmula de cuatro números | [5](informes/05_kronos.md) |
| ¿Ayuda un límite de pérdidas con un segundo análisis antes de volver? | **No demostrado** en 29 mercados. Volver a comprar al día siguiente empeora el resultado | [6](informes/06_segundo_analisis.md) |
| ¿La cartera completa gana a comprar y no tocar nada? | **No demostrado.** Cae la mitad (12 % frente a 23 %), pero gana algo menos y la diferencia puede ser suerte | [7](informes/07_cartera_completa.md) |
| ¿Puede un ordenador aprender hacia dónde irá el mercado? | **No demostrado.** Acierta el 50,7 % de las semanas. En cambio, sí sabe si serán más movidas de lo normal | [8](informes/08_machine_learning.md) |
| ¿Y una red neuronal? | **Tampoco.** Acierta el 50,1 %, y en la agitación no mejora a los modelos sencillos | [9](informes/09_redes_neuronales.md) |
| ¿Mejora el robot con varias velocidades o con más mercados? | **No demostrado** | [10](informes/10_mejoras_robot.md) |
| ¿Un medidor mejor da un riesgo más estable? | **Sí en las bolsas** (un 11 %, en seis de seis). En EURUSD, no | [10](informes/10_mejoras_robot.md) |

La base teórica está en [qué dice la literatura](informes/02_que_dice_la_literatura.md).

![Sharpe de las 43 estrategias con su margen de error](informes/graficos/sharpe_43_pruebas.png)

*Cada punto es una estrategia, con su intervalo del 95 %. La línea discontinua es comprar y mantener. LC = largos y cortos; SL = solo largos.*

**Lo más útil que ha salido:**

1. **Los datos malos fabrican estrategias ganadoras.** El EURUSD gratuito de Yahoo tiene errores que hacen parecer rentable la reversión a la media. Con datos del Banco Central Europeo, la ventaja desaparece.
2. **Probar muchas cosas acaba "descubriendo" algo.** En un mercado simulado sin nada que encontrar, 11 estrategias dan una falsa alarma el 24 % de las veces si no se corrige.
3. **La dirección apenas se puede predecir; el tamaño de los movimientos, sí.**

![Volatilidad predicha el día antes frente al movimiento real del Nasdaq](informes/graficos/envolvente_nasdaq.png)

"No demostrado" no significa "no funciona": con pocos mercados y pocos años solo se detectan ventajas grandes. Cada informe explica sus límites.

## Cómo se evita el autoengaño

- **Reglas antes que resultados.** Los criterios de cada ronda se escriben en [`experimentos/`](experimentos) antes de ejecutarla.
- **Costes siempre**, sin apalancamiento y comparando con comprar y mantener.
- **Se cuentan todas las pruebas**, también las que salen mal, en el [registro](experimentos/registro.md).
- **Test bajo llave.** No se ha evaluado nada con los datos de 2025 en adelante, y el código se niega a leerlos salvo que se fuerce. El medidor diario y el robot los usan solo como entrada.
- **Batería estadística:** test de permutación con corrección por pruebas múltiples, Sharpe deflactado, probabilidad de sobreajuste, bootstrap por bloques, walk-forward y réplica en otros mercados.
- **El instrumento se calibra** con mercados simulados de respuesta conocida antes de usarlo.

## Estructura

```
datos  →  señal  →  posición (un día de retraso)  →  costes  →  métricas  →  batería estadística
```

| Carpeta | Contenido |
|---|---|
| `src/` | Datos, indicadores hechos a mano, estrategias, los dos simuladores, métricas, validación y medidor |
| `scripts/` | Los experimentos, numerados en orden |
| `tests/` | Pruebas automáticas, incluida la de que ninguna estrategia mira el futuro |
| `experimentos/` | Reglas de cada ronda y registro de todas las pruebas |
| `informes/` | Resultados, tablas y gráficos |
| `seguimiento/` | [Medidor diario de riesgo](seguimiento/LEEME.md) y [robot con dinero ficticio](seguimiento/ROBOT.md): cómo ponerlos en marcha |

Para repetir los experimentos, ejecuta los archivos de `scripts/` en orden. La ronda de tendencia necesita antes `python -m src.universo`, y las de Kronos y las redes neuronales, un entorno aparte (instrucciones en los informes [5](informes/05_kronos.md) y [9](informes/09_redes_neuronales.md)). Las fuentes de datos pueden corregir el pasado, así que tus cifras pueden variar un poco.

## Limitaciones

- Los experimentos publicados usan casi siempre velas diarias. Solo la ronda 5 prueba límites de pérdida.
- El simulador por eventos necesita aperturas reales: en el Nasdaq de Yahoo, desde 2001. En la cartera se supone cubierto el cambio de moneda.
- Los costes son hipótesis razonables, no las tarifas de un bróker concreto.
- Los activos se eligieron sabiendo que hoy existen y que algunos subieron mucho.
- Probado en Windows. En Linux o macOS debería funcionar todo menos la programación automática del medidor, pero no se ha comprobado.

## Uso de inteligencia artificial

El código y los informes están escritos con **Claude** (Anthropic). Yo dirijo el proyecto, decido qué se investiga y estudio e interpreto los resultados. Lo indico aquí, y no en cada commit, para que la lista de contribuidores muestre solo a personas.

## Licencia

[MIT](LICENSE): puedes usar, cambiar y compartir el código citando al autor. Los datos no van incluidos: cada uno los descarga de su fuente, con las condiciones de esa fuente.

## Estado

Proyecto en curso. El 22-12-2026 se reorganizó el historial para quitar notas internas; los criterios y los resultados no cambiaron.

---

**Aviso:** contenido exclusivamente educativo. Nada de lo publicado aquí es una recomendación de inversión.
