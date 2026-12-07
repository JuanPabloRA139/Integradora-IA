"""Módulos 3 y 4: preguntas dinámicas y sistema experto (reglas IF–THEN).

Flujo:
    hechos = validacion.analizar(datos)
    preguntas_necesarias(hechos, respuestas)  -> lo que falta preguntar
    plan = inferir(hechos, respuestas, datos) -> reglas activadas, recomendación,
                                                descartes, experimento y ejecuciones

La "memoria de trabajo" (ctx) combina hechos detectados + respuestas del
usuario + hechos derivados (heurística usable, admisibilidad, alcanzabilidad).
Las reglas se evalúan sobre ctx y son datos explícitos (lista REGLAS), así que
la interfaz puede mostrarlas tal cual.
"""

import heapq
import json

from core.algoritmos import coords, normalizar

ALGS_BUSQUEDA = ["BFS", "DFS", "UCS", "Greedy", "A*"]
SEMILLA_HILL = 1  # reproducibilidad de los reinicios de Hill Climbing
TODOS = ALGS_BUSQUEDA + ["Hill Climbing", "Genético"]

OBJETIVOS = {
    "pocos_pasos": "Camino de pocos pasos (mínimo de aristas)",
    "costo_minimo": "Camino de menor costo total",
    "explorar": "Comparar estrategias de exploración",
    "evaluar_heuristica": "Evaluar el efecto de una heurística h(n)",
    "optimizar_hill": "Optimizar con Hill Climbing (evaluación local de movimientos)",
}


# ===========================================================================
# 1) Preguntas dinámicas (Módulo 3)
# ===========================================================================
def _p(id_, texto, tipo, motivo, opciones=None, etiquetas=None, defecto=None, minimo=None, maximo=None):
    return {"id": id_, "texto": texto, "tipo": tipo, "opciones": opciones or [],
            "etiquetas": etiquetas or {}, "defecto": defecto, "motivo": motivo,
            "min": minimo, "max": maximo, "error": None}


def _sub(hechos):
    return hechos.get("subtipo_grafo", hechos.get("tipo"))


def _es_grafo(hechos):
    return hechos.get("tipo") in ("lista_simple", "ponderado", "heuristico")


def _tiene_costos(hechos):
    return _es_grafo(hechos) and _sub(hechos) == "ponderado"


def preguntas_aplicables(hechos, respuestas):
    """Todas las preguntas pertinentes dadas las respuestas actuales (en orden).

    Son progresivas: algunas solo aparecen cuando otra ya fue respondida.
    """
    r = respuestas or {}
    t = hechos.get("tipo")
    ps = []
    if not hechos.get("valido"):
        return ps

    # --- Optimización: solo dirección de la optimización y parámetros base del genético
    if t == "optimizacion":
        motivo = "Esquema de optimización detectado (sección 4.5)."
        ps.append(_p("modo", "¿Maximizar o minimizar la función objetivo?", "select", motivo,
                     ["maximizar", "minimizar"], defecto="maximizar"))
        ps.append(_p("tam_poblacion", "Tamaño de población del genético", "número", motivo, defecto=10, minimo=2))
        ps.append(_p("generaciones", "Número de generaciones", "número", motivo, defecto=30, minimo=1))
        ps.append(_p("prob_mutacion", "Probabilidad de mutación por bit (0–1)", "número", motivo,
                     defecto=0.1, minimo=0, maximo=1))
        ps.append(_p("semilla", "Semilla aleatoria (reproducibilidad)", "número", motivo, defecto=0, minimo=0))
        return ps

    # --- Siempre (grafo/laberinto): objetivo del usuario, inicio y objetivo
    opciones_obj = ["pocos_pasos", "costo_minimo", "explorar", "evaluar_heuristica"]
    if _tiene_costos(hechos):
        opciones_obj.append("optimizar_hill")
    ps.append(_p("objetivo_usuario", "¿Qué buscas?", "select",
                 "Grafo/árbol o laberinto: se necesita el objetivo del usuario.",
                 opciones_obj, OBJETIVOS,
                 defecto="costo_minimo" if (_tiene_costos(hechos) or hechos.get("tipo") == "heuristico") else "pocos_pasos"))
    obj_usuario = r.get("objetivo_usuario")

    if t == "laberinto":
        lab = hechos["laberinto"]
        rango = f"fila 0–{lab['filas'] - 1}, columna 0–{lab['columnas'] - 1}"
        ps.append(_p("inicio", f"Celda de inicio (fila,col; {rango})", "texto",
                     "Laberinto: el inicio se da como coordenadas y no puede ser pared.", defecto="0,0"))
        ps.append(_p("objetivo", f"Celda objetivo (fila,col; {rango})", "texto",
                     "Laberinto: el objetivo se da como coordenadas y no puede ser pared.",
                     defecto=f"{lab['filas'] - 1},{lab['columnas'] - 1}"))
        ps.append(_p("movimientos", "Movimientos válidos", "select",
                     "Laberinto: se deben declarar los movimientos autorizados.",
                     [4, 8], {4: "4 direcciones (↑↓←→)", 8: "8 direcciones (con diagonales)"}, defecto=4))
        ps.append(_p("costo_movimiento", "Costo por movimiento", "número",
                     "Laberinto: se debe declarar el costo de cada movimiento.", defecto=1, minimo=0.001))
    else:
        nodos = hechos["nodos"]
        ps.append(_p("inicio", "Nodo inicial", "select", "Se necesita el nodo de inicio.", nodos,
                     defecto=hechos.get("raiz") or nodos[0]))
        if obj_usuario == "optimizar_hill":
            ps.append(_p("objetivo", "Nodo objetivo (opcional: Hill Climbing puede buscar solo el mejor valor)",
                         "select", "Hill Climbing: el objetivo es opcional.", [""] + nodos,
                         {"": "(sin objetivo)"}, defecto=""))
        else:
            ps.append(_p("objetivo", "Nodo objetivo", "select", "Se necesita el nodo objetivo.", nodos,
                         defecto=hechos.get("objetivo_sugerido") if isinstance(hechos.get("objetivo_sugerido"), str)
                         else nodos[-1]))
        # Dirección: no se puede confirmar si las conexiones no son recíprocas
        if not hechos.get("es_reciproco"):
            ps.append(_p("direccion", "Las conexiones no son recíprocas. ¿El grafo es dirigido?", "select",
                         "No se puede confirmar la intención dirigido/no dirigido con los datos.",
                         ["dirigido", "no_dirigido"],
                         {"dirigido": "Dirigido (respetar flechas)",
                          "no_dirigido": "No dirigido (agregar aristas inversas)"}, defecto="dirigido"))

    if obj_usuario is None:
        return ps  # lo demás depende del objetivo

    # --- Costos presentes y objetivo que no es de costo
    if _tiene_costos(hechos) and obj_usuario in ("pocos_pasos", "explorar"):
        ps.append(_p("prioridad_costos", "Hay costos en las aristas. ¿Cuál es la prioridad?", "select",
                     "Costos presentes con un objetivo que no es de costo.",
                     ["comparar_exploracion", "minimizar_costo"],
                     {"comparar_exploracion": "Comparar estrategias de exploración (ignorar pesos)",
                      "minimizar_costo": "Minimizar el costo total"}, defecto="comparar_exploracion"))

    # --- Heurística ausente (en laberinto se calcula sola, no se pregunta)
    if (_es_grafo(hechos) and obj_usuario in ("costo_minimo", "evaluar_heuristica")
            and not hechos.get("tiene_heuristica")):
        ps.append(_p("cargar_heuristica", "No hay h(n) completa para Greedy/A*. ¿Dispones de h(n) respecto al destino?",
                     "bool", "Heurística ausente y el objetivo puede usar búsqueda informada.", defecto=False))
        if r.get("cargar_heuristica"):
            ps.append(_p("heuristica_texto", 'Escribe h(n) como JSON, ej. {"A": 3, "B": 0}', "texto",
                         "El usuario indicó que dispone de h(n).", defecto=""))

    # --- Hill Climbing: solo si es el objetivo
    if obj_usuario == "optimizar_hill":
        motivo = "Objetivo = Hill Climbing."
        ps.append(_p("modo", "¿Maximizar o minimizar la evaluación f(A,B)?", "select", motivo,
                     ["maximizar", "minimizar"], defecto="maximizar"))
        ps.append(_p("permitir_laterales", "¿Permitir movimientos laterales (valor igual)?", "bool", motivo, defecto=True))
        if r.get("permitir_laterales"):
            ps.append(_p("max_laterales", "Máximo de laterales consecutivos", "número",
                         "Se permitieron movimientos laterales.", defecto=3, minimo=0))
        ps.append(_p("max_reinicios", "Límite de reinicios aleatorios", "número", motivo, defecto=3, minimo=0))
        ps.append(_p("max_iteraciones", "Límite de iteraciones", "número", motivo, defecto=100, minimo=1))
        # Semilla por defecto = 1: con 3 reinicios encuentra la rama C→H (9) del ejemplo 14 (ver ejemplos_json/README.md)
        ps.append(_p("semilla", "Semilla para los reinicios (reproducibilidad)", "número", motivo,
                     defecto=SEMILLA_HILL, minimo=0))
    return ps


