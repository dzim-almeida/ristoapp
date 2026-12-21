# Purchasing 03 — Editar fornecedor: dados, situação, vendedores e Salvar único (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 01](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) e [02](./SPEC-02-FRONT-SUPPLIER-CREATE-PURCHASING.md) (campos de dados, editor de vendedores, schema do formulário, `useLeaveGuard`, `toFormField`); [Inventory 52](../../inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) Rev. 1 (`GET` e `PATCH /suppliers/{supplier_id}`) |
| Bloqueia     | [Purchasing 04](./SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES-PURCHASING.md) (mais uma seção do mesmo formulário e Salvar) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 7 e 8; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) F-01, F-02; [revisões do design](../../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) §2 e §6; Figma Fornecedores 03 · Editar (`2085:1535`, [links](../../../docs/purchasing/figma/LINKS.md)) |

> **Revisão 1 (2026-12-18):** rota `/estoque/fornecedores/:supplierId` (`estoque-fornecedor`), breadcrumb "Início › Estoque › Fornecedores › Fornecedor" ([Purchasing 01](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) Rev. 1).
> **Revisão 1 (2026-12-18) — implementação:** (1) `structuredClone` não copia proxies reativos do Vue: valores copiados por `cloneEditValues` (`utils.ts`); (2) `SupplierEditForm` recebe o `feedback` no mount (`watch immediate`) e expõe `reseed`, `discard`, `baseline`, `isDirty`; a view decide a confirmação de inativar; (3) `SUPPLIER_INACTIVE` sem `field=is_active` vira alerta; (4) apoio: `features/inventory/route.test.ts`; (5) verificação no navegador com API simulada (pilha real "não verificada"). **Fidelidade** (frame `2085:1535`, 1280/768/390 px, sem a seção de insumos): bate com o frame (breadcrumb "Fornecedor", D1); conflito `SUPPLIER_CHANGED` verificado (alerta com recarregar, dados mantidos; `PATCH` enviou só `expected_updated_at` e `name`); em 390 px campos empilham e a barra fica fixa na base, sem rolagem horizontal.

## 1. Objetivo

Página **Editar fornecedor** em `/estoque/fornecedores/:supplierId`: **formulário único** com "Salvar alterações" e "Descartar alterações". Dados, situação e vendedores gravam só no Salvar, **tudo ou nada** (`PATCH /suppliers/{supplier_id}`, Inventory 52 Rev. 1), com `expected_updated_at`. A seção "Insumos e preços" entra na Purchasing 04, no mesmo Salvar; aqui fica o ponto de encaixe.

## 2. Escopo

**Dentro:** rota `:supplierId`, view, carga, estados carregando/erro/"não encontrado"; cabeçalho (nome, selo, "Cadastrado em … · Atualizado em …"); cartões "Dados do fornecedor" (nome, descrição, **Situação**) e "Vendedores" (peças da 02); barra de ações com contagem de alterações; corpo do `PATCH` só com o que mudou; `SUPPLIER_CHANGED`, erro por campo e por linha; confirmações ao inativar, descartar e sair; aviso de "fornecedor cadastrado" vindo do Cadastrar.

**Fora:** "Insumos e preços" (busca, diálogo de preço, desvincular, paginação: Purchasing 04; o `PATCH` aceita o bloco `items` no tipo, a tela só o preenche na 04); histórico de preço (Inventory 53 D9); rotas por ação de vendedor e situação (saíram da Inventory 52 Rev. 1); excluir fornecedor (decisão 8: inativar); backend.

## 3. Figma (resumo)

