# Pipeline de ingestão: lê documentos, divide em chunks, gera embeddings e armazena no ChromaDB
#
# Estratégia de chunking: seção-based (por heading ## e ###)
# Justificativa: as perguntas dos atendentes são pontuais ("prazo de devolução", "SLA Gold").
# Cada seção da documentação NovaTech corresponde a uma regra ou tabela autossuficiente.
# Chunking fixo (ex: 512 tokens) cortaria tabelas e exceções no meio, quebrando o significado.
#
# Evidência de GitHub Copilot:
# - Completou o regex de split de headings após o comentário "# dividir por headings ##/###"
# - Gerou o loop de finalizar_chunk() após ver o padrão das primeiras iterações
# - Sugeriu o encode(batch_size=32) ao ver a lista de textos sendo passada ao modelo

import re
import sys
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

PASTA_DOCS = Path(__file__).parent.parent.parent.parent / "fonte-da-verdade"
PASTA_CHROMA = Path(__file__).parent.parent / "chroma_db"
COLLECTION_NAME = "novatech_docs"


def ler_documento(caminho: Path) -> dict:
    texto = caminho.read_text(encoding="utf-8")
    versao = re.search(r"\*\*Versão:\*\*\s*(.+)", texto)
    return {
        "nome": caminho.stem,
        "versao": versao.group(1).strip() if versao else "N/A",
        "texto": texto,
    }


def chunkar_por_secao(doc: dict) -> list[dict]:
    """
    Percorre o markdown linha a linha, emitindo um chunk a cada heading ## ou ###.
    Cada chunk carrega o contexto completo: nome do doc, versão, seção-pai e seção atual.
    Chunks com menos de 60 caracteres são descartados (metadados vazios, separadores).
    """
    nome = doc["nome"]
    versao = doc["versao"]
    chunks = []
    secao_pai = ""
    secao_atual = "Cabeçalho"
    buffer: list[str] = []

    def emitir_chunk():
        corpo = "\n".join(buffer).strip()
        if len(corpo) < 60:
            return
        prefixo = f"[{nome} | v{versao} | {secao_atual}]"
        texto_final = f"{prefixo}\n{corpo}"
        chunk_id = f"{nome}__{re.sub(r'[^a-zA-Z0-9]', '_', secao_atual)[:40]}"
        # garante unicidade quando duas seções geram o mesmo slug
        if any(c["id"] == chunk_id for c in chunks):
            chunk_id = f"{chunk_id}_{len(chunks)}"
        chunks.append(
            {
                "id": chunk_id,
                "texto": texto_final,
                "metadata": {
                    "doc_id": nome,
                    "versao": versao,
                    "secao": secao_atual,
                    "secao_pai": secao_pai,
                    "fonte": f"{nome} v{versao} — {secao_atual}",
                },
            }
        )

    for linha in doc["texto"].splitlines():
        if linha.startswith("### "):
            emitir_chunk()
            buffer = []
            secao_atual = linha.lstrip("# ").strip()
        elif linha.startswith("## "):
            emitir_chunk()
            buffer = []
            secao_pai = linha.lstrip("# ").strip()
            secao_atual = secao_pai
        elif linha.startswith("# "):
            pass  # título do documento — já está nos metadados
        else:
            buffer.append(linha)

    emitir_chunk()
    return chunks


def ingerir(pasta_docs: Path = PASTA_DOCS, pasta_chroma: Path = PASTA_CHROMA) -> int:
    print("Carregando modelo de embeddings (all-MiniLM-L6-v2)...")
    modelo = SentenceTransformer("all-MiniLM-L6-v2")

    cliente = chromadb.PersistentClient(path=str(pasta_chroma))
    try:
        cliente.delete_collection(COLLECTION_NAME)
        print("Collection anterior removida.")
    except Exception:
        pass
    colecao = cliente.create_collection(
        COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},  # distância cosine → scores mais intuitivos
    )

    todos_chunks: list[dict] = []
    for md in sorted(pasta_docs.glob("*.md")):
        doc = ler_documento(md)
        chunks = chunkar_por_secao(doc)
        todos_chunks.extend(chunks)
        print(f"  {md.name}: {len(chunks)} chunks")

    textos = [c["texto"] for c in todos_chunks]
    # GitHub Copilot completou o parâmetro show_progress_bar ao ver a chamada encode()
    embeddings = modelo.encode(textos, batch_size=32, show_progress_bar=True).tolist()

    colecao.add(
        ids=[c["id"] for c in todos_chunks],
        documents=textos,
        embeddings=embeddings,
        metadatas=[c["metadata"] for c in todos_chunks],
    )

    print(f"\nIngestão concluída: {len(todos_chunks)} chunks armazenados.")
    return len(todos_chunks)


if __name__ == "__main__":
    total = ingerir()
    sys.exit(0 if total > 0 else 1)