def _parse_celda(valor):
    f, c = str(valor).strip().strip("()").split(",")
    return int(f), int(c)


def parse_heuristica(texto):
    """Devuelve (dict, error)."""
    try:
        h = json.loads(texto) if isinstance(texto, str) else texto
    except json.JSONDecodeError as e:
        return None, f"h(n) no es JSON válido: {e.msg} (columna {e.colno})."
    if not isinstance(h, dict) or not h:
        return None, 'h(n) debe ser un objeto como {"A": 3, "B": 0}.'
    malos = [k for k, v in h.items() if isinstance(v, bool) or not isinstance(v, (int, float))]
    if malos:
        return None, "Valores no numéricos en h(n) para: " + ", ".join(malos)
    return h, None


def validar_respuesta(hechos, pregunta, valor):
    """Devuelve un mensaje de error o None si la respuesta es aceptable."""
    pid, t = pregunta["id"], hechos.get("tipo")
    if pid in ("inicio", "objetivo") and t == "laberinto":
        try:
            f, c = _parse_celda(valor)
        except (ValueError, TypeError):
            return "Escribe la celda como fila,col (ej. 0,0)."
        lab = hechos["laberinto"]
        if not (0 <= f < lab["filas"] and 0 <= c < lab["columnas"]):
            return f"La celda ({f},{c}) está fuera del laberinto."
        if lab["matriz"][f][c] != 0:
            return f"La celda ({f},{c}) es una pared; elige una celda libre (0)."
        return None
    if pregunta["tipo"] == "select" and pregunta["opciones"] and valor not in pregunta["opciones"]:
        return f"Opción no válida: {valor!r}."
    if pregunta["tipo"] == "número":
        try:
            x = float(valor)
        except (TypeError, ValueError):
            return "Debe ser un número."
        if pregunta["min"] is not None and x < pregunta["min"]:
            return f"Debe ser ≥ {pregunta['min']}."
        if pregunta["max"] is not None and x > pregunta["max"]:
            return f"Debe ser ≤ {pregunta['max']}."
    if pid == "heuristica_texto":
        h, err = parse_heuristica(valor)
        if err:
            return err
        faltan = [n for n in hechos["nodos"] if n not in h]
        if faltan:
            return "Falta h(n) para: " + ", ".join(faltan)
    return None


def _respondida(r, pid):
    return pid in r and r[pid] is not None and not (r[pid] == "" and pid != "objetivo")


def preguntas_necesarias(hechos, respuestas_actuales):
    """Preguntas pendientes: aplicables y sin respuesta (o con respuesta inválida,
    en cuyo caso traen el campo 'error')."""
    r = respuestas_actuales or {}
    pendientes = []
    for p in preguntas_aplicables(hechos, r):
        if not _respondida(r, p["id"]):
            pendientes.append(p)
            continue
        err = validar_respuesta(hechos, p, r[p["id"]])
        if err:
            p["error"] = err
            pendientes.append(p)
    return pendientes


def respuestas_por_defecto(hechos, respuestas=None):
    """Completa iterativamente con los valores por defecto (útil para pruebas)."""
    r = dict(respuestas or {})
    for _ in range(10):
        nuevas = {p["id"]: p["defecto"] for p in preguntas_necesarias(hechos, r)
                  if p["id"] not in r and p["defecto"] is not None}
        if not nuevas:
            break
        r.update(nuevas)
    return r


