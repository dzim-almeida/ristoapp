# Frontend no host: sem `VITE_API_BASE_URL`, a API vai para a porta do Vite e volta 404

- **Data:** 2026-10-08
- **Módulo:** _shared
- **Spec relacionada:** Inventory 05 e Transactions 08 a 10 (verificação ponta a ponta)
- **Tipo:** ambiente

## Contexto
Na opção A da skill `verify` (frontend no host pelo `preview_start` com `name: "frontend"`), o login falhou sem mensagem útil ("Ocorreu um erro inesperado.") e a rede mostrou `POST localhost:5173/api/v1/auth/login → 404`. Apareceu em 2026-10-08 e voltou em 2026-10-14.

## Aprendizado
O cliente HTTP usa `${import.meta.env.VITE_API_BASE_URL ?? ''}/api/v1` (`shared/api/client.ts`). O compose passa `VITE_API_BASE_URL=http://localhost:8000` ao container do frontend. O Vite do host só a tem se o `frontend/.env` a definir (como o `frontend/.env.example`). Sem ela, as chamadas vão para a própria porta do Vite, que não tem proxy.

## Como aplicar
Antes da opção A, confira na rede o endereço do primeiro `POST /auth/login` ou `/auth/refresh`: tem de ser `localhost:8000`. Se for `localhost:5173`, use a opção B (`docker compose up -d --build frontend`; depois de editar no host, `docker compose up -d --force-recreate --no-deps frontend`), ou peça ao usuário para copiar `VITE_API_BASE_URL` do `frontend/.env.example` para o `frontend/.env` (o agente não edita arquivos `.env`). O Storybook pelo `preview_start` segue bom para telas com dados prontos. Código velho servido pelo container na opção B: skill `verify` §1.2.
