# Sales 43 — Restos da baixa de estoque

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (`shared` e `movements`), script de teste do backend e documentação |
| Dependências | — |
| Bloqueia     | — |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **266 a 268**, P3 e P5; decisão 223 do [acordo do CMV](../../../docs/sales/ACORDO-VENDAS-E-CMV.md) |

> **Revisão 1 (2026-12-31), implementação.** (1) O caso 2 ficou no `MovementsView.test.ts`. (2) Além da tabela da §6.3, o script precisou de mais duas mudanças da API: a estoquista lê a etiqueta só pelo QR (lote e porção) e envia os cartões, e o admin finaliza; a perda declarada passou a existir só no aparelho da cozinha (Operational 09), então o script pareia um aparelho temporário, declara com o PIN do cozinheiro e o revoga. (3) Evidência (banco local novo, backend na porta 8000): `seed_count_and_label.py` sem nenhum `skip` na primeira rodada e só pulando o que existe na segunda; `seed_cmv_cycles.py` com 9 fechamentos e 8 ciclos, e nada a fazer na segunda. (4) `docs/sales/README.md` (§6.4): só a frase da remodelagem passou de "planejada" a "implementada". (5) A suíte completa é a do fim do grupo C ([roteiro](../ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md) §4).

---

## 1. Objetivo

Tirar o que sobrou de quando a venda baixava o estoque: componente sem uso e com texto falso, filtro que promete registros novos, script quebrado e documento antigo.

## 2. Escopo

Mudanças pequenas em outros módulos, sem contrato nem regra: por isso numa spec só. **Fora do escopo:** o enum `sale_consumption` e a origem `sales` do livro-razão, que têm histórico; `GET /sales/status` aberto ao estoquista.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/StaleBalance/` | remover | Aprovado pelo usuário (P3) |
| `frontend/src/shared/components/index.ts`, `index.test.ts`, `README.md` | alterar | Exportações |
| `frontend/src/features/movements/constants.ts` + o teste que o cobre | alterar | Rótulo da origem |
| `backend/scripts/seed_count_and_label.py` | alterar | §6.3 |
| `.agent/docs/sales/SUMMARY.md`, `.agent/docs/components/SUMMARY.md`, `.agent/CODEMAP.md`, `.agent/docs/stock-count/SUMMARY.md` | alterar | Tirar as menções |
| `.agent/docs/sales/README.md` | já alterado | §6.4 |

Conferido: fora da própria pasta e do `index.ts`, ninguém usa `StaleBalance*` nem `describeStaleBalance`. As props `actions` do `BaseAlert` e `header-*` do `BaseTable`, que nasceram com a UI-14, têm outros usos e ficam.

## 6. Especificação técnica

### 6.1. `StaleBalance`

Remover a pasta e as exportações. Nota de revisão na [UI-14](../../components/completed/SPEC-14-STALE-BALANCE-NOTICE-UI.md). O texto diz que o saldo está desatualizado por falta de vendas, e a venda não muda o saldo.

### 6.2. Movimentações

`ORIGIN_OPTIONS`: `{ value: 'sales', label: 'Vendas (antigas)' }`. O valor, a palavra da URL e o rótulo da coluna nas linhas antigas não mudam. Nota na [Transactions 17](../../transactions/completed/SPEC-17-FRONT-SALE-MOVEMENTS-TRANSACTIONS.md).

### 6.3. `seed_count_and_label.py`

O script para nas fichas e, adiante, chama rotas que não existem. O `seed_cmv_cycles.py` depende dele.

| Hoje | Correção |
|------|----------|
| `POST /recipes/categories` sem `group` | Mandar o grupo de cada categoria: `production` para molho e massa, `dish` para o prato (`RecipeGroup`) |
| `create_groups`: `/stock-count/groups` | Remover: os grupos agora são os de insumo (Stock-Count 53) |
| `create_routines`: `/stock-count/routines` | Remover |
| Contagens com `scope: "groups"` e `group_ids` | `scope: "item_groups"` e `item_group_ids`, com os grupos do Estoque |
| `POST /stock-count/executions` sem `name` | Mandar um nome por contagem |
| Envio, validação e etiquetas | Rodar e ajustar o que mudou nas Stock-Count 49 a 59 |

Sem mudar os cenários que ainda fazem sentido. O que não fizer mais sentido sai do texto do topo do arquivo.

### 6.4. `docs/sales/README.md`

Aplicado em 2026-12-31, com o aval do usuário (P5). Nada a fazer aqui: ao concluir a série, conferir que o texto continua valendo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O filtro fica, com outro nome | Quem usou Vendas antes de dezembro de 2026 tem registros, e sem o filtro não os acha. "Antigas", sem data, porque cada empresa parou no dia da publicação |
| D2 | O script é corrigido, e não apagado | O `seed_cmv_cycles.py`, que a verificação do CMV usa, parte dele |

## 9. Critérios de aceite

- [x] `grep -rn "StaleBalance" frontend/src` não acha nada.
- [x] `seed_count_and_label.py` e, depois, `seed_cmv_cycles.py` terminam sem `skip` por erro num banco local limpo, e uma segunda rodada só pula o que existe.
- [x] `test`, `lint`, `vue-tsc` e `check_harness.py` verdes. Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.

## 10. Casos de teste

1. `index.test.ts`: lista de exportações sem o `StaleBalance`.
2. Movimentações: opção "Vendas (antigas)" filtra por `sales`; linha antiga continua com o rótulo e o link de hoje.
3. O script não tem teste automático: a evidência é a saída das duas rodadas.
