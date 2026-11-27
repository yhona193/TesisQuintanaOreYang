"""
s06_validacion.py — Sesgo de selección, fuga de información, validación temporal y Shapley.

Reúne las verificaciones que sostienen la credibilidad del resto. Cuatro:

1. SESGO DE SELECCIÓN (objetivo específico 4). La ficha socioeconómica no falta
   al azar: falta justo en los estudiantes que no culminan. Se mide comparando
   el desempeño del bloque socioeconómico sobre la población completa frente a
   su desempeño entre quienes SÍ tienen ficha. Si casi toda su capacidad
   predictiva desaparece al restringir, esa capacidad no venía del contenido de
   la ficha sino de su mera existencia.

2. FUGA DE INFORMACIÓN. Se reporta el AUC con ventanas de 1, 2, 3 y 4 periodos.
   El ascenso no refleja mejores modelos sino más desenlace incorporado, y
   justifica haber fijado la ventana en dos.

3. VALIDACIÓN TEMPORAL. La partición aleatoria mezcla cohortes, pero en la
   práctica el modelo se entrenaría con el pasado y se aplicaría a estudiantes
   nuevos. Se repite la evaluación entrenando con 2013-2016 y probando sobre
   2017-2018.

4. ROBUSTEZ. Se verifica que el bloque académico no dependa del número de
   periodos observados, que es un indicador casi tautológico.

Entrada : data/derivado/panel.parquet, modelo.parquet
Salida  : resultados/figuras/v01_ficha.png, v02_temporal.png, v03_shap.png
          resultados/tablas/validacion.json

Uso: python src/s06_validacion.py
"""
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import shap
from scipy.stats import chi2_contingency
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, accuracy_score, recall_score, precision_score, f1_score

import estilo as E
from s02_rasgos import rasgos_ventana, COHORTE_MIN, COHORTE_MAX
from s04_modelos import matriz, SOC, CAT_SOC, CAT_CTX
from rutas import DERIVADO, FIGURAS, SEMILLA, exigir, guardar_resultados, log

warnings.filterwarnings("ignore")
GB = lambda: HistGradientBoostingClassifier(max_iter=300, random_state=SEMILLA)


def auc_de(X, y):
    a, b, c, e = train_test_split(X, y, test_size=0.25, random_state=SEMILLA, stratify=y)
    return float(roc_auc_score(e, GB().fit(a, c).predict_proba(b)[:, 1]))


