# Teste de rota com o router real compila as views preguiçosas e estoura os 5 s

- **Data:** 2026-10-01
- **Módulo:** _shared
- **Spec relacionada:** Team 04 (casos 13 e 14); NAV-01 (`router.test.ts`, caso 05)
- **Tipo:** armadilha

## Contexto
Os testes de rota do `team` usam o `createAppRouter` de verdade. Sozinhos, passavam; com a suíte inteira (65 arquivos, Storybook aberto), o primeiro `router.push` de cada arquivo falhou com `Test timed out in 5000ms`, de forma intermitente. O caso 05 do `src/router.test.ts` (NAV-01) falhou na mesma rodada.

## Aprendizado
A primeira navegação resolve os `component: () => import(...)` da rota (`MainLayout.vue`, a view da página, `ForbiddenView.vue`). No Vitest, esse `import` compila a view e tudo o que ela importa na hora, dentro do tempo do teste: só a negação de acesso levava 3,2 s sozinha. Sob carga, passa dos 5 s.

## Como aplicar
Teste que confere só para onde o router vai (nome, caminho, guarda) troca as views preguiçosas por um stub, no topo do arquivo:

```ts
vi.mock('@/shared/layout/MainLayout/MainLayout.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/TeamView.vue', () => ({ default: { render: () => null } }))
```

Quando o arquivo também monta as páginas reais (como o `src/router.test.ts`, que monta o `MainLayout`), não troque por stub: compile-as uma vez num `beforeAll` com prazo próprio, percorrendo as rotas e chamando cada `component` que for função (`beforeAll(async () => { await Promise.all(lazyPages(routes).map((load) => load())) }, 60_000)`). Para montar a tela de verdade, prefira o teste da view.
