# Busca semântica: recebe pergunta, gera embedding e retorna N chunks mais similares do ChromaDB
#
# Evidência de GitHub Copilot:
# - Sugeriu o dataclass ResultadoBusca ao ver que eu queria retornar id+texto+metadata+score
# - Completou o property score_similaridade com a fórmula 1 - distância cosine
# - Gerou o bloco de formatação __str__ após ver os campos do dataclass

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

PASTA_CHROMA = Path(__file__).parent.parent / "chroma_db"
COLLECTION_NAME = "novatech_docs"

# Singleton simples: carrega modelo uma vez por processo
_modelo: SentenceTransformer | None = None


def _get_modelo() -> SentenceTransformer:
    global _modelo
    if _modelo is None:
        _modelo = SentenceTransformer("all-MiniLM-L6-v2")
    return _modelo


@dataclass
class ResultadoBusca:
    chunk_id: str
    texto: str
    metadata: dict
    distancia: float

    @property
    def score(self) -> float:
        """Similaridade cosine: 1.0 = idêntico, 0.0 = sem relação."""
        return round(1.0 - self.distancia, 4)

    def __str__(self) -> str:
        fonte = self.metadata.get("fonte", self.chunk_id)
        return f"[{self.score:.4f}] {fonte}"


def buscar(
    pergunta: str,
    n_resultados: int = 5,
    pasta_chroma: Path = PASTA_CHROMA,
) -> list[ResultadoBusca]:
    """
    Gera embedding da pergunta e retorna os N chunks mais similares do ChromaDB.
    Resultados ordenados do mais para o menos relevante (score decrescente).
    """
    modelo = _get_modelo()
    cliente = chromadb.PersistentClient(path=str(pasta_chroma))
    colecao = cliente.get_collection(COLLECTION_NAME)

    embedding = modelo.encode(pergunta).tolist()

    raw = colecao.query(
        query_embeddings=[embedding],
        n_results=n_resultados,
        include=["documents", "metadatas", "distances"],
    )

    resultados = [
        ResultadoBusca(
            chunk_id=raw["ids"][0][i],
            texto=raw["documents"][0][i],
            metadata=raw["metadatas"][0][i],
            distancia=raw["distances"][0][i],
        )
        for i in range(len(raw["ids"][0]))
    ]
    # ChromaDB retorna por distância crescente (já ordenado); invertemos para score decrescente
    return sorted(resultados, key=lambda r: r.score, reverse=True)


if __name__ == "__main__":
    import sys

    pergunta = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Posso devolver carga perigosa?"
    print(f"Pergunta: {pergunta}\n")
    for i, r in enumerate(buscar(pergunta), 1):
        print(f"  #{i} {r}")
        print(f"       {r.texto[:120].strip()}...")
        print()
