"""Módulo 6: ejecución de experimentos, tabla comparativa, condiciones y conclusión automática.

resultados = {etiqueta: resultado_de_algoritmo}  (ver core/algoritmos.py)
"""

import pandas as pd

from core.algoritmos import ALGORITMOS, genetico

ALGS_RUTA = {"BFS", "DFS", "UCS", "Greedy", "A*"}
ALGS_OPT = {"Hill Climbing", "Genético"}

CRITERIOS = {
    "costo": ("costo_total", "menor costo total", "min"),
    "pasos": ("longitud", "menor número de pasos (aristas)", "min"),
    "nodos": ("nodos_expandidos", "menos nodos expandidos / evaluaciones", "min"),
    "tiempo": ("tiempo_ms", "menor tiempo de ejecución", "min"),
    "valor": ("mejor_valor", "mejor valor de la función objetivo", None),  # max o min según modo
}
CRITERIO_DE_METRICA = {"costo_total": "costo", "longitud": "pasos", "nodos_expandidos": "nodos",
                       "tiempo_ms": "tiempo", "mejor_valor": "valor"}


# ---------------------------------------------------------------------------
# Ejecución
# ---------------------------------------------------------------------------
def ejecutar_experimento(plan, hechos, ejecuciones=None):
    """Corre cada ejecución del experimento por separado. Un fallo en un
    algoritmo no detiene a los demás: queda registrado en su resultado."""
    norm = plan["normalizado"]
    resultados = {}
    for c in ejecuciones if ejecuciones is not None else plan["ejecuciones"]:
        try:
            if c["algoritmo"] == "Genético":
                r = genetico(hechos["optimizacion"], **c["params"])
            else:
                r = ALGORITMOS[c["algoritmo"]](norm["grafo"], norm["inicio"], norm["objetivo"],
                                               norm["heuristica"], **c["params"])
        except Exception as ex:  # nunca tumbar la interfaz
            r = {"algoritmo": c["algoritmo"], "error": f"{type(ex).__name__}: {ex}", "traza": [],
                 "orden_expansion": [], "ruta": None, "exito": False, "terminacion": "error de ejecución",
                 "parametros": c["params"], "notas": []}
        r["etiqueta"] = c["etiqueta"]
        r["notas_normalizacion"] = list(plan.get("notas", []))
        resultados[c["etiqueta"]] = r
    return resultados


# ---------------------------------------------------------------------------
# Tabla
# ---------------------------------------------------------------------------
def tabla_comparativa(resultados):
    filas = []
    for etiqueta, r in resultados.items():
        filas.append({
            "algoritmo": etiqueta,
            "exito": r.get("exito"),
            "longitud": r.get("longitud"),
            "costo_total": r.get("costo_total"),
            "mejor_valor": r.get("mejor_valor"),
            "nodos_expandidos": r.get("nodos_expandidos"),
            "iteraciones": r.get("iteraciones"),
            "tiempo_ms": round(r.get("tiempo_ms") or 0, 4),
            "memoria_kb": round(r.get("memoria_kb") or 0, 2),
            "terminacion": r.get("terminacion"),
        })
    df = pd.DataFrame(filas)
    if not df.empty and df["mejor_valor"].isna().all():
        df = df.drop(columns=["mejor_valor"])
    return df  # en el Genético, nodos_expandidos = evaluaciones de la función objetivo


