# Purchasing — Resumo da implementação

_Última atualização: 2026-12-18 (Purchasing 03)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Frontend | Lista de fornecedores em `/estoque/fornecedores` (busca, situação, vendedor principal, insumos, cartões no celular), botão "Fornecedores" na Visão Geral de Estoque e a base da feature (`service`, schemas, chaves) | Purchasing 01 |
| Frontend | Cadastrar fornecedor em `/estoque/fornecedores/novo` (dados, vendedores com principal, erros por campo, confirmação de descarte) | Purchasing 02 |
| Frontend | Editar fornecedor em `/estoque/fornecedores/:supplierId`: dados, situação, vendedores, Salvar único com `expected_updated_at`, recarregar em conflito | Purchasing 03 |

Backend dos fornecedores (Inventory 52 a 54) está no módulo `inventory`: ver `docs/inventory/SUMMARY.md`.

## Arquivos principais
- `frontend/src/features/purchasing/` (README da pasta indexa o primeiro nível)

## Como usar / integrar
- `router.ts` entrega `supplierRoutes` ao `createInventoryRoutes`; `SUPPLIERS_ROUTE_NAME` vive em `shared/layout/MainLayout/navigation.ts`.

## Pendências conhecidas
- Cadastrar, editar, vendedores, insumos e preços (Purchasing 02 a 04). Até lá os links "Cadastrar" e "Editar" só abrem tela depois da 02 e da 03.
- Verificação contra a pilha real (backend local): não feita nesta spec; a lista foi verificada no navegador com a API simulada.
