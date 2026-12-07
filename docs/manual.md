**Sistema experto para seleccionar, ejecutar y comparar algoritmos de búsqueda y optimización**

**Modalidad sugerida**: equipos de 1 – 4 integrantes

**Plataforma**: Python, C, C++ u otro lenguaje

**Productos**: aplicación gráfica + código (en colab o VS Code) + casos JSON + reporte técnico

**IMPORTANTE** La interfaz gráfica es obligatoria. Se sugiere Gradio en Google Colab, Streamlit en VS Code u otra alternativa funcional. Un notebook con solo entradas por consola no cumple el requisito de interfaz.

# 1. Propósito y resultado esperado

Construir un sistema basado en IA simbólica que reciba problemas (grafos/laberintos) descritos en JSON, identifique sus propiedades, haga preguntas pertinentes, aplique reglas IF–THEN para recomendar algoritmos y diseñar comparaciones justificadas, ejecute dichas técnicas y presente trazas (registros que permiten reconstruir qué hizo un programa durante su ejecución), soluciones visuales y conclusiones basadas en evidencias.

El sistema NO debe limitarse a ejecutar todas las técnicas disponibles. Debe distinguir compatibilidad, pertinencia y finalidad de cada experimento.

# 2. Diseño y organización de los experimentos

Los estudiantes deberán realizar un mínimo de tres experimentos, cuya organización y agrupación de algoritmos quedará a su criterio.

Cada equipo deberá definir y justificar sus agrupaciones considerando los objetivos del experimento, las características de los algoritmos seleccionados y los criterios de evaluación utilizados.

Se podrán realizar experimentos adicionales de manera opcional, siempre que aporten información relevante al análisis comparativo.

**Nota:** La cantidad mínima de experimentos no corresponde necesariamente al número de algoritmos implementados. Un experimento puede incluir uno o varios algoritmos, según el diseño experimental propuesto, la idea es que esten todos los algoritmos vistos en la unidad 2 con consideración opcional de algoritmo genético.

**Tabla de tipos de problemas y algoritmos**

| Tipo de problema    | Algoritmos incluidos                                                        | Propósito                                                                                      |
|---------------------|-----------------------------------------------------------------------------|------------------------------------------------------------------------------------------------|
| Búsqueda de caminos | BFS, DFS, UCS, Greedy Best-First Search, A\*                                | Rutas en árboles, grafos dirigidos/no dirigidos y laberintos.                                  |
| Optimización        | Hill Climbing y algoritmo genético (este ultimo opcional y con valor extra) | Mejora de soluciones mediante función o criterio de evaluación en árboles/grafos o laberintos. |

**IMPORTANTE. En la implementación de Hill Climbing trabajada en clase, los números de las transiciones (p. ej., A→B = 2) se interpretan como evaluaciones locales del movimiento. No se debe confundir esta evaluación con el costo acumulado de una ruta (g(n)).**

# 3. Flujo obligatorio de los módulos

**Tabla de flujo sugerido**

| Módulo                    | Responsabilidad                                                                                   | Salida esperada                                   |
|---------------------------|---------------------------------------------------------------------------------------------------|---------------------------------------------------|
| 1\. Carga de datos        | Subir archivo .json desde la interfaz.                                                            | Archivo recibido; nombre y contenido disponibles. |
| 2\. Análisis y validación | Clasificar estructura; revisar dirección, costos, heurísticas, consistencia y errores.            | Resumen de hechos y validaciones.                 |
| 3\. Preguntas dinámicas   | Solicitar solo parámetros faltantes según datos y objetivo.                                       | Preguntas y respuestas estructuradas.             |
| 4\. Inferencia simbólica  | Aplicar base de conocimiento y reglas IF–THEN; recomendar algoritmo(s) y seleccionar experimento. | Plan de ejecución con justificación e hipótesis.  |
| 5\. Ejecución y trazas    | Correr los algoritmos del experimento seleccionado; registrar cada paso y representar resultados. | Tablas, secuencias y figuras por algoritmo.       |
| 6\. Comparación           | Evaluar métricas contra el criterio declarado por el usuario.                                     | Tabla comparativa y conclusión razonada.          |

