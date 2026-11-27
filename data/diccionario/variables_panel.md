# Diccionario de variables del modelo

Las 35 variables que entran en los modelos de `src/s04_modelos.py`.
Generado desde los datos por el propio pipeline, no escrito a mano.

Los estadísticos corresponden a la población de modelamiento: 45,297 ingresantes
de las cohortes 2013-2018 con estado de culminación verificable.

## Bloque académico (13 variables)

| Variable | Descripción | Escala | % ausentes | Media |
|---|---|---|---|---|
| `w_aband` | Asignaturas abandonadas acumuladas | Razón (conteo) | 0.0 | 5.4014 |
| `w_aprob` | Asignaturas aprobadas acumuladas | Razón (conteo) | 0.0 | 9.1852 |
| `w_continuidad` | 1 si cursó los dos periodos de la ventana | Dicotómica | 0.0 | 0.7135 |
| `w_cred` | Créditos aprobados acumulados en la ventana | Razón | 0.0 | 19.681 |
| `w_desap` | Asignaturas desaprobadas acumuladas | Razón (conteo) | 0.0 | 0.785 |
| `w_desap_x_per` | Asignaturas desaprobadas por periodo | Razón | 0.0 | 0.4886 |
| `w_matric` | Asignaturas matriculadas acumuladas | Razón (conteo) | 0.0 | 15.6187 |
| `w_nivel` | Nivel curricular máximo alcanzado en la ventana | Razón | 0.0 | 1.6893 |
| `w_per_obs` | Periodos efectivamente cursados dentro de la ventana | Razón (1-2) | 0.0 | 1.7135 |
| `w_prom` | Promedio ponderado medio de los periodos de la ventana | Razón 0-20 | 24.27 | 15.4129 |
| `w_prom_min` | Promedio más bajo observado en la ventana | Razón 0-20 | 24.27 | 14.7661 |
| `w_res` | Reservas de matrícula registradas en la ventana | Razón (conteo) | 0.0 | 0.036 |
| `w_tasa_aprob` | Asignaturas aprobadas sobre matriculadas | Razón 0-1 | 0.0 | 0.5251 |

## Bloque socioeconómico (11 variables)

| Variable | Descripción | Escala | % ausentes | Media |
|---|---|---|---|---|
| `Hog_ALQUILADA` | Tenencia de vivienda: ALQUILADA | Dicotómica | 0.0 | 0.276 |
| `Hog_ALQUILER-VENTA` | Tenencia de vivienda: ALQUILER-VENTA | Dicotómica | 0.0 | 0.0064 |
| `Hog_None` | Tenencia de vivienda: None | Dicotómica | 0.0 | 0.1932 |
| `Hog_OTROS` | Tenencia de vivienda: OTROS | Dicotómica | 0.0 | 0.0447 |
| `Hog_PROPIA` | Tenencia de vivienda: PROPIA | Dicotómica | 0.0 | 0.408 |
| `IngresoFamiliarSoles` | Banda de ingreso mensual del hogar declarada al ingreso | Razón (S/) | 19.32 | 1315.1523 |
| `Mat_MIXTO` | Material predominante de la vivienda: MIXTO | Dicotómica | 0.0 | 0.0631 |
| `Mat_NOBLE` | Material predominante de la vivienda: NOBLE | Dicotómica | 0.0 | 0.3299 |
| `Mat_None` | Material predominante de la vivienda: None | Dicotómica | 0.0 | 0.1933 |
| `Mat_OTROS` | Material predominante de la vivienda: OTROS | Dicotómica | 0.0 | 0.3409 |
| `Num_Contribuyentes` | Número de personas que aportan al hogar | Razón (1-4) | 19.32 | 2.2126 |

## Bloque contexto (11 variables)

| Variable | Descripción | Escala | % ausentes | Media |
|---|---|---|---|---|
| `cohorte` | Año de ingreso del estudiante | Razón (2013-2018) | 0.0 | 2015.1543 |
| `mod_6` | Modalidad de estudio (código 6) | Dicotómica | 0.0 | 0.2158 |
| `mod_7` | Modalidad de estudio (código 7) | Dicotómica | 0.0 | 0.1628 |
| `sed_HN` | Sede de estudios: HN | Dicotómica | 0.0 | 0.0012 |
| `sed_HU` | Sede de estudios: HU | Dicotómica | 0.0 | 0.5608 |
| `sed_HV` | Sede de estudios: HV | Dicotómica | 0.0 | 0.0133 |
| `sed_LI` | Sede de estudios: LI | Dicotómica | 0.0 | 0.2368 |
| `sed_ME` | Sede de estudios: ME | Dicotómica | 0.0 | 0.0602 |
| `sed_PC` | Sede de estudios: PC | Dicotómica | 0.0 | 0.0201 |
| `sed_SA` | Sede de estudios: SA | Dicotómica | 0.0 | 0.0468 |
| `sed_TA` | Sede de estudios: TA | Dicotómica | 0.0 | 0.0089 |

## Sobre el prefijo `w_`

Las variables con prefijo `w_` se calculan **únicamente sobre los dos primeros
periodos** del estudiante (la ventana de observación). El prefijo existe para que
sea imposible confundirlas con las variables de trayectoria completa, que
contienen el desenlace por construcción y solo se usan en los descriptivos.
