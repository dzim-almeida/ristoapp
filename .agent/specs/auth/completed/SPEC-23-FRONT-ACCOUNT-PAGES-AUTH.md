# Auth 23 — Telas de Minha Conta: Meu Perfil, Senha e Segurança, Sessões Ativas e Termos

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | NAV-03 (grupo `account`), Auth 20 (`/auth/me`), Auth 21 (senha e sessões), Auth 15 (`PasswordStrengthMeter`, `password.schema.ts`) |
| Bloqueia     | — |
| Referência   | [acordo do `settings`](../../../docs/settings/ACORDO.md) decisões 6, 15, 22, 33 e 34; Figma "01 · Meu Perfil" (`1433:2257`), "02 · Senha e Segurança" (`1433:2531`), "03 · Sessões Ativas" (`1433:2775`), "04 · Termos e Privacidade" (`1433:3001`) e os diálogos de "04 · Diálogos, estados e feedback" (`1292:14720`): `senha-*`, `sessao-*`, `toast-senha`, `toast-sessao`, `toast-sessoes` |

> **Aprovação (2026-12-01):** escrita e aprovada na série de Configurações com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-02, implementação):** contrato conferido no código mergeado da Auth 20 e da Auth 21.
> - **Textos que a spec não trazia**, tirados do Figma:
>   - descrições dos cards: "Atualize seu nome e telefone de contato.", "Dados de acesso definidos pela equipe administrativa.", "Confirme a senha que você usa para acessar sua conta.", "Precisa recuperar o acesso sem a senha atual?", "Encerre acessos que você não usa ou não reconhece." e "Versão e data em que você aceitou os documentos.";
>   - placeholders das senhas;
>   - diálogos `sessao-um` ("Encerrar sessão remota?", botão "Encerrar sessão") e `sessao-todas` ("Encerrar todas as demais sessões?", botão "Encerrar demais sessões").
> - **Rotas e menu.** `accountMenu.order` 10 (Meu Perfil) e 20 (Senha), antes de "Configurações" (30, NAV-03). `MY_PROFILE_ROUTE_NAME` e `PASSWORD_SECURITY_ROUTE_NAME` em `constants.ts` para a Settings 04.
> - **Rotas autenticadas** (`/auth/me` e `/auth/sessions`): usam o refresh automático, sem o `skipAuthRefresh` das rotas de login.
> - **Padrões do sistema no lugar do frame:** cabeçalho dos cards com `BaseSectionHeader`, ajudas no `hint` do `BaseField`, tabela de documentos com `BaseTable`, "Última atividade" no formato da spec.
> - **Erros de carga** de `/me` e `/sessions`: alerta com "Tentar de novo" (estado sem desenho).
> - **Critério do navegador.** "Trocar a senha mantém a pessoa logada" fica para a verificação final da série.
> - **Fora da lista** (apoio, mesma feature):
>   - `composables/useAccountNotice.ts` (aviso que some sozinho, o `say` do `team`) e `profile.schema.ts` com o formulário da senha;
>   - `constants.ts` (`accountKeys`, `ACCOUNT_NOTICE_MS`, `ROLE_LABELS` e nomes de rota) e `utils.ts` (datas);
>   - `views/account-test-utils.ts` e `views/account-story-context.ts`.

---

## 1. Objetivo

Criar as quatro páginas do grupo Minha Conta, dentro do `SettingsLayout` (NAV-03), para todos os cargos.

## 2. Escopo

**Dentro do escopo:** quatro views na feature `auth`, as rotas no grupo `account` e os itens do menu do avatar (Meu Perfil e Senha e Segurança, decisão 43).
**Fora do escopo:**
- troca de e-mail (decisão 22);
- link de ajuda de "Esqueci minha senha": não existe central de ajuda, então o texto aparece sem o link "Abrir ajuda" do Figma (§4.2);
- o Meu PIN (Operational 07, só muda de lugar na NAV-03).

## 3. Rotas

