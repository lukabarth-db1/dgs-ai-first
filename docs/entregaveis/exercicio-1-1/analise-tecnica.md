# Exercício 1.1 — Análise de Viabilidade Técnica com Fundamentos de LLM e Engenharia de Contexto

**Projeto:** Assistente de IA para atendimento NovaTech  
**Autor:** Desenvolvedor (Trilha AI First — DB1)  
**Data:** 2026-06-03  
**Versão:** 2.0 (revisada após iteração com Claude)

---

## Histórico de Iteração

| Versão | Descrição |
|--------|-----------|
| v1.0 | Análise inicial produzida pelo desenvolvedor |
| v1.0-review | Revisão do Claude: pontos fracos e riscos não considerados |
| v2.0 | Análise final com feedback incorporado |

---

# VERSÃO 1.0 — Análise Inicial

---

## 1. Análise por Tipo de Fonte

### 1.1 PDFs com tabelas complexas (15+ colunas)

**Desafio para o pipeline de RAG:**
Tabelas em PDFs são armazenadas como grids de pixels, não como texto estruturado. Bibliotecas de extração como `pdfplumber` e `PyMuPDF` falham sistematicamente em:
- Associar células ao cabeçalho correto quando há mesclagem de colunas
- Preservar a relação linha-coluna em tabelas com 15+ colunas (quebra de linha dentro de células)
- Reconstruir tabelas que se estendem por mais de uma página

**Impacto na qualidade das respostas:**
Uma tabela de multiplicadores de frete extraída incorretamente entrega ao LLM dados embaralhados. O modelo pode associar o multiplicador da Região Sul ao destino Norte, gerando cotações com erro silencioso — o atendente não percebe, o cliente recebe o valor errado.

**Estratégia de tratamento:**
- Usar extração especializada: **Camelot** (lattice mode para tabelas com bordas) ou **Azure Form Recognizer** para tabelas mais complexas
- Converter tabelas para formato Markdown estruturado antes do chunking
- Estratégia de chunking específica para tabelas: **uma linha por chunk**, com os cabeçalhos das colunas repetidos em cada chunk (ex: `"Tabela PROC-042-v2 | Região: Norte | Multiplicador: 1.8"`)
- Nunca cortar um chunk no meio de uma linha de tabela

### 1.2 PDFs escaneados (OCR necessário)

**Desafio:**
Documentos escaneados são imagens — não há texto extraível diretamente. OCR introduz:
- Erros de reconhecimento em caracteres similares: "1.8" lido como "l.8" ou "18"
- Perda de formatação estrutural: marcadores de lista, numeração, negrito
- Ruído de elementos visuais: carimbos, marcas d'água, anotações manuscritas
- Ausência de mecanismo nativo para sinalizar "esta extração é confiável"

**Impacto:**
Um "NÃO" perdido por OCR (ex: "NÃO são elegíveis para devolução") inverte o significado de uma cláusula da política. Erros em valores numéricos (multiplicadores, prazos) se propagam silenciosamente — o LLM usa o valor incorreto sem saber que é um erro de OCR.

**Estratégia:**
- Usar OCR de alta qualidade: **Azure Cognitive Services Document Intelligence** (em vez de Tesseract básico)
- Implementar threshold de confiança: chunks com confiança média abaixo de 85% devem ser flagados para revisão manual e excluídos do índice ativo até validação
- Adicionar metadado `"origem": "ocr"` e `"confianca_ocr": 0.87` a cada chunk extraído de documento escaneado
- Pipeline de validação específico para valores numéricos: regex sobre os chunks OCR para identificar padrões de multiplicadores/prazos e checagem cruzada contra dicionário de valores conhecidos

### 1.3 Wiki Confluence com links internos e macros customizadas

**Desafio:**
O Confluence exporta conteúdo via API em HTML que inclui:
- Links internos referenciando páginas por ID (`[pageId:12345]`) — perdem o contexto quando extraídos isoladamente
- Macros que renderizam conteúdo server-side (`{jira-issue}`, `{excerpt-include}`, `{expand}`) — aparecem como markup bruto na extração
- Include macros que puxam conteúdo de outras páginas — o texto incluído não está no HTML da página pai

