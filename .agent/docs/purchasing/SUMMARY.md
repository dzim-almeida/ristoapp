# Purchasing — Resumo da implementação

_Última atualização: 2026-12-18 (Purchasing 01)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Frontend | Lista de fornecedores em `/estoque/fornecedores` (busca, situação, vendedor principal, insumos, cartões no celular), botão "Fornecedores" na Visão Geral de Estoque e a base da feature (`service`, schemas, chaves) | Purchasing 01 |

Backend dos fornecedores (Inventory 52 a 54) está no módulo `inventory`: ver `docs/inventory/SUMMARY.md`.

## Arquivos principais
- `frontend/src/features/purchasing/` (README da pasta indexa o primeiro nível)

## Como usar / integrar
- `router.ts` entrega `supplierRoutes` ao `createInventoryRoutes`; `SUPPLIERS_ROUTE_NAME` vive em `shared/layout/MainLayout/navigation.ts`.

## Pendências conhecidas
- Cadastrar, editar, vendedores, insumos e preços (Purchasing 02 a 04). Até lá os links "Cadastrar" e "Editar" só abrem tela depois da 02 e da 03.
- Verificação contra a pilha real (backend local): não feita nesta spec; a lista foi verificada no navegador com a API simulada.
