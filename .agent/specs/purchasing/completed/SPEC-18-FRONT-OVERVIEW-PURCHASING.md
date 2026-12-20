# Purchasing 18 — Visão Geral de Compras: cartões, filtros, atalhos e menu ⋯ por linha (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 05 de frontend](./SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) (a lista `/compras`, **estendida**, não duplicada); [Purchasing 09](./SPEC-09-FRONT-PURCHASE-CLOSING-PURCHASING.md) (`CancelPurchaseDialog`, `usePurchaseActions`); [Purchasing 14](./SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) (rotas de Fornecedores e das listas, `source_list`); [Purchasing 15](./SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md) (a rota "Listas de compra" existe); backend [Purchasing 12](./SPEC-12-OVERVIEW-PURCHASING.md) (filtros e `GET /purchases/summary`) e [Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) (`source_list` na linha) |
| Bloqueia     | Purchasing 19 (o item "Análise de preços" do menu ⋯ abre a vista da 19) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 12, 16 e 20; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) V-01 a V-03; decisão 6 do design da Onda 3 ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)); Purchasing 05 **Revisão 1** (o menu ⋯ substitui o "Sem menu ⋮ na linha"). Frame **Visão Geral 01 · Compras** (`2149:2261`). **Sem frame:** o menu ⋯ das situações que não são Feita, os estados dos cartões, o período inválido e o celular |


> **Aprovada pelo usuário em 2026-12-19** ("Aprovo cada uma"), junto com os desenhos mínimos marcados "proposta, a aprovar" que ela traz: valem como especificados. O que o usuário pedir diferente na verificação visual entra como Revisão.

> **Revisão 1 (2026-12-19):** (pedido do usuário) cartões com o ícone colorido (valor verde, aguardando recebimento âmbar, os outros cinza) e os rótulos são "Valor de compras no mês" e "Compras concluídas" (só o rótulo: o número segue `placed_count`); o filtro de período segue o de Movimentações: seletor Todo o período / Hoje / Últimos 7 dias / Este mês / Personalizado, com o calendário só em "Personalizado" (`?periodo=`, e `de`/`ate` juntos no personalizado). Substitui o seletor de datas solto do §7.2.

> **Gate:** não verificada contra a pilha real até a Purchasing 12 (backend) estar implementada (e a 11 para a origem na linha). Até lá, `axios-mock-adapter` e API simulada no navegador.

> **Q-F3 respondida pelo usuário (2026-12-19): cartões sem legenda e sem atalhos** (opção B, como o frame). Os desenhos mínimos do §9.6 são **proposta, a aprovar pelo usuário**.

---

## 1. Objetivo

Completar a **Visão Geral** de Compras (decisão 20) sobre a lista `/compras` que já existe: quatro **cartões** do mês (valor comprado, compras do mês, aguardando recebimento, rascunhos abertos), os filtros de **período** e **fornecedor**, os botões **"Listas de compra"** e **"Fornecedores"** no cabeçalho (V-03), a **origem** da compra na linha ("CP-0047 · da lista {nome}") e um **menu ⋯ por linha** com as ações de cada situação.

## 2. Escopo

**Dentro do escopo**
- Cabeçalho: "Listas de compra", "Fornecedores" e "Nova compra".
- Cartões (`GET /purchases/summary`), só rótulo e valor (Q-F3 B), com carregando e erro sem travar a lista.
- Filtros de período (`BaseDateRangePicker`) e fornecedor (`BaseSelect`) na aba Compras, na URL, combinados com situação, busca e página.
- Linha: origem da lista abaixo do nome; coluna de ações com o menu ⋯ (`PurchaseRowMenu`) nas duas abas.
- Ações do menu: abrir, receber entrega, análise de preços (navegam), **descartar rascunho** e **cancelar compra** (na própria lista, com os diálogos e as regras já existentes).

**Fora do escopo**
- Outro mês nos cartões, gráficos, séries: fora (Purchasing 12 §2).
- Filtro de período e fornecedor na aba Rascunhos: fora (D4).
- Concluir compra, corrigir valor e cancelar recebimento pelo menu da linha: ficam na compra (Purchasing 09); a linha não tem os dados para isso.
- Busca de fornecedor dentro do filtro (empresa com mais de 100 fornecedores): fora, registrado em D5.

