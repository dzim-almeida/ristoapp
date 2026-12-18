# `frontend/src/features/purchasing/` — Compras e Fornecedores

> Fornecedores (Onda 1 de Compras, rotas no módulo Estoque) e o placeholder `/compras`.

## Propósito

A feature guarda o frontend de **Fornecedores** (Purchasing 01 a 04): lista, cadastro, edição, insumos e preços. Até a Onda 3 as rotas ficam penduradas em `estoque` (`/estoque/fornecedores`, só admin e estoquista), e `router.ts` entrega `supplierRoutes` ao `createInventoryRoutes`. O placeholder `/compras` (`PurchasingView`) continua como estava (NAV-01).

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `supplierRoutes` (filhas de `estoque`), nomes de rota de cadastro e edição e `purchasingRoutes` (o placeholder) |
| `constants.ts` | Tamanhos de página, limites (insumos por Salvar, fornecedores por insumo), atraso da busca, rótulos de origem e unidade, e `purchasingKeys` (chaves do TanStack Query) |
| `types.ts` | Tipos derivados dos schemas e dos filtros da lista |
| `utils.ts` | Substantivos, contagem de vendedores, data, linha de vendedor nova, `toCreatePayload`, `toFormField` e a edição (`toEditValues`, `buildUpdatePayload`, `countChanges`) e os insumos (`formatUnitPrice`, `itemMeta`, `pendingOperations`, `toItemsBlock`, `toItemErrors`) |
| `service.ts` | `supplierService` (inclui `listSupplierItems` e `listItemOptions`): chamadas à API `/inventory/suppliers`, validadas com zod |
| `schemas/` | Respostas da API, filtros da lista na URL e o formulário do fornecedor (`supplier-form.schema.ts`, compartilhado com a edição), os vínculos (`supplier-item.schema.ts`) e o preço (`supplier-price.schema.ts`) |
| `composables/` | `useSupplierFilters` (filtros na URL), `useSuppliers` (página da lista), `useCreateSupplier` (cadastro e erros da API), `useLeaveGuard` (confirmação de sair com alterações), `useSupplier` (a fotografia do fornecedor), `useSupplierEditForm`, `useSaveSupplier` (o Salvar único), `usePendingItemChanges`, `useSupplierItems`, `useItemOptions` e `useNotice` |
| `components/` | `SupplierFilters`, `SuppliersTable`, `SupplierActionsMenu`; `SupplierCreateForm`, `SupplierDataFields`, `SupplierVendorsEditor` e `VendorPrimaryRadio` (rádio nativo, sem `reka-ui`); `SupplierEditForm`, `SupplierStatusField`, `SupplierSaveBar`, `SupplierItemsSection`, `SupplierItemsTable`, `ItemSearchField` e `SupplierPriceDialog` (edição e insumos) |
| `views/` | `SuppliersView` (a lista), `SupplierCreateView` (cadastro), `SupplierEditView` (edição) e `PurchasingView` (placeholder) |

## Dependências

- Usa `shared/api`, `shared/components`, `shared/utils/phone` e `shared/layout` (o nome `SUPPLIERS_ROUTE_NAME` mora em `shared/layout/MainLayout/navigation.ts`).
- Nenhuma outra feature importa esta; só `router.ts` a compõe.

## Testes

`*.test.ts` ao lado de cada arquivo (service, schemas, tabela e tela). Os testes de rota ficam em `features/inventory/route.test.ts`.

## Docs e specs

- [`docs/purchasing/`](../../../../.agent/docs/purchasing/README.md) e [`specs/purchasing/`](../../../../.agent/specs/purchasing/README.md)
- [`nav/SUMMARY.md`](../../../../.agent/docs/nav/SUMMARY.md): rotas da área autenticada
