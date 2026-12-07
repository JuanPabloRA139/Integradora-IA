# Casos de prueba (sección 10 del manual)

| Archivo | Propósito | Resultado esperado |
|---|---|---|
| `01_grafo_simple_no_dirigido.json` | Grafo sin costos, no dirigido (todas las aristas recíprocas, con un ciclo A-B-D-C). | Detecta `lista_simple`, recíproco ⇒ compatible con no dirigido. Permite BFS/DFS y UCS con costo unitario 1 declarado. |
| `02_grafo_simple_dirigido.json` | Grafo sin costos, dirigido (DAG A→…→F). | Detecta `lista_simple`, no recíproco ⇒ dirigido. BFS/DFS respetan direcciones; UCS con costo 1. |
| `03_ponderado_no_dirigido.json` | Ponderado no dirigido donde la ruta de menos pasos no es la más barata. | A→E: BFS da A-B-E (2 aristas, costo 8); UCS da A-C-D-E (3 aristas, costo 7). Distingue costo de longitud. |
| `04_ponderado_dirigido.json` | Ponderado dirigido con la misma trampa pasos vs. costo. | S→G: BFS da S-B-G (costo 12); UCS da S-A-B-C-G (costo 8). |
| `05_dirigido_con_ciclo.json` | Dirigido con ciclos (A→B→C→A y B→C→D→E→B). | Detecta ciclos; los algoritmos no entran en bucle infinito. A→F: A-B-C-D-E-F. |
| `06_laberinto_con_salida.json` | Laberinto 5×5 con camino. | Inicio (0,0), objetivo (4,4): camino de 8 movimientos. |
| `07_laberinto_sin_salida.json` | Mismo laberinto con (2,2) bloqueada. | Inicio (0,0), objetivo (4,4): reporta "Sin camino". |
| `08_grafo_heuristico.json` | Grafo de la sección 4.4 con h(n) para destino H. | Detecta `heuristico` con h completa. S→H: Greedy da S-B-E-H (costo 11); A* y UCS dan S-B-D-H (costo 9). |
| `09_arbol_no_dirigido_hill.json` | Árbol no dirigido; los números son evaluaciones f(A,B) para Hill Climbing. | Detecta árbol (conexo, sin ciclos). Hill Climbing desde A: maximizar/minimizar, laterales, reinicios, criterio de paro. |
| `10_arbol_dirigido_hill.json` | Mismo árbol dirigido desde la raíz A. | Detecta árbol dirigido con raíz A. Mismo experimento de Hill Climbing. |
| `11_invalido_nodo_inexistente.json` | Arista hacia un nodo no definido (B→X). | Rechazado: indica que 'X' no existe y cómo corregirlo. |
| `12_invalido_mal_formado.json` | Sintaxis JSON rota (falta coma y sobra coma final). | Error de carga con línea y columna; la app no se cae. |
| `13_optimizacion_genetico.json` | Esquema de optimización de la sección 4.5 (x ∈ 0..10). | Detecta `optimizacion`. Máximo global x=8 (valor 12); hay óptimo local en x=3 (valor 9) útil para contrastar Hill Climbing vs. genético. |
| `14_hill_meseta.json` | Árbol dirigido con una meseta (A→B→D→F con evaluación 4) para el experimento E3 de Hill Climbing. | Maximizar desde A (experimento E3, valores por defecto: semilla **1**, **3** reinicios, ≤3 laterales): sin laterales se detiene en B (meseta, valor 4); con laterales llega a G (7); con reinicios encuentra C→H (9). Con semilla 0 los reinicios no llegan a C; semillas que sí llegan con 3 reinicios: 1, 2, 3, 4, 7, 8, 13, 15, 18, 20. |

Casos inválidos adicionales (filas irregulares, valores distintos de 0/1, costos no numéricos o negativos, heurística incompleta) se prueban en memoria en `tests/probar_validacion.py`.