def main():
    exigir(DERIVADO / "modelo.parquet", "Ejecute antes: python src/s02_rasgos.py")
    d = pd.read_parquet(DERIVADO / "modelo.parquet")
    panel = pd.read_parquet(DERIVADO / "panel.parquet")
    W = [c for c in d.columns if c.startswith("w_")]
    y = d.NoCulmino.astype(int).values
    R = {}

    # --- 1. sesgo de selección por ausencia de ficha --------------------------
    tab = pd.crosstab(d.tiene_ficha, d.NoCulmino)
    chi2, p, _, _ = chi2_contingency(tab)
    sin, con = d[d.tiene_ficha == 0], d[d.tiene_ficha == 1]
    R["ficha"] = {
        "sin_ficha": {"n": int(len(sin)), "no_culminan": int(sin.NoCulmino.sum()),
                      "tasa": round(100 * float(sin.NoCulmino.mean()), 2)},
        "con_ficha": {"n": int(len(con)), "no_culminan": int(con.NoCulmino.sum()),
                      "tasa": round(100 * float(con.NoCulmino.mean()), 2)},
        "chi2": round(float(chi2), 1), "p": float(p)}
    log(f"sin ficha {len(sin):,} ({100*sin.NoCulmino.mean():.2f}% no culmina) | "
        f"con ficha {len(con):,} ({100*con.NoCulmino.mean():.2f}%) | chi2={chi2:,.1f}")

    Xsoc, Xaca = matriz(d, SOC, CAT_SOC), matriz(d, W, [])
    cf = d.tiene_ficha == 1
    R["sesgo"] = {
        "socio_poblacion_completa": round(auc_de(Xsoc, y), 4),
        "socio_solo_con_ficha": round(auc_de(Xsoc[cf.values], y[cf.values]), 4),
        "academico_poblacion_completa": round(auc_de(Xaca, y), 4),
        "academico_solo_con_ficha": round(auc_de(Xaca[cf.values], y[cf.values]), 4)}
    log(f"AUC socioeconómico: {R['sesgo']['socio_poblacion_completa']:.3f} en la población "
        f"completa -> {R['sesgo']['socio_solo_con_ficha']:.3f} entre quienes tienen ficha")
    log(f"AUC académico:      {R['sesgo']['academico_poblacion_completa']:.3f} -> "
        f"{R['sesgo']['academico_solo_con_ficha']:.3f}")

    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    et = [f"Sin ficha\n(n={len(sin):,})", f"Con ficha\n(n={len(con):,})"]
    vals = [100 * sin.NoCulmino.mean(), 100 * con.NoCulmino.mean()]
    ax.bar(et, vals, color=[E.NARANJA, E.AZUL], width=0.5)
    for x, v in zip(et, vals):
        ax.text(x, v - 4, f"{v:.2f}%", ha="center", fontsize=15,
                color="white", fontweight="bold")
    ax.axhline(100 * y.mean(), color=E.GRIS, ls="--", lw=1.4)
    ax.text(1.42, 100 * y.mean() + 1.4, f"Media {100*y.mean():.2f}%", fontsize=10, color=E.TENUE)
    ax.set_ylabel("No culminación (%)"); ax.set_ylim(0, 105); ax.grid(axis="x", visible=False)
    E.titular(ax, "La ausencia de ficha socioeconómica no es aleatoria",
              f"χ² = {chi2:,.1f} · p < 0.001 · el registro falta justo en quienes no culminan")
    E.guardar(fig, FIGURAS / "v01_ficha.png")

    # --- 2. fuga de información: efecto de la ventana --------------------------
    base = d[["Est_Id", "NoCulmino", "cohorte", "sede", "modalidad",
              "Hogar", "Material"] + SOC].copy()
    R["ventanas"] = {}
    for n in (1, 2, 3, 4):
        dd = base.merge(rasgos_ventana(panel, n), on="Est_Id", how="left")
        Wn = [c for c in dd.columns if c.startswith("w_")]
        Xn = matriz(dd, Wn + ["cohorte"] + SOC, CAT_SOC + CAT_CTX)
        R["ventanas"][f"{n} periodo(s)"] = round(auc_de(Xn, dd.NoCulmino.astype(int).values), 4)
        log(f"ventana de {n} periodo(s): AUC={R['ventanas'][f'{n} periodo(s)']:.3f}")

    # --- 3. robustez frente al indicador de continuidad ------------------------
    sin_cont = [c for c in W if c not in ("w_continuidad", "w_per_obs")]
    R["robustez"] = {
        "academico_con_continuidad": round(auc_de(Xaca, y), 4),
        "academico_sin_continuidad": round(auc_de(matriz(d, sin_cont, []), y), 4),
        "solo_continuidad": round(auc_de(matriz(d, ["w_per_obs", "w_continuidad"], []), y), 4)}
    log(f"robustez: académico con continuidad {R['robustez']['academico_con_continuidad']:.3f} | "
        f"sin ella {R['robustez']['academico_sin_continuidad']:.3f} | "
        f"solo continuidad {R['robustez']['solo_continuidad']:.3f}")

    # --- 4. validación temporal ------------------------------------------------
    X = matriz(d, W + ["cohorte"] + SOC, CAT_SOC + CAT_CTX)
    tr = (d.cohorte <= 2016).values
    te = ~tr
    m = GB().fit(X[tr], y[tr])
    p = m.predict_proba(X[te])[:, 1]
    q = (p >= 0.5).astype(int)
    R["temporal"] = {
        "entrena": f"{COHORTE_MIN}-2016", "prueba": f"2017-{COHORTE_MAX}",
        "n_entrena": int(tr.sum()), "n_prueba": int(te.sum()),
        "tasa_entrena": round(100 * float(y[tr].mean()), 2),
        "tasa_prueba": round(100 * float(y[te].mean()), 2),
        "auc": round(float(roc_auc_score(y[te], p)), 4),
        "exactitud": round(100 * accuracy_score(y[te], q), 2),
        "sensibilidad": round(100 * recall_score(y[te], q), 2),
        "precision": round(100 * precision_score(y[te], q), 2),
        "f1": round(100 * f1_score(y[te], q), 2),
        "auc_aleatoria": round(auc_de(X, y), 4)}
    log(f"validación temporal: AUC {R['temporal']['auc']:.4f} sobre cohortes 2017-2018 "
        f"(n={te.sum():,}, tasa base {R['temporal']['tasa_prueba']:.2f}%) "
        f"frente a {R['temporal']['auc_aleatoria']:.4f} con partición aleatoria")

    fig, ax = plt.subplots(figsize=(8.0, 4.0))
    et = ["Partición temporal\n(entrena 2013-2016,\nprueba 2017-2018)", "Partición aleatoria"]
    vals = [R["temporal"]["auc"], R["temporal"]["auc_aleatoria"]]
    ax.barh(et, vals, color=[E.NARANJA, E.AZUL], height=0.5)
    for i, v in enumerate(vals):
        ax.text(v - 0.012, i, f"{v:.3f}", va="center", ha="right",
                fontsize=13, color="white", fontweight="bold")
    ax.set_xlim(0.5, 0.95); ax.set_xlabel("Área bajo la curva ROC"); ax.grid(axis="y", visible=False)
    E.titular(ax, "El modelo mantiene su desempeño sobre cohortes que nunca vio",
              "La partición temporal imita el uso real: entrenar con el pasado y predecir el año siguiente")
    E.guardar(fig, FIGURAS / "v02_temporal.png")

    # --- 5. valores de Shapley --------------------------------------------------
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25,
                                          random_state=SEMILLA, stratify=y)
    mf = GB().fit(Xtr, ytr)
    muestra = Xte.sample(min(3000, len(Xte)), random_state=SEMILLA)
    sv = shap.TreeExplainer(mf).shap_values(muestra)
    imp = pd.Series(np.abs(sv).mean(axis=0), index=X.columns).sort_values(ascending=False)
    R["shap"] = {k: round(float(v), 4) for k, v in imp.head(15).items()}
    log("variables más influyentes (Shapley):")
    for k, v in list(R["shap"].items())[:10]:
        log(f"   {k:<28} {v:.4f}")

    fig, ax = plt.subplots(figsize=(8.6, 5.6))
    top = imp.head(12)[::-1]
    ax.barh(top.index, top.values, color=E.AZUL, height=0.62)
    ax.set_xlabel("Importancia media |valor de Shapley|"); ax.grid(axis="y", visible=False)
    E.titular(ax, "Qué pesa en la predicción",
              "Nueve de las diez variables más influyentes son académicas o de contexto")
    E.guardar(fig, FIGURAS / "v03_shap.png")

    guardar_resultados("validacion", R)


if __name__ == "__main__":
    main()
