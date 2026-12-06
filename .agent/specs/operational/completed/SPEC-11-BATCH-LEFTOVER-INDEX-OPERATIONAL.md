# Operational 11 — Sobra de uma leitura do mesmo lote

> **Revisão 1 (2026-12-06) — sobra retirada ([Inventory 38](../../inventory/completed/SPEC-38-LABEL-READING-TOTAL-INVENTORY.md)):** o lote do aparelho fica só com leituras; a operação `leftover` e o `use_index` saem (decisão 151).

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-03) |
| Camada       | Backend (FastAPI) |
| Dependências | Operational 09 (`POST /operational/labels/batch`) |
| Bloqueia     | Operational 10 (a sobra de uma etiqueta lida na mesma lista vai no mesmo lote) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) revisão 6 (1) (tudo ou nada) e decisões 97, 123 e 124; [Operational 09](./SPEC-09-DEVICE-LABELS-LOSSES-OPERATIONAL.md) §4 a §6; Figma A03, A09 e A12 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md) |

> **Revisão 2 (2026-12-03) — implementação:** a recusa por `use_id` e `use_index` juntos, ou nenhum, vem do validador da própria operação; o Pydantic põe o tipo da união no caminho, então o `field` chega como `operations.<i>.leftover`, não `operations.<i>` (§4). O caso 20 confere o prefixo `operations.<i>`. As recusas do índice saem do validador do lote com o caminho exato (`ValidationError` com `loc`), como na tabela do §4.

> **Revisão 1 (2026-12-03) — escrita a pedido do usuário:** na revisão do conjunto, o usuário escolheu manter o "tudo ou nada" do aparelho também para a sobra de uma etiqueta lida na mesma lista (alternativa A da pergunta da Operational 10, D3).

---

## 1. Objetivo

No aparelho, o cozinheiro lê a porção, usa parte e marca "Sobra" na mesma lista (A03). Hoje a operação `leftover` do lote só aceita o `use_id` de uma leitura **já gravada**, então a sobra de uma leitura do mesmo envio não cabe nele. Esta spec deixa a sobra apontar para uma leitura anterior **do mesmo lote**, pelo índice. Assim leitura e sobra são gravadas juntas, tudo ou nada.

## 2. Escopo

**Dentro do escopo**

- `LabelLeftoverOperation` aceita `use_index` (o índice de uma operação `use` anterior do mesmo lote) no lugar de `use_id`, com exatamente um dos dois.
- Validação do lote: `use_index` aponta para uma operação anterior do tipo `use`, e uma leitura recebe no máximo uma sobra no lote.
- O serviço resolve `use_index` pelo `use.id` do resultado já aplicado.

**Fora do escopo**

- Devolução (`return`) pelo índice: devolver uma leitura feita no mesmo envio é tirá-la da lista, coisa do frontend.
- Mudança no app (o app grava cada leitura na hora; a sobra já tem o `use_id`).
- Telas: Operational 10.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/operational/schemas.py` | alterar | `LabelLeftoverOperation` com `use_id` ou `use_index`; validador do `LabelBatchRequest` (§5) |
| `backend/src/modules/operational/services/labels.py` | alterar | `_apply` recebe os resultados anteriores e resolve `use_index` (§6) |
| `backend/tests/modules/operational/test_operational_labels.py` | alterar | Casos 16 a 21 (§10) |
| `backend/src/modules/operational/README.md` | sem mudança de tabela | — |

Sem migração, sem rota nova, sem mudança na resposta.

## 4. Contrato da API

`POST /api/v1/operational/labels/batch`: o corpo continua o da Operational 09. Muda só a operação `leftover`:

```json
{ "kind": "leftover", "use_index": 0, "quantity": "0.200" }
```

| Campo | Regra |
|-------|-------|
| `use_id` | A leitura já gravada (como hoje) |
| `use_index` | Índice (a partir de 0) de uma operação `use` anterior **neste** lote |
| — | Exatamente um dos dois; senão `422` |

A resposta (`LabelBatchOut`) não muda: o resultado da sobra traz `use` (a leitura de origem, já `replaced`) e `portion` (a etiqueta nova), na posição da operação.

**Erros novos (`422`, validação do corpo):**

| Situação | `details[0].field` |
|----------|--------------------|
| `use_id` e `use_index` juntos, ou nenhum | `operations.<i>` |
| `use_index` maior ou igual à posição da sobra | `operations.<i>.use_index` |
| `use_index` aponta para uma operação que não é `use` | `operations.<i>.use_index` |
| Duas sobras com o mesmo `use_index` | `operations.<i>.use_index` |

As recusas de negócio da sobra continuam as do app (`LABEL_LEFTOVER_INVALID`, `LABEL_LEFTOVER_NOT_ALLOWED`...), na posição da sobra (`operations.<i>`), e desfazem o lote inteiro.

## 5. Schemas

```python
class LabelLeftoverOperation(_Request):
    kind: Literal["leftover"]
    use_id: uuid.UUID | None = None          # a reading already saved
    use_index: Annotated[int, Field(ge=0)] | None = None  # a "use" earlier in this batch (Operational 11)
    quantity: inventory.MovementQuantity

    @model_validator(mode="after")
    def _one_reference(self) -> Self:
        if (self.use_id is None) == (self.use_index is None):
            raise ValueError("Send either use_id or use_index")
        return self


