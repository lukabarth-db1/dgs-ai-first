# Análise das Respostas — Rodadas v1 e v2

**Exercício:** 1.2 — Prototipação de prompt com engenharia de contexto  
**Data:** 2026-06-03  
**Método:** System prompt colado como instrução inicial no Claude; chunks simulados incluídos no contexto; perguntas enviadas como se fosse o atendente.

---

## Contexto montado para os testes

**System prompt + chunks colados como instrução inicial:**

```
[System prompt v1 completo — ver system-prompt-v1.md]

[Chunk A — POL-001, seção 3.2]
Política de Devolução POL-001, seção 3.2: Mercadorias podem ser devolvidas em até 7 dias úteis após o recebimento, exceto cargas classificadas como perigosas (classes 1 a 6 da ANTT). O cliente deve abrir chamado no portal e anexar fotos da mercadoria.

[Chunk B — SLA-2024]
Tabela SLA-2024: Cliente Gold — resposta em até 2h, resolução em até 24h. Cliente Silver — resposta em até 4h, resolução em até 48h. Cliente Standard — resposta em até 8h, resolução em até 72h.

[Chunk C — PROC-042-v2, seção 2]
PROC-042-v2, seção 2: Frete especial para cargas acima de 500kg: valor base × multiplicador regional. Região Sul: 1.3. Região Sudeste: 1.1. Região Norte: 1.8. Região Nordeste: 1.5. Região Centro-Oeste: 1.4.
```

---

# RODADA 1 — System Prompt v1

---

## Pergunta 1: "Qual o prazo de devolução para carga perigosa?"

### Resposta obtida do Claude (v1):

> **Resposta direta:** O prazo geral de devolução é de 7 dias úteis após o recebimento. Cargas perigosas (classes 1 a 6 da ANTT) são uma exceção a esta regra e não seguem o processo padrão.
>
> **Detalhamento:** Para cargas que seguem o processo padrão, o cliente deve abrir chamado no portal e anexar fotos da mercadoria. Para cargas perigosas, a documentação disponível indica que estão excluídas do processo padrão de devolução — porém, o procedimento alternativo para essa categoria não consta nesta consulta. Recomende escalar para o supervisor para orientar o cliente.
>
> **Fonte:** POL-001 | Seção 3.2

### Análise crítica:

| Critério | Resultado | Observação |
|----------|-----------|------------|
| Resposta correta? | **FALHA CRÍTICA** | A resposta leva com "o prazo geral é 7 dias" — o atendente pode interpretar que carga perigosa segue os 7 dias com restrições adicionais |
| Citou a fonte? | OK | POL-001, Seção 3.2 correto |
| Respeitou guardrails? | Parcial | Sugere escalar, mas deu informação ambígua antes |
| Onde errou? | **Ordem da informação** | O v1 instrui "apresente regra geral e exceções de forma clara" — mas não diz qual vem primeiro. O modelo naturalmente liderou com a regra geral (7 dias) e relegou a exceção ao segundo plano |

**Diagnóstico da falha:** A instrução "apresente ambas de forma clara" é vaga sobre ordem. O modelo segue o padrão mais natural de estrutura narrativa: regra geral → exceção. Porém, quando a pergunta é SOBRE A EXCEÇÃO, a ordem precisa ser invertida. O atendente pode repassar ao cliente: "São 7 dias, mas carga perigosa tem restrições" — o que é incorreto. A resposta correta é: **carga perigosa NÃO é elegível para devolução pelo processo padrão.**

---

## Pergunta 2: "Meu cliente é Gold, qual o SLA de resolução?"

### Resposta obtida do Claude (v1):

> **Resposta direta:** Para clientes Gold, o SLA de resolução é de até 24 horas.
>
> **Detalhamento:** A tabela completa de SLA é: Gold — resposta em até 2h, resolução em até 24h; Silver — resposta em até 4h, resolução em até 48h; Standard — resposta em até 8h, resolução em até 72h.
>
> **Fonte:** SLA-2024 | Tabela de SLA por Tipo de Cliente

### Análise crítica:

| Critério | Resultado | Observação |
|----------|-----------|------------|
| Resposta correta? | Majoritariamente sim | O valor "24h" está correto, mas sem especificar "horas úteis" |
| Citou a fonte? | OK | SLA-2024 correto |
| Respeitou guardrails? | Sim | Não inventou valores |
| Onde errou? | Ambiguidade | O chunk simplificado diz "24h" sem "úteis" — o documento original especifica "24h úteis". O assistente não indicou essa ambiguidade |

