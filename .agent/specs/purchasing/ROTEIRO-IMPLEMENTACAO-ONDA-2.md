# Roteiro de implementação — Compras, Onda 2 (`purchasing`)

_Criado em 2026-12-18; série concluída. Specs de backend aprovadas (Revisão 1 depois do design); specs de frontend Purchasing 05 a 09 e Transactions 22 aprovadas uma a uma em 2026-12-18._

> **Decisões do usuário (2026-12-18):** (1) vocabulário: a requisição é a **Compra** (`CP-NNNN`, `/compras`), o **Pedido** é o grupo de um fornecedor dentro dela (derivado) e a **Entrega** é o recebimento de um Pedido ([decisão 22](../../docs/purchasing/ACORDO.md)); (2) o Figma é exemplo e base, o padrão do sistema prevalece; (3) **P1 A**: Transactions 22 (origem `purchasing` em Movimentações); (4) **P2 A**: Revisão 2 da Purchasing 02 (linha do rascunho com `category`, `stock`, `last_purchase`, `packages`); (5) **P3**: sem telefone do vendedor no rascunho; (6) tudo na branch `feat/purchasing`.

Diz **em que ordem** implementar as doze specs, **qual módulo** cada uma ativa na skill `doc`, **o que o frontend espera do backend** (gate) e **o que conferir**. Em conflito, o roteiro vale para a ordem e a spec para o conteúdo. Caminhos `@/` são relativos a `.agent/`.

## 1. Como usar

Cada sessão segue o `AGENT.md` §3 e a skill `doc` por spec. A série atravessa **quatro módulos**: `stock-count` (B1), `inventory` (B2), `purchasing` (B3 a B6, F1 a F3, F5, F6) e `transactions` (F4). **Uma spec ativa por vez** em `@/specs/active/`; com sessões paralelas na mesma branch, antes de cada push `git fetch` + `git merge --no-edit FETCH_HEAD` (nunca força). Ao retomar, siga o primeiro passo da sua camada que ainda não está em `completed/`.

Leitura obrigatória: [`ACORDO.md`](../../docs/purchasing/ACORDO.md) (22 decisões; 2 corrigida e 22), [`figma/LINKS.md`](../../docs/purchasing/figma/LINKS.md) (frames "Pedidos 01 a 06"; leia "Pedido" do topo como Compra), [`figma/REVISOES-ONDA-2.md`](../../docs/purchasing/figma/REVISOES-ONDA-2.md) (tradução tela ↔ código), [`learn/`](../../docs/purchasing/learn/README.md), [`./README.md`](./README.md).

## 2. Passos

Dependências: B1 e B2 → B5; B3 + B2 → B4 → B5, B6; frontend F1 → F2 → F3, F4 → F5 → F6. Gate: F1, F2 esperam B4; F3 espera B5; F5, F6 esperam B6 (F4 testa com a fixture).

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| B1 | [Stock-Count 39](../stock-count/completed/SPEC-39-CONSUMPTION-READ-STOCK-COUNT.md) — consumo por ciclo validado | `stock-count` | Backend | Onda 1 | `tdd` |
| B2 | [Inventory 55](../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) — leituras de fornecedor, preço, última compra | `inventory` | Backend | Inventory 53 e 54 | `tdd` |
| B3 | [Purchasing 01](./completed/SPEC-01-FOUNDATION-PURCHASING.md) — fundação (cinco tabelas, papéis, `CP-`) | `purchasing` | Backend + migração | Onda 1 | `tdd`, `migration` |
| B4 | [Purchasing 02](./completed/SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) — compra e rascunho, `orders[]` | `purchasing` | Backend | B2, B3 | `tdd` |
| B5 | [Purchasing 03](./completed/SPEC-03-RECOMMENDATIONS-PURCHASING.md) — insumos importantes | `purchasing` | Backend | B1, B2, B4 | `tdd` |
| B6 | [Purchasing 04](./completed/SPEC-04-RECEIPTS-PURCHASING.md) — entrega, estorno, correção, Concluir | `purchasing` | Backend | B4 | `tdd` |
| F1 | [Purchasing 05](./completed/SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) — base e lista | `purchasing` | Frontend | Gate B4 | `tdd`, `design` |
| F2 | [Purchasing 06](./completed/SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) — Nova compra e rascunho | `purchasing` | Frontend | F1, Gate B4 (com a Rev. 2) | `tdd`, `design` |
| F3 | [Purchasing 07](./completed/SPEC-07-FRONT-RECOMMENDATIONS-PURCHASING.md) — Sugestão de Compras | `purchasing` | Frontend | F2, Gate B5 | `tdd`, `design` |
| F4 | [Transactions 22](../transactions/completed/SPEC-22-FRONT-PURCHASING-ORIGIN-TRANSACTIONS.md) — origem "Compras" | `transactions` | Frontend | F2 | `tdd` |
| F5 | [Purchasing 08](./completed/SPEC-08-FRONT-RECEIVE-PURCHASE-PURCHASING.md) — Receber compra | `purchasing` | Frontend | F2, F4, Gate B6 | `tdd`, `design` |
| F6 | [Purchasing 09](./completed/SPEC-09-FRONT-PURCHASE-CLOSING-PURCHASING.md) — ajustes e encerramento | `purchasing` | Frontend | F5, Gate B6 | `tdd`, `design` |

