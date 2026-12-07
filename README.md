# Sistema experto para seleccionar, ejecutar y comparar algoritmos de búsqueda y optimización

Aplicación en Python + Streamlit (IA simbólica) que:

1. **carga** un problema en JSON (grafo simple, grafo ponderado, grafo con heurística, laberinto u optimización),
2. **valida** el archivo y deduce sus propiedades (dirigido/recíproco, ciclos, conexo, árbol, costos ≥ 0, heurística completa…),
3. **pregunta** solo lo que falta (objetivo, inicio, destino, parámetros), con preguntas progresivas,
4. **infiere** con reglas IF–THEN qué algoritmos recomendar, cuáles contrastar y cuáles descartar, y elige un experimento (E1–E5) con hipótesis,
5. **ejecuta** los algoritmos con tabla de traza paso a paso y figura,
6. **compara** los resultados y redacta una conclusión automática que confirma o refuta la hipótesis.

Algoritmos: BFS, DFS, UCS, Greedy Best-First, A\*, Hill Climbing y algoritmo genético.

El enunciado completo está en [`docs/manual.md`](docs/manual.md).

## Arquitectura (6 módulos)

La lógica está separada de la interfaz: nada en `core/` importa Streamlit.

| # | Módulo | Archivo | Qué hace |
|---|---|---|---|
| 1–2 | Carga y validación | `core/validacion.py` | `cargar_json(texto)` nunca lanza excepción (devuelve `(datos, error)` con línea y columna). `analizar(datos)` devuelve el diccionario de **hechos**: `tipo`, `valido`, `errores`, `advertencias`, propiedades del grafo y el grafo normalizado `{nodo: {vecino: costo}}`. |
| 3–4 | Preguntas y motor de reglas | `core/reglas.py` | `preguntas_necesarias()` genera las preguntas pendientes según hechos y respuestas. `inferir()` aplica la base de conocimiento `REGLAS` (R1–R22) y elige un experimento de `EXPERIMENTOS` (E1–E5); verifica la admisibilidad de h(n) contra Dijkstra. |
| 5 | Algoritmos | `core/algoritmos.py` | `normalizar()` prepara grafo, inicio, objetivo y heurística (en laberintos, Manhattan/Chebyshev automática). BFS, DFS, UCS, Greedy, A\*, Hill Climbing y genético; todos devuelven traza, orden de expansión, ruta, costo, nodos expandidos, tiempo, memoria y condición de terminación. |
| 6 | Visualización | `core/visualizacion.py` | Figuras networkx/matplotlib: grafo con la ruta y el orden de expansión, laberinto, paisaje de optimización, convergencia y gráficas comparativas. |
| 7 | Comparación | `core/comparacion.py` | Ejecuta el experimento, arma la tabla comparativa, verifica que las condiciones sean comparables y redacta la conclusión automática con el veredicto sobre la hipótesis. |
| — | Interfaz | `app.py` | Streamlit: solo muestra datos y recoge respuestas, en 5 pestañas (Carga → Preguntas → Sistema experto → Ejecución → Comparación). |

```
app.py                 Interfaz Streamlit (solo presentación)
core/                  Lógica (validacion, reglas, algoritmos, visualizacion, comparacion)
ejemplos_json/         14 casos de prueba (ver tabla abajo y su README)
tests/                 Scripts de verificación y generación de evidencias
evidencias/            PNG de E1, E2 y E3 para el reporte (generados por tests/generar_evidencias.py)
docs/manual.md         Enunciado del proyecto
```

## Instalación

Requiere Python 3.10 o superior (desarrollado con 3.12).

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

## Ejecución

```bash
streamlit run app.py
```

Se abre el navegador en `http://localhost:8501`. Sube un `.json` o, en *Carga rápida (demo)*, elige un archivo de `ejemplos_json/` y pulsa **Cargar ejemplo**. El botón **Reiniciar** de la barra lateral limpia todo para cargar otro problema.