# 4. Módulo 1: Carga de archivos JSON

La aplicación debe incorporar un componente visible para subir archivos .json (no rutas de archivo escritas a mano). Los estudiantes deben usar los siguientes formatos.

## 4.1 Grafo o árbol sin costos

<table>
<colgroup>
<col style="width: 100%" />
</colgroup>
<thead>
<tr class="header">
<th>{<br />
"A": ["B", "C"],<br />
"B": ["A", "D"],<br />
"C": ["A"],<br />
"D": ["B"]<br />
}</th>
</tr>
</thead>
<tbody>
</tbody>
</table>

Las listas son los vecinos; no se proporcionan costo explícitos. Si UCS requiere ejecutarse, se podrá asumir un costo unitario de 1 por conexión, informándolo en pantalla.

## 4.2 Grafo o árbol ponderado

<table>
<colgroup>
<col style="width: 100%" />
</colgroup>
<thead>
<tr class="header">
<th>{<br />
"A": {"B": 2, "C": 4},<br />
"B": {"A": 2, "D": 3},<br />
"C": {"A": 4, "D": 1},<br />
"D": {"B": 3, "C": 1}<br />
}</th>
</tr>
</thead>
<tbody>
</tbody>
</table>

En UCS los números son costos de las aristas. En la práctica de Hill Climbing impartida, estos mismos números se interpretan como valores de evaluación de movimientos, por ejemplo f(A,B)=2. La interpretación debe indicarse según el experimento.

## 4.3 Laberinto como matriz

<table>
<colgroup>
<col style="width: 100%" />
</colgroup>
<thead>
<tr class="header">
<th>{<br />
"laberinto": [<br />
[0, 0, 1, 0],<br />
[1, 0, 1, 0],<br />
[0, 0, 0, 0],<br />
[0, 1, 1, 0]<br />
]<br />
}</th>
</tr>
</thead>
<tbody>
</tbody>
</table>

0 = libre; 1 = obstáculo. Inicio y destino se piden en la interfaz como coordenadas (fila, columna), no deben ser paredes. Deben especificarse los movimientos autorizados (por defecto: cuatro direcciones) y su costo por movimiento.

## 

## 

## 4.4 Ampliación para Greedy y A\*

<table>
<colgroup>
<col style="width: 100%" />
</colgroup>
<thead>
<tr class="header">
<th><p>grafo = {</p>
<p>"S": [("A", 2), ("B", 4)],</p>
<p>"A": [("C", 2), ("D", 5)],</p>
<p>"B": [("D", 1), ("E", 5)],</p>
<p>"C": [("H", 8)],</p>
<p>"D": [("H", 4)],</p>
<p>"E": [("H", 2)],</p>
<p>"H": []</p>
<p>}</p>
<p>heuristica = {</p>
<p>"S": 7, "A": 6, "B": 4,</p>
<p>"C": 6, "D": 3, "E": 1, "H": 0</p>
<p>}</p></th>
</tr>
</thead>
<tbody>
</tbody>
</table>

Los valores h(n) estiman el costo restante al objetivo indicado. Si el destino cambia, la heurística debe actualizarse o validarse. En un laberinto de cuatro movimientos unitarios puede calcularse Manhattan; en grafos generales no se deben inventar heurísticas.

## 4.5 Datos para el algoritmo genético (opcional)

Para el experimento evolutivo se requiere representar una solución candidata, definir sus restricciones, operadores de variación y una función objetivo.

<table>
<colgroup>
<col style="width: 100%" />
</colgroup>
<thead>
<tr class="header">
<th>{<br />
"tipo": "optimizacion",<br />
"problema": "paisaje_discreto",<br />
"dominio": {"min": 0, "max": 10, "paso": 1},<br />
"valores_objetivo": [1, 3, 7, 9, 6, 4, 5, 8, 12, 10, 7]<br />
}</th>
</tr>
</thead>
<tbody>
</tbody>
</table>

**IMPORTANTE** El esquema de optimización es una plantilla propuesta para el algoritmo genético; no reemplaza la representación de grafo ponderado ya utilizada en Hill Climbing. Si el equipo pretende compararlos directamente, debe adaptar ambos a una misma función objetivo y explicitar cómo codifica las soluciones.

