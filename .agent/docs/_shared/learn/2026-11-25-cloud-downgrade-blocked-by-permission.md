# Sessão na nuvem: o `alembic downgrade -1` pode ser recusado pela permissão do ambiente

- **Data:** 2026-11-25
- **Módulo:** _shared
- **Spec relacionada:** Stock-Count 01
- **Tipo:** ambiente

## Contexto
Validando a migração da Stock-Count 01 no `ristoapp_dev` local, com o `downgrade -1` autorizado pelo usuário na conversa, o comando foi recusado pelo classificador de permissões da sessão (ação destrutiva). `upgrade head` e `alembic check` passaram.

## Aprendizado
A autorização dada na conversa não libera o comando na camada de permissões do ambiente. Insistir ou contornar (por um teste, por exemplo) não é aceitável.

## Como aplicar
Não repita o comando nem o contorne. Valide `upgrade head` e `alembic check`, registre o `downgrade` como "não verificado" com o motivo na spec e no resumo, e peça ao usuário que o rode localmente ou libere a permissão.
