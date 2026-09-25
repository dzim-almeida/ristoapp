# Migrações antigas recebem a `NAMING_CONVENTION` atual ao rodar

- **Data:** 2026-09-24
- **Módulo:** _shared
- **Spec relacionada:** SPEC-02 (auth)
- **Tipo:** armadilha

## Contexto
A `4622fa727f96` cria `users` com `PrimaryKeyConstraint('id')` sem nome. Um rename fixo `users_pkey → pk_users` passou no banco de dev e quebrou no banco de testes, que é novo.

## Aprendizado
O `op.create_table` usa a convenção de nomes do `target_metadata` **no momento em que roda**. Constraint sem nome em migração antiga ganha nomes diferentes: o padrão do Postgres (`users_pkey`) nos bancos migrados antes da convenção, e o da convenção (`pk_users`) nos bancos novos.

## Como aplicar
- Ao alterar uma constraint criada sem nome numa migração antiga, trate os dois nomes: `DO $$ ... IF EXISTS (pg_constraint) ... $$`.
- Valide toda migração num banco novo (a suíte já faz isso) **e** num banco que já estava no head anterior.
