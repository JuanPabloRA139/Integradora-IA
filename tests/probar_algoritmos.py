"""Corre los algoritmos sobre los ejemplos 03, 05, 06, 07, 08 (más Hill Climbing
sobre los árboles 09/10 y el genético sobre el 13) y verifica resultados clave.

Uso (desde la raíz del proyecto):  python tests/probar_algoritmos.py [-v]
  -v  imprime también la tabla de traza de cada algoritmo
"""

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from core.algoritmos import ALGORITMOS, genetico, hill_climbing, normalizar  # noqa: E402
from core.validacion import analizar, cargar_json  # noqa: E402

VERBOSE = "-v" in sys.argv
BUSQUEDA = ["BFS", "DFS", "UCS", "Greedy", "A*"]

# (archivo, opciones de normalizar, algoritmos)
CASOS = [
    ("03_ponderado_no_dirigido.json", {"inicio": "A", "objetivo": "E"}, ["BFS", "DFS", "UCS"]),
    ("05_dirigido_con_ciclo.json", {"inicio": "A", "objetivo": "F"}, ["BFS", "DFS", "UCS"]),
    ("06_laberinto_con_salida.json", {"inicio": (0, 0), "objetivo": (4, 4)}, BUSQUEDA),
    ("06_laberinto_con_salida.json", {"inicio": (0, 0), "objetivo": (4, 4), "movimientos": 8}, BUSQUEDA),
    ("07_laberinto_sin_salida.json", {"inicio": (0, 0), "objetivo": (4, 4)}, BUSQUEDA),
    ("08_grafo_heuristico.json", {"inicio": "S", "objetivo": "H"}, BUSQUEDA),
]


def cargar(nombre):
    datos, error = cargar_json((RAIZ / "ejemplos_json" / nombre).read_bytes())
    assert error is None, error
    return datos, analizar(datos)


def imprimir(r):
    ruta = " → ".join(map(str, r["ruta"])) if r["ruta"] else "Sin camino"
    print(f"  {r['algoritmo']:<14} ruta: {ruta}")
    print(f"  {'':<14} costo={r['costo_total']}  longitud={r['longitud']}  expandidos={r['nodos_expandidos']}"
          f"  iter={r['iteraciones']}  {r['tiempo_ms']:.3f} ms  {r['memoria_kb']:.1f} KB  [{r['terminacion']}]")
    print(f"  {'':<14} orden: {', '.join(map(str, r['orden_expansion']))}")
    if r.get("error"):
        print(f"  {'':<14} ERROR: {r['error']}")
    if VERBOSE:
        for fila in r["traza"]:
            print("      ", fila)


def main():
    resultados = {}
    for nombre, opciones, algs in CASOS:
        datos, hechos = cargar(nombre)
        norm = normalizar(datos, hechos, opciones)
        assert not norm["errores"], norm["errores"]
        print(f"\n=== {nombre}  {opciones}")
        for n in norm["notas"]:
            print(f"  nota: {n}")
        for a in algs:
            r = ALGORITMOS[a](norm["grafo"], norm["inicio"], norm["objetivo"], norm["heuristica"])
            imprimir(r)
            resultados[(nombre, opciones.get("movimientos", 4), a)] = r

    # Hill Climbing sobre los árboles (números = evaluación local f(A,B))
    for nombre in ("09_arbol_no_dirigido_hill.json", "10_arbol_dirigido_hill.json"):
        datos, hechos = cargar(nombre)
        norm = normalizar(datos, hechos, {})
        print(f"\n=== {nombre} (Hill Climbing)")
        for modo in ("maximizar", "minimizar"):
            r = hill_climbing(norm["grafo"], "A", None, modo=modo)
            print(f"  -- {modo}, sin objetivo")
            imprimir(r)
            resultados[(nombre, modo)] = r
        r = hill_climbing(norm["grafo"], "A", "F", modo="maximizar", max_reinicios=5, semilla=1)
        print("  -- maximizar, objetivo F, hasta 5 reinicios (semilla 1)")
        imprimir(r)
        for fila in r["traza"]:
            print("      ", fila)
        resultados[(nombre, "objetivo F")] = r

    # Genético + Hill Climbing sobre el mismo problema de optimización
    datos, hechos = cargar("13_optimizacion_genetico.json")
    print("\n=== 13_optimizacion_genetico.json")
    r = genetico(hechos["optimizacion"], modo="maximizar", semilla=0)
    print(f"  Genético: mejor x={r['mejor_estado']} valor={r['mejor_valor']} evaluaciones={r['evaluaciones']}"
          f" [{r['terminacion']}]")
    norm = normalizar(datos, hechos, {})
    rh = hill_climbing(norm["grafo"], "0", None, modo="maximizar")
    print(f"  Hill Climbing desde x=0: mejor x={rh['mejor_estado']} valor={rh['mejor_valor']} [{rh['terminacion']}]")
    resultados["genetico"], resultados["hill_opt"] = r, rh

    # ---------------- verificaciones ----------------
    R = resultados
    checks = [
        ("08: UCS y A* mismo costo óptimo 9",
         R[("08_grafo_heuristico.json", 4, "UCS")]["costo_total"] == 9 == R[("08_grafo_heuristico.json", 4, "A*")]["costo_total"]),
        ("08: Greedy da S-B-E-H costo 11", R[("08_grafo_heuristico.json", 4, "Greedy")]["ruta"] == ["S", "B", "E", "H"]),
        ("08: A* expande ≤ nodos que UCS",
         R[("08_grafo_heuristico.json", 4, "A*")]["nodos_expandidos"] <= R[("08_grafo_heuristico.json", 4, "UCS")]["nodos_expandidos"]),
        ("03: BFS A-B-E (costo 8) vs UCS A-C-D-E (costo 7)",
         R[("03_ponderado_no_dirigido.json", 4, "BFS")]["costo_total"] == 8 and R[("03_ponderado_no_dirigido.json", 4, "UCS")]["costo_total"] == 7),
        ("05: ciclo no causa bucle, todos llegan a F",
         all(R[("05_dirigido_con_ciclo.json", 4, a)]["exito"] for a in ["BFS", "DFS", "UCS"])),
        ("06: laberinto 4 dir, BFS/UCS/A* 8 movimientos",
         all(R[("06_laberinto_con_salida.json", 4, a)]["longitud"] == 8 for a in ["BFS", "UCS", "A*"])),
        ("07: todos reportan 'sin camino'",
         all(R[("07_laberinto_sin_salida.json", 4, a)]["terminacion"] == "sin camino"
             and R[("07_laberinto_sin_salida.json", 4, a)]["ruta"] is None for a in BUSQUEDA)),
        ("09: HC maximizar A→C→G", R[("09_arbol_no_dirigido_hill.json", "maximizar")]["ruta"] == ["A", "C", "G"]),
        ("09: HC minimizar A→B→D", R[("09_arbol_no_dirigido_hill.json", "minimizar")]["ruta"] == ["A", "B", "D"]),
        ("13: genético encuentra x=8 (12)", R["genetico"]["mejor_valor"] == 12),
        ("13: HC desde x=0 se queda en óptimo local x=3 (9)", R["hill_opt"]["mejor_estado"] == "3"),
    ]
    print("\n=== Verificaciones")
    for texto, ok in checks:
        print(f"  {'OK   ' if ok else 'FALLO'} {texto}")
    fallos = sum(not ok for _, ok in checks)
    print(f"\n{len(checks) - fallos}/{len(checks)} verificaciones OK")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
