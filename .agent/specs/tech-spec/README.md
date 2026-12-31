# Specs das Fichas Técnicas (`tech-spec`) — RistoApp

Índice das specs do módulo de fichas técnicas (Fase 2): categorias de ficha, ficha e composição (BOM), sub-receita como insumo, custeio e painel. As decisões numeradas estão no [acordo](../../docs/tech-spec/ACORDO.md); o funcionamento do módulo, no [documento do módulo](../../docs/tech-spec/README.md). O código fica no módulo `recipes` do backend e na feature `recipes` do frontend (acordo, decisão 1).

**Como usar este índice:** encontre a spec na tabela abaixo e abra só ela. As specs são escritas em três lotes de revisão (acordo, decisão 34); a ordem de implementação está no [roteiro](./ROTEIRO-IMPLEMENTACAO.md).

---

## 1. Mapa das specs

A série cruza módulos: as specs do estoque ficam na pasta do `inventory` (acordo §5).

| Ordem | Lote | Spec | Arquivo | Camada | Situação | O que entrega |
|-------|------|------|---------|--------|----------|---------------|
| 1 | 1 | Inventory 11 | [`SPEC-11-ITEM-KIND-CORRECTION-FACTOR-INVENTORY.md`](../inventory/completed/SPEC-11-ITEM-KIND-CORRECTION-FACTOR-INVENTORY.md) | Backend | Concluída | `kind` e FC padrão no insumo; filtro `kind` na lista e no resumo |
| 2 | 1 | Inventory 12 | [`SPEC-12-PUBLIC-CONTRACT-SEMI-PREPARED-INVENTORY.md`](../inventory/completed/SPEC-12-PUBLIC-CONTRACT-SEMI-PREPARED-INVENTORY.md) | Backend | Concluída | `inventory/public.py`; criação e sincronização do insumo semi-preparado; travas; `ITEM_IN_USE` |
| 3 | 1 | Tech-spec 01 | [`SPEC-01-MODULE-CATEGORIES-TECH-SPEC.md`](./completed/SPEC-01-MODULE-CATEGORIES-TECH-SPEC.md) | Backend | Concluída | Módulo `recipes` e categorias de ficha |
| 4 | 2 | Tech-spec 02 | [`SPEC-02-RECIPE-TREE-COSTING-TECH-SPEC.md`](./completed/SPEC-02-RECIPE-TREE-COSTING-TECH-SPEC.md) | Backend | Concluída | Modelo da ficha e da composição, regras da árvore e motor de custeio na leitura |
| 5 | 2 | Tech-spec 03 | [`SPEC-03-RECIPE-CRUD-SUB-RECIPE-TECH-SPEC.md`](./completed/SPEC-03-RECIPE-CRUD-SUB-RECIPE-TECH-SPEC.md) | Backend | Concluída | Cadastro, edição e status; sub-receita como insumo; código `REC-` |
| 6 | 2 | Tech-spec 04 | [`SPEC-04-RECIPE-LIST-SUMMARY-TECH-SPEC.md`](./completed/SPEC-04-RECIPE-LIST-SUMMARY-TECH-SPEC.md) | Backend | Concluída | Lista com busca e filtros (categoria, tipo, status, saúde), cards do painel e custo teórico por insumo |
| 7 | 3 | Inventory 13 | [`SPEC-13-FRONT-SEMI-PREPARED-INVENTORY.md`](../inventory/completed/SPEC-13-FRONT-SEMI-PREPARED-INVENTORY.md) | Frontend | Concluída | Telas do estoque: tipo, FC padrão, insumo semi-preparado travado, custo teórico |
| 8 | 3 | Tech-spec 05 | [`SPEC-05-FRONT-MENU-CATEGORIES-TECH-SPEC.md`](./completed/SPEC-05-FRONT-MENU-CATEGORIES-TECH-SPEC.md) | Frontend | Concluída | Menu, rota e tela de Categorias de Ficha |
| 9 | 3 | Tech-spec 06 | [`SPEC-06-FRONT-DASHBOARD-TECH-SPEC.md`](./completed/SPEC-06-FRONT-DASHBOARD-TECH-SPEC.md) | Frontend | Concluída | Painel de Fichas Técnicas |
| 10 | 3 | Tech-spec 07 | [`SPEC-07-FRONT-FINAL-DISH-FORM-TECH-SPEC.md`](./completed/SPEC-07-FRONT-FINAL-DISH-FORM-TECH-SPEC.md) | Frontend | Concluída | Formulário da ficha (estrutura comum) e Prato Final |
| 11 | 3 | Tech-spec 08 | [`SPEC-08-FRONT-SUB-RECIPE-FORM-TECH-SPEC.md`](./completed/SPEC-08-FRONT-SUB-RECIPE-FORM-TECH-SPEC.md) | Frontend | Concluída | Cadastro e edição da Sub-receita |
| — | — | Tech-spec 09 | [`SPEC-09-PUBLIC-CONTRACT-PRODUCTION-TECH-SPEC.md`](./completed/SPEC-09-PUBLIC-CONTRACT-PRODUCTION-TECH-SPEC.md) | Backend | Concluída | `recipes/public.py` com a ficha para a OP e o custo teórico dos insumos (série do [`production`](../production/README.md)) |
| — | — | Tech-spec 10 | [`SPEC-10-SHELF-LIFE-TECH-SPEC.md`](./completed/SPEC-10-SHELF-LIFE-TECH-SPEC.md) | Backend | Concluída (2026-11-05) | Validade por modo na sub-receita, selo "Sem validade", prazos para a OP (série da [parte 3 do `production`](../production/README.md#5-parte-3--lotes-validade-e-etiquetas-planejada)) |
| — | — | Tech-spec 11 | [`SPEC-11-FRONT-CONSERVATION-SHELF-LIFE-TECH-SPEC.md`](./completed/SPEC-11-FRONT-CONSERVATION-SHELF-LIFE-TECH-SPEC.md) | Frontend | Concluída (2026-11-06) | Modos de conservação e bloco "Validade" (série da [parte 3 do `production`](../production/README.md#5-parte-3--lotes-validade-e-etiquetas-planejada)) |

Série dos grupos (Tech-spec 20 e 21, com Inventory 46 a 49): [roteiro dos grupos](../inventory/ROTEIRO-IMPLEMENTACAO-GRUPOS.md).

### Série do `operational` (planejada)

Specs deste módulo na série do Modo Operacional ([acordo](../../docs/operational/ACORDO.md) revisado em 2026-11-13). Ordem da série inteira no [roteiro do `operational`](../operational/ROTEIRO-IMPLEMENTACAO.md).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Tech-spec 15 | [`SPEC-15-TENANT-READS-TECH-SPEC.md`](./completed/SPEC-15-TENANT-READS-TECH-SPEC.md) | Backend | Concluída | Leituras de fichas por `TenantContext` e exportação no `public.py` |
| Tech-spec 16 | [`SPEC-16-FRONT-DEVICE-READ-TECH-SPEC.md`](./completed/SPEC-16-FRONT-DEVICE-READ-TECH-SPEC.md) | Frontend | Concluída | Fichas em leitura no aparelho |
| Tech-spec 17 | [Importação pelo template](./completed/SPEC-17-IMPORT-TECH-SPEC.md) | Backend e frontend | Concluída (2026-12-08) | Importa pratos finais de blocos Excel com associação de colunas e conferência. |

### Série da baixa por contagem (planejada)

Acordo: [contagem e etiqueta](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md). Escritas em 2026-12-01, em aprovação.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Tech-spec 17 | [`SPEC-17-ITEM-RECIPE-USE-TECH-SPEC.md`](./completed/SPEC-17-ITEM-RECIPE-USE-TECH-SPEC.md) | Backend | Concluída (2026-12-01) | Leitura pública: insumo de uso direto ou só em sub-receita |
| Tech-spec 18 | [`SPEC-18-COOK-NO-STOCK-LEVEL-TECH-SPEC.md`](./completed/SPEC-18-COOK-NO-STOCK-LEVEL-TECH-SPEC.md) | Backend | Concluída (2026-12-01) | Ficha sem o nível de estoque para o cozinheiro |
| Tech-spec 19 | [`SPEC-19-FRONT-COOK-NO-STOCK-LEVEL-TECH-SPEC.md`](./completed/SPEC-19-FRONT-COOK-NO-STOCK-LEVEL-TECH-SPEC.md) | Frontend | Concluída (2026-12-03) | Ficha sem o selo de nível e sem "Ver insumo no estoque" para o cozinheiro e o aparelho |
| Tech-spec 20 | [`SPEC-20-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md`](./completed/SPEC-20-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md) | Backend | Concluída (2026-12-12) | Categorias de ficha por grupo fixo (Pratos e Produção, até 15 cada); categoria da ficha validada pelo tipo; importação de fichas; sincronismo da categoria do insumo produzido (série de grupos, [acordo](../../docs/inventory/ACORDO-GRUPOS.md)) |
| Tech-spec 21 | [`SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md`](./completed/SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md) | Frontend | Concluída (2026-12-12) | Abas Pratos e Produção nas Fichas Técnicas, formulário e Categorias de Ficha por grupo, importação sem criar categoria |
| Tech-spec 22 | [`SPEC-22-FRONT-ACTION-BAR-TECH-SPEC.md`](./completed/SPEC-22-FRONT-ACTION-BAR-TECH-SPEC.md) | Frontend | Concluída (2026-12-19) | `BaseActionBar` flutuante no formulário da ficha técnica |

### Série da troca de unidade

Do [acordo da unidade e do custo](../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md). Ordem e commits no [roteiro](../inventory/ROTEIRO-IMPLEMENTACAO-TROCA-DE-UNIDADE.md).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Tech-spec 23 | [`SPEC-23-ITEM-REPLACEMENT-TECH-SPEC.md`](./completed/SPEC-23-ITEM-REPLACEMENT-TECH-SPEC.md) | Backend | Concluída (2026-12-23) | Fichas passam para o insumo novo, com conferência da quantidade e do custo |

As duas séries abaixo foram feitas em paralelo e entram juntas ([relatório da integração](../../docs/tech-spec/RELATORIO-INTEGRACAO.md)).

### Série da importação de pratos e produções (concluída)

Do [acordo da importação](../../docs/tech-spec/ACORDO-IMPORTACAO.md) e da [planilha aprovada](../../docs/tech-spec/MODELO-PLANILHA-IMPORTACAO.md). A cobertura das 39 decisões está no acordo §5. Ordem e verificação final no [roteiro da importação](./ROTEIRO-IMPLEMENTACAO-IMPORTACAO.md).

| Ordem | Spec | Arquivo | Camada | Situação | O que entrega |
|-------|------|---------|--------|----------|---------------|
| 1 | Inventory 68 | [`SPEC-68-RECIPE-IMPORT-CONTRACT-INVENTORY.md`](../inventory/completed/SPEC-68-RECIPE-IMPORT-CONTRACT-INVENTORY.md) | Backend | Concluída (2026-12-30) | Insumo produzido com limites opcionais; catálogos de insumos e modos no `public.py` |
| 2 | Tech-spec 25 | [`SPEC-25-IMPORT-TEMPLATE-TECH-SPEC.md`](./completed/SPEC-25-IMPORT-TEMPLATE-TECH-SPEC.md) | Backend | Concluída (2026-12-30) | Modelo Excel gerado com as listas da empresa |
| 3 | Tech-spec 26 | [`SPEC-26-IMPORT-PREVIEW-TECH-SPEC.md`](./completed/SPEC-26-IMPORT-PREVIEW-TECH-SPEC.md) | Backend | Concluída (2026-12-30) | Leitura, validação, dependências e prévia; sai o formato em blocos |
| 4 | Tech-spec 27 | [`SPEC-27-IMPORT-CONFIRM-TECH-SPEC.md`](./completed/SPEC-27-IMPORT-CONFIRM-TECH-SPEC.md) | Backend | Concluída (2026-12-30) | Confirmação tudo ou nada, pendências e log |
| 5 | Tech-spec 28 | [`SPEC-28-SINGLE-DISH-CONVERSION-TECH-SPEC.md`](./completed/SPEC-28-SINGLE-DISH-CONVERSION-TECH-SPEC.md) | Backend | Concluída (2026-12-30) | Prato antigo com mais de 1 porção: dividir por N ou corrigir para 1 |
| 6 | Tech-spec 29 | [`SPEC-29-FRONT-IMPORT-TECH-SPEC.md`](./completed/SPEC-29-FRONT-IMPORT-TECH-SPEC.md) | Frontend | Concluída (2026-12-30) | Envio, prévia, confirmação e resultado da importação |
| 7 | Tech-spec 30 | [`SPEC-30-FRONT-SINGLE-DISH-TECH-SPEC.md`](./completed/SPEC-30-FRONT-SINGLE-DISH-TECH-SPEC.md) | Frontend | Concluída (2026-12-30) | Aviso na ficha do prato com mais de 1 porção |

A Tech-spec 24 pertence à série do Painel ([plano dos lotes](../../docs/dashboard/PLANO-DOS-LOTES.md)).

### Série da revisão das fichas (aprovada em 2026-12-30)

Do [acordo da revisão](../../docs/tech-spec/ACORDO-REVISAO-FICHAS.md) e da [ADR-005](../../docs/inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md). Ordem, branch e verificação no [roteiro](./ROTEIRO-REVISAO-FICHAS.md). A série usa também as [Inventory 69 e 70](../inventory/README.md).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Tech-spec 31 | [`SPEC-31-INCOMPLETE-COST-LIST-DATA-TECH-SPEC.md`](./completed/SPEC-31-INCOMPLETE-COST-LIST-DATA-TECH-SPEC.md) | Backend | Concluída (2026-12-30) | Custo incompleto sem avaliação e fora da média; custo total, rendimento, custo por unidade e validade na lista |
| Tech-spec 32 | [`SPEC-32-RECIPE-HISTORY-TECH-SPEC.md`](./completed/SPEC-32-RECIPE-HISTORY-TECH-SPEC.md) | Backend | Concluída (2026-12-30) | Histórico de alterações da ficha (com migração) |
| Tech-spec 33 | [`SPEC-33-DELETE-RECIPE-TECH-SPEC.md`](./completed/SPEC-33-DELETE-RECIPE-TECH-SPEC.md) | Backend | Concluída (2026-12-30) | Excluir ficha que nunca foi usada, só admin |
| Tech-spec 34 | [`SPEC-34-IMPORT-WORKBOOK-NAMING-TECH-SPEC.md`](./completed/SPEC-34-IMPORT-WORKBOOK-NAMING-TECH-SPEC.md) | Backend | Concluída (2026-12-30) | Nomes novos na planilha de importação; a antiga é recusada |
| Tech-spec 35 | [`SPEC-35-FRONT-NAMING-TECH-SPEC.md`](./completed/SPEC-35-FRONT-NAMING-TECH-SPEC.md) | Frontend | Concluída (2026-12-30) | Nomes de cozinha em todas as telas, inclusive Estoque |
| Tech-spec 36 | [`SPEC-36-FRONT-LIST-TECH-SPEC.md`](./completed/SPEC-36-FRONT-LIST-TECH-SPEC.md) | Frontend | Concluída (2026-12-30) | Lista: colunas, custo incompleto, cards, cartões no celular |
| Tech-spec 37 | [`SPEC-37-FRONT-FORM-TECH-SPEC.md`](./completed/SPEC-37-FRONT-FORM-TECH-SPEC.md) | Frontend | Concluída (2026-12-31) | Formulário: soma que fecha, composição, saída protegida, duplicar |
| Tech-spec 38 | [`SPEC-38-FRONT-DETAIL-TECH-SPEC.md`](./completed/SPEC-38-FRONT-DETAIL-TECH-SPEC.md) | Frontend | Concluída (2026-12-30) | Página de detalhe, exclusão e histórico |

## 2. Dependências

```mermaid
flowchart LR
  I11["Inventory 11<br/>tipo e FC padrão"] --> I12["Inventory 12<br/>contrato público e insumo semi-preparado"]
  I12 --> T01["Tech-spec 01<br/>módulo e categorias"]
  I12 & T01 --> T02["Tech-spec 02<br/>ficha, árvore e custeio"]
  T02 --> T03["Tech-spec 03<br/>cadastro e sub-receita"]
  T03 --> T04["Tech-spec 04<br/>lista e painel"]
  I12 & T04 --> I13["Inventory 13<br/>telas do estoque"]
  T01 --> T05["Tech-spec 05<br/>categorias (tela)"]
  T04 & T05 --> T06["Tech-spec 06<br/>painel (tela)"]
  T06 --> T07["Tech-spec 07<br/>Prato Final (tela)"]
  T07 --> T08["Tech-spec 08<br/>Sub-receita (tela)"]
  I68["Inventory 68<br/>limites e catálogos"] --> T25["Tech-spec 25<br/>modelo Excel"]
  T25 --> T26["Tech-spec 26<br/>prévia da importação"]
  T26 --> T27["Tech-spec 27<br/>confirmação"]
  T26 --> T28["Tech-spec 28<br/>prato com mais de 1 porção"]
  T27 --> T29["Tech-spec 29<br/>importação (tela)"]
  T28 --> T30["Tech-spec 30<br/>aviso na ficha (tela)"]
```

## 3. Endpoints

Prefixo `/api/v1/recipes`, todos com `Cache-Control: no-store`. Papéis pela decisão 31 do acordo. O recurso "ficha" fica em `/api/v1/recipes/recipes/...` (acordo §4.2).

| Método e rota | Papéis | Spec |
|---------------|--------|------|
| `GET /categories`, `GET /categories/options` | todos | Tech-spec 01 |
| `POST /categories`, `POST /categories/suggested`, `PATCH /categories/{category_id}`, `PATCH /categories/{category_id}/status`, `DELETE /categories/{category_id}` | admin | Tech-spec 01 (`recipe_count` e `CATEGORY_IN_USE`: Tech-spec 02) |
| `POST /recipes` | admin, estoquista | Tech-spec 03 |
| `POST /recipes/costing` | admin, estoquista | Tech-spec 03 |
| `GET /recipes/serving-containers` | admin, estoquista | Tech-spec 03 |
| `GET /recipes/{recipe_id}` | todos | Tech-spec 03 |
| `PATCH /recipes/{recipe_id}` | admin, estoquista | Tech-spec 03 |
| `PATCH /recipes/{recipe_id}/status` | admin, estoquista | Tech-spec 03 |
| `GET /recipes/{recipe_id}/usages` | admin, estoquista | Tech-spec 03 |
| `GET /recipes` | todos | Tech-spec 04 |
| `GET /recipes/summary` | todos | Tech-spec 04 |
| `GET /recipes/by-item/{item_id}` | todos | Tech-spec 04 |
| `GET /recipes/import/template` | admin, estoquista | Tech-spec 25 |
| `POST /recipes/import/preview` | admin, estoquista | Tech-spec 26 |
| `POST /recipes/import/confirm` | admin, estoquista | Tech-spec 27 |
| `POST /recipes/{recipe_id}/single-dish`, `POST /recipes/{recipe_id}/single-dish/preview` | admin, estoquista | Tech-spec 28 |
| `GET /recipes/{recipe_id}/history` | admin, estoquista | Tech-spec 32 |
| `DELETE /recipes/{recipe_id}` | admin | Tech-spec 33 |

Mudanças no estoque (`/api/v1/inventory`): acordo §4.1.

## 4. Referências

- [Acordo](../../docs/tech-spec/ACORDO.md): decisões 1 a 38, endpoints e erros (§4), mapeamento (§5), pendências (§6), fora do escopo (§7).
- [Acordo da revisão das fichas](../../docs/tech-spec/ACORDO-REVISAO-FICHAS.md): decisões R1 a R19 e respostas do usuário.
- [Documento do módulo](../../docs/tech-spec/README.md).
- PDF de contexto "RistoApp — Fase 2 Módulo de Fichas Técnicas" (removido do repositório; as decisões estão no acordo).
- Figma: [`docs/tech-spec/figma/LINKS.md`](../../docs/tech-spec/figma/LINKS.md).

## 5. Ajustes da revisão (planejados)

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Tech-spec 12 | [`SPEC-12-FRONT-OVERVIEW-TECH-SPEC.md`](./completed/SPEC-12-FRONT-OVERVIEW-TECH-SPEC.md) | Frontend | Concluída (2026-11-10) | Card "CMV do cardápio", sem "Lucro médio", tip do teto (R5, R6) |
| Tech-spec 13 | [`SPEC-13-FINAL-DISH-YIELD-TECH-SPEC.md`](./completed/SPEC-13-FINAL-DISH-YIELD-TECH-SPEC.md) | Backend | Concluída (2026-11-10) | Prato final com rendimento fixo de 1 prato (R7) |
| Tech-spec 14 | [`SPEC-14-FRONT-DISH-COMPOSITION-TECH-SPEC.md`](./completed/SPEC-14-FRONT-DISH-COMPOSITION-TECH-SPEC.md) | Frontend | Concluída (2026-11-10) | Prato sem campo de rendimento, ícone FC ↔ Qtd. líquida, régua nova (R7 a R9) |

## 6. Série do Painel, lote 1

Leituras e dados que o [Painel](../../docs/dashboard/ARQUITETURA.md) vai usar. Escritas e aprovadas em 2026-12-27. Ordem do lote: Tech-spec 24 → Sales 23 → Sales 24 (primeiras, porque o custo na venda só vale daqui para frente) → Inventory 66, Inventory 67 e Production 27, sem dependência entre si.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Tech-spec 24 | [`SPEC-24-DISH-FINANCIALS-CONTRACT-TECH-SPEC.md`](./completed/SPEC-24-DISH-FINANCIALS-CONTRACT-TECH-SPEC.md) | Backend | Concluída (2026-12-27) | Custo, preço, CMV % e selo dos pratos no `recipes/public.py` |

## 7. Série do Painel, lote 2

Leituras que o [Painel](../dashboard/README.md) precisa. Escritas e aprovadas pelo usuário em 2026-12-31. A ordem do lote está no índice do Painel.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Tech-spec 39 | [`SPEC-39-DISH-HEALTH-TECH-SPEC.md`](./completed/SPEC-39-DISH-HEALTH-TECH-SPEC.md) | Backend | Concluída (2026-12-31) | `dish_cmv`: CMV % e selo de qualquer custo e preço, com a régua da ficha |
