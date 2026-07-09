// src/functions/feedback/handler.ts
//
// Reescrita seguindo o AGENTS.md do projeto: TypeScript strict mode, Zod
// para validação de input, pino para logging (nunca console.log), nunca
// logar dados pessoais, imports estáticos no topo (nunca require dinâmico).

import { app, HttpRequest, HttpResponseInit } from "@azure/functions";
import { CosmosClient } from "@azure/cosmos";
import { z } from "zod";
import { logger } from "../../shared/logger";

const FeedbackInputSchema = z.object({
  queryId: z.string().min(1),
  rating: z.number().int().min(1).max(5),
  comment: z.string().max(2000).optional(),
  attendantEmail: z.string().email(),
});

type FeedbackInput = z.infer<typeof FeedbackInputSchema>;
type FeedbackRecord = FeedbackInput & { timestamp: string };

// Client e container criados uma única vez no escopo do módulo, não a cada
// invocação — evita reabrir conexões com o Cosmos DB em toda chamada.
const cosmosClient = new CosmosClient(
  process.env.COSMOS_CONNECTION_STRING ?? "",
);
const feedbackContainer = cosmosClient
  .database("novatech")
  .container("feedbacks");

export async function feedbackHandler(
  request: HttpRequest,
): Promise<HttpResponseInit> {
  const body: unknown = await request.json();
  const parsed = FeedbackInputSchema.safeParse(body);

  if (!parsed.success) {
    logger.warn(
      { issues: parsed.error.issues },
      "feedback: payload inválido",
    );
    return { status: 400, body: "Payload de feedback inválido" };
  }

  const feedback: FeedbackRecord = {
    ...parsed.data,
    timestamp: new Date().toISOString(),
  };

  // Nunca logar attendantEmail (dado pessoal) — apenas identificadores
  // não sensíveis do feedback.
  logger.info(
    { queryId: feedback.queryId, rating: feedback.rating },
    "feedback recebido",
  );

  try {
    await feedbackContainer.items.create(feedback);
  } catch (error) {
    logger.error(
      { err: error, queryId: feedback.queryId },
      "feedback: falha ao persistir no Cosmos DB",
    );
    return { status: 500, body: "Não foi possível registrar o feedback" };
  }

  return { status: 200, body: "OK" };
}

app.http("feedback", {
  methods: ["POST"],
  handler: feedbackHandler,
});