class LabelBatchRequest(_Request):
    ...

    @model_validator(mode="after")
    def _leftover_indexes(self) -> Self:
        # use_index points back to a "use" of this batch, at most once each
        ...
```

As mensagens de validação ficam em inglês (são do contrato, não da tela).

## 6. Especificação técnica

- `apply_batch` passa a lista `results` já aplicada para `_apply`. Na sobra com `use_index`, `use_id = results[use_index].use.id`. A leitura foi gravada na mesma transação (savepoint), sem commit; `label_leftover` a enxerga.
- A regra da sobra continua a do app: só da última leitura da porção, menor que a quantidade da etiqueta, uma por leitura, lote inteiro sem sobra (Inventory 30). Uma sobra de leitura de lote inteiro, pelo índice ou não, é recusada como no app.
- A ordem e o evento `protected_action` (`action = "label_batch"`, contagem por tipo) não mudam.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Referência pelo índice da operação, não por um id do cliente | O índice já existe na recusa (`operations.<i>`); não cria um identificador novo no contrato |
| D2 | Só a sobra ganha o índice | Devolver uma leitura do mesmo envio é tirá-la da lista; não há gravação a desfazer |
| D3 | Validação do índice no schema (`422`), não no serviço | É erro de forma do corpo, como o tamanho da lista; não chega a gravar nada |

## 8. Ajustes em outras specs

- Operational 09 (concluída): nota de revisão; a sobra aceita `use_index`.
- Operational 10: a D3 passa a usar o índice (a segunda chamada sai).

## 9. Critérios de aceite

- [x] Leitura e sobra da mesma porção no mesmo lote são gravadas juntas; a etiqueta nova volta em `portion`.
- [x] Recusa da sobra desfaz também a leitura (tudo ou nada) e aponta `operations.<i>` da sobra.
- [x] `use_index` inválido é recusado com `422` antes de qualquer gravação.
- [x] A sobra por `use_id` continua como hoje.
- [x] Suíte completa do backend e `check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/operational/test_operational_labels.py`** (continua a numeração da Operational 09)

| # | Caso | Esperado |
|---|------|----------|
| 16 | `use` da porção 3 e `leftover` com `use_index: 0` | `201`; dois resultados; a leitura `replaced`; etiqueta nova pendente de impressão com a quantidade da sobra |
| 17 | Sobra maior que a etiqueta, pelo índice | `LABEL_LEFTOVER_INVALID` em `operations.1`; a leitura também não ficou |
| 18 | `use_index` apontando para a própria posição ou adiante | `422`, `operations.1.use_index` |
| 19 | `use_index` apontando para um `return` | `422`, `operations.1.use_index` |
| 20 | `use_id` e `use_index` juntos; nenhum dos dois | `422` |
| 21 | Duas sobras com o mesmo `use_index` | `422`, `operations.2.use_index` |