Frame **Fornecedores 03 · Editar fornecedor** (`2085:1535`, 1280 × 2259 px, lido em 2026-12-18): "Voltar para Fornecedores"; cabeçalho com nome, selo "Ativo" e "Cadastrado em 03/09/2026 · Atualizado em 15/12/2026" (nome e selo da situação **gravada**; datas de `created_at`/`updated_at`); cartão "Dados do fornecedor" ("Nome, observações e situação."; nome com dica "De 2 a 120 caracteres."; descrição "58/500"; "SITUAÇÃO" com alternador **Ativo / Inativo** (`BaseSegmentedControl`) e dica "Fornecedor inativo não aparece em novos vínculos nem em novas entradas. O histórico continua."); cartão "Vendedores" (editor da 02); "Insumos e preços" (Purchasing 04); barra de ações "Nenhuma alteração para salvar" / "Descartar alterações" e "Salvar alterações" desabilitados (com alterações: "N alterações pendentes", botões ativos). **Diferenças:** breadcrumb "Fornecedor" fixo (`meta.title` estático, Inventory 48 D5; o nome vai no `h1`, D1); dados de exemplo incoerentes (12 vs 28 insumos): a tela mostra `item_count` da API; barra fixa na base da janela (D5). Estados sem frame: §9.

## 4. Arquivos afetados

`frontend/src/features/purchasing/`: **alterar** `route.ts` (`:supplierId`), `constants.ts` (avisos), `types.ts` (`UpdateSupplierPayload`, `SupplierItemsBlock`, `SupplierEditValues`), `utils.ts` (`toEditValues`, `buildUpdatePayload`, `countChanges`, `cloneEditValues`), `service.ts` + `service.test.ts` (`getSupplier`, `updateSupplier`), `schemas/supplier-form.schema.ts` (`supplierEditSchema`); **criar** `utils.test.ts`; `composables/useSupplier.ts`, `useSupplierEditForm.ts`, `useSaveSupplier.ts` + `.test.ts`, `useNotice.ts`; `components/SupplierEditForm.vue` + `.test.ts`, `SupplierStatusField.vue`, `SupplierSaveBar.vue` + `.test.ts`; `views/SupplierEditView.vue` + `.test.ts`. `SupplierDataFields.vue`, `SupplierVendorsEditor.vue` e `useLeaveGuard.ts` são da 02 (o slot `#extra` já existe).

## 5. Rota e navegação

Filho de `fornecedores`, depois de `novo`: `path: ':supplierId'`, `name: SUPPLIER_EDIT_ROUTE_NAME`, `component: () => import('./views/SupplierEditView.vue')`, `props: true`, `meta: { title: 'Fornecedor' }`. Papéis herdados. Id fora do formato UUID: o `GET` dá `422` ou `404` e a tela trata os dois como "não encontrado".

## 6. Contrato consumido

- `GET /inventory/suppliers/{supplier_id}` → `SuccessResponse[SupplierOut]`; erros `SUPPLIER_NOT_FOUND` (404), `FORBIDDEN_ROLE`, rede, 5xx.
- `PATCH /inventory/suppliers/{supplier_id}` com `UpdateSupplierPayload` → `200 SuccessResponse[SupplierOut]` já alterado; erros `SUPPLIER_CHANGED` (409), `SUPPLIER_ALREADY_EXISTS` (409, `field=name`), `VENDOR_NOT_FOUND` (404, `field=vendors.{i}.id`), `SUPPLIER_NOT_FOUND` (404), `SUPPLIER_INACTIVE` (409), `VALIDATION_ERROR` (422), `FORBIDDEN_ROLE` (403), rede, 5xx.
- `UpdateSupplierPayload` (Inventory 52 §4.1; só o que mudou, `expected_updated_at` sempre): `expected_updated_at` (o `updated_at` carregado, Q1); `name?`; `description?: string | null` (null limpa); `is_active?`; `vendors?: Array<{ id?, name, phone, is_primary }>` (lista completa); `items?: SupplierItemsBlock` (04; Inventory 53 §4.1) = `{ link: [{ item_id, price? }], set_price: [{ item_id, price: string | null }] (chave obrigatória; null limpa), unlink: string[] }`.
- `vendors` vai **completa** sempre que algo nos vendedores mudou (com `id` atualiza, sem `id` cria, ausente é removido; ordem da tela; telefone só dígitos). Corpo sem mudança: a tela não envia (botão desabilitado). Erro de negócio traz **o primeiro** com caminho em `field` (`vendors.{i}.id`, `items.link.{i}.item_id`, `is_active`); `ApiError.fields` já junta `field` e `details` (`api-contract.md` §5.4).