# ===========================================================================
# Admisibilidad y consistencia de h(n)
# ===========================================================================
def costos_reales_al_objetivo(grafo, objetivo):
    """h*(n): costo mínimo real de n al objetivo (Dijkstra sobre el grafo invertido)."""
    inverso = {n: {} for n in grafo}
    for u, vecinos in grafo.items():
        for v, c in vecinos.items():
            inverso[v][u] = c
    dist = {objetivo: 0}
    heap = [(0, objetivo)]
    while heap:
        d, n = heapq.heappop(heap)
        if d > dist[n]:
            continue
        for v, c in inverso[n].items():
            if d + c < dist.get(v, float("inf")):
                dist[v] = d + c
                heapq.heappush(heap, (d + c, v))
    return dist


def verificar_admisibilidad(grafo, heuristica, objetivo):
    """Compara h(n) contra el costo real h*(n) y revisa la consistencia.

    admisible : h(n) <= h*(n) para todo n que puede llegar al objetivo
    consistente: h(u) <= c(u,v) + h(v) para toda arista y h(objetivo) = 0
    """
    reales = costos_reales_al_objetivo(grafo, objetivo)
    tabla, viol_adm, viol_cons = [], [], []
    for n in grafo:
        h, hr = heuristica.get(n), reales.get(n)
        ok = hr is None or (h is not None and h <= hr + 1e-9)
        tabla.append({"nodo": n, "h(n)": h, "h*(n) real": "∞ (no llega)" if hr is None else hr,
                      "admisible": "sí" if ok else "NO"})
        if not ok:
            viol_adm.append(f"h({n})={h} > h*({n})={hr}")
    for u, vecinos in grafo.items():
        for v, c in vecinos.items():
            if heuristica[u] > c + heuristica[v] + 1e-9:
                viol_cons.append(f"h({u})={heuristica[u]} > c({u},{v})={c} + h({v})={heuristica[v]}")
    h_obj = heuristica.get(objetivo)
    if h_obj != 0:
        viol_cons.append(f"h({objetivo})={h_obj} ≠ 0")
    return {"admisible": not viol_adm, "consistente": not viol_cons, "tabla": tabla,
            "violaciones_admisibilidad": viol_adm, "violaciones_consistencia": viol_cons}


def _alcanzable(grafo, inicio, objetivo):
    vistos, pila = {inicio}, [inicio]
    while pila:
        n = pila.pop()
        if n == objetivo:
            return True
        for v in grafo[n]:
            if v not in vistos:
                vistos.add(v)
                pila.append(v)
    return False


# ===========================================================================
# Memoria de trabajo
# ===========================================================================
def memoria_trabajo(hechos, respuestas, datos=None):
    """Construye ctx (hechos + respuestas + hechos derivados) y el problema normalizado."""
    r = respuestas or {}
    t = hechos.get("tipo")
    ctx = {
        "tipo": t, "subtipo": _sub(hechos),
        "es_laberinto": t == "laberinto", "es_optimizacion": t == "optimizacion",
        "es_grafo": _es_grafo(hechos),
        "objetivo_usuario": r.get("objetivo_usuario"),
        "prioridad_costos": r.get("prioridad_costos"),
        "tiene_costos": _tiene_costos(hechos),
        "pesos_no_negativos": bool(hechos.get("costos_no_negativos")) or t in ("laberinto", "optimizacion"),
        "es_reciproco": hechos.get("es_reciproco"),
        "dirigido": None, "inicio": None, "objetivo": None,
        "tiene_heuristica": False, "heuristica_origen": None, "h_objetivo_cero": None,
        "heuristica_usable": False, "h_admisible": None, "h_consistente": None,
        "objetivo_alcanzable": None, "evaluaciones_variadas": False,
    }
    ctx["es_busqueda"] = ctx["es_grafo"] or ctx["es_laberinto"]
    norm = None
    if not hechos.get("valido"):
        return ctx, norm

    opciones = {}
    if ctx["es_grafo"]:
        ctx["dirigido"] = (r.get("direccion", "dirigido") == "dirigido") if not hechos.get("es_reciproco") else False
        opciones["no_dirigido"] = r.get("direccion") == "no_dirigido"
        opciones["inicio"] = r.get("inicio")
        opciones["objetivo"] = r.get("objetivo") or None
    elif ctx["es_laberinto"]:
        opciones["movimientos"] = int(r.get("movimientos", 4))
        costo = float(r.get("costo_movimiento", 1))
        opciones["costo_movimiento"] = int(costo) if costo.is_integer() else costo
        for k in ("inicio", "objetivo"):
            try:
                opciones[k] = _parse_celda(r[k]) if r.get(k) else None
            except (ValueError, TypeError):
                opciones[k] = None
    norm = normalizar(datos, hechos, opciones)
    if norm["errores"] or norm["grafo"] is None:
        return ctx, norm

    grafo = norm["grafo"]
    if ctx["es_optimizacion"]:
        # Hill Climbing del experimento E4 arranca en el extremo inferior del dominio
        norm["inicio"] = str(hechos["optimizacion"]["xs"][0])
    ctx["inicio"], ctx["objetivo"] = norm["inicio"], norm["objetivo"]
    costos = {c for vs in grafo.values() for c in vs.values()}
    ctx["evaluaciones_variadas"] = len(costos) > 1

    # Heurística: archivo, cargada por el usuario o calculada (laberinto)
    if r.get("cargar_heuristica") and r.get("heuristica_texto"):
        h, err = parse_heuristica(r["heuristica_texto"])
        if not err and all(n in h for n in grafo):
            norm["heuristica"] = {n: h[n] for n in grafo}
            ctx["heuristica_origen"] = "cargada por el usuario"
    elif ctx["es_laberinto"] and norm["heuristica"]:
        ctx["heuristica_origen"] = "Chebyshev" if opciones["movimientos"] == 8 else "Manhattan"
    elif norm["heuristica"] and hechos.get("tiene_heuristica"):
        ctx["heuristica_origen"] = "archivo JSON"
    h = norm["heuristica"] if ctx["heuristica_origen"] else None
    ctx["tiene_heuristica"] = h is not None

    obj = ctx["objetivo"]
    if h is not None and obj in grafo:
        ctx["h_objetivo_cero"] = h.get(obj) == 0
        ctx["heuristica_usable"] = ctx["h_objetivo_cero"]
        adm = verificar_admisibilidad(grafo, h, obj)
        norm["admisibilidad"] = adm
        ctx["h_admisible"], ctx["h_consistente"] = adm["admisible"], adm["consistente"]
    if ctx["inicio"] in grafo and obj in grafo:
        ctx["objetivo_alcanzable"] = _alcanzable(grafo, ctx["inicio"], obj)
    return ctx, norm


