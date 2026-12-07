"""Interfaz Streamlit del sistema experto de búsqueda y optimización.

Ejecutar:  streamlit run app.py
Toda la lógica vive en core/; aquí solo se muestra, se pregunta y se guarda estado.
"""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from core import visualizacion as vis
from core.comparacion import (CRITERIO_DE_METRICA, CRITERIOS, conclusion_automatica, ejecutar_experimento,
                              tabla_comparativa, verificar_condiciones)
from core.reglas import (EXPERIMENTOS, OBJETIVOS, inferir, preguntas_aplicables, preguntas_necesarias,
                         preparar_experimento, respuestas_por_defecto)
from core.validacion import analizar, cargar_json

RAIZ = Path(__file__).resolve().parent
EJEMPLOS = RAIZ / "ejemplos_json"
ICONOS = {"recomendacion": "✅", "alternativa": "🔁", "descarte": "⛔", "advertencia": "⚠️", "aviso": "ℹ️"}

st.set_page_config(page_title="Sistema experto de búsqueda", page_icon="🧭", layout="wide")
ss = st.session_state


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def mostrar_figura(fig):
    st.pyplot(fig)
    plt.close(fig)


def df_seguro(filas):
    """DataFrame apto para Streamlit/Arrow: columnas con tipos mezclados -> texto."""
    df = pd.DataFrame(filas)
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].map(lambda v: "—" if v is None else str(v))
    return df


def si_no(v):
    return "—" if v is None else ("sí" if v is True else "no" if v is False else str(v))


def limpiar_problema():
    for k in ("respuestas", "resultados", "config_ejecucion", "sel_exp"):
        ss.pop(k, None)
    for k in [k for k in ss.keys() if str(k).startswith(("sel_algs_", "q_"))]:
        ss.pop(k, None)


def cargar(nombre, contenido):
    limpiar_problema()
    ss.archivo = nombre
    try:
        ss.texto = contenido.decode("utf-8-sig", errors="replace")
    except AttributeError:
        ss.texto = str(contenido)
    ss.datos, ss.error_carga = cargar_json(contenido)
    ss.hechos = analizar(ss.datos) if ss.error_carga is None else None
    ss.respuestas = {}


def seccion(func):
    """Ejecuta una sección de la interfaz sin dejar que una excepción tumbe la app."""
    try:
        func()
    except Exception as ex:  # noqa: BLE001
        st.error(f"Error inesperado en esta sección: {type(ex).__name__}: {ex}")
        st.exception(ex)


def hechos_validos():
    return ss.get("hechos") is not None and ss.hechos.get("valido")


def plan_actual():
    """El plan se recalcula con las respuestas actuales (inferencia barata)."""
    if not hechos_validos():
        return None
    return inferir(ss.hechos, ss.get("respuestas", {}), ss.datos)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("🧭 Sistema experto")
    st.caption("Búsqueda y optimización con reglas IF–THEN")
    if st.button("🔄 Reiniciar", width="stretch"):
        ss.clear()
        st.rerun()
    st.divider()
    # Placeholder: el estado se dibuja al FINAL del script (ver ui_estado_sidebar), cuando
    # las pestañas ya procesaron la carga del archivo, las respuestas y la ejecución.
    estado_sidebar = st.empty()


def ui_estado_sidebar():
    with estado_sidebar.container():
        if not ss.get("archivo"):
            st.info("Sin archivo cargado.")
            return
        st.markdown(f"**Archivo:** `{ss.archivo}`")
        if ss.get("error_carga"):
            st.error("JSON inválido")
        elif ss.get("hechos"):
            h = ss.hechos
            st.markdown(f"**Tipo:** {h['tipo']}  \n**Válido:** {si_no(h['valido'])}  \n**Nodos:** {h['num_nodos']}")
        r = ss.get("respuestas", {})
        if r.get("objetivo_usuario"):
            st.markdown(f"**Objetivo:** {OBJETIVOS.get(r['objetivo_usuario'], r['objetivo_usuario'])}")
        cfg = ss.get("config_ejecucion")
        if cfg and ss.get("resultados"):
            st.markdown(f"**Experimento ejecutado:** {cfg['experimento']['id']} – {cfg['experimento']['nombre']}  \n"
                        f"**Algoritmos:** {', '.join(ss.resultados)}")


