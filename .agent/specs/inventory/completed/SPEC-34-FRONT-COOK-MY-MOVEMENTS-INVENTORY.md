# Inventory 34 — Cozinheiro sem Estoque e "Minhas movimentações"

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-03) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 33 (backend: leituras do cozinheiro e `GET /inventory/my-movements`), Inventory 32 (ponte `useLabelReading`), Transactions 20 (diálogos da perda declarada) |
| Bloqueia     | — |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 106, 122 e 126; Figma B11 (`1508:2668`), B10 (`1508:2608`), D10 (`1513:4168`), N01 (`1650:7085`) e N02 (`1650:7429`), em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md) §3 (N) e §4 |

> **Revisão 1 (2026-12-03) — escrita em conjunto:** o usuário pediu para escrever todas as specs pendentes de uma vez. As escolhas que seriam perguntas ficaram com a recomendação (D2, D3, D5 e D6), a confirmar na revisão do conjunto.

> **Revisão 2 (2026-12-03):** a Operational 10 reaproveita `MyMovementsTable`, `MyMovementBadge` e o menu da linha na Movimentações do aparelho; a tabela ganha as props `showActor` (coluna "Quem") e `dayGroups` (padrão `true`).

> **Revisão 3 (2026-12-03) — implementação:** (1) **guard do `auth`** (código fora dos arquivos afetados, aprovado pelo usuário): o guard juntava os `roles` de todas as rotas do caminho, então pôr admin e estoquista na mãe `estoque` abriria "Categorias" (só admin) ao estoquista; agora cada rota do caminho com `roles` precisa aceitar o papel (`features/auth/route.ts` e o teste); (2) o cabeçalho não tem sobretítulo: só o título e o subtítulo; (3) as quantidades usam o rótulo da unidade (`lossQuantityText`: "2 L"), como a aba de perdas; (4) `toKitchenLossDraft` usa a causa `other` quando a linha vem sem causa, e o id da perda (`loss_id`, ou o id da linha); (5) "Devolver" e "Ler etiqueta" só aparecem com o host da leitura montado (`isLabelReadingAvailable()`), como o resto da ponte; (6) §6.1: os testes do cozinheiro em `InventoryView.test.ts` e `ItemDetailView.test.ts` já montam a view direto (fora do guard) e ficam, como defesa em profundidade do modo só leitura que segue na view; (7) arquivos de apoio: `fixtures.ts` (`myMovement()`), `views/MyMovementsView.stories.ts` e o teste de `src/router.test.ts` por papel.

> **Revisão 4 (2026-12-04) — Operational 10:** `MyMovementsTable` ganhou as props `showActor` (coluna "Quem"), `dayGroups`, `pinChecksAuthor`, `emptyTitle` e `emptyText`, e o contêiner da tabela ganhou `relative` (o "Ações" só para leitor de tela estourava a página em 390 px); `MyMovementActionsMenu` ganhou `pinChecksAuthor`.

> **Revisão 5 (2026-12-04) — rótulo do menu (pergunta do `shared` fechada pelo usuário):** "Minhas movimentações" não cabia na barra lateral de 256 px (161 px de texto ativo para 143 px livres, medido com a Inter) e saía "Minhas movimen…". O `meta.nav` ganhou `label` opcional: o menu do cozinheiro mostra "Movimentações", e o título da página e a trilha seguem "Minhas movimentações". Diverge do texto do N01, com o aceite do usuário. O cozinheiro não tem o outro item "Movimentações", então não há ambiguidade.

---

> **Revisão 6 (2026-12-07):** o cozinheiro volta a ver o Estoque, só com nome, unidade e categoria (Inventory 41; decisão 159 revê a 122).

## 1. Objetivo

O cozinheiro deixa de ver quantidade em estoque no app (122): o Estoque sai do menu dele e, pela URL, mostra "Acesso negado". No lugar de Movimentações, ele ganha **"Minhas movimentações"** (126): só o que ele mesmo registrou nos últimos 7 dias (leituras, devoluções, sobras, produções concluídas, perdas declaradas e descartes), com a quantidade da própria ação, sem saldo nem custo. Dali ele lê etiquetas, declara perda, devolve uma leitura e corrige ou cancela a própria perda.

## 2. Escopo

**Dentro do escopo**

- Rotas do Estoque (`estoque` e filhas) só para admin e estoquista.
- Rota e tela `/minhas-movimentacoes` (cozinheiro), com o item "Minhas movimentações" no menu.
- Ações da tela: "Ler etiqueta" e "Declarar perda" no cabeçalho; menu da linha por tipo (D10).

