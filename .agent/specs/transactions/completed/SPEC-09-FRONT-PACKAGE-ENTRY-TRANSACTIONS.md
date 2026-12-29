# Transactions 09 — Fardo na Entrada do modal (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-14) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Transactions 08 (com a revisão da §12), Transactions 06, Transactions 07 |
| Bloqueia     | Remodelação do modal (etapa B) |
| Referência   | [acordo](../../../docs/transactions/ACORDO.md) decisões 41, 22 (revisada), 20 e 35; Figma `Entrada de Estoque (Slide Lateral Light)` (`317-585`, bloco `317:1066`; [`LINKS.md`](../../../docs/transactions/figma/LINKS.md)) |

> **Revisão 1 (2026-10-14) — implementação e validação visual contra o Figma (pedida pelo usuário):** (1) **Bug achado na revisão:** com `PACKAGE_INACTIVE`, o painel guardava o erro do seletor e logo depois desmarcava o fardo, e o `set` do campo apaga o erro do servidor dele (a mensagem nunca aparecia); o painel agora desmarca antes de guardar os erros, com caso novo no `MovementDrawer.test.ts`. (2) Quadro de equivalência alinhado ao frame `317:1079`: texto de 11 px (`text-2xs`), fundo `surface-muted`, borda a 70%, `p-3` (42 px de altura); o negrito usa `text-text` (o slate-800 do Figma não tem token). (3) Quadro do total da Entrada em duas linhas, como o `317:1142` ("Valor total da entrada" e a conta embaixo, valor à direita): com o nome do fardo o valor quebrava. (4) Painel com 500 px (`BaseDrawer` ganhou `width="xl"`, decisão do usuário): o alternador "Preço por Caixa 12 kg / Valor total dos fardos" passava 22 px da largura dos campos, agora sobra 18 px; nomes de fardo de até 60 caracteres ainda podem passar (o `BaseSegmentedControl` não quebra nem corta texto). (5) O caso 14 passou de primeira: o aviso já usa o `quantity_unit` da API. (6) A story "Entrada" ganhou a caixa pela fixture (`movementItem()` com `BOX` e `OLD_BUNDLE`).

---

## 1. Objetivo

No modal "Nova Movimentação", deixar a Entrada ser lançada por um fardo ativo do insumo: o seletor "Fardo / unidade" lista unidades e fardos; o quadro de equivalência mostra quanto um fardo vale no estoque; a quantidade passa a ser de fardos e o preço, por fardo. Prévia do saldo, total, última compra e aviso de preço fazem a conta pelo fardo. O diálogo de estorno também calcula certo o efeito de uma linha lançada por fardo.

## 2. Escopo

**Dentro:** seletor de unidade ou fardo, em linha própria, acima da quantidade, nos quatro tipos (fardos só na Entrada); quadro de equivalência com fardo escolhido; regras do formulário (quantidade inteira de fardos e quantidade exata no estoque, com as mensagens da API); custo por fardo (preço, total, equivalente por unidade, última compra, aviso de preço); erros novos da API (`PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE`, `PACKAGE_QUANTITY_NOT_EXACT`); efeito do estorno pela quantidade no estoque (`stock_quantity`, revisão da Transactions 08, §12).

**Fora:** organização visual do modal no padrão do Figma (quadros "inteligentes", atalhos, aviso amarelo, ordem do "Responsável", cores dos cartões de tipo: remodelação, etapa B; esta spec só põe o seletor em linha própria); fardo na Saída, Perda e Ajuste e criar fardo pelo modal (decisão 41); tabela e painel de detalhes já mostram `quantity_unit` e `unit_cost` como vêm da API ("+2 Caixa 12 kg", "R$ 1.080,00 / Caixa 12 kg").

## 3. Inventário do Figma