st.title("Sistema experto para seleccionar, ejecutar y comparar algoritmos de búsqueda")
tab_carga, tab_preg, tab_experto, tab_ejec, tab_comp = st.tabs(
    ["1. Carga y validación", "2. Preguntas", "3. Sistema experto", "4. Ejecución y trazas", "5. Comparación"])


# ---------------------------------------------------------------------------
# 1. Carga y validación
# ---------------------------------------------------------------------------
def tabla_hechos(h):
    filas = [("Tipo detectado", h["tipo"]), ("Válido", si_no(h["valido"]))]
    if h["tipo"] == "laberinto" and h.get("laberinto"):
        lab = h["laberinto"]
        filas += [("Dimensiones", f"{lab['filas']} × {lab['columnas']}"), ("Celdas libres", lab["celdas_libres"]),
                  ("Paredes", lab["paredes"]), ("Movimientos por defecto", lab["movimientos"])]
    if h["tipo"] == "optimizacion" and h.get("optimizacion"):
        o = h["optimizacion"]
        filas += [("Problema", o["problema"]), ("Dominio", f"x ∈ [{o['dominio']['min']}, {o['dominio']['max']}] paso {o['dominio']['paso']}"),
                  ("Soluciones posibles", o["num_soluciones"]),
                  ("Máximo global (datos)", f"x={o['max_global'][0]} → {o['max_global'][1]}"),
                  ("Mínimo global (datos)", f"x={o['min_global'][0]} → {o['min_global'][1]}")]
    if h["tipo"] != "optimizacion":
        filas += [
            ("Nodos", f"{h['num_nodos']}: {', '.join(map(str, h['nodos'][:30]))}{' …' if h['num_nodos'] > 30 else ''}"),
            ("Aristas", h["num_aristas"]), ("Tiene costos", si_no(h["tiene_costos"])),
            ("Costos no negativos", si_no(h["costos_no_negativos"])),
            ("Recíproco (compatible con no dirigido)", si_no(h["es_reciproco"])),
            ("Tiene ciclos", si_no(h["tiene_ciclos"])), ("Conexo", si_no(h["es_conexo"])),
            ("Es árbol", si_no(h["es_arbol"])), ("Raíz (árbol dirigido)", si_no(h["raiz"])),
            ("Heurística completa", si_no(h["tiene_heuristica"])),
        ]
        if h.get("heuristica_faltante"):
            filas.append(("h(n) faltante para", ", ".join(h["heuristica_faltante"])))
        if h.get("objetivo_sugerido"):
            filas.append(("Destino probable de h(n)", str(h["objetivo_sugerido"])))
    return df_seguro([{"Hecho": a, "Valor": b} for a, b in filas])


def ui_carga():
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Subir archivo")
        subido = st.file_uploader("Sube un archivo .json", type=["json"])
        if subido is not None and (subido.name, subido.size) != ss.get("fuente_subida"):
            ss.fuente_subida = (subido.name, subido.size)
            cargar(subido.name, subido.getvalue())
    with c2:
        st.subheader("Carga rápida (demo)")
        ejemplos = sorted(p.name for p in EJEMPLOS.glob("*.json"))
        elegido = st.selectbox("Archivo de ejemplo", ejemplos)
        if st.button("Cargar ejemplo", type="primary"):
            cargar(elegido, (EJEMPLOS / elegido).read_bytes())

    if not ss.get("archivo"):
        st.info("Sube un JSON o carga uno de los ejemplos para comenzar.")
        return
    st.divider()
    st.subheader(f"Archivo: `{ss.archivo}`")
    if ss.get("error_carga"):
        st.error(ss.error_carga)
        st.info("Corrige el archivo y vuelve a cargarlo: la aplicación sigue funcionando.")
    else:
        h = ss.hechos
        if h["valido"]:
            st.success(f"Estructura reconocida: **{h['tipo']}**")
        for e in h["errores"]:
            st.error(e)
        for a in h["advertencias"]:
            st.warning(a)
        st.table(tabla_hechos(h))
        with st.expander("JSON original"):
            st.json(ss.datos)
    with st.expander("Texto del archivo"):
        st.code(ss.get("texto", ""), language="json")


