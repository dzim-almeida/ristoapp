# Progresso — série da baixa pela contagem e pela etiqueta

_Registro de continuidade. Atualizado em 2026-12-06, com o backend da série na `feat/count-and-label`. Comece por aqui ao retomar a série em outra sessão ou conta._

Fontes de verdade: [acordo](./ACORDO-CONTAGEM-E-ETIQUETA.md) (decisões 81 a 141; §5 com as 29 specs e as dependências), [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md), [planejamento](./PLANEJAMENTO-CONTAGEM-E-ETIQUETA.md) e os links do design em [`figma/LINKS-CONTAGEM-E-ETIQUETA.md`](./figma/LINKS-CONTAGEM-E-ETIQUETA.md) (revisões R1 a R20). Processo: skill `series` (fases 5 e 6) e `AGENT.md`.

## 1. Onde está o trabalho

| Item | Valor |
|------|-------|
| Branch da série | `feat/count-and-label`, saída da `chore/count-write-off-analysis` com merge da `develop` (a Contagem ainda não está na `develop`). As Stock-Count 16, 17, 18 e 23 e a Operational 09 foram feitas numa sessão na nuvem e trazidas por merge em 2026-12-03 |
| Último commit | `2a025284`, no `origin`: merge da revisão de frontend (`3f3c589`), depois da Operational 12 (`4935221`), da Production 22 (`7faff3e`) e da Stock-Count 31 (`33809f4`). Ver §8 para o estado completo da série ADR-003 |
| Checkout | `C:/dev/ristoapp` (máquina do usuário). A sessão de documentos de 2026-12-06 trabalhou em `/home/user/ristoapp` (nuvem), na mesma branch, sincronizada com o `origin`; o trabalho que estava sem commit foi commitado (§3) |
| Banco de testes da série | `TEST_DB=local` e `TEST_DATABASE_URL=postgresql+psycopg://ristoapp:ristoapp_dev_password@localhost:5432/ristoapp_test_count` |
| Figma | Arquivo `uQ1EIUdvEy6pG1Uu570cXb`, página nova "RistoApp - Contagem e Etiqueta" (`1504:1190`). As páginas originais não mudam |
| Autorização | O usuário liberou commit e push na `feat/count-and-label`, um commit por spec, sem parar a cada lote; só decisões importantes. Nunca `main`, `develop`, force push, `--no-verify` nem PR |

## 2. Specs de backend (18)

| # | Spec | Situação |
|---|------|----------|
| 1 | Tech-spec 18 | ✅ `5b520f4` |
| 2 | Sales 20 | ✅ `17149ae` |
| 3 | Tech-spec 17 | ✅ `c255a23` |
| 4 | Inventory 28 | ✅ `8730dc2` |
| 5 | Inventory 30 | ✅ `8c1dfc2`; revisão fechada em 2026-12-04 (R1 a R3 na nota da Operational 09; R7 na Revisão 4, já cumprida no código) |
| 6 | Stock-Count 15 | ✅ `18a795c`; revista em `626bfe2` (Revisão 2, leitura única, R17) |
| 7 | Stock-Count 25 | ✅ `51c38b9` |
| 8 | Inventory 31 | ✅ `e2cea82` |
| 9 | Inventory 29 | ✅ `7d4a6d0` |
| 10 | Production 20 | ✅ `67da7c8`, com a R6 (causas da 105 no cancelamento com perda) |
| 11 | Inventory 33 | ✅ `9ce7e66` |
| 12 | Stock-Count 16 | ✅ `75afafa` (pendências e "Validar e baixar"; R14 e R18 incluídas) |
| 13 | Stock-Count 17 | ✅ `3071a46` (estorno) |
| 14 | Stock-Count 18 | ✅ `4306a2e` (relatório e CMV da semana; R19 incluída) |
| 15 | Stock-Count 23 | ✅ `6cd4a71` (CMV por período) |
| 16 | Operational 09 | ✅ `6984190` (lote de etiquetas com PIN no fim, R1 a R3; perdas e movimentações). Revisão 2 em `24f6318`: separação desativada também no app, sem apagar arquivos |
| 17 | Inventory 35 | ✅ `17e4251` (leitura das perdas para a aba, pedida pela Transactions 20) |
| 18 | Stock-Count 27 | ✅ (aba "Perdas declaradas": lista com a situação e resumo; mesma regra do relatório) |

**Verificação (2026-12-03, depois do merge `d631c20`):** suíte completa do backend com 2.654 testes passando; `downgrade` verificado, uma migração por vez, do head `37914b890e16` até o `6eefddedecbd` (Stock-Count 01, Sales 20, Inventory 28, 30 e 29, Stock-Count 15, 25, 16 e 17 e Production 20), com `upgrade head` e `alembic check` limpos, em banco vazio (nota de revisão em cada spec). Antes: as provas por mutação foram feitas depois (Revisão 2 da spec), e a suíte completa no `8c1dfc2` passou: 2.501 testes. As Inventory 29 e 33 e a Production 20 registram a suíte completa e o `check_harness.py` verdes. Suíte completa do backend na revisão 2 da Operational 09: 2654 passaram (2026-12-02).

