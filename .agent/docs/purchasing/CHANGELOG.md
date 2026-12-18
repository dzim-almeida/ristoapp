# Purchasing — Histórico de alterações

## 2026-12-18 — Purchasing 02: cadastrar fornecedor (frontend)
**Módulos afetados:** purchasing (frontend).
### Adicionado
- Tela `/estoque/fornecedores/novo` ("Cadastrar fornecedor"): nome e descrição (contador `N/500`), vendedores no padrão das embalagens (nome, telefone com máscara, rádio "Principal", lixeira, botão tracejado, até 10) e o aviso "Insumos e preços". O primeiro vendedor nasce principal e a lixeira do principal fica desabilitada enquanto há outros.
- Erros por `code`: `SUPPLIER_ALREADY_EXISTS` no campo Nome; `VALIDATION_ERROR` por campo e por linha (`vendors.1.phone`); alerta geral nos demais.
- Saída com dados preenchidos pede "Descartar o cadastro?" (`useLeaveGuard`, também no fechamento da aba). Depois de salvar abre o Editar do novo fornecedor com `state.created` (a rota do Editar entra na Purchasing 03).
- `createSupplier` no `service`, `supplier-form.schema.ts`, `useCreateSupplier`, `SupplierDataFields` e `SupplierVendorsEditor`, reaproveitados na edição.
### Decisões
- Rádio "Principal" nativo (`<input type="radio">`), sem `reka-ui` (Revisão 2 da spec).

## 2026-12-18 — Purchasing 01: base de Fornecedores e Lista (frontend)
**Módulos afetados:** purchasing (frontend); inventory (frontend: botão na Visão Geral e `createInventoryRoutes`); nav (rota `/estoque/fornecedores`).
### Adicionado
- Lista de fornecedores em `/estoque/fornecedores` (admin e estoquista; o cozinheiro cai em `forbidden`): busca por fornecedor ou vendedor, filtro de situação, vendedor principal com telefone, nº de vendedores e de insumos, menu ⋮ com "Editar fornecedor", cartões no celular e os estados de carregando, erro, vazio e sem resultado. Filtros na URL (`busca`, `situacao`, `pagina`).
- Base da feature `purchasing`: `service.ts` (`listSuppliers`), schemas zod (`supplierSchema`, `vendorSchema`), `purchasingKeys`, constantes de limite.
- Botão "Fornecedores" na Visão Geral de Estoque (só admin e estoquista).
### Alterado
- `createInventoryRoutes(extraChildren)` no `inventory`; o `router.ts` pendura `supplierRoutes` sob `estoque`. `/compras` segue o placeholder.
### Decisões
- Fornecedores ficam no menu Estoque até a Onda 3 (decisão do usuário, Revisão 1 da spec).
- Selo de situação com ponto e linha inativa esmaecida, como no frame; o rodapé usa `BaseTableFooter` (UI-04), não o texto do frame.
