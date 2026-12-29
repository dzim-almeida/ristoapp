# `downgrade` se prova com diff do schema contra um banco de referência, e os dados com linhas semeadas sem FK

- **Data:** 2026-12-04
- **Módulo:** _shared
- **Spec relacionada:** Stock-Count 22
- **Tipo:** padrão validado

## Contexto
Na verificação do `downgrade -1` da `76c98ea50f7d` (apaga tabelas e troca um `CHECK`), "rodou sem erro" em banco vazio não provava que o schema voltava igual, nem exercitava o `UPDATE` de dados do `upgrade`.

## Aprendizado
- **Schema:** suba um segundo banco só até a revisão anterior (`alembic upgrade <rev>` com `DATABASE_URL` apontando para ele) e compare `pg_dump --schema-only --no-owner` dos dois, sem as linhas `--`, vazias e de `alembic_version`. A única diferença esperada é o token aleatório do `\restrict`.
- **Dados:** nesse banco de referência, `SET session_replication_role = replica` (como superusuário) deixa inserir as linhas que a migração converte sem montar a cadeia de chaves estrangeiras; `CHECK` e `NOT NULL` continuam valendo.
- `su postgres -c "psql -f <arquivo>"` não lê o scratchpad (permissão); passe o SQL pela entrada padrão (`psql ... < arquivo`).

## Como aplicar
Ao validar uma migração destrutiva, com o `downgrade` autorizado: diff do schema contra a referência e, se o `upgrade` converte dados, semear e conferir as linhas.
