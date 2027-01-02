# Auth 35 — Cadastro sem senha e "Verifique seu e-mail"

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Auth 33, Auth 34 |
| Bloqueia     | — |
| Referência   | [ADR-001](../../docs/auth/adr/ADR-001-ACESSO-POR-LINK-DE-EMAIL.md); [roteiro](./ROTEIRO-ACESSO-POR-LINK.md); [SPEC-11](./completed/SPEC-11-FRONT-REGISTER-SCREEN-AUTH.md) |

## 1. Objetivo

O formulário de cadastro perde a senha e termina numa tela que pede para abrir o e-mail.

## 2. Escopo

**Dentro:** `RegisterForm`, `useRegister`, schema, serviço, `RegisterView` e o painel "Verifique seu e-mail".

**Fora:** corrigir o e-mail de um cadastro já enviado (ADR-001 §3, risco aceito).

**Figma:** o frame do cadastro traz o campo de senha, que sai. O resto da tela não muda. O painel novo não tem frame.

## 3. Arquivos afetados

| Arquivo (`frontend/src/features/auth/`) | Ação |
|---------|------|
| `components/RegisterForm.vue` (com `.test.ts` e `.stories.ts`) | alterar: saem senha, medidor e atalho "Fazer login" do e-mail repetido |
| `components/RegisterSentPanel.vue` e teste | criar |
| `composables/useRegister.ts` e teste | alterar |
| `schemas/register.schema.ts` e teste | alterar |
| `service.ts`, `types.ts`, `constants.ts` e testes | alterar |
| `views/RegisterView.vue` (com `.stories.ts`) e teste | alterar |
| `README.md` | alterar |

Antes de remover, conferir com `grep` que `PasswordStrengthMeter` e o schema de senha continuam usados por outras telas.

## 4. Comportamento

- `register` → `202 { expires_in }`. Não abre sessão nem navega: a view troca o formulário pelo painel. O estado fica em memória (F5 volta ao formulário vazio).
- Textos do formulário: descrição da seção "Dados do responsável" passa a "Você cria a senha pelo link que enviaremos para este e-mail"; botão "Enviar cadastro".
- Painel:
  - título "Verifique seu e-mail";
  - "Enviamos um link para **{email}**. Abra-o para criar sua senha e ativar o restaurante. Ele vale por 24 horas.";
  - "Não chegou? Veja também a caixa de spam.";
  - botão "Reenviar link" (`/auth/password-setup/request`), bloqueado por 60 s com contagem, inclusive logo após o cadastro; sucesso: "Se o cadastro ainda estiver pendente, enviamos um novo link.";
  - "Digitou o e-mail errado? O cadastro sem confirmação vence em 24 horas. Depois disso, você pode refazê-lo com o mesmo CNPJ.";
  - "Já tem conta? Fazer login".
- A tela **não** diz se o e-mail já tinha conta: o texto é o mesmo.

| Código | Efeito |
|--------|--------|
| `CNPJ_ALREADY_REGISTERED` | Mensagem no campo CNPJ |
| `REGISTRATION_BLOCKED` | Alerta com a mensagem do servidor e o horário de `locked_until` |
| `VALIDATION_ERROR` | Campo correspondente |
| outros | Alerta; campos mantidos |

## 5. Critérios de aceite

- [ ] O corpo enviado não tem `password`.
- [ ] Painel com foco no título e anunciado; contagem calculada pelo relógio, como na Auth 21.
- [ ] Testes, lint e `vue-tsc` limpos. Navegador no fim da série.

## 6. Casos de teste

`RegisterForm.test.ts`: 1. Sem campo de senha. 2. Ordem do foco no primeiro erro sem `password`.
`useRegister.test.ts`: 3. Sucesso não grava sessão nem navega. 4. CNPJ repetido no campo. 5. `REGISTRATION_BLOCKED` com horário. 6. Nada no cache.
`RegisterSentPanel.test.ts`: 7. Textos com o e-mail. 8. Reenvio só após 60 s. 9. Falha do reenvio em alerta.
`RegisterView.test.ts`: 10. Formulário → painel. `register.schema.test.ts`: 11. Schema sem senha. `service.test.ts`: 12. `202` validado.
