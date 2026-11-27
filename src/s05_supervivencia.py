"""
s05_supervivencia.py — Kaplan-Meier, Cox y verificación de riesgos proporcionales.

Responde a la parte del objetivo específico 2 que pregunta CUÁNDO abandona
quien abandona, algo que un clasificador no contesta.

Dos advertencias metodológicas:

1. FUGA DE INFORMACIÓN, OTRA VEZ. La primera estimación de este modelo usaba
   covariables de la trayectoria completa (promedio medio de todos los
   periodos) y producía razones de riesgo de dirección implausible. Aquí se
   emplean únicamente covariables de la ventana inicial, igual que en s04.

2. SUPUESTO DE RIESGOS PROPORCIONALES. La prueba de Schoenfeld lo rechaza para
   las seis covariables. Hay que decir lo que eso significa y lo que no: con
   28,000 observaciones el test detecta desviaciones mínimas y rechaza casi
   siempre. Para comprobar si las conclusiones aguantan se reestima
   estratificando por modalidad; las razones de riesgo quedan prácticamente
   iguales, de modo que la violación es estadística y no sustantiva.

Entrada : data/derivado/modelo.parquet
Salida  : resultados/figuras/s01_km_modalidad.png, s02_km_promedio.png
          resultados/tablas/supervivencia.json

Uso: python src/s05_supervivencia.py
"""
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from lifelines import CoxPHFitter, KaplanMeierFitter
from lifelines.statistics import proportional_hazard_test

import estilo as E
from rutas import DERIVADO, FIGURAS, exigir, guardar_resultados, log

warnings.filterwarnings("ignore")
COVAR = ["w_prom", "w_tasa_aprob", "w_desap", "w_res", "cohorte", "presencial"]
ETIQUETA = {"w_prom": "Promedio ponderado inicial",
            "w_tasa_aprob": "Tasa de aprobación inicial",
            "w_desap": "Asignaturas desaprobadas",
            "w_res": "Reservas de matrícula",
            "cohorte": "Cohorte de ingreso (desde 2013)",
            "presencial": "Modalidad presencial"}
TRAMOS = [(0, 11, "0 a 11"), (11, 13, "más de 11 a 13"),
          (13, 15, "más de 13 a 15"), (15, 20.01, "más de 15 a 20")]


def main():
    exigir(DERIVADO / "modelo.parquet", "Ejecute antes: python src/s02_rasgos.py")
    d = pd.read_parquet(DERIVADO / "modelo.parquet").copy()
    d["dur"] = d.n_per.clip(lower=1)
    d["evt"] = d.NoCulmino.astype(int)
    d["presencial"] = (pd.to_numeric(d.modalidad, errors="coerce") == 1).astype(int)
    R = {}

    # --- Kaplan-Meier por modalidad ------------------------------------------
    fig, ax = plt.subplots(figsize=(7.6, 5.0))
    nombres = {1: "Presencial", 6: "A distancia", 7: "Semipresencial"}
    R["km_modalidad"] = {}
    for (cod, nom), c in zip(nombres.items(), E.SERIE):
        s = d[pd.to_numeric(d.modalidad, errors="coerce") == cod]
        if len(s) < 100:
            continue
        km = KaplanMeierFitter().fit(s.dur, s.evt, label=f"{nom} (n={len(s):,})")
        km.plot_survival_function(ax=ax, color=c, lw=2.3, ci_alpha=0.10)
        R["km_modalidad"][nom] = {"n": int(len(s)),
                                  "mediana": float(km.median_survival_time_)}
    ax.set_xlabel("Periodos académicos cursados"); ax.set_ylabel("Proporción que permanece")
    ax.set_xlim(1, 14); ax.legend(fontsize=10.5)
    E.titular(ax, "Permanencia por modalidad de estudio",
              "Método de Kaplan-Meier · la diferencia mezcla el efecto de la modalidad "
              "con el perfil de quienes la eligen")
    E.guardar(fig, FIGURAS / "s01_km_modalidad.png")

    # --- Kaplan-Meier por tramo de rendimiento --------------------------------
    fig, ax = plt.subplots(figsize=(7.6, 5.0))
    R["km_promedio"] = {}
    for (lo, hi, nom), c in zip(TRAMOS, E.SERIE):
        s = d[(d.w_prom > lo) & (d.w_prom <= hi)]
        if len(s) < 100:
            continue
        km = KaplanMeierFitter().fit(s.dur, s.evt, label=f"{nom} (n={len(s):,})")
        km.plot_survival_function(ax=ax, color=c, lw=2.3, ci_alpha=0.10)
        R["km_promedio"][nom] = {"n": int(len(s)), "mediana": float(km.median_survival_time_)}
    ax.set_xlabel("Periodos académicos cursados"); ax.set_ylabel("Proporción que permanece")
    ax.set_xlim(1, 14); ax.legend(fontsize=10.5)
    E.titular(ax, "Permanencia por tramo de promedio ponderado inicial",
              "La caída de los tramos bajos ocurre en los dos primeros años: "
              "la ventana de intervención es corta")
    E.guardar(fig, FIGURAS / "s02_km_promedio.png")

    # --- Cox -------------------------------------------------------------------
    S = d[COVAR + ["dur", "evt"]].dropna().copy()
    S["cohorte"] = S.cohorte - 2013
    cph = CoxPHFitter().fit(S, "dur", "evt")
    R["cox"] = {"n": int(len(S)), "concordancia": round(float(cph.concordance_index_), 4),
                "coef": {}}
    for c in COVAR:
        ic = cph.confidence_intervals_.loc[c]
        R["cox"]["coef"][ETIQUETA[c]] = {
            "hr": round(float(np.exp(cph.params_[c])), 4),
            "ic_inf": round(float(np.exp(ic.iloc[0])), 4),
            "ic_sup": round(float(np.exp(ic.iloc[1])), 4),
            "p": float(cph.summary.loc[c, "p"])}
    log(f"Cox n={len(S):,} concordancia={cph.concordance_index_:.4f}")
    for k, v in R["cox"]["coef"].items():
        log(f"   {k:<34} HR={v['hr']:.4f} [{v['ic_inf']:.3f}–{v['ic_sup']:.3f}]")

    # --- supuesto de riesgos proporcionales ------------------------------------
    ph = proportional_hazard_test(cph, S, time_transform="rank").summary.reset_index()
    col = "index" if "index" in ph.columns else ph.columns[0]
    R["schoenfeld"] = {ETIQUETA.get(str(r[col]), str(r[col])): {
        "chi2": round(float(r["test_statistic"]), 2), "p": float(r["p"])}
        for _, r in ph.iterrows()}
    log("prueba de Schoenfeld (rechaza = el supuesto no se cumple):")
    for k, v in R["schoenfeld"].items():
        log(f"   {k:<34} chi2={v['chi2']:>8.2f}  p={v['p']:.2e}")

    # --- modelo estratificado por modalidad -------------------------------------
    cph2 = CoxPHFitter().fit(S, "dur", "evt", strata=["presencial"])
    R["cox_estratificado"] = {
        "concordancia": round(float(cph2.concordance_index_), 4),
        "coef": {ETIQUETA[c]: round(float(np.exp(cph2.params_[c])), 4)
                 for c in COVAR if c != "presencial"}}
    log(f"Cox estratificado por modalidad: concordancia={cph2.concordance_index_:.4f}")
    for k, v in R["cox_estratificado"]["coef"].items():
        log(f"   {k:<34} HR={v:.4f}")

    guardar_resultados("supervivencia", R)


if __name__ == "__main__":
    main()
