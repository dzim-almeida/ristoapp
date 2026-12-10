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

## Ocorrência (2026-12-10)
O `vue-router` 5.7.0 saiu em 2026-12-10 e tirou `state` do tipo de `router.options.history`. O `vue-tsc -b` do `npm run build` passou a falhar em `NewPostingView.vue`, `PostingDetailView.vue` e em 7 testes. A Vercel também instala sem lock: o mesmo commit da `develop` (`5c38a5e`), que tinha feito deploy em 2026-11-26, falhou no redeploy desse dia. A correção imediata foi fixar `"vue-router": "~5.6.1"` no `package.json`. Para achar a causa: compare a data dos builds com a data das versões (`npm view <pacote> time`) e reproduza com uma instalação limpa.
