# Vite no Docker (Windows) não vê arquivos editados no host

- **Data:** 2026-09-25
- **Módulo:** _shared
- **Spec relacionada:** SPEC-12
- **Tipo:** ambiente

## Contexto
Teste de ponta a ponta com `docker compose up`: o navegador continuava rodando o código antigo depois de uma correção, mesmo após recarregar a página.

## Aprendizado
Com o código montado por volume a partir do Windows, o container do frontend não recebe os eventos de mudança de arquivo. O Vite continua servindo a versão compilada antes, sem erro nem aviso. A imagem também não reinstala dependências novas do `package.json` sem `--build`.

## Como aplicar
Antes de testar no navegador, confira se o servidor tem a versão atual (ex.: `curl http://localhost:5173/src/<arquivo>` e procure um trecho novo). Se não tiver, rode `docker compose up -d --force-recreate --no-deps frontend` (ou `--build` se mudaram dependências). Alternativa: `npm run dev` direto no host.