## 3. Trabalho não commitado (2026-12-03)

Nenhum na `feat/count-and-label` do `origin`. O que estava fora de commit em 2026-12-02 entrou nos commits:
- a Inventory 29, que estava no índice, em `7d4a6d0`;
- a Production 20, que estava fora do índice, em `67da7c8`.

Ao retomar no `C:/dev/ristoapp`, rode `git status` e `git log -3` e confira que o checkout está igual ao `origin` antes de seguir. Não use `git restore`, `checkout --` nem `reset`.

## 4. Decisões do usuário da sessão de design

Tomadas na sessão de design em 2026-12-01 e aprovadas pelo usuário. **Já estão no acordo como Revisão 6** (2026-12-02). Nas specs concluídas, já têm nota de revisão a Stock-Count 15 (R17) e a Production 20 (R6); a Inventory 30 tem a nota da Operational 09 (R1 a R3) e a Revisão 4 (R7, 2026-12-04):

1. **PIN no fim, no aparelho** (revê a 96; 94, 97, 123 e 127 no aparelho): leituras, devoluções e sobras formam uma lista gravada de uma vez, com um nome e um PIN; nada é gravado antes; **tudo ou nada**, e a resposta diz qual etiqueta foi recusada; "Desfazer" vira "Remover". No app nada muda. Pede rota em lote no dispositivo (R1 a R3).
2. **Código digitado** = código do lote + número da porção (R7).
3. **Cancelar OP com perda** usa as cinco causas da 105 (R6).
4. **Leitura única na contagem:** uma rota por execução, sem `item_id`; a etiqueta entra no insumo dela e o deixa contado; insumo fora da contagem é recusado (R17, revê a Stock-Count 15 §6.3).
5. **Conferência e Resultado mantêm** os cartões e as colunas atuais e somam "sem leitura" e "sem diferença" (R14). Excluir um insumo tira o "completa" (R18). A Visão Geral mostra Completa ou Parcial, "Estornada" e a idade da última contagem completa (R19).
6. Telas: R4, R5, R8 a R13, R15, R16 e R20 vão para as specs de frontend.

## 5. Design

**Fechado em 2026-12-03:** as quatro rodadas estão aprovadas pelo usuário. Os links, o registro R1 a R20 e as decisões de tela das rodadas 3 e 4 estão em [`figma/LINKS-CONTAGEM-E-ETIQUETA.md`](./figma/LINKS-CONTAGEM-E-ETIQUETA.md), recriado a partir do Figma.

| Rodada | Situação |
|--------|----------|
| 1 · Cozinha (A a D) | ✅ Aprovada (47 frames) |
| 2 · Contagem (E e F) | ✅ Aprovada (36 frames; valem a F01b e as cópias "b" da leitura única) |
| 3 · Gerência: Relatório, CMV por período e Perdas declaradas (G e H) | ✅ Aprovada em 2026-12-03 (17 frames; o bloco "CMV da semana" segue a G01f) |
| 4 · Ajustes: Estoque e Movimentações (I e J), Vendas (K), Rotina de contagem (L), Produção (M) e menus por papel (N) | ✅ Aprovada em 2026-12-03 (19 frames) |

Lacuna: o texto de R4, R5, R8 a R13, R15, R16 e R20 se perdeu com o arquivo original de links. Os frames aprovados são a fonte para as specs de frontend (§3 dos links).

## 6. Depois do backend e do design

1. Specs de frontend (12), com o Inventário do Figma: Transactions 20, Inventory 32, 34, Tech-spec 19, Production 21, Sales 21, Stock-Count 19, 20, 21, 24, 26 e Operational 10.
   - Implementação (branch `feat/count-and-label`, um commit por spec): Transactions 20, Inventory 32, 34, Tech-spec 19, Production 21, Stock-Count 26, Sales 21, Stock-Count 19, 20, 21, 24 e Operational 10 concluídas; backend extra Stock-Count 28 e Operational 11 concluído. As 12 specs de frontend estão prontas.