## 7. Schemas

`supplierEditSchema` (em `supplier-form.schema.ts`) = `supplierFormSchema` da 02 + `is_active: z.boolean()`. `SupplierEditValues = { name; description; is_active; vendors: VendorFormRow[] }`. `toEditValues(supplier)`: `description` null → `''`; telefone com `formatPhone`; `key` novo por linha; vendedores na ordem da API. `normalizeEditValues(values)`: nome e descrição aparados, vendedores sem `key` e telefone em dígitos (usada para comparar e montar o corpo).

## 8. Dados

- **8.1 `constants.ts`:** `SUPPLIER_SAVED_NOTICE = 'Alterações salvas.'`, `NOTICE_MS = 6000` (`SUPPLIER_CREATED_NOTICE` é da 02).
- **8.2 `service.ts`:** `getSupplier(id)` (`GET` com `encodeURIComponent`, `successEnvelope(supplierSchema)`) e `updateSupplier(id, payload)` (`PATCH`).
- **8.3 `buildUpdatePayload(baseline, current, expectedUpdatedAt, items?)`** sobre valores normalizados: `name`, `description` (`''` → `null`), `is_active` só se mudaram; `vendors` só se a lista mudou (linha adicionada, removida, principal trocado, nome ou telefone diferente), lista completa; `items` só com operação; `expected_updated_at` sempre. **`countChanges(baseline, current, itemOperations = 0)`**: nome, descrição, situação mudados contam 1 cada; cada vendedor adicionado, removido ou com nome/telefone/principal diferente conta 1; soma `itemOperations` (a 04: vínculos novos, preços corrigidos, desvínculos). Zero = limpo. `hasChanges = countChanges > 0` é o único critério de "sujo" (D4).
- **8.4 `useSupplier(supplierId)`:** `useQuery` com `purchasingKeys.supplier(id)`; `refetchOnWindowFocus: false`, `staleTime: Infinity` (a fotografia e seu `updated_at` são o token; só refeita no "Recarregar" e após o Salvar); `retry: false` para `SUPPLIER_NOT_FOUND`.
- **8.5 `useSupplierEditForm(supplier)`** (padrão `useItemForm`): `useForm` com `defaultValues: toEditValues(supplier)`, `validators: { onChange, onSubmit: supplierEditSchema }`; expõe `form`, `values`, `baseline`, `changeCount`, `isDirty`, `reseed(supplier)` (`form.reset` + novo `baseline`; após Salvar e "Recarregar"), `discard()` (`form.reset(baseline)`).
- **8.6 `useSaveSupplier(supplierId)`:** `useMutation` de `updateSupplier`; `save(values, baseline, expectedUpdatedAt, items?)` devolve `null` no sucesso (`setQueryData(purchasingKeys.supplier(id), result)`, invalida `purchasingKeys.all`; o chamador faz `reseed(result)` e o aviso `SUPPLIER_SAVED_NOTICE`) ou `SaveFeedback = { alert, fields, stale, notFound, focus }` pelo **`code`**: `SUPPLIER_CHANGED` → `stale: true`, `alert` = mensagem do servidor ("Este fornecedor foi alterado por outra pessoa depois que você abriu a tela. Recarregue para ver as mudanças."); `VENDOR_NOT_FOUND` → `stale: true` (dados velhos); `SUPPLIER_NOT_FOUND` → `notFound: true`; `SUPPLIER_ALREADY_EXISTS` → `fields.name`, foco no nome; `SUPPLIER_INACTIVE` → `fields.is_active` quando `field=is_active` (a 04 mostra junto da Situação), senão `alert`; `VALIDATION_ERROR` → `fields` via `toFormField` (`vendors.{i}.name|phone`; `items.*` é da 04); `FORBIDDEN_ROLE`, rede, 5xx, outros → `alert`. Os dados digitados **não** se perdem em nenhum erro.
- **8.7 `useNotice()`:** aviso flutuante (`notice`, `noticeTone`, `announce(message, tone)`), some após `NOTICE_MS`, limpa o timer em `onScopeDispose`; cópia do `inventory/composables/useNotice.ts` (feature não importa feature).

