# Exercício 3.2 — Análise própria (antes da segunda revisão)

Revisão do módulo `feedback-handler.ts` gerado pelo Copilot, feita antes de
qualquer segunda opinião, contra o `AGENTS.md` do projeto (TypeScript strict
mode, Zod para validação, pino para log, nunca logar dados pessoais, imports
estáticos).

## Problemas identificados

| # | Trecho | Classificação | Descrição |
|---|--------|----------------|-----------|
| 1 | `const body = (await request.json()) as any;` | Violação AGENTS.md | Faz cast direto para `any` em vez de validar o payload com Zod. Qualquer campo ausente ou malformado (`rating` como string, `queryId` undefined) passa direto para o Cosmos DB sem checagem. |
| 2 | `console.log("Feedback recebido:", JSON.stringify(feedback));` | Violação AGENTS.md | Projeto exige pino, não `console.log`. |
| 3 | `const { CosmosClient } = require("@azure/cosmos");` | Violação AGENTS.md | `require` dinâmico dentro da função; deveria ser import estático no topo do arquivo. |
| 4 | `attendantEmail` dentro do objeto `feedback` que é logado no item 2 | Problema de segurança / privacidade | `attendantEmail` é dado pessoal do atendente. O log é enviado para `console`, que tipicamente tem retenção e nível de acesso diferentes (e mais amplos) do banco de dados — expõe PII fora do sistema que deveria guardá-la. |
| 5 (bug) | `rating: body.rating` | Bug potencial | Sem validação de tipo/faixa — aceita qualquer valor (string, número fora de 1–5, `null`), o que pode quebrar dashboards e relatórios que assumem `rating` numérico entre 1 e 5. |
| 6 (bug) | `await container.items.create(feedback);` sem `try/catch` | Bug potencial | Se a escrita no Cosmos falhar (timeout, throttling, conexão), a exception sobe sem tratamento — a function retorna erro genérico 500 do runtime em vez de uma resposta controlada, e a falha não é logada com contexto. |
| 7 (bug) | `CosmosClient` instanciado a cada chamada, dentro do handler | Bug potencial / eficiência | Cria um client novo (com abertura de conexão) em toda invocação da function, em vez de reaproveitar uma instância no escopo do módulo — desperdício de recursos e risco de esgotar conexões sob carga. |

## Observações

- Os 4 problemas exigidos pelo exercício (`as any` sem Zod, `console.log`,
  `require` dinâmico, `attendantEmail` logado) foram todos identificados
  nesta primeira passada, antes de consultar qualquer segunda opinião.
- Os itens 5–7 são achados adicionais (bugs potenciais/eficiência) que não
  são violações diretas do texto resumido do AGENTS.md, mas afetam a
  robustez do módulo.