| Caminho | Nome | `meta` |
|---------|------|--------|
| `/configuracoes/perfil` | `meu-perfil` | `title: 'Meu Perfil'`, `description: 'Dados pessoais e informações do seu vínculo com o restaurante.'`, `settingsGroup: 'account'`, `settingsOrder: 1`, `accountMenu` |
| `/configuracoes/senha` | `senha-seguranca` | `title: 'Senha e Segurança'`, `description: 'Gerencie sua senha e consulte as opções de recuperação de acesso.'`, ordem 2, `accountMenu` |
| `/configuracoes/sessoes` | `sessoes-ativas` | `title: 'Sessões Ativas'`, `description: 'Confira os dispositivos conectados à sua conta.'`, ordem 3 |
| `/configuracoes/termos` | `termos-privacidade` | `title: 'Termos e Privacidade'`, `description: 'Consulte os documentos e as versões aceitas na sua conta.'`, ordem 4 |

As rotas são exportadas pela `auth` (`accountSettingsRoutes`) e juntadas pelo `router.ts` em `createSettingsRoutes`, como as do `team`.

## 4. Telas

### 4.1. Meu Perfil

- **Card "Dados pessoais":**
  - campos "Nome" (ajuda "De 3 a 150 caracteres.") e "Telefone pessoal" (máscara `PHONE_MASK`, ajuda "Opcional. DDD e número, fixo ou celular.");
  - "E-mail atual" só leitura, com cadeado e a ajuda "Para alterar o e-mail, fale com o suporte.";
  - rodapé com "Campos opcionais estão identificados." e o botão "Salvar alterações", desativado sem mudança.
  - O envio vai para o `PATCH /auth/me` (formulário inteiro). No sucesso:
    - aviso "Dados atualizados com sucesso." (padrão `say` do `team`, anunciado);
    - o nome da sessão é atualizado na store (ação nova `setUserName`), e assim o rodapé e o menu mudam na hora (RN-CFG-13).
- **Card "Vínculo com o restaurante"**, só leitura: Cargo, Vínculo (nome do restaurante), Data de entrada (dd/mm/aaaa) e Status (selo "Ativo").
- Validação no `onChange` + `onSubmit`, como na Auth 10/11, com o schema do `team` (`profile.schema.ts`) copiado para a `auth` (nome e telefone, mesmas regras), sem importar a outra feature.

### 4.2. Senha e Segurança

- **Card "Alterar senha"**, com os campos:
  - "Senha atual";
  - "Nova senha", com o `PasswordStrengthMeter` e a ajuda "Use de 8 a 128 caracteres e uma senha diferente da atual.";
  - "Confirmação da nova senha".

  Os três têm o botão de mostrar e ocultar (`BasePasswordInput`).
- Aviso informativo: "Sua sessão atual será mantida. Ao salvar a nova senha, todas as outras sessões da sua conta serão encerradas."
- Botão "Salvar nova senha". No sucesso:
  - a store aplica o `AuthResponse` (`setSession`);
  - o formulário é limpo;
  - aviso "Sua senha foi alterada; as outras sessões foram encerradas.".
- Erros: `CURRENT_PASSWORD_INVALID` no campo "Senha atual"; `PASSWORD_REUSED` no "Nova senha"; confirmação diferente: "As senhas não conferem." (regra do `password.schema.ts`).
- **Card "Esqueci minha senha"**, só texto, conforme o cargo:
  - funcionário: "Se você é funcionário, solicite uma credencial provisória ao administrador.";
  - admin: "Como administrador, entre em contato com o suporte do RistoApp."

### 4.3. Sessões Ativas

- **Card "Dispositivos conectados":** uma linha por sessão com:
  - ícone;
  - `device_label`;
  - "Última atividade {hoje, HH:mm | ontem, HH:mm | dd/mm, HH:mm}";
  - na sessão atual, o selo "Sessão atual"; nas demais, o botão "Encerrar sessão remota".
