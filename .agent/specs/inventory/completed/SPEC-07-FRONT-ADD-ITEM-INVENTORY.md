# Inventory 07 — Tela de cadastro de insumo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-08) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 02 (`POST /items`, `/items/similar`), Inventory 05 (feature e rota-mãe), Inventory 06 (`CategoryFormDialog`, `useSuggestedCategories`), UI-05, UI-01 a UI-04, Spec 12 |
| Bloqueia     | Inventory 08 (reaproveita as seções do formulário) |
| Referência   | [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 9, 10, 11, 13, 14, 16, 22, 23, 24; Figma "Cadastro de Insumo (Light)" (`277-1352`, [`LINKS.md`](../../../docs/inventory/figma/LINKS.md)); plano do time ([`README.md`](../../../docs/inventory/README.md)) §3 e §4 |

> **Revisão (2026-12-12) — Inventory 49:** a categoria obrigatória do insumo foi substituída por **grupo obrigatório e categoria opcional** (só as vinculadas ao grupo); um grupo único é escolhido sozinho, trocar o grupo limpa a categoria que não pertence e sem grupo na empresa o formulário abre bloqueado. "Nova categoria" e "Usar categorias sugeridas" saem do campo (as categorias se gerenciam em Grupos). Ver [Inventory 49](./SPEC-49-FRONT-ITEM-GROUP-FIELDS-INVENTORY.md).

> **Revisão 1 (2026-10-08) — implementação:** (1) O formulário do TanStack fica em `composables/useItemForm.ts` (arquivo novo, aprovado pelo usuário): `useItemForm`, os tipos `ItemForm` e `ItemFieldErrors` e o `fieldMessage`, que as três seções e a Inventory 08 usam. (2) O select da unidade do estoque inicial junta unidades e embalagens com valores codificados (`unit:kg`, `package:0`), porque o `BaseSelect` só aceita texto; o formulário guarda o `InitialUnitChoice`. (3) O `ItemStockSection` recebe a prop `showValuation` (padrão `true`), para a Inventory 08 reaproveitar só o estoque inicial e os limites. (4) Remover uma embalagem ainda sem nome tem o rótulo "Remover embalagem {número}". (5) Com o diálogo "Insumo cadastrado" aberto, o axe aponta contraste baixo em três campos do formulário: eles ficam atrás da camada do modal (`bg-overlay`, corpo inerte), então não é defeito; o diálogo sozinho passa sem violações.

> **Revisão 2 (2026-10-08) — Inventory 08 §12:** o `ItemStockSection` usa o `StockRangeFields` (mínimo, máximo e o quadro das faixas); o `ItemDetailsSection` ganha `readonly`, `currentCategory` e `unitHint`; o `CategoryField`, a prop `current` (categoria atual inativa como opção); o `SimilarItemsNotice`, o link "Ver insumo" em nova aba. O caso 30 tem timeout de 15 s: monta 20 linhas e passou de 5 s com a máquina carregada. Nenhum comportamento do cadastro mudou.

> **Revisão 3 (2026-10-08) — ajustes da seção "Dados do Insumo" (decisão do usuário, depois da conclusão):** (1) §9.3: o rótulo do SKU passa a "SKU / código interno (opcional)", como a Descrição: no formulário, só o campo opcional leva marca. (2) §9.4: o "+ Nova categoria" do admin sai do `BaseSelect` `ghost` ao lado do select e vira a ação no fim da lista do próprio select (UI-04 Revisão 3), em `text-brand`, depois de um separador; abre o mesmo `CategoryFormDialog`, e o select ocupa a largura toda. O estado vazio ("Usar categorias sugeridas" e "Nova categoria") não muda. Vale também para o detalhe (Inventory 08), que usa as mesmas seções. Casos 19 e novos testes em `item-form.test.ts`.

> **Revisão 4 (2026-10-08) — layout da seção "Estoque & Valoração" (decisão do usuário):** o Método de valoração continua no topo, com os dois cartões lado a lado. Abaixo, uma linha com duas metades a partir de 1024 px: à esquerda, Estoque inicial e Unidade (estreita, 120 px), com a prévia "= … no estoque" sob o estoque; à direita, o Custo inicial com "Valor total / Preço por …" ao lado do campo, alinhado a ele. Abaixo de 1024 px, o custo desce para baixo do estoque. Mínimo, máximo e o aviso "Níveis de estoque" continuam embaixo, como antes. O estoque vem antes do custo porque o custo só habilita com o estoque inicial preenchido. Lado a lado, a dica "Informe o estoque inicial para registrar o custo." parecia repetir o erro do estoque ("Informe o estoque inicial. Use 0 se não houver."): a dica some enquanto o Estoque inicial mostra erro. Sem unidade de medida escolhida, Estoque inicial, Custo inicial, a forma do custo, Estoque mínimo e Estoque máximo ficam bloqueados (a Unidade já ficava; o `StockRangeFields` bloqueia os dois limites sem unidade, o que só acontece no cadastro), com a dica "Escolha a unidade de medida para informar o estoque e o custo." sob o estoque, no lugar da dica do custo, no padrão da seção de embalagens. Testes em `item-form.test.ts`. (Versões intermediárias descartadas pelo usuário: custo ao lado da valoração com cartões empilhados; os quatro campos de estoque numa linha.)

> **Revisão 5 (2026-10-08) — níveis de estoque com os números do insumo (decisão do usuário; revisa o texto do alerta da decisão 23 do acordo):** o alerta fixo "Níveis de estoque" ("Crítico com saldo até 50% do mínimo; Baixo abaixo do mínimo.") ficava escondido, repetia uma regra automática e citava só 2 dos 5 níveis. Em seu lugar, o `StockLevelScale` (componente novo da feature) mostra os 5 selos da lista com a faixa calculada do mínimo e do máximo digitados, pela decisão 11: Sem estoque "0 kg", Crítico "até 2,5 kg" (50% do mínimo, exato), Baixo "abaixo de 5 kg", Ideal "de 5 a 30 kg", Excesso "acima de 30 kg". Sem mínimo, máximo ou unidade, ou com o máximo menor ou igual ao mínimo: "Informe o mínimo e o máximo para ver os níveis de estoque." Fica no `StockRangeFields`, então vale também para o detalhe e a troca de unidade base. A constante `STOCK_LEVELS_HINT` sai. O selo "Sem estoque" passa a ser vermelho sólido (`BaseBadge` `danger-solid`, UI-04 Revisão 5), em todas as telas, e não divide mais o vermelho-claro com "Crítico". Testes em `components.test.ts`.

> **Revisão 6 (2026-10-08) — embalagens sem numeração (decisão do usuário):** a linha da embalagem perde o número à esquerda e o rótulo vira "Nome da embalagem" (sem "1", "2"...). O botão de remover continua "Remover embalagem {nome}", ou "{número}" enquanto não há nome, para o leitor de tela distinguir as linhas (Revisão 1, item 4). A partir de 768 px, os campos deixam as larguras fixas (192, 112 e 96 px), que deixavam metade da linha vazia, e dividem a linha em proporção: nome 3, quantidade 2, unidade 2 e a prévia "= … no estoque" 2; "contém" e a lixeira ficam com a largura natural. A ajuda do peso drenado ("Conserva: informe o peso que a cozinha aproveita...", §9.6) sai da seção, e a constante `DRAINED_WEIGHT_HINT` sai com ela; o caso 31 confere só as conversões fixas. Teste em `item-form.test.ts`.

> **Revisão 7 (2026-10-13) — ADR-001 (Inventory 10):** os cartões de método de valoração saíram do cadastro; o corpo do `POST /items` não leva mais `valuation_method`.

> **Revisão 8 (2026-10-23) — Inventory 13:** campo "Fator de correção padrão (FC)" na seção de dados (padrão "1,00", 2 casas, de 1,00 a 99,99), enviado como `correction_factor`.

> **Revisão 9 (2026-10-26) — teste manual do usuário:** os botões do pop-up "Insumo cadastrado" passam a "Cadastrar outro" e "Voltar para a lista" (eram "Sim, cadastrar outro" e "Não, voltar para a lista"; vale para o §9 e os casos 42 e 43). O par longo (364 px) não cabia numa linha do diálogo de 400 px e os botões empilhavam; o curto (299 px) fica em linha, como no pop-up da ficha técnica. A pergunta "Deseja cadastrar outro?" segue no texto.

---

## 1. Objetivo

Criar a tela **Criar Novo Insumo** em `/estoque/insumos/novo`, para o admin e o estoquista (decisão 16). Ela segue o frame do Figma e acrescenta o que o acordo pede:

1. **Dados do insumo:**
   - nome, com aviso de nome parecido (decisão 14);
   - SKU;
   - descrição;
   - categoria, com "+ Nova categoria" para o admin;
   - unidade de medida (kg, g, L, ml, un; decisão 9).
2. **Estoque e valoração:**
   - método ("Custo médio" ou "Última compra"; decisão 23);
   - estoque inicial na unidade ou numa embalagem;
   - custo inicial em "Valor total" ou "Preço por {unidade}" (decisão 10);
   - mínimo e máximo, com o texto das faixas (decisão 11).
3. **Embalagens de compra**, com a prévia "= 1.200 g no estoque" (plano §4).
4. **Ao salvar:** "Insumo cadastrado. Deseja cadastrar outro?" (plano §3).

E o botão **"Novo Insumo"** na Visão Geral, para o admin e o estoquista.

## 2. Escopo

**Dentro do escopo**
- Rota filha `insumos/novo` em `estoque`, com `roles: ['admin', 'stockist']`.
- Formulário completo, validação no cliente espelhando a API, mapeamento dos erros da API para os campos e foco no primeiro erro.
- Botão "Novo Insumo" no cabeçalho e no estado vazio da Visão Geral, e o aviso pós-cadastro lido lá (§9.8).

**Fora do escopo**
- Edição do insumo, troca de unidade base e gestão de embalagens depois do cadastro: Inventory 08. As seções do formulário são escritas para serem reaproveitadas lá (D1).
- Confirmação ao sair com dados digitados: "Cancelar" perde o que foi digitado, como no cadastro de membro (Team 05 §7.3).
- Link "ver insumo" nos nomes parecidos: Inventory 08 cria a rota de detalhe e acrescenta o link.

---

## 3. Inventário do Figma

| Elemento do frame | Nesta spec |
|-------------------|------------|
| "← Voltar para Gerenciamento de Estoque" | "Voltar para Visão Geral" (o nome da tela, decisão 25) |
| "Criar Novo Insumo" / "Preencha as informações técnicas para o controle de estoque." | Iguais |
| Seção "Dados do Produto" | "Dados do Insumo": o plano chama o item de insumo |
| Nome do insumo*, SKU / código interno, Descrição (opcional) | Iguais; aviso de nome parecido abaixo do nome (§9.3) |
| Categoria | Obrigatória (asterisco), com "+ Nova categoria" para o admin (§9.4) |
| Unidade de medida* "Quilograma (kg)" | Select com as cinco unidades, **sem** valor inicial (§9.3) |
| Seção "Estoque & Valoração" | Igual |
| "Preço inicial" (um campo em R$) | "Custo inicial" com o alternador "Valor total" / "Preço por {unidade}" (decisão 10) |
| Método "Última compra" / "Média dos Últimos 3 Meses" | "Custo médio" (padrão, à esquerda) e "Última compra" (decisões 4 e 23) |
| Estoque inicial, mínimo e máximo com "KG" | Com sufixo da unidade e a unidade no rótulo (UI-05, pergunta 1) |
| "Configuração de Alerta Crítico" com notificação push e "10% do estoque mínimo" | Quadro "Níveis de estoque" com o texto da decisão 23; sem push (decisão 11) |
| Seção "Como este insumo é comprado?" | Igual, com a faixa "Unidade de estoque deste insumo" e "Já funciona sem cadastro" |
| Linha de embalagem: nome, "contém", fator, unidade, "= 1.200 g no estoque" | Igual (§9.6) |
| "Em uso" / "Inativar" na Lata | Não se aplica ao cadastro: tudo é novo. Vale no detalhe (Inventory 08) |
| Aviso "Conserva: informe o peso que a cozinha aproveita (peso drenado)..." | Texto de ajuda da seção, uma vez só (§9.6) |
| "+ Adicionar embalagem" | Igual, até 20 |
| "Cancelar" / "Salvar Produto" | "Cancelar" / "Salvar Insumo" |

**Medidas finas** pelo Figma MCP na implementação (skill `design` §1.1).

---

## 4. Estrutura de arquivos

```
frontend/src/
├── shared/utils/decimal.ts                    # ALTERAR — compareDecimal (UI-05 revisão 2, §12)
└── features/inventory/
    ├── route.ts                               # ALTERAR — filha 'insumos/novo' (§5)
    ├── service.ts                             # ALTERAR — createItem, findSimilarItems (§8.1)
    ├── types.ts                               # ALTERAR
    ├── constants.ts                           # ALTERAR — unidades, fatores, limites, ordem dos campos (§7.1)
    ├── utils.ts                               # ALTERAR — normalizeName, basePreview (§8.4)
    ├── schemas/
    │   ├── item.schema.ts                     # ALTERAR — itemSchema (ItemOut), similarItemSchema (§7.2)
    │   └── item-form.schema.ts                # CRIAR — formulário (§7.3)
    ├── composables/
    │   ├── useCreateItem.ts                   # CRIAR (§10)
    │   └── useSimilarItems.ts                 # CRIAR (§8.3)
    ├── components/
    │   ├── ItemDetailsSection.vue             # CRIAR — dados do insumo (§9.3)
    │   ├── CategoryField.vue                  # CRIAR (§9.4)
    │   ├── SimilarItemsNotice.vue             # CRIAR (§9.3)
    │   ├── ItemStockSection.vue               # CRIAR — estoque e valoração (§9.5)
    │   ├── ItemPackagesSection.vue            # CRIAR (§9.6)
    │   └── PackageRow.vue                     # CRIAR (§9.6)
    └── views/
        ├── AddItemView.vue                    # CRIAR (§9.1)
        └── InventoryView.vue                  # ALTERAR — "Novo Insumo" e aviso (§9.8)
```

- **Testes** ao lado dos arquivos: `schemas/item-form.schema.test.ts`, `composables/useCreateItem.test.ts`, `composables/useSimilarItems.test.ts`, `components/item-form.test.ts`, `views/AddItemView.test.ts`. Story `views/AddItemView.stories.ts`.
- **Testes existentes que mudam:**
  - `shared/utils/decimal.test.ts` ganha os casos do `compareDecimal`;
  - os testes da Visão Geral ganham os do botão "Novo Insumo" e do aviso.

---

## 5. Rota — `route.ts`

```ts
export const ADD_ITEM_ROUTE_NAME = 'estoque-insumo-novo'

// child of 'estoque' (Inventory 05 §5)
{
  path: 'insumos/novo',
  name: ADD_ITEM_ROUTE_NAME,
  component: () => import('./views/AddItemView.vue'),
  meta: { title: 'Novo Insumo', roles: ['admin', 'stockist'] },
}
```

- **Breadcrumb:** "Início › Estoque › Novo Insumo", com "Estoque" ativo na sidebar.
- **Cozinheiro:** vai para o acesso negado.
- **Ordem das filhas:** `insumos/novo` vem antes de `insumos/:itemId` (Inventory 08).

---

## 6. Contrato consumido

| Rota | Uso | Spec |
|------|-----|------|
| `POST /inventory/items` | Salvar | Inventory 02 §4.2 |
| `GET /inventory/items/similar?name=` | Aviso de nome parecido | Inventory 02 §4.4 |
| `GET /inventory/categories/options` | Select de categoria | Inventory 01 §4.2 |
| `POST /inventory/categories`, `POST /inventory/categories/suggested` | Pelo `CategoryFormDialog` e pelo `useSuggestedCategories` | Inventory 06 |

| Código | Na tela |
|--------|---------|
| `409 ITEM_ALREADY_EXISTS` | Erro no campo nome (mensagem da API) |
| `409 SKU_ALREADY_EXISTS` | Erro no campo SKU |
| `404 CATEGORY_NOT_FOUND`, `422 CATEGORY_INACTIVE` | Erro no campo categoria; as opções são recarregadas |
| `422 UNIT_NOT_ALLOWED` | Erro no campo apontado pelo `field` (`initial_stock.unit` ou `packages.{i}.factor.unit`) |
| `422 INITIAL_COST_REQUIRED` | Erro no custo inicial |
| `422 VALIDATION_ERROR` | Erros de campo pelo `fields` (nomes da API traduzidos no §10.2) |
| `403 FORBIDDEN_ROLE` | A sessão é revalidada; papel perdido leva ao acesso negado (como o `lostTheRole` da Team 05) |
| Rede, `5xx` | Alerta no topo do formulário |

---

## 7. Constantes e schemas

### 7.1. `constants.ts`

```ts
export const UNIT_OPTIONS = [
  { value: 'kg', label: 'Quilograma (kg)' },
  { value: 'g', label: 'Grama (g)' },
  { value: 'l', label: 'Litro (L)' },
  { value: 'ml', label: 'Mililitro (ml)' },
  { value: 'un', label: 'Unidade (un)' },
] as const

/** Mirror of units.py (Inventory 02 §6.3): base unit and factor of each unit, as decimal text. */
export const UNIT_TO_BASE: Record<Unit, { base: BaseUnit; factor: string }> = {
  kg: { base: 'g', factor: '1000' },
  g: { base: 'g', factor: '1' },
  l: { base: 'ml', factor: '1000' },
  ml: { base: 'ml', factor: '1' },
  un: { base: 'un', factor: '1' },
}

export const BASE_UNIT_LABELS: Record<BaseUnit, string> = { g: 'Gramas (g)', ml: 'Mililitros (ml)', un: 'Unidades (un)' }

/** Mirror of the API limits (Inventory 02 §4.2): change both. */
export const ITEM_LIMITS = {
  nameMax: 120, skuMax: 40, descriptionMax: 1000, packageNameMax: 60, packagesMax: 20,
  quantityMax: '999999.999', factorMax: '99999.999', totalValueMax: '99999999.99', unitPriceMax: '99999.9999',
} as const

/** Screen order: the first field with an error gets the focus. */
export const ITEM_FORM_FIELD_ORDER = [
  'name', 'sku', 'description', 'categoryId', 'unit', 'valuationMethod',
  'initialQuantity', 'initialUnit', 'initialCost', 'minStock', 'maxStock', 'packages',
] as const

export const STOCK_LEVELS_HINT = 'Crítico com saldo até 50% do mínimo; Baixo abaixo do mínimo.'
export const DRAINED_WEIGHT_HINT =
  'Conserva: informe o peso que a cozinha aproveita (peso drenado), não o peso bruto da lata.'
```

### 7.2. Respostas — `item.schema.ts`

- **`itemSchema`:** espelha o `ItemOut` da Inventory 02 §4.3, com `packages` (`packageSchema`) e decimais em `decimalTextSchema`. A Inventory 08 acrescenta o `is_newly_created`.
- **`similarItemSchema`:** `{ id, name, is_active, is_exact }`.

### 7.3. Formulário — `item-form.schema.ts`

```ts
export interface ItemFormValues {
  name: string
  sku: string
  description: string
  categoryId: string | null
  unit: Unit | null
  valuationMethod: ValuationMethod          // 'moving_average' by default
  initialQuantity: string | null            // BaseDecimalInput, places 3
  initialUnit: InitialUnitChoice | null     // { kind: 'unit', unit } | { kind: 'package', index }
  costMode: 'total' | 'unit_price'          // 'total' by default
  initialCost: string | null                // places 2 (total) or 4 (unit price)
  minStock: string | null
  maxStock: string | null
  packages: { name: string; factorQuantity: string | null; factorUnit: Unit | null }[]
}
```

| Campo | Regra (mensagem) |
|-------|------------------|
| `name` | `trim`, de 2 a 120 ("Informe o nome do insumo." / "O nome pode ter no máximo 120 caracteres.") |
| `sku` | Opcional; `trim`; até 40; `^[A-Za-z0-9 ._/-]*$` ("Use letras, números, espaço e . _ / -.") |
| `description` | Opcional; até 1000 |
| `categoryId` | Obrigatório ("Escolha a categoria.") |
| `unit` | Obrigatória ("Escolha a unidade de medida.") |
| `initialQuantity` | Obrigatória, de 0 a 999999,999 ("Informe o estoque inicial. Use 0 se não houver.") |
| `initialUnit` | Obrigatória com a quantidade; uma unidade da mesma grandeza ou uma embalagem da lista |
| `initialCost` | Obrigatório se a quantidade > 0 ("Informe o custo do estoque inicial."); > 0; até R$ 99.999.999,99 (total) ou R$ 99.999,9999 (preço) |
| `minStock`, `maxStock` | Obrigatórios, de 0 a 999999,999; `maxStock > minStock` ("O máximo precisa ser maior que o mínimo.", no campo máximo) |
| `packages[i].name` | Obrigatório, até 60; sem repetir na lista, sem diferenciar maiúsculas e acentos ("Já existe uma embalagem com este nome.") |
| `packages[i].factorQuantity` | Obrigatório, > 0, até 99999,999 ("Informe quanto a embalagem contém.") |
| `packages[i].factorUnit` | Obrigatória, da mesma grandeza da unidade de medida |
| `packages` | Até 20 |

- Comparações de decimais com `compareDecimal` (§12), nunca com `Number`.
- `toCreateItemPayload(values)` monta o corpo da Inventory 02 §4.2:
  - `sku` e `description` vazios viram `null`;
  - a escolha da unidade inicial vira `unit` ou `package_index`;
  - `initial_cost` só vai com quantidade > 0, como `{ total_value }` ou `{ unit_price }`.

---

## 8. Dados

### 8.1. Serviço — `service.ts`

```ts
createItem(payload: CreateItemPayload): Promise<Item>                         // POST /inventory/items
findSimilarItems(name: string, options?: { signal?: AbortSignal }): Promise<SimilarItem[]>
```

O `findSimilarItems` manda o nome na query (`?name=`): não é dado pessoal (`api-contract` §1.5).

### 8.2. Categorias

O `CategoryField` usa:
- o `useCategoryOptions` (Inventory 05 §8.2);
- o `CategoryFormDialog` e o `useSuggestedCategories` (Inventory 06 §9.4 e §9.5).

### 8.3. Nome parecido — `useSimilarItems`

| Regra | Detalhe |
|-------|---------|
| Gatilho | Texto do nome com espera de 300 ms (`refDebounced`) |
| Mínimo | Só consulta com 3 caracteres ou mais depois de `normalizeName` (igual ao backend, Inventory 02 §4.4) |
| Consulta | `useQuery` com chave `['inventory', 'similar', normalizado]`, `staleTime` de 30 s; a anterior é cancelada pelo `signal` |
| Resultado | `exact` (o primeiro com `is_exact`) e `similar` (os outros) |
| Erro da consulta | Ignorado: o aviso some e o `409` da API continua protegendo (D4) |

### 8.4. `utils.ts`

```ts
/** Same rule as the backend normalize_name: no accents, case-folded, collapsed spaces. */
export function normalizeName(value: string): string

/** "10" × "1200" in the base unit: "12.000 g" (multiplyDecimal + formatDecimal). */
export function basePreview(quantity: string, factorBase: string, base: BaseUnit): string
```

---

## 9. Componentes

### 9.1. Página — `views/AddItemView.vue`

```
<section aria-labelledby="add-item-title" class="mx-auto max-w-5xl">
  <header> ← Voltar para Visão Geral · h1 "Criar Novo Insumo" · subtítulo do Figma </header>
  <form novalidate>
    <BaseAlert danger live> erro geral </BaseAlert>
    <ItemDetailsSection />      (Dados do Insumo)
    <ItemStockSection />        (Estoque & Valoração)
    <ItemPackagesSection />     (Como este insumo é comprado?)
    <footer> Cancelar · Salvar Insumo </footer>
  </form>
  <BaseConfirmDialog> Insumo cadastrado </BaseConfirmDialog>
</section>
```

- Um único `useForm` (TanStack Form) na view, passado às seções. As seções recebem o `form` e o mapa de erros da API, e cada uma desenha os seus campos.
- **Seções:** cabeçalho com `BaseIconTile` e título (`BaseSectionHeader`), como no Figma, separadas por linha.
- **Erros:** exibidos depois do blur ou do envio (Specs 10 e 11). No envio com erro, o foco vai para o primeiro campo da `ITEM_FORM_FIELD_ORDER` com erro.
- **"Salvar Insumo":**
  - mostra `loading` enquanto envia;
  - fica desabilitado enquanto o nome tiver um parecido **exato** (§9.3);
  - fica desabilitado sem categorias ativas para escolher (§9.4).
- **"Cancelar" e "Voltar":** levam para a Visão Geral, sem confirmação.

### 9.2. Mudança de unidade de medida

As outras partes do formulário dependem da unidade. Quando ela muda:

| Situação | Efeito |
|----------|--------|
| Mesma grandeza (kg → g) | Nada muda nos valores; os sufixos acompanham |
| Outra grandeza (kg → L) ou primeira escolha | `initialUnit` passa à unidade escolhida (se não era embalagem); cada `factorUnit` incompatível passa à unidade escolhida; valores digitados são mantidos |

A embalagem pode continuar como unidade do estoque inicial, porque o fator dela é revalidado. Se uma embalagem escolhida como unidade do estoque inicial for removida, a escolha volta à unidade de medida.

### 9.3. Dados do insumo — `ItemDetailsSection.vue` e `SimilarItemsNotice.vue`

| Campo | Componente | Detalhe |
|-------|------------|---------|
| Nome do insumo* | `BaseField` + `BaseInput` | Placeholder "Ex: Filé Mignon Grill" (Figma); `maxlength="120"`; `autocomplete="off"` |
| SKU / código interno | `BaseField` + `BaseInput` `monospace` | Placeholder "Ex: PRD-00124"; `maxlength="40"` |
| Descrição (opcional) | `BaseField` + `BaseTextarea` com `counter` | Placeholder do Figma; `maxlength="1000"` |
| Categoria* | `CategoryField` (§9.4) | — |
| Unidade de medida* | `BaseField` + `BaseSelect` | Opções do `UNIT_OPTIONS`; placeholder "Escolha a unidade" |

**Aviso de nome parecido** (`SimilarItemsNotice`, abaixo do campo nome):

| Situação | O que aparece |
|----------|---------------|
| Parecido exato | Erro no próprio campo: "Já existe um insumo com este nome." ou, se inativo, "Já existe um insumo inativo com este nome. Reative-o em vez de cadastrar outro." O "Salvar" fica desabilitado (plano §3) |
| Só parecidos | `BaseAlert` `neutral`: "Encontramos insumos com nome parecido:" e a lista (até 5); os inativos com "(inativo)". Não bloqueia |
| Nenhum, ou menos de 3 caracteres | Nada |

O aviso é ligado ao campo por `aria-describedby`. Cada mudança do aviso é anunciada uma vez (`aria-live="polite"` no contêiner).

### 9.4. Categoria — `CategoryField.vue`

| Situação | O que aparece |
|----------|---------------|
| Há categorias ativas | `BaseSelect` com as opções. O **admin** tem, ao lado, o `BaseButton` `ghost` "+ Nova categoria", que abre o `CategoryFormDialog` (Inventory 06). No `saved`, o campo recebe a categoria criada |
| Nenhuma, admin | Em vez do select: "Nenhuma categoria ativa." com "Usar categorias sugeridas" e "+ Nova categoria". Depois das sugeridas, o select aparece, sem valor escolhido |
| Nenhuma, estoquista | "Nenhuma categoria ativa. Peça a um administrador para cadastrar." O "Salvar" fica desabilitado |
| Carregando | Select desabilitado com `BaseSkeleton` |
| Erro da API (`CATEGORY_NOT_FOUND`, `CATEGORY_INACTIVE`) | Erro no campo e opções recarregadas |

### 9.5. Estoque e valoração — `ItemStockSection.vue`

| Campo | Componente | Detalhe |
|-------|------------|---------|
| Método de valoração* | `BaseOptionCardGroup` com 2 colunas | "Custo médio", descrição "Média do custo das entradas, ponderada pelo saldo" (padrão); "Última compra", descrição "Custo da entrada mais recente". Tom `brand` |
| Estoque inicial* | `BaseDecimalInput` (`places` 3) + `BaseSelect` da unidade | Rótulo "Estoque inicial". O select ao lado tem as unidades da grandeza e as embalagens com nome ("Lata"); sem unidade de medida escolhida, fica desabilitado |
| Prévia | Texto `text-xs text-text-muted` abaixo | "= 12.000 g no estoque" (`basePreview`) quando quantidade e unidade estão preenchidas |
| Custo inicial | `BaseSegmentedControl` + `BaseDecimalInput` | Alternador "Valor total" / "Preço por {kg \| lata}" (a unidade do estoque inicial; "Preço por unidade" sem escolha). Valor total: `places` 2, `fixed`, sufixo "R$". Preço: `places` 4, sufixo "R$". Com estoque inicial vazio ou 0: campo desabilitado, sem valor, com a ajuda "Informe o estoque inicial para registrar o custo." |
| Prévia do total | Abaixo, com "Preço por" | "Valor total: R$ 67,50" (`multiplyDecimal(preço, quantidade, 2)`, arredondamento igual ao da API) |
| Estoque mínimo*, Estoque máximo* | `BaseDecimalInput` (`places` 3) com sufixo da unidade | Rótulos "Estoque mínimo ({unidade})" e "Estoque máximo ({unidade})"; sem unidade, só "Estoque mínimo" |
| Níveis de estoque | `BaseAlert` `neutral` com `CircleAlert` | Título "Níveis de estoque" e o texto `STOCK_LEVELS_HINT` |

Trocar o alternador limpa o custo digitado, porque um valor total não é um preço unitário.

### 9.6. Embalagens — `ItemPackagesSection.vue` e `PackageRow.vue`

| Elemento | Detalhe |
|----------|---------|
| Título e subtítulo | "Como este insumo é comprado?" e "Cadastre as embalagens de compra. Cada uma é convertida automaticamente para a unidade de estoque." (Figma) |
| Faixa de contexto | "Unidade de estoque deste insumo: **Gramas (g)**" e "Já funciona sem cadastro:" com as conversões fixas da grandeza ("1 kg = 1.000 g", "1 g = 1 g"; volume: "1 L = 1.000 ml", "1 ml = 1 ml"; contagem: "1 un = 1 un") |
| Sem unidade escolhida | A seção mostra "Escolha a unidade de medida para cadastrar embalagens." e esconde a lista |
| Ajuda | `DRAINED_WEIGHT_HINT`, uma vez, abaixo da faixa (só para massa e volume) |
| Título da lista | "EMBALAGENS DE COMPRA" e o contador "N embalagens" |
| Linha (`PackageRow`) | Número; `BaseInput` do nome ("Ex: Lata"); "contém"; `BaseDecimalInput` (`places` 3, `alignEnd`); `BaseSelect` da unidade da grandeza; prévia "= 1.200 g no estoque"; `BaseIconButton` `Trash2` "Remover embalagem {nome}" |
| Adicionar | Botão tracejado "+ Adicionar embalagem" (Figma), desabilitado com 20 embalagens. A linha nova recebe o foco no nome |
| Remover | Remove a linha; o foco vai para a linha anterior ou para "Adicionar embalagem" |
| Sem embalagens | Nada além do botão: embalagem é opcional |

### 9.7. Depois de salvar

`BaseConfirmDialog`, tom `neutral`:
- título "Insumo cadastrado";
- corpo "{nome} foi cadastrado. Deseja cadastrar outro?";
- confirmar "Sim, cadastrar outro";
- cancelar "Não, voltar para a lista".

| Escolha | Efeito |
|---------|--------|
| "Sim, cadastrar outro" | `form.reset()` com os valores iniciais (nada do insumo anterior, plano §3), aviso de parecidos limpo, rolagem ao topo e foco no nome |
| "Não, voltar para a lista", `Esc` ou fechar | Vai para a Visão Geral com `history.state.inventoryNotice = "{nome} foi cadastrado."` |

As consultas `['inventory']` são invalidadas no sucesso, com `refetchType: 'none'`: a lista recarrega quando a Visão Geral montar.

### 9.8. Visão Geral — `InventoryView.vue`

- **Botão "Novo Insumo":** `BaseButton` primário com `Plus`, para admin e estoquista. Fica no `div` de ações (Inventory 05 §9.1), depois de "Categorias".
- **Estado vazio "Nenhum insumo cadastrado"** (Inventory 05 §9.4): ganha a mesma ação para admin e estoquista.
- **Aviso:** a tela lê o `inventoryNotice` do `history.state` uma vez, mostra no aviso de sucesso e o remove com `replaceState`, como o `teamNotice` (Team 05 §9.1).

---

## 10. Envio — `composables/useCreateItem.ts`

### 10.1. Fluxo

1. `toCreateItemPayload(values)` e `inventoryService.createItem(payload)`.
2. **Sucesso:** devolve o `Item`. A view guarda o nome e abre o diálogo do §9.7.
3. **Erro:** `toApiError` e `toFeedback(error)` devolvem `{ alert, fields, focus }`, como o `useAddMember` (Team 05).
4. **`403 FORBIDDEN_ROLE`:** revalida a sessão como o `lostTheRole` da Team 05. O papel novo leva a guarda ao acesso negado.

### 10.2. Campos da API → campos do formulário

| `field` / `details[].field` da API | Campo |
|------------------------------------|-------|
| `name` | `name` |
| `sku` | `sku` |
| `description` | `description` |
| `category_id` | `categoryId` |
| `unit` | `unit` |
| `valuation_method` | `valuationMethod` |
| `initial_stock.quantity` | `initialQuantity` |
| `initial_stock.unit`, `initial_stock.package_index`, `initial_stock` | `initialUnit` |
| `initial_cost`, `initial_cost.total_value`, `initial_cost.unit_price` | `initialCost` |
| `min_stock` | `minStock` |
| `max_stock` | `maxStock` |
| `packages.{i}.name` | `packages[i].name` |
| `packages.{i}.factor.quantity` | `packages[i].factorQuantity` |
| `packages.{i}.factor.unit` | `packages[i].factorUnit` |
| `packages` | `packages` (erro da lista, abaixo do título) |

- **Mensagem por código:** `ITEM_ALREADY_EXISTS`, `SKU_ALREADY_EXISTS`, `CATEGORY_NOT_FOUND`, `CATEGORY_INACTIVE`, `UNIT_NOT_ALLOWED` e `INITIAL_COST_REQUIRED` usam o `field` da API e a `message` dela.
- **Sem campo reconhecido:** a mensagem vai para o alerta geral.
- **Foco:** vai para o primeiro campo com erro na ordem da tela; numa embalagem, o campo daquela linha.

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Formulário em três seções-componente que recebem o `form` | A Inventory 08 reaproveita as seções no detalhe e na troca de unidade base |
| D2 | Unidade de medida sem valor inicial | O Figma mostra "kg" como exemplo; um padrão errado viraria base errada sem ninguém perceber, e trocar a base depois exige estorno |
| D3 | Parecido exato desabilita o "Salvar" no cliente | Plano §3: nome normalizado idêntico bloqueia; o `409` da API continua sendo a garantia |
| D4 | Falha na consulta de parecidos é silenciosa | O aviso é ajuda, não regra; a API barra o idêntico |
| D5 | Trocar "Valor total" ↔ "Preço por" limpa o custo | Os dois números não são intercambiáveis |
| D6 | "Não", `Esc` e fechar o diálogo de sucesso voltam para a lista | Só "Sim" fica no formulário (limpo); voltar ao formulário cheio convidaria a salvar de novo |
| D7 | Prévias com `multiplyDecimal`, arredondamento igual ao da API | O que a tela mostra é o que será gravado |
| D8 | "Salvar Insumo" e "Dados do Insumo" no lugar de "Produto" | O plano chama de insumo; "produto" é o item de venda (fora da fase) |

---

## 12. Ajustes em outras specs

- **UI-05, revisão 2 — `compareDecimal`:** o `shared/utils/decimal.ts` ganha `compareDecimal(a: string, b: string): -1 | 0 | 1`, exato, sem `Number`, para o formulário validar mínimo < máximo e os limites. Casos novos na UI-05: `("10", "9.999")` → 1, `("0.5", "0.50")` → 0, `("-1", "0")` → -1, entrada inválida lança `Error`.
- **Inventory 05:** o cabeçalho e o estado vazio ganham "Novo Insumo", e a view lê o `inventoryNotice` (§9.8), nos encaixes deixados lá.
- **Inventory 08:** reaproveita `ItemDetailsSection`, `ItemStockSection` (parte de mínimo e máximo, e o estoque inicial na troca de unidade), `ItemPackagesSection` e `CategoryField`; acrescenta o link "Ver insumo" no aviso de parecidos.

---

## 13. Critérios de aceite

- [ ] `/estoque/insumos/novo` abre para admin e estoquista; o cozinheiro vai ao acesso negado; "Novo Insumo" aparece na Visão Geral só para os dois.
- [ ] O formulário segue o Figma com os ajustes do §3 e envia o corpo da Inventory 02 §4.2.
- [ ] O exemplo da Inventory 02 ("Milho em conserva", Lata 1,2 kg, 10 latas, R$ 129,00) mostra "= 1.200 g" na embalagem e "= 12.000 g no estoque" antes de salvar, e grava como lá.
- [ ] Preço por kg mostra o total calculado igual ao da API (R$ 45,00 × 1,537 kg → R$ 69,17).
- [ ] Nome parecido avisa; idêntico bloqueia; o `409` da API também chega ao campo.
- [ ] Categoria: o admin cria uma nova ou as sugeridas sem sair; o estoquista sem categorias vê a orientação e não salva.
- [ ] Erros da API caem nos campos certos (inclusive de embalagem) e o foco vai ao primeiro.
- [ ] "Sim" limpa tudo; "Não" volta para a lista com o aviso.
- [ ] Story da tela (vazia, preenchida com embalagens, com erros e com o diálogo de sucesso); axe sem violações.
- [ ] Verificação no navegador (skill `verify`): cadastro completo com a API local nos papéis admin e estoquista, digitação dos decimais em pt-BR, embalagens e o diálogo de sucesso.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` verdes.

## 14. Casos de teste

### Schema e utilitários (`item-form.schema.test.ts`, `utils.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | Formulário do exemplo da Inventory 02 | Válido; `toCreateItemPayload` igual ao corpo do §4.2 de lá (com `package_index: 0` e `total_value: "129.00"`) |
| 02 | Nome com 1 caractere; SKU com `#`; descrição com 1001 | Mensagens da §7.3 |
| 03 | Sem categoria; sem unidade | "Escolha a categoria." / "Escolha a unidade de medida." |
| 04 | `initialQuantity` vazia; "0" sem custo; "10" sem custo | Erro; válido; "Informe o custo do estoque inicial." |
| 05 | Custo `"0.00"`; total acima do limite; preço com 4 casas | Erro; erro; válido |
| 06 | Mínimo "30" e máximo "5"; iguais | "O máximo precisa ser maior que o mínimo." no máximo |
| 07 | Embalagens "Lata" e "LATA"; "Lata" e "Láta" | Erro de nome repetido na segunda |
| 08 | Embalagem sem fator; fator "0"; unidade `un` num insumo `kg` | Erros na linha |
| 09 | 21 embalagens | Erro da lista |
| 10 | Payload: SKU e descrição vazios; estoque "0" com custo vazio; unidade inicial `kg` | `sku: null`, `description: null`, sem `initial_cost`, `initial_stock.unit = "kg"` |
| 11 | `normalizeName("  Muçarela  Búfala ")` | "mucarela bufala" |
| 12 | `basePreview("10", "1200", "g")`, `("1.5", "1000", "ml")` | "12.000 g", "1.500 ml" |

### Nome parecido (`useSimilarItems.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 13 | Digitar "Mu" | Nenhuma consulta |
| 14 | Digitar "Muçarela" | Uma consulta 300 ms depois da última tecla |
| 15 | Resposta com um exato e dois parecidos | `exact` e `similar` separados |
| 16 | Erro da consulta | Sem aviso, sem erro no formulário |

### Componentes (`item-form.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 17 | Parecido exato ativo; inativo | Erro no campo com a mensagem da §9.3; "Salvar" desabilitado |
| 18 | Só parecidos (um inativo) | Alerta com os nomes e "(inativo)"; "Salvar" habilitado |
| 19 | Categoria com opções, admin | Select e "+ Nova categoria"; `saved` do diálogo seleciona a nova |
| 20 | Sem categorias, admin; estoquista | Botões de sugeridas e nova; orientação e "Salvar" desabilitado |
| 21 | Escolher `kg` e depois `l` com uma embalagem em `kg` | Unidade da embalagem passa a `l`; valores mantidos; sufixos mudam |
| 22 | Select do estoque inicial com embalagens "Lata" e "Caixa" | Opções kg, g, Lata, Caixa |
| 23 | Remover a embalagem escolhida no estoque inicial | Escolha volta à unidade de medida |
| 24 | Estoque inicial "10" na Lata de 1,2 kg | Prévia "= 12.000 g no estoque" |
| 25 | Estoque "0" | Custo desabilitado e vazio, com a ajuda |
| 26 | "Preço por" com 1,537 kg e R$ 45,00 | Rótulo "Preço por kg"; "Valor total: R$ 69,17" |
| 27 | Trocar o alternador com custo digitado | Custo limpo |
| 28 | Rótulos com unidade `kg` | "Estoque mínimo (kg)" e "Estoque máximo (kg)" |
| 29 | Sem unidade escolhida | Seção de embalagens com a orientação; selects de unidade desabilitados |
| 30 | Adicionar e remover embalagem | Foco no nome novo; ao remover, foco na anterior; "Adicionar" desabilitado com 20 |
| 31 | Faixa de contexto em `g`, `ml` e `un` | Conversões fixas da §9.6; ajuda do peso drenado só em `g` e `ml` |

### Envio (`useCreateItem.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 32 | Sucesso | `POST` com o payload; invalidação de `['inventory']` com `refetchType: 'none'`; devolve o item |
| 33 | `409 ITEM_ALREADY_EXISTS` | `fields.name` com a mensagem; `focus = 'name'` |
| 34 | `422 UNIT_NOT_ALLOWED` com `field = "packages.1.factor.unit"` | Erro em `packages[1].factorUnit`; foco nele |
| 35 | `422 VALIDATION_ERROR` com `details` em `max_stock` e `initial_stock.package_index` | Erros em `maxStock` e `initialUnit`; foco em `initialUnit` (vem antes na tela) |
| 36 | `422 CATEGORY_INACTIVE` | Erro em `categoryId`; opções invalidadas |
| 37 | Rede | `alert` com a mensagem; sem campos |
| 38 | `403 FORBIDDEN_ROLE` | Sessão revalidada; nada no formulário |

### Tela (`AddItemView.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 39 | Montada | Textos do cabeçalho e das seções da §3; "Custo médio" escolhido |
| 40 | Envio vazio | Erros nos obrigatórios; foco no nome |
| 41 | Envio válido | Diálogo "Insumo cadastrado" com o nome |
| 42 | "Sim, cadastrar outro" | Formulário com os valores iniciais, sem embalagens, foco no nome |
| 43 | "Não, voltar para a lista" e `Esc` | Navega para a Visão Geral com o `inventoryNotice` |
| 44 | Visão Geral com o `inventoryNotice` | Aviso exibido uma vez e removido do histórico |
| 45 | Visão Geral: admin, estoquista e cozinheiro | "Novo Insumo" só para os dois primeiros, também no estado vazio |
