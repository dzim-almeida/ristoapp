# Roteiro de implementação — Fornecedores (Onda 1 de `purchasing`)

_Criado em 2026-12-18; série concluída. Todas as specs abaixo foram aprovadas pelo usuário._

> **Decisões do usuário (2026-12-18):** (1) as recomendações das perguntas Q1 a Q4 do backend e as cinco decisões abertas do frontend foram aprovadas; (2) **Fornecedores ficam no menu Estoque até a Onda 3** (botão "Fornecedores" na Visão Geral de Estoque; `/compras` segue placeholder; [Revisão 1 da Purchasing 01](./completed/SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md)); (3) backend = Inventory 52 a 54; frontend = Purchasing 01 a 04.

Diz **em que ordem** implementar as sete specs da Onda 1, **qual módulo** cada uma ativa na skill `doc`, **o que espera de quem** (gate entre as sessões) e **o que conferir** antes de seguir. Não substitui as specs: em conflito, o roteiro vale para a ordem e a spec para o conteúdo. Caminhos `@/` são relativos a `.agent/`.

## 1. Como usar

Cada sessão segue o `AGENT.md` §3 e a skill `doc` por spec (ler docs do módulo, ativar, implementar, revisar com `code-review` §3, concluir, documentar). A série atravessa dois módulos: `inventory` (Inventory 52 a 54) e `purchasing` (Purchasing 01 a 04). **Uma spec ativa por vez em cada branch** (cada camada tem a sua `specs/active/`). Ao retomar, abra o roteiro e siga a primeira linha da §3 da sua camada que ainda não está em `completed/`.

Leitura obrigatória: [`ACORDO.md`](../../docs/purchasing/ACORDO.md) (decisões numeradas; §3), [`figma/LINKS.md`](../../docs/purchasing/figma/LINKS.md) (frames e divergências), [`figma/REVISOES-DAS-SPECS.md`](../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) (Revisão 1 das Inventory 52 e 53), [`./README.md`](./README.md).

## 2. Passos

Dependências: B1 → B2 → B3 (backend); F1 → F2 → F3 → F4 (frontend); gate: F1 a F3 esperam a Inventory 52, F4 espera a Inventory 53; a Inventory 54 **não destrava** frontend desta série.

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| B1 | [Inventory 52](../inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) — fornecedores e vendedores | `inventory` | Backend | — | `tdd`, `migration` |
| B2 | [Inventory 53](../inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) — vínculo, preço e histórico | `inventory` | Backend | B1 | `tdd`, `migration` |
| B3 | [Inventory 54](../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) — fornecedor na Entrada, origem `purchasing`, contrato | `inventory` | Backend | B1, B2 | `tdd`, `migration` |
| F1 | [Purchasing 01](./completed/SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) — base e Lista | `purchasing` | Frontend | Gate B1 | `tdd`, `design` |
| F2 | [Purchasing 02](./completed/SPEC-02-FRONT-SUPPLIER-CREATE-PURCHASING.md) — cadastrar | `purchasing` | Frontend | F1, Gate B1 | `tdd`, `design` |
| F3 | [Purchasing 03](./completed/SPEC-03-FRONT-SUPPLIER-EDIT-PURCHASING.md) — editar e Salvar único | `purchasing` | Frontend | F2, Gate B1 | `tdd`, `design` |
| F4 | [Purchasing 04](./completed/SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES-PURCHASING.md) — insumos e preços | `purchasing` | Frontend | F3, Gate B2 | `tdd`, `design` |

Todas terminam com `code-review` e a §7 da skill `doc`.

- **B1:** migração primeiro (`suppliers`, `supplier_vendors`, FK composta, índice parcial; encadear no head do momento, revisar o autogenerate à mão; o `downgrade` pede confirmação, `AGENT.md` §6.2). Contrato revisto (Rev. 1): `PATCH /suppliers/{id}` é a **gravação única e atômica** (campos, situação, `vendors` lista completa, `expected_updated_at` → `409 SUPPLIER_CHANGED`); as rotas por vendedor seguem existindo; o `field` dos erros usa caminhos (`vendors.1.phone`). Pronto: 37 casos (inclui migração 31 e 32, Postgres local) e `alembic check` limpo.
- **B2:** migração com `UNIQUE (company_id, id)` em `inventory_items`, vínculo e histórico de preço; bloco `items` do `PATCH` (`link`, `set_price`, `unlink`, até 100 operações, cada insumo uma vez; regras pela situação **final**; travas insumos por `id` → fornecedor → vínculos; as escritas não fazem `commit`); `GET /suppliers/{id}/item-options` (até 20, `is_linked`, `at_supplier_limit`); `GET /suppliers/{id}/items` sem `search`; teste de concorrência com `committed_company`. Pronto: 43 casos e `alembic check` limpo.
- **B3:** altera código de produção do ledger (`stage_movement`, `reverse_movement` → `stage_reversal`, `summary_totals`; lista exata na spec); `tests/test_architecture.py` troca `("movements.py", "reverse_movement")` por `("movements.py", "stage_reversal")` e exige os 5 nomes novos em `INVENTORY_PUBLIC_API`; a migração recria o `CHECK origin_valid` (origem `purchasing`); pode rodar em paralelo a F2 a F4. Pronto: 36 casos e suíte inteira do backend verde.
- **F1:** primeiro passo do `purchasing` no frontend (ler o `README.md` da feature; `PurchasingView` não é tocado); mexe fora da feature **como a spec prevê** (`navigation.ts` `SUPPLIERS_ROUTE_NAME`, `inventory/route.ts` `createInventoryRoutes(extraChildren)`, `router.ts`, `InventoryView.vue` botão com `v-if="canEdit"`, com testes); a rota-filha `fornecedores` exige `admin`/`stockist` (o guard exige **todos** os registros casados). Pronto: 27 casos e verificação visual da Lista relatada.
- **F2:** componentes compartilhados `SupplierDataFields` (slot `#extra`), `SupplierVendorsEditor`, `VendorPrimaryRadio` (rádio **nativo**; só `shared/components/` importa `reka-ui`), schema `supplier-form.schema.ts`, `toCreatePayload`; sucesso navega ao Editar com `state: { created: true }` (a rota só existe em F3: teste com mock, navegador depois de F3). Pronto: 26 casos.
- **F3:** rota `/estoque/fornecedores/:supplierId` com `meta.title 'Fornecedor'` estático; `buildUpdatePayload` só com o que mudou; `409 SUPPLIER_CHANGED` e `VENDOR_NOT_FOUND` → "Recarregar e descartar minhas alterações"; confirmações ao inativar, descartar e sair (`onBeforeRouteLeave` + `beforeunload`); deixar documentado o ponto de inserção para F4. Pronto: 37 casos.
- **F4:** altera `useSupplierEditForm` e `useSaveSupplier` da 03 (nota de revisão nela); `usePendingItemChanges` guarda o diff (máx. 100) e a **página** de cada alteração; desvínculo desfazível sem confirmação; vínculos novos na página 1 com selo "Novo"; `BaseDecimalInput` emite string com 4 casas; vincular exige Situação "Ativo" **no formulário**. Pronto: 50 casos, testes das 02 e 03 passando e verificação visual do Editar completo.

