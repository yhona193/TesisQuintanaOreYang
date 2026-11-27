"""
rutas.py — Rutas del proyecto y utilidades comunes.

Centralizar las rutas aquí evita rutas absolutas dispersas por los scripts y
permite que el repositorio funcione en cualquier máquina sin editar nada.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CRUDO = RAIZ / "data" / "crudo"
DERIVADO = RAIZ / "data" / "derivado"
AGREGADO = RAIZ / "data" / "agregado"
SINTETICO = RAIZ / "data" / "sintetico"
MODELOS = RAIZ / "modelos"
FIGURAS = RAIZ / "resultados" / "figuras"
TABLAS = RAIZ / "resultados" / "tablas"

for _d in (DERIVADO, AGREGADO, SINTETICO, MODELOS, FIGURAS, TABLAS):
    _d.mkdir(parents=True, exist_ok=True)

SEMILLA = 42  # fija en todo el proyecto para que los resultados sean reproducibles


def log(msg):
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


def guardar_resultados(nombre, datos):
    """Guarda un diccionario de resultados en resultados/tablas/<nombre>.json."""
    destino = TABLAS / f"{nombre}.json"
    with open(destino, "w", encoding="utf8") as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=1, default=str)
    log(f"  -> {destino.relative_to(RAIZ)}")
    return destino


def cargar_resultados(nombre):
    with open(TABLAS / f"{nombre}.json", encoding="utf8") as fh:
        return json.load(fh)


def exigir(ruta, pista):
    """Falla con un mensaje claro si falta un insumo, en vez de un traceback."""
    if not Path(ruta).exists():
        sys.exit(f"ERROR: falta {ruta}\n       {pista}")
    return ruta
