"""Módulo 5: algoritmos de búsqueda y optimización con trazas.

Representación común: grafo = {nodo: {vecino: costo}} (respeta la dirección).

Firma de los algoritmos de búsqueda:
    algoritmo(grafo, inicio, objetivo, heuristica=None, **params) -> resultado

El resultado es un dict con: algoritmo, traza (lista de dicts, una fila por
paso, columnas de la sección 8.2), orden_expansion, ruta (None = "Sin camino"),
longitud, costo_total, nodos_expandidos, iteraciones, tiempo_ms, memoria_kb,
terminacion, exito, notas y (opcional) error.
"""

import copy
import heapq
import math
import random
import time
import tracemalloc
from functools import wraps

# ---------------------------------------------------------------------------
# Normalización
# ---------------------------------------------------------------------------
DIRS_4 = ((-1, 0), (1, 0), (0, -1), (0, 1))
DIRS_DIAG = ((-1, -1), (-1, 1), (1, -1), (1, 1))


def celda(f, c):
    """Nombre del nodo de un laberinto: "(fila,col)"."""
    return f"({f},{c})"


def coords(nodo):
    """Inverso de celda(): "(2,3)" -> (2, 3)."""
    f, c = nodo.strip("()").split(",")
    return int(f), int(c)


def _a_celda(valor):
    """Acepta (f, c), [f, c] o "(f,c)" y devuelve el nombre del nodo."""
    if valor is None:
        return None
    if isinstance(valor, str):
        return celda(*coords(valor))
    return celda(int(valor[0]), int(valor[1]))


def _grafo_laberinto(matriz, movimientos, costo, costo_diagonal):
    filas, cols = len(matriz), len(matriz[0])
    libre = lambda f, c: 0 <= f < filas and 0 <= c < cols and matriz[f][c] == 0  # noqa: E731
    grafo = {}
    for f in range(filas):
        for c in range(cols):
            if matriz[f][c] != 0:
                continue
            vecinos = {}
            for df, dc in DIRS_4:
                if libre(f + df, c + dc):
                    vecinos[celda(f + df, c + dc)] = costo
            if movimientos == 8:
                for df, dc in DIRS_DIAG:
                    # No se permite "cortar esquinas" entre dos paredes
                    if libre(f + df, c + dc) and (libre(f + df, c) or libre(f, c + dc)):
                        vecinos[celda(f + df, c + dc)] = costo_diagonal
            grafo[celda(f, c)] = vecinos
    return grafo


def heuristica_laberinto(grafo, objetivo, movimientos=4, costo=1, costo_diagonal=None):
    """Manhattan (4 dir) o Chebyshev (8 dir), escaladas para ser admisibles."""
    fo, co = coords(objetivo)
    h = {}
    for nodo in grafo:
        f, c = coords(nodo)
        df, dc = abs(f - fo), abs(c - co)
        if movimientos == 8:
            paso_min = min(costo, costo_diagonal if costo_diagonal is not None else costo)
            h[nodo] = max(df, dc) * paso_min
        else:
            h[nodo] = (df + dc) * costo
    return h


