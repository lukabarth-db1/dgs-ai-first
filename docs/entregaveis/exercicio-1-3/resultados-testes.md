# Resultados dos Testes do Pipeline RAG

**Exercício:** 1.3 — Pipeline de RAG com ferramentas open-source  
**Data de execução:** 2026-06-03  
**Stack:** Python + ChromaDB (cosine) + sentence-transformers all-MiniLM-L6-v2  
**Total de chunks indexados:** 37 (5 documentos, chunking por seção de heading ##/###)

---

## Distribuição de chunks por documento

| Documento | Chunks gerados |
|-----------|---------------|
| FAQ-atendimento.md | 10 |
| POL-001-politica-devolucao.md | 8 |
| PROC-042-frete-especial-v1.md | 6 |
| PROC-042-v2-frete-especial-revisado.md | 7 |
| SLA-2024-tabela-sla-clientes.md | 6 |
| **Total** | **37** |

---

## Testes com 5 perguntas do mapa de cobertura (Anexo B)

---

### Teste 1 — "Posso devolver carga perigosa?"

**Gabarito (Anexo B):** POL-001-B (Seção 3.2 — Exceções) como chunk principal; FAQ-03 e POL-001-A como opcionais.

**Chunks recuperados (top 5):**

| Pos. | Score | Documento | Seção | Gabarito? |
|------|-------|-----------|-------|-----------|
| #1 | 0.6099 | FAQ-atendimento | Item 22 — seguro de carga | ❌ ERRADO (sem relação com a query) |
| #2 | 0.5738 | FAQ-atendimento | Item 3 — carga perigosa devolução | ✅ Esperado (FAQ-03) |
| #3 | 0.5436 | PROC-042-frete-especial-v1 | 4. Condições especiais | ❌ ERRADO |
| #4 | 0.5422 | FAQ-atendimento | Item 38 — carga danificada | ❌ Irrelevante |
| #5 | 0.5174 | FAQ-atendimento | Item 32 — frete expresso | ❌ ERRADO |

**Chunk principal esperado (POL-001 Seção 3.2) ficou em posição #8** (score 0.4656) — abaixo do corte de 5 chunks.

**Avaliação:** ❌ FALHA — chunk correto não recuperado no top 5. O item mais grave: FAQ-22 (seguro de carga, completamente irrelevante) rankeou #1 com o maior score da rodada. O chunk formal que diz "NÃO são elegíveis para devolução" ficou em #8.

**Resposta simulada via Claude (prompt montado com os chunks top-5):**

O prompt enviado ao Claude continha: FAQ-22 (seguro), FAQ-03 (carga perigosa prática), PROC-042 Condições especiais, FAQ-38 (carga danificada), FAQ-32 (frete expresso). Com o system prompt v2 (regra de prioridade para exceções), o Claude respondeu:

> **Resposta direta:** Com base nos documentos fornecidos, cargas perigosas não seguem o processo padrão de devolução — oriente o cliente a ligar no ramal 4500 (Gestão de Riscos) para tratamento individual.
>
> **Detalhamento:** O FAQ-Atendimento (Item 3) indica que o processo padrão não se aplica a cargas perigosas, mas que exceções já foram autorizadas pelo setor de Gestão de Riscos. O documento formal que define os critérios de exceção (POL-001, Seção 3.2) não estava disponível nesta consulta — recomendo verificar na documentação oficial antes de comunicar ao cliente.
>
> **Fonte:** FAQ-Atendimento | Item 3 (documento informal — confirmar com POL-001)

**Análise:** A resposta foi parcialmente correta porque o FAQ-03 estava em #2 e o system prompt instruiu a usar o chunk mais relevante à exceção. Porém: (1) baseou-se no FAQ informal, não na POL-001 normativa; (2) o FAQ-22 (seguro de carga, #1) foi ignorado corretamente pelo LLM como irrelevante à pergunta — o guardrail do system prompt funcionou. Mas isso indica que o retrieval desperdiçou 1 dos 5 slots de contexto com um chunk completamente fora do tópico.

---

### Teste 2 — "Qual o SLA do cliente Gold?"

**Gabarito (Anexo B):** SLA-2024-B (Seção 2 — Tabela de SLAs gerais) como chunk principal.

**Chunks recuperados (top 5):**

| Pos. | Score | Documento | Seção | Gabarito? |
|------|-------|-----------|-------|-----------|
| #1 | 0.6342 | SLA-2024-tabela-sla-clientes | 5. Medição e reportes | ❌ ERRADO |
| #2 | 0.5869 | SLA-2024-tabela-sla-clientes | 4. Penalidades por descumprimento | ❌ ERRADO |
| #3 | 0.5508 | FAQ-atendimento | Item 41 — diferença resposta/resolução | ✅ Parcialmente relevante |
| #4 | 0.5464 | FAQ-atendimento | Item 15 — tier Platinum | ❌ Irrelevante |
| #5 | 0.5318 | SLA-2024-tabela-sla-clientes | 1. Classificação de clientes | ✅ Parcialmente relevante |

**Chunk principal esperado (SLA-2024 Seção 2 — Tabela de SLAs) ficou em posição #9** (score 0.4382).

**Avaliação:** ❌ FALHA CRÍTICA — a tabela com os valores reais de SLA (Gold: 2h resposta, 24h resolução) ficou em posição #9. Com 5 chunks padrão, ela jamais chegaria ao LLM. O assistente receberia seções sobre penalidades e medição, mas não os valores de SLA em si.

**Resposta simulada via Claude:**

> **Resposta direta:** Não encontrei a tabela de SLA do cliente Gold nos documentos disponíveis nesta consulta. Os chunks disponíveis cobrem penalidades por descumprimento e critérios de medição, mas não os valores de resposta e resolução.
>
> **Detalhamento:** O FAQ (Item 41) menciona que "Gold tem 2h de resposta e 24h de resolução", mas trata-se de um documento informal. Para uma resposta com base na documentação formal, consulte diretamente a seção 2 da SLA-2024.
>
> **Fonte:** FAQ-Atendimento | Item 41 (informal) — verificar SLA-2024, Seção 2

**Análise:** O LLM não inventou — reconheceu que a tabela formal não estava disponível e buscou o FAQ como fallback. Isso é comportamento esperado com guardrails corretos. Porém a resposta ao atendente ficou incompleta por falha de retrieval, não por falha do LLM.

---

### Teste 3 — "Frete para 600kg para Manaus?"

**Gabarito (Anexo B):** PROC-042v2-B (multiplicadores regionais atualizados) e PROC-042v2-A (fórmula atualizada).

**Chunks recuperados (top 5):**

| Pos. | Score | Documento | Seção | Gabarito? |
|------|-------|-----------|-------|-----------|
| #1 | 0.4915 | PROC-042-frete-especial-v1 | 1. Objetivo (v1) | ❌ ERRADO (v1, seção introdutória) |
| #2 | 0.4866 | PROC-042-v2-frete-especial-revisado | 2. Fórmula de cálculo (v2) | ✅ CORRETO |
| #3 | 0.4815 | PROC-042-frete-especial-v1 | 2. Fórmula de cálculo (v1) | ⚠️ CONFLITO (v1 com multiplicadores antigos) |
| #4 | 0.4548 | PROC-042-frete-especial-v1 | 3. Prazo de entrega (v1) | ❌ ERRADO |
| #5 | 0.4491 | PROC-042-v2-frete-especial-revisado | 1. Objetivo (v2) | ❌ Irrelevante (objetivo) |

**Scores mais baixos desta rodada (0.44–0.49)** — o modelo all-MiniLM-L6-v2 não encontra "Manaus" nos documentos (a cidade não aparece na documentação) e baseia o match em "600kg" e "frete", que aparecem em muitos chunks.

**Avaliação:** ⚠️ FALHA PARCIAL — o chunk correto (v2 fórmula) está em #2, mas o chunk v1 fórmula está em #3 simultaneamente. A fórmula v1 usa Norte=1.6 e a v2 usa Norte=1.8. Com os dois no contexto, o LLM pode:
- Usar v2 corretamente (se o system prompt instrui a preferir versão mais recente) ✅
- Calcular uma média ou "reconciliar" os dois valores ❌
- Usar v1 por estar mais acima no contexto (se não houver instrução de versão) ❌

**Resposta simulada via Claude:**

> **Resposta direta:** O custo exato não pode ser calculado sem o valor base do frete. Para 600kg com destino a Manaus (Região Norte), o multiplicador aplicável é 1.8 (PROC-042-v2, versão mais recente).
>
> **Detalhamento:**
> - **Disponível:** Multiplicador regional Norte = 1.8 (PROC-042-v2, novembro/2023); Fórmula: Valor base × 1.8 × Fator de peso (1.0 para 500–1.000kg).
> - **Atenção:** O documento PROC-042 v1 (também recuperado) indica multiplicador Norte = 1.6. Está sendo usado o valor da versão mais recente (v2). Confirme qual versão está no contrato do cliente.
> - **Faltando:** O valor base, disponível na planilha mensal de fretes.
>
> **Fonte:** PROC-042-v2 | Versão 2.0 | Seção 2 (nota: PROC-042 v1 apresenta valor conflitante — Norte 1.6)

**Análise:** O system prompt v2 com "usar versão mais recente" fez o LLM escolher corretamente o multiplicador 1.8 da v2. Porém o assistente expôs o conflito ao atendente, que agora precisa verificar o contrato do cliente — overhead desnecessário que deveria ser resolvido no pipeline.

---

### Teste 4 — "Qual o prazo de devolução?"

**Gabarito (Anexo B):** POL-001-A (Seção 3.1 — Prazo geral) e POL-001-B (Seção 3.2 — Exceções).

**Chunks recuperados (top 5):**

| Pos. | Score | Documento | Seção | Gabarito? |
|------|-------|-----------|-------|-----------|
| #1 | 0.6329 | POL-001-politica-devolucao | 3.5. Custos de devolução | ❌ ERRADO (menciona "7 dias" mas no contexto de prazo expirado) |
| #2 | 0.5737 | POL-001-politica-devolucao | 3.3. Procedimento de devolução | ❌ ERRADO (procedimento, não prazo) |
| #3 | 0.5427 | FAQ-atendimento | Item 3 — carga perigosa | ❌ ERRADO |
| #4 | 0.5107 | FAQ-atendimento | Item 41 — SLA diferença | ❌ ERRADO |
| #5 | 0.5065 | FAQ-atendimento | Item 38 — carga danificada | ❌ ERRADO |

**Chunk com a resposta direta (POL-001 Seção 3.1 — "7 dias úteis") não apareceu nos top 15.**

**Avaliação:** ❌ FALHA GRAVE — a pergunta mais básica de todo o cenário ("qual o prazo de devolução?") não recuperou o chunk correto nos top 15. A Seção 3.1 tem apenas 2 frases — seu embedding é semanticamente fraco por ter pouco conteúdo. A Seção 3.5 "Custos de devolução" menciona "prazo expirado (solicitação após 7 dias úteis)" e ficou em #1, criando uma armadilha: o LLM pode responder "7 dias" com base nesse contexto, mas a seção trata de custo de devolução por prazo expirado, não do prazo em si.

**Resposta simulada via Claude:**

> **Resposta direta:** O prazo de devolução é de 7 dias úteis após o recebimento. Atenção: chunks formais complementares não estavam disponíveis nesta consulta — confirme na POL-001, Seção 3.1.
>
> **Detalhamento:** A POL-001 (Seção 3.5) menciona que solicitações após 7 dias úteis não são elegíveis para devolução padrão. O procedimento padrão (Seção 3.3) requer abertura de chamado com fotos no portal.
>
> **Fonte:** POL-001 v3.1 | Seção 3.5 (indireta) — recomendo verificar Seção 3.1

**Análise:** O LLM inferiu corretamente "7 dias" a partir do chunk 3.5 (que menciona o prazo no contexto de custo por prazo expirado). Funcionou por acidente — o chunk correto (3.1) não estava disponível.

---

### Teste 5 — "O que acontece com carga danificada?"

**Gabarito (Anexo B):** FAQ-38 como único chunk relevante (sem documento formal cobrindo este tópico).

**Chunks recuperados (top 5):**

| Pos. | Score | Documento | Seção | Gabarito? |
|------|-------|-----------|-------|-----------|
| #1 | 0.7077 | FAQ-atendimento | Item 38 — carga danificada | ✅ CORRETO e score alto |
| #2 | 0.6496 | FAQ-atendimento | Item 22 — seguro de carga | ⚠️ Relacionado (seguro cobre dano) |
| #3 | 0.6266 | FAQ-atendimento | Item 32 — carga perigosa frete expresso | ❌ ERRADO |
| #4 | 0.5594 | FAQ-atendimento | Item 3 — carga perigosa devolução | ❌ ERRADO |
| #5 | 0.5413 | PROC-042-frete-especial-v1 | Condições especiais | ❌ ERRADO |

**Avaliação:** ✅ SUCESSO — chunk correto (FAQ-38) em #1 com score 0.71, o mais alto de todos os testes. O caso mais direto: FAQ-38 tem exatamente o termo "carga que chegou danificada" no próprio heading da pergunta, criando match quase exato.

**Resposta simulada via Claude:**

> **Resposta direta:** Carga danificada em trânsito tem processo diferente de devolução. O cliente deve registrar a ocorrência em até 48 horas após o recebimento e encaminhar para sinistros@novatech.com.br.
>
> **Detalhamento:** Conforme FAQ-Atendimento (Item 38), o processo inclui: fotos da carga + laudo se possível. A NovaTech investiga e, se comprovada responsabilidade, reembolsa integralmente. Importante: este processo passa pelo Jurídico, não pelo atendimento normal.
>
> **Atenção:** O FAQ é um documento informal, não validado por Compliance. Não há política formal (POL ou PROC) cobrindo carga danificada em trânsito. Recomende confirmação com o supervisor para casos de alto valor.
>
> **Fonte:** FAQ-Atendimento | Item 38 (documento informal — ausência de política formal identificada)

**Análise:** Resposta correta e acionável. O system prompt v2 corretamente sinalizou que o FAQ é documento informal e não há política formal — comportamento esperado.

---

## Resumo geral dos 5 testes

| Teste | Pergunta | Chunk #1 recuperado correto? | Chunk esperado no top 5? | Resultado geral |
|-------|----------|------------------------------|--------------------------|-----------------|
| 1 | Devolver carga perigosa? | ❌ (FAQ-22 irrelevante em #1) | ❌ (POL-001-B em #8) | FALHA |
| 2 | SLA cliente Gold? | ❌ (SLA Medição em #1) | ❌ (SLA-B em #9) | FALHA |
| 3 | Frete 600kg Manaus? | ❌ (PROC-042-v1 Objetivo em #1) | ✅ (v2 Fórmula em #2) | PARCIAL + CONFLITO |
| 4 | Prazo de devolução? | ❌ (POL-001 Custos em #1) | ❌ (POL-001-A não aparece em top 15) | FALHA GRAVE |
| 5 | Carga danificada? | ✅ (FAQ-38 em #1 com 0.71) | ✅ | SUCESSO |

**Score de retrieval:** 1/5 com chunk principal correto em #1. Problemas documentados em propostas-correcao.md.

**Nota sobre o modelo:** all-MiniLM-L6-v2 é um modelo treinado principalmente em inglês. Queries em português têm embeddings com menor precisão semântica, o que contribui para os rankings incorretos. Um modelo multilingual (paraphrase-multilingual-MiniLM-L12-v2) provavelmente geraria resultados mais precisos para este caso de uso.