---

## 3. Inventário do Figma

Frame **Visão Geral 01 · Compras** (`2149:2261`), lido pelo Figma MCP (`get_metadata`) em 2026-12-19; sem imagem (proxy). **Comparação visual: não verificada contra o frame.** O usuário reordenou os cartões e pôs as abas acima deles; "o frame vale como está" (decisão 6).

| Bloco | Frame | Esta spec |
|-------|-------|-----------|
| Breadcrumb | "Início › Compras" | Igual |
| Cabeçalho | `h1` "Compras"; subtítulo "Monte compras, acompanhe as entregas de cada fornecedor e receba no estoque."; botões "Listas de compra" (secundário, ícone de lista), "Fornecedores" (secundário, `Building`), "Nova compra" (primário, `Plus`) | Igual |
| Abas | `BaseSegmentedControl` "Compras · Rascunhos", **acima** dos cartões | Igual (a ordem muda: abas, cartões, cartão da lista) |
| Cartões | `BaseStatCard` × 4, nesta ordem: "Valor comprado no mês" R$ 18.450,80 (ícone de dinheiro), "Compras do mês" 14 (carrinho), "Aguardando recebimento" 3 (caminhão), "Rascunhos abertos" 2 (arquivo) | Igual: só rótulo, valor e ícone, sem legenda nem atalho (Q-F3 B) |
| Filtros | Busca "Buscar por nome ou código (CP-0042)"; "Todas as situações"; período "01/12/2026 – 19/12/2026" (calendário); "Todos os fornecedores" | Igual; o período começa **vazio** ("Todo o período", D3) |
| Colunas | COMPRA · FORNECEDORES · INSUMOS · TOTAL ESTIMADO · DATA · SITUAÇÃO · (ações) | Igual |
| Célula Compra | Nome; "CP-0047 · da lista Hortifrúti da semana" ou "CP-0046" | Igual (`source_list`) |
| Célula Data | "19/12/2026" | O texto da Purchasing 05 ("Feita em 19/12/2026", "Concluída em …"): sobra do frame (D6) |
| Ações | `BaseIconButton` "Ações da compra" (`EllipsisVertical`) em toda linha | Igual |
| Menu aberto (compra Feita) | "Abrir compra" (`Eye`), "Receber entrega" (`Truck`), divisória, "Cancelar compra" (`X`) | Igual; as outras situações no §9.4 |
| Rodapé | "Exibindo 1 a 6 de 14 compras" + paginação | Igual (`BaseTableFooter`) |

### 3.1. Campo do frame × campo da API

| Texto do frame | Campo | Situação |
|----------------|-------|----------|
| Valor comprado no mês | `PurchasesSummaryOut.purchased_total` | Existe (Purchasing 12) |
| Compras do mês | `placed_count` | Existe |
| Aguardando recebimento | `awaiting_receipt_count` | Existe |
| Rascunhos abertos | `draft_count` | Existe |
| "dezembro de 2026", "entregas recebidas em dezembro" (textos aprovados) | `month` | Existe, mas **não aparece** (Q-F3 B): a tela não usa `month` |
| "da lista {nome}" | `PurchaseListOut.source_list.name` | Existe (Purchasing 11) |
| Período e fornecedor | `date_from`, `date_to`, `supplier_id` em `GET /purchases` | Existe (Purchasing 12) |
| Opções do filtro de fornecedor | `GET /inventory/suppliers` (Inventory 52, `SupplierListOut`: `id`, `name`, `is_active`) | Existe, paginado até 100 por página |
| Menu ⋯ por situação | `status`, `receiving` da linha | Existe; "Cancelar compra" desabilitado com `receiving` (D7) |