**Impacto:**
Um procedimento que diz "siga os passos em [PROC-042]" sem resolver o link entrega ao LLM uma instrução incompleta. O modelo pode responder "siga os passos em [PROC-042]" — inútil para o atendente. Macros não resolvidas aparecem como texto sem sentido que ocupa espaço no chunk e polui o contexto.

**Estratégia:**
- Exportar via API do Confluence com resolução server-side das macros include antes da extração
- Substituir links internos por texto inline com o título da página destino: `"ver PROC-042 — Procedimento de Cálculo de Frete Especial (disponível no SharePoint)"`
- Macros não resolvíveis: substituir por marcador `[CONTEÚDO DINÂMICO — CONSULTAR CONFLUENCE]` (não omitir silenciosamente)
- Adicionar metadado de grafo: `"paginas_referenciadas"` para possível graph-based retrieval no futuro

### 1.4 Planilhas com fórmulas interdependentes

**Desafio:**
Planilhas são documentos computacionais, não narrativos. Os problemas centrais são:
- Fórmulas referenciam outras células: `=B2*1.3` — extrair a fórmula é inútil; é preciso o valor calculado
- Referências cruzadas entre abas: `=SOMA(Tabela!A1:A10)` — processar abas isoladamente quebra o cálculo
- Estrutura semântica dependente de headers: a coluna "Multiplicador" só faz sentido com o header da linha "Região: Sul"
- Planilhas atualizadas mensalmente: valores estáticos no índice ficam desatualizados

**Impacto:**
Extrair a fórmula `=D5*G3` não diz nada ao LLM. Extrair o valor computado sem o header diz "1.3" sem contexto. Planilha indexada em janeiro com tabela de frete de dezembro gera cotações erradas para o mês vigente.

**Estratégia:**
- Exportar **valores calculados** (não fórmulas): usar `openpyxl` com `data_only=True` no Python
- Serializar para texto estruturado linha por linha, com headers inline: `"Tabela Frete Base | Mês: Março 2024 | Produto: Carga Geral | Região: Sul | Valor: R$ 4,50/kg | Peso mínimo: 0kg"`
- Uma linha da planilha = um chunk autossuficiente (com contexto suficiente para ser entendido sem as linhas vizinhas)
- Pipeline de **re-ingestão mensal automática** sincronizado com o ciclo de atualização das planilhas: ao detectar arquivo modificado, excluir chunks antigos do vector store e reindexar

---

## 2. Estimativa do Tamanho da Base em Tokens

Regra utilizada: **1 token ≈ 0,75 palavras** (portanto, tokens = palavras ÷ 0,75)

### 2.1 PDFs (~800 documentos, média de 10 páginas)

- Total de páginas: 800 × 10 = **8.000 páginas**
- Estimativa de palavras/página: 400 palavras (mix de texto denso, tabelas convertidas, espaços de figuras)
- Total de palavras: 8.000 × 400 = 3.200.000 palavras
- **Tokens: 3.200.000 ÷ 0,75 ≈ 4,3M tokens**

### 2.2 Wiki Confluence (~400 páginas, média de 1.500 palavras)

- Total de palavras: 400 × 1.500 = 600.000 palavras
- **Tokens: 600.000 ÷ 0,75 = 0,8M tokens**

### 2.3 Planilhas (~50 arquivos)

- Estimativa: 50 planilhas × 15.000 palavras equivalentes (após serialização)
- Total de palavras: 750.000 palavras
- **Tokens: 750.000 ÷ 0,75 ≈ 1,0M tokens**

### 2.4 Resumo

| Fonte | Palavras estimadas | Tokens estimados |
|-------|-------------------|-----------------|
| PDFs (800 docs × 10 pág) | ~3.200.000 | ~4,3M |
| Wiki Confluence (400 pág) | ~600.000 | ~0,8M |
| Planilhas (50 arquivos) | ~750.000 | ~1,0M |
| **Total** | **~4.550.000** | **~6,1M tokens** |

