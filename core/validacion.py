"""Módulos 1 y 2: carga de JSON, identificación de la estructura y validación.

Produce un diccionario de "hechos" que consumen el motor de reglas, los
algoritmos y la interfaz. No depende de Streamlit.

Representación normalizada de grafos (clave "grafo" en los hechos):
    {nodo: {vecino: costo}}   (lista simple => costo 1 por arista)
"""

import json
import numbers

TIPOS = ("lista_simple", "ponderado", "laberinto", "heuristico", "optimizacion")


# ---------------------------------------------------------------------------
# Módulo 1: carga
# ---------------------------------------------------------------------------
def cargar_json(texto):
    """Convierte texto (str o bytes) a objeto Python sin lanzar excepciones.

    Devuelve (datos, error). Si todo va bien error es None; si no, datos es None
    y error es un mensaje claro con línea y columna.
    """
    try:
        if isinstance(texto, (bytes, bytearray)):
            texto = texto.decode("utf-8-sig")
        else:
            texto = texto.lstrip("﻿")
    except UnicodeDecodeError as e:
        return None, f"El archivo no está codificado en UTF-8: {e}"

    if not texto.strip():
        return None, "El archivo está vacío."
    try:
        return json.loads(texto), None
    except json.JSONDecodeError as e:
        return None, (
            f"JSON mal formado (línea {e.lineno}, columna {e.colno}): {e.msg}. "
            "Revisa comas, comillas dobles y llaves/corchetes de cierre."
        )


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def _es_numero(x):
    return isinstance(x, numbers.Real) and not isinstance(x, bool)


def _hechos_vacios():
    return {
        "tipo": None,
        "valido": False,
        "errores": [],
        "advertencias": [],
        "nodos": [],
        "num_nodos": 0,
        "num_aristas": 0,
        "tiene_costos": False,
        "costos_no_negativos": None,
        "costos_simetricos": None,
        "es_reciproco": None,
        "tiene_ciclos": None,
        "es_conexo": None,
        "es_arbol": None,
        "raiz": None,
        "tiene_heuristica": False,
        "heuristica_faltante": [],
        "grafo": None,        # {nodo: {vecino: costo}}
        "heuristica": None,   # {nodo: h}
        "laberinto": None,    # info de la matriz
        "optimizacion": None,  # info del problema de optimización
    }


# ---------------------------------------------------------------------------
# Grafos: normalización
# ---------------------------------------------------------------------------
def _clasificar_grafo(g):
    """Devuelve 'lista_simple', 'ponderado' o None si no es reconocible."""
    if not isinstance(g, dict) or not g:
        return None
    valores = list(g.values())
    if all(isinstance(v, list) for v in valores):
        # Formato de la sección 4.4: [["A", 2], ["B", 4]] => ponderado
        no_vacias = [v for v in valores if v]
        if no_vacias and all(
            all(isinstance(e, list) and len(e) == 2 and isinstance(e[0], str) for e in v)
            for v in no_vacias
        ):
            return "ponderado"
        return "lista_simple"
    if all(isinstance(v, dict) for v in valores):
        return "ponderado"
    return None


def _normalizar_grafo(g, tipo, errores, advertencias):
    """Convierte a {nodo: {vecino: costo}} acumulando errores/advertencias."""
    norm = {}
    for nodo, vecinos in g.items():
        norm[nodo] = {}
        if tipo == "lista_simple":
            pares = []
            for v in vecinos:
                if isinstance(v, str):
                    pares.append((v, 1))
                elif _es_numero(v):
                    advertencias.append(
                        f"El vecino {v!r} de '{nodo}' es numérico; se interpreta como el nodo '{v}'."
                    )
                    pares.append((str(v), 1))
                else:
                    errores.append(
                        f"Arista inválida en '{nodo}': el vecino {v!r} debe ser un nombre de nodo (texto)."
                    )
        elif isinstance(vecinos, list):  # [["A", 2], ...]
            pares = [(e[0], e[1]) for e in vecinos]
        else:
            pares = list(vecinos.items())

        for vecino, costo in pares:
            if tipo != "lista_simple" and not _es_numero(costo):
                errores.append(
                    f"Costo no numérico en la arista {nodo} -> {vecino}: {costo!r}. "
                    "Usa un número (ej. 3 o 2.5)."
                )
                continue
            if vecino in norm[nodo]:
                advertencias.append(f"Arista duplicada {nodo} -> {vecino}; se conserva la primera.")
                continue
            norm[nodo][vecino] = costo

    # Referencias a nodos inexistentes
    for nodo, vecinos in norm.items():
        for vecino in vecinos:
            if vecino not in norm:
                errores.append(
                    f"El nodo '{nodo}' apunta a '{vecino}', pero '{vecino}' no está definido. "
                    f"Agrega \"{vecino}\": [] (o {{}}) o corrige el nombre."
                )
    return norm