**Q-F3 — legenda e atalho dos cartões. Respondida pelo usuário em 2026-12-19: cartões sem legenda e sem atalhos (B).** Registro da pergunta: A lista de textos aprovados do `LINKS.md` traz "dezembro de 2026", "entregas recebidas em dezembro", "Ver compras feitas" e "Ver rascunhos", e a decisão 6 diz que "Aguardando recebimento" e "Rascunhos abertos" têm **atalho**. O frame, como o usuário o deixou ("vale como está"), mostra **só o rótulo e o valor** de cada cartão (sem legenda nem atalho).
- **A (recomendada) — Legenda e atalho pelos textos aprovados**, no slot `caption` do `BaseStatCard`: "Valor comprado no mês" com "entregas recebidas em dezembro"; "Compras do mês" com "dezembro de 2026"; "Aguardando recebimento" com o link "Ver compras feitas" (aba Compras, situação Feitas); "Rascunhos abertos" com o link "Ver rascunhos" (aba Rascunhos). Ganha: diz de que mês são os números e cumpre o atalho da decisão 6. Custa: os cartões ficam um pouco mais altos que no frame.
- B — Como o frame: só rótulo e valor; sem atalho. Ganha: fiel ao frame. Custa: "do mês" sem dizer o mês; o atalho da decisão 6 some.
- C — Sem legenda; o cartão inteiro vira link nos dois de atalho. Ganha: visual do frame com atalho. Custa: um cartão-link não tem o padrão no sistema (`BaseStatCard` não é link) e esconde a ação.

**Sobras e diferenças do desenho** (a spec vence):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Período preenchido "01/12/2026 – 19/12/2026" | Exemplo de filtro aplicado | Começa vazio, placeholder "Todo o período" (D3) |
| Data só com o dia | "19/12/2026" | "Feita em 19/12/2026" (Purchasing 05 `purchaseDateText`) |
| Topbar desenhado no frame | Casca | `AppHeader` existente |

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── constants.ts                               # ALTERAR — cartões, menu, chaves (§8.1)
├── types.ts                                   # ALTERAR — PurchaseFilters com período e fornecedor; PurchasesSummary (§7.3)
├── utils.ts                                   # ALTERAR — sourceListText, rowActions (§8.3)
├── utils.test.ts                              # ALTERAR — casos 1 a 4
├── service.ts                                 # ALTERAR — getPurchasesSummary, listSupplierOptions; listPurchases com os filtros (§8.2)
├── service.test.ts                            # ALTERAR — casos 5 a 7
├── schemas/
│   ├── purchase.schema.ts                     # ALTERAR — purchasesSummarySchema (§7.1)
│   ├── purchase-filters.schema.ts             # ALTERAR — de, ate, fornecedor (§7.2)
│   └── purchase-filters.schema.test.ts        # ALTERAR — casos 8 a 11
├── composables/
│   ├── usePurchaseFilters.ts                  # ALTERAR — setPeriod, setSupplier; clear zera os dois
│   ├── usePurchasesSummary.ts                 # CRIAR — cartões
│   ├── useSupplierOptions.ts                  # CRIAR — opções do filtro de fornecedor
│   └── usePurchaseRowActions.ts               # CRIAR — descartar e cancelar pela linha (§8.4)
├── components/
│   ├── PurchaseFilters.vue                    # ALTERAR — período e fornecedor na aba Compras (§9.2)
│   ├── PurchasesSummaryCards.vue              # CRIAR — os quatro cartões (§9.3)
│   ├── PurchasesSummaryCards.test.ts          # CRIAR — casos 12 a 15
│   ├── PurchaseRowMenu.vue                    # CRIAR — o menu ⋯ (§9.4)
│   ├── PurchaseRowMenu.test.ts                # CRIAR — casos 16 a 20
│   ├── PurchasesTable.vue                     # ALTERAR — origem na linha e coluna de ações (§9.5)
│   └── PurchasesTable.test.ts                 # ALTERAR — casos 21 e 22
└── views/
    ├── PurchasesView.vue                      # ALTERAR — botões, abas acima dos cartões, diálogos (§9.1)
    └── PurchasesView.test.ts                  # ALTERAR — casos 23 a 30
