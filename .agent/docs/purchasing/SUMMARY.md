# Purchasing — Resumo da implementação

_Última atualização: 2026-12-23 (Purchasing 20: compras abertas e listas na troca de unidade do insumo); 2026-12-19 (Onda 3 de Compras implementada: backend Inventory 55 Revisão 3 e Purchasing 10 a 13; frontend Purchasing 14 a 19)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Frontend | Lista de fornecedores em `/estoque/fornecedores` (busca, situação, vendedor principal, insumos, cartões no celular), botão "Fornecedores" na Visão Geral de Estoque e a base da feature (`service`, schemas, chaves) | Purchasing 01 |
| Frontend | Cadastrar fornecedor em `/estoque/fornecedores/novo` (dados, vendedores com principal, erros por campo, confirmação de descarte) | Purchasing 02 |
| Frontend | Editar fornecedor em `/estoque/fornecedores/:supplierId`: dados, situação, vendedores, Salvar único com `expected_updated_at`, recarregar em conflito | Purchasing 03 |
| Frontend | Insumos e preços no Editar fornecedor: tabela paginada, busca e vínculo, preço por unidade de exibição, desvincular, alterações pendentes enviadas como bloco `items` no Salvar único | Purchasing 04 |
| Backend | Módulo `purchasing`: compra e rascunho (`CP-NNNN`, `/purchases`), Pedido derivado por fornecedor, "Fazer compra", cancelar e descartar; leitura com estoque, uso, previsão e última compra (Revisão 2); migração `345c6ac08893` | Purchasing 01 e 02 |
| Backend | "Insumos importantes" (`GET /purchases/recommendations`, sem quantidade nem valor sugeridos); entrega por fornecedor com Entradas no estoque, cancelar recebimento, corrigir valor e "Concluir compra" | Purchasing 03 e 04 |
| Backend | Leituras públicas que as Compras usam: consumo por ciclo validado (`stock_count`, Stock-Count 39) e fornecedor, preço e última compra (`inventory`, Inventory 55) | Stock-Count 39, Inventory 55 |
| Frontend | Lista de Compras em `/compras` (abas Compras e Rascunhos, busca, situação na URL) | Purchasing 05 |
| Frontend | Nova compra e rascunho (`/compras/nova`, `/compras/:id`): busca de insumos, quantidade por unidade ou fardo, fornecedor e preço de referência, estimativa, salvar, "Fazer compra", descartar, aviso de sair | Purchasing 06 |
| Frontend | Cartão "Sugestão de Compras" no rascunho (Incluir com o fornecedor sugerido e a quantidade em branco) | Purchasing 07 |
| Frontend | Compra Feita: resumo, um cartão por Pedido, registro da entrega, "Confirmar entrega", fornecedor inativo ou desvinculado (receber sem fornecedor) | Purchasing 08 |
| Frontend | Barra "Concluir compra" e "Cancelar compra", ⋯ do admin (Corrigir valor, Cancelar recebimento), compra Concluída e Cancelada em leitura com a trilha | Purchasing 09 |
| Frontend | Origem "Compras" em Movimentações (filtro e link `CP-NNNN`) | Transactions 22 |
| Frontend | Fornecedor opcional na Entrada da Nova movimentação, com o aviso de que o custo atualiza o preço dele | Transactions 23 |
| Frontend | Fornecedores no cadastro do insumo (escolha com preço opcional, gravado junto do insumo) | Inventory 58 e 59 |
| Frontend | Fornecedores no detalhe do insumo (cartão com preço, origem e data da última mudança; vincular, editar preço e desvincular) | Inventory 56 |
| Backend | Listas de compra (`/purchase-lists`): cadastro, edição com situação e insumos, exclusão, calendário indicativo (`next_dates`, `due_today`), fornecedor, última compra, preço e aviso por insumo, última compra e fornecedores na linha; migração `7d6ec646cf40` (listas, origem da compra e índices da Visão Geral); `LastPurchase.quantity_base` no `inventory` | Purchasing 10, Inventory 55 Revisão 3 |
| Backend | Origem da compra: `POST /purchases` com `source_list_id` e `source_list` (`id`, `name`) nas leituras; o nome é copiado na criação e sobrevive à exclusão da lista | Purchasing 11 |
| Backend | Visão Geral: `GET /purchases` com período (`date_from`, `date_to`) e `supplier_id`; `GET /purchases/summary` com os cartões do mês (compras, valor comprado, aguardando recebimento, rascunhos) | Purchasing 12 |
| Backend | Análise de preços da compra Concluída (`GET /purchases/{id}/price-analysis`): referência congelada × pago vigente por insumo, totais da compra e de cada Pedido e as parcelas do "resto da diferença" | Purchasing 13 |
| Frontend | Base da Onda 3: Fornecedores em `/compras/fornecedores` (o endereço antigo redireciona) e as rotas das listas | Purchasing 14 |
| Frontend | Listas de compra: lista, detalhe e "Nova lista"/Editar (recorrência indicativa, insumos, conflito `expected_updated_at`, excluir, inativar) | Purchasing 15 e 16 |
| Frontend | "Fazer compra" a partir da lista (`/compras/nova?lista=`), com origem "da lista …" na compra e na linha da Visão Geral; quantidade em branco "0 kg" e "N com quantidade zerada" em todo rascunho | Purchasing 17 |
| Frontend | Visão Geral de Compras: cartões do mês, filtros de período e fornecedor na URL, origem na linha e menu ⋯ (abrir, receber, análise, descartar, cancelar) | Purchasing 18 |
| Frontend | Análise de preços na compra Concluída (`?vista=analise`): resumo Estimado × Pago × Diferença, barra, efeito do preço e resto da diferença, cartão por Pedido | Purchasing 19 |
| Backend | Troca de unidade do insumo: linhas ainda não recebidas e listas passam para o insumo novo | Purchasing 20 |

