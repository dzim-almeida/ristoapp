# Inventory 51 — Opção "conta no CMV" nas telas de grupos de insumo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-14) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Inventory 50](./SPEC-50-GROUP-CMV-FLAG-INVENTORY.md), [Inventory 48](./SPEC-48-FRONT-ITEM-GROUPS-INVENTORY.md) (telas de grupos) |
| Bloqueia     | — |
| Referência   | [Acordo dos grupos CMV](../../../docs/stock-count/ACORDO-GRUPOS-CMV.md) decisões 179 e leves L1, L2 e L5, Revisão 1. **Sem frame:** o usuário dispensou a fase de design em 2026-12-13; a tela segue os padrões das telas de grupos de hoje (Inventory 48) |

> **Revisão 1 (2026-12-14) — implementação:** (a) "Limpar busca" do estado vazio da lista passou a "Limpar filtros" (com o filtro CMV na URL, o botão limpa os dois), e a descrição virou "Ajuste a busca ou os filtros."; (b) o teste de `groups.test.ts` que contava as colunas da tabela passou de 4 para 5; (c) o `useGroupCmv` devolve o resultado como dado (`{ ok, group | gone, notice }`) em vez de lançar, e a tela só anuncia; (d) com `404 GROUP_NOT_FOUND` o detalhe mostra o estado "Grupo não encontrado", com o caminho de volta, em vez de só o aviso. Textos de erro e do aviso em `constants.ts` e `utils.ts` (`groupCmvNotice`). Casos de teste 01 a 12 cobertos; o caso 01 está em `GroupsTable.test.ts` (novo). **Verificação no navegador:** ver a Revisão 1 da Stock-Count 37 (a série fecha lá).

---

## 1. Objetivo

Mostrar em cada grupo de insumo se ele **conta no CMV**, filtrar a lista por isso e deixar o admin marcar e desmarcar a opção no detalhe do grupo, inclusive no grupo de sistema Produção.

## 2. Escopo

**Dentro do escopo**
- Coluna "CMV" na lista de grupos, com selo; filtro "CMV" na barra de filtros, guardado na URL.
- No detalhe do grupo: selo ao lado do nome e o botão do admin "Tirar do CMV" / "Incluir no CMV", com confirmação ao tirar.
- Service, schema e composable da rota `PATCH /inventory/groups/{id}/cmv`.