with tab_carga:
    seccion(ui_carga)


# ---------------------------------------------------------------------------
# 2. Preguntas dinámicas
# ---------------------------------------------------------------------------
def widget(p, key):
    t, d, label = p["tipo"], p["defecto"], p["texto"]
    if t == "select":
        ops = p["opciones"]
        etiquetas = p["etiquetas"]
        return st.selectbox(label, ops, index=ops.index(d) if d in ops else 0,
                            format_func=lambda v: str(etiquetas.get(v, v)), key=key)
    if t == "bool":
        return st.radio(label, [True, False], index=0 if d else 1, horizontal=True,
                        format_func=lambda v: "Sí" if v else "No", key=key)
    if t == "número":
        minimo, maximo = p["min"], p["max"]
        if isinstance(d, int) and (minimo is None or float(minimo).is_integer()):
            return st.number_input(label, value=int(d), min_value=None if minimo is None else int(minimo),
                                   step=1, key=key)
        return st.number_input(label, value=float(d), min_value=None if minimo is None else float(minimo),
                               max_value=None if maximo is None else float(maximo),
                               step=0.05 if maximo == 1 else 0.5, key=key)
    if p["id"] == "heuristica_texto":
        return st.text_area(label, value=str(d or ""), key=key)
    return st.text_input(label, value=str(d or ""), key=key)


def ui_preguntas():
    if not hechos_validos():
        st.info("Carga un archivo válido en la pestaña 1.")
        return
    h = ss.hechos
    r = ss.setdefault("respuestas", {})
    pendientes = preguntas_necesarias(h, r)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Datos detectados**")
        st.markdown(f"- Tipo: {h['tipo']}\n- Nodos: {h['num_nodos']}\n- Costos: {si_no(h['tiene_costos'])}\n"
                    f"- Recíproco: {si_no(h['es_reciproco'])}\n- Heurística: {si_no(h['tiene_heuristica'])}")
    with c2:
        st.markdown("**Objetivo del usuario**")
        if r.get("objetivo_usuario") or h["tipo"] == "optimizacion":
            obj = OBJETIVOS.get(r.get("objetivo_usuario"), "Optimizar la función objetivo")
            st.markdown(f"- {obj}\n- Inicio: {r.get('inicio', '—')}\n- Objetivo: {r.get('objetivo') or '—'}")
        else:
            st.markdown("_Aún no declarado_")
    with c3:
        st.markdown("**Parámetros faltantes**")
        st.markdown("\n".join(f"- {p['texto']}" for p in pendientes) if pendientes else "_Ninguno_ ✅")

    # El problema a la vista mientras se responde (inicio en verde y objetivo en rojo cuando ya se eligieron)
    try:
        if h["tipo"] == "laberinto":
            st.subheader("Laberinto del problema")
            mostrar_figura(vis.dibujar_laberinto(h["laberinto"]["matriz"], None, None, None, None,
                                                 "Negro = pared, blanco = libre", marcar_sin_camino=False))
        elif h.get("grafo"):
            st.subheader("Grafo del problema")
            mostrar_figura(vis.dibujar_vista(h["grafo"], r.get("inicio") or None, r.get("objetivo") or None))
    except Exception as exc:  # la figura es una ayuda: si falla, las preguntas siguen funcionando
        st.caption(f"No se pudo dibujar el problema: {exc}")

    st.divider()
    if pendientes:
        st.subheader(f"Preguntas pendientes ({len(pendientes)})")
        st.caption("Las preguntas son progresivas: al guardar pueden aparecer otras según lo que respondas.")
        with st.form(f"form_preguntas_{len(r)}"):
            valores = {}
            for p in pendientes:
                st.caption(f"Motivo: {p['motivo']}")
                if p.get("error"):
                    st.error(p["error"])
                valores[p["id"]] = widget(p, key=f"q_{p['id']}_{len(r)}")
            if st.form_submit_button("Guardar respuestas", type="primary"):
                r.update(valores)
                ss.pop("resultados", None)
                ss.pop("config_ejecucion", None)
                st.rerun()
        if st.button("Responder lo pendiente con valores por defecto"):
            ss.respuestas = respuestas_por_defecto(h, r)
            ss.pop("resultados", None)
            st.rerun()
    else:
        st.success("No hay preguntas pendientes: revisa la pestaña 3 (Sistema experto).")

    if r:
        st.subheader("Respuestas registradas")
        textos = {p["id"]: p["texto"] for p in preguntas_aplicables(h, r)}
        st.table(df_seguro([{"Pregunta": textos.get(k, k), "Respuesta": OBJETIVOS.get(v, v) if isinstance(v, str) else v}
                            for k, v in r.items() if k in textos]))
        if st.button("Borrar respuestas"):
            limpiar_problema()
            ss.respuestas = {}
            st.rerun()


