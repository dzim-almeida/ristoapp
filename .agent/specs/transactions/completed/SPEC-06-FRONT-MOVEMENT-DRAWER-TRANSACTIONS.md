# Transactions 06 — Modal "Nova Movimentação"

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Transactions 02, Transactions 05, Inventory 10, UI-06 |
| Bloqueia     | — |
| Referência   | [acordo](../../../docs/transactions/ACORDO.md) decisões 2, 16 a 23, 28, 34 e 35; Figma `Entrada de Estoque (Slide Lateral Light)` (`317-585`) e `Saída de Estoque (Slide Lateral Light)` (`317-2`) ([`LINKS.md`](../../../docs/transactions/figma/LINKS.md)) |

> **Revisão 1 (2026-10-13) — quantidade inteira em g e ml (análise pré-aprovação, decisão do usuário):** a quantidade em `g` e `ml` só aceita inteiros (acordo, decisão 22 revisada; Transactions 02 D8). O campo usa 0 casas nessas unidades (remonta ao trocar a unidade, que passa a limpar a quantidade), o schema do formulário recusa fração e o "Tudo" zera exatamente. §6, §9.4, D6 e casos 04, 09 e 10 ajustados.

> **Revisão 2 (2026-10-13) — implementação:** (1) O formulário usa TanStack Form com o schema zod criado uma vez e o insumo escolhido lido na hora da validação (`movementFormSchema(() => contexto)`); os erros aparecem depois de mexer no campo ou de tentar enviar, e o erro da API vem primeiro. (2) O "Saldo insuficiente" aparece só na prévia; o campo não repete a mensagem. (3) No modo "Valor total", o "Preço por kg" do quadro é total ÷ quantidade por `Number`, só exibição, como o aviso de preço (D3). (4) O `BaseDecimalInput` entrega o valor com as casas dele ("15.000", "100.0000"), que a API aceita. (5) Fora da lista: `fixtures.ts` ganhou `movementItem`; `utils.createdNotice` monta o aviso pós-lançamento ("registrada"/"registrado" conforme o tipo). (6) O caso 20 confere o aviso emitindo `created` do painel; o envio em si está nos testes de `useCreateMovement` e num teste do painel com o fluxo inteiro (escolher insumo, preencher, confirmar). (7) Teclado e axe da story e a conferência no navegador ficam para a verificação final (decisão do usuário).

> **Revisão 3 (2026-10-13) — verificação final:** textos `text-muted` sobre `bg-surface-subtle` (legenda "Baixa pelo custo médio", custo médio e última compra no quadro do insumo) passaram a `text-body`: o axe mediu 4,34:1, abaixo do AA (4,5:1).

> **Revisão 4 (2026-10-14) — Transactions 09:** o seletor de unidade saiu da grade com a quantidade e virou "Tipo de embalagem / unidade" na Entrada (unidades e embalagens ativas; a unidade do estoque marcada "• Padrão do estoque" nos quatro tipos); preço, total e aviso de preço pela embalagem; quadro do total da Entrada em duas linhas; painel com 500 px (`width="xl"`).

> **Revisão 5 (2026-10-14) — Transactions 10:** cartões de tipo `compact` (Entrada `success`); quadro do saldo com selo branco; prévia em quadro verde ou vermelho ("Entrada calculada: +15 kg. Novo saldo: 60,5 kg"); atalhos; quadro de valor com o selo "R$" e a legenda; sem os títulos "Quantidade" e "Custo"; "Responsável" antes de "Observações"; aviso amarelo; blocos a 20 px.

> **Revisão 6 (2026-10-23) — Inventory 13:** o detalhe do insumo do modal traz `kind`; com insumo semi-preparado, o cartão "Entrada" fica desabilitado com a dica "Insumos semi-preparados não recebem entrada por compra." e uma Entrada marcada passa para "Saída"; `SEMI_PREPARED_PURCHASE_NOT_ALLOWED` mostra a mensagem da API no topo.

