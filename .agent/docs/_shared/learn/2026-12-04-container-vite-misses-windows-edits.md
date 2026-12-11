# O Vite do contêiner não vê as edições feitas no Windows

- **Data:** 2026-12-04
- **Módulo:** _shared
- **Spec relacionada:** verificação da série da contagem e etiqueta (fase 2)
- **Tipo:** ambiente

## Contexto
Na opção B da skill `verify` (stack toda no Docker), corrigi um composable no Windows e recarreguei a página para conferir no navegador.

## Aprendizado
O arquivo dentro do contêiner já estava certo, mas o Vite seguiu servindo o módulo antigo, e a tela mostrou o defeito corrigido. O volume `./frontend/src` no Windows não avisa o Vite das mudanças, e o Vite não está em modo polling. Recarregar a página não resolve.

## Como aplicar
Depois de editar o frontend e antes de conferir no navegador da opção B, reinicie o contêiner: `docker compose stop frontend` e `docker compose up -d frontend`, fora do sandbox. Depois, recarregue a página. Para confirmar que o código novo está no ar, busque o módulo pelo `fetch` (`/src/features/...`) e procure um trecho da mudança. Na dúvida se um defeito persiste, confira isso antes de reabrir a correção.
