# Exercício 2.2 — Spec Driven Development: Query Endpoint

**Papel:** Desenvolvedor  
**Fase:** Estruturação

---

## Arquivos deste entregável

| Arquivo | Conteúdo |
|---|---|
| [tasks.md](./tasks.md) | 9 tasks atômicas derivadas do plan.md, com critérios de aceite verificáveis, dependências e estimativas |
| [revisao-critica.md](./revisao-critica.md) | 3 problemas identificados no código gerado pelo Copilot, com ajustes propostos |
| [../../src/functions/query/validator.ts](../../src/functions/query/validator.ts) | TASK-001: schemas Zod e tipos inferidos |
| [../../src/functions/query/handler.ts](../../src/functions/query/handler.ts) | TASK-002: HTTP trigger scaffold com validação de input |

---

## Fluxo SDD aplicado

```
plan.md  (Tech Lead)
   │
   ▼
tasks.md  ← Claude (este exercício)
   │
   ▼
TASK-002: validator.ts + handler.ts  ← GitHub Copilot (este exercício)
   │
   ▼
revisão crítica  ← Dev (este exercício)
```

---

## Decisões de design nas tasks

**Por que 9 tasks e não 5?**  
O plan descreve 5 etapas do fluxo, mas cada etapa tem dependências de infraestrutura distintas: embedding, search e completion são serviços independentes que podem ser mockados e testados separadamente. Agrupar tudo em "implementar o fluxo RAG" tornaria a task não atômica — impossível fazer code review parcial ou detectar onde uma falha ocorre.

**Por que TASK-001 e TASK-002 são separadas?**  
Os schemas Zod são consumidos por testes unitários, por outros handlers (o endpoint de feedback usa a mesma convenção), e pelo client do Teams bot para validar o contrato. Mantê-los em um arquivo próprio (`validator.ts`) sem lógica de Azure Functions facilita o reuso e o teste isolado.

**Estimativas P/M/G:**  
- P = menos de meio dia (setup, boilerplate, validação)  
- M = meio a um dia (integração com serviço externo + retry + testes unitários)  
- G = mais de um dia (testes de integração que precisam de mocks coordenados)

---

## Estado atual da implementação

TASK-001 e TASK-002 estão implementadas. O handler retorna `{ answer: '', source_documents: [] }` como placeholder — o TODO em `handler.ts:45` é intencional e rastreado pelas tasks TASK-003 a TASK-007.

As tasks TASK-003 a TASK-009 dependem de decisões sobre os clientes Azure (`@azure/search-documents`, `openai`) que são resolvidas quando os serviços estiverem configurados.
