# Problemas Identificados e Propostas de Correção

**Exercício:** 1.3 — Pipeline de RAG com ferramentas open-source  
**Data:** 2026-06-03  
**Base:** resultados reais dos 5 testes documentados em resultados-testes.md

---

## Problema 1 — FAQ supera documentos normativos no retrieval

### Descrição

Nos testes 1, 2, 3 e 4, chunks do `FAQ-atendimento` consistentemente rankearam acima de documentos formais (POL-001, SLA-2024). No teste 1, o FAQ-22 ("seguro de carga") ficou em #1 com score 0.6099 para a query "Posso devolver carga perigosa?" — completamente fora do tópico. O documento formal POL-001, Seção 3.2 (com a resposta correta "NÃO são elegíveis") ficou em #8.

### Por que acontece

O modelo `all-MiniLM-L6-v2` calcula similaridade semântica baseada em conteúdo textual, sem hierarquia de confiabilidade entre fontes. O FAQ tem headings no formato pergunta-resposta ("Cliente perguntou se pode devolver... O que respondo?") — esse formato conversacional tem alta similaridade semântica com queries de usuário (também em formato conversacional). Documentos formais com linguagem normativa ("As seguintes categorias de carga NÃO são elegíveis...") têm menor match semântico com a forma como os atendentes fazem perguntas.

O FAQ também é explicitamente marcado como informal e não validado — usá-lo como fonte primária para perguntas de política é um risco operacional.

### Evidência dos testes

| Query | Posição FAQ-22 (seguro) | Posição POL-001-B (exceções) |
|-------|------------------------|------------------------------|
| "Posso devolver carga perigosa?" | #1 (0.6099) | #8 (0.4656) |
| "Qual o prazo de devolução?" | #6 (0.4795) | não aparece em top 15 |

### Proposta de correção

**Correção A (imediata): Boosting por tipo de documento via metadados**

Adicionar campo `peso_confiabilidade` nos metadados de cada chunk durante a ingestão:

```python
# em ingestao.py — ao criar metadados do chunk
PESOS = {
    "POL-001": 1.0,
    "PROC-042": 1.0,
    "SLA-2024": 1.0,
    "FAQ-atendimento": 0.6,  # FAQ informal — downweight
}

peso = next((v for k, v in PESOS.items() if k in nome), 0.8)

metadata = {
    ...
    "peso_confiabilidade": peso,
    "tipo": "normativo" if peso == 1.0 else "informal",
}
```

Na busca, recalcular o score efetivo antes de ordenar:

```python
# em busca.py — após o query do ChromaDB
for r in resultados:
    r.score_efetivo = r.score * r.metadata.get("peso_confiabilidade", 1.0)
resultados.sort(key=lambda r: r.score_efetivo, reverse=True)
```

**Correção B (médio prazo): Filtro por tipo antes da busca vetorial**

Para queries sobre política ou procedimento formal, restringir o ChromaDB a documentos normativos:

```python
# em busca.py
def buscar(pergunta, n_resultados=5, apenas_formais=False):
    where = {"tipo": "normativo"} if apenas_formais else None
    raw = colecao.query(
        query_embeddings=[embedding],
        n_results=n_resultados,
        where=where,     # ChromaDB suporta filtros por metadados
        include=["documents", "metadatas", "distances"],
    )
```

**Correção C (médio prazo): Modelo multilingual**

Substituir `all-MiniLM-L6-v2` por `paraphrase-multilingual-MiniLM-L12-v2`, treinado para queries em português. Os scores baixos observados (0.43–0.63) sugerem subperformance do modelo em inglês com texto em português.

```python
modelo = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
```

**Impacto esperado:** Correção A é a mais rápida e reduz diretamente o risco de o assistente usar o FAQ como fonte primária para perguntas de política formal. Correção C exige re-ingestão completa mas melhora o ranking geral em português.

---

## Problema 2 — Conflito de versões PROC-042 v1 vs v2 no mesmo retrieval

### Descrição

No teste 3 ("Frete para 600kg para Manaus?"), os chunks da Fórmula de Cálculo foram recuperados de **ambas** as versões do documento:
- #2 (0.4866): PROC-042-**v2** | 2. Fórmula de cálculo → multiplicador Norte = **1.8**
- #3 (0.4815): PROC-042-**v1** | 2. Fórmula de cálculo → multiplicador Norte = **1.6**

