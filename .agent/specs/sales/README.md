# Specs de Vendas (`sales`) — RistoApp

Índice das specs do módulo `sales`: o administrador lança as vendas por arquivo CSV/Excel do caixa, por produto ou por registro manual, e o sistema calcula o que as fichas esperavam, para comparar com a contagem e o CMV. As vendas não mexem no estoque desde a Sales 20. O planejamento está no [acordo](../../docs/sales/ACORDO.md), nas ADRs ([001](../../docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md) e [002](../../docs/sales/adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md)) e no [roteiro](./ROTEIRO-IMPLEMENTACAO.md).

**Situação do módulo:** implementado (até a Sales 44), com a leitura das vendas no CMV ligada desde 2026-12-31 (Stock-Count 62). Da primeira série: backend implementado em 2026-11-19 (Inventory 23 e 24, Transactions 18, Sales 01 a 09, na `feat/sales`); frontend (Transactions 17, Inventory 25 e 26, Sales 10 a 15, UI-14) implementado depois. As 23 specs foram escritas em 2026-11-18; revisões feitas na escrita e na implementação estão como notas no topo de cada spec. A numeração das tabelas abaixo é a definitiva.

**Como usar este índice:** encontre a spec na tabela e abra só ela, quando existir.

---

## 1. Mapa das specs

As specs de outros módulos ficam na pasta do módulo dono e são listadas aqui por pertencerem à série.

