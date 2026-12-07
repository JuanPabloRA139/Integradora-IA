# CLAUDE.md

Proyecto escolar: sistema experto (IA simbólica) que carga problemas en JSON (grafos, laberintos, optimización), los valida, hace preguntas dinámicas, recomienda algoritmos con reglas IF–THEN, los ejecuta con trazas y compara resultados. El enunciado completo está en `docs/manual.md`. Plazo muy corto: priorizar que funcione sobre que sea perfecto.

Stack: Python 3.12 + Streamlit + pandas + networkx + matplotlib. Textos, nombres de variables y mensajes en español.

## Arquitectura

La lógica está separada de la interfaz: `core/` no importa Streamlit; `app.py` solo muestra y pide datos.

- `core/validacion.py` — `cargar_json(texto) -> (datos, error)` nunca lanza excepción. `analizar(datos) -> hechos` (dict) con `tipo` (`lista_simple` | `ponderado` | `laberinto` | `heuristico` | `optimizacion`), `valido`, `errores`, `advertencias` y propiedades (`es_reciproco`, `tiene_ciclos`, `es_conexo`, `es_arbol`, `raiz`, `costos_no_negativos`, `tiene_heuristica`, ...). `hechos["grafo"]` es el grafo normalizado `{nodo: {vecino: costo}}` (lista simple => costo 1; laberinto => nodos `"(fila,col)"`, 4 movimientos). Los demás módulos deben trabajar sobre ese formato.
- `core/reglas.py` — `preguntas_necesarias(hechos, respuestas)` (progresivas; cada pregunta trae id, texto, tipo, opciones, etiquetas, defecto, motivo, error), `inferir(hechos, respuestas, datos) -> plan` (reglas_activadas/no_activadas, algoritmos_recomendados, contrastes, descartados, evaluacion_algoritmos [compatibilidad técnica / pertinencia / utilidad], experimento, ejecuciones [{etiqueta, algoritmo, params}], normalizado, admisibilidad, datos_faltantes, listo_para_ejecutar). Base de conocimiento explícita en `REGLAS` (R1–R22) y `EXPERIMENTOS` (E1–E5). `verificar_admisibilidad(grafo, h, objetivo)` compara h contra Dijkstra.
- `core/algoritmos.py` — `normalizar(datos, hechos, opciones) -> {grafo, heuristica, inicio, objetivo, notas, errores}` (opciones: `no_dirigido`, `movimientos` 4/8, `costo_movimiento`, `costo_diagonal`, `inicio`, `objetivo`; en laberinto inicio/objetivo son `(fila, col)` y la heurística Manhattan/Chebyshev se calcula sola). Algoritmos con firma `(grafo, inicio, objetivo, heuristica=None, **params)` en el dict `ALGORITMOS`; `genetico(hechos["optimizacion"], ...)` aparte. Todos devuelven `traza` (columnas de la sección 8.2), `orden_expansion`, `ruta` (None = sin camino), `longitud`, `costo_total`, `nodos_expandidos`, `iteraciones`, `tiempo_ms`, `memoria_kb`, `terminacion`, `exito`, `notas` y `error` si los datos no sirven. En Hill Climbing los pesos son la evaluación local f(A,B), no un costo g(n).
  `preparar_experimento(exp_id, plan, hechos, respuestas)` instancia otro experimento compatible. Semilla por defecto de Hill Climbing: `SEMILLA_HILL = 1` (demuestra E3 en el ejemplo 14).
- `core/visualizacion.py` — backend Agg; todas las funciones devuelven la figura (cerrarla con `plt.close`). `figura_resultado(res, hechos, normalizado)` elige la figura correcta (grafo, laberinto, Hill Climbing o paisaje). Layout determinista (árboles por capas, resto spring con semilla).
- `core/comparacion.py` — `ejecutar_experimento(plan, hechos, ejecuciones) -> {etiqueta: resultado}`, `tabla_comparativa`, `verificar_condiciones`, `conclusion_automatica(resultados, criterio, experimento, contexto)` (estructura de la sección 9.6 + veredicto de hipótesis). Criterios: costo, pasos, nodos, tiempo, valor.
- `app.py` — 5 pestañas (carga, preguntas, sistema experto, ejecución, comparación). Estado en `st.session_state` (`archivo`, `datos`, `hechos`, `respuestas`, `resultados`, `config_ejecucion`). El plan se recalcula en cada render con `inferir`. Cada sección va envuelta en `seccion()` para que una excepción no tumbe la app.

## Comandos

- App: `streamlit run app.py`
- Flujo completo + prueba de humo de la app (AppTest): `python tests/probar_app_flujo.py [-v]` — correrlo tras cualquier cambio en app.py.
- Pruebas de reglas: `python tests/probar_reglas.py [-v]`
- Pruebas de algoritmos: `python tests/probar_algoritmos.py [-v]` (debe terminar en "N/N verificaciones OK"; `-v` imprime las trazas)
- Pruebas de validación: `python tests/probar_validacion.py` (debe terminar en "N/N casos OK"). Al agregar un ejemplo a `ejemplos_json/`, agregar su resultado esperado en `ESPERADO` y una fila en `ejemplos_json/README.md`.