**Fora do escopo**

- Fichas sem nível de estoque para o cozinheiro: **Tech-spec 19**. Lotes e Validade só com porções: **Production 21**.
- O aparelho (Movimentações das últimas 12 h de todos os cozinheiros, B09): **Operational 10**.
- "devolvida por João Ferreira às 13:58" na linha da leitura (B11): a API não manda a devolução ligada à leitura; a devolução aparece como linha própria (D4).
- Compras continua no menu do cozinheiro, como hoje (N, §3 dos links).

## 3. Inventário do Figma

| Frame | O que mostra | Onde entra |
|-------|--------------|------------|
| N01 | Menu do cozinheiro: Painel, Fichas Técnicas, Produções, **Minhas movimentações**, Compras. "Pela URL, Estoque e Movimentações levam a 'Acesso negado'" | `inventory/route.ts`, `movements/route.ts` |
| B11 | Título "Minhas movimentações", subtítulo "O que você registrou nos últimos 7 dias."; botões "Declarar perda" (secondary, `TriangleAlert`) e "Ler etiqueta" (primary, `ScanLine`); grupos por dia ("Hoje, 03/12", "Ontem, 02/12"); colunas Hora, O que fiz, Item, Quantidade e ações; selos "Leitura", "Produção concluída", "Perda declarada", "Sobra"; Item com "{insumo} · {porção}" e, abaixo, o código da OP ou a causa da perda | `MyMovementsView`, `MyMovementsTable` |
| B10 | Carregando (quatro linhas de esqueleto); erro "Não foi possível carregar as movimentações." com "Tentar de novo"; vazio "Você não registrou nada nos últimos 7 dias." / "As suas leituras, devoluções e produções aparecem aqui." | `MyMovementsTable` |
| D10 | Menu da leitura (B11): "Ver lote" e "Devolver"; da perda declarada (B09): "Corrigir perda" e "Cancelar a declaração"; das outras: "Ver lote" | `MyMovementActionsMenu` |

**Sobra de design:** o item do menu "Movimentações" no B11 (vale "Minhas movimentações" do N01); o estado "Permissão negada · admin ou estoquista abre Minhas movimentações" do B10 (D3); "devolvida por…" na linha (D4); os cadeados do D10 (são do aparelho).

## 4. Estrutura de arquivos

```
frontend/src/features/movements/
  views/MyMovementsView.vue (+ test, stories)
  components/MyMovementsTable.vue
  components/MyMovementActionsMenu.vue
  components/MyMovementBadge.vue
  composables/useMyMovements.ts
  schemas/my-movement.schema.ts (+ test)
```

A tela fica na feature `movements`, junto da Movimentações, porque usa os diálogos da perda (`DeclaredLossDialog`, `CancelLossDialog`) da mesma feature, sem ponte.

## 5. Rota e navegação

| Rota | Nome | Papéis | Menu |
|------|------|--------|------|
| `/minhas-movimentacoes` | `minhas-movimentacoes` | `cook` | "Minhas movimentações", `ArrowLeftRight`, `order: 30` (o mesmo lugar de Movimentações) |
| `/estoque` e filhas | (hoje) | `admin`, `stockist` na rota-mãe | Some do menu do cozinheiro |
| `/movimentacoes` | (hoje) | `admin`, `stockist` (já é assim) | — |

`meta: { title: 'Minhas movimentações', nav: {...}, roles: ['cook'] }`. As rotas filhas do Estoque que hoje dizem "todos os papéis" perdem o comentário; as que já têm `roles` mais estreitos ficam como estão.

## 6. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/inventory/route.ts` | alterar | `roles: ['admin', 'stockist']` na rota-mãe `estoque`; comentários |
| `features/inventory/route.test.ts`, `features/movements/route.test.ts` e `src/router.test.ts` | alterar | Casos 1 a 3 |
| `features/movements/route.ts` | alterar | Rota nova (§5); `MY_MOVEMENTS_ROUTE_NAME` |
| `features/movements/constants.ts` | alterar | `movementsKeys.mine(page)`, `MY_MOVEMENTS_PAGE_SIZE = 50`, `MY_MOVEMENT_KINDS` (§11.3), `LOTS_ROUTE_NAME` (`producao-lotes`, se ainda não houver) |
| `features/movements/service.ts` | alterar | `listMyMovements(page)` |
| `features/movements/types.ts` | alterar | `MyMovement`, `MyMovementKind` |
| `features/movements/utils.ts` | alterar | `dayHeading(iso, now)`, `myMovementItemText`, `toKitchenLossDraft` |
| `features/movements/components/CancelLossDialog.vue` | alterar | Prop `loss` passa a `CancellableLoss` (§11.5) |
| `features/movements/schemas/my-movement.schema.ts` e `.test.ts`, `composables/useMyMovements.ts`, `components/MyMovements*.vue`, `components/MyMovementBadge.vue`, `views/MyMovementsView.*` | criar | §8 a §11 |
| `features/movements/README.md` | alterar | Tela nova |
| `features/inventory/README.md` | alterar | "Todos os papéis" vira admin e estoquista |