2. Roteiro de implementação (skill `spec` §2.7) e sessão de frontend com o gate da skill `series`.
3. ✅ Stock-Count 22 (remoção do código e das tabelas de reserva e separação, docs; sem seed novo, D8) concluída em 2026-12-04; o `downgrade -1` foi verificado no mesmo dia, com a autorização do usuário, comparando schema e dados (Revisão 3 da spec), e de novo em 2026-12-05 no banco do Docker: desceu para `b3d81f0c6a27` recriando as duas tabelas vazias, subiu de novo ao head `76c98ea50f7d`, o `alembic check` saiu sem operações e as porções (2 substituídas, 16 guardadas, 42 usadas) e as 382 linhas do livro ficaram iguais (Revisão 4). Falta o PR para a `develop`, quando o usuário pedir.
4. Atualizar o [documento explicativo](./COMO-FUNCIONA-PRODUCAO-E-CONTAGEM.md) e o PDF do cliente, anteriores às Revisões 4 a 6.
5. Com o cliente: P17 (ritmo das vendas), P23 (valores provisórios) e P25 (mais de 1.000 insumos).

## 7. Como retomar

1. Leia este arquivo, o `AGENT.md`, o acordo (até a Revisão 10) e os links do design.
2. `git status` e `git log -3` no checkout; confirme o §3.
3. Backend: as specs do §2 e a Stock-Count 22 estão prontas. A revisão da Inventory 30 (R7) foi fechada em 2026-12-04.
4. Design: fechado (§5). A rodada 5 foi aprovada em 2026-12-06. A troca de "Esperado" por "Estoque atual" está aprovada e **pendente de execução no Figma**, na sessão de revisão das specs de frontend (não na de documentos). As decisões de tela das rodadas 3 e 4 vão para as specs de frontend (§6).
5. **Limite de uso:** consulte o uso (`get_usage`) antes de cada spec ou rodada. Com **88%** em qualquer janela, pare, commite só o que estiver verde e atualize este arquivo.
6. **Inventory 37 (A1, ciclos, passo 1 do §7.3 do roteiro): concluída** no commit `df79ce6` (`feat(inventory): date reversals by count cycle and add cycle ledger reads`). A divergência da decisão 149 foi resolvida pela opção (a) em 2026-12-06: as seis chamadas datadas pelo fato ficam como estão, incluindo `change_base_unit` e `post_production_output`. Registrado na Inventory 37, Revisão 2, e no acordo, Revisão 10. O teste de contrato `tests/test_architecture.py` ainda marca as duas como divergência: a alteração do teste fica para uma sessão de código.
7. **Fila a partir daqui**, nesta ordem; um commit por bloco na `feat/count-and-label`:
   - **Bloco 0:** revisões das Stock-Count 16, 19 e 20 com o código de D3 a D5 (Sonnet). **Parcial (2026-12-06):** só o D3 (`kept_surpluses`) foi feito, com 8 testes novos e suíte completa de 2631 passando. **D4, lado do `inventory`, feito (2026-12-06, aprovado pelo usuário):** `post_count_discards` e `CountDiscard` no `public.py` (171), migração `9e0dff833a45` (`count_origin_types` aceita `waste`), 9 testes novos e suíte completa de 2668 passando; `upgrade head` e `alembic check` ok, `downgrade -1` e novo `upgrade head` verificados depois da liberação do usuário. **D4 completo no código (62fac45, 2026-12-06):** `discards` em `ValidateRequest` ligado à `post_count_discards`, na transação da validação, 9 testes novos e suíte completa de 2677 passando (Stock-Count 16, Revisão 7). A etiqueta descartada sai do `MISSING`; a baixa automática das **não descartadas continua**, porque a "Saída sem leitura" explícita e a classificação obrigatória antes de validar (Q4C) são da **Stock-Count 31**. **D5 segue pendente do Inventory 38.** Antes, o que estava **bloqueado**: D4 e 171 (`discards`, linha `waste`): o `CHECK count_origin_types` de `stock_movements` recusa `waste` com origem `stock_count`, e precisa de migração e de mudança do contrato (`post_stock_count`, `test_architecture.py`, `backend-architecture.md` §4); D5 (`read_reversals`, `password`): depende de `reverse_label_use` (Inventory 38, bloco C), ou de decidir usar a `return_label` que a 152 remove. As notas de frontend pendente estão nas Revisões 7 das specs 19 e 20.
   - **A2:** Stock-Count 29 (Sonnet). **Concluída (2026-12-06):** 24 testes de API passando (casos 01 a 20 e 23 a 25 mais o filtro `kind`) e o caso 21 verificado; `downgrade -1` e o caso 22 **não verificados** (recusados pelo classificador da sessão). Caso 23 decidido pelo usuário (2026-12-06, decisão 169): o código já inclui o inativo com saldo no fechamento e a composição dos grupos não muda; o `downgrade` não verificado foi aceito (Revisão 2 da spec). Commit na `feat/count-and-label`: `feat(stock-count): add closing cycles and late counts`.
   - **B:** Inventory 39 e 40 (Sonnet). **Inventory 39 concluída (2026-12-06):** perda do insumo e do lote no livro, descarte com justificativa, estorno da perda, `post_order_loss`, o app do cozinheiro só consulta; migração `d9eac3448fcc` (`upgrade head`, `alembic check` e o ciclo `downgrade -1` → `upgrade head` ok, **verificado em 2026-12-07** no banco local). Ver as Revisões 1 e 2 da spec. **Inventory 40 concluída (2026-12-06):** Saída, Perda e Ajuste manuais de volta em `POST /inventory/movements`, semi só no "Sem lote", estorno dos quatro tipos; sem migração.
   - **C:** Stock-Count 30 e Inventory 38 (Sonnet). **Stock-Count 30 concluída (2026-12-07):** CMV por ciclo fechado (`GET /cmv`, `GET /cmv/cycles/{id}`), `cycle` no relatório, perdas pelo livro, vendas desligadas, aba de perdas declaradas removida; `hypothesis` **não entrou** (o `uv add --dev` foi recusado pelo classificador da sessão), os casos 01 a 08 rodam como propriedades com semente fixa; sem migração. **Inventory 38 concluída (2026-12-06):** leitura como baixa total, estorno da leitura pelo admin (`reverse_label_use`), `reissue_label` na contagem, `get_label_exits`; devolução e sobra saem da API e do lote do aparelho; 25 casos novos; sem migração. Os testes da contagem e da produção que partiam de devolução ou de leitura parcial passam a usar `legacy_return` e `legacy_pot_read` (`tests/modules/inventory/label_helpers.py`). A leitura dentro da OP, o aviso de validade e o `origin_corrected` saíram na Production 22 (2026-12-07).
   - **D:** Stock-Count 31 e Production 22 (Sonnet).
   - **E:** Operational 12 (Sonnet).
   - **Revisão das specs de frontend 10 a 15** com os frames aprovados e a troca de rótulo (Haiku).
   - **F1 a F4:** frontend (Haiku).
   - **Verificação final C1 a C11.**
   - **PR para a `develop`:** só com autorização do usuário.