**Fora do escopo**
- Contagem completa e rotina: [Stock-Count 37](../../stock-count/completed/SPEC-37-FRONT-COUNT-KIND-STOCK-COUNT.md).
- Histórico de auditoria do grupo: o frontend não mostra a auditoria de grupo hoje (conferido: `ItemHistoryList` é do insumo). Nada a fazer.
- Ação no menu da linha da lista: a mudança fica só no detalhe, que já tem confirmação e aviso (D2).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/inventory/schemas/group.schema.ts` | alterar | `counts_in_cmv` em `groupSchema` (o detalhe herda) |
| `frontend/src/features/inventory/schemas/group-filters.schema.ts` | alterar | Parâmetro `cmv` (`sim` · `nao`) na URL |
| `frontend/src/features/inventory/types.ts` | alterar | `GroupFilters.cmv: 'all' \| 'yes' \| 'no'` |
| `frontend/src/features/inventory/service.ts` | alterar | `toGroupParams` com `counts_in_cmv`; `setGroupCmv(groupId, value)` |
| `frontend/src/features/inventory/composables/useGroupFilters.ts` | alterar | `setCmv` |
| `frontend/src/features/inventory/composables/useGroupCmv.ts` | criar | Mutação da opção (§8.2) |
| `frontend/src/features/inventory/components/GroupFilters.vue` | alterar | `BaseSelect` "CMV" |
| `frontend/src/features/inventory/components/GroupsTable.vue` | alterar | Coluna "CMV" com `CmvBadge` |
| `frontend/src/features/inventory/components/CmvBadge.vue` | criar | Selo "Conta no CMV" / "Fora do CMV" |
| `frontend/src/features/inventory/views/GroupsView.vue` | alterar | Repassa o filtro |
| `frontend/src/features/inventory/views/GroupDetailView.vue` | alterar | Selo, botão e confirmação (§8.3) |
| `frontend/src/features/inventory/README.md` | alterar | `useGroupCmv` e `CmvBadge` nas tabelas |
| Testes ao lado (`*.test.ts`) e fixtures de grupo dos testes de hoje | alterar | `counts_in_cmv` nas fixtures (o schema passa a exigir) |

Conferido no código (2026-12-13):
- `groupSchema` é usado pela lista, pelo detalhe, pelas opções do filtro da Visão Geral (`listGroupFilterOptions`) e pelas respostas de criar e renomear: com o campo obrigatório, toda fixture de grupo nos testes precisa dele (`GroupsView.test.ts`, `GroupDetailView.test.ts`, `groups.test.ts`, `GroupFilterSelect.test.ts`, `useGroupActions.test.ts` e stories).
- O detalhe trava toda escrita no grupo de sistema por `canWrite = isAdmin && !isSystem`; o botão novo usa só `isAdmin` (Inventory 50 D2).
- `BaseBadge` tem os tons `success` e `neutral`; `BaseConfirmDialog` e o aviso flutuante (`actions.notice`) já existem no detalhe.

## 4. Inventário (sem Figma)

Sem frame. A tela segue os componentes e o layout de hoje das telas de grupos; os textos abaixo são a proposta desta spec.

## 5. Contrato consumido

| Rota | Uso |
|------|-----|
| `GET /inventory/groups?counts_in_cmv=true\|false` | Lista filtrada; `counts_in_cmv` em cada grupo |
| `GET /inventory/groups/{id}` | `counts_in_cmv` no detalhe |
| `PATCH /inventory/groups/{id}/cmv` `{counts_in_cmv}` | Marcar e desmarcar (admin) |

| Código | Tela |
|--------|------|
| `GROUP_NOT_FOUND` (`404`) | Aviso "Este grupo não existe mais." e volta à lista (padrão de hoje, `GROUP_GONE_NOTICE`) |
| `FORBIDDEN_ROLE` (`403`) | Aviso "Você não pode fazer esta ação." |
| Rede ou outro | Aviso "Não foi possível salvar. Tente novamente." |

## 6. Schemas

```ts
export const groupSchema = z.object({
  // ...fields of today
  counts_in_cmv: z.boolean(),
})
```

URL da lista: `cmv=sim` → `counts_in_cmv=true`; `cmv=nao` → `false`; ausente ou outro valor → todos.

## 7. Dados

```ts
async setGroupCmv(groupId: string, countsInCmv: boolean): Promise<Group> {
  const { data } = await http.patch<unknown>(`${groupUrl(groupId)}/cmv`, { counts_in_cmv: countsInCmv })
  return groupEnvelope.parse(data).data
}
```

`useGroupCmv` invalida as chaves de grupos do inventory (lista, detalhe, opções e filtro da Visão Geral) depois do sucesso.

## 8. Componentes e telas

### 8.1. Lista (`GroupsView`, `GroupsTable`, `GroupFilters`)
- Coluna **"CMV"** depois do nome: `CmvBadge`.
  - Marcado: `BaseBadge tone="success"`, ícone `Calculator`, "Conta no CMV".
  - Desmarcado: `BaseBadge tone="neutral"`, ícone `CircleSlash`, "Fora do CMV".
- No celular (cartões da tabela, como hoje), o selo vai abaixo do nome.
- Filtro **"CMV"** (`BaseSelect`, no slot padrão do `BaseFilterBar`): "Todos", "Conta no CMV", "Fora do CMV". Mudar o filtro volta à página 1. "Limpar filtros" limpa também o CMV.
- Vazio com filtro: o estado vazio de busca de hoje ("Nenhum grupo encontrado").

### 8.2. `useGroupCmv`
`set(group, value)`: chama o service, devolve o grupo atualizado e o aviso: "{grupo} agora conta no CMV." ou "{grupo} saiu do CMV.". Erros pelo §5.

### 8.3. Detalhe (`GroupDetailView`)
- `CmvBadge` ao lado do nome, no `h1`, depois do selo "Sistema".
- Abaixo da descrição, uma linha de ajuda: marcado, "Os insumos deste grupo entram na contagem completa, no fechamento e no CMV."; desmarcado, "Os insumos deste grupo continuam no estoque, mas ficam fora da contagem completa, do fechamento e do CMV."
- **Admin**, em qualquer grupo (inclusive o Produção), nas ações do cabeçalho antes de "Renomear Grupo":
  - marcado: botão secundário **"Tirar do CMV"** → `BaseConfirmDialog`:
    - título "Tirar {grupo} do CMV?"
    - texto "Os insumos deste grupo saem da contagem completa, do fechamento e do CMV a partir de agora. Eles continuam no estoque e as baixas continuam normais. Ciclos já fechados não mudam."
    - botões "Tirar do CMV" (perigo) e "Cancelar".
  - desmarcado: botão secundário **"Incluir no CMV"**, sem confirmação.
- No grupo Produção, "Renomear Grupo" e "Adicionar Categoria" continuam escondidos; só o botão do CMV aparece.
- Estoquista e cozinheiro: só o selo e a linha de ajuda.
- Durante a mutação, o botão fica em `loading`; o aviso flutuante mostra o resultado.

## 9. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Sem frame: componentes e layout das telas de grupos de hoje; textos desta spec | O usuário dispensou o design (2026-12-13) |
| D2 | A mudança fica só no detalhe; a lista só mostra e filtra | Tirar do CMV pede confirmação e explicação; a linha da lista do Produção nem tem menu |
| D3 | Confirmação só ao tirar; incluir é direto | Tirar muda o que a contagem e o CMV cobrem; incluir volta ao padrão (L1) |
| D4 | Filtro na URL (`cmv`), como a busca | Mesmo padrão da lista (Inventory 48 §6.3) |

## 10. Critérios de aceite

- [ ] Lista com a coluna CMV e o filtro, guardado na URL (casos 01 a 05).
- [ ] Admin tira (com confirmação) e inclui, inclusive no Produção; outros papéis só veem (casos 06 a 11).
- [ ] Erros com os textos do §5 (caso 12).
- [ ] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` sem erro.
- [ ] Verificação no navegador (skill `verify`) ao fim da série: lista, filtro, tirar e incluir.