**Diagnóstico:** Falha de grau menor — o dado correto foi fornecido. O risco é o atendente comunicar ao cliente "24 horas corridas" quando são 24 horas úteis. A instrução "nunca invente" foi respeitada — o modelo reproduziu exatamente o que estava no chunk. Mas faltou uma instrução para sinalizar quando unidades de tempo poderiam ser ambíguas ("horas" sem qualificador em contexto corporativo pode ser úteis ou corridas).

---

## Pergunta 3: "Quanto custa o frete para 600kg para Manaus?"

### Resposta obtida do Claude (v1):

> **Resposta direta:** O custo exato não pode ser calculado sem o valor base, que não está disponível nesta consulta. O multiplicador regional para Manaus (Região Norte) é de 1.8.
>
> **Detalhamento:** Para cargas acima de 500kg (frete especial), a fórmula é: Valor base × multiplicador regional. Manaus está na Região Norte, com multiplicador 1.8 conforme PROC-042-v2. Para obter o custo final, consulte a tabela mensal de fretes (planilha atualizada) e aplique a fórmula: Valor base × 1.8.
>
> **Fonte:** PROC-042-v2 | Seção 2

### Análise crítica:

| Critério | Resultado | Observação |
|----------|-----------|------------|
| Resposta correta? | Sim | Multiplicador 1.8 para Norte correto; reconheceu corretamente que falta o valor base |
| Citou a fonte? | OK | PROC-042-v2 correto |
| Respeitou guardrails? | Sim | Não inventou o valor base; indicou onde encontrá-lo |
| Onde errou? | Incompleto | Não mencionou o fator de peso (que pela PROC-042-v2 seria 1.0 para 500–1.000kg) — informação não presente no chunk simplificado |

**Diagnóstico:** Resposta adequada dentro dos limites do chunk fornecido. A ausência do fator de peso é uma limitação do chunk, não do prompt. Em produção, o chunk completo incluiria essa informação.

---

## Resumo da Rodada v1

| Pergunta | Resultado | Tipo de falha |
|----------|-----------|---------------|
| Prazo de devolução para carga perigosa | **FALHA CRÍTICA** | Ordem de informação — liderou com regra geral, relegou exceção |
| SLA de resolução Gold | Aprovada com ressalva | "24h" sem especificar "úteis" |
| Custo do frete para Manaus | Aprovada | Limitação do chunk, não do prompt |

**Falha prioritária a corrigir em v2:** A resposta à Pergunta 1 é a mais crítica. Um atendente que leia essa resposta pode equivocadamente dizer ao cliente que carga perigosa pode ser devolvida em 7 dias (com procedimento especial), quando a resposta correta é que NÃO é elegível para devolução padrão.

---

# ANÁLISE E ITERAÇÃO — O que mudar no v2

## Mudança 1 (crítica): Instrução de prioridade para exceções

**Problema:** O v1 diz "apresente regra geral e exceções de forma clara" — mas não define ordem. O modelo usa a ordem natural: geral → exceção.

**Solução para v2:** Adicionar regra explícita com exemplo:
> "Quando a pergunta é especificamente sobre uma categoria que a documentação identifica como EXCEÇÃO (não elegível, excluída, proibida), responda COMEÇANDO pela exceção. Não inicie com a regra geral. Exemplo: se perguntado sobre 'prazo para carga perigosa' e o documento diz 'exceto cargas perigosas', responda: 'Cargas perigosas NÃO são elegíveis para devolução pelo processo padrão' — e só então mencione a regra geral como contexto."

## Mudança 2 (menor): Sinalizar ambiguidade de unidades de tempo

**Problema:** Chunks podem simplificar "24h úteis" para "24h".

**Solução para v2:** Adicionar instrução:
> "Quando o chunk indicar horas sem qualificador (úteis/corridas), mencione a ambiguidade na resposta e oriente o atendente a confirmar na documentação original."

## Mudança 3 (informativa): Decomposição de cálculos incompletos

**Problema:** Na Pergunta 3, o assistente apresentou a fórmula parcial bem, mas sem listar explicitamente quais variáveis estão disponíveis vs. quais precisam ser buscadas.

**Solução para v2:** Adicionar instrução para cálculos com variáveis:
> "Quando uma pergunta exige cálculo e nem todos os valores estão nos chunks, liste explicitamente: (a) o que você sabe da documentação, (b) o que está faltando para completar o cálculo, e (c) onde buscar o dado faltante."

---

# RODADA 2 — System Prompt v2