# 5. Módulo 2: Identificación y validación

- Detectar si el JSON contiene una matriz de laberinto, lista de adyacencia simple, lista ponderada o esquema estructurado de optimización.

- Rechazar JSON mal formado, listas de tamaño irregular, aristas inválidas, referencias a nodos inexistentes o tipos numéricos incorrectos.

- Examinar reciprocidad de las conexiones para detectar si son compatibles con un grafo no dirigido; cuando el formato no permita confirmar la intención (dirigido/no dirigido), solicitarla en el módulo 3.

- Distinguir árbol de grafo: validar conectividad y ausencia de ciclos en la interpretación no dirigida; en estructuras dirigidas, verificar raíz y relación padre–hijo cuando se declaren como árbol.

- Verificar que los costos sean no negativos para UCS y A\*; comprobar disponibilidad de heurísticas por nodo para Greedy/A\*.

- Informar claramente por qué una técnica no puede ejecutarse con esos datos, si no procede.

# 6. Módulo 3: Preguntas contextuales

**Tabla de ejemplos de preguntas**

| Condición detectada                         | Preguntas posibles (ejemplo)                                                                                                     |
|---------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------|
| Grafo/árbol o laberinto                     | ¿Qué buscas: camino de pocos pasos, camino de menor costo, exploración, o evaluar heurísticas? ¿Cuál es el inicio y el objetivo? |
| Costos presentes                            | ¿La prioridad es minimizar costo total o comparar estrategias de exploración?                                                    |
| Heurística ausente para Greedy/A\*          | ¿Dispones de h(n) respecto al destino? ¿Deseas cargarla? Si no, usar solo técnicas compatibles.                                  |
| Laberinto                                   | ¿Cuál es el inicio y el objetivo? ¿Tipo de Movimiento validos? ¿Costos unitarios?                                                |
| Hill Climbing                               | ¿Maximizar o minimizar? ¿Qué nodo inicial y objetivo? ¿Permitir laterales? ¿Límite de reinicios/iteraciones?                     |
| Optimización evolutiva (Algoritmo genético) | ¿Maximizar o minimizar? ¿Dominio, restricciones y función objetivo? Usar parámetros base de población/mutación.                  |

Las preguntas deben mostrarse de manera progresiva: no solicitar h(n) si no se evalúa búsqueda heurística ni maximización/minimización para una búsqueda común de rutas. El sistema debe distinguir entre datos detectados, objetivos del usuario y parámetros faltantes y de ahí sugerir las preguntas adecuadas.

# 7. Módulo 4: Sistema experto y diseño de experimentos

Construir una base de conocimientos explícita y reglas IF–THEN basadas en las características del problema y la meta del usuario. El motor debe diferenciar:

- compatibilidad técnica

- pertinencia de la recomendación

- utilidad de cada algoritmo elegido para contrastar una hipótesis. No basta con agrupar algoritmos por familia, debe tener un por que.

**Tabla de ejemplo de experimentos**

| Criterio del problema                                | Recomendación y contraste justificable                                             |
|------------------------------------------------------|------------------------------------------------------------------------------------|
| Mínimo número de aristas con costos unitarios        | BFS; contraste con DFS por orden y expansión.                                      |
| Costo mínimo con pesos no negativos y sin heurística | UCS; contraste con BFS/DFS para observar efecto de ignorar pesos.                  |
| Costo mínimo con heurística admisible                | A\*; contraste con UCS y Greedy para evaluar costo y expansión.                    |
| Explorar primero nodos con menor estimación h(n)     | Greedy; contraste con A\* por calidad de ruta y expansiones.                       |
| Optimización de valor local sobre transiciones       | Hill Climbing con laterales y reinicios; documentar alcance del resultado.         |
| Optimización con población de soluciones candidatas  | Genético; comparación con Hill Climbing solo si ambos optimizan el mismo problema. |

Cada Experimento debe señalar:

- pregunta experimental

- hipótesis comprobable formulada antes de ejecutar (que esperas del experiemento)

- algoritmos a ejecutar y alternativas