**Conclusão:** a base total (~6,1M tokens) é aproximadamente **47 vezes maior** que a janela de contexto do GPT-4o (128K). Um pipeline de RAG não é uma otimização — é uma **necessidade arquitetural**. Não existe opção de "carregar tudo no contexto".

---

## 3. Análise de Orçamento de Contexto

### 3.1 Decomposição da janela de contexto (GPT-4o, 128K tokens)

| Componente | Tokens estimados | Tipo |
|------------|-----------------|------|
| System prompt + guardrails | ~2.000 | Estático |
| Histórico de conversa (últimas 5 trocas) | ~1.500 | Dinâmico |
| Pergunta do usuário | ~100 | Dinâmico |
| Buffer para output do modelo | ~1.000 | Reserva |
| **Disponível para chunks** | **~123.400** | Dinâmico |

### 3.2 Capacidade técnica vs. limite prático

Com chunks de ~500 tokens:
- **Capacidade máxima técnica:** 123.400 ÷ 500 ≈ **246 chunks** por query
- **Limite prático recomendado:** **5 a 10 chunks**

### 3.3 Por que não usar os 246 chunks disponíveis?

**Efeito "Lost in the Middle":**
LLMs prestam atenção desproporcionalmente ao início e ao final do contexto. Em contextos com mais de 20 chunks (~10.000 tokens), chunks posicionados no meio são efetivamente subutilizados — o modelo os "esquece" ao gerar a resposta. Para perguntas factuais precisas (prazo, multiplicador, SLA), isso é crítico: a informação correta pode estar no chunk 12 de 20 e ser ignorada.

**Precisão vs. ruído:**
Com 246 chunks, a probabilidade de incluir um chunk irrelevante — ou contraditório — é alta. No caso da NovaTech, o pipeline poderia recuperar simultaneamente chunks do PROC-042 v1 e v2 (com multiplicadores diferentes). Com muitos chunks, o modelo pode tentar "reconciliar" os dois valores e gerar uma média — incorreta.

**Custo e latência:**
Processar 246 × 500 = 123.000 tokens de contexto aumenta drasticamente o custo por query e a latência de resposta. Para atendimento em tempo real (objetivo: reduzir de 12 para menos de 2 minutos), isso é inaceitável.

### 3.4 Impacto na estratégia de retrieval

O orçamento de 5–10 chunks exige:
- **Retrieval de alta precisão:** não basta recuperar chunks "relacionados" — eles precisam ser os mais relevantes
- **Reranking pós-retrieval:** recuperar 20–30 candidatos inicialmente via similaridade vetorial, depois reranquear com um modelo cross-encoder mais preciso e selecionar os top 5–8
- **Filtros por metadados antes do ranking semântico:** perguntas sobre frete → filtrar por `fonte: PROC-042-v2` antes do embedding search; perguntas sobre SLA → filtrar por `fonte: SLA-2024`

---

## 4. Estratégia de Chunking Recomendada

### 4.1 Tipo de perguntas esperadas

As perguntas dos atendentes serão majoritariamente **factuais e de consulta pontual**:
- "Qual o prazo de devolução para carga perigosa?"
- "Quanto custa o frete para 600kg para Manaus?"
- "Qual o SLA de resolução para cliente Gold?"
- "O que fazer quando o lacre chegou violado?"

Essas perguntas precisam de **respostas curtas e precisas** — uma seção de política, uma linha de tabela, um procedimento de 3 passos. Não precisam de 50 páginas de contexto.

### 4.2 Estratégia por tipo de documento

**Documentos estruturados (POL, PROC):**
- Chunk por **seção** (nível de heading H2/H3)
- Cada chunk deve incluir: título do documento, número/versão, título da seção, conteúdo da seção
- Tamanho alvo: 300–500 tokens por chunk
- Overlap: 50 tokens com a seção adjacente (para preservar transições como "conforme definido na seção anterior")