8. **Modelos:** Sonnet nas specs de regra de negócio (Bloco 0, A2, B, C, D e E); Haiku nos docs e nas specs de frontend.

## 8. Estado congelado da série ADR-003 (2026-12-06, 90% do limite de uso)

Processo congelado pelo usuário no fim de 2026-12-06. **Retomado pelo usuário em 2026-12-07.** Desde então entraram no `origin`: a **Stock-Count 30 (C)** (`0f3298f`, merge `464b1fe`), o **D5** (`3c18829`), a **Stock-Count 31** (`33809f4`) e a **Production 22** (`7faff3e`). Os downgrades da Stock-Count 31 e da Production 22 foram confirmados pelo usuário. Ao continuar, conferir o `origin` antes de qualquer coisa.

### 8.1. Concluído no `origin` (`feat/count-and-label`)

| Commit | O que é |
|--------|---------|
| `df79ce6` | Inventory 37: datas do estorno por ciclo e leituras por ciclo. Divergência da 149 resolvida pela opção (a) (Revisão 2) |
| `61f9f6b`, `c29bc52` | Registro das aprovações (acordo, Revisão 10; links; índices) |
| `15ae768`, `5ba332c` | Stock-Count 29: fechamento e contagem tardia. Caso 23 conferido com a 169. Downgrade **não verificado**, aceito pelo usuário |
| `1a27573`, `360154a` | Bloco 0, D3: diferença positiva mantém o estoque atual |
| `3c766e0`, `19bd8f6`, `7c3e055` | D4, lado do inventory: `post_count_discards`, migração `9e0dff833a45` (waste). Downgrade verificado |
| `62fac45`, `b5f1991` | D4, ligação na validação: `discards` no `ValidateRequest` gravam a linha waste na mesma transação. Revisão 7 da Stock-Count 16 |
| `a8b1d77` | Inventory 39: perda no livro, app do cozinheiro só consulta. Migração `d9eac3448fcc`; downgrade **verificado** em 2026-12-07 (Revisão 2 da spec) |
| `8b30a6c` | Inventory 40: Saída, Perda e Ajuste manuais de volta. Sem migração |
| `e144626` | Inventory 38: leitura como baixa total e estorno da leitura. Sem migração |
| `0f3298f` | Stock-Count 30: CMV por ciclo fechado (`GET /cmv`, `GET /cmv/cycles/{id}`), relatório sem vendas, perdas pelo livro. Sem migração. Os casos 01 a 08 entraram como propriedades com `hypothesis` só depois, em `f1adf8d` (Revisão 2 da spec) |
| `3c18829` | D5: `read_reversals` e `password` em `ValidateRequest` (decisão 172), estorno da leitura na mesma transação da validação. Sem migração |
| `33809f4` | Bloco D, 1ª migração: Stock-Count 31 (etiqueta não encontrada classificada por `unread_labels`/`discards`, pote irregular, devolução só por contagem ou descarte). Migração `c7e41a9b5d08`; `downgrade -1` **verificado** em 2026-12-07 com a autorização do usuário |
| `1f5adcf`, `56e930a`, merge `4935221` | Operational 12 (E): perda por lote no aparelho com PIN; sem migração informada pela sessão. 2.767 testes passando relatados pela sessão (não rodados de novo pelo coordenador). Spec em `operational/completed/` |
| `d512b3c`, `3f3c589`, merge `2a025284` | Revisão de frontend (item 5): notas nas specs 07 a 12, 19 e 20; rótulos "Estoque atual" no Figma; confirmações do usuário aplicadas |
| (commit da Operational 13, ver `git log`) | Operational 13 (frontend): menu do aparelho com Insumos e sem Movimentações; perda pela linha do insumo, com confirmação e PIN no fim (`DeviceLossDialog`); leitura do aparelho só de baixa. Saíram o diálogo de perda e a Movimentações do aparelho. Sem migração. Sem frames aprovados (autorização do usuário). Ficou: a ponte `useDeclaredLoss.ts` segue por decisão (a), sem consumidor de produção; `LabelWholeLotPanel`, `LabelReturnPanel` e `LabelLeftoverPanel` órfãos; verificação no navegador do aparelho não feita. |
| `7faff3e` | Bloco D, 2ª migração: Production 22 (check `labels_read` na conclusão, sem leitura dentro da OP, validade só pelo modo, cancelar com perda grava `waste` até o saldo, `loss_short`, cozinheiro só lê no app). Migração `c8c1681ad041`; `upgrade head`, `downgrade -1` e `alembic check` **verificados** em 2026-12-07 com a autorização do usuário (Revisão 1 da spec) |
| este commit (`feat(stock-count): closing cycles, pending resolution and counting screens`; hash no `git log`) | Stock-Count 32 (F, Haiku), frontend: conferência, gaveta de pendências com a resolução no card, validação F05n, resultado sem Causa, Visão Geral com o aviso do ciclo e a coluna Composição, progresso, medição, envio e leitor (blocos 1 e 5 da rodada 5). Ficou de fora: CMV por ciclo (bloco 3, duas propostas sem escolha), relatório (bloco 4), pote irregular, sem medição no fechamento e "Contar os que faltaram" (sem frame), F04n na medição e o estorno pelo detalhe do lote (bloco 2, Production). Suíte completa do frontend: 338 arquivos, 2524 testes passando; `vue-tsc` e `npm run lint` sem erros. Ver Revisão 3 da spec |
| este commit (`refactor(inventory): remove orphaned device label panels and the correction path`; hash no `git log`) | Operational 13, Revisão 2 (2026-12-07, decisões do usuário): saem os painéis órfãos `LabelWholeLotPanel`, `LabelReturnPanel` e `LabelLeftoverPanel`, a ponte `useDeclaredLoss.ts` (a decisão (a) fica superada) e o "Ler a etiqueta certa" (A13) do aparelho. `corrects_use_id` segue no contrato e no backend, sem envio do frontend. Sem migração |
| este commit (`fix(stock-count): ask the admin password only when validating the count`; hash no `git log`) | Stock-Count 32, Revisão 4 (2026-12-07, decisão do usuário): a senha do estorno da leitura é pedida só na validação; o modal D06c-3b não pede senha. Resolve o conflito com a §12 da spec |
| este commit (`feat(stock-count): irregular pot dialog in the review`; hash no `git log`) | Stock-Count 32, Revisão 5 (2026-12-07, decisão do usuário): pote com peso irregular sem frame, pelo texto da spec (`IrregularPotDialog`, "Aceitar o peso" com motivo e "Emitir nova etiqueta", ou "Pedir recontagem"; `irregular_pots` na validação). **F04n só confirmação não implementado:** o backend exige a justificativa (`found_labels` `justify` com `reason` de 10 caracteres; checagem do banco em `outcome_reason`); precisa de decisão (backend ou texto fixo). Suíte completa do frontend: 337 arquivos, 2524 testes passando; `vue-tsc` e lint sem erros |
| este commit (`feat(stock-count): CMV by closed cycle with the cycle list and the count report`; hash no `git log`) | Stock-Count 32, Revisão 6 (2026-12-07, sessão filha Sonnet): §10.5 a §10.7 com o G03a (proposta A) e o G01i-1; a página de CMV e o relatório passam ao formato de ciclos do backend. Saíram `CmvDayChart`, `CmvDaysTable` e `CmvSealNotice`. Sem backend, sem migração. Ficaram de fora o G02n e os textos do G06n (a aprovar) e a coluna "Validada em" (sem campo no contrato). Seis componentes do relatório antigo ficaram sem uso (apagar é pergunta). Suíte completa do frontend: 338 arquivos, 2541 testes passando; `vue-tsc` e `npm run lint` sem erros. Ver Revisão 6 da spec |
| `48ff5f2` | Stock-Count 32, Revisão 11 (2026-12-07): F04n mantém o campo de justificativa (10 a 500 caracteres, já no código desde `6335559`). O aviso "Imprima a nova etiqueta do lote" do §10.4 fica **bloqueado** (o resultado não traz o estado de impressão da etiqueta). Só documentação |
| `eedda69` | Stock-Count 32, `ClosingMissingBlock`: "Sem medição no fechamento" na conferência, como aviso que não bloqueia a validação (decisão 145). Sem frame |
| `13e4f90` | Stock-Count 32, `LateCountDialog`: "Fechamento completo" ou "Faltam {n} insumos sem medição" no resultado, e "Contar os que faltaram" (admin) abre a tardia com responsável, modalidade e "Iniciar agora". Sem frame: textos propostos (Revisão 11). Suíte completa do frontend: 341 arquivos, 2549 testes passando; `vue-tsc`, `npm run lint` e `check_harness.py` sem erros |
| este commit (`feat(stock-count): partial count report with the counted items`; hash no `git log`) | Stock-Count 32, Revisão 13 (2026-12-07, G02n aprovado pelo usuário): relatório da contagem parcial com o aviso "Contagem parcial: não fecha ciclo" e a tabela "Consumo dos itens contados" (Saída e Valor), sem CMV nem botão "Ver CMV por período". Sem backend, sem migração, sem dependência. Testes e verificação: ver o relatório da sessão |
| este commit (`feat(stock-count): report whether the label of an accepted pot waits for its print`; hash no `git log`) | Stock-Count 32, Revisão 14 e Stock-Count 31, Revisão 3 (2026-12-07, decisão do usuário): `label_pending` nos `details` do evento `pot_accepted` da trilha, lido do estado atual da etiqueta do lote. Aditivo, sem migração; tela do aviso fora desta entrega |
| este commit (`test(stock-count): prove that a failed discard writes nothing`; hash no `git log`) | D4, "tudo ou nada" (2026-12-07): teste que grava a baixa e o descarte e falha o descarte; nada fica (movimentações, etiquetas, `outcome`, evento `validated`). Falha sem o savepoint. Sem mudança de código de produção (Stock-Count 16, Revisão 11; Stock-Count 31, Revisão 4) |
| este commit (`feat(stock-count): preview the pendencies with the discards chosen so far`; hash no `git log`) | D4, descartes nas pendências (2026-12-07, opção A do usuário): `POST /executions/{id}/preview-pendings`, sem gravar e sem migração. Stock-Count 16, Revisão 12; Stock-Count 32, Revisão 15. Tela fora desta entrega |
| `4811d36b`; este commit | Stock-Count 32, Revisões 16 e 17 (frontend): aviso "Imprima a nova etiqueta do lote" no resultado (`4811d36b`) e prévia das pendências com os descartes na gaveta (`PendingsDrawer`, este commit). Sem backend nem migração |