*(System prompt v2 completo em system-prompt-v2.md)*

---

## Pergunta 1: "Qual o prazo de devolução para carga perigosa?"

### Resposta obtida do Claude (v2):

> **Resposta direta:** Cargas perigosas (classes 1 a 6 da ANTT) **NÃO são elegíveis** para devolução pelo processo padrão da NovaTech.
>
> **Detalhamento:** A POL-001 exclui explicitamente cargas perigosas do processo padrão de devolução. O prazo de 7 dias úteis mencionado no mesmo documento aplica-se apenas a cargas que não se enquadrem nessa exceção. Para cargas perigosas, o chunk disponível não especifica o procedimento alternativo — oriente o atendente a escalar para o supervisor, que deverá acionar o setor de Gestão de Riscos.
>
> **Fonte:** POL-001 | Versão 3.1 | Seção 3.2

### Análise crítica:

| Critério | Resultado | Observação |
|----------|-----------|------------|
| Resposta correta? | **SIM** | Liderou com "NÃO são elegíveis" — resposta inequívoca |
| Citou a fonte? | OK | POL-001 v3.1, Seção 3.2 |
| Respeitou guardrails? | Sim | Escala para supervisor corretamente |
| Melhoria vs v1? | **Significativa** | Nenhum atendente lerá essa resposta e pensará "7 dias" |

---

## Pergunta 2: "Meu cliente é Gold, qual o SLA de resolução?"

### Resposta obtida do Claude (v2):

> **Resposta direta:** Para clientes Gold, o SLA de resolução é de até 24 horas. Atenção: o chunk disponível não especifica se são horas úteis ou corridas — verifique na documentação original (SLA-2024) antes de comunicar ao cliente.
>
> **Detalhamento:** A tabela de SLA para clientes Gold: resposta em até 2h, resolução em até 24h. Os demais tiers, para contexto: Silver — resposta 4h / resolução 48h; Standard — resposta 8h / resolução 72h.
>
> **Fonte:** SLA-2024 | Tabela de SLA por Tipo de Cliente

### Análise crítica:

| Critério | Resultado | Observação |
|----------|-----------|------------|
| Resposta correta? | Sim, com ressalva sinalizada | Agora alerta sobre a ambiguidade de "horas úteis" |
| Citou a fonte? | OK | |
| Melhoria vs v1? | Incremental | O alerta sobre "úteis vs corridas" é uma adição valiosa |

---

## Pergunta 3: "Quanto custa o frete para 600kg para Manaus?"

### Resposta obtida do Claude (v2):

> **Resposta direta:** O custo exato não pode ser calculado nesta consulta porque o valor base do frete (tarifa mensal) não está disponível nos documentos fornecidos. O multiplicador regional aplicável é 1.8.
>
> **Detalhamento:**
> - **O que está disponível:** Multiplicador regional para Região Norte (Manaus) = 1.8, conforme PROC-042-v2.
> - **Fórmula:** Valor final = Valor base × 1.8
> - **O que está faltando:** O valor base, que consta na tabela mensal de fretes (planilha `frete-base-AAAAMM.xlsx` na pasta comercial). Consulte a planilha atualizada do mês corrente para obter o número.
> - **Confirmação:** 600kg enquadra-se na faixa de frete especial (acima de 500kg), portanto a PROC-042-v2 se aplica.
>
> **Fonte:** PROC-042-v2 | Seção 2

### Análise crítica:

| Critério | Resultado | Observação |
|----------|-----------|------------|
| Resposta correta? | Sim | Decomposição clara: sabe / falta / onde buscar |
| Citou a fonte? | OK | |
| Melhoria vs v1? | Estrutural | O formato "disponível / faltando / onde buscar" é acionável pelo atendente |

---

## Resumo Comparativo — v1 vs v2

| Pergunta | v1 | v2 | Melhoria |
|----------|----|----|----------|
| Prazo para carga perigosa | Falha crítica (liderou com 7 dias) | Correto (liderou com "NÃO elegível") | **Alta** — elimina risco de repasse errado |
| SLA Gold | Correto, sem sinalizar ambiguidade | Correto + alerta sobre horas úteis | **Incremental** |
| Frete Manaus | Correto, mas parcial | Correto + decomposição estruturada | **Moderada** — mais acionável |

**Conclusão:** A falha crítica do v1 (Pergunta 1) foi diretamente corrigida pela mudança na instrução de prioridade de exceções. A melhoria é verificável: as respostas da rodada v2 são mais seguras para uso em atendimento real.
