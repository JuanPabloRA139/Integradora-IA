"""Simula el flujo completo de la app SIN Streamlit:
cargar → analizar → responder preguntas → inferir → ejecutar → comparar → concluir,
y genera todas las figuras (se guardan en tests/salida_figuras/ para revisarlas).

Además hace una prueba de humo de app.py con streamlit.testing (AppTest).

Uso (desde la raíz del proyecto):  python tests/probar_app_flujo.py [-v]
  -v  imprime la conclusión automática completa de cada caso
"""

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import matplotlib.pyplot as plt  # noqa: E402

from core import visualizacion as vis  # noqa: E402
from core.comparacion import (CRITERIO_DE_METRICA, conclusion_automatica, ejecutar_experimento,  # noqa: E402
                              tabla_comparativa, verificar_condiciones, veredicto_hipotesis)
from core.reglas import inferir, preguntas_necesarias, respuestas_por_defecto  # noqa: E402
from core.validacion import analizar, cargar_json  # noqa: E402

VERBOSE = "-v" in sys.argv
SALIDA = RAIZ / "tests" / "salida_figuras"
SALIDA.mkdir(exist_ok=True)

# archivo, respuestas del usuario (el resto por defecto), experimento esperado, veredicto esperado
CASOS = [
    ("03_ponderado_no_dirigido.json", {"objetivo_usuario": "costo_minimo", "inicio": "A", "objetivo": "E"}, "E1", "confirmada"),
    ("06_laberinto_con_salida.json", {"objetivo_usuario": "evaluar_heuristica", "inicio": "0,0", "objetivo": "4,4"}, "E2", "confirmada"),
    ("07_laberinto_sin_salida.json", {"objetivo_usuario": "pocos_pasos", "inicio": "0,0", "objetivo": "4,4"}, "E5", "no aplicable"),
    ("08_grafo_heuristico.json", {"objetivo_usuario": "costo_minimo", "inicio": "S", "objetivo": "H"}, "E2", "confirmada"),
    ("09_arbol_no_dirigido_hill.json", {"objetivo_usuario": "optimizar_hill", "inicio": "A", "objetivo": ""}, "E3", "parcialmente confirmada"),
    ("13_optimizacion_genetico.json", {}, "E4", "confirmada"),
    ("14_hill_meseta.json", {"objetivo_usuario": "optimizar_hill", "inicio": "A", "objetivo": ""}, "E3", "confirmada"),
]

checks = []


def check(texto, ok):
    checks.append((texto, bool(ok)))


def flujo(nombre, respuestas_usuario, exp_esperado, veredicto_esperado):
    print(f"\n{'=' * 78}\n{nombre}")
    # 1. Carga y validación
    datos, err = cargar_json((RAIZ / "ejemplos_json" / nombre).read_bytes())
    assert err is None, err
    hechos = analizar(datos)
    print(f"  tipo={hechos['tipo']} valido={hechos['valido']}")

    # 2. Preguntas progresivas: se responden por rondas, como en la interfaz
    respuestas, rondas = {}, 0
    while True:
        pendientes = preguntas_necesarias(hechos, respuestas)
        if not pendientes:
            break
        rondas += 1
        for p in pendientes:
            respuestas[p["id"]] = respuestas_usuario.get(p["id"], p["defecto"])
        assert rondas < 10, f"preguntas sin terminar: {[p['id'] for p in pendientes]}"
    print(f"  preguntas respondidas en {rondas} ronda(s): {respuestas}")

    # 3. Inferencia
    plan = inferir(hechos, respuestas, datos)
    exp = plan["experimento"]
    print(f"  reglas: {[r['id'] for r in plan['reglas_activadas']]} → {exp['id']} {exp['nombre']}")
    check(f"{nombre}: experimento {exp_esperado}", exp["id"] == exp_esperado)
    check(f"{nombre}: plan listo para ejecutar", plan["listo_para_ejecutar"])

    # 4. Ejecución + figuras por algoritmo
    resultados = ejecutar_experimento(plan, hechos)
    for etiqueta, r in resultados.items():
        fig = vis.figura_resultado(r, hechos, plan["normalizado"])
        archivo = SALIDA / f"{nombre[:2]}_{etiqueta.replace(' ', '_').replace('*', 'estrella').replace('(', '').replace(')', '').replace('≤', 'max')}.png"
        fig.savefig(archivo, dpi=70)
        plt.close(fig)
        if r["algoritmo"] in ("Hill Climbing", "Genético"):
            fig = vis.grafica_convergencia(r["traza"], f"Convergencia {etiqueta}")
            plt.close(fig)
        ruta = " → ".join(map(str, r["ruta"])) if r.get("ruta") else "Sin camino"
        print(f"    {etiqueta:<32} {r['terminacion']:<45} {ruta}")
        check(f"{nombre}/{etiqueta}: sin error y con traza", not r.get("error") and r["traza"])

    # 5. Comparación
    df = tabla_comparativa(resultados)
    fig = vis.graficas_comparativas(df)
    fig.savefig(SALIDA / f"{nombre[:2]}_comparacion.png", dpi=70)
    plt.close(fig)
    ctx = plan["memoria"]
    cond = verificar_condiciones(resultados, {"archivo": nombre, "tipo": hechos["tipo"],
                                              "heuristica_origen": ctx.get("heuristica_origen")})
    check(f"{nombre}: condiciones comparables", cond["comparable"])

    # 6. Conclusión
    criterio = CRITERIO_DE_METRICA[exp["criterio_principal"]]
    contexto = {"h_admisible": ctx.get("h_admisible"), "modo": respuestas.get("modo", "maximizar")}
    texto = conclusion_automatica(resultados, criterio, exp, contexto)
    estructura = ["Criterio prioritario", "Resultados medidos", "Algoritmo favorecido", "Justificación", "Limitaciones", "Hipótesis"]
    check(f"{nombre}: conclusión con la estructura de la sección 9.6", all(s in texto for s in estructura)
          and [texto.index(s) for s in estructura] == sorted(texto.index(s) for s in estructura))
    veredicto = veredicto_hipotesis(resultados, exp, contexto["modo"])
    print(f"  criterio={criterio} → hipótesis {veredicto}")
    check(f"{nombre}: hipótesis {veredicto_esperado}", veredicto == veredicto_esperado)
    if VERBOSE:
        print("\n" + texto)
    return resultados, texto