| No frame (`317:1066` a `317:1084`) | Na tela | Motivo |
|------------------------------------|---------|--------|
| Rótulo "Fardo / unidade", seletor em largura total | Igual, só na Entrada; nos outros tipos o rótulo é "Unidade" | Decisão 41: fardo só na Entrada |
| Opção "Unidade Padrão / Estoque (kg) • Padrão do Sistema" | As unidades da grandeza, com a de exibição marcada e escolhida por padrão ("Quilograma (kg) • Padrão do estoque", "Grama (g)"), e depois os fardos ativos: "Caixa 12 kg (12 kg)" | Opções da Transactions 06 §9.4 com a marca do Figma (decisão do usuário, 2026-10-14) |
| Quadro "Equivalência: 1 Unidade Base = 1,00 kg no estoque", ícone de setas | "Equivalência: **1 Caixa 12 kg = 12 kg** no estoque", com `ArrowLeftRight`, só com fardo escolhido | Com unidade, o quadro repetiria o que o campo diz |
| "Quantidade da movimentação", "Unidade selecionada: KG" e sufixo "KG" | Rótulo "Quantidade" com sufixo da unidade; com fardo, "Quantidade de fardos", sem sufixo | O nome do fardo (até 60 caracteres) não cabe no sufixo; "Unidade selecionada" entra na etapa B |
| "Custo unitário de aquisição", "Base: R$ / kg" | Alternador "Preço por {fardo}" / "Valor total" e "Equivale a R$ 90,00 / kg" sob o campo | Decisão 41: preço por fardo, com o equivalente |

## 4. Estrutura de arquivos

`frontend/src/features/movements/` (todos alterar):
- `schemas/movement.schema.ts` (`packages` no `movementItemSchema`; `stock_quantity` no `movementSchema`, §6.1); `schemas/movement-form.schema.ts` (`packageId`, regras, payload e prévia, §6.2); `types.ts` (`MovementPackage`; payload da Entrada com `package_id`); `constants.ts` (textos da §9); `utils.ts` (`inputToDisplay`, `displayPerInput`, `isExactInBase`, §7); `fixtures.ts` (`movementItem` com `packages`; `movement` com `stock_quantity`).
- `components/`: `MovementQuantityField.vue` (§9.1), `MovementCostSection.vue` (§9.2), `MovementDrawer.vue` (§9.3), `ReversalDialog.vue` (§9.4), `MovementDrawer.stories.ts` (insumo com fardo na story "Entrada").
- `composables/useCreateMovement.ts` (códigos novos e campo `package_id`, §10).

**Testes que quebram:** `views/MovementsView.test.ts:184` monta um insumo à mão, sem `packages`: passa a usar `movementItem()`. Os testes que usam `movement()` e `movementItem()` recebem `stock_quantity` e `packages` pelas fixtures. Os casos 07 a 10 da Transactions 06 (`MovementQuantityField.test.ts`) procuram o seletor pelo rótulo "Unidade" (que continua nas baixas); na Entrada o rótulo vira "Fardo / unidade": o caso 10 usa a Saída, ou procura o novo rótulo.

## 5. Contrato consumido

| Endpoint | Uso |
|----------|-----|
| `GET /inventory/items/{item_id}` | `packages` (`id`, `name`, `factor` na base, `factor_display`, `is_active`), existente (Inventory 04) |
| `POST /inventory/movements` | Entrada com `package_id` no lugar de `unit` (Transactions 08 §4.1) |
| `GET /inventory/movements` e a resposta do estorno | `stock_quantity` (Transactions 08, revisão da §12) |

## 6. Schemas

### 6.1. API (`movement.schema.ts`, `types.ts`)

- `movementPackageSchema`: `id` (uuid), `name`, `factor` (`decimalTextSchema`, unidade base por fardo, 4 casas), `is_active`.
- `movementItemSchema` ganha `packages: array(movementPackageSchema)`; `movementSchema` ganha `stock_quantity: decimalTextSchema.nullable()` (com sinal, na unidade de exibição; Transactions 08 rev. 1).
- `types.ts`: `MovementPackage = z.infer<typeof movementPackageSchema>`; `BaseUnit = MovementItem['base_unit']` (`'g' | 'ml' | 'un'`); a variante `purchase` do `CreateMovementPayload` vira `({ unit: Unit } | { package_id: string })` somada aos campos de hoje.

### 6.2. Formulário (`movement-form.schema.ts`)

`MovementFormValues` ganha `packageId: string | null` (padrão `null`); `unit` e `packageId` nunca estão preenchidos juntos. `MovementContext` = `{ unit, stock, baseUnit: 'g'|'ml'|'un', packages: MovementPackage[] }`.

Regras novas no `superRefine`, com `packageId` preenchido (no lugar da regra de g e ml):

| Condição | Campo | Mensagem |
|----------|-------|----------|
| Quantidade com casas | `quantity` | "Informe a quantidade de fardos sem casas decimais." |
| `quantity × factor` não exato na base (`isExactInBase`) | `quantity` | "Com este fardo, a quantidade não fecha num valor exato do estoque. Lance pela unidade." |
| `packageId` fora de `context().packages` ativos | `packageId` | "Escolha a unidade ou o fardo." |
| Nem `unit` nem `packageId` (com insumo escolhido) | `unit` | "Escolha a unidade ou o fardo." |