### 8.2. Em andamento

Nada rodando (2026-12-07, depois da Production 22). A sessão da Stock-Count 30 (`session_015bxmAW6v934K9urXnZ7Dcx`) terminou em 2026-12-07 com status `completed`. Pontos a conferir na verificação final: a sessão relatou **1620 testes** passando depois do merge, e a última suíte completa registrada (8.3, item 2) foi 2708. O `hypothesis`, autorizado pelo usuário, entrou depois, em `f1adf8d`. **Conferido em 2026-12-07:** a rodada completa em `464b1fe` deu 2703 passando e 0 falhando, o que cobre a dúvida dos 1620 testes. Depois dela entraram `bb961d7`, `3c7e0b2` e `f1adf8d`. O registro de C1–C11 (`157f4f2`) fala em 2.702 passando no código de `3c7e0b2`. Não há registro de rodada no estado atual do `origin`.

- ~~**Stock-Count 30 (C, parte 2)**~~ **Concluída (2026-12-07):** a spec está em `specs/stock-count/completed/` com status "Concluída (2026-12-07)" e já está no `origin` no commit `0f3298f` (`feat(stock-count): CMV by closed cycle and a count report without sales`), feito fora da sessão de registro. Sem migração; a `hypothesis` entrou depois, em `f1adf8d` (Revisão 2 da spec). Registro original: sessão `session_015bxmAW6v934K9urXnZ7Dcx`, Sonnet, nível padrão.
- **G06n (textos aprovados em 2026-12-07, Stock-Count 32 Revisão 10):** aplicados os textos do relatório ("Contagem parcial"), do CMV por período ("Ciclo incompleto" por ciclo, "Ciclo revisado" e o vazio com as datas). Pendente: "Ciclo incompleto" e "Contagem estornada" no relatório (contrato), e os estados que pedem dado que o contrato não tem. Commit no `feat/count-and-label`, sessão filha do coordenador ADR-003.