> **Revisão (2026-12-03) — Transactions 20:** o painel vira "Nova Entrada": sem os cartões de tipo, sem Saída, Perda e Ajuste (Inventory 29), com "Recebida em" e "Hora" (padrão agora; no futuro, erro no campo) e o botão "Registrar entrada". O aviso depois de lançar é "Entrada registrada.", com o corte da contagem quando ela foi recebida antes dele. Ver [Transactions 20](./SPEC-20-FRONT-RECEIPT-DECLARED-LOSSES-TRANSACTIONS.md).

---

## 1. Objetivo

Lançar Entrada, Saída, Perda e Ajuste por um painel lateral rápido, aberto pelo botão "Nova Movimentação" da página: escolher o tipo e o insumo, ver saldo e custo, digitar a quantidade com prévia do novo saldo, informar o custo quando o tipo pede e o motivo quando é obrigatório.

## 2. Escopo

**Dentro do escopo**
- Botão "Nova Movimentação" no cabeçalho da página (admin e estoquista).
- Painel com o formulário da decisão 34, aviso de preço da decisão 35, envio e tratamento de erros.
- `addDecimal` em `shared/utils/decimal.ts` (§7.3).

**Fora do escopo**
- Abrir o modal pelo detalhe do insumo, atalhos numéricos (+1, +5...), embalagem, lote, PVPS (decisões 4, 22 e 34; acordo §7).
- Estorno: Transactions 07.

## 3. Inventário do Figma

| No frame | Na tela | Decisão |
|----------|---------|---------|
| Título "Nova Movimentação" e subtítulo | Iguais: "Lance entradas, saídas, perdas ou ajustes operacionais de estoque com rastreabilidade total." | — |
| 4 cartões: Entrada "Recebimento / Compra", Saída "Consumo / Requisição", Perda "Validade / Descarte", Ajuste "Balanço de Auditoria" | Ajuste com **"Balanço de inventário"** | 34 |
| Busca do insumo "Filé Mignon Grill (Peça Limpa) - PROD-0012" com ponto verde | `BaseCombobox` com "Nome · SKU", sem o ponto | 34; UI-06 D4 |
| Quadro "Saldo em estoque: 45.50 kg" / "Custo médio: R$ 89,90 / kg" | Igual, mais "Última compra" | 23, 34 |
| "Tipo de embalagem / unidade" e "Equivalência: 1 Unidade Base = 1,00 kg" | **"Unidade"** com as unidades da grandeza; sem quadro de equivalência | 22 |
| "Quantidade da movimentação" com sufixo e "Unidade selecionada: KG" | Campo com sufixo; sem o rótulo repetido | — |
| Prévia "Entrada calculada: +15.00 kg · Novo saldo: 60.50 kg" | "Entrada: +15 kg · Novo saldo: 60,5 kg" | 34 |
| Atalhos +1.0, +5.0, +10.0, +25.0, Zerar / -1.0, -5.0, -10.0, Tudo, Zerar | Só **"Tudo"** nas baixas | 34 |
| "Custo unitário de aquisição" e quadro "Valor Total da Entrada" | Alternador "Preço por kg" / "Valor total" e o quadro do total | 20 |
| "Valor Total da Saída 10,00 kg × R$ 89,90 — Baixa no estoque" | Quadro só de leitura | 23 |
| "Motivo / finalidade da saída" | "Motivo" nas baixas e no Ajuste; "Origem / motivo (opcional)" na Entrada | 17 |
| "Responsável" / "Responsável e destino" com o usuário | "Responsável" com nome e papel | 34 |
| Aviso "...regra PVPS..." | Texto da decisão 34 | 4, 34 |
| "Confirmar Movimentação" / "Confirmar Saída de Estoque", "Cancelar Operação" | "Confirmar entrada", "Confirmar saída", "Confirmar perda", "Confirmar ajuste"; "Cancelar" | 34 |

## 4. Estrutura de arquivos

