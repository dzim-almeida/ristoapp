# Índice — aprendizados do módulo `auth`

Leia este índice no início de toda tarefa do módulo (skill `doc` §2) e abra só os aprendizados cuja área bate com a tarefa. Regra de manutenção: `@/rules/session-learnings.md` §4.

| Aprendizado | Área | Quando abrir |
|-------------|------|--------------|
| [Encerrar sessões marcando `revoked_at` derruba a sessão que devia ficar](./2026-12-12-revoked-session-reuse-kills-kept-session.md) | backend · sessão · refresh | Ao encerrar sessões de um usuário (desativar, nova senha, recuperação), ao testar que uma sessão ficou intacta e ao mexer na detecção de reuso do `refresh` |
| [Sessões: travar `users` antes de `refresh_tokens`](./2027-01-02-session-lock-order-users-before-refresh-tokens.md) | backend · sessão · concorrência | Ao criar ou mudar um caminho que abre, renova ou encerra sessão, e com deadlock ou sessão que sobrevive ao encerramento |
| [Hash de senha diferente não quer dizer senha trocada](./2027-01-02-rehash-changes-hash-without-password-change.md) | backend · senha · concorrência | Ao comparar `password_hash` antes e depois de uma conferência, ou quando um login simultâneo dá `401` com a senha certa |
| [`maxlength` corta o código colado antes do filtro de dígitos](./2026-12-12-code-field-maxlength-cuts-paste.md) | frontend · formulários | Ao criar um campo de código (OTP) com filtro de caracteres e `maxlength`, e ao testar "colar" |
