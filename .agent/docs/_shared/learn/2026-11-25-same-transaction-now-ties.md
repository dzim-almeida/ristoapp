# Linhas gravadas na mesma transação têm o mesmo `now()`: ordenar por `created_at` empata

- **Data:** 2026-11-25
- **Módulo:** _shared
- **Spec relacionada:** Stock-Count 06 (trilha de eventos, caso 69)
- **Tipo:** armadilha

## Contexto
A trilha da contagem (`GET /events`, do mais novo ao mais antigo) saía fora de ordem nos testes: todas as requisições rodam dentro da transação externa da `db_session`, e o `server_default now()` devolve o instante do início dela.

## Aprendizado
No Postgres, `now()` é o início da transação, não o relógio. Num teste com a sessão compartilhada, ou num caso de uso que grava várias linhas numa transação, todas recebem o mesmo `created_at`, e um desempate por `id` (UUID aleatório) não dá ordem.

## Como aplicar
Quando a ordem por tempo importa (trilhas, históricos), preencha `created_at` na aplicação com `datetime.now(UTC)` no momento da gravação (como `stock_count/services/events.py`), ou use `clock_timestamp()` no banco.