```

README da feature ganha as linhas novas. `CancelPurchaseDialog.vue` (Purchasing 09) é reaproveitado sem mudança.

Conferido no código (2026-12-19): `PurchasesView`, `PurchaseFilters`, `PurchasesTable`, `usePurchaseFilters`, `purchase-filters.schema.ts` e `PURCHASE_STATUS_BADGES` como na Purchasing 05 (`constants.ts`); `BaseStatCard` tem `label`, `value`, `icon`, `loading`, `caption` e o slot `caption` (`shared/components/BaseStatCard/BaseStatCard.vue:15-33`), sem link próprio; `BaseDateRangePicker` recebe `{ start, end }` em `YYYY-MM-DD`, `max`, `label`, `placeholder` (`BaseDateRangePicker.vue:39-48`); o menu por linha da Contagem (`stock-count/components/RoutineRowMenu.vue`) é o precedente de `BaseDropdownMenu` + `BaseIconButton` `EllipsisVertical`; `purchaseService.cancelPurchase(id, reason)` e `discardPurchase(id)` não pedem token (`service.ts:123,139`); `usePurchaseActions(purchaseId, announce)` faz o cancelamento com os erros da Purchasing 09; `receiving` da linha é "Feita com algum insumo recebido" (`purchase_reads.py:428`), o mesmo que bloqueia o cancelamento (`PURCHASE_HAS_RECEIPTS`); a API limita `page_size` a 100 (`core/schemas.py:34`).

---

## 5. Rota e navegação

Sem rota nova: `/compras` (`compras-lista`) ganha os parâmetros `de`, `ate` (`YYYY-MM-DD`) e `fornecedor` (UUID), só na aba Compras.

- "Listas de compra" → `PURCHASE_LISTS_ROUTE_NAME`; "Fornecedores" → `SUPPLIERS_ROUTE_NAME` (Purchasing 14).
- Menu ⋯: "Abrir compra" e "Receber entrega" → `PURCHASE_ROUTE_NAME`; "Análise de preços" → `PURCHASE_ROUTE_NAME` com `query: { vista: 'analise' }` (a vista é da Purchasing 19; antes dela, abre a compra Concluída normalmente).
- Sem atalhos nos cartões (Q-F3 B): o filtro "Feitas" e a aba Rascunhos continuam o caminho para essas compras.

---

## 6. Contrato consumido

| Chamada | Query | Resposta | Erros tratados |
|---------|-------|----------|----------------|
| `GET /purchasing/purchases` | os da Purchasing 05 + `date_from?`, `date_to?`, `supplier_id?` | `PaginatedResponse[PurchaseListOut]` com `source_list` | `VALIDATION_ERROR` (`field=date_to`), `FORBIDDEN_ROLE`, rede, 5xx, `INVALID_RESPONSE` |
| `GET /purchasing/purchases/summary` | — | `SuccessResponse[PurchasesSummaryOut]` | os mesmos, no próprio cartão |
| `GET /inventory/suppliers` | `page=1`, `page_size=100` | `PaginatedResponse[SupplierListOut]` | erro: o filtro de fornecedor fica desabilitado com "Não foi possível carregar os fornecedores." (proposta) |
| `DELETE /purchasing/purchases/{id}` | — | `204` | `PURCHASE_NOT_DRAFT`, `PURCHASE_NOT_FOUND` |
| `POST /purchasing/purchases/{id}/cancel` | `reason` | `PurchaseOut` | os da Purchasing 09 (`PURCHASE_HAS_RECEIPTS`, `PURCHASE_ALREADY_CANCELLED`, `PURCHASE_NOT_FOUND`, `VALIDATION_ERROR` no motivo) |

- O período é da **data da compra** (`placed_at`); no rascunho, da criação (Purchasing 12 §4.1). A tela não muda isso.
- Fornecedor de outra empresa no filtro: lista vazia (Purchasing 12 D7).

---

## 7. Schemas

### 7.1. `purchasesSummarySchema` (em `purchase.schema.ts`)

```ts
export const purchasesSummarySchema = z.object({
  month: z.iso.date(), // first day of the current month, São Paulo
  placed_count: z.number().int().nonnegative(),
  purchased_total: decimalText, // R$, 2 places
  awaiting_receipt_count: z.number().int().nonnegative(),
  draft_count: z.number().int().nonnegative(),
})
export const supplierOptionSchema = z.object({ id: z.uuid(), name: z.string().min(1), is_active: z.boolean() }) // from SupplierListOut
```

### 7.2. `purchase-filters.schema.ts` (acréscimos)

```ts
de: z.iso.date().optional().catch(undefined),
ate: z.iso.date().optional().catch(undefined),
fornecedor: z.uuid().optional().catch(undefined),
// readPurchaseQuery: 'ate' before 'de' drops both (an impossible period is no period); only in the Compras tab
// toPurchaseParams: date_from, date_to, supplier_id only when set and only in the Compras tab
```

### 7.3. `types.ts`

`PurchaseFilters` ganha `period: { start: string | null; end: string | null }` e `supplierId: string | null`. `PurchasesSummary`, `SupplierOption` (`z.infer`). `PurchaseRowAction = 'open' | 'receive' | 'analysis' | 'discard' | 'cancel'`.

---

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const SUPPLIER_OPTIONS_PAGE_SIZE = 100 // the API maximum (D5)
export const SUMMARY_STALE_MS = 60_000
export const PURCHASE_ROW_ACTION_LABELS = {
  open: 'Abrir compra',
  receive: 'Receber entrega',
  analysis: 'Análise de preços',
  discard: 'Descartar rascunho',
  cancel: 'Cancelar compra',
} as const
export const SUMMARY_ERROR_TEXT = 'Não foi possível carregar os números do mês.' // proposal
// purchasingKeys gains:
purchasesSummary: () => ['purchasing', 'purchases-summary'] as const,
supplierOptions: () => ['purchasing', 'supplier-options'] as const,
```

