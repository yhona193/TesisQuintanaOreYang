# Reproducibilidad

Esta tabla recoge las cifras que produce el pipeline y el script que las genera.
Todas salen de `resultados/tablas/*.json`, que se regeneran en cada ejecución.

La semilla aleatoria está fijada en 42 (`src/rutas.py`). Con los mismos datos y
las versiones de `requirements.txt`, los valores son idénticos entre ejecuciones.

| Cifra | Valor | Script |
|---|---|---|
| Registros del histórico de matrículas | 691,828 | `s00_preparar.py` |
| Panel estudiante-periodo | 630,845 | `s01_panel.py` |
| Estudiantes distintos en el panel | 105,925 | `s01_panel.py` |
| Ingresantes genuinos | 76,994 | `s01_panel.py` |
| Validación del criterio de ingresante | 99.94% | `s02_rasgos.py` |
| Población de modelamiento | 45,297 | `s02_rasgos.py` |
| Tasa base de no culminación | 61.63% | `s02_rasgos.py` |
| Caída de la matrícula 2015-2023 | -18,212 | `s03_institucional.py` |
|   de la cual, no presencial | 74.3% | `s03_institucional.py` |
| ITS · R² | 0.9873 | `s03_institucional.py` |
| ITS · cambio de tendencia (licenciamiento) | -1,727.4 | `s03_institucional.py` |
| ITS · Durbin-Watson | 2.907 | `s03_institucional.py` |
| Matrícula presencial recuperada en 2021 | 98.75% | `s03_institucional.py` |
| AUC · bloque socioeconómico | 0.6814 | `s04_modelos.py` |
| AUC · bloque académico | 0.8609 | `s04_modelos.py` |
| AUC · modelo final | 0.8925 | `s04_modelos.py` |
| Sensibilidad · modelo final | 79.35% | `s04_modelos.py` |
| Puntaje de Brier | 0.1265 (referencia 0.2365) | `s04_modelos.py` |
| Umbral de F1 máximo | 0.412 | `s04_modelos.py` |
| χ² de la ausencia de ficha | 4,726.1 | `s06_validacion.py` |
| AUC socioeconómico · población completa | 0.6814 | `s06_validacion.py` |
| AUC socioeconómico · solo con ficha | 0.5896 | `s06_validacion.py` |
| AUC · validación temporal | 0.8767 | `s06_validacion.py` |
| Cox · índice de concordancia | 0.709 | `s05_supervivencia.py` |

## Orden de ejecución

Los scripts dependen unos de otros y deben correrse en orden. Cada uno avisa
con un mensaje claro si le falta un insumo, en vez de fallar con un traceback.

```
s00_preparar.py  ->  data/derivado/matriculas.parquet, observaciones.parquet
s01_panel.py     ->  data/derivado/panel.parquet, ingresantes.parquet
s02_rasgos.py    ->  data/derivado/modelo.parquet
s03_institucional.py, s04_modelos.py, s05_supervivencia.py, s06_validacion.py
        (estos cuatro son independientes entre sí)
```

## Tiempos aproximados

En una máquina de cuatro núcleos: `s00` tarda unos tres minutos (es el cuello de
botella, por el tamaño del Excel), `s04` y `s05` unos dos minutos cada uno, y el
resto menos de un minuto.
