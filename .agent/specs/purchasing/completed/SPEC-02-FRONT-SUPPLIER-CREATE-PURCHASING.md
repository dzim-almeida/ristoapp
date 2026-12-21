# Purchasing 02 — Cadastrar fornecedor (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 01](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) (rota, service, constantes, schemas de resposta); [Inventory 52](../../inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) (`POST /suppliers`) |
| Bloqueia     | [Purchasing 03](./SPEC-03-FRONT-SUPPLIER-EDIT-PURCHASING.md) (reaproveita campos de dados, editor de vendedores e schema do formulário) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3 e 8; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) F-01, F-02; Figma Fornecedores 02 · Cadastrar (`2085:1297`, [links](../../../docs/purchasing/figma/LINKS.md)) |

> **Revisão 1 (2026-12-18):** rota `/estoque/fornecedores/novo` (`estoque-fornecedor-novo`), breadcrumb "Início › Estoque › Fornecedores › Cadastrar fornecedor" ([Purchasing 01](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) Rev. 1).
> **Revisão 2 (2026-12-18) — rádio nativo, sem `reka-ui`:** só `src/shared/components/**` importa `reka-ui` (UI-02 R2, `no-restricted-imports`); `VendorPrimaryRadio` usa `<input type="radio">` nativo e o grupo é `role="radiogroup"` (D2: `BaseRadio` seria spec da série UI). Casos do rádio inalterados.
> **Revisão 3 (2026-12-18) — implementação:** (1) `vendorRowSchema` leva `key` (id local, exigido pelo tipo do TanStack Form); (2) lixeira desabilitada usa `aria-disabled`; (3) cabeçalho "PRINCIPAL" só a partir de `md`; (4) sem asterisco de obrigatório (o `BaseField` só marca `required` para leitores de tela); (5) verificação no navegador com API simulada e rota de edição provisória (removida): pilha real "não verificada"; (6) apoio: `features/inventory/route.test.ts` (caso 26). **Fidelidade** (frame `2085:1297`, 1280/768/390 px): bate com o frame (breadcrumb "Estoque"); em 390 px campos empilham e a barra põe o primário primeiro, sem rolagem horizontal; `SUPPLIER_ALREADY_EXISTS` verificado no campo Nome; envio com telefone só dígitos e primeiro vendedor principal.

## 1. Objetivo

Tela **Cadastrar fornecedor** em `/estoque/fornecedores/novo`: dados (nome, descrição) e vendedores (nome, telefone, um principal) num só envio. Insumos e preços entram depois, no Editar (o `POST /suppliers` não aceita insumos). Cria as peças que o Editar reaproveita: **campos de dados** e **editor de vendedores**.

## 2. Escopo

**Dentro:** rota `novo`, view, formulário (TanStack Form + zod), envio, erros por campo e na linha do vendedor; editor de vendedores no padrão das "Fardos de compra" (`ItemPackagesList`: nome, telefone, "Principal", lixeira, botão tracejado "Adicionar vendedor", contador "N de 10 vendedores"); aviso "Insumos e preços"; saída com confirmação de descarte; depois de salvar, abre o Editar do criado, com aviso.

**Fora:** vincular insumos e preços (Purchasing 04); aviso de "nome semelhante" (o backend recusa só o nome igual, Inventory 52 D4); importação; backend.

## 3. Figma (resumo)

Frame **Fornecedores 02 · Cadastrar fornecedor** (`2085:1297`, 1280 × 1294 px, lido em 2026-12-18): botão secundário "Voltar para Fornecedores" (`RouterLink custom` + `BaseButton`); título "Cadastrar fornecedor" e subtítulo "Informe os dados do fornecedor e os vendedores. Os insumos e os preços são vinculados depois de salvar."; cartão "Dados do fornecedor" (`BaseSectionHeader` `Truck`, "Nome e observações para a equipe.", nome com dica "De 2 a 120 caracteres.", descrição "(opcional)" com `BaseTextarea counter` "66/500"); cartão "Vendedores" (`Users`, "O vendedor principal aparece na lista de fornecedores.", "N de 10 vendedores" à direita; linha com borda: Nome do vendedor, Telefone, rádio "Principal"/"Tornar principal", lixeira; botão tracejado "+ Adicionar vendedor"); `BaseAlert tone="info"` "Insumos e preços" ("Depois de cadastrar, você vincula os insumos que este fornecedor vende e informa o preço de cada um."); barra de ações: "Cancelar" (secundário) e "Cadastrar fornecedor" (primário, `Save`). **Diferenças:** breadcrumb "Estoque" (Rev. 1); rádio como `VendorPrimaryRadio` (D2); rótulos no estilo do `BaseField` do projeto; exemplos do frame só em testes e stories. Estados sem frame: §9, a aprovar.