### 8.2. `service.ts`

- `purchaseService.listPurchases(filters)`: `toPurchaseParams` passa a mandar `date_from`, `date_to` e `supplier_id`.
- `purchaseService.getPurchasesSummary(): Promise<PurchasesSummary>` (`GET /purchasing/purchases/summary`).
- `supplierService.listSupplierOptions(): Promise<{ options: SupplierOption[]; total: number }>` (`GET /inventory/suppliers?page=1&page_size=100`, todas as situações, por nome).

### 8.3. `utils.ts` (acréscimos, funções puras)

```ts
sourceListText(entry): string // "CP-0047 · da lista Hortifrúti da semana" | "CP-0046"
rowActions(entry): { action: PurchaseRowAction; disabled: boolean; hint: string | null }[]
  // draft: open, discard | placed: open, receive, cancel (disabled with receiving, hint CANCEL_PURCHASE_BLOCKED_HINT)
  // completed: open, analysis | cancelled: open
supplierOptionText(option): string // "Ceasa Central" | "Ceasa Central (inativo)"
```

### 8.4. Composables

- `usePurchasesSummary()`: `useQuery` com `purchasingKeys.purchasesSummary()`, `staleTime: SUMMARY_STALE_MS`; toda escrita de Compras já invalida `purchasingKeys.all`.
- `useSupplierOptions()`: `useQuery` com `purchasingKeys.supplierOptions()`, `staleTime` de 5 minutos.
- `usePurchaseRowActions(announce)`: guarda a linha escolhida e abre o diálogo certo. `discard(entry)` chama `discardPurchase`; sucesso: aviso "Rascunho descartado." (o da Purchasing 06), invalida `purchasingKeys.all`; `PURCHASE_NOT_DRAFT`: aviso "Esta compra já foi feita." (`danger`) e relê; `PURCHASE_NOT_FOUND`: aviso "Este rascunho já tinha sido descartado." e relê (proposta). `cancel` usa `usePurchaseActions(purchaseId)` da Purchasing 09 com o id da linha: mesmo diálogo, mesmos erros; sucesso: "Compra cancelada." e a lista relê.

---

## 9. Componentes

### 9.1. `PurchasesView.vue`

Ordem da página (frame): cabeçalho → abas (`BaseSegmentedControl`, sai do `PurchaseFilters`) → `PurchasesSummaryCards` → cartão da lista (`PurchaseFilters` sem as abas, `PurchasesTable`, `BaseTableFooter`). Cabeçalho: `h1` e subtítulo de hoje; ações (`flex-wrap`, `w-full sm:w-auto`): "Listas de compra" (secundário, `ListChecks`), "Fornecedores" (secundário, `Building2`), "Nova compra" (primário, `Plus`). Monta `CancelPurchaseDialog` e o `BaseConfirmDialog` de descarte, e o aviso flutuante (`useNotice`, como em `PurchaseView`).

### 9.2. `PurchaseFilters.vue`

