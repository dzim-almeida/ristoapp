# Formulário sem `form.Field`: o erro de um envio recusado trava o envio seguinte

- **Data:** 2026-11-26
- **Módulo:** _shared
- **Spec relacionada:** Stock-Count 09
- **Tipo:** armadilha

## Contexto
A contagem avulsa (Stock-Count 09) usa o TanStack Form com os campos ligados por `form.setFieldValue` (sem componentes `form.Field`) e um validador de formulário escrito como função, que devolve `{ fields }`. Depois de um envio recusado (nenhum grupo escolhido), o usuário escolhia o grupo e o segundo "Salvar rascunho" não chamava a API: a mensagem do erro continuava na tela.

## Aprendizado
O erro do envio fica no `errorMap.onSubmit` do campo. A validação de mudança só reescreve o `onChange`, e o `handleSubmit` confere `isFieldsValid` antes de rodar de novo o validador de envio. Sem `form.Field`, nada revalida o campo, e o erro antigo trava todo envio seguinte. No formulário de grupo, com o schema zod passado direto em `validators`, o erro sumia ao corrigir (teste de reenvio da Stock-Count 08); com a função própria da avulsa, não.

## Como aplicar
- Num formulário sem `form.Field`, rode `await form.validate('submit')` antes do `await form.handleSubmit()`.
- Teste sempre o caminho "envio recusado → corrigir → enviar de novo", não só o primeiro envio.