```
frontend/src/features/movements/
├── views/MovementsView.vue              # ALTERAR — botão "Nova Movimentação", painel e aviso pós-lançamento
├── components/
│   ├── MovementDrawer.vue               # CRIAR — painel e formulário (§9.1)
│   ├── MovementTypeCards.vue            # CRIAR (§9.2)
│   ├── MovementItemSummary.vue          # CRIAR — saldo, custo médio, última compra (§9.3)
│   ├── MovementQuantityField.vue        # CRIAR — unidade, quantidade, prévia, "Tudo" (§9.4)
│   └── MovementCostSection.vue          # CRIAR — custo por tipo e aviso de preço (§9.5)
├── composables/
│   ├── useMovementForm.ts               # CRIAR — TanStack Form + schema (§6)
│   ├── useCreateMovement.ts             # CRIAR — envio, erros, invalidação (§10)
│   ├── useItemSearch.ts                 # CRIAR — busca do insumo (§7.1)
│   └── useMovementItem.ts               # CRIAR — detalhe do insumo escolhido (§7.1)
├── schemas/movement-form.schema.ts      # CRIAR — valores, validação e payload (§6)
├── service.ts                           # ALTERAR — createMovement, searchItems, getItem
├── constants.ts                         # ALTERAR — textos, unidades, papéis
└── utils.ts                             # ALTERAR — conversão de unidade, prévias, desvio de preço (§7.3)
frontend/src/shared/utils/decimal.ts     # ALTERAR — addDecimal (§7.3)
```

Testes ao lado dos arquivos; story `MovementDrawer.stories.ts` (Entrada, Saída com saldo insuficiente, Ajuste).

A feature continua sem importar de `features/inventory` (Transactions 05 §4): busca e detalhe do insumo usam o service e os schemas próprios. Lê da sessão só o nome e o papel do usuário (`features/auth/store`, exceção aceita pela regra).

## 5. Contrato consumido

| Endpoint | Uso |
|----------|-----|
| `GET /inventory/items?search=&status=active&page_size=10` | Sugestões do insumo (só ativos) |
| `GET /inventory/items/{item_id}` | Saldo, custo médio, última compra, unidade de exibição e unidade base do escolhido (Inventory 09 §4.3) |
| `POST /inventory/movements` | Lançamento (Transactions 02 §4) |

| Código | Na tela |
|--------|---------|
| `INSUFFICIENT_STOCK` | Mensagem da API no campo Quantidade; recarrega o detalhe do insumo (o saldo mudou) |
| `ITEM_INACTIVE` | Alerta no painel "Este insumo está inativo. Reative-o antes de continuar." e o insumo é desmarcado |
| `ITEM_NOT_FOUND` | Alerta "Este insumo não existe mais." e o insumo é desmarcado |
| `UNIT_NOT_ALLOWED` | Mensagem no campo Unidade |
| `VALIDATION_ERROR` com `details` | Cada mensagem no campo correspondente (`quantity`, `unit`, `cost.*` e `unit_price` → Custo, `reason`, `notes`) |
| `FORBIDDEN_ROLE` | Alerta "Seu acesso mudou. Recarregue a página." |
| Rede ou `5xx` | Alerta "Não foi possível registrar o lançamento. Tente novamente." |

## 6. Schemas do formulário (`movement-form.schema.ts`)

```ts
export type MovementKind = 'purchase' | 'production_use' | 'waste' | 'stock_adjustment'
export type CostMode = 'unit_price' | 'total'

export interface MovementFormValues {
  movementType: MovementKind
  itemId: string | null
  direction: 'increase' | 'decrease'  // only for stock_adjustment
  unit: Unit | null
  quantity: string | null
  costMode: CostMode  // purchase only
  cost: string | null  // unit price (per typed unit) or total value
  reason: string
  notes: string
}
```

- Valores iniciais: `movementType: 'purchase'` (como o Figma), `direction: 'increase'`, `costMode: 'unit_price'`, o resto vazio.
- Validação por `superRefine` com o contexto do insumo escolhido (saldo, unidade base):

