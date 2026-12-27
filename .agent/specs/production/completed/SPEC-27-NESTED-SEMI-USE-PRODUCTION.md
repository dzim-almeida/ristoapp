# Production 27 — Preparo usado em outro preparo (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-27) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Production 22](./SPEC-22-LABEL-CHECK-LOSS-PRODUCTION.md) |
| Bloqueia     | "CMV do período por caminho" do Painel (lote 2) |
| Referência   | [Especificação do Painel](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.2; [visão](../../../docs/dashboard/VISAO-DE-NEGOCIO.md) decisão 13 |

---

## 1. Objetivo

Um caldo usado num molho sai do estoque duas vezes: como caldo e, depois, dentro do molho. Esta leitura diz quanto valem os preparos usados em outros preparos (**N**), para o Painel não contar os dois em "Produção".

## 2. Escopo

**Dentro do escopo:** o valor N por intervalo de datas e por preparo.
**Fora do escopo:** montar o CMV por caminho (lote 2); mudar o CMV da Contagem, cujo total já está certo.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/production/services/nested_use.py` | criar | `NestedSemiUse` e `get_nested_semi_use` |
| `backend/src/modules/production/database/repository.py` | alterar | `completed_item_values` |
| `backend/src/modules/production/public.py`, `README.md` | alterar | Exporta os dois nomes; índice |
| `backend/tests/test_architecture.py` | alterar | `PRODUCTION_PUBLIC_API` com os dois nomes |
| `.agent/rules/backend-architecture.md` | alterar | §4, contrato do `production` |
| `backend/tests/modules/production/test_nested_semi_use.py` | criar | §10 |

## 4. Contrato da API

Nenhuma rota.

## 5. Schemas

```python
@dataclass(frozen=True, slots=True)
class NestedSemiUse:
    """What the orders completed inside one segment used of a semi-prepared item, by the recipe."""

    segment: int  # completion in (breaks[segment - 1], breaks[segment]]; 0 = up to the first break
    item_id: uuid.UUID  # the semi-prepared item used, not the one produced
    value: Decimal  # R$, 2 places, never negative
```

## 6. Especificação técnica

### 6.1. `get_nested_semi_use(session, ctx, *, breaks) -> list[NestedSemiUse]`

1. `completed_item_values`: uma consulta em `production_order_items` com `production_orders`, da empresa, que soma `posted_total_value` por segmento e insumo. Só ordens `completed`, com `labels_read_confirmed` verdadeiro e `closed_at` até a última data.
2. `get_stock_items` dos insumos achados; ficam só os `SEMI_PREPARED`. O `production` não lê tabela do `inventory`.

- **Intervalos** iguais aos de `get_cycle_ledger_totals`: início exclusivo, fim inclusivo. A conclusão grava `closed_at` e a data da Entrada do lote com o mesmo instante, então a ordem e o preparo produzido caem no mesmo ciclo.
- Datas vazias, sem fuso ou fora de ordem crescente → `ValueError`. Datas são erro de quem chama, nunca do usuário.
- Só leitura, sem trava nem `commit`; número fixo de consultas.

### 6.2. Só ordens com a etiqueta lida

`labels_read_confirmed` é verdadeiro em toda ordem com preparo na ficha concluída desde a Production 22. Nessas, o caldo sai por `label_use`, que o CMV soma em `semi_out`.

Nas ordens anteriores à Production 20, ele saía por `production_use`, que o CMV soma em `others`. Descontar essas ordens de `semi_out` tiraria um valor que não está lá.

Entre a Production 20 e a 22 (2 a 7 de dezembro de 2026), a leitura dentro da ordem já gravava `label_use`, mas nada garante que ela foi feita. Essas ordens também ficam fora: em ciclos desses dias, Produção pode aparecer um pouco maior.

### 6.3. Valor nulo e troca de unidade

- `posted_total_value` é nulo só em ordem não concluída, fora da leitura. Insumo sem custo grava 0. A soma usa `COALESCE(..., 0)`.
- O resultado é em R$, sem quantidade: não há o que converter. O insumo comprado que trocou de unidade não entra em N, e semi-preparado não troca de unidade (`refuse_semi_prepared`).

### 6.4. Regra para o lote 2

Partes do CMV em `stock_count/services/cmv.py`:

- **Produção** = `semi_out − N`
- **Não explicado** = `raw_counted − (semi_produced − N) − Vendas` (sem vendas, "Saída sem registro", com Vendas = 0)

N sai de uma parte e entra na outra: **o total do CMV não muda**.

Exemplo: R$ 100,00 de insumos viram caldo. R$ 40,00 do caldo e R$ 60,00 de insumos viram molho (R$ 100,00). Saem R$ 80,00 de molho para os pratos.

| Parte | Sem descontar | Com N = 40 |
|-------|---------------|------------|
| Produção | 40 + 80 = 120 | **80** |
| Não explicado | 160 − 200 = −40 | **0** |
| **Total** | **80** | **80** |

- Somar N só dos preparos que estão no ciclo: se o grupo Produção não conta no CMV, `semi_out` e `semi_produced` são zero, e N também precisa ser.
- N é o previsto pela ficha, e a saída do caldo é a da etiqueta. O que foi usado além da ficha fica em Produção, como pede a especificação §4.2.
- **Limite conhecido:** se a etiqueta foi lida antes da contagem e a ordem concluída depois, a saída fica num ciclo e o desconto no outro. O total de cada ciclo não muda; só a divisão entre as duas partes.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Valor gravado na conclusão, não o custo de hoje | É o mesmo que entrou no custo do molho, e por isso o desconto fecha |
| D2 | Só ordens com `labels_read_confirmed` | §6.2 |
| D3 | Por preparo, não um total | Quem chama aplica os mesmos insumos do ciclo |
| D4 | Checagem das datas própria, curta | A do `inventory` não está no contrato público, e exportá-la só para isso cresceria o contrato |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] O exemplo da §6.4 dá N = 40,00 (caso 1).
- [x] Mesmo número de consultas com 1 e com 20 ordens, nenhuma com trava.
- [x] `tests/test_architecture.py` verde com a lista nova.
- [x] `TEST_DB=local uv run pytest` verde (3996 testes, no fim do lote).

## 10. Casos de teste

`test_nested_semi_use.py`:

| # | Caso | Esperado |
|---|------|----------|
| 1 | Molho com R$ 40,00 de caldo e R$ 60,00 de insumo comprado | Uma linha: o caldo, 40,00 |
| 2 | Ordens antes, exatamente na data e depois de cada data de corte | Início exclusivo, fim inclusivo; depois da última, fora |
| 3 | Duas ordens no mesmo intervalo usando o caldo; outra usando um fundo | Caldo somado; fundo em linha própria |
| 4 | Três níveis: fundo → caldo → molho | Fundo e caldo, cada um uma vez |
| 5 | Ordem pendente, cancelada sem uso e cancelada com perda | Fora |
| 6 | Ordem concluída com `labels_read_confirmed` nulo | Fora |
| 7 | Caldo sem custo médio | Valor 0, sem erro |
| 8 | Insumo comprado da ordem trocou de unidade depois | Resultado igual |
| 9 | Ordem de outra empresa | Fora |
| 10 | Datas vazias, sem fuso ou fora de ordem | `ValueError` |
| 11 | 1 e 20 ordens | Mesmo número de consultas, sem `FOR UPDATE` |
| 12 | `closed_at` da ordem e data da Entrada do lote no livro | O mesmo instante |