| Spec | Camada | Situação | O que entrega |
|------|--------|----------|---------------|
| [Transactions 16](../transactions/completed/SPEC-16-SALE-TYPE-ORIGIN-TRANSACTIONS.md) | Backend | Concluída | Tipo `sale_consumption` e origem `sales` no livro, migração, estorno de linha recusado com mensagem própria |
| [Transactions 17](../transactions/completed/SPEC-17-FRONT-SALE-MOVEMENTS-TRANSACTIONS.md) | Frontend | Concluída | Movimentações com "Consumo por venda", origem `sales`, filtro e nota |
| [Inventory 23](../inventory/completed/SPEC-23-SALE-CONSUMPTION-CONTRACT-INVENTORY.md) | Backend | Concluída | Prévia e baixa parcial por venda no contrato do estoque |
| [Transactions 18](../transactions/completed/SPEC-18-SALE-POSTING-REVERSAL-TRANSACTIONS.md) | Backend | Concluída | Estorno do lançamento inteiro; `replay_average` com conjunto |
| [Inventory 24](../inventory/completed/SPEC-24-ITEM-RESALE-FLAG-INVENTORY.md) | Backend | Concluída | `is_resale` no insumo e função de marcar |
| [Inventory 25](../inventory/completed/SPEC-25-FRONT-ITEM-RESALE-INVENTORY.md) | Frontend | Concluída | `is_resale` no cadastro, no detalhe e no filtro |
| [Sales 01](./completed/SPEC-01-STRUCTURE-SALES.md) | Backend | Concluída | Fundação: models, migração, contador `VD`, `public.py`, rotas admin |
| [Sales 02](./completed/SPEC-02-IMPORT-FILE-SALES.md) | Backend | Concluída | Importação de CSV e `.xlsx`, perfil de colunas, hash, limites |
| [Sales 03](./completed/SPEC-03-PAIRING-SALES.md) | Backend | Concluída | Pareamento, sugestões e cobertura |
| [Sales 04](./completed/SPEC-04-MANUAL-ENTRY-PERIOD-SALES.md) | Backend | Concluída | Registro manual e regras do período |
| [Sales 05](./completed/SPEC-05-REVIEW-SALES.md) | Backend | Concluída | Conferência |
| [Sales 06](./completed/SPEC-06-CONFIRM-POSTING-SALES.md) | Backend | Concluída | Confirmação |
| [Sales 07](./completed/SPEC-07-SHORTFALLS-SALES.md) | Backend | Concluída | Divergências e resolução |
| [Sales 08](./completed/SPEC-08-REVERSAL-HISTORY-SALES.md) | Backend | Concluída | Estorno do lançamento e histórico |
| [Sales 09](./completed/SPEC-09-STATUS-RHYTHM-SALES.md) | Backend | Concluída | Estado das vendas e ritmo |
| [Sales 10](./completed/SPEC-10-FRONT-MENU-HISTORY-RHYTHM-SALES.md) | Frontend | Concluída | Menu, rotas, histórico e ritmo |
| [Sales 11](./completed/SPEC-11-FRONT-UPLOAD-PERIOD-SALES.md) | Frontend | Concluída | Envio e período |
| [Sales 12](./completed/SPEC-12-FRONT-PAIRING-SALES.md) | Frontend | Concluída | Pareamento |
| [Sales 13](./completed/SPEC-13-FRONT-MANUAL-ENTRY-SALES.md) | Frontend | Concluída | Registro manual |
| [Sales 14](./completed/SPEC-14-FRONT-REVIEW-RESULT-SALES.md) | Frontend | Concluída | Conferência e resultado |
| [Sales 15](./completed/SPEC-15-FRONT-SHORTFALLS-REVERSAL-SALES.md) | Frontend | Concluída | Divergências e estorno |
| [Sales 16](./completed/SPEC-16-IGNORE-PRODUCTS-SALES.md) | Backend | Concluída | `POST /links/ignore`: ignorar vários produtos, tudo ou nada |
| [Sales 17](./completed/SPEC-17-FRONT-PAIRING-BULK-SALES.md) | Frontend | Concluída | Pareamento: ignorar em lote, sugestões no topo, linhas resolvidas com etiqueta e ações |
| [Sales 18](./completed/SPEC-18-UNDO-LINKS-SALES.md) | Backend | Concluída | `POST /links/undo`: desfazer vários vínculos, tudo ou nada |
| [UI 16](../components/completed/SPEC-16-TABLE-EXPANDED-ROW-UI.md) | Frontend | Concluída | Linha expansível no `BaseTable` |
| [Sales 19](./completed/SPEC-19-FRONT-PAIRING-V2-SALES.md) | Frontend | Concluída | Pareamento v2: ações com hierarquia, sugestão explicada, receita em coluna, desfazer em lote |
| [UI-14](../components/completed/SPEC-14-STALE-BALANCE-NOTICE-UI.md) | Frontend | Concluída | Aviso de saldo desatualizado em `shared/components` |
| [Inventory 26](../inventory/completed/SPEC-26-FRONT-STALE-BALANCE-INVENTORY.md) | Frontend | Concluída | Aviso na Visão Geral e no detalhe do insumo |

Ordem de implementação, pontos de atenção e verificação final: [roteiro](./ROTEIRO-IMPLEMENTACAO.md).

### Série da baixa por contagem (planejada)

Acordo: [contagem e etiqueta](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md). Escrita em 2026-12-01, em aprovação.

| Spec | Camada | Situação | O que entrega |
|------|--------|----------|---------------|
| [Sales 20](./completed/SPEC-20-ANALYTIC-SALES-SALES.md) | Backend | Concluída (2026-12-01) | Vendas sem escrita no livro nem divergência; leitura do esperado e do faturamento |
| [Sales 21](./completed/SPEC-21-FRONT-ANALYTIC-SALES-SALES.md) | Frontend | Concluída (2026-12-04) | Telas sem baixa nem divergência; "Cancelado" e cancelamento só com justificativa |

### Série das vendas no CMV (specs aprovadas)

Acordo: [vendas de volta à contagem e ao CMV](../../docs/sales/ACORDO-VENDAS-E-CMV.md) (decisões 205 a 228) e [ADR-003](../../docs/sales/adr/ADR-003-DIA-DE-VENDAS-DO-FECHAMENTO.md). Escrita e aprovada pelo usuário em 2026-12-30. Ordem, cuidados e verificação final no [roteiro da série](./ROTEIRO-IMPLEMENTACAO-VENDAS-E-CMV.md).

