# Team 09 — Tela de equipe com convite por e-mail

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Team 08 |
| Bloqueia     | — |
| Referência   | [ADR-001 do auth](../../docs/auth/adr/ADR-001-ACESSO-POR-LINK-DE-EMAIL.md); [roteiro](../auth/ROTEIRO-ACESSO-POR-LINK.md); [Team 05](./completed/) |

## 1. Objetivo

Sai o diálogo da senha provisória. Cadastrar envia um convite, e o menu do membro ganha "Reenviar link" ou "Enviar link de nova senha".

## 2. Escopo

**Dentro:** cadastro, menu, confirmações, avisos e rótulos. **Fora:** qualquer mudança de cargo, status ou regra do dono (Team 07).

**Figma:** o modal "Senha Provisória Gerada" e o quadro "Geração de senha provisória" deixam de valer. O resto dos frames continua.

## 3. Arquivos afetados

| Arquivo (`frontend/src/features/team/`) | Ação |
|---------|------|
| `components/TemporaryPasswordDialog.vue` e testes ou stories | remover |
| `components/AddMemberForm.vue`, `EmailCheckStatus.vue`, `MemberActionsMenu.vue` e testes | alterar |
| `composables/useAddMember.ts`, `useMemberActions.ts` e testes | alterar |
| `views/AddMemberView.vue`, `TeamView.vue` e testes | alterar: sai a trava de navegação |
| `constants.ts`, `service.ts`, `types.ts`, `schemas/member.schema.ts` e testes | alterar |
| `README.md` | alterar |

`BaseCopyButton` e as cores `secret` do design system ficam, mesmo que percam o uso: remoção é outra spec.

## 4. Comportamento

- **Cadastro:** resposta `{ member, expires_at, email_sent }`. Vai direto para a lista com aviso:
  - enviado: "Convite enviado para {email}. O link vale por 72 horas.";
  - não enviado (tom de alerta): "{nome} foi cadastrado, mas o e-mail não saiu. Use "Reenviar link" no menu do membro.". O `teamNotice` do histórico passa a levar o tom, validado pelo schema atual.
- **Quadro do formulário:** título "Convite por e-mail"; "Enviaremos um link para o colaborador criar a própria senha. Use um e-mail que ele consiga abrir." Botão "Cadastrar e enviar convite". Verificação do e-mail: "E-mail disponível: o convite será enviado para ele."
- **Menu:** pendente → "Reenviar link"; ativo → "Enviar link de nova senha"; inativo → nenhum dos dois (o backend recusa).
- **Confirmação:**
  - pendente: "Reenviar o link para {nome}?" · "O link anterior deixa de valer. O novo chega em {email}." · "Reenviar link";
  - ativo: "Enviar link de nova senha para {nome}?" · "A senha atual continua valendo até {nome} criar a nova. Ao criar, os outros aparelhos saem do sistema." · "Enviar link". Tom neutro nos dois.
- **Depois:** aviso "Link enviado para {email}." ou o de envio não aceito.
- **Status `pending`:** "Aguardando confirmação do e-mail", na tabela e no filtro.
- **Excluir pendente:** "O cadastro e o link de acesso são apagados, e o e-mail fica livre para um novo cadastro."

| Código | Efeito |
|--------|--------|
| `ACCESS_LINK_RATE_LIMITED` | Mensagem no diálogo com o horário de `locked_until` |
| `MEMBER_INACTIVE` | Mensagem no diálogo e recarga da lista |
| `MEMBER_ALREADY_EXISTS` | Campo do e-mail, com "Se você acabou de cadastrá-lo, use "Reenviar link" na lista da equipe." |
| demais | Como hoje |

## 5. Critérios de aceite

- [ ] `grep -rni "provis" frontend/src/features/team` sem resultado.
- [ ] Nenhuma tela mostra senha, token ou link.
- [ ] O rótulo de status cabe na tabela em 390 px.
- [ ] Testes, lint e `vue-tsc` limpos. Navegador no fim da série.

## 6. Casos de teste

1. Cadastro enviado → lista com aviso. 2. `email_sent: false` → aviso de alerta. 3. Saída da página livre após cadastrar. 4. Menu por status. 5. Confirmações e textos. 6. Link enviado recarrega a lista e avisa. 7. `423` com horário no diálogo, que fica aberto. 8. `MEMBER_INACTIVE`. 9. Rótulo novo na tabela e no filtro. 10. Serviço usa `/access-link` e valida a resposta. 11. `teamNotice` com tom inválido é ignorado. 12. Regras de dono e admin da Team 07 continuam no menu.