- Botão "Encerrar todas as demais", desativado quando só há a atual.
- Os dois pedem confirmação (`BaseConfirmDialog`, diálogos `sessao-um` e `sessao-todas` do Figma). Depois, recarrega a lista e avisa:
  - "Sessão encerrada.";
  - "As outras sessões foram encerradas." (quando `ended` = 0: "Não havia outras sessões abertas.").
- `404 SESSION_NOT_FOUND` (a sessão já tinha terminado): recarrega a lista, sem erro.

### 4.4. Termos e Privacidade

- **Card "Documentos aceitos":** tabela com Documento, Versão aceita, Data e hora do aceite e o botão "Consultar".
  - Linhas: "Termos de Uso" e "Política de Privacidade", ambas com `terms.version` e `terms.accepted_at` (decisão 34).
  - "Consultar" abre `VITE_TERMS_URL` e `VITE_PRIVACY_URL` (Auth 11) em nova aba.
- Rodapé: "Os dois documentos foram aceitos juntos, na mesma versão."
- Sem aceite registrado: as duas linhas com "—" e o aviso "Não encontramos o registro do seu aceite."

## 5. Arquivos afetados

| Arquivo | Ação |
|---------|------|
| `frontend/src/features/auth/views/{MyProfileView,PasswordSecurityView,ActiveSessionsView,TermsPrivacyView}.vue` | criar |
| `frontend/src/features/auth/components/{ProfileForm,AccountLinkCard,ChangeMyPasswordForm,ForgotPasswordCard,SessionList}.vue` | criar |
| `frontend/src/features/auth/composables/{useMyAccount,useUpdateMyProfile,useChangeMyPassword,useMySessions}.ts` | criar |
| `frontend/src/features/auth/schemas/{account.schema.ts,profile.schema.ts}` | criar (respostas de `/me` e `/sessions`; formulário do perfil) |
| `frontend/src/features/auth/service.ts`, `types.ts`, `store.ts` (`setUserName`) | alterar |
| `frontend/src/features/auth/route.ts` | alterar (`accountSettingsRoutes`) |
| `frontend/src/router.ts` | alterar (junta as rotas) |
| `frontend/src/features/auth/README.md` | alterar |
| Testes das views, composables, schemas e store; stories das quatro telas | criar/alterar |

## 6. Critérios de aceite

- [x] As quatro páginas para os três cargos, com as abas de Minha Conta (NAV-03).
- [x] Salvar o perfil atualiza o nome no rodapé e no menu sem recarregar.
- [ ] (verificação final da série) Trocar a senha mantém a pessoa logada (verificação no navegador ao fim da série, skill `verify`).
- [x] Encerrar uma sessão e "Encerrar todas as demais" atualizam a lista.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passando.

## 7. Casos de teste

1. Meu Perfil carrega e mostra os dados; "Salvar alterações" desativado sem mudança.
2. Salvar nome e telefone envia o formulário inteiro, mostra "Dados atualizados com sucesso." e chama `setUserName`.
3. Telefone vazio envia `phone: null`.
4. `422` no `name` aparece no campo.
5. Vínculo mostra cargo em PT-BR ("Administrador", "Estoquista", "Cozinheiro"), restaurante e data.
6. Senha: confirmação diferente bloqueia o envio; senha atual errada mostra o erro no campo; sucesso aplica a sessão e limpa o formulário.
7. "Esqueci minha senha": texto de funcionário para estoquista e cozinheiro; de admin para o admin.
8. Sessões: a atual tem o selo e não tem botão; encerrar outra pede confirmação, chama `DELETE` e recarrega.
9. "Encerrar todas as demais" desativado com uma sessão só; com `ended: 0`, mostra "Não havia outras sessões abertas.".
10. `404` ao encerrar recarrega a lista sem alerta de erro.
11. Termos: mesma versão e data nas duas linhas; sem aceite, "—" e o aviso.
12. Rotas no grupo `account`, com as descrições da §3; Meu Perfil e Senha no menu do avatar.