| Ordem | Spec | Camada | Situação | O que entrega |
|-------|------|--------|----------|---------------|
| 1 | [Sales 25](./completed/SPEC-25-MANUAL-REVENUE-SALES.md) | Backend | Concluída (2026-12-30) | Total vendido opcional no registro manual |
| 2 | [Sales 26](./completed/SPEC-26-CLOSED-DAYS-SALES.md) | Backend + migração | Concluída (2026-12-30) | Dias sem vendas: marcar, listar, desmarcar e desfazer ao lançar |
| 3 | [Sales 27](./completed/SPEC-27-OVERLAP-CONFIRMATION-SALES.md) | Backend + migração | Concluída (2026-12-30) | Confirmar que lançamentos com dias em comum são vendas diferentes |
| 4 | [Sales 28](./completed/SPEC-28-WINDOW-SUMMARY-SALES.md) | Backend | Concluída (2026-12-30) | Leitura única para a contagem: motivos, faturamento, cobertura e esperado de várias janelas |
| 5 | [Stock-Count 59](../stock-count/completed/SPEC-59-LAST-SALES-DAY-STOCK-COUNT.md) | Backend + migração | Concluída (2026-12-30) | Último dia de vendas no fechamento |
| 6 | [Stock-Count 60](../stock-count/completed/SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md) | Backend | Concluída (2026-12-30) | CMV %, motivos e composição com vendas; relatório pela mesma data |
| 7 | [Sales 29](./completed/SPEC-29-FRONT-REVENUE-CLOSED-DAYS-OVERLAP-SALES.md) | Frontend | Concluída (2026-12-30) | Valor no manual, dias sem vendas e período repetido nas telas |
| 8 | [Stock-Count 61](../stock-count/completed/SPEC-61-FRONT-SALES-DAY-CMV-STOCK-COUNT.md) | Frontend | Concluída (2026-12-30) | Dia de vendas na finalização e no resultado; faturamento, CMV % e motivos |
| 9 | [Stock-Count 62](../stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) | Backend + docs | Concluída (2026-12-31) | Religar a leitura, documentos e verificação no navegador |

### Série da remodelagem das telas (implementada; navegador pendente)

Acordo: [remodelagem das telas de vendas](../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) (decisões 229 a 270). Ordem, publicação e verificação no [roteiro da série](./ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md). As Sales 23 e 24 são da série do Painel ([plano dos lotes](../../docs/dashboard/PLANO-DOS-LOTES.md)).