def normalizar(datos, hechos, opciones=None):
    """Convierte cualquier entrada válida a la representación común.

    opciones (todas opcionales):
        no_dirigido (bool): agregar aristas inversas.
        movimientos (4 u 8), costo_movimiento, costo_diagonal: solo laberinto.
        inicio, objetivo: nodos (o (fila, col) en laberinto).

    Devuelve {"grafo", "heuristica", "inicio", "objetivo", "notas", "errores"}.
    """
    op = dict(opciones or {})
    notas, errores = [], []
    salida = {"grafo": None, "heuristica": None, "inicio": op.get("inicio"),
              "objetivo": op.get("objetivo"), "notas": notas, "errores": errores}
    if not hechos.get("valido"):
        errores.append("El archivo no pasó la validación; corrige los errores antes de ejecutar.")
        return salida
    tipo = hechos["tipo"]

    if tipo == "laberinto":
        mov = int(op.get("movimientos", 4))
        costo = op.get("costo_movimiento", 1)
        costo_diag = op.get("costo_diagonal", costo)
        matriz = hechos["laberinto"]["matriz"]
        grafo = _grafo_laberinto(matriz, mov, costo, costo_diag)
        notas.append(f"Laberinto con {mov} movimientos; costo {costo} por movimiento"
                     + (f" ({costo_diag} en diagonal)." if mov == 8 else "."))
        for clave in ("inicio", "objetivo"):
            try:
                nodo = _a_celda(op.get(clave))
            except (ValueError, TypeError, IndexError):
                errores.append(f"{clave} debe ser (fila, columna).")
                continue
            salida[clave] = nodo
            if nodo is not None and nodo not in grafo:
                f, c = coords(nodo)
                fuera = not (0 <= f < len(matriz) and 0 <= c < len(matriz[0]))
                errores.append(f"{clave} {nodo} " + ("está fuera del laberinto." if fuera else "es una pared."))
        salida["grafo"] = grafo
        if salida["objetivo"] in grafo:
            salida["heuristica"] = heuristica_laberinto(grafo, salida["objetivo"], mov, costo, costo_diag)
            notas.append("Heurística " + ("Chebyshev" if mov == 8 else "Manhattan")
                         + f" calculada hacia {salida['objetivo']} (admisible).")
        return salida

    if tipo == "optimizacion":
        opt = hechos["optimizacion"]
        xs, vals = opt["xs"], opt["valores_objetivo"]
        grafo = {}
        for i, x in enumerate(xs):
            vecinos = {}
            for j in (i - 1, i + 1):
                if 0 <= j < len(xs):
                    vecinos[str(xs[j])] = vals[j]
            grafo[str(x)] = vecinos
        salida["grafo"] = grafo
        notas.append("Optimización como grafo: cada x se conecta con x±paso y la evaluación "
                     "del movimiento es el valor objetivo del destino (para Hill Climbing).")
        return salida

    # Grafos (lista simple, ponderado o heurístico)
    grafo = copy.deepcopy(hechos["grafo"])
    sub = hechos.get("subtipo_grafo", tipo)
    if sub == "lista_simple":
        notas.append("Se asumió costo unitario 1 por conexión.")
    if op.get("no_dirigido"):
        agregadas, conflictos = 0, []
        for u in list(grafo):
            for v, c in list(grafo[u].items()):
                if u not in grafo[v]:
                    grafo[v][u] = c
                    agregadas += 1
                elif grafo[v][u] != c:
                    conflictos.append(f"{u}<->{v}")
        notas.append(f"Interpretado como NO dirigido: se agregaron {agregadas} aristas inversas.")
        if conflictos:
            notas.append("Costos distintos en cada sentido (se conservan ambos): " + ", ".join(conflictos))
    else:
        notas.append("Interpretado como " + ("no dirigido (aristas recíprocas)." if hechos.get("es_reciproco")
                                             else "DIRIGIDO: se respetan las direcciones."))
    salida["grafo"] = grafo
    if hechos.get("heuristica"):
        salida["heuristica"] = dict(hechos["heuristica"])
        obj = salida["objetivo"]
        if obj is not None and salida["heuristica"].get(obj, 0) != 0:
            notas.append(f"Atención: h({obj}) = {salida['heuristica'][obj]} ≠ 0; la heurística "
                         "parece calculada para otro destino.")
    for clave in ("inicio", "objetivo"):
        if salida[clave] is not None and salida[clave] not in grafo:
            errores.append(f"El nodo {clave} '{salida[clave]}' no existe en el grafo.")
    return salida


# ---------------------------------------------------------------------------
# Utilidades comunes
# ---------------------------------------------------------------------------
def _resultado(nombre, inicio, objetivo, params=None):
    return {
        "algoritmo": nombre, "inicio": inicio, "objetivo": objetivo,
        "parametros": dict(params or {}), "traza": [], "orden_expansion": [],
        "ruta": None, "longitud": None, "costo_total": None,
        "nodos_expandidos": 0, "iteraciones": 0, "tiempo_ms": 0.0, "memoria_kb": 0.0,
        "terminacion": "", "exito": False, "notas": [],
    }


def _reconstruir(padres, objetivo):
    ruta = [objetivo]
    while padres.get(ruta[-1]) is not None:
        ruta.append(padres[ruta[-1]])
    return ruta[::-1]


