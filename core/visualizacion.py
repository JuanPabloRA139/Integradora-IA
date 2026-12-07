"""Figuras con networkx + matplotlib. Todas devuelven la figura (sin plt.show);
quien la muestra debe cerrarla con plt.close(fig)."""

import textwrap

import matplotlib

matplotlib.use("Agg")  # backend sin ventana (Streamlit y scripts)
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402

from core.algoritmos import coords  # noqa: E402

C_INICIO = "#2ca02c"
C_OBJETIVO = "#d62728"
C_RUTA = "#ff7f0e"
C_EXPANDIDO = "#9ecae1"
C_NORMAL = "#e0e0e0"
SEMILLA_LAYOUT = 7
INTENTOS_LAYOUT = 25
TAM_NODO = 1500


def es_dirigido(grafo):
    """True si alguna arista no tiene su inversa."""
    return any(u not in grafo.get(v, {}) for u, vs in grafo.items() for v in vs)


def _fmt(x):
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return f"{x:.3g}" if isinstance(x, float) else str(x)


def _calidad(pos, aristas):
    """Qué tan legible es un acomodo: premia nodos separados, castiga cruces y aristas que rozan nodos."""
    nodos = list(pos)
    minimo = min((((pos[a][0] - pos[b][0]) ** 2 + (pos[a][1] - pos[b][1]) ** 2) ** 0.5
                  for i, a in enumerate(nodos) for b in nodos[i + 1:]), default=1.0)

    def giro(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    cruces = 0
    for i, (a, b) in enumerate(aristas):
        for c, d in aristas[i + 1:]:
            if len({a, b, c, d}) < 4:
                continue
            if giro(pos[a], pos[b], pos[c]) * giro(pos[a], pos[b], pos[d]) < 0 and \
                    giro(pos[c], pos[d], pos[a]) * giro(pos[c], pos[d], pos[b]) < 0:
                cruces += 1
    roces = 0
    for a, b in aristas:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        largo2 = (x2 - x1) ** 2 + (y2 - y1) ** 2 or 1e-9
        for n in nodos:
            if n in (a, b):
                continue
            t = max(0.0, min(1.0, ((pos[n][0] - x1) * (x2 - x1) + (pos[n][1] - y1) * (y2 - y1)) / largo2))
            if ((pos[n][0] - x1 - t * (x2 - x1)) ** 2 + (pos[n][1] - y1 - t * (y2 - y1)) ** 2) ** 0.5 < 0.12:
                roces += 1
    return minimo - 0.25 * cruces - 0.15 * roces


def _layout(grafo):
    """Layout determinista: mismo grafo => misma posición de nodos en todas las figuras.
    Árboles por capas; el resto prueba varios acomodos y se queda con el más despejado."""
    g = nx.Graph()
    g.add_nodes_from(grafo)
    g.add_edges_from((u, v) for u, vs in grafo.items() for v in vs)
    if len(g) and nx.is_tree(g):
        # Árbol: capas por distancia desde la raíz (nodo sin padres o el primero), raíz arriba
        entrantes = {v for vs in grafo.values() for v in vs}
        raiz = next((n for n in grafo if n not in entrantes), next(iter(grafo)))
        pos, siguiente_hoja = {}, [0]

        def colocar(n, padre, prof):
            hijos = [v for v in g.neighbors(n) if v != padre]
            if not hijos:
                x = siguiente_hoja[0]
                siguiente_hoja[0] += 1
            else:
                x = sum(colocar(h, n, prof + 1) for h in hijos) / len(hijos)
            pos[n] = (x, -prof)
            return x

        colocar(raiz, None, 0)
        return pos
    aristas = list(g.edges)
    k = 2.6 / max(1, len(g)) ** 0.5
    candidatos = [nx.spring_layout(g, seed=SEMILLA_LAYOUT + i, k=k, iterations=200) for i in range(INTENTOS_LAYOUT)]
    candidatos.append(nx.circular_layout(g))
    return max(candidatos, key=lambda pos: _calidad(pos, aristas))


def _sin_camino(destino, texto="Sin camino"):
    """destino = figura completa o un solo panel (ejes)."""
    extra = {} if hasattr(destino, "add_subplot") else {"transform": destino.transAxes}
    destino.text(0.5, 0.5, texto, ha="center", va="center", fontsize=40, color=C_OBJETIVO,
                 alpha=0.55, fontweight="bold", rotation=15, **extra)


def _leyenda(ax, entradas):
    marcas = [plt.Line2D([], [], marker="o", ls="", color=c, markeredgecolor="black", markersize=10, label=t)
              for c, t in entradas]
    ax.legend(handles=marcas, loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=len(marcas), fontsize=9,
              frameon=False)


def _panel(ax, G, pos, dirigido, aristas_resaltadas, colores, etiquetas, titulo):
    normales = [e for e in G.edges if e not in aristas_resaltadas]
    en_ruta = [e for e in G.edges if e in aristas_resaltadas]
    kw = dict(arrows=True, arrowstyle="-|>", arrowsize=20, node_size=TAM_NODO) if dirigido else {}
    nx.draw_networkx_edges(G, pos, edgelist=normales, edge_color="#999999", width=1.3, ax=ax, **kw)
    nx.draw_networkx_edges(G, pos, edgelist=en_ruta, edge_color=C_RUTA, width=5, ax=ax, **kw)
    nx.draw_networkx_edge_labels(G, pos, edge_labels={(u, v): _fmt(d["peso"]) for u, v, d in G.edges(data=True)},
                                 font_size=10, ax=ax, label_pos=0.5 if not dirigido else 0.35, rotate=False,
                                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
    nx.draw_networkx_nodes(G, pos, node_color=colores, node_size=TAM_NODO, edgecolors="black", ax=ax)
    nx.draw_networkx_labels(G, pos, labels=etiquetas, font_size=9, ax=ax)
    ax.set_title(textwrap.fill(titulo, 60), fontsize=12, fontweight="bold")
    ax.margins(0.12)
    ax.axis("off")


def _dibujar_red(grafo, ruta, etiquetas_orden, inicio, objetivo, titulo, dirigido, texto_vacio=None,
                 titulo_orden="Orden de búsqueda", titulo_ruta="Ruta solución", nombre_costo="costo",
                 nombre_orden="expandido (# = orden)"):
    """Dos paneles con el mismo acomodo: a la izquierda el orden de búsqueda (qué nodos se
    revisaron y cuándo) y a la derecha la ruta solución. Son cosas distintas y no se mezclan."""
    dirigido = es_dirigido(grafo) if dirigido is None else dirigido
    G = nx.DiGraph() if dirigido else nx.Graph()
    G.add_nodes_from(grafo)
    for u, vs in grafo.items():
        for v, c in vs.items():
            if dirigido or not G.has_edge(u, v):
                G.add_edge(u, v, peso=c)
    pos = _layout(grafo)
    fig, (ax_orden, ax_ruta) = plt.subplots(1, 2, figsize=(15, 7))

    # Panel 1: orden de búsqueda
    colores = [C_INICIO if n == inicio else C_OBJETIVO if n == objetivo else
               C_EXPANDIDO if n in etiquetas_orden else C_NORMAL for n in G.nodes]
    etiquetas = {n: f"{n}\n#{etiquetas_orden[n]}" if n in etiquetas_orden else str(n) for n in G.nodes}
    _panel(ax_orden, G, pos, dirigido, set(), colores, etiquetas,
           f"{titulo_orden}: {len(etiquetas_orden)} de {len(G)} nodos")
    _leyenda(ax_orden, [(C_INICIO, "inicio"), (C_OBJETIVO, "objetivo"), (C_EXPANDIDO, nombre_orden),
                        (C_NORMAL, "no revisado")])

    # Panel 2: ruta solución
    aristas_ruta, paso = set(), {}
    if ruta:
        paso = {n: i for i, n in reversed(list(enumerate(ruta, 1)))}
        for a, b in zip(ruta, ruta[1:]):
            aristas_ruta.add((a, b))
            if not dirigido:
                aristas_ruta.add((b, a))
    colores = [C_INICIO if n == inicio else C_OBJETIVO if n == objetivo else
               C_RUTA if n in paso else C_NORMAL for n in G.nodes]
    etiquetas = {n: f"{n}\npaso {paso[n]}" if n in paso else str(n) for n in G.nodes}
    if ruta:
        texto_ruta = f"{titulo_ruta}: " + " → ".join(map(str, ruta))
        if all(b in grafo.get(a, {}) for a, b in zip(ruta, ruta[1:])):
            texto_ruta += f"  ({nombre_costo} {_fmt(float(sum(grafo[a][b] for a, b in zip(ruta, ruta[1:]))))})"
    else:
        texto_ruta = f"{titulo_ruta}: no hay"
    _panel(ax_ruta, G, pos, dirigido, aristas_ruta, colores, etiquetas, texto_ruta)
    _leyenda(ax_ruta, [(C_INICIO, "inicio"), (C_OBJETIVO, "objetivo"), (C_RUTA, "en la ruta (paso)"),
                       (C_NORMAL, "fuera de la ruta")])
    if texto_vacio:
        _sin_camino(ax_ruta, texto_vacio)

    fig.suptitle(textwrap.fill(titulo, 110), fontsize=11)
    fig.tight_layout(rect=(0, 0.03, 1, 0.96), w_pad=4)
    return fig


def dibujar_vista(grafo, inicio=None, objetivo=None, titulo="Grafo del problema", dirigido=None):
    """Grafo tal como se cargó (un solo panel), para verlo mientras se responden las preguntas.
    Marca el inicio y el objetivo si ya se eligieron. Usa el mismo acomodo que las figuras de resultado."""
    dirigido = es_dirigido(grafo) if dirigido is None else dirigido
    G = nx.DiGraph() if dirigido else nx.Graph()
    G.add_nodes_from(grafo)
    for u, vs in grafo.items():
        for v, c in vs.items():
            if dirigido or not G.has_edge(u, v):
                G.add_edge(u, v, peso=c)
    fig, ax = plt.subplots(figsize=(9, 6.5))
    colores = [C_INICIO if n == inicio else C_OBJETIVO if n == objetivo else C_NORMAL for n in G.nodes]
    _panel(ax, G, _layout(grafo), dirigido, set(), colores, {n: str(n) for n in G.nodes},
           f"{titulo}: {len(G)} nodos, {G.number_of_edges()} aristas ({'dirigido' if dirigido else 'no dirigido'})")
    _leyenda(ax, [(C_INICIO, "inicio"), (C_OBJETIVO, "objetivo"), (C_NORMAL, "nodo")])
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    return fig


def dibujar_grafo(grafo, ruta, orden_expansion, inicio, objetivo, titulo="", dirigido=None):
    """Panel izquierdo: orden de expansión (#n). Panel derecho: ruta solución resaltada con su costo."""
    orden = {}
    for i, n in enumerate(orden_expansion or [], 1):
        orden.setdefault(n, i)
    return _dibujar_red(grafo, ruta, orden, inicio, objetivo, titulo, dirigido,
                        texto_vacio=None if ruta else "Sin camino")


def dibujar_hill(grafo, recorrido, inicio, objetivo=None, titulo="", dirigido=None, mejor_ruta=None):
    """Recorrido de Hill Climbing: cada nodo lleva los números de paso en que se visitó
    (los reinicios hacen que un nodo pueda aparecer varias veces). La mejor escalada va en su propio panel."""
    visitas = {}
    for i, n in enumerate(recorrido or [], 1):
        visitas.setdefault(n, []).append(str(i))
    etiquetas = {n: ",".join(v) for n, v in visitas.items()}
    return _dibujar_red(grafo, mejor_ruta, etiquetas, inicio, objetivo, titulo, dirigido,
                        titulo_orden="Recorrido (estados visitados)", titulo_ruta="Mejor escalada",
                        nombre_costo="suma de evaluaciones", nombre_orden="visitado (# = paso)")


def dibujar_laberinto(matriz, ruta, orden_expansion, inicio, objetivo, titulo="", marcar_sin_camino=True):
    """Paredes negras, expandidas sombreadas con su número, ruta naranja, inicio/fin marcados."""
    filas, cols = len(matriz), len(matriz[0])
    # 0 libre, 1 pared, 2 expandida, 3 ruta, 4 inicio, 5 objetivo
    grid = [[1 if matriz[f][c] else 0 for c in range(cols)] for f in range(filas)]
    orden = {}
    for i, n in enumerate(orden_expansion or [], 1):
        orden.setdefault(n, i)
    for n in orden:
        f, c = coords(n)
        grid[f][c] = 2
    for n in ruta or []:
        f, c = coords(n)
        grid[f][c] = 3
    for n, v in ((inicio, 4), (objetivo, 5)):
        if n:
            f, c = coords(n)
            grid[f][c] = v
    cmap = ListedColormap(["white", "black", C_EXPANDIDO, C_RUTA, C_INICIO, C_OBJETIVO])
    fig, ax = plt.subplots(figsize=(max(4, cols * 0.9), max(4, filas * 0.9)))
    ax.imshow(grid, cmap=cmap, vmin=0, vmax=5)
    for n, i in orden.items():
        f, c = coords(n)
        ax.text(c, f, str(i), ha="center", va="center", fontsize=9,
                color="white" if grid[f][c] in (4, 5) else "black")
    if inicio:
        f, c = coords(inicio)
        ax.text(c, f + 0.32, "INICIO", ha="center", va="center", fontsize=6, color="white", fontweight="bold")
    if objetivo:
        f, c = coords(objetivo)
        ax.text(c, f + 0.32, "META", ha="center", va="center", fontsize=6, color="white", fontweight="bold")
    if ruta and len(ruta) > 1:
        ys, xs = zip(*(coords(n) for n in ruta))
        ax.plot(xs, ys, color="#7f3b08", lw=2, alpha=0.7)
    ax.set_xticks(range(cols))
    ax.set_yticks(range(filas))
    ax.set_xticks([x - 0.5 for x in range(1, cols)], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, filas)], minor=True)
    ax.grid(which="minor", color="#bbbbbb", lw=0.8)
    ax.tick_params(which="minor", length=0)
    ax.set_xlabel("columna")
    ax.set_ylabel("fila")
    ax.set_title(titulo + ("" if not orden else "  (números = orden de expansión)"), fontsize=10)
    if not ruta and marcar_sin_camino:
        _sin_camino(fig)
    fig.tight_layout()
    return fig


