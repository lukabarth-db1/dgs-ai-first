# Exercício 3.1 — Structured Output e Verificações Determinísticas

## 1. Schema Zod (rascunho gerado com apoio do Copilot)

Ponto de partida: campos obrigatórios `answer`, `source_document`, `confidence_score`.

```typescript
export const AssistantResponseSchema = z.object({
  answer: z.string(),
  source_document: z.string(),
  confidence_score: z.number(),
});
```

## 2. `response-validator.ts` — primeira versão (rascunho)

```typescript
import { z } from "zod";

export const AssistantResponseSchema = z.object({
  answer: z.string(),
  source_document: z.string(),
  confidence_score: z.number(),
});

export function validateAssistantResponse(raw: any) {
  const parsed = AssistantResponseSchema.safeParse(raw);

  if (!parsed.success) {
    console.log("Resposta inválida:", parsed.error);
    return {
      answer: "Não foi possível confirmar esta informação.",
      source_document: "N/A",
      confidence_score: 0,
    };
  }

  const response = parsed.data;

  if (
    response.answer.includes("carga perigosa") &&
    response.answer.includes("devolução") &&
    !response.answer.includes("não")
  ) {
    console.log("Guardrail violado");
    return {
      answer: "Não foi possível confirmar esta informação.",
      source_document: "N/A",
      confidence_score: 0,
    };
  }

  return response;
}
```

Estrutura correta (schema + `safeParse` + fallback), mas a revisão abaixo encontrou problemas reais antes de considerar o módulo pronto.

## 3. Code review (Claude)

| # | Problema | Por que é real | Correção aplicada |
|---|----------|-----------------|--------------------|
| 1 | Schema **aceita campos extras** — não usa `.strict()`. | Se o modelo retornar campos adicionais (ex: instruções internas, dados de debug, um segundo `answer` alternativo), eles passam pela validação sem serem notados e podem ser expostos adiante. | Adicionado `.strict()` ao schema. |
| 2 | `answer` e `source_document` aceitam **string vazia**. | `z.string()` sem `.min(1)` permite `""`, que tecnicamente "tem o campo" mas não cumpre a intenção do guardrail 1 (fonte deve estar de fato preenchida). | Adicionado `.min(1, ...)` nos dois campos. |
| 3 | `confidence_score` **sem limites** (`z.number()` puro). | Aceita qualquer número, incluindo negativos ou valores como `999`, que não fazem sentido como confiança e podem distorcer métricas/HITL baseado em score. | Adicionado `.min(0).max(1)`. |
| 4 | Regex do guardrail 2 é **frágil e tem falso negativo grave**: checa apenas a substring literal `"carga perigosa"` (singular, minúsculo) e considera bloqueado apenas se a palavra `"não"` **não aparecer em lugar nenhum** do texto. | Isso não cobre variações (`"cargas perigosas"`, caixa diferente) e, mais grave, uma resposta como *"O cliente não pagou o frete adicional, mas a devolução de carga perigosa foi aprovada"* contém a palavra "não" — mas não nega a devolução — e **escaparia do bloqueio** mesmo afirmando algo proibido pela POL-001. | Regex reescrita com `i` (case-insensitive) e cobertura de plural (`HAZARD_TERMS`, `RETURN_TERMS`), e a negação passou a exigir uma frase específica de inelegibilidade (`ELIGIBILITY_NEGATION`), não apenas a palavra "não" solta no texto. |
| 5 | `console.log` para registrar falhas. | Não é o padrão de logging estruturado esperado do projeto (ver AGENTS.md — pino, não console.log) e dificulta correlacionar falhas em produção. | Substituído por `logger.warn(...)` com metadados estruturados. |
| 6 | Parâmetro de entrada tipado como `any`. | Mesmo sendo o parâmetro validado pelo próprio schema, usar `any` desliga o type-checking antes da validação e é inconsistente com TypeScript strict mode. | Alterado para `unknown`. |

Todos os problemas foram corrigidos na versão final em [`response-validator.ts`](./response-validator.ts).

## 4. Probabilístico vs. determinístico

- O **prompt** (system prompt / instruções do modelo) pede, de forma probabilística, que o modelo sempre inclua a fonte e nunca afirme que carga perigosa pode ser devolvida. Isso funciona na maioria das vezes, mas pode falhar silenciosamente — é exatamente o que os testes internos capturaram (12% de respostas incorretas).
- O `response-validator.ts` é a camada **determinística**: não importa o que o modelo "decidiu" gerar, o código sempre reexecuta a mesma checagem e produz o mesmo resultado para a mesma entrada. Ele não substitui o prompt — ele é a rede de segurança para quando o prompt falha.
- Os dois guardrails aqui **bloqueiam de fato** (retornam `FALLBACK_RESPONSE`), não apenas logam — logar sem bloquear deixaria a resposta incorreta chegar ao atendente do mesmo jeito.