# ---------------------------------------------------------------------------
# Condiciones de comparación (sección 9.4)
# ---------------------------------------------------------------------------
def verificar_condiciones(resultados, config=None):
    """config: {archivo, experimento, inicio, objetivo, heuristica_origen, ...}.
    Devuelve {comparable, advertencias, condiciones}."""
    config = config or {}
    adv, cond = [], []
    rs = list(resultados.values())
    if not rs:
        return {"comparable": False, "advertencias": ["No hay resultados que comparar."], "condiciones": []}

    algs = {r.get("algoritmo") for r in rs}
    if algs & ALGS_RUTA and algs & ALGS_OPT:
        adv.append("Se mezclan búsquedas de caminos con algoritmos de optimización (Hill Climbing/Genético): "
                   "no comparten objetivo (costo acumulado g(n) vs. evaluación local/fitness); "
                   "la comparación directa no es válida.")
    if "Genético" in algs and "Hill Climbing" in algs and config.get("tipo") != "optimizacion":
        adv.append("Genético y Hill Climbing solo son comparables si optimizan la misma función objetivo.")

    extremos = {(r.get("inicio"), r.get("objetivo")) for r in rs if r.get("algoritmo") in ALGS_RUTA}
    if len(extremos) > 1:
        adv.append(f"Las ejecuciones no comparten inicio/objetivo: {sorted(map(str, extremos))}.")
    elif extremos:
        i, o = next(iter(extremos))
        cond.append(f"Objetivo común: ruta de {i} a {o} en todas las búsquedas.")

    cond.append(f"Entrada equivalente: mismo archivo ({config.get('archivo', '—')}) y mismo grafo normalizado.")
    for etiqueta, r in resultados.items():
        params = {k: v for k, v in (r.get("parametros") or {}).items()}
        cond.append(f"Configuración {etiqueta}: {params if params else 'sin parámetros adicionales'}.")
        if r.get("error"):
            adv.append(f"{etiqueta} no se ejecutó correctamente: {r['error']}")
    semillas = {r.get("parametros", {}).get("semilla") for r in rs if "semilla" in (r.get("parametros") or {})}
    if semillas:
        cond.append(f"Reproducibilidad: semilla(s) {sorted(semillas)} registradas.")
    if config.get("heuristica_origen") and algs & {"Greedy", "A*"}:
        cond.append(f"Greedy y A* usan la misma h(n) ({config['heuristica_origen']}).")
    cond.append("Métricas consistentes: tiempo en ms (perf_counter), memoria pico en KB (tracemalloc), "
                "costo = suma de pesos de la ruta, longitud = número de aristas.")
    if any(r.get("algoritmo") == "Hill Climbing" for r in rs):
        cond.append("En Hill Climbing 'costo_total' es la suma de evaluaciones f(A,B) de la ruta, no un costo g(n).")
    return {"comparable": not any("no es válida" in a or "no comparten" in a for a in adv),
            "advertencias": adv, "condiciones": cond}


# ---------------------------------------------------------------------------
# Conclusión automática (sección 9.6)
# ---------------------------------------------------------------------------
def _fmt(x):
    if x is None:
        return "—"
    if isinstance(x, float):
        return str(int(x)) if x.is_integer() else f"{x:.4g}"
    return str(x)


def _mejores(resultados, metrica, sentido):
    candidatos = {e: r.get(metrica) for e, r in resultados.items()
                  if r.get("exito") and r.get(metrica) is not None}
    if not candidatos:
        return [], None
    mejor = (min if sentido == "min" else max)(candidatos.values())
    return [e for e, v in candidatos.items() if v == mejor], mejor