## 4. Arquivos afetados

`frontend/src/features/purchasing/`: **alterar** `route.ts` (`novo`), `constants.ts` (ordem dos campos, avisos), `types.ts` (`SupplierFormValues`, `VendorFormRow`, `CreateSupplierPayload`), `utils.ts` (`newVendorRow`, `toVendorPayload`, `toCreatePayload`, `toFormField`), `service.ts` + `service.test.ts` (`createSupplier`); **criar** `schemas/supplier-form.schema.ts` + `.test.ts`; `composables/useCreateSupplier.ts` + `.test.ts`, `composables/useLeaveGuard.ts`; `components/SupplierDataFields.vue`, `SupplierVendorsEditor.vue` + `.test.ts`, `VendorPrimaryRadio.vue`, `SupplierCreateForm.vue` + `.test.ts`; `views/SupplierCreateView.vue` + `.test.ts`.

Base: `AddMemberView`/`AddMemberForm` (Team 05) e `GroupFormView` (stock-count) são os padrões de formulário de página com `onBeforeRouteLeave`; `BaseInput` aceita `mask` e `PHONE_MASK` está em `@/shared/utils/phone`; `BaseTextarea` tem `counter`; `BaseTooltip` existe.

## 5. Rota e navegação

Filho de `fornecedores`, **antes** de `:supplierId`: `path: 'novo'`, `name: SUPPLIER_NEW_ROUTE_NAME`, `component: () => import('./views/SupplierCreateView.vue')`, `meta.title: 'Cadastrar fornecedor'`. Papéis herdados (admin e estoquista). "Cancelar", "Voltar" e o sucesso usam `router.push` com os nomes da Purchasing 01.

## 6. Contrato consumido

`POST /inventory/suppliers` com `{ name, description?, vendors: [{ name, phone, is_primary }] }` → `201 SuccessResponse[SupplierOut]`. Erros: `SUPPLIER_ALREADY_EXISTS` (409, `field=name`), `VALIDATION_ERROR` (422, caminhos `name`, `description`, `vendors.1.phone`), `FORBIDDEN_ROLE` (403), rede, 5xx. `phone` só dígitos (`normalizePhone`); `description` só quando preenchida; com vendedores o envio sempre traz um `is_primary: true` (D3). Mensagens do backend mostradas no campo: "Já existe um fornecedor com este nome." (ativo) e "Já existe um fornecedor inativo com este nome. Reative-o em vez de cadastrar outro." (inativo).

## 7. Schemas (`schemas/supplier-form.schema.ts`)

- `vendorRowSchema`: `id` (string | null; id do vendedor ao editar, `null` em linha nova), `name` (trim, mín. 2 "Informe o nome do vendedor.", máx. 150 "O nome pode ter no máximo 150 caracteres."), `phone` (`isValidPhone(normalizePhone(v))`, "Telefone inválido. Informe DDD e número."), `is_primary` (boolean).
- `supplierFormSchema`: `name` (trim; vazio "Informe o nome do fornecedor."; 2 a 120 "O nome deve ter de 2 a 120 caracteres."), `description` (máx. 500 "A descrição pode ter no máximo 500 caracteres."), `vendors` (array de `vendorRowSchema`, máx. 10 "Cada fornecedor pode ter até 10 vendedores.").
- Valores: `SupplierFormValues = { name; description; vendors: VendorFormRow[] }`, `VendorFormRow = { key; id; name; phone; is_primary }` (`key` = `crypto.randomUUID()` só para o `v-for`; `phone` guarda o texto mascarado, o envio usa `normalizePhone`); tipado com `z.input<typeof supplierFormSchema>` mais `key`.
- `vendorRowErrors(rows)`: `vendorRowSchema.safeParse` linha a linha, primeira mensagem por campo; usado pelo editor (D4). `supplierFormDefaults = { name: '', description: '', vendors: [] }`. `toCreatePayload(values)`: `name` aparado, `description` só se não vazia, `phone` normalizado, ordem da tela. Sem mensagem de "principal ausente" (D3).

