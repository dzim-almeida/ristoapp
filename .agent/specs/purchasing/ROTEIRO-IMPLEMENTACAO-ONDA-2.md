# Roteiro de implementação — Compras, Onda 2 (`purchasing`)

_Criado em 2026-12-18. Specs de backend aprovadas (Revisão 1 depois do design); specs de frontend Purchasing 05 a 09 e Transactions 22 aprovadas pelo usuário uma a uma em 2026-12-18. Todas em backlog._

> **Decisões do usuário que moldam este roteiro (2026-12-18):** (1) vocabulário: a requisição é a **Compra** (`CP-NNNN`, `/compras`), o **Pedido** é o grupo de um fornecedor dentro dela (derivado) e a **Entrega** é o recebimento de um Pedido ([decisão 22](../../docs/purchasing/ACORDO.md)); (2) o Figma é exemplo e base, o padrão do sistema prevalece; (3) **P1 A**: Transactions 22 (Movimentações aceita a origem `purchasing`); (4) **P2 A**: Revisão 2 da Purchasing 02 (linha do rascunho com `category`, `stock`, `last_purchase`, `packages`), **ainda não escrita**; (5) **P3**: sem telefone do vendedor no rascunho; (6) tudo na branch `feat/purchasing`.

Este roteiro diz **em que ordem** implementar as doze specs da Onda 2, **qual módulo** cada uma ativa na skill `doc`, **o que o frontend espera do backend** (gate) e **o que conferir** antes de passar adiante. O que fazer está nas specs; em conflito, vale o roteiro para a ordem e a spec para o conteúdo.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

---

## 1. Como usar

1. Cada sessão segue o `AGENT.md` §3 e a skill `doc` para **cada** spec: ler os docs do módulo, ativar, implementar, revisar (`code-review`, formato da §3), concluir, documentar.
2. A série atravessa **quatro módulos** na skill `doc`: `stock-count` (B1), `inventory` (B2), `purchasing` (B3 a B6 e F1 a F3, F5, F6) e `transactions` (F4). A coluna "Módulo" da §3 diz qual usar.
3. **Uma spec ativa por vez** em `@/specs/active/`. Com backend e frontend em sessões paralelas na mesma branch, cada sessão só ativa a sua e faz `git fetch` + `git merge --no-edit FETCH_HEAD` antes de cada push (nunca força; §5).
4. Ao retomar, abra este arquivo, veja o primeiro passo da sua camada que ainda não está em `completed/` e siga dali.

### 1.1. Leitura obrigatória antes do primeiro passo

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/purchasing/ACORDO.md`](../../docs/purchasing/ACORDO.md) | As 22 decisões que as specs citam (2 corrigida e 22: Compra e Pedido) |
| [`@/docs/purchasing/figma/LINKS.md`](../../docs/purchasing/figma/LINKS.md) | Frames "Pedidos 01 a 06" (leia "Pedido" do topo como Compra) |
| [`@/docs/purchasing/figma/REVISOES-ONDA-2.md`](../../docs/purchasing/figma/REVISOES-ONDA-2.md) | Tabela de tradução tela ↔ código e o que o design mudou nas specs de backend |
| [`@/docs/purchasing/learn/`](../../docs/purchasing/learn/README.md) | Vocabulário, divergências do design, campos do frame sem campo na API, cópia de valores reativos |
| [`./README.md`](./README.md) | Índice, rotas, endpoints e gate da Onda 2 |

---

## 2. Visão geral

```mermaid
flowchart LR
  SC39["B1. Stock-Count 39<br/>consumo por ciclo"] --> P03B
  I55["B2. Inventory 55<br/>leituras para Compras"] --> P02B
  P01B["B3. Purchasing 01<br/>fundação e migração"] --> P02B["B4. Purchasing 02<br/>compra e rascunho<br/>(+ Revisão 2)"]
  P02B --> P03B["B5. Purchasing 03<br/>insumos importantes"]
  P02B --> P04B["B6. Purchasing 04<br/>entrega, estorno,<br/>correção, concluir"]
  I55 --> P03B
  P02B -.gate.-> F05["F1. Purchasing 05<br/>lista e base"]
  F05 --> F06["F2. Purchasing 06<br/>Nova compra e rascunho"]
  P02B -.gate.-> F06
  F06 --> F07["F3. Purchasing 07<br/>Sugestão de Compras"]
  P03B -.gate.-> F07
  F06 --> T22["F4. Transactions 22<br/>origem Compras"]
  T22 --> F08["F5. Purchasing 08<br/>Receber compra"]
  P04B -.gate.-> F08
  F08 --> F09["F6. Purchasing 09<br/>ajustes e encerramento"]
  P04B -.gate.-> F09