`toCreateMovementPayload`: na Entrada manda `package_id` com fardo e `unit` sem; nos outros tipos, sempre `unit`. `previewBalance` converte pelo fardo quando há um (`inputToDisplay`).

## 7. Utilitários (`utils.ts`)

- `MovementInput` = `{ unit: Unit } | { package: MovementPackage }` (decisão 41).
- `inputToDisplay(quantity, input, item)`: quantidade digitada na unidade de exibição do insumo, 3 casas (2 "Caixa 12 kg" de 12000 g → `"24.000"`). Com fardo: `toUnit(multiplyDecimal(quantity, factor, 4), base_unit, item.unit)`. Usa o `factor` na base (o que a API grava); o `factor_display` vem arredondado em 3 casas.
- `displayPerInput(input, item)`: quanto vale, em unidades de exibição, uma unidade digitada ou um fardo, 7 casas (kg → `"1"`, g → `"0.001"`, Caixa 12 kg → `"12"`). Só para preços.
- `isExactInBase(baseQuantity, baseUnit)`: g e ml inteiros; un com até 3 casas (mesma regra da API, Transactions 08 §6.1).

## 8. Dados

Sem consulta nova: os fardos vêm no detalhe do insumo, que o modal já busca (`useMovementItem`). Só os ativos viram opção.

## 9. Componentes

### 9.1. `MovementQuantityField`

Props novas `kind: MovementKind` (saber se é Entrada) e `packageId: string | null`; emite também `update:packageId`.

**Seletor:** `BaseSelect` em linha própria, largura total, acima da quantidade. Entrada: rótulo "Fardo / unidade", unidades da grandeza e depois os fardos ativos ("Caixa 12 kg (12 kg)"). Saída, Perda e Ajuste: rótulo "Unidade", só unidades.
- Padrão: ao escolher o insumo, a unidade de exibição (a do estoque, como "kg"; nunca a base g/ml), com a marca " • Padrão do estoque" nos quatro tipos ("Quilograma (kg) • Padrão do estoque").
- Valor de um fardo no `BaseSelect`: `package:{id}`; o texto entre parênteses é o fator em unidade de exibição, até 4 casas, sem zeros à direita.
- Escolher fardo emite `update:packageId` com o id e `update:unit` com `null`; escolher unidade faz o contrário. Qualquer troca limpa a quantidade.
- Sem fardo ativo, a Entrada mostra só as unidades, com `hint` "Sem fardos ativos. Cadastre no detalhe do insumo." no `BaseField`.

**Equivalência:** com fardo escolhido, quadro abaixo do seletor (`bg-surface-subtle`, borda, `rounded-xl`), ícone `ArrowLeftRight`, texto "Equivalência: **1 Caixa 12 kg = 12 kg** no estoque" (nome do fardo e fator em unidade de exibição).

**Quantidade:** com fardo, rótulo "Quantidade de fardos", 0 casas, sem sufixo, `key` com o id do fardo; com unidade, igual a hoje. **Prévia** com fardo: "Entrada: +2 Caixa 12 kg (24 kg) · Novo saldo: 69,5 kg". **"Tudo"**: sem mudança (só nas baixas, sem fardo).

### 9.2. `MovementCostSection`

Prop nova `package: MovementPackage | null`. O preço passa a ser por "unidade de entrada" (a digitada ou o fardo).

| Elemento | Com unidade (hoje) | Com fardo |
|----------|--------------------|-----------|
| Alternador | "Preço por kg" / "Valor total" | "Preço por Caixa 12 kg" / "Valor total dos fardos" |
| Rótulo do campo | "Preço por kg" ou "Valor total" | "Preço por Caixa 12 kg" ou "Valor total dos fardos" |
| Quadro no modo total | "Preço por kg · R$ 100,00" | "Preço por Caixa 12 kg · R$ 1.080,00" e "Equivale a R$ 90,00 / kg" |
| Sob o campo | "Última compra: R$ 89,90 / kg" | "Equivale a R$ 90,00 / kg" e "Última compra: R$ 1.078,80 / Caixa 12 kg" |
| Quadro | "Valor total da entrada · 15 kg × R$ 100,00" | "Valor total da entrada · 2 Caixa 12 kg × R$ 1.080,00" → "R$ 2.160,00" |
| Aviso de preço (decisão 35) | Contra a última compra por kg | Contra a última compra por fardo: "Preço 60% acima da última compra (R$ 1.078,80 / Caixa 12 kg). Confira antes de confirmar." |