def costo_ruta(grafo, ruta):
    return sum(grafo[a][b] for a, b in zip(ruta, ruta[1:]))


def _fmt(x):
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return f"{x:.4g}" if isinstance(x, float) else str(x)


def _cerrar(r, grafo, ruta, terminacion):
    r["ruta"] = ruta
    r["exito"] = ruta is not None
    r["terminacion"] = terminacion
    r["nodos_expandidos"] = len(r["orden_expansion"])
    r["iteraciones"] = len(r["traza"])
    if ruta is not None:
        r["longitud"] = len(ruta) - 1
        r["costo_total"] = costo_ruta(grafo, ruta)
    return r


def _validar_extremos(r, grafo, inicio, objetivo, requiere_objetivo=True):
    if inicio not in grafo:
        r["error"] = f"El nodo inicial '{inicio}' no existe."
    elif requiere_objetivo and objetivo not in grafo:
        r["error"] = f"El nodo objetivo '{objetivo}' no existe."
    else:
        return True
    r["terminacion"] = "datos inválidos"
    return False


def _validar_heuristica(r, grafo, heuristica):
    if not heuristica:
        r["error"] = "Se requiere h(n) para este algoritmo y no se proporcionó."
    else:
        faltan = [n for n in grafo if n not in heuristica]
        if not faltan:
            return True
        r["error"] = "Falta h(n) para: " + ", ".join(faltan)
    r["terminacion"] = "datos inválidos"
    return False


def _medido(func):
    """Mide tiempo (sin tracemalloc) y memoria pico (en una segunda corrida).

    Los algoritmos son deterministas (Hill Climbing usa semilla), así que ambas
    corridas producen el mismo resultado; tracemalloc no contamina el tiempo.
    """
    @wraps(func)
    def envoltura(*args, **kwargs):
        t0 = time.perf_counter()
        r = func(*args, **kwargs)
        r["tiempo_ms"] = (time.perf_counter() - t0) * 1000
        ya_activo = tracemalloc.is_tracing()
        if not ya_activo:
            tracemalloc.start()
        tracemalloc.reset_peak()
        base = tracemalloc.get_traced_memory()[0]
        func(*args, **kwargs)
        r["memoria_kb"] = (tracemalloc.get_traced_memory()[1] - base) / 1024
        if not ya_activo:
            tracemalloc.stop()
        return r
    return envoltura


# ---------------------------------------------------------------------------
# BFS y DFS
# ---------------------------------------------------------------------------
@_medido
def bfs(grafo, inicio, objetivo, heuristica=None, **params):
    """Anchura. Marca visitados al encolar; prueba de objetivo al extraer."""
    r = _resultado("BFS", inicio, objetivo, params)
    if not _validar_extremos(r, grafo, inicio, objetivo):
        return r
    cola = [inicio]
    padres = {inicio: None}
    visitados = [inicio]
    while cola:
        nodo = cola.pop(0)
        r["orden_expansion"].append(nodo)
        if nodo != objetivo:
            for v in grafo[nodo]:
                if v not in padres:
                    padres[v] = nodo
                    visitados.append(v)
                    cola.append(v)
        r["traza"].append({
            "paso": len(r["traza"]) + 1, "nodo_extraido": nodo,
            "frontera": "[" + ", ".join(cola) + "]",
            "visitados": ", ".join(visitados), "padre": padres[nodo] or "—",
        })
        if nodo == objetivo:
            return _cerrar(r, grafo, _reconstruir(padres, objetivo), "objetivo alcanzado")
    return _cerrar(r, grafo, None, "sin camino")


@_medido
def dfs(grafo, inicio, objetivo, heuristica=None, **params):
    """Profundidad con pila; cerrados para evitar ciclos. Vecinos en orden de
    lectura (se apilan al revés para que el primero se explore primero)."""
    r = _resultado("DFS", inicio, objetivo, params)
    if not _validar_extremos(r, grafo, inicio, objetivo):
        return r
    pila = [(inicio, None)]
    padres, cerrados = {}, []
    while pila:
        nodo, padre = pila.pop()
        if nodo in padres:
            continue  # ya expandido por otro camino
        padres[nodo] = padre
        cerrados.append(nodo)
        r["orden_expansion"].append(nodo)
        if nodo != objetivo:
            for v in reversed(list(grafo[nodo])):
                if v not in padres:
                    pila.append((v, nodo))
        r["traza"].append({
            "paso": len(r["traza"]) + 1, "nodo_extraido": nodo,
            "frontera": "[" + ", ".join(n for n, _ in reversed(pila)) + "] (tope a la izquierda)",
            "visitados": ", ".join(cerrados), "padre": padre or "—",
        })
        if nodo == objetivo:
            return _cerrar(r, grafo, _reconstruir(padres, objetivo), "objetivo alcanzado")
    return _cerrar(r, grafo, None, "sin camino")


