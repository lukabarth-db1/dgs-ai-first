# Exercício 2.3 — Estratégia de Skills do Projeto

**Papel:** Desenvolvedor  
**Fase:** Estruturação

---

## Arquivos deste entregável

| Arquivo | Conteúdo |
|---|---|
| [arvore-skills.md](./arvore-skills.md) | Árvore completa de 13 skills com nome, frase de ativação, criador, consumidores e frequência |
| [../../skills/foundation/typescript-conventions.md](../../skills/foundation/typescript-conventions.md) | SKILL.md Foundation implementada: contexto, 9 regras com DO/DON'T, 5 anti-padrões do Copilot |

---

## Decisões de design da árvore

### Por que 13 skills e não menos?

O projeto produz repetidamente 5 tipos de artefato (endpoints RAG, testes de integração, componentes React, ADRs, specs SDD) e tem 4 convenções globais (TypeScript, erros, logging, config). Uma skill por tipo de artefato é o mínimo para gerar output consistente — skills mais granulares do que isso criariam overhead sem benefício; skills mais amplas (ex.: "toda a camada backend") seriam tão genéricas que o agente ignoraria.

### Por que `typescript-conventions` é a skill Foundation mais importante?

É a única que não depende de nenhuma outra e da qual todas as demais dependem. Os 3 problemas identificados na revisão crítica do exercício 2.2 (`console.log`, `error.format()` exposto, falta de correlação de logs) são todos cobertos por anti-padrões desta skill. Sem ela como base, cada agente interpreta "TypeScript do projeto" de forma diferente — especialmente o Copilot, que tende a gerar `any`, `console.log` e `interface` manuais por padrão.

### Hierarquia Foundation → Domain → Artifact na prática

Quando um dev aciona `create-rag-endpoint` (A-01), o agente lê:
1. `typescript-conventions` (F-01) — como escrever o código
2. `error-handling` (F-02) — como lançar e capturar erros
3. `logging-standards` (F-03) — pino em vez de console
4. `azure-functions-endpoint` (D-01) — estrutura do handler
5. `azure-ai-search-integration` (D-02) — cliente de busca vetorial
6. `create-rag-endpoint` (A-01) — a receita completa

Sem a hierarquia, a A-01 precisaria repetir todas essas regras internamente — e quando as convenções mudassem, seria necessário atualizar todas as skills de Artifact em vez de apenas a Foundation.

### Skills que nenhum papel criaria sem este exercício

- **`create-adr`** (A-04) e **`create-spec`** (A-05) são criadas pelo Tech Lead e Product Specialist respectivamente — não por devs. Sem mapeamento explícito de criação, essas skills nunca seriam criadas e os artefatos de documentação seriam inconsistentes entre módulos.
- **`testing-patterns`** (D-04) é co-criada por QA e Tech Lead — se o Tech Lead criasse sozinho, ignoraria nuances de como o QA quer os testes organizados para análise de cobertura.
