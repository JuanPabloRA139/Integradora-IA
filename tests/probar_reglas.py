"""Escenarios del sistema experto sobre los ejemplos 02, 03, 06, 08, 09 y 13.

Uso (desde la raíz del proyecto):  python tests/probar_reglas.py [-v]
  -v  imprime también reglas no activadas y la tabla de algoritmos
"""

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from core.algoritmos import ALGORITMOS, genetico  # noqa: E402
from core.reglas import inferir, preguntas_necesarias, respuestas_por_defecto  # noqa: E402
from core.validacion import analizar, cargar_json  # noqa: E402

VERBOSE = "-v" in sys.argv
checks = []


def cargar(nombre):
    datos, err = cargar_json((RAIZ / "ejemplos_json" / nombre).read_bytes())
    assert err is None, err
    return datos, analizar(datos)


def ids_preguntas(hechos, r):
    return [p["id"] for p in preguntas_necesarias(hechos, r)]


def ejecutar(plan, hechos):
    """Corre las ejecuciones del plan (en la app esto vivirá en comparacion.py)."""
    n = plan["normalizado"]
    salida = []
    for c in plan["ejecuciones"]:
        if c["algoritmo"] == "Genético":
            res = genetico(hechos["optimizacion"], **c["params"])
        else:
            res = ALGORITMOS[c["algoritmo"]](n["grafo"], n["inicio"], n["objetivo"], n["heuristica"], **c["params"])
        salida.append((c["etiqueta"], res))
    return salida


def mostrar(titulo, plan, hechos, ejecutar_plan=True):
    print(f"\n{'=' * 78}\n{titulo}")
    for r in plan["reglas_activadas"]:
        print(f"  [{r['id']:>3}] ({r['categoria']}) {r['condicion']}")
        print(f"        {r['conclusion']}")
    print(f"  Recomendados: {plan['algoritmos_recomendados']}   Contrastes: {plan['contrastes']}")
    for a, motivos in plan["descartados"].items():
        print(f"  Descartado {a}: {' | '.join(motivos)}")
    e = plan["experimento"]
    if e:
        print(f"  Experimento {e['id']} — {e['nombre']}")
        print(f"    Pregunta: {e['pregunta_experimental']}")
        print(f"    Hipótesis: {e['hipotesis']}")
        print(f"    Ejecuciones: {[c['etiqueta'] for c in plan['ejecuciones']]}")
    if plan["datos_faltantes"]:
        print(f"  Datos faltantes: {plan['datos_faltantes']}")
    if plan["admisibilidad"]:
        a = plan["admisibilidad"]
        print(f"  h(n): admisible={a['admisible']} consistente={a['consistente']} "
              f"{a['violaciones_admisibilidad'] + a['violaciones_consistencia']}")
    if VERBOSE:
        for f in plan["evaluacion_algoritmos"]:
            print(f"    {f['algoritmo']:<14} compatible={f['compatible']!s:<5} {f['compatibilidad']:<50} "
                  f"pertinencia={f['pertinencia']} | utilidad={f['utilidad_hipotesis']}")
        print("  No activadas:", ", ".join(r["id"] for r in plan["reglas_no_activadas"]))
    resultados = {}
    if ejecutar_plan and plan["listo_para_ejecutar"]:
        print("  --- Resultados")
        for etiqueta, res in ejecutar(plan, hechos):
            ruta = " → ".join(map(str, res["ruta"])) if res["ruta"] else "Sin camino"
            extra = f" mejor_valor={res.get('mejor_valor')}" if "mejor_valor" in res else ""
            print(f"    {etiqueta:<32} costo={res['costo_total']} expandidos={res['nodos_expandidos']}"
                  f"{extra} [{res['terminacion']}]  {ruta}")
            resultados[etiqueta] = res
    return resultados


def activadas(plan):
    return {r["id"] for r in plan["reglas_activadas"]}


def check(texto, ok):
    checks.append((texto, bool(ok)))