**Tabelas (SLA, multiplicadores):**
- Chunk por **linha de tabela**, com cabeçalho inline em cada chunk
- Exemplo: `"SLA-2024 v2024.1 | Tier: Gold | Resposta geral: 2h úteis | Resolução geral: 24h úteis | Resposta crítico: 30min | Resolução crítico: 4h"`
- Adicionar chunk-pai com a tabela completa em formato compacto (para queries de comparação entre tiers)

**FAQ e documentos narrativos:**
- Chunk por **par pergunta-resposta** — cada Q&A é autossuficiente
- Para parágrafos isolados: chunk por parágrafo com overlap de 1 frase (~ 30 tokens)

**Planilhas:**
- Chunk por **linha ou grupo semântico** de linhas com contexto inline

### 4.3 Mitigação do "Lost in the Middle"

1. **Reranking:** recuperar 20 candidatos, reranquear com cross-encoder, inserir os top 5 no início do prompt (posição de máxima atenção)
2. **Limite padrão de 5 chunks** — aumentar para 10 apenas quando a query requer comparação explícita entre documentos ("qual a diferença entre Gold e Silver?")
3. **Filtros por metadados:** reduzir o espaço de busca antes do ranking semântico para evitar chunks de documentos irrelevantes

---

# REVISÃO DO CLAUDE — Pontos Fracos Identificados na v1.0

*Simulação da iteração: o desenvolvedor submeteu a análise v1.0 ao Claude com a instrução "identifique pontos fracos, estimativas otimistas demais e riscos não considerados". O feedback abaixo é o retorno do Claude.*

---

**Ponto fraco 1 — Estimativa de tokens potencialmente subestimada:**
A estimativa de 400 palavras/página para PDFs pode ser conservadora para documentos técnicos de logística. Manuais de procedimento operacional tendem a ser densos (500–600 palavras/página), e tabelas convertidas para texto Markdown são verbosas (cada linha pode gerar 80–120 palavras quando headers são repetidos). Além disso, os 800 PDFs incluem documentos escaneados que, após OCR, geram texto com ruído adicional. A estimativa de 6,1M tokens pode ser 30–50% baixa — o intervalo realista é 8–12M tokens.

**Ponto fraco 2 — Estimativa de planilhas vaga:**
"15.000 palavras por planilha" foi estimado sem base concreta. Planilhas financeiras/operacionais da NovaTech (tabelas de frete base atualizadas mensalmente) provavelmente têm centenas de rotas × produtos × faixas de peso. Uma planilha com 500 linhas × 10 colunas serializada com headers inline gera facilmente 50.000–80.000 palavras. Com 50 planilhas nessa faixa, o total pode ser 3–4M tokens apenas delas — não 1M.

**Ponto fraco 3 — Risco de conflito de versões não endereçado:**
A análise menciona que PROC-042 v1 e v2 coexistem no SharePoint sem hierarquia clara, mas não propõe como o pipeline de RAG tratará isso. Se ambas as versões forem indexadas, uma query sobre multiplicadores pode recuperar chunks das duas versões simultaneamente, e o LLM pode usar o valor errado (ou tentar reconciliar os dois — gerando um terceiro valor incorreto). Este é o risco mais crítico para a qualidade das respostas e precisa de uma estratégia explícita.

**Ponto fraco 4 — Ausência de estratégia de atualização incremental:**
A análise menciona re-ingestão mensal para planilhas, mas não trata a atualização de PDFs e wiki. Documentos no SharePoint são atualizados por 3 áreas diferentes sem processo unificado. Sem uma estratégia de detecção de mudanças e re-indexação incremental, o índice envelhece e as respostas ficam desatualizadas. Isso é especialmente crítico porque a NovaTech identificou documentos que se contradizem entre versões — o pipeline pode estar indexando a versão obsoleta.

