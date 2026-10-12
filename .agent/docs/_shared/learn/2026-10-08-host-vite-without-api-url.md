# Vite do host sem `VITE_API_BASE_URL`: a API responde 404 em `localhost:5173/api/v1`

- **Data:** 2026-10-08
- **Módulo:** _shared
- **Spec relacionada:** Inventory 05 (verificação ponta a ponta)
- **Tipo:** ambiente

## Contexto
Na opção A da skill `verify` (frontend no host pelo `preview_start` com `name: "frontend"`), o login falhava sem mensagem útil: `POST localhost:5173/api/v1/auth/login → 404`.

## Aprendizado
O `shared/api/client.ts` monta a URL com `VITE_API_BASE_URL`. O compose define essa variável para o container do frontend; o Vite do host só a recebe se o `frontend/.env` a tiver, e nesta máquina não tem. Sem ela, as chamadas vão para o próprio Vite e voltam 404.

## Como aplicar
Para verificar com a API local, use a opção B: `docker compose up -d --build frontend` (confira o código servido com `curl http://localhost:5173/src/<arquivo>`; depois de editar no host, `docker compose up -d --force-recreate --no-deps frontend`). O Storybook pelo `preview_start` continua bom para telas com dados prontos.

Sintoma de código velho no container (Inventory 07): o arquivo dentro do container já está atualizado (`docker compose exec frontend cat ...`), mas o Vite serve a versão antiga, porque o watcher não percebe a edição feita no host pelo bind mount do Windows. Uma rota nova some (`router.hasRoute(...)` falso) e o `RouterLink` dela não renderiza nada. `docker compose restart frontend` resolve.