# ---------------------------------------------------------------------------
# Preguntas progresivas
# ---------------------------------------------------------------------------
print("PREGUNTAS PROGRESIVAS")
_, h09 = cargar("09_arbol_no_dirigido_hill.json")
p0 = ids_preguntas(h09, {})
p_hill = ids_preguntas(h09, {"objetivo_usuario": "optimizar_hill", "inicio": "A", "objetivo": ""})
p_pasos = ids_preguntas(h09, {"objetivo_usuario": "pocos_pasos", "inicio": "A", "objetivo": "G"})
print("  09 sin respuestas:", p0)
print("  09 optimizar_hill:", p_hill)
print("  09 pocos_pasos:   ", p_pasos)
check("Sin respuestas solo se pregunta objetivo, inicio y objetivo", p0 == ["objetivo_usuario", "inicio", "objetivo"])
check("optimizar_hill pregunta modo/laterales/reinicios/iteraciones", {"modo", "permitir_laterales", "max_reinicios", "max_iteraciones"} <= set(p_hill))
check("pocos_pasos NO pregunta max/min ni h(n)", not {"modo", "cargar_heuristica", "heuristica_texto"} & set(p_pasos))
check("laterales=True agrega max_laterales",
      "max_laterales" in ids_preguntas(h09, {"objetivo_usuario": "optimizar_hill", "permitir_laterales": True}))

_, h02 = cargar("02_grafo_simple_dirigido.json")
check("02 (no recíproco) pregunta la dirección", "direccion" in ids_preguntas(h02, {}))
check("09 (recíproco) NO pregunta la dirección", "direccion" not in p0)

_, h03 = cargar("03_ponderado_no_dirigido.json")
p03 = ids_preguntas(h03, {"objetivo_usuario": "costo_minimo", "inicio": "A", "objetivo": "E"})
p03b = ids_preguntas(h03, {"objetivo_usuario": "costo_minimo", "inicio": "A", "objetivo": "E", "cargar_heuristica": True})
print("  03 costo_minimo:", p03, "| con cargar_heuristica=True:", p03b)
check("Sin h(n) y objetivo de costo: pregunta si desea cargarla", "cargar_heuristica" in p03)
check("Si responde que sí, pide el JSON de h(n)", "heuristica_texto" in p03b)
check("03 pocos_pasos con costos: pregunta prioridad",
      "prioridad_costos" in ids_preguntas(h03, {"objetivo_usuario": "pocos_pasos"}))

datos06, h06 = cargar("06_laberinto_con_salida.json")
p06 = preguntas_necesarias(h06, {"objetivo_usuario": "evaluar_heuristica", "inicio": "0,2", "objetivo": "4,4"})
err_pared = next((p["error"] for p in p06 if p["id"] == "inicio"), None)
print("  06 inicio en pared:", err_pared)
print("  06 preguntas:", [p["id"] for p in p06])
check("Laberinto: inicio en pared se rechaza", err_pared and "pared" in err_pared)
check("Laberinto: pregunta movimientos y costo, NO h(n)",
      {"movimientos", "costo_movimiento"} <= {p["id"] for p in p06} and "cargar_heuristica" not in {p["id"] for p in p06})

_, h13 = cargar("13_optimizacion_genetico.json")
p13 = ids_preguntas(h13, {})
print("  13:", p13)
check("Optimización: solo modo y parámetros del genético", p13 == ["modo", "tam_poblacion", "generaciones", "prob_mutacion", "semilla"])

# ---------------------------------------------------------------------------
# Escenarios de inferencia
# ---------------------------------------------------------------------------
datos03, _ = cargar("03_ponderado_no_dirigido.json")
r = respuestas_por_defecto(h03, {"objetivo_usuario": "costo_minimo", "inicio": "A", "objetivo": "E"})
plan = inferir(h03, r, datos03)
res = mostrar("E-1  03 ponderado | costo_minimo A→E sin heurística", plan, h03)
check("03 costo_minimo: activa R2 y R12 → E1", {"R2", "R12"} <= activadas(plan) and plan["experimento"]["id"] == "E1")
check("03 E1: UCS costo 7 < BFS costo 8 (hipótesis)", res["UCS"]["costo_total"] == 7 and res["BFS"]["costo_total"] == 8)