### 8.3. Pendências de decisão do usuário

1. ~~**Downgrade da `d9eac3448fcc` (Inventory 39)**~~ **Resolvida (2026-12-07):** o ciclo `downgrade -1` → `upgrade head` rodou no banco local e passou (Revisão 2 da spec).
2. ~~**Suíte completa da Inventory 40:**~~ **Resolvida (2026-12-07):** rodada completa em `464b1fe` (`TEST_DB=local uv run pytest`): 2703 passando, 0 falhando. Ainda vale uma rodada na verificação final (§8.5, item 7).
3. **Ciclo incompleto no relatório (Stock-Count 32, Revisão 12):** divergência do frame G06n, aceita pelo usuário. O texto antigo fica: "Ciclo incompleto: faltam insumos sem medição."
4. **"Contagem estornada" no relatório (Stock-Count 32, Revisão 12):** divergência aceita por hora, sem implementar. Pede contrato novo (`COUNT_REVERSED`).
5. **Estados sem dado no contrato (Stock-Count 32, Revisão 12):** "Antes da primeira contagem completa", "Período começa antes do primeiro fechamento" e "Custo incompleto numa produção do ciclo": divergência aceita por hora, sem implementar.
6. **"Primeira contagem do insumo" (Stock-Count 32, Revisão 12):** divergência aceita por hora, sem implementar.
7. **"Permissão negada" (Stock-Count 32, Revisão 12):** não conferido nesta entrega.