with tab_preg:
    seccion(ui_preguntas)


# ---------------------------------------------------------------------------
# 3. Sistema experto
# ---------------------------------------------------------------------------
def experimento_seleccionado(plan):
    """Experimento elegido (motor o usuario) y ejecuciones marcadas."""
    if not plan or not plan["experimento"]:
        return None, []
    opciones = [plan["experimento"]["id"]] + [e["id"] for e in plan["experimentos_alternativos"]]
    eid = ss.get("sel_exp") if ss.get("sel_exp") in opciones else opciones[0]
    if eid == plan["experimento"]["id"]:
        exp, ejecs = plan["experimento"], plan["ejecuciones"]
    else:
        exp, ejecs, _ = preparar_experimento(eid, plan, ss.hechos, ss.respuestas)
    marcadas = ss.get(f"sel_algs_{eid}", [c["etiqueta"] for c in ejecs])
    return exp, [c for c in ejecs if c["etiqueta"] in marcadas]


def ui_experto():
    plan = plan_actual()
    if plan is None:
        st.info("Carga un archivo válido en la pestaña 1.")
        return
    if plan["datos_faltantes"]:
        with st.container(border=True):
            st.markdown("**Datos faltantes / solicitudes de aclaración**")
            for d in plan["datos_faltantes"]:
                st.warning(d)

    with st.expander("Memoria de trabajo (hechos + respuestas + hechos derivados)"):
        st.table(df_seguro([{"Hecho": k, "Valor": si_no(v)} for k, v in plan["memoria"].items()]))
    for n in plan["notas"]:
        st.caption(f"📝 {n}")

    st.subheader("Reglas activadas")
    for regla in plan["reglas_activadas"]:
        with st.container(border=True):
            st.markdown(f"{ICONOS.get(regla['categoria'], '')} **{regla['id']} · {regla['nombre']}** "
                        f"<span style='color:gray'>({regla['categoria']})</span>", unsafe_allow_html=True)
            st.markdown(f"**{regla['condicion']}**  \n{regla['conclusion']}")
            st.caption(regla["justificacion"])
    with st.expander(f"Reglas evaluadas que NO se activaron ({len(plan['reglas_no_activadas'])})"):
        st.table(df_seguro([{"ID": r["id"], "Regla": r["nombre"], "Condición no cumplida": r["condicion"]}
                            for r in plan["reglas_no_activadas"]]))

    st.subheader("Recomendación")
    c1, c2 = st.columns(2)
    c1.markdown("**Recomendados:** " + (", ".join(plan["algoritmos_recomendados"]) or "—"))
    c2.markdown("**Contrastes:** " + (", ".join(plan["contrastes"]) or "—"))
    if plan["descartados"]:
        st.markdown("**Descartados:**")
        for a, motivos in plan["descartados"].items():
            st.markdown(f"- ⛔ **{a}** — {' | '.join(motivos)}")

    st.markdown("**Compatibilidad técnica · pertinencia · utilidad para la hipótesis**")
    st.dataframe(df_seguro([{
        "Algoritmo": f["algoritmo"], "Compatible": si_no(f["compatible"]), "Compatibilidad técnica": f["compatibilidad"],
        "Pertinente": si_no(f["pertinente"]), "Pertinencia": f["pertinencia"], "Utilidad para la hipótesis": f["utilidad_hipotesis"],
    } for f in plan["evaluacion_algoritmos"]]), hide_index=True, width="stretch")

    st.subheader("Experimento")
    if not plan["experimento"]:
        st.info("Responde las preguntas para que el motor seleccione un experimento.")
        return
    opciones = [plan["experimento"]["id"]] + [e["id"] for e in plan["experimentos_alternativos"]]
    st.selectbox("Experimento a ejecutar", opciones, key="sel_exp",
                 format_func=lambda e: f"{e} — {EXPERIMENTOS[e]['nombre']}"
                 + ("  (elegido por el motor)" if e == plan["experimento"]["id"] else "  (alternativa compatible)"))
    eid = ss.sel_exp if ss.get("sel_exp") in opciones else opciones[0]
    if eid == plan["experimento"]["id"]:
        exp, ejecs, excluidos = plan["experimento"], plan["ejecuciones"], []
    else:
        exp, ejecs, excluidos = preparar_experimento(eid, plan, ss.hechos, ss.respuestas)
        st.info("Elegiste un experimento distinto al recomendado por el motor; las reglas que lo activarían son "
                + ", ".join(exp["reglas_que_lo_activan"]) + ".")
    with st.container(border=True):
        st.markdown(f"### {exp['id']} · {exp['nombre']}")
        st.markdown(f"**Pregunta experimental:** {exp['pregunta_experimental']}")
        st.markdown(f"**Hipótesis (formulada antes de ejecutar):** {exp['hipotesis']}")
        st.markdown(f"**Algoritmos:** {', '.join(exp['algoritmos'])}")
        st.markdown(f"**Métricas:** {', '.join(exp['metricas'])} — criterio principal: `{exp['criterio_principal']}`")
        st.markdown(f"**Condiciones comunes:** {exp['condiciones_comunes']}")
        st.markdown(f"**Reglas que lo activan:** {', '.join(exp['reglas_que_lo_activan'])}")
        if excluidos:
            st.warning("Excluidos por incompatibilidad técnica: " + ", ".join(excluidos))
    st.multiselect("Algoritmos/configuraciones a ejecutar", [c["etiqueta"] for c in ejecs],
                   default=[c["etiqueta"] for c in ejecs], key=f"sel_algs_{eid}")

    if any(c["algoritmo"] == "A*" for c in ejecs) or plan["explicacion_a_estrella"]:
        st.subheader("A*: g(n), h(n), f(n) y condiciones de optimalidad")
        st.info(plan["explicacion_a_estrella"] or EXPLICACION_A)
    if plan["admisibilidad"]:
        a = plan["admisibilidad"]
        st.markdown(f"**Verificación de h(n) contra el costo real h\\*(n) (Dijkstra):** "
                    f"admisible = **{si_no(a['admisible'])}**, consistente = **{si_no(a['consistente'])}**")
        for v in a["violaciones_admisibilidad"] + a["violaciones_consistencia"]:
            st.warning(v)
        with st.expander("Tabla h(n) vs h*(n)"):
            st.dataframe(df_seguro(a["tabla"]), hide_index=True)


