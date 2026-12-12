"""¿Búsqueda o grafo? Una regla base para elegir la fuente (reto de la Clase 8)."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # Para importar los paquetes del repo al correr como script.

from knowledge.embeddings import make_embedder  # noqa: E402
from knowledge.graph import GRAPH_PATH  # noqa: E402
from knowledge.store import COLLECTION, STORE_PATH, EmbeddingMismatch, open_store  # noqa: E402
from scripts.eval_multihop import evaluate, recall  # noqa: E402
from scripts.eval_retrieval import load_golden, load_graph, make_retriever  # noqa: E402

DEFAULT_GOLDEN = ROOT / "data" / "golden" / "router_v1.jsonl"
_TICKET = re.compile(r"\bT-\d{4}\b")  # T- y 4 dígitos
_OTRO_DOC = re.compile(r"\b(proveedor|contrato)\b", re.IGNORECASE)  # las palabras de la pista


def elegir_fuente(pregunta: str) -> str:
    """'grafo' si la pregunta nombra un ticket y pide algo de su proveedor; si no, 'busqueda'."""
    if _TICKET.search(pregunta) and _OTRO_DOC.search(pregunta):
        return "grafo"
    return "busqueda"


K = 5
MODO = {"busqueda": "hibrida", "grafo": "grafo"}  # fuente → modo del retriever


def esperadas(q: dict) -> list[str]:
    """Las fuentes esperadas como lista, venga del golden de rag_v3 o del de multihop."""
    return q.get("fuentes_esperadas") or [q["fuente_esperada"]]


def politicas(golden: list[dict]) -> dict[str, dict[str, str]]:
    """política → {id: fuente que elige para esa pregunta}."""
    return {
        "regla": {q["id"]: elegir_fuente(q["pregunta"]) for q in golden},
        "siempre hibrida": {q["id"]: "busqueda" for q in golden},
        "siempre grafo": {q["id"]: "grafo" for q in golden},
    }


def recall_de(elegidas: dict[str, str], recuperadas: dict, golden: list[dict]) -> float:
    """recall@k promedio si cada pregunta usa la fuente que eligió la política.

    recuperadas: {"busqueda": {id: [fuentes]}, "grafo": {id: [fuentes]}}
    """
    valores = [recall(recuperadas[elegidas[q["id"]]][q["id"]], esperadas(q)) for q in golden]
    return sum(valores) / len(golden)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="¿Búsqueda o grafo? Evalúa la regla base.")
    parser.add_argument("--k", type=int, default=K)
    parser.add_argument("--golden", type=Path, default=DEFAULT_GOLDEN)
    parser.add_argument("--embedder", choices=("gemini", "fake"), default="gemini")
    parser.add_argument("--store", default=STORE_PATH)
    parser.add_argument("--grafo", type=Path, default=GRAPH_PATH)
    parser.add_argument("--collection", default=COLLECTION, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    try:
        store = open_store(make_embedder(args.embedder), path=args.store, name=args.collection)
        grafo = load_graph(["grafo"], args.grafo)
    except (EmbeddingMismatch, ValueError, LookupError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    golden = load_golden(args.golden)
    recuperadas = {
        fuente: evaluate(make_retriever(store, modo, None, grafo), golden, args.k)
        for fuente, modo in MODO.items()
    }

    aciertos = sum(elegir_fuente(q["pregunta"]) == q["fuente_preferida"] for q in golden)
    print(f"La regla acierta la fuente en {aciertos}/{len(golden)} preguntas\n")
    print(f"| política | recall@{args.k} |")
    print("|---|---|")
    for nombre, elegidas in politicas(golden).items():
        print(f"| {nombre} | {recall_de(elegidas, recuperadas, golden):.2f} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
