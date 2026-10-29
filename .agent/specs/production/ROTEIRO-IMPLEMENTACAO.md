# Roteiro de implementação — Produção (`production`)

_Criado em 2026-10-29, ao fechar o [acordo](../../docs/production/ACORDO.md). As specs são escritas em três lotes de revisão (decisão 36): lote 1 (passos 1 a 3), lote 2 (passos 4 a 6), lote 3 (passos 7 a 11)._

Este roteiro diz ao agente **em que ordem** escrever e implementar as specs da série, **qual módulo** cada uma ativa na skill `doc` e **o que conferir** antes de passar para a próxima. O que fazer está nas specs.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

---

## 1. Como usar

1. Siga o `AGENT.md` §3 e a skill `doc` para **cada** spec: ler os docs do módulo, ativar, implementar, revisar, concluir, documentar.
2. A série atravessa os módulos `inventory`, `transactions` (código no `inventory` e na feature `movements`), `tech-spec` (código em `recipes`) e `production`. A coluna "Módulo" da §3 é o que a skill `doc` usa no passo 1.
3. **Uma spec ativa por vez.** Ao retomar numa sessão nova, abra este arquivo e siga do primeiro passo que não está em `completed/`.
4. **Branch única:** `feat/production`. Um commit por spec concluída, um PR para a `develop` no fim (`AGENT.md` §7; acordo, decisão 36).

### 1.1. Leitura obrigatória antes do passo 1

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/production/ACORDO.md`](../../docs/production/ACORDO.md) | Decisões numeradas (1 a 38) citadas pelas specs |
| [`@/docs/production/README.md`](../../docs/production/README.md) | Conceitos (reserva, saldo livre, custo real) e ciclo de vida |
| [`@/docs/inventory/SUMMARY.md`](../../docs/inventory/SUMMARY.md) e [`@/docs/transactions/SUMMARY.md`](../../docs/transactions/SUMMARY.md) | `ledger.append`, `lock_item`, saldo pela última linha, contrato do `public.py` |
| [`@/docs/tech-spec/SUMMARY.md`](../../docs/tech-spec/SUMMARY.md) | Sub-receita, insumo semi-preparado e custeio na leitura |

---

## 2. Visão geral

```mermaid
flowchart LR
  I14["1. Inventory 14"] --> T11["2. Transactions 11"]
  TS09["3. Tech-spec 09"]
  I14 & TS09 --> P01["4. Production 01"]
  P01 & T11 --> P02["5. Production 02"]
  P02 --> P03["6. Production 03"]
  P03 --> P04["7. Production 04"]
  I14 & P04 --> I15["8. Inventory 15"]
  T11 & P04 --> T12["9. Transactions 12"]
  P01 & P04 --> P05["10. Production 05"]
  P02 & P03 & P05 --> P06["11. Production 06"]
```

---

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| 1 | Inventory 14 — reservas e saldo livre | `inventory` | Backend | Inventory 12, Transactions 02 | `tdd`, `migration` |
| 2 | Transactions 11 — lançamentos da OP no livro-razão | `transactions` | Backend | Inventory 14 | `tdd`, `migration` |
| 3 | Tech-spec 09 — ficha para a OP no `recipes/public.py` | `tech-spec` | Backend | Tech-spec 04 | `tdd` |
| 4 | Production 01 — módulo e abertura | `production` | Backend | Inventory 14, Tech-spec 09 | `tdd`, `migration` |
| 5 | Production 02 — concluir, cancelar e perda | `production` | Backend | Production 01, Transactions 11 | `tdd` |
| 6 | Production 03 — lista, cards e detalhe | `production` | Backend | Production 02 | `tdd` |
| 7 | Production 04 — menu e Visão Geral | `production` | Frontend | Production 03 | `tdd`, `design` |
| 8 | Inventory 15 — reservado no detalhe do insumo | `inventory` | Frontend | Inventory 14, Production 04 | `tdd`, `design` |
| 9 | Transactions 12 — movimentações com a produção | `transactions` | Frontend | Transactions 11, Production 04 | `tdd`, `design` |
| 10 | Production 05 — Nova Produção | `production` | Frontend | Production 01, Production 04 | `tdd`, `design` |
| 11 | Production 06 — detalhe e diálogos | `production` | Frontend | Production 02, Production 03, Production 05 | `tdd`, `design` |

Todas terminam com a skill `code-review` e a §6 da skill `doc`. Os passos com tela terminam também com a skill `verify` no fluxo da própria tela. Pontos de atenção e "Pronto quando" de cada passo entram aqui quando o lote de specs correspondente for aprovado.

---

## 4. Verificação final ponta a ponta

Executada com a skill `verify` ao fim da série, com uma conta de cada papel.

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| V1 | Cozinheiro abre duas OPs de sub-receitas diferentes na Nova Produção | Prévia consolidada correta; duas OPs Pendentes com códigos seguidos; reservas visíveis no detalhe dos insumos |
| V2 | Abrir OP com saldo livre insuficiente | Recusada com a lista dos insumos; nenhuma OP criada |
| V3 | Estoquista tenta Saída manual acima do livre; depois registra uma Perda do mesmo insumo | Saída recusada com a mensagem da reserva; Perda aceita com aviso |
| V4 | Cozinheiro conclui uma OP com rendimento 25% abaixo do previsto | Pede confirmação; OP Concluída com selo "Rendimento baixo", Previsto e Rendido na Visão Geral; Saídas e Entrada de produção em Movimentações com o código da OP |
| V5 | Admin confere o custo da OP concluída e o custo médio do semi-preparado | Custo real = Σ baixas ÷ rendido; teórico ao lado; cozinheiro não vê valores |
| V6 | Cancelar sem uso e registrar perda em duas OPs | Sem uso: reservas liberadas, nenhum lançamento. Perda: Perdas com "Perda culposa · <categoria>"; selo "Com perda" |
| V7 | Admin tenta estornar um lançamento de OP | Recusado |
| V8 | Isolamento de tenant | OP, reservas e lançamentos de outra empresa invisíveis e inacessíveis (404) |
