# `frontend/src/features/purchasing/` — Compras e Fornecedores

> Fornecedores (Onda 1 de Compras, rotas no módulo Estoque) e o placeholder `/compras`.

## Propósito

A feature guarda o frontend de **Fornecedores** (Purchasing 01 a 04): lista, cadastro, edição, insumos e preços. Até a Onda 3 as rotas ficam penduradas em `estoque` (`/estoque/fornecedores`, só admin e estoquista), e `router.ts` entrega `supplierRoutes` ao `createInventoryRoutes`. O placeholder `/compras` (`PurchasingView`) continua como estava (NAV-01).

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `supplierRoutes` (filhas de `estoque`), nomes de rota de cadastro e edição e `purchasingRoutes` (o placeholder) |
| `constants.ts` | Tamanho de página, atraso da busca e `purchasingKeys` (chaves do TanStack Query) |
| `types.ts` | Tipos derivados dos schemas e dos filtros da lista |
| `utils.ts` | Substantivos, contagem de vendedores e data |
| `service.ts` | `supplierService`: chamadas à API `/inventory/suppliers`, validadas com zod |
| `schemas/` | Respostas da API e filtros da lista na URL |
| `composables/` | `useSupplierFilters` (filtros na URL) e `useSuppliers` (página da lista) |
| `components/` | `SupplierFilters`, `SuppliersTable` e `SupplierActionsMenu` |
| `views/` | `SuppliersView` (a lista) e `PurchasingView` (placeholder) |

## Dependências

- Usa `shared/api`, `shared/components`, `shared/utils/phone` e `shared/layout` (o nome `SUPPLIERS_ROUTE_NAME` mora em `shared/layout/MainLayout/navigation.ts`).
- Nenhuma outra feature importa esta; só `router.ts` a compõe.

## Testes

`*.test.ts` ao lado de cada arquivo (service, schemas, tabela e tela). Os testes de rota ficam em `features/inventory/route.test.ts`.

## Docs e specs

- [`docs/purchasing/`](../../../../.agent/docs/purchasing/README.md) e [`specs/purchasing/`](../../../../.agent/specs/purchasing/README.md)
- [`nav/SUMMARY.md`](../../../../.agent/docs/nav/SUMMARY.md): rotas da área autenticada