## 8. Dados

- **8.1 `constants.ts`:** `SUPPLIER_FORM_FIELD_ORDER = ['name','description','vendors']`; `SUPPLIER_CREATED_NOTICE = 'Fornecedor cadastrado. Agora vincule os insumos e informe o preço de cada um.'`.
- **8.2 `service.ts`:** `createSupplier(payload)` → `http.post('/inventory/suppliers', payload)` → `successEnvelope(supplierSchema).parse(data).data`.
- **8.3 `useCreateSupplier`:** `useMutation` (`onSuccess` invalida `purchasingKeys.all`); `submit(values)` devolve `null` no sucesso (navega) ou `{ alert, fields, focus }` (como `AddMemberFeedback`). Sucesso: `router.push({ name: SUPPLIER_EDIT_ROUTE_NAME, params: { supplierId }, state: { created: true } })`; o Editar lê `history.state.created` e mostra o aviso (Purchasing 03 §9.6). Erros pelo `code` (`api-contract.md` §5.4): `SUPPLIER_ALREADY_EXISTS` → `fields.name` = mensagem do servidor, foco no nome; `VALIDATION_ERROR` → `toFormField` (`name`, `description`, `vendors.{i}.name|phone` → `vendors[{i}].name|phone`, `vendors` → alerta no topo do cartão de vendedores), foco no primeiro na ordem da tela; `FORBIDDEN_ROLE` e demais (`NETWORK_ERROR`, 5xx) → `alert` com a mensagem do `ApiError`. `toFormField(apiField): string | null` é puro, em `utils.ts` (reaproveitado na 03).
- **8.4 `useLeaveGuard(isDirty)`** → `{ confirmOpen, stay(), leave(), allowNextLeave() }`: `onBeforeRouteLeave` deixa passar se `allowed` ou limpo; senão guarda `pendingRoute = to.fullPath`, abre a confirmação e cancela. `leave()` marca `allowed`, fecha e faz `router.push(pendingRoute)`; `allowNextLeave()` antes do `push` do sucesso. Também `beforeunload` com `preventDefault()` enquanto sujo. Como `GroupFormView`; reaproveitado pela 03.

## 9. Componentes

