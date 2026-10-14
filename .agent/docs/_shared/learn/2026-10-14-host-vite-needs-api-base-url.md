# Frontend no host: sem `VITE_API_BASE_URL`, a API vai para a porta do Vite e volta 404

- **Data:** 2026-10-14
- **Módulo:** _shared
- **Spec relacionada:** verificação da embalagem e da remodelação (Transactions 08 a 10)
- **Tipo:** ambiente

## Contexto
Na skill `verify`, opção A (banco e backend no compose, frontend no host pelo `preview_start` com `name: "frontend"`), o login falhou com "Ocorreu um erro inesperado." e a rede mostrou `POST http://localhost:5173/api/v1/auth/login → 404`.

## Aprendizado
- O cliente HTTP usa `${import.meta.env.VITE_API_BASE_URL ?? ''}/api/v1` (`shared/api/client.ts`). O compose passa `VITE_API_BASE_URL=http://localhost:8000` ao container do frontend; o Vite do host só a tem se o `frontend/.env` a definir (como o `frontend/.env.example`). Sem ela, as chamadas vão para a própria porta do Vite, que não tem proxy.
- A opção B (`docker compose up -d --force-recreate --no-deps frontend`) funcionou na hora e serviu o código atual.

## Como aplicar
- Antes da opção A, confira na rede o endereço do primeiro `POST /auth/login` ou `/auth/refresh`: tem de ser `localhost:8000`. Se for `localhost:5173`, use a opção B, ou peça ao usuário para copiar `VITE_API_BASE_URL` do `frontend/.env.example` para o `frontend/.env` (o agente não edita arquivos `.env`).
