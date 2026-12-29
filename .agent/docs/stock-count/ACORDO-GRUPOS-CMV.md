# Acordo — grupos que contam no CMV

_Última atualização: 2026-12-13 (Revisão 1) · Status: **fechado** (lotes 1 e 2 e decisões leves L1 a L5 confirmados pelo usuário em 2026-12-13; Revisão 1 decidida por ele no mesmo dia). Specs de backend em escrita (fase 2 da skill `series`). Não implementado._

> **Revisão 1 (2026-12-13) — os grupos são os do inventory, decidida pelo usuário:** "grupo" neste acordo é o **grupo de insumo do inventory** (`inventory_groups`, [ADR-003 do inventory](../inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md), que no §2.6 já deixava "Entra no CMV" para uma série própria), e não o grupo de contagem (`stock_count_groups`). Respostas do usuário: (R1) só os grupos do inventory ganham a opção, inclusive o grupo de sistema Produção; os grupos das fichas (Pratos e Produção) não; (R2) os grupos de contagem ficam como estão nesta série e são **removidos na série seguinte**, com acordo e ADR próprios; (R3) os grupos começam **marcados**. Revistas no texto: 179, 180, 181 e 182 (**corrigido**) e L1 (**corrigido**). Os fatos F1, F2 e F6 descrevem o grupo de contagem e valem só como histórico; os novos fatos são F7 a F9.

> **Revisão 2 (2026-12-15) — pendência R2 e ordem da §5, decididas pelo usuário:** (a) a remoção dos grupos de contagem (R2) é tratada no [acordo da remodelagem da contagem](./ACORDO-REMODELAGEM-CONTAGEM.md), decisão 185: nesta série saem de uso as telas e as rotas dos grupos de contagem, e só as tabelas ficam no banco (resposta do usuário ao D5, 2026-12-15); (b) o design é **dispensado** pelo usuário (decisão 203 do acordo da remodelagem), e a ordem da §5 passa a ser só backend e depois frontend, sem sessão de Figma. Nenhuma outra parte deste acordo muda.

Cada grupo de insumo do inventory ganha a opção **"conta no CMV"** (sim ou não). Quando uma contagem completa é aberta, ela já traz os insumos dos grupos que contam no CMV, sem o usuário escolher grupo por grupo. A flag também define o que entra no fechamento de ciclo e no CMV.

**Numeração:** começa na **179**, depois da 178 do [acordo da contagem e da etiqueta](./ACORDO-CONTAGEM-E-ETIQUETA.md). **Origem:** `[U]` respondida pelo usuário em 2026-12-13; `[U*]` resposta do usuário que aceitou a recomendação e corrigiu a resposta anterior do lote 1; `[P]` proposta deste rascunho; as que ficaram (183 e L1 a L5) foram confirmadas pelo usuário em 2026-12-13.

---

## 1. Contexto

### 1.1. Como funciona hoje (fatos do código)

| # | Fato | Fonte |
|---|------|-------|
| F1 | Grupo é lista ordenada e reutilizável de insumos, sem código. Só o admin escreve | [Stock-Count 02](../../specs/stock-count/completed/SPEC-02-GROUPS-STOCK-COUNT.md) |
| F2 | Um insumo pode estar em vários grupos (decisão 16). O banco só impede o mesmo insumo repetido no mesmo grupo (`uq_stock_count_group_items_group_item`) | `backend/src/modules/stock_count/database/model/groups.py` |
| F3 | "Contagem completa" = todos os insumos contáveis: ativos e inativos com saldo (decisões 115 e 150). `scope="all"` e a rotina "Todos os insumos" (decisão 136) usam essa lista | `backend/src/modules/stock_count/services/composition.py` (`_of_all`, `compose_routine`) |
| F4 | Fechar o ciclo exige que a contagem cubra **todos** os insumos contáveis (decisão 142). Insumo sem medição no fechamento deixa o ciclo incompleto (decisão 145) | `services/composition.py` (`covers_all_ids`), `services/closings.py` |
| F5 | O CMV de cada ciclo soma **todos** os insumos com movimento, item a item, entre dois fechamentos | `services/cmv.py` (`build_cycles`, `ItemCycle`) |
| F6 | A medição já é organizada por grupo: a contagem guarda os grupos congelados (`FrozenGroup`) e a tela da medição abre por grupo (`MeasureView.vue`, rota com `groupId`). Um insumo sem grupo cai numa lista única, sem grupo (D9) | `services/composition.py` (`FrozenGroup`), `frontend/src/features/stock-count/views/MeasureView.vue` |
| F7 | Todo insumo tem exatamente um grupo do inventory (`group_id NOT NULL`); até 10 grupos por empresa; o grupo de sistema Produção (`is_system`) guarda os insumos produzidos e recusa renomear e excluir (`GROUP_SYSTEM_LOCKED`). Grupo não se inativa; só se exclui sem insumos | `backend/src/modules/inventory/database/model.py` (`InventoryGroup`, `InventoryItem.group_id`), `services/groups.py` (`_get_editable`) |
| F8 | Os grupos das fichas são dois, fixos (Pratos e Produção), e agrupam categorias de ficha, não insumos | `backend/src/modules/recipes/database/model.py` (`RecipeGroup`, `RecipeCategoryGroup`) |
| F9 | A contagem lê o estoque só pelo `public.py` do inventory; a contagem completa de hoje vem de `list_countable_item_ids` | `stock_count/services/composition.py`, `inventory/services/count_reads.py` |

### 1.2. O que o usuário decidiu (2026-12-13)