EXPLICACION_A = ("A* usa f(n) = g(n) + h(n): g es el costo acumulado y h la estimación al objetivo. "
                 "Es óptimo si los costos son ≥ 0 y h es admisible.")

with tab_experto:
    seccion(ui_experto)


# ---------------------------------------------------------------------------
# 4. Ejecución y trazas
# ---------------------------------------------------------------------------
ETIQUETA_ORDEN = {
    "BFS": "Nodos expandidos, en orden de extracción de la cola (FIFO)",
    "DFS": "Nodos expandidos, en orden de extracción de la pila (LIFO)",
    "UCS": "Nodos expandidos, en orden de extracción por menor g(n)",
    "Greedy": "Nodos expandidos, en orden de extracción por menor h(n)",
    "A*": "Nodos expandidos, en orden de extracción por menor f(n)",
    "Hill Climbing": "Estados visitados en orden (incluye los puntos de reinicio)",
    "Genético": "Mejor x de cada generación",
}


def ui_resultado(res, plan_norm):
    alg = res["algoritmo"]
    if res.get("error"):
        st.error(f"No se pudo ejecutar: {res['error']}")
        return
    # La figura lleva dos paneles (orden de búsqueda | ruta solución): va a todo lo ancho.
    col_fig, col_res = st.container(), st.container()
    with col_fig:
        mostrar_figura(vis.figura_resultado(res, ss.hechos, plan_norm))
    with col_res:
        if res["exito"]:
            st.success(f"Terminación: **{res['terminacion']}**")
        else:
            st.error(f"Terminación: **{res['terminacion']}**" + ("  →  **Sin camino**" if alg not in ("Hill Climbing", "Genético") else ""))
        m1, m2 = st.columns(2)
        etiqueta_costo = "suma de evaluaciones" if alg == "Hill Climbing" else "costo total"
        if alg == "Genético":
            m1.metric("mejor fitness", res.get("mejor_valor"))
            m2.metric("evaluaciones", res.get("nodos_expandidos"))
        else:
            m1.metric(etiqueta_costo, "—" if res.get("costo_total") is None else round(res["costo_total"], 4))
            m2.metric("longitud (aristas)", "—" if res.get("longitud") is None else res["longitud"])
        m3, m4 = st.columns(2)
        m3.metric("nodos expandidos" if alg not in ("Hill Climbing", "Genético") else "estados/evaluaciones",
                  res.get("nodos_expandidos"))
        m4.metric("iteraciones" if alg != "Genético" else "generaciones", res.get("iteraciones"))
        m5, m6 = st.columns(2)
        m5.metric("tiempo (ms)", f"{res.get('tiempo_ms', 0):.4f}")
        m6.metric("memoria pico (KB)", f"{res.get('memoria_kb', 0):.1f}")
        if "mejor_valor" in res and alg == "Hill Climbing":
            st.markdown(f"**Mejor valor conocido:** {res['mejor_valor']} (estado {res.get('mejor_estado')}, "
                        f"reinicios usados: {res.get('reinicios', 0)})")

    if alg == "Genético":
        st.markdown(f"**Mejor solución:** x = {res.get('mejor_estado')} → valor {res.get('mejor_valor')}")
    elif res.get("ruta"):
        st.markdown("**Ruta solución:** " + " → ".join(map(str, res["ruta"])))
    elif alg == "Hill Climbing" and res.get("mejor_ruta"):
        st.markdown("**Objetivo no alcanzado. Mejor escalada:** " + " → ".join(map(str, res["mejor_ruta"])))
    else:
        st.markdown("**Ruta solución:** Sin camino")
    st.markdown(f"**Orden de búsqueda** — {ETIQUETA_ORDEN.get(alg, '')}:")
    st.code(", ".join(map(str, res["orden_expansion"])) or "—", language=None)
    if alg != "Genético":
        st.caption("El orden de búsqueda son todos los nodos que el algoritmo revisó, en el orden en que lo hizo. "
                   "La ruta solución es solo el camino final del inicio al objetivo: casi nunca coinciden.")

    st.markdown("**Tabla de iteraciones** (orden real de ejecución)")
    st.dataframe(df_seguro(res["traza"]), hide_index=True, width="stretch")
    if alg in ("Hill Climbing", "Genético"):
        mostrar_figura(vis.grafica_convergencia(res["traza"], f"Convergencia — {res['etiqueta']}"))
    with st.expander("Parámetros y notas"):
        st.markdown(f"**Parámetros:** `{json.dumps(res.get('parametros', {}), ensure_ascii=False)}`")
        for n in res.get("notas_normalizacion", []) + res.get("notas", []):
            st.markdown(f"- {n}")