### 6.1. Testes existentes que quebram

| Arquivo | O que fazer |
|---------|-------------|
| `features/inventory/views/InventoryView.test.ts`, `ItemDetailView.test.ts` | Casos do cozinheiro (leitura sem custo): passam a montar a view direto (não pela rota) ou saem. Os que testam "cozinheiro só lê" no detalhe saem: o cozinheiro não chega mais à tela |
| `src/router.test.ts` e testes de navegação do `MainLayout` que listam o menu do cozinheiro | Menu novo: sem Estoque, com "Minhas movimentações" |
| `features/movements/components/DeclaredLossesTab.test.ts` (usa o `CancelLossDialog`) | Nada: o tipo novo aceita o `DeclaredLoss` |

`grep` em `src/` por `'estoque-insumo'`: `features/sales` e `features/recipes` apontam para o detalhe. Vendas é só do admin. A ficha técnica tira o link para o cozinheiro na Tech-spec 19; até lá, o link leva ao "Acesso negado".

## 7. Contrato consumido

| Rota | Uso | Erros |
|------|-----|-------|
| `GET /inventory/my-movements?page=&page_size=` (todos os papéis; a tela só para o cozinheiro) | Linhas da tela, mais novas primeiro | Erro → estado de erro |
| `PATCH /inventory/declared-losses/{id}` e `DELETE ...` | Corrigir e cancelar (Transactions 20) | Os da Transactions 20 |
| Leitura da etiqueta | Pela ponte da Inventory 32 | — |

## 8. Schemas

`schemas/my-movement.schema.ts` (Inventory 33 §5):

```ts
export const myMovementKindSchema = z.enum(['label_use', 'label_return', 'label_leftover', 'production', 'declared_loss', 'discard'])

export const myMovementSchema = z.object({
  id: z.uuid(),
  kind: myMovementKindSchema,
  occurred_at: z.iso.datetime({ offset: true }),
  actor_name: z.string().min(1),
  item: z.object({ id: z.uuid(), name: z.string().min(1), unit: unitSchema }),
  quantity: decimalTextSchema, // display unit, positive
  lot_code: z.string().nullable(),
  label: z.string().nullable(), // "Porção 3 de 10"
  reference_code: z.string().nullable(),
  use_id: z.uuid().nullable(),
  loss_id: z.uuid().nullable(),
  cause: lossCauseSchema.nullable(),
  can_edit: z.boolean().nullable(),
})
```

`unitSchema`, `decimalTextSchema` e `lossCauseSchema` já existem na feature.

## 9. Dados

- `service.listMyMovements(page)`: `GET /inventory/my-movements` com `page` e `page_size = MY_MOVEMENTS_PAGE_SIZE`, envelope paginado da feature.
- `useMyMovements(page)`: `useQuery` com `movementsKeys.mine(page)`, `placeholderData: keepPreviousData`. Depois de ler, devolver, declarar, corrigir ou cancelar: `invalidateQueries({ queryKey: movementsKeys.all })`.
- A página vem da URL (`?pagina=`), como a Movimentações.

## 10. Ações e erros

| Ação | Como |
|------|------|
| "Ler etiqueta" | `requestLabelReading()`; com `changed`, recarrega |
| "Declarar perda" | Abre o `DeclaredLossDialog` com `{ mode: 'declare' }`; com `saved`, aviso "Perda declarada: {q} de {insumo}." (`savedLossText`, Transactions 20) |
| "Devolver" (leitura) | `requestLabelReading({ lotCode, portionLabel })` (Inventory 32 §12.1); com `changed`, recarrega |
| "Ver lote" | `producao-lotes` com `?busca={lot_code}` (o cozinheiro vê Lotes e Validade só com porções, Production 21) |
| "Corrigir perda" | `DeclaredLossDialog` com `{ mode: 'edit', loss: toKitchenLossDraft(row) }`; aviso "Perda corrigida: {q} de {insumo}." |
| "Cancelar a declaração" | `CancelLossDialog` com a linha; aviso "Perda cancelada." |
| Erro ao carregar | `BaseAlert` danger "Não foi possível carregar as movimentações." com "Tentar de novo" |
| Ponte da leitura indisponível | O botão "Ler etiqueta" e o item "Devolver" não aparecem (`isLabelReadingAvailable()`) |

