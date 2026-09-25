# TanStack Form: `onBlur` no nível do formulário deixa erros velhos que bloqueiam o envio

- **Data:** 2026-09-25
- **Módulo:** _shared
- **Spec relacionada:** SPEC-10, SPEC-11 (Revisão 3), achado na SPEC-12
- **Tipo:** armadilha

## Contexto
No teste de ponta a ponta, o login (e-mail, Tab, senha, Enter) e o cadastro (termos marcados por último) não enviavam. Os testes de componente passavam.

## Aprendizado
- Um schema em `validators.onBlur` do `useForm` valida o formulário inteiro no blur de qualquer campo e grava erro em **todos** os campos, inclusive nos ainda vazios.
- Editar o campo não limpa esse erro. Só um novo blur daquele campo limpa (e um checkbox sem `handleBlur` nunca limpa).
- Com erro gravado, `canSubmit` fica falso e `handleSubmit` desiste antes de revalidar (TanStack Form 1.33).
- `setValue` do Vue Test Utils não dispara `blur`: o teste que só usa `setValue` não reproduz o problema.

## Como aplicar
Schema do formulário em `onChange` + `onSubmit`. Para não mostrar erro enquanto o usuário digita, exiba a mensagem só com `meta.isBlurred` ou depois de uma tentativa de envio. Nos testes de formulário, simule o preenchimento real: `setValue` seguido de `trigger('blur')` em cada campo.