## JSON de ejemplo (`ejemplos_json/`)

| Archivo | Tipo | Qué demuestra |
|---|---|---|
| `01_grafo_simple_no_dirigido.json` | lista simple | Sin costos, recíproco ⇒ no dirigido; BFS/DFS (UCS con costo 1). |
| `02_grafo_simple_dirigido.json` | lista simple | DAG dirigido; los algoritmos respetan las direcciones. |
| `03_ponderado_no_dirigido.json` | ponderado | **E1**: A→E, BFS da A-B-E (costo 8) y UCS da A-C-D-E (costo 7). |
| `04_ponderado_dirigido.json` | ponderado | Misma trampa pasos vs. costo en dirigido (S→G: 12 vs. 8). |
| `05_dirigido_con_ciclo.json` | ponderado | Ciclos: ningún algoritmo entra en bucle. |
| `06_laberinto_con_salida.json` | laberinto | 5×5, (0,0)→(4,4) en 8 movimientos; h Manhattan automática. |
| `07_laberinto_sin_salida.json` | laberinto | Igual pero con (2,2) bloqueada: **Sin camino**. |
| `08_grafo_heuristico.json` | heurístico | **E2**: S→H, Greedy da costo 11, A\* y UCS costo 9; h admisible. |
| `09_arbol_no_dirigido_hill.json` | ponderado (árbol) | Hill Climbing sobre evaluaciones f(A,B). |
| `10_arbol_dirigido_hill.json` | ponderado (árbol) | Igual, dirigido desde la raíz A. |
| `11_invalido_nodo_inexistente.json` | inválido | B apunta a X, que no existe: error con sugerencia. |
| `12_invalido_mal_formado.json` | inválido | JSON roto: error con línea y columna, la app no se cae. |
| `13_optimizacion_genetico.json` | optimización | **E4**: máximo global x=8 (12), óptimo local x=3 (9). |
| `14_hill_meseta.json` | ponderado (árbol) | **E3**: meseta; sin laterales 4, con laterales 7, con reinicios 9. |

Detalle de cada caso en [`ejemplos_json/README.md`](ejemplos_json/README.md).

## Base de conocimiento

### Reglas IF–THEN (R1–R22, en `core/reglas.py`)

**Recomendación**
- **R1** SI objetivo = costo mínimo Y costos ≥ 0 Y h usable ⇒ A\*; contrastar UCS y Greedy (E2).
- **R2** SI objetivo = costo mínimo Y costos ≥ 0 Y sin h ⇒ UCS; contrastar BFS y DFS (E1).
- **R3** SI objetivo = evaluar heurística Y h usable ⇒ Greedy; contrastar A\* y UCS (E2).
- **R4** SI objetivo ∈ {pocos pasos, explorar} Y hay costos Y prioridad = minimizar costo ⇒ UCS vs. BFS/DFS (E1).
- **R5** SI objetivo = pocos pasos ⇒ BFS; contrastar DFS (E5).
- **R6** SI objetivo = explorar ⇒ BFS y DFS, comparar orden de expansión (E5).
- **R7** SI objetivo = optimizar con Hill Climbing Y evaluaciones distintas ⇒ Hill Climbing en 3 configuraciones (E3).
- **R8** SI tipo = optimización ⇒ genético; contrastar Hill Climbing (E4).

**Alternativas**
- **R9** SI costo mínimo Y costos negativos ⇒ BFS/DFS sin garantía de costo (E5).
- **R10** SI evaluar heurística Y sin h usable ⇒ pedir h(n); mientras, UCS vs. BFS/DFS (E1).