Todas terminam com `code-review` (§3 da skill) e a §7 da skill `doc`. A Revisão 2 da Purchasing 02 já estava escrita e aprovada (casos 67 a 75).

- **B1:** só leitura pública nova (`get_item_consumption`); sem migração; ciclo estornado e contagem parcial pelo §6.1; teste com sessão do banco em `America/Sao_Paulo` obrigatório (`_shared/2026-12-16`). Pronto: 16 casos e `test_architecture.py` aceita o nome novo.
- **B2:** leituras em lote (`get_item_supplier_links`, `get_last_purchases`, `get_supplier_summaries`) e `StockItemInfo.max_stock`; sem trava nem migração (D4). Pronto: 15 casos com número fixo de consultas e seis nomes novos no `INVENTORY_PUBLIC_API`.
- **B3:** primeiro código do backend `purchasing` (`public.py`, `router`, `README.md`); migração com cinco tabelas (inclusive `purchase_deliveries`), encadear no head, revisar o autogenerate, `downgrade` só com confirmação (`AGENT.md` §6.2) e provado por diff de schema (`_shared/2026-12-04`). Pronto: 22 casos e `alembic check` limpo.
- **B4:** rotas de rascunho, confirmação, descarte, cancelamento, lista, detalhe com `orders[]` e `item-options`, com a Rev. 2; trava `FOR NO KEY UPDATE` (`_shared/2026-12-12`); concorrência com `committed_company`; avisar o frontend (destrava F1 e F2). Pronto: 75 casos e detalhe com número fixo de consultas.
- **B5:** funções puras do cálculo separadas da leitura; resposta **sem** quantidade nem valor (Rev. 1); avisar o frontend (destrava F3). Pronto: 26 casos.
- **B6:** entrega por Pedido, tudo ou nada; trava em lote dos insumos por `id` antes de qualquer Entrada (§6.4); `field` do `inventory` traduzido para `received.{i}.…`; a primeira Entrada `purchasing` aparece em Movimentações: **F4 precisa estar na branch antes da verificação no navegador**; avisar o frontend (destrava F5 e F6). Pronto: 51 casos (sem `DeadlockDetected`) e suíte inteira do backend verde.
- **F1:** `/compras` deixa de ser placeholder (rota-mãe com `roles`; o cozinheiro perde o item do menu); alterar `router.test.ts` e `features/inventory/route.test.ts` (previstos). Pronto: 27 casos e verificação visual relatada.
- **F2:** unidades e `toInstant` copiados de `movements`; baseline por função própria; estado provisório da compra Feita até F5. Pronto: 54 casos e verificação contra o frame `2112:1725`.
- **F3:** altera `PurchaseLineRow` e `DraftLine.packages` da 06 (nota de revisão prevista). Pronto: 19 casos e cartão conforme o frame `2112:2234`.
- **F4:** mudança pequena e **obrigatória** (sem ela a lista de Movimentações cai com a primeira Entrada de compra); link com `router.hasRoute('compras-compra')`. Pronto: 6 casos e testes de Movimentações verdes.
- **F5:** troca o estado provisório da `PurchaseView`; corpo da entrega cobre **todos** os pendentes do Pedido; índices `received.{i}` mapeados para a linha enviada. Pronto: 50 casos e verificação contra os frames 02 a 05.
- **F6:** barra no fim, diálogos com motivo e senha no padrão do estorno de Movimentações, compra fechada em leitura. Pronto: 44 casos e ciclo inteiro no navegador com API simulada.

