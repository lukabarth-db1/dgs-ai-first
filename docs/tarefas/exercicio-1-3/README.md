# Exercício 1.3 — Pipeline de RAG com Ferramentas Open-Source

**Ferramentas:** Claude (chat) + GitHub Copilot

**Stack:**
- Python
- ChromaDB (vector store local)
- sentence-transformers (`all-MiniLM-L6-v2`)
- LangChain (orquestração)

**Documentos para ingestão:** [fonte-da-verdade/](../../fonte-da-verdade/)

**Estrutura do código:**
- [src/ingestao.py](src/ingestao.py) — lê documentos, divide em chunks, gera embeddings, armazena no ChromaDB
- [src/busca.py](src/busca.py) — recebe pergunta, busca N chunks mais similares
- [src/montagem_prompt.py](src/montagem_prompt.py) — monta prompt completo para enviar ao LLM
- [chroma_db/](chroma_db/) — vector store persistido localmente
- [requirements.txt](requirements.txt) — dependências

**Entregáveis:**
- [resultados-testes.md](../../entregaveis/exercicio-1-3/resultados-testes.md)
- [propostas-correcao.md](../../entregaveis/exercicio-1-3/propostas-correcao.md)
