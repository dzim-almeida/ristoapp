# Revisões das specs pedidas pelo design da Onda 2 — `purchasing` (Compra e Pedido)

_2026-12-18 · Status: **aplicado** nas specs de backend como "Revisão 1" (Purchasing 01 a 04, Inventory 55, Stock-Count 39) e **confirmado pelo usuário em bloco (2026-12-18)**: as 10 decisões leves do §4, inclusive o texto do erro da Inventory 54 (Revisão 2, aplicada em `inventory/errors.py`)._

Base: frames aprovados em [`LINKS.md`](./LINKS.md) ("Pedidos 01 a 06", seção `2131:1511` do Figma), o [aprendizado](../learn/2026-12-18-orders-design-diverges-from-wave2-specs.md) que listou as divergências do design e a **nova decisão do usuário** de renomear (§1).

Legenda: **[Usuário]** decisão do usuário. **[Design]** o que os frames aprovados pedem. **[Decisão leve]** proposta desta sessão, aceita pela recomendação até o usuário dizer o contrário.

---

## 1. A mudança de nome: "Pedidos" vira "Compras" (e Pedido passa a ser o grupo do fornecedor)

**[Usuário]** "Vamos mudar novamente o nome de Pedidos para Compras, e dentro de Compras, com fornecedores diferentes, temos os Pedidos." Respostas ao lote de perguntas (2026-12-18): o Pedido é **agrupamento derivado** (sem tabela), o código é **`CP-NNNN`**, **Concluir e Cancelar valem para a compra inteira**, e os botões seguem o padrão do sistema e ficam **no fim da tela**. O Figma serve só de **exemplo e base**; o padrão estrito do sistema prevalece.

| Antes (decisão 2 do acordo) | Agora (decisão 22) |
|-----------------------------|--------------------|
| "Toda requisição de compra é **pedido**", código `PD-NNNN` | A requisição é a **Compra**, código `CP-NNNN`. Menu "Compras" (já era) |
| O fornecedor é só um campo por linha | **Pedido** = as linhas de **um fornecedor** dentro da Compra (mais o Pedido "Sem fornecedor"). Derivado das linhas; sem tabela, sem código, sem status gravado |
| Recebimento item a item | Recebimento por **entrega de um Pedido** (uma ação, tudo ou nada) |

Tradução de vocabulário (código em inglês, tela em PT-BR):

| Tela (PT-BR) | Código |
|--------------|--------|
| Compra, Nova compra, Compras (lista), `CP-0042` | `purchase`, `purchases`, `/purchases`, `code="CP-0042"`, tabelas `purchases`, `purchase_items`, `purchase_receipts`, `purchase_counters` |
| Pedido (de um fornecedor) | `orders[]` do `PurchaseOut` (`SupplierOrderOut`), sem tabela |
| Entrega | `purchase_deliveries`, `DeliveryOut` |
| Erros | `ORDER_*` viram `PURCHASE_*` (`PURCHASE_NOT_FOUND`, `PURCHASE_CHANGED`, `PURCHASE_EMPTY`, `PURCHASE_NOT_DRAFT`, `PURCHASE_NOT_PLACED`, ...) |
| Status: Rascunho, Feita, Concluída, Cancelada, "Recebendo" | `draft`, `placed`, `completed`, `cancelled`, `receiving` (concordância de gênero só na tela) |
| Status do Pedido: Aguardando, Parcial, Entregue | `awaiting`, `partial`, `delivered` (e `cancelled`) |

O Figma ainda diz "Pedidos", "Novo pedido", "Receber pedido", "Cancelar pedido", "Concluir pedido" e "PD-0042". Divergência intencional: **a spec vence**; a spec de frontend manda os textos "Compras", "Nova compra", "Receber compra", "Cancelar compra", "Concluir compra" e `CP-NNNN`, e o cartão de cada fornecedor é o **Pedido**.

---

## 2. Resumo por spec

| Spec | Muda? | O quê |
|------|-------|-------|
| Purchasing 01 | **Sim** | Renomeia tabelas e prefixo; **tabela nova `purchase_deliveries`**; `purchase_items.missed_delivery_id` ("Não veio"); `purchase_receipts.delivery_id`; migração com cinco tabelas; casos 17 a 22 |
| Purchasing 02 | **Sim** | Renomeia rota (`/purchases`), schemas e erros; `orders[]` com o fornecedor e o vendedor principal (§6.7a, casos 63 a 66) |
| Purchasing 03 | **Sim** | Sai quantidade sugerida, embalagem, preço de referência e total estimado; a regra do máximo vira só exclusão; casos reescritos (01 a 26) |
| Purchasing 04 | **Sim (reescrita das rotas)** | `POST .../deliveries` (por Pedido, tudo ou nada, "Não veio" pendente), `POST .../close` (Concluir compra), `cancel-receipt` só do recebido, `correct` na mesma entrega; sai a rota por item; só `total_value`; casos 01 a 51 |
| Inventory 55 | **Sim** | Leitura nova `get_supplier_summaries` (vendedor principal e telefone); `lock_stock_items` já é público |
| Stock-Count 39 | Só texto | "Nova compra" no lugar de "Novo pedido" |
| Inventory 54 (concluída) | **Sem mudança de contrato** | Ver §4 (texto de um erro) |

---

## 3. O que o design aprovado muda (divergências do aprendizado, agora aplicadas)

