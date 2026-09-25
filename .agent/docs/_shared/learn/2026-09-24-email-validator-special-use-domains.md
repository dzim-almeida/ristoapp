# `EmailStr` recusa domínios de uso especial (`.local`, `.test`, `localhost`)

- **Data:** 2026-09-24
- **Módulo:** _shared
- **Spec relacionada:** SPEC-03 (auth)
- **Tipo:** armadilha

## Contexto
O exemplo do seed na Spec 03 (`admin@ristoapp.local`) falhou no `NormalizedEmail` com "special-use or reserved name".

## Aprendizado
O `email-validator` usado pelo `EmailStr` do Pydantic rejeita domínios reservados: `x.local`, `x.test` e `localhost` falham; `example.com` e `ristoapp.com.br` passam.

## Como aplicar
Em testes, seeds, fixtures e exemplos de specs, use domínios comuns (`@ristoapp.com.br`, `@example.com`), nunca `.local` ou `.test`.
