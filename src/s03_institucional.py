"""
s03_institucional.py — Nivel institucional: descomposición de la caída y series interrumpidas.

Responde al objetivo específico 1. Dos puntos metodológicos a destacar:

1. DOBLE CONTEO. Un estudiante puede aparecer en más de una modalidad en el
   mismo año (los trámites registran 4,392 cambios de modalidad). Para que las
   partes sumen el total, cada estudiante se asigna cada año a la modalidad en
   la que concentró la mayor carga crediticia.

2. AUTOCORRELACIÓN. En una serie temporal los errores de un periodo se parecen
   a los del anterior, y entonces los errores estándar de una regresión común
   quedan mal calculados. Wagner et al. (2002) exigen verificarlo en diseños de
   series interrumpidas. Aquí se contrasta con Durbin-Watson y Breusch-Godfrey y
   se reestima con errores robustos de Newey-West (HAC).

   La autocorrelación resulta NEGATIVA, de modo que los errores robustos salen
   MENORES que los comunes: el modelo sin corregir era conservador y la
   corrección refuerza los resultados en vez de debilitarlos.

3. PUNTO DE QUIEBRE. La fecha de 2016 se eligió observando la serie, lo que
   puede volverse circular. Se reestima el modelo situando el corte en siete
   semestres distintos para mostrar que la conclusión no depende de esa
   elección.

Entrada : data/derivado/panel.parquet
Salida  : data/agregado/serie_semestral.csv, matricula_modalidad.csv, matricula_sede.csv
          resultados/tablas/institucional.json

Uso: python src/s03_institucional.py
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from rutas import AGREGADO, DERIVADO, exigir, guardar_resultados, log

ANIO_BASE = 2013
MODALIDAD = {1: "Presencial", 6: "A distancia", 7: "Semipresencial"}
T_LIC = 6    # 2016-1: inicio de la reestructuración
T_COV = 14   # 2020-1: inicio de la pandemia
PICO, FINAL = 2015, 2023   # ventana de descomposición


def modalidad_principal(panel):
    """Una modalidad por estudiante y año: aquella con más créditos matriculados."""
    g = (panel.groupby(["Est_Id", "Mtr_Anio", "MAc_Id"], as_index=False)
              .Mtr_CredMatric.sum()
              .sort_values("Mtr_CredMatric", ascending=False)
              .drop_duplicates(subset=["Est_Id", "Mtr_Anio"], keep="first"))
    return g


def diseno_its(tt, t_lic, t_cov=T_COV):
    """Matriz de diseño: tendencia previa + nivel y tendencia de cada intervención."""
    post_l = (tt >= t_lic).astype(float)
    tend_l = np.where(tt >= t_lic, tt - t_lic, 0.0)
    agudo = ((tt >= t_cov) & (tt < t_cov + 3)).astype(float)   # 2020-1, 2020-2, 2021-1
    post_c = (tt >= t_cov).astype(float)
    tend_c = np.where(tt >= t_cov, tt - t_cov, 0.0)
    return sm.add_constant(np.column_stack([tt, post_l, tend_l, agudo, post_c, tend_c]))


NOMBRES = ["Constante", "Tendencia previa", "Nivel reestructuracion",
           "Tendencia reestructuracion", "Efecto agudo COVID",
           "Nivel post COVID", "Tendencia post COVID"]


def main():
    exigir(DERIVADO / "panel.parquet", "Ejecute antes: python src/s01_panel.py")
    panel = pd.read_parquet(DERIVADO / "panel.parquet")
    R = {}

    # --- serie semestral ----------------------------------------------------
    serie = (panel.groupby("t")
                  .agg(matric=("Est_Id", "nunique"),
                       anio=("Mtr_Anio", "first"), periodo=("Mtr_Periodo", "first"))
                  .reset_index().sort_values("t"))
    serie.to_csv(AGREGADO / "serie_semestral.csv", index=False)

    # --- matrícula anual por modalidad -------------------------------------
    mp = modalidad_principal(panel)
    tabla = (mp.groupby(["Mtr_Anio", "MAc_Id"]).Est_Id.nunique().unstack(fill_value=0)
               .rename(columns=MODALIDAD))
    tabla["Total"] = tabla.sum(axis=1)
    tabla.to_csv(AGREGADO / "matricula_modalidad.csv")
    R["modalidad"] = {str(a): {c: int(v) for c, v in row.items()}
                      for a, row in tabla.iterrows()}
    log(f"matrícula {PICO}: {int(tabla.loc[PICO,'Total']):,}  "
        f"2026: {int(tabla.loc[2026,'Total']):,}")

    # --- descomposición -----------------------------------------------------
    pres = int(tabla.loc[FINAL, "Presencial"] - tabla.loc[PICO, "Presencial"])
    nopres = int((tabla.loc[FINAL].drop(["Presencial", "Total"]).sum())
                 - (tabla.loc[PICO].drop(["Presencial", "Total"]).sum()))
    total = pres + nopres
    R["descomposicion"] = {"pico": PICO, "final": FINAL, "total": total,
                           "presencial": pres, "no_presencial": nopres,
                           "pct_presencial": round(100 * pres / total, 1),
                           "pct_no_presencial": round(100 * nopres / total, 1)}
    log(f"descomposición {PICO}->{FINAL}: total {total:,} | "
        f"presencial {pres:,} ({100*pres/total:.1f}%) | "
        f"no presencial {nopres:,} ({100*nopres/total:.1f}%)")

    # --- sedes ---------------------------------------------------------------
    sedes = (panel.groupby(["Mtr_Anio", "Sed_Id"]).Est_Id.nunique().unstack(fill_value=0))
    sedes.to_csv(AGREGADO / "matricula_sede.csv")
    activas = {c: int(sedes.loc[2026, c]) for c in sedes.columns if sedes.loc[2026, c] > 0}
    R["sedes"] = {"activas_2026": activas,
                  "total_2013": int((sedes.loc[2013] > 0).sum()),
                  "serie": {str(a): {c: int(v) for c, v in row.items()}
                            for a, row in sedes.iterrows()}}
    log(f"sedes con matrícula: {int((sedes.loc[2013]>0).sum())} en 2013 -> "
        f"{len(activas)} en 2026 ({', '.join(activas)})")

    # --- series de tiempo interrumpidas --------------------------------------
    y = serie.matric.values.astype(float)
    tt = serie.t.values.astype(float)
    X = diseno_its(tt, T_LIC)
    ols = sm.OLS(y, X).fit()
    hac = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": 2})
    dw = float(sm.stats.stattools.durbin_watson(ols.resid))
    bg = sm.stats.diagnostic.acorr_breusch_godfrey(ols, nlags=2)

    R["its"] = {
        "r2": round(float(ols.rsquared), 4), "n": int(len(y)),
        "durbin_watson": round(dw, 3),
        "breusch_godfrey_p": round(float(bg[1]), 4),
        "coef": {NOMBRES[i]: {
            "b": round(float(ols.params[i]), 1),
            "ee_ols": round(float(ols.bse[i]), 1), "p_ols": round(float(ols.pvalues[i]), 4),
            "ee_hac": round(float(hac.bse[i]), 1), "p_hac": round(float(hac.pvalues[i]), 4)}
            for i in range(len(NOMBRES))}}
    log(f"ITS: R2={ols.rsquared:.4f}  DW={dw:.3f}  Breusch-Godfrey p={bg[1]:.4f}")
    for n in NOMBRES[1:]:
        c = R["its"]["coef"][n]
        log(f"   {n:<28} b={c['b']:>9,.1f}  p_OLS={c['p_ols']:.4f}  p_HAC={c['p_hac']:.4f}")

    # --- sensibilidad del punto de quiebre -----------------------------------
    etiqueta = {4: "2015-1", 5: "2015-2", 6: "2016-1", 7: "2016-2",
                8: "2017-1", 10: "2018-1", 14: "2020-1"}
    sens = {}
    for tl, et in etiqueta.items():
        m = sm.OLS(y, diseno_its(tt, tl)).fit(cov_type="HAC", cov_kwds={"maxlags": 2})
        sens[et] = {"tendencia": round(float(m.params[3]), 1),
                    "p": round(float(m.pvalues[3]), 4),
                    "r2": round(float(m.rsquared), 4)}
    R["quiebre"] = sens
    log("sensibilidad del quiebre:")
    for et, v in sens.items():
        log(f"   {et}  tendencia={v['tendencia']:>9,.1f}  p={v['p']:.4f}  R2={v['r2']:.4f}")

    # --- efecto de la pandemia sobre la modalidad presencial ------------------
    p19, p20, p21 = (int(tabla.loc[a, "Presencial"]) for a in (2019, 2020, 2021))
    R["covid_presencial"] = {
        "2019": p19, "2020": p20, "2021": p21,
        "caida_2020_pct": round(100 * (p20 - p19) / p19, 2),
        "recuperacion_2021_pct": round(100 * p21 / p19, 2)}
    log(f"presencial 2019={p19:,} 2020={p20:,} ({100*(p20-p19)/p19:.2f}%) "
        f"2021={p21:,} ({100*p21/p19:.2f}% del nivel previo)")

    guardar_resultados("institucional", R)


if __name__ == "__main__":
    main()