## 9. Componentes

- **9.1 `SupplierEditForm.vue`** (props `supplier`, `feedback`, `saving`; dono do `useSupplierEditForm`): (1) `BaseAlert danger live` com `feedback.alert`; com `feedback.stale` traz o botão **"Recarregar e descartar minhas alterações"** (emite `reload`; a view refaz o `GET`, `reseed`, limpa o feedback; sem confirmação, o rótulo diz o efeito); (2) cartão "Dados do fornecedor" (`Truck`, "Nome, observações e situação.") com `SupplierDataFields` e `SupplierStatusField` no slot `#extra`; (3) cartão "Vendedores" (`Users`) com `SupplierVendorsEditor` (`errors` de `feedback.fields`); (4) ponto de encaixe da 04 depois dos vendedores (nada desenhado aqui); (5) `SupplierSaveBar`. Foco após erro: primeiro campo com erro na ordem `SUPPLIER_FORM_FIELD_ORDER` (ou a linha do vendedor); erro do servidor some ao editar o campo.
- **9.2 `SupplierStatusField.vue`:** `BaseSegmentedControl` (`legend` "Situação", "Ativo"/"Inativo", `v-model` de `is_active` ↔ `'active'`/`'inactive'`) e a dica do §3; com `fields.is_active`, a mensagem do servidor aparece abaixo.
- **9.3 `SupplierSaveBar.vue`:** cartão `sticky bottom-4 z-10` com sombra; props `changeCount`, `saving`; emite `discard`, `save`. Sem alterações: "Nenhuma alteração para salvar" e os dois botões desabilitados ("Descartar alterações" secundário, "Salvar alterações" primário `Save`). Com alterações: "1 alteração pendente" / "N alterações pendentes" (`aria-live="polite"`), botões ativos. Salvando: texto mantido, "Salvar alterações" com `loading`, ambos desabilitados. Celular: largura total, empilhados, primário primeiro.
- **9.4 `SupplierEditView.vue`:** `<section aria-labelledby="supplier-edit-title" class="mx-auto flex max-w-4xl flex-col gap-6 pb-4">`: "Voltar para Fornecedores" (passa pelo guarda); cabeçalho com `h1` do nome **gravado**, `BaseBadge` "Ativo" (verde) / "Inativo" (neutro) e "Cadastrado em {formatDate(created_at)} · Atualizado em {formatDate(updated_at)}"; `SupplierEditForm`; `useLeaveGuard(isDirty)`; `BaseConfirmDialog` de descartar e de inativar; aviso flutuante (`pointer-events-none fixed inset-x-4 bottom-4`, `BaseAlert live`, como `GroupsView`).
- **9.4 Estados da página (sem frame, a aprovar):** carregando = Voltar + `BaseSkeleton` no título e cartões; erro de carga = `BaseAlert danger` com mensagem do servidor e "Tentar novamente"; não encontrado (`SUPPLIER_NOT_FOUND` ou id inválido) = `BaseEmptyState` "Fornecedor não encontrado", "Ele pode ter sido removido ou não pertencer a esta empresa.", botão "Voltar para Fornecedores"; inativo = selo "Inativo" e Situação marcada, resto editável (Inventory 52 §6.2.3); veio do Cadastrar (`history.state.created`) = aviso `SUPPLIER_CREATED_NOTICE` uma vez (limpa com `history.replaceState`).
- **9.5 Fluxos:** Salvar com formulário válido e sujo; se `is_active` passou de `true` para `false`, pergunta antes (§10); sucesso → `reseed`, aviso "Alterações salvas.", `h1`, selo e datas do servidor. Descartar: confirma e `discard()`. Recarregar: `refetch`, `reseed`, limpa feedback.