# ---------------------------------------------------------------------------
# Grafos: propiedades estructurales
# ---------------------------------------------------------------------------
def _aristas_no_dirigidas(grafo):
    pares = set()
    for u, vecinos in grafo.items():
        for v in vecinos:
            pares.add(tuple(sorted((u, v))) if u != v else (u, u))
    return pares


def _es_reciproco(grafo):
    return all(u in grafo.get(v, {}) for u, vecinos in grafo.items() for v in vecinos)


def _es_conexo_no_dirigido(grafo):
    if not grafo:
        return False
    ady = {n: set() for n in grafo}
    for u, vecinos in grafo.items():
        for v in vecinos:
            ady[u].add(v)
            ady[v].add(u)
    inicio = next(iter(grafo))
    vistos, pila = {inicio}, [inicio]
    while pila:
        for v in ady[pila.pop()]:
            if v not in vistos:
                vistos.add(v)
                pila.append(v)
    return len(vistos) == len(grafo)


def _ciclo_no_dirigido(grafo):
    """Union-find sobre aristas no dirigidas únicas (A<->B cuenta una vez)."""
    padre = {n: n for n in grafo}

    def raiz(x):
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x

    for u, v in _aristas_no_dirigidas(grafo):
        if u == v:
            return True
        ru, rv = raiz(u), raiz(v)
        if ru == rv:
            return True
        padre[ru] = rv
    return False


def _ciclo_dirigido(grafo):
    BLANCO, GRIS, NEGRO = 0, 1, 2
    color = {n: BLANCO for n in grafo}
    for inicio in grafo:
        if color[inicio] != BLANCO:
            continue
        color[inicio] = GRIS
        pila = [(inicio, iter(grafo[inicio]))]
        while pila:
            nodo, it = pila[-1]
            siguiente = next(it, None)
            if siguiente is None:
                color[nodo] = NEGRO
                pila.pop()
            elif color[siguiente] == GRIS:
                return True
            elif color[siguiente] == BLANCO:
                color[siguiente] = GRIS
                pila.append((siguiente, iter(grafo[siguiente])))
    return False


def _raiz_arbol_dirigido(grafo):
    """Devuelve la raíz si el grafo dirigido es un árbol (raíz única con
    grado de entrada 0, los demás con grado de entrada 1, todo alcanzable)."""
    grado_entrada = {n: 0 for n in grafo}
    for vecinos in grafo.values():
        for v in vecinos:
            grado_entrada[v] += 1
    raices = [n for n, g in grado_entrada.items() if g == 0]
    if len(raices) != 1 or any(g > 1 for g in grado_entrada.values()):
        return None
    vistos, pila = {raices[0]}, [raices[0]]
    while pila:
        for v in grafo[pila.pop()]:
            if v not in vistos:
                vistos.add(v)
                pila.append(v)
    return raices[0] if len(vistos) == len(grafo) else None


def _llenar_propiedades(h, grafo):
    """Calcula los hechos estructurales sobre un grafo ya normalizado."""
    h["grafo"] = grafo
    h["nodos"] = list(grafo)
    h["num_nodos"] = len(grafo)

    reciproco = _es_reciproco(grafo)
    h["es_reciproco"] = reciproco
    # Si es recíproco contamos aristas no dirigidas; si no, aristas dirigidas.
    h["num_aristas"] = (
        len(_aristas_no_dirigidas(grafo)) if reciproco
        else sum(len(v) for v in grafo.values())
    )

    costos = [c for vecinos in grafo.values() for c in vecinos.values()]
    h["costos_no_negativos"] = all(c >= 0 for c in costos)
    negativas = [f"{u}->{v} ({c})" for u, vs in grafo.items() for v, c in vs.items() if c < 0]
    if negativas:
        h["advertencias"].append(
            "Costos negativos en: " + ", ".join(negativas)
            + ". UCS y A* no pueden ejecutarse (requieren costos >= 0)."
        )

    if reciproco:
        asimetricas = sorted({
            tuple(sorted((u, v))) for u, vs in grafo.items() for v, c in vs.items()
            if grafo[v][u] != c
        })
        h["costos_simetricos"] = not asimetricas
        if asimetricas:
            h["advertencias"].append(
                "Las conexiones son recíprocas pero con costos distintos en: "
                + ", ".join(f"{a}<->{b}" for a, b in asimetricas)
                + ". Conviene tratarlo como dirigido."
            )

    h["es_conexo"] = _es_conexo_no_dirigido(grafo)
    if not h["es_conexo"]:
        h["advertencias"].append(
            "El grafo no es conexo: algunos pares de nodos no tendrán camino."
        )

    if reciproco:
        # Interpretación no dirigida
        h["tiene_ciclos"] = _ciclo_no_dirigido(grafo)
        h["es_arbol"] = h["es_conexo"] and not h["tiene_ciclos"]
        h["raiz"] = None  # en no dirigido cualquier nodo puede ser raíz
    else:
        h["tiene_ciclos"] = _ciclo_dirigido(grafo)
        h["raiz"] = _raiz_arbol_dirigido(grafo)
        h["es_arbol"] = h["raiz"] is not None
        h["advertencias"].append(
            "Hay conexiones sin su inversa: se interpreta como grafo DIRIGIDO "
            "(confirmar en las preguntas)."
        )