A diferença de score entre v1 e v2 é mínima (0.0051). O LLM recebeu os dois no mesmo contexto com valores conflitantes para a mesma variável.

### Por que acontece

Os dois documentos descrevem o mesmo processo com texto quase idêntico — a v2 é uma revisão da v1. Seus embeddings são semanticamente praticamente iguais. O ChromaDB não tem mecanismo nativo para preferir uma versão sobre a outra sem instrução explícita.

### Risco operacional

Se o LLM usar o multiplicador da v1 (Norte=1.6) em vez da v2 (Norte=1.8), uma carga de R$ 10.000 base geraria cotação de R$ 16.000 em vez de R$ 18.000 — erro de R$ 2.000 passado diretamente ao cliente. O erro é silencioso: o LLM não sabe que cometeu um equívoco.

### Evidência dos testes

```
#2 [0.4866] PROC-042-v2 | 2. Fórmula de cálculo  (Norte = 1.8)  ← CORRETO
#3 [0.4815] PROC-042-v1 | 2. Fórmula de cálculo  (Norte = 1.6)  ← CONFLITO
```

### Proposta de correção

**Correção A (imediata): Metadado de status + filtro na busca**

Adicionar campo `status` durante a ingestão, definido por nome do arquivo:

```python
# em ingestao.py
STATUS_POR_ARQUIVO = {
    "PROC-042-frete-especial-v1": "obsoleto",
    "PROC-042-v2-frete-especial-revisado": "vigente",
}

metadata = {
    ...
    "status": STATUS_POR_ARQUIVO.get(nome, "vigente"),
}
```

Na busca padrão, filtrar apenas documentos vigentes:

```python
# em busca.py
raw = colecao.query(
    query_embeddings=[embedding],
    n_results=n_resultados,
    where={"status": "vigente"},   # exclui versões obsoletas
    include=["documents", "metadatas", "distances"],
)
```

Manter versões obsoletas no índice (não deletar) para consultas históricas, mas excluí-las do retrieval padrão.

**Correção B (processo): Governança documental upstream**

A raiz do problema é que a NovaTech não marcou o PROC-042 v1 como obsoleto no SharePoint. A correção técnica no pipeline é necessária, mas insuficiente — o pipeline de re-ingestão precisa de um processo de classificação de versões que ocorra antes da ingestão, com aprovação do Compliance. Sem isso, um novo par de documentos conflitantes pode surgir a cada atualização mensal.

**Impacto esperado:** Correção A resolve o problema imediatamente com baixo esforço. Correção B previne que o problema volte a ocorrer com futuros documentos conflitantes.

---

## Problema 3 (adicional) — Chunks muito curtos têm embeddings semanticamente fracos

### Descrição

A seção 3.1 do POL-001 ("Prazo geral") tem apenas 2 frases — menos de 60 palavras. Este chunk, que contém **a resposta direta para a pergunta mais comum** ("qual o prazo de devolução?"), não apareceu nos top 15 resultados para essa query. A seção 3.5 "Custos de devolução" (mais longa, menciona "7 dias" apenas no contexto de prazo expirado) ficou em #1 com score 0.6329.

### Por que acontece

Chunks muito curtos geram embeddings com baixa especificidade — há pouco conteúdo para o modelo criar um vetor representativo. Chunks maiores com mais palavras-chave contextuais tendem a rankear melhor.

### Proposta de correção

Enriquecer chunks curtos com o título da seção-pai durante a ingestão:

```python
# em ingestao.py — dentro de emitir_chunk(), antes de gerar o texto_final
palavras = len(corpo.split())
if palavras < 100 and secao_pai and secao_pai != secao_atual:
    corpo = f"[Contexto: {secao_pai}]\n\n{corpo}"
```

**Impacto esperado:** O chunk da seção 3.1 passaria a conter "Contexto: 3. Regras de Devolução" + o texto das 2 frases, aumentando o sinal semântico do embedding e sua chance de rankear corretamente para queries sobre "prazo de devolução".

---

## Sumário das propostas

| # | Problema | Criticidade | Correção mais rápida | Esforço |
|---|----------|-------------|---------------------|---------|
| 1 | FAQ supera normativos | Alta | Boosting por `peso_confiabilidade` | Baixo |
| 2 | Conflito v1/v2 no contexto | Alta | Filtro `where={"status": "vigente"}` | Baixo |
| 3 | Chunks curtos com embedding fraco | Média | Enriquecimento com contexto da seção pai | Médio |
