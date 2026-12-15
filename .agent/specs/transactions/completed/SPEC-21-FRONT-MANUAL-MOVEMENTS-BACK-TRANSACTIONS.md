# Transactions 21 — Movimentações do admin de volta: Saída, Perda e Ajuste, sem a aba de perdas (tela)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (frontend, 2026-12-07). Figma conferido em 2026-12-07 (§17); verificação no navegador não feita |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 40, Inventory 39, Stock-Count 30 (aba removida no backend); Inventory 41 e Production 23 (tiram do app os botões que abriam o diálogo de perda) |
| Bloqueia     | — |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 149, 152, 159, 160 e 164 (Revisão 7); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.6 e §2.7; frames originais da Transactions em [`figma/LINKS.md`](../../../docs/transactions/figma/LINKS.md) (`317-1186`, `317-585`, `317-2`) e J01 a J03 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md); tela anterior: commit `5df7336^` (`features/movements`) |

## 1. Objetivo

A tela de Movimentações do admin e do estoquista **volta à versão anterior à Transactions 20** (164): "Nova movimentação" com Entrada, **Saída**, **Perda** e **Ajuste**, e estorno dos quatro pelo admin. Ficam da Transactions 20 a data do recebimento na Entrada e os selos dos tipos novos (contagem, leitura, produção). Saem a aba **"Perdas declaradas"** (164) e a tela **"Minhas movimentações"** do cozinheiro (159).

## 2. Escopo

**Dentro do escopo**
- Gaveta "Nova movimentação" com os quatro tipos (§10.1); Saída, Perda e Ajuste sem campo de data (149).
- Menu da linha com "Estornar" para Entrada, Saída, Perda e Ajuste sem origem (admin).
- Aviso do semi-preparado com lote (`SEMI_LOT_MANUAL_NOT_ALLOWED`).
- Saem: aba "Perdas declaradas" e seus componentes; `MyMovementsView` e a rota `/minhas-movimentacoes`; o `DeclaredLossHost` do `App.vue` (o diálogo de perda do app). Ficam `DeclaredLossFields`, `useLossItemSearch` e `toLossFeedback`, que o diálogo do aparelho usa.

