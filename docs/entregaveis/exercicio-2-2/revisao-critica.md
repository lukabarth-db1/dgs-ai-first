# Revisão Crítica — Código gerado pelo Copilot (TASK-002)

> Arquivo revisado: `src/functions/query/handler.ts`  
> Critério: problemas reais que bloqueariam ou deveriam bloquear um code review.

---

## Problema 1 — `console.log` / `console.error` em vez de pino

### Onde ocorre
```typescript
// handler.ts, linhas 19, 29, 34
console.log('Received query request');
console.error('Validation failed', result.error);
console.log(`Processing question from attendant ${input.attendant_id}`);
```

### Por que é um problema real
O plano define explicitamente "Structured logging com pino" e o stub original do `handler.ts` já avisava `// sem console.log`. `console.log` produz saída não estruturada (texto plano), incompatível com o Azure Monitor, Application Insights e qualquer pipeline de log que ingere JSON. Em produção:
- Não há `invocationId` no log → impossível correlacionar logs de uma request específica.
- Não há `level` semântico (`info`, `warn`, `error`) → alerts e dashboards não conseguem filtrar severidade.
- Dados de `attendant_id` aparecem no log sem nível controlado, o que pode violar políticas de PII dependendo do conteúdo da pergunta.

### Ajuste necessário
```typescript
// Antes (Copilot):
console.log('Received query request');

// Depois:
import pino from 'pino';
const logger = pino();

// No handler:
const log = logger.child({ invocationId: context.invocationId });
log.info('query.received');
// ...
log.warn({ attendant_id: input.attendant_id }, 'query.validation_failed');
```

O `logger.child({ invocationId })` garante que todos os logs da request carregam o ID de rastreamento.

---

## Problema 2 — Zod `.format()` exposto diretamente na resposta HTTP

### Onde ocorre
```typescript
// handler.ts, linhas 31-33
return {
  status: 400,
  jsonBody: {
    error: 'VALIDATION_ERROR',
    details: result.error.format(),   // ← problema
  },
};
```

### Por que é um problema real
`ZodError.format()` retorna a estrutura interna do schema:
```json
{
  "_errors": [],
  "question": { "_errors": ["String must contain at least 1 character(s)"] },
  "attendant_id": { "_errors": ["Required"] }
}
```
Isso expõe:
- Nomes exatos dos campos do schema para chamadores externos (information disclosure).
- Mensagens internas do Zod que podem mudar entre versões e quebrar clientes que parseiam o formato.
- Em schemas mais complexos, pode revelar a estrutura de objetos aninhados que o cliente não deveria conhecer.

### Ajuste necessário
Mapear os erros para um formato explícito e controlado pelo contrato da API:
```typescript
// Antes (Copilot):
details: result.error.format()

// Depois:
details: result.error.issues.map(issue => ({
  field: issue.path.join('.'),
  message: issue.message,
}))
```
Resultado na resposta:
```json
{
  "error": "VALIDATION_ERROR",
  "details": [
    { "field": "question", "message": "String must contain at least 1 character(s)" },
    { "field": "attendant_id", "message": "Required" }
  ]
}
```
Formato determinístico, sem artefatos internos do Zod, e compatível com o que o cliente (Teams bot, painel web) precisa para exibir mensagens de erro.

---

## Problema 3 (adicional) — Nenhuma verificação de `Content-Type`

### Onde ocorre
`request.json()` é chamado sem verificar `Content-Type: application/json`. Se o cliente enviar `Content-Type: text/plain` com um body JSON válido, o Azure Functions v4 pode interpretar o body como string — o `try/catch` captura a falha, mas retorna a mesma mensagem genérica de "body must be valid JSON", sem indicar o problema real ao desenvolvedor.

### Ajuste necessário
```typescript
const contentType = request.headers.get('content-type') ?? '';
if (!contentType.includes('application/json')) {
  return { status: 415, jsonBody: { error: 'UNSUPPORTED_MEDIA_TYPE' } };
}
```
Retornar 415 (Unsupported Media Type) em vez de 400 torna o contrato mais preciso e facilita o diagnóstico em ambiente de desenvolvimento.

---

## O que o Copilot acertou

Para registro equilibrado:
- A estrutura geral do handler está correta: `app.http()` com a assinatura `(request, context)` segue o padrão Azure Functions v4.
- O `safeParse` (em vez de `parse`) é a escolha certa — evita exceção não tratada na validação.
- O `try/catch` ao redor de `request.json()` é necessário e foi incluído.
- Os tipos `HttpRequest`, `HttpResponseInit`, `InvocationContext` foram importados corretamente.
- O schema `QueryRequestSchema` com `.default([])` no `conversation_history` evita que o handler precise lidar com `undefined`.