# ---------------------------------------------------------------------------
# UCS, Greedy y A*
# ---------------------------------------------------------------------------
def _frontera_txt(heap, vigente, etiqueta):
    """Texto de la frontera ordenada, sin entradas obsoletas del heap."""
    vistos, partes = set(), []
    for prio, _, nodo in sorted(heap):
        if nodo in vistos or not vigente(prio, nodo):
            continue
        vistos.add(nodo)
        partes.append(f"{nodo}({etiqueta}={_fmt(prio)})")
    return "[" + ", ".join(partes) + "]"


@_medido
def ucs(grafo, inicio, objetivo, heuristica=None, **params):
    """Costo uniforme. Requiere costos >= 0. Óptimo: objetivo probado al extraer."""
    r = _resultado("UCS", inicio, objetivo, params)
    if not _validar_extremos(r, grafo, inicio, objetivo):
        return r
    if any(c < 0 for vs in grafo.values() for c in vs.values()):
        r["error"] = "UCS requiere costos no negativos."
        r["terminacion"] = "datos inválidos"
        return r
    g = {inicio: 0}
    padres = {inicio: None}
    cerrados = set()
    cont = 0
    heap = [(0, cont, inicio)]
    while heap:
        gn, _, nodo = heapq.heappop(heap)
        if nodo in cerrados or gn > g[nodo]:
            continue
        cerrados.add(nodo)
        r["orden_expansion"].append(nodo)
        cambios = []
        if nodo != objetivo:
            for v, c in grafo[nodo].items():
                if v in cerrados:
                    continue
                nuevo = gn + c
                if v not in g or nuevo < g[v]:
                    antes = f"{_fmt(g[v])}→" if v in g else ""
                    g[v], padres[v] = nuevo, nodo
                    cont += 1
                    heapq.heappush(heap, (nuevo, cont, v))
                    cambios.append(f"{v}: g={antes}{_fmt(nuevo)}, padre={nodo}")
        r["traza"].append({
            "paso": len(r["traza"]) + 1, "nodo_extraido": nodo,
            "frontera": _frontera_txt(heap, lambda p, n: n not in cerrados and p == g[n], "g"),
            "g(n)": gn, "actualizaciones": "; ".join(cambios) or "—",
        })
        if nodo == objetivo:
            return _cerrar(r, grafo, _reconstruir(padres, objetivo), "objetivo alcanzado")
    return _cerrar(r, grafo, None, "sin camino")


@_medido
def greedy(grafo, inicio, objetivo, heuristica=None, **params):
    """Greedy Best-First: prioridad h(n). No garantiza ruta óptima."""
    r = _resultado("Greedy", inicio, objetivo, params)
    if not (_validar_extremos(r, grafo, inicio, objetivo) and _validar_heuristica(r, grafo, heuristica)):
        return r
    padres = {inicio: None}
    cerrados = set()
    cont = 0
    heap = [(heuristica[inicio], cont, inicio)]
    while heap:
        hn, _, nodo = heapq.heappop(heap)
        if nodo in cerrados:
            continue
        cerrados.add(nodo)
        r["orden_expansion"].append(nodo)
        if nodo != objetivo:
            for v in grafo[nodo]:
                if v not in cerrados and v not in padres:
                    padres[v] = nodo
                    cont += 1
                    heapq.heappush(heap, (heuristica[v], cont, v))
        r["traza"].append({
            "paso": len(r["traza"]) + 1, "nodo_expandido": nodo,
            "frontera": _frontera_txt(heap, lambda p, n: n not in cerrados, "h"),
            "h(n)": hn, "padre": padres[nodo] or "—",
        })
        if nodo == objetivo:
            return _cerrar(r, grafo, _reconstruir(padres, objetivo), "objetivo alcanzado")
    return _cerrar(r, grafo, None, "sin camino")