# ===========================================================================
# 2) Base de conocimiento: reglas IF–THEN
# ===========================================================================
# categoria: recomendacion | alternativa | descarte | advertencia | aviso
# papel: utilidad de cada algoritmo para contrastar la hipótesis
REGLAS = [
    # ----------------------- Recomendación -----------------------
    {
        "id": "R1", "nombre": "Costo mínimo con heurística admisible", "categoria": "recomendacion",
        "condicion": lambda c: c["objetivo_usuario"] == "costo_minimo" and c["pesos_no_negativos"] and c["heuristica_usable"],
        "condicion_texto": "SI objetivo = costo_minimo Y pesos_no_negativos Y heuristica_usable",
        "conclusion_texto": "ENTONCES recomendar A*; contrastar UCS y Greedy; explicar g(n), h(n) y f(n)=g(n)+h(n).",
        "recomendar": ["A*"], "contrastar": ["UCS", "Greedy"], "descartar": {}, "experimento": "E2",
        "papel": {"A*": "Candidato a ruta óptima con menos expansiones (usa g y h).",
                  "UCS": "Referencia de costo óptimo sin heurística: A* debe igualar su costo.",
                  "Greedy": "Muestra qué pasa si se usa solo h(n): menos expansiones pero sin garantía de óptimo."},
    },
    {
        "id": "R2", "nombre": "Costo mínimo sin heurística", "categoria": "recomendacion",
        "condicion": lambda c: c["objetivo_usuario"] == "costo_minimo" and c["pesos_no_negativos"] and not c["heuristica_usable"],
        "condicion_texto": "SI objetivo = costo_minimo Y pesos_no_negativos Y NO heuristica_usable",
        "conclusion_texto": "ENTONCES recomendar UCS; contrastar BFS y DFS para observar el efecto de ignorar pesos.",
        "recomendar": ["UCS"], "contrastar": ["BFS", "DFS"], "descartar": {}, "experimento": "E1",
        "papel": {"UCS": "Expande por g(n) creciente: garantiza costo mínimo con pesos ≥ 0.",
                  "BFS": "Minimiza aristas, no costo: evidencia el efecto de ignorar pesos.",
                  "DFS": "Sin criterio de costo ni de profundidad: puede dar rutas largas/caras."},
    },
    {
        "id": "R3", "nombre": "Evaluar heurística (Greedy vs A*)", "categoria": "recomendacion",
        "condicion": lambda c: c["objetivo_usuario"] == "evaluar_heuristica" and c["heuristica_usable"],
        "condicion_texto": "SI objetivo = evaluar_heuristica Y heuristica_usable",
        "conclusion_texto": "ENTONCES recomendar Greedy (explora primero el menor h(n)); contrastar A* (y UCS como referencia) por calidad de ruta y expansiones.",
        "recomendar": ["Greedy"], "contrastar": ["A*", "UCS"], "descartar": {}, "experimento": "E2",
        "papel": {"Greedy": "Usa solo h(n): mide cuánto acelera la heurística.",
                  "A*": "Usa g+h: mide si se conserva la optimalidad.",
                  "UCS": "Sin heurística (h=0): línea base de expansiones y costo óptimo."},
    },
    {
        "id": "R4", "nombre": "Prioridad declarada: minimizar costo", "categoria": "recomendacion",
        "condicion": lambda c: (c["objetivo_usuario"] in ("pocos_pasos", "explorar") and c["tiene_costos"]
                                and c["prioridad_costos"] == "minimizar_costo" and c["pesos_no_negativos"]),
        "condicion_texto": "SI objetivo ∈ {pocos_pasos, explorar} Y tiene_costos Y prioridad = minimizar_costo Y pesos_no_negativos",
        "conclusion_texto": "ENTONCES recomendar UCS; contrastar BFS/DFS: menos pasos no implica menor costo.",
        "recomendar": ["UCS"], "contrastar": ["BFS", "DFS"], "descartar": {}, "experimento": "E1",
        "papel": {"UCS": "Optimiza el costo que el usuario priorizó.",
                  "BFS": "Optimiza pasos: contraste directo pasos vs. costo.",
                  "DFS": "Exploración en profundidad sin criterio de costo."},
    },
    {
        "id": "R5", "nombre": "Mínimo número de aristas", "categoria": "recomendacion",
        "condicion": lambda c: c["objetivo_usuario"] == "pocos_pasos" and c["es_busqueda"],
        "condicion_texto": "SI objetivo = pocos_pasos Y problema de rutas",
        "conclusion_texto": "ENTONCES recomendar BFS (garantiza mínimo de aristas); contrastar DFS por orden y expansión.",
        "recomendar": ["BFS"], "contrastar": ["DFS"], "descartar": {}, "experimento": "E5",
        "papel": {"BFS": "Explora por niveles: primera llegada = menos aristas.",
                  "DFS": "Mismo problema, orden de expansión en profundidad."},
    },
    {
        "id": "R6", "nombre": "Comparar estrategias de exploración", "categoria": "recomendacion",
        "condicion": lambda c: c["objetivo_usuario"] == "explorar" and c["es_busqueda"],
        "condicion_texto": "SI objetivo = explorar Y problema de rutas",
        "conclusion_texto": "ENTONCES ejecutar BFS y DFS y comparar orden de expansión, frontera y nodos expandidos.",
        "recomendar": ["BFS", "DFS"], "contrastar": [], "descartar": {}, "experimento": "E5",
        "papel": {"BFS": "Frontera como cola (FIFO).", "DFS": "Frontera como pila (LIFO)."},
    },
    {
        "id": "R7", "nombre": "Optimización de valor local sobre transiciones", "categoria": "recomendacion",
        "condicion": lambda c: c["objetivo_usuario"] == "optimizar_hill" and c["evaluaciones_variadas"],
        "condicion_texto": "SI objetivo = optimizar_hill Y las aristas tienen evaluaciones f(A,B) distintas",
        "conclusion_texto": "ENTONCES recomendar Hill Climbing; contrastar sin laterales / con laterales / con reinicios y documentar el alcance (óptimo local).",
        "recomendar": ["Hill Climbing"], "contrastar": [], "descartar": {}, "experimento": "E3",
        "papel": {"Hill Climbing": "Tres configuraciones del mismo algoritmo sobre el mismo grafo y el mismo inicio."},
    },
    {
        "id": "R8", "nombre": "Optimización con población de soluciones", "categoria": "recomendacion",
        "condicion": lambda c: c["es_optimizacion"],
        "condicion_texto": "SI tipo = optimizacion (dominio + valores_objetivo)",
        "conclusion_texto": "ENTONCES recomendar Algoritmo Genético; contrastar Hill Climbing porque ambos optimizan la MISMA función objetivo.",
        "recomendar": ["Genético"], "contrastar": ["Hill Climbing"], "descartar": {}, "experimento": "E4",
        "papel": {"Genético": "Búsqueda poblacional: puede escapar de óptimos locales.",
                  "Hill Climbing": "Búsqueda local sobre x vecinos (x±paso) con la misma función."},
    },
    # ----------------------- Alternativas -----------------------
    {
        "id": "R9", "nombre": "Costo mínimo imposible con pesos negativos", "categoria": "alternativa",
        "condicion": lambda c: c["objetivo_usuario"] == "costo_minimo" and not c["pesos_no_negativos"],
        "condicion_texto": "SI objetivo = costo_minimo Y NO pesos_no_negativos",
        "conclusion_texto": "ENTONCES no se puede garantizar el costo mínimo con UCS/A*; alternativa: BFS y DFS reportando el costo de la ruta (sin garantía) y corregir los pesos.",
        "recomendar": ["BFS"], "contrastar": ["DFS"], "descartar": {}, "experimento": "E5",
        "papel": {"BFS": "Alternativa válida: encuentra una ruta (mínimo de aristas).",
                  "DFS": "Contraste de exploración."},
    },
    {
        "id": "R10", "nombre": "Evaluar heurística sin h(n) usable", "categoria": "alternativa",
        "condicion": lambda c: c["objetivo_usuario"] == "evaluar_heuristica" and not c["heuristica_usable"],
        "condicion_texto": "SI objetivo = evaluar_heuristica Y NO heuristica_usable",
        "conclusion_texto": "ENTONCES solicitar h(n) para el destino; mientras tanto, alternativa sin heurística: UCS contra BFS/DFS.",
        "recomendar": ["UCS"], "contrastar": ["BFS", "DFS"], "descartar": {}, "experimento": "E1",
        "papel": {"UCS": "Búsqueda no informada de costo mínimo (equivale a h=0).",
                  "BFS": "Contraste por pasos.", "DFS": "Contraste por profundidad."},
        "falta": "h(n) para todos los nodos respecto al objetivo declarado.",
    },
    # ----------------------- Descartes -----------------------
    {
        "id": "R11", "nombre": "Costos negativos", "categoria": "descarte",
        "condicion": lambda c: c["es_busqueda"] and not c["pesos_no_negativos"],
        "condicion_texto": "SI existen costos negativos",
        "conclusion_texto": "ENTONCES descartar UCS y A*.",
        "recomendar": [], "contrastar": [],
        "descartar": {"UCS": "Requiere costos ≥ 0: con negativos, extraer un nodo no garantiza su costo mínimo.",
                      "A*": "Requiere costos ≥ 0 (además de h admisible)."},
    },
    {
        "id": "R12", "nombre": "Sin heurística", "categoria": "descarte",
        "condicion": lambda c: c["es_busqueda"] and not c["tiene_heuristica"],
        "condicion_texto": "SI no hay h(n) para todos los nodos",
        "conclusion_texto": "ENTONCES descartar Greedy y A* (no se inventan heurísticas en grafos generales).",
        "recomendar": [], "contrastar": [],
        "descartar": {"Greedy": "Necesita h(n) en todos los nodos.", "A*": "Necesita h(n) en todos los nodos."},
    },
    {
        "id": "R13", "nombre": "Heurística calculada para otro destino", "categoria": "descarte",
        "condicion": lambda c: c["tiene_heuristica"] and c["h_objetivo_cero"] is False,
        "condicion_texto": "SI hay h(n) Y h(objetivo) ≠ 0",
        "conclusion_texto": "ENTONCES advertir que h(n) corresponde a otro destino y descartar Greedy/A* hasta actualizarla.",
        "recomendar": [], "contrastar": [],
        "descartar": {"Greedy": "h(n) no estima la distancia al objetivo declarado.",
                      "A*": "h(objetivo) ≠ 0: la heurística sobreestima en el objetivo; no es admisible para este destino."},
        "falta": "h(n) recalculada para el objetivo declarado.",
    },
    {
        "id": "R14", "nombre": "Grafo sin costos", "categoria": "descarte",
        "condicion": lambda c: c["es_grafo"] and not c["tiene_costos"],
        "condicion_texto": "SI tipo = lista_simple (sin costos)",
        "conclusion_texto": "ENTONCES UCS solo con costo unitario 1 por conexión (avisado en pantalla; su costo = número de aristas, como BFS). Hill Climbing no aplica.",
        "recomendar": [], "contrastar": [],
        "descartar": {"Hill Climbing": "Todas las evaluaciones valen 1: no hay paisaje que optimizar."},
    },
    {
        "id": "R15", "nombre": "Genético solo con esquema de optimización", "categoria": "descarte",
        "condicion": lambda c: not c["es_optimizacion"],
        "condicion_texto": "SI tipo ≠ optimizacion",
        "conclusion_texto": "ENTONCES descartar el Genético: no hay codificación ni función objetivo comunes para compararlo.",
        "recomendar": [], "contrastar": [],
        "descartar": {"Genético": "No hay esquema de optimización (dominio + valores_objetivo)."},
    },
    {
        "id": "R16", "nombre": "Hill Climbing no comparable en búsqueda de rutas", "categoria": "descarte",
        "condicion": lambda c: c["es_busqueda"] and c["objetivo_usuario"] not in (None, "optimizar_hill"),
        "condicion_texto": "SI problema de rutas Y objetivo ≠ optimizar_hill",
        "conclusion_texto": "ENTONCES no incluir Hill Climbing: usa evaluaciones locales f(A,B), no costo acumulado g(n).",
        "recomendar": [], "contrastar": [],
        "descartar": {"Hill Climbing": "Su criterio (evaluación local) no es el del objetivo; no es comparable en costo/pasos."},
    },
    {
        "id": "R17", "nombre": "Sin rutas en un esquema de optimización", "categoria": "descarte",
        "condicion": lambda c: c["es_optimizacion"],
        "condicion_texto": "SI tipo = optimizacion",
        "conclusion_texto": "ENTONCES descartar BFS, DFS, UCS, Greedy y A*: no hay inicio/objetivo de ruta.",
        "recomendar": [], "contrastar": [],
        "descartar": {a: "El problema es maximizar/minimizar una función, no encontrar una ruta." for a in ALGS_BUSQUEDA},
    },
    # ----------------------- Avisos y advertencias -----------------------
    {
        "id": "R18", "nombre": "Heurística geométrica en laberinto", "categoria": "aviso",
        "condicion": lambda c: c["es_laberinto"] and c["tiene_heuristica"],
        "condicion_texto": "SI tipo = laberinto Y objetivo declarado",
        "conclusion_texto": "ENTONCES calcular h(n) automáticamente: Manhattan (4 dir) o Chebyshev (8 dir), multiplicada por el costo mínimo de movimiento (admisible).",
        "recomendar": [], "contrastar": [], "descartar": {},
    },
    {
        "id": "R19", "nombre": "Heurística admisible", "categoria": "aviso",
        "condicion": lambda c: c["heuristica_usable"] and c["h_admisible"] is True,
        "condicion_texto": "SI heuristica_usable Y h(n) ≤ h*(n) para todo n (verificado con Dijkstra)",
        "conclusion_texto": "ENTONCES A* garantiza ruta de costo óptimo.",
        "recomendar": [], "contrastar": [], "descartar": {},
    },
    {
        "id": "R20", "nombre": "Heurística NO admisible", "categoria": "advertencia",
        "condicion": lambda c: c["heuristica_usable"] and c["h_admisible"] is False,
        "condicion_texto": "SI heuristica_usable Y existe n con h(n) > h*(n)",
        "conclusion_texto": "ENTONCES A* puede ejecutarse pero SIN garantía de optimalidad; comparar su costo con UCS.",
        "recomendar": [], "contrastar": ["UCS"], "descartar": {},
    },
    {
        "id": "R21", "nombre": "Objetivo inalcanzable", "categoria": "advertencia",
        "condicion": lambda c: c["objetivo_alcanzable"] is False,
        "condicion_texto": "SI no existe camino de inicio a objetivo (respetando direcciones/paredes)",
        "conclusion_texto": "ENTONCES se espera que todos los algoritmos de búsqueda reporten \"Sin camino\"; el experimento mide el esfuerzo hasta agotar la frontera.",
        "recomendar": [], "contrastar": [], "descartar": {},
    },
    {
        "id": "R22", "nombre": "Grafo dirigido", "categoria": "aviso",
        "condicion": lambda c: c["es_grafo"] and c["dirigido"] is True,
        "condicion_texto": "SI las conexiones no son recíprocas Y el usuario confirmó 'dirigido'",
        "conclusion_texto": "ENTONCES todos los algoritmos respetan la dirección de las aristas.",
        "recomendar": [], "contrastar": [], "descartar": {},
    },
]