Na aba Compras, a `BaseFilterBar` tem, depois da busca e da situação: `BaseDateRangePicker` (`label` "Filtrar por período", `placeholder` "Todo o período", `max` hoje, `class="md:w-64"`; escolher volta à página 1) e `BaseSelect` (`label` "Filtrar por fornecedor", opções "Todos os fornecedores" + `supplierOptionText`, `highlighted` com um escolhido, `class="md:w-56"`). Fornecedor da URL fora das opções carregadas: opção extra "Fornecedor selecionado" (D5). Na aba Rascunhos, só a busca. "Limpar filtros" (estado sem resultado) zera busca, situação, período e fornecedor.

### 9.3. `PurchasesSummaryCards.vue`

Grade `grid-cols-1 sm:grid-cols-2 lg:grid-cols-4`, nesta ordem:

| Cartão | `value` | `icon` |
|--------|---------|--------|
| Valor comprado no mês | `formatMoney(purchased_total)` | `Banknote` |
| Compras do mês | `placed_count` | `ShoppingCart` |
| Aguardando recebimento | `awaiting_receipt_count` | `Truck` |
| Rascunhos abertos | `draft_count` | `FileText` |

Sem `caption` e sem link (Q-F3 B, como o frame).

Carregando: `loading` nos quatro. Erro (proposta): os quatro com valor "—" e, abaixo da grade, `SUMMARY_ERROR_TEXT` + botão `ghost` `size="sm"` "Tentar novamente"; a lista abaixo continua funcionando. Zeros no começo do mês: "R$ 0,00" e "0", sem estado especial. Os cartões aparecem nas duas abas.

### 9.4. `PurchaseRowMenu.vue`

Prop `purchase` (`PurchaseListEntry`). Emite `discard` e `cancel`. `BaseDropdownMenu` `align="end"`, gatilho `BaseIconButton` `EllipsisVertical` com `label` "Ações da compra {código}". Itens por `rowActions`:

| Situação | Itens | Frame |
|----------|-------|-------|
| Feita (e Recebendo) | "Abrir compra" (`Eye`) · "Receber entrega" (`Truck`) · divisória · "Cancelar compra" (`X`) | **Desenhado** (a compra Feita) |
| Rascunho | "Abrir compra" (`Eye`) · divisória · "Descartar rascunho" (`Trash2`) | Sem frame (**proposta, a aprovar**; itens da decisão do `LINKS.md`) |
| Concluída | "Abrir compra" (`Eye`) · "Análise de preços" (`ChartColumn`) | Sem frame (**proposta, a aprovar**) |
| Cancelada | "Abrir compra" (`Eye`) | Sem frame (**proposta, a aprovar**) |

Na Feita com `receiving`, "Cancelar compra" fica desabilitado e mostra, abaixo do rótulo, "Cancele os recebimentos antes de cancelar a compra." (o texto da Purchasing 09). "Abrir compra", "Receber entrega" e "Análise de preços" são links (`RouterLink` no item); "Receber entrega" abre a compra, onde o recebimento já está (Purchasing 08).

### 9.5. `PurchasesTable.vue`

- Célula COMPRA: abaixo do nome, `sourceListText` em cinza (`truncate`, `title` com o texto inteiro).
- Coluna nova à direita, sem título visível (`<span class="sr-only">Ações</span>`), com `PurchaseRowMenu`, nas duas abas.
- Celular: o menu ⋯ no canto do cartão, ao lado do selo.
- O link do nome continua (abrir a compra).

### 9.6. Estados sem frame (**proposta, a aprovar pelo usuário**)

| Estado | Mostra |
|--------|--------|
| Cartões carregando | `BaseStatCard loading` |
| Cartões com erro | §9.3 (a lista não trava) |
| Período sem resultado | O "Nenhuma compra encontrada" da Purchasing 05, com o texto "Ajuste a busca, a situação, o período ou o fornecedor." e "Limpar filtros" |
| Período inválido vindo da URL (`ate` antes de `de`) | Ignorado: a lista abre sem período (§7.2); `VALIDATION_ERROR` da API, se ainda vier, cai no estado de erro com a mensagem do servidor |
| Fornecedores sem carregar | Select de fornecedor desabilitado com "Não foi possível carregar os fornecedores." no `title` e para leitores de tela |
| Descartando ou cancelando | O diálogo com `loading`; o menu da linha desabilitado |
| Celular | Cabeçalho com os três botões em coluna; cartões em uma coluna (`sm`: duas); filtros empilhados (`BaseFilterBar`); linhas em cartões com o ⋯ |