@_medido
def a_estrella(grafo, inicio, objetivo, heuristica=None, **params):
    """A*: prioridad f(n) = g(n) + h(n). Óptimo si h es admisible (reabre
    nodos cerrados si encuentra un g menor, por si h no es consistente)."""
    r = _resultado("A*", inicio, objetivo, params)
    if not (_validar_extremos(r, grafo, inicio, objetivo) and _validar_heuristica(r, grafo, heuristica)):
        return r
    if any(c < 0 for vs in grafo.values() for c in vs.values()):
        r["error"] = "A* requiere costos no negativos."
        r["terminacion"] = "datos inválidos"
        return r
    h = heuristica
    g = {inicio: 0}
    padres = {inicio: None}
    cerrados = set()
    cont = 0
    heap = [(h[inicio], cont, inicio)]
    while heap:
        fn, _, nodo = heapq.heappop(heap)
        if nodo in cerrados or fn > g[nodo] + h[nodo]:
            continue
        cerrados.add(nodo)
        r["orden_expansion"].append(nodo)
        cambios = []
        if nodo != objetivo:
            for v, c in grafo[nodo].items():
                nuevo = g[nodo] + c
                if v not in g or nuevo < g[v]:
                    antes = f" (antes {padres[v]}, g={_fmt(g[v])})" if v in g else ""
                    g[v], padres[v] = nuevo, nodo
                    cerrados.discard(v)
                    cont += 1
                    heapq.heappush(heap, (nuevo + h[v], cont, v))
                    cambios.append(f"padre({v})={nodo}, g={_fmt(nuevo)}{antes}")
        r["traza"].append({
            "paso": len(r["traza"]) + 1, "nodo_expandido": nodo,
            "frontera": _frontera_txt(heap, lambda p, n: n not in cerrados and p == g[n] + h[n], "f"),
            "g(n)": g[nodo], "h(n)": h[nodo], "f(n)": g[nodo] + h[nodo],
            "actualizaciones_padre": "; ".join(cambios) or "—",
        })
        if nodo == objetivo:
            return _cerrar(r, grafo, _reconstruir(padres, objetivo), "objetivo alcanzado")
    return _cerrar(r, grafo, None, "sin camino")