r = respuestas_por_defecto(h03, {"objetivo_usuario": "pocos_pasos", "inicio": "A", "objetivo": "E", "prioridad_costos": "minimizar_costo"})
plan = inferir(h03, r, datos03)
mostrar("E-2  03 | pocos_pasos pero prioridad = minimizar_costo", plan, h03, ejecutar_plan=False)
check("Prioridad minimizar_costo activa R4 y elige E1", "R4" in activadas(plan) and plan["experimento"]["id"] == "E1")

r = respuestas_por_defecto(h03, {"objetivo_usuario": "pocos_pasos", "inicio": "A", "objetivo": "E", "prioridad_costos": "comparar_exploracion"})
plan = inferir(h03, r, datos03)
check("Prioridad comparar_exploracion → R5 y E5", "R5" in activadas(plan) and "R4" not in activadas(plan) and plan["experimento"]["id"] == "E5")

r = {"objetivo_usuario": "costo_minimo", "inicio": "A", "objetivo": "E", "cargar_heuristica": True,
     "heuristica_texto": '{"A": 6, "B": 1, "C": 4, "D": 2, "E": 0}'}
plan = inferir(h03, r, datos03)
res = mostrar("E-3  03 | costo_minimo con h(n) cargada por el usuario (admisible)", plan, h03)
check("h cargada admisible → R1 y R19 → E2 con A*", {"R1", "R19"} <= activadas(plan) and plan["experimento"]["id"] == "E2")
check("Plan con A* incluye explicación g/h/f", plan["explicacion_a_estrella"] and "f(n) = g(n) + h(n)" in plan["explicacion_a_estrella"])

r["heuristica_texto"] = '{"A": 9, "B": 1, "C": 4, "D": 2, "E": 0}'
plan = inferir(h03, r, datos03)
mostrar("E-4  03 | h(n) cargada NO admisible (h(A)=9 > 7)", plan, h03, ejecutar_plan=False)
check("h no admisible → R20", "R20" in activadas(plan) and not plan["admisibilidad"]["admisible"])

r = respuestas_por_defecto(h06, {"objetivo_usuario": "evaluar_heuristica", "inicio": "0,0", "objetivo": "4,4"})
plan = inferir(h06, r, datos06)
res = mostrar("E-5  06 laberinto | evaluar_heuristica (0,0)→(4,4)", plan, h06)
check("Laberinto: Manhattan automática (R18), R3 → E2", {"R18", "R3"} <= activadas(plan) and plan["experimento"]["id"] == "E2")
check("Laberinto E2: A* expande ≤ UCS con el mismo costo",
      res["A*"]["costo_total"] == res["UCS"]["costo_total"] and res["A*"]["nodos_expandidos"] <= res["UCS"]["nodos_expandidos"])

datos07, h07 = cargar("07_laberinto_sin_salida.json")
plan = inferir(h07, respuestas_por_defecto(h07, {"objetivo_usuario": "pocos_pasos"}), datos07)
mostrar("E-6  07 laberinto sin salida | pocos_pasos", plan, h07)
check("07: R21 avisa objetivo inalcanzable", "R21" in activadas(plan))

datos08, h08 = cargar("08_grafo_heuristico.json")
r = respuestas_por_defecto(h08, {"objetivo_usuario": "costo_minimo", "inicio": "S", "objetivo": "H"})
plan = inferir(h08, r, datos08)
res = mostrar("E-7  08 heurístico | costo_minimo S→H", plan, h08)
check("08: R1 + R19 + R22 → E2 con A*, UCS, Greedy",
      {"R1", "R19", "R22"} <= activadas(plan) and [c["algoritmo"] for c in plan["ejecuciones"]] == ["A*", "UCS", "Greedy"])
