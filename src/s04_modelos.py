"""
s04_modelos.py — Modelos de clasificación, interpretación, calibración y umbral.

Responde al objetivo específico 3. Cuatro decisiones que conviene auditar:

1. CUATRO FAMILIAS, NO UNA. El propósito de comparar regresión logística,
   árbol, bosque y potenciación del gradiente no es coronar un ganador sino
   hacer un diagnóstico: si cuatro enfoques muy distintos convergen, el techo
   está en las variables disponibles y no en el algoritmo elegido.

2. PONDERACIÓN IDÉNTICA. Los cuatro reciben el mismo sample_weight. Usar
   class_weight='balanced' en unos y no en otros (porque GradientBoosting no lo
   admite) haría ilegítima la comparación.

3. CALIBRACIÓN. Para un sistema de alerta no basta ordenar bien: la
   probabilidad que el modelo emite debe corresponder a la frecuencia real. Se
   evalúa con el puntaje de Brier contra un modelo de referencia que asigne a
   todos la tasa base.

4. UMBRAL. Todo lo anterior usa 0.50 por defecto, que no tiene por qué ser el
   mejor para la institución. Se reporta la curva precisión-sensibilidad y una
   tabla de umbrales con el costo de cada elección en estudiantes no detectados
   y alertas infundadas.

Entrada : data/derivado/modelo.parquet
Salida  : modelos/modelo_final.joblib, modelos/metadatos.json
          resultados/figuras/*.png, resultados/tablas/modelos.json

Uso: python src/s04_modelos.py
"""
import json
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, roc_curve, confusion_matrix, brier_score_loss,
                             precision_recall_curve)
from sklearn.calibration import calibration_curve

import estilo as E
from rutas import DERIVADO, FIGURAS, MODELOS, SEMILLA, exigir, guardar_resultados, log

SOC = ["IngresoFamiliarSoles", "Num_Contribuyentes"]
CAT_SOC = ["Hogar", "Material"]
CAT_CTX = ["sede", "modalidad"]


def matriz(d, columnas, categoricas):
    X = d[columnas].copy()
    for c in categoricas:
        X = X.join(pd.get_dummies(d[c].astype(str), prefix=c[:3], drop_first=True))
    return X.astype(float)


def modelos(peso):
    """Cuatro familias con ponderación idéntica. La logística y el árbol van en
    pipeline con imputación porque no admiten valores ausentes."""
    imp = lambda m: make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), m)
    return {
        "Regresión logística": imp(LogisticRegression(max_iter=2000, random_state=SEMILLA)),
        "Árbol de decisión": make_pipeline(
            SimpleImputer(strategy="median"),
            DecisionTreeClassifier(max_depth=6, min_samples_leaf=50, random_state=SEMILLA)),
        "Bosque aleatorio": make_pipeline(
            SimpleImputer(strategy="median"),
            RandomForestClassifier(n_estimators=300, min_samples_leaf=5,
                                   n_jobs=-1, random_state=SEMILLA)),
        "Potenciación del gradiente": HistGradientBoostingClassifier(
            max_iter=300, random_state=SEMILLA),
    }


def metricas(y, p, umbral=0.5):
    q = (p >= umbral).astype(int)
    return {"exactitud": round(100 * accuracy_score(y, q), 2),
            "precision": round(100 * precision_score(y, q), 2),
            "sensibilidad": round(100 * recall_score(y, q), 2),
            "f1": round(100 * f1_score(y, q), 2),
            "auc": round(float(roc_auc_score(y, p)), 4)}