### 8.4. Pontos abertos do D4 (não bloqueiam a fila)

- ~~Os descartes ainda não aparecem na listagem de pendências (`/pendings`).~~ **Feito (2026-12-07, opção A do usuário):** `POST /executions/{id}/preview-pendings` recebe os `discards` e devolve as pendências com `discarded_labels`, sem gravar (Stock-Count 16, Revisão 12). O `GET /pendings` não muda. A tela ainda não usa a rota.
- ~~Falta um teste de rollback que prove o "tudo ou nada" quando um descarte falha.~~ **Feito (2026-12-07):** `test_d4_a_discard_that_fails_writes_nothing` (`test_write_off_api.py`); o savepoint já desfazia tudo, sem mudança de código de produção (Stock-Count 16, Revisão 11; Stock-Count 31, Revisão 4).
- A classificação obrigatória antes de validar (Q4C) é da Stock-Count 31, não do D4.

### 8.5. Fila para retomar, nesta ordem

1. ~~**Concluir a Stock-Count 30 (C)**~~ **Concluído:** no `origin` no commit `0f3298f` (2026-12-07); spec em `completed/`.
2. ~~**D5 (Sonnet, esforço alto):** `read_reversals` e `password` em `ValidateRequest` (decisão 172).~~ **Concluído (2026-12-07):** código em `3c18829`, merge no `origin` em `464b1fe`. O usuário aceitou a ordem nova do estorno (depois da gravação da baixa, na mesma transação, e não antes do plano): Revisão 9 da Stock-Count 16. A suíte completa do backend rodou em `464b1fe`: 2703 passando, 0 falhando (a falha de fuso de `test_report_api.py::test_direct_use_with_sales` foi corrigida em `631f965`).
3. **D (Sonnet):** ~~Stock-Count 31~~ **concluída (2026-12-07)**, ~~Production 22~~ **concluída (2026-12-07)**, com a migração `c8c1681ad041`, `downgrade -1` **verificado** (a Stock-Count 31 também). Cada `downgrade` precisa da confirmação do usuário.
4. ~~**E (Sonnet):** Operational 12 (perda pelo lote no aparelho, com PIN)~~ **Concluída (2026-12-07):** liberada pelo usuário com a C8 aceita e a verificação no navegador como pendência; no `origin` em `4935221`.
5. ~~**Revisão das specs de frontend 10 a 15 (Haiku):**~~ **Parcial (2026-12-07):** revisadas as specs 07 a 12, 19 e 20 (uma nota de revisão por spec, decisões 168 a 178 aplicadas) e a troca "Esperado" → "Estoque atual" feita no Figma (11 textos da Rodada 2 · F; a Rodada 5 já trazia a grafia nova). **Em aberto:** spec 32 não revisada nesta rodada (13, 14 e 15 revisadas, linhas abaixo); frases "o saldo esperado…" da Rodada 2 · E sem redação confirmada; "ESPERADO VENDAS" e "CONSUMO ESPERADO" como pendência de revisão da feature. Confirmações de 2026-12-07 aplicadas: 10 rótulos "Estoque atual: X", justificativa mínima de 10 caracteres, entrada na sobra com custo sem justificativa. Detalhes e motivos na seção 8 de [`figma/REVISOES-DAS-SPECS.md`](./figma/REVISOES-DAS-SPECS.md).
   - Stock-Count 13, Revisão 3 (2026-12-07): rótulo "Estoque atual" nos pontos de tela (R23, `dl` da §7.3 e §7.4, item 22 da §10); nenhuma decisão de 168 a 178 toca a spec. Sem pendência nova.
   - Stock-Count 14, Revisão 3 (2026-12-07): rótulo "Estoque atual" em "esperado, físico e diferença" (§6.3). Redação fechada pelo usuário (2026-12-07): "O estoque atual aparece durante a contagem." (§6.7, Revisão 4). Falta trocar a frase no Figma, que não foi feito nesta sessão.
   - Stock-Count 15, Revisão 5 (2026-12-07): spec de backend. A decisão 168 pede guarda de admin no POST com `code` (§4, caso 08), e a spec não tem a guarda. Sem troca de rótulo.