**Descartes**
- **R11** costos negativos ⇒ descartar UCS y A\*.
- **R12** sin h(n) completa ⇒ descartar Greedy y A\*.
- **R13** h(objetivo) ≠ 0 ⇒ la h es de otro destino: descartar Greedy y A\*.
- **R14** grafo sin costos ⇒ UCS solo con costo 1; descartar Hill Climbing.
- **R15** tipo ≠ optimización ⇒ descartar el genético.
- **R16** problema de rutas con objetivo ≠ Hill Climbing ⇒ descartar Hill Climbing (no usa g(n)).
- **R17** tipo = optimización ⇒ descartar BFS, DFS, UCS, Greedy y A\*.

**Avisos y advertencias**
- **R18** laberinto ⇒ h automática (Manhattan con 4 movimientos, Chebyshev con 8).
- **R19** h(n) ≤ h\*(n) para todo n (verificado con Dijkstra) ⇒ A\* garantiza el óptimo.
- **R20** existe n con h(n) > h\*(n) ⇒ A\* sin garantía; comparar con UCS.
- **R21** no hay camino de inicio a objetivo ⇒ se espera "Sin camino" en todos.
- **R22** conexiones no recíprocas y el usuario confirma "dirigido" ⇒ se respetan las direcciones.

### Experimentos

| ID | Nombre | Algoritmos | Criterio | Hipótesis |
|---|---|---|---|---|
| E1 | Efecto de ignorar pesos | UCS, BFS, DFS | costo total | BFS minimiza aristas pero no costo; UCS obtiene el costo mínimo; DFS puede dar rutas más largas o caras. |
| E2 | Efecto de la heurística | A\*, UCS, Greedy | costo total | Con h admisible, A\* iguala el costo de UCS expandiendo menos nodos; Greedy expande aún menos pero puede no ser óptimo. |
| E3 | Búsqueda local | Hill Climbing ×3 | mejor valor | Sin laterales se detiene en el primer máximo local o meseta; laterales y reinicios igualan o mejoran el valor con más esfuerzo. |
| E4 | Población vs. búsqueda local | Genético, Hill Climbing | mejor valor | Hill Climbing queda en el primer óptimo local; el genético alcanza el global con más evaluaciones. |
| E5 | Orden de exploración | BFS, DFS | longitud | BFS encuentra la ruta con menos aristas; DFS no lo garantiza. |

## Guion de demostración (10 min)

Antes de empezar: `streamlit run app.py`, navegador a pantalla completa. Todos los archivos se cargan desde **Carga rápida (demo) → Cargar ejemplo**. Entre un caso y otro, pulsar **🔄 Reiniciar** en la barra lateral.

### 1. `08_grafo_heuristico.json`: E2, efecto de la heurística (≈3 min)

1. **Pestaña 1:** señalar *Estructura reconocida: heurístico*, la tabla de hechos (heurística completa, no recíproco) y que la barra lateral ya muestra el archivo, el tipo y los nodos.
2. **Pestaña 2:** responder *¿Qué buscas?* = **Camino de menor costo total**, inicio **S**, objetivo **H**, grafo **dirigido** (son los valores por defecto: basta *Responder lo pendiente con valores por defecto*).
3. **Pestaña 3:** señalar las reglas activadas **R1** (A\*, contrastar UCS y Greedy), **R19** (h admisible verificada con Dijkstra), **R12/R15/R16** (descartes) y **R22** (dirigido). Abrir *Tabla h(n) vs h\*(n)*. Leer la hipótesis de **E2**.
4. **Pestaña 4 → Ejecutar experimento → sub-pestaña A\*:** en la tabla de iteraciones, **paso 3**: al expandir B, la columna *actualizaciones_padre* dice `padre(D)=B, g=5 (antes A, g=7)`. **D cambia de padre A→B** porque encontró un camino más barato (S-B-D cuesta 5 y S-A-D cuesta 7). Así A\* corrige su ruta sobre la marcha.
5. **Pestaña 5:** A\* y UCS empatan en costo **9** (S-B-D-H), pero A\* expande **5** nodos y UCS **7**. Greedy expande solo **4**, pero devuelve S-B-E-H con costo **11**. La conclusión dice que la hipótesis se **confirma**.

