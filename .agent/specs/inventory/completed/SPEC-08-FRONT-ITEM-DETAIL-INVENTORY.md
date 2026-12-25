# Inventory 08 — Detalhe do insumo: edição, fardos, ações e histórico

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-08) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 04 (rotas do ciclo de vida e histórico), Inventory 07 (seções do formulário), Inventory 05 e 06, UI-05, UI-01 a UI-04, Spec 12 |
| Bloqueia     | — (última da série; depois dela, a verificação final do [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §4) |
| Referência   | [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 8, 9, 12, 16, 19, 22, 23; sem frame no Figma para o detalhe (decisão 8). As seções reaproveitam o frame do cadastro (`277-1352`), inclusive "Em uso" / "Inativar" dos fardos |

> **Revisão 12 (2026-12-23) — [Inventory 64](./SPEC-64-FRONT-UNIT-CHANGE-INVENTORY.md):** "Trocar unidade base" vira "Trocar unidade de medida" (`insumos/:itemId/trocar-unidade`, só admin, com ou sem movimentação). Insumo trocado fica só para consulta, com o link para o novo. Textos de `UNIT_CHANGE_HINT` e `MOVEMENTS_ONLY_DEACTIVATE` trocados.

> **Revisão (2026-12-12) — Inventory 49:** o detalhe e a edição trocam **grupo e categoria** (a categoria pode ser limpa com `null`), o histórico escreve "Grupo: A → B" e "Categoria: X → sem categoria", e o insumo produzido mostra os dois campos travados ("Definido pela ficha técnica."). Ver [Inventory 49](./SPEC-49-FRONT-ITEM-GROUP-FIELDS-INVENTORY.md).

> **Revisão 1 (2026-10-08) — implementação:** (1) O histórico mostra cada quantidade na unidade base da época, pela data: uma entrada mais antiga que uma troca de base usa o `from` dela; as da mesma transação já estão na base nova (`historyBaseUnits`, `history.ts`). Achado na verificação ponta a ponta ("Contém 5.000 un" numa fardo cadastrada em gramas). A regra só enxerga a página na tela: uma troca numa página anterior não chega às seguintes. (2) O card de nível usa o mesmo markup do `BaseStatCard` com `BaseIconTile`, e não o `BaseCard`, que tem outro raio, padding e sombra (D2 mantida: o `BaseStatCard` só mostra texto). (3) A seção fica "Estoque & Valoração", como o Figma e a Inventory 07. (4) `useItem.ts` também exporta `useItemCache` (`apply`, `refresh`, `forget`, `lostTheRole`), usado pelos composables de escrita; `usePackageActions.ts` exporta `usePackageSave` (diálogo) e `usePackageActions` (lista). (5) Avisos sem texto definido na spec: "Fardo {nome} cadastrada/alterada/inativada/reativada/excluída." e "Regra de valoração trocada para {regra}.". (6) A página da troca tem o próprio select "Nova unidade de medida" (a unidade fica no `ItemDetailsSection`, não no `ItemStockSection`); o schema lê a base atual por uma função, porque o insumo chega depois de o formulário nascer. Insumo bloqueado ao carregar mostra os mesmos textos da API. (7) Os botões "Inativar"/"Reativar" dos fardos têm `aria-label` com o nome do fardo. (8) O `BaseDropdownMenuLabel` da explicação (D7) aparece em caixa alta, como todo rótulo de menu.

> **Revisão 2 (2026-10-08) — `StockRangeFields`:** o aviso fixo dos níveis vira o `StockLevelScale`, com as faixas calculadas do mínimo e do máximo (Inventory 07 Revisão 5); no cadastro, os dois limites ficam bloqueados sem unidade de medida (Inventory 07 Revisão 4), o que não acontece no detalhe nem na troca de unidade base.

> **Revisão 3 (2026-10-08) — cards e nível (decisão do usuário):** os cards do detalhe quebravam o padrão: alturas diferentes, "R$ 10,75 / kg" em duas linhas e o card de Nível feito à mão, com o selo pequeno e alinhamento próprio. Agora são três `BaseStatCard` (Saldo atual, custo da regra e Valor em estoque), em 3 colunas, com o custo como "R$ 10,75" e o sufixo "/ kg" (UI-05 Revisão 6); o cozinheiro vê só o Saldo, no mesmo terço da linha. O Nível sai dos cards e vira o selo ao lado do nome, no cabeçalho, antes de "Inativo": é um status, não um número. Casos 14 e 17 atualizados em `ItemDetailView.test.ts`; `formatCostAmount` em `utils.ts`.

> **Revisão 4 (2026-10-08) — texto da conversão dos fardos (decisão do usuário):** a linha saía "contém 1,2 kg ·= 1.200 g no estoque": o Vue apaga a quebra de linha entre dois elementos do template, e o "=" colava no ponto. O ponto sai e o texto fica numa linha só do template: "contém 1,2 kg = 1.200 g no estoque". Caso 27 em `ItemDetailView.test.ts`.

> **Revisão 5 (2026-10-08) — campos decimais vazios no detalhe (bug):** Estoque mínimo, Estoque máximo e a Quantidade do diálogo de editar fardo abriam vazios, com o valor certo no formulário. A causa e a correção estão no `BaseDecimalInput` (UI-05 Revisão 7). Caso novo em `ItemDetailView.test.ts`.

> **Revisão 6 (2026-10-08) — "Voltar para Estoque" (decisão do usuário):** o botão de voltar do detalhe (cabeçalho e "Insumo não encontrado") e o da troca de unidade base passam de "Voltar para Visão Geral" para "Voltar para Estoque", como o cadastro e as Categorias. A story `Inventory/InventoryView` passa a registrar as rotas do inventory (Visão Geral, Categorias, cadastro e detalhe): sem elas, a lista renderizada de novo depois de trocar um filtro quebrava com "No match for estoque-insumo".

> **Revisão 7 (2026-10-13) — ADR-001 (Inventory 10):** a troca de regra saiu do detalhe; a seção virou 'Limites de estoque' e a linha 'Última compra' entrou sob os cards (`data-part="last-purchase"`, só para quem vê custos).

> **Revisão 8 (2026-10-23) — Inventory 13:** FC editável (vai no `PATCH` só se mudou; histórico "Fator de correção alterado de 1,00 para 1,15"). No insumo semi-preparado: nome desabilitado com "Nome definido pela ficha técnica." e o link "Ver ficha técnica", sem o botão "Ações", fardos trocadas pelo texto, linha "Custo teórico da ficha" sob os cards. Exclusão recusada com `ITEM_IN_USE` mostra a mensagem da API no diálogo e troca o botão por "Inativar".

> **Revisão 9 (2026-11-19):** campo `is_resale` (caixa "Item de revenda", oculta para semi-preparado, selo "Revenda" e filtro da lista), na [Inventory 25](./SPEC-25-FRONT-ITEM-RESALE-INVENTORY.md).

> **Revisão 10 (2026-11-20) — Inventory 26:** aviso de saldo desatualizado na Visão Geral e no detalhe (Inventory 26): a legenda "Vendas lançadas até ..." sob o cartão "Saldo atual" (admin e estoquista); a grade dos três cartões passa a alinhar pelo topo (`items-start`).

> **Revisão 11 (2026-12-03) — Inventory 34:** o detalhe do insumo herda os papéis da rota-mãe do Estoque (admin e estoquista): o cozinheiro recebe "Acesso negado". O modo só leitura do cozinheiro fica na view e nos testes, que a montam direto. Ver [Inventory 34](./SPEC-34-FRONT-COOK-MY-MOVEMENTS-INVENTORY.md).

---

## 1. Objetivo

Criar a tela de **detalhe do insumo** em `/estoque/insumos/:itemId`, para todos os papéis (o cozinheiro só lê). Ela tem:

1. **Resumo do estoque:** saldo, nível, custo e valor (custo e valor escondidos do cozinheiro).
2. **Edição dos dados cadastrais** com o formulário do cadastro:
   - nome, SKU, descrição e categoria;
   - unidade de medida dentro da mesma grandeza;
   - mínimo e máximo.
3. **Regra de valoração**, trocada só pelo admin, com confirmação.
4. **Fardos:** cadastrar, editar o nome e o fator, inativar, reativar e excluir as sem uso.
5. **Ações do insumo:**
   - inativar e reativar;
   - trocar a unidade base e excluir, só para insumo recém-criado (decisão 12).
6. **Histórico de alterações**, do mais recente para o mais antigo, legível ("Fardo Lata: fator 1.200 g → 1.250 g").

E fecha os encaixes deixados antes:
- o nome do insumo como link na Visão Geral;
- "Ver detalhes" no menu da linha, para todos;
- "Ver insumo" no aviso de nome parecido do cadastro.

## 2. Escopo

**Dentro do escopo**
- Rotas `insumos/:itemId` e `insumos/:itemId/unidade-base` em `estoque`.
- View de detalhe, página de troca de unidade base, diálogo de fardo, formatação do histórico.
- Extração do bloco de mínimo e máximo do `ItemStockSection` (Inventory 07) para um componente próprio, usado pelas duas telas.

**Fora do escopo**
- Lançamentos (entradas, saídas, ajustes) e a tela do livro-razão: motor transacional.
- Título dinâmico no breadcrumb e na aba (nome do insumo): o contrato de navegação só lê `meta.title` estático (UI-03). Fica "Insumo" (D1).

---

## 3. Layout (sem Figma, decisão 8)

```
Início › Estoque › Insumo

← Voltar para Visão Geral
MÓDULO DE SUPRIMENTOS
Milho em conserva  [INATIVO]                                   [ Ações ▾ ]
Secos · SKU PRD-00124

┌ Saldo atual ┐ ┌ Nível ┐ ┌ Custo médio ┐ ┌ Valor em estoque ┐
│ 12 kg       │ │ IDEAL │ │ R$ 10,75/kg │ │ R$ 129,00        │
└─────────────┘ └───────┘ └─────────────┘ └──────────────────┘

[ Dados do Insumo ]           ← ItemDetailsSection (Inventory 07)
[ Estoque e Valoração ]       ← regra (cartões) + mínimo e máximo
                              [ Descartar alterações ] [ Salvar alterações ]
[ Como este insumo é comprado? ]  ← lista de fardos com ações + "Adicionar fardo"
[ Histórico de alterações ]   ← lista paginada
```

| Elemento | Componentes |
|----------|-------------|
| Resumo | Quatro `BaseStatCard` (dois para o cozinheiro); o nível como `StockLevelBadge` no lugar do número |
| "Ações" | `BaseDropdownMenu` com `BaseButton` secundário de gatilho (só admin e estoquista) |
| Seções | `BaseSectionHeader`, as seções da Inventory 07 e o novo `StockRangeFields` |
| Fardos | Lista no estilo do Figma (linhas com nome, "contém", prévia e selos), com `ItemPackageActions` por linha |
| Diálogos | `PackageFormDialog` (`BaseDialog`), `BaseConfirmDialog` para inativar, excluir e trocar a regra |
| Histórico | `<ol>` de entradas com data, autor e descrição, e `BasePagination` |

A tela é validada pelas stories e pela skill `verify`.

---

## 4. Estrutura de arquivos

```
frontend/src/features/inventory/
├── route.ts                                 # ALTERAR — duas filhas (§5)
├── service.ts                               # ALTERAR — §8.1
├── types.ts, constants.ts, utils.ts         # ALTERAR — chaves, tamanho do histórico, convertDisplayQuantity
├── schemas/
│   ├── item.schema.ts                       # ALTERAR — is_newly_created no itemSchema; historyEntrySchema
│   ├── item-edit.schema.ts                  # CRIAR — formulário de edição (§7.1)
│   ├── base-unit-change.schema.ts           # CRIAR — formulário da troca (§7.2)
│   └── package-form.schema.ts               # CRIAR — diálogo de fardo (§7.3)
├── composables/
│   ├── useItem.ts                           # CRIAR — consulta do insumo (§8.2)
│   ├── useItemHistory.ts                    # CRIAR
│   ├── useUpdateItem.ts                     # CRIAR — edição e regra (§10.1, §10.2)
│   ├── useItemLifecycle.ts                  # CRIAR — status, exclusão (§10.3, §10.4)
│   ├── usePackageActions.ts                 # CRIAR (§9.5)
│   └── useBaseUnitChange.ts                 # CRIAR (§9.7)
├── history.ts                               # CRIAR — describeHistoryEntry (§9.6)
├── components/
│   ├── ItemStockSection.vue                 # ALTERAR — usa StockRangeFields (§12)
│   ├── StockRangeFields.vue                 # CRIAR — mínimo, máximo e o quadro das faixas
│   ├── ItemDetailsSection.vue               # ALTERAR — prop readonly e exclude do parecido (§9.3)
│   ├── CategoryField.vue                    # ALTERAR — mostra a categoria atual inativa (§9.3)
│   ├── SimilarItemsNotice.vue               # ALTERAR — link "Ver insumo" (§9.8)
│   ├── ItemSummaryCards.vue                 # CRIAR (§9.2)
│   ├── ItemPackagesList.vue                 # CRIAR (§9.5)
│   ├── PackageFormDialog.vue                # CRIAR (§9.5)
│   ├── ItemHistoryList.vue                  # CRIAR (§9.6)
│   ├── ItemActionsButton.vue                # CRIAR — menu "Ações" do cabeçalho (§9.4)
│   ├── InventoryItemsTable.vue              # ALTERAR — nome como link (§9.8)
│   └── ItemActionsMenu.vue                  # ALTERAR — "Ver detalhes" (§9.8)
└── views/
    ├── ItemDetailView.vue                   # CRIAR (§9.1)
    ├── BaseUnitChangeView.vue               # CRIAR (§9.7)
    └── InventoryView.vue                    # ALTERAR — coluna de ações volta para o cozinheiro (§9.8)
```

`history.ts` fica na raiz da feature, como o `utils.ts`: funções puras, sem Vue. Ele recebe rótulos e formatadores e não importa componentes.

**Testes:** ao lado dos arquivos, mais as stories `views/ItemDetailView.stories.ts` e `views/BaseUnitChangeView.stories.ts`.

**Testes existentes que mudam:**
- os da Inventory 05 sobre a coluna de ações do cozinheiro (caso 29 de lá) e o conteúdo do menu (caso 31);
- os da Inventory 07 sobre o `ItemStockSection` (casos 25 a 28 de lá), que passam a achar mínimo e máximo dentro do `StockRangeFields`, sem mudar o que conferem.

---

## 5. Rotas — `route.ts`

```ts
export const ITEM_DETAIL_ROUTE_NAME = 'estoque-insumo'
export const BASE_UNIT_CHANGE_ROUTE_NAME = 'estoque-insumo-unidade-base'

// children of 'estoque', after 'insumos/novo' (Inventory 07 §5)
{
  path: 'insumos/:itemId',
  name: ITEM_DETAIL_ROUTE_NAME,
  component: () => import('./views/ItemDetailView.vue'),
  props: true,
  meta: { title: 'Insumo' },
},
{
  path: 'insumos/:itemId/unidade-base',
  name: BASE_UNIT_CHANGE_ROUTE_NAME,
  component: () => import('./views/BaseUnitChangeView.vue'),
  props: true,
  meta: { title: 'Trocar unidade base', roles: ['admin', 'stockist'] },
}
```

- **Breadcrumb:** "Início › Estoque › Insumo" e "Início › Estoque › Trocar unidade base".
- **Detalhe:** os três papéis abrem.
- **Troca de unidade base:** só admin e estoquista.
- **`itemId` que não é UUID:** a view mostra o estado "Insumo não encontrado" (§9.1), sem chamar a API.

---

## 6. Contrato consumido

| Rota | Uso | Spec |
|------|-----|------|
| `GET /inventory/items/{id}` | Detalhe (`ItemOut` com `is_newly_created`) | Inventory 02 §4.3, Inventory 04 §4.1 |
| `PATCH /inventory/items/{id}` | Salvar dados cadastrais | Inventory 04 §4.2 |
| `PATCH /inventory/items/{id}/valuation-method` | Trocar regra (admin) | Inventory 04 §4.3 |
| `PATCH /inventory/items/{id}/status` | Inativar e reativar | Inventory 04 §4.4 |
| `POST /inventory/items/{id}/base-unit-change` | Trocar unidade base | Inventory 04 §4.5 |
| `DELETE /inventory/items/{id}` | Excluir | Inventory 04 §4.6 |
| Rotas de fardo | Diálogo e ações dos fardos | Inventory 04 §4.7 |
| `GET /inventory/items/{id}/history` | Histórico | Inventory 04 §4.8 |
| `GET /inventory/items/similar?name=&exclude_item_id=` | Parecidos na edição do nome | Inventory 02 §4.4 |
| `GET /inventory/categories/options` | Select de categoria | Inventory 01 §4.2 |

| Código | Na tela |
|--------|---------|
| `404 ITEM_NOT_FOUND` | Estado "Insumo não encontrado" com "Voltar para Visão Geral"; numa ação, o mesmo estado e as listas invalidadas |
| `409 ITEM_ALREADY_EXISTS`, `SKU_ALREADY_EXISTS`, `CATEGORY_*`, `UNIT_NOT_ALLOWED`, `VALIDATION_ERROR` | Nos campos, como no cadastro (Inventory 07 §10.2) |
| `409 ITEM_NOT_NEWLY_CREATED`, `ITEM_INACTIVE` | Mensagem da API no diálogo ou na página da troca, e o insumo é recarregado (o estado mudou enquanto a tela estava aberta) |
| `409 PACKAGE_ALREADY_EXISTS` | No campo nome do diálogo de fardo |
| `409 PACKAGE_LIMIT_REACHED`, `PACKAGE_IN_USE` | Mensagem da API no diálogo; o insumo é recarregado |
| `404 PACKAGE_NOT_FOUND` | Aviso "Este fardo não existe mais." e o insumo é recarregado |
| `403 FORBIDDEN_ROLE` | Revalida a sessão, como no cadastro |

---

## 7. Schemas de formulário

### 7.1. Edição — `item-edit.schema.ts`

Os campos `name`, `sku`, `description`, `categoryId`, `unit`, `minStock` e `maxStock` têm as mesmas regras do `item-form.schema.ts` (Inventory 07 §7.3). As regras ficam num só lugar e os dois schemas as compõem.

Diferença: `unit` só aceita a mesma grandeza da `base_unit` do insumo. As opções do select já vêm filtradas (kg/g, L/ml ou un).

`toUpdateItemPayload(item, values)` manda **só o que mudou** (Inventory 04 §4.2):

| Mudança | Vai no corpo |
|---------|--------------|
| Nome, SKU, descrição, categoria | O campo, com `sku` e `description` vazios como `null` |
| Unidade (kg ↔ g) | `unit` **e** `min_stock` e `max_stock` (já convertidos na tela, §9.3) |
| Mínimo ou máximo | `min_stock` e `max_stock`, sempre juntos |
| Nada | Nada é enviado: o botão "Salvar alterações" fica desabilitado sem mudança |

### 7.2. Troca de unidade base — `base-unit-change.schema.ts`

Os campos do cadastro que dependem da unidade (Inventory 07 §7.3):
- `unit`, com opções só **das outras grandezas**;
- `initialQuantity`, `initialUnit`, `costMode` e `initialCost`;
- `minStock` e `maxStock`;
- `packages`.

As regras são as mesmas. `toBaseUnitChangePayload(values)` monta o corpo da Inventory 04 §4.5.

### 7.3. Fardo — `package-form.schema.ts`

`{ name, factorQuantity, factorUnit }` com as regras de uma linha de fardo do cadastro. Há uma regra a mais: o nome não pode repetir o de outra fardo do mesmo insumo (ativas e inativas), sem diferenciar maiúsculas e acentos ("Este insumo já tem um fardo com este nome."). A API confere de novo (`409`).

---

## 8. Dados

### 8.1. Serviço — `service.ts`

```ts
getItem(itemId: string): Promise<Item>
updateItem(itemId: string, body: UpdateItemPayload): Promise<Item>
setValuationMethod(itemId: string, method: ValuationMethod): Promise<Item>
setItemStatus(itemId: string, isActive: boolean): Promise<void>      // Inventory 05: returns the Item from now on (§12)
changeBaseUnit(itemId: string, body: BaseUnitChangePayload): Promise<Item>
deleteItem(itemId: string): Promise<void>
createPackage(itemId: string, body: PackagePayload): Promise<Item>
updatePackage(itemId: string, packageId: string, body: Partial<PackagePayload>): Promise<Item>
setPackageStatus(itemId: string, packageId: string, isActive: boolean): Promise<Item>
deletePackage(itemId: string, packageId: string): Promise<void>
getItemHistory(itemId: string, page: number): Promise<Paginated<HistoryEntry>>
```

### 8.2. Consultas e cache

```ts
// inventoryKeys gains:
item: (itemId: string) => ['inventory', 'item', itemId] as const,
history: (itemId: string, page: number) => ['inventory', 'item', itemId, 'history', page] as const,
export const HISTORY_PAGE_SIZE = 10
```

| Situação | Efeito no cache |
|----------|-----------------|
| Escrita que devolve o insumo | `setQueryData(item(id), novo)`; depois, `invalidateQueries(['inventory'])` com `refetchType: 'none'` para as listas e o resumo, e `invalidateQueries(['inventory','item',id,'history'])` com recarga. A tela não pisca e o histórico mostra a alteração na hora |
| Escrita sem corpo (`204`): excluir fardo, inativar ou reativar | `invalidateQueries(item(id))` com recarga, mais as listas e o histórico, como acima |
| Excluir o insumo | `removeQueries(item(id))`, listas invalidadas, navegação para a Visão Geral |

O histórico usa `page_size = 10` (D5) e `keepPreviousData`. A página fica em estado local, não na URL (D6).

---

## 9. Componentes

### 9.1. Página — `views/ItemDetailView.vue`

| Estado | O que aparece |
|--------|---------------|
| Carregando | Esqueleto do cabeçalho e dos cards |
| `404` ou `itemId` inválido | `BaseEmptyState` "Insumo não encontrado", com a descrição "Ele pode ter sido excluído." e o botão "Voltar para Visão Geral" |
| Outro erro | Mensagem da API e "Tentar novamente" |
| Carregado | Layout do §3 |

**Cabeçalho:**
- "← Voltar para Visão Geral";
- sobretítulo "MÓDULO DE SUPRIMENTOS";
- `h1` com o nome do insumo;
- selo "Inativo" quando inativo;
- linha de apoio "{categoria} · SKU {sku}" (sem SKU, só a categoria; categoria inativa com "(inativa)");
- `ItemActionsButton` à direita, para admin e estoquista.

**Aviso de sucesso** (`BaseAlert`, 6 s): mostra o resultado das ações da página e o `inventoryNotice` vindo da troca de unidade base (§9.7), lido uma vez do `history.state`.

### 9.2. Resumo — `ItemSummaryCards.vue`

| Card | Valor | Papéis |
|------|-------|--------|
| Saldo atual | `formatQuantity(stock, unit)` | Todos |
| Nível | `StockLevelBadge` (em vez de número) | Todos |
| Custo médio / Última compra (rótulo pela regra) | `formatUnitCost(current_cost, unit)` ou "—" | Admin e estoquista |
| Valor em estoque | `formatMoney(stock_value)` | Admin e estoquista |

Os cards de texto usam o `BaseStatCard`, que aceita `value` como texto. O de nível é um `BaseCard` com a mesma aparência, montado aqui, porque o `BaseStatCard` não recebe um selo (D2).

### 9.3. Edição — seções reaproveitadas

| Seção | Reuso | Diferença no detalhe |
|-------|-------|----------------------|
| "Dados do Insumo" (`ItemDetailsSection`) | Inventory 07 §9.3 | Prop `readonly` (cozinheiro): campos `readonly` e selects `disabled`. Os parecidos consultam com `exclude_item_id` e só depois que o nome muda. A unidade só oferece a mesma grandeza, com a ajuda "Para mudar de grandeza (por exemplo, de kg para unidades), use Ações › Trocar unidade base." quando o insumo é recém-criado |
| Categoria (`CategoryField`) | Inventory 07 §9.4 | Se a categoria atual está inativa, ela aparece como opção "{nome} (inativa)" só enquanto for a escolhida (Inventory 04 permite manter) |
| "Estoque e Valoração" | `StockRangeFields` (mínimo, máximo e o quadro das faixas, extraído do `ItemStockSection`) + os cartões da regra | Sem estoque inicial nem custo (plano §7: não se alteram pelo formulário). Os cartões da regra seguem o §10.2 |

**Mudança de unidade na mesma grandeza.** Mínimo e máximo exibidos são convertidos na hora por `convertDisplayQuantity(value, from, to)`. A função usa `multiplyDecimal` com o fator `"1000"` ou `"0.001"` e devolve o decimal com 3 casas, então "5" kg vira "5.000" g na tela e "1.500" g vira "1,5" kg. O que se vê é o que vai na API.

**Rodapé:**
- "Descartar alterações" (secundário) volta o formulário aos valores do insumo;
- "Salvar alterações" (primário, `loading`) envia o `toUpdateItemPayload`.

Os dois ficam desabilitados sem mudança. O cozinheiro não tem rodapé.

**Saída com alterações não salvas:** sem confirmação, como no cadastro (Inventory 07 §2).

### 9.4. Ações do cabeçalho — `ItemActionsButton.vue`

`BaseDropdownMenu` com o gatilho "Ações" (`BaseButton` secundário com `ChevronDown`):

| Item | Quando aparece | Efeito |
|------|----------------|--------|
| "Inativar insumo" (`PackageX`) | Ativo | Confirmação do §10.3 |
| "Reativar insumo" (`PackageCheck`) | Inativo | Direto (§10.3) |
| "Trocar unidade base" (`ArrowLeftRight`) | `is_newly_created` **e** ativo | Navega para `BASE_UNIT_CHANGE_ROUTE_NAME` |
| "Excluir insumo" (`Trash2`) | `is_newly_created` | Confirmação do §10.4 |

Quando o insumo já tem movimentações, "Trocar unidade base" e "Excluir insumo" não aparecem. No lugar deles, o menu mostra um `BaseDropdownMenuLabel` com o texto "Insumos com movimentações só podem ser inativados." (decisão 12), para o usuário saber por que as opções sumiram.

### 9.5. Fardos — `ItemPackagesList.vue`, `PackageFormDialog.vue` e `usePackageActions`

Mesma seção visual do cadastro ("Como este insumo é comprado?", a faixa de contexto e a ajuda do peso drenado), com os fardos existentes em linhas de leitura:

| Linha | Conteúdo |
|-------|----------|
| Nome | `font-semibold`; selo "Inativa" (`neutral`) quando inativa; linha atenuada |
| Fator | "contém {factor_display} {unidade}" e "= {factor} {base} no estoque" |
| Selo de uso | "Em uso" (`neutral`) quando `in_use` (Figma) |
| Ações (admin e estoquista) | "Editar" (`BaseIconButton` `Pencil`); "Inativar" ou "Reativar" (`BaseButton` secundário `sm`, como o "Inativar" do Figma); "Excluir" (`BaseIconButton` `Trash2`) só sem uso, como a lixeira do Figma |

- **"+ Adicionar fardo":** botão tracejado do Figma, que abre o `PackageFormDialog` vazio. Fica desabilitado com 20 fardos.
- **`PackageFormDialog`:**
  - título "Novo fardo" ou "Editar fardo";
  - campos nome, "contém" (`BaseDecimalInput`) e unidade da grandeza, com a prévia;
  - ao editar o fator de um fardo usada, uma ajuda explica: "O novo fator vale para os próximos lançamentos. Os lançamentos já feitos mantêm o fator antigo." (plano §4).
- **Excluir:** confirmação "Excluir o fardo {nome}?", corpo "Esta ação não pode ser desfeita.", botão "Excluir".
- **Inativar e reativar:** diretos, porque não perdem nada e se desfazem com um clique.
- **Sem fardos:** "Nenhum fardo cadastrada." acima do botão de adicionar.
- **Cozinheiro:** vê a lista sem ações nem botão de adicionar.

### 9.6. Histórico — `ItemHistoryList.vue` e `history.ts`

Cada entrada (`<li>`):
- data e hora em dd/mm/aaaa hh:mm (`<time datetime>`);
- `actor_name`;
- título;
- linhas de detalhe.

```ts
/** Plain texts of a history entry; base unit of the item at the time, for quantities. */
export function describeHistoryEntry(entry: HistoryEntry, context: HistoryContext): { title: string; details: string[] }
```

| `entity_type` + `action` | Título | Detalhes |
|--------------------------|--------|----------|
| `item` + `create` | "Insumo cadastrado" | — |
| `item` + `update` | "Insumo alterado" | Uma linha por campo do `changes` (tabela abaixo) |
| `item` + `deactivate` / `reactivate` | "Insumo inativado" / "Insumo reativado" | — |
| `package` + `create` | "Fardo {entity_name} cadastrada" | "Contém {factor} {base}" |
| `package` + `update` | "Fardo {entity_name} alterada" | Linhas de `name` e `factor` |
| `package` + `deactivate` / `reactivate` | "Fardo {entity_name} inativada" / "reativada" | — |
| `package` + `delete` | "Fardo {entity_name} excluído" | — |

| Campo em `changes` | Linha |
|--------------------|-------|
| `name` | "Nome: {de} → {para}" |
| `sku` | "SKU: {de ou '—'} → {para ou '—'}" |
| `description` | "Descrição alterada" (texto longo, sem os valores) |
| `category_id` | "Categoria: {de} → {para}", com os nomes resolvidos pelas opções de categoria. Id fora das opções (inativa ou excluída): "Categoria alterada" |
| `unit` | "Unidade de medida: {kg} → {g}" (rótulos do `UNIT_LABELS`) |
| `base_unit` | "Unidade base: {g} → {un}" |
| `min_stock`, `max_stock` | "Estoque mínimo: 5.000 g → 4.000 g", na unidade base da época: a do próprio registro, se ele trocou a base, senão a atual |
| `valuation_method` | "Regra de valoração: Custo médio → Última compra" |
| `factor` | "Fator: 1.200 g → 1.250 g" |
| Outro | "{campo} alterado" (o backend acrescentou um campo que a tela ainda não conhece) |

- **Paginação:** `BasePagination`, 10 por página.
- **Sem registros:** "Nenhuma alteração registrada." (não deve acontecer, porque o cadastro já registra).
- **Cozinheiro:** vê o histórico (decisão 16).

### 9.7. Troca de unidade base — `views/BaseUnitChangeView.vue`

- **Cabeçalho:**
  - "← Voltar para o insumo";
  - `h1` "Trocar unidade base";
  - subtítulo "{nome} · hoje em {Gramas (g)}".
- **`BaseAlert` `neutral` explicando o efeito** (decisão 12):
  > "O estoque inicial atual ({12 kg}) será estornado e substituído pelo que você informar aqui. Os fardos atuais saem: os já usados ficam inativos e os outros são excluídos. Tudo fica registrado no histórico."
- **Formulário:**
  - `ItemStockSection` (Inventory 07), com a unidade de medida restrita às outras grandezas;
  - `ItemPackagesSection`, começando vazia;
  - o método de valoração não aparece, porque não muda.
- **Rodapé:** "Cancelar" (volta ao detalhe) e "Trocar unidade base" (primário, `loading`).
- **Sucesso:** volta ao detalhe com `inventoryNotice` "Unidade base de {nome} trocada para {Unidades (un)}.". O cache do insumo recebe a resposta.
- **Erros:**
  - de campo, como no cadastro;
  - `ITEM_NOT_NEWLY_CREATED` e `ITEM_INACTIVE`: alerta com a mensagem da API e o botão "Voltar para o insumo".
- **Insumo que não pode trocar** (não recém-criado ou inativo), detectado ao carregar: a página mostra o mesmo alerta, sem o formulário.

### 9.8. Encaixes nas telas anteriores

| Tela | Mudança |
|------|---------|
| Visão Geral, tabela (Inventory 05 §9.4) | O nome do insumo vira `RouterLink` para o detalhe (`font-semibold hover:underline`) |
| Visão Geral, menu (Inventory 05 §9.6) | "Ver detalhes" (`Eye`) como primeiro item, para todos; a coluna de ações volta para o cozinheiro só com ele |
| Cadastro, aviso de parecidos (Inventory 07 §9.3) | Cada nome ganha o link "Ver insumo": `BaseLink` com `href = router.resolve({ name: ITEM_DETAIL_ROUTE_NAME, params }).href` e `external`, que abre numa nova aba (`target="_blank"`, `rel="noopener noreferrer"` e o "(abre em nova aba)" para leitor de tela, já do `BaseLink`), para não perder o formulário |

---

## 10. Ações

### 10.1. Salvar dados — `useUpdateItem`

| Passo | Detalhe |
|-------|---------|
| 1 | Monta o corpo com o `toUpdateItemPayload` (§7.1) |
| 2 | Sucesso: `setQueryData`, o formulário recomeça dos valores devolvidos, aviso "Alterações salvas.", histórico recarregado |
| 3 | Erro: `toFeedback` do cadastro (Inventory 07 §10.2), com foco no primeiro campo |

### 10.2. Trocar a regra de valoração (admin)

- **Admin:**
  - clicar no outro cartão abre a confirmação: título "Trocar a regra de valoração?", corpo "O valor do estoque de {nome} passa a usar {Última compra} na hora. Nada é lançado, e a troca fica no histórico.", botão "Trocar regra";
  - ao confirmar, chama o `PATCH /valuation-method`;
  - cancelar volta o cartão à regra atual.
- **Estoquista e cozinheiro:** os cartões ficam somente leitura (opção não escolhida desabilitada), com a ajuda "Só um administrador pode trocar a regra de valoração."
- **Separação:** a troca é independente do "Salvar alterações" e não toca no formulário.

### 10.3. Inativar e reativar

- **Inativar:** confirmação com os textos da Visão Geral (Inventory 05 §10), aviso "{nome} foi inativado." e cache atualizado.
- **Reativar:** direto, com o aviso "{nome} foi reativado.".

### 10.4. Excluir

- **Confirmação:** tom `danger`, título "Excluir {nome}?", corpo "O insumo, os fardos e o estoque inicial serão excluídos. Esta ação não pode ser desfeita.", botão "Excluir".
- **Sucesso:** vai para a Visão Geral com `inventoryNotice` "{nome} foi excluído.".
- **`409 ITEM_NOT_NEWLY_CREATED`:** mensagem da API no diálogo e insumo recarregado (o menu passa a mostrar a explicação do §9.4).

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Breadcrumb e aba "Insumo", e o nome do insumo no `h1` | O contrato de navegação usa `meta.title` estático; título dinâmico é mudança de UI-03, fora da série |
| D2 | Card de nível montado com `BaseCard`, não `BaseStatCard` | O `BaseStatCard` só exibe texto; um selo dentro dele pediria outra prop no primitivo |
| D3 | Troca de unidade base em página própria | O corpo da troca é quase um cadastro (unidade, mínimo, máximo, estoque, custo e fardos); num diálogo ficaria apertado e perderia o reuso das seções |
| D4 | Ações de fardo imediatas, independentes do "Salvar alterações" | Cada uma é uma rota própria da API, que devolve o insumo; misturar com o formulário criaria um "salvar" que faz várias chamadas |
| D5 | Histórico com 10 por página | É uma seção da página, não a tela inteira |
| D6 | Página do histórico em estado local, não na URL | A URL é do insumo; o F5 volta ao começo do histórico, o que basta |
| D7 | Opções indisponíveis do menu substituídas por uma linha explicativa | O usuário sabe por que não pode excluir ou trocar a base (decisão 12) |
| D8 | Conversão de mínimo e máximo na troca kg ↔ g feita na tela, com `multiplyDecimal` | O usuário vê o valor na unidade nova antes de salvar; a API recebe exatamente o que foi exibido |
| D9 | "Ver insumo" no cadastro abre em nova aba | Não perde o formulário preenchido |

---

## 12. Ajustes em outras specs

- **Inventory 05:**
  - `setItemStatus` passa a devolver o `Item` (a API já devolve o `ItemOut`, Inventory 04 §4.4), para o detalhe atualizar o cache sem nova consulta. A lista continua só invalidando.
  - A tabela e o menu ganham os encaixes do §9.8.

  Nota de revisão na Inventory 05 ao implementar.
- **Inventory 07:**
  - O `ItemStockSection` passa a usar o `StockRangeFields`.
  - O `ItemDetailsSection` ganha `readonly` e o `exclude` dos parecidos.
  - O `CategoryField` mostra a categoria atual inativa.
  - O `SimilarItemsNotice` ganha o link do §9.8.

  Nenhum comportamento do cadastro muda. Nota de revisão na Inventory 07 ao implementar.

---

## 13. Critérios de aceite

- [ ] `/estoque/insumos/:itemId` abre para os três papéis; o cozinheiro vê tudo só para leitura, sem custo, valor nem ações; id inválido ou insumo apagado mostra "Insumo não encontrado".
- [ ] Salvar envia só o que mudou, converte mínimo e máximo na troca kg ↔ g e mostra erros nos campos.
- [ ] A regra só é trocada pelo admin, com confirmação, e o resumo reflete o valor novo.
- [ ] Fardos: cadastrar, editar (com a ajuda do fator), inativar, reativar e excluir as sem uso, com os selos do Figma.
- [ ] "Trocar unidade base" e "Excluir" só aparecem para recém-criado; com movimentações, o menu explica por quê.
- [ ] A troca de unidade base grava pela página própria e volta ao detalhe com o aviso; a exclusão volta à Visão Geral com o aviso.
- [ ] O histórico lista insumo e fardos com os textos do §9.6, inclusive de fardo excluída, e pagina.
- [ ] O nome na Visão Geral, o "Ver detalhes" e o "Ver insumo" do cadastro levam ao detalhe.
- [ ] Stories (admin, estoquista, cozinheiro, recém-criado e com movimentações, troca de unidade); axe sem violações com o menu e os diálogos abertos.
- [ ] Verificação no navegador (skill `verify`) dos fluxos V2, V5, V6 e V7 do roteiro §4, que passam por esta tela.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` verdes.

## 14. Casos de teste

### Schemas e utilitários

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | `itemSchema` com `is_newly_created` | Aceita; sem o campo, recusa |
| 02 | `historyEntrySchema` com `changes: null` e com `changes` de/para | Aceita os dois |
| 03 | `toUpdateItemPayload` sem mudança; só o nome; só o mínimo; unidade kg → g | `{}`; `{ name }`; `{ min_stock, max_stock }`; `{ unit, min_stock, max_stock }` |
| 04 | `convertDisplayQuantity("5", "kg", "g")`, `("1500", "g", "kg")`, `("1234.567", "g", "kg")` | `"5000.000"`, `"1.500"`, `"1.235"` (decimal em ponto fixo com 3 casas; a tela formata) |
| 05 | `package-form.schema` com nome de outra fardo do insumo ("lata" com "Lata" inativa) | Erro de nome repetido |
| 06 | `toBaseUnitChangePayload` do exemplo da Inventory 04 §4.5 | Corpo igual ao de lá |

### Histórico (`history.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 07 | `item` `create` | "Insumo cadastrado" sem detalhes |
| 08 | `item` `update` com nome, SKU nulo → "PRD-1", descrição e regra | As quatro linhas da §9.6 |
| 09 | `item` `update` com `base_unit` g → un e `min_stock` 5000 → 10 | "Unidade base: g → un" e "Estoque mínimo: 5.000 g → 10 un" |
| 10 | `category_id` com os dois ids nas opções; com um id desconhecido | "Categoria: Secos → Mercearia"; "Categoria alterada" |
| 11 | `package` `update` de fator | "Fardo Lata alterado" e "Fator: 1.200 g → 1.250 g" |
| 12 | `package` `delete` | "Fardo Caixa excluído" |
| 13 | Campo desconhecido | "{campo} alterado" |

### Componentes e tela

| # | Cenário | Esperado |
|---|---------|----------|
| 14 | Admin abre insumo ativo recém-criado | Cabeçalho, quatro cards, seções editáveis, menu com as quatro ações aplicáveis |
| 15 | Insumo com movimentações | Menu sem trocar base e excluir, com a explicação |
| 16 | Insumo inativo recém-criado | Selo "Inativo"; menu com "Reativar" e "Excluir", sem "Trocar unidade base" |
| 17 | Cozinheiro | Dois cards; campos somente leitura; sem rodapé, sem ações, sem botões de fardo; histórico visível |
| 18 | Estoquista | Cartões da regra somente leitura com a ajuda |
| 19 | `404`; `itemId` "abc" | "Insumo não encontrado" com o botão de voltar; sem chamada no segundo |
| 20 | Editar nome e salvar | `PATCH` só com `name`; aviso; histórico recarregado |
| 21 | Trocar kg → g | Mínimo e máximo exibidos convertidos; o corpo leva os três |
| 22 | `409 ITEM_ALREADY_EXISTS` ao salvar | Erro no nome |
| 23 | "Descartar alterações" | Formulário volta aos valores do insumo; botões desabilitados |
| 24 | Categoria atual inativa | Opção "{nome} (inativa)" escolhida |
| 25 | Parecidos na edição | Só depois de mudar o nome; com `exclude_item_id` |
| 26 | Admin troca a regra e confirma; cancela | `PATCH /valuation-method`, resumo atualizado; cancelar volta o cartão |
| 27 | Fardos: em uso, sem uso e inativa | Selos e ações da §9.5 (lixeira só na sem uso) |
| 28 | Adicionar fardo pelo diálogo | `POST`; cache atualizado; diálogo fechado |
| 29 | Editar fator de fardo usada | Ajuda do fator no diálogo; `PATCH` com o fator |
| 30 | `409 PACKAGE_ALREADY_EXISTS`; `409 PACKAGE_IN_USE` ao excluir | Erro no nome; mensagem no diálogo e insumo recarregado |
| 31 | 20 fardos | "Adicionar fardo" desabilitado |
| 32 | Inativar insumo e confirmar; reativar | `PATCH /status`; avisos; selo atualizado |
| 33 | Excluir e confirmar | `DELETE`; navegação para a Visão Geral com o aviso |
| 34 | `409 ITEM_NOT_NEWLY_CREATED` ao excluir | Mensagem no diálogo; insumo recarregado; menu com a explicação |
| 35 | Histórico com 12 entradas | 10 na primeira página; paginação |

### Troca de unidade base (`BaseUnitChangeView.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 36 | Abre para insumo recém-criado em `kg` | Alerta com "12 kg"; unidade só com L, ml e un; fardos vazias |
| 37 | Envio válido | `POST /base-unit-change`; volta ao detalhe com o aviso |
| 38 | `409 ITEM_NOT_NEWLY_CREATED` | Alerta com a mensagem e "Voltar para o insumo" |
| 39 | Insumo com movimentações ao carregar | Alerta sem o formulário |
| 40 | Cozinheiro | Acesso negado (rota) |

### Encaixes

| # | Cenário | Esperado |
|---|---------|----------|
| 41 | Visão Geral: nome do insumo | Link para o detalhe |
| 42 | Menu da linha para o cozinheiro | Só "Ver detalhes" |
| 43 | Aviso de parecidos no cadastro | Link "Ver insumo" com o `href` do detalhe, `target="_blank"` e `rel="noopener noreferrer"` |
