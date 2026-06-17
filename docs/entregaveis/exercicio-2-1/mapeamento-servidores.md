# Mapeamento de Necessidades → MCP Servers

## Necessidades do projeto e servers atribuídos

| Necessidade | Server | Tipo de acesso | Escopo configurado | Consumidores |
|---|---|---|---|---|
| Código-fonte, specs e skills do repositório | `filesystem` | **Leitura e escrita** | `./src`, `./specs`, `./skills`, `./prompts`, `./tests`, `./docs/entregaveis` | Dev (Copilot, Claude Code), Tech Lead |
| Documentação de negócio da NovaTech | `filesystem-docs` | **Somente leitura** (por política) | `./docs/novatech` | Todos os papéis |
| Corpus de chunks RAG | `filesystem-corpus` | **Somente leitura** (por política) | `./data/retrieval-corpus` | Dev, QA |
| Histórico e branches do repositório | `git` | **Somente leitura** (por natureza) | `.` (raiz do repo) | Dev, Tech Lead |
| Memória persistente de decisões e linguagem ubíqua | `memory` | **Leitura e escrita** | Grafo em memória (sem path) | Todos os papéis |

---

## Detalhamento por server

### `filesystem` — código e artefatos de desenvolvimento

**O que expõe:** `read_file`, `write_file`, `edit_file`, `create_directory`, `list_directory`, `move_file`, `search_files`

**Quem consome:** desenvolvedores via Copilot e Claude Code. O Tech Lead lê specs para revisar tasks.

**Escopo e justificativa de least privilege:**
- `./src` — código TypeScript de produção; devs precisam ler e escrever para implementar features.
- `./specs` — arquivos `requirements.md`, `plan.md`, `tasks.md`; devs leem para entender o contexto e escrevem o tasks.md durante o exercício 2.2.
- `./skills` — receitas de geração; devs leem para aplicar e podem criar novas skills no exercício 2.3.
- `./prompts` — system prompt versionado; devs e Tech Lead editam.
- `./tests` — fixtures e testes; devs escrevem e leem.
- `./docs/entregaveis` — outputs dos exercícios; devs escrevem os entregáveis.
- **Excluído:** `./docs/novatech` e `./data/retrieval-corpus` — delegados a servers dedicados para forçar o isolamento read-only.
- **Excluído:** `./infra` — templates Bicep; infraestrutura não deve ser modificada por agentes sem gate humano (risco de deploy acidental em fase real).
- **Excluído:** `./.mcp`, `./AGENTS.md`, `package.json` — configurações sensíveis; modificações devem passar por revisão humana.

---

### `filesystem-docs` — documentação de negócio da NovaTech

**O que expõe:** mesmas ferramentas do server filesystem, mas o escopo é restrito a `./docs/novatech`.

**Quem consome:** todos os papéis precisam consultar políticas (POL-001), procedimentos (PROC-042), SLAs e o FAQ para tomar decisões ou escrever prompts/specs.

**Escopo e justificativa de least privilege:**
- Instância isolada com apenas `./docs/novatech` — o agente não consegue navegar para fora dessa pasta.
- Tratado como **read-only por política**: AGENTS.md proíbe explicitamente escrita neste server. Os documentos representam a base documental oficial da NovaTech; modificações acidentais (ex.: agente "corrigindo" um multiplicador de frete) introduziriam inconsistências no corpus sem rastreabilidade.
- Limitação reconhecida: o server filesystem não tem flag `--readonly` nativa; a enforcement é por política + separação de instâncias. Ver [analise-riscos.md](./analise-riscos.md) para mitigação.

---

### `filesystem-corpus` — chunks RAG

**O que expõe:** mesmas ferramentas do server filesystem, escopo restrito a `./data/retrieval-corpus`.

**Quem consome:** devs testam retrieval simulado; QA valida cobertura usando o mapa de chunks × perguntas.

**Escopo e justificativa de least privilege:**
- Instância isolada com apenas `./data/retrieval-corpus`.
- Tratado como **read-only por política** pelo mesmo motivo dos docs: os chunks são a fonte de verdade do retrieval; alterações deveriam ser produto do pipeline de ingestão, não de edição manual por agentes.
- A separação física entre `filesystem-docs` e `filesystem-corpus` reflete a distinção entre o documento-fonte (docs) e o artefato de indexação (corpus) — útil para rastrear inconsistências.

---

### `git` — histórico do repositório

**O que expõe:** `git_log`, `git_diff`, `git_show`, `git_blame`, `git_status`, `git_branches` (operações de leitura). O server `mcp-server-git` não expõe `git_commit`, `git_push` ou operações destrutivas por padrão.

**Quem consome:** devs consultam o histórico para entender decisões passadas; Tech Lead verifica branches.

**Escopo e justificativa de least privilege:**
- Escopo: repositório local (`.`). Não há remote configurado nesta fase, então não há risco de push acidental.
- Somente leitura por natureza: o server expõe apenas comandos `git read` — a natureza do protocol protege contra commits via MCP.
- Não expõe branches remotos (não existem), nem credenciais de acesso.

---

### `memory` — memória persistente

**O que expõe:** `create_entities`, `create_relations`, `search_nodes`, `read_graph`, `add_observations`, `delete_entities`. Armazenamento em grafo de entidades e relações.

**Quem consome:** todos os papéis. Casos de uso principais:
- **Tech Lead / Dev:** armazenar decisões arquiteturais (ADRs) que o agente deve lembrar entre sessões (ex.: "usar Azure Functions v4", "exponential backoff em todas as chamadas Azure").
- **Product Specialist:** registrar termos da linguagem ubíqua (ex.: "CT-e = Conhecimento de Transporte Eletrônico", "tier Gold = contrato > R$ 500k/ano").
- **QA:** marcar cenários de risco identificados para referência futura.

**Escopo e justificativa de least privilege:**
- Sem acesso a filesystem — o grafo é mantido em memória pelo processo do server; não lê nem escreve arquivos do repositório.
- O server não tem acesso à rede; não vaza dados para fora do ambiente local.