def _justificacion(regla, c):
    """Explica con valores concretos por qué se activó la regla."""
    datos = {
        "objetivo": c["objetivo_usuario"], "pesos_no_negativos": c["pesos_no_negativos"],
        "heuristica_usable": c["heuristica_usable"], "origen_h": c["heuristica_origen"],
        "h_admisible": c["h_admisible"], "tiene_costos": c["tiene_costos"],
        "prioridad": c["prioridad_costos"], "tipo": c["tipo"],
    }
    usados = {k: v for k, v in datos.items() if v is not None}
    return "Hechos: " + ", ".join(f"{k}={v}" for k, v in usados.items())


# ===========================================================================
# 4) Experimentos predefinidos
# ===========================================================================
METRICAS_BUSQUEDA = ["costo_total", "longitud", "nodos_expandidos", "tiempo_ms", "memoria_kb", "exito"]

EXPERIMENTOS = {
    "E1": {
        "id": "E1", "nombre": "Efecto de ignorar pesos",
        "pregunta_experimental": "¿Qué pierde un algoritmo que ignora los pesos cuando el objetivo es el costo mínimo de {inicio} a {objetivo}?",
        "hipotesis": "BFS minimiza el número de aristas pero no necesariamente el costo; UCS obtiene el costo mínimo; "
                     "DFS puede dar rutas más largas y/o más caras.",
        "algoritmos": ["UCS", "BFS", "DFS"],
        "metricas": METRICAS_BUSQUEDA, "criterio_principal": "costo_total",
        "condiciones_comunes": "Mismo grafo normalizado, mismo inicio y objetivo, vecinos en el mismo orden, prueba de objetivo al extraer.",
        "reglas_que_lo_activan": ["R2", "R4", "R10"],
    },
    "E2": {
        "id": "E2", "nombre": "Efecto de la heurística",
        "pregunta_experimental": "¿Cuánto reduce h(n) las expansiones al buscar de {inicio} a {objetivo} y a qué precio en calidad de ruta?",
        "hipotesis": "Si h es admisible, A* iguala el costo óptimo de UCS expandiendo menos (o igual) nodos; "
                     "Greedy expande todavía menos pero puede devolver una ruta no óptima.",
        "algoritmos": ["A*", "UCS", "Greedy"],
        "metricas": METRICAS_BUSQUEDA, "criterio_principal": "costo_total",
        "condiciones_comunes": "Mismo grafo, inicio, objetivo y la MISMA h(n) para Greedy y A*; UCS equivale a A* con h=0.",
        "reglas_que_lo_activan": ["R1", "R3"],
    },
    "E3": {
        "id": "E3", "nombre": "Búsqueda local",
        "pregunta_experimental": "¿Cómo cambian el mejor valor alcanzado y el esfuerzo de Hill Climbing desde {inicio} al permitir laterales y reinicios?",
        "hipotesis": "Sin laterales se detiene en el primer máximo/mínimo local o meseta; los laterales y los reinicios "
                     "igualan o mejoran el mejor valor a costa de más evaluaciones/iteraciones.",
        "algoritmos": ["Hill Climbing"],
        "metricas": ["mejor_valor", "iteraciones", "nodos_expandidos", "reinicios", "tiempo_ms", "terminacion"],
        "criterio_principal": "mejor_valor",
        "condiciones_comunes": "Mismo grafo, mismo nodo inicial, mismo modo (max/min), misma semilla y límite de iteraciones.",
        "reglas_que_lo_activan": ["R7"],
    },
    "E4": {
        "id": "E4", "nombre": "Población vs búsqueda local",
        "pregunta_experimental": "Sobre la misma función objetivo, ¿alcanza el genético un mejor valor que Hill Climbing y con cuántas evaluaciones?",
        "hipotesis": "Hill Climbing desde x={x0} queda atrapado en el primer óptimo local que encuentra ({local}); "
                     "el genético alcanza el óptimo global ({global_}) usando más evaluaciones de la función objetivo.",
        "algoritmos": ["Genético", "Hill Climbing"],
        "metricas": ["mejor_valor", "evaluaciones/nodos_expandidos", "iteraciones", "tiempo_ms", "terminacion"],
        "criterio_principal": "mejor_valor",
        "condiciones_comunes": "Misma función objetivo (valores_objetivo) y dominio; mismo modo; semilla fija.",
        "reglas_que_lo_activan": ["R8"],
    },
    "E5": {
        "id": "E5", "nombre": "Orden de exploración",
        "pregunta_experimental": "¿Cómo difieren BFS y DFS en orden de expansión, nodos expandidos y número de pasos de {inicio} a {objetivo}?",
        "hipotesis": "BFS encuentra la ruta con menos aristas expandiendo por niveles; DFS puede llegar expandiendo "
                     "menos o más nodos según el orden de vecinos, sin garantizar la ruta más corta.",
        "algoritmos": ["BFS", "DFS"],
        "metricas": METRICAS_BUSQUEDA, "criterio_principal": "longitud",
        "condiciones_comunes": "Mismo grafo, inicio, objetivo y orden de vecinos; prueba de objetivo al extraer.",
        "reglas_que_lo_activan": ["R5", "R6", "R9"],
    },
}