- **9.1 `SupplierDataFields.vue`:** props `nameError?`, `descriptionError?`, `disabled?`, `idPrefix`; `v-model:name` e `v-model:description`. `BaseField` "Nome do fornecedor" `required` (`BaseInput name="name"`, `maxlength` 120, `autocomplete="off"`, placeholder "Ex.: Distribuidora Alvorada") com dica "De 2 a 120 caracteres." (a mensagem de erro a substitui); `BaseField` "Descrição" (opcional; `BaseTextarea rows=3 maxlength=500 counter`, placeholder "Ex.: Entregas às terças e sextas pela manhã."). Slot `#extra` depois da descrição (a 03 põe a "Situação").
- **9.2 `SupplierVendorsEditor.vue`:** props `vendors` (`v-model:vendors`), `errors` (do servidor, por linha), `showErrors`, `disabled?`. Cabeçalho "Vendedores do fornecedor" e "N de 10 vendedores" (`aria-live="polite"`). Cada `<li data-part="vendor-line">` (`rounded-xl border border-border bg-surface p-4`): "Nome do vendedor" (`maxlength` 150, placeholder "Ex.: Mariana Souza", `aria-label` "Nome do vendedor {n}"), "Telefone" (`:mask="PHONE_MASK"`, `inputmode="tel"`, placeholder "(11) 91234-5678", `aria-label` "Telefone do vendedor {n}"), `VendorPrimaryRadio`, lixeira (`Trash2`, "Remover vendedor {nome ou n}"). Erro de campo (`vendorRowErrors`) depois do `blur` ou com `showErrors`; erro do servidor vale até editar o campo. **Adicionar:** botão tracejado (`Plus`), linha vazia com `is_primary: true` se for a primeira (D3), foco no nome dela; desabilitado com 10 e então "Limite de 10 vendedores atingido." **Principal:** `<ul role="radiogroup" aria-label="Vendedor principal">`, mesmo `name`; sempre exatamente um principal enquanto houver vendedores. **Remover:** foco volta ao "Adicionar vendedor"; lixeira do principal desabilitada com mais de um vendedor, dica "Escolha outro vendedor principal antes de remover este." (`BaseTooltip` sobre `span`); com um só, remove e fica sem vendedores. Sem vendedores: "Nenhum vendedor cadastrado." (`text-text-muted`) e o botão. Celular: campos empilham, sem rolagem horizontal.
- **9.3 `VendorPrimaryRadio.vue`:** `<input type="radio" class="sr-only peer">` dentro de `<label>` com círculo desenhado (marcado: borda e miolo `primary`, `peer-checked:`; foco `peer-focus-visible:ring-4 ring-focus-ring`); props `name`, `checked`, `label`; emite `select` no `change`; só tokens de `style.css` (D2).
- **9.4 `SupplierCreateForm.vue`:** `useForm` com `defaultValues: supplierFormDefaults` e `validators: { onChange, onSubmit: supplierFormSchema }` (nunca `onBlur`); `<form novalidate>`: `BaseAlert danger live` (erro geral); cartão "Dados do fornecedor"; cartão "Vendedores"; `BaseAlert info` "Insumos e preços"; barra "Cancelar" e "Cadastrar fornecedor" (`Save`, `loading`), no celular largura total com o primário primeiro. Mensagem de campo: erro do servidor vence até editar; o do cliente só com `meta.isBlurred` ou após tentativa de envio. `onSubmitInvalid` foca o primeiro inválido (`SUPPLIER_FORM_FIELD_ORDER`); envio bloqueado enquanto `isPending`. "Sujo" = valores **normalizados** (nome e descrição aparados, vendedores sem `key`) ≠ `supplierFormDefaults` (D5).
- **9.5 `SupplierCreateView.vue`:** `<section aria-labelledby="supplier-create-title" class="mx-auto flex max-w-4xl flex-col gap-6">` com "Voltar para Fornecedores", `h1`, subtítulo e o formulário; usa `useCreateSupplier` e `useLeaveGuard` ("Cancelar" e "Voltar" passam pelo guarda). `BaseConfirmDialog neutral`: "Descartar o cadastro?", "Você preencheu dados deste fornecedor. Se sair agora, eles serão perdidos.", confirmar "Descartar", cancelar "Continuar editando".

## 10. Ações e erros

Nome já existe → `SUPPLIER_ALREADY_EXISTS`: mensagem do servidor no campo Nome, foco nele. Nome curto, telefone inválido, descrição longa, 11 vendedores → `VALIDATION_ERROR` no campo ou linha (o que o cliente já recusa nem chega à API). Vários principais ou limite (não acontece pela tela) → `VALIDATION_ERROR` com `field=vendors`: alerta no topo do cartão. `FORBIDDEN_ROLE`, `NETWORK_ERROR`, `INTERNAL_ERROR` → alerta geral (dados ficam). Sucesso → Editar do criado com `SUPPLIER_CREATED_NOTICE`. Saída com dados → confirmação "Descartar o cadastro?". Estados sem frame (a aprovar): sem vendedores (permitido), limite de 10, remover o principal, envio em andamento (botão `loading`, campos desabilitados), falha ao enviar.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Depois do cadastro abre o **Editar** do fornecedor, com aviso (o frame manda "vincular os insumos depois de salvar") |
| D2 | O rádio "Principal" é componente da feature (`VendorPrimaryRadio`, `<input type="radio">` nativo); `shared/` não tem `BaseRadio` (criar é spec da série UI; se outra tela precisar, sobe) |
| D3 | Sempre um principal quando há vendedores: o primeiro vira principal; a lixeira do principal fica desabilitada enquanto houver outros; com um só pode remover (a Rev. 1 da Inventory 52 tirou `VENDOR_IS_PRIMARY`) |
| D4 | Erros de linha vêm de `vendorRowErrors`, que roda o mesmo `vendorRowSchema` |
| D5 | "Sujo" por comparação dos valores normalizados com os iniciais, não pelo `isDirty` da biblioteca |
| D6 | Telefone mascarado na tela e só dígitos na API (`PHONE_MASK`, `normalizePhone`; Inventory 52 §6.1) |
| D7 | Guarda de saída em composable (`useLeaveGuard`), reaproveitado pela 03 |

## 12. Ajustes em outras specs e docs (ao concluir)