Os avisos de sucesso usam o `BaseAlert` da página (não há toast), como a Movimentações.

## 11. Componentes

### 11.1. `MyMovementsView.vue`

Cabeçalho do B11; aviso da página; `MyMovementsTable`; `BasePagination` quando `meta.total_pages > 1`; os dois diálogos da perda.

### 11.2. `MyMovementsTable.vue`

- Agrupa as linhas da página por dia local de `occurred_at`. Título do grupo (`dayHeading`): "Hoje, DD/MM", "Ontem, DD/MM" ou "DD/MM".
- Cada grupo é uma tabela com Hora (`HH:MM`), O que fiz (`MyMovementBadge`), Item (§11.3), Quantidade (`formatQuantity`, à direita) e o menu.
- Estados do B10: esqueleto de quatro linhas, erro e vazio ("Você não registrou nada nos últimos 7 dias." / "As suas leituras, devoluções e produções aparecem aqui.", ícone `ArrowLeftRight`, borda tracejada como o `BaseEmptyState`).

### 11.3. Selo e item (`MyMovementBadge`, `myMovementItemText`)

| `kind` | Selo | Ícone | Tom | Linha de baixo do item |
|--------|------|-------|-----|------------------------|
| `label_use` | Leitura | `ScanLine` | `brand` | `lot_code` |
| `label_return` | Devolução | `Undo2` | `info` | `lot_code` |
| `label_leftover` | Sobra | `Tag` | `amber` | `lot_code` |
| `production` | Produção concluída | `CircleCheck` | `success` | `reference_code` |
| `declared_loss` | Perda declarada | `TriangleAlert` | `neutral` | `LOSS_CAUSE_LABELS[cause]` |
| `discard` | Descarte | `Trash2` | `danger` | `lot_code` |

Linha de cima: "{item.name} · {label}" quando há `label`, senão `item.name`. "Devolução" e "Descarte" não aparecem no B11: tons escolhidos pelos do J03 da Movimentações (D5).

### 11.4. `MyMovementActionsMenu.vue`

`BaseDropdownMenu` com o `BaseIconButton` "Ações para {item}":

| `kind` | Itens |
|--------|-------|
| `label_use` | "Ver lote" (`Eye`); "Devolver" (`Undo2`), só com `isLabelReadingAvailable()` e `lot_code` e `label` |
| `label_return`, `label_leftover`, `discard`, `production` | "Ver lote", só com `lot_code` (na produção, `reference_code`, que é o código do lote) |
| `declared_loss` com `can_edit` | "Corrigir perda" (`Pencil`); "Cancelar a declaração" (`Trash2`, tom danger) |
| `declared_loss` sem `can_edit` | Sem menu |

"Devolver" sempre aparece na leitura: se a devolução não for mais possível (12 h, contagem), o próprio diálogo mostra a recusa (Inventory 32 §9). A linha não sabe disso antes de abrir (D6).

### 11.5. `CancelLossDialog.vue`

`type CancellableLoss = Pick<DeclaredLoss, 'id' | 'quantity' | 'unit' | 'occurred_at'> & { item: { name: string } }`. A linha da cozinha vira `{ id: loss_id, item, quantity, unit: item.unit, occurred_at }`. O `emit('cancelled')` passa o mesmo objeto.

### 11.6. `toKitchenLossDraft(row): DeclaredLossDraft`

`{ id: loss_id, item: { id, name, unit }, quantity, unit: item.unit, cause, occurredAt: occurred_at, actorName: actor_name, createdAt: occurred_at, countCode: null }`. A API da cozinha não manda `created_at`: a descrição do diálogo diz a data da perda (D2). `countCode` é nulo: com `can_edit`, a contagem ainda não validou a perda (106).