EXPLICACION_A_ESTRELLA = (
    "A* ordena la frontera por f(n) = g(n) + h(n): g(n) es el costo real acumulado desde el inicio (lo que usa UCS) "
    "y h(n) la estimación del costo restante al objetivo (lo que usa Greedy). "
    "Garantiza el costo óptimo solo si los costos son ≥ 0 y h es ADMISIBLE (nunca sobreestima: h(n) ≤ h*(n)). "
    "Con conjunto de cerrados estricto (sin reabrir nodos) se requiere además que h sea CONSISTENTE "
    "(h(u) ≤ c(u,v) + h(v)); esta implementación reabre un nodo cerrado si encuentra un g menor, así que basta la admisibilidad."
)


def _optimos_locales(xs, vals, maximizar):
    mejor = (lambda a, b: a >= b) if maximizar else (lambda a, b: a <= b)
    return [(xs[i], vals[i]) for i in range(len(vals))
            if all(mejor(vals[i], vals[j]) for j in (i - 1, i + 1) if 0 <= j < len(vals))]


def _instanciar(exp_id, ctx, hechos, respuestas):
    e = dict(EXPERIMENTOS[exp_id])
    datos = {"inicio": ctx.get("inicio") or "?", "objetivo": ctx.get("objetivo") or "?"}
    if exp_id == "E4":
        opt = hechos["optimizacion"]
        maximizar = respuestas.get("modo", "maximizar") == "maximizar"
        locales = _optimos_locales(opt["xs"], opt["valores_objetivo"], maximizar)
        x0 = opt["xs"][0]
        # primer óptimo local que se encuentra subiendo desde x0
        primero = next((f"x={x}, valor {v}" for x, v in locales), "?")
        g = opt["max_global"] if maximizar else opt["min_global"]
        datos.update(x0=x0, local=primero, global_=f"x={g[0]}, valor {g[1]}")
        e["hipotesis"] += (" (Óptimos locales en los datos: "
                           + ", ".join(f"x={x}→{v}" for x, v in locales) + ".)")
    e["pregunta_experimental"] = e["pregunta_experimental"].format(**datos)
    e["hipotesis"] = e["hipotesis"].format(**datos)
    return e