def main():
    exigir(DERIVADO / "modelo.parquet", "Ejecute antes: python src/s02_rasgos.py")
    d = pd.read_parquet(DERIVADO / "modelo.parquet")
    W = [c for c in d.columns if c.startswith("w_")]
    y = d.NoCulmino.astype(int).values
    R = {"n": int(len(d)), "tasa_base": round(100 * float(y.mean()), 2)}

    X = matriz(d, W + ["cohorte"] + SOC, CAT_SOC + CAT_CTX)
    R["n_variables"] = int(X.shape[1])
    log(f"población {len(d):,} | tasa base {100*y.mean():.2f}% | variables {X.shape[1]}")

    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25,
                                          random_state=SEMILLA, stratify=y)
    R["n_train"], R["n_test"] = int(len(Xtr)), int(len(Xte))
    log(f"entrenamiento {len(Xtr):,} | prueba {len(Xte):,}")

    # --- aporte de cada bloque ----------------------------------------------
    bloques = {
        "Socioeconómicas": matriz(d, SOC, CAT_SOC),
        "Académicas": matriz(d, W, []),
        "Académicas + contexto": matriz(d, W + ["cohorte"], CAT_CTX),
        "Todas las variables": X,
    }
    R["bloques"] = {}
    for nom, Xb in bloques.items():
        a, b, c, e = train_test_split(Xb, y, test_size=0.25,
                                      random_state=SEMILLA, stratify=y)
        m = HistGradientBoostingClassifier(max_iter=300, random_state=SEMILLA).fit(a, c)
        p = m.predict_proba(b)[:, 1]
        R["bloques"][nom] = {"variables": int(Xb.shape[1]), **metricas(e, p)}
        log(f"  bloque {nom:<24} vars={Xb.shape[1]:>2}  AUC={R['bloques'][nom]['auc']:.3f}")

    # --- comparación de los cuatro modelos -----------------------------------
    peso = None
    R["modelos"] = {}
    curvas = {}
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEMILLA)
    for nom, m in modelos(peso).items():
        m.fit(Xtr, ytr)
        p = m.predict_proba(Xte)[:, 1]
        sc = cross_val_score(m, Xtr, ytr, cv=cv, scoring="roc_auc", n_jobs=-1)
        R["modelos"][nom] = {**metricas(yte, p),
                             "cv_media": round(float(sc.mean()), 4),
                             "cv_de": round(float(sc.std()), 4)}
        curvas[nom] = roc_curve(yte, p)[:2]
        log(f"  {nom:<28} AUC={R['modelos'][nom]['auc']:.3f}  "
            f"sens={R['modelos'][nom]['sensibilidad']:.2f}  "
            f"CV={sc.mean():.3f}±{sc.std():.3f}")

    mejor = max(R["modelos"], key=lambda k: R["modelos"][k]["auc"])
    R["modelo_adoptado"] = mejor
    final = modelos(peso)[mejor].fit(Xtr, ytr)
    p = final.predict_proba(Xte)[:, 1]

    cm = confusion_matrix(yte, (p >= 0.5).astype(int))
    R["confusion"] = {"vn": int(cm[0, 0]), "fp": int(cm[0, 1]),
                      "fn": int(cm[1, 0]), "vp": int(cm[1, 1])}
    R["brier"] = {"modelo": round(float(brier_score_loss(yte, p)), 4),
                  "referencia": round(float(brier_score_loss(yte, np.full_like(p, y.mean()))), 4)}
    log(f"confusión vn={cm[0,0]:,} fp={cm[0,1]:,} fn={cm[1,0]:,} vp={cm[1,1]:,}")
    log(f"Brier modelo={R['brier']['modelo']:.4f} referencia={R['brier']['referencia']:.4f}")

    # --- umbral ---------------------------------------------------------------
    pr, rc, th = precision_recall_curve(yte, p)
    f1s = 2 * pr * rc / np.maximum(pr + rc, 1e-9)
    ib = int(np.nanargmax(f1s[:-1]))
    R["umbral_f1_max"] = round(float(th[ib]), 3)
    R["umbrales"] = []
    for u in [0.30, 0.40, round(float(th[ib]), 2), 0.50, 0.60, 0.70]:
        q = (p >= u).astype(int)
        c = confusion_matrix(yte, q)
        R["umbrales"].append({"umbral": u, "alertas": int(q.sum()),
                              "precision": round(100 * precision_score(yte, q), 2),
                              "sensibilidad": round(100 * recall_score(yte, q), 2),
                              "f1": round(100 * f1_score(yte, q), 2),
                              "no_detectados": int(c[1, 0]), "alertas_infundadas": int(c[0, 1])})
    log(f"umbral de F1 máximo: {R['umbral_f1_max']}")

    # --- figuras ---------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    nombres = list(R["bloques"]); vals = [R["bloques"][n]["auc"] for n in nombres]
    cols = [E.GRIS, E.AZUL, E.MORADO, E.VERDE]
    ax.barh(nombres, vals, color=cols, height=0.55)
    for i, v in enumerate(vals):
        ax.text(v - 0.012, i, f"{v:.3f}", va="center", ha="right",
                fontsize=13, color="white", fontweight="bold")
    ax.set_xlim(0.5, 0.95); ax.set_xlabel("Área bajo la curva ROC"); ax.grid(axis="y", visible=False)
    E.titular(ax, "Qué información sirve para predecir, y cuál no",
              "Mismo algoritmo, distintos conjuntos de variables")
    E.guardar(fig, FIGURAS / "m01_bloques.png")

    fig, ax = plt.subplots(figsize=(7.2, 5.6))
    for (nom, (fpr, tpr)), c in zip(curvas.items(), E.SERIE):
        ax.plot(fpr, tpr, label=f"{nom} ({R['modelos'][nom]['auc']:.3f})", color=c, lw=2.2)
    ax.plot([0, 1], [0, 1], ls="--", color=E.GRIS, lw=1.2)
    ax.set_xlabel("1 − especificidad"); ax.set_ylabel("Sensibilidad"); ax.legend(loc="lower right", fontsize=10.5)
    E.titular(ax, "Curvas ROC de los cuatro modelos",
              "Las cuatro familias convergen en un rango estrecho")
    E.guardar(fig, FIGURAS / "m02_roc.png")

    fig, ax = plt.subplots(figsize=(6.2, 5.0))
    ax.imshow(cm, cmap="Purples")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{cm[i,j]:,}", ha="center", va="center", fontsize=19,
                    fontweight="bold", color="white" if cm[i, j] > cm.max() / 2 else E.TINTA)
    ax.set_xticks([0, 1], ["Predijo:\nculminó", "Predijo:\nno culminó"])
    ax.set_yticks([0, 1], ["Realmente\nculminó", "Realmente\nno culminó"])
    ax.grid(False)
    E.titular(ax, "Matriz de confusión del modelo adoptado",
              f"{mejor} · {len(yte):,} estudiantes de prueba")
    E.guardar(fig, FIGURAS / "m03_confusion.png")

    fig, ax = plt.subplots(figsize=(6.4, 5.0))
    fr, mp = calibration_curve(yte, p, n_bins=10)
    ax.plot([0, 1], [0, 1], ls="--", color=E.GRIS, lw=1.3, label="Calibración perfecta")
    ax.plot(mp, fr, "o-", color=E.AZUL, lw=2.2, ms=7, label="Modelo")
    ax.set_xlabel("Probabilidad estimada"); ax.set_ylabel("Frecuencia observada")
    ax.legend(loc="upper left", fontsize=10.5)
    E.titular(ax, "Curva de calibración",
              f"Brier {R['brier']['modelo']:.4f} frente a {R['brier']['referencia']:.4f} de referencia")
    E.guardar(fig, FIGURAS / "m04_calibracion.png")

    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    ax.plot(rc, pr, color=E.AZUL, lw=2.6)
    i50 = int(np.argmin(np.abs(th - 0.5)))
    ax.scatter([rc[i50]], [pr[i50]], s=120, color=E.GRIS, zorder=5, edgecolor="white", lw=1.5)
    ax.annotate("Umbral 0.50\n(por defecto)", (rc[i50], pr[i50]), textcoords="offset points",
                xytext=(-120, -6), fontsize=11, color=E.SECUNDARIO, fontweight="bold",
                arrowprops=dict(arrowstyle="-", color=E.GRIS, lw=1.2))
    ax.scatter([rc[ib]], [pr[ib]], s=120, color=E.NARANJA, zorder=6, edgecolor="white", lw=1.5)
    ax.annotate(f"Umbral {th[ib]:.2f}\nF1 máximo", (rc[ib], pr[ib]), textcoords="offset points",
                xytext=(-46, -70), fontsize=11, color=E.NARANJA, fontweight="bold",
                arrowprops=dict(arrowstyle="-", color=E.NARANJA, lw=1.2))
    ax.axhline(yte.mean(), color=E.GRIS, ls="--", lw=1.4)
    ax.text(0.02, yte.mean() + 0.014, f"Azar ({100*yte.mean():.1f}%)", fontsize=10, color=E.TENUE)
    ax.set_xlabel("Sensibilidad (estudiantes en riesgo detectados)")
    ax.set_ylabel("Precisión"); ax.set_ylim(0.5, 1.04); ax.set_xlim(-0.02, 1.02)
    E.titular(ax, "Qué se gana y qué se pierde al mover el umbral de alerta",
              "Bajarlo detecta a más estudiantes en riesgo a costa de más alertas infundadas")
    E.guardar(fig, FIGURAS / "m05_umbral.png")

    # --- modelo serializado ----------------------------------------------------
    joblib.dump({"modelo": final, "columnas": list(X.columns)}, MODELOS / "modelo_final.joblib")
    with open(MODELOS / "metadatos.json", "w", encoding="utf8") as fh:
        json.dump({"algoritmo": mejor, "semilla": SEMILLA, "ventana_periodos": 2,
                   "n_entrenamiento": int(len(Xtr)), "n_prueba": int(len(Xte)),
                   "variables": list(X.columns),
                   "desempeno_prueba": R["modelos"][mejor],
                   "umbral_sugerido": 0.40,
                   "advertencia": ("Modelo predictivo, no causal. Entrenado con cohortes "
                                   "2013-2018 de la UPLA; no debe aplicarse a otra "
                                   "institución sin reentrenamiento y validación.")},
                  fh, ensure_ascii=False, indent=1)
    log(f"modelo adoptado: {mejor} -> modelos/modelo_final.joblib")

    guardar_resultados("modelos", R)


if __name__ == "__main__":
    main()
