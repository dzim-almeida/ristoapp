# Transactions 19 — Atalho "Ajustar estoque": o painel de Movimentações abre com o ajuste preenchido

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-25) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Transactions 06](./SPEC-06-FRONT-MOVEMENT-DRAWER-TRANSACTIONS.md) (painel "Nova Movimentação") e [Transactions 14](./SPEC-14-FRONT-LOT-MOVEMENTS-TRANSACTIONS.md) (atalho `?novo=saida`), ambas concluídas |
| Bloqueia     | [Stock-Count 12](../../stock-count/completed/SPEC-12-FRONT-RESULT-HISTORY-STOCK-COUNT.md) |
| Referência   | [Acordo do `stock-count`](../../../docs/stock-count/ACORDO.md) decisões 3 e 14; Figma, em [`figma/LINKS.md`](../../../docs/stock-count/archive/figma/LINKS.md): "23 · Resultado — Contagem concluída" (`1117:2`) e "23-2 · Dica ao passar o mouse no botão de ajuste" (`1121:22`) |

> **Revisão 1 (2026-11-25), na implementação:** (a) `parseMovementPreset(query, canMove)` recebe também o `canMove` (o §6.1 lista "canMove falso → null" entre as regras da função pura); o composable passa o valor do `Ref`. (b) `novo=saida` agora exige `insumo` em formato UUID, como o §6.1 descreve (antes aceitava qualquer texto); a página do lote sempre manda UUID. (c) `sentido` é lido de um `Map`: um nome herdado de objeto (`?sentido=constructor`, `toString`) não vira sentido (achado da revisão; caso 03 confere). (d) O `BaseDecimalInput` devolve 3 casas: o painel mostra "7" e envia `quantity: '7.000'` (caso 14), como no lançamento manual. (e) Fora da lista: `components/movement-lot.test.ts`, onde estavam os testes da Transactions 14 sobre o preset de saída; o auxiliar `openDrawer` passou a montar `{ kind: 'exit', ... }`; o caso 13 dela segue verde. (f) `npx vitest run src/features/movements` 146 testes antes e 190 depois; story `AjustePreenchido` com `axe` sem violações, painel em Ajuste, "Retirar", Filé mignon, 7 kg, "Contagem CT-0031", nenhuma chamada de envio.
> **Revisão 2 (2026-11-26), correções do usuário ([Stock-Count 14](../../stock-count/completed/SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md), item 3):** o resultado da contagem não usa mais este atalho: abre o mesmo `MovementDrawer` na própria tela pelo `StockAdjustmentHost` (novo em `components/`), que recebe o pedido pela ponte `shared/composables/useStockAdjustment.ts` e monta o preset `{ kind: 'adjustment', ... }` deste atalho. O atalho por URL `?novo=ajuste&...` continua, sem mudança, para quem chega por link.
> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 29](../../inventory/completed/SPEC-29-RECEIPT-DECLARED-LOSSES-INVENTORY.md) tira o Ajuste manual: a correção passa a ser a contagem.
> **Revisão (2026-12-03) — [Transactions 20](./SPEC-20-FRONT-RECEIPT-DECLARED-LOSSES-TRANSACTIONS.md):** `?novo=ajuste` e a ponte do `StockAdjustmentHost` não abrem mais o painel: mostram que Saída, Perda e Ajuste saíram (o bruto só baixa na contagem) e respondem `cancelled`. O atalho sai da tela de resultado na Stock-Count 20.
> **Revisão 4 (2026-12-04), [Stock-Count 20](../../stock-count/completed/SPEC-20-FRONT-RESULT-REVERSAL-STOCK-COUNT.md):** o atalho saiu do resultado da contagem; o `StockAdjustmentHost` e a ponte `shared/composables/useStockAdjustment.ts` foram apagados. O atalho por URL `?novo=ajuste` segue como a Transactions 20 deixou.
> **Revisão 6 (2026-12-07), Transactions 21 D3:** os atalhos `?novo=saida` e `?novo=ajuste` continuam recusados (Saída e Ajuste agora se lançam pela gaveta "Nova movimentação", mas o atalho por URL não reabre).

---

## 1. Objetivo

A Contagem não ajusta estoque (decisão 1 do acordo). O resultado de uma contagem **concluída** leva admin e estoquista ao painel de Movimentações já preenchido, para lançarem o ajuste que já existe (`POST /inventory/movements`, tipo Ajuste). Esta spec dá a Movimentações o **atalho de URL** que isso pede: `/movimentacoes?novo=ajuste&insumo=<uuid>&sentido=aumento|reducao&quantidade=7&motivo=Contagem%20CT-0031`. O painel abre em **Ajuste**, com insumo, sentido ("Acrescentar" ou "Retirar"), quantidade e motivo preenchidos, como o `?novo=saida&insumo&lote` da Transactions 14. Nada vai à API até a pessoa confirmar.

