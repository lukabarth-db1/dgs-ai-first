# Árvore de Skills — NovaTech Assistant

> Skills são artefatos `.md` que instruem agentes de IA (Copilot, Claude Code) sobre como gerar artefatos do projeto de forma consistente.
> Hierarquia: **Foundation** (convenções globais) → **Domain** (padrões por camada) → **Artifact** (receitas de geração).

---

## Foundation — convenções globais

Toda geração de código ou artefato começa aqui. Skills de Domain e Artifact importam as Foundation como base.

| ID | Arquivo | Frase de ativação | Cria | Consome | Frequência |
|---|---|---|---|---|---|
| F-01 | `foundation/typescript-conventions.md` | "Escreva código TypeScript seguindo as convenções do projeto" | Tech Lead | Dev (Copilot, Claude Code), Tech Lead | **Alta** — toda geração de código TS |
| F-02 | `foundation/error-handling.md` | "Adicione tratamento de erros a este [handler/serviço]" | Tech Lead | Dev (Copilot, Claude Code) | **Alta** — todo módulo com I/O externo |
| F-03 | `foundation/logging-standards.md` | "Adicione logging estruturado a este módulo" | Tech Lead | Dev (Copilot, Claude Code) | **Alta** — todo handler e serviço |
| F-04 | `foundation/env-config.md` | "Configure as variáveis de ambiente deste módulo com Zod" | Tech Lead | Dev (Copilot, Claude Code) | **Média** — um por módulo novo |

---

## Domain — padrões por camada

Cobrem as 4 camadas do projeto: Functions, Integração Azure, Frontend, Testes. Referenciam Foundation.

| ID | Arquivo | Frase de ativação | Cria | Consome | Frequência |
|---|---|---|---|---|---|
| D-01 | `domain/azure-functions-endpoint.md` | "Crie/estruture um endpoint Azure Functions para [funcionalidade]" | Tech Lead, Dev Sênior | Dev (Copilot, Claude Code) | **Alta** — 5+ endpoints no projeto |
| D-02 | `domain/azure-ai-search-integration.md` | "Integre busca vetorial com Azure AI Search neste serviço" | Dev Sênior | Dev (Copilot, Claude Code) | **Média** — pipeline de ingestão e query endpoint |
| D-03 | `domain/react-component.md` | "Crie um componente React para o painel web" | Dev Pleno, Dev Sênior | Dev (Copilot, Claude Code) | **Média** — 5-8 componentes no painel |
| D-04 | `domain/testing-patterns.md` | "Escreva testes para este módulo com vitest" | QA, Tech Lead | Dev (Copilot, Claude Code), QA (Claude) | **Alta** — 1+ teste por task implementada |

---

## Artifact — receitas de geração

Cada skill de Artifact combina Foundation + uma ou mais Domain para gerar um artefato completo do início ao fim.

| ID | Arquivo | Frase de ativação | Cria | Consome | Frequência |
|---|---|---|---|---|---|
| A-01 | `artifact/create-rag-endpoint.md` | "Crie um novo endpoint com o pipeline RAG completo (embed → search → prompt → complete)" | Tech Lead, Dev Sênior | Dev (Copilot, Claude Code) | **Média** — 3-4 endpoints RAG no projeto |
| A-02 | `artifact/create-integration-test.md` | "Crie um teste de integração para o endpoint [nome]" | QA, Dev Sênior | Dev (Copilot, Claude Code), QA (Claude) | **Alta** — 1 por endpoint implementado |
| A-03 | `artifact/create-react-card.md` | "Crie um card React para exibir [resposta do assistente / formulário de feedback]" | Dev Pleno, Product Specialist (orienta design) | Dev (Copilot, Claude Code) | **Baixa** — 2-3 cards no projeto |
| A-04 | `artifact/create-adr.md` | "Documente esta decisão arquitetural como ADR" | Tech Lead | Tech Lead (Claude), Delivery Manager (Claude Cowork) | **Baixa** — episódica, conforme surgem decisões |
| A-05 | `artifact/create-spec.md` | "Crie os artefatos SDD (requirements → plan → tasks) para a feature [nome]" | Product Specialist | Product Specialist (Claude Design), Tech Lead (Claude) | **Média** — 1 por módulo (≈5 no projeto) |

---

## Mapa de dependências

```
F-01 typescript-conventions ←──────────────── base de tudo
  │
  ├── F-02 error-handling
  ├── F-03 logging-standards
  ├── F-04 env-config
  │
  ├── D-01 azure-functions-endpoint  (F-01, F-02, F-03)
  │     └── A-01 create-rag-endpoint  (D-01, D-02, F-02, F-03)
  │           └── A-02 create-integration-test  (A-01, D-04)
  │
  ├── D-02 azure-ai-search-integration  (F-01, F-03)
  │
  ├── D-03 react-component  (F-01)
  │     └── A-03 create-react-card  (D-03)
  │
  ├── D-04 testing-patterns  (F-01)
  │     └── A-02 create-integration-test  (D-04, A-01)
  │
  └── (sem dependência de domain)
        ├── A-04 create-adr
        └── A-05 create-spec
```

---

## Atribuição por papel

| Papel | Skills que cria | Skills que consome |
|---|---|---|
| **Tech Lead** | F-01, F-02, F-03, F-04, D-01, A-01, A-04 | Todas (revisão) |
| **Dev Sênior** | D-02, D-04 (co-cria), A-01 (co-cria), A-02 (co-cria) | F-01..F-04, D-01, D-02, D-04, A-01, A-02 |
| **Dev Pleno** | D-03 (co-cria), A-03 (co-cria) | F-01..F-04, D-01, D-03, A-01, A-02, A-03 |
| **QA** | D-04 (co-cria), A-02 (co-cria) | A-02, D-04 via Claude Cowork |
| **Product Specialist** | A-05 | A-04, A-05 via Claude Design |
| **Delivery Manager** | — | A-04, A-05 via Claude Cowork (leitura) |

---

## Skill prioritária para implementação imediata

**F-01 `typescript-conventions`** — é a base de todas as demais. Sem ela, cada desenvolvedor recebe output diferente do Copilot para o mesmo tipo de artefato. As issues identificadas na revisão crítica do exercício 2.2 (uso de `console.log`, exposição de erros Zod, falta de correlação de logs) são exatamente o tipo de problema que essa skill previne.

Arquivo implementado: [`skills/foundation/typescript-conventions.md`](../../skills/foundation/typescript-conventions.md)
