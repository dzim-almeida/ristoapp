# Stock-Count 08 — Grupos de insumos: lista, criar e editar

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-26) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 02](./SPEC-02-GROUPS-STOCK-COUNT.md) (backend, Revisão 1), [Stock-Count 07](./SPEC-07-FRONT-BASE-OVERVIEW-STOCK-COUNT.md) |
| Bloqueia     | [Stock-Count 09](./SPEC-09-FRONT-ROUTINES-AD-HOC-STOCK-COUNT.md) (o seletor de grupos e "Criar novo grupo") |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO.md) decisões 13, 15, 16, 36; Figma "3 · Grupos de Insumos — Lista" (`1080:2`), "5-1 · Menu Ações" (`1092:12`), "4 · Grupo — Criar" (`1086:2`), "4-1 · Adicionar insumos" (`1086:451`), "4-2 · Criar · Lista vazia" (`1088:564`), "5 · Grupo — Editar" (`1088:2`), "10 · Estados — Grupos" (`1099:140`), "11 · Estados — Formulários" (`1100:2`, parte do grupo), "13 · Anotações" (`1101:2`), em `figma/LINKS.md` (arquivo removido); skill `design` |

> **Revisão (2026-12-21):** telas removidas na [Stock-Count 54](./SPEC-54-FRONT-OVERVIEW-NO-ROUTINES-STOCK-COUNT.md) — as telas de grupos de contagem (lista, criar e editar), com os componentes, composables e schemas delas.

---

## 1. Objetivo

As três telas dos **grupos de insumos**: **Lista** `/contagem/grupos` (busca, filtros de categoria e situação, tabela com insumos, rotinas vinculadas e data da alteração, menu por linha); **Criar** `/contagem/grupos/novo` e **Editar** `/contagem/grupos/:groupId` (nome, descrição, lista **ordenada** de insumos por arrastar ou setas, diálogo de seleção em lote, bloqueio de insumo inativo e erros de campo).

## 2. Escopo

**Dentro:** as três rotas, views, componentes, service de grupos e de busca de insumos, composables, schemas de formulário, testes e README; o retorno opcional `?retorno=` da criação (usado pela 09 para "Criar novo grupo" sem perder o formulário da rotina, §5).

**Fora:** o seletor de grupos da rotina (09); exclusão de grupo (só se inativa, 02); trilha de auditoria do grupo (só "Última alteração por X"); tablet e celular só descritos no frame 13 (implementados pelas regras do §3).

## 3. Inventário do Figma

