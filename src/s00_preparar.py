"""
s00_preparar.py — Conversión de las fuentes originales a formato columnar.

Lee las catorce hojas anuales del histórico de matrículas (2013-2026) y las
consolida en un único parquet. El formato Excel resulta inviable para el
procesamiento repetido: 125 MB y catorce hojas tardan minutos en abrirse,
mientras que el parquet resultante se lee en segundos.

Entrada : data/crudo/Matriculados_upla.xlsx
          data/crudo/Observaciones.xlsx
Salida  : data/derivado/matriculas.parquet
          data/derivado/observaciones.parquet

Uso: python src/s00_preparar.py
"""
import time
import pandas as pd
from rutas import CRUDO, DERIVADO, log


def leer_hojas(ruta):
    """Lee todas las hojas anuales y las concatena añadiendo el año."""
    xl = pd.ExcelFile(ruta)
    partes = []
    t0 = time.time()
    for hoja in xl.sheet_names:
        df = xl.parse(hoja)
        df["Mtr_Anio"] = int(str(hoja)[-4:]) if str(hoja)[-4:].isdigit() else pd.NA
        partes.append(df)
        log(f"  hoja {hoja}: {len(df):,} filas ({time.time()-t0:.0f}s)")
    return pd.concat(partes, ignore_index=True)


def a_parquet(df, destino):
    """Escribe parquet. Las columnas object se fuerzan a texto porque algunas
    mezclan enteros y cadenas (p. ej. PEs_Id) y pyarrow las rechaza."""
    df = df.copy()
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = df[col].astype(str).replace({"nan": None, "None": None})
    df.to_parquet(destino, index=False)
    log(f"  -> {destino.name}: {df.shape[0]:,} filas x {df.shape[1]} columnas")


def main():
    log("Convirtiendo el histórico de matrículas…")
    mat = leer_hojas(CRUDO / "Matriculados_upla.xlsx")
    a_parquet(mat, DERIVADO / "matriculas.parquet")

    log("Convirtiendo el registro de observaciones y trámites…")
    obs = pd.read_excel(CRUDO / "Observaciones.xlsx")
    a_parquet(obs, DERIVADO / "observaciones.parquet")

    log("Listo.")


if __name__ == "__main__":
    main()
