# Sessão na nuvem: o classificador do modo automático recusa o `alembic downgrade -1`, mesmo com a autorização do usuário

- **Data:** 2026-12-02
- **Módulo:** _shared
- **Spec relacionada:** série do `settings` (Auth 18 a Settings 03)
- **Tipo:** ambiente

## Contexto
Na sessão de backend da série, o usuário autorizou (por mensagem da coordenadora) o `alembic downgrade -1` no banco local para validar cada migração. O comando foi recusado pelo classificador do modo automático ("Destructive" e depois "Undermining Oversight") em quatro tentativas, uma por migração, mesmo contra o `ristoapp_dev` do Postgres do container.

## Aprendizado
A autorização dada na conversa (ou repassada por outra sessão) não libera o comando: o classificador decide por conta própria, e só uma regra de permissão do Bash nas configurações muda isso. Insistir ou contornar (rodar o downgrade por dentro de um teste, por exemplo) é proibido.

## Como aplicar
Numa sessão na nuvem em modo automático: valide `upgrade head` e `alembic check`, tente o `downgrade -1` **uma vez** por série, e, se recusado, registre "não verificado — bloqueado pelo classificador" na spec e siga. Combine com a coordenadora (ou o usuário) quem valida o sobe e desce no fechamento, numa sessão em que o comando seja permitido.
