# ExperimentGuard

## Alcance actual

- Construye primero un auditor por terminal para experimentos A/B con participantes independientes, reparto previsto 50/50 y una métrica binaria. El CSV contiene una fila por usuario.
- Mantén cada cambio dentro del objetivo de la sesión. Deja el análisis secuencial, el dashboard y la API para fases posteriores.

## Stack y arquitectura

- Usa Python 3.12 y `uv`, con el paquete en `src/experimentguard/`. Usa `csv` para leer el CSV y `argparse` para la CLI. Mantén las funciones estadísticas puras fuera de `cli.py`.
- Incorpora SciPy y statsmodels al implementar los cálculos, y Pydantic y PyYAML al incorporar el protocolo. Justifica cualquier dependencia adicional antes de incorporarla.

## Forma de trabajo

- Explica en español qué cambia y por qué. Escribe en inglés el código, los docstrings, la documentación pública, la CLI, los informes y las claves, códigos y estados del JSON.
- Usa datos sintéticos en ejemplos y pruebas. Evita eliminar duplicados, filtrar filas o imputar valores en silencio. Trata una conversión vacía como dato ausente. Si se incumple el contrato de datos, explica el fallo y bloquea el cálculo afectado. Usa `UNSUPPORTED_DESIGN` para diseños fuera del alcance.

## Criterios estadísticos

- Explica los supuestos de cada cálculo. Expresa el efecto absoluto como B menos A en puntos porcentuales.
- Distingue los problemas detectados de las comprobaciones sin evidencia. Si solo hay un CSV, indica que la regla de parada queda sin verificar y etiqueta la inferencia como exploratoria.

## Verificación

- Al añadir o cambiar un cálculo, pruébalo con un resultado conocido y un caso límite pertinente.
- Al cambiar el código, ejecuta `uv run ruff check .` y `uv run pytest -q` cuando estén configurados. Ejecuta las simulaciones Monte Carlo completas por separado, con semilla y resultados de referencia. Resume qué verificaste y qué queda pendiente.
- Conserva intacto `ExperimentGuard_AB.ipynb` cuando esté disponible. Si reproduces la simulación a partir del roadmap, guárdala con otro nombre y documenta su procedencia.