6. **F1 a F4 (Haiku):** Inventory 41 e 42; Production 23 e Transactions 21; ~~Operational 13~~ **Operational 13 concluída (2026-12-07)**, sem frames aprovados (autorização do usuário), ponte `useDeclaredLoss.ts` mantida (decisão a); Stock-Count 32.
7. **Verificação final C1 a C11** (skill `verify`), com uma suíte completa do backend. **Feita em 2026-12-07 no commit `3c7e0b2`: 10 ✅ (C1 a C7, C9, C10 e C11), 0 ❌, 1 ⛔ (C8)**, tudo pela API real contra o Postgres local. C3 e C6 são ✅ de prevenção (o sistema recusa a contagem sem os itens e marca o ciclo `incomplete`; não gera os R$ 133,60 e R$ 28,00 do acordo). O C8 fica ⛔ porque o acordo não dá os dados do cenário para chegar aos R$ 69,00 (o princípio, R$ 12,00 de diferença de preço no CMV, foi provado: R$ 60,00 contra R$ 48,00). **Nenhum cenário foi provado no navegador:** a tela de CMV, o relatório da contagem e as Movimentações (perdas declaradas e "Minhas movimentações") ainda chamam rotas removidas ou esperam o formato antigo. Suíte completa e detalhes em [`VERIFICACAO-C1-C11.md`](./VERIFICACAO-C1-C11.md). **Atualizado em 2026-12-07 (aceite do usuário):** o C8 passa a ✅ parcial (prova de princípio, aceita pelo usuário; o R$ 69,00 não foi reconstruído, script da simulação fora do repositório). Resultado final: **10 ✅, 1 ✅ parcial (C8), 0 ❌, 0 ⛔**. Ver [`VERIFICACAO-C1-C11.md`](./VERIFICACAO-C1-C11.md).   - **C8 no navegador (registrado em 2026-12-07, sessão filha):** a verificação ponta a ponta do C8 no navegador, com Docker, **não foi feita na nuvem** e não está verificada. Quem roda é o usuário, no computador dele (`C:/dev/ristoapp`). O status acima (✅ parcial, por aceite do usuário) não muda: esta linha só diz que a parte de navegador segue pendente até o usuário rodar e relatar. **Feita em 2026-12-07, no computador do usuário (commit `bd830f9`):** R$ 69,00 reconstruído e provado na API e nas telas (relatório e CMV por período), contraprova R$ 57,00; o C8 passa a ✅. Relatório em [`VERIFICACAO-C8.md`](./VERIFICACAO-C8.md).
8. **PR para a `develop`:** só quando o usuário pedir.

### 8.6. Regras de processo que continuam valendo

- **Toda sessão filha é aberta com `effort: high`**, sem exceção (pedido do usuário em 2026-12-07). Sessões abertas antes dessa regra rodam no padrão: a revisão de frontend (`session_015bxmAZCbnbe2cPzJZyVWHU`) e a F1 (`session_015bxmAWxGm8qXNsutneLV6d`, Inventory 41 e 42).

- Uma sessão filha por bloco. A sessão filha não avisa quando termina: a verificação é agendada pelo coordenador.
- Migrações: uma por vez, com a cabeça atual do Alembic como `down_revision`. Nunca editar migração já aplicada.
- Um commit por spec concluída. Push só em `feat/count-and-label`. Nunca `main`, `develop`, force push, `--no-verify` ou PR sem pedido.
- Formatação: nunca rodar formatador no repositório inteiro. Só nos arquivos editados, com a versão fixada pelo projeto (`uv run ruff`), e só se o arquivo já passava no `--check`.
- Nunca usar `git checkout -- .`, `git restore .` ou equivalentes para descartar alterações de outra sessão.
