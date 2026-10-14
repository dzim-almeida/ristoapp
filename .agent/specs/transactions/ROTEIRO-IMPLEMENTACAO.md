# Roteiro de implementação — Movimentações (`transactions`)

_Criado em 2026-10-13, ao fechar o [acordo](../../docs/transactions/ACORDO.md). As onze specs foram escritas no mesmo dia, de uma vez, a pedido do usuário, e aprovadas no mesmo dia, com o pedido de implementação da série inteira. Decisões do usuário para a implementação (2026-10-13): `downgrade -1` autorizado no banco do compose (Inventory 09 e Transactions 01); a conferência no navegador das specs com tela fica concentrada na verificação final (§4); commits locais, sem push nem PR._

Este roteiro diz ao agente **em que ordem** escrever e implementar as specs da série, **qual módulo** cada uma ativa na skill `doc` e **o que conferir** antes de passar para a próxima. O que fazer está nas specs.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

---

## 1. Como usar

1. Siga o `AGENT.md` §3 e a skill `doc` para **cada** spec: ler os docs do módulo, ativar, implementar, revisar, concluir, documentar.
2. A série atravessa quatro módulos (`auth`, `inventory`, `transactions` e `components`). A coluna "Módulo" da §3 é o que a skill `doc` usa no passo 1. O código das specs `transactions` fica no módulo `inventory` do backend e na feature `movements` do frontend (acordo, decisão 5).
3. **Uma spec ativa por vez.** Ao retomar numa sessão nova, abra este arquivo e siga do primeiro passo que não está em `completed/`.
4. **Branch única:** `feat/transactions`. Um commit por spec concluída, um PR para a `develop` no fim (`AGENT.md` §7; acordo, decisão 38).

### 1.1. Leitura obrigatória antes do passo 1

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/transactions/ACORDO.md`](../../docs/transactions/ACORDO.md) | Decisões numeradas (1 a 40) citadas pelas specs |
| [`@/docs/transactions/README.md`](../../docs/transactions/README.md) | Como o módulo funciona, com os exemplos numéricos usados nos testes |
| [`@/docs/inventory/adr/ADR-001-CUSTO-MEDIO-UNICO.md`](../../docs/inventory/adr/ADR-001-CUSTO-MEDIO-UNICO.md) | Base dos passos 2 e 3 |
| [`@/docs/inventory/SUMMARY.md`](../../docs/inventory/SUMMARY.md) | Contrato interno que o motor reaproveita (`lock_item`, `units.py`, `valuation.py`, repositório) |

---

## 2. Visão geral

```mermaid
flowchart LR
  A16["1. Auth 16"] --> T04
  I09["2. Inventory 09"] --> I10["3. Inventory 10"]
  I09 --> T01["4. Transactions 01"]
  T01 --> T02["5. Transactions 02"]
  T02 --> T03["6. Transactions 03"]
  T02 --> T04["7. Transactions 04"]
  UI06["8. UI-06"] --> T05 & T06
  T03 --> T05["9. Transactions 05"]
  T02 & T05 & I10 --> T06["10. Transactions 06"]
  T04 & T05 --> T07["11. Transactions 07"]
