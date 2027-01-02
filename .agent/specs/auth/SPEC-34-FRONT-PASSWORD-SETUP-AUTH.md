# Auth 34 — Tela `/definir-senha` e pedido de link

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Auth 32 |
| Bloqueia     | Auth 35 |
| Referência   | [ADR-001](../../docs/auth/adr/ADR-001-ACESSO-POR-LINK-DE-EMAIL.md); [roteiro](./ROTEIRO-ACESSO-POR-LINK.md); Auth 15 e Auth 21 (padrão visual) |

## 1. Objetivo

A tela que recebe o link do e-mail, cria a senha e abre a sessão; e, no mesmo endereço, o pedido de um link novo.

## 2. Escopo

**Dentro:** rota, view, dois formulários, composable, serviço e schemas; atalho na tela de login.

**Fora:** cadastro (Auth 35); equipe (Team 09); remoção de `/nova-senha` (Auth 36).

**Sem Figma:** `AuthSplitLayout`, `AuthBrandPanel` e os componentes existentes, como a Auth 15 e a 21 (decisão 25 do team). Textos e estados são os desta spec.

## 3. Arquivos afetados

| Arquivo (`frontend/src/features/auth/`) | Ação |
|---------|------|
| `views/PasswordSetupView.vue` | criar |
| `components/PasswordSetupForm.vue`, `components/AccessLinkRequestForm.vue` | criar |
| `composables/usePasswordSetup.ts` | criar |
| `schemas/password-setup.schema.ts` | criar |
| `route.ts`, `service.ts`, `store.ts`, `types.ts`, `constants.ts` | alterar |
| `components/LoginForm.vue` ou `views/LoginView.vue` | alterar (onde já fica "Esqueci minha senha") |
| `README.md` e os testes ao lado de cada arquivo | criar ou alterar |

## 4. Rota e token

- `/definir-senha`, nome `password-setup`, `meta: { public: true, title: 'Crie sua senha' }`. **Não** é `guestOnly`: quem está logado com outra conta, ou recebeu um link de nova senha, precisa abrir.
- `beforeEnter`: se `to.hash` começa com `#token=`, guarda o valor em memória (variável do módulo, lida uma vez pelo composable) e redireciona para a mesma rota **sem hash**, com `replace: true`. Assim o token sai da barra e do histórico antes de a tela carregar, e o `scrollBehavior` nunca o usa como seletor.
- O token nunca vai para store, `localStorage`, `sessionStorage`, `history.state`, query, log ou cache do vue-query (`gcTime: 0` e `reset()`).
- Clicar num segundo link com a tela aberta troca só o hash: a guarda roda de novo (`beforeRouteUpdate` ou `watch` do hash) e a tela recomeça com o token novo.

## 5. Estados da tela

| Estado | Quando | Mostra |
|--------|--------|--------|
| `checking` | Há token, `verify` em andamento | Indicador de carregamento |
| `form` | `verify` ok | Título "Crie sua senha"; "Entrando como {email}"; senha com medidor, confirmação, termos **só se `requires_terms`**; botão "Salvar e entrar" |
| `request` | Sem token, `ACCESS_LINK_INVALID`, ou F5 | Título "Pedir novo link"; campo de e-mail; botão "Enviar novo link" |
| `sent` | Pedido aceito | "Se houver um acesso esperando confirmação para {email}, enviamos um novo link. Ele vale por 24 horas." Reenviar após 60 s; "Usar outro e-mail" |
| `error` | Rede ou 5xx no `verify` | Mensagem e "Tentar novamente" (o token continua em memória) |

- Com link recusado, `request` traz o aviso "Este link não vale mais. Ele pode ter vencido, já ter sido usado ou sido trocado por um mais novo."
- Sem token: "Abra o link que enviamos por e-mail. Se não encontrar, peça um novo."
- Sempre em `request` e `sent`: "Já tem senha? Entrar", "Administrador que esqueceu a senha? Recuperar senha" e "Funcionário que já usava o sistema? Peça um novo link ao administrador do restaurante." Sem isso, quem já confirmou esperaria um e-mail que não vem.

## 6. Ações e erros

| Código | Onde | Efeito |
|--------|------|--------|
| `ACCESS_LINK_INVALID` | `verify`, `confirm` | Estado `request` com o aviso; token descartado |
| `PASSWORD_REUSED` | `confirm` | Mensagem no campo da senha; limpa as duas |
| `VALIDATION_ERROR` | `confirm` | Campo correspondente (`password`, `accept_terms`) |
| outros | qualquer | `message` do servidor em alerta; campos mantidos |

Sucesso: se havia sessão de outra conta, `queryClient.clear()` antes de gravar a nova, e as outras abas recebem `logout` pelo canal (o cookie é compartilhado: uma aba da conta antiga renovaria como a nova). Ação nova na store: `replaceSession(response)`. Depois, `router.replace` para a página inicial.

Login: link "Não recebeu o link para criar sua senha?" ao lado de "Esqueci minha senha", sempre visível.

## 7. Critérios de aceite

- [ ] Depois de abrir o link, nem a barra, nem "Voltar", nem `history.state` têm o token.
- [ ] Os cinco estados e os textos conferem; foco no primeiro campo ou no título ao trocar de estado; avisos anunciados (`live`).
- [ ] Gerenciador de senhas: campo oculto `username` com o e-mail, como na Auth 15.
- [ ] Sem rolagem horizontal em 390 px.
- [ ] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` limpos.
- [ ] Navegador (skill `verify`, no fim da série).

## 8. Casos de teste

`route.test.ts`: 1. `#token=abc` → rota sem hash, token entregue uma vez. 2. Hash vazio ou outro → sem token. 3. Logado entra na rota. 4. Anônimo não vai ao login.
`usePasswordSetup.test.ts`: 5. `verify` ok → `form`. 6. Inválido → `request` com aviso. 7. Sem token → `request` sem chamar a API. 8. Rede → `error`, e tentar de novo usa o mesmo token. 9. `confirm` ok → sessão e página inicial. 10. `PASSWORD_REUSED`. 11. Link vencido no `confirm`. 12. Pedido → `sent`, espera de 60 s. 13. Nada no cache de mutações. 14. Segundo link recomeça.
`PasswordSetupForm.test.ts`: 15. Termos só quando exigidos. 16. Confirmação diferente. 17. Foco no primeiro erro. 18. `username` oculto.
`AccessLinkRequestForm.test.ts`: 19. E-mail inválido. 20. Aviso presente ou não.
`PasswordSetupView.test.ts`: 21. Um teste por estado, com as orientações fixas.
`store.test.ts`: 22. `replaceSession` limpa o cache e avisa as outras abas, sem derrubar a própria. `service.test.ts`: 23. Três rotas, token só no corpo.
`LoginForm.test.ts` (ou da view): 24. Link para `/definir-senha`.
