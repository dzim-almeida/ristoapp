# Operational 13 — Aparelho: "Insumos" com perda pela linha, menu sem Movimentações e leitura só de baixa (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07), sem frames aprovados (autorização do usuário) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Operational 12, Inventory 38, Inventory 39, Inventory 42, Production 23, Transactions 21 |
| Bloqueia     | — |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 127 (revista), 151, 159 a 161 (Revisão 7); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.6; frames A01 a A14, B03 a B11 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md); Operational 10 (concluída) |

> **Revisão 1 (2026-12-07):** implementada sem os frames do Figma, por autorização do usuário (2026-12-07): os textos das §10, §11 e §12 são os propostos aqui. Decisão (a) do usuário: **não remover** `frontend/src/shared/composables/useDeclaredLoss.ts`. Ele segue no código, e saem da §2, da §3, da §5 e do critério §15 a remoção da ponte. A spec dizia que `ProductionView.vue` e `production-device.test.ts` o usavam; a busca de 2026-12-07 não achou nenhum import dele em `features/production`. Depois desta spec, só o próprio teste o importa. Registrado sem mudar a decisão.
>
> Divergências de implementação, todas registradas: `App.vue` e `router.ts` mudaram (retiram o host e a rota de Movimentações do aparelho, que não estavam na §3); `movements/utils.ts`, `constants.ts` e `types.ts` perderam o que só o aparelho usava (`MyMovement` e o fixture `myMovement` ficaram, porque o teste do schema os usa); apoio criado: `device/constants.ts`, `device/DeviceItemsView.vue`, `device/DeviceLossDialog.vue`, `schemas/device-loss.schema.ts`, `schemas/item-cook.schema.ts`. A leitura de pote inteiro virou baixa total direta, sem `LabelWholeLotPanel`. `LabelWholeLotPanel`, `LabelReturnPanel` e `LabelLeftoverPanel` ficaram sem uso (só o aparelho os usava) e **não foram removidos**, por estarem fora da §3. `DeviceLabelResult.vue` não mudou: o ramo de sobra fica inativo, porque o lote não manda mais sobra. O caminho "Ler a etiqueta certa" (A13) segue no código sem gatilho. "Ver lotes" leva à lista de lotes com `busca` pelo nome do insumo. Textos novos, propostos: "Escreva pelo menos 10 caracteres para justificar a perda." e "Você ainda não criou seu PIN. Crie em Minha conta, no app." (§11).
>
> **Revisão 2 (2026-12-07):** por decisão do usuário, saem: (1) os painéis `LabelWholeLotPanel.vue`, `LabelReturnPanel.vue` e `LabelLeftoverPanel.vue` de `features/inventory/components/`, sem importação de código de produção (só o README da inventory os citava); (2) `frontend/src/shared/composables/useDeclaredLoss.ts` e o seu teste. Com isso a decisão (a) da Revisão 1 fica superada: a ponte não existe mais (a Production 23 já tinha tirado o import da `ProductionView`, e só o próprio teste a importava). As menções saem dos READMEs de `shared/composables` e de `features/movements`; (3) o caminho "Ler a etiqueta certa" (A13) sai do aparelho: o botão e o evento `correct` de `DeviceLabelResult.vue`, o `@correct` de `DeviceLabelReadingDialog.vue`, `startCorrection` e o estado `correction` de `useDeviceLabelReading.ts`, o `correctsUseId` da lista em `label-batch.ts` e o comentário de `corrects_use_id` em `types.ts`. Sai o bloco inteiro do A13 da tela de resultado, não só o botão, senão ficaria um texto pedindo uma ação que não existe: sem a correção, o resultado de uma leitura de OP concluída fecha sozinho, como as demais. **Não sai:** o campo `corrects_use_id` do contrato (`LabelUsePayload` e `LabelOperation` em `types.ts`) e do backend, que segue como está; o frontend deixa de enviá-lo. Tirá-lo do contrato é decisão a parte, do usuário.

## 1. Objetivo

1. **Menu do aparelho:** Ler etiqueta, Produções, Lotes e Validade, **Insumos** e Fichas. Sai **Movimentações** (159).
2. **Insumos:** lista com nome, unidade e categoria, sem saldo (159). Na linha do bruto, **"Registrar perda"**: quantidade, causa, justificativa, confirmação e **PIN no fim** (160, 161). Na linha do semi, "Ver lotes" (a perda do semi é pelo lote, 162).
3. **Ler etiqueta no aparelho:** a lista do diálogo só tem leituras; saem "Devolver", "Etiquetar sobra" e a quantidade do pote (151). O PIN continua no fim, tudo ou nada (Revisão 6).

## 2. Escopo

**Dentro do escopo**
- Rota do aparelho `insumos` na feature `inventory` e a tela `DeviceItemsView`.
- Diálogo de perda do aparelho na feature `inventory`, sem corrigir nem cancelar (só o admin estorna, 160).
- Leitura do aparelho só com leituras.
- Saem: a Movimentações do aparelho, o diálogo de perda da feature `movements` e o que só eles usavam.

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
- [x] Nada da Movimentações do aparelho sobra no código.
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
