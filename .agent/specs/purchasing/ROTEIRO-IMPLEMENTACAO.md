# Roteiro de implementação — Fornecedores (Onda 1 de `purchasing`)

_Criado em 2026-12-18. Todas as specs abaixo estão aprovadas pelo usuário e em backlog._

> **Decisões do usuário que moldam este roteiro (2026-12-18):** (1) as recomendações das perguntas Q1 a Q4 do backend e as cinco decisões abertas do frontend foram aprovadas; (2) **Fornecedores ficam no menu Estoque até a Onda 3** (botão "Fornecedores" na Visão Geral de Estoque; `/compras` continua o placeholder), [Revisão 1 da Purchasing 01](./completed/SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md); (3) o backend desta série são as Inventory 52 a 54, o frontend são as Purchasing 01 a 04.

Este roteiro diz **em que ordem** implementar as sete specs da Onda 1, **qual módulo** cada uma ativa na skill `doc`, **o que espera de quem** (gate entre as duas sessões) e **o que conferir** antes de passar para a próxima. Ele não substitui as specs: o que fazer está nelas; aqui estão a ordem, as dependências e os pontos de atenção. Em conflito, vale o roteiro para a ordem e a spec para o conteúdo.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

---

## 1. Como usar

1. Cada sessão segue o `AGENT.md` §3 e a skill `doc` para **cada** spec: ler os docs do módulo, ativar, implementar, revisar (`code-review`, formato da §3), concluir, documentar.
2. A série atravessa **dois módulos** na skill `doc`: `inventory` (backend, Inventory 52 a 54) e `purchasing` (frontend, Purchasing 01 a 04). A coluna "Módulo" da §3 diz qual usar em cada passo.
3. **Uma spec ativa por vez em cada branch** (skill `doc` §3). Com as duas camadas em paralelo, cada branch tem a sua `specs/active/` (opção A de branches, §5).
4. Ao retomar numa sessão nova, abra este arquivo, veja a primeira linha da §3 da sua camada que ainda não está em `completed/` e siga dali.

### 1.1. Leitura obrigatória antes do primeiro passo

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/purchasing/ACORDO.md`](../../docs/purchasing/ACORDO.md) | As 21 decisões numeradas que as specs citam; §3 (fornecedores no menu Estoque até a Onda 3) |
| [`@/docs/purchasing/figma/LINKS.md`](../../docs/purchasing/figma/LINKS.md) | Frames aprovados de Fornecedores (Lista, Cadastrar, Editar) e divergências intencionais |
| [`@/docs/purchasing/figma/REVISOES-DAS-SPECS.md`](../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) | O que o design pediu mudar nas Inventory 52 e 53 (Revisão 1, já aplicada) |
| [`./README.md`](./README.md) | Índice da série, rotas e endpoints da Onda 1 |

---

## 2. Visão geral

```mermaid
flowchart LR
  I52["B1. Inventory 52<br/>fornecedores e vendedores"] --> I53["B2. Inventory 53<br/>vínculo, preço e histórico"]
  I53 --> I54["B3. Inventory 54<br/>fornecedor na Entrada<br/>e contrato"]
  I52 -.gate.-> P01["F1. Purchasing 01<br/>base e lista"]
  P01 --> P02["F2. Purchasing 02<br/>cadastrar"]
  P02 --> P03["F3. Purchasing 03<br/>editar, Salvar único"]
  I53 -.gate.-> P04["F4. Purchasing 04<br/>insumos e preços"]
  P03 --> P04