def _evaluar_hipotesis(exp_id, R, modo):
    """Devuelve (veredicto, explicación) usando la evidencia medida."""
    por_alg = {r.get("algoritmo"): r for r in R.values()}
    ok = lambda a: a in por_alg and por_alg[a].get("exito")  # noqa: E731
    if exp_id in ("E1", "E2", "E5") and not any(r.get("exito") for r in R.values()):
        return "no aplicable", "Ningún algoritmo encontró camino: la hipótesis sobre rutas no puede contrastarse."

    if exp_id == "E1":
        if not all(ok(a) for a in ("UCS", "BFS", "DFS") if a in por_alg):
            return "no concluyente", "Algún algoritmo no encontró ruta."
        u, b = por_alg.get("UCS"), por_alg.get("BFS")
        partes = []
        if u and b:
            c1 = all(u["costo_total"] <= r["costo_total"] for r in R.values() if r.get("exito"))
            c2 = all(b["longitud"] <= r["longitud"] for r in R.values() if r.get("exito"))
            partes.append(f"UCS obtuvo el menor costo ({_fmt(u['costo_total'])}): {'sí' if c1 else 'no'}")
            partes.append(f"BFS obtuvo la menor longitud ({b['longitud']} aristas): {'sí' if c2 else 'no'}")
            difiere = b["costo_total"] > u["costo_total"]
            partes.append("BFS pagó más costo que UCS" if difiere else "BFS coincidió en costo con UCS en esta instancia")
            v = "confirmada" if c1 and c2 else ("parcialmente confirmada" if c1 or c2 else "refutada")
            return v, "; ".join(partes) + "."
    if exp_id == "E2":
        a, u, g = por_alg.get("A*"), por_alg.get("UCS"), por_alg.get("Greedy")
        if not (a and u and ok("A*") and ok("UCS")):
            return "no concluyente", "Faltan resultados de A* o UCS."
        c1 = a["costo_total"] == u["costo_total"]
        c2 = a["nodos_expandidos"] <= u["nodos_expandidos"]
        partes = [f"A* igualó el costo de UCS ({_fmt(a['costo_total'])} vs {_fmt(u['costo_total'])}): {'sí' if c1 else 'no'}",
                  f"A* expandió ≤ nodos que UCS ({a['nodos_expandidos']} vs {u['nodos_expandidos']}): {'sí' if c2 else 'no'}"]
        c3 = True
        if g and ok("Greedy"):
            c3 = g["nodos_expandidos"] <= a["nodos_expandidos"]
            partes.append(f"Greedy expandió ≤ nodos que A* ({g['nodos_expandidos']} vs {a['nodos_expandidos']}): {'sí' if c3 else 'no'}")
            partes.append("Greedy no fue óptimo" if g["costo_total"] > u["costo_total"]
                          else "Greedy también fue óptimo en esta instancia (posible, no garantizado)")
        v = "confirmada" if c1 and c2 and c3 else ("parcialmente confirmada" if c1 or c2 else "refutada")
        return v, "; ".join(partes) + "."
    if exp_id == "E3":
        vals = [r.get("mejor_valor") for r in R.values()]
        evals = [r.get("nodos_expandidos") or 0 for r in R.values()]
        if None in vals or len(vals) < 2:
            return "no concluyente", "Faltan valores de alguna configuración."
        mejor_o_igual = (lambda a, b: b >= a) if modo != "minimizar" else (lambda a, b: b <= a)
        monotono = all(mejor_o_igual(vals[i], vals[i + 1]) for i in range(len(vals) - 1))
        mejora = vals[-1] != vals[0]
        primero = list(R.values())[0]
        por_config = ", ".join(f"{e}={_fmt(r.get('mejor_valor'))}" for e, r in R.items())
        partes = [f"Mejores valores por configuración: {por_config}",
                  f"evaluaciones/estados: {evals}",
                  f"la versión sin laterales terminó por '{primero.get('terminacion')}'"]
        if monotono and mejora:
            return "confirmada", "; ".join(partes) + "."
        if monotono:
            return "parcialmente confirmada", "; ".join(partes) + ". Laterales y reinicios no empeoraron, pero tampoco mejoraron el valor en esta instancia."
        return "refutada", "; ".join(partes) + "."
    if exp_id == "E4":
        g, h = por_alg.get("Genético"), por_alg.get("Hill Climbing")
        if not (g and h):
            return "no concluyente", "Faltan resultados del Genético o de Hill Climbing."
        maxi = modo != "minimizar"
        c1 = (g["mejor_valor"] > h["mejor_valor"]) if maxi else (g["mejor_valor"] < h["mejor_valor"])
        c2 = g["nodos_expandidos"] > h["nodos_expandidos"]
        partes = [f"Genético={_fmt(g['mejor_valor'])} (x={g.get('mejor_estado')}) vs Hill Climbing={_fmt(h['mejor_valor'])} "
                  f"(x={h.get('mejor_estado')}, terminó por '{h.get('terminacion')}')",
                  f"evaluaciones: Genético {g['nodos_expandidos']} vs Hill Climbing {h['nodos_expandidos']}"]
        v = "confirmada" if c1 and c2 else ("parcialmente confirmada" if c1 or c2 else "refutada")
        return v, "; ".join(partes) + "."
    if exp_id == "E5":
        b, d = por_alg.get("BFS"), por_alg.get("DFS")
        if not (b and d and ok("BFS") and ok("DFS")):
            return "no concluyente", "BFS o DFS no encontró ruta."
        c1 = b["longitud"] <= d["longitud"]
        return ("confirmada" if c1 else "refutada",
                f"BFS longitud {b['longitud']} vs DFS {d['longitud']}; expandidos BFS {b['nodos_expandidos']} vs DFS {d['nodos_expandidos']}.")
    return "no concluyente", "Experimento sin criterio de verificación definido."


