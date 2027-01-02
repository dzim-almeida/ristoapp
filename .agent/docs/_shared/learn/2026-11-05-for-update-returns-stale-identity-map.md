# `FOR UPDATE` depois de uma leitura na mesma sessão devolve o objeto antigo

- **Data:** 2026-11-05
- **Módulo:** _shared
- **Spec relacionada:** Inventory 17 a 19 (testes de corrida)
- **Tipo:** armadilha

## Contexto
O "Descartar lote" lê o lote sem trava (para achar o insumo), trava o insumo e relê o lote com `FOR UPDATE`. Com dois descartes simultâneos, o segundo esperou a trava, mas viu o saldo de antes do primeiro e gravou uma Perda que levaria o livro-razão abaixo de zero (`CheckViolation`, 500). O teste só passou na suíte comum porque nela não havia concorrência real.

## Aprendizado
O `SELECT ... FOR UPDATE` espera a trava e o Postgres devolve a linha atual, mas o SQLAlchemy entrega o objeto que já está no identity map da sessão, com os atributos lidos antes. Travar não atualiza o objeto.

## Como aplicar
- Toda consulta com `with_for_update()` que pode achar um objeto já carregado na sessão leva `.execution_options(populate_existing=True)` (como `get_item`, `get_order`, `get_recipe` e as leituras de lote, separação e porção).
- Teste de concorrência só vale provado: rode-o com as travas desligadas e veja falhar. O plugin descartável do experimento (troca `Select.with_for_update` por um no-op, ou força `for_update=False` em funções do repositório) fica no scratchpad, nunca no repositório.

> **Atualização (2027-01-02, Team 06):** o identity map guarda referências fracas. Com sessões reais, a cópia velha só existe enquanto algo segura o objeto, então um teste de corrida passa sem o `populate_existing` mesmo quando a consulta não o tem. Para prová-lo, carregue as linhas na sessão da requisição antes da trava e guarde-as numa lista (`slow_first_lock` em `tests/modules/team/test_last_admin_concurrency.py`).

> **Atualização (2026-11-19, Sales 09):** o mesmo vale para um `INSERT ... ON CONFLICT DO UPDATE` (upsert por SQL): ele não atualiza o objeto que já está na sessão, e um `select` seguinte na mesma sessão devolve o valor antigo. Leitura logo depois de um upsert (ou em teste com a sessão compartilhada) leva `execution_options(populate_existing=True)`.
