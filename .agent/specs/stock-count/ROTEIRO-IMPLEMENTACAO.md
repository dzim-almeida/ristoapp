# Roteiro de implementação — Contagens de estoque (`stock-count`)

_Criado em 2026-11-25. **Proposta, aguardando a revisão do usuário.** As 15 specs estão escritas e aprovadas (backend em 2026-11-24, com a Revisão 1 de 2026-11-25; frontend em 2026-11-25, com as confirmações do mesmo dia), com **565 casos de teste** no total. Nenhuma foi iniciada. Numeração e nomes de arquivo definitivos, em [`README.md`](./README.md)._

Este roteiro diz ao agente **em que ordem** implementar a série, **qual módulo** cada passo ativa na skill `doc` e **o que conferir** antes de passar para o próximo. Ele não substitui as specs: o que fazer está nelas; aqui estão só a ordem, as dependências e os pontos de atenção.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

---

## 1. Como usar

1. Siga o fluxo normal do `AGENT.md` §3 e da skill `doc` para **cada** spec.
2. A série atravessa **quatro módulos** (`stock-count`, `inventory`, `transactions`, `components`). Este roteiro diz qual é o módulo de cada passo; é ele que a skill `doc` usa no passo 1.
3. **Uma spec ativa por vez.** Não comece o próximo passo antes de concluir o atual.
4. Ao retomar numa sessão nova, abra este arquivo, veja o primeiro passo da §3 que ainda não está em `completed/` e siga dali.
5. **Ordem:** o backend (passos 1 a 7) vem inteiro antes do frontend (8 a 15), como no `sales`: cada tela já encontra a API pronta e testada.

### 1.1. Leitura obrigatória antes do passo 1

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/stock-count/ACORDO.md`](../../docs/stock-count/ACORDO.md) | Decisões numeradas (1 a 37) citadas pelas specs, fatos do sistema (F1 a F10) e as confirmações da §6.1.1 |
| [`@/docs/stock-count/figma/LINKS.md`](../../docs/stock-count/figma/LINKS.md) | Os frames aprovados, com `node-id`; as telas de frontend se leem por eles (skill `design`) |
| [`@/docs/stock-count/figma/REVISOES-DAS-SPECS.md`](../../docs/stock-count/figma/REVISOES-DAS-SPECS.md) | O que o design mudou nas specs de backend e o que ainda não tem frame |
| [`@/docs/stock-count/anexos/RistoApp_Contagens_Proposta_Funcional_v2.md`](../../docs/stock-count/anexos/RistoApp_Contagens_Proposta_Funcional_v2.md) | A origem das regras; o acordo §6.2 lista o que mudou em relação a ela |
| [`@/docs/inventory/SUMMARY.md`](../../docs/inventory/SUMMARY.md), [`@/docs/transactions/SUMMARY.md`](../../docs/transactions/SUMMARY.md) e [`@/docs/sales/SUMMARY.md`](../../docs/sales/SUMMARY.md) | O livro-razão, as unidades, os lotes e o `GET /sales/status` que a Contagem lê; o `sales` é o modelo de módulo que cruza outros |
| [`@/docs/_shared/learn/README.md`](../../docs/_shared/learn/README.md) | Ambiente do agente (Postgres local sem Docker, `alembic` do host apontando ao Neon, nomes de teste únicos, painel do navegador oculto): abrir os aprendizados da área de cada passo |

### 1.2. Conflitos e bloqueios conhecidos

- **Nenhuma ADR.** A Contagem observa e não escreve no livro-razão (decisão 1): a premissa dos PDFs originais se mantém. A conciliação automática é evolução futura, com gatilhos no acordo §7.1.
- **Nenhuma dependência nova.** O fuso usa `zoneinfo` (o `tzdata` já está no `uv.lock`) e a ordem dos insumos usa eventos nativos de arrastar mais setas. Se algum passo achar que precisa de pacote novo, pare e peça confirmação (`AGENT.md` §6.2).
- **Telas sem frame, com o desenho mínimo aprovado em 2026-11-25** (acordo §6.1.1): menu de três pontos da linha da rotina, diálogo de responsável ao iniciar uma rotina cujo padrão foi desativado, gaveta "Ver rodadas anteriores" e diálogo da contagem corretiva. Ajustes saem da verificação visual.
- **Textos ainda "a aprovar" nas specs:** os campos das frequências Diária, Quinzenal e Mensal (Stock-Count 09 D5) e a segunda linha do insumo, "categoria · unidade" (Stock-Count 08 D7). Usar como escritos e rever no resumo final.
- **Tablet e celular:** só descritos (frames 13, 20 e 26). Implementar pelas regras das anotações e conferir nas larguras de 768 e 390 px; sem frame de referência, ajustes pedem aprovação (skill `design` §0).
- **Título de rota estático** (Stock-Count 07 D2): o breadcrumb não mostra o nome do grupo nem o código `CT-NNNN`; o desenho mostra. Não estender o layout compartilhado nesta série.
- **Cabeça do Alembic:** `6eefddedecbd` na hora de escrever as specs. Confirmar com `uv run alembic heads` no passo 1; a série traz **uma** migração (Stock-Count 01), sem editar nenhuma já aplicada.
- **Testes que constroem `StockItemInfo` à mão** passam a precisar de `sku` (Inventory 27 §8): `grep -rn "StockItemInfo(" backend/tests` antes de começar o passo 2.
- **Fora da lista "Arquivos afetados" de cada spec:** qualquer código de produção, de outro módulo, de `core` ou de `shared` é divergência: pare e pergunte (`AGENT.md` §7).

---

## 2. Visão geral

```mermaid
flowchart LR
  SC01["1. Stock-Count 01<br/>fundação"] --> SC02["3. Stock-Count 02<br/>grupos"]
  INV27["2. Inventory 27<br/>leituras"] --> SC02
  SC02 --> SC03["4. Stock-Count 03<br/>rotinas e agenda"]
  SC03 --> SC04["5. Stock-Count 04<br/>execução"]
  INV27 --> SC04
  SC04 --> SC05["6. Stock-Count 05<br/>medição"]
  SC05 --> SC06["7. Stock-Count 06<br/>conferência e validação"]
  UI17["8. UI 17<br/>componentes"]
  TX19["9. Transactions 19<br/>atalho de ajuste"]
  SC03 & SC04 --> SC07["10. Stock-Count 07 front<br/>Visão Geral"]
  SC07 --> SC08["11. Stock-Count 08 front<br/>grupos"]
  SC08 & UI17 --> SC09["12. Stock-Count 09 front<br/>rotinas e avulsa"]
  SC09 & UI17 --> SC10["13. Stock-Count 10 front<br/>progresso e medição"]
  SC10 & SC06 --> SC11["14. Stock-Count 11 front<br/>conferência"]
  SC11 & TX19 --> SC12["15. Stock-Count 12 front<br/>resultado"]