# ---------------------------------------------------------------------------
# Analizadores por tipo
# ---------------------------------------------------------------------------
def _analizar_grafo(h, g, tipo):
    h["tipo"] = tipo
    h["tiene_costos"] = tipo == "ponderado"
    grafo = _normalizar_grafo(g, tipo, h["errores"], h["advertencias"])
    if h["errores"]:
        return
    _llenar_propiedades(h, grafo)
    if tipo == "lista_simple":
        h["advertencias"].append(
            "Grafo sin costos: si se ejecuta UCS se asume costo unitario 1 por conexión."
        )


def _analizar_laberinto(h, lab):
    h["tipo"] = "laberinto"
    e = h["errores"]
    if not isinstance(lab, list) or not lab:
        e.append("'laberinto' debe ser una lista no vacía de filas, ej. [[0,1],[0,0]].")
        return
    if not all(isinstance(f, list) for f in lab):
        e.append("Cada fila de 'laberinto' debe ser una lista de 0/1.")
        return
    anchos = [len(f) for f in lab]
    if anchos[0] == 0:
        e.append("La primera fila del laberinto está vacía.")
    for i, ancho in enumerate(anchos):
        if ancho != anchos[0]:
            e.append(
                f"La fila {i} tiene {ancho} columnas y la fila 0 tiene {anchos[0]}: "
                "todas las filas deben medir lo mismo."
            )
    for i, fila in enumerate(lab):
        for j, v in enumerate(fila):
            if isinstance(v, bool) or v not in (0, 1):
                e.append(f"Celda ({i},{j}) = {v!r}: solo se permiten 0 (libre) y 1 (pared).")
    if e:
        return

    filas, cols = len(lab), anchos[0]
    libres = [(i, j) for i in range(filas) for j in range(cols) if lab[i][j] == 0]
    if not libres:
        h["advertencias"].append("El laberinto no tiene celdas libres.")

    # Grafo implícito con 4 movimientos y costo 1 (nodos "(f,c)")
    grafo = {}
    for i, j in libres:
        vecinos = {}
        for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            a, b = i + di, j + dj
            if 0 <= a < filas and 0 <= b < cols and lab[a][b] == 0:
                vecinos[f"({a},{b})"] = 1
        grafo[f"({i},{j})"] = vecinos

    h["laberinto"] = {
        "matriz": lab,
        "filas": filas,
        "columnas": cols,
        "celdas_libres": len(libres),
        "paredes": filas * cols - len(libres),
        "movimientos": "4 direcciones (por defecto)",
        "costo_movimiento": 1,
    }
    if grafo:
        _llenar_propiedades(h, grafo)
    h["tiene_costos"] = False
    h["advertencias"].append(
        "Inicio y objetivo se piden como (fila, columna) en la interfaz; deben ser celdas 0. "
        "Se puede usar distancia Manhattan como heurística (4 movimientos unitarios)."
    )


def _analizar_heuristico(h, datos):
    g = datos["grafo"]
    sub = _clasificar_grafo(g)
    if sub is None:
        h["tipo"] = "heuristico"
        h["errores"].append(
            "'grafo' debe ser una lista de adyacencia: {\"A\": [\"B\"]} o {\"A\": {\"B\": 2}}."
        )
        return
    _analizar_grafo(h, g, sub)
    h["tipo"] = "heuristico"
    h["subtipo_grafo"] = sub
    if h["errores"]:
        return

    heur = datos.get("heuristica")
    if heur is None:
        h["advertencias"].append(
            "No hay 'heuristica': Greedy y A* no pueden ejecutarse hasta cargar h(n)."
        )
        h["heuristica_faltante"] = list(h["nodos"])
        return
    if not isinstance(heur, dict):
        h["errores"].append("'heuristica' debe ser un objeto {\"nodo\": valor}.")
        return

    limpia = {}
    for nodo, val in heur.items():
        if nodo not in h["grafo"]:
            h["advertencias"].append(f"La heurística menciona '{nodo}', que no existe en el grafo; se ignora.")
        elif not _es_numero(val):
            h["errores"].append(f"h({nodo}) = {val!r} no es numérico.")
        else:
            if val < 0:
                h["advertencias"].append(f"h({nodo}) = {val} es negativa; una heurística admisible debe ser >= 0.")
            limpia[nodo] = val
    if h["errores"]:
        return

    faltan = [n for n in h["nodos"] if n not in limpia]
    h["heuristica"] = limpia
    h["heuristica_faltante"] = faltan
    h["tiene_heuristica"] = not faltan
    if faltan:
        h["advertencias"].append(
            "Falta h(n) para: " + ", ".join(faltan) + ". Greedy y A* requieren h(n) en todos los nodos."
        )
    ceros = [n for n, v in limpia.items() if v == 0]
    if ceros:
        h["objetivo_sugerido"] = ceros[0] if len(ceros) == 1 else ceros
        h["advertencias"].append(
            "La heurística vale 0 en: " + ", ".join(ceros)
            + ". Probablemente fue calculada para ese destino; si cambias el objetivo, debe actualizarse."
        )


