// src/services/response-validator.ts
//
// Harness determinístico para as respostas do assistente NovaTech.
// Complementa o prompt (probabilístico): mesmo que o modelo "esqueça" uma
// regra, este módulo garante em código que ela é respeitada antes da
// resposta chegar ao atendente.

import { z } from "zod";
import { logger } from "../shared/logger";

// ---------------------------------------------------------------------------
// 1. Structured output — formato fixo que a resposta do modelo DEVE seguir
// ---------------------------------------------------------------------------

export const AssistantResponseSchema = z
  .object({
    answer: z.string().min(1, "answer não pode ser vazio"),
    source_document: z.string().min(1, "source_document é obrigatório"),
    confidence_score: z.number().min(0).max(1),
  })
  // .strict() rejeita qualquer campo além dos 3 esperados — ver code-review.md,
  // item 1 (a versão inicial aceitava campos extras silenciosamente).
  .strict();

export type AssistantResponse = z.infer<typeof AssistantResponseSchema>;

// Resposta padrão segura, retornada sempre que a validação falha.
const FALLBACK_RESPONSE: AssistantResponse = {
  answer:
    "Não foi possível confirmar esta informação com segurança. Por favor, contate um atendente humano.",
  source_document: "N/A",
  confidence_score: 0,
};

// ---------------------------------------------------------------------------
// 2. Guardrail — carga perigosa + devolução
// ---------------------------------------------------------------------------
//
// POL-001 (seção 3.2): cargas perigosas (classes 1 a 6 ANTT) NÃO são
// elegíveis para devolução pelo processo padrão. Se a resposta menciona os
// dois temas juntos, ela só pode passar se contiver uma negativa explícita.

const HAZARD_TERMS = /carga(s)?\s+perigosa(s)?/i;
const RETURN_TERMS = /devolu[cç][aã]o/i;

// Negativa específica sobre elegibilidade/possibilidade — não basta a
// palavra "não" aparecer em qualquer lugar do texto (ver code-review.md,
// item 3, sobre o falso negativo da primeira versão).
const ELIGIBILITY_NEGATION = /n[aã]o\s+(é|e)\s+(eleg[ií]vel|poss[ií]vel|permitid[ao]|aceit[ao])|n[aã]o\s+pode(m)?\s+ser\s+devolvid[ao]s?/i;

function violatesHazardousReturnGuardrail(answer: string): boolean {
  const mentionsHazard = HAZARD_TERMS.test(answer);
  const mentionsReturn = RETURN_TERMS.test(answer);

  if (!mentionsHazard || !mentionsReturn) {
    return false;
  }

  return !ELIGIBILITY_NEGATION.test(answer);
}

// ---------------------------------------------------------------------------
// 3. Validador principal
// ---------------------------------------------------------------------------

export function validateAssistantResponse(raw: unknown): AssistantResponse {
  const parsed = AssistantResponseSchema.safeParse(raw);

  if (!parsed.success) {
    logger.warn(
      { issues: parsed.error.issues },
      "response-validator: schema inválido, resposta rejeitada",
    );
    return FALLBACK_RESPONSE;
  }

  const response = parsed.data;

  if (violatesHazardousReturnGuardrail(response.answer)) {
    logger.warn(
      { source_document: response.source_document },
      "response-validator: guardrail carga-perigosa+devolução violado, resposta bloqueada",
    );
    return FALLBACK_RESPONSE;
  }

  return response;
}
