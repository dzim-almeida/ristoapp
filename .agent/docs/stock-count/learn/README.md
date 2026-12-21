# Índice — aprendizados do módulo `stock-count`

Leia este índice no início de toda tarefa do módulo (skill `doc` §2) e abra só os aprendizados cuja área bate com a tarefa. Regra de manutenção: `@/rules/session-learnings.md` §4.

| Aprendizado | Área | Quando abrir |
|-------------|------|--------------|
| [Exemplos de data das specs e do Figma: 24/11/2026 é terça](./2026-11-25-figma-examples-wrong-weekday.md) | testes · frontend | Ao escrever testes com datas nas telas de contagem (Stock-Count 07 a 12) |
| [Só é atrasada a data perdida depois da última execução gravada](./2026-11-25-overdue-is-after-last-recorded.md) | backend · agenda · testes | Ao testar ou desenhar "iniciar a atrasada" e "cancelar o dia", e com `OCCURRENCE_INVALID_DATE` inesperado |
| [Campo omitido por papel ou modalidade: dois schemas e `response_model=A \| B`](./2026-11-25-role-schemas-by-union.md) | backend · contrato · testes | Ao acrescentar um campo de saldo, custo ou valor numa resposta da contagem, ou ao ler essas respostas no frontend |
| [A invalidação de uma ação relê consultas que a própria ação tornou inválidas](./2026-11-26-action-invalidation-refetches-gone-result.md) | frontend · TanStack Query · testes | Ao escrever uma ação que muda a situação da contagem (recontar, cancelar, validar) numa tela cujas consultas dependem dessa situação |
| [Verificação: atraso, vendas e o limite de 1.000 no banco local](./2026-11-26-verification-data-shortcuts.md) | verificação · dados de teste | Ao rodar de novo a verificação V1–V16 ou montar dados de rotina atrasada, de vendas lançadas ou de seleção grande |
| [Trocar tabela por cartão: `matchMedia` lido na criação, desktop sem ele](./2026-11-26-screen-width-default-desktop.md) | frontend · responsivo · testes | Ao fazer uma tela de contagem mudar por largura (cartões, painel, gaveta) ou ao testar uma |
| [Plano fechado em conversa: conferir contra o código antes de virar ADR](./2026-11-30-check-plan-against-code-before-adr.md) | processo · planejamento | Ao escrever uma ADR ou um acordo a partir de uma análise ou conversa |
| [Rodada de design com propostas abertas: implementar só o que foi escolhido](./2026-12-07-round-frames-with-open-proposals.md) | frontend · design · escopo | Ao implementar uma tela de uma rodada com propostas alternativas ou frames marcados como proposta |
| [Decisões da conferência: podar pela lista atual da API](./2026-12-07-prune-review-decisions-by-current-list.md) | frontend · conferência · estado | Ao guardar decisões do usuário no cliente que depois vão no corpo de uma validação |
| [Contagem sempre com cartões: helpers de teste e o corte da finalização](./2026-12-21-every-count-has-cards-test-helpers.md) | testes · cartões · corte | Ao mudar regra que vale para toda contagem, ao finalizar contagem em teste ou ao comparar o marco da baixa |
| [Fixtures do frontend: a contagem padrão tem nome; a antiga de rotina é `oldRoutineExecution()`](./2026-12-21-frontend-fixtures-named-count-default.md) | testes · fixtures · título | Ao escrever teste de tela com título da contagem ou de contagem antiga de rotina |
| [Campo obrigatório novo em diálogo: os testes das telas que o confirmam quebram em silêncio](./2026-12-21-required-dialog-field-breaks-view-tests.md) | testes · diálogos · frontend | Ao tornar obrigatório um campo de diálogo (nome, motivo) ou ao escrever teste de diálogo teleportado |
| [Quem age no cartão não é quem age na contagem: faixas, botões e etiquetas liam o responsável errado](./2026-12-21-card-owner-vs-count-owner-in-ui.md) | cartões · permissões · frontend | Ao mudar quem pode medir, enviar ou ler etiquetas, ou ao tocar `isResponsible` nas telas |
| [O cozinheiro lê outro formato e outra chave de cache: invalidar só a chave do admin deixa a tela dele velha](./2026-12-21-cook-has-own-cache-key-and-schemas.md) | cozinheiro · cache · schemas | Ao invalidar o detalhe da contagem, ao tocar os itens da medição ou ao criar tela para o cozinheiro |
