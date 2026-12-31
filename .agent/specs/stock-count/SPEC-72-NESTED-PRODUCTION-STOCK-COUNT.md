# Stock-Count 72 — "Produção" sem o preparo usado em outro preparo (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Stock-Count 71](./SPEC-71-CMV-READING-STOCK-COUNT.md) |
| Bloqueia     | — |
| Referência   | [Production 27](../production/completed/SPEC-27-NESTED-SEMI-USE-PRODUCTION.md) §6.4; [especificação do Painel](../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.2; **decisão A do lote 2, em aberto** ([índice](../dashboard/README.md)) |

> **Depende da decisão A do usuário.** Esta spec existe só na alternativa recomendada (mesmo valor nas duas telas). Se ele escolher "só o Painel desconta", ela é descartada e nada mais muda no lote.

---

## 1. Objetivo

Um caldo usado num molho conta hoje duas vezes em "Produção" na tela de CMV da Contagem: como caldo e dentro do molho. O total está certo, mas a divisão não. Com esta spec, "Produção" e "Não explicado" têm o mesmo valor na Contagem e no Painel.

## 2. Escopo

**Dentro do escopo:** a composição do CMV em `GET /stock-count/cmv`, `/cmv/cycles/{id}` e no relatório da contagem.
**Fora do escopo:** o total do CMV, os valores por insumo e `parts` (as partes brutas do livro), que não mudam; telas, que já leem `composition`.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/services/cmv.py` | alterar | `_cycle_outs` lê `get_nested_semi_use`; `_composition_out` recebe `nested` |
| `backend/src/modules/stock_count/schemas/cmv.py` | alterar | Comentários de `CycleCompositionOut` (`production` e `unexplained`) |
| `backend/tests/modules/stock_count/test_cmv_nested.py` | criar | §10 |
| `.agent/docs/stock-count/COMO-FUNCIONA.md` | alterar | Uma frase na composição do CMV |

## 4. Contrato da API

Nenhum campo novo. Mudam dois valores de `composition`, e só quando houve preparo usado em outro preparo:

| Campo | Antes | Depois |
|-------|-------|--------|
| `production` | `semi_out` | `semi_out − N` |
| `unexplained` | `raw_counted − semi_produced − sales` | `raw_counted − semi_produced + N − sales` |

## 5. Schemas

Só comentários.

## 6. Especificação técnica

`_cycle_outs` chama `get_nested_semi_use(session, ctx, breaks=[cortes de built.closings])` uma vez, para todos os ciclos da resposta, e soma o segmento de cada ciclo com o mesmo filtro da Stock-Count 71 §6.3 (função `nested_of(cycle, rows)`, compartilhada). São até duas consultas a mais, qualquer que seja o número de ciclos.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `parts` não muda | São as linhas do livro, que outros testes e conferências usam |

## 8. Ajustes em outras specs

Nota de revisão na [Stock-Count 33](./completed/SPEC-33-CYCLE-STOCK-COMPOSITION-STOCK-COUNT.md) (composição do relatório) ao concluir. Nenhum teste existente quebra: os de composição não usam ordem com preparo na ficha, e as provas por propriedade usam `Parts`.

## 9. Critérios de aceite

- [ ] A soma da composição continua igual ao total em todos os casos.
- [ ] `production` e `unexplained` iguais aos de `get_cmv_reading` no mesmo ciclo.
- [ ] Casos da §10, `test_cmv_cycles_api.py`, `test_cycle_sales_api.py` e `test_report_cycle.py` verdes (só estes; a suíte completa roda no fim do lote).

## 10. Casos de teste

`test_cmv_nested.py`:

| # | Caso | Esperado |
|---|------|----------|
| 1 | R$ 40 de caldo usados num molho, no mesmo ciclo | `production` 80, `unexplained` 0, `total` 80 |
| 2 | Sem preparo usado em outro | Composição igual à de antes |
| 3 | O mesmo ciclo na lista, no detalhe e no relatório | Os três iguais |
| 4 | Com vendas ligadas | `unexplained` desconta as vendas; a soma fecha |
| 5 | Ordens em dois ciclos | Cada ciclo desconta só a ordem dele |
| 6 | 2 e 12 ciclos | O número de consultas da leitura de preparos não cresce |