## 12. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A tela fica na feature `movements` | Usa os diálogos da perda da mesma feature; a regra de frontend §3 proíbe importar outra feature |
| D2 | Na correção, "Declarada por {nome} em {data da perda}" | A linha da cozinha não traz `created_at`; mudar a API por uma data na descrição não compensa |
| D3 | Admin e estoquista em `/minhas-movimentacoes` veem o "Acesso negado" padrão, não o estado do B10 | O guarda de rotas (`meta.roles`) já faz isso; o estado do B10 exigiria a rota sem papéis e o item de menu filtrado à mão |
| D4 | A devolução aparece como linha própria, sem "devolvida por…" na leitura | É o que a API manda (Inventory 33 §5) |
| D5 | Selos de "Devolução" e "Descarte" com os tons do J03 | Não aparecem no B11 |
| D6 | "Devolver" sempre no menu da leitura | `KitchenMovementOut` não diz se ainda dá para devolver; o diálogo da leitura recusa com o texto certo |
| D7 | 50 linhas por página | Sete dias de uma pessoa cabem em uma ou duas páginas; o dia não se parte em muitas |

## 13. Ajustes em outras specs

- Inventory 05 e 08 (concluídas): nota de revisão; o cozinheiro deixa de abrir o Estoque (122).
- Inventory 32: a ponte aceita `{ lotCode, portionLabel }` (já registrado nela).
- NAV-01 (concluída): nota sobre o item novo do menu do cozinheiro.

## 14. Critérios de aceite

- [ ] O cozinheiro não vê Estoque no menu, e `/estoque` e `/estoque/insumos/{id}` mostram "Acesso negado".
- [ ] O cozinheiro vê "Minhas movimentações" no menu, e a tela mostra os grupos por dia com os selos e o menu da §11.
- [ ] "Ler etiqueta", "Devolver", "Declarar perda", "Corrigir perda" e "Cancelar a declaração" abrem os diálogos certos e recarregam a lista.
- [ ] Admin e estoquista não veem o item novo e recebem "Acesso negado" na URL.
- [ ] Os casos da §15 passam; `npm run test`, `vue-tsc`, `lint` e `check_harness.py` limpos.
- [ ] No navegador, com o cozinheiro (skill `verify`, no fim da série).

## 15. Casos de teste

**Rotas (`features/inventory/route.test.ts`, `features/movements/route.test.ts`, `src/router.test.ts`)**
1. Cozinheiro em `/estoque` e em `/estoque/insumos/{id}` → `ForbiddenView`; estoquista e admin abrem.
2. Menu do cozinheiro: Painel, Fichas Técnicas, Produções, Minhas movimentações, Compras; sem Estoque nem Movimentações.
3. Admin e estoquista em `/minhas-movimentacoes` → `ForbiddenView`; o menu deles não tem o item.

**`schemas/my-movement.schema.test.ts`**
4. Aceita cada `kind` com os campos nulos certos; recusa `kind` desconhecido.
5. Recusa `quantity` como número JSON.

**`utils.test.ts`**
6. `dayHeading`: hoje, ontem e outro dia (datas locais).
7. `myMovementItemText` com e sem `label`; linha de baixo por `kind`.
8. `toKitchenLossDraft` copia `occurred_at` para `createdAt` e deixa `countCode` nulo.

**`views/MyMovementsView.test.ts`**
9. Título, subtítulo e os dois botões; grupos "Hoje, 03/12" e "Ontem, 02/12" na ordem da API.
10. Selos e textos das seis espécies.
11. Menu: leitura com "Ver lote" e "Devolver"; perda editável com "Corrigir perda" e "Cancelar a declaração"; perda não editável sem menu.
12. "Devolver" chama `requestLabelReading` com `{ lotCode: 'OP-2026-084', portionLabel: 'Porção 3 de 10' }`; com `changed`, refaz a consulta.
13. "Ler etiqueta" sem host: o botão não aparece.
14. "Declarar perda" abre o diálogo; `saved` mostra o aviso e recarrega.
15. "Corrigir perda" abre o diálogo em modo edição com o rascunho; "Cancelar a declaração" abre o `CancelLossDialog`; o cancelamento mostra "Perda cancelada.".
16. Carregando, erro com "Tentar de novo" (refaz a consulta) e vazio.
17. Paginação: `?pagina=2` pede a página 2; uma página só, sem paginação.
18. "Ver lote" leva a `producao-lotes` com `busca`.

**`components/DeclaredLossesTab.test.ts`**
19. O cancelamento da aba continua funcionando com o tipo novo (caso que já existe, sem mudança).

Isolamento: a rota devolve só as ações do próprio usuário na empresa dele (Inventory 33 cobre).

> **Revisão 1 (2026-12-07), Transactions 21 (decisão 159):** "Minhas movimentações" saiu da web: a rota `/minhas-movimentacoes` foi retirada e o menu do cozinheiro não tem mais Movimentações. A tela do aparelho compartilhado (`MyMovementsTable` com o "Quem") continua.