## 10. Ações e erros

| Ação | Confirmação (`BaseConfirmDialog`) |
|------|-----------------------------------|
| Inativar (ao Salvar, `is_active` true → false) | `danger`: "Inativar {nome}?" · "Fornecedor inativo não aparece em novos vínculos nem em novas entradas. O histórico continua." · confirmar "Inativar e salvar" · cancelar "Cancelar". Reativar não pergunta |
| Descartar alterações | `neutral`: "Descartar as alterações?" · "Os dados voltam ao último estado salvo." · "Descartar" |
| Sair com alterações | `neutral`: "Sair sem salvar?" · "Há alterações deste fornecedor que ainda não foram salvas. Se sair agora, elas serão perdidas." · confirmar "Sair sem salvar" · cancelar "Continuar editando" |

Erros do §8 (`useSaveSupplier`); decisão sempre pelo `code`, nunca pelo `status`.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Último item do breadcrumb: "Fornecedor" fixo; o nome vai no `h1` (a navegação só lê `meta.title` estático, Inventory 48 D5) |
| D2 | A tela só envia o que mudou; `vendors` vai como lista completa (semântica da Inventory 52 §4.1) |
| D3 | `expected_updated_at` = `updated_at` da última fotografia lida (carga, Salvar ou "Recarregar"); sem refetch ao voltar o foco |
| D4 | "Sujo" = `countChanges > 0` sobre valores normalizados (voltar ao original deixa de contar; a mesma conta alimenta a barra) |
| D5 | Barra de ações fixa na base da janela (a página passa de uma tela com 10 vendedores e a tabela de insumos) |
| D6 | `SUPPLIER_CHANGED` e `VENDOR_NOT_FOUND` levam ao mesmo alerta com "Recarregar e descartar minhas alterações" (fotografia velha; Q1 do design) |
| D7 | Inativar pergunta ao Salvar, não ao mexer na Situação (a situação só grava no Salvar, Rodada 0 decisão 3) |
| D8 | Descartar pede confirmação (pode apagar muitas edições, incluindo vínculos e preços) |
| D9 | Ponto de encaixe da 04: cartão "Insumos e preços" e bloco `items` do corpo já no tipo e no `buildUpdatePayload` |

## 12. Ajustes em outras specs e docs (ao concluir)

`docs/purchasing/CHANGELOG.md`; `SUMMARY.md` ao fim da série; `frontend/src/features/purchasing/README.md`; aprendizados em `docs/purchasing/learn/` (`session-learnings`).

## 13. Critérios de aceite

