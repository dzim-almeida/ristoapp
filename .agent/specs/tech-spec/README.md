# Specs das Fichas Técnicas (`tech-spec`) — RistoApp

Índice das specs do módulo de fichas técnicas (Fase 2): categorias de ficha, ficha e composição (BOM), sub-receita como insumo, custeio e painel. As decisões numeradas estão no [acordo](../../docs/tech-spec/ACORDO.md); o funcionamento do módulo, no [documento do módulo](../../docs/tech-spec/README.md). O código fica no módulo `recipes` do backend e na feature `recipes` do frontend (acordo, decisão 1).

**Como usar este índice:** encontre a spec na tabela abaixo e abra só ela. As specs são escritas em três lotes de revisão (acordo, decisão 34); a ordem de implementação está no [roteiro](./ROTEIRO-IMPLEMENTACAO.md).

---

## 1. Mapa das specs

A série cruza módulos: as specs do estoque ficam na pasta do `inventory` (acordo §5).

| Ordem | Lote | Spec | Arquivo | Camada | Situação | O que entrega |
|-------|------|------|---------|--------|----------|---------------|
| 1 | 1 | Inventory 11 | [`SPEC-11-ITEM-KIND-CORRECTION-FACTOR-INVENTORY.md`](../inventory/SPEC-11-ITEM-KIND-CORRECTION-FACTOR-INVENTORY.md) | Backend | Backlog (em revisão) | `kind` e FC padrão no insumo; filtro `kind` na lista e no resumo |
| 2 | 1 | Inventory 12 | [`SPEC-12-PUBLIC-CONTRACT-SUB-PRODUCT-INVENTORY.md`](../inventory/SPEC-12-PUBLIC-CONTRACT-SUB-PRODUCT-INVENTORY.md) | Backend | Backlog (em revisão) | `inventory/public.py`; criação e sincronização do sub-produto; travas; `ITEM_IN_USE` |
| 3 | 1 | Tech-spec 01 | [`SPEC-01-MODULE-CATEGORIES-TECH-SPEC.md`](./SPEC-01-MODULE-CATEGORIES-TECH-SPEC.md) | Backend | Backlog (em revisão) | Módulo `recipes` e categorias de ficha |
| 4 | 2 | Tech-spec 02 | _a escrever_ | Backend | — | Modelo da ficha e da composição, regras da árvore e motor de custeio na leitura |
| 5 | 2 | Tech-spec 03 | _a escrever_ | Backend | — | Cadastro, edição e status; sub-receita como insumo; código `REC-` |
| 6 | 2 | Tech-spec 04 | _a escrever_ | Backend | — | Lista com busca e filtros (categoria, tipo, status, saúde), cards do painel e custo teórico por insumo |
| 7 | 3 | Inventory 13 | _a escrever_ | Frontend | — | Telas do estoque: tipo, FC padrão, sub-produto travado, custo teórico |
| 8 | 3 | Tech-spec 05 | _a escrever_ | Frontend | — | Menu, rota e tela de Categorias de Ficha |
| 9 | 3 | Tech-spec 06 | _a escrever_ | Frontend | — | Painel de Fichas Técnicas |
| 10 | 3 | Tech-spec 07 | _a escrever_ | Frontend | — | Cadastro e edição do Prato Final |
| 11 | 3 | Tech-spec 08 | _a escrever_ | Frontend | — | Cadastro e edição da Sub-receita |

## 2. Dependências

```mermaid
flowchart LR
  I11["Inventory 11<br/>tipo e FC padrão"] --> I12["Inventory 12<br/>contrato público e sub-produto"]
  I12 --> T01["Tech-spec 01<br/>módulo e categorias"]
  I12 & T01 --> T02["Tech-spec 02<br/>ficha, árvore e custeio"]
  T02 --> T03["Tech-spec 03<br/>cadastro e sub-receita"]
  T03 --> T04["Tech-spec 04<br/>lista e painel"]
  I12 & T04 --> I13["Inventory 13<br/>telas do estoque"]
  T01 --> T05["Tech-spec 05<br/>categorias (tela)"]
  T04 & T05 --> T06["Tech-spec 06<br/>painel (tela)"]
  T06 --> T07["Tech-spec 07<br/>Prato Final (tela)"]
  T07 --> T08["Tech-spec 08<br/>Sub-receita (tela)"]
```

## 3. Endpoints

Prefixo `/api/v1/recipes`, todos com `Cache-Control: no-store`. Papéis pela decisão 31 do acordo. Os do lote 2 ganham a spec quando forem escritos (lista indicativa no acordo §4.2).

| Método e rota | Papéis | Spec |
|---------------|--------|------|
| `GET /categories` | todos | Tech-spec 01 |
| `GET /categories/options` | todos | Tech-spec 01 |
| `POST /categories` | admin | Tech-spec 01 |
| `POST /categories/suggested` | admin | Tech-spec 01 |
| `PATCH /categories/{category_id}` | admin | Tech-spec 01 |
| `PATCH /categories/{category_id}/status` | admin | Tech-spec 01 |
| `DELETE /categories/{category_id}` | admin | Tech-spec 01 |

Mudanças no estoque (`/api/v1/inventory`): acordo §4.1.

## 4. Referências

- [Acordo](../../docs/tech-spec/ACORDO.md): decisões 1 a 38, endpoints e erros (§4), mapeamento (§5), pendências (§6), fora do escopo (§7).
- [Documento do módulo](../../docs/tech-spec/README.md).
- PDF de contexto: [`docs/tech-spec/RistoApp — Fase 2 Módulo de Fichas Técnicas.pdf`](../../docs/tech-spec/RistoApp%20—%20Fase%202%20Módulo%20de%20Fichas%20Técnicas.pdf).
- Figma: [`docs/tech-spec/figma/LINKS.md`](../../docs/tech-spec/figma/LINKS.md).