```

A ordem numerada respeita todas as setas. O passo 2 não depende do 1 e pode vir antes, mas o 3 precisa dos dois. A UI 17 e a Transactions 19 não dependem de nada do `stock-count` e podem ser feitas em qualquer ponto antes dos passos 12 e 15; ficam depois do backend por organização.

---

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| 1 | Stock-Count 01 — fundação | `stock-count` | Backend | — | `tdd`, `migration`, `environment` |
| 2 | Inventory 27 — leituras para contagens | `inventory` | Backend | — | `tdd` |
| 3 | Stock-Count 02 — grupos | `stock-count` | Backend | 1, 2 | `tdd` |
| 4 | Stock-Count 03 — rotinas, agenda e Visão Geral | `stock-count` | Backend | 1, 3 | `tdd` |
| 5 | Stock-Count 04 — execução | `stock-count` | Backend | 2, 4 | `tdd` |
| 6 | Stock-Count 05 — medição | `stock-count` | Backend | 2, 5 | `tdd` |
| 7 | Stock-Count 06 — conferência, recontagem e validação | `stock-count` | Backend | 6 | `tdd` |
| 8 | UI 17 — componentes base das telas de contagem | `components` | Frontend | — | `tdd`, `design` |
| 9 | Transactions 19 — atalho "Ajustar estoque" | `transactions` | Frontend | — | `tdd`, `design` |
| 10 | Stock-Count 07 — base da feature e Visão Geral | `stock-count` | Frontend | 4, 5 | `tdd`, `design` |
| 11 | Stock-Count 08 — grupos | `stock-count` | Frontend | 3, 10 | `tdd`, `design` |
| 12 | Stock-Count 09 — rotinas e contagem avulsa | `stock-count` | Frontend | 5, 8, 10, 11 | `tdd`, `design` |
| 13 | Stock-Count 10 — progresso e medição | `stock-count` | Frontend | 6, 8, 12 | `tdd`, `design` |
| 14 | Stock-Count 11 — conferência, recontagem e validação | `stock-count` | Frontend | 7, 13 | `tdd`, `design` |
| 15 | Stock-Count 12 — resultado, histórico e contagem corretiva | `stock-count` | Frontend | 9, 14 | `tdd`, `design` |

Todas terminam com a skill `code-review` (no formato da §3 da skill, a cada spec, antes do commit dela) e a §6 da skill `doc`. As specs de backend criam os arquivos de teste com nome único em toda a pasta `tests/` (aprendizado `_shared/learn/2026-10-07-pytest-unique-test-basenames.md`).

### 3.1. Stock-Count 01 — fundação (backend)

- **Módulo novo:** `README.md` de código com as cinco seções (`AGENT.md` §5), registro dos models no `alembic/env.py`, `/api/v1/stock-count` em `NO_STORE_PREFIXES`, linha do `CODEMAP` com o caminho real (hoje "a criar na Stock-Count 01"). O `test_architecture` cobre o módulo novo sozinho; nenhum router é incluído no `main.py` ainda.
- **Migração** (skill `migration`): doze tabelas, `CHECK`s e os índices únicos parciais (`routine/date`, `open per routine`, `correction`, `live round`). Valide no banco local: o `CHECK` com `weekdays <@ ARRAY[...]` e os índices parciais são o que mais costuma falhar. Gere com `alembic revision --autogenerate` já com o banco na cabeça atual e revise o arquivo gerado (autogenerate não cria índice parcial nem `CHECK` com array sem ajuda).
- **Pergunta antes de rodar:** `uv run alembic downgrade -1` apaga as tabelas do módulo. **Pergunte antes**, mesmo que a tarefa cite o `downgrade` (`AGENT.md` §6.2). Valide `upgrade` → `downgrade -1` → `upgrade` só depois da resposta, no banco local.
- Ao concluir a série, criar `@/docs/stock-count/SUMMARY.md` e `CHANGELOG.md` (a pasta só tem o `README.md` e o `learn/`).
- **Pronto quando:** os 18 casos passam e `uv run alembic check` não acusa diferença.

### 3.2. Inventory 27 — leituras para contagens (backend)

- Só leitura, sem trava e sem `commit`. O marcador (`entry_number`, saldo e custo) vem de **uma** consulta, para os três valores serem da mesma linha; o teste do caso 03 (entrada e saída que devolvem o saldo) é o que justifica o módulo inteiro.
- Atualize `INVENTORY_PUBLIC_API` em `tests/test_architecture.py` e a linha do contrato do `inventory` em `rules/backend-architecture.md` §4 (proponha a mudança, não a faça em silêncio).
- **Pronto quando:** os 12 casos passam, `recipes`, `production` e `sales` continuam verdes (o `sku` novo é aditivo) e o `test_architecture` confere os nomes.

### 3.3. Stock-Count 02 a 06 — backend

- **02 (grupos):** o filtro de categoria usa `list_active_item_ids(limit=2000)` e a busca por insumo usa `search_item_ids` (limite de 500): nenhuma consulta às tabelas do `inventory`. Nome duplicado sob corrida cai na constraint e vira `GROUP_NAME_TAKEN` (teste com duas sessões).
- **03 (rotinas):** a recorrência é função **pura** (`services/recurrence.py`), testada sem banco, com mês curto e quinzenal. `GET /schedule` e `GET /overview` **nunca gravam** (o caso 48 conta as linhas das tabelas). Mudar o calendário ou retomar a rotina reposiciona `starts_on` para hoje; o caso 24 trava isso. `GET /responsibles` lê só a primeira página de 100 membros do `auth.public`.
- **04 (execução):** a composição congela a lista deduplicada; a referência de estoque é lida só no `start`. Iniciar uma ocorrência é **idempotente** e a corrida cai nos índices únicos: teste com duas sessões (casos 14 e 35). O evento `started` entra aqui.
- **05 (medição):** o `PATCH` substitui o conjunto de parcelas com controle de versão; duas escritas com a mesma versão, uma vence (caso 14). A contagem cega **não tem** o campo `expected` em nenhum nível do JSON (caso 24). O envio compara marcadores e **não bloqueia** por movimento.
- **06 (conferência):** o resultado do estoquista é **outro schema**, sem nenhum campo de valor; o caso 63 percorre o JSON inteiro. O caso 34 prova que nenhuma rota da série escreve em `stock_movements`: se ele falhar, é violação da decisão 1. Validar exige aceitar os itens movimentados.
- **Pronto quando:** os casos de cada spec passam, com isolamento de tenant (empresa B recebe `404`), papel (cozinheiro recebe `403` em tudo; estoquista recebe `403` nas rotas do admin) e a suíte completa do backend (`TEST_DB=local uv run pytest`) verde ao fim do passo 7.

### 3.4. UI 17 e Transactions 19

- **UI 17:** `BaseProgress`, `BaseChipGroup` (sobre `ToggleGroupRoot type="multiple"` do `reka-ui`) e a variante `dashed` do `BaseButton`. Stories com `axe`; atualize o barril, o `index.test.ts` e o README de `shared/components`.
- **Transactions 19:** extrai o `?novo=saida` de `MovementsView.vue` para `useMovementPreset` e acrescenta `?novo=ajuste`. Os testes da Transactions 14 sobre o preset de saída **continuam valendo**: rode `npx vitest run src/features/movements` antes e depois. Atenção ao caso 12 (a unidade só chega com o detalhe do insumo e a quantidade do atalho não pode ser apagada pelo `chooseItem`).
- **Pronto quando:** os casos passam e o atalho `?novo=saida&insumo&lote` se comporta como antes.

### 3.5. Stock-Count 07 a 12 — frontend

- **Todas se leem pelo Figma** (skill `design`, MCP): cada spec lista os frames e os textos exatos; confira o frame, não só a spec, e registre o que o desenho tem a mais ou a menos (o §3 de cada spec já lista as sobras). Frame 16 é o `1112:2` (o `LINKS.md` foi corrigido).
- **07:** substitui o placeholder `StockCountView`, dá `roles ['admin','stockist']` ao item e exporta `requireAdmin`. **O guard de papéis do app soma os papéis de todos os registros** (`features/auth/route.ts:71-73`): por isso as rotas só do admin usam `beforeEnter`. Atualize `router.test.ts` (o cozinheiro deixa de ver "Contagem").
- **08:** ordem por arrastar nativo e setas; insumo inativo bloqueia salvar (decisão 36). O `?retorno=` só aceita nomes da lista branca.
- **09:** a memória do formulário da rotina vive só no store em memória (`store.ts`), nunca no `localStorage`. A prévia vem do servidor (nenhuma conta de calendário no frontend).
- **10:** o salvamento automático (600 ms, **fila por item**, versão da resposta anterior) é o ponto mais delicado do frontend; testes com timers falsos (`vi.useFakeTimers`). Na cega, nenhum texto de "esperado" na tela (caso 47).
- **11:** o aceite de itens movimentados e as causas são estado de tela até validar (decisão 6.9). Um item divergente sem causa vai com `unidentified`.
- **12:** o botão "Ajustar estoque" só monta o link; teste que **nenhuma** chamada à API de movimentações acontece no clique (caso 36). O estoquista não recebe campo de valor: o teste procura "R$" na tela inteira (caso 26).
- **Pronto quando:** os casos de cada spec passam; `vue-tsc`, lint e `npm run test` inteiros verdes; `axe` sem violações nas stories; verificação visual (skill `design`) em 1440, 768 e 390 px.

---

## 4. Verificação final da série

Depois do passo 15, com backend e frontend locais, percorra os fluxos no navegador (skill `verify`) e relate o resultado. Na sessão de nuvem, o Postgres vem do sistema (aprendizado `_shared/learn/2026-10-22-cloud-session-local-postgres-without-docker.md`); falha de ambiente é "não verificado, com o motivo".

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| V1 | Admin cria um grupo, adiciona insumos em lote, reordena por arrastar e por setas, tenta salvar com um insumo inativo | A ordem persiste ao recarregar; o insumo inativo bloqueia o salvar com "Insumo inativo: remova para salvar" |
| V2 | Admin cria uma rotina semanal (segundas, 08:30) com dois grupos que repetem insumos | A prévia mostra as três próximas segundas e "N insumos únicos · M aparecem em mais de um grupo"; depois da primeira contagem iniciada, a modalidade fica travada |
| V3 | Detalhe da rotina: "Iniciar" a ocorrência de hoje, duas vezes seguidas e em duas abas | Uma só execução; a segunda recebe a mesma; outra data fica bloqueada enquanto a contagem está aberta |
| V4 | Estoquista responsável mede em contagem **cega**: unidade, embalagem e zero; rede cortada; mesma contagem em duas abas | Em nenhum lugar da tela **nem no JSON da API** há saldo, custo ou diferença; "Salvando…", "Salvo às…" e "Erro ao salvar"; o conflito mostra o aviso e relê o valor atual |
| V5 | Enviar com itens pendentes; depois sem pendentes | O diálogo "Há itens sem medição" lista os nomes; o envio leva a "Enviada" e o admin vê "Conferir contagem" |
| V6 | Durante a contagem, lançar uma Entrada e uma Saída que devolvem o saldo ao mesmo valor | O item aparece como "Movimentado" na conferência; "Validar contagem" fica desabilitado até aceitar ou recontar |
| V7 | Pedir recontagem de um item, trocando o responsável | A contagem volta ao novo responsável só com aquele item pendente; a rodada anterior fica em "Ver rodadas anteriores"; na cega a nova rodada não mostra diferença |
| V8 | Validar com causas (uma escolhida e uma sem) | A contagem fica `Concluída`; a causa sem escolha vira "Não identificada"; qualquer escrita depois recebe `409` |
| V9 | Resultado como admin e como estoquista | O admin vê valores em R$ e a causa; o estoquista, esperado, físico, diferença e acuracidade, **sem R$ nem custo** (conferir a resposta da API) e com "Ajustar estoque" |
| V10 | "Ajustar estoque" de um item com falta | Movimentações abre com o painel em Ajuste, "Retirar", insumo, quantidade e o motivo "Contagem CT-NNNN"; **o saldo só muda depois de confirmar lá**; contar as linhas de `stock_movements` antes e depois da validação: iguais |
| V11 | Vendas lançadas só até dois dias antes do início da contagem | A conferência mostra "As vendas estão lançadas só até {data}" com "Lançar vendas"; com um dia de atraso não mostra |
| V12 | "Contagem corretiva" de uma contagem concluída | Nasce um rascunho avulso ligado à original; a original mostra "corrigida por CT-NNNN" e perde o botão |
| V13 | Contagem avulsa por grupos, categorias, itens e todos, como admin e como estoquista | O resumo deduplica e avisa dos inativos; passar de 1.000 insumos bloqueia; o estoquista só cria para si, cega |
| V14 | Rotina com três dias sem contagem: atrasada, "não realizadas", cancelar o dia, pausar | "Atrasada · +N não realizadas" em vermelho; cancelar o dia a tira de "atrasada"; pausada não mostra ocorrências |
| V15 | Papéis e tenant | Cozinheiro não vê "Contagem" nem abre as URLs e recebe `403` na API; estoquista é levado à Visão Geral nas telas de grupo e rotina; empresa B recebe `404` |
| V16 | Larguras de 768 e 390 px nas telas principais | O que as anotações dos frames 13, 20 e 26 descrevem; sem rolagem horizontal da página |

---

## 5. Branches e entrega

- **Uma branch para a série inteira**, `feat/stock-count` (já existe, com o acordo e as specs), com **um commit por spec concluída** e **um único PR** para a `develop` no fim (`AGENT.md` §7). Commit, push e PR só quando o usuário pedir.
- **Não promover `develop` → `main` no meio da série.** O PR leva também os commits de documentação já na branch.
- **Uma migração nova** (passo 1) vai ao Neon junto com o resto; nenhuma migração já aplicada é editada.
- A suíte do backend contra o Neon (sem `TEST_DB`) roda antes do PR, ou fica registrada como "não verificado".
- Ao concluir: `SUMMARY.md` e `CHANGELOG.md` do módulo (aprendizados em `learn/`), a linha do `stock-count` no `AGENT.md` §1 passa a "Implementado", `CODEMAP.md` com os caminhos do backend e do frontend, `REVISOES-DAS-SPECS.md` marcado como executado e `python3 .agent/tools/check_harness.py` sem achados.

## 6. Fora deste roteiro

- **Conciliação automática de ajustes**, marco por insumo, conciliação de Sales e de lotes, estorno de contagem (acordo §7.1, com gatilhos para reabrir).
- Notificações, exportação PDF e Excel, copiar link da execução, reinício integral, fornecedor como filtro, cozinheiro e aparelho com PIN, distribuição entre operadores, QR Code na conferência, contagem por local físico, tolerâncias e relatório de CMV real (acordo §7.2).
- Fuso por empresa (a V1 usa `America/Sao_Paulo`) e título dinâmico no breadcrumb.
- Desenho de tablet e celular das telas (só descrito).

Se o usuário pedir algo disso durante a série, é escopo novo: pare e pergunte (`AGENT.md` §7).