| Campo | Regra | Mensagem |
|-------|-------|----------|
| `itemId` | Obrigatório | "Escolha o insumo." |
| `quantity` | Maior que zero | "Informe a quantidade." |
| `quantity` | Inteira em `g` e `ml` | "Em g e ml, informe a quantidade sem casas decimais." (mesmo texto da API) |
| `quantity` | Nas baixas, até o saldo (convertido para a unidade digitada) | "Saldo insuficiente: disponível 45,5 kg" |
| `cost` | Obrigatório e maior que zero na Entrada e no Ajuste para acrescentar | "Informe o preço por unidade." / "Informe o valor total." |
| `reason` | Obrigatório nas baixas e no Ajuste: 3 a 200 caracteres sem os espaços das pontas | "Informe o motivo (mínimo de 3 caracteres)." |
| `reason`, `notes` | Até 200 e 1.000 (contador visível) | Do contador |

- `toCreateMovementPayload(values)`: monta o corpo da Transactions 02 §4.1 conforme o tipo (`cost.unit_price` ou `cost.total_value` na Entrada; `direction` e `unit_price` no Ajuste; `reason` ausente na Entrada sem motivo; `notes` vazio vira ausente).
- Trocar o tipo limpa `cost` e volta `direction` para `increase`; mantém insumo, unidade e quantidade. Trocar o insumo volta a unidade para a de exibição dele e limpa a quantidade. Trocar a unidade limpa a quantidade (revisão 1, §9.4).

## 7. Dados

### 7.1. Consultas

- `useItemSearch(term)`: busca com debounce de 300 ms a partir de 2 caracteres; até 10 sugestões ativas, como `ComboboxOption` com `label` "Filé mignon · PROD-0012" (sem SKU, só o nome) e `description` "Carnes · Saldo 45,5 kg". Chave `['inventory', 'movements', 'item-search', term]`.
- `useMovementItem(itemId)`: detalhe do escolhido (chave `['inventory', 'movements', 'item', itemId]`, `gcTime: 0`), com schema próprio: `id`, `name`, `sku`, `unit`, `base_unit`, `stock`, `average_cost`, `last_purchase_cost`, `is_active`.

### 7.2. Envio

`useCreateMovement` (`useMutation`): chama `service.createMovement`, e no sucesso invalida `['inventory']` (estoque e movimentações, Transactions 05 D1) e devolve o `MovementOut`. O botão fica desabilitado durante o envio (decisão 28).

### 7.3. Contas na tela (`utils.ts` e `shared/utils/decimal.ts`)

- **`addDecimal(a, b, places)`** em `shared/utils/decimal.ts`: soma exata por inteiros escalados, com a mesma validação de entrada das funções existentes (ponto fixo, com sinal; senão `Error`) e arredondamento da metade para cima. Subtrair = somar o negativo.
- Fatores fixos: `kg` 1000, `g` 1, `l` 1000, `ml` 1, `un` 1. `toUnit(quantity, from, to)` = `multiplyDecimal(quantity, ratio, 3)`, com `ratio` "1", "1000" ou "0.001".
- **Prévia do saldo** na unidade de exibição: `addDecimal(stock, ±toUnit(quantity, unit, item.unit), 3)`.
- **Valor da baixa**: `multiplyDecimal(toUnit(quantity, unit, item.unit), average_cost, 2)`.
- **Custo médio e última compra na unidade digitada** (pré-preenchimento do Ajuste e aviso de preço): `multiplyDecimal(cost, ratio(unit, item.unit), 4)`.
- **Desvio de preço** (decisão 35): `percent = Math.round((Number(price) / Number(last) - 1) * 100)`; com `|percent| > 50`, mostra o aviso. É só exibição; nenhuma conta de dinheiro usa `Number`. No modo "Valor total", `price = total ÷ quantidade` também por `Number`, só para o aviso.

## 8. Rota e navegação

Sem rota nova. O painel abre sobre `/movimentacoes`.

## 9. Componentes

### 9.1. `MovementDrawer`

`BaseDrawer` `variant="panel"`, `width="lg"`, `title` "Nova Movimentação", `description` do Figma. Corpo, de cima para baixo (cada bloco com rótulo em caixa alta pequena, como o Figma):

