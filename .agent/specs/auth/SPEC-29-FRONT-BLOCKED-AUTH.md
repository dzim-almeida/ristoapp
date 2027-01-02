# Auth 29 — Telas com tentativas bloqueadas

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Auth 25, Auth 26 |
| Bloqueia     | — |
| Referência   | [roteiro](./ROADMAP-LOGIN-SECURITY-OWNER.md); sem frame no Figma: usa os alertas que cada tela já tem |

## 1. Objetivo

Mostrar o bloqueio com o tempo de espera em toda tela que pede senha. A mensagem da API já traz os minutos; algumas telas a trocam por um texto genérico ("Tente novamente"), que aqui orientaria errado.

## 2. Arquivos afetados

| Arquivo | Hoje com `423` | Passa a |
|---------|----------------|---------|
| `features/auth/composables/useLogin.ts` | mostra a mensagem, mantém a senha | `LOGIN_BLOCKED`: alerta com a mensagem e senha apagada |
| `features/movements/composables/useReverseMovement.ts` | "Não foi possível estornar. Tente novamente." | `REAUTH_BLOCKED`: alerta com a mensagem |
| `features/stock-count/composables/useReverseExecution.ts` | texto genérico | idem |
| `features/stock-count/composables/useValidateExecution.ts` | conferir o texto padrão da ação | idem |

Já mostram a mensagem da API, só ganham teste: `useOwnPasswordChange` (`auth`), `useMyPin` (`operational`), `LotDetailView` (`production`), `useUnitChange` (`inventory`) e o retorno de erros de `purchasing/utils.ts`.

## 3. Regras

- Decide pelo `code`, nunca pelo `423` (outros bloqueios usam o mesmo status).
- `REAUTH_BLOCKED` é alerta geral, não erro do campo de senha: a senha digitada pode estar certa.
- O diálogo continua aberto, com o que a pessoa já preencheu.
- Sem contagem regressiva e sem desabilitar o botão: a API decide, e o relógio do aparelho pode estar errado.

## 4. Critérios de aceite

- [ ] Em cada tela da §2, a mensagem com os minutos aparece.
- [ ] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` sem erros.

## 5. Casos de teste

**01** `useLogin.test.ts`: `LOGIN_BLOCKED` → alerta, senha apagada, sem navegar. **02** `useReverseMovement.test.ts`, **03** `useReverseExecution.test.ts`, **04** `useValidateExecution.test.ts`, **05** `useOwnPasswordChange.test.ts`, **06** `MyPinView.test.ts`, **07** `LotDetailView.test.ts`, **08** `UnitChangeView.test.ts`, **09** `purchasing/utils.test.ts`: `REAUTH_BLOCKED` → mensagem da API no alerta e nada no campo de senha.
