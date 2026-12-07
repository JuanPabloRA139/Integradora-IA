"""Genera las evidencias del reporte: un PNG por algoritmo/configuración de los
experimentos E1, E2 y E3, guardados en evidencias/ (esta carpeta SÍ se sube al repo).

Uso (desde la raíz del proyecto):  python tests/generar_evidencias.py

  E1 (efecto de ignorar pesos)  03_ponderado_no_dirigido.json  A→E   UCS, BFS, DFS
  E2 (efecto de la heurística)  08_grafo_heuristico.json       S→H   A*, UCS, Greedy
  E3 (búsqueda local)           14_hill_meseta.json            desde A, maximizar: 3 configuraciones de Hill Climbing
"""

import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from core import visualizacion as vis  # noqa: E402
from core.comparacion import ejecutar_experimento  # noqa: E402
from core.reglas import inferir, preguntas_necesarias  # noqa: E402
from core.validacion import analizar, cargar_json  # noqa: E402

SALIDA = RAIZ / "evidencias"

# experimento, archivo, respuestas del usuario (el resto con valores por defecto)
CASOS = [
    ("E1", "03_ponderado_no_dirigido.json", {"objetivo_usuario": "costo_minimo", "inicio": "A", "objetivo": "E"}),
    ("E2", "08_grafo_heuristico.json", {"objetivo_usuario": "costo_minimo", "inicio": "S", "objetivo": "H"}),
    ("E3", "14_hill_meseta.json", {"objetivo_usuario": "optimizar_hill", "inicio": "A", "objetivo": ""}),
]


def nombre_archivo(exp_id, etiqueta):
    limpio = etiqueta.replace("A*", "A_estrella").replace("≤", "max")
    limpio = re.sub(r"[^0-9A-Za-zÁÉÍÓÚáéíóúñÑ_]+", "_", limpio).strip("_")
    return f"{exp_id}_{limpio}.png"


def generar(exp_id, archivo, respuestas_usuario):
    datos, err = cargar_json((RAIZ / "ejemplos_json" / archivo).read_bytes())
    if err:
        raise SystemExit(f"{archivo}: {err}")
    hechos = analizar(datos)
    respuestas = {}
    for _ in range(10):  # preguntas progresivas, por rondas como en la interfaz
        pendientes = preguntas_necesarias(hechos, respuestas)
        if not pendientes:
            break
        for p in pendientes:
            respuestas[p["id"]] = respuestas_usuario.get(p["id"], p["defecto"])
    plan = inferir(hechos, respuestas, datos)
    if not plan["experimento"] or plan["experimento"]["id"] != exp_id:
        raise SystemExit(f"{archivo}: se esperaba {exp_id} y el motor eligió "
                         f"{plan['experimento'] and plan['experimento']['id']}")

    generados = []
    for etiqueta, res in ejecutar_experimento(plan, hechos).items():
        fig = vis.figura_resultado(res, hechos, plan["normalizado"])
        destino = SALIDA / nombre_archivo(exp_id, etiqueta)
        fig.savefig(destino, dpi=110, bbox_inches="tight")
        plt.close(fig)
        ruta = " → ".join(map(str, res.get("ruta") or [])) or "Sin camino"
        print(f"  {destino.name:<45} {res['terminacion']:<40} {ruta}")
        generados.append(destino)
    return generados


def main():
    SALIDA.mkdir(exist_ok=True)
    total = []
    for exp_id, archivo, respuestas in CASOS:
        print(f"{exp_id} — {archivo}")
        total += generar(exp_id, archivo, respuestas)
    print(f"\n{len(total)} figuras guardadas en {SALIDA}")
    return 0 if total and all(p.stat().st_size > 0 for p in total) else 1


if __name__ == "__main__":
    sys.exit(main())
