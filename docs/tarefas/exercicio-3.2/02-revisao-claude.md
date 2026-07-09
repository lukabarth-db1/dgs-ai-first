# Exercício 3.2 — Segunda revisão (Claude) e comparação

## Segunda revisão, independente

| # | Trecho | Classificação | Descrição |
|---|--------|----------------|-----------|
| 1 | `(await request.json()) as any` | Violação AGENTS.md | Sem Zod, sem tipagem real — `strict mode` do TypeScript é contornado pelo cast. |
| 2 | `console.log(...)` | Violação AGENTS.md | Deveria usar pino. |
| 3 | `require("@azure/cosmos")` dentro da função | Violação AGENTS.md | Import dinâmico; deveria ser estático no topo. |
| 4 | `attendantEmail` incluído no objeto logado | Problema de segurança | Dado pessoal do atendente exposto em log. |
| 5 | `CosmosClient` instanciado a cada invocação do handler | Bug / confiabilidade | Deveria ser criado uma vez no escopo do módulo e reutilizado entre invocações; recriar a cada request é o padrão mais comum de esgotamento de conexões em Azure Functions sob carga. |
| 6 | Nenhum tratamento de erro em `container.items.create` | Bug | Falha na escrita não é capturada; a resposta ao cliente vira um 500 não controlado e sem log estruturado do erro. |
| 7 | Ausência de resposta de erro (400) para payload inválido | Bug | Como não há validação, não existe caminho de retorno 400 — toda entrada é tratada como válida até estourar em algum ponto downstream. |

## Comparação com a análise própria

| Achado | Análise própria | Revisão (Claude) | Convergência |
|--------|:---:|:---:|---|
| `as any` sem Zod | Sim | Sim | Concordam |
| `console.log` | Sim | Sim | Concordam |
| `require` dinâmico | Sim | Sim | Concordam |
| `attendantEmail` logado | Sim | Sim | Concordam |
| Falta de validação de `rating` | Sim | Não explícito | Análise própria pegou algo que a segunda revisão não destacou separadamente (ficou implícito no ponto 1) |
| `container.items.create` sem try/catch | Sim | Sim | Concordam |
| `CosmosClient` recriado por request | Sim | Sim (mais enfatizado) | Concordam, mas a segunda revisão explicou o mecanismo de risco (esgotamento de conexões) com mais detalhe |
| Ausência de resposta 400 dedicada | Não | Sim | Achado exclusivo da segunda revisão |

**Honestamente, não foi uma lista idêntica.** Os 4 problemas centrais exigidos
pelo exercício foram identificados nas duas passadas — não é surpresa, são
violações objetivas e diretas do AGENTS.md. As diferenças aparecem nos bugs
"secundários": a análise própria detalhou a falta de validação de `rating`
como item separado, enquanto a segunda revisão foi mais explícita sobre por
que instanciar o `CosmosClient` por request é arriscado (esgotamento de
conexões) e apontou a ausência de um caminho de erro 400 como lacuna própria,
não apenas consequência do problema 1.

## Conclusão

Nenhuma das duas revisões deveria ser tratada como suficiente isoladamente:
a análise própria fixou os pontos de conformidade com o AGENTS.md primeiro
(sem viés de uma ferramenta), e a segunda passada acrescentou profundidade
em confiabilidade/infra que não estava no escopo literal do AGENTS.md
resumido. O código reescrito em [`handler.ts`](./handler.ts) corrige todos os
itens das duas listas.
