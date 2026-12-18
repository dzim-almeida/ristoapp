# Purchasing — Resumo da implementação

_Última atualização: 2026-12-18 (specs de frontend da Onda 2)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Frontend | Lista de fornecedores em `/estoque/fornecedores` (busca, situação, vendedor principal, insumos, cartões no celular), botão "Fornecedores" na Visão Geral de Estoque e a base da feature (`service`, schemas, chaves) | Purchasing 01 |
| Frontend | Cadastrar fornecedor em `/estoque/fornecedores/novo` (dados, vendedores com principal, erros por campo, confirmação de descarte) | Purchasing 02 |
| Frontend | Editar fornecedor em `/estoque/fornecedores/:supplierId`: dados, situação, vendedores, Salvar único com `expected_updated_at`, recarregar em conflito | Purchasing 03 |
| Frontend | Insumos e preços no Editar fornecedor: tabela paginada, busca e vínculo, preço por unidade de exibição, desvincular, alterações pendentes enviadas como bloco `items` no Salvar único | Purchasing 04 |

Backend dos fornecedores (Inventory 52 a 54) está no módulo `inventory`: ver `docs/inventory/SUMMARY.md`.

## Arquivos principais
- `frontend/src/features/purchasing/` (README da pasta indexa o primeiro nível)

## Como usar / integrar
- `router.ts` entrega `supplierRoutes` ao `createInventoryRoutes`; `SUPPLIERS_ROUTE_NAME` vive em `shared/layout/MainLayout/navigation.ts`.

## Pendências conhecidas
- Fornecedor no detalhe do insumo (`GET /items/{item_id}/suppliers` e rotas por par) e na Nova movimentação (Inventory 54): sem tela ainda.
- Onda 2 de Compras (compra, Pedido por fornecedor, entrega e recebimento): specs de backend revisadas depois do design (Revisão 1, `figma/REVISOES-ONDA-2.md`); specs de frontend Purchasing 05 a 09 e Transactions 22 aprovadas (roteiro em `specs/purchasing/ROTEIRO-IMPLEMENTACAO-ONDA-2.md`); falta a Revisão 2 da Purchasing 02 (backend). Onda 3 (recorrência, Visão Geral, análise de preços): em planejamento.
- Verificação contra a pilha real (backend local): não feita; Lista, Cadastrar, Editar e Insumos e preços foram verificados no navegador com a API simulada.