**Ponto fraco 5 — Estratégia de chunk-duplicado problemática:**
A sugestão de "duplicar o chunk mais crítico no início e no final do contexto" desperdiça espaço do orçamento de atenção. Com 5 chunks disponíveis, usar 2 slots para o mesmo chunk reduz para 4 chunks únicos — um custo alto. Reranking eficiente é preferível: garante que o chunk mais relevante fique no início sem duplicação.

**Ponto fraco 6 — Falta de análise de cold start e tempo de indexação:**
Não foi estimado o tempo de indexação inicial. Com ~6–12M tokens de base, a geração de embeddings leva horas. Durante esse período, o sistema não está disponível. Para um projeto com 3 meses de prazo (discovery + dev + go-live), isso impacta o cronograma de testes.

---

# VERSÃO 2.0 — Análise Revisada (com feedback incorporado)

*As seções abaixo substituem ou complementam as equivalentes da v1.0.*

---

## 2. Estimativa do Tamanho da Base em Tokens (REVISADA)

### 2.1 PDFs (~800 documentos, média de 10 páginas) — revisado

- Total de páginas: 800 × 10 = **8.000 páginas**
- Estimativa revisada: **500 palavras/página** (documentos técnicos de logística são densos; tabelas convertidas para Markdown inflacionam contagem)
- Total de palavras: 8.000 × 500 = 4.000.000 palavras
- **Tokens: 4.000.000 ÷ 0,75 ≈ 5,3M tokens**

### 2.2 Wiki Confluence — mantida

- **Tokens: 0,8M tokens** (400 pág × 1.500 palavras ÷ 0,75)

### 2.3 Planilhas (~50 arquivos) — revisado

- Estimativa revisada: 50 planilhas × 40.000 palavras equivalentes (após serialização com headers inline, múltiplas abas, centenas de linhas × múltiplas colunas)
- Total: 2.000.000 palavras
- **Tokens: 2.000.000 ÷ 0,75 ≈ 2,7M tokens**

### 2.4 Resumo revisado

| Fonte | Palavras estimadas | Tokens estimados |
|-------|-------------------|-----------------|
| PDFs (800 docs × 10 pág) | ~4.000.000 | ~5,3M |
| Wiki Confluence (400 pág) | ~600.000 | ~0,8M |
| Planilhas (50 arquivos) | ~2.000.000 | ~2,7M |
| **Total revisado** | **~6.600.000** | **~8,8M tokens** |

> **Intervalo de confiança:** 7–12M tokens, dependendo da densidade real dos documentos e do tamanho das planilhas. A v1 estava ~30% subestimada ao tratar planilhas como documentos narrativos, quando na prática são bases de dados tabulares muito maiores após serialização.

A conclusão se mantém e se reforça: RAG é obrigatório, não opcional.

---

## 4. Estratégia de Chunking (COMPLEMENTADA)

### 4.4 Tratamento de documentos em conflito (ponto crítico — novo)

O caso PROC-042 v1 vs v2 é o risco mais alto de qualidade do sistema. **Estratégia:**

1. **Não indexar ambas as versões como iguais.** Adicionar metadado `"versao": "v1"` / `"versao": "v2"` e `"status": "obsoleto"` / `"status": "vigente"` com base em análise manual ou heurística de data
2. **Regra de deduplicação:** para documentos com o mesmo `doc_id` e versões diferentes, indexar apenas a versão vigente no namespace principal; mover a obsoleta para namespace de arquivo (`/historico`)
3. **Instrução explícita no system prompt:** "Quando recuperar documentos com versões conflitantes, use sempre a versão com maior número de versão ou data mais recente, e informe o atendente sobre a existência de versão anterior"
4. **Monitoramento de divergência:** pipeline de detecção de conflito que flagga automaticamente quando dois chunks do mesmo `doc_id` retornam valores numéricos diferentes para a mesma chave semântica

### 4.5 Estratégia de atualização incremental (novo)