```

As setas pontilhadas são o **gate** (§4). O frontend pode escrever e testar antes do gate com a API simulada; a verificação contra a pilha real espera o backend.

---

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| B1 | [Stock-Count 39](../stock-count/SPEC-39-CONSUMPTION-READ-STOCK-COUNT.md) — leitura pública do consumo por ciclo validado | `stock-count` | Backend | Onda 1 | `tdd` |
| B2 | [Inventory 55](../inventory/SPEC-55-PURCHASING-READS-INVENTORY.md) — leituras de fornecedor, preço, última compra e resumo do fornecedor | `inventory` | Backend | Inventory 53 e 54 | `tdd` |
| B3 | [Purchasing 01](./SPEC-01-FOUNDATION-PURCHASING.md) — fundação do módulo (cinco tabelas, papéis, contador `CP-`) | `purchasing` | Backend + migração | Onda 1 | `tdd`, `migration` |
| B4 | [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) — compra e rascunho, `orders[]` | `purchasing` | Backend | B2, B3, **Revisão 2 aprovada** | `tdd` |
| B5 | [Purchasing 03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md) — insumos importantes | `purchasing` | Backend | B1, B2, B4 | `tdd` |
| B6 | [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md) — entrega por Pedido, estorno, correção, Concluir compra | `purchasing` | Backend | B4 (Inventory 54 já pronta) | `tdd` |
| F1 | [Purchasing 05](./SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) — base da Onda 2 e lista de Compras | `purchasing` | Frontend | Gate B4 | `tdd`, `design` |
| F2 | [Purchasing 06](./SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) — Nova compra e rascunho | `purchasing` | Frontend | F1, Gate B4 (com a Revisão 2) | `tdd`, `design` |
| F3 | [Purchasing 07](./SPEC-07-FRONT-RECOMMENDATIONS-PURCHASING.md) — Sugestão de Compras | `purchasing` | Frontend | F2, Gate B5 | `tdd`, `design` |
| F4 | [Transactions 22](../transactions/SPEC-22-FRONT-PURCHASING-ORIGIN-TRANSACTIONS.md) — origem "Compras" em Movimentações | `transactions` | Frontend | F2 (rota da compra) | `tdd` |
| F5 | [Purchasing 08](./SPEC-08-FRONT-RECEIVE-PURCHASE-PURCHASING.md) — Receber compra | `purchasing` | Frontend | F2, F4, Gate B6 | `tdd`, `design` |
| F6 | [Purchasing 09](./SPEC-09-FRONT-PURCHASE-CLOSING-PURCHASING.md) — ajustes e encerramento | `purchasing` | Frontend | F5, Gate B6 | `tdd`, `design` |

Todas terminam com a skill `code-review` (formato da §3) e a §7 da skill `doc`.

### 3.0. Antes de começar: pergunta em aberto

- **Revisão 2 da Purchasing 02** (P2 A, aprovada no conteúdo; texto com a coordenadora): precisa estar escrita e aprovada **antes do B4**. Se `packages` ficar de fora, a Purchasing 06 já traz o plano B (`GET /inventory/items/{id}`); se `stock` ou `last_purchase` mudarem de forma, a Purchasing 06 ganha nota de revisão antes de ser ativada.

### 3.1. B1 — Stock-Count 39 (backend)

- Só leitura pública nova no `public.py` do `stock_count` (`get_item_consumption`); sem migração (Stock-Count 39 §6.4).
- Ciclo estornado e contagem parcial seguem o §6.1 da spec; o teste com a sessão do banco em `America/Sao_Paulo` é obrigatório (aprendizado `_shared/2026-12-16`).
- **Pronto quando:** os 16 casos passam e `test_architecture.py` aceita o nome novo no `public.py`.

### 3.2. B2 — Inventory 55 (backend)

- Leituras em lote (`get_item_supplier_links`, `get_last_purchases`, `get_supplier_summaries`) e `StockItemInfo.max_stock`; sem trava, sem migração (D4).
- **Pronto quando:** os 15 casos passam, com número fixo de consultas, e o `INVENTORY_PUBLIC_API` tem os seis nomes novos.

### 3.3. B3 — Purchasing 01 (backend + migração)

- **Primeiro código do backend `purchasing`**: módulo novo (`public.py`, `router`, `README.md`). Migração com cinco tabelas, inclusive `purchase_deliveries`; encadear no head do momento (`uv run alembic heads`), revisar o autogenerate à mão, `downgrade` só com confirmação do usuário (`AGENT.md` §6.2) e provado por diff de schema (aprendizado `_shared/2026-12-04`).
- **Pronto quando:** os 22 casos passam e `alembic check` está limpo.

### 3.4. B4 — Purchasing 02 (backend)

- Rotas de rascunho, confirmação, descarte, cancelamento, lista, detalhe com `orders[]` e `item-options`; **com a Revisão 2** no detalhe do rascunho.
- Trava `FOR NO KEY UPDATE` na compra (aprendizado `_shared/2026-12-12`); concorrência com `committed_company`.
- Avisar o frontend ao concluir: destrava F1 e F2 (§4).
- **Pronto quando:** os 74 casos (66 mais os 67 a 74 da Revisão 2) passam e o detalhe mantém o número fixo de consultas.

### 3.5. B5 — Purchasing 03 (backend)

- Funções puras do cálculo separadas da leitura; resposta **sem** quantidade nem valor sugeridos (Revisão 1).
- **Pronto quando:** os 26 casos passam. Avisar o frontend: destrava F3.

### 3.6. B6 — Purchasing 04 (backend)

- Entrega por Pedido, tudo ou nada; trava em lote dos insumos por `id` antes de qualquer Entrada (§6.4); `field` dos erros do `inventory` traduzido para `received.{i}.…`.
- A primeira Entrada com origem `purchasing` aparece em Movimentações: **F4 precisa estar na branch antes da verificação no navegador**.
- **Pronto quando:** os 51 casos passam (concorrência sem `DeadlockDetected`) e a suíte inteira do backend está verde (mexe no livro-razão pelo contrato). Avisar o frontend: destrava F5 e F6.

### 3.7. F1 — Purchasing 05: lista e base (frontend)

- `/compras` deixa de ser placeholder: rota-mãe com `roles` (o cozinheiro perde o item do menu). Alterar `router.test.ts` e `features/inventory/route.test.ts`, previstos na spec.
- **Pronto quando:** os 27 casos passam e a verificação visual (sem frame: desenho aprovado) está relatada.

### 3.8. F2 — Purchasing 06: Nova compra e rascunho (frontend)

- Confirmar antes de ativar que a Revisão 2 saiu como o §7.1 da spec; senão, nota de revisão primeiro.
- Unidades e `toInstant` copiados de `movements` (uma feature não importa outra); baseline por função própria (aprendizado do módulo).
- A `PurchaseView` monta um estado provisório para compra Feita até o F5.
- **Pronto quando:** os 54 casos passam e a verificação contra o frame `2112:1725` está relatada.

### 3.9. F3 — Purchasing 07: Sugestão de Compras (frontend)

- Altera `PurchaseLineRow` e `DraftLine.packages` da 06 (nota de revisão na 06, prevista).
- **Pronto quando:** os 19 casos passam e o cartão bate com o frame (`2112:2234`).

### 3.10. F4 — Transactions 22: origem "Compras" em Movimentações (frontend)

- Mudança pequena e **obrigatória**: sem ela, a lista de Movimentações cai com a primeira Entrada de compra.
- O link usa `router.hasRoute('compras-compra')` (a rota nasce no F2).
- **Pronto quando:** os 6 casos passam e os testes de Movimentações continuam verdes.

### 3.11. F5 — Purchasing 08: Receber compra (frontend)

- Troca o estado provisório da `PurchaseView`. Corpo da entrega cobre **todos** os pendentes do Pedido; índices de `received.{i}` mapeados para a linha enviada.
- **Pronto quando:** os 50 casos passam e a verificação contra os frames 02 a 05 está relatada.

### 3.12. F6 — Purchasing 09: ajustes e encerramento (frontend)

- Barra no fim (não fixa), diálogos com motivo e senha no padrão do estorno de Movimentações, compra fechada em leitura.
- **Pronto quando:** os 44 casos passam e o ciclo inteiro roda no navegador com a API simulada.

---

## 4. Gate entre as sessões

O frontend roda o gate **antes** da verificação contra a pilha real de cada passo:

| Frontend | Espera do backend | Antes do gate |
|----------|-------------------|---------------|
| F1, F2 | **Purchasing 02** (B4, com a Revisão 2) em `completed/` no `origin` | Implementar e testar com a API simulada; pilha real "não verificada" |
| F3 | **Purchasing 03** (B5) | Idem |
| F4 | Nada para implementar; a verificação real espera o B6 (a primeira Entrada de compra) | Testar com a fixture |
| F5, F6 | **Purchasing 04** (B6) | Idem |

Procedimento (skill `series`, `sessoes-paralelas.md` §3):

1. `git fetch origin feat/purchasing`;
2. conferir que a spec do backend está em `.agent/specs/purchasing/completed/` no `origin`;
3. `git merge --no-edit FETCH_HEAD`, resolvendo conflitos de docs **preservando as duas partes**;
4. ler o **contrato real** no código e comparar com a spec de frontend: `code` e `field` dos erros, nomes dos campos de `PurchaseOut`, `orders[]` e `DeliveryOut`, formato dos decimais em texto e o `CP-` do código. Divergência: **parar e perguntar**.

O backend avisa por mensagem só as specs que destravam passo (B4, B5, B6): `<Spec NN> concluída; commit <hash> em origin/feat/purchasing`.

---

## 5. Branches e entrega

- **Tudo na `feat/purchasing`** (decisão do usuário). Backend e frontend em sessões paralelas: antes de cada push, `git fetch origin feat/purchasing && git merge --no-edit FETCH_HEAD`; nunca `--force`, nunca rebase.
- Um commit por spec concluída, em inglês, Conventional Commits. **Um único PR para a `develop`** no fim, só quando o usuário pedir.
- Arquivos de docs compartilhados (`CHANGELOG.md`, índices, `CODEMAP.md`, `AGENT.md`): cada sessão **acrescenta** linhas, sem reordenar.
- Backend e frontend vão juntos para produção: `/compras` só deixa de ser placeholder com as rotas da Purchasing 02 no ar, e a Transactions 22 precisa estar no ar antes da primeira entrega real.

## 6. Verificação final da série

Depois de B6 e F6, na branch integrada, com backend e frontend locais, em sessão dedicada (skill `verify`), em 1280 e 390 px:

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| 1 | Admin abre "Compras" | Lista vazia ("Nenhuma compra feita ainda"), abas Compras e Rascunhos, "Nova compra" |
| 2 | Nova compra: nome, busca "farinha", inclui; inclui uma sugestão; define quantidades e fornecedores; "Salvar rascunho" | URL vira `/compras/:id`, código `CP-0001`, total estimado e "N sem preço"; a sugestão incluída sumiu |
| 3 | Reabre o rascunho pela aba Rascunhos | Linhas com estoque, uso por dia, previsão e última compra (Revisão 2) |
| 4 | Duas abas no mesmo rascunho; salva numa e depois na outra | A segunda recebe "Recarregar e descartar minhas alterações" |
| 5 | "Fazer compra" | Pergunta; a mesma URL mostra a compra Feita com um Pedido por fornecedor e o "Sem fornecedor" |
| 6 | "Receber entrega" num Pedido com um insumo "Não veio"; confirma com a data de agora | Faixa "Entrega de … por {nome}"; o insumo fica "Pendente · não veio na entrega de …"; Movimentações mostra as Entradas com "Compras" e o link `CP-0001` |
| 7 | Segunda entrega do mesmo Pedido com o que faltou | Pedido entregue, compacto no fim |
| 8 | Inativa o fornecedor de outro Pedido em Fornecedores e volta para receber | Selo "Fornecedor inativo", "Receber sem fornecedor" marcado; entrada sem fornecedor e o preço do fornecedor igual |
| 9 | Admin corrige o valor de um recebido; estorna outro | Linha com "Corrigido em … · antes …"; a estornada fica "Recebimento cancelado · {motivo}"; senha errada no campo |
| 10 | Estoquista abre a compra | Sem o ⋯ nos recebidos; recebe entrega e conclui normalmente |
| 11 | "Concluir compra" com pendentes | Pendentes cancelados com o motivo; compra Concluída com o aviso |
| 12 | Outra compra Feita sem recebimento: "Cancelar compra" | Cancelada, sem barra e sem "Receber entrega", com o motivo no aviso |
| 13 | Cozinheiro pelo endereço `/compras` | Sem o item no menu; tela "sem permissão" |

Falha de ambiente é "não verificado, com o motivo"; se bloquear um critério, perguntar ao usuário (`AGENT.md` §7).

## 7. Fechamento (depois de B6 e F6 em `completed/`)

Ordem da skill `series` (`sessoes-paralelas.md` §9): integrar, suítes completas dos dois lados, revisão do diff completo no formato da `code-review` §3, verificação da §6, docs (`SUMMARY.md` e `CHANGELOG.md` de `purchasing`, `inventory`, `stock-count` e `transactions`; `AGENT.md` §1 e `CODEMAP.md`), aprendizados e, só a pedido do usuário, o PR.

## 8. Fora deste roteiro

- Onda 3: recorrência (com "Expirado"), Visão Geral completa, Análise de preços e Fornecedores no menu Compras ([ACORDO](../../docs/purchasing/ACORDO.md) §5).
- Fornecedor no detalhe do insumo e na Nova movimentação (I-01 a I-03): specs próprias depois do design.
- Receber em outra unidade ou embalagem, observação da entrega, corrigir a data: fora da Onda 2 (specs 08 e 09, "Fora do escopo").

Se o usuário pedir algo disso durante a série, é escopo novo: pare e pergunte (`AGENT.md` §7).