def main():
    salida = {}
    for caso in CASOS:
        salida[caso[0]] = flujo(*caso)

    # Verificaciones de contenido de la conclusión
    _, t08 = salida["08_grafo_heuristico.json"]
    check("08: conclusión declara costo óptimo DEMOSTRADO (UCS / A* admisible)", "DEMOSTRADO" in t08)
    check("08: empate A*/UCS en costo nombrado", "Empate entre A*, UCS" in t08)
    _, t03 = salida["03_ponderado_no_dirigido.json"]
    check("03: distingue menos pasos de menor costo", "NO es la de menor costo" in t03)
    _, t07 = salida["07_laberinto_sin_salida.json"]
    check("07: conclusión reporta 'Sin camino'", "Sin camino" in t07 or "sin camino" in t07)
    r14, t14 = salida["14_hill_meseta.json"]
    check("14: con reinicios encuentra C→H (valor 9)", list(r14.values())[-1]["mejor_valor"] == 9)
    check("Conclusiones advierten que el tiempo no es concluyente", all("no son concluyentes" in t for _, t in salida.values()))

    # Mezcla no comparable: Hill Climbing + BFS
    mezcla = {"BFS": salida["03_ponderado_no_dirigido.json"][0]["BFS"],
              "HC": list(salida["09_arbol_no_dirigido_hill.json"][0].values())[0]}
    cond = verificar_condiciones(mezcla, {"archivo": "mezcla"})
    check("Mezclar Hill Climbing con BFS se marca como NO comparable", not cond["comparable"])

    # Prueba de humo de la app con Streamlit AppTest
    try:
        from streamlit.testing.v1 import AppTest
    except ImportError:
        AppTest = None
        print("  (streamlit no instalado: se omite la prueba de humo de app.py)")
    if AppTest:
        print(f"\n{'=' * 78}\nPRUEBA DE HUMO DE app.py (AppTest)")
        for nombre in [c[0] for c in CASOS] + ["12_invalido_mal_formado.json", "11_invalido_nodo_inexistente.json"]:
            at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=120).run()

            def boton(texto):
                return next((b for b in at.button if texto in b.label), None)

            next(s for s in at.selectbox if "ejemplo" in s.label.lower()).set_value(nombre)
            boton("Cargar ejemplo").click()
            at.run()
            pasos = ["carga"]
            barra = " ".join(m.value for m in at.sidebar.markdown)
            check(f"app {nombre}: la barra lateral muestra el archivo justo tras cargarlo",
                  nombre in barra and not any("Sin archivo" in i.value for i in at.sidebar.info))
            if nombre.startswith(("11", "12")):
                check(f"app {nombre}: muestra error sin caerse", not at.exception and len(at.error) > 0)
                print(f"  {nombre}: errores mostrados = {[e.value[:70] for e in at.error]}")
                continue
            for _ in range(5):  # rondas de preguntas progresivas con valores por defecto
                b = boton("por defecto")
                if b is None:
                    break
                b.click()
                at.run()
                pasos.append("preguntas")
            ejecutar = boton("Ejecutar experimento")
            if ejecutar is not None and not ejecutar.disabled:
                ejecutar.click()
                at.run()
                pasos.append("ejecución")
            conclusion = any("Criterio prioritario" in m.value for m in at.markdown)
            for e in at.exception:
                print("  EXCEPCIÓN EN APP:", e.message)
            print(f"  {nombre}: {' → '.join(pasos)} | conclusión mostrada: {conclusion} | excepciones: {len(at.exception)}")
            check(f"app {nombre}: flujo completo sin excepciones y con conclusión", not at.exception and conclusion)

        # Reiniciar limpia el estado
        boton("Reiniciar").click()
        at.run()
        check("app: Reiniciar limpia el archivo cargado",
              not at.exception and "archivo" not in at.session_state and any("Sin archivo" in i.value for i in at.info))

    print(f"\n{'=' * 78}\nVERIFICACIONES")
    for texto, ok in checks:
        print(f"  {'OK   ' if ok else 'FALLO'} {texto}")
    fallos = sum(not ok for _, ok in checks)
    print(f"\n{len(checks) - fallos}/{len(checks)} verificaciones OK  (figuras en {SALIDA})")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