| Fonte | Frequência de atualização | Estratégia de detecção | Ação |
|-------|--------------------------|----------------------|------|
| SharePoint (PDFs) | Mensal (3 áreas) | Microsoft Graph API: `lastModifiedDateTime` | Re-indexar apenas documentos com timestamp mais novo que última indexação |
| Confluence (wiki) | Contínua (colaborativa) | Confluence API: `version.when` por página | Re-indexar página ao detectar nova versão |
| Planilhas (rede) | Mensal | Hash do arquivo: re-indexar se hash mudou | Re-indexar planilha completa |

**Impacto no cronograma:** O pipeline de atualização incremental precisa estar funcional antes do go-live — não apenas para manutenção futura, mas porque a documentação já é atualizada mensalmente durante o próprio desenvolvimento.

### 4.6 Estimativa de tempo de indexação inicial (novo)

- Base estimada: ~8,8M tokens
- Com `sentence-transformers all-MiniLM-L6-v2` em CPU: ~500 tokens/segundo → **~4,9 horas** de indexação inicial
- Com GPU (T4 ou superior) ou Azure OpenAI Embeddings API: ~5.000 tokens/segundo → **~30 minutos**
- **Recomendação:** provisionar GPU ou usar API de embeddings para a indexação inicial; manter CPU apenas para atualizações incrementais de baixo volume

### 4.7 Mitigação do "Lost in the Middle" (revisada — sem chunk duplicado)

1. **Reranking pós-retrieval:** recuperar top 20 candidatos por similaridade vetorial, reranquear com cross-encoder (ex: `cross-encoder/ms-marco-MiniLM-L-6-v2`), selecionar top 5–8
2. **Ordem no prompt:** inserir chunks em ordem decrescente de relevância — o chunk mais relevante fica primeiro (posição de máxima atenção do modelo)
3. **Limite padrão: 5 chunks** — aumentar para 8 apenas em queries comparativas ("diferença entre Gold e Silver")
4. **Filtros por metadados:** aplicar antes do ranking semântico para reduzir o espaço de busca e eliminar chunks de documentos irrelevantes ou obsoletos

---

## 5. Riscos Residuais e Mitigações

| Risco | Probabilidade | Impacto | Mitigação |
|-------|--------------|---------|-----------|
| OCR com erro em valor numérico crítico | Alta (docs escaneados) | Alto (cotação errada) | Threshold de confiança + validação de padrões numéricos |
| Conflito PROC-042 v1 vs v2 no retrieval | Alta (ambos no SharePoint) | Alto (multiplicador errado) | Namespace separado para obsoletos + instrução no system prompt |
| Tabela de 15+ colunas mal extraída | Média | Alto (dado sem sentido) | Extração especializada (Camelot/Azure Form Recognizer) |
| Link Confluence não resolvido | Alta (macros comuns) | Médio (resposta incompleta) | Resolução server-side via API |
| Planilha com valores desatualizados | Média (atualização mensal) | Alto (cotação errada) | Re-ingestão mensal automatizada |
| Chunk cortado no meio de uma exceção | Média (chunking fixo) | Alto (resposta incompleta) | Chunking orientado a seção, não tamanho fixo |

---

## 6. Conclusão

O assistente de IA para a NovaTech é **tecnicamente viável**, mas requer um pipeline de RAG cuidadosamente engenheirado — não uma integração simples de "documento → embedding → busca". Os desafios centrais são:

1. **Extração de qualidade:** cada tipo de fonte exige tratamento específico; extração genérica de texto degrada silenciosamente a qualidade das respostas
2. **Gestão de versões conflitantes:** o problema PROC-042 v1/v2 é o risco mais imediato e precisa ser resolvido antes do go-live
3. **Orçamento de contexto como recurso escasso:** o sistema deve recuperar os 5 chunks certos — não os 246 tecnicamente possíveis
4. **Atualização incremental:** documentação atualizada mensalmente sem re-ingestão automatizada torna o assistente um risco operacional, não um benefício

O projeto é viável dentro de 3 meses se: (a) os primeiros 30 dias forem dedicados à limpeza e estruturação da documentação antes da ingestão, e (b) houver acordo com a NovaTech para estabelecer um processo único de revisão antes de publicar documentos nas três fontes.
