"""
s02_rasgos.py — Integración de fuentes, etiqueta y rasgos sin fuga de información.

La decisión central de este script es la VENTANA DE OBSERVACIÓN. Todos los
rasgos predictores se calculan únicamente sobre los N primeros periodos del
estudiante (por defecto N=2). Usar la trayectoria completa produce fuga de
información: variables como el nivel máximo alcanzado o el número total de
periodos cursados contienen el desenlace por construcción —quien cursó diez
periodos y llegó al décimo nivel se graduó— y un modelo entrenado con ellas
alcanza un área bajo la curva superior a 0.99 sin capacidad predictiva real.

El efecto de la ventana sobre el desempeño se reporta en s06_validacion.py:
AUC 0.843 con un periodo, 0.893 con dos, 0.922 con tres, 0.943 con cuatro. El
ascenso no refleja mejores modelos sino más desenlace incorporado.

Los rasgos de ventana llevan prefijo w_ para que sea imposible confundirlos con
las variables de trayectoria completa, que solo se usan en los descriptivos.

Entrada : data/derivado/panel.parquet, ingresantes.parquet
          data/crudo/DatosEgresoyReserva.csv   (estado de culminación)
          data/crudo/DatosAnalisis1.csv        (ficha socioeconómica)
Salida  : data/derivado/modelo.parquet         (población de modelamiento)
          resultados/tablas/rasgos.json

Uso: python src/s02_rasgos.py [--ventana N]
"""
import argparse
import numpy as np
import pandas as pd
from rutas import CRUDO, DERIVADO, exigir, guardar_resultados, log

COHORTE_MIN, COHORTE_MAX = 2013, 2018   # cohortes con >= 8 años de observación


def rasgos_ventana(panel, n):
    """Agrega los primeros n periodos de cada estudiante. Todo lleva prefijo w_."""
    w = panel[panel.orden <= n]
    g = w.groupby("Est_Id")
    r = g.agg(prom=("prom", "mean"),
              prom_min=("prom", "min"),
              cred=("Mtr_CredAprob", "sum"),
              desap=("Mtr_NAsigDesap", "sum"),
              aband=("Mtr_NAsigAband", "sum"),
              matric=("Mtr_NAsigMatric", "sum"),
              aprob=("Mtr_NAsigAprob", "sum"),
              res=("reserva", "sum"),
              nivel=("Mtr_Nivel", "max"),
              per_obs=("t", "size")).reset_index()
    r["tasa_aprob"] = r.aprob / r.matric.replace(0, np.nan)
    r["desap_x_per"] = r.desap / r.per_obs
    r["continuidad"] = (r.per_obs == n).astype(int)
    return r.rename(columns={c: "w_" + c for c in r.columns if c != "Est_Id"})


def main(ventana):
    exigir(DERIVADO / "panel.parquet", "Ejecute antes: python src/s01_panel.py")
    panel = pd.read_parquet(DERIVADO / "panel.parquet")
    ing = pd.read_parquet(DERIVADO / "ingresantes.parquet")
    ctl = {"ventana_periodos": ventana}

    # --- estado de culminación --------------------------------------------
    eg = pd.read_csv(CRUDO / "DatosEgresoyReserva.csv", encoding="latin-1",
                     sep=None, engine="python")
    eg = eg.drop_duplicates(subset="Codigo")
    eg["NoCulmino"] = (eg.Estado_Estudiante.astype(str).str.strip() == "No Terminó").astype(int)
    eg["anio_declarado"] = eg.Est_AnioIngr // 10

    d = ing.merge(eg[["Codigo", "NoCulmino", "anio_declarado"]],
                  left_on="Est_Id", right_on="Codigo", how="left")

    # --- validación del criterio de ingresante -----------------------------
    cruz = d.dropna(subset=["anio_declarado"])
    coincide = int((cruz.cohorte == cruz.anio_declarado).sum())
    ctl["validacion_ingresante"] = {
        "cruzados": int(len(cruz)), "coinciden": coincide,
        "pct": round(100 * coincide / max(len(cruz), 1), 2)}
    log(f"validación del criterio de ingresante: {coincide:,}/{len(cruz):,} "
        f"({100*coincide/max(len(cruz),1):.1f}%)")

    # --- ficha socioeconómica ----------------------------------------------
    soc = pd.read_csv(CRUDO / "DatosAnalisis1.csv", encoding="latin-1",
                      sep=None, engine="python").drop_duplicates(subset="Codigo")
    soc = soc[["Codigo", "IngresoFamiliarSoles", "Num_Contribuyentes", "Hogar", "Material"]]
    d = d.merge(soc, left_on="Est_Id", right_on="Codigo", how="left", suffixes=("", "_s"))
    d["tiene_ficha"] = d.IngresoFamiliarSoles.notna().astype(int)
    d["sin_ficha"] = 1 - d.tiene_ficha

    # --- rasgos de ventana ---------------------------------------------------
    d = d.merge(rasgos_ventana(panel, ventana), on="Est_Id", how="left")

    # --- población de modelamiento -----------------------------------------
    mod = d[(d.cohorte.between(COHORTE_MIN, COHORTE_MAX)) & d.NoCulmino.notna()].copy()
    mod["NoCulmino"] = mod.NoCulmino.astype(int)
    mod.to_parquet(DERIVADO / "modelo.parquet", index=False)

    ctl.update({
        "ingresantes": int(len(d)),
        "poblacion_modelamiento": int(len(mod)),
        "no_culminaron": int(mod.NoCulmino.sum()),
        "tasa_no_culminacion": round(100 * float(mod.NoCulmino.mean()), 2),
        "con_ficha": int(mod.tiene_ficha.sum()),
        "sin_ficha": int(mod.sin_ficha.sum()),
    })
    log(f"población de modelamiento: {len(mod):,} "
        f"(no culminan {100*mod.NoCulmino.mean():.2f}%)")
    log(f"con ficha {int(mod.tiene_ficha.sum()):,} / sin ficha {int(mod.sin_ficha.sum()):,}")
    guardar_resultados("rasgos", ctl)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ventana", type=int, default=2)
    main(ap.parse_args().ventana)
