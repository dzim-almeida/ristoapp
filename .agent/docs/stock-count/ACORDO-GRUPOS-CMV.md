# Acordo — grupos que contam no CMV

_Última atualização: 2026-12-13 · Status: **lotes críticos fechados** (lotes 1 e 2 respondidos pelo usuário em 2026-12-13); **decisões leves L1 a L5 aguardam confirmação** para o status virar "fechado". Não implementado._

Cada grupo ganha a opção **"conta no CMV"** (sim ou não). Quando uma contagem completa é aberta, ela já traz os insumos dos grupos que contam no CMV, sem o usuário escolher grupo por grupo. A flag também define o que entra no fechamento de ciclo e no CMV.

**Numeração:** começa na **179**, depois da 178 do [acordo da contagem e da etiqueta](./ACORDO-CONTAGEM-E-ETIQUETA.md). **Origem:** `[U]` respondida pelo usuário em 2026-12-13; `[U*]` resposta do usuário que aceitou a recomendação e corrigiu a resposta anterior do lote 1; `[P]` proposta deste rascunho, ainda não aceita.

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
| 179 | Cada grupo tem a opção "conta no CMV", sim ou não, editada pelo admin | `[U]` | — |
| 180 | "Contagem completa" passa a ser a contagem dos insumos dos grupos que contam no CMV, e não mais de todos os insumos contáveis | `[U]` | Revisa a **115** (a completa deixa de ser "todos os insumos") |
| 181 | A flag vale para o **fechamento de ciclo e o CMV**: insumo sem grupo CMV fica fora do fechamento e do cálculo do CMV. Uma contagem completa de grupos CMV fecha ciclo. Insumo CMV sem medição no fechamento segue a 145 | `[U*]` (recomendação A, corrige o alcance do lote 1) | Revisa a **142**, a **145** e a **150** (contagem completa e insumos inativos com saldo: só os CMV) e o [ADR-003](./adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) |
| 182 | Um insumo está em **no máximo um grupo** da empresa. O banco garante com constraint por empresa e insumo. A migração **recusa** se houver insumo em dois grupos, e a lista vai para o admin resolver antes de migrar | `[U*]` (recomendação A) | Revisa a **16** |
| 183 | Insumo fora de grupo CMV continua no estoque: as baixas e movimentos dele acontecem normalmente. Só o **valor no CMV** e o fechamento o deixam de fora | `[P]`, decorrência de 181 (assumida; a confirmar em L4) | — |

## 3. Decisões leves (a confirmar em bloco)

| # | Decisão | Recomendação | Motivo |
|---|---------|--------------|--------|
| L1 | Grupos existentes começam com "conta no CMV" **não** marcado | Sim | Não muda a contagem de ninguém; o admin marca os grupos que quiser |
| L2 | "Conta no CMV" aparece na lista e no formulário do grupo, e a lista de grupos filtra por ele | Sim | Sem isso o admin não vê quais grupos contam |
| L3 | Ao salvar um grupo com "conta no CMV", os insumos dele entram na próxima contagem completa; a contagem completa sem nenhum grupo CMV é **recusada** com mensagem própria | Sim | Evita contagem vazia que fecharia ciclo sem medir nada |
| L4 | Confirmar a 183: o insumo fora do CMV continua baixando do estoque; só some do CMV | Sim | É o sentido de "conta no CMV"; o contrário mudaria o saldo e não só o CMV |
| L5 | Mudar um insumo de grupo, ou tirar a flag de um grupo, não reabre ciclo fechado | Sim | Ciclo fechado é histórico (ADR-003); a mudança vale para o próximo fechamento |

---

## 4. Pendências

- Confirmar L1 a L5 em bloco ou as exceções. Só então o status vira "fechado".
- Depois do acordo: specs de backend (skill `spec`), depois o design (sessão separada), depois as specs de frontend. As sessões de implementação só são abertas com as specs aprovadas (skill `series`, fases 2 a 5).
- Revisões a registrar quando as specs forem escritas: 115, 142, 145, 150 e 16 (no acordo da contagem e da etiqueta), e nota no ADR-003.
- A migração da 182 depende de dados reais: antes de aplicar em produção, confirmar com o cliente quantos insumos estão em dois grupos.

## 5. Ordem das specs (preliminar, sem roteiro)

1. **Stock-Count (backend):** campo "conta no CMV" no grupo, lista e filtro; constraint de um grupo por insumo com migração e a regra de recusa (182); composição da contagem completa pela flag (180). Migração de banco: trilha completa.
2. **Stock-Count (backend):** fechamento de ciclo e CMV filtrados pela flag (181, 183), com as revisões da 142, 145 e 150 e do ADR-003.
3. **Stock-Count (frontend):** opção no formulário e na lista de grupos, filtro, e a abertura da contagem completa.

A ordem final sai com a confirmação de L1 a L5.