## 3. Gate entre as sessões

| Frontend | Espera do backend | Antes do gate |
|----------|-------------------|---------------|
| F1, F2, F3 | **Inventory 52** em `completed/` no `origin` | Escrever e testar com API simulada; pilha real "não verificada" |
| F4 | **Inventory 53** em `completed/` no `origin` | Idem |

Procedimento (skill `series`, `sessoes-paralelas.md` §3): `git fetch origin <branch-do-backend>`; conferir a spec em `.agent/specs/inventory/completed/`; só então `git merge --no-edit`, preservando as duas partes nos docs; ler o **contrato real** no código e comparar com a spec de frontend (divergência: **parar e perguntar**: `code`, `field`, `expected_updated_at`, formato do `PATCH`, paginação de `/items`, `item-options`). O backend avisa por mensagem só o que destrava passo (Inventory 52 e 53: `<Spec NN> concluída; commit <hash> em origin/<branch>`); o gate é a fonte da verdade.

## 4. Branches e entrega

Opção A recomendada (skill `series`): backend em `feat/purchasing`, frontend em `feat/purchasing-front` a partir dela, com merge do backend antes de cada passo dependente e volta no fechamento; a escolha é do usuário. Um commit por spec (inglês, Conventional Commits); **um único PR para a `develop`** no fim, só a pedido; `develop` → `main` só após a verificação da §5 e a suíte do backend contra produção ou "não verificada". Docs compartilhados: cada sessão **acrescenta** no fim da seção, sem reordenar. Migrações novas vão para produção junto; nenhuma já aplicada é editada; backend e frontend são promovidos juntos.

## 5. Verificação final (skill `verify`, backend e frontend locais, no navegador)

1. Admin abre Estoque → "Fornecedores": lista vazia com chamada para cadastrar. 2. Cadastra com dois vendedores, um principal: vai ao Editar com o aviso, principal marcado. 3. Troca o principal, remove o outro, altera telefone: barra com "N alterações"; trocar de rota pede confirmação. 4. Vincula dois insumos, define preço, desvincula um (e desfaz) e salva: um Salvar grava tudo. 5. Edita o preço pelo diálogo: unidade de exibição e origem no histórico. 6. Duas abas, salva numa e depois na outra: `SUPPLIER_CHANGED` e "Recarregar". 7. Inativa e tenta vincular no mesmo Salvar: `SUPPLIER_INACTIVE`, nada gravado. 8. Estoquista edita; cozinheiro pelo endereço vê "Acesso negado" e não vê o botão. 9. Entrada via API com fornecedor vinculado: preço atualizado e histórico com origem `purchasing`/Entrada. Falha de ambiente = "não verificado, com o motivo"; se bloquear critério de aceite, perguntar (`AGENT.md` §7).

## 6. Fechamento e fora do roteiro

Ordem da skill `series` (`sessoes-paralelas.md` §9): integrar, suítes completas dos dois lados, revisão do diff completo (`code-review` §3), verificação da §5, banco de produção ou "não verificado", docs (`SUMMARY.md` e `CHANGELOG.md` de `inventory` e `purchasing`, aprendizados, `AGENT.md` §1 e `CODEMAP.md`, revisões do design executadas), `python3 .agent/tools/check_harness.py` e **um** PR a pedido. **Fora:** fornecedor no detalhe do insumo (I-01, I-02) e na Nova movimentação (I-03), sem frame (specs próprias depois); Onda 2 e Onda 3 ([ACORDO](../../docs/purchasing/ACORDO.md) §5); extrair o `purchasing` do `inventory` (decisão 7). Pedido fora disso é escopo novo: parar e perguntar.