def conclusion_automatica(resultados, criterio, experimento=None, contexto=None):
    """Texto (markdown) con la estructura de la sección 9.6:
    Criterio prioritario → Resultados medidos → Algoritmo favorecido → Justificación → Limitaciones,
    más el veredicto sobre la hipótesis del experimento."""
    ctx = contexto or {}
    if not resultados:
        return "No hay resultados para concluir."
    metrica, nombre_criterio, sentido = CRITERIOS[criterio]
    modo = ctx.get("modo", "maximizar")
    if criterio == "valor":
        sentido = "min" if modo == "minimizar" else "max"
    R = resultados
    algs = {e: r.get("algoritmo") for e, r in R.items()}
    exitosos = [e for e, r in R.items() if r.get("exito")]
    fallidos = [e for e, r in R.items() if not r.get("exito")]

    # 1. Criterio prioritario
    lineas = [f"**1. Criterio prioritario:** {nombre_criterio} (`{metrica}`"
              + (f", {modo}" if criterio == "valor" else "") + ")."]

    # 2. Resultados medidos
    medidos = []
    for e, r in R.items():
        if r.get("exito"):
            campos = [(metrica, r.get(metrica)), ("costo_total", r.get("costo_total")), ("longitud", r.get("longitud")),
                      ("nodos_expandidos", r.get("nodos_expandidos")), ("tiempo_ms", round(r.get("tiempo_ms") or 0, 3))]
            vistos, partes = set(), []
            for k, v in campos:
                if k not in vistos and v is not None:
                    vistos.add(k)
                    partes.append(f"{k}={_fmt(v)}")
            medidos.append(f"{e}: " + ", ".join(partes))
        else:
            medidos.append(f"{e}: sin solución ({r.get('terminacion')})")
    lineas.append("**2. Resultados medidos:**\n" + "\n".join(f"   - {m}" for m in medidos))

    # 3. Algoritmo favorecido (con empates)
    ganadores, mejor = _mejores(R, metrica, sentido)
    if not ganadores:
        favorecido = "Ninguno: ningún algoritmo obtuvo solución válida con este criterio."
    elif len(ganadores) == 1:
        favorecido = f"{ganadores[0]} ({metrica} = {_fmt(mejor)})."
    else:
        favorecido = f"Empate entre {', '.join(ganadores)} ({metrica} = {_fmt(mejor)}); no hay ganador único."
    lineas.append(f"**3. Algoritmo favorecido:** {favorecido}")

    # 4. Justificación
    just = []
    rutas = [e for e in exitosos if algs[e] in ALGS_RUTA]
    if rutas:
        min_pasos, vp = _mejores({e: R[e] for e in rutas}, "longitud", "min")
        min_costo, vc = _mejores({e: R[e] for e in rutas}, "costo_total", "min")
        just.append(f"Menos pasos: {', '.join(min_pasos)} ({vp} aristas). Menor costo entre las alternativas: "
                    f"{', '.join(min_costo)} (costo {_fmt(vc)}).")
        if not set(min_pasos) & set(min_costo):
            just.append("La ruta con menos pasos NO es la de menor costo: pasos y costo son criterios distintos.")
        else:
            just.append(f"En esta instancia {', '.join(sorted(set(min_pasos) & set(min_costo)))} minimiza(n) a la vez "
                        "pasos y costo; no implica que siempre coincidan.")
        garantes = [e for e in min_costo if algs[e] == "UCS" or (algs[e] == "A*" and ctx.get("h_admisible"))]
        if garantes:
            just.append(f"Costo óptimo DEMOSTRADO: {', '.join(garantes)} garantiza(n) optimalidad "
                        "(UCS con costos ≥ 0; A* con h admisible), así que {0} es el costo mínimo posible.".format(_fmt(vc)))
        else:
            just.append("No se afirma costo óptimo: ningún algoritmo con garantía (UCS o A* con h admisible) respalda ese valor; "
                        "es solo el menor entre las alternativas ejecutadas.")
        if criterio == "nodos" and ganadores:
            razones = {"Greedy": "se guía solo por h(n) y va directo hacia el objetivo",
                       "A*": "h(n) poda ramas que UCS sí exploraría",
                       "DFS": "su orden de profundidad llegó pronto al objetivo en esta instancia",
                       "BFS": "el objetivo está a poca profundidad", "UCS": "los costos guiaron hacia el objetivo"}
            just.append("Menos expansiones: " + "; ".join(f"{g}: {razones.get(algs[g], '')}" for g in ganadores) + ".")
    if criterio == "valor" and ganadores:
        for g in ganadores:
            r = R[g]
            just.append(f"{g} alcanzó {_fmt(r.get('mejor_valor'))} en x/estado {r.get('mejor_estado')} "
                        f"(terminación: {r.get('terminacion')}).")
        if any(algs[e] == "Hill Climbing" for e in R):
            just.append("Hill Climbing solo garantiza un óptimo LOCAL; laterales y reinicios amplían la exploración.")
    if criterio == "tiempo":
        just.append("El tiempo depende del intérprete y del sistema operativo además del algoritmo.")
    if fallidos:
        just.append(f"Sin solución: {', '.join(fallidos)}" + (" (no existe camino: se reportó 'Sin camino')."
                    if all(R[e].get("terminacion") == "sin camino" for e in fallidos) else "."))
    lineas.append("**4. Justificación:** " + " ".join(just or ["El algoritmo favorecido obtuvo el mejor valor medido."]))

    # 5. Limitaciones
    lim = ["Resultado de UNA instancia y una ejecución: no es un ranking universal."]
    lim.append("En grafos pequeños los tiempos (fracciones de ms) no son concluyentes: dependen de factores externos al algoritmo.")
    if any(algs[e] == "DFS" for e in R):
        lim.append("DFS depende del orden de los vecinos en el JSON.")
    if any(algs[e] in ALGS_OPT for e in R):
        lim.append("Los resultados de Hill Climbing (reinicios) y del Genético dependen de la semilla aleatoria.")
    if any(algs[e] in ("Greedy", "A*") for e in R):
        lim.append("Greedy y A* dependen de la calidad de h(n)" + (" (verificada admisible)." if ctx.get("h_admisible")
                                                                  else " (sin admisibilidad verificada)."))
    if ganadores and len(ganadores) > 1:
        lim.append("Hay empate en el criterio prioritario; desempatar requiere otro criterio.")
    lineas.append("**5. Limitaciones:** " + " ".join(lim))

    # Hipótesis
    if experimento:
        veredicto, explicacion = _evaluar_hipotesis(experimento["id"], R, modo)
        lineas.append(f"**Hipótesis ({experimento['id']} – {experimento['nombre']}):** _{experimento['hipotesis']}_\n\n"
                      f"→ **Hipótesis {veredicto.upper()}.** {explicacion}")
    return "\n\n".join(lineas)


def veredicto_hipotesis(resultados, experimento, modo="maximizar"):
    return _evaluar_hipotesis(experimento["id"], resultados, modo)[0]