def dibujar_paisaje(xs, valores, mejor_x=None, recorrido=None, titulo="Paisaje de la función objetivo"):
    """Valores objetivo por x; recorrido = secuencia de x visitados (Hill Climbing)."""
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(xs, valores, color="#c6dbef", edgecolor="#6baed6", width=0.8 * (xs[1] - xs[0] if len(xs) > 1 else 1))
    ax.plot(xs, valores, color="#08519c", lw=1)
    if recorrido:
        rx = [float(x) for x in recorrido]
        idx = {float(x): i for i, x in enumerate(xs)}
        ry = [valores[idx[x]] for x in rx]
        ax.plot(rx, ry, "-o", color=C_RUTA, lw=2, label="recorrido")
        for i, (x, y) in enumerate(zip(rx, ry), 1):
            ax.annotate(str(i), (x, y), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8)
    if mejor_x is not None:
        y = valores[[float(x) for x in xs].index(float(mejor_x))]
        ax.plot([float(mejor_x)], [y], marker="*", ms=20, color=C_OBJETIVO, ls="", label=f"mejor x={_fmt(mejor_x)} ({_fmt(y)})")
    ax.set_xlabel("x")
    ax.set_ylabel("valor objetivo")
    ax.set_title(titulo)
    ax.legend(fontsize=8)
    fig.tight_layout()
    return fig