def configurar_ejecuciones(experimento, plan, respuestas):
    """Lista de corridas [{etiqueta, algoritmo, params}] del experimento."""
    r = respuestas or {}
    compatibles = {f["algoritmo"] for f in plan["evaluacion_algoritmos"] if f["compatible"]}
    corridas = []
    if experimento["id"] == "E3":
        base = dict(modo=r.get("modo", "maximizar"), max_iteraciones=int(r.get("max_iteraciones", 100)),
                    semilla=int(r.get("semilla", SEMILLA_HILL)))
        lat = int(r.get("max_laterales", 3))
        rein = int(r.get("max_reinicios", 3)) or 3
        corridas = [
            {"etiqueta": "HC sin laterales", "algoritmo": "Hill Climbing",
             "params": {**base, "permitir_laterales": False, "max_reinicios": 0}},
            {"etiqueta": f"HC con laterales (≤{lat})", "algoritmo": "Hill Climbing",
             "params": {**base, "permitir_laterales": True, "max_laterales": lat, "max_reinicios": 0}},
            {"etiqueta": f"HC con laterales y {rein} reinicios", "algoritmo": "Hill Climbing",
             "params": {**base, "permitir_laterales": True, "max_laterales": lat, "max_reinicios": rein}},
        ]
    elif experimento["id"] == "E4":
        modo = r.get("modo", "maximizar")
        corridas = [
            {"etiqueta": "Genético", "algoritmo": "Genético",
             "params": dict(modo=modo, tam_poblacion=int(r.get("tam_poblacion", 10)),
                            generaciones=int(r.get("generaciones", 30)),
                            prob_mutacion=float(r.get("prob_mutacion", 0.1)), semilla=int(r.get("semilla", 0)))},
            {"etiqueta": "Hill Climbing", "algoritmo": "Hill Climbing",
             "params": dict(modo=modo, permitir_laterales=False, max_reinicios=0, max_iteraciones=100)},
        ]
    else:
        corridas = [{"etiqueta": a, "algoritmo": a, "params": {}} for a in experimento["algoritmos"]]
    return [c for c in corridas if c["algoritmo"] in compatibles]


