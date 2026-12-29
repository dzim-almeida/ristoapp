# `frontend/package-lock.json` está no `.gitignore`: `npm ci` falha no CI e numa worktree limpa

- **Data:** 2026-11-17
- **Módulo:** _shared
- **Spec relacionada:** CI-01
- **Tipo:** armadilha

## Contexto
Ao escrever o workflow do GitHub Actions, o `npm ci` (o passo normal de CI) falhou com "can only install with an existing package-lock.json". O `frontend/.gitignore` ignora `package-lock.json`, então um clone novo, uma worktree e o runner do CI não o têm. O `frontend/Dockerfile` também usa `npm ci` com `COPY package-lock.json`, e só funciona porque o arquivo existe na máquina de quem constrói.

## Aprendizado
No CI o passo é `npm install --no-audit --no-fund`, e o `setup-node` não consegue usar `cache: npm` (precisa do lock). O CI instala as versões mais novas dentro dos intervalos do `package.json`: uma dependência que muda pode deixar o CI vermelho sem mudança no código.

## Como aplicar
- Ao ver o CI vermelho por erro de dependência ou de tipo vindo de `node_modules`, suspeite primeiro de uma versão nova instalada, antes de procurar o bug no código.
- A saída estrutural é versionar o lock (tirar do `.gitignore`) e trocar por `npm ci`. É decisão do usuário (mexe em dependências), por isso a CI-01 só a registra como pendência.

> **Atualização (2026-12-10):** o risco aconteceu. O `vue-router` 5.7.0 saiu em 2026-12-10 e passou a tipar `router.options.history` sem `state`. O `npm install` pegou a versão nova pelo intervalo `^5.3.1`, e o `vue-tsc` (e com ele o `npm run build` do CI) deu 32 erros TS2339 em código que não tinha mudado; a `develop` também quebraria. Como diagnóstico, troque só o pacote numa cópia do `frontend/` no scratchpad pela versão anterior (`npm pack <pkg>@<versão>` e extrair em `node_modules/<pkg>`) e rode o `vue-tsc` de novo: assim você confirma a causa sem mexer nas dependências do projeto. A correção aprovada pelo usuário foi travar `"vue-router": "~5.6.1"`; a saída estrutural (versionar o lock) continua pendente. Na `develop`, o `vue-tsc -b` do `npm run build` falhou em `NewPostingView.vue`, `PostingDetailView.vue` e em 7 testes, e a Vercel, que também instala sem lock, falhou no redeploy do commit `5c38a5e` (com deploy feito em 2026-11-26). Outra forma de achar a causa: comparar a data dos builds com a das versões (`npm view <pacote> time`) e reproduzir com uma instalação limpa.
