# Purchasing — Histórico de alterações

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