| Ordem | Spec | Camada | Situação | O que entrega |
|-------|------|--------|----------|---------------|
| A1 | [Sales 30](./completed/SPEC-30-NUMBERS-VALUE-QUESTION-SALES.md) | Backend + migração | Concluída (2026-12-31) | `R$`, milhar e número ambíguo; pergunta "por unidade ou total?" |
| A2 | [Sales 31](./completed/SPEC-31-INCOMPLETE-REVENUE-SALES.md) | Backend + migração | Concluída (2026-12-31) | Faturamento de parte dos produtos só vale depois de confirmado; faturamento no histórico |
| A3 | [Stock-Count 68](../stock-count/completed/SPEC-68-INCOMPLETE-REVENUE-REASON-STOCK-COUNT.md) | Backend | Concluída (2026-12-31) | Motivo "faturamento a confirmar" no CMV |
| A4 | [Sales 32](./completed/SPEC-32-FRONT-READ-REVENUE-SALES.md) | Frontend | Concluída (2026-12-31) | Pergunta, valores não lidos e faturamento lido nas telas de hoje |
| A5 | [Stock-Count 69](../stock-count/completed/SPEC-69-FRONT-REVENUE-LABELS-STOCK-COUNT.md) | Frontend | Concluída (2026-12-31) | Texto do motivo e nome da cobertura na Contagem |
| B1 | [Sales 33](./completed/SPEC-33-OPERATIONAL-DAY-SALES.md) | Backend | Concluída (2026-12-31) | Dia operacional em todo o módulo |
| B2 | [Sales 34](./completed/SPEC-34-RESALE-SUGGESTIONS-SALES.md) | Backend | Concluída (2026-12-31) | Sugestão de item de revenda; ficha inativa de mesmo nome |
| B3 | [Sales 35](./completed/SPEC-35-PARTIAL-PREVIEW-COLUMNS-SALES.md) | Backend | Concluída (2026-12-31) | Consumo esperado com produtos a ligar; colunas reconhecidas no erro |
| B4 | [UI 21](../components/completed/SPEC-21-IMPORT-FILE-UPLOAD-SLOTS-UI.md) | Frontend | Concluída (2026-12-31) | `ImportFileUpload` com conteúdo, lista e ação opcionais |
| B5 | [Sales 36](./completed/SPEC-36-FRONT-PRODUCTS-CONSUMPTION-TABLES-SALES.md) | Frontend | Concluída (2026-12-31) | Tabelas de produtos e de consumo, com cartões no celular |
| B6 | [Sales 37](./completed/SPEC-37-FRONT-ONE-PAGE-POSTING-SALES.md) | Frontend | Concluída (2026-12-31) | Lançar vendas em uma página |
| B7 | [Sales 38](./completed/SPEC-38-FRONT-POSTING-RESULT-SALES.md) | Frontend | Concluída (2026-12-31) | Resultado na mesma página |
| C1 | [Sales 39](./completed/SPEC-39-HISTORY-FILTERS-SALES.md) | Backend | Concluída (2026-12-31) | Filtro pela data das vendas, cartões num recorte só, busca por produto |
| C2 | [Sales 40](./completed/SPEC-40-MISSING-DAYS-SALES.md) | Backend | Concluída (2026-12-31) | Dias faltantes; atraso que desconta os dias sem vendas |
| C3 | [Sales 41](./completed/SPEC-41-FRONT-HISTORY-SALES.md) | Frontend | Concluída (2026-12-31) | Histórico |
| C4 | [Sales 42](./completed/SPEC-42-FRONT-POSTING-DETAIL-SALES.md) | Frontend | Concluída (2026-12-31) | Detalhe com os produtos vendidos |
| C5 | [Sales 43](./completed/SPEC-43-CLEANUP-SALES.md) | Frontend, script e docs | Concluída (2026-12-31) | Restos da baixa de estoque |

### Série da troca de unidade

Do [acordo da unidade e do custo](../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md). Ordem e commits no [roteiro](../inventory/ROTEIRO-IMPLEMENTACAO-TROCA-DE-UNIDADE.md).

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Sales 22](./completed/SPEC-22-ITEM-REPLACEMENT-SALES.md) | Backend | Concluída (2026-12-23) | Troca recusada em revenda ligada a um produto do caixa |

## 2. Dependências

```mermaid
flowchart LR
  T16["Transactions 16"] --> T17["Transactions 17"]
  T16 --> I23["Inventory 23"]
  I23 --> T18["Transactions 18"]
  I24["Inventory 24"] --> I25["Inventory 25"]
  I23 --> S01["Sales 01"]
  S01 --> S02["Sales 02"] --> S03["Sales 03"]
  I24 --> S03
  S01 --> S04["Sales 04"]
  S03 & S04 --> S05["Sales 05"] --> S06["Sales 06"]
  S06 --> S07["Sales 07"]
  T18 & S06 --> S08["Sales 08"]
  S06 --> S09["Sales 09"]
  S09 --> S10["Sales 10"] --> S11["Sales 11"] --> S12["Sales 12"]
  S10 & S11 --> S13["Sales 13"]
  S12 & S13 --> S14["Sales 14"]
  S07 & S08 & S14 --> S15["Sales 15"]
  UI14["UI-14"] --> I26["Inventory 26"]
  S09 --> I26
  S03 --> S16["Sales 16"]
  S12 & S16 --> S17["Sales 17"]
  S16 --> S18["Sales 18"]
  S17 & S18 & UI16["UI 16"] --> S19["Sales 19"]
```

