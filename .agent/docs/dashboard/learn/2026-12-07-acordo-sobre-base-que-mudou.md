# Acordo escrito sobre uma base que já tinha mudado

- **Data:** 2026-12-07
- **Módulo:** dashboard
- **Tipo:** armadilha

## Contexto

O acordo do dashboard foi revisado em 05/12 contra a `feat/count-and-label` daquele dia. Em 06/12 a base recebeu a ADR-003, que trocou o CMV por período por CMV por **ciclo fechado** e colidiu com os números de 8 specs. Nada disso apareceu lendo o acordo: apareceu ao conferir o histórico da base.

## Aprendizado

- **Número de spec se confere contra os arquivos da ponta da base**, incluindo as ativas (a ativa também reserva o número), e pelo nome do arquivo, não só pelo número.
- **`git merge-base` em clone raso devolve vazio** e faz ramos parecerem sem histórico comum. Antes de comparar ramos, usar `git rev-list --left-right --count` ou `git cat-file -e <ref>:<caminho>`.
- **Decisão do usuário pode ser superada por ADR posterior da base.** Antes de tratar duas decisões como vigentes, conferir a data de cada uma. Quando a ADR foi aceita depois, ela vale e a decisão antiga é revista com citação.
- **Pode existir ramo mais adiantado do mesmo trabalho.** A `feat/dashboard` estava 71 commits atrás da `feat/dashboard-front`, com implementação e revisões do acordo que o ramo de trabalho não tinha.

## Como aplicar

Antes de fechar um acordo que cita números de spec de outro módulo:

1. Listar os specs da ponta da base (`git ls-tree -r --name-only <base> -- .agent/specs`) e comparar com as reservas, por nome de arquivo.
2. Listar os ramos remotos do mesmo módulo (`git branch -r | grep <modulo>`) e conferir se algum está mais adiantado.
3. Ler as ADRs da base com data posterior ao acordo.