## 2. Escopo

**Dentro:** ler e validar os parâmetros; abrir o painel preenchido; limpar a URL ao fechar; testes e story.

**Fora:** mudança no backend, no tipo Ajuste, no custo ou nas regras de saldo (o formulário e a API continuam decidindo e recusam o que não valer); o botão que monta o link (Stock-Count 12); a coluna "Ação" do resultado.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/movements/composables/useMovementPreset.ts` | criar | Lê a query e devolve o preset válido, ou `null` (§6.1) |
| `frontend/src/features/movements/types.ts` | alterar | `MovementPreset` (união dos dois atalhos, §5) |
| `frontend/src/features/movements/views/MovementsView.vue` | alterar | Usa o composable no lugar do `watch` manual; limpa os parâmetros (§6.2) |
| `frontend/src/features/movements/components/MovementDrawer.vue` | alterar | Prop `preset` vira a união; aplica o ajuste (§6.3) |
| `frontend/src/features/movements/composables/useMovementPreset.test.ts` | criar | Casos 01 a 10 |
| `frontend/src/features/movements/components/MovementDrawer.test.ts` | alterar | Casos 11 a 15 |
| `frontend/src/features/movements/views/MovementsView.test.ts` | alterar | Casos 16 a 18 |
| `frontend/src/features/movements/components/MovementDrawer.stories.ts` | alterar | Story `AjustePreenchido` (caso 19) |
| `frontend/src/features/movements/README.md` | alterar | Linha do composable novo (`AGENT.md` §5) |

Conferido (2026-11-25): o atalho vivia num `watch` em `MovementsView.vue` sobre `route.query.novo`, `insumo` e `lote` (só `novo=saida`, `preset = { itemId, lotId }`), e outro `watch` apagava os três parâmetros ao fechar; só admin e estoquista abrem o painel (`canMove`). `MovementDrawer.vue` recebia `preset?: { itemId; lotId } | null` e, ao abrir, fazia `form.reset({...movementFormDefaults(), movementType: 'production_use', itemId, lotId})`; um `reset` **não** passa por `chooseItem` (troca do insumo pelo usuário, que zeraria a quantidade). Depois que o detalhe do insumo chega, `watch(item)` preenche a unidade de exibição quando `values.unit === null`: a quantidade do atalho é **na unidade de exibição do insumo**, sem o link dizer a unidade. O formulário usa `direction: 'increase' | 'decrease'` e `movementType: 'stock_adjustment'`; o motivo tem de 3 a 200 caracteres (`REASON_MIN`, `REASON_MAX`). Ao escolher "Acrescentar" o formulário preenche o custo com a média do insumo (Transactions 06, decisão 21); a spec não mexe nisso. A rota é `movimentacoes` (`roles: ['admin','stockist']`).

## 4. Contrato consumido

Nenhuma chamada nova. O painel envia `POST /inventory/movements` (Ajuste), com os erros e mensagens da Transactions 06.

## 5. Schemas e tipos

`MovementPreset` = `{ kind: 'exit'; itemId; lotId: string | null }` (`?novo=saida`, Transactions 14) | `{ kind: 'adjustment'; itemId; direction: 'increase' | 'decrease'; quantity: string; reason: string }` (`?novo=ajuste`).

Parâmetros do ajuste (em português, como os filtros do módulo):

| Parâmetro | Valor | Regra |
|-----------|-------|-------|
| `novo` | `ajuste` | Seleciona o atalho |
| `insumo` | UUID do insumo | Obrigatório, formato UUID |
| `sentido` | `aumento` ou `reducao` | Obrigatório; vira `increase` ou `decrease` |
| `quantidade` | decimal em ponto fixo ("7", "0.25") | Obrigatória, maior que 0, até 3 casas e no máximo 999999.999; na unidade de exibição do insumo |
| `motivo` | texto | Obrigatório, sem espaços nas pontas, de 3 a 200 caracteres |

## 6. Especificação técnica

### 6.1. `composables/useMovementPreset.ts`

`useMovementPreset(canMove: Ref<boolean>)`: lê `route.query` e devolve `{ preset: Ref<MovementPreset | null>, open: Ref<boolean>, clear(): void }`. A função pura exportada `parseMovementPreset(query)` (com `canMove`, revisão 1) devolve: `novo=saida` com `insumo` UUID → `{ kind: 'exit', itemId, lotId: lote ou null }`; `novo=ajuste` com os quatro parâmetros válidos → `{ kind: 'adjustment', ... }`; **qualquer outra coisa, parâmetro inválido ou ausente → `null`** (o painel não abre e nenhuma mensagem aparece); valor repetido na query (`?insumo=a&insumo=b`) vale o primeiro; `canMove` falso (cozinheiro) → `null`.

`clear()` remove `novo`, `insumo`, `lote`, `sentido`, `quantidade` e `motivo` da URL com `router.replace`, mantendo os outros parâmetros (busca, página). O composable chama `clear()` quando o painel fecha e também quando o preset é inválido (a URL fica limpa).

### 6.2. `views/MovementsView.vue`

Troca o `watch` e o `preset` locais por `const { preset, open: newOpen } = useMovementPreset(canMove)`, mantendo o `newOpen` do botão "Nova Movimentação" (os dois abrem o mesmo painel). O resto da tela não muda.

### 6.3. `components/MovementDrawer.vue`

`preset` passa a `MovementPreset | null`. O `watch` do preset ganha o ramo do ajuste: `selected.value = { value: itemId, label: '' }`, `itemId.value = itemId` e `form.reset({ ...movementFormDefaults(), movementType: 'stock_adjustment', itemId, direction, quantity, reason })`. A unidade fica `null` até o detalhe do insumo chegar; o `watch(item)` existente a preenche com a de exibição. O ramo `exit` é o de hoje. Insumo que não existe mais ou está inativo: o aviso que já existe (`useCreateMovement`, "Este insumo está inativo..."), sem tratamento novo. Semi-preparado: "Acrescentar" e "Retirar" seguem as regras de lote do formulário (Transactions 13).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O atalho é um parâmetro de URL (`novo=ajuste`), não estado compartilhado entre features | Regra 3 do frontend: uma feature não importa outra; a URL é o contrato (como o `?novo=saida`); o link é compartilhável e sobrevive a recarregar |
| D2 | Parâmetro inválido apaga o atalho em silêncio, sem painel e sem erro | Uma URL editada à mão não deve abrir um formulário com dado errado |
| D3 | A quantidade é sempre na unidade de exibição do insumo | O resultado da contagem já mostra a diferença nessa unidade; o link não precisa carregar a unidade |
| D4 | O link não leva custo | O Ajuste "Acrescentar" preenche a média sozinho (Transactions 06, decisão 21); a pessoa pode mudar o preço antes de confirmar |
| D5 | `parseMovementPreset` é função pura e exportada | Testa-se a regra sem montar a tela |

## 8. Ajustes em outras specs e regras

- **Transactions 14 §5:** o `?novo=saida&insumo&lote` passa a ser lido pelo composable novo, com o mesmo resultado (os testes dela continuam valendo).
- **Testes existentes:** os da Transactions 14 sobre o preset de saída mudam de lugar ou de nome, não de comportamento; rodar `npx vitest run src/features/movements` antes e depois.
- A Stock-Count 12 monta o link; os nomes dos parâmetros desta spec são o contrato entre as duas (ela os repete em constantes próprias, sem importar de `movements`).

## 9. Critérios de aceite

- [x] `/movimentacoes?novo=ajuste&insumo=…&sentido=reducao&quantidade=7&motivo=Contagem CT-0031` abre o painel em Ajuste, "Retirar", com o insumo, a quantidade 7 na unidade do insumo e o motivo preenchidos.
- [x] Com `sentido=aumento` o painel abre em "Acrescentar" e o custo vem da média do insumo.
- [x] Parâmetro ausente, inválido ou de cozinheiro: o painel não abre e a URL fica limpa.
- [x] Ao fechar o painel, os parâmetros saem da URL e a busca e a página ficam.
- [x] O atalho `?novo=saida&insumo&lote` da Transactions 14 continua igual.
- [x] Nada é enviado à API sem a confirmação; `vue-tsc`, lint e `npm run test` inteiros verdes.

## 10. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `useMovementPreset.test.ts` | `parseMovementPreset` com `novo=ajuste` e os quatro parâmetros válidos | `{ kind: 'adjustment', direction: 'decrease', quantity: '7', ... }` |
| 02 | `useMovementPreset.test.ts` | `sentido=aumento` | `direction: 'increase'` |
| 03 | `useMovementPreset.test.ts` | `insumo` que não é UUID; `sentido` desconhecido | `null` |
| 04 | `useMovementPreset.test.ts` | `quantidade` zero, negativa, com texto, com 4 casas e acima do máximo | `null` em cada |
| 05 | `useMovementPreset.test.ts` | `motivo` com 2 caracteres, com 201 e só espaços | `null`; com espaços nas pontas e 10 caracteres, vale e vem aparado |
| 06 | `useMovementPreset.test.ts` | Parâmetro ausente | `null` |
| 07 | `useMovementPreset.test.ts` | `?novo=saida&insumo&lote` | `{ kind: 'exit', itemId, lotId }` como hoje |
| 08 | `useMovementPreset.test.ts` | Valor repetido (`insumo=a&insumo=b`) | Vale o primeiro |
| 09 | `useMovementPreset.test.ts` | `canMove` falso | `null` |
| 10 | `useMovementPreset.test.ts` | `clear()` com `busca` e `pagina` na URL | Saem os seis parâmetros do atalho; ficam `busca` e `pagina` |
| 11 | `MovementDrawer.test.ts` | Abrir com o preset de ajuste | Tipo Ajuste, sentido "Retirar", insumo, quantidade e motivo preenchidos |
| 12 | `MovementDrawer.test.ts` | O detalhe do insumo chega depois | A unidade vira a de exibição do insumo e a quantidade continua a do atalho |
| 13 | `MovementDrawer.test.ts` | Preset de aumento | "Acrescentar" e o custo vem da média do insumo |
| 14 | `MovementDrawer.test.ts` | Confirmar sem mexer | `POST /inventory/movements` com `stock_adjustment`, `direction`, `quantity` e `reason` do atalho |
| 15 | `MovementDrawer.test.ts` | Preset de saída (Transactions 14) | Inalterado |
| 16 | `MovementsView.test.ts` | Montar com `?novo=ajuste…` válido | O painel abre; fechar tira os parâmetros da URL |
| 17 | `MovementsView.test.ts` | Montar com parâmetro inválido | O painel não abre e a URL fica sem os parâmetros do atalho |
| 18 | `MovementsView.test.ts` | Cozinheiro com o atalho | O painel não abre |
| 19 | `MovementDrawer.stories.ts` | Story `AjustePreenchido` | `axe` sem violações |

> **Revisão 1 (2026-11-25), na implementação:**
> - **Assinatura:** `parseMovementPreset(query, canMove)` recebe também o `canMove` (o §6.1 lista "canMove falso → null" entre as regras da função pura); o composable passa o valor do `Ref`.
> - **Saída da Transactions 14:** `novo=saida` agora exige `insumo` em formato UUID, como o §6.1 descreve (antes aceitava qualquer texto); a página do lote sempre manda UUID.
> - **`sentido`** é lido de um `Map`: um nome herdado de objeto (`?sentido=constructor`, `toString`) não vira sentido (achado da revisão; caso 03 confere).
> - **Quantidade:** o `BaseDecimalInput` devolve 3 casas, então o painel mostra "7" e envia `quantity: '7.000'` (caso 14), como no lançamento manual.
> - **Fora da lista:** `components/movement-lot.test.ts`, onde estavam os testes da Transactions 14 sobre o preset de saída (o §8 cita `MovementsView.test.ts` e `MovementDrawer.test.ts`): o auxiliar `openDrawer` passou a montar `{ kind: 'exit', ... }`; o caso 13 dela continua igual e verde.
> - **Verificação:** `npx vitest run src/features/movements` 146 testes antes e 190 depois; story `AjustePreenchido` no Storybook com `axe` sem violações e o painel em Ajuste, "Retirar", Filé mignon, 7 kg, "Contagem CT-0031" e nenhuma chamada de envio.

> **Revisão 2 (2026-11-26), correções do usuário ([Stock-Count 14](../../stock-count/completed/SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md), item 3):** o resultado da contagem não usa mais este atalho: abre o mesmo `MovementDrawer` na própria tela pelo `StockAdjustmentHost` (novo em `components/`), que recebe o pedido pela ponte `shared/composables/useStockAdjustment.ts` e monta o preset `{ kind: 'adjustment', ... }` deste atalho. O atalho por URL `?novo=ajuste&...` continua, sem mudança, para quem chega a Movimentações por link.

> **Revisão 4 (2026-12-04), [Stock-Count 20](../../stock-count/completed/SPEC-20-FRONT-RESULT-REVERSAL-STOCK-COUNT.md):** o atalho saiu do resultado da contagem; o `StockAdjustmentHost` e a ponte `shared/composables/useStockAdjustment.ts` foram apagados. O atalho por URL `?novo=ajuste` segue como a Transactions 20 deixou.

> **Revisão 6 (2026-12-07), Transactions 21 D3:** os atalhos `?novo=saida` e `?novo=ajuste` continuam recusados (a Saída e o Ajuste agora se lançam pela gaveta "Nova movimentação", mas o atalho por URL não reabre). O atalho do resultado da contagem já tinha saído na Revisão 4.