O diagrama da série das vendas no CMV está no [roteiro dela](./ROTEIRO-IMPLEMENTACAO-VENDAS-E-CMV.md#1-passos).

## 3. Endpoints

Prefixo `/api/v1/sales`, `Cache-Control: no-store`, `AdminContext` (exceto `GET /status`, para admin e estoquista). A lista completa está no [acordo](../../docs/sales/ACORDO.md) §4; a seção de cada spec será preenchida quando ela for escrita.

| Método e rota | Spec |
|---------------|------|
| `POST /imports` | Sales 02 |
| `POST /links/resolve`, `POST /links`, `DELETE /links/{link_id}`, `POST /links/accept-suggestions` | Sales 03 |
| `GET /options/products`, `POST /options/items/{item_id}/resale`, `GET /periods/check` | Sales 04 |
| `POST /postings/preview` | Sales 05 |
| `POST /postings` | Sales 06 |
| `GET /shortfalls`, `GET /shortfalls/summary`, `POST /shortfalls/resolve` | Sales 07 |
| `GET /postings`, `GET /postings/{posting_id}`, `POST /postings/{posting_id}/reversal` | Sales 08 |
| `GET /status`, `GET /settings`, `PATCH /settings` | Sales 09 |
| `POST /links/ignore` | Sales 16 |
| `POST /links/undo` | Sales 18 |
| `GET /closed-days`, `POST /closed-days`, `DELETE /closed-days/{day}` | Sales 26 |
| `POST /postings/{posting_id}/overlap-confirmation` | Sales 27 |
| `POST /postings/{posting_id}/value-confirmation` | Sales 31 |
| `GET /missing-days` (planejada) | Sales 40 |

## 4. Referências

- Documento de visão: [`../../docs/sales/anexos/DOCUMENTO-DE-VISAO.md`](../../docs/sales/anexos/DOCUMENTO-DE-VISAO.md)
- Amostras do relatório do caixa: [`../../docs/sales/anexos/`](../../docs/sales/anexos/)
- Figma: [`../../docs/sales/figma/LINKS.md`](../../docs/sales/figma/LINKS.md) (as três rodadas aprovadas em 2026-11-18)

## 5. Série do Painel, lote 1

Leituras e dados que o [Painel](../../docs/dashboard/ARQUITETURA.md) vai usar. Escritas e aprovadas em 2026-12-27. Ordem do lote: Tech-spec 24 → Sales 23 → Sales 24 (primeiras, porque o custo na venda só vale daqui para frente) → Inventory 66, Inventory 67 e Production 27, sem dependência entre si.

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Sales 23 — Custo do prato gravado na venda](./completed/SPEC-23-DISH-COST-ON-SALE-SALES.md) | Backend (migração) | Concluída (2026-12-27) | Custo unitário, preço do cardápio e falta de custo em cada produto vendido |
| [Sales 24 — Uma venda é uma porção](./completed/SPEC-24-ONE-SALE-ONE-PORTION-SALES.md) | Backend | Concluída (2026-12-27) | Consumo esperado de uma porção por prato vendido, igual ao custo da ficha |

## 6. Série do Painel, lote 2

Leituras que o [Painel](../dashboard/README.md) precisa. Escritas e aprovadas pelo usuário em 2026-12-31. A ordem do lote está no índice do Painel.

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Sales 44](./completed/SPEC-44-DISH-SALES-READ-SALES.md) | Backend | Concluída (2026-12-31) | `get_dish_sales`: quanto cada prato ou revenda vendeu, com o julgamento de `get_sales_summaries` |