Contas: última compra por fardo = `last_purchase_cost × displayPerInput`, 4 casas. Equivalente por unidade de exibição = `preço ÷ displayPerInput`, só exibição (`Number(...).toFixed(4)`, como o preço do modo "Valor total", Transactions 06 D3), só com preço > 0.

### 9.3. `MovementDrawer`

- Passa `kind`, `packageId` e o fardo escolhido (por id em `item.packages`) aos dois componentes acima; o contexto do formulário inclui `baseUnit` e `packages`.
- Troca de tipo saindo da Entrada com fardo: `packageId` vira `null`, a unidade volta para a de exibição e a quantidade é limpa. Troca de insumo limpa `packageId`, unidade e quantidade.
- O seletor mostra o erro de `unit` ou de `packageId`, o que houver.

### 9.4. `ReversalDialog`

O efeito no saldo usa `movement.stock_quantity` (com sinal, na unidade de exibição), no lugar de converter `quantity` e `quantity_unit`: saldo depois = `stock − stock_quantity`, para toda linha, não só as de fardo. Com `stock_quantity` nulo (linha da troca de unidade base, não estornável), não há efeito a mostrar. Sai o `typedUnit`, que quebraria com "Caixa 12 kg" como `quantity_unit`.

## 10. Ações e erros

| Código | Na tela |
|--------|---------|
| `PACKAGE_NOT_FOUND` | Alerta "Este fardo não existe mais. Escolha outro.", recarrega o insumo e limpa o fardo (volta à unidade de exibição) |
| `PACKAGE_INACTIVE` | Erro no seletor "Este fardo está inativo. Escolha outro ou reative-o no cadastro do insumo." (mensagem da API); recarrega o insumo e limpa o fardo |
| `PACKAGE_QUANTITY_NOT_EXACT` | Erro no campo da quantidade, com a mensagem da API |

`MovementFeedback` ganha `dropPackage: boolean`; o mapa `FIELDS` ganha `package_id → packageId`; `PACKAGE_QUANTITY_NOT_EXACT` passa pelo mesmo caminho do `UNIT_NOT_ALLOWED` (campos).

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Um seletor só para unidade e fardo, com valor `package:{id}` | É o campo do Figma ("Fardo / unidade"); o formulário guarda `unit` e `packageId` separados, como a API |
| D2 | O seletor sai da grade com a quantidade e fica em linha própria nos quatro tipos | Nomes de fardo não cabem na coluna de 11rem; já é o desenho do Figma |
| D3 | Quadro de equivalência só com fardo | "1 kg = 1 kg" não informa nada |
| D4 | Quantidade de fardos sem sufixo e com rótulo próprio | Nome longo no sufixo cobriria o número |
| D5 | As contas do fardo usam o `factor` na base, nunca o `factor_display` | É o fator que a API grava; o de exibição vem arredondado |
| D6 | O estorno calcula o efeito pelo `stock_quantity` da API | `quantity_unit` de uma linha por fardo é um nome, sem conversão possível na tela; o fator pode ter mudado desde o lançamento |

## 12. Ajustes em outras specs

- **Transactions 08 — Revisão 1 (aprovada e aplicada em 2026-10-14):** o `MovementOut` ganha `stock_quantity` (com sinal, unidade de exibição, 3 casas), nulo nas linhas da troca de unidade base (Transactions 02 D5), calculado em `build_movement_outs` como `None if old_base else to_display(movement.quantity, unit)`. Casos: 26 com `stock_quantity` `24.000`; Saída de 500 g do caso 08 da Transactions 02 com `-0.500`; estorno do caso 21 com `-24.000`. Arquivos: `schemas/movements.py` e `services/movements.py`.
- **Transactions 06:** nota de revisão — "O seletor de unidade sai da grade e vira 'Fardo / unidade' na Entrada (Transactions 09)."
- **Transactions 07:** nota de revisão — "O efeito no saldo usa `stock_quantity` (Transactions 09 §9.4)."

## 13. Critérios de aceite

- [x] Entrada por fardo enviada com `package_id`, sem `unit`, e aviso "Entrada de 2 Caixa 12 kg de Filé mignon registrada.".
- [x] Seletor, equivalência, prévia, total, equivalente por kg, última compra e aviso de preço pela fardo (casos da §14).
- [x] Fardos inativas não aparecem; sem fardo ativa, a dica aparece.
- [x] Erros novos da API no lugar certo (§10).
- [x] Efeito do estorno correto numa linha por fardo e numa por unidade.
- [x] `vue-tsc --noEmit`, `npm run lint` e a suíte do frontend verdes.
- [x] Conferido no navegador (skill `verify`) com uma Entrada por fardo e o estorno dela. **Feito em 2026-10-14** (fluxos 3 e 4 no `CHANGELOG.md` do módulo).

