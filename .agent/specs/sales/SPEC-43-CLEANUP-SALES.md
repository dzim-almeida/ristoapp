# Sales 43 — Restos da baixa de estoque

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (`shared` e `movements`), script de teste do backend e documentação |
| Dependências | — |
| Bloqueia     | — |
| Referência   | [Acordo](../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **266 a 268**, P3 e P5; decisão 223 do [acordo do CMV](../../docs/sales/ACORDO-VENDAS-E-CMV.md) |

---

## 1. Objetivo

Tirar o que sobrou de quando a venda baixava o estoque: componente sem uso e com texto falso, filtro que promete registros novos, script quebrado e documento antigo.

## 2. Escopo

Mudanças pequenas em outros módulos, sem contrato nem regra: por isso numa spec só. **Fora do escopo:** o enum `sale_consumption` e a origem `sales` do livro-razão, que têm histórico; `GET /sales/status` aberto ao estoquista.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/StaleBalance/` | remover | Depende da resposta P3 |
| `frontend/src/shared/components/index.ts`, `index.test.ts`, `README.md` | alterar | Exportações |
| `frontend/src/features/movements/constants.ts` + o teste que o cobre | alterar | Rótulo da origem |
| `backend/scripts/seed_count_and_label.py` | alterar | §6.3 |
| `.agent/docs/sales/SUMMARY.md`, `.agent/docs/components/SUMMARY.md`, `.agent/CODEMAP.md`, `.agent/docs/stock-count/SUMMARY.md` | alterar | Tirar as menções |
| `.agent/docs/sales/README.md` | **só propor** | §6.4; é do time (P5) |

Conferido: fora da própria pasta e do `index.ts`, ninguém usa `StaleBalance*` nem `describeStaleBalance`. As props `actions` do `BaseAlert` e `header-*` do `BaseTable`, que nasceram com a UI-14, têm outros usos e ficam.

## 6. Especificação técnica

### 6.1. `StaleBalance`

Remover a pasta e as exportações. Nota de revisão na [UI-14](../components/completed/SPEC-14-STALE-BALANCE-NOTICE-UI.md). Se a resposta ao P3 for manter o aviso no Estoque, esta parte sai da spec e vira decisão do `inventory`: hoje o texto diz que o saldo está desatualizado, e não está.

### 6.2. Movimentações

`ORIGIN_OPTIONS`: `{ value: 'sales', label: 'Vendas (antigas)' }`. O valor, a palavra da URL e o rótulo da coluna nas linhas antigas não mudam. Nota na [Transactions 17](../transactions/completed/SPEC-17-FRONT-SALE-MOVEMENTS-TRANSACTIONS.md).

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

### 6.4. Proposta para `docs/sales/README.md`

Trocar o quadro inicial e as §1 a §4 por:

> **Vendas (só análise).** O administrador lança as vendas do caixa por arquivo (CSV ou Excel, por produto) ou à mão, por período. O sistema lê o faturamento, liga cada produto a uma ficha técnica, a um item de revenda ou a "Ignorar", e guarda o consumo que as fichas esperam. **Venda não baixa estoque:** quem baixa é a contagem (comprados) e a leitura da etiqueta (produzidos).
>
> **Como funciona**
> 1. Enviar o relatório e informar o período, ou registrar os itens vendidos.
> 2. Conferir na mesma página: o faturamento lido, os produtos a ligar e o consumo esperado. A ligação fica salva para os próximos relatórios.
> 3. Lançar. O lançamento não é editado: errou, cancela com justificativa e lança de novo.
>
> **Regras que mais importam:** o faturamento só vale quando todos os produtos têm valor ou o administrador confirma; dias em comum entre dois lançamentos precisam ser confirmados; dia sem vendas é marcado. Só o administrador entra em Vendas.
>
> **Arquitetura:** `backend/src/modules/sales` depende de `auth`, `inventory` e `recipes`, pelos `public.py`. A Contagem lê as vendas pelo `public.py` do `sales`. O arquivo não é guardado (ADR-002, com o link de hoje).

E, na §5, "Fase 1 — vendas e baixa de estoque" vira "Fase 1 — vendas (implementada; a baixa saiu em 2026-12-01)", e a fase 2, "contagem física (implementada, módulo `stock-count`)".

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O filtro fica, com outro nome | Quem usou Vendas antes de dezembro de 2026 tem registros, e sem o filtro não os acha. "Antigas", sem data, porque cada empresa parou no dia da publicação |
| D2 | O script é corrigido, e não apagado | O `seed_cmv_cycles.py`, que a verificação do CMV usa, parte dele |

## 9. Critérios de aceite

- [ ] `grep -rn "StaleBalance" frontend/src` não acha nada.
- [ ] `seed_count_and_label.py` e, depois, `seed_cmv_cycles.py` terminam sem `skip` por erro num banco local limpo, e uma segunda rodada só pula o que existe.
- [ ] `test`, `lint`, `vue-tsc` e `check_harness.py` verdes.
- [ ] `docs/sales/README.md` só muda com o aval do usuário.

## 10. Casos de teste

1. `index.test.ts`: lista de exportações sem o `StaleBalance`.
2. Movimentações: opção "Vendas (antigas)" filtra por `sales`; linha antiga continua com o rótulo e o link de hoje.
3. O script não tem teste automático: a evidência é a saída das duas rodadas.
