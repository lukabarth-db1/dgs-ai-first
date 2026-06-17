# Exercício 2.1 — Configuração e uso real de MCP servers

**Papel:** Desenvolvedor  
**Fase:** Estruturação  
**Entregáveis:** mapeamento de servers, `.mcp/mcp.json` configurado, evidência de execução, análise de riscos

---

## Arquivos deste entregável

| Arquivo | Conteúdo |
|---|---|
| [mapeamento-servidores.md](./mapeamento-servidores.md) | Mapeamento de cada necessidade do projeto para um MCP server, com justificativa de least privilege por server |
| [evidencia-execucao.md](./evidencia-execucao.md) | Evidência das 3 operações requeridas: (a) leitura de doc, (b) recuperação de chunk, (c) leitura do git |
| [analise-riscos.md](./analise-riscos.md) | Dois riscos principais + um adicional, com mitigações concretas |
| [../../.mcp/../../../.mcp/mcp.json](../../../.mcp/mcp.json) | O arquivo de configuração final dos MCP servers |

---

## Decisões de design

### Separação em 5 servers (não 1)

O `.mcp/mcp.json` usa 5 instâncias de servers em vez de um único server `filesystem` com escopo amplo:

```
filesystem       → ./src, ./specs, ./skills, ./prompts, ./tests, ./docs/entregaveis  (leitura/escrita)
filesystem-docs  → ./docs/novatech                                                    (read-only por política)
filesystem-corpus→ ./data/retrieval-corpus                                            (read-only por política)
git              → .                                                                  (read-only por natureza)
memory           → (sem path, grafo em memória)                                       (leitura/escrita)
```

**Motivação:** um único server com escopo `./` exporia toda a árvore do repositório — incluindo `.mcp/mcp.json` (config sensível), `./infra` (templates Bicep), e qualquer arquivo `.env` que um dev criar no futuro. A separação reduz o raio de impacto de um comportamento inesperado do agente.

### Least privilege aplicado

Cada server recebe o mínimo necessário para sua função:

- `filesystem` exclui docs de negócio e corpus para forçar o uso das instâncias isoladas.
- `filesystem-docs` e `filesystem-corpus` são instâncias separadas, não subpastas do server principal — o agente não pode navegar para fora do escopo usando `../`.
- `git` usa `mcp-server-git` que expõe apenas operações de leitura (log, diff, show, blame).
- `memory` não tem acesso a filesystem, eliminando o risco de confusão entre memória persistente e arquivos do projeto.

### Limitação reconhecida: read-only sem enforcement técnico

O server `@modelcontextprotocol/server-filesystem` não possui flag `--readonly` nativa. A proteção de `filesystem-docs` e `filesystem-corpus` é por política (AGENTS.md) + separação de instâncias, não por enforcement técnico do protocol. Ver [analise-riscos.md](./analise-riscos.md) (Risco 2) para as mitigações recomendadas.

---

## Como rodar os servers

### Pré-requisitos
- Node.js 18+ (para `npx`)
- Python + `uvx` (para o server git: `pip install uv` → `uvx` disponível)

### Inicialização automática

Com o `.mcp/mcp.json` configurado, os servers são iniciados automaticamente quando Claude Code é aberto na pasta do projeto:

```bash
cd novatech-assistant
claude  # ou abrir via VS Code com extensão Claude Code
```

### Verificação manual de cada server

```bash
# Testar filesystem (código)
npx -y @modelcontextprotocol/server-filesystem ./src ./specs ./skills ./prompts ./tests ./docs/entregaveis

# Testar filesystem-docs (documentação NovaTech)
npx -y @modelcontextprotocol/server-filesystem ./docs/novatech

# Testar filesystem-corpus (chunks RAG)
npx -y @modelcontextprotocol/server-filesystem ./data/retrieval-corpus

# Testar git
uvx mcp-server-git --repository .

# Testar memory
npx -y @modelcontextprotocol/server-memory
```

Cada comando deve inicializar sem erros e imprimir `MCP server listening on stdio`.

---

## Relação com outros exercícios desta fase

- **Exercício 2.2** (SDD): o agente usa o server `filesystem` para ler `specs/query-endpoint/plan.md` e escrever `tasks.md`.
- **Exercício 2.3** (Skills): o agente usa o server `filesystem` para criar arquivos em `./skills/`.
- **AGENTS.md** (Tech Lead): deve incluir as regras de uso dos servers (quais são read-only, o que não armazenar na memória).