---

## 10. Ações e erros

| Ação | Código | Tela |
|------|--------|------|
| Descartar rascunho (diálogo "Descartar o rascunho?", texto "O rascunho {nome} ({código}) será apagado. O código não volta.", botões "Descartar rascunho" e "Continuar") | — | Aviso "Rascunho descartado."; a lista e os cartões releem |
|  | `PURCHASE_NOT_DRAFT` | Aviso `danger` "Esta compra já foi feita."; relê |
|  | `PURCHASE_NOT_FOUND` | Aviso "Este rascunho já tinha sido descartado."; relê |
| Cancelar compra (`CancelPurchaseDialog`, motivo de 10 a 500) | — | Aviso "Compra cancelada."; relê |
|  | `PURCHASE_HAS_RECEIPTS`, `PURCHASE_ALREADY_CANCELLED`, `PURCHASE_NOT_FOUND` | Como na Purchasing 09 (`toActionFeedback`): no diálogo ou aviso e releitura |
| Lista | `VALIDATION_ERROR` (`date_to`), rede, 5xx | Estado de erro da lista com a mensagem e "Tentar novamente" |
| Cartões | rede, 5xx | §9.3 |

O texto do diálogo de descarte é **proposta** (o do editor, Purchasing 06, fala do rascunho aberto).

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A Visão Geral é a lista `/compras` estendida | Decisão 6 do design; Purchasing 12 D1 (uma lista só) |
| D2 | Abas acima dos cartões; cartões nas duas abas, só rótulo e valor | O frame, como o usuário o deixou ("vale como está"); Q-F3 B: sem legenda e sem atalho, mesmo com os textos da lista aprovada e o atalho da decisão 6 |
| D3 | Período começa vazio ("Todo o período") | A lista de hoje mostra tudo; o frame mostra um filtro aplicado como exemplo. Começar no mês esconderia compras antigas ainda abertas |
| D4 | Período e fornecedor só na aba Compras | O frame mostra os filtros na aba Compras; nos rascunhos, a busca e "Atualizado em" bastam para achar o esquecido (Purchasing 05 D3) |
| D5 | Fornecedor num `BaseSelect` com até 100 fornecedores (o máximo da página da API), inativos com "(inativo)"; o da URL fora da lista aparece como "Fornecedor selecionado" | Um restaurante tem poucos fornecedores; uma busca dentro do filtro pede um combobox paginado (outra spec, se precisar). Inativos ficam porque compras antigas são deles |
| D6 | A coluna Data continua com "Feita em …" | Texto da Purchasing 05 já aprovado; diz de que fato é a data, e o período filtra pela data da compra |
| D7 | "Cancelar compra" desabilitado na linha com `receiving`, com a dica visível | `receiving` é "algum insumo recebido", o mesmo que a API recusa (`PURCHASE_HAS_RECEIPTS`); a dica é a da Purchasing 09 |
| D8 | Descartar e cancelar na própria lista; abrir, receber e análise navegam | São ações de um clique sem dados extras (descartar) ou com o diálogo que já existe (cancelar); receber e analisar precisam da tela da compra |
| D9 | O menu ⋯ substitui o "Sem menu ⋮ na linha" da Purchasing 05 | Purchasing 05 Revisão 1 (decisão 6 do design) |

## 12. Ajustes em outras specs e docs (ao concluir)