## 14. Casos de teste

Insumo base: `movementItem()` (Filé mignon, base g, exibição kg, 45,5 kg, custo médio e última compra R$ 89,90/kg) com os fardos "Caixa 12 kg" (fator `12000.0000`, ativa) e "Fardo antigo" (fator `5000.0000`, inativa).

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `utils.test.ts` | `inputToDisplay("2", caixa, filé)`; `("500", { unit: 'g' }, filé)` | `"24.000"`; `"0.500"` |
| 02 | `utils.test.ts` | `displayPerInput(caixa, filé)`; `({ unit: 'g' }, filé)` | `"12"`; `"0.001"` (comparar com `compareDecimal`) |
| 03 | `utils.test.ts` | `isExactInBase("999.9999", 'g')`, `("1000.0000", 'g')`, `("5.0010", 'un')`, `("2.5005", 'un')` | `false`, `true`, `true`, `false` |
| 04 | `schemas/movement-form.schema.test.ts` | Entrada com fardo e quantidade "1.5"; com "Pote" de fator `333.3333` e 3 potes; com fardo inativa; sem unidade nem fardo | As quatro mensagens da §6.2, nos campos da tabela |
| 05 | `schemas/movement-form.schema.test.ts` | `toCreateMovementPayload` da Entrada com fardo; da Saída | `package_id` sem `unit`; `unit` sem `package_id` |
| 06 | `components/MovementQuantityField.test.ts` | Entrada com o filé | Rótulo "Fardo / unidade"; opções "Quilograma (kg) • Padrão do estoque", "Grama (g)", "Caixa 12 kg (12 kg)"; "Fardo antigo" ausente |
| 07 | `components/MovementQuantityField.test.ts` | Escolher "Caixa 12 kg" e digitar 2 | Emite `packageId` e `unit` `null`; quadro "Equivalência: 1 Caixa 12 kg = 12 kg no estoque"; rótulo "Quantidade de fardos"; prévia "Entrada: +2 Caixa 12 kg (24 kg) · Novo saldo: 69,5 kg" |
| 08 | `components/MovementQuantityField.test.ts` | Saída com o filé; insumo sem fardo ativa na Entrada | Rótulo "Unidade" e só unidades; dica "Sem fardos ativos. Cadastre no detalhe do insumo." |
| 09 | `components/MovementCostSection.test.ts` | Entrada de 2 caixas a R$ 1.080,00 | Alternador "Preço por Caixa 12 kg"; "Equivale a R$ 90,00 / kg"; "Última compra: R$ 1.078,80 / Caixa 12 kg"; quadro "2 Caixa 12 kg × R$ 1.080,00" e "R$ 2.160,00" |
| 09b | `components/MovementCostSection.test.ts` | Mesma Entrada no modo "Valor total dos fardos" com R$ 2.160,00 | Rótulo "Valor total dos fardos"; quadro "Preço por Caixa 12 kg · R$ 1.080,00"; "Equivale a R$ 90,00 / kg" |
| 10 | `components/MovementCostSection.test.ts` | Entrada de 2 caixas a R$ 2.000,00 | "Preço 85% acima da última compra (R$ 1.078,80 / Caixa 12 kg). Confira antes de confirmar." |
| 11 | `components/MovementDrawer.test.ts` | Entrada com caixa escolhida; trocar para Saída | Seletor volta a "Quilograma (kg)"; quantidade vazia; rótulo "Unidade" |
| 12 | `composables/useCreateMovement.test.ts` | `PACKAGE_NOT_FOUND`; `PACKAGE_INACTIVE`; `PACKAGE_QUANTITY_NOT_EXACT` | Alerta e `dropPackage` + `reloadItem`; erro em `packageId` e `dropPackage` + `reloadItem`; erro em `quantity` |
| 13 | `components/ReversalDialog.test.ts` | Estorno de Entrada de 2 caixas (`stock_quantity` `24.000`) com saldo 69,5 kg; estorno de Saída de 500 g (`-0.500`) com saldo 45 kg | "passa de 69,5 kg para 45,5 kg"; "passa de 45 kg para 45,5 kg" |
| 14 | `views/MovementsView.test.ts` | Entrada por fardo com sucesso | Aviso "Entrada de 2 Caixa 12 kg de Filé mignon registrada." |