1. **Tipo de movimentação** — `MovementTypeCards`.
2. **Insumo** — `BaseCombobox` (placeholder "Buscar insumo por nome ou SKU", `hint` "Digite ao menos 2 letras.", `emptyText` "Nenhum insumo ativo encontrado."), depois `MovementItemSummary`.
3. **Direção** (só Ajuste) — `BaseSegmentedControl` "Acrescentar" / "Retirar".
4. **Quantidade** — `MovementQuantityField`.
5. **Custo** — `MovementCostSection`.
6. **Motivo** — `BaseInput` com rótulo "Motivo" (obrigatório) ou "Origem / motivo (opcional)" na Entrada; contador 0/200.
7. **Observações adicionais** — `BaseTextarea` (3 linhas, contador 0/1000).
8. **Responsável** — cartão só de leitura com `BaseAvatar` (iniciais), nome do usuário logado e o papel ("Administrador" ou "Estoquista").
9. **Aviso** — `BaseAlert` `neutral` com ícone `Info`: "Ao confirmar, o saldo é atualizado na hora e o lançamento fica no histórico com data, hora e usuário. Lançamentos não são editados: um erro é corrigido por estorno."

Rodapé (slot `footer`): "Cancelar" (`secondary`) e "Confirmar {tipo}" (`primary`, com ícone `Check`), lado a lado no desktop e empilhados no celular. Alertas de erro (§5) aparecem no topo do corpo, com `live`.

Quantidade, custo e motivo ficam desabilitados até escolher o insumo. Fechar o painel (X, Esc, "Cancelar", clique fora) descarta o formulário, sem confirmação.

### 9.2. `MovementTypeCards`

`BaseOptionCardGroup` em 2 colunas:

| Valor | Título | Descrição | Ícone | `tone` |
|-------|--------|-----------|-------|--------|
| `purchase` | Entrada | Recebimento / Compra | `ArrowDown` | `neutral` |
| `production_use` | Saída | Consumo / Requisição | `ArrowUp` | `brand` |
| `waste` | Perda | Validade / Descarte | `Trash2` | `brand` |
| `stock_adjustment` | Ajuste | Balanço de inventário | `Scale` | `violet` |

### 9.3. `MovementItemSummary`

Quadro (`bg-surface-subtle`, borda) com: "Saldo em estoque" e o saldo em selo (`BaseBadge`, "45,5 kg"); "Custo médio: R$ 89,90 / kg"; "Última compra: R$ 89,90 / kg" ou "Última compra: sem compras". Carregando: `BaseSkeleton`.

### 9.4. `MovementQuantityField`

- `BaseSelect` "Unidade": só as da grandeza do insumo (base `g`: "Quilograma (kg)", "Grama (g)"; base `ml`: "Litro (L)", "Mililitro (ml)"; base `un`: só "Unidade (un)"), começando na unidade de exibição.
- `BaseDecimalInput` "Quantidade" com sufixo da unidade: 3 casas em kg, L e un; **0 casas em g e ml** (revisão 1). O `BaseDecimalInput` passa `places` ao `useCurrencyInput` só na montagem, então o campo leva `:key` com a unidade e remonta ao trocá-la. **Trocar a unidade limpa a quantidade**: remontar a máscara de 0 casas sobre "1,500" arredondaria o valor sem aviso. O "Tudo" troca a unidade primeiro e só depois preenche a quantidade.
- Prévia, logo abaixo, com `aria-live="polite"`:
  - Entrada e Ajuste para acrescentar: "Entrada: +15 kg · Novo saldo: 60,5 kg" / "Ajuste: +2 kg · Novo saldo: 47,5 kg" (tom `success`);
  - baixas: "Saída: -10 kg · Novo saldo: 35,5 kg" / "Perda: ..." / "Ajuste: -1 kg · ..." (tom `danger`);
  - quantidade acima do saldo: "Saldo insuficiente: disponível 45,5 kg" (tom `danger`), e o botão de confirmar fica desabilitado.
