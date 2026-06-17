# Análise de Riscos — MCP Servers em Ambiente Local

## Risco 1 — Escopo amplo no `filesystem` expõe arquivos sensíveis

### Descrição
O server `filesystem` com escopo em `./src` pode expor variáveis de ambiente e segredos se o desenvolvedor criar arquivos `.env`, `.env.local` ou arquivos de credenciais dentro de qualquer subpasta coberta pelo escopo. Como o server `@modelcontextprotocol/server-filesystem` não filtra por nome de arquivo, o agente consegue ler qualquer arquivo dentro das pastas configuradas — incluindo `.env.test`, `*.pem`, `*.key`, `serviceAccountKey.json` ou qualquer outro arquivo que deveria permanecer fora do contexto do LLM.

### Cenário concreto
Developer cria `./src/.env` com `AZURE_OPENAI_API_KEY=sk-...` e `AZURE_SEARCH_ADMIN_KEY=...`. O agente, ao investigar um bug no endpoint de query, chama `read_file` em `./src/.env` e o conteúdo integral das chaves é enviado para o contexto do LLM (e potencialmente logado nos transcripts da sessão).

### Impacto
- Vazamento de chaves de API para o contexto do modelo.
- Se o transcript for compartilhado (ex.: copiar/colar para um colega), os segredos vazam.
- Em fases futuras com remote e CI/CD, o mesmo padrão de config pode resultar em chaves no histórico git.

### Mitigações
1. **`.gitignore` e `.mcpignore` explícitos:** criar `.gitignore` cobrindo `*.env*`, `*.key`, `*.pem`, `**/secrets/`, e um arquivo `.mcpignore` equivalente se o server suportar (alguns servers futuros terão essa feature).
2. **Convenção de pastas:** manter segredos fora de qualquer pasta coberta pelo MCP. A arquitetura do projeto já define `./infra` (Bicep) separado — manter credenciais em `./secrets/` (fora do escopo do server filesystem) ou usar variáveis de ambiente do processo.
3. **Scan pré-sessão:** antes de iniciar o agente, rodar `grep -r "API_KEY\|PASSWORD\|SECRET" ./src ./specs` para garantir que não há segredos hardcoded no escopo.
4. **Revisão de transcripts:** tratar os logs de sessão do Claude Code como artefatos sensíveis — não compartilhar transcripts completos sem revisão.

---

## Risco 2 — `filesystem-docs` e `filesystem-corpus` sem enforcement de read-only

### Descrição
Os servers `filesystem-docs` e `filesystem-corpus` são separados por instância (escopo restrito a `./docs/novatech` e `./data/retrieval-corpus` respectivamente), mas o server `@modelcontextprotocol/server-filesystem` não possui flag `--readonly` nativa. Isso significa que o agente tecnicamente consegue chamar `write_file` ou `edit_file` nessas pastas — a política de somente leitura é enforced apenas por AGENTS.md e pela naming convention do server, não pelo protocolo.

### Cenário concreto
O agente está ajudando o Tech Lead a revisar a POL-001. Durante a análise, o agente identifica um "erro" de formatação e, sem pedir confirmação, chama `edit_file` em `./docs/novatech/POL-001-politica-devolucao.md` para "corrigir" o arquivo. A modificação altera o texto da política original sem registro de auditoria, e o corpus de chunks passa a estar dessincronizado com o documento-fonte.

### Impacto
- Documentos de negócio alterados sem aprovação humana nem rastreabilidade.
- Corpus de chunks dessincronizado com a fonte (chunks antigos no índice, doc novo no filesystem).
- Em fase de produção, equivalente a alterar documentos regulatórios/contratuais sem processo formal.

### Mitigações
1. **AGENTS.md com regra explícita:** adicionar guardrail no AGENTS.md com a regra: `"Nunca use write_file ou edit_file via filesystem-docs ou filesystem-corpus. Esses servers são estritamente de leitura. Se precisar atualizar documentação de negócio, proponha a mudança no chat e aguarde aprovação humana."` O agente respeita guardrails de AGENTS.md nas ferramentas de escrita.
2. **Wrapper read-only (mitigação técnica):** criar um wrapper shell que só expõe as ferramentas de leitura do servidor filesystem (`read_file`, `list_directory`, `get_file_info`, `search_files`) e bloqueia as de escrita. Isso transforma a política em enforcement técnico.
3. **Permissões de filesystem do SO:** configurar as pastas `./docs/novatech` e `./data/retrieval-corpus` como somente-leitura no sistema operacional (`chmod 444` no Linux/Mac, `icacls` no Windows) para o usuário que executa o processo do MCP server. O server não consegue escrever porque o SO recusa.
4. **Revisão de diff antes de commit:** mesmo que uma escrita passe, o `git diff` antes de qualquer commit vai expor a mudança. A prática de revisão de diff é uma última linha de defesa.

---

## Risco 3 — `memory` server acumula dados sensíveis entre sessões

### Descrição (risco adicional)
O server `memory` persiste um grafo de entidades entre sessões. Se o agente armazenar informações sensíveis na memória (ex.: uma chave de API mencionada no chat, dados pessoais de clientes usados em testes), esses dados ficam persistidos e são reinjetados em contextos futuros — potencialmente para usuários diferentes que iniciarem uma nova sessão com o mesmo perfil.

### Mitigação
- Definir em AGENTS.md que a memória é exclusiva para termos de domínio, decisões arquiteturais e linguagem ubíqua. Proibir explicitamente o armazenamento de credenciais, IDs de clientes ou qualquer dado que seria sensível em produção.
- Documentar o caminho do arquivo de persistência do grafo (tipicamente `~/.mcp-memory/`) e incluir esse caminho no `.gitignore` global do desenvolvedor.

---

## Tabela resumo

| Risco | Probabilidade | Impacto | Mitigação principal |
|---|---|---|---|
| Secrets expostos via escopo amplo do filesystem | Média | Alto | `.gitignore`/`.mcpignore` + convenção de pastas fora do escopo MCP |
| Escrita acidental em docs/corpus sem enforcement técnico | Baixa | Alto | AGENTS.md guardrail + permissões SO + revisão de diff |
| Dados sensíveis acumulados no memory server | Baixa | Médio | AGENTS.md proibindo dados sensíveis na memória |
