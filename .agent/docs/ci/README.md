# CI — Integração contínua e loop de PR

Módulo de infraestrutura do repositório. Não faz parte da RFC de nenhum módulo de negócio.

## Visão geral

Todo PR para `develop` ou `main` roda o workflow `.github/workflows/ci.yml`, que repete a verificação local do `AGENT.md` §7: pytest no backend (Postgres 16 como service container, `TEST_DB=local`) e lint, Vitest e build (`vue-tsc -b`) no frontend. O job `ci-ok` agrega o resultado e é o check a marcar como obrigatório na proteção de branch.

Sobre o CI roda o **loop de PR** (skill `pr-loop`): com o PR aberto e a pedido do usuário, o agente assina os eventos do PR, lê o log do job que falhou, corrige falhas de código e envia a correção, dentro dos limites do Harness.

## Fora do escopo

Deploy (Vercel, Render), cobertura, matriz de versões e testes ponta a ponta.