### 2. `03_ponderado_no_dirigido.json`: E1, menos pasos ≠ menor costo (≈1.5 min)

1. Valores por defecto: costo mínimo, inicio **A**, objetivo **E**, sin heurística.
2. **Pestaña 3:** se activa **R2** (UCS; contrastar BFS y DFS) y **R12** descarta Greedy/A\* porque no hay h(n).
3. **Pestañas 4–5:** BFS da **A-B-E** (2 aristas, costo **8**) y UCS da **A-C-D-E** (3 aristas, costo **7**). La conclusión dice que la ruta de menos pasos *NO es la de menor costo*.

### 3. `07_laberinto_sin_salida.json`: Sin camino (≈1 min)

1. **Pestaña 1:** laberinto 5×5 con la celda (2,2) bloqueada.
2. Valores por defecto: pocos pasos, (0,0) → (4,4), 4 movimientos, costo 1.
3. **Pestaña 3:** **R21 Objetivo inalcanzable** ya anticipa el resultado antes de ejecutar. Se elige el experimento **E5**.
4. **Pestaña 4:** BFS y DFS terminan con **Sin camino** después de expandir las 9 celdas alcanzables. La figura muestra la zona explorada y la app no falla.

### 4. `14_hill_meseta.json`: E3, búsqueda local 4 → 7 → 9 (≈2 min)

1. **Pestaña 2 (aquí NO usar los valores por defecto en la primera ronda):** cambiar *¿Qué buscas?* a **Optimizar con Hill Climbing**. Dejar inicio **A**, objetivo **H** y **dirigido**, y pulsar *Guardar respuestas*. En las rondas siguientes (maximizar, laterales, 3 reinicios, 100 iteraciones, semilla 1, ≤3 laterales) sí se puede usar *Responder lo pendiente con valores por defecto*.
2. **Pestaña 3:** se activa **R7** y el experimento **E3**. Explicar que los pesos son evaluaciones f(A,B), no costos.
3. **Pestaña 4**, una sub-pestaña por configuración:
   - **Sin laterales:** A→B, valor **4**. Se detiene en una **meseta** porque B→D también vale 4.
   - **Con laterales (≤3):** A→B→D→F→G, valor **7**. Cruza la meseta pero termina en un máximo local.
   - **Con laterales y 3 reinicios:** tras reiniciar en C encuentra C→H, valor **9**. La traza muestra los puntos de reinicio.
4. **Pestaña 5:** la columna *mejor_valor* de la tabla comparativa sube **4 → 7 → 9** a costa de más iteraciones. Mostrar las gráficas de convergencia de cada configuración y la hipótesis **confirmada**.

### 5. `13_optimizacion_genetico.json`: E4, población vs. búsqueda local (≈1.5 min)

1. **Pestaña 1:** tipo **optimización**, x ∈ [0, 10]; máximo global en x=8 (12).
2. Valores por defecto (maximizar, población 10, 30 generaciones, mutación 0.1, semilla 0).
3. **Pestaña 3:** **R8** (genético; contrastar Hill Climbing) y **R17** (descarta BFS/DFS/UCS/Greedy/A\*: no hay ruta).
4. **Pestañas 4–5:** Hill Climbing sube 0→1→2→3 y se queda en el **óptimo local x=3 (9)** con 4 evaluaciones. El genético llega al **global x=8 (12)** con 310 evaluaciones. Mejor resultado, pero a un costo de evaluaciones mucho mayor.

### 6. `12_invalido_mal_formado.json`: manejo de errores (≈0.5 min)

1. Cargar el archivo: la app muestra *JSON mal formado (línea 4, columna 3): Expecting ',' delimiter* con una sugerencia de corrección. La barra lateral marca **JSON inválido**.
2. Mostrar que las demás pestañas piden un archivo válido y que la app no se cae. (Opcional: `11_invalido_nodo_inexistente.json` explica que `'X'` no está definido.)

