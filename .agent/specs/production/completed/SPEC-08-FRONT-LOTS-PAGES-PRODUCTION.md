# Production 08 — Abas, Lotes e Validade, detalhe do lote e alertas (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-06) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 19, UI 09, Production 07 |
| Bloqueia     | Production 09, Inventory 20 |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 43, 49, 58, 69, 72, 74, 77, 79, 82, 85, 91, V6; [roteiro](../ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 11; frames `533-2` e `535-2` ([`figma/LINKS.md`](../../../docs/production/figma/LINKS.md)); preview `Visão Geral de Produção - Abas e Alertas (Light).svg` |

> **Revisão 1 (2026-11-06):** implementação.
> - **Padrão do sistema sobre o Figma:** cards de resumo com o `BaseStatCard` sem a linha de dica (como os da Visão Geral); seções do detalhe com `BaseIconTile` e tabela dentro do cartão, como o detalhe da OP. O "⋯" do cabeçalho tem também "Ver ordem de produção" (o lote não traz a ficha técnica, então o card "Detalhes do Lote" mostra ordem, responsável, categoria, fabricação, rendimento e, quando houver, "Validade limitada por" e "Origem sem lote").
> - **Situação relativa:** o lote esgotado mostra "sem saldo": a lista não traz a data em que o saldo acabou ("consumido em 31/10" do frame).
> - **Saldo sem lote** (decisão 49): alerta neutro abaixo do de vencidos, só quando `unlotted_items_count > 0`.
> - **Rotas:** `lotes` é um registro pai sem nome com o título "Lotes e Validade" (trilha "Início › Produções › Lotes e Validade › Lote"); o título da página do lote é estático ("Lote"), como o da OP. `/l/:lotId` é filha do `MainLayout` e redireciona guardando `p` e `q`; sem sessão, o guarda leva ao login com `redirect=/producao/lotes/{id}?p=&q=`.
> - **"Ver em Movimentações"** leva à busca pelo nome do insumo: Movimentações não filtra por lote (Transactions 14 não pede).
> - **Schema da OP:** `lot` da lista é o `LotRefOut`; no detalhe vale o `OrderLotOut` (por ora só `id`, `code`, `expires_at`; a Production 10 completa). `lotRefSchema` fica em `order.schema.ts` e o `lot.schema.ts` o reaproveita.
> - **TDD:** as funções puras (`expiryText`, `balancePercent`, `lotLabels`) foram vistas falhando antes; as views e os componentes foram escritos antes dos testes de tela, que passaram de primeira e foram conferidos contra o Figma no Storybook.
> - **Arquivos fora da lista:** `components/lot-presentation.ts` (rótulos e tons), `schemas/lots-filters.schema.ts` (URL), `fixtures.ts` (lotes, rotas de teste e `page` genérico), `types.ts`, `constants.ts` (`lotKeys`), `route.test.ts`, `views/LotsView.stories.ts`, `views/LotDetailView.stories.ts`, `ProductionView.stories.ts` e os testes das views.

> **Revisão 2 (2026-11-06):** verificação final da série (roteiro §4).
> - O link do QR (`/l/{lot_id}?p=…`) leva ao login e, depois dele, à página do lote; numa conta de outra empresa, "Lote não encontrado".
> - Alertas da Visão Geral concordam o verbo com um lote só ("1 lote sai primeiro…", "1 lote bloqueado…"), em `ProductionAlerts.vue`, com teste em `ProductionView.test.ts`.

---

## 1. Objetivo

1. **Abas** "Visão Geral · Lotes e Validade · Separação" no topo das páginas de Produções (decisão 82).
2. Página **Lotes e Validade** (`533-2`), com os ajustes da decisão 85.
3. **Detalhe do lote** (`535-2`): saldo, validade, conservação, porcionamento, QR, insumos usados, etiquetas com impressão e histórico.
4. **Visão Geral**: alertas "Vencem em 24 h" e "Vencidos com saldo", selo de separação na OP pendente (V6) e o código do lote na concluída.
5. Link do QR (`/l/:lotId`) abre o detalhe depois do login (decisão 79).

## 2. Escopo

**Dentro do escopo**
- Rotas, views, componentes e composables da §4; impressão das etiquetas pelo detalhe do lote.

**Fora do escopo**
- Aba Separação e "Separar insumo": Production 09 (aqui a aba aparece desabilitada até lá: D1).
- Prévia da conclusão: Production 10.

## 3. Inventário do Figma

| Frame | Elemento | Vira | Ajuste (decisão 85) |
|-------|----------|------|---------------------|
| `533-2` | Alerta "2 lotes vencidos ainda têm saldo" + "Ver Vencidos" | `LotsExpiredAlert` (filtra `status=expired`) | — |
| `533-2` | Cards Lotes válidos · Vencem em 24 h · Vencidos com saldo | `LotsSummaryCards` | Alerta extra "Saldo sem lote" quando `unlotted_items_count > 0` (decisão 49) |
| `533-2` | Busca "Buscar por nome ou e-mail..." | Busca | "Buscar por insumo ou lote" |
| `533-2` | Tabela Lote/Fabricação · Insumo · Validade/Conservação · Saldo (barra) · Situação · Responsável | `LotsTable` | Vírgula decimal; "até 4 °C" vem do modo; "Exibindo N lotes" no lugar de "Exibindo 6 membros" |
| `533-2` | "Menor prazo" | Selo do `limited_by_shorter_expiry` | — |
| `533-2` | "+ Nova Produção" | Botão | "Separar insumo" ao lado entra na Production 09 |
| `535-2` | Cabeçalho, código, selo da situação, "⋯", "Imprimir Etiquetas", "Registrar Saída" | `LotHeader` | "Registrar Saída" só admin e estoquista; "⋯" com "Descartar lote" quando vencido |
| `535-2` | Cards Saldo atual · Validade · Conservação · Porcionamento | `LotSummaryCards` | Saldo mostra guardado e separado |
| `535-2` | Detalhes do lote + Código do lote com QR e copiar | `LotDetailsCard`, `LotQrCard` | — |
| `535-2` | Insumos utilizados | `LotInputsTable` | — |
| `535-2` | Etiquetas (por etiqueta e "Imprimir Todas") | `LotLabelsTable` | Coluna de situação da porção (decisões 61 e 80) |
| `535-2` | Movimentações do lote + "Ver em Movimentações" | `LotMovementsTable` | Link só admin e estoquista (decisão 37) |

## 4. Estrutura de arquivos

```
features/production/route.ts                              # alterar: rotas da §5
features/production/views/LotsView.vue
features/production/views/LotDetailView.vue
features/production/views/ProductionView.vue              # alterar: abas e alertas
features/production/components/ProductionTabs.vue
features/production/components/LotsSummaryCards.vue
features/production/components/LotsFilters.vue
features/production/components/LotsTable.vue
features/production/components/LotStatusBadge.vue
features/production/components/LotHeader.vue
features/production/components/LotSummaryCards.vue
features/production/components/LotDetailsCard.vue
features/production/components/LotQrCard.vue
features/production/components/LotInputsTable.vue
features/production/components/LotLabelsTable.vue
features/production/components/LotMovementsTable.vue
features/production/components/LotDiscardDialog.vue
features/production/components/ProductionAlerts.vue
features/production/components/OrdersTable.vue            # alterar: selo de separação e código do lote
features/production/composables/useLots.ts                # list, summary
features/production/composables/useLot.ts                 # detail, labels, inputs, movements
features/production/composables/useLotLabels.ts           # register print + useLabelPrint
features/production/composables/useDiscardLot.ts
features/production/labels.ts                             # lot → PrintableLabel (pure)
features/production/schemas/lot.schema.ts
features/production/service.ts                            # alterar: endpoints da §6
```

## 5. Rota e navegação

| Rota | Nome | Observação |
|------|------|------------|
| `/producao/lotes` | `producao-lotes` | Filtros na URL (`busca`, `situacao`, `categoria`, `pagina`) |
| `/producao/lotes/:lotId` | `producao-lote` | `?imprimir=todas` abre a impressão de todas as etiquetas imprimíveis (Inventory 20) |
| `/l/:lotId` | `lote-qr` | Redireciona para `producao-lote`, guardando `p` e `q` na query; sem sessão, o guarda de autenticação leva ao login e volta |

As rotas estáticas (`lotes`) ficam declaradas antes de `:orderId` na mesma lista de filhas. Trilha: "Início › Produções › Lotes e Validade › OP-2026-084".

## 6. Contrato consumido

`GET /inventory/lots`, `/lots/summary`, `/lots/{lot_id}`, `/lots/{lot_id}/labels`, `POST /lots/{lot_id}/label-prints`, `/lots/{lot_id}/movements`, `/lots/{lot_id}/inputs`, `POST /lots/{lot_id}/discard`; `GET /production/orders` (`separation_status`, `lot`).

## 7. Schemas

`lot.schema.ts` espelha `LotListOut`, `LotOut`, `LotsSummaryOut`, `LotLabelsOut`, `LotMovementOut` e `LotInputOut` (decimais como string, datas ISO). `order.schema.ts` ganha `separation_status` e `lot`.

## 8. Dados

Chaves: `['inventory', 'lots', ...]` (o recurso é do estoque: invalidar `['inventory']` depois de imprimir ou descartar recarrega também o insumo). Depois de descartar, invalidar também `['production']`.

## 9. Componentes

### 9.1. Abas

`ProductionTabs` com `RouterLink`s ("Visão Geral", "Lotes e Validade", "Separação"); a aba atual pela rota; `aria-current="page"`.

### 9.2. Lotes e Validade

Tabela ordenada por validade (rodapé "Ordenado por validade (PVPS): o lote que vence primeiro sai primeiro."), situação com o texto relativo ("venceu há 2 h", "vence em 16 h", "vence em 2 dias", "consumido em 31/10"), saldo com barra (saldo ÷ inicial). Linha abre o detalhe.

### 9.3. Detalhe do lote

- QR com `BaseQrCode`: valor `origem/l/{lot_id}` (sem `p`: é o lote), código com `BaseCopyButton`, texto "Leia o QR Code da etiqueta para abrir este lote ou dar baixa. Sem câmera, digite o código."
- **Imprimir**: "Imprimir Etiquetas" e "Imprimir Todas" pedem todas as imprimíveis; o ícone da linha pede uma. Fluxo: `POST /label-prints` → `useLabelPrint.print(labels)` com `labels.ts` (título `NOME - 2 L` em maiúsculas, linhas da UI 09, rodapé com o responsável, "Lote 9,5 L" e `company.trade_name` da sessão, decisão 91; QR `origem/l/{lot_id}?p={n}&q={2L}`). Etiqueta não imprimível: ícone desabilitado com o motivo em `BaseTooltip`.
- **Descartar lote** (vencido): `LotDiscardDialog` confirma "Lançar perda de 3 L com o motivo 'Validade vencida'?".
- **Registrar Saída** (admin e estoquista): leva a Movimentações com `?novo=saida&insumo={item_id}&lote={lot_id}` (Transactions 14 abre o modal preenchido).

### 9.4. Visão Geral

`ProductionAlerts` com os dois cartões do preview ("Ver lotes" → `situacao=vence-em-breve`; "Ver vencidos" → `situacao=vencido`), escondidos quando zero. `OrdersTable`: selo "Falta separar" ou "Separado" na pendente; "Lote OP-2026-090" com link na concluída.

## 10. Ações e erros

| Código | Tela |
|--------|------|
| `LOT_NOT_FOUND` | Página "Lote não encontrado" (inclusive pelo link do QR de outra empresa) |
| `LOT_EXPIRED`, `LOT_DEPLETED`, `PORTION_NOT_PRINTABLE` (imprimir) | Alerta com a mensagem do servidor; nada impresso |
| `LOT_NOT_EXPIRED`, `LOT_DEPLETED` (descartar) | Alerta no diálogo |

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | A aba "Separação" aparece desabilitada até a Production 09 (o mesmo recurso do `ModuleUnderConstruction` das partes 1 e 2). |
| D2 | O registro da impressão vem antes do `window.print()`: o pedido fica gravado mesmo se a impressora falhar (decisão 77). |
| D3 | O QR do cabeçalho do lote leva só o lote (sem `p`); o das etiquetas leva a porção. |

## 12. Critérios de aceite

- [x] Abas nas páginas de Produções; Lotes e Validade e detalhe conforme o inventário e os ajustes.
- [x] Impressão: registra, imprime N etiquetas, respeita os bloqueios.
- [x] Descarte de lote vencido.
- [x] Alertas e selos na Visão Geral.
- [x] Link do QR abre o lote depois do login (skill `verify`): feito na verificação final da série (roteiro §4, revisão 2).
- [x] `vue-tsc` e `lint` limpos; stories sem violações do axe.

## 13. Casos de teste

1. Abas: a atual marcada; navegação entre as três.
2. Lotes: lista ordenada, situação e texto relativo, barra do saldo, "Menor prazo".
3. Filtros na URL (busca, situação, categoria) e paginação "Exibindo N lotes".
4. Alerta de vencidos e "Ver vencidos"; alerta "Saldo sem lote".
5. Cards do resumo.
6. Detalhe: cards, detalhes, QR com o link do lote, copiar o código.
7. Insumos utilizados com o lote de origem do semi-preparado e "Sem lote" do bruto.
8. Etiquetas: situação, última impressão, contagem.
9. Imprimir todas: registra e chama a impressão com uma etiqueta por imprimível; nome da empresa da sessão; QR com `p` e `q`.
10. Imprimir uma porção Usada: botão desabilitado com o motivo.
11. Erro `LOT_EXPIRED` na impressão mostra o alerta e não imprime.
12. `?imprimir=todas` abre a impressão ao carregar.
13. Descartar lote vencido; o botão não aparece em lote válido.
14. "Registrar Saída" e "Ver em Movimentações" só para admin e estoquista.
15. Histórico com "Consumo em OP" e saldo do lote.
16. `/l/:lotId` redireciona para o detalhe; lote de outra empresa mostra "Lote não encontrado".
17. Visão Geral: alertas escondidos quando zero; selo de separação na pendente; código do lote na concluída.

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).

> **Revisão 3 (2026-12-04) — Production 21:** o cozinheiro e o aparelho recebem o lote sem saldo em kg (Inventory 31): a lista mostra "{n} de {total} porções", o detalhe troca SALDO ATUAL pelo cartão de porções e esconde o rendimento. As etiquetas do lote ganham Última leitura e o menu "Ler esta etiqueta", "Devolver leitura" (admin) e "Reimprimir"; o detalhe tem o modo QR (`?p=`).
