# Muestra sintética

Los datos originales de esta investigación corresponden a estudiantes
identificables de la Universidad Peruana Los Andes y están protegidos por la
Ley N.° 29733 de Protección de Datos Personales. **No se publican.**

Esta carpeta contiene una muestra sintética generada con `src/s99_sintetico.py`.

## Para qué sirve

Para comprobar que el pipeline se ejecuta de principio a fin en su máquina sin
necesidad de acceso a los datos reales.

## Para qué NO sirve

**No reproduce los resultados del informe.** Cada variable se muestrea de forma
independiente a partir de su distribución marginal, de modo que las
asociaciones entre variables —que son justamente el objeto del estudio—
desaparecen por construcción. Un modelo entrenado sobre esta muestra dará un
área bajo la curva cercana a 0.5.

Esa pérdida es deliberada: es lo que garantiza que ninguna fila sintética
reproduzca la combinación de atributos de una persona real.

## Cómo obtener los datos reales

Las solicitudes se dirigen a la Oficina de Informática de la Universidad
Peruana Los Andes, indicando la finalidad de la investigación. La entrega queda
sujeta a la autorización institucional y al compromiso de tratamiento
confidencial previsto en la Ley N.° 29733.
