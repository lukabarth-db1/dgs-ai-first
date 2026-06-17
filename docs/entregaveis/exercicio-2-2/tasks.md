# tasks.md — Query Endpoint

> Gerado a partir de `plan.md` via Spec Driven Development.  
> Cada task é atômica: pode ser implementada, testada e revisada de forma independente.

---

## TASK-001 — Tipos e schemas Zod (input/output)

**Descrição:** Definir os tipos TypeScript do domínio e os schemas Zod para validação de entrada e saída do endpoint. Nenhuma lógica de negócio, apenas contratos de dados.

**Critérios de aceite:**
- `QueryRequestSchema` valida: `question` (string não vazia, máx 1.000 chars), `attendant_id` (string não vazia), `conversation_history` (array de até 3 pares `{role, content}`, opcional, default `[]`).
- `QueryResponseSchema` valida: `answer` (string), `source_documents` (array de strings), `session_id` (string opcional).
- Tipos `QueryRequest` e `QueryResponse` inferidos via `z.infer<>` — sem interfaces duplicadas.
- Arquivo compilável com `tsc --noEmit` sem erros.

**Dependências:** nenhuma.

**Estimativa:** P

---

## TASK-002 — HTTP trigger scaffold (Azure Functions v4)

**Descrição:** Registrar a Azure Function com trigger HTTP POST `/api/query` e implementar o handler com validação de input (usando schema do TASK-001). Retorna 400 estruturado para input inválido, 200 com payload placeholder para input válido.

**Critérios de aceite:**
- Função registrada via `app.http('query', { methods: ['POST'], route: 'query' })`.
- `Content-Type: application/json` verificado; retorna 415 se ausente.
- Input inválido retorna HTTP 400 com body `{ error: 'VALIDATION_ERROR', details: [...] }` — sem expor paths internos do schema Zod.
- Input válido retorna HTTP 200 com body `{ answer: '', source_documents: [] }` (placeholder para tasks seguintes).
- Todas as entradas e saídas logadas via pino (sem `console.log`).
- `invocationId` do contexto propagado nos logs.

**Dependências:** TASK-001.

**Estimativa:** P

---

## TASK-003 — Serviço de embedding (Azure OpenAI)

**Descrição:** Implementar `EmbeddingService.embed(text: string): Promise<number[]>` que chama o endpoint de embeddings do Azure OpenAI com retry e exponential backoff.

**Critérios de aceite:**
- Usa `text-embedding-3-small` ou o modelo configurado em `AZURE_OPENAI_EMBEDDING_DEPLOYMENT`.
- Retry automático em erros 429 e 5xx: 3 tentativas com backoff 1s → 2s → 4s.
- Timeout de 10s por tentativa.
- Lança `EmbeddingError` (tipo específico) se todas as tentativas falharem.
- Unidade testável com mock do cliente HTTP.

**Dependências:** TASK-001 (usa tipos compartilhados).

**Estimativa:** M

---

## TASK-004 — Serviço de busca (Azure AI Search)

**Descrição:** Implementar `SearchService.search(embedding: number[], topK: number): Promise<Chunk[]>` que consulta o índice do Azure AI Search e retorna os top-K chunks com metadados de vigência.

**Critérios de aceite:**
- Retorna exatamente `topK` chunks (máx 5 conforme ADR-0002).
- Cada `Chunk` contém: `content`, `source_document`, `vigencia` (para ADR-0003), `score`.
- Busca vetorial (`kind: 'vector'`), não keyword.
- Retry em 429 e 5xx com mesmo padrão do TASK-003.
- Retorna `[]` (não lança) se o índice estiver vazio — comportamento documentado.

**Dependências:** TASK-001, TASK-003.

**Estimativa:** M

---

## TASK-005 — Montagem de prompt com context budget

**Descrição:** Implementar `PromptBuilder.build(question, chunks, history)` que monta o prompt respeitando o budget de tokens definido na ADR-0002: ~4K tokens para system prompt, ~8K para chunks, pergunta + histórico no restante.