| Tela | Texto exato |
|------|-------------|
| **Lista (`1080:2`)** | Breadcrumb "Início › Contagem › Grupos de Insumos"; "Voltar para Contagem"; título "Grupos de Insumos"; botão primário "Novo grupo"; subtítulo "Agrupe insumos por local ou tipo e defina a ordem em que serão contados."; busca "Buscar por nome, descrição ou insumo..."; selects "Todas as categorias" e "Todas as situações"; colunas GRUPO · INSUMOS · ROTINAS VINCULADAS · ALTERADO EM · SITUAÇÃO · (menu); linha: nome e descrição abaixo, número de insumos, nomes das rotinas ou "Sem rotina", data ("12/11/2026"), selo "Ativo" ou "Inativo" (linha apagada); rodapé "Exibindo 1 a 6 de 6 grupos" |
| **Menu da linha (`1092:12`)** | "Editar grupo" e "Inativar grupo" (ou "Reativar grupo"); dica "Grupos usados em contagens só podem ser inativados." |
| **Criar (`1086:2`)** | Breadcrumb "Início › Contagem › Grupos de Insumos › Criar grupo"; "Voltar para Grupos de Insumos"; título "Criar Grupo de Insumos"; subtítulo igual ao da lista; seção "Dados do grupo" · "Nome e descrição para identificar o grupo."; "Nome do grupo" (obrigatório); "Descrição" (opcional) com contador "67/1000"; aviso "Este grupo ainda não está em nenhuma rotina. O vínculo é definido no cadastro de cada rotina."; seção "Insumos do grupo" com "Adicionar insumos" e "Escolha os insumos e defina a ordem em que serão apresentados na contagem."; busca "Buscar na lista ordenada..."; "Remover todos"; cada linha: ordinal ("1º"), nome, "Bebidas · Garrafa", setas e remover; rodapé "3 insumos no grupo"; barra "Cancelar" · "3 insumos selecionados" · "Salvar grupo" |
| **Criar, lista vazia (`1088:564`)** | "Nenhum insumo no grupo" · "Adicione ao menos um insumo para poder salvar o grupo." · "Adicionar insumos"; a barra mostra "0 insumos selecionados" |
| **Adicionar insumos (`1086:451`)** | Diálogo "Adicionar insumos" · "Selecione os insumos ativos que entram em {nome do grupo}."; busca "Buscar por nome, categoria ou código..."; filtros "Categoria" e "Tipo" e "Limpar filtros"; caixa "Selecionar os 12 resultados" e contador "3 selecionados"; linha: caixa, nome, selo "Bruto", "Revenda" ou "Semi-preparado", "Bebidas · Garrafa"; o já presente desabilitado com "Já está no grupo"; rodapé "Os insumos entram no fim da lista; você ajusta a ordem depois." · "Cancelar" · "Adicionar 3 insumos" |
| **Editar (`1088:2`)** | Título "Editar Grupo de Insumos"; "Última alteração por Marcos Silva em 12/11/2026."; aviso "Rotinas vinculadas: Bebidas e Bar · Auditoria Matinal do Bar · O vínculo é definido no cadastro de cada rotina."; insumo inativo com texto vermelho "Insumo inativo: remova para salvar"; botão "Salvar alterações" |
| **Estados (`1099:140`, `1100:2`)** | Carregando: esqueleto da tabela, busca e filtros desabilitados. Vazio: "Nenhum grupo cadastrado" · "Agrupe insumos por local ou tipo para organizar a ordem da contagem." · "Novo grupo" (estoquista vê só o texto). Filtrado: "Nenhum grupo encontrado" · "Nenhum resultado para os filtros aplicados. Ajuste a busca ou limpe os filtros." · "Limpar filtros". Erro: "Não foi possível carregar os grupos" · "Verifique sua conexão e tente novamente. Se o problema continuar, avise o administrador." · "Tentar novamente". Formulário: "Já existe um grupo com este nome. Escolha outro nome." (no campo, vermelho); "Nenhum insumo no grupo" · "Adicione ao menos um insumo para salvar o grupo."; falha de rede: "Erro ao salvar" · "Não foi possível salvar. Verifique sua conexão e tente novamente." · "Tentar novamente" (formulário preenchido); carregando na edição: esqueleto, botões desabilitados |
| **Papéis e adaptação (`1101:2`)** | Admin: tudo. Estoquista: lista em leitura (sem "Novo grupo" e sem o menu); criar e editar o levam à Visão Geral. Tablet: a lista esconde "Rotinas vinculadas" e "Alterado em"; o diálogo ocupa 80% da largura. Celular: linhas viram cartões (nome, descrição, número de insumos e selo), busca fixa no topo; campos em coluna única; "Salvar" e "Cancelar" fixos no rodapé em largura total; diálogo em tela cheia; ordem **só pelas setas** |

**Divergências do desenho (registradas):** (a) a linha secundária do insumo é "Bebidas · Garrafa"; o insumo não guarda fardo padrão: a tela mostra **"categoria · unidade"** ("Bebidas · un"), a aprovar; (b) o frame só mostra "Inativar grupo"; "Editar grupo" e "Reativar grupo" vêm da anotação do frame 13; (c) o breadcrumb do desenho traz o nome do grupo; o título é estático (07, D2): "Início › Contagem › Grupos de Insumos › Editar Grupo", com o nome no título da página; (d) "Selecionar os 12 resultados" vale para os resultados carregados (até 100); acima disso o diálogo avisa "Mostrando os 100 primeiros. Refine a busca." (§9.4).

## 4. Estrutura de arquivos

