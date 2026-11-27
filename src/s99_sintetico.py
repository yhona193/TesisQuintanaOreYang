"""
s99_sintetico.py — Muestra sintética para ejecutar el pipeline sin datos personales.

Los registros originales corresponden a personas identificables y están
protegidos por la Ley N.° 29733 de Protección de Datos Personales, de modo que
no se publican. Este script genera una muestra que reproduce la ESTRUCTURA y
las DISTRIBUCIONES marginales del panel real sin corresponder a ninguna persona.

Cómo se construye y por qué es segura:

· Los códigos de estudiante se reemplazan por identificadores secuenciales sin
  relación con los originales.
· Cada variable se muestrea de forma independiente a partir de la distribución
  marginal observada. Al romper la estructura conjunta, ninguna fila sintética
  reproduce la combinación de atributos de una persona real.
· Esa misma independencia hace que la muestra NO sirva para obtener resultados:
  las asociaciones entre variables desaparecen por construcción. Sirve para
  comprobar que el código corre de principio a fin, no para replicar las cifras
  del informe. Quien quiera replicarlas debe solicitar los datos originales.

Entrada : data/derivado/panel.parquet, modelo.parquet   (solo para leer distribuciones)
Salida  : data/sintetico/panel_sintetico.parquet
          data/sintetico/LEEME.md

Uso: python src/s99_sintetico.py [--n 5000]
"""
import argparse
import numpy as np
import pandas as pd
from rutas import DERIVADO, SINTETICO, exigir, log

COLUMNAS = ["Est_Id", "Mtr_Anio", "Mtr_Periodo", "Mtr_Nivel", "Mtr_PromPond",
            "Mtr_CredMatric", "Mtr_CredAprob", "Mtr_NAsigMatric", "Mtr_NAsigAprob",
            "Mtr_NAsigDesap", "Mtr_NAsigAband", "Mtr_Seccion", "Sed_Id", "MAc_Id", "Car_Id"]

LEEME = """# Muestra sintética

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
"""


def sintetizar(df, n, rng):
    """Muestrea cada columna por separado: rompe la estructura conjunta a propósito."""
    out = {}
    for col in df.columns:
        s = df[col].dropna()
        if len(s) == 0:
            out[col] = [None] * n
        elif pd.api.types.is_numeric_dtype(s):
            out[col] = rng.choice(s.values, size=n, replace=True)
        else:
            out[col] = rng.choice(s.astype(str).values, size=n, replace=True)
    return pd.DataFrame(out)


def main(n):
    exigir(DERIVADO / "panel.parquet", "Ejecute antes: python src/s01_panel.py")
    rng = np.random.default_rng(42)
    panel = pd.read_parquet(DERIVADO / "panel.parquet")

    cols = [c for c in COLUMNAS if c in panel.columns]
    sint = sintetizar(panel[cols], n, rng)
    sint["Est_Id"] = [f"SINT{i:06d}" for i in range(n)]

    sint.to_parquet(SINTETICO / "panel_sintetico.parquet", index=False)
    (SINTETICO / "LEEME.md").write_text(LEEME, encoding="utf8")
    log(f"muestra sintética: {len(sint):,} filas x {sint.shape[1]} columnas "
        f"-> data/sintetico/panel_sintetico.parquet")
    log("ADVERTENCIA: sirve para probar que el código corre, no para replicar resultados.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=5000)
    main(ap.parse_args().n)
