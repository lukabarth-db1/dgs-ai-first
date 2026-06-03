# Mapeamento Estático vs Dinâmico do Contexto

**Exercício:** 1.2 — Prototipação de prompt com engenharia de contexto  
**Data:** 2026-06-03

---

## Diagrama do contexto por query

```
┌─────────────────────────────────────────────────────────────────┐
│                    CONTEXTO TOTAL (~2.200 tokens por query)     │
├─────────────────────────────────────────────────────────────────┤
│  ESTÁTICO (~480 tokens) — enviado em TODA query, nunca muda    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ # Identidade           (~80 tokens)                      │   │
│  │ # Regras Obrigatórias  (~180 tokens)                     │   │
│  │ # Formato de Resposta  (~120 tokens)                     │   │
│  │ # Instruções p/ Docs   (~100 tokens)                     │   │
│  └──────────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│  DINÂMICO (~1.720 tokens) — muda a cada query                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Chunks recuperados     (~1.500 tokens) — 3 chunks × 500  │   │
│  │ Pergunta do atendente  (~20–100 tokens)                   │   │
│  │ Histórico de conversa  (~0–2.000 tokens — cresce)         │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Detalhamento por componente

### Parte ESTÁTICA

| Seção | Conteúdo | Tokens estimados | Frequência de mudança |
|-------|----------|-----------------|----------------------|
| Identidade | Nome do assistente, papel, limitações | ~80 | Raramente (versão do sistema) |
| Regras Obrigatórias | 5 guardrails (citar fonte, não inventar, escalar, idioma, conflito) | ~180 | Raramente (revisão de produto) |
| Formato de Resposta | Estrutura de output esperada (Resposta direta / Detalhamento / Fonte) | ~120 | Raramente |
| Instruções para Docs | Como usar os chunks, o que não fazer | ~100 | Raramente |
| **Subtotal estático** | | **~480 tokens** | |

**Por que é estático:** essas seções definem o comportamento base do assistente. Não dependem da pergunta nem dos documentos da consulta — são os guardrails do sistema. Em produção, são processados uma vez e podem ser colocados no prefill ou no system prompt da API.

### Parte DINÂMICA

| Componente | Conteúdo | Tokens estimados | Frequência de mudança |
|------------|----------|-----------------|----------------------|
| Chunks recuperados | 3–5 trechos de documentação relevantes à pergunta | ~500 por chunk (~1.500 total para 3 chunks) | A cada query (retrieval semântico) |
| Pergunta do atendente | A mensagem do usuário | ~20–100 | A cada query |
| Histórico de conversa | Troca anterior (últimas 3–5 rodadas) | ~0–2.000 | Cresce ao longo da sessão |
| **Subtotal dinâmico (query típica)** | | **~1.700–3.600 tokens** | |

**Por que é dinâmico:** os chunks mudam porque dependem da pergunta feita — o pipeline de RAG seleciona os trechos mais relevantes para cada consulta. A pergunta e o histórico mudam obviamente a cada interação.

---

## Orçamento de contexto por query (GPT-4o, 128K)

| Componente | Tokens | % da janela |
|------------|--------|-------------|
| Estático (system prompt) | ~480 | 0,4% |
| Chunks dinâmicos (3 chunks × 500) | ~1.500 | 1,2% |
| Pergunta do atendente | ~50 | < 0,1% |
| Histórico (sessão ativa, 5 trocas) | ~1.500 | 1,2% |
| **Total em uso** | **~3.530** | **~2,8%** |
| **Disponível não utilizado** | **~124.470** | **97,2%** |

### O que fazer com o espaço não utilizado?

A resposta **não** é "adicionar mais chunks". O espaço não utilizado deve ser encarado como **reserva de segurança**, não como oportunidade de encher o contexto. A estratégia de 3–5 chunks (em vez de 246 possíveis) é intencional — explicado em detalhe na análise do Exercício 1.1.

O espaço disponível viabiliza:
- Histórico de conversa mais longo em sessões prolongadas (~20 trocas antes de truncar)
- Chunks de tabelas completas (contexto maior) quando a query exige comparação multi-linha
- System prompt mais detalhado com exemplos few-shot, se necessário para melhoria de qualidade

---

## Decisão de prioridade quando o contexto total ultrapassa o orçamento

Ordem de prioridade (o que é truncado primeiro):
1. **Histórico de conversa** — truncar primeiro, mantendo apenas as últimas 2–3 trocas
2. **Chunks menos relevantes** — reduzir de 5 para 3 chunks, eliminando os de menor score de reranking
3. **Estático** — nunca truncar. Se o estático + 1 chunk + pergunta não couber, há um problema de arquitetura