`docs/purchasing/CHANGELOG.md`; `SUMMARY.md` ao fim da série; `frontend/src/features/purchasing/README.md` (`components/`, `composables/`, `schemas/`); nota em `figma/LINKS.md` com o `node-id` do frame 02.

## 13. Critérios de aceite

- [x] `/estoque/fornecedores/novo` mostra o frame 02: voltar, título, cartões de dados e vendedores, aviso e barra de ações.
- [x] Nome obrigatório de 2 a 120 caracteres; descrição opcional com contador `N/500`.
- [x] Vendedor: nome de 2 a 150, telefone brasileiro com máscara; erro "Telefone inválido. Informe DDD e número." na linha; só um principal; o primeiro vendedor já nasce principal.
- [x] Máximo de 10 vendedores: botão desabilitado e "Limite de 10 vendedores atingido."
- [x] Cadastrar envia só dígitos no telefone e abre o Editar do novo fornecedor com o aviso.
- [x] `SUPPLIER_ALREADY_EXISTS` aparece no campo Nome, com a mensagem de ativo ou inativo.
- [x] Sair com dados preenchidos pede confirmação; sair vazio e o sucesso não pedem.
- [x] Tablet e celular sem rolagem horizontal (390 px).
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` passam.
- [x] Verificação visual contra o frame `2085:1297` em 1280, 768 e 390 px (skill `verify`; API simulada se o backend ainda não existir, e "não verificado" para a pilha real).

## 14. Casos de teste

**`schemas/supplier-form.schema.test.ts`**
1. Nome vazio → "Informe o nome do fornecedor."; 1 caractere → "O nome deve ter de 2 a 120 caracteres."; 121 → a mesma; espaços nas pontas são aparados.
2. Descrição de 501 caracteres → erro; vazia é válida.
3. Vendedor sem nome → "Informe o nome do vendedor."; telefone `(11) 1234` → "Telefone inválido. Informe DDD e número."; `(11) 91234-5678` e `(85) 3412-5678` válidos.
4. Mais de 10 vendedores → erro em `vendors`.
5. `vendorRowErrors` devolve a primeira mensagem de cada campo, por linha.
6. `toCreatePayload`: telefone só com dígitos, `description` omitida quando vazia, nome aparado.

**`composables/useCreateSupplier.test.ts`**
7. Sucesso: chama o service com o payload, invalida `purchasingKeys.all` e navega para o Editar com `state.created`.
8. `SUPPLIER_ALREADY_EXISTS` → `fields.name` com a mensagem do servidor e `focus: 'name'`.
9. `VALIDATION_ERROR` com `vendors.1.phone` → `fields['vendors[1].phone']`.
10. `FORBIDDEN_ROLE` e erro de rede → `alert`.
11. `toFormField`: `vendors.0.name`, `description`, campo desconhecido → `null`.

**`components/SupplierVendorsEditor.test.ts`**
12. Sem vendedores: "Nenhum vendedor cadastrado." e o botão tracejado.
13. Adicionar o primeiro vendedor o marca como principal; o segundo não.
14. Marcar "Tornar principal" em outra linha troca o principal.
15. A lixeira do principal fica desabilitada com 2 ou mais vendedores; com 1 funciona.
16. Remover uma linha mantém um principal.
17. Com 10 vendedores o botão fica desabilitado e o texto do limite aparece; o contador diz "10 de 10 vendedores".
18. Erro de telefone só aparece depois do `blur` ou com `showErrors`; o erro do servidor some ao editar o campo.

**`components/SupplierCreateForm.test.ts`**
19. Enviar vazio mostra o erro do nome, leva o foco a ele e não chama `submit`.
20. Enviar válido chama `submit` com os valores; o botão fica `loading` e desabilitado enquanto `isPending`.
21. O contador da descrição mostra `N/500`.
22. O alerta geral aparece com o `alert` do feedback; o erro do campo do servidor some ao editar.

**`views/SupplierCreateView.test.ts`**
23. "Voltar para Fornecedores" e "Cancelar" vão à lista quando o formulário está vazio.
24. Com dados, "Cancelar" abre "Descartar o cadastro?"; "Continuar editando" fica; "Descartar" sai.
25. Sucesso não abre a confirmação de saída.
26. Cozinheiro cai em `forbidden` (guarda de rota da Purchasing 01).
