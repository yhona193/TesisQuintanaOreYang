# Factores que inciden en la disminución de la matrícula universitaria en la UPLA

Código, modelos y resultados de la tesis de la Maestría en Ciencia de Datos de
**Yang Yhonatan Quintana Ore** (Universidad Continental, 2026).

El estudio analiza 691,828 registros de matrícula de la Universidad Peruana Los
Andes entre 2013 y 2026 para responder dos preguntas: **por qué cayó la
matrícula** y **quiénes, de los que ingresan, no llegan a culminar**.

---

## Antes de nada: los datos no están aquí

Los registros individuales corresponden a estudiantes identificables y están
protegidos por la **Ley N.° 29733 de Protección de Datos Personales**. No se
publican en este repositorio y no deben publicarse en ninguno.

Lo que sí encontrará:

| | |
|---|---|
| `src/` | el pipeline completo, de los archivos originales a las figuras |
| `data/diccionario/` | las 35 variables del modelo, con su descripción y estadísticos |
| `data/agregado/` | series y tablas agregadas, sin datos personales |
| `data/sintetico/` | una muestra sintética para comprobar que el código corre |
| `resultados/` | las figuras y las cifras que produce el pipeline |
| `modelos/` | el modelo final serializado y su ficha técnica |

Para obtener los datos reales hay que solicitarlos a la Oficina de Informática
de la UPLA. Ver `data/README.md`.

---

## Reproducir los resultados

```bash
python -m venv .venv && source .venv/bin/activate   # en Windows: .venv\Scripts\activate
pip install -r requirements.txt

# coloque los archivos originales en data/crudo/ y después:
python src/s00_preparar.py       # Excel -> parquet                    (~3 min)
python src/s01_panel.py          # panel estudiante-periodo            (~30 s)
python src/s02_rasgos.py         # etiqueta y rasgos sin fuga          (~15 s)
python src/s03_institucional.py  # descomposición y series interrumpidas
python src/s04_modelos.py        # cuatro modelos, calibración, umbral (~2 min)
python src/s05_supervivencia.py  # Kaplan-Meier y Cox                  (~2 min)
python src/s06_validacion.py     # sesgo, fuga, validación temporal, Shapley
```

Sin los datos originales puede comprobar que el código corre usando la muestra
sintética (`python src/s99_sintetico.py`), **pero no obtendrá los resultados del
informe**: esa muestra rompe a propósito la relación entre variables.

La semilla aleatoria está fijada en 42 (`src/rutas.py`). Con los mismos datos y
las versiones de `requirements.txt`, los resultados son idénticos entre
ejecuciones.

---

## Principales resultados

**La caída de la matrícula fue reestructuración, no pandemia.** De 36,926
estudiantes en 2015 a 19,893 en 2026. El 74.3% de la pérdida corresponde a las
modalidades no presenciales. El análisis de series de tiempo interrumpidas
(R² = 0.987) muestra que el licenciamiento produjo un cambio **de tendencia**
de −1,727 matriculados por semestre, mientras que la pandemia produjo un cambio
**de nivel** que se revirtió en un año.

**El desempeño académico predice; las variables socioeconómicas no.** Un área
bajo la curva ROC de 0.892 con la información de los dos primeros periodos,
frente a 0.681 del bloque socioeconómico, que cae a 0.584 al controlar el sesgo
de selección.

**El modelo sirve con estudiantes nuevos.** Entrenado solo con las cohortes
2013-2016 y evaluado sobre 2017-2018, alcanza 0.877.

---

## Tres problemas de los datos que invalidaban los resultados iniciales

Documentarlos es, a juicio del autor, el aporte metodológico principal del
trabajo. Los tres reducen las cifras de desempeño respecto de las versiones
preliminares.

**Truncamiento a la izquierda.** La hoja de 2013 contiene a todos los
matriculados ese año, no solo a los ingresantes. Tratarlos a todos como
ingresantes producía una tasa de abandono del 97%. Se corrige identificando al
ingresante por su primera aparición en nivel 1 (`src/s01_panel.py`), criterio
validado contra el año de ingreso declarado en el 99.9% de los casos cruzados.

**Fuga de información.** Los primeros modelos usaban el nivel máximo alcanzado
y el total de periodos cursados, variables que contienen el desenlace por
construcción: quien cursó diez periodos y llegó al décimo nivel se graduó. El
área bajo la curva era de 0.997 sin capacidad predictiva real. Se corrige
calculando todos los rasgos sobre una ventana de dos periodos
(`src/s02_rasgos.py`). El efecto se cuantifica en `src/s06_validacion.py`:
AUC 0.845 con un periodo, 0.892 con dos, 0.923 con tres, 0.944 con cuatro.

**Sesgo de selección.** La ficha socioeconómica falta en 8,753 estudiantes y no
falta al azar: entre ellos la no culminación alcanza 93.73%, frente a 53.94% de
quienes sí la tienen (χ² = 4,726; p < 0.001). Casi toda la capacidad predictiva
aparente del bloque socioeconómico venía de que tener ficha es en sí mismo una
señal de permanencia.

---

## Nota sobre la ponderación por clase

Las versiones preliminares aplicaban `class_weight='balanced'`. Este
repositorio **no** lo hace, por dos razones. La tasa base es 61.63%, de modo que
las clases no están desbalanceadas y la ponderación no corrige nada. Y
ponderar degrada la calibración (puntaje de Brier 0.1307 frente a 0.1265 sin
ponderar), que es justamente la propiedad de la que depende la elección del
umbral de alerta. El punto de operación se fija con el umbral
(`src/s04_modelos.py`), no con los pesos.

---

## Limitaciones

Los resultados del componente individual son **asociativos, no causales**. Un
estudiante con promedio bajo tiene mayor probabilidad de no culminar, pero no
se ha demostrado que el promedio cause el abandono.

La variable dependiente mide **no culminación**, no deserción: no distingue el
abandono definitivo del traslado a otra universidad, porque la institución no
registra traslados externos.

El modelo fue entrenado con cohortes 2013-2018 de una institución concreta. No
debe aplicarse a otra universidad sin reentrenamiento y validación.

---

## Licencia

Código bajo licencia MIT (ver `LICENSE`). Los datos no se distribuyen.