**Critérios de aceite:**
- Carrega system prompt de `prompts/system-prompt.md` em inicialização (não a cada request).
- Chunks ordenados por score decrescente; truncados se ultrapassarem 8K tokens estimados.
- Documentos contraditórios (mesma seção, vigências diferentes) anotados no prompt conforme ADR-0003: "Versão mais recente: [vigencia]".
- Histórico de conversa limitado a 3 turnos (ADR-0002); turnos mais antigos descartados.
- Teste unitário com fixture de chunks que ultrapassam o budget confirma truncamento.

**Dependências:** TASK-001, TASK-004.

**Estimativa:** M

---

## TASK-006 — Chamada de completion (GPT-4o)

**Descrição:** Implementar `CompletionService.complete(messages: Message[]): Promise<string>` que chama o GPT-4o via Azure OpenAI com retry/backoff.

**Critérios de aceite:**
- Modelo configurado via `AZURE_OPENAI_DEPLOYMENT` (não hardcoded).
- `max_tokens: 800`, `temperature: 0` (respostas determinísticas para atendimento).
- Retry em 429 e 5xx; lança `CompletionError` se todas falharem.
- Logar tokens consumidos (`usage.total_tokens`) no nível `info`.
- Timeout de 30s (respostas podem ser longas).

**Dependências:** TASK-005.

**Estimativa:** M

---

## TASK-007 — Response builder e integração no handler

**Descrição:** Implementar `ResponseBuilder.build(answer, chunks)` e integrá-lo ao handler do TASK-002, conectando as tasks 3–6 no fluxo completo do endpoint.

**Critérios de aceite:**
- Resposta contém `answer`, `source_documents` (array de strings com os nomes dos docs usados, deduplicados), e `session_id`.
- Erros internos (EmbeddingError, CompletionError) retornam HTTP 502 com `{ error: 'UPSTREAM_ERROR' }` — sem vazar stack trace.
- Erros inesperados retornam HTTP 500 com `{ error: 'INTERNAL_ERROR' }`.
- Latência total logada em `ms` ao final de cada request.

**Dependências:** TASK-002, TASK-003, TASK-004, TASK-005, TASK-006.

**Estimativa:** P

---

## TASK-008 — Testes de integração: happy path

**Descrição:** Escrever teste de integração que chama o handler completo (com mocks dos serviços Azure) e valida o fluxo fim a fim.

**Critérios de aceite:**
- POST com `{ question: "Qual o prazo de devolução?", attendant_id: "att-001" }` → 200 com `answer` não vazio e `source_documents` com ao menos 1 item.
- Mock do Azure AI Search retorna 2 chunks da POL-001; mock do Azure OpenAI retorna resposta fictícia.
- Teste falha se o handler chamar `console.log` diretamente (lint de logger obrigatório).

**Dependências:** TASK-007.

**Estimativa:** G

---

## TASK-009 — Testes de integração: cenários de erro

**Descrição:** Cobrir os cenários de erro esperados com testes isolados.

**Critérios de aceite:**
- `question` ausente → 400 com `error: 'VALIDATION_ERROR'`.
- `question` com 1.001 chars → 400.
- Azure Search retornando 429 → handler retorna 502 após 3 retries (mock deve verificar 3 chamadas).
- Body não-JSON → 400 com `error: 'VALIDATION_ERROR'`.

**Dependências:** TASK-002, TASK-004.

**Estimativa:** M

---

## Mapa de dependências

```
TASK-001
  ├── TASK-002
  │     └── TASK-007 ←──────────────────┐
  ├── TASK-003                           │
  │     └── TASK-004                     │
  │           └── TASK-005               │
  │                 └── TASK-006 ────────┘
  │                       └── TASK-008
  └── TASK-009 (paralelo a TASK-003+)
```

**Sequência de implementação recomendada:** 001 → 002 → 003 → 004 → 005 → 006 → 007 → 009 → 008