def grafica_convergencia(historial, titulo="Convergencia"):
    """historial = traza del genético (generacion, mejor_fitness, fitness_promedio)
    o de Hill Climbing (paso, mejor_valor)."""
    fig, ax = plt.subplots(figsize=(7, 3.5))
    if historial and "generacion" in historial[0]:
        x = [f["generacion"] for f in historial]
        ax.plot(x, [f["mejor_fitness"] for f in historial], "-o", ms=3, label="mejor fitness")
        ax.plot(x, [f["fitness_promedio"] for f in historial], "--", label="fitness promedio")
        ax.set_xlabel("generación")
    elif historial:
        puntos = [(f["paso"], f["mejor_valor"]) for f in historial if f.get("mejor_valor") not in (None, "—")]
        if puntos:
            x, y = zip(*puntos)
            ax.step(x, y, where="post", marker="o", ms=3, label="mejor valor conocido")
        for f in historial:
            if f.get("tipo") == "reinicio":
                ax.axvline(f["paso"], color="#999999", ls=":", lw=1)
        ax.set_xlabel("paso (líneas punteadas = reinicios)")
    ax.set_ylabel("valor")
    ax.set_title(titulo)
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig


def figura_resultado(res, hechos, normalizado):
    """Elige la figura adecuada para el resultado de UN algoritmo."""
    alg = res.get("algoritmo")
    titulo = f"{res.get('etiqueta', alg)} — {res.get('terminacion', '')}"
    tipo = hechos.get("tipo")
    if tipo == "optimizacion" and alg in ("Genético", "Hill Climbing"):
        opt = hechos["optimizacion"]
        recorrido = res.get("orden_expansion") if alg == "Hill Climbing" else None
        return dibujar_paisaje(opt["xs"], opt["valores_objetivo"], res.get("mejor_estado"), recorrido, titulo)
    grafo = normalizado["grafo"]
    if alg == "Hill Climbing":
        return dibujar_hill(grafo, res.get("orden_expansion"), res.get("inicio"), res.get("objetivo"), titulo,
                            mejor_ruta=res.get("ruta") or res.get("mejor_ruta"))
    if tipo == "laberinto":
        return dibujar_laberinto(hechos["laberinto"]["matriz"], res.get("ruta"), res.get("orden_expansion"),
                                 res.get("inicio"), res.get("objetivo"), titulo)
    return dibujar_grafo(grafo, res.get("ruta"), res.get("orden_expansion"), res.get("inicio"),
                         res.get("objetivo"), titulo)


