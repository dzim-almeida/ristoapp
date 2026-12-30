# Índice — aprendizados do módulo `tech-spec`

Leia este índice no início de toda tarefa do módulo (skill `doc` §2) e abra só os aprendizados cuja área bate com a tarefa. Regra de manutenção: `@/rules/session-learnings.md` §4.

| Aprendizado | Área | Quando abrir |
|-------------|------|--------------|
| [A posição de passos e linhas vem da API a partir de 0](./2026-12-30-api-positions-start-at-zero.md) | frontend · testes | Ao mostrar o número de um passo ou linha, ou montar dados de teste de uma ficha |
| [Fixture com cache perde o objeto criado dentro de um savepoint recusado](./2026-10-22-fixture-cache-lost-in-savepoint-rollback.md) | testes · backend | Ao escrever um teste que espera a recusa (`IntegrityError` num `begin_nested`) de uma fábrica com cache, como o `make_recipe` |
