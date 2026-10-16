# Alembic em cadeia com pipe para o `tail`: um `upgrade` que falha deixa o `downgrade -1` desfazer a migração anterior

- **Data:** 2026-10-13
- **Módulo:** _shared
- **Spec relacionada:** Inventory 09
- **Tipo:** armadilha

## Contexto
Validando a migração da Inventory 09 com `upgrade && downgrade -1 && upgrade` numa linha só, cada comando com `| tail -1`. O `upgrade` falhou (nome de `CHECK` duplicado pela convenção), mas o código de saída era o do `tail` (0), e o `downgrade -1` rodou a partir da revisão **anterior**: apagou insumos, embalagens e livro-razão do banco local do compose.

## Aprendizado
- Num pipe, `$?` é o do último comando. `alembic ... | tail` nunca para uma cadeia `&&`.
- `drop_constraint` com o nome completo (`ck_<tabela>_<nome>`) leva o prefixo de novo pela `NAMING_CONVENTION`. Use `op.f("ck_...")` (nome final) ou o nome curto.

## Como aplicar
- Cada passo do Alembic num comando próprio, sem pipe, conferindo `alembic current` antes do `downgrade -1` (só desça se o `current` for a revisão nova).
- Antes de validar uma migração no banco do compose, avise que o `downgrade` apaga dados das tabelas que ele desfaz.