def ui_ejecucion():
    plan = plan_actual()
    if plan is None:
        st.info("Carga un archivo válido en la pestaña 1.")
        return
    exp, ejecs = experimento_seleccionado(plan)
    if not plan["listo_para_ejecutar"] or not exp:
        st.warning("Aún no se puede ejecutar: " + ("; ".join(plan["datos_faltantes"]) or "no hay experimento seleccionado."))
    else:
        st.markdown(f"**Experimento:** {exp['id']} · {exp['nombre']} — **Ejecuciones:** "
                    f"{', '.join(c['etiqueta'] for c in ejecs) or '(ninguna marcada)'}")
    if st.button("▶ Ejecutar experimento", type="primary", disabled=not (plan["listo_para_ejecutar"] and ejecs)):
        try:
            with st.spinner("Ejecutando..."):
                ss.resultados = ejecutar_experimento(plan, ss.hechos, ejecs)
                ctx = plan["memoria"]
                ss.config_ejecucion = {
                    "experimento": exp, "archivo": ss.archivo, "tipo": ss.hechos["tipo"],
                    "heuristica_origen": ctx.get("heuristica_origen"), "h_admisible": ctx.get("h_admisible"),
                    "modo": ss.respuestas.get("modo", "maximizar"), "respuestas": dict(ss.respuestas),
                    "normalizado": plan["normalizado"],
                }
        except Exception as ex:  # noqa: BLE001
            st.error(f"Error durante la ejecución: {type(ex).__name__}: {ex}")

    if not ss.get("resultados"):
        st.info("Pulsa «Ejecutar experimento» para ver resultados.")
        return
    cfg = ss.config_ejecucion
    if cfg["respuestas"] != ss.get("respuestas"):
        st.warning("Las respuestas cambiaron desde la última ejecución; vuelve a ejecutar para actualizar.")
    for n in plan["notas"]:
        st.caption(f"📝 {n}")
    pestañas = st.tabs(list(ss.resultados))
    for pestaña, (etiqueta, res) in zip(pestañas, ss.resultados.items()):
        with pestaña:
            ui_resultado(res, cfg["normalizado"])