def _analizar_optimizacion(h, datos):
    h["tipo"] = "optimizacion"
    e = h["errores"]
    dom = datos.get("dominio")
    vals = datos.get("valores_objetivo")

    if not isinstance(dom, dict):
        e.append("Falta 'dominio' como objeto {\"min\": 0, \"max\": 10, \"paso\": 1}.")
    else:
        for k in ("min", "max", "paso"):
            if not _es_numero(dom.get(k)):
                e.append(f"dominio.{k} falta o no es numérico.")
    if not isinstance(vals, list) or not vals:
        e.append("Falta 'valores_objetivo' como lista no vacía de números.")
    else:
        malos = [i for i, v in enumerate(vals) if not _es_numero(v)]
        if malos:
            e.append(f"valores_objetivo tiene valores no numéricos en las posiciones {malos}.")
    if e:
        return

    if dom["paso"] <= 0:
        e.append("dominio.paso debe ser mayor que 0.")
    if dom["max"] < dom["min"]:
        e.append("dominio.max debe ser mayor o igual que dominio.min.")
    if e:
        return
    esperados = int(round((dom["max"] - dom["min"]) / dom["paso"])) + 1
    if esperados != len(vals):
        e.append(
            f"El dominio genera {esperados} valores de x pero 'valores_objetivo' tiene {len(vals)}: "
            "deben coincidir (un valor por cada x)."
        )
        return

    xs = [dom["min"] + i * dom["paso"] for i in range(esperados)]
    i_max = max(range(len(vals)), key=vals.__getitem__)
    i_min = min(range(len(vals)), key=vals.__getitem__)
    h["optimizacion"] = {
        "problema": datos.get("problema", "sin_nombre"),
        "dominio": dom,
        "xs": xs,
        "valores_objetivo": vals,
        "num_soluciones": len(vals),
        "max_global": (xs[i_max], vals[i_max]),
        "min_global": (xs[i_min], vals[i_min]),
    }
    h["nodos"] = xs
    h["num_nodos"] = len(xs)
    h["tiene_costos"] = True
    h["advertencias"].append(
        "Esquema de optimización: aplica algoritmo genético (y Hill Climbing sobre x vecinos). "
        "Falta indicar si se maximiza o minimiza."
    )


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------
def analizar(datos):
    """Recibe el JSON ya cargado y devuelve el diccionario de hechos."""
    h = _hechos_vacios()
    try:
        if not isinstance(datos, dict):
            h["errores"].append(
                "Estructura desconocida: el JSON debe ser un objeto { ... }, "
                f"no {type(datos).__name__}."
            )
        elif "laberinto" in datos:
            _analizar_laberinto(h, datos["laberinto"])
        elif datos.get("tipo") == "optimizacion":
            _analizar_optimizacion(h, datos)
        elif "grafo" in datos:
            _analizar_heuristico(h, datos)
        else:
            tipo = _clasificar_grafo(datos)
            if tipo is None:
                h["errores"].append(
                    "Estructura desconocida. Formatos aceptados: lista simple {\"A\": [\"B\"]}, "
                    "ponderado {\"A\": {\"B\": 2}}, laberinto {\"laberinto\": [[0,1]]}, "
                    "heurístico {\"grafo\": {...}, \"heuristica\": {...}} u optimización "
                    "{\"tipo\": \"optimizacion\", ...}. No mezcles listas y objetos entre nodos."
                )
            else:
                _analizar_grafo(h, datos, tipo)
    except Exception as ex:  # nunca tumbar la interfaz
        h["errores"].append(f"Error inesperado al analizar: {type(ex).__name__}: {ex}")

    h["valido"] = not h["errores"]
    return h
