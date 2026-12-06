# Operational 13 — Aparelho: "Insumos" com perda pela linha, menu sem Movimentações e leitura só de baixa (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (aguarda a rodada de design da série ADR-003) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Operational 12, Inventory 38, Inventory 39, Inventory 42, Production 23, Transactions 21 |
| Bloqueia     | — |
| Referência   | [Acordo](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 127 (revista), 151, 159 a 161 (Revisão 7); [ADR-003](../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.6; frames A01 a A14, B03 a B11 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md); Operational 10 (concluída) |

## 1. Objetivo

1. **Menu do aparelho:** Ler etiqueta, Produções, Lotes e Validade, **Insumos** e Fichas. Sai **Movimentações** (159).
2. **Insumos:** lista com nome, unidade e categoria, sem saldo (159). Na linha do bruto, **"Registrar perda"**: quantidade, causa, justificativa, confirmação e **PIN no fim** (160, 161). Na linha do semi, "Ver lotes" (a perda do semi é pelo lote, 162).
3. **Ler etiqueta no aparelho:** a lista do diálogo só tem leituras; saem "Devolver", "Etiquetar sobra" e a quantidade do pote (151). O PIN continua no fim, tudo ou nada (Revisão 6).

## 2. Escopo

**Dentro do escopo**
- Rota do aparelho `insumos` na feature `inventory` e a tela `DeviceItemsView`.
- Diálogo de perda do aparelho na feature `inventory`, sem corrigir nem cancelar (só o admin estorna, 160).
- Leitura do aparelho só com leituras.
- Saem: a Movimentações do aparelho, o diálogo de perda da feature `movements`, a ponte `shared/composables/useDeclaredLoss.ts` e o que só eles usavam.

**Fora do escopo**
- Lotes e Validade e OP no aparelho: Production 23.
- Código digitado: Inventory 42 (no aparelho, nunca).
- PIN: "Meu PIN" do cozinheiro, sem mudança (161).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/inventory/route.ts` | alterar | Rota `insumos` do aparelho |
| `frontend/src/features/inventory/device/DeviceItemsView.vue` | criar | §10.1 |
| `frontend/src/features/inventory/device/DeviceLossDialog.vue` | criar | §10.2 (a partir do `DeviceDeclaredLossDialog`, sem corrigir nem cancelar) |
| `frontend/src/features/inventory/device/service.ts` | alterar | `GET /operational/inventory/items` e `POST /operational/inventory/declared-losses` |
| `frontend/src/features/inventory/device/DeviceLabelReadingDialog.vue`, `DeviceReadList.vue`, `DeviceLabelResult.vue`, `useDeviceLabelReading.ts`, `label-batch.ts` | alterar | Só leituras (§10.3) |
| `frontend/src/features/movements/device/` (pasta inteira) | remover | Movimentações e perda do aparelho |
| `frontend/src/features/movements/route.ts` | alterar | Sai a rota do aparelho |
| `frontend/src/features/movements/components/MyMovementsTable.vue`, `MyMovementBadge.vue`, `MyMovementActionsMenu.vue`, `DeclaredLossFields.vue`; `composables/useLossItemSearch.ts`, `useDeclaredLosses.ts` | remover | Só o aparelho usava (Transactions 21 D4) |
| `frontend/src/features/movements/constants.ts`, `types.ts`, `utils.ts`, `README.md` | alterar | Sem o que era do aparelho e das perdas |
| `frontend/src/shared/composables/useDeclaredLoss.ts` | remover | Sem quem chame depois da Production 23 e desta spec |
| `frontend/src/features/inventory/README.md`, `frontend/src/shared/composables/README.md` | alterar | Tabelas de arquivos |
| Testes dos arquivos acima | criar, alterar ou remover | §16 |

## 4. Inventário do Figma

**Pendente.** A rodada de design deve trazer: A01 com o menu novo; uma tela "Insumos" (lista sem saldo, ação na linha); o fluxo de perda sobre o B03 e o B05, sem o B04 (o insumo já vem da linha) e sem o B06 (corrigir ou cancelar); A03 a A13 sem devolução, sobra e quantidade do pote. Saem B09 a B11. Textos abaixo são **propostos**.

## 5. Estrutura de arquivos

```
frontend/src/features/
├── inventory/route.ts                          alterar: rota "insumos" do aparelho
├── inventory/device/DeviceItemsView.vue        criar
├── inventory/device/DeviceLossDialog.vue       criar
├── inventory/device/service.ts                 alterar
├── inventory/device/DeviceLabelReadingDialog.vue, DeviceReadList.vue, DeviceLabelResult.vue,
│   useDeviceLabelReading.ts, label-batch.ts    alterar: só leituras
├── movements/device/                           remover (pasta inteira)
├── movements/route.ts                          alterar
└── movements/components/MyMovementsTable.vue, MyMovementBadge.vue, MyMovementActionsMenu.vue,
    DeclaredLossFields.vue; composables/useLossItemSearch.ts, useDeclaredLosses.ts   remover
frontend/src/shared/composables/useDeclaredLoss.ts   remover
```

## 6. Rota e navegação

- `inventory/route.ts`: rota do aparelho `insumos`, `meta: { device: true, public: true, title: 'Insumos', nav: { icon: Package, order: 17 } }`.
- `movements/route.ts`: sai a rota do aparelho `movimentacoes`.

## 7. Contrato consumido

| Endpoint | Uso |
|----------|-----|
| `GET /operational/inventory/items?kind=&search=&category_id=` | Lista da tela Insumos (`ItemCookOut`) |
| `GET /operational/inventory/categories/options` | Filtro de categoria |
| `POST /operational/inventory/declared-losses` | `operator_id`, `pin`, `item_id`, `quantity`, `unit`, `cause`, `justification` (Inventory 39) |
| `POST /operational/labels/batch` | Só operações `use` (Inventory 38) |

## 8. Schemas

`deviceLossFormSchema`: `quantity` (maior que zero), `unit`, `cause` (cinco causas), `justification` (10 a 500). Lista: `itemCookSchema`.

## 9. Dados

- `deviceInventoryService.listItems({ search, category_id, page })`: `GET /operational/inventory/items`, chave de cache por busca, categoria e página.
- `deviceInventoryService.categoryOptions()`: `GET /operational/inventory/categories/options`.
- `deviceInventoryService.declareLoss(body)`: `POST /operational/inventory/declared-losses`. Não há saldo a invalidar: o cozinheiro não vê estoque.

## 10. Componentes

### 10.1. Insumos

Busca e filtro de categoria; linhas com nome, unidade e categoria. Bruto: botão "Registrar perda". Semi: "Ver lotes" (rota `dispositivo-producao-lotes`). Vazio: "Nenhum insumo encontrado."

### 10.2. Registrar perda

Etapas: dados (quantidade com a unidade do insumo, causa, justificativa) → confirmação ("Confirmar perda de {quantidade} de {insumo}?") → responsável e PIN (`OperatorStep`). Gravado: "Perda registrada." Fechar ou 60 s sem uso descarta, como a leitura (Revisão 6).

### 10.3. Ler etiqueta no aparelho

Cada leitura entra na lista como "Porção baixada" ou "Pote baixado"; a etiqueta já usada é recusada sem "Devolver"; o PIN no fim grava tudo. "Remover" tira da lista antes do PIN, como hoje.

## 11. Ações e erros

| Código | Mensagem na tela |
|--------|------------------|
| `LOSS_EXCEEDS_STOCK` | A do servidor, sem número |
| `LOSS_SEMI_BY_LOT` | Não acontece: a linha do semi não tem "Registrar perda" |
| `PIN_NOT_SET` | "Você ainda não criou seu PIN. Crie em Minha conta, no app." (proposto) |
| Demais erros de PIN | Os do `OperatorStep`, como hoje |

## 12. Especificação técnica

- **Linha do insumo:** "Registrar perda" só quando `kind === 'raw'` (bruto e revenda); semi-preparado mostra "Ver lotes".
- **Diálogo de perda:** três etapas (dados, confirmação, responsável e PIN); fechar ou 60 s sem uso descarta o que foi digitado, como a leitura (Revisão 6 do acordo).
- **Menu:** a ordem sai das rotas (`meta.nav.order`): Ler etiqueta 5, Produções 10, Lotes e Validade 15, Insumos 17, Fichas 30.

## 13. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | "Insumos" fica na feature `inventory`, com o diálogo de perda | Uma feature não importa a outra; a tela é de estoque |
| D2 | Sem corrigir nem cancelar a perda no aparelho | 160: só o admin, por estorno |
| D3 | Sem "Registrar perda" na linha do semi | 162: perda do semi pela tela de lotes |

## 14. Ajustes em outras specs

- **Operational 10** (concluída): nota de revisão "menu sem Movimentações, perda pela tela Insumos e leitura só de baixa (Operational 13; decisões 151 e 159 a 161)".

## 15. Critérios de aceite

- [ ] O menu do aparelho não tem Movimentações e tem Insumos.
- [ ] A tela Insumos não mostra saldo; o bruto tem "Registrar perda" com confirmação e PIN no fim.
- [ ] A leitura do aparelho não tem devolução, sobra nem quantidade.
- [ ] Nada da Movimentações do aparelho nem da ponte de perda sobra no código.
- [ ] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` verdes; verificação no navegador com a skill `verify` ao fim da série (aparelho pareado).

## 16. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `inventory/route.test.ts` | Menu do aparelho | Ler etiqueta, Produções, Lotes e Validade, Insumos, Fichas; sem Movimentações |
| 02 | `DeviceItemsView.test.ts` | Lista com bruto e semi | Bruto com "Registrar perda"; semi com "Ver lotes"; nenhum saldo |
| 03 | `DeviceLossDialog.test.ts` | Fluxo completo | Corpo com causa, justificativa, `operator_id` e `pin` |
| 04 | `DeviceLossDialog.test.ts` | Justificativa curta | Erro no campo, sem chamada |
| 05 | `DeviceLossDialog.test.ts` | `LOSS_EXCEEDS_STOCK` | Mensagem sem número |
| 06 | `DeviceLossDialog.test.ts` | `PIN_NOT_SET` | Mensagem de §11 |
| 07 | `DeviceLabelReadingDialog.test.ts` | Etiqueta já usada | Recusa sem "Devolver" |
| 08 | `label-batch.test.ts` | Lote com leituras | Só operações `use`, sem `quantity` |