def graficas_comparativas(df, metricas=None):
    """Barras por algoritmo. df = comparacion.tabla_comparativa(...)."""
    metricas = metricas or ["nodos_expandidos", "costo_total", "longitud", "tiempo_ms"]
    metricas = [m for m in metricas if m in df.columns and df[m].notna().any()]
    if not metricas:
        fig, ax = plt.subplots(figsize=(6, 2))
        ax.text(0.5, 0.5, "Sin métricas numéricas para comparar", ha="center", va="center")
        ax.axis("off")
        return fig
    n = len(metricas)
    cols = 2 if n > 1 else 1
    filas = (n + 1) // 2
    fig, axes = plt.subplots(filas, cols, figsize=(5.5 * cols, 3.2 * filas), squeeze=False)
    etiquetas = df["algoritmo"].astype(str).tolist()
    paleta = plt.get_cmap("tab10")
    for i, m in enumerate(metricas):
        ax = axes[i // cols][i % cols]
        valores = df[m].astype(float).fillna(0).tolist()
        barras = ax.bar(range(len(etiquetas)), valores, color=[paleta(j % 10) for j in range(len(etiquetas))])
        for b, v, orig in zip(barras, valores, df[m].tolist()):
            ax.annotate("sin dato" if orig is None or orig != orig else _fmt(round(v, 3)),
                        (b.get_x() + b.get_width() / 2, v), ha="center", va="bottom", fontsize=8)
        ax.set_xticks(range(len(etiquetas)))
        ax.set_xticklabels(etiquetas, rotation=20, ha="right", fontsize=8)
        ax.set_title(m)
        ax.grid(axis="y", alpha=0.3)
    for j in range(n, filas * cols):
        axes[j // cols][j % cols].axis("off")
    fig.tight_layout()
    return fig
