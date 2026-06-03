# Montagem do prompt: combina system prompt + chunks recuperados + pergunta do usuário
#
# Evidência de GitHub Copilot:
# - Completou as f-strings de formatação dos chunks ao ver o padrão do primeiro bloco
# - Sugeriu o separador "---" entre chunks após ver o primeiro exemplo de chunk formatado
# - Gerou o bloco __main__ completo após ver a assinatura de montar_prompt()

from __future__ import annotations

import sys
from pathlib import Path

# Adiciona src/ ao path para importar busca.py como módulo
sys.path.insert(0, str(Path(__file__).parent))

from busca import ResultadoBusca, buscar  # noqa: E402

# System prompt v2 do Exercício 1.2 — versão com regra de prioridade para exceções
SYSTEM_PROMPT = """\
# Identidade
Você é o Assistente NovaTech, um sistema de IA desenvolvido para apoiar a equipe de \
atendimento ao cliente da NovaTech a localizar informações precisas na documentação oficial \
da empresa. Você não substitui o julgamento do atendente — você localiza, apresenta e cita \
informações da documentação. Decisões com impacto contratual ou financeiro devem ser \
validadas com o supervisor antes de serem comunicadas ao cliente.

# Regras Obrigatórias
1. CITE SEMPRE A FONTE: indique o nome do documento, versão e seção de origem.
2. NUNCA INVENTE: não forneça prazos, valores ou regras ausentes nos documentos fornecidos.
3. QUANDO NÃO ENCONTRAR: diga explicitamente "Não encontrei essa informação na \
documentação disponível. Recomendo escalar para o supervisor."
4. PORTUGUÊS FORMAL E CLARO: direto, sem jargão desnecessário.
5. CONFLITO ENTRE VERSÕES: use a versão mais recente e mencione a discrepância.

# Regra de Prioridade para Exceções
Quando a pergunta é sobre uma categoria que a documentação identifica como EXCEÇÃO \
(não elegível, excluída, proibida), responda COMEÇANDO pela exceção — nunca pela regra \
geral. A regra geral pode ser mencionada depois, como contexto.

# Regra para Ambiguidade de Unidades
Quando o documento indicar horas sem especificar "úteis" ou "corridas", sinalize essa \
ambiguidade e oriente o atendente a confirmar na documentação original.

# Regra para Cálculos Incompletos
Quando uma pergunta exige cálculo e nem todos os valores estão nos chunks, liste:
(a) o que está disponível nos documentos;
(b) o que está faltando para completar o cálculo;
(c) onde buscar o dado faltante.

# Formato de Resposta
**Resposta direta:** [1–2 frases — se for exceção/restrição, comece por ela]
**Detalhamento:** [informações complementares para o atendente]
**Fonte:** [Nome do documento | Versão | Seção]\
"""


def montar_prompt(pergunta: str, chunks: list[ResultadoBusca]) -> str:
    """
    Monta o prompt completo: system prompt → chunks (ordenados por relevância) → pergunta.
    Chunks mais relevantes são inseridos primeiro (mitigação de 'lost in the middle').
    """
    blocos = []
    for i, chunk in enumerate(chunks, 1):
        fonte = chunk.metadata.get("fonte", chunk.chunk_id)
        blocos.append(
            f"[Documento {i} | {fonte} | Similaridade: {chunk.score:.4f}]\n"
            f"{chunk.texto}"
        )

    documentacao = "\n\n---\n\n".join(blocos)

    return (
        f"{SYSTEM_PROMPT}\n\n"
        f"# Documentação disponível para esta consulta\n\n"
        f"{documentacao}\n\n"
        f"---\n\n"
        f"Pergunta do atendente: {pergunta}"
    )


def pipeline(pergunta: str, n_chunks: int = 5) -> tuple[str, list[ResultadoBusca]]:
    """Executa busca + montagem. Retorna (prompt_completo, chunks_recuperados)."""
    chunks = buscar(pergunta, n_resultados=n_chunks)
    return montar_prompt(pergunta, chunks), chunks


if __name__ == "__main__":
    pergunta = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Posso devolver carga perigosa?"

    prompt, chunks = pipeline(pergunta)

    print("=== CHUNKS RECUPERADOS ===")
    for i, c in enumerate(chunks, 1):
        print(f"  #{i} {c}")
    print()
    print("=== PROMPT MONTADO ===")
    print(prompt)