Backend dos fornecedores (Inventory 52 a 54) está no módulo `inventory`: ver `docs/inventory/SUMMARY.md`.

## Arquivos principais
- `frontend/src/features/purchasing/` (README da pasta indexa o primeiro nível)

## Como usar / integrar
- `router.ts` entrega `supplierRoutes` ao `createInventoryRoutes`; `SUPPLIERS_ROUTE_NAME` vive em `shared/layout/MainLayout/navigation.ts`.

## Pendências conhecidas
- Fornecedor no detalhe do insumo (Inventory 56) e na Nova movimentação (Transactions 23) prontos; a lista de mudanças de preço fica para a Análise de preços da Onda 3 (a API não tem rota de histórico).
- Onda 3 (listas de compra, Visão Geral completa, Análise de preços e Fornecedores no menu Compras) **implementada em 2026-12-19**: backend Purchasing 10 a 13 (e Inventory 55 Revisão 3) e frontend Purchasing 14 a 19, em `feat/purchasing`, ainda sem PR. Verificação com a pilha real (1280 e 390 px) feita spec a spec; o cozinheiro sem acesso às Compras confirmado. Não verificado no navegador: o aviso `PURCHASE_NOT_COMPLETED` da Análise, a comparação visual com os frames novos (proxy sem imagem) e o perfil estoquista da série inteira. Os textos e estados sem frame (marcados "proposta" nas specs) valem como especificados e entram como Revisão se o usuário pedir diferente.
- Receber em outra unidade ou fardo, observação da entrega e corrigir a data da entrega: fora da Onda 2 (specs 08 e 09, "Fora do escopo").
- A FK composta `(company_id, delivery_id)` só garante a empresa, não a compra da entrega (Purchasing 01, Revisão 2): a integridade "entrega da mesma compra" é do serviço.
- Verificação no navegador contra a pilha real (backend e Vite locais, Playwright, 1280 e 390 px) em 2026-12-19: lista, Nova compra, salvar, "Fazer compra", entregas por Pedido (inclusive "Não veio" e fornecedor inativo com "Receber sem fornecedor"), Movimentações com a origem Compras, corrigir valor com senha errada e certa, cancelar recebimento, "Concluir compra", "Cancelar compra" e duas abas no mesmo rascunho. **Não verificados no navegador:** fluxos com estoquista e cozinheiro (ícone ⋯ e `/compras`, cobertos só por testes de componente e de rota), Sugestão com base de consumo (precisa de duas contagens validadas) e a comparação visual com os frames do Figma.
