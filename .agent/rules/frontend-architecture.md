# Regra — Arquitetura do Frontend (por features)

**Status:** obrigatória · **Escopo:** `frontend/src/` · **Origem:** Specs 09 §3, 10 §3, 11 §3, 12 §3 e UI-01 §6; convenções da §4 promovidas de `docs/_shared/learn/` (2026-10-05).

Se esta regra e uma spec divergirem, a spec ativa vence. Nesse caso, pare e pergunte se a regra deve ser atualizada.

---

## 1. Estrutura

```
frontend/src/
├── main.ts              # Composição: Pinia, vue-query, router, ponte de sessão
├── router.ts            # Cria o router e junta as rotas de cada feature
├── App.vue              # Casca da aplicação: RouterView, estados globais (carregando, sem conexão)
├── env.d.ts             # Tipagem de import.meta.env
├── shared/              # Transversal, sem regra de negócio de nenhuma feature
│   ├── api/             # client.ts, session.ts (ponte), errors.ts, query-client.ts
│   ├── components/      # Primitivos Base* (um componente por pasta) + index.ts
│   ├── layout/          # Layouts de página (AuthSplitLayout, PublicLayout...)
│   ├── composables/     # Composables sem feature e sem tela (useLabelPrint, UI-09)
│   ├── utils/           # Funções puras genéricas (cnpj, phone...)
│   └── assets/          # style.css (tokens), fontes, brand/, imagens
└── features/
    └── {feature}/       # auth, inventory...
        ├── views/       # Páginas ligadas a rotas
        ├── components/  # Componentes da feature
        ├── composables/ # Orquestração (useLogin, useRegister...)
        ├── schemas/     # zod: *.schema.ts
        ├── store.ts     # Store Pinia
        ├── service.ts   # Chamadas HTTP da feature
        ├── types.ts     # Tipos da feature
        ├── constants.ts # Constantes da feature
        ├── utils.ts     # Funções puras da feature
        └── route.ts     # Rotas e guardas da feature
```

**Regra do arquivo ou pasta:** camada com **um** arquivo é um arquivo (`store.ts`). Com **mais de um**, vira pasta (`schemas/`). Ao criar o segundo arquivo, converta o arquivo em pasta no mesmo commit.

---

## 2. Responsabilidade estrita de cada camada

| Camada | Faz | **Não faz** |
|--------|-----|-------------|
| `views/*View.vue` | Monta a página: layout + componentes da feature. Lê parâmetros de rota e repassa por props. | Lógica de formulário, chamadas à API, regra de negócio, estilo "na mão" de inputs e botões |
| `components/*.vue` | Renderiza UI da feature. Recebe props e emite eventos. Pode ter validação de formulário (TanStack Form + schema) e estado visual local. | Chamar `service`, acessar a store para escrever, navegar (`router.push`), montar requisições |
| `composables/use*.ts` | Orquestra um caso de uso: chama service/store, usa TanStack Query (`useQuery`/`useMutation`), navega, traduz erros da API em feedback. **Decide o que fazer com um erro pelo `code` do `ApiError`** (`toApiError`), como `MEMBER_NOT_FOUND`, nunca só pelo `status` nem pela `message` (`api-contract.md` §5.4). | Renderizar, manipular DOM, conhecer detalhes de Axios |
| `store.ts` (Pinia) | Estado **de cliente** que várias telas compartilham (ex.: sessão). Ações que atualizam esse estado. | Guardar cache de dados do servidor (isso é TanStack Query), lógica de UI |
| `service.ts` | Uma função por endpoint. Chama `shared/api/client`, **valida a resposta com zod** e devolve dado tipado. | Guardar estado, navegar, mostrar mensagens, tratar erros de UI |
| `schemas/*.schema.ts` | Schemas zod de formulário e de resposta da API. | Chamadas HTTP, efeitos colaterais |
| `types.ts` | Tipos derivados dos schemas (`z.infer`) e tipos internos. | Código executável |
| `constants.ts` / `utils.ts` | Valores fixos e funções **puras** da feature. | Efeitos colaterais, imports de Vue |
| `route.ts` | Definição das rotas da feature (`meta`, `roles`) e guardas de acesso. | Lógica de tela |
| `shared/api/` | Cliente Axios, interceptors, fila de refresh, `ApiError`, `QueryClient`, ponte de sessão. | Importar qualquer coisa de `features/` |
| `shared/components/` | Primitivos visuais `Base*` genéricos, sem conhecimento de domínio, consumindo tokens de `style.css`. | Texto de negócio fixo, chamadas à API, store |
| `shared/layout/` | Estrutura de página (colunas, grid, slots). | Conteúdo de feature |
| `main.ts` | Único ponto que conecta `shared` e `features` (ex.: liga a ponte de sessão à store de `auth`). | Regra de negócio |

