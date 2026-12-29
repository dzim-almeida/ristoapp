# Índice — aprendizados do módulo `inventory`

Leia este índice no início de toda tarefa do módulo (skill `doc` §2) e abra só os aprendizados cuja área bate com a tarefa. Regra de manutenção: `@/rules/session-learnings.md` §4.

| Aprendizado | Área | Quando abrir |
|-------------|------|--------------|
| [O histórico precisa da unidade base da época, e a ordem dentro de uma transação não é confiável](./2026-10-08-history-base-unit-by-time.md) | histórico · auditoria · frontend | Ao mexer no histórico do insumo, na auditoria ou em qualquer valor gravado numa unidade que pode mudar |
| [Trocar o alvo de uma chave: travar as linhas que existem não segura as que estão nascendo](./2026-12-23-row-locks-miss-new-references.md) | concorrência · Postgres | Ao gravar um `item_id` num módulo, ou ao mover referências de um registro para outro |