# ---------------------------------------------------------------------------
# Hill Climbing (versión de clase)
# ---------------------------------------------------------------------------
@_medido
def hill_climbing(grafo, inicio, objetivo=None, heuristica=None, modo="maximizar",
                  permitir_laterales=False, max_laterales=3, max_reinicios=0,
                  max_iteraciones=100, semilla=0, **params):
    """Hill Climbing sobre transiciones.

    El número de cada arista es la EVALUACIÓN LOCAL del movimiento f(A,B), no un
    costo acumulado. Desde el estado actual se evalúan los vecinos (no visitados
    en la escalada actual) y se elige el mejor:
      - mejor que el valor actual        -> mejora
      - igual y laterales permitidos     -> lateral (hasta max_laterales seguidos)
      - peor / igual sin laterales       -> máximo/mínimo local o meseta
    El valor del estado es la evaluación del movimiento que llevó a él (el
    inicio no tiene valor, así que el primer movimiento siempre se acepta).
    Al atascarse, si quedan reinicios, se reinicia desde un nodo aleatorio
    (random.Random(semilla)). Si hay objetivo, se detiene al alcanzarlo.
    """
    parametros = dict(modo=modo, permitir_laterales=permitir_laterales, max_laterales=max_laterales,
                      max_reinicios=max_reinicios, max_iteraciones=max_iteraciones, semilla=semilla)
    r = _resultado("Hill Climbing", inicio, objetivo, parametros)
    if not _validar_extremos(r, grafo, inicio, objetivo, requiere_objetivo=objetivo is not None):
        return r
    if objetivo is None:
        r["notas"].append("Sin objetivo declarado: se busca el mejor valor local.")
    maximizar = modo == "maximizar"
    mejor = (lambda a, b: a > b) if maximizar else (lambda a, b: a < b)
    nombre_local = "máximo local" if maximizar else "mínimo local"
    rng = random.Random(semilla)

    def fila(estado, vecinos_txt, mov, tipo, mejor_valor):
        r["traza"].append({"paso": len(r["traza"]) + 1, "estado": estado,
                           "vecinos_evaluados": vecinos_txt, "movimiento_elegido": mov,
                           "tipo": tipo, "mejor_valor": "—" if mejor_valor is None else mejor_valor})

    mejor_global = None      # (valor, ruta)
    reinicios = 0
    estado, ruta, valor = inicio, [inicio], None
    laterales = 0
    terminacion = None
    usados = {inicio}  # puntos de partida ya usados
    r["orden_expansion"].append(inicio)

    while True:
        if objetivo is not None and estado == objetivo:
            fila(estado, "—", "—", "detención", mejor_global[0] if mejor_global else valor)
            terminacion = "objetivo alcanzado"
            break
        if len(r["traza"]) >= max_iteraciones:
            terminacion = "límite de iteraciones"
            break

        candidatos = {v: f for v, f in grafo[estado].items() if v not in ruta}
        vecinos_txt = ", ".join(f"{v}={_fmt(f)}" for v, f in candidatos.items()) or "(sin vecinos)"
        atascado = None
        if candidatos:
            elegido = (max if maximizar else min)(candidatos, key=candidatos.get)
            f_elegido = candidatos[elegido]
            if valor is None or mejor(f_elegido, valor):
                tipo, laterales = "mejora", 0
            elif f_elegido == valor and permitir_laterales and laterales < max_laterales:
                tipo, laterales = "lateral", laterales + 1
            elif f_elegido == valor:
                atascado = "meseta"
            else:
                atascado = nombre_local
        else:
            atascado = nombre_local + " (sin vecinos)"

        if atascado is None:
            estado, valor = elegido, f_elegido
            ruta.append(estado)
            r["orden_expansion"].append(estado)
            if mejor_global is None or mejor(valor, mejor_global[0]):
                mejor_global = (valor, list(ruta))
            fila(ruta[-2], vecinos_txt, f"{ruta[-2]}→{estado} ({_fmt(valor)})", tipo, mejor_global[0])
            continue

        # Atascado: detención o reinicio
        if reinicios >= max_reinicios:
            fila(estado, vecinos_txt, "—", "detención",
                 mejor_global[0] if mejor_global else None)
            terminacion = atascado if reinicios == 0 else f"reinicios agotados; último: {atascado}"
            break
        reinicios += 1
        # Reinicio aleatorio sin repetir puntos de partida mientras queden nodos
        disponibles = [n for n in grafo if n not in usados] or list(grafo)
        nuevo = rng.choice(disponibles)
        usados.add(nuevo)
        fila(estado, vecinos_txt, f"reinicio {reinicios} → {nuevo}", "reinicio",
             mejor_global[0] if mejor_global else None)
        estado, ruta, valor, laterales = nuevo, [nuevo], None, 0
        r["orden_expansion"].append(nuevo)

    r["reinicios"] = reinicios
    r["terminacion"] = terminacion
    r["iteraciones"] = len(r["traza"])
    r["nodos_expandidos"] = len(r["orden_expansion"])
    if terminacion == "objetivo alcanzado":
        r["ruta"] = ruta
        r["exito"] = True
    elif objetivo is None:
        # Sin objetivo: la solución es la mejor escalada encontrada
        r["ruta"] = mejor_global[1] if mejor_global else [estado]
        r["exito"] = True
    r["mejor_valor"] = mejor_global[0] if mejor_global else None
    r["mejor_estado"] = mejor_global[1][-1] if mejor_global else estado
    r["mejor_ruta"] = mejor_global[1] if mejor_global else [estado]  # aunque no se llegue al objetivo
    if r["ruta"] is not None:
        r["longitud"] = len(r["ruta"]) - 1
        # En Hill Climbing es la SUMA DE EVALUACIONES de los movimientos, no un costo g(n)
        r["costo_total"] = costo_ruta(grafo, r["ruta"])
        r["notas"].append("costo_total = suma de evaluaciones f(A,B) de la ruta (no es g(n)).")
    return r