---

## 3. Regras de dependência

```
views → components / composables → store / service → schemas / types → shared/api
```

1. Uma camada **nunca** importa uma camada acima dela (ex.: `service.ts` não importa composable; componente não importa view).
2. **`shared/` nunca importa de `features/`.** Quando `shared` precisa de algo de uma feature, `shared` declara um contrato (ponte) e `main.ts` injeta a implementação (Spec 09 §3.1).
3. **Features não importam arquivos internos de outras features** (views, components, composables, service). A única exceção aceita é ler a sessão via `features/auth/store.ts` e seus `types.ts`. Qualquer outro compartilhamento sobe para `shared/`.
4. Imports sempre pelo alias `@/` (`@/shared/components`, `@/features/auth/store`). Nada de `../../..` entre camadas.
5. Componentes base são importados pelo barril: `import { BaseButton } from '@/shared/components'`.

---

## 4. Convenções

| Item | Padrão |
|------|--------|
| SFC | `<script setup lang="ts">`, TypeScript estrito, sem `any`. Nenhum comentário antes do elemento raiz do `<template>` (vira fragmento e os atributos do pai deixam de cair na raiz) |
| TypeScript | O `tsconfig.app.json` liga `erasableSyntaxOnly`: sem *parameter properties*, `enum` e `namespace`. Campos de classe declarados e atribuídos no construtor; enums como união de literais ou `z.enum` |
| Props | Props em união discriminada recebem defaults pela desestruturação (`const { x = 1 } = defineProps<A \| B>()`), nunca `withDefaults`, que desfaz a união. Booleana que precisa de um "automático" declara `x = undefined` (sem isso, ausente vira `false`) |
| Nomes de componentes | `PascalCase.vue`. Primitivos compartilhados com prefixo `Base` (`BaseInput`); telas com sufixo `View` (`LoginView`) |
| Composables | `useXxx.ts`, um caso de uso por arquivo |
| Schemas | `kebab-or-camel.schema.ts` (`login.schema.ts`, `session.schema.ts`) |
| Estado do servidor | TanStack Query. Nunca copiar resposta de API para Pinia sem motivo |
| Formulários | TanStack Vue Form + schema zod (Spec 10 §6.1). Schema em `validators: { onChange, onSubmit }`, nunca `onBlur` no nível do formulário (grava erro em todos os campos e trava o envio). Mensagem exibida só com `meta.isBlurred` ou depois de uma tentativa de envio. Valores do formulário tipados com `z.input<typeof schema>` quando o schema usa `refine` (o `refine` estreita a saída) |
| Validação de resposta | Todo `service` valida o corpo com zod antes de devolver (Spec 09 §4). Envelope e erros: `api-contract.md` §5.4 e §6 |
| Erros da API | Tela que consome a API lê `@/rules/api-contract.md` §5.4 antes de tratar erro. `if (error.status === 404)` é errado; o certo é `if (error.code === 'MEMBER_NOT_FOUND')`. O `status` sozinho só serve de apoio (ex.: `0` para erro de rede) |
| Estilo | Tailwind 4 com tokens de `shared/assets/style.css`. Sem cor/tamanho arbitrário (`text-[#123456]`) quando existe token |
| Testes | `*.test.ts` ao lado do arquivo testado (Vitest + @vue/test-utils + jsdom) |
| Textos de UI | PT-BR, exatamente como na spec/Figma. Código e identificadores em inglês |
| Exemplos e placeholders | Sempre fictícios (`Ex: Rafael Souza`, `rafael.souza@seurestaurante.com`, `(11) 91234-5678`), nunca o nome, e-mail ou telefone de alguém real, nem do usuário do projeto (Spec 11 rev. 6, Team 05 rev. 3) |

---

## 5. Checklist rápido antes de criar um arquivo

- [ ] Em qual feature isso mora? Se serve a mais de uma, é `shared/`?
- [ ] Qual camada da tabela da seção 2 faz exatamente isso?
- [ ] O import respeita a direção da seção 3?
- [ ] Já existe camada com um arquivo que agora vira pasta?
- [ ] O composable trata erro da API? Então decide pelo `code` (`api-contract.md` §5.4), não pelo `status`.
