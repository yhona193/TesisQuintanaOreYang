"""
s01_panel.py — Construcción del panel estudiante-periodo e identificación de ingresantes.

Tres decisiones de esta etapa condicionan todos los resultados posteriores y se
documentan aquí porque son las que un lector debería poder auditar:

1. Se excluye el periodo 0 (ciclos de verano y periodos especiales). No forma
   parte de la secuencia regular y distorsiona el conteo de periodos cursados.

2. Se identifica al INGRESANTE GENUINO como aquel cuya primera aparición en el
   panel ocurre en nivel 1 o inferior. La hoja de 2013 contiene a todos los
   matriculados ese año, no solo a quienes ingresaron: tratarlos a todos como
   ingresantes produce truncamiento a la izquierda y una tasa de abandono del
   97%, que carece de sentido. El criterio se valida contra el año de ingreso
   declarado en el registro de egreso (script s02).

3. El promedio ponderado se almacena multiplicado por mil. Tras dividir, los
   ceros corresponden a periodos sin calificación registrada (no a rendimiento
   nulo) y se tratan como ausentes; los valores por encima de 20 se acotan al
   máximo de la escala peruana.

Entrada : data/derivado/matriculas.parquet
Salida  : data/derivado/panel.parquet          (un registro por estudiante-periodo)
          data/derivado/ingresantes.parquet    (un registro por ingresante genuino)
          resultados/tablas/panel.json         (cifras de control)

Uso: python src/s01_panel.py
"""
import numpy as np
import pandas as pd
from rutas import DERIVADO, exigir, guardar_resultados, log

ANIO_BASE = 2013
MAX_ESCALA = 20.0


def main():
    exigir(DERIVADO / "matriculas.parquet", "Ejecute antes: python src/s00_preparar.py")
    m = pd.read_parquet(DERIVADO / "matriculas.parquet")
    ctl = {"registros_originales": int(len(m))}
    log(f"registros originales: {len(m):,}")

    # --- 1. periodos regulares ---------------------------------------------
    m["Mtr_Periodo"] = pd.to_numeric(m["Mtr_Periodo"], errors="coerce")
    m["Mtr_Anio"] = pd.to_numeric(m["Mtr_Anio"], errors="coerce")
    n0 = int((m.Mtr_Periodo == 0).sum())
    m = m[m.Mtr_Periodo.isin([1, 2])].copy()
    ctl["periodo_cero_excluidos"] = n0
    log(f"periodo 0 excluido: {n0:,} -> quedan {len(m):,}")

    # --- 2. un registro por estudiante y periodo ---------------------------
    for c in ["Mtr_CredMatric", "Mtr_CredAprob", "Mtr_NAsigMatric", "Mtr_NAsigAprob",
              "Mtr_NAsigDesap", "Mtr_NAsigAband", "Mtr_Nivel", "Mtr_PromPond"]:
        m[c] = pd.to_numeric(m[c], errors="coerce")

    antes = len(m)
    m = (m.sort_values("Mtr_CredMatric", ascending=False)
           .drop_duplicates(subset=["Est_Id", "Mtr_Anio", "Mtr_Periodo"], keep="first"))
    ctl["duplicados_consolidados"] = antes - len(m)
    log(f"duplicados consolidados: {antes-len(m):,} -> panel de {len(m):,}")

    # --- 3. variables derivadas --------------------------------------------
    m["t"] = (m.Mtr_Anio - ANIO_BASE) * 2 + (m.Mtr_Periodo - 1)

    prom = m.Mtr_PromPond / 1000.0
    ctl["prom_cero_pct"] = round(100 * float((prom == 0).mean()), 2)
    ctl["prom_fuera_escala_pct"] = round(100 * float((prom > MAX_ESCALA).mean()), 2)
    prom = prom.replace(0, np.nan).clip(upper=MAX_ESCALA)
    m["prom"] = prom

    m["reserva"] = (m.Mtr_Seccion.astype(str).str.strip().str.upper() == "RM").astype(int)
    ctl["marcas_RM"] = int(m.reserva.sum())

    m = m.sort_values(["Est_Id", "t"])
    m["orden"] = m.groupby("Est_Id").cumcount() + 1

    m.to_parquet(DERIVADO / "panel.parquet", index=False)
    ctl["panel_registros"] = int(len(m))
    ctl["panel_estudiantes"] = int(m.Est_Id.nunique())
    log(f"panel: {len(m):,} registros de {m.Est_Id.nunique():,} estudiantes")

    # --- 4. ingresantes genuinos -------------------------------------------
    primero = (m.sort_values(["Est_Id", "t"])
                 .groupby("Est_Id")
                 .agg(t1=("t", "min"), nivel1=("Mtr_Nivel", "first"),
                      sede=("Sed_Id", "first"), modalidad=("MAc_Id", "first"),
                      carrera=("Car_Id", "first"))
                 .reset_index())
    ing = primero[primero.nivel1 <= 1].copy()
    ing["cohorte"] = ANIO_BASE + ing.t1 // 2

    # trayectoria completa (solo para descriptivos; NO se usa como predictor)
    tray = m.groupby("Est_Id").agg(n_per=("t", "size"), t_ult=("t", "max"),
                                   nivel_max=("Mtr_Nivel", "max")).reset_index()
    ing = ing.merge(tray, on="Est_Id", how="left")

    ing.to_parquet(DERIVADO / "ingresantes.parquet", index=False)
    ctl["ingresantes_genuinos"] = int(len(ing))
    ctl["cohortes"] = {str(k): int(v) for k, v in ing.cohorte.value_counts().sort_index().items()}
    log(f"ingresantes genuinos: {len(ing):,} de {len(primero):,} estudiantes")

    guardar_resultados("panel", ctl)


if __name__ == "__main__":
    main()