- métricas y condiciones comunes

- reglas activadas y justificación

- técnicas descartadas o datos adicionales requeridos.

**IMPORTANTE.** Una recomendación depende del objetivo y los datos; no es un ranking universal. La selección de A\* deberá explicitar los requisitos de la heurística y las condiciones de optimización. Ante datos insuficientes, se pedirá aclaración, se propondrá una alternativa válida o se justificará la no ejecución. Ejemplo:

<table>
<colgroup>
<col style="width: 100%" />
</colgroup>
<thead>
<tr class="header">
<th><p>SI objetivo = "costo_minimo" Y pesos_no_negativos Y heuristica_usable</p>
<p>ENTONCES recomendar A*; contrastar UCS y Greedy;</p>
<p>explicar diferencias entre g(n), h(n) y g(n)+h(n).</p></th>
</tr>
</thead>
<tbody>
</tbody>
</table>

**IMPORTANTE.** La recomendación es contextual, no un ranking universal. Si una regla selecciona A\* debe describir las condiciones bajo las que puede garantizar optimalidad. Las reglas que no se cumplen deben conducir a una alternativa o solicitud de datos adicionales.

# 8. Módulo 5: Interfaz gráfica, ejecución y trazabilidad

## 8.1 Interfaz gráfica obligatoria

La aplicación deberá contar con una interfaz gráfica que permita cargar archivos JSON, visualizar el resumen de validación, responder preguntas dinámicas, ejecutar experimentos, consultar las iteraciones y observar las representaciones gráficas de los resultados.

Se aceptarán herramientas como Gradio con Google Colab, Streamlit con VS Code u otra interfaz gráfica funcional (por ejemplo, Tkinter).

La aplicación deberá cumplir con los siguientes requisitos:

- Permitir reiniciar el proceso y cargar nuevos archivos sin modificar el código fuente.

- Mostrar los errores de entrada y validación sin finalizar abruptamente la sesión.

- Permitir seleccionar, configurar y ejecutar los algoritmos correspondientes a cada experimento.

- Presentar los resultados de manera individual para cada algoritmo ejecutado, incluyendo sus tablas de iteraciones, secuencias de búsqueda, soluciones y representaciones gráficas.

- Permitir consultar el desarrollo de las iteraciones y los resultados finales de cada ejecución.

**8.2 Tablas mínimas de trazabilidad por algoritmo**

Cada algoritmo deberá generar una tabla de iteraciones que permita reconstruir su proceso de ejecución, identificar las decisiones realizadas y observar la evolución de la búsqueda u optimización.

Las columnas mínimas requeridas serán las siguientes:

| Algoritmos                    | Columnas mínimas de traza                                                                                      |
|-------------------------------|----------------------------------------------------------------------------------------------------------------|
| BFS, DFS                      | Paso, nodo extraído, frontera (cola/pila), nodos expandidos o visitados, padre.                                |
| UCS                           | Paso, nodo extraído, frontera con prioridades, g(n), actualización de costos y padres.                         |
| Greedy Best-First Search      | Paso, nodo expandido, frontera priorizada, h(n), padre.                                                        |
| A\*                           | Paso, nodo expandido, frontera, g(n), h(n), f(n), actualización de padres.                                     |
| Hill Climbing                 | Paso, estado, vecinos evaluados, movimiento elegido, mejora/movimiento lateral/reinicio, mejor valor conocido. |
| Algoritmo genético (opcional) | Generación, mejor fitness, fitness promedio, tamaño de población, evaluaciones acumuladas.                     |

Las tablas deberán mostrar el orden real de ejecución y permitir ver las iteraciones de manera secuencial. Se podrán incorporar columnas adicionales cuando sean necesarias para explicar el comportamiento del algoritmo.

**8.3 Resultados individuales por algoritmo**

El sistema deberá presentar los resultados de forma independiente para cada algoritmo ejecutado dentro de un experimento.

Cada algoritmo deberá contar con una sección propia que incluya las siguientes evidencias:

1.  **Representación gráfica de la solución:** para algoritmos de búsqueda, mostrar el grafo o laberinto utilizado, identificando visualmente el nodo inicial, el nodo objetivo, el orden de búsqueda y la ruta solución resaltada. Cuando no se encuentre una ruta, deberá indicarse expresamente "Sin camino".

2.  **Tabla de iteraciones:** presentar el registro del proceso de ejecución conforme a las columnas establecidas en el apartado 8.2, permitiendo identificar las operaciones realizadas en cada paso.

3.  **Orden de búsqueda:** mostrar la secuencia ordenada de nodos expandidos o visitados, especificando cuál de estos criterios se está reportando. Para algoritmos de optimización, presentar la secuencia de estados o soluciones evaluadas, cuando corresponda.

4.  **Ruta objetivo o mejor solución:** mostrar la secuencia completa de nodos desde el inicio hasta el objetivo en problemas de búsqueda de caminos. Para problemas de optimización, presentar la mejor solución obtenida y su representación correspondiente.

5.  **Resumen de ejecución:** reportar los resultados individuales del algoritmo, incluyendo costo total, longitud del camino cuando corresponda, nodos expandidos o evaluaciones de la función objetivo, iteraciones o generaciones y tiempo de ejecución.

6.  **Condición de terminación:** registrar el motivo por el cual finalizó la ejecución, como objetivo alcanzado, ausencia de ruta, límite de iteraciones, meseta, convergencia o reinicios agotados, según corresponda.

Todas las evidencias deberán corresponder a la ejecución real del algoritmo y mantenerse identificadas individualmente, evitando mezclar tablas, secuencias o soluciones de diferentes métodos.

**8.4 Salida de los experimentos**

Al finalizar la ejecución de los algoritmos que integran un experimento, el sistema deberá organizar sus resultados individuales y habilitar una salida conjunta que permita consultar los algoritmos participantes y sus resultados.

Esta salida deberá proporcionar acceso a:

- Los resultados individuales de cada algoritmo.

- Las tablas de iteraciones y secuencias de búsqueda.

- Las representaciones gráficas y rutas o soluciones obtenidas.

- Los resultados numéricos registrados durante las ejecuciones.

La comparación de desempeño, la evaluación mediante métricas, las gráficas comparativas y las conclusiones del experimento se desarrollarán conforme a lo establecido en el Módulo 6.

# 9. Módulo 6: Comparación

Comparar el desempeño de los algoritmos implementados mediante métricas cuantitativas que permitan evaluar la calidad de las soluciones, la eficiencia computacional y el comportamiento de cada técnica bajo diferentes condiciones experimentales.

El sistema deberá realizar comparaciones exclusivamente entre ejecuciones que compartan objetivos, entradas y condiciones coherentes, garantizando que los resultados sean interpretables.

Se reconocerá que distintos algoritmos pueden presentar ventajas según el criterio de evaluación. Por ejemplo, uno puede obtener el menor costo, mientras que otro puede explorar menos nodos o requerir menos tiempo de ejecución. Por tanto, se admitirán empates o la ausencia de un ganador único.

Los tiempos de ejecución deberán interpretarse con cautela, especialmente en problemas pequeños, donde las diferencias pueden estar influenciadas por factores externos al algoritmo.

**9.2. Grupos de evaluación**

El módulo contemplará dos grupos de algoritmos, cada uno con métricas y criterios de comparación específicos.

**Tabla de grupos de evaluación**

| Grupo                   | Algoritmos                                    | Enfoque de evaluación                                                                        |
|-------------------------|-----------------------------------------------|----------------------------------------------------------------------------------------------|
| **Búsqueda de caminos** | BFS, DFS, UCS, Greedy Best-First Search y A\* | Calidad de la ruta, costo total, nodos expandidos y eficiencia.                              |
| **Optimización**        | Hill Climbing y algoritmo genético (opcional) | Calidad de la solución, valor de la función objetivo, convergencia y esfuerzo computacional. |

Nota: Estos grupos representan categorías de evaluación y no restringen la cantidad de experimentos que los equipos podrándesarrollar.

**9.3. Métricas para búsqueda de caminos**

Las siguientes métricas serán aplicables a Hill Climbing, BFS, DFS, UCS, Greedy Best-First Search y A\*.