# ---------------------------------------------------------------------------
# Algoritmo genético (opcional) sobre el esquema de optimización (sección 4.5)
# ---------------------------------------------------------------------------
@_medido
def genetico(problema, modo="maximizar", tam_poblacion=10, generaciones=30,
             prob_cruce=0.8, prob_mutacion=0.1, semilla=0, **params):
    """problema = hechos["optimizacion"] (xs y valores_objetivo).

    Codificación: el individuo es el índice de x en binario (bits suficientes
    para cubrir el dominio; índices fuera de rango se recortan al máximo).
    Selección por torneo de 2, cruce de un punto, mutación bit a bit y
    elitismo de 1. Traza: generacion, mejor_fitness, fitness_promedio,
    tamano_poblacion, evaluaciones_acumuladas.
    """
    parametros = dict(modo=modo, tam_poblacion=tam_poblacion, generaciones=generaciones,
                      prob_cruce=prob_cruce, prob_mutacion=prob_mutacion, semilla=semilla)
    xs, vals = problema["xs"], problema["valores_objetivo"]
    r = _resultado("Genético", None, None, parametros)
    rng = random.Random(semilla)
    n = len(xs)
    bits = max(1, math.ceil(math.log2(n)))
    maximizar = modo == "maximizar"
    evaluaciones = 0

    def decodificar(ind):
        return min(int("".join(map(str, ind)), 2), n - 1)

    def fitness(ind):
        nonlocal evaluaciones
        evaluaciones += 1
        return vals[decodificar(ind)]

    def es_mejor(a, b):
        return a > b if maximizar else a < b

    poblacion = [[rng.randint(0, 1) for _ in range(bits)] for _ in range(tam_poblacion)]
    mejor_ind, mejor_fit = None, None
    estancadas = 0
    for gen in range(generaciones + 1):
        fits = [fitness(ind) for ind in poblacion]
        idx = (max if maximizar else min)(range(len(poblacion)), key=fits.__getitem__)
        if mejor_fit is None or es_mejor(fits[idx], mejor_fit):
            mejor_ind, mejor_fit, estancadas = list(poblacion[idx]), fits[idx], 0
        else:
            estancadas += 1
        r["traza"].append({"generacion": gen, "mejor_fitness": mejor_fit,
                           "fitness_promedio": round(sum(fits) / len(fits), 3),
                           "tamano_poblacion": len(poblacion), "evaluaciones_acumuladas": evaluaciones})
        r["orden_expansion"].append(xs[decodificar(poblacion[idx])])
        if gen == generaciones:
            break

        def torneo():
            a, b = rng.randrange(len(poblacion)), rng.randrange(len(poblacion))
            return poblacion[a] if es_mejor(fits[a], fits[b]) or fits[a] == fits[b] else poblacion[b]

        nueva = [list(mejor_ind)]  # elitismo
        while len(nueva) < tam_poblacion:
            p1, p2 = torneo(), torneo()
            if rng.random() < prob_cruce and bits > 1:
                corte = rng.randint(1, bits - 1)
                hijo = p1[:corte] + p2[corte:]
            else:
                hijo = list(p1)
            hijo = [1 - b if rng.random() < prob_mutacion else b for b in hijo]
            nueva.append(hijo)
        poblacion = nueva

    x_mejor = xs[decodificar(mejor_ind)]
    optimo = problema["max_global"] if maximizar else problema["min_global"]
    r["ruta"] = [x_mejor]
    r["mejor_estado"] = x_mejor
    r["mejor_valor"] = mejor_fit
    r["costo_total"] = mejor_fit
    r["iteraciones"] = generaciones
    r["nodos_expandidos"] = evaluaciones  # evaluaciones de la función objetivo
    r["evaluaciones"] = evaluaciones
    r["exito"] = True
    r["terminacion"] = ("convergencia al óptimo global" if mejor_fit == optimo[1]
                        else "límite de generaciones")
    r["notas"].append(f"Codificación binaria de {bits} bits del índice de x. "
                      f"Óptimo global conocido: x={optimo[0]} (valor {optimo[1]}).")
    return r


# Registro para la interfaz y el motor de reglas
ALGORITMOS = {
    "BFS": bfs,
    "DFS": dfs,
    "UCS": ucs,
    "Greedy": greedy,
    "A*": a_estrella,
    "Hill Climbing": hill_climbing,
}
