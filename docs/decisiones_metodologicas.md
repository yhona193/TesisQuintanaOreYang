# Decisiones metodológicas

Las decisiones que cambian los resultados y por qué se tomaron así. Un lector
que quiera auditar el trabajo debería empezar por aquí.

---

## 1. Por qué no se usa muestreo

El estudio trabaja con la población completa de registros, no con una muestra.
Como señala Cochran (1977), el muestreo se justifica cuando el censo resulta
inviable por costo o acceso, y ninguna de esas restricciones opera aquí: los
datos provienen de los sistemas administrativos de la propia institución.

Trabajar con la población elimina el error de muestreo y permite estimar
efectos en subgrupos —por sede, por modalidad, por tramo de rendimiento— con
una precisión inalcanzable mediante una muestra reducida. Para el componente
institucional, además, el muestreo carece de sentido: la serie de tiempo
interrumpida necesita todos los semestres.

**Lo que sí hay son criterios de inclusión**, que es cosa distinta. Se
restringe a cohortes 2013-2018 (necesitan ocho años para culminar una carrera
de cinco) y a estudiantes con estado de culminación verificable. Dentro de ese
universo se trabaja con el 100%.

La partición 75/25 tampoco es muestreo: es validación de modelo.

---

## 2. Ventana de observación de dos periodos

Todos los rasgos predictores se calculan sobre los dos primeros periodos del
estudiante. La decisión tiene una razón práctica y una metodológica.

**Práctica:** una alerta emitida al final del primer año permite intervenir;
una emitida en el quinto año no sirve para retener a nadie.

**Metodológica:** usar la trayectoria completa produce fuga de información. El
efecto medido (`src/s06_validacion.py`) es este:

| Ventana | AUC |
|---|---|
| 1 periodo | 0.845 |
| 2 periodos | 0.892 |
| 3 periodos | 0.923 |
| 4 periodos | 0.944 |
| trayectoria completa | 0.997 |

Ese ascenso no refleja mejores modelos sino más desenlace incorporado. Dos
periodos es el punto medio entre capacidad predictiva y utilidad real.

---

## 3. Identificación del ingresante

La hoja de 2013 contiene a todos los matriculados ese año, no solo a quienes
ingresaron: incluye a estudiantes que ya cursaban cuarto o séptimo nivel.
Tratarlos a todos como ingresantes produce **truncamiento a la izquierda**, y
el efecto es grosero: la tasa de no culminación de esa supuesta cohorte
alcanzaba el 97%.

Se define al ingresante genuino como aquel cuya primera aparición en el panel
ocurre en nivel 1 o inferior. El criterio se validó contra el año de ingreso
declarado en el registro de egreso: coinciden en el **99.9%** de los casos
cruzados.

---

## 4. Modalidad principal, para evitar el doble conteo

Un estudiante puede aparecer en más de una modalidad el mismo año (los
trámites registran 4,392 cambios de modalidad). Si se cuentan las modalidades
por separado, las partes no suman el total.

Cada estudiante se asigna, cada año, a la modalidad en la que concentró la
mayor carga crediticia.

---

## 5. Corrección por autocorrelación en las series interrumpidas

Wagner et al. (2002) exigen verificar la autocorrelación en este diseño. Se
contrasta con Durbin-Watson (2.907) y Breusch-Godfrey (p = 0.013): **existe**, y
es negativa, lo que tiene sentido porque el primer y el segundo semestre de
cada año se comportan distinto.

Los errores estándar se reestiman con el método de Newey-West. Al ser la
autocorrelación negativa, los errores robustos salen **menores** que los
comunes: el modelo sin corregir era conservador y la corrección refuerza los
resultados en vez de debilitarlos. Ninguna conclusión cambia.

---

## 6. Sensibilidad del punto de quiebre

La fecha de 2016 se eligió observando la serie, lo que puede volverse circular:
se busca dónde está el quiebre y después se prueba que hay un quiebre ahí.

El modelo se reestima situando el corte en siete semestres distintos. El cambio
de tendencia se mantiene entre −1,096 y −1,727 estudiantes por semestre,
siempre negativo y siempre significativo. Situarlo en 2020-1 —es decir,
atribuir toda la caída a la pandemia— vuelve el coeficiente positivo y empeora
el ajuste de R² = 0.987 a R² = 0.948.

---

## 7. Por qué no se pondera por clase

Las versiones preliminares aplicaban `class_weight='balanced'`. Este
repositorio no lo hace, por dos razones.

La tasa base es 61.63%: las clases **no están desbalanceadas** y la ponderación
no corrige nada.

Y ponderar **degrada la calibración**. Con pesos balanceados el puntaje de
Brier empeora de 0.1265 a 0.1307, y la calibración es justamente la propiedad
de la que depende la utilidad del modelo: permite que la oficina de tutoría
interprete la salida como una probabilidad y priorice con ella.

El punto de operación se fija con el **umbral**, que es la herramienta correcta
para ese fin y además es explícita y auditable: la tabla de umbrales de
`src/s04_modelos.py` muestra el costo de cada elección en estudiantes no
detectados y alertas infundadas.

---

## 8. Supuesto de riesgos proporcionales

La prueba de Schoenfeld rechaza el supuesto para las seis covariables del
modelo de Cox. Conviene decir lo que eso significa y lo que no.

Con más de 34,000 observaciones el test detecta desviaciones mínimas y rechaza
casi siempre; que el chi-cuadrado de la cohorte sea 979 y el de las asignaturas
desaprobadas 25 muestra además que no todas las covariables se desvían igual.

Para comprobar si las conclusiones aguantan, el modelo se reestima
estratificando por modalidad, que es la variable que suele violar el supuesto
en este tipo de datos. Las razones de riesgo quedan prácticamente idénticas y
el índice de concordancia pasa de 0.709 a 0.702. La violación es estadística,
no sustantiva.

---

## 9. Qué NO se puede concluir

Los resultados del componente individual son **asociativos**. Un estudiante con
promedio bajo tiene mayor probabilidad de no culminar, pero no se ha demostrado
que el promedio cause el abandono: es verosímil que ambos respondan a factores
no medidos, como la necesidad de trabajar o dificultades arrastradas de la
educación secundaria.

Esto tiene una consecuencia práctica. Una intervención dirigida a elevar
artificialmente las calificaciones no reduciría el abandono, porque la
calificación es el síntoma y no la causa.

El componente institucional admite una interpretación causal más firme, porque
las intervenciones tienen fecha conocida y son exógenas al comportamiento
individual. Aun así, licenciamiento y pandemia ocurrieron en una secuencia
próxima, y el modelo los separa mediante supuestos de forma funcional que son
razonables pero no verificables de manera directa.