<table>
<colgroup>
<col style="width: 26%" />
<col style="width: 54%" />
<col style="width: 19%" />
</colgroup>
<thead>
<tr class="header">
<th><blockquote>
<p>Métrica</p>
</blockquote></th>
<th><blockquote>
<p>Descripción</p>
</blockquote></th>
<th><blockquote>
<p>Carácter</p>
</blockquote></th>
</tr>
<tr class="odd">
<th><blockquote>
<p>Tiempo de ejecución (ms)</p>
</blockquote></th>
<th><blockquote>
<p>Tiempo requerido para completar la búsqueda.</p>
</blockquote></th>
<th><blockquote>
<p>Obligatoria</p>
</blockquote></th>
</tr>
<tr class="header">
<th><blockquote>
<p>Nodos expandidos</p>
</blockquote></th>
<th><blockquote>
<p>Cantidad de nodos procesados y expandidos durante la búsqueda.</p>
</blockquote></th>
<th><blockquote>
<p>Obligatoria</p>
</blockquote></th>
</tr>
<tr class="odd">
<th><blockquote>
<p>Longitud del camino</p>
</blockquote></th>
<th><blockquote>
<p>Número de pasos o aristas que conforman la ruta encontrada.</p>
</blockquote></th>
<th><blockquote>
<p>Obligatoria</p>
</blockquote></th>
</tr>
<tr class="header">
<th><blockquote>
<p>Costo total del camino</p>
</blockquote></th>
<th><blockquote>
<p>Suma de los costos asociados a las aristas de la ruta obtenida.</p>
</blockquote></th>
<th><blockquote>
<p>Obligatoria</p>
</blockquote></th>
</tr>
<tr class="odd">
<th><blockquote>
<p>Uso de memoria</p>
</blockquote></th>
<th><blockquote>
<p>Memoria máxima utilizada durante la ejecución.</p>
</blockquote></th>
<th><blockquote>
<p>Complementaria</p>
</blockquote></th>
</tr>
<tr class="header">
<th><blockquote>
<p>Éxito de búsqueda</p>
</blockquote></th>
<th><blockquote>
<p>Indica si el algoritmo encontró una solución válida.</p>
</blockquote></th>
<th><blockquote>
<p>Obligatoria</p>
</blockquote></th>
</tr>
</thead>
<tbody>
</tbody>
</table>

**Criterios de interpretación**

La comparación deberá distinguir entre:

- **Distancia mínima:** ruta con el menor número de pasos o aristas.

- **Costo mínimo:** ruta cuya suma de costos es la menor entre las alternativas consideradas.

- **Costo óptimo:** menor costo posible, cuando exista evidencia suficiente para demostrarlo.

- **Uso de heurísticas:** influencia de la información heurística en la exploración y selección de caminos.

- **Eficiencia de búsqueda:** relación entre el esfuerzo computacional y la calidad de la solución obtenida.

El sistema no deberá asumir que una ruta con menos pasos representa necesariamente la de menor costo.

Asimismo, deberá diferenciar entre encontrar una solución válida y demostrar que dicha solución es óptima.

**9.4. Condiciones para la comparación**

Para garantizar la validez de los resultados, el sistema deberá verificar que las ejecuciones comparadas cumplan con

condiciones coherentes.

Como mínimo, se considerarán los siguientes criterios:

- **Objetivo común:** los algoritmos deberán resolver el mismo problema o perseguir un criterio de evaluación comparable.

- **Entradas equivalentes:** deberán utilizar las mismas instancias de prueba cuando corresponda.

- **Configuración documentada:** se registrarán los parámetros relevantes de cada algoritmo.

- **Métricas consistentes:** los resultados deberán evaluarse con definiciones y unidades equivalentes.

- **Reproducibilidad:** se conservarán las configuraciones y semillas aleatorias utilizadas, cuando corresponda.

El sistema deberá evitar comparaciones directas entre resultados que no compartan condiciones compatibles y señalar

las limitaciones cuando existan diferencias relevantes.

**9.5. Presentación de resultados**

El módulo deberá mostrar los resultados de cada algoritmo mediante tablas y representaciones gráficas.