- Botão de texto **"Tudo"** só nas baixas: troca a unidade para a de exibição e preenche a quantidade com o saldo inteiro. Como o motor só grava gramas e mililitros inteiros, o saldo cabe exato nas 3 casas de kg e L e a API aceita o mesmo número. Exceção conhecida: um resíduo de fração de grama vindo do cadastro (acordo §6.1). A API recusa com `INSUFFICIENT_STOCK` ou o resíduo fica; não há tratamento na tela.

### 9.5. `MovementCostSection`

| Tipo | Conteúdo |
|------|----------|
| Entrada | Rótulo "Custo de aquisição"; `BaseSegmentedControl` "Preço por kg" / "Valor total" (a unidade acompanha a escolhida); `BaseDecimalInput` com sufixo "R$" (4 casas no preço, 2 no total); "Última compra: R$ 89,90 / kg" embaixo, se houver; quadro "Valor total da entrada · 15 kg × R$ 100,00" → "R$ 1.500,00" (no modo total: "Preço por kg · R$ 100,00") |
| Ajuste para acrescentar | Rótulo "Preço por kg", já preenchido com o custo médio na unidade escolhida (vazio se o insumo nunca teve custo); quadro "Valor do ajuste" |
| Saída, Perda, Ajuste para retirar | Quadro só de leitura: "Valor da saída" / "Valor da perda" / "Valor do ajuste" · "10 kg × R$ 89,90" → "R$ 899,00", com a legenda "Baixa pelo custo médio" |

**Aviso de preço** (decisão 35), na Entrada e no Ajuste para acrescentar, sob o campo, sem bloquear: "Preço 900% acima da última compra (R$ 89,90 / kg). Confira antes de confirmar." / "Preço 60% abaixo da última compra (...)". Só com última compra.

## 10. Ações e erros

- **Sucesso:** o painel fecha; a página mostra o aviso (`BaseAlert` `success`, `live`) **"Entrada de 15 kg de Filé mignon registrada."** ("Saída de...", "Perda de...", "Ajuste de +2 kg de..."/"Ajuste de -1 kg de..."); lista, cards e telas do estoque recarregam pela invalidação.
- **Erros:** tabela da §5. Depois de `INSUFFICIENT_STOCK`, a prévia passa a usar o saldo novo.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Tipo "Entrada" pré-selecionado | Como o Figma; a Entrada é o lançamento mais comum na chegada de mercadoria |
| D2 | Fechar descarta sem confirmar | Formulário curto e o lançamento não acontece sem "Confirmar" |
| D3 | `Number` só no aviso de preço | Percentual arredondado para exibição; dinheiro e quantidades seguem exatos (`decimal.ts`) |
| D4 | Detalhe do insumo buscado ao escolher | A lista não traz `last_purchase_cost` nem `base_unit` (Inventory 09 D2) |
| D5 | Papéis com rótulo próprio na feature | Não importar da feature `team` |
| D6 | Quantidade inteira em `g` e `ml` também na tela (revisão 1) | A prévia, o "Tudo" e a API comparam o mesmo número; o erro aparece antes do envio |

## 12. Ajustes em outras specs

- UI-05: "Revisão N (data) — Transactions 06: `shared/utils/decimal.ts` ganha `addDecimal(a, b, places)`."

## 13. Critérios de aceite