with tab_ejec:
    seccion(ui_ejecucion)


# ---------------------------------------------------------------------------
# 5. Comparación
# ---------------------------------------------------------------------------
def ui_comparacion():
    if not ss.get("resultados"):
        st.info("Ejecuta un experimento en la pestaña 4.")
        return
    cfg = ss.config_ejecucion
    exp = cfg["experimento"]
    R = ss.resultados
    opciones = list(CRITERIOS)
    por_defecto = CRITERIO_DE_METRICA.get(exp["criterio_principal"], "costo")
    criterio = st.selectbox("Criterio prioritario", opciones, index=opciones.index(por_defecto),
                            format_func=lambda c: CRITERIOS[c][1]
                            + ("  (criterio del experimento)" if c == por_defecto else ""))

    cond = verificar_condiciones(R, cfg)
    for a in cond["advertencias"]:
        st.warning(a)
    with st.expander("Condiciones experimentales registradas", expanded=False):
        for c in cond["condiciones"]:
            st.markdown(f"- {c}")

    df = tabla_comparativa(R)
    st.subheader("Tabla comparativa")
    st.dataframe(df, hide_index=True, width="stretch")
    st.caption("En el Genético, nodos_expandidos = evaluaciones de la función objetivo. "
               "En Hill Climbing, costo_total = suma de evaluaciones f(A,B).")

    st.subheader("Gráficas de desempeño")
    optim = any(r.get("algoritmo") in ("Hill Climbing", "Genético") for r in R.values())
    metricas = ["mejor_valor", "nodos_expandidos", "iteraciones", "tiempo_ms"] if optim else None
    mostrar_figura(vis.graficas_comparativas(df, metricas))
    if optim:
        cols = st.columns(min(3, len(R)))
        for i, (etiqueta, r) in enumerate(R.items()):
            if r.get("traza"):
                with cols[i % len(cols)]:
                    mostrar_figura(vis.grafica_convergencia(r["traza"], etiqueta))

    st.subheader("Conclusión automática")
    with st.container(border=True):
        st.markdown(conclusion_automatica(R, criterio, exp, {"h_admisible": cfg.get("h_admisible"),
                                                            "modo": cfg.get("modo", "maximizar")}))


with tab_comp:
    seccion(ui_comparacion)

# Al final: el estado de la barra lateral refleja lo que se cargó/ejecutó en ESTA misma corrida.
seccion(ui_estado_sidebar)