**Para búsqueda de caminos:**

- Ruta o solución encontrada.

- Número de pasos.

- Costo total.

- Nodos expandidos.

- Tiempo de ejecución.

- Representación gráfica del camino y, cuando corresponda, de las expansiones realizadas.

**Para optimización:**

- Mejor solución encontrada.

- Valor de la función objetivo (fitness).

- Número de iteraciones o generaciones.

- Evaluaciones de la función objetivo.

- Número de reinicios, cuando corresponda.

- Tiempo de ejecución.

- Gráfica de convergencia.

Las visualizaciones deberán facilitar la identificación de diferencias de desempeño y permitir interpretar los resultados de

acuerdo con los objetivos de cada experimento.

**9.6. Conclusión automática**

El sistema deberá generar una conclusión automática fundamentada en los resultados obtenidos, siguiendo la siguiente

estructura:

**Criterio prioritario → Resultados medidos → Algoritmo favorecido → Justificación → Limitaciones del hallazgo.**

La conclusión deberá:

- Identificar el criterio principal de comparación.

- Presentar las métricas que respaldan el resultado.

- Señalar el algoritmo favorecido según el criterio seleccionado.

- Explicar las razones de su desempeño.

- Reconocer empates, resultados no concluyentes o ausencia de un ganador único.

- Indicar las limitaciones derivadas de las condiciones experimentales.

Las conclusiones deberán sustentarse exclusivamente en la evidencia obtenida durante las ejecuciones, evitando

generalizaciones que no puedan demostrarse con los resultados disponibles.

**9.7. Salida esperada**

El módulo deberá generar un reporte comparativo que integre:

- Tablas de resultados por algoritmo.

- Gráficas de desempeño y convergencia, según corresponda.

- Métricas de evaluación utilizadas.

- Identificación de ventajas y limitaciones.

- Conclusiones automáticas justificadas.

- Registro de las condiciones experimentales.

El reporte deberá permitir comprender no solamente qué algoritmo presentó mejores resultados, sino también bajo qué

condiciones y según qué criterio de evaluación se obtuvo dicho desempeño.

# 10. Casos de prueba y criterios de aceptación

**Tabla de ejemplos con que deben evaluar el sistema**

| Prueba                                   | Resultado esperado                                                                    |
|------------------------------------------|---------------------------------------------------------------------------------------|
| Grafo sin costos, no dirigido y dirigido | Detecta lista simple; permite BFS/DFS y UCS con costos unitarios declarados.          |
| Grafo ponderado, no dirigido y dirigido  | Ejecuta búsqueda con costos válidos; distingue costo acumulado de longitud de camino. |
| Grafo dirigido con ciclo                 | Respeta direcciones y evita ciclos infinitos.                                         |
| Laberinto con salida y otro sin salida   | Representa celdas y caminos; reporta correctamente cuando no hay solución.            |
| Grafo con heurística para un destino     | Greedy/A\* ejecutan con h(n) compatible con objetivo declarado.                       |
| arbol dirigido y no dirigido             | Muestra maximizar/minimizar, laterales, reinicios y criterio de detención.            |
| Archivo defectuoso                       | No falla silenciosamente; explica qué dato debe corregirse.                           |

# 11. Entregables y forma de entrega

Publicar UNA entrega por equipo en Classroom; no fragmentar en siete tareas separadas.

Debe incluir:

1.  Código fuente completo: .py y/o .ipynb, módulos propios, requirements.txt y un README con pasos de ejecución (Colab o VS Code).

2.  Carpeta ejemplos_json/ con los archivos necesarios para cubrir TODOS los casos de prueba obligatorios de la sección 10; un mismo archivo puede servir para varias pruebas. Incluir también al menos un JSON inválido y señalar el propósito de cada caso, un ejemplo mínimo de los de la tabla anterior.

3.  Reporte técnico en Word (.docx) y PDF o Latex, elaborado según la «Guía y Rúbrica del Reporte Técnico». La extensión oficial es de 15 a 20 páginas de contenido, sin contar portada, índice, referencias ni anexos. Su contenido y calificación se rigen por ese documento y el funcionamiento del software.