**Fora do escopo**
- Perda do cozinheiro no aparelho: Operational 13. Movimentações do aparelho: saem na Operational 13.
- Atalhos antigos `?novo=saida` e `?novo=ajuste` (Transactions 19): continuam recusados (D3).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/movements/components/MovementDrawer.vue` | alterar | Quatro tipos (§10.1) |
| `frontend/src/features/movements/composables/useMovementForm.ts`, `useCreateMovement.ts` | alterar | Corpo por tipo (§7) |
| `frontend/src/features/movements/schemas/` (formulário e movimentação) | alterar | Schemas zod dos quatro tipos |
| `frontend/src/features/movements/components/MovementActionsMenu.vue` | alterar | "Estornar" para os quatro tipos sem origem |
| `frontend/src/features/movements/views/MovementsView.vue` | alterar | Sem abas |
| `frontend/src/features/movements/components/DeclaredLossesTab.vue`, `DeclaredLossesTable.vue`, `DeclaredLossesSummaryCards.vue`, `DeclaredLossesFilters.vue`, `DeclaredLossActionsMenu.vue`, `DeclaredLossDrawer.vue`, `DeclaredLossDialog.vue`, `DeclaredLossHost.vue`, `CancelLossDialog.vue` | remover | Aba de perdas e o diálogo de perda do app |
| `frontend/src/features/movements/views/MyMovementsView.vue` (e stories e testes) | remover | "Minhas movimentações" (159). `MyMovementsTable`, `MyMovementBadge` e `MyMovementActionsMenu` ficam: a Movimentações do aparelho os usa até a Operational 13, que os apaga (D4) |
| `frontend/src/features/movements/composables/useDeclaredLossesFilters.ts`, `useMyMovements.ts` | remover | Só a aba e "Minhas movimentações" usavam |
| `frontend/src/features/movements/composables/useDeclaredLosses.ts` | alterar | Fica só `toLossFeedback`, usado pelo diálogo do aparelho |
| `frontend/src/features/movements/route.ts` | alterar | Sai `MY_MOVEMENTS_ROUTE_NAME` |
| `frontend/src/features/movements/service.ts`, `types.ts`, `constants.ts`, `utils.ts`, `fixtures.ts` | alterar | Saem a lista e o resumo das perdas e `listMyMovements`; entram os corpos dos quatro tipos |
| `frontend/src/App.vue` | alterar | Sai o `DeclaredLossHost` do app. A ponte `shared/composables/useDeclaredLoss.ts` fica: o aparelho a usa (Operational 13) |
| `frontend/src/features/movements/README.md` | alterar | Tabela de arquivos |
| Testes `*.test.ts` dos arquivos acima | alterar ou remover | §16 |

## 4. Inventário do Figma

**Conferido em 2026-12-07 (§17).** Divergências com os frames antigos registradas. A rodada de design da série ADR-003 deve trazer: a gaveta com os quatro tipos sobre o J02 (Entrada com recebimento) e o `317-2` (Saída), e o J01 sem a aba "Perdas declaradas". Até lá, a referência é a tela do commit `5df7336^` com o J01 a J03. Os textos de tela abaixo são **propostos**, a confirmar na rodada.

## 5. Estrutura de arquivos

```
frontend/src/features/movements/
├── components/MovementDrawer.vue          alterar: Entrada, Saída, Perda e Ajuste
├── components/MovementActionsMenu.vue     alterar: "Estornar" nos quatro tipos
├── composables/useMovementForm.ts         alterar: corpo por tipo
├── composables/useCreateMovement.ts       alterar
├── composables/useDeclaredLosses.ts       alterar: fica só toLossFeedback
├── views/MovementsView.vue                alterar: sem abas
├── views/MyMovementsView.vue              remover
├── components/DeclaredLosses*, DeclaredLossActionsMenu, DeclaredLossDrawer,
│   DeclaredLossDialog, DeclaredLossHost, CancelLossDialog   remover
└── route.ts, service.ts, types.ts, constants.ts, utils.ts, fixtures.ts   alterar
frontend/src/App.vue                       alterar: sai o DeclaredLossHost
```

## 6. Rota e navegação

- `/movimentacoes` (admin, estoquista): sem as abas; só a lista.
- `/minhas-movimentacoes`: removida; o item "Movimentações" some do menu do cozinheiro (159). Link antigo cai no 404 do app.

## 7. Contrato consumido

| Endpoint | Uso |
|----------|-----|
| `POST /inventory/movements` | `movement_type` = `purchase` (como hoje), `production_use`, `waste` ou `stock_adjustment` (Inventory 40) |
| `POST /inventory/movements/{id}/reversal` | Estorno (admin), como hoje |
| `GET /inventory/movements`, `/summary` | Como hoje |

## 8. Schemas

Um schema zod por tipo, espelhando os corpos da Inventory 40: Saída e Perda com `item_id`, `quantity`, `unit`, `reason` (3 a 200), `notes`; Ajuste com `direction` e `unit_price` só no aumento; Entrada como hoje.

## 9. Dados

- `movementsService.create(body)`: o mesmo `POST /inventory/movements`, com o corpo de cada tipo. Depois de gravar, invalida as chaves da lista e do resumo de movimentações (as de `constants.ts`), como a Entrada faz hoje.
- `movementsService.reverse(id, body)`: sem mudança.
- Saem `declaredLossesService.list`, `declaredLossesService.summary` e `listMyMovements`, e as chaves de cache delas.

## 10. Componentes

### 10.1. Gaveta "Nova movimentação"

Seletor de tipo (Entrada, Saída, Perda, Ajuste), como no `5df7336^`. Entrada mantém "Recebido em". Saída, Perda e Ajuste mostram o aviso "Lançado com a data de hoje." (proposto). Para insumo semi-preparado, a gaveta avisa "Semi-preparado: este lançamento mexe só no 'Sem lote'." (proposto).

### 10.2. Lista

Sem abas. Os selos dos tipos da Transactions 20 continuam; "Perda" cobre perda do cozinheiro, perda pelo lote, descarte e perda manual.

## 11. Ações e erros

| Código | Mensagem na tela (proposta) |
|--------|------------------------------|
| `SEMI_LOT_MANUAL_NOT_ALLOWED` | A do servidor, no topo da gaveta, com o link "Ver lotes" para a tela de Lotes e Validade |
| Saldo insuficiente | A do servidor, no campo de quantidade |
| `MOVEMENT_NOT_REVERSIBLE` (descarte de vencido) | "Este lançamento não pode ser estornado." |

## 12. Especificação técnica

- **Quem vê o quê:** o seletor de tipo aparece para admin e estoquista; "Estornar" só para o admin, e só quando a linha vem com `is_reversible`.
- **Semi-preparado:** o aviso do "Sem lote" usa o `kind` do insumo escolhido na busca (`MovementItemOut.kind`, Inventory 36).
- **Data:** a gaveta só manda `received_at` na Entrada; nos outros tipos o campo não existe no formulário nem no corpo.
- **Remoção:** o `App.vue` deixa de montar o `DeclaredLossHost`; a ponte `useDeclaredLoss` continua até a Operational 13.

## 13. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A Saída volta com Perda e Ajuste, na mesma rota | Resposta Q7A do usuário (2026-12-06); Inventory 40 D1 e D2 |
| D2 | Sem data em Saída, Perda e Ajuste | 149 |
| D3 | Os atalhos antigos continuam recusados | A contagem já grava a diferença; "Ajustar estoque" depois de validar gravaria duas vezes |
| D4 | O que só a Movimentações do aparelho usa sai na Operational 13 | Cada spec apaga o que é dela; o aparelho continua funcionando entre as duas |

## 14. Ajustes em outras specs

- **Transactions 20** (concluída): nota de revisão "gaveta só de Entrada e aba 'Perdas declaradas' substituídas pela Transactions 21 (decisões 159 e 164)".
- **Inventory 34** (concluída): nota de revisão "'Minhas movimentações' sai (159; Transactions 21)".
- **Transactions 19** (concluída): nota de revisão "os atalhos `?novo=saida` e `?novo=ajuste` continuam recusados (Transactions 21 D3)".

## 15. Critérios de aceite

- [x] Admin e estoquista lançam os quatro tipos (testes da gaveta, casos 01 a 03); o estorno não mudou nesta spec (testes do `ReversalDialog` e do `MovementActionsMenu`).
- [x] A aba "Perdas declaradas" e "Minhas movimentações" não existem; o menu do cozinheiro não tem Movimentações (testes de `router`, `route` e `MovementsView`).
- [x] Recusa do semi com lote aparece com o link para os lotes (`useCreateMovement`, caso 04 da gaveta).
- [x] `npm run test` (suíte do lado afetado, sem `LabelReadingHost.test.ts`), `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` verdes.
- [ ] Verificação no navegador com a skill `verify` ao fim da série: **não feita** (§17).

## 16. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `MovementDrawer.test.ts` | Trocar o tipo para Saída, Perda e Ajuste | Campos de cada tipo; sem "Recebido em" |
| 02 | `MovementDrawer.test.ts` | Ajuste para cima sem preço | Erro no campo, sem chamada |
| 03 | `useCreateMovement` (teste) | Enviar cada tipo | Corpo igual ao da Inventory 40 |
| 04 | `MovementDrawer.test.ts` | `SEMI_LOT_MANUAL_NOT_ALLOWED` | Aviso com "Ver lotes" |
| 05 | `MovementActionsMenu.test.ts` | Linha de Perda sem origem, admin; estoquista | "Estornar" visível; escondido | (teste existente, sem alteração: admin vê "Estornar"; o caso do estoquista não foi acrescentado, §17) |
| 06 | `MovementsView.test.ts` | Abrir a página | Sem abas |
| 07 | `route.test.ts` | `/minhas-movimentacoes` | Não existe; o cozinheiro não tem o item no menu |

## 17. Registro da implementação (2026-12-07)

**Feito:** a gaveta "Nova movimentação" com os quatro tipos (Entrada, Saída, Perda e Ajuste, com o sentido "Aumentar" ou "Diminuir" no Ajuste); a Entrada com a data do recebimento; o custo só na Entrada e no Ajuste para cima, com o preço vindo do custo médio quando existe; a recusa do semi com lote com o link "Ver lotes"; a lista sem abas, sem "Perdas declaradas" e sem "Minhas movimentações"; a rota `/minhas-movimentacoes` retirada e o menu do cozinheiro sem Movimentações.

**Divergências e decisões do implementador (para revisão):**
- Apagado `schemas/losses-filters.schema.ts` (e o teste). Não estava em "Arquivos afetados"; só a aba de perdas o usava. Registrado como arquivo de apoio.
- Apagados da web: `CancelLossDialog`, `DeclaredLossActionsMenu`, `DeclaredLossDialog`, `DeclaredLossDrawer`, `DeclaredLossHost`, `DeclaredLossesFilters`, `DeclaredLossesSummaryCards`, `DeclaredLossesTab`, `DeclaredLossesTable`, `MyMovementsView` (com stories e teste), `useMyMovements`, `useDeclaredLossesFilters`. Ficaram para o aparelho (Operational 10): `DeclaredLossFields`, `useLossItemSearch`, `MyMovementsTable`, `MyMovementBadge`, `MyMovementActionsMenu`, `DeviceDeclaredLossHost`, `DeviceDeclaredLossDialog`, `useDeclaredLoss` (ponte) e `useDeclaredLosses`.
- O `App.vue` deixou de montar o `DeclaredLossHost`; a ponte e o host do aparelho ficam.
- Os textos de tela (título, subtítulo, avisos, botões "Registrar entrada / saída / perda / ajuste") são os **propostos** da §10, a confirmar na rodada de design.
- **Conferência do Figma (2026-12-07, lida pelo `node-id`, sem edição no Figma):**
  - **J03 (`1557-7347`, aprovado):** os nove rótulos de "Tipos novos" são os de `TYPE_BADGES` e `TYPE_FILTERS`; "Saída", "Perda" e "Ajuste" ficam só no histórico, como na lista; "Descarte" (filtro) traz as duas perdas. A mensagem de `RECEIVED_AT_IN_FUTURE` é a mesma. Divergência: o texto do cozinheiro ("As ações dele ficam em Minhas movimentações") segue da decisão 159 e não vale mais para a web (Transactions 21 tirou a tela da web).
  - **J02 (`1557-7265`, aprovado em 2026-12-03):** a gaveta de Entrada é a mesma. O aviso "Saída, Perda e Ajuste saíram…" está superado pela decisão de 2026-12-06 (Q7A) e não foi usado.
  - **J01 (`1557-6793`, aprovado em 2026-12-03):** tem as abas "Movimentações | Perdas declaradas", "Declarar perda" e "Nova Entrada". Superado por esta spec (§10.2, sem abas) e não usado.
  - **`317-2` (Saída, frame antigo) e `317-1186` (lista antiga):** divergências que não foram adotadas. (a) O seletor de tipo do `317-2` tem cartões com descrição ("Consumo / Requisição", "Validade / Descarte", "Balanço de inventário"); a implementação usa o `BaseSegmentedControl` com o rótulo, que é o que a §10.1 pede (`5df7336^`). Recomendação: manter o seletor e levar os cartões à rodada de design. (b) O botão "Confirmar Saída de Estoque" do `317-2` não foi adotado: a implementação usa "Registrar saída", no mesmo padrão do "Registrar entrada" do J02. (c) "Responsável e destino" e "Observações adicionais" do `317-2` não foram conferidos campo a campo. (d) O `317-1186` é a lista antiga (cabeçalho "Histórico de Auditoria"); a §10.2 e a Transactions 10 já tiram esse cabeçalho.
  - **Correção feita nesta conferência:** a mensagem de `?novo=saida` e `?novo=ajuste` dizia "Saída, Perda e Ajuste não existem mais", que deixou de ser verdade. Agora diz: "Este atalho não abre mais a gaveta. Use o botão "Nova movimentação"." O atalho continua recusado (D3). Também saiu da `constants.ts` o `KIND_CARDS`, que não tinha uso.
- **Verificação no navegador não feita.** Sem Docker no ambiente, e o Postgres do sistema não respondia nesta sessão. A skill `verify` (fluxo ponta a ponta com API e contas de teste) fica para a rodada de verificação da série.
- **Verificação no navegador não feita** (skill `verify`), inclusive a gaveta e a recusa do semi com lote.
- Caso 05 (menu): o teste existente cobre "Estornar" para o admin; o caso do estoquista não foi acrescentado.

**Testes:** `frontend/src/features/movements`: 28 arquivos e 181 testes verdes. Suíte completa do frontend (`CI=true npx vitest run --exclude "**/LabelReadingHost.test.ts"`): 335 arquivos e 2502 testes verdes. `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` sem erro. O `LabelReadingHost.test.ts` não foi rodado: trava neste ambiente (teste de `inventory`, não tocado por esta spec).
