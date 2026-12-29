# Merge de branches com migrações paralelas: o git não acusa as duas heads, e a revisão de merge desce só com `downgrade <head>`

- **Data:** 2026-12-10
- **Módulo:** _shared
- **Spec relacionada:** Inventory 43 (merge da `develop` na `feat/count-and-label`)
- **Tipo:** armadilha

## Contexto
O merge da `develop` (migração `e41b9ac7026d`) na série da contagem (cadeia até `c8c1681ad041`) não teve conflito de texto em `alembic/versions/`, mas as duas migrações saíam de `6eefddedecbd`: duas heads, e `alembic upgrade head` recusa.

## Aprendizado
- Conflito de migração não aparece no `git merge`: rode `uv run alembic heads` depois de todo merge entre branches que criaram migrações.
- A saída sem editar migração já aplicada é `uv run alembic merge -m "<module>: merge ..." <head1> <head2>`, uma revisão sem operações.
- `alembic downgrade -1` a partir da revisão de merge falha com `FAILED: Ambiguous walk`. Use `alembic downgrade <uma das heads>`: ele desfaz só a revisão de merge e deixa o banco nas duas heads (`alembic current` lista as duas).

## Como aplicar
Depois do merge: `heads` → `merge` → `upgrade head` num banco novo, num banco na head de cada lado (o da `develop` com dados reais de exemplo) e `check`. Para provar a descida (com a confirmação do usuário), `downgrade <head>` e `upgrade head`.
