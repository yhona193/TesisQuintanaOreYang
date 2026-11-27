# Datos

## Por qué no están en el repositorio

Las cuatro fuentes de esta investigación contienen registros de estudiantes
identificables de la Universidad Peruana Los Andes: código de estudiante,
ingreso familiar declarado, condiciones de vivienda, rendimiento académico y
estado de culminación.

Conservar el código de estudiante como clave de enlace **seudonimiza** los
datos, no los anonimiza: cualquier persona con acceso a los sistemas
académicos de la universidad puede reidentificar cada fila. Por eso el
tratamiento queda sujeto a la **Ley N.° 29733 de Protección de Datos
Personales** y los archivos no se publican.

## Estructura de la carpeta

| Carpeta | Contenido | ¿Versionada? |
|---|---|---|
| `crudo/` | archivos originales tal como salen de los sistemas | No |
| `derivado/` | parquet intermedios que produce el pipeline | No |
| `agregado/` | series y tablas agregadas, sin datos personales | Sí |
| `sintetico/` | muestra sintética para probar el código | Sí |
| `diccionario/` | descripción de las variables | Sí |

Las dos primeras están excluidas en `.gitignore`. **No las fuerce con
`git add -f`.**

## Fuentes originales

Para reproducir los resultados hay que colocar en `crudo/` estos cuatro
archivos, con estos nombres exactos:

| Archivo | Registros | Contenido |
|---|---|---|
| `Matriculados_upla.xlsx` | 691,828 filas en 14 hojas anuales | Histórico de matrículas 2013-2026: promedio ponderado, créditos, asignaturas, nivel, sede, modalidad, programa, sección |
| `Observaciones.xlsx` | 60,578 registros | Trámites: reincorporaciones, reservas, suspensiones, anulaciones de carrera, cambios de sede y modalidad |
| `DatosAnalisis1.csv` | 46,850 filas | Ficha socioeconómica declarada al ingreso |
| `DatosEgresoyReserva.csv` | 74,068 filas | Estado de culminación y año de ingreso declarado |

Los dos CSV están codificados en **latin-1**, no en UTF-8.

## Cómo solicitarlos

Las solicitudes se dirigen a la **Oficina de Informática de la Universidad
Peruana Los Andes**, indicando la finalidad de la investigación y el
tratamiento previsto. La entrega queda sujeta a la autorización institucional y
al compromiso de confidencialidad previsto en la Ley N.° 29733.

## Campos inutilizables

Cuatro campos del sistema académico están vacíos o son constantes en los
691,828 registros. Se documentan para que la institución pueda corregirlos:

| Campo | Problema |
|---|---|
| `Mtr_CredDesap` | vacío en el 100% de los registros |
| `Mtr_OrdenMerito` | vacío en el 100% de los registros |
| `Con_Id` | valor constante 0 |
| `Mtr_EstadoFinal` | valor constante «¿?» |

Además, `Mtr_PromPond` se almacena multiplicado por mil; el 6.6% de sus valores
supera el máximo de la escala peruana y el 25% registra cero donde corresponde
ausencia de calificación. El tratamiento aplicado está en `src/s01_panel.py`.