```

Auth 16 e UI-06 não dependem do resto e podem subir antes, se o usuário pedir.

---

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| 1 | [Auth 16](../auth/completed/SPEC-16-PASSWORD-CHECK-AUTH.md) — conferir senha | `auth` | Backend | Auth 08 | `tdd` |
| 2 | [Inventory 09](../inventory/completed/SPEC-09-SINGLE-VALUATION-INVENTORY.md) — custo médio único | `inventory` | Backend | Inventory 04 | `tdd`, `migration` |
| 3 | [Inventory 10](../inventory/completed/SPEC-10-FRONT-SINGLE-VALUATION-INVENTORY.md) — telas sem regra de valoração | `inventory` | Frontend | Inventory 09 | `tdd`, `design` |
| 4 | [Transactions 01](./completed/SPEC-01-LEDGER-BALANCE-TRANSACTIONS.md) — livro-razão e saldo | `transactions` | Backend | Inventory 09 | `tdd`, `migration` |
| 5 | [Transactions 02](./completed/SPEC-02-CREATE-MOVEMENT-TRANSACTIONS.md) — lançar movimentação | `transactions` | Backend | Transactions 01 | `tdd` |
| 6 | [Transactions 03](./completed/SPEC-03-HISTORY-SUMMARY-TRANSACTIONS.md) — histórico e cards | `transactions` | Backend | Transactions 02 | `tdd` |
| 7 | [Transactions 04](./completed/SPEC-04-REVERSAL-TRANSACTIONS.md) — estorno | `transactions` | Backend | Transactions 02, Auth 16 | `tdd` |
| 8 | [UI-06](../components/completed/SPEC-06-DATE-RANGE-COMBOBOX-UI.md) — período e busca com sugestões | `components` | Frontend | UI-05 | `tdd`, `design` |
| 9 | [Transactions 05](./completed/SPEC-05-FRONT-MOVEMENTS-PAGE-TRANSACTIONS.md) — página de Movimentações | `transactions` | Frontend | Transactions 03, UI-06 | `tdd`, `design` |
| 10 | [Transactions 06](./completed/SPEC-06-FRONT-MOVEMENT-DRAWER-TRANSACTIONS.md) — modal "Nova Movimentação" | `transactions` | Frontend | Transactions 02, 05, Inventory 10, UI-06 | `tdd`, `design` |
| 11 | [Transactions 07](./completed/SPEC-07-FRONT-REVERSAL-TRANSACTIONS.md) — diálogo de estorno | `transactions` | Frontend | Transactions 04, 05 | `tdd`, `design` |

Todas terminam com a skill `code-review` e a §6 da skill `doc`. Os passos com tela terminam também com a skill `verify` no fluxo da própria tela.

### 3.1. Auth 16 — conferir senha (backend)

- Função no `public.py` do `auth`, sem `commit` (regra do arquivo). Recebe o usuário do `SecurityContext`; nunca registra a senha em log nem a devolve em erro (decisão 9).
- Sem limite de tentativas (decisão 10).
- **Pronto quando:** os casos da spec passam (senha certa, errada, usuário de outra empresa, usuário inativo) e a suíte do `auth` está verde.

### 3.2. Inventory 09 — custo médio único (backend)

- **Antes do deploy:** o usuário confere quantos insumos usam "Última compra" em produção (ADR-001 §4.2). O agente não acessa a produção.
- Ordem de publicação com o frontend fechada na spec (o frontend atual envia `valuation_method`).
- Migração com `upgrade` → `downgrade -1` (pede confirmação) → `upgrade` no banco local; ler antes o aprendizado do `alembic` no host ([`_shared/learn`](../../docs/_shared/learn/README.md)).
- Notas de revisão nas Inventory 02, 03 e 04 (ADR-001 §5).
- **Pronto quando:** os casos passam, `alembic check` limpo, a rota de troca responde `404` e lista, resumo e detalhe valoram pelo custo médio.

### 3.3. Inventory 10 — telas sem regra de valoração (frontend)

- O histórico continua descrevendo trocas antigas de regra (registros imutáveis da auditoria).
- Notas de revisão nas Inventory 07 e 08.
- **Pronto quando:** os casos passam, `vue-tsc` e `lint` verdes e o cadastro e o detalhe conferidos no navegador.

### 3.4. Transactions 01 — livro-razão e saldo (backend)

- **Teste descartável antes da spec:** preenchimento das linhas antigas com o gatilho de `UPDATE` desligado numa transação (acordo §5).
- A migração confere soma = último `balance_after` por insumo e aborta se divergir (decisão 7.1). Um teste falha se `DISABLE TRIGGER` aparecer em `backend/src/`.
- As escritas que já existem (saldo inicial, troca de unidade base) passam a gravar `balance_after` e `actor_name`.
- Lista, resumo e detalhe do estoque leem o saldo da última linha; o caso de nível em SQL × Python (`test_items_list.py`, caso 22) continua verde.
- **Pronto quando:** os casos passam, inclusive o de consistência (soma = último `balance_after`), e a suíte completa do backend está verde.

### 3.5. Transactions 02 — lançar movimentação (backend)

- Trava do insumo (`lock_item`) antes de ler saldo e custo; teste de concorrência real com `committed_company` (skill `tdd` §5.1).
- Baixas gravam o custo médio do momento e não mudam a média; Entrada e Ajuste para acrescentar atualizam a média (decisões 21 e 23).
- **Pronto quando:** os casos passam, incluindo os de saldo insuficiente, insumo inativo, unidade de outra grandeza, isolamento entre empresas e concorrência.

### 3.6. Transactions 03 — histórico e cards (backend)

- Período com data e hora com fuso; cards líquidos de estorno e sem ajustes (decisões 26 e 27).
- Busca por código sem índice próprio (decisão 29, revisada): o `OR` com as buscas "contém" impediria o uso. Melhoria futura, se a busca ficar lenta: `pg_trgm`.
- **Pronto quando:** os casos passam, incluindo `403` para o cozinheiro e o isolamento entre empresas.

### 3.7. Transactions 04 — estorno (backend)

- **Teste descartável antes da spec:** índice único parcial em `reversal_of_id` sob dois estornos simultâneos.
- Recálculo do custo médio pulando o lançamento estornado; o exemplo do erro de digitação (R$ 899 → volta a R$ 89,90) é caso de teste.
- **Pronto quando:** os casos passam, incluindo senha errada sem gravar nada, segundo estorno recusado e estoquista com `403`.

### 3.8. UI-06 — período e busca com sugestões (components)

- **Teste descartável antes da spec:** calendário de período e combobox do `reka-ui` e a necessidade de declarar `@internationalized/date` (decisão 37; instalação já autorizada).
- **Pronto quando:** os casos passam, axe sem violações nas stories novas, `vue-tsc` e `lint` verdes.

### 3.9. Transactions 05 — página de Movimentações (frontend)

- Troca a tela provisória da feature `movements` e põe `meta.roles` na rota (decisão 32).
- **Pronto quando:** os casos passam e a página conferida no navegador com admin, estoquista e cozinheiro (sem acesso).

### 3.10. Transactions 06 — modal "Nova Movimentação" (frontend)

- Depois de lançar, invalidar também `inventoryKeys.all` (o saldo do estoque mudou).
- **Pronto quando:** os casos passam e os quatro tipos conferidos no navegador, com a prévia de saldo e o aviso de preço.

### 3.11. Transactions 07 — diálogo de estorno (frontend)

- **Pronto quando:** os casos passam; depois, a verificação final da §4.

---

## 4. Verificação final ponta a ponta (skill `verify`)

Com a stack local no ar, depois do passo 11. Contas de teste: admin, estoquista e cozinheiro da empresa A e um admin da empresa B (skill `verify`).

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| V1 | Entrada de 15 kg a R$ 100,00/kg num insumo com 45,5 kg a R$ 89,90/kg | Saldo 60,5 kg; custo médio R$ 92,40/kg; card de Entradas com R$ 1.500,00 |
| V2 | Saída de 10 kg do mesmo insumo | Saldo 50,5 kg; custo médio inalterado; card de Saídas com R$ 924,04 |
| V3 | Saída maior que o saldo; depois "Tudo" | Prévia avisa e o botão fica desabilitado; "Tudo" zera o saldo exatamente |
| V4 | Ajuste para acrescentar (preço pré-preenchido) e para retirar | Saldo e custo conforme o acordo (decisões 21 e 23); ajustes fora dos cards |
| V5 | Entrada digitada a R$ 899,00/kg (insumo a R$ 89,90), saída, depois estorno da Entrada | Aviso de preço no modal; após o estorno, custo médio volta a R$ 89,90/kg e o card de Entradas fica líquido |
| V6 | Estorno com senha errada | "Senha incorreta." no campo; nada gravado |
| V7 | Segundo estorno do mesmo lançamento | Recusado; o original mostra "Estornado" e o estorno "Estorno de MV-…" |
| V8 | Estoquista e cozinheiro | Estoquista lança mas não vê "Estornar"; cozinheiro não vê o menu e recebe `403` pela URL ou pela API |
| V9 | Busca por 4 caracteres do código; período "Personalizado" | Encontra o lançamento; o período filtra lista e cards |
| V10 | Admin da empresa B | Não vê nada da empresa A, nem por URL direta |
| V11 | Visão Geral e detalhe do estoque | Valor pelo custo médio para todo insumo; "Última compra" no detalhe; sem escolha de regra |