```

As setas pontilhadas são o **gate** entre as sessões (§4). A Inventory 54 **não destrava nenhum passo de frontend desta série**: o fornecedor na Nova movimentação e no detalhe do insumo ainda não têm frame nem spec de frontend.

---

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| B1 | [Inventory 52](../inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) — fornecedores e vendedores | `inventory` | Backend | — | `tdd`, `migration` |
| B2 | [Inventory 53](../inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) — vínculo, preço e histórico | `inventory` | Backend | B1 | `tdd`, `migration` |
| B3 | [Inventory 54](../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) — fornecedor na Entrada, origem `purchasing`, contrato | `inventory` | Backend | B1, B2 | `tdd`, `migration` |
| F1 | [Purchasing 01](./completed/SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) — base de Fornecedores e Lista | `purchasing` | Frontend | Gate B1 | `tdd`, `design` |
| F2 | [Purchasing 02](./completed/SPEC-02-FRONT-SUPPLIER-CREATE-PURCHASING.md) — cadastrar fornecedor | `purchasing` | Frontend | F1, Gate B1 | `tdd`, `design` |
| F3 | [Purchasing 03](./completed/SPEC-03-FRONT-SUPPLIER-EDIT-PURCHASING.md) — editar, situação, vendedores e Salvar único | `purchasing` | Frontend | F2, Gate B1 | `tdd`, `design` |
| F4 | [Purchasing 04](./completed/SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES-PURCHASING.md) — insumos e preços no Editar | `purchasing` | Frontend | F3, Gate B2 | `tdd`, `design` |

Todas terminam com a skill `code-review` e a §7 da skill `doc`.

### 3.1. B1 — Inventory 52: fornecedores e vendedores (backend)

- **Migração primeiro** (skill `migration`): `suppliers` e `supplier_vendors`, FK composta e índice parcial com `postgresql_where`. Encadear no head do momento (`uv run alembic heads`; a spec cita `da9b1aaa41cd`). Revisar o autogenerate à mão. Teste com `upgrade` e `downgrade -1` no banco local: **o `downgrade` pede confirmação ao usuário** (`AGENT.md` §6.2), e a pergunta diz que ele apaga as tabelas que desfaz.
- **Contrato revisto (Revisão 1):** o `PATCH /suppliers/{supplier_id}` é a **gravação única e atômica** (campos, situação, `vendors` como lista completa, `expected_updated_at` → `409 SUPPLIER_CHANGED`). As rotas por vendedor continuam existindo, para o detalhe do insumo e usos futuros. O frontend lê a spec e o código mergeado, não a memória: o `field` dos erros usa caminhos (`vendors.1.phone`).
- **Pronto quando:** os 37 casos passam (inclui os de migração 31 e 32, só com Postgres local) e `uv run alembic check` não acusa diferença.

### 3.2. B2 — Inventory 53: vínculo, preço e histórico (backend)

- **Migração** (skill `migration`): `UNIQUE (company_id, id)` em `inventory_items` (alvo das FKs compostas), tabelas de vínculo e histórico de preço.
- **Bloco `items` do `PATCH` da Inventory 52** (Revisão 1): diferença com `link`, `set_price`, `unlink`, até 100 operações, cada insumo uma vez; regras avaliadas contra a situação **final** do fornecedor; ordem de travas insumos por `id` → fornecedor → vínculos. As funções de escrita não fazem `commit` e servem às rotas por par.
- Rota nova `GET /suppliers/{supplier_id}/item-options` (até 20, com `is_linked` e `at_supplier_limit`); `GET /suppliers/{supplier_id}/items` **sem** `search`.
- Teste de concorrência com conexões reais (`committed_company`), como a spec pede.
- **Pronto quando:** os 43 casos passam (inclui `downgrade`, mesma confirmação do B1) e `alembic check` está limpo.

### 3.3. B3 — Inventory 54: fornecedor na Entrada e contrato (backend)

- Altera código de produção do ledger existente (`stage_movement`, `reverse_movement` → `stage_reversal`, `summary_totals`). A lista exata está em "Arquivos afetados" da spec; as testes que esperam `PRODUCTION_MOVEMENT_NOT_REVERSIBLE` **não mudam**.
- `tests/test_architecture.py` troca `("movements.py", "reverse_movement")` por `("movements.py", "stage_reversal")` e passa a exigir os 5 nomes novos em `INVENTORY_PUBLIC_API`: arquivo de apoio, previsto na spec.
- A migração recria o `CHECK origin_valid` (origem `purchasing`).
- **Não destrava frontend** desta série: pode rodar enquanto o frontend trabalha em F2 a F4.
- **Pronto quando:** os 36 casos passam e a suíte inteira do backend continua verde (a mudança toca o ledger).

### 3.4. F1 — Purchasing 01: base e Lista (frontend)

- **Primeiro passo do módulo `purchasing` no frontend**: ler o `README.md` de `frontend/src/features/purchasing/` (hoje só o placeholder `PurchasingView`, que **não é tocado**: `/compras` continua em desenvolvimento).
- Mexe em código de produção fora da feature, **previsto na spec** (não é divergência): `shared/layout/MainLayout/navigation.ts` (constante `SUPPLIERS_ROUTE_NAME`), `features/inventory/route.ts` (`createInventoryRoutes(extraChildren)`), `router.ts` e `features/inventory/views/InventoryView.vue` (botão "Fornecedores", `v-if="canEdit"`), com os testes de cada um. Conferir o `README.md` das pastas tocadas.
- A rota-filha `fornecedores` exige `admin`/`stockist` mesmo com o pai `estoque` aceitando o cozinheiro: o guard exige **todos** os registros casados.
- Rodar com a **API simulada** se o gate do B1 não abriu (§4): verificação contra a pilha real fica "não verificada" até lá.
- **Pronto quando:** os 27 casos passam e a verificação visual da Lista (Figma `Fornecedores 01`) está relatada.

### 3.5. F2 — Purchasing 02: cadastrar (frontend)

- Componentes compartilhados com o Editar: `SupplierDataFields` (slot `#extra`), `SupplierVendorsEditor`, `VendorPrimaryRadio` (rádio **nativo**, [Revisão 2](./completed/SPEC-02-FRONT-SUPPLIER-CREATE-PURCHASING.md): só `shared/components/` importa `reka-ui`, e o `npm run lint` recusa o resto).
- Schema `supplier-form.schema.ts` e `toCreatePayload`; depois do sucesso, navegar ao Editar com `state: { created: true }` (aviso `SUPPLIER_CREATED_NOTICE`). **A rota do Editar só existe em F3**: até lá, o teste cobre o `router.push` com mock e a verificação no navegador fica para depois de F3.
- **Pronto quando:** os 26 casos passam e a verificação visual do Cadastrar está relatada.