- [Purchasing 05 de frontend](./SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md): nota "Revisão N" — menu ⋯, cartões, filtros e botões entraram pela Purchasing 18 (cumpre a Revisão 1).
- `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; README da feature; [índice](../README.md).

---

## 13. Critérios de aceite

- [x] Cabeçalho com "Listas de compra", "Fornecedores" e "Nova compra", cada um na rota certa.
- [x] Os quatro cartões com os números do mês, na ordem do frame, sem legenda nem atalho; erro nos cartões não trava a lista.
- [x] Período e fornecedor filtram a aba Compras, ficam na URL e combinam com situação, busca e página.
- [x] A linha mostra "CP-NNNN · da lista {nome}" quando a compra veio de uma lista.
- [x] Menu ⋯ com os itens de cada situação; descartar e cancelar funcionam da lista, com os avisos; "Cancelar compra" desabilitado com recebimento.
- [x] Em 390 px: sem rolagem horizontal; cartões, filtros e linhas empilhados.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam.
- [x] Navegador (skill `verify`, 1280 e 390 px) verificado com a pilha real (backend da Purchasing 12 já concluído).

## 14. Casos de teste

**`utils.test.ts`**
1. (removido com a Q-F3 B: sem textos do mês)
2. `sourceListText`: com origem → "CP-0047 · da lista Hortifrúti da semana"; lista excluída (`id: null`) → o mesmo texto; sem origem → "CP-0046".
3. `rowActions`: rascunho (abrir, descartar); Feita (abrir, receber, cancelar habilitado); Recebendo (cancelar desabilitado com a dica); Concluída (abrir, análise); Cancelada (abrir).
4. `supplierOptionText`: ativo e "(inativo)".

**`service.test.ts`**
5. `listPurchases` na aba Compras com período e fornecedor → `date_from`, `date_to`, `supplier_id`; na aba Rascunhos, nenhum dos três.
6. `getPurchasesSummary` valida a resposta; `purchased_total` como número → erro de validação.
7. `listSupplierOptions` chama `/inventory/suppliers` com `page_size=100`, sem `status`.

**`schemas/purchase-filters.schema.test.ts`**
8. `de=2026-12-01&ate=2026-12-19` → período; `de=2026-13-01` → sem `de`.
9. `ate` antes de `de` → sem período.
10. `fornecedor` não UUID → sem fornecedor.
11. `toPurchaseQuery` omite período e fornecedor vazios; aba Rascunhos não grava período nem fornecedor.

**`components/PurchasesSummaryCards.test.ts`**
12. Ordem e valores: "Valor comprado no mês" R$ 18.450,80; "Compras do mês" 14; "Aguardando recebimento" 3; "Rascunhos abertos" 2.
13. Nenhum cartão tem legenda nem link (Q-F3 B).
14. Carregando: esqueletos nos quatro.
15. Erro: "—" nos quatro, o texto e "Tentar novamente" refaz a consulta.

**`components/PurchaseRowMenu.test.ts`**
16. Feita: "Abrir compra" e "Receber entrega" levam à compra; "Cancelar compra" emite `cancel`.
17. Recebendo: "Cancelar compra" desabilitado com "Cancele os recebimentos antes de cancelar a compra.".
18. Rascunho: "Abrir compra" e "Descartar rascunho" (emite `discard`).
19. Concluída: "Análise de preços" leva à compra com `?vista=analise`.
20. Cancelada: só "Abrir compra"; o gatilho tem o nome "Ações da compra CP-0043".

**`components/PurchasesTable.test.ts` (alterar)**
21. A linha com origem mostra "CP-0047 · da lista …"; sem origem, só o código.
22. Coluna de ações nas duas abas; no celular, o ⋯ no cartão.

**`views/PurchasesView.test.ts` (alterar)**
23. Cabeçalho: "Listas de compra" → `compras-listas`; "Fornecedores" → `compras-fornecedores`; "Nova compra" → `compras-nova`.
24. Ordem: abas, cartões, lista.
25. Escolher um período grava `?de=&ate=`, volta à página 1 e refaz a consulta com `date_from` e `date_to`.
26. Escolher um fornecedor grava `?fornecedor=` e manda `supplier_id`; trocar para Rascunhos esconde os dois filtros e a consulta vai sem eles.
27. "Limpar filtros" zera busca, situação, período e fornecedor.
28. Descartar pelo menu: diálogo, `DELETE`, aviso "Rascunho descartado." e nova consulta da lista e dos cartões.
29. Cancelar pelo menu: `CancelPurchaseDialog` com o código da linha; motivo enviado; aviso "Compra cancelada.".
30. `PURCHASE_NOT_DRAFT` ao descartar: aviso "Esta compra já foi feita." e nova consulta.