| Desenho | Spec antes | Aplicado em |
|---------|-----------|-------------|
| Entrega por fornecedor: todos os pendentes do Pedido numa ação, com uma confirmação | Receber item a item | Purchasing 04 §4.1, §6.1, D11, D12 |
| "Itens de um mesmo fornecedor só são recebidos juntos" | Recebimento por item independente | Purchasing 04 (rota por item sai) |
| "Não veio" deixa o item pendente para outra entrega, sem motivo | `cancel-receipt` de item pendente exigia motivo | Purchasing 04 (D3); Purchasing 01 `missed_delivery_id` |
| "Concluir pedido" cancela os pendentes com um motivo | Não existia | Purchasing 04 §4.4 e §6.3a; D15 |
| Valor total pago por insumo | `total_value` ou `unit_price` | Purchasing 04 (D13) |
| Data e hora da entrega, quem recebeu | `received_at` e `received_by_name` por recebimento | Purchasing 01 (`purchase_deliveries`) e 04 (`DeliveryOut`) |
| Várias entregas por fornecedor | Um recebimento por item | Purchasing 01 (`delivery_id`) |
| Vendedor principal e telefone no Pedido | `SupplierRefOut` só com `id` e `name` | Purchasing 02 (`OrderSupplierOut`), Inventory 55 (`get_supplier_summaries`) |
| Sugestões sem quantidade nem valor | `suggested_quantity`, `suggested_package`, `estimated_total` | Purchasing 03 (Revisão 1) |
| "Estoque", "Acaba em ~N dias", "previsão {data}" | `projected_balance`, `coverage_days`, `generated_at` | Só texto de tela (data = `generated_at` + `coverage_days`) |
| Cartão "Sem fornecedor" | `supplier` nulo na linha | Pedido "Sem fornecedor" (`supplier=null` em `orders[]`) |

---

## 4. Decisões leves (aceitas pela recomendação; o usuário confirma em bloco)

1. **Rota `/purchases`** (e não `/orders`): a Compra é o recurso. `orders[]` é só uma visão dentro do detalhe.
2. **Pedido sem tabela, status derivado** (`awaiting`, `partial`, `delivered`, `cancelled`) a partir das linhas; só **entrega** ganha tabela.
3. **Entrega cobre exatamente os pendentes do Pedido** (cada um "recebido" ou "Não veio"); tela velha não registra entrega parcial (`409 DELIVERY_ITEMS_MISMATCH`).
4. **Entrega sem nenhum recebido** é recusada (`422 DELIVERY_EMPTY`): se nada chegou, nada se registra.
5. **Correção de valor** fica na entrega do recebimento antigo e herda a data dele por padrão.
6. **Estorno do recebido** (cancelar recebimento) continua cancelando o item (decisão 16); ele **não** volta a pendente.
7. **Concluir compra** vale com qualquer papel de Compras (admin e estoquista), sem senha, porque só cancela pendentes (nada de estoque).
8. **Vendedor principal** vem do `inventory` (Inventory 55 Revisão 1), não da tela lendo Fornecedores.
9. **Código `CP-`**: o contador, a busca (`CP-0042`, `0042`, `42`) e o `reference_code` das Entradas passam a usar o prefixo novo. Entradas nunca gravadas de `purchasing` ainda (Onda 2 não implementada), então não há dado antigo.
10. **Texto do erro `PURCHASE_MOVEMENT_NOT_REVERSIBLE`** (Inventory 54, **já implementada** em `inventory/errors.py`): hoje diz "Entradas de pedidos de compra só podem ser estornadas pelo pedido, em Compras." Proposta: "Entradas de compras só podem ser estornadas pela compra, em Compras." **Confirmado pelo usuário e aplicado** (Revisão 2 da Inventory 54 e `inventory/errors.py`).

---

## 5. Ainda sem frame (a spec de frontend descreve o desenho mínimo e o usuário aprova antes)

Os da seção "Sem frame" de [`LINKS.md`](./LINKS.md), com o vocabulário novo:

- **Lista de Compras:** abas ou filtro de status, rascunhos por "atualizado em", busca por nome ou código, paginação, estados (carregando, vazio, erro, sem permissão).
- **Pop-ups:** descartar rascunho, estornar recebimento de insumo recebido (motivo e senha), corrigir valor (motivo e senha), cancelar compra (motivo). *(Concluir compra tem frame: Pedidos 06.)*
- **Compra Concluída e Cancelada:** a tela de recebimento em leitura, com o motivo.
- **Estados:** sem base de consumo, nenhuma sugestão, rascunho vazio, busca sem resultado, erros por linha (`ITEM_INACTIVE`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `UNIT_NOT_ALLOWED`, `PACKAGE_INACTIVE`, `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE`), `PURCHASE_CHANGED`, `PURCHASE_EMPTY`, erros da entrega (`DELIVERY_ITEMS_MISMATCH`, `DELIVERY_EMPTY`, valor não informado, `SUPPLIER_INACTIVE` e `SUPPLIER_NOT_LINKED` com "Receber sem fornecedor", `RECEIVED_AT_IN_FUTURE`, `INSUFFICIENT_STOCK`).
- **Posição dos botões Concluir compra e Cancelar compra:** **no fim da tela**, no padrão de botões do sistema (usuário, 2026-12-18); o frame 02 os mostra no topo e é só exemplo.
- **Celular.**
- **Fora do desenho e a decidir:** Movimentações mostrar a origem "Compras" (`origin=purchasing`, hoje o filtro só tem produção, vendas e contagem) e levar à compra `CP-NNNN`. Não há frame nem spec; é proposta para o usuário (spec de frontend da Transactions, depois).