### 3.6. F3 — Purchasing 03: editar, situação, vendedores e Salvar único (frontend)

- Rota `/estoque/fornecedores/:supplierId` com `meta.title 'Fornecedor'` estático (o nome do fornecedor vai no `h1`, não no breadcrumb).
- `buildUpdatePayload` envia **só o que mudou** (`vendors` sempre como lista completa); `expected_updated_at` vem do último `GET`; `409 SUPPLIER_CHANGED` e `VENDOR_NOT_FOUND` abrem o alerta "Recarregar e descartar minhas alterações".
- Três confirmações: inativar ao salvar, descartar e sair com alterações (`onBeforeRouteLeave` + `beforeunload`).
- Deixar o **ponto de inserção** da seção de insumos documentado: F4 acrescenta em `useSupplierEditForm` e `useSaveSupplier`.
- **Pronto quando:** os 37 casos passam e a verificação visual do Editar (sem insumos ainda) está relatada.

### 3.7. F4 — Purchasing 04: insumos e preços no Editar (frontend)

- **Altera `useSupplierEditForm` e `useSaveSupplier` da Purchasing 03** (spec concluída): acrescentar nota de revisão nela (§ "Arquivos afetados" da 04 já lista).
- `usePendingItemChanges` guarda o diff (`link`/`setPrice`/`unlink`, máx. 100 operações) e a **página** de cada alteração, para os erros `items.link.0.item_id` levarem à página certa. O desvínculo é desfazível, sem confirmação; vínculos novos aparecem na página 1 com o selo "Novo".
- `BaseDecimalInput` emite string com 4 casas (`"24.5000"`): os testes e o payload partem disso.
- Vincular exige Situação "Ativo" **no formulário** (regra contra a situação final).
- **Pronto quando:** os 50 casos passam, os testes das Purchasing 02 e 03 continuam passando e a verificação visual do Editar completo está relatada.

---

## 4. Gate entre as sessões

Autoridade deste roteiro. O frontend roda o gate **antes** de cada passo marcado, não depois:

| Frontend | Espera do backend | Antes do gate |
|----------|-------------------|---------------|
| F1, F2, F3 | **Inventory 52** em `completed/` no `origin` | Pode escrever e testar com a API simulada; a verificação na pilha real fica "não verificada" |
| F4 | **Inventory 53** em `completed/` no `origin` | Idem |
| — | Inventory 54 | Nada: o frontend desta série não a consome |

Procedimento (skill `series`, `sessoes-paralelas.md` §3):

1. `git fetch origin <branch-do-backend>`;
2. conferir que `SPEC-52…` (ou `SPEC-53…`) está em `.agent/specs/inventory/completed/` no `origin`;
3. só então `git merge --no-edit origin/<branch-do-backend>`, resolvendo conflitos de docs **preservando as duas partes**;
4. ler o **contrato real** no código mergeado e comparar com a spec de frontend; divergência: **parar e perguntar**. Pontos que mais importam: nomes de `code` e caminhos de `field` dos erros, `expected_updated_at`, o formato do `PATCH` (`vendors` lista completa; `items` diff), a paginação de `/items` e o formato de `item-options`.