Tudo em `frontend/src/features/stock-count/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `route.ts` | alterar | Três filhas, `requireAdmin` em criar e editar (§5) |
| `service.ts` | alterar | Grupos e busca de insumos (§8) |
| `schemas/group.schema.ts`, `group-form.schema.ts`, `item-option.schema.ts` | criar | Zod das respostas de grupo, do formulário (§7) e do insumo da busca (`GET /inventory/items`) |
| `composables/useGroups.ts`, `useGroup.ts` | criar | Lista e um grupo |
| `composables/useGroupsFilters.ts` | criar | Filtros ↔ URL |
| `composables/useGroupForm.ts`, `useSaveGroup.ts` | criar | Formulário; criar e editar com tradução dos erros |
| `composables/useSetGroupStatus.ts` | criar | Inativar e reativar |
| `composables/useItemPicker.ts`, `useCategoryOptions.ts` | criar | Busca de insumos do diálogo; categorias |
| `components/GroupsTable.vue`, `GroupsFilters.vue`, `GroupActionsMenu.vue` | criar | Tabela e estados; busca e selects; menu de três pontos |
| `components/GroupFormFields.vue` | criar | Nome, descrição e aviso das rotinas |
| `components/OrderedItemsList.vue`, `AddItemsDialog.vue` | criar | Lista ordenada (arrastar, setas, remover, busca); diálogo em lote |
| `views/GroupsView.vue`, `GroupFormView.vue` | criar | Lista; criar e editar |
| `views/GroupsView.stories.ts`, `GroupFormView.stories.ts` | criar | Stories (caso 28) |
| `constants.ts`, `types.ts`, `fixtures.ts` | alterar | Tipo, limites, chaves de cache, tipos; grupos e insumos de exemplo |
| `README.md` | alterar | Linhas novas (`AGENT.md` §5) |
| (testes) | criar | Casos 01 a 30, ao lado de cada arquivo |

Reaproveitado: `GET /inventory/items` (`search`, `category_id`, `status` padrão `active`, `kind`, `is_resale`; devolve `id`, `name`, `sku`, `category`, `unit`, `kind`, `is_resale`, `is_active`; aberta a admin, estoquista e cozinheiro) consumida com **schema próprio**, sem importar do `inventory` (como `features/movements`); categorias de `GET /inventory/categories/options`. Não há biblioteca de arrastar e soltar (adicionar exigiria confirmação, `AGENT.md` §6.2): eventos nativos `dragstart`/`dragover`/`drop` mais setas, que são o único caminho no celular e no teclado. Componentes: `BaseTable`, `BaseFilterBar`, `BaseTableFooter`, `BaseDropdownMenu`, `BaseDialog` (tela cheia no celular), `BaseCheckbox`, `BaseTextarea` (`counter`), `BaseField`, `BaseInput`, `BaseSelect`, `BaseBadge`, `BaseEmptyState`, `BaseSkeleton`, `BaseAlert`, `BaseTooltip`. Formulários: TanStack Vue Form + zod, `validators: { onChange, onSubmit }`, mensagem só com `meta.isBlurred` ou após a tentativa de envio (`rules/frontend-architecture.md` §4).

## 5. Rota e navegação

Filhas de `contagem` (07 §5):

| Caminho | Nome | `meta.title` | Acesso |
|---------|------|--------------|--------|
| `grupos` | `contagem-grupos` | "Grupos de Insumos" | admin e estoquista (lista) |
| `grupos/novo` | `contagem-grupo-novo` | "Criar Grupo" | só admin (`requireAdmin`) |
| `grupos/:groupId` | `contagem-grupo-editar` | "Editar Grupo" | só admin (`requireAdmin`) |

`/contagem/grupos/novo?retorno=contagem-rotina-nova` volta à rotina em construção depois de salvar (D4; só vale o nome de rota da lista branca `RETURN_ROUTES`: `contagem-rotina-nova` e `contagem-rotina-editar`); sem `retorno`, "Cancelar" e "Salvar" voltam à lista. "Voltar para Contagem" → Visão Geral; "Voltar para Grupos de Insumos" → lista.

## 6. Contrato consumido

`GET /stock-count/groups`, `GET .../groups/{group_id}`, `POST .../groups`, `PATCH .../groups/{group_id}`, `PATCH .../groups/{group_id}/status`; `GET /inventory/items` e `/inventory/categories/options`.

| Código | Onde | Mensagem na tela |
|--------|------|------------------|
| `GROUP_NAME_TAKEN` (409, `name`) | salvar | No campo Nome: "Já existe um grupo com este nome. Escolha outro nome." |
| `GROUP_ITEM_INACTIVE` (422, `item_ids`) | salvar | "Insumo inativo: remova {nome} para salvar." no insumo; o resto do formulário continua |
| `GROUP_ITEM_NOT_FOUND`, `GROUP_ITEM_DUPLICATED` (422) | salvar | Alerta vermelho no topo: "Algum insumo mudou ou saiu do estoque. Revise a lista." e a lista é recarregada do servidor |
| `GROUP_LIMIT_REACHED` (422) | salvar | Alerta vermelho: "Você chegou ao limite de 200 grupos. Inative ou reaproveite um existente." |
| `GROUP_NOT_FOUND` (404) | abrir e salvar | "Grupo não encontrado" (página, com "Voltar para Grupos de Insumos") |
| Rede / 5xx | salvar | Bloco "Erro ao salvar" do frame 11; formulário preenchido |
| `FORBIDDEN_ROLE` (403) | qualquer | A rota já barra; se chegar, a tela de "sem permissão" |

## 7. Schemas e tipos

Respostas: `GroupListOut` (`id`, `name`, `description`, `is_active`, `item_count`, `routines` `[{id, name}]`, `routine_count`, `last_changed_by_name`, `created_at`, `updated_at`), `GroupOut` (+ `active_item_count`, `items` com `item_id`, `position`, `name`, `sku`, `category`, `kind`, `unit`, `is_active`), `GroupOptionOut` (02 §5, R1).

Formulário (`group-form.schema.ts`): `name` (aparado, 2 a 120, obrigatório), `description` (opcional, até 1000, vazio vira `null`), `items` (`{ id, name, category, unit, isActive }`, 1 a 500, sem repetidos). A lista **não** pode ter insumo inativo ("Salvar" desabilitado e cada inativo mostra "Insumo inativo: remova para salvar"), igual ao servidor (decisão 36). Envio: `item_ids` na ordem da lista; na edição, só os campos que mudaram (`PATCH`).

## 8. Dados

`service.ts`: `listGroups(query)`, `getGroup(id)`, `createGroup(body)`, `updateGroup(id, body)`, `setGroupStatus(id, isActive)`, `searchItems(query)`, `listCategoryOptions()`. Lista: `search`, `category_id`, `status`, `page`, `page_size` (20). URL em português: `?busca=&categoria=<uuid>&situacao=ativo|inativo&pagina=` (padrão: todas as situações; o select "Todas as situações" tem "Ativos" e "Inativos"). Chaves `stockCountKeys.groups(query)` e `.group(id)`; salvar ou mudar a situação invalida `['stock-count']`. Busca do diálogo: `search`, `category_id`, `kind`, `is_resale`, `status=active`, `page_size=100`, após 300 ms de pausa e a partir de 2 letras (ou ao escolher um filtro).

## 9. Componentes

1. **`GroupsView.vue`:** cabeçalho com "Novo grupo" (só admin), filtros, tabela e rodapé; a linha abre a edição para o admin (para o estoquista não é clicável).
2. **`GroupsTable.vue`:** colunas do §3; rotinas ligadas por vírgula, até 3 e "+N" (com `routine_count`); "Sem rotina" com 0; data `dd/mm/aaaa` do `updated_at`; grupo inativo apagado (`rowMuted`); o estoquista não vê "Rotinas vinculadas" nem "Alterado em" e não tem a coluna do menu (D5). Rodapé "Exibindo X a Y de N grupos".
3. **`GroupActionsMenu.vue`** (`BaseDropdownMenu`, "Ações do grupo"): "Editar grupo" e "Inativar grupo" ou "Reativar grupo"; dica sob "Inativar grupo" (`BaseTooltip`). Inativar não pede confirmação; o grupo inativo continua na lista.
4. **`AddItemsDialog.vue`:** `BaseDialog` md (tela cheia no celular). Insumos já na lista desabilitados com "Já está no grupo"; "Selecionar os N resultados" marca os carregados que ainda não estão no grupo; "Adicionar N insumos" desabilitado com 0 e acrescenta **no fim**, na ordem de escolha. Mais de 100 resultados: "Mostrando os 100 primeiros. Refine a busca."; sem resultado: "Nenhum insumo ativo encontrado." Tipo: "Bruto" (`kind=raw`, `is_resale=false`), "Revenda" (`is_resale=true`), "Semi-preparado" (`kind=semi_prepared`).
5. **`OrderedItemsList.vue`:** ordinal, nome, "categoria · unidade", setas (`aria-label` "Mover {nome} para cima"), remover (`aria-label` "Remover {nome}"), alça de arrastar (só ponteiro fino; a nova posição é anunciada numa região `aria-live`); "Remover todos" pede confirmação (`BaseConfirmDialog`: "Remover todos os insumos do grupo?"); a busca "Buscar na lista ordenada..." só filtra o que se vê, sem mudar ordem nem posições (ordinais da lista inteira). Insumo inativo: texto vermelho e linha em destaque.
6. **`GroupFormView.vue`:** `useGroupForm`, faixa fixa no rodapé ("Cancelar" · "N insumos selecionados" · "Salvar grupo" ou "Salvar alterações", com `loading`); na edição, "Última alteração por {last_changed_by_name} em {data}." e o aviso das rotinas (nomes, ou o texto de grupo sem rotina); sair com alterações pede confirmação ("Descartar as alterações?" · "Continuar editando" · "Descartar").

## 10. Ações e erros

Sucesso: criar → lista (ou `retorno`) com "Grupo criado."; editar → lista com "Grupo atualizado."; inativar e reativar mostram "Grupo inativado." e "Grupo reativado.". `GROUP_ITEM_INACTIVE` marca aquele insumo. Erro de rede ao salvar: bloco do frame 11 com "Tentar novamente". `404` na edição: página "Grupo não encontrado".

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Lista única ordenada com diálogo de seleção em lote | Decisão do usuário em 2026-11-25 (telas de duas colunas apagadas do Figma) |
| D2 | Ordem por arrastar nativo e por setas, sem biblioteca | Sem dependência nova; setas são o caminho de teclado e de celular |
| D3 | A tela bloqueia salvar com insumo inativo, igual ao servidor | Decisão 36 do acordo |
| D4 | "Criar novo grupo" da rotina volta por `?retorno=` com lista branca de rotas | O formulário da rotina fica em memória (09); destino livre seria redirecionamento aberto |
| D5 | O estoquista vê a lista sem "Rotinas vinculadas" e "Alterado em" | Frame 13: informação de gestão |
| D6 | Inativar sem confirmação, "Remover todos" com confirmação | Inativar se desfaz em um clique; remover tudo desfaz o trabalho de ordenar |
| D7 | Segunda linha do insumo é "categoria · unidade" | O insumo não guarda fardo padrão |
| D8 | O filtro de categoria considera só insumos ativos | É o que o servidor faz (02 D8) |

## 12. Ajustes em outras specs e regras

- **Stock-Count 07:** "Gerenciar grupos" passa a apontar para `contagem-grupos`. **Stock-Count 09:** o seletor de grupos e "Criar novo grupo" usam `GroupOptionOut` e o `?retorno=`.
- `AGENT.md` §1, `CODEMAP.md` e README de código: ao concluir a série. Nenhum teste existente quebra.

## 13. Critérios de aceite

- [x] O admin lista, filtra por categoria e situação, cria, edita, reordena (arrastar e setas), inativa e reativa grupos; o estoquista só lê e as rotas de escrita o levam à Visão Geral.
- [x] O diálogo adiciona insumos em lote, marca o que já está no grupo e informa o limite de 100 resultados.
- [x] Insumo inativo na lista bloqueia o salvar com "Insumo inativo: remova para salvar".
- [x] Erros de campo e de rede iguais ao frame 11; nada é perdido numa falha.
- [x] `vue-tsc`, lint e `npm run test` inteiros verdes; `axe` sem violações; verificação visual (skill `design`) contra os frames em 1440, 768 e 390 px.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `schemas/group.schema.test.ts` | Respostas das fixtures; campo faltando | Passam; a faltando é rejeitada |
| 02 | `schemas/group-form.schema.test.ts` | Nome vazio, 1 letra, 121 letras; descrição de 1001; lista vazia; 501 insumos; insumo repetido | Cada um recusado com a mensagem do frame |
| 03 | `schemas/group-form.schema.test.ts` | Lista com insumo inativo | Inválido: "Insumo inativo: remova para salvar" |
| 04 | `service.test.ts` | `listGroups` com filtros; `searchItems` | `search`, `category_id`, `status`, `page`, `page_size=20`; `kind`, `is_resale`, `status=active`, `page_size=100` |
| 05 | `composables/useGroupsFilters.test.ts` | `?busca=&categoria=&situacao=inativo&pagina=2`; valor inválido | Lidos; inválido cai no padrão; ida e volta |
| 06 | `components/GroupsTable.test.ts` | Linhas das fixtures | Nome e descrição, insumos, rotinas ("Sem rotina", "A, B, +1"), data, selo; inativa apagada |
| 07 | `components/GroupsTable.test.ts` | Estoquista | Sem as colunas "Rotinas vinculadas" e "Alterado em" e sem o menu |
| 08 | `components/GroupsTable.test.ts` | Vazio, vazio filtrado e erro | Os textos e botões do frame 10 |
| 09 | `components/GroupActionsMenu.test.ts` | Grupo ativo e inativo | "Inativar grupo" com a dica; "Reativar grupo"; "Editar grupo" |
| 10 | `composables/useSetGroupStatus.test.ts` | Inativar e reativar | `PATCH /status`; invalida `['stock-count']`; aviso certo |
| 11 | `components/OrderedItemsList.test.ts` | Seta para baixo no 1º | Ordem muda e os ordinais seguem |
| 12 | `components/OrderedItemsList.test.ts` | Arrastar o 3º para o 1º (eventos `dragstart`, `dragover`, `drop`) | Vira o 1º; o leitor de tela recebe a nova posição |
| 13 | `components/OrderedItemsList.test.ts` | Remover um; "Remover todos" | Sai; pede confirmação e esvazia |
| 14 | `components/OrderedItemsList.test.ts` | Buscar "cola" | Só filtra o que se vê; os ordinais são os originais |
| 15 | `components/OrderedItemsList.test.ts` | Insumo inativo | Linha em destaque e o texto vermelho |
| 16 | `components/AddItemsDialog.test.ts` | Abrir, buscar, marcar dois, "Adicionar 2 insumos" | Emite os dois, na ordem de escolha; entram no fim da lista |
| 17 | `components/AddItemsDialog.test.ts` | Insumo já no grupo | Desabilitado com "Já está no grupo" |
| 18 | `components/AddItemsDialog.test.ts` | "Selecionar os N resultados" | Marca só os que ainda não estão no grupo |
| 19 | `components/AddItemsDialog.test.ts` | Filtros Tipo e Categoria | Parâmetros `kind`, `is_resale` e `category_id` certos; "Limpar filtros" os zera |
| 20 | `components/AddItemsDialog.test.ts` | 100 resultados e mais | O aviso "Mostrando os 100 primeiros. Refine a busca." |
| 21 | `composables/useSaveGroup.test.ts` | Criar com sucesso | `POST` com `item_ids` na ordem; vai à lista; aviso "Grupo criado." |
| 22 | `composables/useSaveGroup.test.ts` | Editar só o nome | `PATCH` só com `name`; "Grupo atualizado." |
| 23 | `composables/useSaveGroup.test.ts` | `GROUP_NAME_TAKEN`; `GROUP_ITEM_INACTIVE`; `GROUP_LIMIT_REACHED`; rede | Erro no campo; no insumo; alerta; bloco "Erro ao salvar" com o formulário intacto |
| 24 | `composables/useSaveGroup.test.ts` | Criar com `?retorno=contagem-rotina-nova`; com um valor fora da lista | Volta à rotina; o valor inválido é ignorado e vai à lista |
| 25 | `views/GroupFormView.test.ts` | Salvar com lista vazia | O bloco "Nenhum insumo no grupo" e o botão desabilitado |
| 26 | `views/GroupFormView.test.ts` | Sair com alterações | Pede "Descartar as alterações?" |
| 27 | `views/GroupFormView.test.ts` | Edição de grupo inexistente | "Grupo não encontrado" |
| 28 | stories | "Lista", "Vazio", "Erro", "Criar", "Editar com insumo inativo", "Diálogo" | `axe` sem violações |
| 29 | `route.test.ts` | Estoquista abre `/contagem/grupos/novo` e `/contagem/grupos/:id` | Redireciona à Visão Geral; abre `/contagem/grupos` |
| 30 | `views/GroupsView.test.ts` | Estoquista | Sem "Novo grupo"; linha sem ação |

> **Revisão 1 (2026-11-26), na implementação:**
> - **Contrato real:** `GROUP_ITEM_INACTIVE` traz só o nome do insumo na mensagem ("Insumo inativo: remova {nome} para salvar."), sem o id: a tela marca o insumo da lista com esse nome. `GroupItemOut.category` é o nome da categoria (texto). A busca de insumos usa `GET /inventory/items` com schema próprio (`item-option.schema.ts`).
> - **`?retorno=`:** `contagem-rotina-nova` volta com `state.createdGroupId`; `contagem-rotina-editar` precisa do id da rotina, que vem em `?rotina=<uuid>` (a Stock-Count 09 deve montar o link assim). Qualquer outro valor, ou uma rota ainda não registrada, leva à lista. "Cancelar" e "Voltar" seguem o mesmo destino, sem o grupo novo.
> - **Avisos de sucesso** ("Grupo criado.", "Grupo atualizado.") vão à lista no estado da navegação e são apagados depois de lidos (não voltam ao recarregar).
> - **Mensagens do formulário (decididas aqui; o frame só tem as de nome em uso e lista vazia):** "Informe o nome do grupo.", "O nome precisa ter ao menos 2 caracteres.", "O nome pode ter até 120 caracteres.", "A descrição pode ter até 1000 caracteres.", "Adicione ao menos um insumo para salvar o grupo.", "O grupo pode ter até 500 insumos.", "Há insumos repetidos no grupo."; erro ao mudar a situação: "Não foi possível mudar a situação do grupo. Tente novamente.". O diálogo pede "Digite ao menos 2 letras ou escolha um filtro para ver os insumos." antes da primeira busca.
> - **Aparência, padrões do sistema sobre o frame:** o insumo inativo fica em vermelho (§9.5; o frame 5 usa âmbar com ícone); a dica "Grupos usados em contagens só podem ser inativados." fica visível sob o item do menu, não em `BaseTooltip` (um tooltip dentro do item de menu da Reka não é alcançável); as rotinas vinculadas aparecem como texto, sem chips; o menu de três pontos do cabeçalho da edição (frame 5) não entra (a spec não o pede); os rótulos dos campos seguem o `BaseField` (caixa alta). A barra "Cancelar · N insumos selecionados · Salvar" fica no fim do formulário no desktop e fixa no rodapé só no celular. No celular a lista de grupos rola de lado com a primeira coluna fixa (o frame 13 descreve cartões), e a linha do insumo põe os controles sob o nome.
> - **Fora da lista:** `composables/useGroupForm.ts` já listado; `test-utils.ts` ganhou as rotas de grupos; `src/features/stock-count/README.md` atualizado; `utils.ts` ganhou `formatDate`.
> - **Verificação:** 54 testes novos (casos 01 a 30) e a suíte inteira; axe sem violações nas 7 stories (Lista, Vazio, Erro, Estoquista, Criar, Editar com insumo inativo, Diálogo); Storybook a 960 px de conteúdo, 768 e 390, comparado com `1080:2` e `1088:2` por `get_screenshot`.

> **Revisão 2 (2026-11-26), correções do usuário ([Stock-Count 14](./SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md), item 6):** "Adicionar insumos" (cabeçalho da lista e estado vazio) passa a `variant="secondary"`: o único botão primário do formulário é o de salvar. Design superado pela correção.

> **Revisão 3 (2026-12-07), revisão de frontend da série ADR-003 (decisões 168 a 178):** sem mudança nesta spec. Nenhuma das decisões 168 a 178 nem a troca de rótulo da A3 atinge a lista de grupos.