check("08: h admisible y consistente", plan["admisibilidad"]["admisible"] and plan["admisibilidad"]["consistente"])
check("08 E2: A* = UCS = 9, Greedy = 11", res["A*"]["costo_total"] == res["UCS"]["costo_total"] == 9 and res["Greedy"]["costo_total"] == 11)

r = respuestas_por_defecto(h08, {"objetivo_usuario": "costo_minimo", "inicio": "S", "objetivo": "D"})
plan = inferir(h08, r, datos08)
mostrar("E-8  08 | costo_minimo S→D (h fue calculada para H)", plan, h08)
check("Objetivo distinto: R13 descarta Greedy/A*, R2 → UCS (E1)",
      {"R13", "R2"} <= activadas(plan) and "A*" in plan["descartados"] and plan["experimento"]["id"] == "E1")

r = respuestas_por_defecto(h08, {"objetivo_usuario": "evaluar_heuristica", "inicio": "S", "objetivo": "D"})
plan = inferir(h08, r, datos08)
check("evaluar_heuristica sin h usable → alternativa R10", "R10" in activadas(plan) and plan["experimento"]["id"] == "E1")

datos09, _ = cargar("09_arbol_no_dirigido_hill.json")
r = respuestas_por_defecto(h09, {"objetivo_usuario": "optimizar_hill", "inicio": "A", "objetivo": ""})
plan = inferir(h09, r, datos09)
res = mostrar("E-9  09 árbol | optimizar_hill desde A (maximizar)", plan, h09)
check("09: R7 → E3 con 3 configuraciones de Hill Climbing", "R7" in activadas(plan) and len(plan["ejecuciones"]) == 3)
check("09: búsqueda de rutas no seleccionada para Hill", "Hill Climbing" in plan["algoritmos_recomendados"])

datos14, h14 = cargar("14_hill_meseta.json")
r = respuestas_por_defecto(h14, {"objetivo_usuario": "optimizar_hill", "inicio": "A", "objetivo": "", "max_reinicios": 4})
plan = inferir(h14, r, datos14)
res = mostrar("E-9b 14 meseta | optimizar_hill desde A (maximizar)", plan, h14)
vals = [res[c["etiqueta"]]["mejor_valor"] for c in plan["ejecuciones"]]
check("14 E3: sin laterales < con laterales ≤ con reinicios (mejor valor)", vals[0] < vals[1] <= vals[2])
check("14 E3: sin laterales termina en meseta", res[plan["ejecuciones"][0]["etiqueta"]]["terminacion"] == "meseta")
check("09/14: R12 ya no pide h(n) en Hill Climbing", not any("h(n)" in d for d in plan["datos_faltantes"]))

datos13, _ = cargar("13_optimizacion_genetico.json")
plan = inferir(h13, respuestas_por_defecto(h13), datos13)
res = mostrar("E-10 13 optimización | genético vs Hill Climbing", plan, h13)
check("13: R8 + R17 → E4", {"R8", "R17"} <= activadas(plan) and plan["experimento"]["id"] == "E4")
check("13 E4: HC=9 (local), genético=12 (global)",
      res["Hill Climbing"]["mejor_valor"] == 9 and res["Genético"]["mejor_valor"] == 12)

# Respuestas incompletas → plan no listo
plan = inferir(h03, {"objetivo_usuario": "costo_minimo"}, datos03)
check("Sin inicio/objetivo el plan no está listo y lista datos faltantes",
      not plan["listo_para_ejecutar"] and plan["datos_faltantes"])

print(f"\n{'=' * 78}\nVERIFICACIONES")
for texto, ok in checks:
    print(f"  {'OK   ' if ok else 'FALLO'} {texto}")
fallos = sum(not ok for _, ok in checks)
print(f"\n{len(checks) - fallos}/{len(checks)} verificaciones OK")
sys.exit(1 if fallos else 0)