### Preguntas probables del profesor

**¿Por qué A\* es óptimo?**
Ordena la frontera por f(n) = g(n) + h(n). Si los costos son ≥ 0 y h es admisible (h(n) ≤ h\*(n), nunca sobreestima), cuando el objetivo sale de la frontera su f es el costo real, y todo nodo pendiente tiene un f que es una cota inferior de cualquier otra ruta. Por eso no puede existir una ruta más barata sin explorar. La app verifica la admisibilidad contra Dijkstra (R19/R20) y reabre nodos si encuentra un g menor, como D en el paso 3.

**¿Qué diferencia hay entre g(n) en UCS y la evaluación f(A,B) de Hill Climbing?**
g(n) es un costo **acumulado** desde el inicio: se suma a lo largo de la ruta, se minimiza y UCS lo usa para garantizar el camino más barato. f(A,B) es una evaluación **local** del movimiento A→B: Hill Climbing solo mira a los vecinos del estado actual y toma el mejor, sin recordar ni sumar el camino. Por eso puede quedar atrapado en máximos locales o mesetas, y por eso R16 impide compararlo con BFS/UCS en costo.

**¿Por qué DFS no garantiza la ruta más corta?**
Usa una pila (LIFO) y profundiza por el primer vecino hasta el fondo. Devuelve la **primera** ruta que encuentra, que depende del orden de los vecinos, no la de menos aristas ni la de menor costo. BFS sí garantiza el mínimo de aristas porque explora por niveles, y UCS el mínimo costo.

**¿Cómo decide el motor de reglas?**
Hace encadenamiento hacia adelante sobre una memoria de trabajo que reúne los hechos del JSON, las respuestas del usuario y los hechos derivados (h usable, h admisible, objetivo alcanzable…). Evalúa cada regla R1–R22 en orden. Las que se cumplen recomiendan, contrastan o descartan algoritmos, y la primera regla de recomendación que se activa fija el experimento. Los descartes ganan sobre las recomendaciones, y luego se verifica la compatibilidad técnica de cada algoritmo. Todo queda visible en la pestaña 3: reglas activadas con su justificación, reglas no activadas y la condición que falló.

## Pruebas y evidencias

```bash
python tests/probar_validacion.py   # clasificación y errores de todos los JSON
python tests/probar_algoritmos.py   # rutas, costos y "Sin camino" de cada algoritmo (-v: trazas)
python tests/probar_reglas.py       # preguntas progresivas y reglas/experimentos (-v: detalle)
python tests/probar_app_flujo.py    # flujo completo sin interfaz + prueba de humo de app.py (-v: conclusiones)
python tests/generar_evidencias.py  # un PNG por algoritmo de E1, E2 y E3 en evidencias/
```

`probar_app_flujo.py` guarda figuras de trabajo en `tests/salida_figuras/` (ignorada por git). Las figuras para el reporte son las de `evidencias/`, que sí se versionan.

Reproducibilidad: Hill Climbing usa la semilla 1 por defecto (con 3 reinicios encuentra la rama C→H del ejemplo 14) y el genético usa la semilla 0.

## Formatos JSON aceptados

| Tipo | Ejemplo |
|---|---|
| Lista simple | `{"A": ["B", "C"], "B": ["A"], "C": ["A"]}` |
| Ponderado | `{"A": {"B": 2}, "B": {"A": 2}}` |
| Laberinto | `{"laberinto": [[0, 1], [0, 0]]}` (0 = libre, 1 = pared) |
| Heurístico | `{"grafo": {...}, "heuristica": {"A": 3, "B": 0}}` |
| Optimización | `{"tipo": "optimizacion", "dominio": {"min": 0, "max": 10, "paso": 1}, "valores_objetivo": [...]}` |