## 3. Gate entre as sessões

| Frontend | Espera do backend | Antes do gate |
|----------|-------------------|---------------|
| F1, F2 | **Purchasing 02** (B4, com a Rev. 2) em `completed/` no `origin` | API simulada; pilha real "não verificada" |
| F3 | **Purchasing 03** (B5) | Idem |
| F4 | Nada para implementar; a verificação real espera B6 | Testar com a fixture |
| F5, F6 | **Purchasing 04** (B6) | Idem |

Procedimento (skill `series`, `sessoes-paralelas.md` §3): `git fetch origin feat/purchasing`; conferir a spec em `.agent/specs/purchasing/completed/` no `origin`; `git merge --no-edit FETCH_HEAD`, preservando as duas partes dos docs; ler o **contrato real** e comparar com a spec de frontend (`code` e `field` dos erros, campos de `PurchaseOut`, `orders[]` e `DeliveryOut`, decimais em texto, `CP-`); divergência: **parar e perguntar**. O backend avisa só B4, B5, B6: `<Spec NN> concluída; commit <hash> em origin/feat/purchasing`.

## 4. Branches e entrega

Tudo na `feat/purchasing` (usuário), sem `--force` nem rebase. Um commit por spec (inglês, Conventional Commits); **um único PR para a `develop`** no fim, a pedido. Docs compartilhados: cada sessão **acrescenta**, sem reordenar. Backend e frontend vão juntos para produção: `/compras` só deixa de ser placeholder com as rotas da Purchasing 02 no ar, e a Transactions 22 precisa estar no ar antes da primeira entrega real.

## 5. Verificação final (skill `verify`, backend e frontend locais, 1280 e 390 px)

1. Admin abre "Compras": lista vazia ("Nenhuma compra feita ainda"), abas e "Nova compra". 2. Nova compra: nome, busca "farinha", inclui; inclui uma sugestão; quantidades e fornecedores; "Salvar rascunho": URL `/compras/:id`, `CP-0001`, total e "N sem preço"; a sugestão incluída sumiu. 3. Reabre pelo Rascunhos: estoque, uso por dia, previsão e última compra (Rev. 2). 4. Duas abas no mesmo rascunho: a segunda recebe "Recarregar e descartar minhas alterações". 5. "Fazer compra": pergunta; a URL mostra a Feita com um Pedido por fornecedor e o "Sem fornecedor". 6. "Receber entrega" com um "Não veio": faixa "Entrega de … por {nome}", insumo "Pendente · não veio na entrega de …"; Movimentações mostra as Entradas com "Compras" e o link `CP-0001`. 7. Segunda entrega com o que faltou: Pedido entregue, compacto no fim. 8. Inativar o fornecedor de outro Pedido e voltar: "Fornecedor inativo", "Receber sem fornecedor" marcado; preço do fornecedor igual. 9. Admin corrige um valor e estorna outro: "Corrigido em … · antes …", "Recebimento cancelado · {motivo}", senha errada no campo. 10. Estoquista: sem ⋯ nos recebidos, recebe e conclui normalmente. 11. "Concluir compra" com pendentes: cancelados com o motivo; Concluída com aviso. 12. Outra Feita sem recebimento: "Cancelar compra": Cancelada, sem barra, com o motivo. 13. Cozinheiro em `/compras`: sem item no menu e "sem permissão". Falha de ambiente = "não verificado, com o motivo"; bloqueio de critério: perguntar (`AGENT.md` §7).

## 6. Fechamento e fora do roteiro

Depois de B6 e F6 em `completed/`: integrar, suítes completas, revisão do diff (`code-review` §3), verificação da §5, docs (`SUMMARY.md` e `CHANGELOG.md` de `purchasing`, `inventory`, `stock-count`, `transactions`; `AGENT.md` §1 e `CODEMAP.md`), aprendizados e, a pedido, o PR. **Fora:** Onda 3 (recorrência, Visão Geral, Análise de preços, Fornecedores no menu Compras: [ACORDO](../../docs/purchasing/ACORDO.md) §5); fornecedor no detalhe do insumo e na Nova movimentação (I-01 a I-03); receber em outra unidade ou fardo, observação da entrega, corrigir a data (specs 08 e 09). Pedido fora disso é escopo novo: parar e perguntar.