# ===========================================================================
# 3) Motor de inferencia
# ===========================================================================
def _compatibilidad(alg, c):
    """Compatibilidad TÉCNICA: ¿puede ejecutarse con estos datos? (sin mirar el objetivo)."""
    if alg in ("BFS", "DFS"):
        return (True, "Solo requiere grafo, inicio y objetivo.") if c["es_busqueda"] else (False, "No hay grafo de rutas.")
    if alg == "UCS":
        if not c["es_busqueda"]:
            return False, "No hay grafo de rutas."
        return (True, "Costos ≥ 0" + ("" if c["tiene_costos"] or c["es_laberinto"] else " (unitarios asumidos).")
                ) if c["pesos_no_negativos"] else (False, "Hay costos negativos.")
    if alg in ("Greedy", "A*"):
        if not c["es_busqueda"]:
            return False, "No hay grafo de rutas."
        if not c["tiene_heuristica"]:
            return False, "No hay h(n) para todos los nodos."
        if not c["heuristica_usable"]:
            return False, "h(objetivo) ≠ 0: heurística de otro destino."
        if alg == "A*" and not c["pesos_no_negativos"]:
            return False, "Hay costos negativos."
        return True, f"h(n) disponible ({c['heuristica_origen']})."
    if alg == "Hill Climbing":
        if c["es_optimizacion"]:
            return True, "Vecindad x±paso sobre la función objetivo."
        if c["es_busqueda"] and c["evaluaciones_variadas"]:
            return True, "Aristas con evaluaciones f(A,B) distintas."
        return False, "Todas las evaluaciones son iguales (no hay paisaje que optimizar)."
    if alg == "Genético":
        return (True, "Esquema de optimización disponible.") if c["es_optimizacion"] else (False, "No hay esquema de optimización.")
    return False, "Desconocido."


def preparar_experimento(exp_id, plan, hechos, respuestas):
    """Instancia un experimento (el elegido por el motor u otro compatible que
    elija el usuario). Devuelve (experimento, ejecuciones, excluidos)."""
    exp = _instanciar(exp_id, plan["memoria"], hechos, respuestas or {})
    ejecuciones = configurar_ejecuciones(exp, plan, respuestas)
    incluidos = {c["algoritmo"] for c in ejecuciones}
    return exp, ejecuciones, [a for a in exp["algoritmos"] if a not in incluidos]


def inferir(hechos, respuestas, datos=None):
    """Aplica la base de conocimiento y devuelve el plan de ejecución."""
    r = respuestas or {}
    ctx, norm = memoria_trabajo(hechos, r, datos)
    plan = {
        "memoria": ctx, "normalizado": norm,
        "notas": list(norm["notas"]) if norm else [],
        "reglas_activadas": [], "reglas_no_activadas": [],
        "algoritmos_recomendados": [], "contrastes": [], "descartados": {},
        "evaluacion_algoritmos": [], "experimento": None, "experimentos_alternativos": [],
        "ejecuciones": [], "explicacion_a_estrella": None, "admisibilidad": None,
        "datos_faltantes": [], "listo_para_ejecutar": False,
    }
    if not hechos.get("valido"):
        plan["datos_faltantes"].append("Corregir los errores de validación del archivo.")
        return plan
    if norm and norm["errores"]:
        plan["datos_faltantes"].extend(norm["errores"])

    pendientes = preguntas_necesarias(hechos, r)
    for p in pendientes:
        plan["datos_faltantes"].append(f"Responder: {p['texto']}" + (f" ({p['error']})" if p["error"] else ""))

    # --- Encadenamiento hacia adelante (una pasada: las reglas no generan hechos nuevos)
    papeles, experimento_id = {}, None
    for regla in REGLAS:
        try:
            activa = bool(regla["condicion"](ctx))
        except (KeyError, TypeError):
            activa = False
        if not activa:
            plan["reglas_no_activadas"].append({"id": regla["id"], "nombre": regla["nombre"],
                                                "condicion": regla["condicion_texto"]})
            continue
        plan["reglas_activadas"].append({
            "id": regla["id"], "nombre": regla["nombre"], "categoria": regla["categoria"],
            "condicion": regla["condicion_texto"], "conclusion": regla["conclusion_texto"],
            "justificacion": _justificacion(regla, ctx),
        })
        for a in regla["recomendar"]:
            if a not in plan["algoritmos_recomendados"]:
                plan["algoritmos_recomendados"].append(a)
        for a in regla["contrastar"]:
            if a not in plan["contrastes"]:
                plan["contrastes"].append(a)
        for a, motivo in regla["descartar"].items():
            plan["descartados"].setdefault(a, []).append(f"{regla['id']}: {motivo}")
        for a, texto in regla.get("papel", {}).items():
            papeles.setdefault(a, f"{regla['id']}: {texto}")
        if regla.get("falta") and regla["falta"] not in plan["datos_faltantes"]:
            plan["datos_faltantes"].append(regla["falta"])
        if experimento_id is None and regla.get("experimento"):
            experimento_id = regla["experimento"]

    # Los descartes ganan sobre recomendaciones/contrastes
    plan["algoritmos_recomendados"] = [a for a in plan["algoritmos_recomendados"] if a not in plan["descartados"]]
    plan["contrastes"] = [a for a in plan["contrastes"]
                          if a not in plan["descartados"] and a not in plan["algoritmos_recomendados"]]

    # --- Compatibilidad técnica, pertinencia y utilidad para la hipótesis
    for a in TODOS:
        compatible, motivo = _compatibilidad(a, ctx)
        if a in plan["algoritmos_recomendados"]:
            rol = "recomendado"
        elif a in plan["contrastes"]:
            rol = "contraste"
        elif a in plan["descartados"]:
            rol = "descartado"
        else:
            rol = "no seleccionado"
        plan["evaluacion_algoritmos"].append({
            "algoritmo": a,
            "compatible": compatible, "compatibilidad": motivo,
            "pertinente": rol in ("recomendado", "contraste"),
            "pertinencia": ("; ".join(plan["descartados"][a]) if a in plan["descartados"]
                            else rol if rol != "no seleccionado" else "No responde al objetivo declarado."),
            "utilidad_hipotesis": papeles.get(a, "—") if rol in ("recomendado", "contraste") else "—",
        })

    # --- Experimento
    if experimento_id:
        plan["experimento"], plan["ejecuciones"], fuera = preparar_experimento(experimento_id, plan, hechos, r)
        if fuera:
            plan["notas"].append("Del experimento se excluyen por incompatibilidad: " + ", ".join(fuera))
    for eid, e in EXPERIMENTOS.items():
        if eid != experimento_id and all(_compatibilidad(a, ctx)[0] for a in e["algoritmos"]):
            plan["experimentos_alternativos"].append({"id": eid, "nombre": e["nombre"]})

    # --- A*: requisitos de optimalidad
    if "A*" in plan["algoritmos_recomendados"] + plan["contrastes"]:
        plan["explicacion_a_estrella"] = EXPLICACION_A_ESTRELLA
    if norm and norm.get("admisibilidad"):
        plan["admisibilidad"] = norm["admisibilidad"]

    plan["listo_para_ejecutar"] = (not pendientes and not (norm and norm["errores"]) and bool(plan["ejecuciones"]))
    return plan