- [x] Os quatro tipos lançados pela tela com o corpo da Transactions 02 e o aviso pós-lançamento.
- [x] Prévia do saldo, "Tudo" e bloqueio do botão com saldo insuficiente.
- [x] Pré-preenchimento do preço no Ajuste e aviso de preço fora do normal.
- [x] Erros da API no lugar certo (§5).
- [x] Botão "Nova Movimentação" para admin e estoquista. Teclado do painel (Tab, Esc): **na verificação final.**
- [x] `vue-tsc --noEmit`, `npm run lint` e a suíte do frontend verdes. Axe da story: **na verificação final.**
- [x] Conferido no navegador (skill `verify`) com os quatro tipos. **Feito na verificação final (V1 a V5 e a Perda do V8, 2026-10-13).**

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `shared/utils/decimal.test.ts` | `addDecimal("45.5", "15", 3)`, `("45.5", "-10", 3)`, `("0.1", "0.2", 1)`, `("1,5", "1", 2)` | `"60.500"`, `"35.500"`, `"0.3"`, `Error` |
| 02 | `utils.test.ts` | `toUnit("500", "g", "kg")`, `("1.5", "kg", "g")` | `"0.500"`, `"1500.000"` |
| 03 | `utils.test.ts` | Desvio de 899 contra 89.90; de 40 contra 100; de 120 contra 100 | `900`; `-60`; `20` (sem aviso) |
| 04 | `schemas/movement-form.schema.test.ts` | Entrada sem custo; Saída sem motivo; Saída acima do saldo; Saída de "500,5" em g | Mensagens da §6 |
| 05 | `schemas/movement-form.schema.test.ts` | `toCreateMovementPayload` dos quatro tipos | Corpos da Transactions 02 §4.1 (Entrada com `cost.unit_price` ou `cost.total_value`; Ajuste com `direction` e `unit_price` só em `increase`) |
| 06 | `components/MovementTypeCards.test.ts` | Os quatro cartões | Títulos e descrições da §9.2; "Entrada" marcada no início |
| 07 | `components/MovementQuantityField.test.ts` | Insumo de base g com saldo 45,5 kg, Entrada de 15 kg | "Entrada: +15 kg · Novo saldo: 60,5 kg" |
| 08 | `components/MovementQuantityField.test.ts` | Saída de 50 kg | "Saldo insuficiente: disponível 45,5 kg" |
| 09 | `components/MovementQuantityField.test.ts` | "Tudo" na Saída, com a unidade em g | Unidade volta para kg; quantidade "45,5"; prévia "Novo saldo: 0 kg" |
| 10 | `components/MovementQuantityField.test.ts` | Unidades de um insumo de base ml e de base un; trocar de kg para g com "1,5" digitado | "Litro (L)" e "Mililitro (ml)"; só "Unidade (un)"; quantidade vazia e campo sem casas decimais |
| 11 | `components/MovementCostSection.test.ts` | Entrada 15 kg a R$ 100,00 (preço) e depois "Valor total" R$ 1.500,00 | Quadro "R$ 1.500,00"; depois "Preço por kg · R$ 100,00"; trocar o modo limpa o campo |
| 12 | `components/MovementCostSection.test.ts` | Ajuste para acrescentar com custo médio R$ 89,90/kg e unidade g | Preço pré-preenchido "0,0899" |
| 13 | `components/MovementCostSection.test.ts` | Entrada a R$ 899,00 com última compra R$ 89,90 | "Preço 900% acima da última compra (R$ 89,90 / kg). Confira antes de confirmar."; sem última compra, sem aviso |
| 14 | `components/MovementCostSection.test.ts` | Saída de 10 kg com custo médio R$ 89,90 | "Valor da saída", "10 kg × R$ 89,90", "R$ 899,00", "Baixa pelo custo médio" |
| 15 | `components/MovementDrawer.test.ts` | Sem insumo escolhido | Quantidade, custo e motivo desabilitados; "Confirmar entrada" desabilitado |
| 16 | `components/MovementDrawer.test.ts` | Trocar de Entrada para Saída | Custo limpo; rótulo "Motivo" obrigatório; botão "Confirmar saída" |
| 17 | `composables/useCreateMovement.test.ts` | Sucesso | `createMovement` chamado com o payload; `invalidateQueries({ queryKey: ['inventory'] })` |
| 18 | `composables/useCreateMovement.test.ts` | `INSUFFICIENT_STOCK`, `ITEM_INACTIVE`, `VALIDATION_ERROR` com `details` | Erro no campo Quantidade e detalhe recarregado; alerta e insumo desmarcado; mensagens nos campos |
| 19 | `views/MovementsView.test.ts` | Admin e estoquista | Botão "Nova Movimentação" abre o painel |
| 20 | `views/MovementsView.test.ts` | Lançamento com sucesso | Painel fecha; aviso "Entrada de 15 kg de Filé mignon registrada." |
