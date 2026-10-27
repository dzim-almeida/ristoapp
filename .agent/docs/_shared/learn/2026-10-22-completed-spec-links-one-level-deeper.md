# Spec movida para `completed/` fica um nível mais funda: links para `docs/` precisam de `../../../`

- **Data:** 2026-10-22
- **Módulo:** _shared
- **Spec relacionada:** Inventory 11
- **Tipo:** armadilha

## Contexto
Ao concluir a Inventory 11, os links da spec para `docs/` (`../../docs/...`) pararam de abrir depois do `git mv` para `specs/inventory/completed/`.

## Aprendizado
`specs/{module}/` e `specs/active/` ficam a dois níveis de `.agent/`; `specs/{module}/completed/` fica a três. O passo de mover a spec (skill `doc` §6) corrige os links que **apontam para** ela, mas não os links **de dentro** dela. Em 2026-10-22, 10 specs de `specs/inventory/completed/` ainda tinham `../../docs/` quebrado.

## Como aplicar
Depois do `git mv` para `completed/`, troque `](../../docs/` por `](../../../docs/` na spec movida (e `../outro-modulo/` por `../../outro-modulo/`) e confira se cada link relativo existe a partir da pasta nova.
