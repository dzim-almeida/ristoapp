# O checkout local fica atrás do `origin` quando a série anda na nuvem: verifique o commit antes

- **Data:** 2026-12-07
- **Módulo:** _shared
- **Spec relacionada:** verificação C8 da série da contagem e etiqueta
- **Tipo:** ambiente

## Contexto
O usuário pediu a verificação C8 "na branch" no computador dele. O `git status` do início da sessão dizia "em dia com o origin", e rodei a verificação inteira no commit local.

## Aprendizado
O `git status` compara com a última busca, não com o GitHub. As sessões na nuvem tinham enviado 110 commits (contratos novos de CMV e relatório, cinco migrações), e a pendência a verificar só existia no `origin`. A primeira rodada testou código velho e foi descartada.

## Como aplicar
Antes de uma verificação no computador do usuário, rode `git fetch origin <branch>` (fora do sandbox) e compare `git rev-parse HEAD` com `origin/<branch>`. Atrás: alinhe com `git pull --ff-only`, reconstrua a stack (`docker compose up -d --build`) e aplique as migrações no banco local antes de testar. Leia a pendência no `PROGRESSO` do `origin`, não no local.