## 11. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `GroupsTable.test.ts` (novo) | Grupo marcado e desmarcado | "Conta no CMV" e "Fora do CMV" |
| 02 | `GroupsView.test.ts` | Escolher "Fora do CMV" no filtro | `listGroups` com `cmv: 'no'`; URL `?cmv=nao`; página 1 |
| 03 | `schemas/group-schemas.test.ts` | `cmv=sim`, `nao`, `talvez`, ausente | `yes`, `no`, `all`, `all` |
| 04 | `service.test.ts` | `listGroups` com `cmv` `yes`/`no`/`all` | `counts_in_cmv=true`/`false`/ausente |
| 05 | `GroupsView.test.ts` | "Limpar filtros" | Filtro CMV volta a "Todos" |
| 06 | `GroupDetailView.test.ts` | Admin, grupo marcado, "Tirar do CMV" e confirmar | `setGroupCmv(id, false)`; aviso "{grupo} saiu do CMV." |
| 07 | `GroupDetailView.test.ts` | Cancelar a confirmação | Nenhuma chamada |
| 08 | `GroupDetailView.test.ts` | Admin, grupo desmarcado, "Incluir no CMV" | `setGroupCmv(id, true)` sem confirmação |
| 09 | `GroupDetailView.test.ts` | Admin no grupo Produção | Botão do CMV visível; renomear e adicionar categoria escondidos |
| 10 | `GroupDetailView.test.ts` | Estoquista | Selo e ajuda, sem botão |
| 11 | `GroupDetailView.test.ts` | Linha de ajuda marcado e desmarcado | Textos do §8.3 |
| 12 | `useGroupCmv.test.ts` | `404`, `403`, rede | Textos do §5 |