- [x] `/estoque/fornecedores/:supplierId` mostra o cabeçalho (nome, selo, datas), os cartões de dados e de vendedores e a barra, como o frame 03.
- [x] A Situação é um alternador Ativo/Inativo com a dica do frame; inativar pede confirmação ao Salvar.
- [x] Nada grava antes do Salvar; "Salvar alterações" faz **uma** chamada `PATCH` com `expected_updated_at` e só o que mudou.
- [x] Barra: "Nenhuma alteração para salvar" com botões desabilitados; "N alterações pendentes" com botões ativos.
- [x] "Descartar alterações" confirma e volta ao último estado salvo; sair sem salvar confirma.
- [x] `SUPPLIER_CHANGED` mostra o alerta com "Recarregar e descartar minhas alterações"; os dados digitados ficam até o usuário recarregar.
- [x] Erro de nome repetido aparece no campo; erro de telefone aparece na linha do vendedor certa.
- [x] Depois do Salvar, o cabeçalho e "Atualizado em" mostram o retorno do servidor e a barra volta a "Nenhuma alteração".
- [x] Vindo do Cadastrar, o aviso "Fornecedor cadastrado…" aparece uma vez.
- [x] Fornecedor inexistente mostra "Fornecedor não encontrado".
- [x] Tablet e celular sem rolagem horizontal (390 px); barra fixa não cobre o último campo (`pb` na página).
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` passam.
- [x] Verificação visual contra o frame `2085:1535` em 1280, 768 e 390 px (skill `verify`; API simulada se preciso, "não verificado" para a pilha real).

## 14. Casos de teste

**`utils.test.ts`**
1. `toEditValues`: `description: null` vira `''`; telefone formatado; um `key` distinto por linha.
2. `buildUpdatePayload` sem mudança: só `expected_updated_at`.
3. Só o nome mudou: `name` e o token, nada mais.
4. Descrição apagada → `description: null`; descrição igual → ausente.
5. Situação mudada → `is_active`.
6. Vendedor novo, editado e removido: `vendors` com a lista completa, linhas existentes com `id`, a nova sem, o removido ausente; telefone só com dígitos.
7. Trocar o principal muda `vendors`.
8. `items` entra no corpo só quando tem operação.
9. `countChanges`: nome + descrição + situação = 3; um vendedor adicionado + um removido = 2; soma `itemOperations`; zero quando tudo igual (inclusive ao desfazer a edição).

**`composables/useSaveSupplier.test.ts`**
10. Sucesso: guarda o retorno em `purchasingKeys.supplier(id)`, invalida `purchasingKeys.all`, devolve `null`.
11. `SUPPLIER_CHANGED` → `stale: true` com a mensagem do servidor.
12. `VENDOR_NOT_FOUND` com `field=vendors.1.id` → `stale: true`.
13. `SUPPLIER_NOT_FOUND` → `notFound: true`.
14. `SUPPLIER_ALREADY_EXISTS` → `fields.name`, `focus: 'name'`.
15. `SUPPLIER_INACTIVE` com `field=is_active` → `fields.is_active`.
16. `VALIDATION_ERROR` com `vendors.0.phone` → `fields['vendors[0].phone']`.
17. `FORBIDDEN_ROLE` e erro de rede → `alert`; nenhum dado digitado se perde.

**`components/SupplierSaveBar.test.ts`**
18. Sem alterações: texto "Nenhuma alteração para salvar" e os dois botões desabilitados.
19. `changeCount` 1 → "1 alteração pendente"; 3 → "3 alterações pendentes"; botões ativos emitem `discard` e `save`.
20. `saving` desabilita os dois e põe `loading` no salvar.

**`components/SupplierEditForm.test.ts`**
21. Mostra nome, descrição, situação e vendedores do fornecedor.
22. Editar o nome liga a barra ("1 alteração pendente"); voltar ao texto original a desliga.
23. Marcar "Inativo" mostra a dica e conta como alteração.
24. `feedback.stale` mostra o botão "Recarregar e descartar minhas alterações", que emite `reload`.
25. `feedback.fields['vendors[1].phone']` marca a segunda linha.
26. Erro do servidor no nome some ao editar o campo.

**`views/SupplierEditView.test.ts`**
27. Carrega, mostra `h1` com o nome, selo "Ativo" e as datas formatadas.
28. Fornecedor inativo mostra o selo "Inativo".
29. `SUPPLIER_NOT_FOUND` mostra "Fornecedor não encontrado" e o botão volta à lista.
30. Erro de carga mostra "Tentar novamente".
31. Salvar sem inativar chama o service uma vez, com só o que mudou, e mostra "Alterações salvas.".
32. Salvar com ativo → inativo abre "Inativar {nome}?"; "Cancelar" não chama o service; "Inativar e salvar" chama com `is_active: false`.
33. "Descartar alterações" confirma e restaura os valores.
34. Sair com alterações abre "Sair sem salvar?"; "Continuar editando" fica; "Sair sem salvar" sai; depois de salvar, sair não pergunta.
35. `history.state.created` mostra o aviso de cadastro uma vez.
36. Duas pessoas: `SUPPLIER_CHANGED` mantém os campos digitados, mostra o alerta; "Recarregar…" refaz o `GET`, restaura os campos com a versão nova e limpa o alerta.
37. O `expected_updated_at` enviado é o do último `GET` (e o novo, depois de um Salvar).