O backend avisa por mensagem só as specs que destravam passo: Inventory 52 e Inventory 53 (`<Spec NN> concluída; commit <hash> em origin/<branch>`). O gate é a fonte da verdade; a mensagem só acorda a sessão.

---

## 5. Branches e entrega

- **Opção A recomendada** (skill `series`): backend em `feat/purchasing` (a branch da série), frontend em `feat/purchasing-front`, criada a partir dela; o frontend faz o merge do backend antes de cada passo dependente e, no fechamento, a branch do frontend volta para a da série. **A escolha é do usuário antes de criar as sessões** (A, B ou C).
- Um commit por spec concluída, em inglês, Conventional Commits. **Um único PR para a `develop`** no fim, só quando o usuário pedir. `develop` → `main` só depois da verificação da §6 e de a suíte do backend ter passado contra o banco de produção ou ficado como "não verificada".
- Nos arquivos de docs compartilhados (`CHANGELOG.md`, índices, `CODEMAP.md`, `AGENT.md`), cada sessão **acrescenta** linhas no fim da seção, sem reordenar nem reformatar.
- Migrações novas (B1, B2, B3) vão para produção junto com o resto; nenhuma migração já aplicada é editada. Backend e frontend são promovidos juntos: o botão "Fornecedores" só aparece com as rotas da Inventory 52 no ar.

## 6. Verificação final da série

Depois de F4 e B3, na branch integrada, com backend e frontend locais (`docker compose up`), em sessão dedicada (skill `verify`), no navegador:

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| 1 | Admin abre Estoque → "Fornecedores" | Lista vazia com chamada para cadastrar; botão "Novo fornecedor" |
| 2 | Cadastra fornecedor com dois vendedores, um principal | Vai ao Editar com o aviso de criado; o principal marcado |
| 3 | No Editar, troca o principal, remove o outro, altera o telefone | Barra de Salvar mostra "N alterações"; trocar de rota pede confirmação |
| 4 | Vincula dois insumos, define preço, desvincula um (e desfaz) e salva | Um único Salvar grava tudo; os insumos aparecem com preço e origem |
| 5 | Edita o preço pelo diálogo "Editar preço" | Valor com unidade de exibição; histórico registra a origem |
| 6 | Abre o mesmo fornecedor em duas abas; salva numa, depois na outra | A segunda recebe o alerta `SUPPLIER_CHANGED`; "Recarregar" descarta e mostra o salvo |
| 7 | Inativa o fornecedor e tenta vincular no mesmo Salvar | Erro `SUPPLIER_INACTIVE` no formulário, nada gravado |
| 8 | Estoquista acessa os fornecedores; cozinheiro tenta pelo endereço | Estoquista edita; cozinheiro vê "Acesso negado" e não vê o botão |
| 9 | Entrada em Movimentações com fornecedor vinculado (via API, a tela ainda não tem o campo) | Preço do vínculo atualizado e histórico com origem `purchasing`/Entrada (Inventory 54) |

Falha de ambiente (Docker, porta, navegador) é "não verificado, com o motivo"; se bloquear um critério de aceite, perguntar ao usuário (`AGENT.md` §7).

## 7. Fechamento (depois de B3 e F4 em `completed/`)

Ordem da skill `series` (`sessoes-paralelas.md` §9): integrar, suítes completas dos dois lados, revisão do diff completo no formato da `code-review` §3, verificação da §6, banco de produção ou "não verificado", docs (`SUMMARY.md` e `CHANGELOG.md` de `inventory` e `purchasing`, aprendizados, `AGENT.md` §1 e `CODEMAP.md`, linha do módulo `purchasing`, marcar as revisões do design como executadas), `python3 .agent/tools/check_harness.py` e **um** PR só quando o usuário pedir.

## 8. Fora deste roteiro

- Fornecedor no **detalhe do insumo** (I-01, I-02) e fornecedor na **Nova movimentação** (I-03): sem frame, specs próprias depois do design.
- Onda 2 (pedido, recebimento, estorno) e Onda 3 (recorrência, visão geral, análise de preços; aí o botão Fornecedores passa para Compras): [ACORDO](../../docs/purchasing/ACORDO.md) §5.
- Extrair o `purchasing` do `inventory`: decisão 7, depois.

Se o usuário pedir algo disso durante a série, é escopo novo: pare e pergunte (`AGENT.md` §7).
