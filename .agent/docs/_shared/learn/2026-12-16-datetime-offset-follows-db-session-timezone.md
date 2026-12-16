# Data lida de novo do banco depois de um `commit` vem no fuso da sessão do Postgres: compare instantes, não strings

- **Data:** 2026-12-16
- **Módulo:** _shared
- **Spec relacionada:** Inventory 19 (caso 04)
- **Tipo:** armadilha

## Contexto
`test_reprinting_keeps_the_lot_dates` passava no CI e na nuvem, mas falhava no Postgres local com fuso `America/Sao_Paulo`: `'...Z' != '...-03:00'`, o mesmo instante.

## Aprendizado
Antes do `commit`, a resposta usa o objeto da fixture, em UTC (`Z`). O `commit` expira o objeto, e a releitura traz o `timestamptz` no `TimeZone` da sessão do banco (`-03:00`). O contrato da API só exige ISO 8601 com fuso (`api-contract.md`), então o offset pode variar entre duas respostas.

## Como aplicar
Em teste, compare datas da API como instantes: `datetime.fromisoformat(a) == datetime.fromisoformat(b)`, nunca as strings, sobretudo antes e depois de uma escrita. Para reproduzir: `PGTZ=America/Sao_Paulo TEST_DB=local uv run pytest <teste>`.
