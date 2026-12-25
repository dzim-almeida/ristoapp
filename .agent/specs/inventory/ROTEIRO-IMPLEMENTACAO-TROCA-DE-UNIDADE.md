# Roteiro de implementação — Estorno com compensação e troca de unidade

_Criado em 2026-12-23. As dez specs foram aprovadas pelo usuário em 2026-12-23. Suíte completa uma vez por commit; em cada spec, só os testes da alteração._

Ordem, commits e conferência das ordens 4 a 13 do [acordo da unidade e do custo](../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) §4. O que fazer está nas specs.

---

## 1. Como usar

1. Siga o `AGENT.md` §3 e a skill `doc` para cada spec. Uma spec ativa por vez.
2. **Branch:** direto na `develop`, a pedido do usuário (2026-12-23). Sem PR.
3. **Um commit por funcionalidade**, em inglês, com título (Conventional Commits) e corpo. É uma exceção ao "um commit por spec" do `AGENT.md` §7, para a `develop` nunca ficar com meia funcionalidade: a Inventory 63 remove a rota que a tela atual usa.
4. Trabalho não enviado se perde se a sessão cair. Dentro da funcionalidade 2, avise o usuário ao fim de cada spec e siga na mesma sessão. Se a sessão precisar parar no meio, pergunte antes de enviar algo incompleto.

| Commit | Conteúdo | Título |
|--------|----------|--------|
| 0 | Mensagem de recusa da exclusão (trilha leve, decisão 43) | `fix(inventory): explain every link that blocks deleting an item` |
| 1 | Transactions 25 e 26 | `feat(transactions): compensate reversals made after a cost adjustment` |
| 2 | Inventory 62 a 64, Tech-spec 23, Purchasing 20, Production 26, Stock-Count 44, Sales 22 | `feat(inventory): change the unit of measure by replacing the item` |

## 2. Visão geral

```mermaid
flowchart LR
  T25["Transactions 25<br/>compensação"] --> T26["Transactions 26<br/>aviso"]
  T25 --> I62["Inventory 62<br/>base da troca"]
  I62 --> TS23["Tech-spec 23"] & P20["Purchasing 20"] & PR26["Production 26"] & SC44["Stock-Count 44"] & S22["Sales 22"]
  TS23 & P20 & PR26 & SC44 & S22 --> I63["Inventory 63<br/>rotas e estresse"]
  I63 --> I64["Inventory 64<br/>telas"]
```

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Skills |
|---|------|----------------------|--------|--------|
| 0 | Mensagem de `ITEM_IN_USE` | `inventory` | Backend | `tdd` |
| 1 | [Transactions 25](../transactions/completed/SPEC-25-REVERSAL-COST-COMPENSATION-TRANSACTIONS.md) | `transactions` | Backend | `tdd`, `migration` |
| 2 | [Transactions 26](../transactions/completed/SPEC-26-FRONT-REVERSAL-COST-NOTICE-TRANSACTIONS.md) | `transactions` | Frontend | `tdd`, `verify` |
| 3 | [Inventory 62](./completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) | `inventory` | Backend | `tdd`, `migration` |
| 4 | [Tech-spec 23](../tech-spec/completed/SPEC-23-ITEM-REPLACEMENT-TECH-SPEC.md) | `tech-spec` | Backend | `tdd` |
| 5 | [Purchasing 20](../purchasing/completed/SPEC-20-ITEM-REPLACEMENT-PURCHASING.md) | `purchasing` | Backend | `tdd` |
| 6 | [Production 26](../production/completed/SPEC-26-ITEM-REPLACEMENT-PRODUCTION.md) | `production` | Backend | `tdd` |
| 7 | [Stock-Count 44](../stock-count/completed/SPEC-44-ITEM-REPLACEMENT-STOCK-COUNT.md) | `stock-count` | Backend | `tdd` |
| 8 | [Sales 22](../sales/completed/SPEC-22-ITEM-REPLACEMENT-SALES.md) | `sales` | Backend | `tdd` |
| 9 | [Inventory 63](./completed/SPEC-63-UNIT-CHANGE-ROUTES-INVENTORY.md) | `inventory` | Backend | `tdd`, `environment` |
| 10 | [Inventory 64](./completed/SPEC-64-FRONT-UNIT-CHANGE-INVENTORY.md) | `inventory` | Frontend | `tdd`, `verify` |

**Passo 0:** `ITEM_IN_USE` hoje culpa só as fichas. Texto novo: "Este insumo está em uso em fichas, compras, listas, grupos de contagem ou vendas e não pode ser excluído. Inative-o, se não usa mais."

### Atenção

- **Passo 1:** o `CHECK` com custo nulo é o caso que daria `500` (caso 7).
- **Passo 3:** o teste-guarda (caso 19) vem antes do resto: ele lista o que os passos 4 a 8 têm de cobrir.
- **Passos 4 a 8:** a trava compartilhada é a **primeira** instrução do caso de uso. Pega depois de uma linha travada, ela causa deadlock.
- **Passo 7:** guarde a resposta do CMV antes de mexer e compare com a de depois (caso 12).
- **Passo 9:** o estresse só vale com commits reais. Sessão com `rollback` não mostra a corrida.

## 4. Testes de estresse: o que já foi medido e o que fica

Medido em 2026-12-23, com o código atual e o Postgres local, em testes descartáveis (acordo §1.3):

| Prova | Resultado |
|-------|-----------|
| 40 trocas com 22 pedidos paralelos, **sem** a trava de vínculos | 147 de 232 compras criadas ficaram no insumo antigo |
| O mesmo, **com** a trava | 0; nenhum `500`, nenhum deadlock |
| 100 mil livros aleatórios, ~100 mil estornos depois de ajuste, sem compensação | Todos divergem; maior diferença R$ 26.308,18 |
| O mesmo, com compensação | Diferença máxima R$ 0,00 |

Ficam no repositório: Transactions 25 (casos 24 a 26), Inventory 62 (20 e 21), Sales 22 (6) e Inventory 63 (17 a 25).

## 5. Verificação final

- [x] Suítes completas dos dois lados, uma vez, depois da última mudança; estresse 5 vezes seguidas.
- [x] `alembic upgrade head` do zero e `alembic check` no banco local. O `downgrade -1` só com confirmação do usuário.
- [x] Skill `verify`: estorno com aviso; troca completa; insumo antigo; fardo; CMV.
- [x] Revisão no formato da skill `code-review` §3 para cada spec.
- [x] Docs: `CHANGELOG` e `SUMMARY` dos sete módulos, notas de revisão pedidas na §8 de cada spec, índices, READMEs de código e `check_harness.py`.

## 6. Publicação e dados de produção

- Commits na `develop`. A `main` recebe a `develop` num PR próprio, quando o usuário pedir. A funcionalidade 1 pode ir sozinha; a 2, só inteira.
- Depois de publicar a funcionalidade 1, **o usuário** roda o relatório da Transactions 25 §6.5 e decide se aplica a correção. O agente não escreve em produção.
