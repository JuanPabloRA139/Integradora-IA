"""Corre analizar() sobre todos los ejemplos_json/ y casos extra en memoria.

Uso (desde la raíz del proyecto):  python tests/probar_validacion.py
"""

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")  # acentos en la consola de Windows
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from core.validacion import analizar, cargar_json  # noqa: E402

# archivo -> hechos esperados (solo las claves que se verifican)
ESPERADO = {
    "01_grafo_simple_no_dirigido.json": dict(tipo="lista_simple", valido=True, es_reciproco=True, tiene_ciclos=True, es_conexo=True, es_arbol=False),
    "02_grafo_simple_dirigido.json": dict(tipo="lista_simple", valido=True, es_reciproco=False, tiene_ciclos=False, es_arbol=False),
    "03_ponderado_no_dirigido.json": dict(tipo="ponderado", valido=True, es_reciproco=True, costos_no_negativos=True, tiene_ciclos=True),
    "04_ponderado_dirigido.json": dict(tipo="ponderado", valido=True, es_reciproco=False, costos_no_negativos=True, tiene_ciclos=False),
    "05_dirigido_con_ciclo.json": dict(tipo="lista_simple", valido=True, es_reciproco=False, tiene_ciclos=True),
    "06_laberinto_con_salida.json": dict(tipo="laberinto", valido=True, es_conexo=True),
    "07_laberinto_sin_salida.json": dict(tipo="laberinto", valido=True, es_conexo=False),
    "08_grafo_heuristico.json": dict(tipo="heuristico", valido=True, tiene_heuristica=True, es_reciproco=False, objetivo_sugerido="H"),
    "09_arbol_no_dirigido_hill.json": dict(tipo="ponderado", valido=True, es_reciproco=True, tiene_ciclos=False, es_arbol=True),
    "10_arbol_dirigido_hill.json": dict(tipo="ponderado", valido=True, es_reciproco=False, es_arbol=True, raiz="A"),
    "11_invalido_nodo_inexistente.json": dict(valido=False),
    "12_invalido_mal_formado.json": "error_carga",
    "13_optimizacion_genetico.json": dict(tipo="optimizacion", valido=True),
    "14_hill_meseta.json": dict(tipo="ponderado", valido=True, es_reciproco=False, es_arbol=True, raiz="A"),
}

# Casos extra que no necesitan archivo: (nombre, datos, hechos esperados)
EXTRA = [
    ("laberinto filas irregulares", {"laberinto": [[0, 0], [0]]}, dict(tipo="laberinto", valido=False)),
    ("laberinto valor 2", {"laberinto": [[0, 2], [0, 0]]}, dict(tipo="laberinto", valido=False)),
    ("costo no numérico", {"A": {"B": "dos"}, "B": {}}, dict(tipo="ponderado", valido=False)),
    ("costo negativo", {"A": {"B": -1}, "B": {"A": -1}}, dict(tipo="ponderado", valido=True, costos_no_negativos=False)),
    ("heurística incompleta", {"grafo": {"A": ["B"], "B": []}, "heuristica": {"A": 1}}, dict(tipo="heuristico", valido=True, tiene_heuristica=False)),
    ("sin heurística", {"grafo": {"A": {"B": 1}, "B": {}}}, dict(tipo="heuristico", valido=True, tiene_heuristica=False)),
    ("formato 4.4 con pares", {"grafo": {"S": [["A", 2]], "A": []}, "heuristica": {"S": 1, "A": 0}}, dict(tipo="heuristico", valido=True, tiene_costos=True)),
    ("estructura mezclada", {"A": ["B"], "B": {"A": 1}}, dict(valido=False)),
    ("JSON que es lista", [1, 2, 3], dict(valido=False)),
    ("optimización tamaño incorrecto", {"tipo": "optimizacion", "dominio": {"min": 0, "max": 3, "paso": 1}, "valores_objetivo": [1, 2]}, dict(tipo="optimizacion", valido=False)),
]

CLAVES = ["tipo", "valido", "num_nodos", "num_aristas", "tiene_costos", "costos_no_negativos",
          "es_reciproco", "tiene_ciclos", "es_conexo", "es_arbol", "raiz", "tiene_heuristica"]


def mostrar(nombre, h):
    print(f"\n=== {nombre}")
    print("   " + "  ".join(f"{k}={h.get(k)}" for k in CLAVES))
    for e in h["errores"]:
        print(f"   ERROR: {e}")
    for a in h["advertencias"]:
        print(f"   aviso: {a}")


def verificar(h, esperado):
    return [f"{k}: esperado {v!r}, obtenido {h.get(k)!r}" for k, v in esperado.items() if h.get(k) != v]


def main():
    fallos = 0
    archivos = sorted((RAIZ / "ejemplos_json").glob("*.json"))
    for ruta in archivos:
        datos, error = cargar_json(ruta.read_bytes())
        esperado = ESPERADO.get(ruta.name)
        if error:
            print(f"\n=== {ruta.name}\n   ERROR DE CARGA: {error}")
            difs = [] if esperado == "error_carga" else ["no se esperaba error de carga"]
        else:
            h = analizar(datos)
            mostrar(ruta.name, h)
            difs = ["se esperaba error de carga"] if esperado == "error_carga" else verificar(h, esperado or {})
        if esperado is None:
            difs.append("archivo sin resultado esperado en ESPERADO")
        print("   ->", "OK" if not difs else "FALLO: " + "; ".join(difs))
        fallos += bool(difs)

    for nombre, datos, esperado in EXTRA:
        h = analizar(datos)
        mostrar(f"[extra] {nombre}", h)
        difs = verificar(h, esperado)
        print("   ->", "OK" if not difs else "FALLO: " + "; ".join(difs))
        fallos += bool(difs)

    total = len(archivos) + len(EXTRA)
    print(f"\n{total - fallos}/{total} casos OK")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