4.  Reporte técnico en PDF o Word, de 6–10 páginas sin anexos: portada; objetivo; arquitectura de seis módulos; formatos JSON; reglas IF–THEN; diseño y justificación de experimentos; métricas y protocolo; evidencias gráficas; análisis de resultados; limitaciones; conclusiones; referencias y uso declarado de apoyos de IA.

5.  Estructura sugerida del ZIP: Proyecto_EquipoXX/ → app.py o notebook.ipynb, requirements.txt, README.md, Reporte.docx, Reporte.pdf, evidencias/.

12\. Rúbrica de evaluación del SOFTWARE (100 puntos)

# La presente rúbrica califica únicamente el SOFTWARE, sus pruebas y la demostración. El REPORTE TÉCNICO tiene una rúbrica independiente de 100 puntos en la guía correspondiente. La ponderación de ambos productos en la calificación del proyecto se sumara a la presentación del proyecto; no se suman automáticamente como una calificación de 200 puntos.

| Criterio                                          | Puntos | Indicador de logro                                                                                                         |
|---------------------------------------------------|--------|----------------------------------------------------------------------------------------------------------------------------|
| Módulos 1 y 2: carga, identificación y validación | 5      | Reconoce y valida los formatos previstos; distingue datos ambiguos y comunica errores específicos.                         |
| Módulo 3: preguntas dinámicas                     | 10     | Consulta solo parámetros pertinentes según datos detectados y objetivo declarado.                                          |
| Módulo 4: IA simbólica y diseño de experimentos   | 25     | Reglas explícitas y justificadas; muestra reglas activadas, recomendación, descartes, hipótesis y contrastes con criterio. |
| Módulo 5: algoritmos y trazas                     | 25     | Implementaciones correctas; tablas de iteraciones y resultados verificables para cada algoritmo ejecutado.                 |
| Interfaz gráfica y visualización                  | 10     | GUI funcional, navegación clara, carga sin editar código, figuras de ruta o evolución.                                     |
| Módulo 6: métricas y conclusiones                 | 10     | Métricas definidas, comparación reproducible, conclusión contextual y reconocimiento de empates y límites.                 |
| Pruebas y reproducibilidad del software           | 5      | Cumple los casos de aceptación con JSON, instrucciones y ejecución verificables.                                           |
| Demostración y dominio individual                 | 10     | Ejecuta un caso nuevo y explica decisiones del motor, algoritmo y resultados.                                              |
| TOTAL                                             | 100    | El reporte técnico se evalúa de forma independiente.                                                                       |

Referencia para calificar: cumplimiento completo = puntuación máxima del criterio; parcial = proporcional al funcionamiento/evidencia; insuficiente = se omite o no puede comprobarse. La asignación de puntos de este proyecto NO debe confundirse con el modelo administrativo Saber / Saber hacer / Ser y convivir.

# 13. Plan de construcción progresiva

| Semana | Trabajo integrado                                                                   |
|--------|-------------------------------------------------------------------------------------|
| 4      | Definir casos, normalizar JSON y formalizar el problema.                            |
| 5      | Integrar Hill Climbing de clase (laterales y reinicios) y traza de movimientos.     |
| 6      | Adaptar BFS y DFS; ejecutar UCS con apoyo de práctica; tabla de frontera y costos.  |
| 7–8    | Añadir Greedy y A\*, heurísticas y comparaciones basadas en hipótesis.              |
| 9      | Integrar el algoritmo genético, reglas finales, comparador, reporte y demostración. |

# 14. Lista de verificación previa a la entrega

- [ ] La interfaz gráfica permite subir JSON sin editar el código.

- [ ] Se distinguen archivos válidos, ambiguos e inválidos con mensajes claros.

- [ ] Las preguntas cambian según el formato y objetivo del problema.

- [ ] El sistema muestra regla activada y justificación de cada experimento.

- [ ] Todos los algoritmos implementados registran su traza y estado final.

- [ ] Hay una imagen por ruta obtenida.

- [ ] La comparación explica el criterio utilizado y reconoce límites/empates.

- [ ] El código, archivos de ejemplo y reporte tienen instrucciones reproducibles.