| Tema | Decisão | Origem |
|------|---------|--------|
| Opção por grupo | Cada grupo tem "conta no CMV" | `[U]` |
| O que é "contagem completa" | Insumos dos grupos CMV | `[U]` |
| Alcance da flag | Inicialmente "só a composição". Depois, com o conflito C1 à vista, o usuário escolheu a opção A: a flag vale também para ciclo e CMV | `[U*]` |
| Insumo em grupos | Inicialmente "um insumo nunca está em dois grupos". Com o conflito C2 à vista, o usuário escolheu a opção A: um grupo por insumo, no banco | `[U*]` |

---

## 2. Decisões aceitas

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 179 | **(corrigido)** Cada grupo de insumo do inventory (`inventory_groups`, inclusive o grupo de sistema Produção) tem a opção "conta no CMV", sim ou não, editada pelo admin. Os grupos das fichas e os grupos de contagem não têm a opção | `[U]`; corrigido pela Revisão 1 (R1) | — |
| 180 | "Contagem completa" passa a ser a contagem dos insumos dos grupos **do inventory** que contam no CMV, e não mais de todos os insumos contáveis | `[U]` | Revisa a **115** (a completa deixa de ser "todos os insumos") |
| 181 | A flag vale para o **fechamento de ciclo e o CMV**: insumo de grupo do inventory que não conta no CMV fica fora do fechamento e do cálculo do CMV. Uma contagem completa de grupos CMV fecha ciclo. Insumo CMV sem medição no fechamento segue a 145 | `[U*]` (recomendação A, corrige o alcance do lote 1) | Revisa a **142**, a **145** e a **150** (contagem completa e insumos inativos com saldo: só os CMV) e o [ADR-003](./adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) |
| 182 | **(corrigido)** Um insumo está em **exatamente um grupo** do inventory. Já é garantido pelo modelo (`inventory_items.group_id NOT NULL`, Inventory 47): sem constraint nova nem migração com recusa. A decisão 16 (grupos de contagem) não muda nesta série | `[U*]`; corrigido pela Revisão 1 | — (antes revisava a 16) |
| 183 | Insumo fora de grupo CMV continua no estoque: as baixas e movimentos dele acontecem normalmente. Só o **valor no CMV** e o fechamento o deixam de fora | `[P]`, decorrência de 181; confirmada pelo usuário em L4 (2026-12-13) | — |

## 3. Decisões leves (confirmadas pelo usuário em bloco, 2026-12-13)

| # | Decisão | Recomendação | Motivo |
|---|---------|--------------|--------|
| L1 | **(corrigido)** Grupos existentes e novos começam com "conta no CMV" **marcado** | Sim (Revisão 1, R3) | Todo insumo tem grupo: marcado, a contagem completa, o fechamento e o CMV ficam iguais aos de hoje até o admin desmarcar um grupo |
| L2 | "Conta no CMV" aparece na lista e no formulário do grupo, e a lista de grupos filtra por ele | Sim | Sem isso o admin não vê quais grupos contam |
| L3 | Ao salvar um grupo com "conta no CMV", os insumos dele entram na próxima contagem completa; a contagem completa sem nenhum grupo CMV é **recusada** com mensagem própria | Sim | Evita contagem vazia que fecharia ciclo sem medir nada |
| L4 | Confirmar a 183: o insumo fora do CMV continua baixando do estoque; só some do CMV | Sim | É o sentido de "conta no CMV"; o contrário mudaria o saldo e não só o CMV |
| L5 | Mudar um insumo de grupo, ou tirar a flag de um grupo, não reabre ciclo fechado | Sim | Ciclo fechado é histórico (ADR-003); a mudança vale para o próximo fechamento |

---

## 4. Pendências

- ~~Confirmar L1 a L5~~: confirmadas em bloco pelo usuário em 2026-12-13; status "fechado".
- Depois do acordo: specs de backend (skill `spec`), depois o design (sessão separada), depois as specs de frontend. As sessões de implementação só são abertas com as specs aprovadas (skill `series`, fases 2 a 5).
- Revisões registradas em 2026-12-13: Revisão 11 do [acordo da contagem e da etiqueta](./ACORDO-CONTAGEM-E-ETIQUETA.md) (115, 136, 142, 145 e 150) e Revisão 1 da [ADR-003](./adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md). A decisão 16 não muda nesta série (Revisão 1).
- ~~Migração da 182 com dados reais~~: sem objeto depois da Revisão 1 (o grupo do inventory já é único por insumo).
- **Série seguinte (R2):** remover os grupos de contagem (`stock_count_groups`, rotinas e contagem avulsa por grupo, telas), com acordo e ADR próprios do `stock-count`. _(Revisão 2, 2026-12-15: tratada no [acordo da remodelagem](./ACORDO-REMODELAGEM-CONTAGEM.md), decisão 185. Nesta série saem as telas e as rotas dos grupos de contagem; as tabelas ficam.)_

## 5. Ordem das specs (sem roteiro, que fica em espera até o design)

1. **[Inventory 50](../../specs/inventory/completed/SPEC-50-GROUP-CMV-FLAG-INVENTORY.md) (backend):** opção "conta no CMV" no grupo de insumo (179, L1, L2), filtro, auditoria e a leitura pública dos insumos CMV para a contagem.
2. **[Stock-Count 35](../../specs/stock-count/completed/SPEC-35-CMV-COMPLETE-COUNT-STOCK-COUNT.md) (backend):** contagem completa pelos grupos CMV (180, L3).
3. **[Stock-Count 36](../../specs/stock-count/completed/SPEC-36-CMV-CLOSING-CYCLES-STOCK-COUNT.md) (backend):** fechamento de ciclo e CMV pela flag (181, 183, L4, L5).
4. **Frontend (sem design, Revisão 2 de 2026-12-15):** opção na lista e no detalhe do grupo de insumo, filtro, e a abertura da contagem completa.
