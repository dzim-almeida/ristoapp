# Roteiro — Acesso por link de e-mail (CORE-06, Auth 31 a 36, Team 08 e 09)

Decisão: [ADR-001 do auth](../../docs/auth/adr/ADR-001-EMAIL-LINK-ACCESS.md). Branch única: `feat/auth-email-password-link`, um commit por spec concluída.

| Passo | Spec | Camada | Depende de | Situação |
|-------|------|--------|------------|----------|
| 1 | [CORE-06](../core/completed/SPEC-06-PUBLIC-URL-EMAIL-BUTTON-CORE.md) URL pública e botão no e-mail | Backend | — | Concluída (2027-01-02) |
| 2 | [Auth 31](./SPEC-31-ACCESS-LINK-DATA-AUTH.md) dados, M1 e geração do token | Backend | Lote 1 mergeado | Backlog |
| 3 | [Auth 32](./SPEC-32-PASSWORD-SETUP-ROUTES-AUTH.md) rotas, e-mails e bloqueio sem confirmação | Backend | 1, 2 | Backlog |
| 4 | [Auth 33](./SPEC-33-SIGNUP-BY-LINK-AUTH.md) cadastro sem senha, contrato de membros e M2 | Backend | 3 | Backlog |
| 5 | [Team 08](../team/SPEC-08-INVITE-ROUTES-TEAM.md) convite e link de acesso | Backend | 4 | Backlog |
| 6 | [Auth 34](./SPEC-34-FRONT-PASSWORD-SETUP-AUTH.md) tela `/definir-senha` | Frontend | 3 | Backlog |
| 7 | [Auth 35](./SPEC-35-FRONT-SIGNUP-BY-LINK-AUTH.md) cadastro e "Verifique seu e-mail" | Frontend | 4, 6 | Backlog |
| 8 | [Team 09](../team/SPEC-09-FRONT-INVITE-TEAM.md) tela de equipe | Frontend | 5 | Backlog |
| 9 | [Auth 36](./SPEC-36-DROP-TEMPORARY-PASSWORD-AUTH.md) limpeza (M3) | Backend e frontend | release em produção há 7 dias | **Só spec: não implementar nesta entrega** |

## Pontos de atenção

- **Lote 1** (`feat/auth-security-login-owner`: Auth 22 a 30, Team 06 e 07) mexe nos mesmos arquivos. Antes do passo 2: esperar o aviso do head final, fazer `git merge` da branch dele e **reler as specs 31 a 35, Team 08 e 09 contra o código mergeado**. O que mudar entra como "Revisão N".
- Pontos do Lote 1 que estas specs usam: o dono da empresa (Auth 22), a regra "admin não gerencia outro admin" (Team 06), sessões apagadas em vez de revogadas (Auth 24) e `login_throttles` (Auth 25).
- **`is_owner` na sessão:** o Lote 1 acrescenta esse campo obrigatório à resposta de sessão e aos dados de teste e stories de outras features. No merge, o campo fica; teste, story ou fixture novo com sessão (Auth 32, 34, 35 e Team 09) já nasce com ele.
- **Logs (Auth 23):** os campos de `extra` passam a aparecer na linha. Os chamados `code`, `token`, `email`, `password`, `hash`, `document` etc., ou terminados em `_` mais um desses nomes, saem como `[redacted]`. Código de erro vai em `error`. Isso é a segunda barreira: nenhum log deste roteiro leva token, link, e-mail, nome ou CNPJ. Os campos previstos (`user_id`, `purpose`, `email_sent`) não são redigidos.
- **Quem conta como admin que já entrou:** o Lote 1 filtra por `must_change_password`. Na Auth 33, todo filtro desses passa a exigir também o e-mail confirmado, senão um admin convidado que nunca entrou contaria como admin ativo.
- Entre os passos 4 e 8 o frontend da branch não conversa com o backend. Nada vai para produção antes do passo 8.
- M1 e M2 rodam juntas no deploy. A M3 nunca entra na mesma release.

## Verificação final

1. Suítes completas: `TEST_DB=local uv run pytest`; `npm run test`, `npm run lint`, `npx vue-tsc --noEmit -p tsconfig.app.json`.
2. No navegador, com `EMAIL_BACKEND=console` e banco local:
   - cadastro → "Verifique seu e-mail" → link do log → senha → Painel;
   - convite → link → senha e termos → tela inicial do papel;
   - "Enviar link de nova senha": a senha antiga vale até a nova ser criada, e o outro aparelho sai;
   - link usado, vencido, revogado e sem token → mesma tela com "Pedir novo link";
   - a barra de endereço não mostra o token depois de abrir, e o "Voltar" não o traz de novo;
   - 1280 px e 390 px.
3. `grep` no log do backend: o token só aparece no corpo do e-mail impresso pelo motor `console`.

## Produção (ações do dono do produto)

1. `APP_BASE_URL=https://appristo.com.br` cadastrada no Render **antes** do deploy (valor informado pelo dono do produto em 2027-01-02). Sem ela, a API não sobe.
2. Conferir no painel do Resend que o rastreamento de cliques (*click tracking*) do domínio está desligado: ligado, o link com o token passaria pelo Resend.
3. Backend e frontend no mesmo deploy.
4. M3 (Auth 36) em release separada, pelo menos 7 dias depois.
